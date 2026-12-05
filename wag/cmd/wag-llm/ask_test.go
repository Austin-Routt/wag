package main

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"

	"github.com/yourorg/wag/internal/llm"
)

const askSystem = "You list a discussion's atoms. Reply with one JSON object."

// writeTask writes a task's prompts (wag-task-prompts/1) of n items to
// dir/task.json, edited by edit if it is not nil, and returns its path.
func writeTask(t *testing.T, dir string, n int, edit func(map[string]any)) string {
	t.Helper()
	var items []map[string]any
	for i := 1; i <= n; i++ {
		items = append(items, map[string]any{"id": fmt.Sprintf("67251.%d", i), "prompt": fmt.Sprintf("Item %d: <the claim> & \"its\" context.", i)})
	}
	doc := map[string]any{"format": TaskPromptsFormat, "task": "lexicon", "dataset": "kialo-67251", "system": askSystem,
		"system_sha256": sha256Hex(askSystem), "reply_key": "discussion", "items": items}
	if edit != nil {
		edit(doc)
	}
	b, err := json.Marshal(doc)
	if err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(dir, "task.json")
	if err := os.WriteFile(path, b, 0o644); err != nil {
		t.Fatal(err)
	}
	return path
}

func mustTask(t *testing.T, path string) *taskFile {
	t.Helper()
	tf, err := readTask(path)
	if err != nil {
		t.Fatal(err)
	}
	return tf
}

// mockClient is a client of a mock profile, with its mock, which keeps the
// requests it got; it does not wait to retry.
func mockClient(name string, m *llm.Mock) *llm.Client {
	c := llm.WithProvider(llm.Profile{Name: name, Provider: "mock", Retries: -1, Params: llm.Params{Model: "mock-1"}}, m)
	c.Sleep = llm.NoWait
	return c
}

// members lists the members of a JSON object, in their order in the file.
func members(t *testing.T, raw []byte) []string {
	t.Helper()
	d := json.NewDecoder(bytes.NewReader(raw))
	if tok, err := d.Token(); err != nil || tok != json.Delim('{') {
		t.Fatalf("not a JSON object: %s", raw)
	}
	var out []string
	for d.More() {
		tok, err := d.Token()
		if err != nil {
			t.Fatal(err)
		}
		out = append(out, tok.(string))
		var skip json.RawMessage
		if err := d.Decode(&skip); err != nil {
			t.Fatal(err)
		}
	}
	return out
}

