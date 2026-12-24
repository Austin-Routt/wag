package game

import (
	"strings"
	"testing"

	caes "github.com/carneades/carneades-4/src/engine/caes"

	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/nascq"
)

// A refusal is recorded in a moderated game as in any other (docs/game-rules.md
// §2: every refusal is recorded; graph-stage refusals carry AuditOnly). A
// moderated game tries a move before it holds it for the moderator, and until
// the review of 24 December 2026 (CODE-5) told the kind of a refusal the trial
// found by comparing its score with the invalid-move penalty: a graph-stage
// refusal (a cycle, an adapter error) went unrecorded, and so did every
// refusal of a game whose penalty is 0 (G1, S5, P6, a cited binding's). The
// opening argument of a debate whose conclusion cannot be made the claim's
// issue went unrecorded in any game.

// refusalCase is a game set up for a move that is refused, and that move.
type refusalCase struct {
	name  string
	setup func(t *testing.T, moderated bool, penalty float64) (*GameState, nascq.ProposedAction)
	audit bool // a graph-stage refusal, recorded AuditOnly
	code  string
}

// cyclicSetup is a game on the core test data in which an undercutter of the
// opening argument would close a cycle: the undercutter's premise rests, by
// an argument made directly, on the conclusion it undercuts the inference to.
func cyclicSetup(t *testing.T, moderated bool, penalty float64) (*GameState, nascq.ProposedAction) {
	t.Helper()
	gs := makeCoreGame(t)
	gs.Config.Scoring.InvalidActionPenalty = penalty
	r, err := gs.ExecuteTurn(prSupportAction())
	if err != nil || !r.Accepted {
		t.Fatalf("the opening argument: %+v %v", r, err)
	}
	main := r.ArgIDs[0]
	concl := gs.Adapter.Graph.Arguments[main].Conclusion.Id
	p0 := "finding_true(" + carneades.SanitizeBinding("rising_unemployment") + ")"
	gs.Adapter.AddStatement(p0, p0)
	if _, err := gs.Adapter.AddArgumentDirect("setup", "s", []string{concl}, p0, 0.5); err != nil {
		t.Fatal(err)
	}
	gs.Adapter.Evaluate()
	gs.Config.Moderated = moderated
	return gs, nascq.ProposedAction{Type: "attack", AttackType: "undercutter", SchemeID: "AS:sign",
		AnswersCQID: "CQ:side_effect", TargetArgID: main,
		VariableBindings: map[string]string{"A": "rising_unemployment", "B": "economic_harm"}}
}

// repeatSetup is a game whose next move restates the argument the first one
// made (G1), the first move approved by the moderator in a moderated game.
func repeatSetup(t *testing.T, moderated bool, penalty float64) (*GameState, nascq.ProposedAction) {
	t.Helper()
	gs := makeCoreGame(t)
	gs.Config.Scoring.InvalidActionPenalty = penalty
	gs.Config.Moderated = moderated
	r, err := gs.ExecuteTurn(prSupportAction())
	if err != nil {
		t.Fatal(err)
	}
	if moderated {
		if !r.Pending {
			t.Fatalf("a moderated game's move is held: %+v", r)
		}
		if r, err = gs.Moderate(true, 0, ""); err != nil {
			t.Fatal(err)
		}
	}
	if !r.Accepted {
		t.Fatalf("the first move: %+v", r)
	}
	return gs, prSupportAction()
}

