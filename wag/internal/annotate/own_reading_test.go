package annotate

import (
	"bufio"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"sync"
	"testing"

	"github.com/yourorg/wag/internal/llm"
)

// The reviewer's own reading (change 3; the review of revision 2, B; Huang et
// al. 2024): before it sees the passes, the reviewer reads each claim it will
// review as an annotator would (the first-pass prompt, with the annotator's
// system prompt, sent by its own client); the reading is stored in
// review/own-NAME.json, never votes, and the review prompt shows it before
// the passes' records.

// ownHeader is the line the review prompt puts before the reviewer's own
// reading.
const ownHeader = "Your own reading of this claim, written before you saw the passes:"

// reviewer is a scripted reviewer: to the annotator's system prompt (its own
// reading) it answers with ownReply, to the reviewer's with reviewReply; it
// keeps every request in order.
type reviewer struct {
	d           *Dataset
	mu          sync.Mutex
	asked       []llm.Request
	ownReply    func(id string) (string, error)
	reviewReply func(id string) (string, error)
}

func (s *reviewer) provider() *llm.Mock {
	return &llm.Mock{Fn: func(req llm.Request) (*llm.Response, error) {
		s.mu.Lock()
		s.asked = append(s.asked, req)
		s.mu.Unlock()
		id := lastClaim(req)
		var text string
		var err error
		if req.System == s.d.AnnotatorSystem() {
			text, err = s.ownReply(id)
		} else {
			text, err = s.reviewReply(id)
		}
		if err != nil {
			return nil, err
		}
		return &llm.Response{Text: text, Model: "m3"}, nil
	}}
}

// requests lists what the reviewer was asked, in order: "own " or "review "
// and the claim.
func (s *reviewer) requests() []string {
	s.mu.Lock()
	defer s.mu.Unlock()
	var out []string
	for _, req := range s.asked {
		kind := "review "
		if req.System == s.d.AnnotatorSystem() {
			kind = "own "
		}
		out = append(out, kind+lastClaim(req))
	}
	return out
}

// ownOf is the reviewer's own reading of a claim in these tests: the gold
// record, its notes saying whose it is.
func ownOf(t *testing.T, d *Dataset, id string) string {
	a := oracle(t, d, id)
	a["notes"].(map[string]any)["text"] = "The reviewer's own reading of " + id + "."
	b, _ := json.Marshal(a)
	return string(b)
}

const fixtureReview = `{"fields":{"role":{"choice":"A","why":"fixture"}},"needs_human":false}`

// ownRun is a run whose reviewer reads first: annotators a (the gold) and b
// (the gold with another role on the second claim), on the built-in
// dataset's first three claims (review D's probe: their records pass Go's
// checks, so only the second claim is routed to review), both annotated; and
// its scripted reviewer.
func ownRun(t *testing.T, dir string) (*Run, *reviewer, []string) {
	t.Helper()
	ds, err := Builtin()
	if err != nil {
		t.Fatal(err)
	}
	d := ds[0]
	items := d.IDs()[:3]
	changed := items[1]
	answer := func(change bool) *llm.Mock {
		return &llm.Mock{Fn: func(req llm.Request) (*llm.Response, error) {
			id := lastClaim(req)
			a := oracle(t, d, id)
			if change && id == changed {
				a["role"] = map[string]any{"kind": "undercutter", "polarity": "against"}
			}
			b, _ := json.Marshal(a)
			return &llm.Response{Text: string(b)}, nil
		}}
	}
	rv := &reviewer{d: d, ownReply: func(id string) (string, error) { return ownOf(t, d, id), nil },
		reviewReply: func(string) (string, error) { return fixtureReview, nil }}
	pa := llm.Profile{Name: "a", Provider: "mock", Params: llm.Params{Model: "m1"}}
	pb := llm.Profile{Name: "b", Provider: "mock", Params: llm.Params{Model: "m2"}}
	pr := llm.Profile{Name: "judge", Provider: "mock", Params: llm.Params{Model: "m3"}}
	judge := llm.WithProvider(pr, rv.provider())
	judge.Sleep = llm.NoWait
	r, err := New(dir, d, Settings{Annotators: []llm.Profile{pa, pb}, Reviewer: &pr, Items: items, IndependentFirstPass: true, OwnReading: true},
		map[string]*llm.Client{"a": llm.WithProvider(pa, answer(false)), "b": llm.WithProvider(pb, answer(true)), "judge": judge})
	if err != nil {
		t.Fatal(err)
	}
	if err := r.Annotate(context.Background(), nil); err != nil {
		t.Fatal(err)
	}
	return r, rv, items
}

