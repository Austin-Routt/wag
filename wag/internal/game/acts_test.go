package game

import (
	"strings"
	"testing"

	caes "github.com/carneades/carneades-4/src/engine/caes"

	"github.com/yourorg/wag/internal/nascq"
)

// act plays a move about statements and checks it was taken and that the
// game's invariants hold after it.
func act(t *testing.T, gs *GameState, a nascq.ProposedAction) *TurnResult {
	t.Helper()
	r, err := gs.ExecuteTurn(a)
	if err != nil || !r.Accepted {
		t.Fatalf("%s %q (%s%s, %s) refused: %v %+v", a.Type, a.Statement, a.TargetStmtID, a.TargetArgID, a.Polarity, err, r)
	}
	if errs := gs.CheckInvariants(); len(errs) > 0 {
		t.Fatalf("after %s %q: %v", a.Type, a.Statement, errs)
	}
	return r
}

func refusedAct(t *testing.T, gs *GameState, a nascq.ProposedAction, rule string) {
	t.Helper()
	r, err := gs.ExecuteTurn(a)
	if err != nil || r.Accepted || !strings.HasPrefix(r.Error, rule) {
		t.Fatalf("%s %q (%s%s): want refused by %s, got %v %+v", a.Type, a.Statement, a.TargetStmtID, a.TargetArgID, rule, err, r)
	}
}

func assertion(stmt, target, polarity string) nascq.ProposedAction {
	return nascq.ProposedAction{Type: ActAssert, Statement: stmt, TargetStmtID: target, Polarity: polarity}
}

func pass(t *testing.T, gs *GameState) { act(t, gs, nascq.ProposedAction{Type: "abstain"}) }

func label(gs *GameState, id string) caes.Label { return gs.Adapter.Graph.Statements[id].Label }

// An asserted statement holds until it is questioned: unchallenged, it is
// In; challenged (why) and not argued for, Out; challenged and argued for,
// as the argument makes it: In while the argument is in force, Out when the
// argument's own premise is undermined (Walton and Krabbe 1995, pp. 137 and
// 186; Prakken 2008, ms. p. 7; Gordon, Prakken and Walton 2007, pp. 15-16
// and 19).
func TestAnAssertionHoldsUntilQuestioned(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns = 0
	gs.NASCQ.EnableOther()
	const q = "night_ferries_are_safe"
	r := act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: q})
	if len(r.ArgIDs) != 0 || len(r.Presumptions) != 1 || label(gs, q) != caes.In {
		t.Fatalf("unchallenged: %+v, %s is %v", r, q, label(gs, q))
	}
	act(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: q}) // Con
	if label(gs, q) != caes.Out {
		t.Fatalf("challenged, with no argument: %s is %v, want out", q, label(gs, q))
	}
	if len(gs.Questions) != 1 || !gs.Questions[0].Open() || gs.Questions[0].Owner != "Pro" || gs.Questions[0].CQID != CQWhy {
		t.Fatalf("the why is not Pro's open question: %+v", gs.Questions)
	}
	// Pro argues for it, with Other: In, and the why is answered.
	a := play(t, gs, nascq.ProposedAction{Type: "support", TargetStmtID: q, SchemeID: nascq.OtherSchemeID,
		VariableBindings: map[string]string{"P1": "the ferries have run at night for years without an accident"}})
	if label(gs, q) != caes.In || gs.Questions[0].AnsweredBy != a {
		t.Fatalf("challenged and argued: %s is %v, the why answered by %q", q, label(gs, q), gs.Questions[0].AnsweredBy)
	}
	// Con undermines the argument's premise: per the argument, Out again.
	premise := gs.Adapter.Graph.Arguments[a].Premises[0].Stmt.Id
	play(t, gs, nascq.ProposedAction{Type: "attack", TargetStmtID: premise, SchemeID: "AS:expert_opinion",
		VariableBindings: map[string]string{"W": "the harbour master", "D": "ferry safety"}})
	if label(gs, q) != caes.Out {
		t.Fatalf("challenged, and its argument's premise undermined: %s is %v, want out", q, label(gs, q))
	}
}

