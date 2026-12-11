package game

import (
	"strings"
	"testing"

	"github.com/yourorg/wag/internal/nascq"
)

// The review of game-moves (b6da10c), finding 9: a why owed by a bot was not
// among the answers due (dueAnswers), the asserted statement it asks about
// was not on the board's list of statements (so no move for it was offered),
// and the game's end read "Pro left why about  unanswered".
func TestAWhyOwedByABotIsAnswered(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns, gs.Config.AnswerWithin = 0, 1
	const p = "night_ferries_are_safe"
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: p}) // Pro
	act(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: p}) // Con
	found := false
	for _, id := range gs.BoardStatements() {
		found = found || id == p
	}
	if !found {
		t.Fatalf("%s, asserted, is not among the board's statements: %v", p, gs.BoardStatements())
	}
	due := dueAnswers(gs.BuildObservation())
	if len(due) == 0 {
		t.Fatal("no answer due to the why Pro owes")
	}
	for _, d := range due {
		if d.Type != "support" || d.TargetStmtID != p {
			t.Errorf("an answer due that does not argue for %s: %+v", p, d)
		}
	}
	a := NewRandomAgent("Pro", 7, 0, 0.5).ChooseAction(gs.BuildObservation())
	r, err := gs.ExecuteTurn(a)
	if err != nil || !r.Accepted || gs.Questions[0].Open() || gs.Terminated {
		t.Fatalf("the bot's answer %+v: %v %+v; the why %+v", a, err, r, gs.Questions[0])
	}

	// Left unanswered, the why's statement is named.
	gs = newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns, gs.Config.AnswerWithin = 0, 1
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: p}) // Pro
	act(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: p}) // Con
	pass(t, gs)                                                     // Pro
	if !gs.Terminated || !strings.Contains(gs.TerminationReason, "left why about "+p+" unanswered") {
		t.Fatalf("terminated %v: %q", gs.Terminated, gs.TerminationReason)
	}
}

// The review of game-moves (b6da10c), its probe P10: in a moderated game,
// Simulate took a move about statements that the game refuses (A0: a
// moderated game takes none yet), because a simulated move is played as in
// a game with no moderator. Simulate refuses it as the move is refused.
func TestASimulatedMoveAboutStatementsIsRefusedInAModeratedGame(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.Moderated = true
	a := nascq.ProposedAction{Type: ActAssert, Statement: "p"}
	sim, err := gs.Simulate(a)
	if err != nil || sim.Accepted || !strings.HasPrefix(sim.Error, "A0") || !gs.Config.Moderated || len(gs.MoveHistory) != 0 {
		t.Fatalf("simulated in a moderated game: %v %+v; moderated %v, %d moves", err, sim, gs.Config.Moderated, len(gs.MoveHistory))
	}
	played, err := gs.ExecuteTurn(a)
	if err != nil || played.Accepted || played.Error != sim.Error {
		t.Fatalf("played: %v %+v; simulated: %+v", err, played, sim)
	}
}
