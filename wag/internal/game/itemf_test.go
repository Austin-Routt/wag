package game

// Item F (docs/c5-item-f.md): the answer contract per route, on the data the
// game ships. Each case's outcome was written in that page, and committed,
// before its test ran; the cases are named as there.

import (
	"encoding/json"
	"fmt"
	"os"
	"sort"
	"strings"
	"testing"

	caes "github.com/carneades/carneades-4/src/engine/caes"
	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/nascq"
)

// fgame is item F's board: the shipped data with Other on, any premise open
// to challenge, no turn limit, Pro and Con, and the profile of the page.
type fgame struct {
	t  *testing.T
	gs *GameState
}

func itemfProfile() *Profile {
	p := DefaultProfile()
	p.Actors = append(p.Actors, ProfileActor{ID: "farmers", Text: "farmers"})
	p.Actions = []ProfileAction{
		{ID: "tax_meat", Actor: DefaultAgent, Aliases: []string{"meat_tax"}},
		{ID: "subsidy_plants", Actor: DefaultAgent},
		{ID: "farmers_strike", Actor: "farmers"},
	}
	return p
}

func newFGame(t *testing.T) *fgame {
	t.Helper()
	return newFGameOn(t, data.CoreYAML, data.SchemesJSON, data.CQsJSON, data.EdgesJSON)
}

// newFGameBeforeMark is newFGame on the game's data before change 6 (a)
// marked sign's warrant to a practical conclusion unreviewed
// (data/frozen/8768b69a348c00dc): with no mark, P5 goes by D099 (3)'s route
// alone, as the games recorded on that data were played.
func newFGameBeforeMark(t *testing.T) *fgame {
	t.Helper()
	const dir = "../../data/frozen/8768b69a348c00dc/"
	read := func(p string) []byte {
		b, err := os.ReadFile(dir + p)
		if err != nil {
			t.Fatal(err)
		}
		return b
	}
	return newFGameOn(t, read("schemes/core.yml"), read("nascq/schemes.json"), read("nascq/critical_questions.json"), read("nascq/edges.json"))
}

func newFGameOn(t *testing.T, core, schemes, cqs, edges []byte) *fgame {
	t.Helper()
	ad, err := carneades.NewAdapterFromYAML(core)
	if err != nil {
		t.Fatal(err)
	}
	n, err := nascq.LoadFromBytes(schemes, cqs, edges)
	if err != nil {
		t.Fatal(err)
	}
	cfg := DefaultGameConfig()
	cfg.MaxTurns = 0
	cfg.AbstentionThreshold = 1000
	cfg.AllowOther = true
	cfg.AnyPremise = true
	cfg.Profile = itemfProfile()
	return &fgame{t: t, gs: NewGame(cfg, ad, n, []string{"Pro", "Con"})}
}

// turnOf passes turns until the player named is to move.
func (g *fgame) turnOf(player string) {
	g.t.Helper()
	for i := 0; g.gs.ActivePlayer().ID != player; i++ {
		if i > 2 {
			g.t.Fatalf("%s never gets the turn", player)
		}
		if r, err := g.gs.ExecuteTurn(nascq.ProposedAction{Type: "abstain"}); err != nil || !r.Accepted {
			g.t.Fatalf("a pass: %v %+v", err, r)
		}
	}
}

// play makes a move that must be accepted and returns its main argument.
func (g *fgame) play(player string, a nascq.ProposedAction) string {
	g.t.Helper()
	g.turnOf(player)
	r, err := g.gs.ExecuteTurn(a)
	if err != nil || !r.Accepted {
		g.t.Fatalf("%s: %s %s %s (%v) refused: %v %q", player, a.Type, a.AnswersCQID, a.SchemeID, a.VariableBindings, err, g.gs.LastRejection)
	}
	if errs := g.gs.CheckInvariants(); len(errs) > 0 {
		g.t.Fatalf("after %s's %s %s: %v", player, a.Type, a.AnswersCQID, errs)
	}
	if len(r.ArgIDs) == 0 {
		return ""
	}
	return r.ArgIDs[0]
}

// refuse makes a move that must be refused by the rule named (the start of
// the refusal), leaving the game as state() renders it, and the turn, as
// they were: a rule's refusal (S, P, Q, G) adds one record to the move
// history, with its penalty. Adapter and cycle-check refusals add an
// audit-only record without a score or turn effect.
func (g *fgame) refuse(player string, a nascq.ProposedAction, rule string) {
	g.t.Helper()
	g.turnOf(player)
	before, n := g.state(), len(g.gs.MoveHistory)
	r, err := g.gs.ExecuteTurn(a)
	if err != nil {
		g.t.Fatalf("%s: %s %s %s: %v", player, a.Type, a.AnswersCQID, a.SchemeID, err)
	}
	if r.Accepted || !strings.HasPrefix(g.gs.LastRejection, rule) {
		g.t.Fatalf("%s: %s %s %s (%v): accepted %v, %q; want a refusal by %s", player, a.Type, a.AnswersCQID, a.SchemeID,
			a.VariableBindings, r.Accepted, g.gs.LastRejection, rule)
	}
	if after := g.state(); after != before {
		g.t.Fatalf("the refusal changed the game:\nbefore:\n%s\nafter:\n%s", before, after)
	}
	// A rule's refusal (S, P, Q, G) is recorded once, with its penalty; the
	// adapter's refusal and the cycle check's retain their zero cost
	// (step 7, W-3) but are now captured as audit-only records.
	added := g.gs.MoveHistory[n:]
	if ruleRefusal(rule) {
		if len(added) != 1 || added[0].Rejection == "" || added[0].ScoreDelta != g.gs.Config.Scoring.InvalidActionPenalty {
			g.t.Fatalf("a rule's refusal is recorded once, with its penalty: %+v", added)
		}
	} else if len(added) != 1 || added[0].Rejection == "" || !added[0].AuditOnly || added[0].ScoreDelta != 0 {
		g.t.Fatalf("graph refusal must be recorded with its established zero cost: %+v", added)
	}
	if g.gs.ActivePlayer().ID != player {
		g.t.Fatalf("the refusal passed the turn")
	}
}

// state is the game as a refusal must leave it: every statement with its
// label and text, the issues, the assumptions, the questioned statements,
// the open questions, every argument with its conclusion, premises,
// undercutter and weight, the profile, and the number of accepted moves.
func (g *fgame) state() string {
	var b strings.Builder
	gr := g.gs.Adapter.Graph
	ids := make([]string, 0, len(gr.Statements))
	for id := range gr.Statements {
		ids = append(ids, id)
	}
	sort.Strings(ids)
	for _, id := range ids {
		fmt.Fprintf(&b, "s %s %v %q\n", id, gr.Statements[id].Label, gr.Statements[id].Text)
	}
	var issues []string
	for id, is := range gr.Issues {
		var pos []string
		for _, p := range is.Positions {
			pos = append(pos, p.Id)
		}
		issues = append(issues, fmt.Sprintf("%s %v %v", id, pos, is.Standard))
	}
	sort.Strings(issues)
	assumed := append([]string(nil), gr.Assumptions...)
	sort.Strings(assumed)
	questioned := append([]string(nil), gr.Questioned...)
	sort.Strings(questioned)
	fmt.Fprintf(&b, "issues %v\nassumptions %v\nquestioned %v\n", issues, assumed, questioned)
	for _, q := range g.gs.Questions {
		fmt.Fprintf(&b, "question %+v\n", q)
	}
	ids = ids[:0]
	for id := range gr.Arguments {
		ids = append(ids, id)
	}
	sort.Strings(ids)
	for _, id := range ids {
		a := gr.Arguments[id]
		var prem []string
		for _, p := range a.Premises {
			if p.Stmt != nil {
				prem = append(prem, p.Stmt.Id)
			}
		}
		uc := ""
		if a.Undercutter != nil {
			uc = a.Undercutter.Id
		}
		fmt.Fprintf(&b, "a %s -> %s %v uc=%s w=%v\n", id, a.Conclusion.Id, prem, uc, a.Weight)
	}
	pj, _ := json.Marshal(g.gs.Profile)
	accepted := 0
	for _, m := range g.gs.MoveHistory {
		if m.Rejection == "" {
			accepted++
		}
	}
	fmt.Fprintf(&b, "profile %s\naccepted moves %d\n", pj, accepted)
	return b.String()
}

func (g *fgame) label(stmt string) caes.Label {
	if s := g.gs.Adapter.Graph.Statements[stmt]; s != nil {
		return s.Label
	}
	return caes.Out
}

// in reports whether the statement is In.
func (g *fgame) in(stmt string) bool { return g.label(stmt) == caes.In }

// mustIn and mustNotIn check a statement's label.
func (g *fgame) mustIn(stmt string) {
	g.t.Helper()
	if !g.in(stmt) {
		g.t.Fatalf("%s is %v, want In", stmt, g.label(stmt))
	}
}

func (g *fgame) mustNotIn(stmt string) {
	g.t.Helper()
	if g.in(stmt) {
		g.t.Fatalf("%s is In", stmt)
	}
}

// mustOut checks that a statement is on the board and Out (not Undecided).
func (g *fgame) mustOut(stmt string) {
	g.t.Helper()
	if s := g.gs.Adapter.Graph.Statements[stmt]; s == nil || s.Label != caes.Out {
		g.t.Fatalf("%s is %v, want Out", stmt, g.label(stmt))
	}
}

// ruleRefusal tells whether a refusal is a rule's (S0 to S9, P1 to P5, Q1,
// Q2, G1), which the history records with its penalty.
func ruleRefusal(rule string) bool {
	return len(rule) >= 2 && strings.ContainsRune("SPQG", rune(rule[0])) && rule[1] >= '0' && rule[1] <= '9'
}