// An assertion is for or against its target, as a reason of a presumption's
// weight: against a premise, it ties the premise's presumption, which is
// then Out until the premise is backed or the assertion is questioned; why
// it, and the premise holds again. Asserting the premise's opposite makes it
// the other position of the premise's issue, with the same effect. Against
// an argument's inference, it puts the argument out of force until it is
// questioned. The assertion's argument earns nothing, and takes no critical
// question (it has no scheme).
func TestAnAssertionBearsOnItsTarget(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns = 0
	a1 := play(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:consequences",
		VariableBindings: map[string]string{"A": "run ferries at night", "G": "shift workers get home"}})
	concl := gs.Adapter.Graph.Arguments[a1].Conclusion.Id
	premise := "brings_about(run_ferries_at_night,shift_workers_get_home)"
	if label(gs, concl) != caes.In {
		t.Fatalf("%s is %v", concl, label(gs, concl))
	}
	score := gs.Players[1].Score
	r := act(t, gs, assertion("shift_workers_drive_home", premise, "against")) // Con
	if len(r.ArgIDs) != 1 || label(gs, premise) != caes.Out || label(gs, concl) != caes.Out || label(gs, "shift_workers_drive_home") != caes.In {
		t.Fatalf("against the premise: %+v; premise %v, conclusion %v", r, label(gs, premise), label(gs, concl))
	}
	if gs.Players[1].Score != score {
		t.Errorf("the assertion scored %v", gs.Players[1].Score-score)
	}
	if got := gs.SchemeName(gs.Adapter.Graph.Arguments[r.ArgIDs[0]]); got != "assertion" {
		t.Errorf("the assertion's argument reads as %q", got)
	}
	refusedAct(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: r.ArgIDs[0], AnswersCQID: nascq.CQPremiseAcceptable,
		TargetPremiseID: "shift_workers_drive_home"}, "S3") // Pro: no scheme, no critical question
	act(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "shift_workers_drive_home"}) // Pro
	if label(gs, "shift_workers_drive_home") != caes.Out || label(gs, premise) != caes.In || label(gs, concl) != caes.In {
		t.Fatalf("after why: assertion %v, premise %v, conclusion %v", label(gs, "shift_workers_drive_home"), label(gs, premise), label(gs, concl))
	}

	// The premise's opposite, asserted: the other position of its issue.
	gs2 := newDataGame(t, "Pro", "Con")
	gs2.Config.MaxTurns = 0
	play(t, gs2, nascq.ProposedAction{Type: "support", SchemeID: "AS:consequences",
		VariableBindings: map[string]string{"A": "run ferries at night", "G": "shift workers get home"}})
	r = act(t, gs2, assertion("¬"+premise, premise, "against"))
	if len(r.ArgIDs) != 0 || label(gs2, premise) != caes.Out {
		t.Fatalf("the opposite asserted: %+v; premise %v", r, label(gs2, premise))
	}
	act(t, gs2, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "¬" + premise})
	if label(gs2, premise) != caes.In || label(gs2, "¬"+premise) != caes.Out {
		t.Fatalf("its opposite questioned: premise %v, opposite %v", label(gs2, premise), label(gs2, "¬"+premise))
	}

	// Against an argument's inference, and for a statement.
	gs3 := newDataGame(t, "Pro", "Con")
	gs3.Config.MaxTurns = 0
	b1 := play(t, gs3, nascq.ProposedAction{Type: "support", SchemeID: "AS:consequences",
		VariableBindings: map[string]string{"A": "run ferries at night", "G": "shift workers get home"}})
	r = act(t, gs3, nascq.ProposedAction{Type: ActAssert, Statement: "the night crossing is too rough", TargetArgID: b1, Polarity: "against"})
	if label(gs3, concl) != caes.Out || gs3.Adapter.Graph.Arguments[b1].Weight != 0 {
		t.Fatalf("against the inference: the conclusion is %v", label(gs3, concl))
	}
	stmt := gs3.Adapter.Graph.Arguments[r.ArgIDs[0]].Premises[0].Stmt.Id
	if !strings.HasPrefix(stmt, "text_") {
		t.Fatalf("free text is keyed as Other's: %s", stmt)
	}
	act(t, gs3, assertion("crossings_are_timed_for_calm_water", stmt, "against")) // Pro: a counter-assertion
	if label(gs3, stmt) != caes.Out || label(gs3, concl) != caes.In {
		t.Fatalf("the undercutting assertion tied: %s %v, conclusion %v", stmt, label(gs3, stmt), label(gs3, concl))
	}
}

