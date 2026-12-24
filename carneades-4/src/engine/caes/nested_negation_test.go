package caes_test

// A negation nested in a statement is one negation, written ¬X or not(X)
// (terms.NormalizeNegation): the statement table, the rule store and the
// validator read the two alike. From WAG's change 6 (b), B2, where the two
// spellings were keyed apart and two identical moves ended oppositely.

import (
	"strings"
	"testing"

	"github.com/carneades/carneades-4/src/engine/caes"
	cyaml "github.com/carneades/carneades-4/src/engine/caes/encoding/yaml"
	"github.com/carneades/carneades-4/src/engine/validation"
)

// The statement table: the two spellings are one statement, and a graph
// that gives both is refused, as one that gives p and ¬¬p is.
func TestNestedNegationSpellingsAreOneStatement(t *testing.T) {
	if _, err := cyaml.Import(strings.NewReader("statements:\n  \"asserts(w,¬p)\": First.\n  \"asserts(w,not(p))\": Second.\n")); err == nil {
		t.Fatal("import kept asserts(w,¬p) and asserts(w,not(p)) as two statements")
	}
	ag := readNegationGraph(t, "statements:\n  \"asserts(w,¬¬¬p)\": W asserts not P.\n  \"¬asserts(w,not(p))\": W does not.\nassumptions: [\"asserts(w,¬p)\"]\n")
	if len(ag.Statements) != 2 || ag.Statements["asserts(w,not(p))"] == nil || ag.Statements["¬asserts(w,not(p))"] == nil {
		t.Fatalf("statements %v", ag.Statements)
	}
	if err := ag.Infer(); err != nil {
		t.Fatal(err)
	}
	l := ag.GroundedLabelling()
	if l[ag.Statements["asserts(w,not(p))"]] != caes.In || l[ag.Statements["¬asserts(w,not(p))"]] != caes.Out {
		t.Fatalf("the assumption asserts(w,¬p) does not label asserts(w,not(p)): %v", l)
	}
	if _, err := cyaml.Import(strings.NewReader("assumptions: [\"asserts(w,¬p)\", \"¬asserts(w,not(p))\"]\n")); err != nil {
		t.Fatal(err)
	}
	bad := readNegationGraph(t, "assumptions: [\"asserts(w,¬p)\", \"¬asserts(w,not(p))\"]\n")
	if err := bad.Infer(); err == nil {
		t.Fatal("asserts(w,¬p) and ¬asserts(w,not(p)) were accepted as a consistent context")
	}
}

// The rule store: a fact whose nested negation is written not(...) reaches a
// rule through a statement variable as the explicit negation it is (contract
// 4), and a rule whose premise writes it not(...) matches a fact that writes
// it ¬.
func TestNestedNegationSpellingsInTheRuleStore(t *testing.T) {
	ag := infer(t, `
language:
  says/2: "%s says that %s."
  p/1: "%s is p."
  r/1: "%s is r."
  q/1: "%s is q."
argument_schemes:
  - id: s6a
    variables: [W,S]
    premises: ["says(W,S)"]
    conclusions: [S]
  - id: s6b
    variables: [X]
    premises: ["¬p(X)"]
    conclusions: [r(X)]
  - id: s6c
    variables: [W,X]
    premises: ["says(W,not(p(X)))"]
    conclusions: [q(X)]
assumptions: ["says(ann,not(p(a)))", "says(bob,¬p(b))"]
`)
	for _, c := range []string{"¬p(a)", "r(a)", "q(a)", "¬p(b)", "r(b)", "q(b)"} {
		if got := argumentsFor(ag, c); len(got) != 1 {
			t.Errorf("arguments for %s: %v", c, got)
		}
	}
	for id := range ag.Statements {
		if strings.Contains(id, "¬p(") && strings.HasPrefix(id, "says(") || strings.HasPrefix(id, "not(") {
			t.Errorf("a statement keyed %s", id)
		}
	}
	if problems := validation.Validate(ag); len(problems) != 0 {
		t.Fatalf("the arguments inference built are reported: %+v", problems)
	}
}

// The validator: a parameter written not(p) or ¬p is one value, as the
// premise and conclusion it instantiates are.
func TestNestedNegationSpellingsInstantiateOneScheme(t *testing.T) {
	theory := `
language:
  given/1: "Evidence %s."
  p/0: "Proposition p."
  q/0: "Conclusion q."
argument_schemes:
  - id: s
    variables: [X]
    premises: [given(X), X]
    conclusions: [q]
`
	for _, param := range []string{"¬p", "not(p)", "¬¬¬p", "not(¬¬p)"} {
		for _, premise := range []string{"given(¬p)", "given(not(p))"} {
			ag := readNegationGraph(t, theory+`statements:
  "`+premise+`": Evidence.
  ¬p: Not p.
  q: Conclusion q.
arguments:
  a1:
    scheme: s
    parameters: ["`+param+`"]
    premises: ["`+premise+`", "¬p"]
    conclusion: q
`)
			if problems := validation.Validate(ag); len(problems) != 0 {
				t.Errorf("parameter %s, premise %s: %+v", param, premise, problems)
			}
		}
	}
}
