package game

import (
	"strings"
	"testing"

	"github.com/yourorg/wag/internal/nascq"
)

// A refusal at the final graph check is still an attempted move. It must
// be recorded without changing its established zero-point cost or keeping any
// of the rejected graph mutation or consuming the player's turn.
func TestReviewCyclicRejectionsAreRecorded(t *testing.T) {
	for _, kind := range []string{"argument", "assertion", "reveal"} {
		t.Run(kind, func(t *testing.T) {
			gs := newDataGame(t, "Pro", "Con")
			gs.Config.MaxTurns = 0
			gs.NASCQ.EnableOther()
			first := act(t, gs, free("The museum should extend its hours.", "Visitors need evening access."))
			a := gs.Adapter.Graph.Arguments[first.ArgIDs[0]]
			conclusion, premise := a.Conclusion.Id, a.Premises[0].Stmt.Id
			var attempt nascq.ProposedAction
			switch kind {
			case "argument":
				attempt = nascq.ProposedAction{Type: "support", SchemeID: nascq.OtherSchemeID,
					TargetStmtID: premise, VariableBindings: map[string]string{"P1": conclusion},
					Text: "Visitors need evening access because the museum should extend its hours."}
			case "assertion":
				attempt = nascq.ProposedAction{Type: ActAssert, Statement: conclusion,
					TargetStmtID: premise, Polarity: "for"}
			case "reveal":
				second := act(t, gs, free("The board should fund an evening pilot.", conclusion))
				attempt = nascq.ProposedAction{Type: ActReveal, TargetArgID: first.ArgIDs[0],
					Statement: gs.Adapter.Graph.Arguments[second.ArgIDs[0]].Conclusion.Id}
			}
			before, n, player := gs.Adapter.Fingerprint(), len(gs.MoveHistory), gs.ActivePlayer()
			score, turn := player.Score, gs.CurrentTurn
			r, err := gs.ExecuteTurn(attempt)
			if err != nil || r.Accepted || !strings.Contains(r.Error, "cycle") {
				t.Fatalf("expected cyclic refusal, got %+v, %v", r, err)
			}
			if gs.Adapter.Fingerprint() != before {
				t.Fatal("rejected move changed the graph")
			}
			if len(gs.MoveHistory) != n+1 {
				t.Fatalf("refusal missing from history: got %d records, want %d", len(gs.MoveHistory), n+1)
			}
			m := gs.MoveHistory[n]
			if m.Rejection != r.Error || m.Action.Type != attempt.Type || len(m.ArgIDs) != 0 || !m.AuditOnly {
				t.Fatalf("incorrect refusal record: %+v", m)
			}
			if got := player.Score - score; got != 0 || r.ScoreDelta != got {
				t.Fatalf("graph refusal changed established zero cost: penalty=%v result=%v", got, r.ScoreDelta)
			}
			if gs.ActivePlayer() != player || gs.CurrentTurn != turn {
				t.Fatal("refused move consumed the turn")
			}
			if problems := gs.CheckInvariants(); len(problems) != 0 {
				t.Fatal(problems)
			}
		})
	}
}

// The adapter also refuses self-supporting Other arguments before the
// graph-cycle check. This must retain the attempted action for an audit.
func TestReviewAdapterRefusalIsRecorded(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.NASCQ.EnableOther()
	a := free("The archive's catalogue is complete.", "The archive's catalogue is complete.")
	before := gs.Adapter.Fingerprint()
	r, err := gs.ExecuteTurn(a)
	if err != nil || r.Accepted || !strings.Contains(r.Error, "conclusion itself") {
		t.Fatalf("expected self-support refusal, got %+v, %v", r, err)
	}
	if gs.Adapter.Fingerprint() != before {
		t.Fatal("refusal left graph residue")
	}
	if len(gs.MoveHistory) != 1 || gs.MoveHistory[0].Rejection != r.Error {
		t.Fatalf("adapter refusal missing from audit history: %+v", gs.MoveHistory)
	}
	if r.ScoreDelta != 0 || !gs.MoveHistory[0].AuditOnly {
		t.Fatalf("graph refusal must retain zero cost and be marked audit-only: %+v", r)
	}
}
