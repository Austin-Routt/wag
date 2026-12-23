package game

import (
	"strings"
	"testing"

	"github.com/carneades/carneades-4/src/engine/caes"
	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/nascq"
)

func statementGame(t *testing.T) *GameState {
	t.Helper()
	g := newDataGame(t, "Pro", "Con")
	if err := g.Adapter.AddTheory(data.ExtendedYAML); err != nil {
		t.Fatal(err)
	}
	if err := g.NASCQ.Extend(data.ExtendedNASCQ); err != nil {
		t.Fatal(err)
	}
	return g
}

func genericStep(a, b string) nascq.ProposedAction {
	return nascq.ProposedAction{Type: "support", SchemeID: "AS:defeasible_modus_ponens", VariableBindings: map[string]string{"A": a, "B": b}}
}

// D181 makes opposite premises possible. Two equal presumptions tie under
// PE, while an argument outweighs the presumption of its opposite.
func TestStatementPremiseOpposites(t *testing.T) {
	for _, tc := range []struct {
		first, second string
		q             caes.Label
	}{
		{"p", "¬p", caes.Out}, {"¬p", "p", caes.Out}, {"p", "¬q", caes.In},
	} {
		t.Run(tc.first+"_"+tc.second, func(t *testing.T) {
			g := statementGame(t)
			play(t, g, genericStep(tc.first, "q"))
			if g.Adapter.Graph.Statements["q"].Label != caes.In {
				t.Fatal("unsupported initial result")
			}
			play(t, g, genericStep(tc.second, "r"))
			s := g.Adapter.Graph.Statements
			if s["q"].Label != tc.q || s["r"].Label != caes.Out || s[tc.second].Label != caes.Out {
				t.Fatalf("unexpected labels %v", g.Adapter.StatementLabels())
			}
		})
	}
}

func TestStatementValuesRefusedBeforeMutation(t *testing.T) {
	for _, v := range []string{"q)", "possible_goal([unknown(x)])", "possible_goal([not(x)])", "undercut(a1)", "¬(undercut(a12))"} {
		t.Run(v, func(t *testing.T) {
			g := statementGame(t)
			before := g.Adapter.Fingerprint()
			r, err := g.ExecuteTurn(genericStep("p", v))
			if err != nil || r.Accepted || !strings.HasPrefix(r.Error, "S2:") || before != g.Adapter.Fingerprint() {
				t.Fatalf("move %+v, error %v, invariants %v", r, err, g.CheckInvariants())
			}
		})
	}
}

// A user argument for an existing undercutter is a main argument. Only
// the scheme's automatically generated exception arguments are unowned.
func TestStatementUndercutRole(t *testing.T) {
	g := statementGame(t)
	target := play(t, g, genericStep("p", "q"))
	id := play(t, g, genericStep("s", carneades.UndercutterID(target)))
	a := g.Adapter.Graph.Arguments[id]
	if carneades.ArgumentRole(a) != carneades.RoleMain || g.Adapter.ArgumentOwner(id) != "Con" || g.Adapter.Graph.Statements["q"].Label != caes.Out {
		t.Fatalf("role %q, owner %q, labels %v", carneades.ArgumentRole(a), g.Adapter.ArgumentOwner(id), g.Adapter.StatementLabels())
	}
}

func TestStatementFixedPolarity(t *testing.T) {
	g := statementGame(t)
	play(t, g, genericStep("s", "reason_in_favor(p)"))
	a := nascq.ProposedAction{Type: "support", SchemeID: "AS:popular_opinion", TargetStmtID: "reason_in_favor(p)", VariableBindings: map[string]string{"A": "¬p"}}
	before := g.Adapter.Fingerprint()
	if r, err := g.ExecuteTurn(a); err != nil || r.Accepted || !strings.HasPrefix(r.Error, "S9:") || before != g.Adapter.Fingerprint() {
		t.Fatalf("a fixed p must not agree with ¬p: %+v, %v", r, err)
	}
	a.VariableBindings["A"] = "¬¬p"
	play(t, g, a)
}

// P6 applies to a move that puts an argument for the undercutter on the
// board, including the presumption of a newly expressible premise.
func TestStatementGroundOnBridge(t *testing.T) {
	for _, place := range []string{"conclusion", "premise"} {
		t.Run(place, func(t *testing.T) {
			g := newFGame(t)
			if err := g.gs.Adapter.AddTheory(data.ExtendedYAML); err != nil {
				t.Fatal(err)
			}
			if err := g.gs.NASCQ.Extend(data.ExtendedNASCQ); err != nil {
				t.Fatal(err)
			}
			g.mPlus("demand_falls")
			bridge := g.bPlus("demand_falls")
			u := carneades.UndercutterID(bridge)
			a := genericStep("s", u)
			if place == "premise" {
				a = genericStep(u, "r")
			}
			g.refuse("Con", a, "P6")
			a.Ground = nascq.GroundOther
			g.play("Con", a)
			g.outOfForce(bridge)
		})
	}
}
