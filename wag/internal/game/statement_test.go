package game

import (
	"strings"
	"testing"

	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/nascq"

	caes "github.com/carneades/carneades-4/src/engine/caes"
)

// The forest case of the check of 2026-12-08, on the shipped data: sign
// concludes true_in_situation(B). Argued about a statement of that form, the
// claim true_in_situation(large_fortress_below_this_terrain), its B is the
// statement's argument, as when the argument is made with no target (S9
// unifies, as it does for the schemes without an answer variable): the
// argument keeps the catalogue's premises, B is recorded as the fortress,
// and sign's question about the correlation is asked at
// strong_correlation(A,B) with that B. B used to be the whole claim: the
// premises were indicated_true(true_in_situation(...),A) and
// strong_correlation(A,true_in_situation(...)), the question asked at the
// catalogue's formula was refused (S8), and a B the mover gave was dropped
// unseen. Now it must agree. The claim's opposite has another form: B is
// still the whole of it (the fold). The templates say what the claim fixes.
func TestSignAboutAStatementOfItsForm(t *testing.T) {
	const (
		finding = "mountain_forest_cleared_burned_and_salted_or_sulfured"
		fort    = "large_fortress_below_this_terrain"
		claim   = "true_in_situation(" + fort + ")"
	)
	catalogue := "finding_true(" + finding + ") indicated_true(" + fort + "," + finding + ") strong_correlation(" + finding + "," + fort + ")"
	newGame := func(t *testing.T) *GameState {
		t.Helper()
		ad, err := carneades.NewAdapterFromYAML(data.CoreYAML)
		if err != nil {
			t.Fatal(err)
		}
		n, err := nascq.LoadFromBytes(data.SchemesJSON, data.CQsJSON, data.EdgesJSON)
		if err != nil {
			t.Fatal(err)
		}
		cfg := DefaultGameConfig()
		cfg.MaxTurns, cfg.Objective, cfg.Claim, cfg.ConcedeOnPass = 0, ObjectiveClaim, claim, false
		gs := NewGame(cfg, ad, n, []string{"Pro", "Con"})
		if gs.Claim != claim {
			t.Fatalf("the claim is %q", gs.Claim)
		}
		return gs
	}
	premises := func(gs *GameState, id string) string {
		var out []string
		for _, p := range gs.Adapter.Graph.Arguments[id].Premises {
			out = append(out, p.Stmt.Id)
		}
		return strings.Join(out, " ")
	}
	recorded := func(gs *GameState) string { return gs.MoveHistory[len(gs.MoveHistory)-1].Action.VariableBindings["B"] }
	sign := func(typ, target string, b map[string]string) nascq.ProposedAction {
		return nascq.ProposedAction{Type: typ, SchemeID: "AS:sign", TargetStmtID: target, VariableBindings: b}
	}
	for _, c := range []struct {
		name string
		move nascq.ProposedAction
	}{
		{"with no target", sign("support", "", vb("A", finding, "B", fort))},
		{"about the claim", sign("support", claim, vb("A", finding, "B", fort))},
		{"about the claim, B left out", sign("support", claim, vb("A", finding))},
	} {
		t.Run(c.name, func(t *testing.T) {
			gs := newGame(t)
			a1 := play(t, gs, c.move)
			if got := premises(gs, a1); gs.Adapter.Graph.Arguments[a1].Conclusion.Id != claim || got != catalogue {
				t.Fatalf("%s concludes %s from %s", a1, gs.Adapter.Graph.Arguments[a1].Conclusion.Id, got)
			}
			if b := recorded(gs); b != fort {
				t.Fatalf("B is recorded as %q", b)
			}
			play(t, gs, nascq.ProposedAction{Type: "question", AnswersCQID: "CQ:correlation", TargetArgID: a1,
				TargetPremiseID: "strong_correlation(" + finding + "," + fort + ")"})
			if q := gs.Questions; len(q) != 1 || q[0].LocusStmtID != "strong_correlation("+finding+","+fort+")" {
				t.Fatalf("questions: %+v", q)
			}
		})
	}
	t.Run("about the claim, another B", func(t *testing.T) {
		gs := newGame(t)
		r, err := gs.ExecuteTurn(sign("support", claim, vb("A", finding, "B", "some_unrelated_condition")))
		if err != nil || r.Accepted || !strings.HasPrefix(r.Error, "S9: ") ||
			!strings.Contains(r.Error, `makes B `+fort+`, not "some_unrelated_condition" (leave B out`) {
			t.Fatalf("%+v, %v", r, err)
		}
		if n, m := len(gs.Adapter.Graph.Arguments), gs.MoveHistory[len(gs.MoveHistory)-1]; n != 0 || len(m.ArgIDs) != 0 || m.Rejection != r.Error {
			t.Fatalf("the refused move left %d arguments, recorded as %+v", n, m)
		}
	})
	t.Run("a defence of its conclusion", func(t *testing.T) {
		gs := newGame(t)
		a1 := play(t, gs, sign("support", "", vb("A", finding, "B", fort)))
		// Con passes: since change 6 (a) CQ:other_event is asked at sign's
		// exception, which is argued, not asked alone (D002); the question
		// asked here before answered nothing the defence does.
		pass(t, gs)
		a2 := play(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:sign", TargetArgID: a1, VariableBindings: vb("A", "old_maps_show_walls")})
		if got := premises(gs, a2); got != "finding_true(old_maps_show_walls) indicated_true("+fort+",old_maps_show_walls) strong_correlation(old_maps_show_walls,"+fort+")" {
			t.Fatalf("the defence of %s's conclusion argues from %s", a1, got)
		}
	})
	t.Run("against the claim", func(t *testing.T) {
		gs := newGame(t)
		play(t, gs, sign("support", claim, vb("A", finding)))
		a2 := play(t, gs, sign("attack", claim, vb("A", "no_rubble_found")))
		if c, got := gs.Adapter.Graph.Arguments[a2].Conclusion.Id, premises(gs, a2); c != "¬"+claim ||
			got != "finding_true(no_rubble_found) indicated_true(not("+claim+"),no_rubble_found) strong_correlation(no_rubble_found,not("+claim+"))" {
			t.Fatalf("against the claim: %s from %s", c, got)
		}
		if b := recorded(gs); b != "¬"+claim {
			t.Fatalf("B is recorded as %q", b)
		}
	})
	t.Run("the templates", func(t *testing.T) {
		gs := newGame(t)
		fixed := map[string]map[string]string{}
		for _, tmpl := range gs.NASCQ.EnumerateStatementActions(gs.Bridge(), []string{claim}) {
			fixed[tmpl.Type+" "+tmpl.SchemeID] = tmpl.Fixed
		}
		for key, want := range map[string]string{"support AS:sign": fort, "attack AS:sign": "", "support AS:expert_opinion": ""} {
			f, ok := fixed[key]
			if !ok || f["B"] != want || (want == "") != (len(f) == 0) {
				t.Errorf("%s: offered %v, fixed %v; want B = %q", key, ok, f, want)
			}
		}
	})
}

// Any statement on the board can be argued for or against, as the claim can,
// with a scheme that can conclude it (S9).
func TestArgueAboutStatements(t *testing.T) {
	gs := newShippedGame(t, prevEdges, "Alice", "Bob")
	gs.Config.MaxTurns = 0
	label := func(id string) caes.Label { return gs.Adapter.Graph.Statements[id].Label }
	const shouldTax, possibleTax = "should_be_performed(carbon_tax)", "possible(carbon_tax)"
	try := func(a nascq.ProposedAction) *TurnResult {
		t.Helper()
		r, err := gs.ExecuteTurn(a)
		if err != nil {
			t.Fatal(err)
		}
		return r
	}
	a1 := play(t, gs, prSupportAction()) // Alice

	// Bob argues against a premise, as against a claim: a witness says the
	// tax is not possible. The premise, and with it a1, is out.
	against := nascq.ProposedAction{Type: "attack", TargetStmtID: possibleTax, SchemeID: "AS:position_to_know",
		VariableBindings: map[string]string{"W": "the finance minister", "D": "the budget"}}
	a2 := play(t, gs, against)
	if label(possibleTax) != caes.Out || label(shouldTax) != caes.Out {
		t.Fatalf("after the argument against %s: it is %v, the claim %v", possibleTax, label(possibleTax), label(shouldTax))
	}
	if c := gs.Adapter.Graph.Arguments[a2].Conclusion.Id; c != "¬"+possibleTax {
		t.Fatalf("the argument against concludes %s", c)
	}
	if m := gs.MoveHistory[len(gs.MoveHistory)-1]; m.Action.AttackType != "undermining" || m.Action.VariableBindings["S"] != "¬"+possibleTax {
		t.Fatalf("recorded as %+v", m.Action)
	}

	// Practical reasoning concludes what should be done, not what is
	// possible: it cannot argue for the premise.
	r := try(nascq.ProposedAction{Type: "support", TargetStmtID: possibleTax, SchemeID: "AS:practical_reasoning",
		VariableBindings: map[string]string{"A": "x", "S1": "y", "S2": "z", "G": "g", "V": "v"}})
	if r.Accepted || !strings.Contains(r.Error, "S9") {
		t.Fatalf("practical reasoning for %s: %+v", possibleTax, r)
	}
	// Nor can it argue against what should be done: no scheme of the core
	// set concludes ¬should_be_performed(A).
	r = try(nascq.ProposedAction{Type: "attack", TargetStmtID: shouldTax, SchemeID: "AS:consequences",
		VariableBindings: map[string]string{"G": "higher prices"}})
	if r.Accepted || !strings.Contains(r.Error, "S9") {
		t.Fatalf("consequences against %s: %+v", shouldTax, r)
	}
	// An argument from consequences for the claim: the statement fixes A,
	// which Bob need not give, and may not give otherwise.
	r = try(nascq.ProposedAction{Type: "support", TargetStmtID: shouldTax, SchemeID: "AS:consequences",
		VariableBindings: map[string]string{"A": "a fuel tax", "G": "cleaner air"}})
	if r.Accepted || !strings.Contains(r.Error, "S9") || !strings.Contains(r.Error, "leave A out") {
		t.Fatalf("consequences with another A: %+v", r)
	}
	a3 := play(t, gs, nascq.ProposedAction{Type: "support", TargetStmtID: shouldTax, SchemeID: "AS:consequences",
		VariableBindings: map[string]string{"G": "cleaner air"}})
	arg := gs.Adapter.Graph.Arguments[a3]
	if arg.Conclusion.Id != shouldTax || arg.Premises[0].Stmt.Id != "brings_about(carbon_tax,cleaner_air)" {
		t.Fatalf("a3 concludes %s from %s", arg.Conclusion.Id, arg.Premises[0].Stmt.Id)
	}

	// A statement that is not on the board, and a move naming both a
	// statement and an argument, are refused.
	r = try(nascq.ProposedAction{Type: "support", TargetStmtID: "possible(world_peace)", SchemeID: "AS:position_to_know",
		VariableBindings: map[string]string{"W": "w", "D": "d"}})
	if r.Accepted || !strings.Contains(r.Error, "S7") {
		t.Fatalf("a statement not on the board: %+v", r)
	}
	r = try(nascq.ProposedAction{Type: "support", TargetStmtID: possibleTax, TargetArgID: a1, SchemeID: "AS:position_to_know",
		VariableBindings: map[string]string{"W": "w", "D": "d"}})
	if r.Accepted || !strings.Contains(r.Error, "S0") {
		t.Fatalf("a statement and an argument: %+v", r)
	}

	// The direct moves on an argument are checked the same way: a rebuttal
	// with practical reasoning would conclude ¬should_be_performed(...).
	r = try(nascq.ProposedAction{Type: "attack", AttackType: "rebuttal", TargetArgID: a1, SchemeID: "AS:practical_reasoning",
		VariableBindings: map[string]string{"A": "x", "S1": "y", "S2": "z", "G": "g", "V": "v"}})
	if r.Accepted || !strings.Contains(r.Error, "S9") {
		t.Fatalf("a direct rebuttal with practical reasoning: %+v", r)
	}

	// Bob passes; Alice argues for the undermined premise with Other: the
	// issue is weighed again.
	gs.NASCQ.EnableOther()
	try(nascq.ProposedAction{Type: "abstain"})
	a4 := play(t, gs, nascq.ProposedAction{Type: "support", TargetStmtID: possibleTax, SchemeID: nascq.OtherSchemeID,
		VariableBindings: map[string]string{"P1": "Parliament passed a similar tax in 2008"}})
	if c := gs.Adapter.Graph.Arguments[a4].Conclusion.Id; c != possibleTax {
		t.Fatalf("the Other argument for %s concludes %s", possibleTax, c)
	}
	if errs := gs.CheckInvariants(); len(errs) > 0 {
		t.Fatal(errs)
	}
}

// A challenge ("why should we accept that?") is answered by any argument
// for the premise, not only by a defence through the question.
func TestChallengeAnsweredByAnArgumentForThePremise(t *testing.T) {
	gs := newShippedGame(t, prevEdges, "Alice", "Bob")
	gs.Config.MaxTurns, gs.Config.AnyPremise = 0, true
	gs.NASCQ.EnablePremiseQuestion()
	a1 := play(t, gs, prSupportAction())
	const circ = "current_circumstances(current_state)"
	play(t, gs, nascq.ProposedAction{Type: "question", AnswersCQID: nascq.CQPremiseAcceptable, TargetArgID: a1, TargetPremiseID: circ})
	if l := gs.Adapter.Graph.Statements[circ].Label; l != caes.Out {
		t.Fatalf("the challenged premise is %v", l)
	}
	if len(gs.Questions) != 1 || !gs.Questions[0].Open() || gs.Questions[0].Owner != "Alice" {
		t.Fatalf("open questions: %+v", gs.Questions)
	}
	a3 := play(t, gs, nascq.ProposedAction{Type: "support", TargetStmtID: circ, SchemeID: "AS:expert_opinion",
		VariableBindings: map[string]string{"W": "the statistics office", "D": "the economy"}})
	if q := gs.Questions[0]; q.AnsweredBy != a3 {
		t.Fatalf("the challenge is answered by %q, want %s", q.AnsweredBy, a3)
	}
	if l := gs.Adapter.Graph.Statements[circ].Label; l != caes.In {
		t.Fatalf("the premise argued for is %v", l)
	}
}

// A scheme whose conclusion is not the answer cannot back it (S9): a
// consequences argument's premises support "do A", not "another action is
// better". The audit of 2026-10-13 (§4) found the old rule, where the
// backup edge stood for the missing link, let such an argument conclude an
// answer its premises do not support.
//
// A prose bridge cannot change this. An answer-variable scheme can instead
// argue the answer explicitly; its conclusion and applicable questions
// must then concern that answer.
func TestConclusionQuestionsOfAnswerArguments(t *testing.T) {
	add := func(edge string) []byte {
		return withBackupEdge(t, prevEdges, edge)
	}
	gs := newShippedGame(t, add(`{ "scheme": "AS:consequences", "cq": "CQ:other_means" }`), "Alice", "Bob")
	gs.Config.MaxTurns = 0
	a1 := play(t, gs, prSupportAction())
	bad := answer("attack", "CQ:other_means", "AS:consequences", a1, map[string]string{"A": "subsidize insulation", "G": "lower emissions"})
	if r, err := gs.ExecuteTurn(bad); err != nil || r.Accepted || !strings.Contains(r.Error, "S9") {
		t.Fatalf("an answer its scheme cannot conclude: %+v %v", r, err)
	}
	for _, tmpl := range gs.NASCQ.EnumerateActions(gs.Bridge(), []string{a1}) {
		if tmpl.AnswersCQID == "CQ:other_means" && tmpl.SchemeID == "AS:consequences" {
			t.Fatalf("offered %+v", tmpl)
		}
	}

	gs = newShippedGame(t, add(`{ "scheme": "AS:consequences", "cq": "CQ:other_means", "bridge": "test: a good consequence of another action shows it achieves the goal" }`), "Alice", "Bob")
	gs.Config.MaxTurns = 0
	if again := play(t, gs, prSupportAction()); again != a1 {
		t.Fatalf("the new game's first argument is %s, not %s", again, a1)
	}
	if r, err := gs.ExecuteTurn(bad); err != nil || r.Accepted || !strings.Contains(r.Error, "S9") {
		t.Fatalf("a prose bridge changed the scheme conclusion: %+v %v", r, err)
	}
	a2 := play(t, gs, answer("attack", "CQ:other_means", "AS:position_to_know", a1,
		map[string]string{"W": "an energy auditor", "D": "home insulation"}))
	if c := gs.Adapter.Graph.Arguments[a2].Conclusion.Id; !strings.HasPrefix(c, "realize_more_effectively(") {
		t.Fatalf("the answer concludes %s", c)
	}
	if b := gs.MoveHistory[len(gs.MoveHistory)-1].Bridge; b != "" {
		t.Fatalf("new move records a prose bridge: %q", b)
	}
	for _, tmpl := range gs.NASCQ.EnumerateActions(gs.Bridge(), []string{a2}) {
		if tmpl.Locus.Kind == nascq.LocusConclusion {
			t.Errorf("offered %s about the conclusion of %s", tmpl.AnswersCQID, a2)
		}
	}
	r, err := gs.ExecuteTurn(answer("attack", "CQ:side_effect", "AS:sign", a2, map[string]string{"A": "x"}))
	if err != nil || r.Accepted || !strings.Contains(r.Error, "not applicable") {
		t.Fatalf("side effects of %s: %+v %v", a2, r, err)
	}
	// Its other questions still apply, and its conclusion can be argued
	// against as a statement.
	play(t, gs, nascq.ProposedAction{Type: "attack", TargetStmtID: gs.Adapter.Graph.Arguments[a2].Conclusion.Id, SchemeID: "AS:position_to_know",
		VariableBindings: map[string]string{"W": "an energy auditor", "D": "home insulation"}})
}

// Negative consequences concludes ¬should_be_performed(A), so it can argue
// against what should be done, with A fixed by the statement; goal-based
// practical reasoning stands beside the value-based one, with its own
// questions.
func TestNegativeConsequencesAndGoalBasedReasoning(t *testing.T) {
	gs := newShippedGame(t, prevEdges, "Alice", "Bob")
	gs.Config.MaxTurns = 0
	const shouldTax = "should_be_performed(carbon_tax)"
	a1 := play(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:practical_reasoning_goal",
		VariableBindings: map[string]string{"A": "carbon tax", "S1": "rising emissions", "S2": "lower emissions", "G": "the 2030 target"}})
	if c := gs.Adapter.Graph.Arguments[a1].Conclusion.Id; c != shouldTax {
		t.Fatalf("a1 concludes %s", c)
	}
	cqs := map[string]bool{}
	for _, tmpl := range gs.NASCQ.EnumerateActions(gs.Bridge(), []string{a1}) {
		cqs[tmpl.AnswersCQID] = true
	}
	for _, cq := range []string{"CQ:conflicting_goals", "CQ:intervening_actions", "CQ:goal_possible", "CQ:possibility", "CQ:side_effect"} {
		if !cqs[cq] {
			t.Errorf("%s is not offered on goal-based practical reasoning (%v)", cq, cqs)
		}
	}
	a2 := play(t, gs, nascq.ProposedAction{Type: "attack", TargetStmtID: shouldTax, SchemeID: "AS:negative_consequences",
		VariableBindings: map[string]string{"G": "higher heating bills for poor households"}})
	arg := gs.Adapter.Graph.Arguments[a2]
	if arg.Conclusion.Id != "¬"+shouldTax || arg.Premises[0].Stmt.Id != "brings_about(carbon_tax,higher_heating_bills_for_poor_households)" {
		t.Fatalf("a2 concludes %s from %s", arg.Conclusion.Id, arg.Premises[0].Stmt.Id)
	}
	// 0.65 against 0.65: a tie under PE leaves the claim out.
	if l := gs.Adapter.Graph.Statements[shouldTax].Label; l != caes.Out {
		t.Fatalf("the claim is %v", l)
	}
	// Alice answers the Opposite Consequences question with positive
	// consequences: a rebuttal of a2, for the claim.
	play(t, gs, answer("attack", "CQ:opposite_consequences", "AS:consequences", a2, map[string]string{"A": "carbon tax", "G": "cleaner air"}))
	if got := gs.Say("¬" + shouldTax); got != "‘Carbon tax’ should not be done." {
		t.Fatalf("the negation reads %q", got)
	}
}

