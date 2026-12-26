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
// --dataset kialo-13292-batch2` writes, byte for byte, change 6 (a)'s prompt
// revised again (2026-12-26, after its revised run; the workspace's REGISTER-C6,
// the eleventh amendment), 390,222 characters, sha256 23f93f87…: the revised
// prompt with two clarifications in place (§3, D096 and D135; §6 item 3): a
// mechanism stays the answer to its causal link, a claim's replies do not decide
// its role, and a backing of a fragment names the fragment.
// The revised prompt was 389,080 characters, sha256 0eca2bf7…
// (2026-12-25, after its first gate run; the tenth amendment): the first
// gate's prompt with the guidelines saying D138's scope in place (§5 item 5,
// §6 item 3, R5.2, R6.1, OC6): the step to a target is an attack's, or an
// answer's at an exception; a backing and an amendment take none, their own
// argument the primary instance, and the record check R26 reports one.
// The first gate's was 387,075 characters, sha256 20adfd27…, change 6 (a)'s
// prompt after the last round of its D047 review: round 3's prompt with the faults its answer found that
// hold, settled by the developer under the owner's rule (VERIFY-REVIEW3.md).
// The guidelines: §8.9's precedence, partial_ground's A the speaker's own
// step beyond K, a premise bound beyond K questioned by its own question;
// §8.7's brings_about(A,G) and needed_for(B,G) with all three statuses; a
// link too weak for a causal bridge's conclusion an undercutter at that
// bridge's inference; R24 and R25 named in §3.2 and §8 item 6. walton.yml:
// applicable/1, can_be_case/2 and the two witness templates reworded. Round
// 3's was 384,237 characters, sha256
// b2ab84b8…: round 2's prompt with round 3's fixes. The guidelines' R5.4 and
// §8.10 add no step where a source asserts the exception itself; §8.7 supplies
// needed_for(B,G) only where B comes with A however A is done; OC19 sends a
// kind of case left out to has_conclusion(R,C); OC1, §3.2, §8.9 and the ids'
// rule as round 2's check settled them. walton.yml: partial_ground's source
// and title, and used_in_sense/3 reworded. Round 2's, 382,217 characters,
// sha256 e9353b26…, held round 2's three branches merged, and the forms and wordings the
// developer settled under the owner's rule of 2026-12-25 (docs/process.md).
// The guidelines after the review's first round (REVIEW-GUIDELINES #1 to #15,
// the check's B1 to B4, REVIEW-RULES #1 and #12); walton.yml with
// exception_to_rule's inapplicable_rule(R,C2), illustration's valid_rule(P1,P2)
// and definition_unfolding's used_in_sense(O,G,D) (X4 to X6), templates added
// or reworded plainly, each argument once, and track_record gone with its five;
// questions.json (57 CQ1 at the new formula, 6.2 partial); families.json
// (track_record out of F01 and F14, definition_unfolding in F07, D026's note);
// and the game's CQ:other_case asking for another case similar to the target.
// Round 2's branches measured 363,784 characters (sha256 d91c4a70…, the
// catalogue's) and 383,585 (faccd2b4…, the guidelines'). Before them, as
// change 6 (a)'s integration branch merged it (wt/change6a), 365,228
// characters, sha256 e9043386…. Its guidelines are those of the prompt below (364,078 characters,
// sha256 ef2388ec…) with three corrections of the system review of 24 December
// 2026 (DOC-4, DOC-11): §4's worked record made valid (its fourth exception,
// net_benefit, and the templates R21 requires), the title's version, and §5's
// limit of one supplied premise marked as replaced by R5.1. That prompt held
// the guidelines' version 6 (decision D187) with the rule family's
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
	const system = "23f93f87383549a281bc4f8b9da0417a8617d96481fb9b7630e6fab4a87c8366"
	const file = "32a8a35b2b51c7534d8a29d5cdc98bf46f4c1a8578d7258b7c251ad803e2b7b7"
	if pf.SystemSHA256 != system || len([]rune(pf.System)) != 390222 {
		t.Errorf("the system prompt changed: sha256 %s, %d characters; frozen: %s, 390222", pf.SystemSHA256, len([]rune(pf.System)), system)
	}
	if h := sha256.Sum256(b); hex.EncodeToString(h[:]) != file {
		t.Errorf("the prompts file changed: sha256 %s, frozen %s", hex.EncodeToString(h[:]), file)
	}
}
