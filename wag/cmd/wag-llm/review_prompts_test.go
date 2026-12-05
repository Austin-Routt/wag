package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"testing"

	"github.com/yourorg/wag/internal/annotate"
	"github.com/yourorg/wag/internal/llm"
)

var claimInPrompt = regexp.MustCompile(`"kialo_claim_id":\s*"([^"]+)"`)

// `wag-llm prompts --review RUN` writes the review prompts the run would send
// now: the reviewer's system prompt, and one prompt per claim whose
// annotations differ, with its letters (docs/kialo-protocol.md, K28).
func TestPromptsWritesTheReviewPrompts(t *testing.T) {
	d, err := findDataset("kialo-13292-batch2")
	if err != nil {
		t.Fatal(err)
	}
	items := d.IDs()[1:4]
	changed := items[2]
	copier := func(change bool) *llm.Mock {
		return &llm.Mock{Fn: func(req llm.Request) (*llm.Response, error) {
			last := req.Messages[len(req.Messages)-1].Content
			m := claimInPrompt.FindStringSubmatch(last[strings.LastIndex(last, "Annotate this claim:"):])
			var a map[string]any
			b, _ := json.Marshal(d.Gold[m[1]])
			_ = json.Unmarshal(b, &a)
			if change && m[1] == changed {
				a["role"] = map[string]any{"kind": "undercutter", "polarity": "against"}
			}
			out, _ := json.Marshal(a)
			return &llm.Response{Text: string(out)}, nil
		}}
	}
	pa := llm.Profile{Name: "a", Provider: "mock", Params: llm.Params{Model: "m1"}}
	pb := llm.Profile{Name: "b", Provider: "mock", Params: llm.Params{Model: "m2"}}
	dir := filepath.Join(t.TempDir(), "run")
	r, err := annotate.New(dir, d, annotate.Settings{Annotators: []llm.Profile{pa, pb}, Items: items},
		map[string]*llm.Client{"a": llm.WithProvider(pa, copier(false)), "b": llm.WithProvider(pb, copier(true))})
	if err != nil {
		t.Fatal(err)
	}
	if err = r.Annotate(context.Background(), nil); err != nil {
		t.Fatal(err)
	}
	out := filepath.Join(t.TempDir(), "review.json")
	if err := prompts([]string{"--review", dir, "--out", out}); err != nil {
		t.Fatal(err)
	}
	b, err := os.ReadFile(out)
	if err != nil {
		t.Fatal(err)
	}
	var rf reviewFile
	if err := json.Unmarshal(b, &rf); err != nil {
		t.Fatal(err)
	}
	h := sha256.Sum256([]byte(d.ReviewerSystem()))
	if rf.Format != ReviewPromptsFormat || rf.System != d.ReviewerSystem() || rf.SystemSHA256 != hex.EncodeToString(h[:]) {
		t.Fatalf("header: %q, or the system prompt or its sha256 differs from the dataset's reviewer's", rf.Format)
	}
	if len(rf.Items) != 1 || rf.Items[0].ID != changed || !strings.Contains(rf.Items[0].Prompt, "Annotation B:") {
		t.Fatalf("want one review prompt, for %s, with two annotations; got %d", changed, len(rf.Items))
	}
	all := filepath.Join(t.TempDir(), "all.json")
	if err := prompts([]string{"--review", dir, "--review-all", "--out", all}); err != nil {
		t.Fatal(err)
	}
	b, _ = os.ReadFile(all)
	_ = json.Unmarshal(b, &rf)
	if len(rf.Items) != len(items) {
		t.Fatalf("--review-all: want %d prompts, got %d", len(items), len(rf.Items))
	}
}
