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
// --dataset kialo-13292-batch2` writes, byte for byte, change 6 (a)'s prompt as
// its integration branch merges it (wt/change6a), 364,078 characters, sha256
// ef2388ec…: the guidelines' version 6 (decision D187) with the rule family's
// texts (proposal D019-D020-D024-D026, version 6: §3.2 among them), §1's row
// for the game's analogy saying that the game plays D001's two-case form, and
// §8 item 6 on D186's bridges; walton.yml, questions.json and families.json
// with the rule family, change 6's catalogue (proposal D186) and its candidate
// schemes (proposal D188); and the NASCQ files and questions.json of its game
// part (items A5 and A10). Its gate runs the prompt of the commit it measures.
// Each part alone: the guidelines' version 6, 329,310 characters, sha256
// 87f2b174…, of which only the guidelines differ from change 5's; with the
// rule family, 343,466, sha256 0e170baa…; the catalogue (D186), 334,370,
// sha256 1452ffcb… (its families.json wrote one character, ¬, as an escape,
// five characters more than the file it merges into); the candidate schemes
// (D188), 332,826, sha256 edffefa7…; the game part (A5, A10), 328,565, sha256
// 4a0b0c33…. Change 5's (decisions D172 and D173, 2026-12-17, proposal D173's
// version 3), which change 5's gate ran, was 325,872 characters, sha256
// 342caede…; versions 1 and 2, which their reviews stopped before any run,
// were 314,126 characters, sha256 6ca7bad5…, and 321,822, sha256 83572182…;
// change 4's, at commit 2b268b5, was 290,486 characters, sha256 0f2c068a….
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
	const system = "ef2388ec16d39fc7662a88196e2692ddc3b36ae45f422d041afd7bfe2c2bf1a9"
	const file = "4b9ffc58ec4946482d1a96d054011e42de805f181fde3f240681c8acd7b924c7"
	if pf.SystemSHA256 != system || len([]rune(pf.System)) != 364078 {
		t.Errorf("the system prompt changed: sha256 %s, %d characters; frozen: %s, 364078", pf.SystemSHA256, len([]rune(pf.System)), system)
	}
	if h := sha256.Sum256(b); hex.EncodeToString(h[:]) != file {
		t.Errorf("the prompts file changed: sha256 %s, frozen %s", hex.EncodeToString(h[:]), file)
	}
}
