package server

import (
	"strings"
	"testing"
)

// The review of game-moves (b6da10c), its probe of the browser's log
// (review-probes/server_probe_test.go.txt) and findings 7 and 9: a move about
// statements that makes no argument (a concession, a reveal, an assertion
// with no target or of its target itself) was logged as rejected; an
// assertion at a statement had no kind, and one for an inference read as an
// attack; a why's question was empty in the API and in the language model's
// prompt ("asks about : ").
func TestTheLogAndTheQuestionsOfMovesAboutStatements(t *testing.T) {
	s, ts := newTestServerWith(t)
	no, zero := false, 0
	var st State
	claim := "should_be_performed(run_ferries_at_night)"
	call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "debate", Seats: []Seat{{Name: "Pro", Kind: "human"}, {Name: "Con", Kind: "human"}},
		AllowOther: true, Claim: claim, ConcedeOnPass: &no, MaxRounds: &zero}, &st)
	var last moveReply
	for _, a := range []map[string]interface{}{
		{"type": "support", "target_stmt_id": claim, "scheme_id": "AS:other",
			"variable_bindings": map[string]string{"P1": "shift workers need them"}}, // Pro: a1
		{"type": "assert", "statement": "night_ferries_are_unsafe"},                                               // Con: no target
		{"type": "concede", "target_stmt_id": "night_ferries_are_unsafe"},                                         // Pro
		{"type": "reveal", "target_arg_id": "a1", "statement": "night_crews_are_available"},                       // Con
		{"type": "assert", "statement": "crews_ok", "target_arg_id": "a1", "polarity": "for"},                     // Pro: for a1's inference
		{"type": "assert", "statement": "the_fares_are_too_high", "target_stmt_id": claim, "polarity": "against"}, // Con
		{"type": "why", "target_stmt_id": "the_fares_are_too_high"},                                               // Pro
	} {
		last = post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": a})
		if last.Result["accepted"] != true {
			t.Fatalf("%v: %v", a, last.Result)
		}
	}
	kinds := []string{"for", "assert", "concede", "reveal", "defend", "against", "question"}
	if len(last.State.Log) != len(kinds) {
		t.Fatalf("%d log entries, want %d", len(last.State.Log), len(kinds))
	}
	for i, e := range last.State.Log {
		if !e.Accepted || e.Kind != kinds[i] {
			t.Errorf("log entry %d (%s): accepted %v, kind %q, want %q", i+1, e.Text, e.Accepted, e.Kind, kinds[i])
		}
	}
	if e := last.State.Log[5]; e.Stmt != claim {
		t.Errorf("the assertion against the claim is about %q", e.Stmt)
	}
	const question = "Why should we accept that “The fares are too high”?"
	if e := last.State.Log[6]; e.Question != question {
		t.Errorf("the why's log entry asks %q", e.Question)
	}
	for id, a := range last.State.Arguments {
		if a.SchemeName == "assertion" && a.Answers != nil && a.Answers.Target == "a1" && !a.Answers.Positive {
			t.Errorf("%s, an assertion for a1's inference, reads as an attack", id)
		}
	}
	if len(last.State.Questions) != 1 || last.State.Questions[0].Question != question || last.State.Questions[0].Owner != "Con" {
		t.Fatalf("the open questions: %+v", last.State.Questions)
	}
	p := s.sessions[st.ID].Prompt() // Con's, who owes the why
	if !strings.Contains(p, "You must answer: Pro asks: "+question) || strings.Contains(p, "asks about :") {
		t.Errorf("the prompt's question to answer:\n%s", p)
	}
}
