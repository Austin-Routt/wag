package carneades

import (
	"strings"
	"testing"

	caes "github.com/carneades/carneades-4/src/engine/caes"
	"github.com/yourorg/wag/data"
)

// One identity for a proposition (change 6 (b), B2). A negation nested in a
// statement is one negation, written ¬X or not(X); the board keys it as the
// engine writes it inside a term, not(X) (StatementTerm), with double
// negations cancelled in either spelling and mixed. A statement's leading
// negation is its sign, written ¬, and a statement that is wholly not(p) is
// ¬p. Until 24 December 2026 the board keyed asserts(w,¬p) and
// asserts(w,not(p)) apart (the story review of 23 December 2026, §7 (b)).

// B2.1: the adapter makes a statement under that key, so every spelling
// finds one statement (as K3 has it for ¬ p and ¬¬p).
func TestB2ANestedNegationHasOneKey(t *testing.T) {
	a := NewAdapter()
	for key, spellings := range map[string][]string{
		"asserts(w,not(p))":      {"asserts(w,¬p)", "asserts(w,not(p))", "asserts(w, ¬ p)", "asserts(w,¬¬¬p)", "asserts(w,not(¬¬p))", "asserts(w,¬not(not(p)))"},
		"s(x)":                   {"s(x)", "s(¬¬x)", "s(not(not(x)))", "s(not(¬x))", "s(¬(not(x)))"},
		"¬asserts(w,not(p))":     {"¬asserts(w,¬p)", "¬asserts(w,not(p))", "¬¬¬asserts(w,¬p)", "not(asserts(w,¬p))"},
		"implies(not(a),not(b))": {"implies(¬a,¬b)", "implies(not(a),¬b)", "implies(¬a,not(b))"},
		"¬t":                     {"¬t", "not(t)", "not(¬¬t)"},
		"t":                      {"t", "¬not(t)", "not(not(t))"},
	} {
		var first *caes.Statement
		for _, s := range spellings {
			got := a.findOrCreateStatement(s)
			if first == nil {
				first = got
			}
			if got != first || got.Id != key || a.Graph.Statements[key] != got {
				t.Errorf("B2.1 %q: statement %q, want the one statement %q", s, got.Id, key)
			}
		}
	}
	for id := range a.Graph.Statements {
		if strings.HasPrefix(id, "not(") || strings.Contains(id, ",¬") || strings.Contains(id, "(¬") {
			t.Errorf("B2.1: the board keys %q", id)
		}
	}
}

// B2.2: a value given for a statement variable (D181) names the statement
// of the board however it writes the negation inside it; a negation written
// not(...) by the player is still refused where the board has no statement
// so written (D181), and accepted where it names one.
func TestB2AStatementValueNamesTheBoardsStatement(t *testing.T) {
	a, err := NewAdapterFromYAML(data.CoreYAML)
	if err != nil {
		t.Fatal(err)
	}
	premise := a.findOrCreateStatement("asserts(dr_no,not(possible(carbon_tax)))")
	for val, want := range map[string]string{
		"asserts(dr_no,¬possible(carbon_tax))":      premise.Id,
		"¬asserts(dr_no,¬possible(carbon_tax))":     "¬" + premise.Id,
		"¬asserts(dr_no, ¬ possible(carbon_tax))":   "¬" + premise.Id,
		"¬asserts(dr_no,not(possible(carbon_tax)))": "¬" + premise.Id, // a statement of the board, as the board writes it
		"¬¬asserts(dr_no,¬¬¬possible(carbon_tax))":  premise.Id,
		"asserts(w,¬should_be_performed(x))":        "asserts(w,not(should_be_performed(x)))",
	} {
		if got, err := a.StatementValue(val); err != nil || got != want {
			t.Errorf("B2.2 StatementValue(%q) = %q, %v; want %q", val, got, err, want)
		}
	}
	for _, val := range []string{"asserts(w,not(should_be_performed(x)))", "not(possible_goal(x))", "not(not(possible_goal(x)))", "¬not(possible_goal(x))"} {
		if got, err := a.StatementValue(val); err == nil || !strings.Contains(err.Error(), "the game writes it ¬") {
			t.Errorf("B2.2 StatementValue(%q) = %q, %v; want D181's refusal of not(...)", val, got, err)
		}
	}
	// A value fixed inside a statement writes the negation not(x); the
	// mover's ¬x names it.
	if !sameStatement("¬x", "not(x)") || !sameStatement("not(¬¬x)", "not(x)") || sameStatement("x", "not(x)") {
		t.Error("B2.2 sameStatement")
	}
}