// An answer whose backing scheme concludes the answer's form must be about
// the same action: positive consequences rebutting a negative-consequences
// argument against the carbon tax must be about the carbon tax.
func TestAnswerFixesTheSchemesConclusion(t *testing.T) {
	gs := newShippedGame(t, prevEdges, "Alice", "Bob")
	gs.Config.MaxTurns = 0
	a1 := play(t, gs, prSupportAction())
	_ = a1
	a2 := play(t, gs, nascq.ProposedAction{Type: "attack", TargetStmtID: "should_be_performed(carbon_tax)", SchemeID: "AS:negative_consequences",
		VariableBindings: map[string]string{"G": "higher heating bills"}})
	r, err := gs.ExecuteTurn(answer("attack", "CQ:opposite_consequences", "AS:consequences", a2, map[string]string{"A": "a fuel subsidy", "G": "cheaper travel"}))
	if err != nil || r.Accepted || !strings.Contains(r.Error, "S9") {
		t.Fatalf("an answer about another action: %+v %v", r, err)
	}
	a3 := play(t, gs, answer("attack", "CQ:opposite_consequences", "AS:consequences", a2, map[string]string{"G": "cleaner air"}))
	if p := gs.Adapter.Graph.Arguments[a3].Premises[0].Stmt.Id; p != "brings_about(carbon_tax,cleaner_air)" {
		t.Fatalf("a3's premise: %s", p)
	}
}

