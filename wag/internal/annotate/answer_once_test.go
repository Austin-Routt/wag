package annotate

import (
	"context"
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"sync"
	"testing"

	"github.com/yourorg/wag/internal/llm"
)

// A run made with AnswerOnce never asks again a claim its model has replied
// to, whether the reply could be used or not: a continued run asks only the
// claims never asked and those asked with no reply (the EthiX protocol's
// rule, each claim answered once; its 2j, cases A1-A5). Without the setting a
// continued run asks again every claim not done, as before.

// outcome is how the scripted model answers a claim's nth call (1, 2, ...).
type outcome func(item string, n int) (*llm.Response, error)

func onceRun(t *testing.T, n int, answerOnce bool, how outcome) (*Run, []string, func() map[string]int, *llm.Client) {
	t.Helper()
	ds, err := Builtin()
	if err != nil {
		t.Fatal(err)
	}
	d := ds[0]
	items := d.IDs()[1 : 1+n]
	var mu sync.Mutex
	calls := map[string]int{}
	p := llm.Profile{Name: "solo", Provider: "mock", Params: llm.Params{Model: "m1"}}
	c := llm.WithProvider(p, &llm.Mock{Fn: func(req llm.Request) (*llm.Response, error) {
		id := lastClaim(req)
		mu.Lock()
		calls[id]++
		k := calls[id]
		mu.Unlock()
		if resp, err := how(id, k); resp != nil || err != nil {
			return resp, err
		}
		b, _ := json.Marshal(d.Gold[id])
		return &llm.Response{Text: string(b), Model: "m1"}, nil
	}})
	c.Sleep = llm.NoWait
	r, err := New(filepath.Join(t.TempDir(), "run"), d, Settings{Annotators: []llm.Profile{p}, Items: items, AnswerOnce: answerOnce},
		map[string]*llm.Client{"solo": c})
	if err != nil {
		t.Fatal(err)
	}
	return r, items, func() map[string]int {
		mu.Lock()
		defer mu.Unlock()
		out := map[string]int{}
		for k, v := range calls {
			out[k] = v
		}
		return out
	}, c
}

func unusable() (*llm.Response, error) {
	return &llm.Response{Text: "Scheme: practical reasoning. Premises: the goal, the means.", Model: "m1"}, nil
}

func empty() (*llm.Response, error) { // a reply without text: it stops the annotator
	return &llm.Response{Model: "m1"}, &llm.Error{Provider: "mock", Kind: llm.KindEmpty, Message: "no text"}
}

func down() (*llm.Response, error) { // no response: retried, then the claim fails and the annotator goes on
	return nil, &llm.Error{Provider: "mock", Kind: llm.KindServer, Message: "service down"}
}

func annotateTwice(t *testing.T, r *Run) {
	t.Helper()
	for i := 0; i < 2; i++ {
		if err := r.Annotate(context.Background(), nil); err != nil {
			t.Fatal(err)
		}
	}
}

// A1: an unusable reply (sent back once, unusable again) is not asked again.
func TestAnswerOnceDoesNotAskAgainAnUnusableReply(t *testing.T) {
	for _, once := range []bool{true, false} {
		var bad string
		r, items, calls, _ := onceRun(t, 4, once, func(id string, n int) (*llm.Response, error) {
			if id == bad {
				return unusable()
			}
			return nil, nil
		})
		bad = items[1]
		annotateTwice(t, r)
		want := 4 // asked again on the second pass, and sent back once each time
		if once {
			want = 2
		}
		if got := calls()[bad]; got != want {
			t.Fatalf("answer once %v: the unusable claim was called %d times, not %d", once, got, want)
		}
		if p := r.Status().Progress[0]; p.Done != 3 || p.Failed != 1 {
			t.Fatalf("answer once %v: progress %+v", once, p)
		}
		if v, err := r.Item(bad); err != nil || v.Failures["solo"] == "" || v.Failures["solo"] == notFinished {
			t.Fatalf("answer once %v: the claim's failure is not the reply's: %v %+v", once, err, v)
		}
	}
}

// A2: a claim with no reply (the service down for its first four tries) is
// asked again, and answered.
func TestAnswerOnceAsksAgainAClaimWithNoReply(t *testing.T) {
	var off string
	r, items, calls, _ := onceRun(t, 4, true, func(id string, n int) (*llm.Response, error) {
		if id == off && n <= 4 {
			return down()
		}
		return nil, nil
	})
	off = items[2]
	annotateTwice(t, r)
	if got := calls()[off]; got != 5 {
		t.Fatalf("the claim with no reply was called %d times, not 4 and once more", got)
	}
	if p := r.Status().Progress[0]; p.Done != 4 || p.Failed != 0 {
		t.Fatalf("progress %+v", p)
	}
}

