package server

import (
	"testing"
)

const debateClaim = "should_be_performed(run_ferries_at_night)"

// debateGame starts a debate of Pro and Con on debateClaim, with no turn limit, moderated or not, plays the moves
// and gives the state after the last (the new game's state if there are none), and a poster for the game's API.
func debateGame(t *testing.T, moderated bool, moves ...map[string]any) (State, func(path string, body any) moveReply) {
	t.Helper()
	ts := newTestServer(t)
	no, zero := false, 0
	var st State
	call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "debate", Seats: []Seat{{Name: "Pro", Kind: "human"},
		{Name: "Con", Kind: "human"}}, AllowOther: true, Claim: debateClaim, ConcedeOnPass: &no, MaxRounds: &zero,
		Moderated: moderated}, &st)
	do := func(path string, body any) moveReply { return post(t, ts, "/api/games/"+st.ID+path, body) }
	for _, a := range moves {
		r := do("/move", map[string]any{"action": a})
		if r.Result["accepted"] != true {
			t.Fatalf("%v: %v", a, r.Result)
		}
		st = r.State
	}
	return st, do
}

// A player's concession is explained as the player's, not the moderator's, and so is the rejection of its opposite
// that it brings (accepting a statement rejects its complement). A moderated game takes no assertion, so none is
// conceded there (game-rules.md §10). The third-party review of 21 December 2026 found every decision explained as
// the moderator's.
func TestAConcessionIsThePlayers(t *testing.T) {
	const s = "night_ferries_are_safe"
	st, _ := debateGame(t, false,
		map[string]any{"type": "assert", "statement": s},                    // Pro
		map[string]any{"type": "assert", "statement": "¬" + s},              // Con
		map[string]any{"type": "assert", "statement": "the_harbour_is_lit"}, // Pro
		map[string]any{"type": "concede", "target_stmt_id": s})              // Con concedes Pro's s
	got, opp := st.Statements[s], st.Statements["¬"+s]
	if got == nil || got.Decision != "accepted" || got.DecidedBy != "Con" || got.Explain != "Conceded by Con." {
		t.Fatalf("the conceded statement: %+v", got)
	}
	if opp == nil || opp.Decision != "rejected" || opp.DecidedBy != "Con" ||
		opp.Explain != "Rejected: Con conceded its opposite, and accepting a statement rejects its complement." {
		t.Fatalf("its opposite: %+v", opp)
	}
}

// A moderator's decision is the moderator's.
func TestAModeratorsDecisionIsTheModerators(t *testing.T) {
	_, do := debateGame(t, true)
	for _, d := range []struct{ decision, explain string }{
		{"accepted", "Accepted by the moderator."}, {"rejected", "Rejected by the moderator."}} {
		r := do("/decide", map[string]any{"statement": debateClaim, "decision": d.decision})
		got := r.State.Statements[debateClaim]
		if r.Result["accepted"] != true || got == nil || got.Decision != d.decision || got.DecidedBy != "moderator" ||
			got.Explain != d.explain {
			t.Fatalf("%s: %+v (%v)", d.decision, got, r.Result)
		}
	}
}

// The claim is explained before any argument reaches it: the state adds it as a root after the board's
// statements, and explains it with them (the third-party review of 21 December 2026).
func TestTheClaimIsExplainedBeforeAnyArgument(t *testing.T) {
	st, _ := debateGame(t, false)
	if got := st.Statements[debateClaim]; got == nil || got.Explain == "" {
		t.Fatalf("the claim of a new game: %+v", got)
	}
}
