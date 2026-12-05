package main

import (
	"bufio"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"

	"github.com/yourorg/wag/internal/llm"
)

// The reviewer's own reading on the three routes (change 3; the review of
// revision 2, B): `wag-llm annotate --reviewer R` has R read each claim it
// will review first (review/own-R.json) and shows that reading in the review;
// `wag-llm prompts --review RUN` exports review prompts that show it, taken
// from --own OWN_REPLIES.json (the reviewer's replies to the first-pass
// prompts), and refuses without it unless --no-own; a reviewer that is a
// "command" provider serving stored replies (relay.py) serves its reading
// and its review from one profile.

// ownHeading is the line before the reviewer's own reading in a review prompt.
const ownHeading = "Your own reading of this claim, written before you saw the passes:"

func hexSHA(s string) string {
	h := sha256.Sum256([]byte(s))
	return hex.EncodeToString(h[:])
}

// routedClaim is the one claim of the fixture's three that goes to review:
// b gives it another role and polarity (review D's probe).
const routedClaim = "13292.13"

// passes writes the profiles of two scripted annotators of the built-in
// dataset's first three claims (a: the gold; b: the gold with routedClaim's
// role changed), and the reviewer's profile, r; it returns the profiles'
// file.
func passes(t *testing.T, dir string, r map[string]any) string {
	t.Helper()
	var ra, rb []string
	for _, id := range []string{"13292.1", "13292.13", "13292.7"} {
		a, b := oracleRecord(t, id), oracleRecord(t, id)
		if id == routedClaim {
			role := b["role"].(map[string]any)
			role["kind"], role["polarity"] = "rebuttal", "for"
		}
		x, _ := json.Marshal(a)
		y, _ := json.Marshal(b)
		ra, rb = append(ra, string(x)), append(rb, string(y))
	}
	profiles, _ := json.Marshal([]map[string]any{
		{"name": "a", "provider": "mock", "model": "synthetic", "replies": ra},
		{"name": "b", "provider": "mock", "model": "synthetic", "replies": rb},
		r,
	})
	prof := filepath.Join(dir, "profiles.json")
	if err := os.WriteFile(prof, profiles, 0o644); err != nil {
		t.Fatal(err)
	}
	return prof
}

// annotateArgs are the probe's: the dataset's first three claims, an
// independent first pass, each claim answered once.
func annotateArgs(prof, run string, more ...string) []string {
	return append([]string{"--models", prof, "--annotators", "a,b", "--reviewer", "r", "--dataset", "kialo-13292-batch2",
		"--independent-first-pass", "--answer-once", "--limit", "3", "--out", run}, more...)
}

// ownReading is the reviewer's own reading of a claim in these tests: the
// gold record, its notes saying whose it is.
func ownReading(t *testing.T, id string) string {
	a := oracleRecord(t, id)
	a["notes"].(map[string]any)["text"] = "The reviewer's own reading of " + id + "."
	b, _ := json.Marshal(a)
	return string(b)
}

const reviewReply = `{"kialo_claim_id": "13292.13", "fields": {"role": {"choice": "A", "why": "fixture"}}, "confidence": 0.8, "needs_human": false, "notes": ""}`

// callsOf reads a run's calls.jsonl: each line's role, whether it is the
// reviewer's own reading, and the request.
func callsOf(t *testing.T, run string) []struct {
	Role, Item string
	Own        bool
	Req        llm.Request
} {
	t.Helper()
	f, err := os.Open(filepath.Join(run, "calls.jsonl"))
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	var out []struct {
		Role, Item string
		Own        bool
		Req        llm.Request
	}
	sc := bufio.NewScanner(f)
	sc.Buffer(make([]byte, 0, 1<<20), 64<<20)
	for sc.Scan() {
		var row struct {
			Role string `json:"role"`
			Item string `json:"item"`
			Own  bool   `json:"own_reading"`
			Call struct {
				Request llm.Request `json:"request"`
			} `json:"call"`
		}
		if err := json.Unmarshal(sc.Bytes(), &row); err != nil {
			t.Fatal(err)
		}
		out = append(out, struct {
			Role, Item string
			Own        bool
			Req        llm.Request
		}{row.Role, row.Item, row.Own, row.Call.Request})
	}
	return out
}