// Q2 refuses a question raised again about the same argument, but two
// premises of one argument can each be challenged.
func TestChallengeEachPremise(t *testing.T) {
	gs := newShippedGame(t, prevEdges, "Alice", "Bob")
	gs.Config.MaxTurns, gs.Config.AnyPremise = 0, true
	gs.NASCQ.EnablePremiseQuestion()
	a1 := play(t, gs, prSupportAction())
	ask := func(premise string) *TurnResult {
		r, err := gs.ExecuteTurn(nascq.ProposedAction{Type: "question", AnswersCQID: nascq.CQPremiseAcceptable, TargetArgID: a1, TargetPremiseID: premise})
		if err != nil {
			t.Fatal(err)
		}
		return r
	}
	if r := ask("current_circumstances(current_state)"); !r.Accepted {
		t.Fatalf("first challenge: %+v", r)
	}
	gs.ExecuteTurn(nascq.ProposedAction{Type: "abstain"})
	if r := ask("worthy_goal(reduce_emissions)"); !r.Accepted {
		t.Fatalf("a challenge of another premise: %+v", r)
	}
	gs.ExecuteTurn(nascq.ProposedAction{Type: "abstain"})
	if r := ask("current_circumstances(current_state)"); r.Accepted || !strings.Contains(r.Error, "Q2") {
		t.Fatalf("the same challenge again: %+v", r)
	}
}
