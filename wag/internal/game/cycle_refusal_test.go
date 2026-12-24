package game

import (
	"strings"
	"testing"

	"github.com/yourorg/wag/internal/nascq"
)

// The refusal of a move that would close a cycle names the statements that
// close it, each depending on the next, from the move's own conclusion
// (PLAY-7 of the review of 24 December 2026: "move creates a cycle in the
// argument graph" named none, and a person could not see which link closes
// the loop). The same game names the same cycle every time.
func TestACycleRefusalNamesTheStatementsThatCloseIt(t *testing.T) {
	const want = "move creates a cycle in the argument graph: side_effects(carbon_tax,current_state) → " +
		"finding_true(rising_unemployment) → should_be_performed(carbon_tax) → undercut(a1) → " +
		"side_effects(carbon_tax,current_state) (each would depend on the next)"
	for run := 0; run < 20; run++ { // the graph's maps in another order each time
		gs, move := cyclicSetup(t, false, DefaultGameConfig().Scoring.InvalidActionPenalty)
		r, err := gs.ExecuteTurn(move)
		if err != nil {
			t.Fatal(err)
		}
		if r.Accepted || r.Error != want {
			t.Fatalf("run %d: %+v\nwant the refusal %q", run, r, want)
		}
		if m := gs.MoveHistory[len(gs.MoveHistory)-1]; m.Rejection != want || !m.AuditOnly {
			t.Fatalf("run %d: recorded as %+v", run, m)
		}
	}
}

// A statement of text is named by its words, as the board shows it, in an
// argument's refusal and in an assertion's.
func TestACycleRefusalNamesAStatementOfTextByItsWords(t *testing.T) {
	const conclusion, premise = "The archive should extend its hours.", "Researchers need evening access."
	want := "move creates a cycle in the argument graph: “" + premise + "” → “" + conclusion + "” → “" + premise +
		"” (each would depend on the next)"
	gs := otherGame(t, nil)
	r := act(t, gs, free(conclusion, premise))
	p := gs.Adapter.Graph.Arguments[r.ArgIDs[0]].Premises[0].Stmt.Id
	// An argument for the premise from the conclusion.
	back := nascq.ProposedAction{Type: "support", TargetStmtID: p, SchemeID: nascq.OtherSchemeID,
		VariableBindings: map[string]string{"P1": conclusion}}
	if r, err := gs.ExecuteTurn(back); err != nil || r.Accepted || r.Error != want {
		t.Errorf("an argument: %+v %v\nwant the refusal %q", r, err, want)
	}
	// An assertion of the conclusion for the premise.
	assert := nascq.ProposedAction{Type: ActAssert, Statement: conclusion, TargetStmtID: p, Polarity: "for"}
	if r, err := gs.ExecuteTurn(assert); err != nil || r.Accepted || !strings.HasPrefix(r.Error, "move creates a cycle in the argument graph: “") ||
		!strings.Contains(r.Error, "“"+premise+"”") || !strings.Contains(r.Error, "“"+conclusion+"”") {
		t.Errorf("an assertion: %+v %v", r, err)
	}
}