// The moves' own rules: an assertion names its statement, and its polarity
// with a target only; no scheme; never the engine's undercutter statement;
// not the same assertion twice; not for or against itself, nor for its own
// opposite. Why and concede are for another player's assertion, once.
func TestTheRulesOfTheStatementMoves(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns = 0
	refusedAct(t, gs, nascq.ProposedAction{Type: ActAssert}, "A1")
	refusedAct(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "p", Polarity: "for"}, "A1")
	refusedAct(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "p", TargetStmtID: "q", Polarity: "for"}, "S7")
	refusedAct(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "p", SchemeID: "AS:sign"}, "A0")
	refusedAct(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "undercut(a1)"}, "A2")
	refusedAct(t, gs, nascq.ProposedAction{Type: "support", Statement: "p", SchemeID: nascq.OtherSchemeID}, "A0")
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "p"}) // Pro
	refusedAct(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "q"}, "W1")
	refusedAct(t, gs, nascq.ProposedAction{Type: ActConcede, TargetStmtID: "q"}, "C2")
	refusedAct(t, gs, assertion("p", "p", "against"), "A2")
	refusedAct(t, gs, assertion("¬p", "p", "for"), "A2")
	act(t, gs, assertion("q", "p", "against")) // Con
	refusedAct(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "p"}, "A3")
	refusedAct(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "p", Polarity: "for"}, "W1")
	refusedAct(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "p", TargetArgID: "a1"}, "W1")
	act(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "q"})              // Pro
	refusedAct(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "q"}, "W1") // Con asserted q itself
	refusedAct(t, gs, nascq.ProposedAction{Type: ActConcede, TargetStmtID: "q"}, "C2")
	act(t, gs, nascq.ProposedAction{Type: ActConcede, TargetStmtID: "p"}) // Con
	refusedAct(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "q"}, "W2")
	pass(t, gs)
	refusedAct(t, gs, nascq.ProposedAction{Type: ActConcede, TargetStmtID: "p"}, "C3")
	refusedAct(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "p"}, "W3")

	moderated := newDataGame(t, "Pro", "Con")
	moderated.Config.Moderated = true
	refusedAct(t, moderated, nascq.ProposedAction{Type: ActAssert, Statement: "p"}, "A0")
}

// Concede accepts another player's assertion: it holds whatever is argued
// against it (an accepted statement), and the conceder's why of it is
// closed by the concession.
func TestConcedeAcceptsAnAssertion(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns = 0
	const q = "the_ferry_runs_on_time"
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: q})     // Pro
	act(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: q})     // Con
	pass(t, gs)                                                         // Pro
	act(t, gs, nascq.ProposedAction{Type: ActConcede, TargetStmtID: q}) // Con
	if label(gs, q) != caes.In || gs.Questions[0].Open() || gs.Questions[0].AnsweredBy != ConcededAnswer {
		t.Fatalf("conceded: %s is %v; the why %+v", q, label(gs, q), gs.Questions[0])
	}
	pass(t, gs) // Pro
	play(t, gs, nascq.ProposedAction{Type: "attack", TargetStmtID: q, SchemeID: "AS:expert_opinion",
		VariableBindings: map[string]string{"W": "the timetable office", "D": "timetables"}}) // Con
	if label(gs, q) != caes.In {
		t.Fatalf("an accepted statement attacked: %v", label(gs, q))
	}
}

// A why is an open question its asserter owes: an argument for the
// statement answers it, and an assertion does not (A4: its asserter does not
// assert it, or a reason for it, while it owes the answer); with AnswerWithin
// 1, the asserter who lets a turn pass without answering loses.
func TestAWhyIsOwedByTheAsserter(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns, gs.Config.AnswerWithin = 0, 1
	gs.NASCQ.EnableOther()
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "p"}) // Pro
	act(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "p"}) // Con
	refusedAct(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "r", TargetStmtID: "p", Polarity: "for"}, "A4")
	a := play(t, gs, nascq.ProposedAction{Type: "support", TargetStmtID: "p", SchemeID: nascq.OtherSchemeID,
		VariableBindings: map[string]string{"P1": "the timetable says so"}}) // Pro
	if gs.Questions[0].AnsweredBy != a || gs.Terminated || label(gs, "p") != caes.In {
		t.Fatalf("an argument for p does not answer its why: %+v; p %v", gs.Questions[0], label(gs, "p"))
	}
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "q"}) // Con
	act(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "q"}) // Pro
	pass(t, gs)                                                       // Con leaves the why of q unanswered
	if !gs.Terminated || gs.Loser != "Con" {
		t.Fatalf("Con left a why unanswered: terminated %v, loser %q (%s)", gs.Terminated, gs.Loser, gs.TerminationReason)
	}
}

