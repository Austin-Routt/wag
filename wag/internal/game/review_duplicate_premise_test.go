package game

import (
	"strings"
	"testing"

	"github.com/yourorg/wag/internal/nascq"
)

// Repeating a premise supplies no additional reason. G1 must treat the
// premises as a set, otherwise a player can collect a fresh classic-mode
// award for each repetition of the same Other argument.
func TestReviewRepeatedPremiseDoesNotEvadeG1(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.Config.MaxTurns = 0
	gs.NASCQ.EnableOther()
	c, p := "The museum should extend its hours.", "Evening access serves visitors who work during the day."
	act(t, gs, free(c, p))
	act(t, gs, nascq.ProposedAction{Type: "abstain"})
	before := gs.Adapter.Fingerprint()
	score := gs.ActivePlayer().Score
	r, err := gs.ExecuteTurn(free(c, p, p))
	if err != nil || r.Accepted || !strings.HasPrefix(r.Error, "G1:") {
		t.Fatalf("repeated premise evaded duplicate check: %+v %v", r, err)
	}
	if gs.Adapter.Fingerprint() != before {
		t.Fatal("duplicate argument changed the graph")
	}
	if gs.ActivePlayer().Score-score != gs.Config.Scoring.InvalidActionPenalty {
		t.Fatal("duplicate did not receive the normal refusal penalty")
	}
	// An additional distinct reason still makes a distinct argument.
	act(t, gs, free(c, p, "An evening pilot requires no additional rent."))
}
