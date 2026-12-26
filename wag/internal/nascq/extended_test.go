package nascq

import (
	"encoding/json"
	"strings"
	"testing"

	"github.com/yourorg/wag/data"
)

func shippedNASCQ(t *testing.T) *NASCQ {
	t.Helper()
	n, err := LoadFromBytes(data.SchemesJSON, data.CQsJSON, data.EdgesJSON)
	if err != nil {
		t.Fatal(err)
	}
	return n
}

// The extended schemes (docs/game-rules.md §9) add the walton.yml schemes
// the base data does not play, each with its critical questions, and change
// nothing of the base data: its schemes, questions, ask edges and backup
// edges are as they were, and its questions take no new answer.
func TestExtendAddsTheExtendedSchemesAndChangesNoBaseNode(t *testing.T) {
	base, n := shippedNASCQ(t), shippedNASCQ(t)
	if err := n.Extend(data.ExtendedNASCQ); err != nil {
		t.Fatal(err)
	}
	var f extendedFile
	if err := json.Unmarshal(data.ExtendedNASCQ, &f); err != nil {
		t.Fatal(err)
	}
	if len(n.Schemes) != len(base.Schemes)+len(f.Schemes) || len(n.Questions) != len(base.Questions)+len(f.Questions) {
		t.Fatalf("%d schemes and %d questions, want %d and %d", len(n.Schemes), len(n.Questions),
			len(base.Schemes)+len(f.Schemes), len(base.Questions)+len(f.Questions))
	}
	if len(f.Schemes) < 90 { // 97 since the review of 11 December (finding 4: no scheme with a ground formula)
		t.Fatalf("only %d extended schemes", len(f.Schemes))
	}
	for id, s := range base.Schemes {
		a, _ := json.Marshal(s)
		b, _ := json.Marshal(n.Schemes[id])
		if string(a) != string(b) {
			t.Errorf("base scheme %s changed:\n%s\n%s", id, a, b)
		}
		if got, want := len(n.GetAskCQs(id)), len(base.GetAskCQs(id)); got != want {
			t.Errorf("%s: %d questions asked, %d in the base data", id, got, want)
		}
	}
	for id := range base.Questions {
		var got, want []string
		for _, s := range n.GetBackupSchemes(id) {
			got = append(got, s.ID)
		}
		for _, s := range base.GetBackupSchemes(id) {
			want = append(want, s.ID)
		}
		if strings.Join(got, ",") != strings.Join(want, ",") {
			t.Errorf("%s is backed by %v, in the base data by %v", id, got, want)
		}
	}
	if len(n.BackupEdges) != len(base.BackupEdges) {
		t.Errorf("%d backup edges, %d in the base data", len(n.BackupEdges), len(base.BackupEdges))
	}
	for _, wid := range []string{"cause_to_effect_modal", "cause_to_effect", "verbal_classification", "established_rule", "rule_prescriptive",
		"negative_consequences_prudential", "practical_necessary_condition", "end_and_means_1", "practical_analogy_positive"} {
		s := n.GetScheme("AS:" + wid)
		if s == nil || !s.Extended || s.CarneadesID != wid || s.ThesisIndependent {
			t.Errorf("AS:%s: %+v", wid, s)
		}
	}
	for _, id := range SortedStringKeys(n.Schemes) {
		if s := n.Schemes[id]; s.Extended != (base.Schemes[id] == nil) {
			t.Errorf("%s: extended %v", id, s.Extended)
		}
	}
	// The data lints as the base data does: no error.
	for _, i := range n.Lint() {
		if i.Error {
			t.Errorf("lint: %s", i)
		}
	}
}