// The API route: `wag-llm annotate --reviewer r` has r read the claim it
// will review, with the annotator's system prompt and the first-pass
// prompt, then review it with that reading shown before the passes.
func TestAnnotateReviewerReadsFirst(t *testing.T) {
	dir := t.TempDir()
	prof := passes(t, dir, map[string]any{"name": "r", "provider": "mock", "model": "judge",
		"replies": []string{ownReading(t, routedClaim), reviewReply}})
	run := filepath.Join(dir, "run")
	if err := annotateCmd(context.Background(), annotateArgs(prof, run)); err != nil {
		t.Fatal(err)
	}
	b, err := os.ReadFile(filepath.Join(run, "review", "own-r.json"))
	if err != nil {
		t.Fatalf("no review/own-r.json: %v", err)
	}
	var own struct {
		Format string           `json:"format"`
		Items  []map[string]any `json:"items"`
	}
	if err := json.Unmarshal(b, &own); err != nil || own.Format != "wag-annotation/2" || len(own.Items) != 1 || own.Items[0]["kialo_claim_id"] != routedClaim {
		t.Fatalf("review/own-r.json: %v %s", err, b)
	}
	var reviews []map[string]any
	b, _ = os.ReadFile(filepath.Join(run, "review", "model-r.json"))
	if err := json.Unmarshal(b, &reviews); err != nil || len(reviews) != 1 || reviews[0]["item"] != routedClaim || reviews[0]["error"] != nil {
		t.Fatalf("the reviews: %v %s", err, b)
	}
	d, err := findDataset("kialo-13292-batch2")
	if err != nil {
		t.Fatal(err)
	}
	var mine []string
	for _, c := range callsOf(t, run) {
		if c.Role != "reviewer" {
			continue
		}
		switch {
		case c.Own && c.Req.System == d.AnnotatorSystem() && c.Req.Messages[0].Content == d.FirstPassPrompt(d.Item(c.Item)):
			mine = append(mine, "own "+c.Item)
		case !c.Own && c.Req.System == d.ReviewerSystem() && strings.Contains(c.Req.Messages[0].Content, ownHeading):
			mine = append(mine, "review "+c.Item)
		default:
			mine = append(mine, "other "+c.Item)
		}
	}
	if want := []string{"own " + routedClaim, "review " + routedClaim}; !slices.Equal(mine, want) {
		t.Fatalf("the reviewer's calls: %v, want %v", mine, want)
	}
}

// ownReplies writes a replies file of the reviewer's first pass, as
// import_replies.py writes one (wag-route-replies/2): each reply bound to
// the first-pass prompts' system prompt and to its claim's prompt.
func ownReplies(t *testing.T, path string, pf promptFile, texts map[string]string, change func(doc map[string]any)) string {
	t.Helper()
	prompt := map[string]string{}
	for _, it := range pf.Items {
		prompt[it.ID] = it.Prompt
	}
	replies := map[string]any{}
	for id, text := range texts {
		replies[id] = map[string]any{"text": text, "sha256": hexSHA(text), "origin": "replies/" + id + ".json", "model": "judge",
			"prompt_sha256": hexSHA(prompt[id]), "status": "imported"}
	}
	doc := map[string]any{"format": "wag-route-replies/2", "dataset": pf.Dataset, "system_sha256": pf.SystemSHA256, "route": "package", "pass": "",
		"annotator": map[string]any{"name": "r", "model": "judge", "provider": "p"}, "replies": replies,
		"missing": []string{}, "extra": []string{}, "repeated": []string{}, "ambiguous": []string{}, "echoes_refused": []string{}, "unparsed": []string{}}
	if change != nil {
		change(doc)
	}
	b, _ := json.Marshal(doc)
	if err := os.WriteFile(path, b, 0o644); err != nil {
		t.Fatal(err)
	}
	return path
}

// firstPassPrompts is `wag-llm prompts` for the built-in dataset.
func firstPassPrompts(t *testing.T, dir string) promptFile {
	t.Helper()
	out := filepath.Join(dir, "prompts.json")
	if err := prompts([]string{"--dataset", "kialo-13292-batch2", "--out", out}); err != nil {
		t.Fatal(err)
	}
	var pf promptFile
	b, _ := os.ReadFile(out)
	if err := json.Unmarshal(b, &pf); err != nil {
		t.Fatal(err)
	}
	return pf
}

