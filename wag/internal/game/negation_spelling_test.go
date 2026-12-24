package game

import (
	"sort"
	"strings"
	"testing"

	caes "github.com/carneades/carneades-4/src/engine/caes"
	"github.com/yourorg/wag/internal/nascq"
)

// One identity for a proposition (change 6 (b), B2): a negation nested in a
// statement is one negation, written ¬X or not(X), and the game keys it as
// the engine writes it inside a term, not(X) (carneades.StatementTerm), with
// double negations cancelled in either spelling. Until 24 December 2026 the
// two spellings were keyed apart, so that two identical moves ended with
// opposite labels (the story review of 23 December 2026, §7 (b), from its
// check nested_negation_spelling_test.go): expert opinion attacks wet, its
// premise asserts(forecaster,not(wet)); a step from the denial of that
// assertion written ¬asserts(forecaster,¬wet) missed the premise, which
// stayed In with wet Out, while the same denial written
// ¬asserts(forecaster,not(wet)) tied with it (D182 (1)).
func TestANestedNegationIsOneStatementHoweverWritten(t *testing.T) {
	const premise = "asserts(forecaster,not(wet))"
	board := func(t *testing.T, inner string) ([]string, map[string]caes.Label) {
		t.Helper()
		g := statementGame(t)
		play(t, g, genericStep("rain", "wet"))
		play(t, g, nascq.ProposedAction{Type: "attack", TargetStmtID: "wet", SchemeID: "AS:expert_opinion",
			VariableBindings: vb("W", "forecaster", "D", "weather")})
		play(t, g, genericStep("¬asserts(forecaster,"+inner+")", "slippery"))
		labels := g.Adapter.StatementLabels()
		keys := make([]string, 0, len(labels))
		for k := range labels {
			keys = append(keys, k)
		}
		sort.Strings(keys)
		return keys, labels
	}
	wantKeys, want := board(t, "not(wet)")
	// The designed outcome: the denial and the expert's premise tie, both
	// Out; wet stands, and the step from the denial fails.
	for k, l := range map[string]caes.Label{premise: caes.Out, "¬" + premise: caes.Out, "wet": caes.In, "slippery": caes.Out} {
		if want[k] != l {
			t.Errorf("written not(wet): %s is %v, want %v (%v)", k, want[k], l, want)
		}
	}
	for _, inner := range []string{"¬wet", "¬ wet", "¬(wet)", "¬¬¬wet", "not(¬¬wet)", "¬not(not(wet))", "not(not(not(wet)))"} {
		t.Run(inner, func(t *testing.T) {
			keys, got := board(t, inner)
			if strings.Join(keys, " ") != strings.Join(wantKeys, " ") {
				t.Errorf("written %s, the board has\n  %s\nwritten not(wet), it has\n  %s",
					inner, strings.Join(keys, " "), strings.Join(wantKeys, " "))
			}
			for k, l := range want {
				if got[k] != l {
					t.Errorf("written %s: %s is %v, written not(wet) %v", inner, k, got[k], l)
				}
			}
		})
	}
}

// A move names a statement of the board however it writes the negation inside
// it (boardKeys): a move about the expert's premise, and a question at that
// premise, written with ¬wet, are about the board's
// asserts(forecaster,not(wet)), and are recorded so. Before, the board looked
// a statement up as written: the move was refused (S7), and the question
// named a premise its pattern does not designate.
func TestAMoveNamesTheBoardsStatementHoweverItWritesTheNegation(t *testing.T) {
	const premise = "asserts(forecaster,not(wet))"
	setup := func(t *testing.T) (*GameState, string) {
		t.Helper()
		g := statementGame(t)
		play(t, g, genericStep("rain", "wet"))
		return g, play(t, g, nascq.ProposedAction{Type: "attack", TargetStmtID: "wet", SchemeID: "AS:expert_opinion",
			VariableBindings: vb("W", "forecaster", "D", "weather")})
	}
	recorded := func(g *GameState) nascq.ProposedAction { return g.MoveHistory[len(g.MoveHistory)-1].Action }
	t.Run("about the statement", func(t *testing.T) {
		g, _ := setup(t)
		a := play(t, g, nascq.ProposedAction{Type: "attack", TargetStmtID: "asserts(forecaster,¬wet)",
			SchemeID: "AS:defeasible_modus_ponens", VariableBindings: vb("A", "misquoted")})
		if c := g.Adapter.Graph.Arguments[a].Conclusion.Id; c != "¬"+premise || recorded(g).TargetStmtID != premise {
			t.Fatalf("the move concludes %s, recorded about %s", c, recorded(g).TargetStmtID)
		}
	})
	t.Run("at the premise", func(t *testing.T) {
		g, expert := setup(t)
		play(t, g, nascq.ProposedAction{Type: "question", TargetArgID: expert, AnswersCQID: "CQ:opinion",
			TargetPremiseID: "asserts(forecaster,¬wet)"})
		if got := recorded(g).TargetPremiseID; got != premise {
			t.Fatalf("the question is recorded at %s", got)
		}
	})
}
