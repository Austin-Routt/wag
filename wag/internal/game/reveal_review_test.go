package game

import (
	"strings"
	"testing"

	caes "github.com/carneades/carneades-4/src/engine/caes"

	"github.com/yourorg/wag/internal/nascq"
)

// The review of game-moves (b6da10c), its probes of the reveal move
// (docs/game-rules.md §11): a reveal could put an argument out of force for
// good, or at once, and a reveal by a critic committed the argument's owner.

// ferries is Pro's argument from consequences: should_be_performed(run_ferries_at_night)
// from brings_about(run_ferries_at_night,shift_workers_get_home) and good(shift_workers_get_home).
func ferries() nascq.ProposedAction {
	return nascq.ProposedAction{Type: "support", SchemeID: "AS:consequences",
		VariableBindings: map[string]string{"A": "run ferries at night", "G": "shift workers get home"}}
}

func revealIn(arg, stmt string) nascq.ProposedAction {
	return nascq.ProposedAction{Type: ActReveal, TargetArgID: arg, Statement: stmt}
}

func inForce(gs *GameState, arg string) bool { return gs.Adapter.Graph.Arguments[arg].Weight > 0 }

// Probe P3: the opposite of one of the argument's premises, or of one of its
// exceptions, revealed as a premise of it: the argument could never be in
// force again (a premise and its opposite are never both In; an exception's
// opposite, presumed, would turn the critic's burden of producing the
// exception into the owner's of proving an assumption). H2 refuses both.
func TestARevealOfTheOppositeOfAPremiseOrAnExceptionIsRefused(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns = 0
	a1 := play(t, gs, ferries()) // Pro
	const premise = "brings_about(run_ferries_at_night,shift_workers_get_home)"
	const exception = "bad_outweighs(run_ferries_at_night,shift_workers_get_home)"
	if got := gs.Adapter.ExceptionOf(exception); len(got) != 1 || got[0] != a1 {
		t.Fatalf("%s is no exception of %s: %v", exception, a1, got)
	}
	for _, s := range []string{"¬" + premise, "¬" + exception} {
		r, err := gs.ExecuteTurn(revealIn(a1, s)) // Con
		if err != nil || r.Accepted || !strings.HasPrefix(r.Error, "H2") || !strings.Contains(r.Error, "opposite") {
			t.Fatalf("reveal of %s: %v %+v", s, err, r)
		}
	}
	if arg := gs.Adapter.Graph.Arguments[a1]; len(arg.Premises) != 2 || !inForce(gs, a1) {
		t.Fatalf("%s after the refused reveals: %d premises, weight %v", a1, len(arg.Premises), arg.Weight)
	}
}

// The server's probe: a statement that is rejected, its opposite conceded
// (accepted), revealed as a premise: the argument could never be in force
// again. H2 refuses it.
func TestARevealOfARejectedStatementIsRefused(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns = 0
	a1 := play(t, gs, ferries())                                                             // Pro
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "night_ferries_are_unsafe"}) // Con
	act(t, gs, nascq.ProposedAction{Type: ActConcede, TargetStmtID: "night_ferries_are_unsafe"})
	r, err := gs.ExecuteTurn(revealIn(a1, "¬night_ferries_are_unsafe")) // Con
	if err != nil || r.Accepted || !strings.HasPrefix(r.Error, "H2") || !strings.Contains(r.Error, "rejected") {
		t.Fatalf("reveal of a rejected statement: %v %+v", err, r)
	}
	if !inForce(gs, a1) || len(gs.Adapter.Graph.Arguments[a1].Premises) != 2 {
		t.Fatalf("%s after the refused reveal: weight %v", a1, gs.Adapter.Graph.Arguments[a1].Weight)
	}
}