// A3: an empty answer stops the annotator at its claim. Continued, an
// answer-once run skips it and finishes; without the setting it stops at it
// again, and the claims after it are never asked.
func TestAnswerOnceAnEmptyAnswerDoesNotStopEveryContinuation(t *testing.T) {
	for _, once := range []bool{true, false} {
		var blank string
		r, items, calls, _ := onceRun(t, 4, once, func(id string, n int) (*llm.Response, error) {
			if id == blank {
				return empty()
			}
			return nil, nil
		})
		blank = items[1]
		if err := r.Annotate(context.Background(), nil); err != nil {
			t.Fatal(err)
		}
		if got := calls(); got[items[2]] != 0 || got[items[3]] != 0 {
			t.Fatalf("answer once %v: the first pass did not stop at the empty answer: %v", once, got)
		}
		if err := r.Annotate(context.Background(), nil); err != nil {
			t.Fatal(err)
		}
		got := calls()
		if once && (got[blank] != 1 || got[items[2]] != 1 || got[items[3]] != 1 || r.Status().Progress[0].Done != 3) {
			t.Fatalf("answer once: the continuation did not skip the empty answer and finish: %v %+v", got, r.Status().Progress[0])
		}
		if !once && (got[blank] != 2 || got[items[2]] != 0 || got[items[3]] != 0) {
			t.Fatalf("without the setting the continuation stops at the empty answer again: %v", got)
		}
	}
}

// A4: three unusable replies spread over the first pass, each followed by a
// good one, and a claim with no reply at the end. Continued, an answer-once
// run asks none of the three and reaches the last; without the setting the
// three, asked again, come in a row and stop it first.
func TestAnswerOnceSpreadFailuresDoNotStopAContinuation(t *testing.T) {
	for _, once := range []bool{true, false} {
		bad := map[string]bool{}
		var off string
		r, items, calls, _ := onceRun(t, 8, once, func(id string, n int) (*llm.Response, error) {
			if bad[id] {
				return unusable()
			}
			if id == off && n <= 4 {
				return down()
			}
			return nil, nil
		})
		bad[items[1]], bad[items[3]], bad[items[5]] = true, true, true
		off = items[7]
		annotateTwice(t, r)
		got := calls()
		if once && (got[items[1]] != 2 || got[off] != 5 || r.Status().Progress[0].Done != 5) {
			t.Fatalf("answer once: %v %+v", got, r.Status().Progress[0])
		}
		if !once && (got[items[1]] != 4 || got[off] != 4) {
			t.Fatalf("without the setting the three, asked again in a row, stop the continuation before the last: %v", got)
		}
	}
}

// A5: the replies are read back from calls.jsonl when the run is reopened.
func TestAnswerOnceReadsItsRepliesBackWhenReopened(t *testing.T) {
	var bad string
	r, items, calls, c := onceRun(t, 4, true, func(id string, n int) (*llm.Response, error) {
		if id == bad {
			return unusable()
		}
		return nil, nil
	})
	bad = items[0]
	if err := r.Annotate(context.Background(), nil); err != nil {
		t.Fatal(err)
	}
	again, err := Open(r.Dir, func(string, string) (*Dataset, error) { return r.Dataset, nil })
	if err != nil {
		t.Fatal(err)
	}
	if !again.Settings.AnswerOnce {
		t.Fatal("the setting was not saved with the run")
	}
	if err := again.Attach("solo", c); err != nil {
		t.Fatal(err)
	}
	if err := again.Annotate(context.Background(), nil); err != nil {
		t.Fatal(err)
	}
	if got := calls()[bad]; got != 2 {
		t.Fatalf("reopened, the run asked the replied claim again: %d calls", got)
	}
}

