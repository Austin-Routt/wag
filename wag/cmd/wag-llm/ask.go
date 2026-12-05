package main

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/yourorg/wag/internal/annotate"
	"github.com/yourorg/wag/internal/fsutil"
	"github.com/yourorg/wag/internal/llm"
)

// The formats ask reads and writes.
const (
	// TaskPromptsFormat names a task's prompts, which ask reads: a system
	// prompt, its sha256, and one prompt per item.
	TaskPromptsFormat = "wag-task-prompts/1"
	// TaskCallFormat names a line of the calls.jsonl that ask writes: one
	// attempt.
	TaskCallFormat = "wag-task-call/1"
	// RouteRepliesFormat names the routes' replies files, which
	// docs/kialo-routes/import_replies.py writes for the package and Markdown
	// routes, and ask for the API route.
	RouteRepliesFormat = "wag-route-replies/2"
)

// taskFile is a task's prompts (TaskPromptsFormat): each item is asked in a
// call of its own, the system prompt and one user message, its prompt.
// ReplyKey is for the tools that read the replies; ask saves each reply
// under its item's ID, unparsed.
type taskFile struct {
	Format       string     `json:"format"`
	Task         string     `json:"task"`
	Dataset      string     `json:"dataset"`
	System       string     `json:"system"`
	SystemSHA256 string     `json:"system_sha256"`
	ReplyKey     string     `json:"reply_key"`
	Items        []taskItem `json:"items"`
}

type taskItem struct {
	ID     string `json:"id"`
	Prompt string `json:"prompt"`
}

// routeReplies is a replies file of the routes (RouteRepliesFormat), with
// the members import_replies.py wrote before revision 3, in its order. ask
// writes the API route's, raw: the lists of what the importer refuses (extra,
// repeated, ambiguous, echoes_refused, unparsed) stay empty. Since revision 3
// the importer also writes the kit its replies answered ("kit"), the replies
// that answered other prompts ("answered_other_prompts") and each reply's
// "source" (kit-file, export or saved-page); an API reply answered the very
// prompt it was sent, with no kit, so ask writes none of these. The readers
// of ask's files (tasks.py, lexicon.py, align.py, ask_check.py) take a reply
// by the sha256 of the prompt it answered; relay.py serves only imported
// files, and refuses one with no "kit" member.
type routeReplies struct {
	Format        string            `json:"format"`
	Dataset       string            `json:"dataset"`
	SystemSHA256  string            `json:"system_sha256"`
	Route         string            `json:"route"`
	Pass          string            `json:"pass"`
	Annotator     routeAnnotator    `json:"annotator"`
	Replies       routeReplyMap     `json:"replies"`
	Missing       []string          `json:"missing"`
	Extra         []string          `json:"extra"`
	Repeated      []string          `json:"repeated"`
	Ambiguous     []json.RawMessage `json:"ambiguous"`
	EchoesRefused []json.RawMessage `json:"echoes_refused"`
	Unparsed      []json.RawMessage `json:"unparsed"`
}

type routeAnnotator struct {
	Name     string `json:"name"`
	Model    string `json:"model"`
	Provider string `json:"provider"`
}

// routeReply is one raw reply, bound to the prompt it answered.
type routeReply struct {
	Text         string `json:"text"`
	SHA256       string `json:"sha256"` // of Text
	Origin       string `json:"origin"`
	Model        string `json:"model"`         // the model the response reports
	PromptSHA256 string `json:"prompt_sha256"` // of the item's prompt
	Status       string `json:"status"`
}

// routeReplyMap is a replies file's replies by item ID, written in order,
// the task's, as the importer writes them in the order of the prompts.
type routeReplyMap struct {
	order []string
	byID  map[string]routeReply
}

