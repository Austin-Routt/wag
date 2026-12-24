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
// --dataset kialo-13292-batch2` writes, byte for byte, change 5's prompt with
// the guidelines' version 6 (decision D187, change 6 (a), 2026-12-24) and the
// rule family applied (proposal D019-D020-D024-D026, version 6, the same day:
// walton.yml, questions.json, families.json and the guidelines' texts on
// rules, §3.2 among them): its system prompt 343,466 characters, sha256
// 0e170baa…. With the guidelines' version 6 alone it was 329,310 characters,
// sha256 87f2b174…, of which only the guidelines differed from change 5's.
// Change 6 (a)'s other items change it again, and its gate runs the prompt of
// the commit it measures. Change 5's
// (decisions D172 and D173, 2026-12-17, proposal D173's version 3), which
// change 5's gate ran, was 325,872 characters, sha256 342caede…; versions 1
// and 2, which their reviews stopped before any run, were 314,126 characters,
// sha256 6ca7bad5…, and 321,822, sha256 83572182…; change 4's, at commit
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
	const system = "0e170baac10a2a3700950524fbaf7f81473d2a9bbcfe4fb12285213c0c18e0cf"
	const file = "2b8a81a78421b4c78b91ac3f1699e1a98281c86b7bd661d1425c802f0d822b86"
	if pf.SystemSHA256 != system || len([]rune(pf.System)) != 343466 {
		t.Errorf("the system prompt changed: sha256 %s, %d characters; frozen: %s, 343466", pf.SystemSHA256, len([]rune(pf.System)), system)
	}
	if h := sha256.Sum256(b); hex.EncodeToString(h[:]) != file {
		t.Errorf("the prompts file changed: sha256 %s, frozen %s", hex.EncodeToString(h[:]), file)
	}
}