// rawFile reads a JSON file as an object.
func rawFile(t *testing.T, path string) map[string]any {
	t.Helper()
	b, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	var m map[string]any
	if err := json.Unmarshal(b, &m); err != nil {
		t.Fatal(err)
	}
	return m
}

func readReviewFile(t *testing.T, path string) reviewFile {
	t.Helper()
	b, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	var rf reviewFile
	if err := json.Unmarshal(b, &rf); err != nil {
		t.Fatal(err)
	}
	return rf
}

// The package and Markdown routes: `wag-llm prompts --review RUN` refuses to
// export a review without the reviewer's own reading; with --own, its
// replies to the first-pass prompts, it exports prompts that show it, once
// the replies are bound to this run's own requests.
func TestPromptsReviewNeedsTheOwnReading(t *testing.T) {
	dir := t.TempDir()
	prof := passes(t, dir, map[string]any{"name": "r", "provider": "mock", "model": "judge", "replies": []string{reviewReply}})
	run := filepath.Join(dir, "run")
	if err := annotateCmd(context.Background(), annotateArgs(prof, run, "--no-review")); err != nil {
		t.Fatal(err)
	}
	rp := filepath.Join(dir, "review-prompts.json")
	err := prompts([]string{"--review", run, "--out", rp})
	if err == nil || !strings.Contains(err.Error(), "--own") || !strings.Contains(err.Error(), routedClaim) {
		t.Fatalf("exported without the reviewer's own reading: %v", err)
	}
	pf := firstPassPrompts(t, dir)
	good := ownReplies(t, filepath.Join(dir, "own.json"), pf, map[string]string{routedClaim: ownReading(t, routedClaim)}, nil)
	if err := prompts([]string{"--review", run, "--own", good, "--out", rp}); err != nil {
		t.Fatal(err)
	}
	rf := readReviewFile(t, rp)
	if len(rf.Items) != 1 || rf.Items[0].ID != routedClaim {
		t.Fatalf("exported %d prompts", len(rf.Items))
	}
	var reading map[string]any
	_ = json.Unmarshal([]byte(ownReading(t, routedClaim)), &reading)
	shown, _ := json.MarshalIndent(reading, "", " ")
	if p := rf.Items[0].Prompt; !strings.Contains(p, ownHeading+"\n```json\n"+string(shown)+"\n```\n") || strings.Index(p, ownHeading) > strings.Index(p, "Annotation A:") {
		t.Fatal("the exported prompt does not show the own reading before the passes")
	}
	b, _ := os.ReadFile(good)
	raw := rawFile(t, rp)
	if ref, _ := raw["own_replies"].(map[string]any); raw["own_reading"] != true || ref == nil || ref["sha256"] != hexSHA(string(b)) {
		t.Fatalf("the export does not say whose reading it shows: %v %v", raw["own_reading"], raw["own_replies"])
	}
	// Replies the relay would not serve, or the run could not read, are
	// refused, each saying why.
	for name, tc := range map[string]struct {
		texts  map[string]string
		change func(map[string]any)
		want   string
	}{
		"another system prompt": {change: func(d map[string]any) { d["system_sha256"] = hexSHA("another system") }, want: "system prompt"},
		"another dataset":       {change: func(d map[string]any) { d["dataset"] = "kialo-67251" }, want: "kialo-67251"},
		"not a replies file":    {change: func(d map[string]any) { d["format"] = "wag-first-pass-prompts/1" }, want: "wag-route-replies/2"},
		"another prompt": {change: func(d map[string]any) {
			d["replies"].(map[string]any)[routedClaim].(map[string]any)["prompt_sha256"] = hexSHA("an older prompt")
		}, want: routedClaim},
		"an edited reply": {change: func(d map[string]any) {
			x := d["replies"].(map[string]any)[routedClaim].(map[string]any)
			x["text"] = x["text"].(string) + " "
		}, want: "sha256"},
		"no reply":          {texts: map[string]string{"13292.7": ownReading(t, "13292.7")}, want: routedClaim},
		"not an annotation": {texts: map[string]string{routedClaim: reviewReply}, want: "no instances"},
	} {
		texts := tc.texts
		if texts == nil {
			texts = map[string]string{routedClaim: ownReading(t, routedClaim)}
		}
		bad := ownReplies(t, filepath.Join(dir, "bad.json"), pf, texts, tc.change)
		if err := prompts([]string{"--review", run, "--own", bad, "--out", rp}); err == nil || !strings.Contains(err.Error(), tc.want) {
			t.Errorf("%s: %v", name, err)
		}
	}
	// --no-own exports prompts this run would never send: refused.
	if err := prompts([]string{"--review", run, "--no-own", "--out", rp}); err == nil || !strings.Contains(err.Error(), "--no-own") {
		t.Fatalf("--no-own on a run whose reviewer reads first: %v", err)
	}
	if err := prompts([]string{"--review", run, "--own", good, "--no-own", "--out", rp}); err == nil {
		t.Fatal("--own with --no-own was accepted")
	}
}