// Probe P5: a reveal of a statement that would not hold once revealed (here
// the other position of an issue whose first position the revealer
// asserted): one reveal, and the argument out of force. A reveal changes
// nothing on the board but the argument's premises: it earns and costs
// nothing, so H2 refuses it; a reveal that holds leaves every label and score
// as it was, in live scoring too.
func TestARevealChangesNoLabelAndNoScore(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns = 0
	gs.Config.Scoring.Model = ScoringLive
	a1 := play(t, gs, ferries())                                                       // Pro
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "¬crews_are_trained"}) // Con
	pass(t, gs)                                                                        // Pro
	concl := gs.Adapter.Graph.Arguments[a1].Conclusion.Id
	r, err := gs.ExecuteTurn(revealIn(a1, "crews_are_trained")) // Con
	if err != nil || r.Accepted || !strings.HasPrefix(r.Error, "H2") {
		t.Fatalf("reveal of a statement that would not hold: %v %+v", err, r)
	}
	if !inForce(gs, a1) || label(gs, concl) != caes.In {
		t.Fatalf("after the refused reveal: %s weight %v, %s %v", a1, gs.Adapter.Graph.Arguments[a1].Weight, concl, label(gs, concl))
	}
	before := gs.Adapter.StatementLabels()
	scores := []float64{gs.Players[0].Score, gs.Players[1].Score} // Con's with the refused move's penalty
	r = act(t, gs, revealIn(a1, "night_crews_are_available"))     // Con: a condition that holds
	if len(r.ScoreDeltas) != 0 || r.ScoreDelta != 0 || gs.Players[0].Score != scores[0] || gs.Players[1].Score != scores[1] {
		t.Fatalf("a reveal scored: %+v; scores %v %v, were %v", r, gs.Players[0].Score, gs.Players[1].Score, scores)
	}
	after := gs.Adapter.StatementLabels()
	for id, l := range before {
		if after[id] != l {
			t.Errorf("the reveal changed %s: %v, was %v", id, after[id], l)
		}
	}
	if !inForce(gs, a1) || after["night_crews_are_available"] != caes.In {
		t.Fatalf("after the reveal: %s weight %v, the revealed premise %v", a1, gs.Adapter.Graph.Arguments[a1].Weight, after["night_crews_are_available"])
	}
}

