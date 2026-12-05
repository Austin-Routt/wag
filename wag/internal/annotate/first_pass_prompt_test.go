package annotate

import (
	"os"
	"path/filepath"
	"testing"
)

// A first pass exported for the package and Markdown routes is the prompt the
// API route sends: for every claim of every built-in dataset, and for a
// format-2 dataset without a case record (docs/kialo-protocol.md, K28).
func TestFirstPassPromptIsTheRunsPrompt(t *testing.T) {
	ds, err := Builtin()
	if err != nil {
		t.Fatal(err)
	}
	if len(ds) == 0 {
		t.Fatal("no built-in dataset")
	}
	for _, d := range ds {
		r := &Run{Dataset: d}
		if d.Format == 2 {
			r.Settings.Format = Format2
		}
		for _, id := range d.IDs() {
			it := d.Item(id)
			if got, want := d.FirstPassPrompt(it), r.annotatorPrompt(it, map[string]Annotation{}, nil); got != want {
				t.Fatalf("%s %s: the exported first pass differs from the run's prompt", d.ID, id)
			}
		}
	}
	dir := t.TempDir()
	items := `{"discussion": {"id": "1", "title": "T", "thesis_claim_id": "1.1", "thesis": "We should act."},
	 "items": [{"kialo_claim_id": "1.1", "depth": 0, "text": "We should act.", "kialo_parents": []},
	           {"kialo_claim_id": "1.2", "depth": 1, "text": "Acting helps.", "kialo_parents": [{"claim_id": "1.1", "relation": "pro"}]}]}`
	if err := os.WriteFile(filepath.Join(dir, "items.json"), []byte(items), 0o644); err != nil {
		t.Fatal(err)
	}
	d, err := FromDir(dir)
	if err != nil {
		t.Fatal(err)
	}
	if d.Case != nil || d.Format != 2 {
		t.Fatalf("the test dataset should be format 2 without a case record, got format %d, case %v", d.Format, d.Case != nil)
	}
	r := &Run{Dataset: d, Settings: Settings{Format: Format2}}
	it := d.Item("1.2")
	if got, want := d.FirstPassPrompt(it), r.annotatorPrompt(it, map[string]Annotation{}, nil); got != want {
		t.Fatal("without a case record the exported first pass differs from the run's prompt")
	}
}
