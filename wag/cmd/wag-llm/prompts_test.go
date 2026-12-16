package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"testing"

	"github.com/yourorg/wag/internal/annotate"
)

// `wag-llm prompts` writes the built-in dataset's system prompt with its
// sha256, and one first-pass prompt per claim, in the dataset's order, each
// the text an independent first pass sends (docs/kialo-protocol.md, K28).
func TestPromptsWritesTheFirstPassPrompts(t *testing.T) {
	out := filepath.Join(t.TempDir(), "prompts.json")
	if err := prompts([]string{"--dataset", "kialo-13292-batch2", "--out", out}); err != nil {
		t.Fatal(err)
	}
	b, err := os.ReadFile(out)
	if err != nil {
		t.Fatal(err)
	}
	var pf promptFile
	if err := json.Unmarshal(b, &pf); err != nil {
		t.Fatal(err)
	}
	d, err := findDataset("kialo-13292-batch2")
	if err != nil {
		t.Fatal(err)
	}
	if pf.Format != PromptsFormat || pf.Dataset != d.ID || pf.Annotation != d.FormatName() {
		t.Fatalf("header: %q %q %q", pf.Format, pf.Dataset, pf.Annotation)
	}
	h := sha256.Sum256([]byte(d.AnnotatorSystem()))
	if pf.System != d.AnnotatorSystem() || pf.SystemSHA256 != hex.EncodeToString(h[:]) {
		t.Fatal("the system prompt or its sha256 differs from the dataset's")
	}
	ids := d.IDs()
	if len(pf.Items) != len(ids) {
		t.Fatalf("%d prompts for %d claims", len(pf.Items), len(ids))
	}
	for i, it := range pf.Items {
		if it.ID != ids[i] {
			t.Fatalf("prompt %d is %s, the dataset's claim %d is %s", i, it.ID, i, ids[i])
		}
		if it.Prompt != d.FirstPassPrompt(d.Item(it.ID)) {
			t.Fatalf("%s: the prompt differs from the first pass", it.ID)
		}
	}
	var _ = annotate.Format2
}

// A folder that is not a dataset, and an unknown ID, are refused.
func TestPromptsRefusesAnUnknownDataset(t *testing.T) {
	if err := prompts([]string{"--dataset", "no-such-dataset", "--out", filepath.Join(t.TempDir(), "p.json")}); err == nil {
		t.Fatal("an unknown dataset was accepted")
	}
	if err := prompts([]string{"--dataset", t.TempDir(), "--out", filepath.Join(t.TempDir(), "p.json")}); err == nil {
		t.Fatal("a folder without items.json was accepted")
	}
}

// The annotators' instrument is frozen for its gate: `wag-llm prompts
// --dataset kialo-13292-batch2` writes, byte for byte, what change 5 wrote
// (decisions D172 and D173, 2026-12-16: its system prompt 314,126 characters,
// sha256 6ca7bad5…), which change 5's gate runs; change 4's, at commit
// 2b268b5, was 290,486 characters, sha256 0f2c068a….
// The game's extended schemes and its new moves (docs/game-rules.md §9, §10)
// are the game's alone: the prompt embeds the NASCQ files, the question map,
// the families, walton.yml and the guidelines, none of which they change. A
// deliberate change of the instrument changes these pins, with its gate.
func TestTheAnnotatorsInstrumentIsFrozen(t *testing.T) {
	out := filepath.Join(t.TempDir(), "prompts.json")
	if err := prompts([]string{"--dataset", "kialo-13292-batch2", "--out", out}); err != nil {
		t.Fatal(err)
	}
	b, err := os.ReadFile(out)
	if err != nil {
		t.Fatal(err)
	}
	var pf promptFile
	if err := json.Unmarshal(b, &pf); err != nil {
		t.Fatal(err)
	}
	const system = "6ca7bad53c700cf0fbafec3d54b5532a68a371734f635314790c98210f8bd81e"
	const file = "e4d6f4496653c3e354f3a444bd394538ffd14d321fba6dd35d3ba7b693e899e1"
	if pf.SystemSHA256 != system || len([]rune(pf.System)) != 314126 {
		t.Errorf("the system prompt changed: sha256 %s, %d characters; frozen: %s, 314126", pf.SystemSHA256, len([]rune(pf.System)), system)
	}
	if h := sha256.Sum256(b); hex.EncodeToString(h[:]) != file {
		t.Errorf("the prompts file changed: sha256 %s, frozen %s", hex.EncodeToString(h[:]), file)
	}
}
