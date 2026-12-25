package game

import (
	"strings"
	"testing"

	"github.com/yourorg/wag/internal/nascq"
)

// The refusals of the outside review of 24 December 2026 (R5, its E4), reached
// by moves alone on the shipped data: a cycle (an argument for a premise from
// the conclusion it supports), an adapter error of the move itself (Other's
// premise its own conclusion), and G1 at no penalty, besides G1 at the default
// penalty, which was recorded already. A moderated game tries a move before it
// holds it, and records the trial's refusal as the move itself would
// (docs/game-rules.md §2: every refusal is recorded, a graph-stage one
// AuditOnly, at no cost); until CODE-5's fix only a refusal that cost the
// penalty was recorded. TestAModeratedGameRecordsARefusalAsTheMoveItselfWould
// has CODE-5's own cases.
func TestAModeratedGameRecordsEveryKindOfRefusal(t *testing.T) {
	for _, c := range []struct {
		name    string
		penalty float64
		code    string
		audit   bool // a graph-stage refusal
	}{
		{"a cycle", -5, "move creates a cycle", true},
		{"an adapter error", -5, "adapter error", true},
		{"G1 at no penalty", 0, "G1:", false},
		{"G1 at the default penalty", -5, "G1:", false},
	} {
		t.Run(c.name, func(t *testing.T) {
			for _, moderated := range []bool{false, true} {
				gs := newDataGame(t, "Pro", "Con")
				gs.NASCQ.EnableOther()
				gs.Config.MaxTurns, gs.Config.Scoring.InvalidActionPenalty = 0, c.penalty
				first := free("The library should open in the evening.", "Many residents work until six.")
				a1 := play(t, gs, first) // Pro
				pass(t, gs)              // Con
				main := gs.Adapter.Graph.Arguments[a1]
				move := first // G1: the same argument again
				switch c.name {
				case "a cycle":
					move = nascq.ProposedAction{Type: "support", SchemeID: nascq.OtherSchemeID, TargetStmtID: main.Premises[0].Stmt.Id,
						VariableBindings: map[string]string{"P1": main.Conclusion.Id}}
				case "an adapter error":
					move = free("Open late because open late.", "Open late because open late.")
				}
				gs.Config.Moderated = moderated
				n, mover, graph := len(gs.MoveHistory), gs.ActivePlayer(), gs.Adapter.Fingerprint()
				score := mover.Score
				r, err := gs.ExecuteTurn(move)
				if err != nil || r.Accepted || r.Pending || !strings.Contains(r.Error, c.code) {
					t.Fatalf("moderated %v: the move is not refused with %q: %v %+v", moderated, c.code, err, r)
				}
				if added := len(gs.MoveHistory) - n; added != 1 {
					t.Errorf("moderated %v: the refusal added %d entries to the history, not 1", moderated, added)
					continue
				}
				want := c.penalty
				if c.audit {
					want = 0
				}
				m := gs.MoveHistory[n]
				if m.Rejection != r.Error || m.AuditOnly != c.audit || m.ScoreDelta != want || m.PlayerID != mover.ID {
					t.Errorf("moderated %v: recorded %+v; want the refusal by %s, AuditOnly %v, score delta %v", moderated, m, mover.ID, c.audit, want)
				}
				if mover.Score != score+want || gs.ActivePlayer() != mover || gs.Pending != nil || gs.Adapter.Fingerprint() != graph {
					t.Errorf("moderated %v: score %v → %v, active %s, pending %v: a refusal costs its penalty, leaves the turn and the graph",
						moderated, score, mover.Score, gs.ActivePlayer().ID, gs.Pending)
				}
			}
		})
	}
}
