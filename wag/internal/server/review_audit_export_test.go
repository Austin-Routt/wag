package server

import (
	"math"
	"testing"

	"github.com/yourorg/wag/internal/game"
	"github.com/yourorg/wag/internal/nascq"
)

func TestReviewExportAuditHashesRetainedHistory(t *testing.T) {
	s, _ := newTestServerWith(t)
	req := inquiry(2, nil)
	cfg, err := req.config(s.contexts)
	if err != nil {
		t.Fatal(err)
	}
	gs, err := s.newState(cfg, []string{"Alice", "Bob"})
	if err != nil {
		t.Fatal(err)
	}
	ss := s.add(gs, twoHumans, "audit", "new", 42)
	gs.MoveHistory = []game.Move{{Action: nascq.ProposedAction{Type: "assert", Statement: "p(a)", Text: "current"}}}
	check := func(wantHistory []game.Move) {
		t.Helper()
		want, err := game.AuditHistoryDigest(wantHistory)
		if err != nil {
			t.Fatal(err)
		}
		out := ss.export(s.contexts)
		if out["audit_sha256"] != want || out["audit_format"] != "wag-move-history-json/1" || out["audit_error"] != nil {
			t.Fatalf("audit metadata: hash=%v format=%v error=%v", out["audit_sha256"], out["audit_format"], out["audit_error"])
		}
	}
	check(gs.MoveHistory)
	ss.inspectedWith = "recomputed-data"
	ss.playedHistory = []game.Move{{Action: nascq.ProposedAction{Type: "assert", Statement: "p(a)", Text: "original"}}}
	check(ss.playedHistory)
	ss.playedHistory[0].Weight = math.NaN()
	out := ss.export(s.contexts)
	if out["audit_error"] == nil || out["audit_sha256"] != nil {
		t.Fatal("unencodable retained history must expose an error, not a misleading hash")
	}
}