// answeredBy checks that the questions named, asked of the argument, are
// closed by the argument given.
func (g *fgame) answeredBy(target, by string, cqs ...string) {
	g.t.Helper()
	found := 0
	for _, q := range g.gs.Questions {
		for _, cq := range cqs {
			if q.TargetArgID == target && q.CQID == cq {
				found++
				if q.AnsweredBy != by {
					g.t.Fatalf("%s of %s is answered by %q, not %s", cq, target, q.AnsweredBy, by)
				}
			}
		}
	}
	if found != len(cqs) {
		g.t.Fatalf("%d of the questions %v were asked of %s", found, cqs, target)
	}
}

// inForce and outOfForce check an argument's weight (standing).
func (g *fgame) inForce(names ...string) {
	g.t.Helper()
	for _, id := range names {
		if !g.gs.standing(id) {
			g.t.Fatalf("argument %s is out of force", id)
		}
	}
}

func (g *fgame) outOfForce(names ...string) {
	g.t.Helper()
	for _, id := range names {
		if g.gs.Adapter.Graph.Arguments[id] == nil {
			g.t.Fatalf("argument %s is not on the board", id)
		}
		if g.gs.standing(id) {
			g.t.Fatalf("argument %s is in force", id)
		}
	}
}

// recordedRebuttal checks that the last move is recorded as the answer to
// cq of target, made with scheme: a rebuttal, accepted (item F, A7.1r).
func (g *fgame) recordedRebuttal(cq, target, scheme string) {
	g.t.Helper()
	m := g.gs.MoveHistory[len(g.gs.MoveHistory)-1]
	if a := m.Action; a.Type != "attack" || a.AnswersCQID != cq || a.TargetArgID != target || a.SchemeID != scheme ||
		a.AttackType != "rebuttal" || m.Rejection != "" || len(m.ArgIDs) == 0 {
		g.t.Fatalf("the move is recorded as %s %q %s at %s with %s (refused %q, arguments %v); want a rebuttal answering %s of %s with %s",
			a.Type, a.AttackType, a.AnswersCQID, a.TargetArgID, a.SchemeID, m.Rejection, m.ArgIDs, cq, target, scheme)
	}
}

func (g *fgame) conclusion(arg string) string {
	g.t.Helper()
	a := g.gs.Adapter.Graph.Arguments[arg]
	if a == nil {
		g.t.Fatalf("argument %s is not on the board", arg)
	}
	return a.Conclusion.Id
}

// The page's moves.
const (
	shouldTax = "should_be_performed(tax_meat)"
	brings1   = "brings_about(tax_meat,emissions_fall)"
	bad1      = "bad_outweighs(tax_meat,emissions_fall)"
	slight1   = "too_slight(tax_meat,emissions_fall)"
	worthDF   = "worth_finding_out_first(tax_meat,demand_falls)"
)

// analogyCases are the bindings of an analogy made where its target fixes
// P2, its answer variable: the claim that held in the source case and the
// two cases (the two-case form since change 6 (a), D001).
func analogyCases() map[string]string {
	return vb("P1", "the_sugar_tax_cut_sugar_use", "C1", "the_sugar_tax", "C2", "the_meat_tax")
}

func vb(kv ...string) map[string]string {
	m := map[string]string{}
	for i := 0; i+1 < len(kv); i += 2 {
		m[kv[i]] = kv[i+1]
	}
	return m
}

func support(scheme string, b map[string]string) nascq.ProposedAction {
	return nascq.ProposedAction{Type: "support", SchemeID: scheme, VariableBindings: b}
}

func about(typ, scheme, stmt string, b map[string]string) nascq.ProposedAction {
	return nascq.ProposedAction{Type: typ, SchemeID: scheme, TargetStmtID: stmt, VariableBindings: b}
}

func ask(cq, arg string) nascq.ProposedAction {
	return nascq.ProposedAction{Type: "question", AnswersCQID: cq, TargetArgID: arg}
}

func (g *fgame) c1() string {
	return g.play("Pro", support("AS:consequences", vb("A", "tax_meat", "G", "emissions_fall")))
}
func (g *fgame) c2() string {
	return g.play("Pro", support("AS:consequences", vb("A", "tax_meat", "G", "diets_healthier")))
}
func (g *fgame) c3() string {
	return g.play("Pro", support("AS:consequences", vb("A", "tax_meat", "G", "demand_falls")))
}
func (g *fgame) pr() string {
	return g.play("Pro", support("AS:practical_reasoning", vb("A", "tax_meat", "S1", "high_emissions", "S2", "low_emissions",
		"G", "emissions_fall", "V", "sustainability")))
}
func (g *fgame) pg() string {
	return g.play("Pro", support("AS:practical_reasoning_goal", vb("A", "tax_meat", "S1", "high_emissions", "S2", "low_emissions",
		"G", "emissions_fall")))
}
func (g *fgame) n1() string {
	return g.play("Con", support("AS:negative_consequences", vb("A", "tax_meat", "G", "food_costlier")))
}
func (g *fgame) n3() string {
	return g.play("Con", support("AS:negative_consequences", vb("A", "tax_meat", "G", "demand_falls")))
}
func (g *fgame) nm() string {
	return g.play("Con", support("AS:negative_consequences_modal", vb("A", "tax_meat", "G", "food_costlier")))
}

// an and s are the analogy and the sign of the board since change 6 (a)
// (docs/c5-item-f.md, A10 and A11).
func (g *fgame) an() string {
	return g.play("Pro", support("AS:analogy", vb("P1", "the_sugar_tax_cut_sugar_use", "P2", "the_meat_tax_cuts_meat_use",
		"C1", "the_sugar_tax", "C2", "the_meat_tax")))
}
func (g *fgame) s() string {
	return g.play("Pro", support("AS:sign", vb("A", "smoke_seen", "B", "fire_nearby")))
}
func (g *fgame) mPlus(gv string) string {
	return g.play("Pro", support("AS:consequences_modal", vb("A", "tax_meat", "G", gv)))
}
func (g *fgame) bPlus(gv string) string {
	return g.play("Pro", support("AS:bridge_possible_good", vb("A", "tax_meat", "G", gv)))
}
func (g *fgame) mMinus() string {
	return g.play("Con", support("AS:negative_consequences_modal", vb("A", "tax_meat", "G", "demand_falls")))
}
func (g *fgame) bMinus() string {
	return g.play("Con", support("AS:bridge_possible_harm", vb("A", "tax_meat", "G", "demand_falls")))
}

func betterMeans(pr string, b map[string]string, comparison string) nascq.ProposedAction {
	a := answer("attack", "CQ:other_means", "AS:better_means", pr, b)
	a.Comparison = comparison
	return a
}