// The reading's author and content (R3.1). --own must hold the run's
// reviewer's replies: the reviews of revision 3, A E4 (checks/routes.py, a
// file whose annotator is the fixture drafter was taken as --own for another
// reviewer, and its prompt showed the drafter's reading), and verifier V2's
// own_misattributed.py (the drafter's replies named in --own and in the
// reviewer's relay profile were stored as the reviewer's own reading, and
// converge.py took the run as read first). A reading the run would refuse, an
// empty one or one Go's record checks refuse (B's native control 1), is not
// exported either.
func TestPromptsReviewOwnIsTheReviewers(t *testing.T) {
	dir := t.TempDir()
	prof := passes(t, dir, map[string]any{"name": "r", "provider": "mock", "model": "judge", "replies": []string{reviewReply}})
	run := filepath.Join(dir, "run")
	if err := annotateCmd(context.Background(), annotateArgs(prof, run, "--no-review")); err != nil {
		t.Fatal(err)
	}
	pf := firstPassPrompts(t, dir)
	rp := filepath.Join(dir, "review-prompts.json")
	texts := map[string]string{routedClaim: ownReading(t, routedClaim)}
	for name, who := range map[string]any{"the drafter's": "a", "no one's": "", "unnamed": nil} {
		bad := ownReplies(t, filepath.Join(dir, "bad.json"), pf, texts, func(d map[string]any) {
			d["annotator"] = map[string]any{"name": who, "model": "m", "provider": "anthropic"}
		})
		err := prompts([]string{"--review", run, "--own", bad, "--out", rp})
		if err == nil || !strings.Contains(err.Error(), "not of the run's reviewer r") {
			t.Errorf("%s replies as the reviewer's own reading: %v", name, err)
		}
	}
	if _, err := os.Stat(rp); !os.IsNotExist(err) {
		t.Fatalf("a review was exported: %v", err)
	}
	empty := ownReplies(t, filepath.Join(dir, "empty.json"), pf, map[string]string{routedClaim: `{"kialo_claim_id": "13292.13", "instances": []}`}, nil)
	if err := prompts([]string{"--review", run, "--own", empty, "--out", rp}); err == nil || !strings.Contains(err.Error(), "empty") {
		t.Fatalf("an empty reading was exported: %v", err)
	}
	good := ownReplies(t, filepath.Join(dir, "own.json"), pf, texts, nil)
	if err := prompts([]string{"--review", run, "--own", good, "--out", rp}); err != nil {
		t.Fatal(err)
	}
}