func (m routeReplyMap) MarshalJSON() ([]byte, error) {
	var b bytes.Buffer
	b.WriteByte('{')
	for i, id := range m.order {
		k, err := plainJSON(id)
		if err != nil {
			return nil, err
		}
		v, err := plainJSON(m.byID[id])
		if err != nil {
			return nil, err
		}
		if i > 0 {
			b.WriteByte(',')
		}
		b.Write(k)
		b.WriteByte(':')
		b.Write(v)
	}
	b.WriteByte('}')
	return b.Bytes(), nil
}

func (m *routeReplyMap) UnmarshalJSON(b []byte) error { return json.Unmarshal(b, &m.byID) }

// plainJSON is v in JSON as Python's json.dump writes it with
// ensure_ascii=False: "<", ">" and "&" as they are, not escaped for HTML.
func plainJSON(v any) ([]byte, error) {
	var b bytes.Buffer
	enc := json.NewEncoder(&b)
	enc.SetEscapeHTML(false)
	if err := enc.Encode(v); err != nil {
		return nil, err
	}
	return bytes.TrimSuffix(b.Bytes(), []byte("\n")), nil
}

func sha256Hex(s string) string {
	h := sha256.Sum256([]byte(s))
	return hex.EncodeToString(h[:])
}

// ask sends a task's prompts to models through WAG's providers, one call per
// item, and saves the raw replies as the routes' replies files, so that the
// tools that read the package and Markdown routes' replies read the API's
// too (docs/llm.md, "Tasks of one prompt: wag-llm ask").
func ask(ctx context.Context, args []string) error {
	fs := flag.NewFlagSet("ask", flag.ExitOnError)
	specs, file := profilesFlags(fs)
	names := fs.String("profiles", "", "the profiles to ask, comma-separated (default: every profile given)")
	taskPath := fs.String("prompts", "", "the task's prompts: a JSON file of format "+TaskPromptsFormat)
	out := fs.String("out", "", "the folder of replies/ and calls.jsonl (created; run again, it asks only the items not answered)")
	limit := fs.Int("limit", 0, "ask only the first N items (0: all)")
	_ = fs.Parse(args)
	switch {
	case *taskPath == "" || *out == "":
		return fmt.Errorf("ask needs --prompts and --out")
	case fs.NArg() > 0:
		return fmt.Errorf("ask takes no argument (%q): give the task with --prompts", fs.Arg(0))
	case *limit < 0:
		return fmt.Errorf("--limit is a number of items (0: all), not %d", *limit)
	}
	t, err := readTask(*taskPath)
	if err != nil {
		return err
	}
	ps, err := llm.ProfilesFrom(*file, *specs)
	if err != nil {
		return err
	}
	if ps, err = pickProfiles(ps, *names); err != nil {
		return err
	}
	var clients []*llm.Client
	for _, p := range ps {
		if n := p.Notice(); n != "" {
			fmt.Fprintln(os.Stderr, "Note:", n)
		}
		c, err := llm.NewClient(p)
		if err != nil {
			return fmt.Errorf("profile %s: %v", p.Name, err)
		}
		clients = append(clients, c)
	}
	return askAll(ctx, t, clients, *out, *limit)
}

// readTask reads a task's prompts, and refuses, in one line, a file of
// another format, one whose system prompt does not have the sha256 it
// gives, and items with no ID, the same ID or no prompt.
func readTask(path string) (*taskFile, error) {
	b, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	if !utf8.Valid(b) {
		return nil, fmt.Errorf("%s is not valid UTF-8", path)
	}
	var t taskFile
	if err := json.Unmarshal(b, &t); err != nil {
		return nil, fmt.Errorf("%s: %v", path, err)
	}
	if t.Format != TaskPromptsFormat {
		return nil, fmt.Errorf("%s is not a task's prompts: its format is %q, not %s", path, t.Format, TaskPromptsFormat)
	}
	if h := sha256Hex(t.System); h != t.SystemSHA256 {
		return nil, fmt.Errorf("%s: its system prompt's sha256 is %s, not %q as the file gives", path, h, t.SystemSHA256)
	}
	if strings.TrimSpace(t.Task) == "" {
		return nil, fmt.Errorf("%s names no task", path)
	}
	seen := map[string]bool{}
	for i, it := range t.Items {
		switch {
		case strings.TrimSpace(it.ID) == "":
			return nil, fmt.Errorf("%s: item %d has no id", path, i+1)
		case seen[it.ID]:
			return nil, fmt.Errorf("%s: two items have the id %q", path, it.ID)
		case it.Prompt == "":
			return nil, fmt.Errorf("%s: item %q has no prompt", path, it.ID)
		}
		seen[it.ID] = true
	}
	return &t, nil
}