// A. The backup edges.
func TestItemFBackupEdges(t *testing.T) {
	t.Run("A1.1", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		ans := g.play("Con", answer("attack", "CQ:bad_outweighs", "AS:bad_outweighs_good", c1, vb("H", "food_costlier")))
		if got := g.conclusion(ans); got != bad1 {
			t.Fatalf("the answer concludes %s", got)
		}
		g.mustIn(bad1)
		g.outOfForce(c1)
		g.mustOut(shouldTax)
	})
	t.Run("A1.2", func(t *testing.T) {
		g := newFGame(t)
		c1, pr := g.c1(), g.pr()
		g.play("Con", answer("attack", "CQ:bad_outweighs", "AS:bad_outweighs_good", pr, vb("H", "food_costlier")))
		g.mustIn(bad1)
		g.outOfForce(c1, pr)
		g.mustOut(shouldTax)
	})
	t.Run("A1.2b", func(t *testing.T) {
		// A1.2 from the other side: the answer at c1 reaches pr through the
		// exception the two share (the check of step 8, N-7).
		g := newFGame(t)
		c1, pr := g.c1(), g.pr()
		g.play("Con", answer("attack", "CQ:bad_outweighs", "AS:bad_outweighs_good", c1, vb("H", "food_costlier")))
		g.mustIn(bad1)
		g.outOfForce(c1, pr)
		g.mustOut(shouldTax)
	})
	t.Run("A1.3", func(t *testing.T) {
		g := newFGame(t)
		c1, c2 := g.c1(), g.c2()
		g.play("Con", answer("attack", "CQ:bad_outweighs", "AS:bad_outweighs_good", c1, vb("H", "food_costlier")))
		g.outOfForce(c1)
		g.inForce(c2)
		g.mustIn(shouldTax)
	})
	t.Run("A1.3b", func(t *testing.T) {
		g := newFGame(t)
		c1, n1 := g.c1(), g.n1()
		g.play("Con", answer("attack", "CQ:bad_outweighs", "AS:bad_outweighs_good", c1, vb("H", "food_costlier")))
		g.outOfForce(c1)
		g.inForce(n1)
	})
	t.Run("A1.4", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.refuse("Con", answer("attack", "CQ:bad_outweighs", "AS:bad_outweighs_good", c1, vb("H", "food_costlier", "G", "diets_healthier")), "S9")
	})
	t.Run("A1.5", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.refuse("Con", answer("attack", "CQ:side_effect", "AS:bad_outweighs_good", c1, vb("H", "food_costlier")), "S5")
		g.refuse("Con", answer("attack", "CQ:too_slight", "AS:bad_outweighs_good", c1, vb("H", "food_costlier")), "S5")
	})
	t.Run("A1.6", func(t *testing.T) {
		g := newFGame(t)
		g.c1()
		g.refuse("Con", support("AS:bad_outweighs_good", vb("A", "tax_meat", "H", "food_costlier", "G", "emissions_fall")), "S1")
		g.refuse("Con", about("support", "AS:bad_outweighs_good", bad1, vb("H", "food_costlier")), "S1")
	})
	t.Run("A1.7", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.refuse("Con", answer("attack", "CQ:bad_outweighs", "AS:bad_outweighs_good", c1, vb()), "S2")
	})
	t.Run("A1.7b", func(t *testing.T) {
		// Added after the first run (G-unbound): a blank H names nothing.
		g := newFGame(t)
		c1 := g.c1()
		// A value with no letter or digit names nothing either (the check
		// of step 7, W-1): punctuation, a zero-width space, a byte order mark.
		for _, h := range []string{"", "  ", "?", "--", string(rune(0x200b)), string(rune(0xfeff))} {
			g.refuse("Con", answer("attack", "CQ:bad_outweighs", "AS:bad_outweighs_good", c1, vb("H", h)), "S2")
		}
		g.refuse("Pro", support("AS:consequences", vb("A", "tax_meat", "G", " ")), "S2")
	})
	t.Run("A1.8", func(t *testing.T) {
		g := newFGame(t)
		n1 := g.n1()
		g.refuse("Pro", answer("attack", "CQ:bad_outweighs", "AS:bad_outweighs_good", n1, vb("H", "emissions_fall")), "S3")
	})
	t.Run("A1.9", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.refuse("Con", answer("attack", "CQ:bad_outweighs", "AS:negative_consequences", c1, vb("A", "tax_meat", "G", "food_costlier")), "S5")
	})
	t.Run("A1.10", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		ans := g.play("Con", answer("attack", "CQ:bad_outweighs", "AS:bad_outweighs_good", c1, vb("H", "food_costlier")))
		g.play("Pro", about("attack", nascq.OtherSchemeID, "matters_more(food_costlier,emissions_fall)",
			vb("P1", "lower emissions matter more than dearer food")))
		g.outOfForce(ans)
		g.mustOut(bad1)
		g.inForce(c1)
		g.mustIn(shouldTax)
		g.play("Con", ask("CQ:likelihood", c1))
	})

	t.Run("A2.1", func(t *testing.T) {
		g := newFGame(t)
		n1 := g.n1()
		g.play("Pro", answer("attack", "CQ:good_outweighs", "AS:good_outweighs_bad", n1, vb("H", "emissions_fall")))
		g.mustIn("good_outweighs(tax_meat,food_costlier)")
		g.outOfForce(n1)
	})
	t.Run("A2.2", func(t *testing.T) {
		g := newFGame(t)
		n1, nm := g.n1(), g.nm()
		g.play("Pro", answer("attack", "CQ:good_outweighs", "AS:good_outweighs_bad", n1, vb("H", "emissions_fall")))
		g.outOfForce(n1, nm)
	})
	t.Run("A2.3", func(t *testing.T) {
		g := newFGame(t)
		n1 := g.n1()
		g.refuse("Pro", answer("attack", "CQ:opposite_consequences", "AS:good_outweighs_bad", n1, vb("H", "emissions_fall")), "S5")
	})
	t.Run("A2.4", func(t *testing.T) {
		g := newFGame(t)
		n1 := g.n1()
		g.refuse("Pro", answer("attack", "CQ:good_outweighs", "AS:good_outweighs_bad", n1, vb("H", "emissions_fall", "G", "diets_healthier")), "S9")
	})
	t.Run("A2.5", func(t *testing.T) {
		g := newFGame(t)
		n1 := g.n1()
		g.refuse("Pro", answer("attack", "CQ:good_outweighs", "AS:consequences", n1, vb("A", "tax_meat", "G", "emissions_fall")), "S5")
	})

	t.Run("A3.1", func(t *testing.T) {
		g := newFGame(t)
		pr := g.pr()
		g.play("Con", betterMeans(pr, vb("A2", "subsidy_plants"), "sooner"))
		g.mustIn("realize_more_effectively(decider,emissions_fall,tax_meat)")
		g.outOfForce(pr)
	})
	for _, c := range []struct {
		name, rule, comparison string
		b                      map[string]string
	}{
		{"A3.2", "P4", "sooner", vb("A2", "tax_meat")},
		{"A3.3", "P4", "sooner", vb("A2", "meat_tax")},
		{"A3.4", "P3", "sooner", vb("A2", "farmers_strike")},
		{"A3.5", "P4", "", vb("A2", "subsidy_plants")},
		{"A3.6", "S9", "sooner", vb("A2", "subsidy_plants", "G", "diets_healthier")},
		{"A3.7", "P2", "sooner", vb("A2", "subsidy_plants", "P", "farmers")},
		{"A3.8", "S2", "sooner", vb()},
	} {
		t.Run(c.name, func(t *testing.T) {
			g := newFGame(t)
			pr := g.pr()
			g.refuse("Con", betterMeans(pr, c.b, c.comparison), c.rule)
		})
	}
	t.Run("A3.9", func(t *testing.T) {
		g := newFGame(t)
		pr, c1 := g.pr(), g.c1()
		g.play("Con", betterMeans(pr, vb("A2", "subsidy_plants"), "sooner"))
		g.outOfForce(pr)
		g.inForce(c1)
		g.mustIn(shouldTax)
	})

	t.Run("A4.1", func(t *testing.T) {
		g := newFGame(t)
		mp := g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		mm := g.mMinus()
		bm := g.bMinus()
		c1 := g.c1()
		g.play("Con", answer("attack", "CQ:worth_finding_out_first", "AS:finding_out_first", bp, vb("I", "pilot_study")))
		g.mustIn(worthDF)
		g.outOfForce(bp, bm)
		g.inForce(mp, mm, c1)
		g.mustIn("may_be_worth_performing(tax_meat,demand_falls)")
		g.mustIn("may_be_unwise_to_perform(tax_meat,demand_falls)")
		g.mustIn(shouldTax)
	})
	t.Run("A4.2", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		g.refuse("Con", answer("attack", "CQ:worth_finding_out_first", "AS:finding_out_first", bp, vb()), "S2")
	})
	t.Run("A4.2b", func(t *testing.T) {
		// Added after the first run (G-unbound): a blank I names no
		// investigation, the bare claim of knowability D053 refuses.
		g := newFGame(t)
		g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		for _, i := range []string{"", "?", string(rune(0x200b))} {
			g.refuse("Con", answer("attack", "CQ:worth_finding_out_first", "AS:finding_out_first", bp, vb("I", i)), "S2")
		}
		pr := g.pr()
		// A blank action is no declared action: P1 refuses it first.
		for _, a2 := range []string{" ", "?"} {
			g.refuse("Con", betterMeans(pr, vb("A2", a2), "sooner"), "P1")
		}
		// A declaration whose id names nothing is refused (the check of step
		// 7, N-6).
		decl := betterMeans(pr, vb("A2", string(rune(0x200b))), "sooner")
		decl.Declare = []nascq.ActionDecl{{ID: string(rune(0x200b)), Actor: DefaultAgent}}
		g.refuse("Con", decl, "P1")
		// Where an action's name is written as the atom a blank value makes
		// (x_empty), the blank value still names no action (the check of
		// step 7, N-6).
		g2 := newFGame(t)
		g2.gs.Profile.Actions = append(g2.gs.Profile.Actions, ProfileAction{ID: "x empty", Actor: DefaultAgent})
		pr2 := g2.pr()
		g2.refuse("Con", betterMeans(pr2, vb("A2", " "), "sooner"), "P1")
	})
	t.Run("A4.3", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		// The answer form is refused by the question's own check, before the
		// move is placed (the game's check after placement is a second layer).
		g.refuse("Con", answer("attack", "CQ:worth_finding_out_first", nascq.OtherSchemeID, bp, vb("P1", "a study could settle it")),
			`S5: CQ "CQ:worth_finding_out_first" refuses Other as an answer`)
		g.refuse("Con", about("support", nascq.OtherSchemeID, worthDF, vb("P1", "a study could settle it")), "S5")
		g.refuse("Con", support(nascq.OtherSchemeID, vb("P1", "a study could settle it", "C", worthDF)), "S5")
		g.refuse("Con", support(nascq.OtherSchemeID, vb("P1", worthDF, "C", "the tax can wait")), "S5")
		g.play("Pro", about("attack", nascq.OtherSchemeID, worthDF, vb("P1", "the decision cannot wait")))
		g.refuse("Con", about("attack", nascq.OtherSchemeID, "¬"+worthDF, vb("P1", "a study could settle it")), "S5")
	})
	t.Run("A4.4", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		exp := g.play("Con", answer("attack", "CQ:worth_finding_out_first", "AS:expert_opinion", bp, vb("W", "dr_lee", "D", "food_economics")))
		g.mustIn(worthDF)
		g.outOfForce(bp)
		g.play("Pro", ask("CQ:expertise", exp))
		g.outOfForce(exp)
		g.mustOut(worthDF)
		g.inForce(bp)
	})
	t.Run("A4.5", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		g.mPlus("prices_rise")
		b2 := g.bPlus("prices_rise")
		g.play("Con", answer("attack", "CQ:worth_finding_out_first", "AS:finding_out_first", bp, vb("I", "pilot_study")))
		g.outOfForce(bp)
		g.inForce(b2)
	})
	t.Run("A4.6", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		g.mMinus()
		bp := g.bPlus("demand_falls")
		bm := g.bMinus()
		g.c1()
		ans := g.play("Con", answer("attack", "CQ:worth_finding_out_first", "AS:finding_out_first", bp, vb("I", "pilot_study")))
		q := ask(nascq.CQPremiseAcceptable, ans)
		q.TargetPremiseID = "settles_whether(pilot_study,tax_meat,demand_falls)"
		g.play("Pro", q)
		g.outOfForce(ans)
		g.mustOut(worthDF)
		g.inForce(bp, bm)
	})
	t.Run("A4.7", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		g.refuse("Con", ask("CQ:worth_finding_out_first", bp), "Q1")
	})
	t.Run("A4.8", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		g.refuse("Con", answer("attack", "CQ:worth_finding_out_first", "AS:sign", bp, vb("A", "a_pilot_is_planned")), "S5")
		g.refuse("Con", answer("attack", "CQ:worth_finding_out_first", "AS:analogy", bp, analogyCases()), "S5")
	})
	t.Run("A4.9", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		q := ask(nascq.CQPremiseAcceptable, bp)
		q.TargetPremiseID = "matters_to_decision(tax_meat,demand_falls)"
		g.play("Con", q)
		g.outOfForce(bp)
		by := g.play("Pro", about("support", nascq.OtherSchemeID, "matters_to_decision(tax_meat,demand_falls)",
			vb("P1", "whether demand falls decides whether the tax works")))
		g.inForce(bp)
		g.answeredBy(bp, by, nascq.CQPremiseAcceptable)
	})
	t.Run("A4.10", func(t *testing.T) {
		// The board needs the statement (first run: S7 with m+ alone).
		g := newFGame(t)
		g.mPlus("demand_falls")
		g.bPlus("demand_falls")
		g.refuse("Pro", about("support", "AS:consequences_modal", shouldTax, vb("A", "tax_meat", "G", "demand_falls")), "S9")
	})
	t.Run("A4.11", func(t *testing.T) {
		g := newFGame(t)
		g.bPlus("demand_falls")
		g.mustOut("may_be_worth_performing(tax_meat,demand_falls)")
		g.mustNotIn(shouldTax)
		g.mPlus("demand_falls")
		g.mustIn(shouldTax)
	})

	t.Run("A5.1", func(t *testing.T) {
		// Since change 6 (a) the first profile refuses this answer (A8.3,
		// D103: the shipped data marks sign's warrant); the route itself,
		// D009's backup edge, plays in a game with no profile (the
		// registration's amendment of 23 December).
		g := newFGameNoProfile(t)
		c1 := g.c1()
		ans := g.play("Con", answer("attack", "CQ:side_effect", "AS:sign", c1, vb("A", "food_banks_report_strain")))
		if got := g.conclusion(ans); got != "¬"+shouldTax {
			t.Fatalf("the answer concludes %s", got)
		}
		g.recordedRebuttal("CQ:side_effect", c1, "AS:sign") // as A7.1r
	})
	t.Run("A5.2", func(t *testing.T) {
		g := newFGame(t)
		pr := g.pr()
		g.play("Con", answer("attack", "CQ:possibility", "AS:sign", pr, vb("A", "the_budget_is_frozen")))
		g.mustOut("possible_bring_about(decider,tax_meat)")
		g.outOfForce(pr)
	})
	t.Run("A5.3", func(t *testing.T) {
		g := newFGame(t)
		pg := g.pg()
		g.play("Con", answer("attack", "CQ:goal_possible", "AS:sign", pg, vb("A", "emissions_rose_last_year")))
		g.mustOut("possible_goal(emissions_fall)")
		g.outOfForce(pg)
	})
	t.Run("A5.4", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.refuse("Con", answer("attack", "CQ:likelihood", "AS:sign", c1, vb("A", "the_market_is_flat")), "S5")
	})

	t.Run("A6.1", func(t *testing.T) {
		g := newFGame(t)
		n1 := g.n1()
		ans := g.play("Pro", answer("attack", "CQ:opposite_consequences", "AS:consequences", n1, vb("A", "tax_meat", "G", "emissions_fall")))
		if got := g.conclusion(ans); got != shouldTax {
			t.Fatalf("the answer concludes %s", got)
		}
		g.recordedRebuttal("CQ:opposite_consequences", n1, "AS:consequences") // as A7.1r
	})
	t.Run("A6.2", func(t *testing.T) {
		g := newFGame(t)
		n1 := g.n1()
		g.refuse("Pro", answer("attack", "CQ:opposite_consequences", "AS:negative_consequences", n1, vb("A", "tax_meat", "G", "jobs_lost")), "S5")
	})
}