// B2.3: free text that is a statement of the board, its negation written
// otherwise, is that statement (Other's premise names it, as it names a
// statement written as the board writes it).
func TestB2FreeTextNamesTheBoardsStatement(t *testing.T) {
	a := NewAdapter()
	s := a.findOrCreateStatement("implies(a,not(b))")
	for _, text := range []string{"implies(a,not(b))", "implies(a,¬b)", " implies(a,¬¬¬b) "} {
		if got := a.FreeStatementID(text); got != s.Id {
			t.Errorf("B2.3 FreeStatementID(%q) = %q, want %q", text, got, s.Id)
		}
	}
	if got := a.FreeStatementID("implies(a,¬c)"); !IsTextID(got) {
		t.Errorf("B2.3 free text that names no statement of the board: %q", got)
	}
}

// B2.4: a question's pattern names the premise or exception the board keys
// with not(...), whichever way the argument's binding writes the negation:
// before, the pattern was read as written, and an argument with two premises
// of the pattern's form named neither.
func TestB2APatternNamesTheBoardsPremise(t *testing.T) {
	a := NewAdapter()
	a.Graph.Theory.ArgSchemes = []*caes.Scheme{{
		Id:          "two",
		Variables:   []string{"A", "B"},
		Premises:    []string{"holds(A)", "holds(B)"},
		Exceptions:  []string{"undone(A)", "undone(B)"},
		Conclusions: []string{"done"},
	}}
	a.Graph.Theory.InitSchemeIndex()
	a.buildSchemeMap()
	a.mu.Lock()
	ids, err := a.addSchemeArgument("p", "two", map[string]string{"A": "¬rain", "B": "wind"}, map[string]bool{"A": true}, a.findOrCreateStatement("done"), 0.5)
	a.mu.Unlock()
	if err != nil {
		t.Fatal(err)
	}
	if got := a.PremiseMatching(ids[0], "holds({A})"); got != "holds(not(rain))" {
		t.Errorf("B2.4 PremiseMatching(holds({A})) = %q, want holds(not(rain))", got)
	}
	if got := a.ExceptionMatching(ids[0], "undone({A})"); got != "undone(not(rain))" || a.Graph.Statements[got] == nil {
		t.Errorf("B2.4 ExceptionMatching(undone({A})) = %q, want the board's undone(not(rain))", got)
	}
	// A pattern's own negation is read as the statement's is.
	for stmt, pattern := range map[string]string{"worth(not(a),g)": "worth(¬{A},{G})", "worth(¬a,g)": "worth(not({A}),{G})"} {
		if !a.MatchesStatementPattern(stmt, pattern) {
			t.Errorf("B2.4 %s does not match %s", stmt, pattern)
		}
	}
	// not(undercut(a1)) is ¬undercut(a1), the negation of an undercutter.
	if !UndercutterStatement("not(undercut(a1))") || !UndercutterStatement("¬not(undercut(a1))") {
		t.Error("B2.4 not(undercut(a1)) is not read as an undercutter's negation")
	}
}

// B2.5: the moderator's decision names the statement of the board however it
// writes the negation inside it, and is recorded for the board's statement.
func TestB2TheModeratorNamesTheBoardsStatement(t *testing.T) {
	a := NewAdapter()
	s := a.findOrCreateStatement("asserts(w,not(p))")
	for _, named := range []string{"asserts(w,¬p)", "asserts(w,not(p))", "asserts(w,¬¬¬p)"} {
		id, err := a.Decide(named, DecisionAccepted)
		if err != nil || id != s.Id || a.Decision(s.Id) != DecisionAccepted {
			t.Errorf("B2.5 Decide(%q) = %q, %v; decision %s", named, id, err, a.Decision(s.Id))
		}
		if _, err := a.Decide(named, DecisionUndecided); err != nil {
			t.Fatal(err)
		}
	}
	if _, err := a.Decide("asserts(w,¬q)", DecisionAccepted); err == nil || !strings.Contains(err.Error(), "not found") {
		t.Errorf("B2.5 a statement the board does not have: %v", err)
	}
}