// pickProfiles is the profiles that --profiles names, in its order, or
// every profile if it names none.
func pickProfiles(ps []llm.Profile, names string) ([]llm.Profile, error) {
	var out []llm.Profile
	if strings.TrimSpace(names) == "" {
		out = ps
	} else {
		byName := map[string]llm.Profile{}
		for _, p := range ps {
			byName[p.Name] = p
		}
		seen := map[string]bool{}
		for _, n := range strings.Split(names, ",") {
			n = strings.TrimSpace(n)
			if n == "" || seen[n] {
				continue
			}
			p, ok := byName[n]
			if !ok {
				return nil, fmt.Errorf("no profile %q: give it with --model or --models", n)
			}
			seen[n] = true
			out = append(out, p)
		}
	}
	if len(out) == 0 {
		return nil, fmt.Errorf("ask needs a profile: --model SPEC or --models FILE")
	}
	return out, nil
}

// askAll asks each client in turn the task's items, in order, the first
// limit of them (0: all). Each profile's replies go to
// dir/replies/NAME.json, every attempt to dir/calls.jsonl, and the
// invocation's budget, with no limit (D046's default), to dir/budget.jsonl.
// Items a profile's replies file has answered are skipped, so a run
// continues; a replies file that answered other prompts is refused before
// anything is asked.
func askAll(ctx context.Context, t *taskFile, clients []*llm.Client, dir string, limit int) error {
	type job struct {
		c    *llm.Client
		path string
		file *routeReplies
	}
	var jobs []job
	files := map[string]string{}
	for _, c := range clients {
		p := c.Profile
		if p.System != "" {
			return fmt.Errorf("profile %s gives its own system prompt, which would replace the task's: ask sends the task's", p.Name)
		}
		name := annotate.FileName(p.Name)
		key := strings.ToLower(name) // one file on case-insensitive file systems
		if name == "" {
			return fmt.Errorf("profile %q has no usable file name", p.Name)
		}
		if other, ok := files[key]; ok {
			return fmt.Errorf("profiles %q and %q would share replies/%s.json: give them distinct names", other, p.Name, name)
		}
		files[key] = p.Name
		path := filepath.Join(dir, "replies", name+".json")
		r, err := openReplies(path, t, p)
		if err != nil {
			return err
		}
		jobs = append(jobs, job{c, path, r})
	}
	items := t.Items
	if limit > 0 && limit < len(items) {
		items = items[:limit]
	}
	if err := fsutil.MkdirAll(filepath.Join(dir, "replies"), 0o755); err != nil {
		return err
	}
	// No budget flags: no limit, D046's default. The invocation still counts
	// its calls and the usage reported, and records them.
	none := addBudgetFlags(flag.NewFlagSet("ask", flag.ContinueOnError))
	budget, err := none.budget()
	if err != nil {
		return err
	}
	for _, j := range jobs {
		j.c.Budget = budget
	}
	defer none.finish(os.Stderr, dir, "ask", budget, time.Now())
	for _, j := range jobs {
		if err := ctx.Err(); err != nil {
			return err
		}
		if err := askProfile(ctx, t, j.c, j.path, j.file, items, filepath.Join(dir, "calls.jsonl")); err != nil {
			return err
		}
	}
	return nil
}