// reopen opens the run in its folder again, with the scripted reviewer's
// client attached.
func reopen(t *testing.T, r *Run, rv *reviewer) *Run {
	t.Helper()
	again, err := Open(r.Dir, func(string, string) (*Dataset, error) { return r.Dataset, nil })
	if err != nil {
		t.Fatal(err)
	}
	c := llm.WithProvider(*r.Settings.Reviewer, rv.provider())
	c.Sleep = llm.NoWait
	if err := again.Attach("judge", c); err != nil {
		t.Fatal(err)
	}
	return again
}

// ownFile reads review/own-judge.json: its format and its readings.
func ownFile(t *testing.T, r *Run) (int, map[string]Annotation) {
	t.Helper()
	b, err := os.ReadFile(filepath.Join(r.Dir, "review", "own-judge.json"))
	if err != nil {
		t.Fatal(err)
	}
	format, m, err := parseAnnotationFile(b)
	if err != nil {
		t.Fatal(err)
	}
	return format, m
}

// The API route: the reviewer reads the claim it will review first, with
// the annotator's system and the first-pass prompt; the review prompt shows
// that reading before the passes; the prompt exported beforehand
// (ReviewPromptsWith, the package route) is the request, own reading
// included (K28); the reading is stored and never votes.
func TestReviewerWritesItsOwnReadingFirst(t *testing.T) {
	r, rv, items := ownRun(t, filepath.Join(t.TempDir(), "run"))
	d, changed := r.Dataset, items[1]
	// What the package route exports before any own reading is in the run:
	// the reading comes from the reply to the request the run will send.
	var consulted []string
	system, prompts, err := r.ReviewPromptsWith(true, func(id, sys, prompt string) (string, error) {
		consulted = append(consulted, id)
		if ws, wp := r.OwnRequest(id); sys != ws || prompt != wp || sys != d.AnnotatorSystem() || prompt != d.FirstPassPrompt(d.Item(id)) {
			t.Errorf("%s: the own reading's request is not the annotator's system and the first-pass prompt", id)
		}
		return ownOf(t, d, id), nil
	})
	if err != nil {
		t.Fatal(err)
	}
	if len(prompts) != 1 || prompts[0].ID != changed || !slices.Equal(consulted, []string{changed}) {
		t.Fatalf("exported %+v for %v; want the one claim routed to review, %s", prompts, consulted, changed)
	}
	if err := r.Review(context.Background(), nil, true); err != nil {
		t.Fatal(err)
	}
	if got, want := rv.requests(), []string{"own " + changed, "review " + changed}; !slices.Equal(got, want) {
		t.Fatalf("the reviewer was asked %v, want %v", got, want)
	}
	own, review := rv.asked[0], rv.asked[1]
	if own.System != d.AnnotatorSystem() || len(own.Messages) != 1 || own.Messages[0].Content != d.FirstPassPrompt(d.Item(changed)) {
		t.Fatal("the own reading was not asked with the annotator's system and the first-pass prompt")
	}
	if review.System != system || system != d.ReviewerSystem() || len(review.Messages) != 1 || review.Messages[0].Content != prompts[0].Prompt {
		t.Fatal("the exported review prompt is not the reviewer's request, own reading included")
	}
	var reading Annotation
	if err := json.Unmarshal([]byte(ownOf(t, d, changed)), &reading); err != nil {
		t.Fatal(err)
	}
	shown, _ := json.MarshalIndent(reading, "", " ")
	text := review.Messages[0].Content
	at, first := strings.Index(text, ownHeader+"\n```json\n"+string(shown)+"\n```\n"), strings.Index(text, "Annotation A:")
	if at < 0 || first < 0 || at > first || strings.Index(text, "The claim:") > at {
		t.Fatalf("the review prompt does not show the own reading after the claim and before the passes:\n%s", text[max(0, len(text)-3000):])
	}
	// Stored as format-2 items, the reviewer's reading as it gave it.
	format, m := ownFile(t, r)
	if format != 2 || len(m) != 1 || m[changed] == nil || m[changed]["notes"].(map[string]any)["text"] != "The reviewer's own reading of "+changed+"." {
		t.Fatalf("review/own-judge.json: format %d, %v", format, m)
	}
	// It never votes: no annotator's file, no annotator in the report.
	if _, err := os.Stat(filepath.Join(r.Dir, "annotations", "judge.json")); !os.IsNotExist(err) {
		t.Fatalf("the reviewer's reading is an annotator's file: %v", err)
	}
	rep, err := r.Report()
	if err != nil {
		t.Fatal(err)
	}
	var names []string
	for _, a := range rep.Annotators {
		names = append(names, a.Name)
	}
	if !slices.Equal(names, []string{"a", "b"}) || rep.Reviewer == nil || rep.Reviewer.Reviewed != 1 || rep.Reviewer.Errors != 0 {
		t.Fatalf("report: annotators %v, reviewer %+v", names, rep.Reviewer)
	}
	// The review is read as before: its fields, nothing more asked of it.
	if rvw := r.reviews[changed]; rvw == nil || rvw.Error != "" || rvw.Fields["role"].Annotator == "" {
		t.Fatalf("the review: %+v", rvw)
	}
	// calls.jsonl: the own reading is the reviewer's call, marked, with no
	// letters; the review has its letters.
	lines := callLines(t, r)
	if len(lines) != 2 || lines[0]["role"] != "reviewer" || lines[0]["own_reading"] != true || lines[0]["letters"] != nil ||
		lines[1]["own_reading"] != nil || lines[1]["letters"] == nil {
		t.Fatalf("the reviewer's call lines: %v", lines)
	}
	// Every claim: the two others are read first, then reviewed.
	if _, all := r.ReviewPrompts(false); len(all) != 0 {
		t.Fatalf("exported without their own readings: %+v", all)
	}
	if _, _, err := r.ReviewPromptsWith(false, nil); err == nil || !strings.Contains(err.Error(), items[0]) || !strings.Contains(err.Error(), items[2]) {
		t.Fatalf("the claims without an own reading are not named: %v", err)
	}
	if err := r.Review(context.Background(), nil, false); err != nil {
		t.Fatal(err)
	}
	want := []string{"own " + changed, "review " + changed, "own " + items[0], "own " + items[2], "review " + items[0], "review " + items[2]}
	if got := rv.requests(); !slices.Equal(got, want) {
		t.Fatalf("the reviewer was asked %v, want %v", got, want)
	}
	if _, m := ownFile(t, r); len(m) != 3 {
		t.Fatalf("own readings of %d claims, want 3", len(m))
	}
}

