package server

import (
	"encoding/json"
	"path/filepath"
	"sync"
	"testing"
	"time"

	"github.com/yourorg/wag/internal/annotate"
	"github.com/yourorg/wag/internal/llm"
)

// The 2j check's W2, through the dashboard: a run made by wag-llm annotate
// --answer-once in the dashboard's data folder. "Annotate the next claim"
// (POST .../next) asks the run's next claim; a claim whose reply could not
// be used is not asked again, so the next step goes on to the claims after
// it, and once every claim has been asked the step says nothing is left.
func TestDashboardNextPassesOverAClaimAnAnswerOnceRunWillNotAskAgain(t *testing.T) {
	srv, ts := newTestServerWith(t)
	store := t.TempDir()
	if err := srv.SetStore(store); err != nil {
		t.Fatal(err)
	}
	ds, err := annotate.Builtin()
	if err != nil {
		t.Fatal(err)
	}
	d := ds[0]
	items := d.IDs()[1:4]
	bad := items[0]
	var mu sync.Mutex
	calls := map[string]int{}
	p := llm.Profile{Name: "solo", Provider: "mock", Params: llm.Params{Model: "m-solo"}}
	c := llm.WithProvider(p, &llm.Mock{Fn: func(req llm.Request) (*llm.Response, error) {
		m := claimRe.FindAllStringSubmatch(req.Messages[0].Content, -1)
		id := m[len(m)-1][1]
		mu.Lock()
		calls[id]++
		mu.Unlock()
		if id == bad {
			return &llm.Response{Text: "Scheme: practical reasoning.", Model: "m-solo"}, nil
		}
		b, _ := json.Marshal(d.Gold[id])
		return &llm.Response{Text: string(b), Model: "m-solo"}, nil
	}})
	c.Sleep = llm.NoWait
	srv.AddModel(c)
	if _, err := annotate.New(filepath.Join(store, "annotation", "cli_run"), d,
		annotate.Settings{Annotators: []llm.Profile{p}, Items: items, AnswerOnce: true}, nil); err != nil {
		t.Fatal(err)
	}
	wait := func() annotate.Status {
		for i := 0; i < 200; i++ {
			var s struct {
				Status annotate.Status `json:"status"`
			}
			do(t, ts, "GET", "/api/annotate/runs/cli_run", nil, &s)
			if s.Status.Busy == "" {
				return s.Status
			}
			time.Sleep(20 * time.Millisecond)
		}
		t.Fatal("the run does not finish")
		return annotate.Status{}
	}
	for step := 0; step < 3; step++ {
		if code := do(t, ts, "POST", "/api/annotate/runs/cli_run/next", map[string]any{}, nil); code != 200 {
			t.Fatalf("next #%d: HTTP %d", step+1, code)
		}
		st := wait()
		want := ""
		if step < 2 {
			want = items[step+1]
		}
		if st.NextItem != want {
			mu.Lock()
			t.Fatalf("after next #%d the next claim is %q, not %q (calls %v)", step+1, st.NextItem, want, calls)
		}
	}
	st := wait()
	mu.Lock()
	defer mu.Unlock()
	if st.Progress[0].Done != 2 || st.Progress[0].Failed != 1 || calls[bad] != 2 || calls[items[1]] != 1 || calls[items[2]] != 1 {
		t.Fatalf("after three steps: %+v, calls %v", st.Progress[0], calls)
	}
	if code := do(t, ts, "POST", "/api/annotate/runs/cli_run/next", map[string]any{}, nil); code != 409 {
		t.Fatalf("a fourth step, with nothing left to ask: HTTP %d, not 409", code)
	}
}