// ask writes each profile's replies file in the routes' format
// (wag-route-replies/2), with the members import_replies.py wrote before
// revision 3, member for member (revision 3's kit, answered_other_prompts and
// each reply's source are the importer's alone; see routeReplies): each
// reply raw, not parsed, with the sha256 of its text, the model the response
// reports and the sha256 of the prompt it answered; the items not asked
// (--limit) are missing. It prints a line for the profile, and records its
// budget, with no limit (D046's default).
func TestAskWritesTheRoutesRepliesFile(t *testing.T) {
	dir := t.TempDir()
	task := writeTask(t, dir, 3, nil)
	tf := mustTask(t, task)
	replies := []string{"```json\n{\"discussion\": \"67251\", \"atoms\": [\"tax_meat\"]}\n```", "Not JSON at all: <b> & é, \"quoted\"."}
	prof := filepath.Join(dir, "profiles.json")
	b, _ := json.Marshal([]map[string]any{{"name": "lex:one", "provider": "mock", "model": "mock-1", "replies": replies}})
	if err := os.WriteFile(prof, b, 0o644); err != nil {
		t.Fatal(err)
	}
	out := filepath.Join(dir, "out")
	var err error
	stdout := stdoutOf(t, func() {
		err = ask(context.Background(), []string{"--models", prof, "--prompts", task, "--out", out, "--limit", "2"})
	})
	if err != nil {
		t.Fatal(err)
	}
	if stdout != "lex:one: 2 answered, 0 failed, 0 skipped\n" {
		t.Fatalf("stdout %q", stdout)
	}
	raw, err := os.ReadFile(filepath.Join(out, "replies", "lex_one.json"))
	if err != nil {
		t.Fatal(err)
	}
	if want := []string{"format", "dataset", "system_sha256", "route", "pass", "annotator", "replies", "missing", "extra", "repeated",
		"ambiguous", "echoes_refused", "unparsed"}; !reflect.DeepEqual(members(t, raw), want) {
		t.Fatalf("members %v, want %v", members(t, raw), want)
	}
	var doc map[string]json.RawMessage
	if err := json.Unmarshal(raw, &doc); err != nil {
		t.Fatal(err)
	}
	str := func(k string) string {
		var s string
		if err := json.Unmarshal(doc[k], &s); err != nil {
			t.Fatalf("%s: %v", k, err)
		}
		return s
	}
	if str("format") != "wag-route-replies/2" || str("dataset") != "kialo-67251" || str("system_sha256") != sha256Hex(askSystem) ||
		str("route") != "api" || str("pass") != "lexicon" {
		t.Fatalf("header: %s", raw)
	}
	if got := string(doc["annotator"]); got != `{
  "name": "lex:one",
  "model": "mock-1",
  "provider": "mock"
 }` {
		t.Fatalf("annotator %s", got)
	}
	if got := members(t, doc["replies"]); !reflect.DeepEqual(got, []string{"67251.1", "67251.2"}) {
		t.Fatalf("replies %v, want the first two items, in order", got)
	}
	var got map[string]map[string]string
	if err := json.Unmarshal(doc["replies"], &got); err != nil {
		t.Fatal(err)
	}
	for i, text := range replies {
		id := tf.Items[i].ID
		want := map[string]string{"text": text, "sha256": sha256Hex(text), "origin": "api", "model": "mock",
			"prompt_sha256": sha256Hex(tf.Items[i].Prompt), "status": "imported"}
		if !reflect.DeepEqual(got[id], want) {
			t.Fatalf("%s: %v, want %v", id, got[id], want)
		}
		if m := members(t, mustRaw(t, raw, id)); !reflect.DeepEqual(m, []string{"text", "sha256", "origin", "model", "prompt_sha256", "status"}) {
			t.Fatalf("%s: members %v", id, m)
		}
	}
	if !bytes.Contains(raw, []byte(`<b> & é`)) {
		t.Fatalf("the reply is not kept as it came (escaped?): %s", raw)
	}
	if string(doc["missing"]) != `[
  "67251.3"
 ]` {
		t.Fatalf("missing %s", doc["missing"])
	}
	for _, k := range []string{"extra", "repeated", "ambiguous", "echoes_refused", "unparsed"} {
		if string(doc[k]) != "[]" {
			t.Fatalf("%s: %s", k, doc[k])
		}
	}
	recs := budgetLines(t, out)
	if len(recs) != 1 || recs[0].Command != "ask" || !recs[0].Unlimited || !recs[0].Default || recs[0].Spent.Calls != 2 {
		t.Fatalf("budget %+v", recs)
	}
}

// mustRaw is the reply to id in a replies file, as written.
func mustRaw(t *testing.T, raw []byte, id string) json.RawMessage {
	t.Helper()
	var doc struct {
		Replies map[string]json.RawMessage `json:"replies"`
	}
	if err := json.Unmarshal(raw, &doc); err != nil {
		t.Fatal(err)
	}
	return doc.Replies[id]
}

