package game

import (
	"strings"
	"testing"

	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/nascq"
)

// The analogies' correspondence, as the game types it (the D047 review of
// change 6 (a), rounds 2 and 3, GAME #5). corresponds/2 pairs two claims in
// argument from analogy and a fortiori, and two actions in the practical
// analogies (D001: P2 says of C2 what P1 says of C1, and X2 is to A2 what X1
// was to A1). The extended layer types the practical analogies' X1, the
// action taken in the source situation, a name (entity: it need not be one of
// the profile's actions), and X2, the action the conclusion recommends, an
// action of the profile, and it writes the same types whatever the order of
// the schemes it reads (test_generate.py's
// test_the_correspondence_is_typed_alike_in_either_order). On those types, in
// a game with a profile, the intended pairs are accepted; a claim where an
// action is typed is refused (P1: no declared action, and no declaration of a
// statement of the board), and so is an action where a claim is typed (P1:
// an action is no statement), the claim and the action played in either
// order.
func TestAnalogiesTypedPairs(t *testing.T) {
	extended := func(t *testing.T, g *fgame) *fgame {
		t.Helper()
		if err := g.gs.Adapter.AddTheory(data.ExtendedYAML); err != nil {
			t.Fatal(err)
		}
		if err := g.gs.NASCQ.Extend(data.ExtendedNASCQ); err != nil {
			t.Fatal(err)
		}
		return g
	}
	practical := func(scheme, x1, x2 string) nascq.ProposedAction {
		return support(scheme, vb("A1", "the_tobacco_debate", "A2", "the_meat_debate", "X1", x1, "X2", x2))
	}
	premises := func(g *fgame, arg string) string {
		var ps []string
		for _, p := range g.gs.Adapter.Graph.Arguments[arg].Premises {
			ps = append(ps, p.Stmt.Id)
		}
		return strings.Join(ps, " ")
	}
	const sugar, meatUse = "the_sugar_tax_cut_sugar_use", "the_meat_tax_cuts_meat_use"
	claims := vb("P1", sugar, "P2", meatUse, "C1", "the_sugar_tax", "C2", "the_meat_tax")
	with := func(b map[string]string, kv ...string) map[string]string {
		c := vb(kv...)
		for k, v := range b {
			if _, set := c[k]; !set {
				c[k] = v
			}
		}
		return c
	}
	for _, gid := range []string{"AS:practical_analogy_positive", "AS:practical_analogy_negative", "AS:a_fortiori"} {
		g := extended(t, newFGame(t))
		if s := g.gs.NASCQ.GetScheme(gid); s == nil {
			t.Fatalf("%s is not in the extended layer", gid)
		}
	}
	vars := func(g *fgame, gid string) string {
		s := g.gs.NASCQ.GetScheme(gid)
		var out []string
		for _, v := range nascq.SortedStringKeys(s.Variables) {
			out = append(out, v+"="+s.Variables[v].Type)
		}
		return strings.Join(out, " ")
	}
	t.Run("types", func(t *testing.T) {
		g := extended(t, newFGame(t))
		for gid, want := range map[string]string{
			"AS:analogy":                    "C1=case C2=case P1=proposition P2=proposition",
			"AS:a_fortiori":                 "C1=case C2=case P1=proposition P2=proposition",
			"AS:practical_analogy_positive": "A1=case A2=case X1=entity X2=action",
			"AS:practical_analogy_negative": "A1=case A2=case X1=entity X2=action",
		} {
			if got := vars(g, gid); got != want {
				t.Errorf("%s types %s, want %s", gid, got, want)
			}
		}
	})
	t.Run("the intended pairs", func(t *testing.T) {
		g := extended(t, newFGame(t))
		an := g.an()
		if got := premises(g, an); got != "similar_to(the_sugar_tax,the_meat_tax) in_case(the_sugar_tax_cut_sugar_use,the_sugar_tax) corresponds(the_sugar_tax_cut_sugar_use,the_meat_tax_cuts_meat_use)" {
			t.Fatalf("the analogy's premises: %s", got)
		}
		af := g.play("Pro", support("AS:a_fortiori", vb("P1", "the_sugar_tax_cut_sugar_use", "P2", "the_meat_tax_cuts_meat_use_more",
			"C1", "the_sugar_tax", "C2", "the_meat_tax")))
		if got := g.conclusion(af); got != "the_meat_tax_cuts_meat_use_more" {
			t.Fatalf("a fortiori concludes %s", got)
		}
		// The source action in words, X2 the agent's action (an alias read as it).
		pos := g.play("Pro", practical("AS:practical_analogy_positive", "taxing tobacco", "meat tax"))
		if got := g.conclusion(pos); got != shouldTax {
			t.Fatalf("the positive practical analogy concludes %s", got)
		}
		if got := premises(g, pos); !strings.Contains(got, "corresponds(taxing_tobacco,tax_meat)") {
			t.Fatalf("its premises: %s", got)
		}
		neg := g.play("Con", practical("AS:practical_analogy_negative", "subsidising sugar", "subsidy_plants"))
		if got := g.conclusion(neg); got != "¬should_be_performed(subsidy_plants)" {
			t.Fatalf("the negative practical analogy concludes %s", got)
		}
		// X1 may be an action of the profile too, as the same measure taken
		// elsewhere is.
		g.play("Pro", practical("AS:practical_analogy_positive", "tax_meat", "tax_meat"))
	})
	t.Run("a claim where an action is typed", func(t *testing.T) {
		for _, x2 := range []string{meatUse, "brings_about(tax_meat,emissions_fall)", "the meat tax cuts meat use"} {
			for _, gid := range []string{"AS:practical_analogy_positive", "AS:practical_analogy_negative"} {
				g := extended(t, newFGame(t))
				g.an() // the claim on the board first
				player := map[string]string{"AS:practical_analogy_positive": "Pro", "AS:practical_analogy_negative": "Con"}[gid]
				g.refuse(player, practical(gid, "taxing tobacco", x2), "P1")
				if !strings.Contains(g.gs.LastRejection, "is no declared action") {
					t.Fatalf("%s with X2 %s: %s", gid, x2, g.gs.LastRejection)
				}
				// Nor can a declaration make the claim on the board an action.
				if x2 == meatUse {
					a := practical(gid, "taxing tobacco", x2)
					a.Declare = []nascq.ActionDecl{{ID: x2, Actor: DefaultAgent}}
					g.refuse(player, a, "P1")
					if !strings.Contains(g.gs.LastRejection, "is a statement of the board: a claim is no action") {
						t.Fatalf("%s declaring %s: %s", gid, x2, g.gs.LastRejection)
					}
				}
			}
		}
		// A new name declared an action is the agent's new action, as before.
		g := extended(t, newFGame(t))
		a := practical("AS:practical_analogy_positive", "taxing tobacco", "levy_on_meat")
		a.Declare = []nascq.ActionDecl{{ID: "levy_on_meat", Actor: DefaultAgent}}
		g.play("Pro", a)
	})
	t.Run("an action where a claim is typed", func(t *testing.T) {
		for _, tc := range []struct {
			scheme string
			b      map[string]string
		}{
			{"AS:analogy", with(claims, "P2", "subsidy_plants")},
			{"AS:analogy", with(claims, "P1", "tax_meat")},
			{"AS:analogy", with(claims, "P1", "meat tax")}, // an alias, compared as atoms
			{"AS:analogy", with(claims, "P2", "farmers_strike")},
			{"AS:a_fortiori", with(claims, "P1", "tax_meat")},
			{"AS:a_fortiori", with(claims, "P2", "subsidy_plants")},
			{"AS:expert_opinion", vb("W", "dr_lee", "D", "economics", "S", "tax_meat")},
		} {
			g := extended(t, newFGame(t))
			g.play("Pro", practical("AS:practical_analogy_positive", "taxing tobacco", "tax_meat")) // the action argued first
			g.refuse("Con", support(tc.scheme, tc.b), "P1")
			if !strings.Contains(g.gs.LastRejection, "which is no statement") {
				t.Fatalf("%s %v: %s", tc.scheme, tc.b, g.gs.LastRejection)
			}
		}
		// A claim about the action is a statement.
		g := extended(t, newFGame(t))
		g.play("Pro", support("AS:analogy", with(claims, "P2", "brings_about(tax_meat,emissions_fall)")))
		// On a move with a target the answer variable is the answer's: the
		// value given for it is not read (A10.5).
		g = extended(t, newFGame(t))
		c1 := g.c1()
		g.play("Pro", answer("support", "CQ:likelihood", "AS:analogy", c1, with(analogyCases(), "P2", "tax_meat")))
	})
	t.Run("X1 is a name", func(t *testing.T) {
		// The game types X1 a name: it does not tell a source action in words
		// from a claim in words, and a formula given for it is one atom, as for
		// every variable of a type other than proposition (D181).
		g := extended(t, newFGame(t))
		pos := g.play("Pro", practical("AS:practical_analogy_positive", "brings_about(tax_meat,emissions_fall)", "tax_meat"))
		if got := premises(g, pos); !strings.Contains(got, "corresponds(brings_about_tax_meat_emissions_fall,tax_meat)") {
			t.Fatalf("its premises: %s", got)
		}
	})
	t.Run("no profile", func(t *testing.T) {
		// P1 is a rule of the profile: a game made before it plays as it did.
		g := extended(t, newFGameNoProfile(t))
		g.play("Pro", support("AS:analogy", with(claims, "P2", "subsidy_plants")))
	})
}