// The 2j check's W3: the run is stopped during a claim's repair (after an
// unusable first reply). An answer-once run does not ask the claim again,
// and records it as failed when the pass ends, so that its progress reaches
// its total, run.json names it and the report counts it. A program that
// ended before writing the failure leaves it to the run's next opening,
// which records it and writes it at the next start. Without the setting
// the claim is asked again.
func TestAnswerOnceAStopDuringARepairIsRecordedAsFailed(t *testing.T) {
	for _, once := range []bool{true, false} {
		var stopped string
		var r *Run
		rr, items, calls, c := onceRun(t, 4, once, func(id string, n int) (*llm.Response, error) {
			switch {
			case id == stopped && n == 1:
				return unusable()
			case id == stopped && n == 2: // the repair: the run is stopped while it is under way
				r.Stop()
				return nil, &llm.Error{Provider: "mock", Kind: llm.KindServer, Message: "the run was stopped"}
			}
			return nil, nil
		})
		r, stopped = rr, items[1]
		if err := r.Annotate(context.Background(), nil); !errors.Is(err, context.Canceled) {
			t.Fatalf("answer once %v: the stopped pass returned %v", once, err)
		}
		failed := 0
		if once {
			failed = 1
		}
		if p := r.Status().Progress[0]; p.Done != 1 || p.Failed != failed || calls()[stopped] != 2 {
			t.Fatalf("answer once %v: after the stop: %+v, calls %v", once, p, calls())
		}
		if err := r.Annotate(context.Background(), nil); err != nil {
			t.Fatal(err)
		}
		p, got := r.Status().Progress[0], calls()[stopped]
		if !once {
			if p.Done != 4 || p.Failed != 0 || got != 3 {
				t.Fatalf("without the setting the stopped claim is asked again: %+v, %d calls", p, got)
			}
			continue
		}
		if p.Done != 3 || p.Failed != 1 || got != 2 {
			t.Fatalf("answer once: the stopped claim is not counted as failed, or was asked again: %+v, %d calls", p, got)
		}
		if v, err := r.Item(stopped); err != nil || v.Failures["solo"] != notFinished {
			t.Fatalf("answer once: the claim's failure: %v %+v", err, v)
		}
		rep, err := r.Report()
		if err != nil || rep.Annotators[0].Failed != 1 {
			t.Fatalf("answer once: the report does not count it: %v %+v", err, rep.Annotators)
		}
		if f := savedFailures(t, r.Dir); f[stopped] != notFinished {
			t.Fatalf("answer once: run.json does not name it: %v", f)
		}
		// The program ended before writing the failure: run.json without it.
		setSavedFailures(t, r.Dir, map[string]string{})
		again, err := Open(r.Dir, func(string, string) (*Dataset, error) { return r.Dataset, nil })
		if err != nil {
			t.Fatal(err)
		}
		if p := again.Status().Progress[0]; p.Done != 3 || p.Failed != 1 || !slices.Contains(again.Status().Unsaved, "run.json (progress and failures)") {
			t.Fatalf("answer once: reopened without the written failure: %+v, unsaved %v", p, again.Status().Unsaved)
		}
		if err := again.Attach("solo", c); err != nil {
			t.Fatal(err)
		}
		if err := again.Annotate(context.Background(), nil); err != nil || calls()[stopped] != 2 {
			t.Fatalf("answer once: reopened and continued, the claim was asked again: %v, %d calls", err, calls()[stopped])
		}
		if f := savedFailures(t, r.Dir); f[stopped] != notFinished {
			t.Fatalf("answer once: the next start did not write the failure: %v", f)
		}
	}
}

// savedFailures is run.json's failures of the annotator solo.
func savedFailures(t *testing.T, dir string) map[string]string {
	t.Helper()
	var f struct {
		Failures map[string]map[string]string `json:"failures"`
	}
	b, err := os.ReadFile(filepath.Join(dir, "run.json"))
	if err != nil || json.Unmarshal(b, &f) != nil {
		t.Fatalf("run.json: %v", err)
	}
	return f.Failures["solo"]
}

// setSavedFailures replaces run.json's failures of the annotator solo.
func setSavedFailures(t *testing.T, dir string, failures map[string]string) {
	t.Helper()
	p := filepath.Join(dir, "run.json")
	b, err := os.ReadFile(p)
	if err != nil {
		t.Fatal(err)
	}
	var f map[string]any
	if err := json.Unmarshal(b, &f); err != nil {
		t.Fatal(err)
	}
	f["failures"] = map[string]any{"solo": failures}
	if b, err = json.MarshalIndent(f, "", "  "); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(p, b, 0o644); err != nil {
		t.Fatal(err)
	}
}

// The 2j check's W2: the dashboard's next claim (Status().NextItem) passes
// over a claim an answer-once run will not ask again, so stepping reaches
// the claims after it, and once every claim has been asked nothing is next.
// Without the setting the failed claim stays next: it is asked again.
func TestAnswerOnceTheNextClaimPassesOverARepliedClaim(t *testing.T) {
	for _, once := range []bool{true, false} {
		var bad string
		r, items, calls, _ := onceRun(t, 3, once, func(id string, n int) (*llm.Response, error) {
			if id == bad {
				return unusable()
			}
			return nil, nil
		})
		bad = items[0]
		var steps []string
		for i := 0; i < 3; i++ {
			next := r.Status().NextItem
			if next == "" {
				break
			}
			steps = append(steps, next)
			if err := r.Annotate(context.Background(), []string{next}); err != nil {
				t.Fatal(err)
			}
		}
		final := r.Status().NextItem
		if once && (strings.Join(steps, " ") != strings.Join(items, " ") || final != "" || calls()[bad] != 2) {
			t.Fatalf("answer once: steps %v, then next %q, calls %v", steps, final, calls())
		}
		if !once && (strings.Join(steps, " ") != strings.Join([]string{bad, bad, bad}, " ") || final != bad) {
			t.Fatalf("without the setting the failed claim stays next: steps %v, then next %q", steps, final)
		}
	}
}