// Run again on its folder, ask asks nothing for the items its replies file
// has answered: the mock is called only for the items still missing. A
// replies file whose reply answered another prompt than the task's is
// refused, and nothing is asked.
func TestAskSkipsAnsweredItems(t *testing.T) {
	dir := t.TempDir()
	tf := mustTask(t, writeTask(t, dir, 3, nil))
	out := filepath.Join(dir, "out")
	run := func(tf *taskFile, limit int) (*llm.Mock, string, error) {
		m := &llm.Mock{Replies: []string{"the reply"}}
		var err error
		s := stdoutOf(t, func() { err = askAll(context.Background(), tf, []*llm.Client{mockClient("m", m)}, out, limit) })
		return m, s, err
	}
	for _, tc := range []struct {
		limit, calls int
		line         string
	}{
		{2, 2, "m: 2 answered, 0 failed, 0 skipped\n"},
		{0, 1, "m: 1 answered, 0 failed, 2 skipped\n"},
		{0, 0, "m: 0 answered, 0 failed, 3 skipped\n"},
	} {
		m, line, err := run(tf, tc.limit)
		if err != nil || len(m.Requests) != tc.calls || line != tc.line {
			t.Fatalf("--limit %d: %d calls, %q, %v; want %d calls, %q", tc.limit, len(m.Requests), line, err, tc.calls, tc.line)
		}
		if tc.calls == 1 && m.Requests[0].Messages[0].Content != tf.Items[2].Prompt {
			t.Fatalf("asked %q, not the third item", m.Requests[0].Messages[0].Content)
		}
	}
	raw, err := os.ReadFile(filepath.Join(out, "replies", "m.json"))
	if err != nil {
		t.Fatal(err)
	}
	if m := members(t, mustRawReplies(t, raw)); !reflect.DeepEqual(m, []string{"67251.1", "67251.2", "67251.3"}) || !bytes.Contains(raw, []byte(`"missing": []`)) {
		t.Fatalf("replies %v: %s", m, raw)
	}
	changed := *tf
	changed.Items = append([]taskItem(nil), tf.Items...)
	changed.Items[1].Prompt += " Changed."
	m, _, err := run(&changed, 0)
	if err == nil || !strings.Contains(err.Error(), `a reply to "67251.2"`) || len(m.Requests) != 0 {
		t.Fatalf("a changed prompt: %v, %d calls", err, len(m.Requests))
	}
}

func mustRawReplies(t *testing.T, raw []byte) json.RawMessage {
	t.Helper()
	var doc map[string]json.RawMessage
	if err := json.Unmarshal(raw, &doc); err != nil {
		t.Fatal(err)
	}
	return doc["replies"]
}

// A task file whose system prompt does not have the sha256 it gives is
// refused, in one line, before a folder is made or a model asked; so is a
// file of another format (the first pass's prompts, from wag-llm prompts).
func TestAskRefusesATaskWhoseSystemPromptDoesNotMatchItsSHA256(t *testing.T) {
	dir := t.TempDir()
	prof := filepath.Join(dir, "profiles.json")
	if err := os.WriteFile(prof, []byte(`[{"name": "m", "provider": "mock", "model": "mock-1", "replies": ["the reply"]}]`), 0o644); err != nil {
		t.Fatal(err)
	}
	for _, tc := range []struct {
		edit func(map[string]any)
		why  string
	}{
		{func(d map[string]any) { d["system_sha256"] = sha256Hex(askSystem + " ") }, "sha256"},
		{func(d map[string]any) { d["system"] = askSystem + " " }, "sha256"},
		{func(d map[string]any) { d["format"] = PromptsFormat }, "format"},
	} {
		task := writeTask(t, dir, 2, tc.edit)
		out := filepath.Join(dir, "out")
		err := ask(context.Background(), []string{"--models", prof, "--prompts", task, "--out", out})
		if err == nil || strings.Contains(err.Error(), "\n") || !strings.Contains(err.Error(), tc.why) {
			t.Fatalf("want a refusal in one line, about the %s: %v", tc.why, err)
		}
		if _, err := os.Stat(out); !os.IsNotExist(err) {
			t.Fatalf("the folder was made: %v", err)
		}
	}
}