// Change 6 (a) (docs/c5-item-f.md, A10 and A11): analogy's explicit backup
// edges and its counter-analogy (D057, D001), and sign's CQ:other_event at
// its exception more_reliable(A,B) (D002). Written before the tests ran.
func TestItemFChange6a(t *testing.T) {
	const meatUse = "the_meat_tax_cuts_meat_use"
	const reliable = "more_reliable(smoke_seen,fire_nearby)"
	t.Run("A10.1", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		ans := g.play("Pro", answer("support", "CQ:likelihood", "AS:analogy", c1, analogyCases()))
		if got := g.conclusion(ans); got != brings1 {
			t.Fatalf("the answer concludes %s", got)
		}
	})
	t.Run("A10.2", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		ans := g.play("Con", answer("attack", "CQ:bad_outweighs", "AS:analogy", c1, analogyCases()))
		if got := g.conclusion(ans); got != bad1 {
			t.Fatalf("the answer concludes %s", got)
		}
		g.mustIn(bad1)
		g.outOfForce(c1)
	})
	t.Run("A10.3", func(t *testing.T) {
		g := newFGame(t)
		an := g.an()
		ans := g.play("Con", answer("attack", "CQ:other_case", "AS:analogy", an,
			vb("P1", "the_soda_tax_left_soda_use_unchanged", "C1", "the_soda_tax", "C2", "the_meat_tax")))
		if got := g.conclusion(ans); got != "¬"+meatUse {
			t.Fatalf("the counter-analogy concludes %s", got)
		}
		g.inForce(an)
		g.mustNotIn(meatUse)
		g.recordedRebuttal("CQ:other_case", an, "AS:analogy")
	})
	// A10.3b to A10.3f and A10.6b, added after the D047 review of change 6
	// (a), round 3 (GAME #1, blocking), and written in the page before they
	// ran: the game binds the counter-analogy's C2 to the target's (S9).
	soda := func(c2 ...string) map[string]string {
		b := vb("P1", "the_soda_tax_left_soda_use_unchanged", "C1", "the_soda_tax")
		for _, c := range c2 {
			b["C2"] = c
		}
		return b
	}
	keptC2 := func(g *fgame, an string) {
		g.t.Helper()
		for _, w := range []string{"S9: Argument from Analogy at the conclusion of " + an,
			"argues to " + an + "'s target case", an + `'s C2 is the_meat_tax, not "`, "Leave C2 out: the game binds it"} {
			if !strings.Contains(g.gs.LastRejection, w) {
				g.t.Fatalf("the refusal does not say %q: %s", w, g.gs.LastRejection)
			}
		}
	}
	t.Run("A10.3b", func(t *testing.T) {
		g := newFGame(t)
		an := g.an()
		g.refuse("Con", answer("attack", "CQ:other_case", "AS:analogy", an, soda("the_tobacco_tax")), "S9")
		keptC2(g, an)
		if !strings.Contains(g.gs.LastRejection, `not "the_tobacco_tax"`) {
			t.Fatalf("the refusal does not name the value given: %s", g.gs.LastRejection)
		}
	})
	t.Run("A10.3c", func(t *testing.T) {
		g := newFGame(t)
		an := g.an()
		ans := g.play("Con", answer("attack", "CQ:other_case", "AS:analogy", an, soda()))
		if got := g.conclusion(ans); got != "¬"+meatUse {
			t.Fatalf("the counter-analogy concludes %s", got)
		}
		var prem []string
		for _, p := range g.gs.Adapter.Graph.Arguments[ans].Premises {
			prem = append(prem, p.Stmt.Id)
		}
		want := []string{"similar_to(the_soda_tax,the_meat_tax)", "in_case(the_soda_tax_left_soda_use_unchanged,the_soda_tax)",
			"corresponds(the_soda_tax_left_soda_use_unchanged,not(the_meat_tax_cuts_meat_use))"}
		if fmt.Sprint(prem) != fmt.Sprint(want) {
			t.Fatalf("the counter-analogy's premises are %v, want %v", prem, want)
		}
		const exc = "difference_against(the_soda_tax,the_meat_tax,not(the_meat_tax_cuts_meat_use))"
		if got := g.gs.Adapter.ExceptionMatching(ans, "difference_against({C1},{C2},{P2})"); got != exc || g.gs.Adapter.Graph.Statements[exc] == nil {
			t.Fatalf("the counter-analogy's exception is %q, want %s on the board", got, exc)
		}
		if c2 := g.gs.MoveHistory[len(g.gs.MoveHistory)-1].Action.VariableBindings["C2"]; c2 != "the_meat_tax" {
			t.Fatalf("the move's record binds C2 to %q", c2)
		}
		g.inForce(an)
		g.mustNotIn(meatUse)
		g.recordedRebuttal("CQ:other_case", an, "AS:analogy")
	})
	t.Run("A10.3d", func(t *testing.T) {
		g := newFGame(t)
		an := g.an()
		rebut := func(b map[string]string) nascq.ProposedAction {
			return nascq.ProposedAction{Type: "attack", AttackType: "rebuttal", SchemeID: "AS:analogy", TargetArgID: an, VariableBindings: b}
		}
		g.refuse("Con", rebut(soda("the_tobacco_tax")), "S9")
		keptC2(g, an)
		ans := g.play("Con", rebut(soda()))
		if got := g.conclusion(ans); got != "¬"+meatUse {
			t.Fatalf("the rebuttal concludes %s", got)
		}
		if c2 := g.gs.Adapter.ArgumentBindings(ans)["C2"]; c2 != "the_meat_tax" {
			t.Fatalf("the rebuttal's C2 is %q", c2)
		}
	})
	t.Run("A10.3e", func(t *testing.T) {
		g := newFGame(t)
		an := g.an()
		var offered []string
		for _, tm := range g.gs.EnumerateActions([]string{an}) {
			if tm.AnswersCQID != "CQ:other_case" || tm.SchemeID != "AS:analogy" {
				continue
			}
			offered = append(offered, tm.Type)
			if tm.Fixed["C2"] != "the_meat_tax" || !tm.Bound("C2") || !tm.Bound("P2") || tm.Bound("C1") || tm.Bound("P1") {
				t.Fatalf("the %s offered binds %v (answer variable %s)", tm.Type, tm.Fixed, tm.AnswerVariable)
			}
		}
		if fmt.Sprint(offered) != "[attack support]" {
			t.Fatalf("offered at CQ:other_case with analogy: %v", offered)
		}
	})
	t.Run("A10.3f", func(t *testing.T) {
		g := newFGame(t)
		g.an()
		ans := g.play("Con", about("attack", "AS:analogy", meatUse, soda("the_tobacco_tax")))
		if got := g.conclusion(ans); got != "¬"+meatUse {
			t.Fatalf("the move about the statement concludes %s", got)
		}
		if c2 := g.gs.Adapter.ArgumentBindings(ans)["C2"]; c2 != "the_tobacco_tax" {
			t.Fatalf("its C2 is %q", c2)
		}
	})
	t.Run("A10.6b", func(t *testing.T) {
		g := newFGame(t)
		an := g.an()
		g.refuse("Pro", answer("support", "CQ:other_case", "AS:analogy", an,
			vb("P1", "the_tobacco_tax_cut_smoking", "C1", "the_tobacco_tax", "C2", "the_soda_tax")), "S9")
		keptC2(g, an)
	})
	t.Run("A10.3g", func(t *testing.T) {
		// Added with the planted defects, before it ran: the binding is the
		// conclusion's alone.
		g := newFGame(t)
		an := g.an()
		ans := g.play("Con", answer("attack", "CQ:truth", "AS:analogy", an,
			vb("P1", "the_levy_left_sugar_use_unchanged", "C1", "the_old_sugar_levy", "C2", "the_sugar_tax")))
		if got := g.conclusion(ans); got != "¬in_case(the_sugar_tax_cut_sugar_use,the_sugar_tax)" {
			t.Fatalf("the answer concludes %s", got)
		}
		if c2 := g.gs.Adapter.ArgumentBindings(ans)["C2"]; c2 != "the_sugar_tax" {
			t.Fatalf("its C2 is %q", c2)
		}
	})
	t.Run("A10.4", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.refuse("Con", answer("attack", "CQ:side_effect", "AS:analogy", c1, analogyCases()), "S5")
	})
	t.Run("A10.4b", func(t *testing.T) {
		// Added after the D047 review of change 6 (a), round 1 (GAME #2): the
		// other rebuttal question at a conclusion, CQ:opposite_consequences of
		// Con's negative consequences argument, answered by Pro.
		g := newFGame(t)
		n1 := g.n1()
		g.refuse("Pro", answer("attack", "CQ:opposite_consequences", "AS:analogy", n1, analogyCases()), "S5")
	})
	t.Run("A10.5", func(t *testing.T) {
		// Recorded after the first run: a value given for the answer
		// variable is not read on a move with a target; the game binds P2 to
		// the premise answered (the page had S9).
		g := newFGame(t)
		c1 := g.c1()
		b := analogyCases()
		b["P2"] = "demand_falls"
		ans := g.play("Pro", answer("support", "CQ:likelihood", "AS:analogy", c1, b))
		if got := g.conclusion(ans); got != brings1 {
			t.Fatalf("the answer concludes %s", got)
		}
		if g.gs.Adapter.Graph.Statements["demand_falls"] != nil {
			t.Fatal("the value given for P2 is a statement of the board")
		}
	})
	t.Run("A10.5b", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		a := answer("support", "CQ:likelihood", "AS:analogy", c1, analogyCases())
		a.TargetPremiseID = "good(emissions_fall)"
		g.refuse("Pro", a, "S8")
	})
	t.Run("A10.6", func(t *testing.T) {
		g := newFGame(t)
		an := g.an()
		ans := g.play("Pro", answer("support", "CQ:other_case", "AS:analogy", an,
			vb("P1", "the_tobacco_tax_cut_smoking", "C1", "the_tobacco_tax", "C2", "the_meat_tax")))
		if got := g.conclusion(ans); got != meatUse {
			t.Fatalf("the defence concludes %s", got)
		}
	})
	t.Run("A10.7", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.refuse("Con", answer("attack", "CQ:other_case", "AS:analogy", c1, analogyCases()), "S3")
	})
	t.Run("A11.1", func(t *testing.T) {
		g := newFGame(t)
		s := g.s()
		g.refuse("Con", ask("CQ:other_event", s), "Q1")
	})
	t.Run("A11.2", func(t *testing.T) {
		g := newFGame(t)
		s := g.s()
		ans := g.play("Con", answer("attack", "CQ:other_event", "AS:expert_opinion", s, vb("W", "dr_lee", "D", "fire_science")))
		if got := g.conclusion(ans); got != reliable {
			t.Fatalf("the answer concludes %s", got)
		}
		g.mustIn(reliable)
		g.outOfForce(s)
	})
	t.Run("A11.3", func(t *testing.T) {
		g := newFGame(t)
		s := g.s()
		g.play("Con", answer("attack", "CQ:other_event", nascq.OtherSchemeID, s, vb("P1", "a smoke machine at the fair")))
		g.mustIn(reliable)
		g.outOfForce(s)
	})
	t.Run("A11.4", func(t *testing.T) {
		g := newFGame(t)
		s := g.s()
		ans := g.play("Pro", answer("support", "CQ:other_event", nascq.OtherSchemeID, s, vb("P1", "no fair today")))
		if got := g.conclusion(ans); got != "¬"+reliable {
			t.Fatalf("the defence concludes %s", got)
		}
		g.inForce(s)
	})
	t.Run("A11.5", func(t *testing.T) {
		g := newFGame(t)
		s := g.s()
		s2 := g.play("Pro", support("AS:sign", vb("A", "ash_falling", "B", "fire_nearby")))
		g.play("Con", answer("attack", "CQ:other_event", "AS:expert_opinion", s, vb("W", "dr_lee", "D", "fire_science")))
		g.outOfForce(s)
		g.inForce(s2)
	})
	t.Run("A11.6", func(t *testing.T) {
		g := newFGame(t)
		s := g.s()
		ans := g.play("Con", answer("attack", "CQ:other_event", "AS:analogy", s, analogyCases()))
		if got := g.conclusion(ans); got != reliable {
			t.Fatalf("the answer concludes %s", got)
		}
	})
}

