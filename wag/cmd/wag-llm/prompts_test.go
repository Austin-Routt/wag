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
// its integration branch merges it (wt/change6a): the guidelines' version 6
// (decision D187), with §1's row for the game's analogy saying that the game
// plays D001's two-case form; change 6's catalogue (proposal D186: walton.yml,
// questions.json and families.json); its candidate schemes (proposal D188: the
// walton.yml and families.json of the four schemes it adds); and its game
// part (items A5 and A10: the NASCQ files and questions.json), 347,485
// characters, sha256 4946f577…. Change 6 (a)'s other items change it again,
// and its gate runs the prompt of the commit it measures. The guidelines'
// version 6 alone (2026-12-24) gave 329,310 characters, sha256 87f2b174…, of
// which only the guidelines differ from change 5's; the catalogue alone (D186)
// 334,370, sha256 1452ffcb… (its families.json wrote one character, ¬, as an
// escape, five characters more than the file it merges into); the candidate
// schemes alone (D188) 332,826, sha256 edffefa7…; the game part alone (A5 and
// A10: analogy's two-case form and backup edges, D001 and D057; sign's
// exception at CQ:other_event, D002; sign's warrant marked, D103) 328,565,
// sha256 4a0b0c33….
// Change 5's (decisions D172 and D173, 2026-12-17, proposal D173's version 3),
// which change 5's gate ran, was 325,872 characters, sha256 342caede…; versions
// 1 and 2, which their reviews stopped before any run, were 314,126
// characters, sha256 6ca7bad5…, and 321,822, sha256 83572182…; change 4's, at
// commit 2b268b5, was 290,486 characters, sha256 0f2c068a….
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
	const system = "4946f577b49e27b4fb28957757bdc2a8f8b85aae1f6365df09d219987887931c"
	const file = "a6936cff3cc5aa42f9913fc050cf298df4bcb0c4186ddce2ee84d0aad9e2ecd0"
	if pf.SystemSHA256 != system || len([]rune(pf.System)) != 347485 {
		t.Errorf("the system prompt changed: sha256 %s, %d characters; frozen: %s, 347485", pf.SystemSHA256, len([]rune(pf.System)), system)
	}
	if h := sha256.Sum256(b); hex.EncodeToString(h[:]) != file {
		t.Errorf("the prompts file changed: sha256 %s, frozen %s", hex.EncodeToString(h[:]), file)
	}
}
