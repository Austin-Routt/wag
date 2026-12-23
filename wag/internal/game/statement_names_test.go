package game

import "testing"

// D182: a formula's atoms are written as a value of words is, so a value
// and its negation name one issue whatever their spelling (pA is pa, and ¬pA
// is ¬pa); before, pA and ¬pA were two unrelated statements.
func TestStatementNamesCanonicalInFormulas(t *testing.T) {
	for _, pair := range [][3]string{{"pA", "¬pA", "pa"}, {"p__q", "¬p__q", "p_q"}, {"Wage freeze", "¬wage_freeze", "wage_freeze"}} {
		t.Run(pair[0], func(t *testing.T) {
			g := statementGame(t)
			a := g.Adapter.Graph.Arguments[play(t, g, genericStep("x", pair[0]))].Conclusion
			b := g.Adapter.Graph.Arguments[play(t, g, genericStep("y", pair[1]))].Conclusion
			if a.Id != pair[2] || b.Id != "¬"+pair[2] || a.Issue == nil || a.Issue != b.Issue {
				t.Fatalf("%q is %q and %q is %q, not one issue", pair[0], a.Id, pair[1], b.Id)
			}
		})
	}
}