// Each attempt is a line of calls.jsonl (wag-task-call/1), a retry
// included: the task, the profile, the item's id and the attempt as the
// client reports it, the whole request with it.
func TestAskLogsEveryAttempt(t *testing.T) {
	dir := t.TempDir()
	tf := mustTask(t, writeTask(t, dir, 2, nil))
	n := 0
	m := &llm.Mock{Fn: func(llm.Request) (*llm.Response, error) {
		if n++; n == 1 {
			return nil, &llm.Error{Provider: "mock", Kind: llm.KindServer, Status: 503, Message: "overloaded"}
		}
		return &llm.Response{Text: "the reply", Model: "mock-1"}, nil
	}}
	c := mockClient("m", m)
	c.Profile.Retries = 1
	out := filepath.Join(dir, "out")
	var err error
	line := stdoutOf(t, func() { err = askAll(context.Background(), tf, []*llm.Client{c}, out, 0) })
	if err != nil || line != "m: 2 answered, 0 failed, 0 skipped\n" {
		t.Fatalf("%q, %v", line, err)
	}
	raw, err := os.ReadFile(filepath.Join(out, "calls.jsonl"))
	if err != nil {
		t.Fatal(err)
	}
	lines := strings.Split(strings.TrimSuffix(string(raw), "\n"), "\n")
	want := []struct {
		id     string
		n      int
		failed bool
	}{{"67251.1", 1, true}, {"67251.1", 2, false}, {"67251.2", 1, false}}
	if len(lines) != len(want) || len(m.Requests) != len(want) {
		t.Fatalf("%d lines for %d attempts:\n%s", len(lines), len(m.Requests), raw)
	}
	prompts := map[string]string{}
	for _, it := range tf.Items {
		prompts[it.ID] = it.Prompt
	}
	for i, l := range lines {
		var row struct {
			Format  string      `json:"format"`
			Task    string      `json:"task"`
			Profile string      `json:"profile"`
			ID      string      `json:"id"`
			Attempt llm.Attempt `json:"attempt"`
		}
		d := json.NewDecoder(strings.NewReader(l))
		d.DisallowUnknownFields()
		if err := d.Decode(&row); err != nil {
			t.Fatalf("line %d: %v: %s", i+1, err, l)
		}
		w := want[i]
		a := row.Attempt
		if row.Format != TaskCallFormat || row.Task != "lexicon" || row.Profile != "m" || row.ID != w.id || a.N != w.n || (a.Error != nil) != w.failed ||
			a.Profile != "m" || a.Request.System != askSystem || len(a.Request.Messages) != 1 || a.Request.Messages[0].Content != prompts[w.id] {
			t.Fatalf("line %d: %s", i+1, l)
		}
	}
}

// A call that fails after the client's retries leaves its item missing, and
// the next item is asked; an error that will not pass (a refused key) stops
// that profile, with one line saying why, and the next profile is asked.
func TestAskGoesOnAfterAFailedCallAndStopsAProfileAtARefusedKey(t *testing.T) {
	dir := t.TempDir()
	tf := mustTask(t, writeTask(t, dir, 3, nil))
	refused := &llm.Mock{Fn: func(llm.Request) (*llm.Response, error) {
		return nil, &llm.Error{Provider: "mock", Kind: llm.KindAuth, Status: 401, Message: "the provider refused the key"}
	}}
	flaky := &llm.Mock{Fn: func(req llm.Request) (*llm.Response, error) {
		if req.Messages[0].Content == tf.Items[0].Prompt {
			return nil, &llm.Error{Provider: "mock", Kind: llm.KindServer, Status: 503, Message: "overloaded"}
		}
		return &llm.Response{Text: "the reply", Model: "mock-1"}, nil
	}}
	out := filepath.Join(dir, "out")
	var err error
	var stdout string
	stderr := stderrOf(t, func() {
		stdout = stdoutOf(t, func() {
			err = askAll(context.Background(), tf, []*llm.Client{mockClient("refused", refused), mockClient("flaky", flaky)}, out, 0)
		})
	})
	if err != nil {
		t.Fatal(err)
	}
	if stdout != "refused: 0 answered, 1 failed, 0 skipped\nflaky: 2 answered, 1 failed, 0 skipped\n" || len(refused.Requests) != 1 || len(flaky.Requests) != 3 {
		t.Fatalf("stdout %q; %d and %d calls", stdout, len(refused.Requests), len(flaky.Requests))
	}
	if !strings.Contains(stderr, "refused: stopped at 67251.1, with 2 items not asked: mock: auth (HTTP 401): the provider refused the key\n") ||
		strings.Contains(stderr, "flaky: stopped") {
		t.Fatalf("stderr %q", stderr)
	}
	if _, err := os.Stat(filepath.Join(out, "replies", "refused.json")); !os.IsNotExist(err) {
		t.Fatalf("a profile with no reply has a replies file: %v", err)
	}
	raw, err := os.ReadFile(filepath.Join(out, "replies", "flaky.json"))
	if err != nil {
		t.Fatal(err)
	}
	if !bytes.Contains(raw, []byte("\"missing\": [\n  \"67251.1\"\n ]")) {
		t.Fatalf("the failed item is not missing: %s", raw)
	}
}