// Simulate puts the assertions back as it found them, and the log describes
// the moves.
func TestStatementMovesSimulateAndDescribe(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns = 0
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "p"})
	if r, err := gs.Simulate(nascq.ProposedAction{Type: ActWhy, TargetStmtID: "p"}); err != nil || !r.Accepted {
		t.Fatalf("simulated why: %v %+v", err, r)
	}
	if len(gs.Questions) != 0 || gs.Assertions[0].Questioned != "" || label(gs, "p") != caes.In {
		t.Fatalf("Simulate left the why: %+v %+v", gs.Questions, gs.Assertions)
	}
	act(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "p"})
	for i, want := range []string{"Pro asserts “P”", "Con asks why “P”"} {
		if got := gs.DescribeMove(gs.MoveHistory[i]); !strings.Contains(got, want) {
			t.Errorf("move %d reads %q, want %q", i+1, got, want)
		}
	}
}

// An assertion's argument has no scheme, so no critical question applies to
// it (S3), but it is attacked directly as any argument is: an undercutter
// made with Other puts it out of force (14258.22, an undercutter of
// 14258.8's bare assertion). The statement it is for still holds on its
// asserter's presumption, until a why withdraws it; a reason undercut by an
// attack is left as the attack left it.
func TestAnAssertionsArgumentIsAttackedDirectly(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns = 0
	gs.NASCQ.EnableOther()
	const q = "animal_testing_is_unethical"
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: q})                                                           // Pro
	pass(t, gs)                                                                                                               // Con
	r := act(t, gs, assertion("animals_cannot_consent", q, "for"))                                                            // Pro: a reason for it
	refusedAct(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: r.ArgIDs[0], AnswersCQID: nascq.CQRelevance}, "S3") // Con
	play(t, gs, nascq.ProposedAction{Type: "attack", AttackType: "undercutter", TargetArgID: r.ArgIDs[0], SchemeID: nascq.OtherSchemeID,
		VariableBindings: map[string]string{"P1": "consent is not required of research subjects that cannot give it", "C": "x"}})
	if gs.Adapter.Graph.Arguments[r.ArgIDs[0]].Weight != 0 || label(gs, q) != caes.In {
		t.Fatalf("the assertion's argument undercut: weight %v, %s %v", gs.Adapter.Graph.Arguments[r.ArgIDs[0]].Weight, q, label(gs, q))
	}
	pass(t, gs)                                                     // Pro
	act(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: q}) // Con
	if label(gs, q) != caes.Out || gs.Questions[0].Owner != "Pro" {
		t.Fatalf("asked why: %s %v, the why %+v", q, label(gs, q), gs.Questions[0])
	}
}

// A revealed premise is an assumption of the argument it is revealed in
// (Gordon and Walton 2006, pp. 5 and 8; Gordon, Prakken and Walton 2007,
// p. 7), presumed by the player who reveals it: so it holds until
// questioned, and the argument is in force only while it holds; it can then
// be questioned (the premise's challenge), backed and attacked as any
// premise. Here the owner reveals it, and answers for it (the critic's
// reveal: reveal_review_test.go).
func TestARevealedPremiseIsAnAssumptionOfItsArgument(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns, gs.Config.AnyPremise = 0, true
	gs.NASCQ.EnableOther()
	gs.NASCQ.EnablePremiseQuestion()
	a1 := play(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:consequences",
		VariableBindings: map[string]string{"A": "run ferries at night", "G": "shift workers get home"}}) // Pro
	concl := gs.Adapter.Graph.Arguments[a1].Conclusion.Id
	const hidden = "night_crews_are_available"
	pass(t, gs)                                                                                // Con
	r := act(t, gs, nascq.ProposedAction{Type: ActReveal, TargetArgID: a1, Statement: hidden}) // Pro
	arg := gs.Adapter.Graph.Arguments[a1]
	if len(arg.Premises) != 3 || arg.Premises[2].Stmt.Id != hidden || len(r.Presumptions) != 1 ||
		gs.Adapter.ArgumentOwner(r.Presumptions[0]) != "Pro" || label(gs, hidden) != caes.In || label(gs, concl) != caes.In {
		t.Fatalf("revealed: premises %d, presumptions %v, %s %v, conclusion %v", len(arg.Premises), r.Presumptions, hidden, label(gs, hidden), label(gs, concl))
	}
	play(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: a1, AnswersCQID: nascq.CQPremiseAcceptable, TargetPremiseID: hidden}) // Con
	if label(gs, hidden) != caes.Out || label(gs, concl) != caes.Out || gs.Questions[0].Owner != "Pro" {
		t.Fatalf("questioned: %s %v, conclusion %v, owed by %s", hidden, label(gs, hidden), label(gs, concl), gs.Questions[0].Owner)
	}
	play(t, gs, nascq.ProposedAction{Type: "support", TargetStmtID: hidden, SchemeID: nascq.OtherSchemeID,
		VariableBindings: map[string]string{"P1": "the night roster is full"}}) // Pro backs it
	if label(gs, hidden) != caes.In || label(gs, concl) != caes.In {
		t.Fatalf("backed: %s %v, conclusion %v", hidden, label(gs, hidden), label(gs, concl))
	}
	play(t, gs, nascq.ProposedAction{Type: "attack", TargetStmtID: hidden, SchemeID: "AS:expert_opinion",
		VariableBindings: map[string]string{"W": "the union", "D": "crew rosters"}}) // Con attacks it
	if label(gs, hidden) != caes.Out || label(gs, concl) != caes.Out {
		t.Fatalf("attacked: %s %v, conclusion %v", hidden, label(gs, hidden), label(gs, concl))
	}
	if got := gs.DescribeMove(gs.MoveHistory[2]); !strings.Contains(got, "Pro reveals") || !strings.Contains(got, a1) {
		t.Errorf("the log reads %q", got)
	}
}