// newFGameNoProfile is item F's board without a profile, as a game made
// before step C5.2: no rule of the profile (P1 to P5) applies, and a move
// binds practical reasoning's P itself.
func newFGameNoProfile(t *testing.T) *fgame {
	t.Helper()
	g := newFGame(t)
	g.gs.Config.Profile, g.gs.Profile = nil, nil
	return g
}

// Step C5.3 (D099) (docs/c5-item-f.md, A7 to A9): the backup edge from
// negative consequences to CQ:side_effect, P5, the offers, D095 (3)'s list
// bounding every route to the bridges' exception, and the question's text.
// A8 and A9 but A9.4 ran first on the data before the switch; A7 and A9.4
// came with the switch, which changed the data.
func TestItemFStepC53(t *testing.T) {
	strain := vb("A", "food_banks_report_strain")
	worthRefused := "S5: " + worthDF + " is the exception"
	costlier := vb("A", "tax_meat", "G", "food_costlier")
	t.Run("A7.1", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		ans := g.play("Con", answer("attack", "CQ:side_effect", "AS:negative_consequences", c1, costlier))
		if got := g.conclusion(ans); got != "¬"+shouldTax {
			t.Fatalf("the answer concludes %s", got)
		}
		// A rebuttal: c1 stays in force, and the weighing, c1's exception,
		// is not established by it (the check of the plan, Q2).
		g.inForce(c1)
		g.mustNotIn(bad1)
	})
	t.Run("A7.2", func(t *testing.T) {
		g := newFGame(t)
		pr := g.pr()
		ans := g.play("Con", answer("attack", "CQ:side_effect", "AS:negative_consequences", pr, costlier))
		if got := g.conclusion(ans); got != "¬"+shouldTax {
			t.Fatalf("the answer concludes %s", got)
		}
		g.inForce(pr)
	})
	t.Run("A7.3", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.refuse("Con", answer("attack", "CQ:side_effect", "AS:negative_consequences", c1, vb("A", "subsidy_plants", "G", "food_costlier")), "S9")
	})
	t.Run("A7.4", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.refuse("Con", answer("attack", "CQ:side_effect", "AS:consequences", c1, costlier), "S5")
	})
	t.Run("A7.5", func(t *testing.T) {
		g := newFGame(t)
		n1 := g.n1()
		g.refuse("Pro", answer("attack", "CQ:opposite_consequences", "AS:negative_consequences", n1, vb("A", "tax_meat", "G", "jobs_lost")), "S5")
	})
	// Added after the independent review of the switch (N1, N2), written
	// before these tests: the new edge's record, its third target scheme,
	// the defence it lets through only where it is, its own defence, and the
	// schemes it does not reach.
	t.Run("A7.1r", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.play("Con", answer("attack", "CQ:side_effect", "AS:negative_consequences", c1, costlier))
		g.recordedRebuttal("CQ:side_effect", c1, "AS:negative_consequences")
	})
	t.Run("A7.2b", func(t *testing.T) {
		g := newFGame(t)
		pg := g.pg()
		ans := g.play("Con", answer("attack", "CQ:side_effect", "AS:negative_consequences", pg, costlier))
		if got := g.conclusion(ans); got != "¬"+shouldTax {
			t.Fatalf("the answer concludes %s", got)
		}
		g.inForce(pg)
	})
	t.Run("A7.5b", func(t *testing.T) {
		g := newFGame(t)
		n1 := g.n1()
		g.refuse("Con", answer("support", "CQ:opposite_consequences", "AS:negative_consequences", n1, vb("A", "tax_meat", "G", "jobs_lost")), "S5")
	})
	t.Run("A7.6", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.refuse("Pro", answer("support", "CQ:side_effect", "AS:negative_consequences", c1, costlier), "S9")
	})
	t.Run("A7.7", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.refuse("Con", answer("attack", "CQ:side_effect", "AS:bridge_possible_harm", c1, costlier), "S5")
	})
	t.Run("A7.7b", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.refuse("Con", answer("attack", "CQ:side_effect", "AS:negative_consequences_modal", c1, costlier), "S5")
	})
	t.Run("A9.4", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		text := g.gs.QuestionText("CQ:worth_finding_out_first", bp)
		if !strings.HasSuffix(text, "If so, how?") || strings.Contains(text, "Which way?") {
			t.Fatalf("the question reads %q", text)
		}
	})
	t.Run("A8.1", func(t *testing.T) {
		g := newFGame(t)
		pr := g.pr()
		g.refuse("Con", answer("attack", "CQ:side_effect", "AS:sign", pr, strain), "P5")
	})
	t.Run("A8.1b", func(t *testing.T) {
		g := newFGame(t)
		pr := g.pr()
		g.refuse("Pro", answer("support", "CQ:side_effect", "AS:sign", pr, vb("A", "emissions_fell_where_meat_was_taxed")), "P5")
	})
	t.Run("A8.2", func(t *testing.T) {
		g := newFGame(t)
		pg := g.pg()
		g.refuse("Con", answer("attack", "CQ:side_effect", "AS:sign", pg, strain), "P5")
	})
	t.Run("A8.3", func(t *testing.T) {
		// D103: P5 reaches sign's answer at positive consequences'
		// side-effect question, of either polarity, on the shipped data,
		// which marks sign's warrant since change 6 (a). On the data before
		// the mark the answer plays, as the games recorded on it were played:
		// the mark is what switches the rule on.
		g := newFGame(t)
		c1 := g.c1()
		g.refuse("Con", answer("attack", "CQ:side_effect", "AS:sign", c1, strain), "P5: in WAG's first profile Argument from Sign does not conclude")
		g.refuse("Pro", answer("support", "CQ:side_effect", "AS:sign", c1, vb("A", "emissions_fell_where_meat_was_taxed")), "P5: in WAG's first profile Argument from Sign does not conclude")
		b := newFGameBeforeMark(t)
		ans := b.play("Con", answer("attack", "CQ:side_effect", "AS:sign", b.c1(), strain))
		if got := b.conclusion(ans); got != "¬"+shouldTax {
			t.Fatalf("on the data before the mark, the answer concludes %s", got)
		}
	})
	t.Run("A8.4", func(t *testing.T) {
		g := newFGameNoProfile(t)
		pr := g.play("Pro", support("AS:practical_reasoning", vb("A", "tax_meat", "S1", "high_emissions", "S2", "low_emissions",
			"G", "emissions_fall", "V", "sustainability", "P", DefaultAgent)))
		ans := g.play("Con", answer("attack", "CQ:side_effect", "AS:sign", pr, strain))
		if got := g.conclusion(ans); got != "¬"+shouldTax {
			t.Fatalf("the answer concludes %s", got)
		}
	})
	t.Run("A8.5", func(t *testing.T) {
		// The answers made with sign to CQ:side_effect that the game offers
		// about the argument, by polarity.
		signAnswers := func(g *fgame, arg string) map[string]bool {
			m := map[string]bool{}
			for _, a := range g.gs.EnumerateActions([]string{arg}) {
				if a.TargetArgID == arg && a.AnswersCQID == "CQ:side_effect" && a.SchemeID == "AS:sign" {
					m[a.Type] = true
				}
			}
			return m
		}
		u := newFGameBeforeMark(t) // the data before change 6 (a): sign's warrant not marked
		if m := signAnswers(u, u.c1()); !m["attack"] || !m["support"] {
			t.Errorf("on the data before the mark, A5.1's answers are not offered at c1: %v", m)
		}
		g := newFGame(t) // the shipped data: sign's warrant marked
		c1, pr := g.c1(), g.pr()
		if m := signAnswers(g, pr); len(m) != 0 {
			t.Errorf("the answers P5 refuses are offered at pr: %v", m)
		}
		if m := signAnswers(g, c1); len(m) != 0 {
			t.Errorf("the answers P5 refuses since D103 are offered at c1: %v", m)
		}
		for _, a := range g.gs.BuildObservation().AvailableActions {
			if (a.TargetArgID == pr || a.TargetArgID == c1) && a.AnswersCQID == "CQ:side_effect" && a.SchemeID == "AS:sign" {
				t.Errorf("offered to the computer players: %+v", a)
			}
		}
		// No move made with sign that concludes what should be done is
		// offered, by any route (D103): a rebuttal, an answer, a move about
		// the statement.
		offered := append(g.gs.EnumerateActions([]string{pr, c1}), g.gs.EnumerateStatementActions(g.gs.BoardStatements())...)
		for _, a := range offered {
			if a.SchemeID != "AS:sign" || a.Type == "question" {
				continue
			}
			if stmt := nascq.ConcludedStatement(a.Type, a.Locus, a.LocusStmtID, a.TargetArgID, g.gs.bridge); claimAction(stmt) != "" {
				t.Errorf("a sign move concluding %s is offered: %+v", stmt, a)
			}
		}
		h := newFGameNoProfile(t)
		prh := h.play("Pro", support("AS:practical_reasoning", vb("A", "tax_meat", "S1", "high_emissions", "S2", "low_emissions",
			"G", "emissions_fall", "V", "sustainability", "P", DefaultAgent)))
		if m := signAnswers(h, prh); !m["attack"] || !m["support"] {
			t.Errorf("without a profile, sign's answers at pr are not offered: %v", m)
		}
		c1h := h.c1()
		if m := signAnswers(h, c1h); !m["attack"] || !m["support"] {
			t.Errorf("without a profile, sign's answers at c1 are not offered: %v", m)
		}
	})

	t.Run("A8.6", func(t *testing.T) {
		// D103: the direct rebuttal of practical reasoning made with sign.
		g := newFGame(t)
		pr := g.pr()
		g.refuse("Con", nascq.ProposedAction{Type: "attack", AttackType: "rebuttal", SchemeID: "AS:sign", TargetArgID: pr, VariableBindings: strain}, "P5: in WAG's first profile Argument from Sign does not conclude")
		// With no profile it plays, concluding the recommendation's negation.
		h := newFGameNoProfile(t)
		prh := h.play("Pro", support("AS:practical_reasoning", vb("A", "tax_meat", "S1", "high_emissions", "S2", "low_emissions",
			"G", "emissions_fall", "V", "sustainability", "P", DefaultAgent)))
		r := h.play("Con", nascq.ProposedAction{Type: "attack", AttackType: "rebuttal", SchemeID: "AS:sign", TargetArgID: prh, VariableBindings: strain})
		if got := h.conclusion(r); got != "¬"+shouldTax {
			t.Fatalf("the rebuttal concludes %s", got)
		}
	})
	t.Run("A8.7", func(t *testing.T) {
		// D103: sign for or against should_be_performed(A), at the statement.
		g := newFGame(t)
		g.pr()
		g.refuse("Con", about("attack", "AS:sign", shouldTax, strain), "P5: in WAG's first profile Argument from Sign does not conclude")
		g.refuse("Pro", about("support", "AS:sign", shouldTax, vb("A", "emissions_fell_where_meat_was_taxed")), "P5: in WAG's first profile Argument from Sign does not conclude")
		h := newFGameNoProfile(t)
		h.play("Pro", support("AS:practical_reasoning", vb("A", "tax_meat", "S1", "high_emissions", "S2", "low_emissions",
			"G", "emissions_fall", "V", "sustainability", "P", DefaultAgent)))
		r := h.play("Con", about("attack", "AS:sign", shouldTax, strain))
		if got := h.conclusion(r); got != "¬"+shouldTax {
			t.Fatalf("the argument concludes %s", got)
		}
	})
	t.Run("A8.8", func(t *testing.T) {
		// D103: sign still supports a descriptive premise of a consequence
		// argument, in the first profile.
		g := newFGame(t)
		g.c1()
		g.play("Pro", about("support", "AS:sign", brings1, vb("A", "emissions_fell_where_meat_was_taxed")))
	})

	t.Run("A9.1", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		g.bPlus("demand_falls")
		g.refuse("Con", about("support", "AS:sign", worthDF, vb("A", "a_pilot_is_planned")), worthRefused)
		g.refuse("Con", about("support", "AS:analogy", worthDF, analogyCases()), worthRefused)
	})
	t.Run("A9.1b", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		g.bPlus("demand_falls")
		g.play("Pro", about("attack", nascq.OtherSchemeID, worthDF, vb("P1", "the decision cannot wait")))
		g.refuse("Con", about("attack", "AS:sign", "¬"+worthDF, vb("A", "a_pilot_is_planned")), worthRefused)
	})
	t.Run("A9.2", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		src := g.play("Con", about("support", "AS:position_to_know", worthDF, vb("W", "the_farm_ministry", "D", "farm_markets")))
		if got := g.conclusion(src); got != worthDF {
			t.Fatalf("the source's argument concludes %s", got)
		}
		g.mustIn(worthDF)
		g.outOfForce(bp)
	})
	t.Run("A9.2b", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		src := g.play("Con", about("support", "AS:expert_opinion", worthDF, vb("W", "dr_lee", "D", "food_economics")))
		if got := g.conclusion(src); got != worthDF {
			t.Fatalf("the expert's argument concludes %s", got)
		}
		g.mustIn(worthDF)
		g.outOfForce(bp)
	})
	// An undercutter of b+ answering no question, made with the scheme given.
	undercut := func(bp, scheme, ground string) nascq.ProposedAction {
		b := map[string]map[string]string{
			nascq.OtherSchemeID: vb("P1", "the_vote_comes_first"),
			"AS:sign":           vb("A", "the_vote_comes_first"),
			// Analogy's two-case form (change 6 (a), D001): the vote came first
			// in a like case.
			"AS:analogy": vb("P1", "the_vote_came_first", "C1", "the_sugar_tax", "C2", "the_meat_tax"),
		}[scheme]
		return nascq.ProposedAction{Type: "attack", AttackType: "undercutter", SchemeID: scheme, TargetArgID: bp, Ground: ground,
			VariableBindings: b}
	}
	t.Run("A9.3", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		g.play("Con", undercut(bp, nascq.OtherSchemeID, nascq.GroundOther))
		g.outOfForce(bp)
		g.mustNotIn(worthDF)
		if m := g.gs.MoveHistory[len(g.gs.MoveHistory)-1]; m.Action.Ground != nascq.GroundOther {
			t.Fatalf("the move's record keeps the ground %q", m.Action.Ground)
		}
	})
	t.Run("A9.3b", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		for _, ground := range []string{"", nascq.GroundKnowability} {
			g.refuse("Con", undercut(bp, nascq.OtherSchemeID, ground), "P6")
			if !strings.Contains(g.gs.LastRejection, `CQ "CQ:worth_finding_out_first"`) {
				t.Errorf("ground %q: the refusal does not name the question: %s", ground, g.gs.LastRejection)
			}
		}
	})
	t.Run("A9.3c", func(t *testing.T) {
		for _, scheme := range []string{"AS:sign", "AS:analogy"} {
			g := newFGame(t)
			g.mPlus("demand_falls")
			bp := g.bPlus("demand_falls")
			g.refuse("Con", undercut(bp, scheme, ""), "P6")
			g.play("Con", undercut(bp, scheme, nascq.GroundOther))
			g.outOfForce(bp)
		}
	})
	t.Run("A9.3d", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		g.play("Con", undercut(bp, nascq.OtherSchemeID, nascq.GroundOther))
		u := g.gs.Adapter.Graph.Arguments[bp].Undercutter
		if u == nil {
			t.Fatal("b+ has no undercut statement")
		}
		g.refuse("Con", about("support", "AS:sign", u.Id, vb("A", "the_vote_comes_first")), "P6")
	})
	t.Run("A9.3e", func(t *testing.T) {
		g := newFGameNoProfile(t)
		g.play("Pro", support("AS:consequences_modal", vb("A", "tax_meat", "G", "demand_falls")))
		bp := g.play("Pro", support("AS:bridge_possible_good", vb("A", "tax_meat", "G", "demand_falls")))
		g.play("Con", undercut(bp, nascq.OtherSchemeID, ""))
		g.outOfForce(bp)
	})
	t.Run("A9.3f", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.play("Con", undercut(c1, nascq.OtherSchemeID, ""))
		g.outOfForce(c1)
	})
	t.Run("A9.5", func(t *testing.T) {
		// The schemes offered for and against the exception, sorted.
		check := func(what string, ts []nascq.ActionTemplate) {
			t.Helper()
			offered := map[string][]string{}
			for _, a := range ts {
				if a.TargetStmtID == worthDF {
					offered[a.Type] = append(offered[a.Type], a.SchemeID)
				}
			}
			sort.Strings(offered["support"])
			sort.Strings(offered["attack"])
			if got, want := strings.Join(offered["support"], " "), "AS:expert_opinion AS:position_to_know"; got != want {
				t.Errorf("%s, for the exception: %q, want %q", what, got, want)
			}
			if got, want := strings.Join(offered["attack"], " "), "AS:analogy AS:expert_opinion AS:other AS:position_to_know AS:sign"; got != want {
				t.Errorf("%s, against the exception: %q, want %q", what, got, want)
			}
		}
		g := newFGame(t)
		g.mPlus("demand_falls")
		g.bPlus("demand_falls")
		// The moves about the statement, as the board lists them when it is
		// chosen (the server's statement moves).
		check("the statement's moves", g.gs.NASCQ.EnumerateStatementActions(g.gs.Bridge(), []string{worthDF}))
		// The computer players' menu lists a statement an argument concludes.
		g.play("Con", about("support", "AS:position_to_know", worthDF, vb("W", "the_farm_ministry", "D", "farm_markets")))
		check("the computer players' menu", g.gs.BuildObservation().AvailableActions)
	})
	t.Run("A9.7", func(t *testing.T) {
		g := newFGame(t)
		var ids []string
		for _, s := range g.gs.NASCQ.GetBackupSchemes("CQ:worth_finding_out_first") {
			if !s.Free {
				ids = append(ids, s.ID)
			}
		}
		sort.Strings(ids)
		if got, want := strings.Join(ids, " "), "AS:expert_opinion AS:finding_out_first AS:position_to_know"; got != want {
			t.Fatalf("D095 (3)'s list is %q, want %q", got, want)
		}
	})
	t.Run("A9.6", func(t *testing.T) {
		g := newFGame(t)
		g.mPlus("demand_falls")
		g.bPlus("demand_falls")
		g.gs.Adapter.AddStatement("placed_premise", "a placed premise")
		id, err := g.gs.Adapter.AddArgumentDirect("Con", "sign", []string{"placed_premise"}, worthDF, 0.5)
		if err != nil {
			t.Fatal(err)
		}
		g.gs.Adapter.SetArgumentMeta(id, carneades.RoleKey, carneades.RoleMain)
		for scheme, want := range map[string]string{
			"AS:sign":             "S5: an argument of Argument from Sign cannot conclude " + worthDF,
			nascq.OtherSchemeID:   "S5: an argument of Other cannot conclude " + worthDF,
			"AS:position_to_know": "",
		} {
			got := g.gs.refusedException([]string{id}, &nascq.ValidatedAction{ProposedAction: nascq.ProposedAction{SchemeID: scheme}})
			if (want == "") != (got == "") || !strings.HasPrefix(got, want) {
				t.Errorf("%s: %q, want %q", scheme, got, want)
			}
		}
	})
}

