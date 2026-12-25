package game

import (
	"testing"

	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/nascq"
)

// The causal bridge's strength, in play (the D047 review of change 6 (a),
// round 3, D186 1). D186's example 45, its own text: closing the factory puts
// three hundred people out of work (brings_about(A,E)), and job losses on that
// scale empty a small town's shops (causes(E,G)), so closing it empties the
// shops (bridge_from_causal_chain, brings_about(A,G)). Beside it the modal
// use, bridge_from_causal_chain_modal, from may_bring_about(A,E) and the same
// causes(E,G) to may_bring_about(A,G). The two share the link causes(E,G) and
// the exception interference(E,G). A player who grants that job losses tend
// to empty shops, but disputes that the tendency is strong enough for the
// outright conclusion (D036: strength relative to the conclusion), and
// alleges no interference, makes the challenge at the outright bridge's
// inference: an undercutter of that argument alone, undercut(<the bridge>),
// with partial_ground (C036: its grounds are about some cases alone, and its
// conclusion reaches this one; A fixed to the target, D184) or with Other.
// It defeats the outright use, and the modal use keeps its force, its link
// and its exception untouched. Undermining the shared link, or arguing the
// shared exception, defeats both; so does the extended game's own strength
// question of cause to effect, 28 CQ1, which it asks at the shared
// causes(E1,E2) (recorded here for the report; the bridges' derived questions
// are not asked, D007).
func TestCausalBridgeStrengthAtTheInference(t *testing.T) {
	const (
		link     = "causes(job_losses,empty_shops)"
		outright = "brings_about(close_the_factory,empty_shops)"
		possible = "may_bring_about(close_the_factory,empty_shops)"
	)
	board := func(t *testing.T) (g *fgame, b, m string) {
		t.Helper()
		g = newFGame(t)
		if err := g.gs.Adapter.AddTheory(data.ExtendedYAML); err != nil {
			t.Fatal(err)
		}
		if err := g.gs.NASCQ.Extend(data.ExtendedNASCQ); err != nil {
			t.Fatal(err)
		}
		a := support("AS:bridge_from_causal_chain", vb("A", "close_the_factory", "E", "job_losses", "G", "empty_shops"))
		a.Declare = []nascq.ActionDecl{{ID: "close_the_factory", Actor: DefaultAgent}}
		b = g.play("Pro", a)
		m = g.play("Pro", support("AS:bridge_from_causal_chain_modal", vb("A", "close_the_factory", "E", "job_losses", "G", "empty_shops")))
		for _, arg := range []string{b, m} {
			if !g.gs.Bridge().PremiseExists(arg, link) {
				t.Fatalf("%s does not have the premise %s", arg, link)
			}
		}
		g.inForce(b, m)
		g.mustIn(outright)
		g.mustIn(possible)
		return g, b, m
	}
	undercut := func(scheme, target string, bindings map[string]string) nascq.ProposedAction {
		return nascq.ProposedAction{Type: "attack", AttackType: "undercutter", SchemeID: scheme, TargetArgID: target, VariableBindings: bindings}
	}
	for _, tc := range []struct {
		name   string
		scheme string
		b      map[string]string
	}{
		{"partial_ground", "AS:partial_ground", vb("K", "the towns where job losses on that scale emptied the shops")},
		{"Other", nascq.OtherSchemeID, vb("P1", "job losses on that scale empty a small town's shops only now and then, too seldom for an outright conclusion")},
	} {
		t.Run("the strength challenged at the outright bridge's inference with "+tc.name, func(t *testing.T) {
			g, b, m := board(t)
			u := g.play("Con", undercut(tc.scheme, b, tc.b))
			if got := g.conclusion(u); got != "undercut("+b+")" {
				t.Fatalf("the challenge concludes %s", got)
			}
			g.outOfForce(b)
			g.mustNotIn(outright)
			g.inForce(m)
			g.mustIn(possible)
			g.mustIn(link) // granted: a tendency
		})
	}
	t.Run("the shared link undermined defeats both", func(t *testing.T) {
		g, b, m := board(t)
		g.play("Con", about("attack", nascq.OtherSchemeID, link, vb("P1", "job losses do not empty shops at all")))
		g.mustNotIn(link)
		g.outOfForce(b, m)
	})
	t.Run("the shared exception argued defeats both", func(t *testing.T) {
		g, b, m := board(t)
		g.play("Con", answer("attack", "CQ:bridge_from_causal_chain:walton.interference", nascq.OtherSchemeID, b,
			vb("P1", "a new employer is hiring the same people next month")))
		g.mustIn("interference(job_losses,empty_shops)")
		g.outOfForce(b, m)
	})
	t.Run("cause to effect's strength question, asked at the shared link, defeats the modal use too", func(t *testing.T) {
		g, _, _ := board(t)
		c := g.play("Pro", support("AS:cause_to_effect", vb("E1", "job_losses", "E2", "empty_shops")))
		cm := g.play("Pro", support("AS:cause_to_effect_modal", vb("E1", "job_losses", "E2", "empty_shops")))
		g.inForce(c, cm)
		q := ask("CQ:cause_to_effect:28.CQ1", c)
		g.play("Con", q)
		g.outOfForce(c, cm)
	})
}