// claimNotAtIssueSetup is a debate with no claim yet whose opening argument
// (Other's, whose conclusion the adapter does not join with its opposite)
// concludes a statement that cannot be made the claim's issue: its negation
// is already a position of another issue, as a graph brought in may have it
// (play pairs each statement with its own negation).
func claimNotAtIssueSetup(t *testing.T, moderated bool, penalty float64) (*GameState, nascq.ProposedAction) {
	t.Helper()
	gs := makeCoreGame(t)
	gs.NASCQ.EnableOther()
	gs.Config.Objective = ObjectiveClaim
	gs.Config.Scoring.InvalidActionPenalty = penalty
	gs.Config.Moderated = moderated
	move := free("The archive should extend its hours.", "Researchers need evening access.")
	concl := gs.Adapter.FreeStatementID(move.VariableBindings["C"])
	neg, q := gs.Adapter.AddStatement("¬"+concl, "not "+concl), gs.Adapter.AddStatement("zz_other_position", "another position")
	issue := &caes.Issue{Id: "issue:zz_other", Metadata: caes.NewMetadata(), Positions: []*caes.Statement{neg, q}, Standard: caes.PE}
	gs.Adapter.Graph.Issues[issue.Id] = issue
	neg.Issue, q.Issue = issue, issue
	gs.Adapter.Evaluate()
	return gs, move
}

func refusalCases() []refusalCase {
	return []refusalCase{
		{"a cycle", cyclicSetup, true, "move creates a cycle in the argument graph"},
		{"G1, a restated argument", repeatSetup, false, "G1: "},
		{"an opening claim that cannot be at issue", claimNotAtIssueSetup, true, "adapter error: the complement of "},
	}
}

func TestAModeratedGameRecordsARefusalAsTheMoveItselfWould(t *testing.T) {
	for _, c := range refusalCases() {
		for _, penalty := range []float64{DefaultGameConfig().Scoring.InvalidActionPenalty, 0} {
			name := c.name
			if penalty == 0 {
				name += ", with no penalty"
			}
			t.Run(name, func(t *testing.T) {
				testRefusalRecorded(t, c, penalty)
			})
		}
	}
}

// testRefusalRecorded plays the case's move unmoderated, then moderated, and
// requires one record of its refusal, the same in both: its penalty (none
// for a graph-stage refusal), the turn left with its player, the graph and
// the claim as they were.
func testRefusalRecorded(t *testing.T, c refusalCase, penalty float64) {
	var recorded [2]Move
	for i, moderated := range []bool{false, true} {
		gs, move := c.setup(t, moderated, penalty)
		n, mover := len(gs.MoveHistory), gs.ActivePlayer()
		score, graph, claim := mover.Score, gs.Adapter.Fingerprint(), gs.Claim
		r, err := gs.ExecuteTurn(move)
		if err != nil {
			t.Fatal(err)
		}
		where := "unmoderated"
		if moderated {
			where = "moderated"
		}
		if r.Accepted || r.Pending || !strings.HasPrefix(r.Error, c.code) {
			t.Fatalf("%s: the move is not refused with %q: %+v", where, c.code, r)
		}
		if len(gs.MoveHistory) != n+1 {
			t.Fatalf("%s: the refusal added %d entries to the history, not 1", where, len(gs.MoveHistory)-n)
		}
		m := gs.MoveHistory[n]
		recorded[i] = m
		want := penalty
		if c.audit {
			want = 0
		}
		if m.Rejection != r.Error || m.AuditOnly != c.audit || m.ScoreDelta != want || m.PlayerID != mover.ID {
			t.Errorf("%s: recorded as %+v; want the refusal by %s, AuditOnly %v, score delta %v", where, m, mover.ID, c.audit, want)
		}
		if mover.Score != score+want || gs.ActivePlayer() != mover || gs.Pending != nil {
			t.Errorf("%s: score %v → %v (want %+v), active %s, pending %v: a refusal costs its penalty and leaves the turn",
				where, score, mover.Score, want, gs.ActivePlayer().ID, gs.Pending)
		}
		if gs.Adapter.Fingerprint() != graph || gs.Claim != claim {
			t.Errorf("%s: the refused move changed the graph or the claim (%q → %q)", where, claim, gs.Claim)
		}
	}
	if a, b := recorded[0], recorded[1]; a.Rejection != b.Rejection || a.AuditOnly != b.AuditOnly || a.ScoreDelta != b.ScoreDelta {
		t.Errorf("unmoderated %+v, moderated %+v", a, b)
	}
}