// callLines reads the reviewer's lines of calls.jsonl, without the request.
func callLines(t *testing.T, r *Run) []map[string]any {
	t.Helper()
	f, err := os.Open(filepath.Join(r.Dir, "calls.jsonl"))
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	var out []map[string]any
	sc := bufio.NewScanner(f)
	sc.Buffer(make([]byte, 0, 1<<20), 64<<20)
	for sc.Scan() {
		var row map[string]any
		if err := json.Unmarshal(sc.Bytes(), &row); err != nil {
			t.Fatal(err)
		}
		if row["role"] == "reviewer" {
			delete(row, "call")
			out = append(out, row)
		}
	}
	return out
}

// A run continued after its review failed keeps the own reading it wrote:
// the reviewer is not asked it again, and the review shows the stored one.
func TestAnOwnReadingSurvivesAReopen(t *testing.T) {
	r, rv, items := ownRun(t, filepath.Join(t.TempDir(), "run"))
	changed := items[1]
	rv.reviewReply = func(string) (string, error) {
		return "", &llm.Error{Provider: "mock", Kind: llm.KindAuth, Message: "the key is refused"}
	}
	if err := r.Review(context.Background(), nil, true); err == nil {
		t.Fatal("a refused key did not stop the review")
	}
	if _, m := ownFile(t, r); m[changed] == nil {
		t.Fatal("the own reading was not written before the review")
	}
	rv.reviewReply = func(string) (string, error) { return fixtureReview, nil }
	again := reopen(t, r, rv)
	if err := again.Review(context.Background(), nil, true); err != nil {
		t.Fatal(err)
	}
	if got, want := rv.requests(), []string{"own " + changed, "review " + changed, "review " + changed}; !slices.Equal(got, want) {
		t.Fatalf("the reviewer was asked %v, want %v", got, want)
	}
	if rv.asked[1].Messages[0].Content != rv.asked[2].Messages[0].Content || !strings.Contains(rv.asked[2].Messages[0].Content, ownHeader) {
		t.Fatal("the reopened run's review prompt is not the one it sent before, with the stored own reading")
	}
	if rvw := again.reviews[changed]; rvw == nil || rvw.Error != "" {
		t.Fatalf("the review: %+v", rvw)
	}
}

