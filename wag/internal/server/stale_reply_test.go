package server

import (
	"strconv"
	"testing"
)

// The adversarial QA of 2026-12-13 (finding F03): POST /api/games/{id}/reply played whatever came, for whoever's turn
// it was, so a retried reply was played as the next seat's move and refused (the opponent paid 5 points), and a
// duplicated pass made the other side concede. A reply may now carry "moves", the X-WAG-Moves header of the prompt it
// answers, and is played only if the game has not moved since. Without it nothing changes.
func TestAReplyWrittenForAnEarlierPositionIsNotPlayed(t *testing.T) {
	ts := newTestServer(t)
	var st State
	call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "debate", Claim: "the sky is blue", AllowOther: true,
		Seats: []Seat{{Name: "Ana", Kind: "llm"}, {Name: "Ben", Kind: "llm"}}}, &st)
	moves := func() int {
		t.Helper()
		resp, err := direct.Get(ts.URL + "/api/games/" + st.ID + "/prompt")
		if err != nil {
			t.Fatal(err)
		}
		defer resp.Body.Close()
		n, err := strconv.Atoi(resp.Header.Get(MovesHeader))
		if err != nil {
			t.Fatalf("the prompt has no %s header: %v", MovesHeader, err)
		}
		return n
	}
	state := func() State {
		var s State
		call(t, ts, "GET", "/api/games/"+st.ID, nil, &s)
		return s
	}
	path := "/api/games/" + st.ID + "/reply"
	support := `{"action":{"type":"support","target_stmt_id":"s1","scheme_id":"AS:expert_opinion","variable_bindings":{"W":"NASA","D":"optics"}}}`

	n := moves()
	if n != 0 {
		t.Fatalf("a new game has %d moves", n)
	}
	var out map[string]any
	if code := call(t, ts, "POST", path, map[string]any{"reply": support, "moves": n}, &out); code != 200 {
		t.Fatalf("the first reply: %d %v", code, out)
	}
	before := state()
	// The same reply again, as a retry would send it: not played, nobody pays.
	if code := call(t, ts, "POST", path, map[string]any{"reply": support, "moves": n}, &out); code != 409 {
		t.Fatalf("the retried reply: %d %v", code, out)
	}
	if after := state(); len(after.Log) != len(before.Log) || after.Active != before.Active || after.Players[0].Score != before.Players[0].Score ||
		after.Players[1].Score != before.Players[1].Score {
		t.Fatalf("the refused reply changed the game: %+v -> %+v", before, after)
	}
	// A duplicated pass does not make the other side concede.
	pass := `{"action":{"type":"pass"}}`
	attack := `{"action":{"type":"attack","target_stmt_id":"s1","scheme_id":"AS:position_to_know","variable_bindings":{"W":"a pilot","D":"clouds"}}}`
	n = moves()
	if code := call(t, ts, "POST", path, map[string]any{"reply": attack, "moves": n}, &out); code != 200 {
		t.Fatalf("Ben's attack: %d %v", code, out)
	}
	n = moves()
	if code := call(t, ts, "POST", path, map[string]any{"reply": pass, "moves": n}, &out); code != 200 {
		t.Fatalf("Ana's pass: %d %v", code, out)
	}
	if code := call(t, ts, "POST", path, map[string]any{"reply": pass, "moves": n}, &out); code != 409 {
		t.Fatalf("the duplicated pass: %d %v", code, out)
	}
	if s := state(); s.Over && s.Outcome != nil && s.Outcome.Reason == "" {
		t.Fatalf("the game ended: %+v", s.Outcome)
	}
	// The same through /move, and a reply with no count is played as before.
	if code := call(t, ts, "POST", "/api/games/"+st.ID+"/move", map[string]any{"action": map[string]any{"type": "pass"}, "moves": 0}, &out); code != 409 {
		t.Fatalf("a move written after 0 moves: %d %v", code, out)
	}
	if code := call(t, ts, "POST", path, map[string]any{"reply": `{"action":{"type":"pass"}}`}, &out); code != 200 {
		t.Fatalf("a reply with no count: %d %v", code, out)
	}
}
