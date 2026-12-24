package server

import (
	"encoding/json"
	"io"
	"net/http"
	"net/url"
	"strings"
	"testing"

	"github.com/yourorg/wag/internal/game"
)

// One identity for a proposition (change 6 (b), B2): every statement a move,
// an offer, a model's prediction or a request names reads through the
// board's key (carneades.Adapter.BoardKey). The board writes a negation
// inside a statement not(X), as the engine does; a player, a model and the
// replay write it ¬. Before, an evidence offer for a premise written
// asserts(w,¬p), where the board holds asserts(w,not(p)), was refused (the
// argument "has no premise"), the statement's menu of moves was not found,
// and a prediction about it was "absent".

// The expert's premise, as the board keys it and as a player writes it.
const (
	saidKey     = "asserts(a_farm_economist,not(should_be_performed(tax_meat)))"
	saidWritten = "asserts(a_farm_economist,¬should_be_performed(tax_meat))"
)

// expertAgainst is an attack on the fixture's claim by expert opinion: its
// premise asserts(a_farm_economist,not(should_be_performed(tax_meat))).
var expertAgainst = map[string]any{"type": "attack", "target_stmt_id": claimS, "scheme_id": "AS:expert_opinion",
	"variable_bindings": map[string]string{"W": "a farm economist", "D": "agriculture"}}

func TestB2AnOfferReachesTheBoardsStatement(t *testing.T) {
	g := newEG(t)
	g.ok("A", claimAction)
	mr := g.ok("B", expertAgainst)
	ids, _ := mr.Result["arg_ids"].([]any)
	if len(ids) == 0 {
		t.Fatalf("the expert's move made no argument: %v", mr.Result)
	}
	expert, _ := ids[0].(string)
	if _, on := g.st.Statements[saidKey]; !on {
		t.Fatalf("the board has no %s", saidKey)
	}
	g.ok("A", offerAt(expert, "claim-quote", "premise", saidWritten, "oppose", interpX, warrantW))
	b := g.bundle()
	if tg := b.Targets[len(b.Targets)-1]; tg.ArgumentID != expert || tg.Kind != "premise" || tg.Proposition != saidKey {
		t.Fatalf("the offer's target %+v, want %s's premise %s", tg, expert, saidKey)
	}
	g.with(func(gs *game.GameState) {
		if o := gs.MoveHistory[len(gs.MoveHistory)-1].Action.Offer; o == nil || o.Statement != saidKey {
			t.Fatalf("the offer is recorded for %+v", o)
		}
	})
	// The same offer written as the board writes it is the same binding.
	g.ok("B", passMove)
	g.no("A", offerAt(expert, "claim-quote", "premise", saidKey, "oppose", interpX, warrantW), "already made")
	// The statement's menu of moves, asked for in either spelling.
	for _, id := range []string{saidKey, saidWritten} {
		var out any
		if code := call(t, g.ts, "GET", "/api/games/"+g.id+"/stmt?id="+url.QueryEscape(id), nil, &out); code != http.StatusOK {
			t.Errorf("the moves about %s: HTTP %d", id, code)
		}
	}
}

// A model's prediction names the statement however it writes the negation
// inside it, and is checked against that statement's label.
func TestB2APredictionNamesTheBoardsStatement(t *testing.T) {
	ts := newTestServer(t)
	var st State
	call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "debate", Seats: []Seat{{Name: "Ann", Kind: "llm"}, {Name: "Bob", Kind: "llm"}}}, &st)
	play := func(reply string) map[string]any {
		t.Helper()
		var mr struct {
			Result map[string]any `json:"result"`
		}
		call(t, ts, "POST", "/api/games/"+st.ID+"/reply", map[string]string{"reply": reply}, &mr)
		return mr.Result
	}
	if r := play(`{"action":{"type":"support","scheme_id":"AS:practical_reasoning","variable_bindings":{"A":"tax meat","S1":"meat is cheap","S2":"less meat is eaten","G":"lower emissions","V":"a stable climate"},"declare":[{"id":"tax meat","actor":"decider"}]},"summary":"Opening."}`); r["accepted"] != true {
		t.Fatalf("opening: %+v", r)
	}
	if r := play(`{"action":{"type":"attack","target_stmt_id":"` + claimS + `","scheme_id":"AS:expert_opinion","variable_bindings":{"W":"a farm economist","D":"agriculture"}},` +
		`"expect":[{"stmt":"` + saidWritten + `","label":"in"}],"summary":"An expert against it."}`); r["accepted"] != true {
		t.Fatalf("the expert's attack: %+v", r)
	}
	resp, err := http.Get(ts.URL + "/api/games/" + st.ID + "/traces")
	if err != nil {
		t.Fatal(err)
	}
	b, _ := io.ReadAll(resp.Body)
	resp.Body.Close()
	var last *Trace
	for _, line := range strings.Split(strings.TrimSpace(string(b)), "\n") {
		var tr Trace
		if err := json.Unmarshal([]byte(line), &tr); err != nil {
			t.Fatal(err)
		}
		if tr.Type == "decision" {
			last = &tr
		}
	}
	if last == nil || len(last.ExpectCheck) != 1 {
		t.Fatalf("the last decision's checks: %+v", last)
	}
	if c := last.ExpectCheck[0]; c.Stmt != saidKey || c.Actual != "in" || !c.OK {
		t.Fatalf("the prediction about %s: %+v", saidWritten, c)
	}
}
