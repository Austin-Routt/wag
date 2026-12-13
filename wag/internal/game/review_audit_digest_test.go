package game

import (
	"math"
	"testing"

	"github.com/yourorg/wag/internal/nascq"
)

func TestReviewAuditDigestIncludesNewlyRecordedRefusalsAndRawFields(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.NASCQ.EnableOther()
	r := act(t, gs, free("The archive should extend its hours.", "Researchers need evening access."))
	a := gs.Adapter.Graph.Arguments[r.ArgIDs[0]]
	legacy := gs.MoveDigest()
	before, err := gs.AuditDigest()
	if err != nil {
		t.Fatal(err)
	}
	r, err = gs.ExecuteTurn(nascq.ProposedAction{Type: "support", TargetStmtID: a.Premises[0].Stmt.Id, SchemeID: nascq.OtherSchemeID,
		VariableBindings: map[string]string{"P1": a.Conclusion.Id}, Text: "The archive's conclusion is my only reason."})
	if err != nil || r.Accepted {
		t.Fatalf("expected cycle: %+v %v", r, err)
	}
	after, err := gs.AuditDigest()
	if err != nil {
		t.Fatal(err)
	}
	if gs.MoveDigest() != legacy {
		t.Fatal("newly captured zero-effect refusal changed legacy projection")
	}
	if after == before {
		t.Fatal("whole-history digest omitted new refusal")
	}
	index := len(gs.MoveHistory) - 1
	original := gs.MoveHistory[index].Action
	for _, field := range []string{"text", "statement", "polarity"} {
		action := original
		switch field {
		case "text":
			action.Text = "A different utterance was submitted."
		case "statement":
			action.Statement = "A different statement was submitted."
		case "polarity":
			action.Polarity = "against"
		}
		gs.MoveHistory[index].Action = action
		got, err := gs.AuditDigest()
		if err != nil {
			t.Fatal(err)
		}
		if got == after {
			t.Errorf("changed raw %s did not change audit digest", field)
		}
		if gs.MoveDigest() != legacy {
			t.Errorf("raw %s changed legacy projection", field)
		}
	}
	gs.MoveHistory[index].Action = original
	restored, err := gs.AuditDigest()
	if err != nil || restored != after {
		t.Fatalf("restored record digest differs: %s %v", restored, err)
	}
}

func TestReviewAuditDigestReportsUnencodableHistory(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	gs.MoveHistory = []Move{{ScoreDelta: math.NaN()}}
	if got, err := gs.AuditDigest(); err == nil || got != "" {
		t.Fatalf("non-finite history silently hashed: %q %v", got, err)
	}
}