// A diagnostic run (`wag-llm annotate --no-own`): its reviewer reviews from
// the passes alone, as before revision 3; its review prompts are exported
// with --no-own only, and the run keeps the mode it was made with.
func TestADiagnosticRunReviewsWithoutTheOwnReading(t *testing.T) {
	dir := t.TempDir()
	prof := passes(t, dir, map[string]any{"name": "r", "provider": "mock", "model": "judge", "replies": []string{reviewReply}})
	run := filepath.Join(dir, "run")
	if err := annotateCmd(context.Background(), annotateArgs(prof, run, "--no-own", "--no-review")); err != nil {
		t.Fatal(err)
	}
	rp := filepath.Join(dir, "review-prompts.json")
	if err := prompts([]string{"--review", run, "--out", rp}); err == nil || !strings.Contains(err.Error(), "--no-own") {
		t.Fatalf("a review without the own reading was exported without --no-own: %v", err)
	}
	pf := firstPassPrompts(t, dir)
	own := ownReplies(t, filepath.Join(dir, "own.json"), pf, map[string]string{routedClaim: ownReading(t, routedClaim)}, nil)
	if err := prompts([]string{"--review", run, "--own", own, "--out", rp}); err == nil {
		t.Fatal("--own was accepted for a run whose reviewer does not read first")
	}
	if err := prompts([]string{"--review", run, "--no-own", "--out", rp}); err != nil {
		t.Fatal(err)
	}
	if rf := readReviewFile(t, rp); len(rf.Items) != 1 || rawFile(t, rp)["own_reading"] != false || strings.Contains(rf.Items[0].Prompt, ownHeading) {
		t.Fatalf("the diagnostic export: %d prompts, own_reading %v", len(rf.Items), rawFile(t, rp)["own_reading"])
	}
	// Continued, it keeps the mode it was made with, as it keeps
	// --independent-first-pass and --answer-once: its reviewer reads the
	// passes alone.
	if err := annotateCmd(context.Background(), annotateArgs(prof, run)); err != nil {
		t.Fatal(err)
	}
	reviewed := 0
	for _, c := range callsOf(t, run) {
		if c.Own || c.Role == "reviewer" && strings.Contains(c.Req.Messages[0].Content, ownHeading) {
			t.Fatalf("the diagnostic run's reviewer read first: %+v", c.Item)
		}
		if c.Role == "reviewer" {
			reviewed++
		}
	}
	if reviewed != 1 {
		t.Fatalf("the diagnostic run's reviewer was asked %d times, want once", reviewed)
	}
	if _, err := os.Stat(filepath.Join(run, "review", "own-r.json")); !os.IsNotExist(err) {
		t.Fatalf("a diagnostic run wrote own readings: %v", err)
	}
	// A run whose reviewer reads first is not continued as a diagnostic one.
	two := filepath.Join(dir, "two-step")
	if err := annotateCmd(context.Background(), annotateArgs(prof, two, "--no-review")); err != nil {
		t.Fatal(err)
	}
	if err := annotateCmd(context.Background(), annotateArgs(prof, two, "--no-own", "--no-review")); err == nil || !strings.Contains(err.Error(), "mode") {
		t.Fatalf("a run whose reviewer reads first was continued with --no-own: %v", err)
	}
}

// TestHelperRelay is not a test of its own. Run by the tests below as a
// "command" provider (os.Args[0] -test.run=^TestHelperRelay$ -- wag-test-relay
// FILE...), it serves stored replies as relay.py does since revision 3 (§1.3
// of its spec): from the replies file whose system_sha256 is the request's
// system prompt's, the reply stored for the claim the first user message
// names, if that message has the reply's prompt_sha256 and the reply's text
// still has its sha256. So one profile serves the reviewer's own reading (the
// annotator's system prompt) and its review (the reviewer's).
func TestHelperRelay(t *testing.T) {
	i := slices.Index(os.Args, "--")
	if i < 0 || i+1 >= len(os.Args) || os.Args[i+1] != "wag-test-relay" {
		return
	}
	os.Exit(relay(os.Args[i+2:]))
}

func relay(files []string) int {
	fail := func(f string, x ...any) int { fmt.Fprintf(os.Stderr, f+"\n", x...); return 1 }
	var req llm.Request
	if err := json.NewDecoder(os.Stdin).Decode(&req); err != nil {
		return fail("the request: %v", err)
	}
	type reply struct {
		Text         string `json:"text"`
		SHA256       string `json:"sha256"`
		PromptSHA256 string `json:"prompt_sha256"`
		Model        string `json:"model"`
	}
	var doc *struct {
		Format       string           `json:"format"`
		SystemSHA256 string           `json:"system_sha256"`
		Replies      map[string]reply `json:"replies"`
	}
	for _, f := range files {
		b, err := os.ReadFile(f)
		if err != nil {
			return fail("no replies file %s yet", f)
		}
		var d struct {
			Format       string           `json:"format"`
			SystemSHA256 string           `json:"system_sha256"`
			Replies      map[string]reply `json:"replies"`
		}
		if err := json.Unmarshal(b, &d); err != nil || d.Format != "wag-route-replies/2" {
			return fail("%s is not a replies file", f)
		}
		if d.SystemSHA256 == hexSHA(req.System) {
			doc = &d
			break
		}
	}
	if doc == nil {
		return fail("no replies file answers this system prompt: refused")
	}
	first := ""
	for _, m := range req.Messages {
		if m.Role == "user" {
			first = m.Content
			break
		}
	}
	tail := first
	if i := strings.Index(first, "Annotate this claim:"); i >= 0 {
		tail = first[i:]
	} else if i := strings.Index(first, "The claim:"); i >= 0 {
		tail = first[i:]
	}
	m := claimInPrompt.FindStringSubmatch(tail)
	if m == nil {
		return fail("no kialo_claim_id in the request")
	}
	r, ok := doc.Replies[m[1]]
	switch {
	case !ok:
		return fail("no stored reply for %s", m[1])
	case hexSHA(first) != r.PromptSHA256:
		return fail("the prompt for %s differs from the one its reply answered: refused", m[1])
	case hexSHA(r.Text) != r.SHA256:
		return fail("the stored reply for %s is not the text imported: refused", m[1])
	}
	out, _ := json.Marshal(map[string]string{"text": r.Text, "model": r.Model})
	os.Stdout.Write(out)
	return 0
}

