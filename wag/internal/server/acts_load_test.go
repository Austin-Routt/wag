package server

import (
	"encoding/json"
	"testing"
)

// A saved game whose moves about statements made no argument (an assertion
// with no target, a concession; docs/game-rules.md §10) loads again: the
// loader took a recorded move with no argument for a refused one.
func TestMovesWithNoArgumentLoadAgain(t *testing.T) {
	ts := newTestServer(t)
	no, zero := false, 0
	var st State
	call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "debate", Seats: []Seat{{Name: "Pro", Kind: "human"}, {Name: "Con", Kind: "human"}},
		AllowOther: true, Claim: "should_be_performed(run_ferries_at_night)", ConcedeOnPass: &no, MaxRounds: &zero}, &st)
	for _, a := range []map[string]interface{}{
		{"type": "assert", "statement": "night_ferries_are_safe"},                                                                // Pro: no target, no argument
		{"type": "concede", "target_stmt_id": "night_ferries_are_safe"},                                                          // Con: no argument
		{"type": "assert", "statement": "night_ferries_are_safe", "target_stmt_id": "night_ferries_are_safe", "polarity": "for"}, // Pro: the target itself
	} {
		if r := post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": a}); r.Result["accepted"] != true {
			t.Fatalf("%v: %v", a, r.Result)
		}
	}
	var exp map[string]interface{}
	call(t, ts, "GET", "/api/games/"+st.ID+"/export", nil, &exp)
	b, _ := json.Marshal(exp)
	var again State
	if code := call(t, ts, "POST", "/api/load", string(b), &again); code != 200 || len(again.Log) != 3 ||
		again.Statements["night_ferries_are_safe"].Label != "in" {
		t.Fatalf("loaded again: %d, %d moves", code, len(again.Log))
	}
}