// In an assertion's argument, which takes no question, a revealed premise is
// questioned with why, which its revealer owes (here the argument's owner);
// and reveal's rules: an argument a move made and a statement, nothing else
// (H1); not its conclusion, its opposite, a premise or an exception it has,
// nor the engine's undercutter (H2); a reveal that would make a cycle is
// refused and leaves the argument as it was, as Simulate does.
func TestRevealInAnAssertionAndItsRules(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns = 0
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "x"}) // Pro
	pass(t, gs)
	r := act(t, gs, assertion("y", "x", "for")) // Pro: y, for x
	a1 := r.ArgIDs[0]
	pass(t, gs)
	act(t, gs, nascq.ProposedAction{Type: ActReveal, TargetArgID: a1, Statement: "y_is_relevant_to_x"}) // Pro
	act(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "y_is_relevant_to_x"})                  // Con
	if label(gs, "y_is_relevant_to_x") != caes.Out || gs.Adapter.Graph.Arguments[a1].Weight != 0 || gs.Questions[0].Owner != "Pro" {
		t.Fatalf("why of a revealed premise: %v, %s's weight %v, owed by %s", label(gs, "y_is_relevant_to_x"), a1,
			gs.Adapter.Graph.Arguments[a1].Weight, gs.Questions[0].Owner)
	}
	pass(t, gs)                                  // Pro
	r2 := act(t, gs, assertion("z", "y", "for")) // Con: z, for y
	pass(t, gs)
	for _, c := range []struct {
		a    nascq.ProposedAction
		rule string
	}{
		{nascq.ProposedAction{Type: ActReveal, Statement: "w"}, "H1"},
		{nascq.ProposedAction{Type: ActReveal, TargetArgID: a1, Statement: "w", Polarity: "for"}, "H1"},
		{nascq.ProposedAction{Type: ActReveal, TargetArgID: "a99", Statement: "w"}, "S7"},
		{nascq.ProposedAction{Type: ActReveal, TargetArgID: a1, Statement: "x"}, "H2"},
		{nascq.ProposedAction{Type: ActReveal, TargetArgID: a1, Statement: "y"}, "H2"},
		{nascq.ProposedAction{Type: ActReveal, TargetArgID: a1, Statement: "undercut(a1)"}, "H2"},
		{nascq.ProposedAction{Type: ActReveal, TargetArgID: gs.Questions[0].ArgID, Statement: "w"}, "H2"},
	} {
		refusedAct(t, gs, c.a, c.rule)
	}
	// x in z's argument for y: y needs x, and x needs y (through y's argument for x): a cycle.
	before := len(gs.Adapter.Graph.Arguments[r2.ArgIDs[0]].Premises)
	if res, err := gs.ExecuteTurn(nascq.ProposedAction{Type: ActReveal, TargetArgID: r2.ArgIDs[0], Statement: "x"}); err != nil || res.Accepted || !strings.Contains(res.Error, "cycle") {
		t.Fatalf("a reveal that makes a cycle: %v %+v", err, res)
	}
	if got := len(gs.Adapter.Graph.Arguments[r2.ArgIDs[0]].Premises); got != before {
		t.Fatalf("the refused reveal left %d premises, %d before", got, before)
	}
	if res, err := gs.Simulate(nascq.ProposedAction{Type: ActReveal, TargetArgID: r2.ArgIDs[0], Statement: "w"}); err != nil || !res.Accepted {
		t.Fatalf("simulated reveal: %v %+v", err, res)
	}
	if got := len(gs.Adapter.Graph.Arguments[r2.ArgIDs[0]].Premises); got != before {
		t.Fatalf("Simulate left %d premises, %d before", got, before)
	}
	if errs := gs.CheckInvariants(); len(errs) > 0 {
		t.Fatal(errs)
	}
}
