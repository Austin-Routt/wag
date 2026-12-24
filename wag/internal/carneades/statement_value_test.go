package carneades

import (
	"strings"
	"testing"

	"github.com/yourorg/wag/data"
)

// A statement variable's value (D181) is the statement it names: a formula
// of the language as the board keys it, words as an atom; a formula outside
// the language, one with a variable, a negation written not(...), and a
// formula's signs that read as no formula name none.
func TestStatementValue(t *testing.T) {
	a, err := NewAdapterFromYAML(data.CoreYAML)
	if err != nil {
		t.Fatal(err)
	}
	for val, want := range map[string]string{
		"¬ possible_goal(lower_prices)":       "¬possible_goal(lower_prices)",
		"¬(possible_goal(lower_prices))":      "¬possible_goal(lower_prices)",
		"¬¬possible_goal(lower_prices)":       "possible_goal(lower_prices)",
		"should_be_performed( a_b )":          "should_be_performed(a_b)",
		"asserts(w, ¬should_be_performed(x))": "asserts(w,not(should_be_performed(x)))", // B2: not(X) inside
		"¬wage_freeze":                        "¬wage_freeze",
		"¬¬wage_freeze":                       "wage_freeze",
		"wage_freeze":                         "wage_freeze",
		"Wage freeze, for a year":             "wage_freeze_for_a_year",
		"Carbon_Tax":                          "carbon_tax",
		"42":                                  "x_42",
		"tax = burden":                        "tax_burden",
		"¬pA":                                 "¬pa",
		"¬p__q":                               "¬p_q",
		"possible_goal(lower__prices)":        "possible_goal(lower_prices)",
	} {
		got, err := a.StatementValue(val)
		if err != nil || got != want {
			t.Errorf("StatementValue(%q) = %q, %v; want %q", val, got, err, want)
		}
	}
	for val, why := range map[string]string{
		"possible_goal(lower_prices":     "does not read as a formula",
		"the tax (as a whole)":           "does not read as a formula",
		"¬ the tax":                      "does not read as a formula",
		"implies(p,q)":                   "implies/2, which neither the game's language nor a statement of the board has", // core has no implies
		"possible(x)":                    "possible/1",
		"possible_goal(not(x))":          "the game writes it ¬",
		"should_be_performed(X)":         "a formula with a variable",
		"possible_goal(possibel(x))":     "possibel/1",
		"should_be_performed(Tax_Meat_)": "a formula with a variable",
	} {
		if got, err := a.StatementValue(val); err == nil || !strings.Contains(err.Error(), why) {
			t.Errorf("StatementValue(%q) = %q, %v; want an error with %q", val, got, err, why)
		}
	}
	if !sameStatement("¬ possible_goal(x)", "¬possible_goal(x)") || !sameStatement("Carbon tax", "carbon_tax") ||
		sameStatement("possible_goal(x)", "¬possible_goal(x)") {
		t.Error("sameStatement")
	}
}

// An answer whose statement variable's value names no statement is refused
// before the board changes: the opposing position of the statement it
// attacks is not made. Which variables stand for a statement is the caller's
// to say (the game reads it from its scheme data); here D is declared one, so
// that the adapter reads a value it uses (S, the answer variable, it binds
// itself, and does not read).
func TestARefusedStatementValueLeavesTheBoard(t *testing.T) {
	a, err := NewAdapterFromYAML(data.CoreYAML)
	if err != nil {
		t.Fatal(err)
	}
	a.AddStatement("should_be_performed(carbon_tax)", "")
	before := len(a.Graph.Statements)
	answer := func(d string, positive bool) error {
		_, err := a.AnswerQuestion(Answer{Owner: "con", SchemeID: "expert_opinion",
			Bindings: map[string]string{"W": "dr_no", "D": d, "S": "reliable(wikipedia"},
			Locus:    LocusStatement, LocusStmtID: "should_be_performed(carbon_tax)", Positive: positive,
			Statements: map[string]bool{"D": true, "S": true}, AnswerVariable: "S", Weight: 0.5})
		return err
	}
	if err := answer("economics(", false); err == nil || !strings.HasPrefix(err.Error(), "S2: the value of D") {
		t.Fatalf("an answer whose D does not read: %v", err)
	}
	if n := len(a.Graph.Statements); n != before {
		t.Fatalf("a refused answer changed the board: %d statements, not %d", n, before)
	}
	if err := answer("economics", false); err != nil {
		t.Fatalf("an answer whose S (bound to the answer) does not read, D does: %v", err)
	}
	if n := len(a.Graph.Statements); n <= before {
		t.Fatalf("the answer made no statement: %d", n)
	}
}

// A support's statement variables take the statements their values name
// (AddSupportWith); AddSupport makes atoms of all values, as before.
func TestAddSupportWithStatementVariables(t *testing.T) {
	a, err := NewAdapterFromYAML(data.CoreYAML)
	if err != nil {
		t.Fatal(err)
	}
	ids, err := a.AddSupportWith("pro", "expert_opinion",
		map[string]string{"W": "dr_no", "D": "economics", "S": "¬ possible_goal(lower_prices)"}, map[string]bool{"S": true}, 0.5)
	if err != nil || len(ids) == 0 || a.Graph.Arguments[ids[0]].Conclusion.Id != "¬possible_goal(lower_prices)" {
		t.Fatalf("AddSupportWith: %v %v", ids, err)
	}
	ids, err = a.AddSupport("pro", "expert_opinion",
		map[string]string{"W": "dr_yes", "D": "economics", "S": "¬ possible_goal(lower_prices)"}, 0.5)
	if err != nil || len(ids) == 0 || a.Graph.Arguments[ids[0]].Conclusion.Id != "possible_goal_lower_prices" {
		t.Fatalf("AddSupport: %v %v", ids, err)
	}
	if _, err := a.AddSupportWith("pro", "expert_opinion",
		map[string]string{"W": "dr_no", "D": "economics", "S": "¬ possible(x"}, map[string]bool{"S": true}, 0.5); err == nil ||
		!strings.HasPrefix(err.Error(), "S2: the value of S") {
		t.Fatalf("AddSupportWith a value that does not read: %v", err)
	}
}
