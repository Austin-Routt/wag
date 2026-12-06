package catalogue

import (
	"bytes"
	"encoding/json"
	"os"
	"path/filepath"
	"testing"
)

// questions.json, which the annotator is given (D112), is what the
// generator makes from today's sources: run "wag-cli --questions >
// wag/data/annotation/questions.json" after a change to links.json,
// walton.yml, its edits or migrations, or the game's edges.
func TestQuestionMapIsCurrent(t *testing.T) {
	s := sources(t)
	want, err := s.QuestionMap()
	if err != nil {
		t.Fatal(err)
	}
	got, err := os.ReadFile(filepath.Join(root, "wag", "data", "annotation", "questions.json"))
	if err != nil {
		t.Fatal(err)
	}
	if !bytes.Equal(got, want) {
		t.Fatal("wag/data/annotation/questions.json is not the map of today's sources: run wag-cli --questions > wag/data/annotation/questions.json")
	}
	var doc map[string]any
	if err := json.Unmarshal(got, &doc); err != nil {
		t.Fatalf("questions.json is not JSON: %v", err)
	}
}

// The map holds what validate.py's R2 reads (guidelines §5 item 3): a few
// questions the pilot's phase 1 turned on, each at the formula R2 maps it to.
func TestQuestionMapHoldsTheChecksTable(t *testing.T) {
	s := sources(t)
	b, err := s.QuestionMap()
	if err != nil {
		t.Fatal(err)
	}
	var doc struct {
		Schemes map[string]struct {
			Book []struct {
				Entry string `json:"entry"`
				Match string `json:"match"`
			} `json:"book"`
			Questions []struct {
				Q  string      `json:"q"`
				At [][2]string `json:"at"`
			} `json:"questions"`
			Game []struct {
				Q  string      `json:"q"`
				At [][2]string `json:"at"`
			} `json:"game"`
		} `json:"schemes"`
	}
	if err := json.Unmarshal(b, &doc); err != nil {
		t.Fatal(err)
	}
	has := func(scheme, q, formula, locus string, game bool) bool {
		sc := doc.Schemes[scheme]
		qs := sc.Questions
		if game {
			qs = sc.Game
		}
		for _, x := range qs {
			if x.Q != q {
				continue
			}
			for _, at := range x.At {
				if at == [2]string{formula, locus} {
					return true
				}
			}
		}
		return false
	}
	for _, c := range []struct {
		scheme, q, formula, locus string
		game                      bool
	}{
		{"cause_to_effect", "28 CQ1", "causes(E1,E2)", "premise", false},
		{"cause_to_effect", "28 CQ2", "causes(E1,E2)", "premise", false},
		{"cause_to_effect", "28 CQ3", "interference(E1,E2)", "exception", false},
		{"verbal_classification", "14 CQ1", "instance(O,F)", "premise", false},
		// D014 swapped from_example's premise and conclusion: the case is the premise its first question asks of,
		// and the rule its conclusion (the review of proposal D014-D054, E1).
		{"from_example", "6.1 CQ1", "has_properties(A,P1,P2)", "premise", false},
		{"from_example", "6.1 CQ3", "typical_example(A)", "assumption", false},
		{"evidence_hypothesis_falsification", "32.2 CQ3", "sufficient_correlation(H,A)", "assumption", false},
		// D042 (applied with D154): division asks its own question, whether the property passes from the whole to
		// its parts, at its own assumption; composition's question stays where it was.
		{"division_generic", "10.1 CQ1", "divisionally_hereditary(A,P)", "assumption", false},
		{"composition_generic", "9.1 CQ1", "all_parts_has(A,P)", "assumption", false},
		{"positive_consequences", "CQ:likelihood", "brings_about(A,G)", "premise", true},
		{"positive_consequences", "CQ:side_effect", "should_be_performed(A)", "conclusion", true},
	} {
		if !has(c.scheme, c.q, c.formula, c.locus, c.game) {
			t.Errorf("%s: %s is not at %s (%s)", c.scheme, c.q, c.formula, c.locus)
		}
	}
	if sc := doc.Schemes["cause_to_effect"]; len(sc.Book) != 1 || sc.Book[0].Entry != "28" || sc.Book[0].Match != "exact" {
		t.Errorf("cause_to_effect's entry: %+v", sc.Book)
	}
	if sc := doc.Schemes["division_generic"]; len(sc.Book) != 1 || sc.Book[0].Entry != "10.1" || sc.Book[0].Match != "exact" {
		t.Errorf("division_generic's entry: %+v", sc.Book)
	}
	// A scheme with no question of the book or the game and no entry is left out.
	for id, sc := range doc.Schemes {
		if len(sc.Book) == 0 && len(sc.Questions) == 0 && len(sc.Game) == 0 {
			t.Errorf("%s is listed with nothing", id)
		}
	}
	// No text of the book: every question is named by its label, never its sentence.
	for id, sc := range doc.Schemes {
		for _, q := range append(sc.Questions, sc.Game...) {
			if len(q.Q) > 40 {
				t.Errorf("%s: a question named %q, longer than a label", id, q.Q)
			}
		}
	}
}

// A question printed under another entry is named by that entry, as
// validate.py's R2 names it (a cq_map row's printed_under; the review of
// D112's commit, N3). No row has one today.
func TestQuestionMapNamesTheEntryAQuestionIsPrintedUnder(t *testing.T) {
	s := sources(t)
	set := false
	for i := range s.Links {
		if s.Links[i].Number != "28" {
			continue
		}
		for j := range s.Links[i].Links {
			if rows := s.Links[i].Links[j].CQMap; len(rows) > 0 {
				rows[0].PrintedUnder = "27"
				set = true
			}
		}
	}
	if !set {
		t.Fatal("entry 28 has no question to move")
	}
	b, err := s.QuestionMap()
	if err != nil {
		t.Fatal(err)
	}
	if !bytes.Contains(b, []byte(`"27 CQ1"`)) || bytes.Contains(b, []byte(`"28 CQ1"`)) {
		t.Error("a question printed under entry 27 is not named 27 CQ1")
	}
}