// An own reading that reached calls.jsonl when its file could not be written
// is taken from the log when the run is opened again, written at the next
// start, and not asked again.
func TestAnOwnReadingIsTakenFromTheLog(t *testing.T) {
	r, rv, items := ownRun(t, filepath.Join(t.TempDir(), "run"))
	changed := items[1]
	unblock := block(t, filepath.Join(r.Dir, "review", "own-judge.json.tmp"))
	if err := r.Review(context.Background(), nil, true); err == nil || !strings.Contains(err.Error(), "own-judge.json") {
		t.Fatalf("a write that failed is not reported: %v", err)
	}
	if got := rv.requests(); !slices.Equal(got, []string{"own " + changed}) {
		t.Fatalf("after the write failed, the reviewer was asked %v", got)
	}
	if st := r.Status(); st.WriteError == "" || !slices.Contains(st.Unsaved, "own readings of judge: "+changed) {
		t.Fatalf("status: %q %q", st.WriteError, st.Unsaved)
	}
	unblock()
	again := reopen(t, r, rv)
	if st := again.Status(); !slices.Contains(st.Unsaved, "own readings of judge: "+changed+" (taken from calls.jsonl)") {
		t.Fatalf("reopened: %q", st.Unsaved)
	}
	if err := again.Review(context.Background(), nil, true); err != nil {
		t.Fatal(err)
	}
	if got := rv.requests(); !slices.Equal(got, []string{"own " + changed, "review " + changed}) {
		t.Fatalf("the reviewer was asked %v", got)
	}
	if _, m := ownFile(t, again); m[changed] == nil {
		t.Fatal("the own reading taken from the log was not written")
	}
	if st := again.Status(); len(st.Unsaved) != 0 || st.WriteError != "" {
		t.Fatalf("status: %q %q", st.WriteError, st.Unsaved)
	}
}

