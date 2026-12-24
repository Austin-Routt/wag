package game

import (
	"strings"
	"testing"

	caes "github.com/carneades/carneades-4/src/engine/caes"

	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/nascq"
)

// The review of game-moves (b6da10c), its probes of assert, why and concede
// (docs/game-rules.md §10).

// Probe P1: two contradictory concessions, the second silently withdrawing
// the first. Accepting a statement rejects its complement (Gordon, Prakken
// and Walton 2007, p. 16): a statement that is rejected is not conceded (C4).
func TestAConcessionOfARejectedStatementIsRefused(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns = 0
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "p"})                  // Pro
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "¬p"})                 // Con
	act(t, gs, nascq.ProposedAction{Type: ActConcede, TargetStmtID: "¬p"})             // Pro concedes ¬p: p is rejected
	refusedAct(t, gs, nascq.ProposedAction{Type: ActConcede, TargetStmtID: "p"}, "C4") // Con
	if gs.Adapter.Decision("¬p") != carneades.DecisionAccepted || label(gs, "¬p") != caes.In || label(gs, "p") != caes.Out {
		t.Fatalf("after the refused concession: ¬p %s %v, p %v", gs.Adapter.Decision("¬p"), label(gs, "¬p"), label(gs, "p"))
	}
}

// Probe P2: with three players, a statement questioned and then asserted
// by a third player was In on the third player's presumption, and could not
// be questioned again (W2). W2 and the why consider only the presumptions
// not yet questioned: the third player's is, and is owed by it.
func TestAStatementAssertedAgainByAThirdPlayerIsQuestionedAgain(t *testing.T) {
	gs := newDataGame(t, "A", "B", "C")
	gs.Config.MaxTurns = 0
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "p"}) // A
	act(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "p"}) // B
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "p"}) // C
	if label(gs, "p") != caes.In {
		t.Fatalf("asserted again by C: p is %v", label(gs, "p"))
	}
	pass(t, gs)                                                       // A
	act(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "p"}) // B
	if label(gs, "p") != caes.Out || len(gs.Questions) != 2 || gs.Questions[1].Owner != "C" || gs.Questions[0].Owner != "A" {
		t.Fatalf("the second why: p %v, questions %+v", label(gs, "p"), gs.Questions)
	}
	pass(t, gs)                                                                    // C
	refusedAct(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "p"}, "W2") // A: every other presumption of p is questioned
}

// Probe P6: an assertion for an argument's inference, which a question
// put out of force: the assertion's argument tied the question's, so the
// argument was in force again while the question stayed open. An assertion
// answers no question (Prakken 2008, ms. p. 7: why is answered by an
// argument for what it questions): an assertion for an inference weighs
// nothing, so a question at the inference keeps the argument out of force
// until it is answered, whichever came first. Played on the data before
// change 6 (a), whose sign asks CQ:other_event at the inference: the shipped
// data asks it at sign's exception since (D002), and asks no scheme's
// question at the inference.
func TestAnAssertionForAnInferenceAnswersNoQuestion(t *testing.T) {
	for _, first := range []string{"question", "assertion"} {
		gs := newGameBefore6a(t, "Pro", "Con")
		gs.Config.MaxTurns = 0
		a1 := play(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:sign",
			VariableBindings: map[string]string{"A": "wet streets", "B": "rain"}}) // Pro
		concl := gs.Adapter.Graph.Arguments[a1].Conclusion.Id
		question := nascq.ProposedAction{Type: "question", TargetArgID: a1, AnswersCQID: "CQ:other_event"}
		assert := nascq.ProposedAction{Type: ActAssert, Statement: "no_sprinklers_here", TargetArgID: a1, Polarity: "for"}
		if first == "question" {
			play(t, gs, question) // Con
			act(t, gs, assert)    // Pro
		} else {
			pass(t, gs)           // Con
			act(t, gs, assert)    // Pro
			play(t, gs, question) // Con
		}
		if inForce(gs, a1) || label(gs, concl) != caes.Out || len(gs.Questions) != 1 || !gs.Questions[0].Open() {
			t.Fatalf("%s first: %s weight %v, %s %v, questions %+v", first, a1, gs.Adapter.Graph.Arguments[a1].Weight, concl,
				label(gs, concl), gs.Questions)
		}
	}
}

