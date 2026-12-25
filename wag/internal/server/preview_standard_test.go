package server

import (
	"testing"

	"github.com/yourorg/wag/internal/nascq"
)

// The board's preview (POST /api/games/{id}/preview) of a debate's opening
// argument whose conclusion is already at issue changes nothing on the board:
// until the review of 24 December 2026 (its E1) it left the issue at the
// claim's standard (here CCE), so the statement Con argued for went from in
// to out and Con kept its points with nothing in force to earn them
// (game.SimulateThen, carneades.Checkpoint).
func TestAPreviewOfTheOpeningArgumentLeavesTheBoard(t *testing.T) {
	ts := newTestServer(t)
	var st State
	if code := call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "debate", Standard: "CCE", AllowOther: true,
		Seats: []Seat{{Name: "Pro", Kind: "human"}, {Name: "Con", Kind: "human"}}}, &st); code != 200 || st.ID == "" || st.Claim != "" {
		t.Fatalf("new game: %d %+v", code, st)
	}
	const denied = "¬true_in_situation(storm)"
	moves := []nascq.ProposedAction{
		{Type: "assert", Statement: denied}, // Pro
		{Type: "support", SchemeID: nascq.OtherSchemeID, TargetStmtID: denied, VariableBindings: map[string]string{"P1": "the sky is clear"}}, // Con
	}
	var mr moveReply
	for _, m := range moves {
		if mr = post(t, ts, "/api/games/"+st.ID+"/move", map[string]any{"action": m}); mr.Result["accepted"] != true {
			t.Fatalf("%+v: %v", m, mr.Result["error"])
		}
	}
	before := mr.State
	if s := before.Statements[denied]; s == nil || s.Label != "in" || s.Standard != "PE" || before.Players[1].Score <= 0 {
		t.Fatalf("before the preview: %+v, Con %v", s, before.Players[1].Score)
	}
	sign := nascq.ProposedAction{Type: "support", SchemeID: "AS:sign", VariableBindings: map[string]string{"A": "distant thunder", "B": "storm"}}
	var p Preview
	if code := call(t, ts, "POST", "/api/games/"+st.ID+"/preview", map[string]any{"action": sign}, &p); code != 200 || !p.OK {
		t.Fatalf("the preview: %d %+v", code, p)
	}
	var after State
	call(t, ts, "GET", "/api/games/"+st.ID, nil, &after)
	s := after.Statements[denied]
	if s == nil || s.Label != "in" || s.Standard != "PE" || after.Claim != "" || after.Players[1].Score != before.Players[1].Score {
		t.Errorf("after the preview: %+v, claim %q, Con %v (was %v)", s, after.Claim, after.Players[1].Score, before.Players[1].Score)
	}
}
