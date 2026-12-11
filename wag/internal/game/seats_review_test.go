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