// Probe P4: a critic revealed an arbitrary premise in the owner's argument
// and asked why of it: the owner owed the answer, and lost with
// AnswerWithin. The revealer presumes what it reveals and carries its burden
// (the coordinator's decision for D164): revealed by a critic, it holds on
// the critic's own presumption, which the critic does not question (W1, and
// H3 for the premise's challenge): the critic attacks it by an argument, as
// for an exception (Gordon, Prakken and Walton 2007, p. 19); the owner is
// never obliged to defend a statement it did not make (Walton and Krabbe
// 1995, pp. 182 and 186). Questioned by another player, it is owed by its
// revealer. Revealed by the owner, it is an assumption the owner must prove
// once questioned (Gordon, Prakken and Walton 2007, p. 19; Walton and Gordon
// 2015, p. 522).
func TestTheRevealerPresumesWhatItReveals(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns, gs.Config.AnswerWithin, gs.Config.AnyPremise = 0, 1, true
	gs.NASCQ.EnablePremiseQuestion()
	a1 := play(t, gs, ferries()) // Pro
	const hidden = "the_moon_is_made_of_cheese"
	r := act(t, gs, revealIn(a1, hidden)) // Con
	if len(r.Presumptions) != 1 || gs.Adapter.ArgumentOwner(r.Presumptions[0]) != "Con" {
		t.Fatalf("the revealed premise is presumed by %v, want Con", r.Presumptions)
	}
	if rec := gs.Assertions[len(gs.Assertions)-1]; rec.By != "Con" || rec.RevealedBy != "Con" || rec.TargetArg != a1 {
		t.Fatalf("the reveal's record: %+v", rec)
	}
	pass(t, gs) // Pro
	refusedAct(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: hidden}, "W1")
	refusedAct(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: a1, AnswersCQID: nascq.CQPremiseAcceptable,
		TargetPremiseID: hidden}, "H3")
	pass(t, gs) // Con
	if gs.Terminated || !inForce(gs, a1) || len(gs.Questions) != 0 {
		t.Fatalf("nobody owes anything: terminated %v (%s), %s weight %v, questions %+v", gs.Terminated, gs.TerminationReason,
			a1, gs.Adapter.Graph.Arguments[a1].Weight, gs.Questions)
	}
	// Nor does the argument's owner question it (W4, H3): the owner did not
	// make it, and does not make the revealer defend a statement the revealer
	// presumes only so that the owner's argument stays in force (the
	// coordinator's decision of 11 December 2026). Before, the owner could ask
	// why of it, and the revealer, owing an answer it would not give, lost.
	refusedAct(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: hidden}, "W4") // Pro
	refusedAct(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: a1, AnswersCQID: nascq.CQPremiseAcceptable,
		TargetPremiseID: hidden}, "H3") // Pro
	pass(t, gs) // Pro
	if gs.Terminated || !inForce(gs, a1) || len(gs.Questions) != 0 {
		t.Fatalf("the owner questioned the critic's revealed premise: terminated %v (%s), %s weight %v, questions %+v",
			gs.Terminated, gs.TerminationReason, a1, gs.Adapter.Graph.Arguments[a1].Weight, gs.Questions)
	}
	// The revealer undoes it by an argument against it, bearing the burden of
	// production, as a critic argues for an exception.
	gs.Config.AllowOther = true
	gs.NASCQ.EnableOther()
	act(t, gs, nascq.ProposedAction{Type: "attack", TargetStmtID: hidden, SchemeID: nascq.OtherSchemeID,
		VariableBindings: map[string]string{"P1": "the moon is rock"}}) // Con
	if label(gs, hidden) != caes.Out || inForce(gs, a1) {
		t.Fatalf("the revealer argued against its revealed premise: %s %v, %s weight %v", hidden, label(gs, hidden), a1,
			gs.Adapter.Graph.Arguments[a1].Weight)
	}

	// With three players, a third player may question it, and its revealer
	// owes the answer.
	gs = newDataGame(t, "A", "B", "C")
	gs.Config.MaxTurns, gs.Config.AnswerWithin = 0, 1
	c1 := play(t, gs, ferries())     // A
	act(t, gs, revealIn(c1, hidden)) // B
	refusedActAs(t, gs, "C", nascq.ProposedAction{Type: ActWhy, TargetStmtID: hidden}, "")
	if q := gs.Questions[0]; q.Owner != "B" || q.Asker != "C" || label(gs, hidden) != caes.Out {
		t.Fatalf("a third player's why of a revealed premise: %+v, %s %v", q, hidden, label(gs, hidden))
	}
	pass(t, gs) // A
	pass(t, gs) // B leaves it unanswered
	if !gs.Terminated || gs.Loser != "B" {
		t.Fatalf("the revealer left a third player's why unanswered: terminated %v, loser %q (%s)", gs.Terminated, gs.Loser,
			gs.TerminationReason)
	}

	// Revealed by its owner: an assumption the owner proves once questioned,
	// by the premise's challenge as by why.
	gs = newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns, gs.Config.AnyPremise = 0, true
	gs.NASCQ.EnablePremiseQuestion()
	b1 := play(t, gs, ferries())                              // Pro
	pass(t, gs)                                               // Con
	r = act(t, gs, revealIn(b1, "night_crews_are_available")) // Pro
	if gs.Adapter.ArgumentOwner(r.Presumptions[0]) != "Pro" {
		t.Fatalf("the owner's revealed premise is presumed by %s", gs.Adapter.ArgumentOwner(r.Presumptions[0]))
	}
	play(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: b1, AnswersCQID: nascq.CQPremiseAcceptable,
		TargetPremiseID: "night_crews_are_available"}) // Con
	if q := gs.Questions[0]; q.Owner != "Pro" || label(gs, "night_crews_are_available") != caes.Out || inForce(gs, b1) {
		t.Fatalf("the owner's revealed premise challenged: %+v", q)
	}
}

// refusedActAs makes the move as the active player, who must be the one named;
// with rule "" it must be accepted.
func refusedActAs(t *testing.T, gs *GameState, who string, a nascq.ProposedAction, rule string) {
	t.Helper()
	if p := gs.ActivePlayer(); p == nil || p.ID != who {
		t.Fatalf("the active player is %v, want %s", p, who)
	}
	if rule == "" {
		act(t, gs, a)
		return
	}
	refusedAct(t, gs, a, rule)
}