// An own reading that cannot be used (prose, after it was sent back once)
// is not followed by a review without it: the claim's review fails, saying
// why, and the next review asks the reading again. Three such claims in a
// row stop the reviewer, as three unusable reviews do.
func TestNoReviewWithoutTheOwnReading(t *testing.T) {
	r, rv, items := ownRun(t, filepath.Join(t.TempDir(), "run"))
	changed := items[1]
	rv.ownReply = func(string) (string, error) { return "I would rather compare the passes first.", nil }
	if err := r.Review(context.Background(), nil, true); err != nil {
		t.Fatal(err)
	}
	if got := rv.requests(); !slices.Equal(got, []string{"own " + changed, "own " + changed}) {
		t.Fatalf("the reviewer was asked %v: its reading, sent back once, and no review", got)
	}
	rvw := r.reviews[changed]
	if rvw == nil || !strings.Contains(rvw.Error, "own reading") || rvw.Letters["A"] == "" {
		t.Fatalf("the claim's review: %+v", rvw)
	}
	rv.ownReply = func(id string) (string, error) { return ownOf(t, r.Dataset, id), nil }
	if err := r.Review(context.Background(), nil, true); err != nil {
		t.Fatal(err)
	}
	if got := rv.requests()[2:]; !slices.Equal(got, []string{"own " + changed, "review " + changed}) {
		t.Fatalf("the redone review asked %v", got)
	}
	if rvw := r.reviews[changed]; rvw == nil || rvw.Error != "" {
		t.Fatalf("the redone review: %+v", rvw)
	}
	// Three claims in a row whose readings cannot be used stop the reviewer.
	r2, rv2, _ := ownRun(t, filepath.Join(t.TempDir(), "run2"))
	rv2.ownReply = func(string) (string, error) { return "No.", nil }
	if err := r2.Review(context.Background(), nil, false); err == nil || !strings.Contains(err.Error(), "in a row") {
		t.Fatalf("three unusable readings in a row: %v", err)
	}
	if n := len(rv2.requests()); n != 6 {
		t.Fatalf("%d requests, want 6: three readings, each sent back once, and no review", n)
	}
}

// An empty reading, or one Go's record checks refuse, is a failed reading:
// the claim gets no review call, and its review says why (R3.1; the reviews
// of revision 3: B E3 and its native control 1, "the parser inserted the ID
// and the run issued the review call and recorded a completed decision" for
// a reading of {"instances": []}; A E4; verifier V2). The reading is not
// kept, nor taken from calls.jsonl when the run is opened again, and the
// next review asks it again.
func TestAnOwnReadingTheChecksRefuseIsAFailedReading(t *testing.T) {
	for name, tc := range map[string]struct {
		reply func(d *Dataset, id string) string
		want  string
	}{
		"an empty reading (B's native control 1)": {reply: func(*Dataset, string) string { return `{"instances":[]}` }, want: "empty"},
		"a reading the record checks refuse": {reply: func(d *Dataset, id string) string {
			a := oracle(t, d, id)
			a["instances"].([]any)[0].(map[string]any)["scheme"].(map[string]any)["fit"] = "perfect"
			b, _ := json.Marshal(a)
			return string(b)
		}, want: "perfect"},
	} {
		t.Run(name, func(t *testing.T) {
			r, rv, items := ownRun(t, filepath.Join(t.TempDir(), "run"))
			changed := items[1]
			rv.ownReply = func(id string) (string, error) { return tc.reply(r.Dataset, id), nil }
			if err := r.Review(context.Background(), nil, true); err != nil {
				t.Fatal(err)
			}
			if got := rv.requests(); !slices.Equal(got, []string{"own " + changed}) {
				t.Fatalf("the reviewer was asked %v: its reading, and no review", got)
			}
			rvw := r.reviews[changed]
			if r.own[changed] != nil || rvw == nil || !strings.Contains(rvw.Error, "own reading") || !strings.Contains(rvw.Error, tc.want) {
				t.Fatalf("the reading %v; the claim's review: %+v", r.own[changed], rvw)
			}
			if again := reopen(t, r, rv); again.own[changed] != nil {
				t.Fatalf("the refused reading was taken from calls.jsonl: %v", again.own[changed])
			}
			rv.ownReply = func(id string) (string, error) { return ownOf(t, r.Dataset, id), nil }
			if err := r.Review(context.Background(), nil, true); err != nil {
				t.Fatal(err)
			}
			if got := rv.requests()[1:]; !slices.Equal(got, []string{"own " + changed, "review " + changed}) {
				t.Fatalf("the redone review asked %v", got)
			}
			if rvw := r.reviews[changed]; rvw == nil || rvw.Error != "" {
				t.Fatalf("the redone review: %+v", rvw)
			}
		})
	}
}