// A reviewer that is a "command" provider serving stored replies: the run
// made with `--no-review`, the review prompts exported with --own, the
// review's reply imported against them; continued, the run asks the relay
// for the reviewer's own reading, then for the review, and its request is
// the exported prompt, own reading included (K28).
func TestACommandReviewerServesItsReadingAndItsReview(t *testing.T) {
	dir := t.TempDir()
	own, review := filepath.Join(dir, "own-replies.json"), filepath.Join(dir, "review-replies.json")
	prof := passes(t, dir, map[string]any{"name": "r", "provider": "command", "model": "judge", "retries": -1,
		"command": []string{os.Args[0], "-test.run=^TestHelperRelay$", "--", "wag-test-relay", own, review}})
	run := filepath.Join(dir, "run")
	if err := annotateCmd(context.Background(), annotateArgs(prof, run, "--no-review")); err != nil {
		t.Fatal(err)
	}
	pf := firstPassPrompts(t, dir)
	texts := map[string]string{}
	for _, it := range pf.Items[:3] { // the reviewer's first pass of the run's claims
		texts[it.ID] = ownReading(t, it.ID)
	}
	ownReplies(t, own, pf, texts, nil)
	rp := filepath.Join(dir, "review-prompts.json")
	if err := prompts([]string{"--review", run, "--own", own, "--out", rp}); err != nil {
		t.Fatal(err)
	}
	rf := readReviewFile(t, rp)
	if len(rf.Items) != 1 || rf.Items[0].ID != routedClaim {
		t.Fatalf("exported %d prompts", len(rf.Items))
	}
	// The review's reply, imported against the exported prompts.
	ownReplies(t, review, promptFile{Dataset: rf.Dataset, SystemSHA256: rf.SystemSHA256,
		Items: []promptItem{{ID: routedClaim, Prompt: rf.Items[0].Prompt}}}, map[string]string{routedClaim: reviewReply}, nil)
	if err := annotateCmd(context.Background(), annotateArgs(prof, run)); err != nil {
		t.Fatal(err)
	}
	var reviews []map[string]any
	b, _ := os.ReadFile(filepath.Join(run, "review", "model-r.json"))
	if err := json.Unmarshal(b, &reviews); err != nil || len(reviews) != 1 || reviews[0]["item"] != routedClaim || reviews[0]["error"] != nil {
		t.Fatalf("the reviews: %v %s", err, b)
	}
	if _, err := os.Stat(filepath.Join(run, "review", "own-r.json")); err != nil {
		t.Fatal(err)
	}
	var asked []string
	for _, c := range callsOf(t, run) {
		if c.Role != "reviewer" {
			continue
		}
		if c.Own {
			asked = append(asked, "own "+c.Item)
			continue
		}
		asked = append(asked, "review "+c.Item)
		if c.Req.System != rf.System || c.Req.Messages[0].Content != rf.Items[0].Prompt {
			t.Fatal("the review the run asked is not the exported prompt")
		}
	}
	if want := []string{"own " + routedClaim, "review " + routedClaim}; !slices.Equal(asked, want) {
		t.Fatalf("the reviewer's calls: %v, want %v", asked, want)
	}
}