// openReplies reads a profile's replies file to continue it, or starts one.
// A file of another route, task, dataset, system prompt or profile, or with
// a reply to a prompt the task does not have, is refused: its replies did
// not answer these prompts.
func openReplies(path string, t *taskFile, p llm.Profile) (*routeReplies, error) {
	who := routeAnnotator{Name: p.Name, Model: p.Model, Provider: p.Provider}
	b, err := os.ReadFile(path)
	if errors.Is(err, os.ErrNotExist) {
		return &routeReplies{Format: RouteRepliesFormat, Dataset: t.Dataset, SystemSHA256: t.SystemSHA256, Route: "api", Pass: t.Task,
			Annotator: who, Replies: routeReplyMap{byID: map[string]routeReply{}}}, nil
	}
	if err != nil {
		return nil, err
	}
	var r routeReplies
	if err := json.Unmarshal(b, &r); err != nil {
		return nil, fmt.Errorf("%s cannot be read: %v", path, err)
	}
	switch {
	case r.Format != RouteRepliesFormat:
		return nil, fmt.Errorf("%s is not a replies file: its format is %q, not %s", path, r.Format, RouteRepliesFormat)
	case r.Route != "api" || r.Pass != t.Task || r.Dataset != t.Dataset || r.SystemSHA256 != t.SystemSHA256:
		return nil, fmt.Errorf("%s holds the replies of another route, task, dataset or system prompt (route %q, pass %q, dataset %q, system prompt sha256 %q): give another --out",
			path, r.Route, r.Pass, r.Dataset, r.SystemSHA256)
	case r.Annotator != who:
		return nil, fmt.Errorf("%s holds the replies of %q, model %q of provider %q, not those of %q, model %q of provider %q: give another --out",
			path, r.Annotator.Name, r.Annotator.Model, r.Annotator.Provider, who.Name, who.Model, who.Provider)
	}
	prompts := map[string]string{}
	for _, it := range t.Items {
		prompts[it.ID] = sha256Hex(it.Prompt)
	}
	ids := make([]string, 0, len(r.Replies.byID))
	for id := range r.Replies.byID {
		ids = append(ids, id)
	}
	sort.Strings(ids)
	for _, id := range ids {
		rep := r.Replies.byID[id]
		if h, ok := prompts[id]; !ok || rep.PromptSHA256 != h {
			return nil, fmt.Errorf("%s holds a reply to %q, which the task does not have with the prompt it answered: give another --out", path, id)
		}
		if rep.SHA256 != sha256Hex(rep.Text) {
			return nil, fmt.Errorf("%s: the reply to %q does not have the sha256 it gives", path, id)
		}
	}
	if r.Replies.byID == nil {
		r.Replies.byID = map[string]routeReply{}
	}
	return &r, nil
}

// write rewrites the replies file whole, through a temporary file, as
// import_replies.py writes it (json.dump, ensure_ascii=False, indent=1):
// the replies and the missing items in the task's order.
func (r *routeReplies) write(path string, t *taskFile) error {
	r.Replies.order, r.Missing = nil, []string{}
	for _, it := range t.Items {
		if _, ok := r.Replies.byID[it.ID]; ok {
			r.Replies.order = append(r.Replies.order, it.ID)
		} else {
			r.Missing = append(r.Missing, it.ID)
		}
	}
	r.Extra, r.Repeated = []string{}, []string{}
	r.Ambiguous, r.EchoesRefused, r.Unparsed = []json.RawMessage{}, []json.RawMessage{}, []json.RawMessage{}
	var b bytes.Buffer
	enc := json.NewEncoder(&b)
	enc.SetEscapeHTML(false)
	enc.SetIndent("", " ")
	if err := enc.Encode(r); err != nil {
		return err
	}
	return fsutil.WriteFile(path, bytes.TrimSuffix(b.Bytes(), []byte("\n")), 0o644)
}