// A reading whose file is lost is taken from calls.jsonl when the run is
// opened again, whether or not every review is done (R3.1; the reviews of
// revision 3, B's native control 2: once every review was done, the log
// was not read, "own recovered=false pending=[]", and KNOWN-ISSUES 16's "kept
// and recovered" did not hold; verifier V2). The next start writes it, asking
// nothing.
func TestALostOwnReadingIsRecoveredAfterEveryReview(t *testing.T) {
	r, rv, items := ownRun(t, filepath.Join(t.TempDir(), "run"))
	if err := r.Review(context.Background(), nil, false); err != nil {
		t.Fatal(err)
	}
	asked := len(rv.requests())
	if err := os.Remove(r.ownPath(r.Settings.Reviewer.Name)); err != nil {
		t.Fatal(err)
	}
	again := reopen(t, r, rv)
	var taken []string
	for _, id := range items {
		if again.own[id] == nil || again.reviews[id] == nil || again.reviews[id].Error != "" {
			t.Fatalf("%s: reading %v, review %+v", id, again.own[id], again.reviews[id])
		}
		taken = append(taken, id+" (taken from calls.jsonl)")
	}
	if st := again.Status(); !slices.Contains(st.Unsaved, "own readings of judge: "+strings.Join(taken, ", ")) {
		t.Fatalf("reopened: %q", st.Unsaved)
	}
	if err := again.Review(context.Background(), nil, false); err != nil {
		t.Fatal(err)
	}
	if _, m := ownFile(t, again); len(m) != len(items) || len(rv.requests()) != asked {
		t.Fatalf("own readings of %d claims written, %d requests after %d", len(m), len(rv.requests()), asked)
	}
}

// A run whose reviewer does not read first (one made before revision 3, or
// a diagnostic one) reviews as it did: no own reading, and the review prompt
// as before.
func TestAReviewWithoutOwnReadingIsAsBefore(t *testing.T) {
	ds, err := Builtin()
	if err != nil {
		t.Fatal(err)
	}
	d := ds[0]
	items := d.IDs()[:3]
	changed := items[1]
	r, asked := routedRun(t, d, items, func(id string) Annotation { return oracle(t, d, id) }, func(id string) Annotation {
		a := oracle(t, d, id)
		if id == changed {
			a["role"] = map[string]any{"kind": "undercutter", "polarity": "against"}
		}
		return a
	})
	if err := r.Review(context.Background(), nil, true); err != nil {
		t.Fatal(err)
	}
	if len(*asked) != 1 || (*asked)[0].System != d.ReviewerSystem() || strings.Contains((*asked)[0].Messages[0].Content, ownHeader) {
		t.Fatalf("a review without own reading: %d requests", len(*asked))
	}
	names, _ := r.annotationsOf(changed)
	byName := map[string]Annotation{}
	for _, n := range names {
		byName[n] = r.anns[n][changed]
	}
	var u strings.Builder
	fmt.Fprintf(&u, "The discussion:\n```json\n%s\n```\n\nThe claim:\n```json\n%s\n```\n", d.Discussion, d.Item(changed).Raw)
	for i, n := range names {
		b, _ := json.MarshalIndent(byName[n], "", " ")
		fmt.Fprintf(&u, "\nAnnotation %c:\n```json\n%s\n```\n", Letters[i], b)
	}
	if (*asked)[0].Messages[0].Content != u.String() {
		t.Fatal("the review prompt without an own reading is not revision 2's")
	}
	if _, err := os.Stat(filepath.Join(r.Dir, "review", "own-judge.json")); !os.IsNotExist(err) {
		t.Fatalf("own readings were written: %v", err)
	}
}

