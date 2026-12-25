package game

import (
	"testing"

	caes "github.com/carneades/carneades-4/src/engine/caes"

	"github.com/yourorg/wag/internal/nascq"
)

// An assertion answers no question, and for an inference it weighs nothing
// (docs/game-rules.md §10), however the move names the inference: for the
// argument (target_arg_id), against the argument's undercutter undercut(aN) as
// a statement on the board, or for that undercutter's opposite. Each concludes
// the undercutter's opposing position. Until the review of 24 December 2026
// (its E2) only the first weighed nothing: the other two weighed as a
// presumption, tied the question at the inference and put the argument back in
// force with the question still open, so that in a debate the side whose claim
// was out at the round limit won instead (TestAnAssertionForAnInferenceAnswersNoQuestion
// played the first route only). The same held for a why: an assertion against
// the undercutter its question argues tied it, and the statement asked why of
// was in again with the why open.

// signQuestionedDebate is a debate, rounds long, whose claim is stormClaim:
// Pro has argued it by sign (a1), and Con has asked CQ:other_event at its
// inference, so a1 is out of force and the claim out. It is played on the
// data before step C5.2 (prevdata_test.go), whose sign asks that question at
// the inference, as the shipped data does until change 6 (a) asks it at sign's
// exception (D002).
func signQuestionedDebate(t *testing.T, rounds int) (*GameState, string, string) {
	t.Helper()
	d := newShippedGame(t, prevEdges, "Pro", "Con")
	cfg, err := ModeConfig("debate")
	if err != nil {
		t.Fatal(err)
	}
	cfg.MaxTurns, cfg.Claim = rounds, stormClaim
	gs := NewGame(cfg, d.Adapter, d.NASCQ, []string{"Pro", "Con"})
	a1 := play(t, gs, stormSign())                                                                      // Pro
	play(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: a1, AnswersCQID: "CQ:other_event"}) // Con
	u := gs.Adapter.Graph.Arguments[a1].Undercutter
	if u == nil || inForce(gs, a1) || label(gs, stormClaim) != caes.Out || len(gs.Questions) != 1 || !gs.Questions[0].Open() {
		t.Fatalf("the question at a1's inference: undercutter %v, a1 in force %v, claim %v, questions %+v",
			u, inForce(gs, a1), label(gs, stormClaim), gs.Questions)
	}
	return gs, a1, u.Id
}

func TestAnAssertionForAnInferenceWeighsNothingByEveryRoute(t *testing.T) {
	for _, route := range []string{"for the argument", "against its undercutter", "for the undercutter's opposite"} {
		t.Run(route, func(t *testing.T) {
			rounds := 2
			if route == "for the undercutter's opposite" {
				rounds = 3 // the opposite is put on the board first
			}
			gs, a1, u := signQuestionedDebate(t, rounds)
			forArg := nascq.ProposedAction{Type: ActAssert, Statement: "no_machinery_nearby", TargetArgID: a1, Polarity: "for"}
			move := forArg
			switch route {
			case "against its undercutter":
				move = assertion("no_machinery_nearby", u, "against")
			case "for the undercutter's opposite":
				act(t, gs, forArg) // Pro: ¬u on the board
				pass(t, gs)        // Con
				move = assertion("a_second_observer_heard_it", "¬"+u, "for")
			}
			r := act(t, gs, move) // Pro
			w := gs.Adapter.Graph.Arguments[r.ArgIDs[0]].Weight
			if w != 0 || inForce(gs, a1) || label(gs, stormClaim) != caes.Out || !gs.Questions[0].Open() {
				t.Errorf("after the assertion: its argument weighs %v, a1 in force %v, the claim %v, the question open %v; "+
					"want 0, out of force, out, open", w, inForce(gs, a1), label(gs, stormClaim), gs.Questions[0].Open())
			}
			pass(t, gs) // Con, at the round limit
			o := gs.Outcome()
			if !o.Over || o.Verdict != "Out" || o.Winner != "Con" || o.Scores["Pro"] != 0 {
				t.Errorf("the debate: over %v, verdict %s, winner %s, Pro %v (%s); want Con to win, the claim out",
					o.Over, o.Verdict, o.Winner, o.Scores["Pro"], gs.TerminationReason)
			}
		})
	}
}

// A why's question is not undone by an assertion against the undercutter it
// argues, which the statement's bare reasons share: the statement stays out,
// and the why open, until an argument for it answers it.
func TestAnAssertionAgainstAWhysUndercutterAnswersNothing(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns = 0
	const s = "the_storm_is_near"
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: s})               // Pro
	why := act(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: s}).ArgIDs // Con
	u := gs.Adapter.Graph.Arguments[why[0]].Conclusion.Id
	if label(gs, s) != caes.Out || !gs.Adapter.Graph.Statements[u].IsUndercutter {
		t.Fatalf("after why: %s %v, the why argues %s", s, label(gs, s), u)
	}
	r := act(t, gs, assertion("barometers_are_falling", u, "against")) // Pro
	if w := gs.Adapter.Graph.Arguments[r.ArgIDs[0]].Weight; w != 0 || label(gs, s) != caes.Out || !gs.Questions[0].Open() {
		t.Errorf("after the assertion against %s: its argument weighs %v, %s %v, the why open %v; want 0, out, open",
			u, w, s, label(gs, s), gs.Questions[0].Open())
	}
}

// An assertion against an argument's inference keeps it out of force until it
// is answered or the assertion is questioned (§10): an assertion against the
// undercutter it concludes answers nothing either. A counter-assertion against
// the asserted statement itself still ties it (TestAnAssertionBearsOnItsTarget).
func TestAnAssertionAgainstAnAssertedUndercutterAnswersNothing(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns = 0
	a1 := play(t, gs, stormSign())                                                                                                       // Pro
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "the_thunder_was_a_quarry_blast", TargetArgID: a1, Polarity: "against"}) // Con
	u := gs.Adapter.Graph.Arguments[a1].Undercutter.Id
	if inForce(gs, a1) {
		t.Fatalf("a1 is in force after the assertion against its inference")
	}
	r := act(t, gs, assertion("no_quarry_works_nearby", u, "against")) // Pro
	if w := gs.Adapter.Graph.Arguments[r.ArgIDs[0]].Weight; w != 0 || inForce(gs, a1) || label(gs, stormClaim) != caes.Out {
		t.Errorf("after the assertion against %s: its argument weighs %v, a1 in force %v, %s %v; want 0, out of force, out",
			u, w, inForce(gs, a1), stormClaim, label(gs, stormClaim))
	}
}
