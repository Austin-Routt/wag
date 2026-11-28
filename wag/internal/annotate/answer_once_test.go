package annotate

import (
	"context"
	"encoding/json"
	"path/filepath"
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