// A9.8 to A9.12 (docs/c5-item-f.md, written before these tests): the bound
// by the exception's form, before any bridge (F1 of the external review of
// exchange 3). The statement is put on the board as an inquiry's claim puts
// it there; the server's test of A9.13 loads a game a build before this
// change recorded.
func TestItemFExceptionForm(t *testing.T) {
	worthRefused := "S5: " + worthDF + " is the exception"
	signFor := about("support", "AS:sign", worthDF, vb("A", "a_pilot_is_planned"))
	analogyFor := about("support", "AS:analogy", worthDF, analogyCases())
	otherFor := about("support", nascq.OtherSchemeID, worthDF, vb("P1", "a pilot is planned"))
	onBoard := func(g *fgame, stmts ...string) {
		for _, s := range stmts {
			g.gs.Adapter.AddStatement(s, s)
		}
	}
	refuseAll := func(g *fgame) {
		t.Helper()
		for _, a := range []nascq.ProposedAction{signFor, analogyFor, otherFor} {
			g.refuse("Con", a, worthRefused)
		}
	}
	t.Run("A9.8", func(t *testing.T) {
		g := newFGame(t)
		onBoard(g, worthDF)
		refuseAll(g)
	})
	t.Run("A9.8b", func(t *testing.T) {
		g := newFGame(t)
		onBoard(g, worthDF)
		refuseAll(g)
		g.mPlus("demand_falls")
		g.inForce(g.bPlus("demand_falls"))
		g.mustNotIn(worthDF)
	})
	t.Run("A9.8c", func(t *testing.T) {
		g := newFGameNoProfile(t)
		onBoard(g, worthDF)
		refuseAll(g)
	})
	t.Run("A9.9", func(t *testing.T) {
		g := newFGame(t)
		onBoard(g, worthDF)
		g.refuse("Con", support(nascq.OtherSchemeID, vb("P1", worthDF, "C", "the decision must wait")), "S5")
	})
	t.Run("A9.10", func(t *testing.T) {
		g := newFGame(t)
		onBoard(g, worthDF)
		g.play("Con", about("support", "AS:expert_opinion", worthDF, vb("W", "dr_lee", "D", "food_economics")))
		g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		g.mustIn(worthDF)
		g.outOfForce(bp)
	})
	t.Run("A9.10b", func(t *testing.T) {
		g := newFGame(t)
		onBoard(g, worthDF)
		g.play("Con", about("attack", "AS:sign", worthDF, vb("A", "the_decision_cannot_wait")))
		g.mPlus("demand_falls")
		g.inForce(g.bPlus("demand_falls"))
	})
	t.Run("A9.10c", func(t *testing.T) {
		for _, stmt := range []string{"worth_finding_out_first_extra(tax_meat,demand_falls)", "worth_finding_out_first(tax_meat)",
			"true_in_situation(worth_finding_out_first_tax_meat_demand_falls)"} {
			g := newFGame(t)
			onBoard(g, stmt)
			g.play("Con", about("support", "AS:sign", stmt, vb("A", "an_observation")))
		}
	})
	t.Run("A9.11", func(t *testing.T) {
		g := newFGame(t)
		onBoard(g, worthDF)
		offered := map[string][]string{}
		for _, a := range g.gs.NASCQ.EnumerateStatementActions(g.gs.Bridge(), []string{worthDF}) {
			if a.TargetStmtID == worthDF {
				offered[a.Type] = append(offered[a.Type], a.SchemeID)
			}
		}
		sort.Strings(offered["support"])
		sort.Strings(offered["attack"])
		if got, want := strings.Join(offered["support"], " "), "AS:expert_opinion AS:position_to_know"; got != want {
			t.Errorf("for the exception: %q, want %q", got, want)
		}
		if got, want := strings.Join(offered["attack"], " "), "AS:analogy AS:expert_opinion AS:other AS:position_to_know AS:sign"; got != want {
			t.Errorf("against the exception: %q, want %q", got, want)
		}
	})
	t.Run("A9.12", func(t *testing.T) {
		const other = "worth_finding_out_first(farmers_strike,demand_falls)"
		g := newFGameNoProfile(t)
		onBoard(g, other)
		g.refuse("Con", about("support", "AS:sign", other, vb("A", "a_pilot_is_planned")), "S5: "+other+" is the exception")
	})
}