// Each critical question of the extended schemes has a Carneades premise
// type, typed as the game's own schemes type the same kind of question:
// a premise or an assumption is asked at the premise; an exception the game
// types as an exception (under the same predicate, or the kind the generator
// names) is raised by the critic at the exception and names the game's
// question it follows; one of a kind the game asks alone at the inference is
// asked there (none since change 6 (a), which asks CQ:other_event at sign's
// exception more_reliable(A,B), D002); any other keeps walton.yml's typing, an
// exception, provisionally, and a question about the inference as a whole is
// asked there, provisionally (Gordon, Prakken and Walton 2007, p. 19; Walton
// and Gordon 2015, p. 525; the review of 11 December, finding 10).
func TestTheExtendedQuestionsAreTypedAsTheGameTypesThem(t *testing.T) {
	base, n := shippedNASCQ(t), shippedNASCQ(t)
	if err := n.Extend(data.ExtendedNASCQ); err != nil {
		t.Fatal(err)
	}
	provisional := 0
	for _, sid := range SortedStringKeys(n.Schemes) {
		if !n.Schemes[sid].Extended {
			continue
		}
		for _, q := range n.GetAskCQs(sid) {
			l := n.LocusOf(q.ID, sid)
			switch {
			case !q.Extended || q.Typing == "":
				t.Errorf("%s of %s: not an extended question with its typing", q.ID, sid)
			case q.Provisional != "":
				provisional++
				if !(q.TypedAs == "exception" && l.Kind == LocusException && l.Pattern != "") &&
					!(q.TypedAs == "assumption" && l.Kind == LocusArgument) {
					t.Errorf("%s: provisional, typed %s at %s, want walton.yml's exception at its exception, or the inference", q.ID, q.TypedAs, l.Kind)
				}
			case q.TypedAs == "assumption" && l.Kind == LocusArgument:
				if !strings.Contains(q.Typing, "CQ:other_event ") {
					t.Errorf("%s: asked alone at the inference, its typing follows no game question: %s", q.ID, q.Typing)
				}
			case q.TypedAs == "premise" || q.TypedAs == "assumption":
				if l.Kind != LocusPremise || l.Pattern == "" {
					t.Errorf("%s: a %s asked at %+v", q.ID, q.TypedAs, l)
				}
			case q.TypedAs == "exception":
				if l.Kind != LocusException || l.Pattern == "" {
					t.Errorf("%s: an exception asked at %+v", q.ID, l)
				}
				named := false
				for id := range base.Questions {
					if strings.Contains(q.Typing, id+" ") && base.Questions[id].CaesMapping.NegativeAnswerType == "undercutter" {
						named = true
					}
				}
				if !named {
					t.Errorf("%s: an exception whose typing names no game question raised as one: %s", q.ID, q.Typing)
				}
			default:
				t.Errorf("%s: typed %q", q.ID, q.TypedAs)
			}
		}
	}
	if provisional == 0 {
		t.Error("no provisional typing: the default (walton.yml's own) is not marked")
	}
	// The nine schemes the replays played with Other: their questions'
	// loci, and the precedent each exception follows. The established
	// rule's 55.1 CQ2 is asked at its exception since change 6 (D024,
	// proposal D019-D020-D024-D026); before, it was a question about the
	// inference, provisional too. Since change 6 (proposal D186) 14/CQ2
	// targets the exception doubtful_classification(F,G) too (D032), so it
	// is two questions, one per formula; and exception_to_rule's exception
	// compares the precedent with the current case (D058), analogy's
	// formula, typed as the game types analogy's.
	want := map[string]string{
		"CQ:cause_to_effect:28.CQ1":                                        "premise causes({E1},{E2})",
		"CQ:cause_to_effect:28.CQ3":                                        "exception interference({E1},{E2}) CQ:intervening_actions",
		"CQ:cause_to_effect_modal:28.CQ3":                                  "exception interference({E1},{E2}) CQ:intervening_actions",
		"CQ:verbal_classification:14.CQ2.a":                                "premise subclass({F},{G})",
		"CQ:verbal_classification:14.CQ2.b":                                "exception doubtful_classification({F},{G}) provisional",
		"CQ:exception_to_rule:walton.difference_against":                   "exception difference_against({C},{C2},{S}) CQ:difference",
		"CQ:established_rule:walton.valid":                                 "premise valid({R})",
		"CQ:established_rule:55.1.CQ2":                                     "exception conflicting_or_overriding_rule({R},{C}) provisional",
		"CQ:negative_consequences_prudential:33.CQ3":                       "exception bad_outweighs({X},{C}) CQ:bad_outweighs",
		"CQ:negative_consequences_prudential:walton.fails_to_avert":        "exception fails_to_avert({X},{C}) provisional",
		"CQ:abduction:31.2.CQ2":                                            "exception more_coherent_explanation({T},{S}) CQ:other_event",
		"CQ:distress:39.CQ4":                                               "exception great_side_effects({B},{X}) CQ:bad_outweighs",
		"CQ:end_and_means_bad:walton.means_good_outweighs":                 "exception means_good_outweighs({X},{Y}) CQ:good_outweighs",
		"CQ:harm_reduction:walton.preventable_otherwise":                   "exception preventable_otherwise({A},{E}) CQ:other_means",
		"CQ:practical_necessary_condition:22.3.CQ1":                        "exception goal_achievable_without_any({P},{G},{S}) CQ:other_means",
		"CQ:practical_necessary_condition:22.3.CQ3":                        "premise possible_bring_about({P},{X})",
		"CQ:practical_necessary_condition:walton.realize_more_effectively": "exception realize_more_effectively({P},{G},{X}) CQ:other_means",
		"CQ:end_and_means_1:walton.means_bad_outweighs":                    "exception means_bad_outweighs({X},{Y}) CQ:bad_outweighs",
		"CQ:practical_analogy_positive:walton.difference_against":          "exception difference_against({A1},{A2},{X2}) CQ:difference",
	}
	for id, w := range want {
		q := n.GetCQ(id)
		if q == nil {
			t.Errorf("%s: no such question", id)
			continue
		}
		scheme := "AS:" + strings.Split(id, ":")[1]
		l := n.LocusOf(id, scheme)
		fields := strings.Fields(w) // the locus, its pattern ("-": none), and the game question followed or "provisional"
		pattern := fields[1]
		if pattern == "-" {
			pattern = ""
		}
		if l.Kind != fields[0] || l.Pattern != pattern {
			t.Errorf("%s: asked at %+v, want %s", id, l, w)
		}
		switch {
		case len(fields) < 3:
		case fields[2] == "provisional" && q.Provisional == "":
			t.Errorf("%s: not provisional", id)
		case fields[2] != "provisional" && (q.Provisional != "" || !strings.Contains(q.Typing, fields[2]+" ")):
			t.Errorf("%s: typing %q (provisional %q) does not follow %s", id, q.Typing, q.Provisional, fields[2])
		}
	}
}

