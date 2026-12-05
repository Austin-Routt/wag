package annotate

import (
	"context"
	"encoding/json"
	"path/filepath"
	"testing"

	"github.com/yourorg/wag/internal/llm"
)

// The exported review prompts are the very requests the API's reviewer gets:
// the same claims, system prompt, prompt and letters (docs/kialo-protocol.md, K28).
func TestReviewPromptsAreTheReviewersRequests(t *testing.T) {
	ds, err := Builtin()
	if err != nil {
		t.Fatal(err)
	}
	d := ds[0]
	items := d.IDs()[1:4]
	changed := items[1]
	pa := llm.Profile{Name: "a", Provider: "mock", Params: llm.Params{Model: "m1"}}
	pb := llm.Profile{Name: "b", Provider: "mock", Params: llm.Params{Model: "m2"}}
	pr := llm.Profile{Name: "judge", Provider: "mock", Params: llm.Params{Model: "m3"}}
	copier := func(change bool) *llm.Mock {
		return &llm.Mock{Fn: func(req llm.Request) (*llm.Response, error) {
			id := lastClaim(req)
			var a map[string]any
			b, _ := json.Marshal(d.Gold[id])
			_ = json.Unmarshal(b, &a)
			if change && id == changed {
				a["role"] = map[string]any{"kind": "undercutter", "polarity": "against"}
			}
			out, _ := json.Marshal(a)
			return &llm.Response{Text: string(out)}, nil
		}}
	}
	var asked []llm.Request
	judge := &llm.Mock{Fn: func(req llm.Request) (*llm.Response, error) {
		asked = append(asked, req)
		return &llm.Response{Text: `{"fields":{"role":{"choice":"A","why":"fixture"}},"needs_human":false}`}, nil
	}}
	dir := filepath.Join(t.TempDir(), "run")
	r, err := New(dir, d, Settings{Annotators: []llm.Profile{pa, pb}, Reviewer: &pr, Items: items},
		map[string]*llm.Client{"a": llm.WithProvider(pa, copier(false)), "b": llm.WithProvider(pb, copier(true)), "judge": llm.WithProvider(pr, judge)})
	if err != nil {
		t.Fatal(err)
	}
	if err = r.Annotate(context.Background(), nil); err != nil {
		t.Fatal(err)
	}
	system, prompts := r.ReviewPrompts(true)
	if len(prompts) != 1 || prompts[0].ID != changed {
		t.Fatalf("want the one claim the annotators differ on (%s), got %+v", changed, prompts)
	}
	if err = r.Review(context.Background(), nil, true); err != nil {
		t.Fatal(err)
	}
	if len(asked) != 1 {
		t.Fatalf("the reviewer was asked %d times, want 1", len(asked))
	}
	if asked[0].System != system || len(asked[0].Messages) != 1 || asked[0].Messages[0].Content != prompts[0].Prompt {
		t.Fatalf("the exported prompt is not the reviewer's request")
	}
	if prompts[0].Letters["A"] == "" || prompts[0].Letters["B"] == "" || prompts[0].Letters["A"] == prompts[0].Letters["B"] {
		t.Fatalf("letters: %v", prompts[0].Letters)
	}
	if _, again := r.ReviewPrompts(true); len(again) != 0 {
		t.Fatalf("a claim reviewed is not exported again: %+v", again)
	}
	if _, all := r.ReviewPrompts(false); len(all) != 2 {
		t.Fatalf("with every claim, want the two not reviewed, got %d", len(all))
	}
}