// askProfile asks one profile the items not answered yet, in order, and
// prints how many it answered, failed and skipped. A call that fails after
// the client's retries leaves its item missing, and the next is asked. An
// error that will not pass (a refused key or model, a quota used up, a
// blocked or empty answer) stops the profile, with one line saying why. A
// line of calls.jsonl or a replies file that cannot be written stops the
// invocation.
func askProfile(ctx context.Context, t *taskFile, c *llm.Client, path string, r *routeReplies, items []taskItem, calls string) error {
	name := c.Profile.Name
	answered, failed, skipped := 0, 0, 0
	defer func() { fmt.Printf("%s: %d answered, %d failed, %d skipped\n", name, answered, failed, skipped) }()
	var logErr error // once a line of calls.jsonl could not be written, no attempt is sent
	gated := llm.WithGate(ctx, func() error { return logErr })
	for i, it := range items {
		if _, done := r.Replies.byID[it.ID]; done {
			skipped++
			continue
		}
		if err := ctx.Err(); err != nil {
			return err
		}
		req := c.Request(t.System, []llm.Message{{Role: "user", Content: it.Prompt}})
		resp, err := c.Complete(gated, req, func(a llm.Attempt) {
			if logErr == nil {
				logErr = logTaskCall(calls, t.Task, name, it.ID, a)
			}
		})
		if err == nil && !utf8.ValidString(resp.Text) {
			err = &llm.Error{Provider: c.Provider.Name(), Kind: llm.KindBadReply,
				Message: "the reply is not UTF-8, so it cannot be kept as text (calls.jsonl keeps it, in reply_base64)"}
		}
		if err == nil {
			r.Replies.byID[it.ID] = routeReply{Text: resp.Text, SHA256: sha256Hex(resp.Text), Origin: "api", Model: resp.Model,
				PromptSHA256: sha256Hex(it.Prompt), Status: "imported"}
			if werr := r.write(path, t); werr != nil {
				return fmt.Errorf("%s could not be written (%v): nothing more was asked", path, werr)
			}
			answered++
		}
		if logErr != nil {
			return fmt.Errorf("%s could not be written (%v): nothing more was asked", calls, logErr)
		}
		if err == nil {
			continue
		}
		if ctx.Err() != nil {
			return ctx.Err() // stopped: the item is still to ask
		}
		failed++
		if e := llm.AsError(c.Provider.Name(), err); !e.Retryable() && e.Kind != llm.KindBadReply {
			left := 0
			for _, x := range items[i+1:] {
				if _, done := r.Replies.byID[x.ID]; !done {
					left++
				}
			}
			fmt.Fprintf(os.Stderr, "%s: stopped at %s, with %d items not asked: %s\n", name, it.ID, left, stopReason(e))
			return nil
		}
	}
	return nil
}

// stopReason says why an error stops a profile, first in plain words if a
// quota is used up (the provider's own message is long, and says it last).
func stopReason(e *llm.Error) string {
	if e.Exhausted() {
		return fmt.Sprintf("quota used up: %s asks to wait %s before the next call; carry on after that (%v)", e.Provider, e.RetryAfter.Round(time.Minute), e)
	}
	return e.Error()
}

// logTaskCall appends an attempt to calls.jsonl, as an annotation run logs
// its calls (internal/annotate's logCall): a reply that is not UTF-8, which
// JSON cannot hold, is kept beside as it came.
func logTaskCall(path, task, profile, id string, a llm.Attempt) error {
	row := map[string]any{"format": TaskCallFormat, "task": task, "profile": profile, "id": id, "attempt": a}
	if a.Response != nil && !utf8.ValidString(a.Response.Text) {
		row["reply_base64"] = base64.StdEncoding.EncodeToString([]byte(a.Response.Text))
	}
	line, err := json.Marshal(row)
	if err != nil {
		// Not with what a call holds; if it were, the line says so.
		line, _ = json.Marshal(map[string]any{"format": TaskCallFormat, "task": task, "profile": profile, "id": id, "unrecorded": err.Error()})
	}
	return annotate.AppendLines(path, [][]byte{line})
}
