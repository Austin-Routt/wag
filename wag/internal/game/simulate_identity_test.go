package game

import (
	"fmt"
	"testing"

	"github.com/yourorg/wag/internal/nascq"
)

// sliceIdentity is the history's audit digest, which hashes the history as JSON (nil is null, an empty slice []),
// and whether each slice Simulate restores is nil, with its length.
func sliceIdentity(t *testing.T, gs *GameState) string {
	t.Helper()
	d, err := gs.AuditDigest()
	if err != nil {
		t.Fatal(err)
	}
	return fmt.Sprintf("digest %s | history nil=%v len=%d | questions nil=%v len=%d | assertions nil=%v len=%d", d,
		gs.MoveHistory == nil, len(gs.MoveHistory), gs.Questions == nil, len(gs.Questions),
		gs.Assertions == nil, len(gs.Assertions))
}

// Simulating a move restores the history, the open questions and the assertions exactly: a nil slice stays nil and
// an empty one stays empty, so the history's audit digest does not change (the third-party review of 21 December
// 2026 found a nil history coming back as an empty one).
func TestSimulateKeepsNilSlicesNil(t *testing.T) {
	for _, start := range []string{"nil", "empty", "played"} {
		t.Run(start, func(t *testing.T) {
			gs := newDataGame(t, "Pro", "Con")
			gs.Config.MaxTurns = 0
			switch start {
			case "nil":
				gs.MoveHistory, gs.Questions, gs.Assertions = nil, nil, nil
			case "empty":
				gs.MoveHistory, gs.Questions, gs.Assertions = []Move{}, []OpenQuestion{}, []Assertion{}
			case "played":
				act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: "night_ferries_are_safe"})
				act(t, gs, nascq.ProposedAction{Type: ActWhy, TargetStmtID: "night_ferries_are_safe"})
			}
			before := sliceIdentity(t, gs)
			for _, a := range []nascq.ProposedAction{
				{Type: ActAssert, Statement: "the_harbour_is_lit"}, // accepted, then undone
				{Type: ActAssert}, // refused (A1), and undone too
			} {
				if _, err := gs.Simulate(a); err != nil {
					t.Fatal(err)
				}
				if after := sliceIdentity(t, gs); after != before {
					t.Fatalf("simulating %+v changed the game:\n  before %s\n  after  %s", a, before, after)
				}
			}
		})
	}
}