// Extend refuses what would change the base data: another format, a scheme,
// a question or a Carneades identity the base data has, a backup edge, a
// scheme that backs every question (thesis-independent), and an ask edge
// of a base scheme; and a question whose bare negative presses one its scheme
// does not ask alone at a premise.
func TestExtendRefusesWhatWouldChangeTheBaseData(t *testing.T) {
	scheme := func(cid string) string {
		return `{"carneades_id": "` + cid + `", "name": "X", "semantic_type": "truth", "base_weight": 0.5, "variables": {}}`
	}
	cases := map[string]string{
		"format":      `{"format": "wag-nascq/0", "schemes": {}}`,
		"base scheme": `{"format": "wag-nascq-extended/1", "schemes": {"AS:sign": ` + scheme("x_sign") + `}}`,
		"base engine": `{"format": "wag-nascq-extended/1", "schemes": {"AS:x": ` + scheme("sign") + `}}`,
		"base question": `{"format": "wag-nascq-extended/1", "schemes": {"AS:x": ` + scheme("x") + `},
			"critical_questions": {"CQ:likelihood": {"name": "L"}}}`,
		"backup edge": `{"format": "wag-nascq-extended/1", "schemes": {"AS:x": ` + scheme("x") + `},
			"backup_edges": [{"scheme": "AS:x", "cq": "CQ:likelihood"}]}`,
		"independent": `{"format": "wag-nascq-extended/1", "schemes": {"AS:x": {"carneades_id": "x", "name": "X", "thesis_independent": true, "base_weight": 0.5}}}`,
		"base edge": `{"format": "wag-nascq-extended/1", "schemes": {"AS:x": ` + scheme("x") + `},
			"critical_questions": {"CQ:x": {"name": "Q"}}, "ask_edges": [{"cq": "CQ:x", "scheme": "AS:sign", "locus": "argument"}]}`,
		// A bare negative presses a question the scheme asks alone at a
		// premise (CQNode.Bare): not one it does not ask, nor one at an
		// exception (the D047 review of change 6 (a), round 3, RULES 3).
		"bare unasked": `{"format": "wag-nascq-extended/1", "schemes": {"AS:x": ` + scheme("x") + `},
			"critical_questions": {"CQ:x": {"name": "Q", "bare": "CQ:y"}, "CQ:y": {"name": "Y"}},
			"ask_edges": [{"cq": "CQ:x", "scheme": "AS:x", "locus": "premise", "pattern": "p({A})"}]}`,
		"bare exception": `{"format": "wag-nascq-extended/1", "schemes": {"AS:x": ` + scheme("x") + `},
			"critical_questions": {"CQ:x": {"name": "Q", "bare": "CQ:y"}, "CQ:y": {"name": "Y"}},
			"ask_edges": [{"cq": "CQ:x", "scheme": "AS:x", "locus": "premise", "pattern": "p({A})"},
				{"cq": "CQ:y", "scheme": "AS:x", "locus": "exception", "pattern": "e({A})"}]}`,
	}
	for name, file := range cases {
		n := shippedNASCQ(t)
		if err := n.Extend([]byte(file)); err == nil {
			t.Errorf("%s: accepted", name)
		}
		if len(n.Schemes) != len(shippedNASCQ(t).Schemes) {
			t.Errorf("%s: refused, but the NASCQ changed", name)
		}
	}
}
