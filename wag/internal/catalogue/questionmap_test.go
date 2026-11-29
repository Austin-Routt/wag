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