// The 2j check's N1: a reviewer may be one of the annotators (here c), and
// its reply to a claim is not the annotator's. Annotator c, which got no
// reply for the claim, is asked it again: in the same process (logCall
// keeps the reviewer's calls out) and when the run is reopened (readReplied
// does).
func TestAnswerOnceAReviewersReplyIsNotTheAnnotators(t *testing.T) {
	for _, reopen := range []bool{false, true} {
		ds, err := Builtin()
		if err != nil {
			t.Fatal(err)
		}
		d := ds[0]
		items := d.IDs()[1:3]
		x := items[0]
		var mu sync.Mutex
		asked := map[string]int{}
		count := func(k string) int {
			mu.Lock()
			defer mu.Unlock()
			return asked[k]
		}
		mk := func(name string) *llm.Client {
			p := llm.Profile{Name: name, Provider: "mock", Params: llm.Params{Model: "m"}}
			c := llm.WithProvider(p, &llm.Mock{Fn: func(req llm.Request) (*llm.Response, error) {
				if strings.Contains(req.System, "You review") {
					return &llm.Response{Text: `{"fields": {"scheme": {"choice": "A"}}, "confidence": 0.5}`, Model: "m"}, nil
				}
				id := lastClaim(req)
				mu.Lock()
				asked[name+" "+id]++
				k := asked[name+" "+id]
				mu.Unlock()
				if name == "c" && id == x && k <= 4 { // c gets no reply for x in the first pass
					return down()
				}
				b, _ := json.Marshal(d.Gold[id])
				return &llm.Response{Text: string(b), Model: "m"}, nil
			}})
			c.Sleep = llm.NoWait
			return c
		}
		clients := map[string]*llm.Client{"a": mk("a"), "b": mk("b"), "c": mk("c")}
		rev := clients["c"].Profile
		r, err := New(filepath.Join(t.TempDir(), "run"), d, Settings{Annotators: []llm.Profile{clients["a"].Profile, clients["b"].Profile,
			clients["c"].Profile}, Reviewer: &rev, Items: items, AnswerOnce: true}, clients)
		if err != nil {
			t.Fatal(err)
		}
		if err := r.Annotate(context.Background(), nil); err != nil {
			t.Fatal(err)
		}
		if err := r.Review(context.Background(), nil, false); err != nil {
			t.Fatal(err)
		}
		if !reviewerReplied(t, r.Dir, "c", x) {
			t.Fatalf("reopen %v: the test needs the reviewer c's reply to %s in calls.jsonl", reopen, x)
		}
		run := r
		if reopen {
			if run, err = Open(r.Dir, func(string, string) (*Dataset, error) { return d, nil }); err != nil {
				t.Fatal(err)
			}
			for n, c := range clients {
				if err := run.Attach(n, c); err != nil {
					t.Fatal(err)
				}
			}
		}
		before := count("c " + x)
		if err := run.Annotate(context.Background(), nil); err != nil {
			t.Fatal(err)
		}
		if got := count("c " + x); got != before+1 {
			t.Fatalf("reopen %v: annotator c was asked %s %d times more, not once: only the reviewer c replied to it", reopen, x, got-before)
		}
	}
}

// reviewerReplied says whether calls.jsonl holds a reviewer's call line for
// the claim with a response.
func reviewerReplied(t *testing.T, dir, name, item string) bool {
	t.Helper()
	b, err := os.ReadFile(filepath.Join(dir, "calls.jsonl"))
	if err != nil {
		t.Fatal(err)
	}
	for _, line := range strings.Split(string(b), "\n") {
		var row struct {
			Role, Name, Item string
			Call             struct {
				Response json.RawMessage `json:"response"`
			} `json:"call"`
		}
		if json.Unmarshal([]byte(line), &row) == nil && row.Role == "reviewer" && row.Name == name && row.Item == item &&
			len(row.Call.Response) > 0 && string(row.Call.Response) != "null" {
			return true
		}
	}
	return false
}