// B. Other and the thesis-independent schemes.
func TestItemFOther(t *testing.T) {
	other := func(p string) map[string]string { return vb("P1", p) }
	t.Run("B1", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.play("Con", answer("attack", "CQ:too_slight", nascq.OtherSchemeID, c1, other("the fall is tiny")))
		g.mustIn(slight1)
		g.outOfForce(c1)
	})
	t.Run("B2", func(t *testing.T) {
		g := newFGame(t)
		c3, n3 := g.c3(), g.n3()
		g.play("Con", answer("attack", "CQ:too_slight", nascq.OtherSchemeID, c3, other("demand hardly moves")))
		g.mustIn("too_slight(tax_meat,demand_falls)")
		g.outOfForce(c3, n3)
	})
	t.Run("B3", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		o := g.play("Con", answer("attack", "CQ:too_slight", nascq.OtherSchemeID, c1, other("the fall is tiny")))
		g.play("Pro", ask(nascq.CQRelevance, o))
		g.outOfForce(o)
		g.mustOut(slight1)
		g.inForce(c1)
	})
	t.Run("B4", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		// Refused by the adapter before the graph's cycle check (first run).
		g.refuse("Con", answer("attack", "CQ:bad_outweighs", nascq.OtherSchemeID, c1, other(bad1)), "adapter error: the premise")
	})
	t.Run("B4b", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.refuse("Con", answer("attack", "CQ:bad_outweighs", nascq.OtherSchemeID, c1, other(shouldTax)), "move creates a cycle")
	})
	t.Run("B5", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		exp := g.play("Con", answer("attack", "CQ:likelihood", "AS:expert_opinion", c1, vb("W", "dr_lee", "D", "climate_science")))
		g.mustOut(brings1)
		g.outOfForce(c1)
		g.play("Pro", ask("CQ:field", exp))
		g.outOfForce(exp)
		g.inForce(c1)
	})
	// B6 and B6b are played as recorded after the checks of steps 7 (E-1)
	// and 8 (W-1): c1 first, so that the Other argument concludes c1's
	// premise, whose presumption a pending question ties, so that it holds
	// only by the arguments for it.
	t.Run("B6", func(t *testing.T) {
		// The expert's argument is on the board when the undercut comes, so
		// that the support already there must survive it (Q2-C).
		g := newFGame(t)
		c1 := g.c1()
		g.play("Con", ask("CQ:likelihood", c1))
		g.mustOut(brings1)
		wish := g.play("Pro", support(nascq.OtherSchemeID, vb("P1", "lower emissions would be good", "C", brings1)))
		if got := g.conclusion(wish); got != brings1 {
			t.Fatalf("the Other argument concludes %s, not c1's premise", got)
		}
		exp := g.play("Pro", about("support", "AS:expert_opinion", brings1, vb("W", "dr_lee", "D", "climate_science")))
		g.mustIn(brings1)
		g.inForce(c1, exp)
		g.play("Con", answer("attack", nascq.CQRelevance, nascq.OtherSchemeID, wish,
			other("that an outcome is desirable is no evidence that it will happen")))
		g.outOfForce(wish) // Q2-A
		if u := g.gs.Adapter.Graph.Arguments[c1].Undercutter; u == nil || u.Label == caes.In {
			t.Fatalf("c1's undercutter is %+v: the undercutter reached c1", u)
		} // Q2-B: c1 itself is untouched
		g.inForce(exp) // Q2-C: the support already there stands
		g.mustIn(brings1)
		g.inForce(c1)
	})
	t.Run("B6b", func(t *testing.T) {
		// The undercut comes while the Other argument is the premise's only
		// support: the premise goes Out with it, and comes In again with
		// support added after.
		g := newFGame(t)
		c1 := g.c1()
		g.play("Con", ask("CQ:likelihood", c1))
		wish := g.play("Pro", support(nascq.OtherSchemeID, vb("P1", "lower emissions would be good", "C", brings1)))
		if got := g.conclusion(wish); got != brings1 {
			t.Fatalf("the Other argument concludes %s, not c1's premise", got)
		}
		g.mustIn(brings1)
		g.play("Con", answer("attack", nascq.CQRelevance, nascq.OtherSchemeID, wish,
			other("that an outcome is desirable is no evidence that it will happen")))
		g.outOfForce(wish)
		g.mustOut(brings1) // the premise stood only on the undercut inference
		if u := g.gs.Adapter.Graph.Arguments[c1].Undercutter; u == nil || u.Label == caes.In {
			t.Fatalf("c1's undercutter is %+v: the undercutter reached c1", u)
		}
		g.play("Pro", about("support", "AS:expert_opinion", brings1, vb("W", "dr_lee", "D", "climate_science")))
		g.mustIn(brings1)
		g.inForce(c1)
		g.outOfForce(wish)
	})
}