// The package route's export takes each own reading from the reply the
// run's own request would get: a claim whose reply is missing or cannot be
// read is named, with why; one the run holds a reading of is not looked up.
func TestReviewPromptsWithOwnReplies(t *testing.T) {
	r, _, items := ownRun(t, filepath.Join(t.TempDir(), "run"))
	_, had, err := r.ReviewPromptsWith(false, func(id, _, _ string) (string, error) {
		switch id {
		case items[0]:
			return "", fmt.Errorf("no reply for %s", id)
		case items[1]:
			return `{"kialo_claim_id": "` + items[1] + `", "scheme": "sign"}`, nil
		}
		return ownOf(t, r.Dataset, id), nil
	})
	if err == nil || !strings.Contains(err.Error(), "no reply for "+items[0]) || !strings.Contains(err.Error(), items[1]+": ") ||
		!strings.Contains(err.Error(), "no instances") || strings.Contains(err.Error(), items[2]+":") {
		t.Fatalf("the claims whose reading cannot be had: %v", err)
	}
	// The prompts of the claim whose reading is had come with the error, which lists the others (F16 of the
	// run-through of revision 3.1: the export writes them, and leaves the others out).
	var missing *OwnReadingsMissing
	if !errors.As(err, &missing) || len(missing.Claims) != 2 || missing.Claims[0].ID != items[0] || missing.Claims[1].ID != items[1] ||
		len(had) != 1 || had[0].ID != items[2] {
		t.Fatalf("left out %+v; had %d prompts", missing, len(had))
	}
	if err := r.Review(context.Background(), []string{items[1]}, true); err != nil {
		t.Fatal(err)
	}
	var asked []string
	_, ps, err := r.ReviewPromptsWith(false, func(id, _, _ string) (string, error) {
		asked = append(asked, id)
		return ownOf(t, r.Dataset, id), nil
	})
	if err != nil || len(ps) != 2 || !slices.Equal(asked, []string{items[0], items[2]}) {
		t.Fatalf("%v: %d prompts; looked up %v, want the two claims the run holds no reading of", err, len(ps), asked)
	}
	for _, p := range ps {
		if !strings.Contains(p.Prompt, ownHeader) {
			t.Fatalf("%s: no own reading in the prompt", p.ID)
		}
	}
}

// The review reply keeps its format (C3), but for one field decision more
// that the reviewer may give: narrative_form, change 3's narrative form, which
// converge.py votes on as its seventh field (worker B), so that a contested
// form is settled by a field choice and not only by an adjudicated record.
// The reviewer's system prompt asks for the reply in revision 2's words but
// for that field (the rest pinned by revision 2's sha256), and readReview
// reads a decision on it, with its annotator, as it reads a reply without
// it: no field is required.
func TestTheReviewReplyKeepsItsFormat(t *testing.T) {
	ds, err := Builtin()
	if err != nil {
		t.Fatal(err)
	}
	s := ds[0].ReviewerSystem()
	i, j := strings.Index(s, "Answer with exactly one JSON object"), strings.Index(s, "# Guidelines")
	if i < 0 || j < i {
		t.Fatal("the reviewer's system prompt gives no reply format")
	}
	block := s[i:j]
	added := []string{`, "narrative_form": {…}`,
		`, "instances" how the claim is divided into inferences, and "narrative_form" the item's narrative form (story, anecdote, example or none), where the annotations give one.`}
	for _, a := range added {
		if strings.Count(block, a) != 1 {
			t.Fatalf("the reply format does not ask for the narrative form (%q):\n%s", a, block)
		}
	}
	old := strings.Replace(block, added[0], "", 1)
	old = strings.Replace(old, added[1], `, and "instances" how the claim is divided into inferences.`, 1)
	h := sha256.Sum256([]byte(old))
	if got := hex.EncodeToString(h[:]); got != "fd67d4e78d055002bbd11ee3ea7372feb15fa0949a02055cdb21748502429208" {
		t.Fatalf("the reply format changed beyond the narrative form (sha256 %s):\n%s", got, old)
	}
	for reply, want := range map[string]string{
		`{"fields": {"narrative_form": {"choice": "B", "why": "it tells what happened to one family"}, "role": {"choice": "A"}}}`: "b",
		`{"fields": {"role": {"choice": "A", "why": "revision 2's reply, without it"}}, "confidence": 0.7}`:                       "",
	} {
		rv := &Review{Item: "13292.7", Reviewer: "judge", Letters: map[string]string{"A": "a", "B": "b"}}
		if err := readReview(rv, reply); err != nil {
			t.Fatalf("%s: %v", reply, err)
		}
		if rv.Fields["narrative_form"].Annotator != want || rv.Fields["role"].Annotator != "a" {
			t.Fatalf("%s: read as %+v", reply, rv.Fields)
		}
	}
}