// Probe P8: an assertion for a challenged premise closed the challenge (the
// premise still Out, tied). An assertion answers no question: the challenge
// stays open, and its owner, who answered nothing, loses with AnswerWithin.
func TestAnAssertionForAChallengedPremiseAnswersNoQuestion(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns, gs.Config.AnswerWithin, gs.Config.AnyPremise = 0, 1, true
	gs.NASCQ.EnablePremiseQuestion()
	a1 := play(t, gs, ferries()) // Pro
	const premise = "brings_about(run_ferries_at_night,shift_workers_get_home)"
	play(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: a1, AnswersCQID: "CQ:likelihood"}) // Con
	act(t, gs, assertion("ferries_are_used_at_night", premise, "for"))                                 // Pro
	if q := gs.Questions[0]; !q.Open() || label(gs, premise) != caes.Out {
		t.Fatalf("the challenge after the assertion: %+v, %s %v", q, premise, label(gs, premise))
	}
	if !gs.Terminated || gs.Loser != "Pro" {
		t.Fatalf("Pro answered nothing: terminated %v, loser %q (%s)", gs.Terminated, gs.Loser, gs.TerminationReason)
	}
}

// An assertion for a statement asked why of answers nothing either: the why
// withdraws every bare reason for the statement as it withdraws the
// asserter's presumption, a reason asserted before it included, and its
// asserter, who owes the answer, does not assert the statement or a reason
// for it after it (A4); another player's new assertion of it can be asked
// why again (W2).
func TestAnAssertionForAStatementAskedWhyAnswersNothing(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns = 0
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "q"}) // Pro
	pass(t, gs)                                                       // Con
	r := act(t, gs, assertion("r", "q", "for"))                       // Pro: a bare reason for q
	act(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "q"}) // Con
	if label(gs, "q") != caes.Out || label(gs, "r") != caes.In || gs.Adapter.Graph.Arguments[r.ArgIDs[0]].Weight != 0 {
		t.Fatalf("after why q: q %v, r %v, the reason's weight %v", label(gs, "q"), label(gs, "r"), gs.Adapter.Graph.Arguments[r.ArgIDs[0]].Weight)
	}
	for _, a := range []nascq.ProposedAction{assertion("s", "q", "for"), assertion("q", "r", "for")} {
		res, err := gs.ExecuteTurn(a) // Pro
		if err != nil || res.Accepted || !strings.HasPrefix(res.Error, "A4") {
			t.Fatalf("%+v by the player who owes why q: %v %+v", a, err, res)
		}
	}
	if label(gs, "q") != caes.Out || !gs.Questions[0].Open() || gs.Questions[0].Owner != "Pro" {
		t.Fatalf("q %v; the why %+v", label(gs, "q"), gs.Questions[0])
	}
}

// Finding 15: an assertion for an exception (against its argument) met the
// critic's burden of production with no argument, which Q1 asks of an
// exception's question. Refused (A5): the critic argues for an exception
// (Gordon, Prakken and Walton 2007, p. 19). An assertion against an
// exception is still taken.
func TestAnAssertionForAnExceptionIsRefused(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns = 0
	a1 := play(t, gs, ferries()) // Pro
	const e = "bad_outweighs(run_ferries_at_night,shift_workers_get_home)"
	for _, a := range []nascq.ProposedAction{assertion("night_noise_wakes_the_town", e, "for"), {Type: ActAssert, Statement: e},
		assertion(e, e, "for")} {
		res, err := gs.ExecuteTurn(a) // Con
		if err != nil || res.Accepted || !strings.HasPrefix(res.Error, "A5") {
			t.Fatalf("%+v: %v %+v", a, err, res)
		}
	}
	if !inForce(gs, a1) || label(gs, e) != caes.Out {
		t.Fatalf("after the refused assertions: %s weight %v, %s %v", a1, gs.Adapter.Graph.Arguments[a1].Weight, e, label(gs, e))
	}
	act(t, gs, assertion("the_ferries_are_quiet", e, "against")) // Con: against the exception, for the argument
	if !inForce(gs, a1) {
		t.Fatalf("an assertion against the exception put %s out of force", a1)
	}
}
