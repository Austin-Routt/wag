package server

import (
	"encoding/json"
	"os"
	"strings"
	"testing"

	"github.com/yourorg/wag/internal/game"
)

// D134: a game recorded before it, which a player lost by forfeit after
// answering a question with a standalone argument for its premise, loads; its
// replay is not over, the question is answered, and the load says that the
// game was recorded as over. (testdata/d134-forfeit-before was recorded by
// the build of bf7ed52: Ann's bridge, Ben's question about its premise, Ann's
// argument for that premise naming nothing; then "Ann left CQ:premise_acceptable
// about a1 unanswered".)
func TestD134AForfeitRecordedBeforeLoadsAsNotOver(t *testing.T) {
	b, err := os.ReadFile("testdata/d134-forfeit-before/game.export.json")
	if err != nil {
		t.Fatal(err)
	}
	var e Export
	if err := json.Unmarshal(b, &e); err != nil {
		t.Fatal(err)
	}
	if e.State == nil || !e.State.Over || e.State.Outcome == nil || !strings.Contains(e.State.Outcome.Reason, "unanswered") {
		t.Fatalf("the fixture is not the forfeit it should record: %+v", e.State)
	}
	s, ts := newTestServerWith(t)
	var st State
	if code := call(t, ts, "POST", "/api/load", string(b), &st); code != 200 {
		t.Fatalf("load: %d", code)
	}
	ss := s.sessions[st.ID]
	if ss == nil {
		t.Fatalf("no session %q", st.ID)
	}
	if ss.GS.Terminated {
		t.Errorf("the replay forfeited again: %s", ss.GS.TerminationReason)
	}
	if q := ss.GS.Questions[0]; q.Open() || q.AnsweredBy == "" {
		t.Errorf("the standalone argument did not answer the question: %+v", q)
	}
	var load *Event
	for i := range ss.Events {
		if ss.Events[i].What == "load" {
			load = &ss.Events[i]
		}
	}
	want := "it was recorded as over (Ann left CQ:premise_acceptable about a1 unanswered) and replays as not over"
	if load == nil || !strings.Contains(load.Action, want) {
		t.Errorf("the load event does not say how the ending changed: %+v", load)
	}
}

func TestEndingChange(t *testing.T) {
	over := func(reason string) *game.GameState {
		return &game.GameState{Terminated: true, TerminationReason: reason}
	}
	for _, c := range []struct {
		name string
		rec  *RecordedState
		gs   *game.GameState
		want string
	}{
		{"no state recorded", nil, over("x"), ""},
		{"both not over", &RecordedState{}, &game.GameState{}, ""},
		{"both over, the same reason", &RecordedState{Over: true, Outcome: &game.Outcome{Reason: "r"}}, over("r"), ""},
		{"over, no reason recorded", &RecordedState{Over: true}, over("r"), ""},
		{"recorded over, replays open", &RecordedState{Over: true, Outcome: &game.Outcome{Reason: "r"}}, &game.GameState{},
			"it was recorded as over (r) and replays as not over"},
		{"recorded open, replays over", &RecordedState{}, over("s"), "it was recorded as not over and replays as over (s)"},
		{"another reason", &RecordedState{Over: true, Outcome: &game.Outcome{Reason: "r"}}, over("s"),
			"it was recorded as over (r) and replays as over for another reason (s)"},
	} {
		if got := endingChange(c.rec, c.gs); got != c.want {
			t.Errorf("%s: %q, want %q", c.name, got, c.want)
		}
	}
}