// C. Questions asked alone.
func TestItemFQuestionsAlone(t *testing.T) {
	t.Run("C1", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		before := map[string]caes.Label{}
		for id, s := range g.gs.Adapter.Graph.Statements {
			before[id] = s.Label
		}
		g.play("Con", ask("CQ:likelihood", c1))
		g.mustOut(brings1)
		g.outOfForce(c1)
		for id, l := range before {
			if id != brings1 && id != shouldTax && g.label(id) != l {
				t.Fatalf("%s went from %v to %v", id, l, g.label(id))
			}
		}
	})
	t.Run("C2", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.play("Con", ask("CQ:likelihood", c1))
		g.play("Con", ask("CQ:evidence", c1))
		exp := g.play("Pro", about("support", "AS:expert_opinion", brings1, vb("W", "dr_lee", "D", "climate_science")))
		g.mustIn(brings1)
		g.inForce(c1)
		g.answeredBy(c1, exp, "CQ:likelihood", "CQ:evidence")
	})
	t.Run("C3", func(t *testing.T) {
		g := newFGame(t)
		pr := g.pr()
		g.play("Con", ask("CQ:possibility", pr))
		g.mustOut("possible_bring_about(decider,tax_meat)")
		g.outOfForce(pr)
	})
	t.Run("C4", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.mPlus("demand_falls")
		bp := g.bPlus("demand_falls")
		for _, cq := range []string{"CQ:too_slight", "CQ:bad_outweighs", "CQ:gain_discounted"} {
			g.refuse("Con", ask(cq, c1), "Q1")
		}
		g.refuse("Con", ask("CQ:worth_finding_out_first", bp), "Q1")
	})
	t.Run("C5", func(t *testing.T) {
		g := newFGame(t)
		c1, n1 := g.c1(), g.n1()
		g.refuse("Con", ask("CQ:side_effect", c1), "Q1")
		g.refuse("Pro", ask("CQ:opposite_consequences", n1), "Q1")
	})
	t.Run("C6", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.play("Con", answer("attack", "CQ:too_slight", nascq.OtherSchemeID, c1, vb("P1", "the fall is tiny")))
		g.play("Pro", about("attack", nascq.OtherSchemeID, slight1, vb("P1", "the fall is large")))
		g.mustNotIn(slight1)
		g.inForce(c1)
	})
	t.Run("C7", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		g.play("Con", ask("CQ:likelihood", c1))
		g.refuse("Con", ask("CQ:likelihood", c1), "Q2")
	})
}

// D. The direct rebuttal where an answer route is removed.
func TestItemFDirectRebuttal(t *testing.T) {
	neg := vb("A", "tax_meat", "G", "food_costlier")
	t.Run("D1", func(t *testing.T) {
		// Refused by S5 before step C5.3's switch; since it, by the owner's
		// answer D099 (1) (the backup edge), accepted, a rebuttal: A7.1's
		// outcome (docs/c5-item-f.md, D).
		g := newFGame(t)
		c1 := g.c1()
		ans := g.play("Con", answer("attack", "CQ:side_effect", "AS:negative_consequences", c1, neg))
		if got := g.conclusion(ans); got != "¬"+shouldTax {
			t.Fatalf("the answer concludes %s", got)
		}
		g.inForce(c1)
		g.mustNotIn(bad1)
	})
	t.Run("D2 and D3", func(t *testing.T) {
		g := newFGame(t)
		c1 := g.c1()
		r := g.play("Con", about("attack", "AS:negative_consequences", shouldTax, neg))
		if got := g.conclusion(r); got != "¬"+shouldTax {
			t.Fatalf("the rebuttal concludes %s", got)
		}
		g.mustNotIn(bad1)
		g.inForce(c1)
	})
}

// E. The profile.
func TestItemFProfile(t *testing.T) {
	t.Run("E1", func(t *testing.T) {
		g := newFGame(t)
		g.refuse("Pro", support("AS:consequences", vb("A", "farmers_strike", "G", "emissions_fall")), "P3")
	})
	t.Run("E2", func(t *testing.T) {
		g := newFGame(t)
		g.refuse("Pro", support("AS:consequences", vb("A", "ban_meat", "G", "emissions_fall")), "P1")
	})
	t.Run("E3", func(t *testing.T) {
		g := newFGame(t)
		c := g.play("Pro", support("AS:consequences", vb("A", "meat_tax", "G", "emissions_fall")))
		if got := g.conclusion(c); got != shouldTax {
			t.Fatalf("the argument concludes %s", got)
		}
	})
}
