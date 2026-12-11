package server

import (
	"encoding/json"
	"testing"
)

// The moves about statements (docs/game-rules.md §10) through the API: an
// assertion against the claim, a why of it, an argument for it; the board
// shows the assertion's argument and the question, the log describes the
// moves, and the export loads again, every label as it was.
func TestStatementMovesThroughTheAPI(t *testing.T) {
	ts := newTestServer(t)
	no, zero := false, 0
	var st State
	call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "debate", Seats: []Seat{{Name: "Pro", Kind: "human"}, {Name: "Con", Kind: "human"}},
		AllowOther: true, Claim: "should_be_performed(run_ferries_at_night)", ConcedeOnPass: &no, MaxRounds: &zero}, &st)
	move := func(a map[string]interface{}) moveReply {
		r := post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": a})
		if r.Result["accepted"] != true {
			t.Fatalf("%v: %v", a, r.Result)
		}
		return r
	}
	claim := "should_be_performed(run_ferries_at_night)"
	move(map[string]interface{}{"type": "assert", "statement": "shift_workers_need_ferries", "target_stmt_id": claim, "polarity": "for"}) // Pro
	r := move(map[string]interface{}{"type": "why", "target_stmt_id": "shift_workers_need_ferries"})                                      // Con
	q := r.State.Statements["shift_workers_need_ferries"]
	if q == nil || q.Label != "out" || len(q.Questions) != 1 || len(r.State.Questions) != 1 || r.State.Questions[0].CQ != "why" {
		t.Fatalf("after why: %+v; open questions %+v", q, r.State.Questions)
	}
	if c := r.State.Statements[claim]; c.Label != "out" {
		t.Fatalf("the claim, its only reason questioned, is %s", c.Label)
	}
	r = move(map[string]interface{}{"type": "support", "target_stmt_id": "shift_workers_need_ferries", "scheme_id": "AS:other", // Pro
		"variable_bindings": map[string]string{"P1": "the night shift ends after the last bus"}})
	if r.State.Statements["shift_workers_need_ferries"].Label != "in" || r.State.Statements[claim].Label != "in" || len(r.State.Questions) != 0 {
		t.Fatalf("argued: %+v, claim %s, open questions %v", r.State.Statements["shift_workers_need_ferries"], r.State.Statements[claim].Label, r.State.Questions)
	}
	var found string
	for id, a := range r.State.Arguments {
		if a.SchemeName == "assertion" {
			found = id
		}
	}
	if found == "" || len(r.State.Log) != 3 {
		t.Fatalf("the assertion's argument on the board: %q; log %+v", found, r.State.Log)
	}
	// A premise revealed in the assertion's argument (docs/game-rules.md §11): on its card, presumed by its revealer.
	r = move(map[string]interface{}{"type": "reveal", "target_arg_id": found, "statement": "ferries_run_after_midnight"}) // Con
	if a := r.State.Arguments[found]; len(a.Premises) != 2 || a.Premises[1] != "ferries_run_after_midnight" ||
		r.State.Statements["ferries_run_after_midnight"].Label != "in" || len(r.State.Log) != 4 {
		t.Fatalf("revealed: %+v; log %d", a, len(r.State.Log))
	}
	var exp map[string]interface{}
	call(t, ts, "GET", "/api/games/"+st.ID+"/export", nil, &exp)
	b, _ := json.Marshal(exp)
	var again State
	if code := call(t, ts, "POST", "/api/load", string(b), &again); code != 200 || len(again.Log) != 4 {
		t.Fatalf("loaded again: %d, %d moves", code, len(again.Log))
	}
	for id, s := range r.State.Statements {
		if again.Statements[id] == nil || again.Statements[id].Label != s.Label {
			t.Errorf("%s: %s after the load, %s before", id, again.Statements[id].Label, s.Label)
		}
	}
}
