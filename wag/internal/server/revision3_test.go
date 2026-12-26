package server

import (
	"crypto/sha256"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"regexp"
	"strings"
	"testing"
)

// The scheme data and the digests of revision 2's prompts, taken from the
// build as received on 13 December 2026 (the server it built, asked for the
// same game): TestRevision2PromptIsUnchanged.
const (
	baselineData = "a0352a9944190d8b"
	rev2Empty    = "0c0d7874e53f5458"
	rev2AfterTwo = "484caf15d749c630"
)

// Prompt revision 3 (the review of 13 December 2026): what it changes, and
// that a game recorded with revision 2 still reads as it did.

func promptOf(t *testing.T, ts *httptest.Server, id string) string {
	t.Helper()
	resp, err := http.Get(ts.URL + "/api/games/" + id + "/prompt")
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	b, _ := io.ReadAll(resp.Body)
	return string(b)
}

func newDebate(t *testing.T, ts *httptest.Server, revision int, more map[string]any) State {
	t.Helper()
	req := map[string]any{"mode": "debate", "claim": "should_be_performed(tax_meat)", "allow_other": true,
		"seats": []map[string]string{{"name": "Alice", "kind": "llm"}, {"name": "Bob", "kind": "llm"}}}
	if revision > 0 {
		req["prompt_revision"] = revision
	}
	for k, v := range more {
		req[k] = v
	}
	var st State
	if code := do(t, ts, "POST", "/api/games", req, &st); code != 200 {
		t.Fatalf("new game: HTTP %d", code)
	}
	return st
}

// A new game is played with revision 3, whose reply format asks for the move,
// a summary, predictions and a confidence, and not for the player's
// reasoning; a game made with revision 2 keeps revision 2's format (B18).
func TestRevision3AsksForNoReasoning(t *testing.T) {
	ts := newTestServer(t)
	defer ts.Close()
	p3 := promptOf(t, ts, newDebate(t, ts, 0, nil).ID)
	for _, absent := range []string{`"thoughts"`, `"context"`, "step by step", "Think it through"} {
		if strings.Contains(p3, absent) {
			t.Errorf("revision 3 still says %q", absent)
		}
	}
	for _, want := range []string{`"summary"`, `"expect"`, `"alternatives"`, `"confidence"`, `"action"`, "A bare move object, as in protocol 1, is still accepted."} {
		if !strings.Contains(p3, want) {
			t.Errorf("revision 3 lacks %q", want)
		}
	}
	p2 := promptOf(t, ts, newDebate(t, ts, 2, nil).ID)
	for _, want := range []string{`"thoughts": ["your reasoning, step by step", "…"]`, "Think it through, then end your reply with one JSON object."} {
		if !strings.Contains(p2, want) {
			t.Errorf("revision 2 lost %q", want)
		}
	}
	// A reply in revision 2's format, reasoning and all, is still read.
	r, err := ParseReplyFull(`{"context":["c"],"thoughts":["t"],"summary":"s","action":{"type":"abstain"}}`)
	if err != nil || len(r.Thoughts) != 1 || len(r.Context) != 1 || r.Action.Type != "abstain" {
		t.Fatalf("a reply with its reasoning: %+v %v", r, err)
	}
}

// Revision 2's prompt is byte for byte what it was before revision 3 was
// written: a trace recorded with it replays only if it is (wag-llm replay
// compares the requests). The digests are of the build of 13 December 2026
// as received, for an empty board and after one move, on the data of then,
// which change 5 changed: the game is played on its frozen copy, as a game
// recorded on it replays (--data). From change 5 to change 6 (a) the test
// skipped on the shipped data instead.
func TestRevision2PromptIsUnchanged(t *testing.T) {
	srv := onFrozen(t, baselineData)
	ts := newHandlerServer(t, srv)
	st := newDebate(t, ts, 2, map[string]any{"title": "revision 2"})
	sum := func(s string) string { return fmt.Sprintf("%x", sha256.Sum256([]byte(s)))[:16] }
	empty := promptOf(t, ts, st.ID)
	var mr moveReply
	do(t, ts, "POST", "/api/games/"+st.ID+"/reply", map[string]string{"reply": `{"action":{"type":"support","target_stmt_id":"s1","scheme_id":"AS:practical_reasoning","variable_bindings":{"G":"lower emissions","S1":"meat is cheap","S2":"less meat is eaten","V":"a stable climate"},"text":"A meat tax cuts emissions."}}`}, &mr)
	do(t, ts, "POST", "/api/games/"+st.ID+"/reply", map[string]string{"reply": `{"action":{"type":"question","target_arg_id":"a1","answers_cq_id":"CQ:premise_acceptable","target_premise_id":"s4","text":"By how much?"}}`}, &mr)
	after := promptOf(t, ts, st.ID)
	if h := srv.data.Hash(); h != baselineData {
		t.Fatalf("the frozen data %s fingerprints as %s", baselineData, h)
	}
	if got := sum(empty); got != rev2Empty {
		t.Errorf("revision 2's prompt on an empty board changed: %s, was %s", got, rev2Empty)
	}
	if got := sum(after); got != rev2AfterTwo {
		t.Errorf("revision 2's prompt after two moves changed: %s, was %s", got, rev2AfterTwo)
	}
}

// A statement's number never changes, in an imported discussion too (B2):
// until revision 3 every move made in one renumbered its statements.
func TestRevision3NumbersOfAnImportDoNotChange(t *testing.T) {
	_, ts := newTestServerWith(t)
	defer ts.Close()
	// The Kialo research visualizer's graph.json: a thesis, a pro and a con
	// of it, and a pro of the con.
	graph := `{"id": "7", "displayTitle": "T", "thesis_claim_id": "7.1",
	 "claims": {"7.1": {"id": "7.1", "text": "Cities should ban cars."}, "7.2": {"id": "7.2", "text": "Air would be cleaner."},
	  "7.3": {"id": "7.3", "text": "Shops would lose trade."}, "7.4": {"id": "7.4", "text": "Deliveries still need vans."}},
	 "edges": [{"location_id": "7.20", "from_claim_id": "7.1", "to_claim_id": "7.2", "relation": "support", "active": true},
	  {"location_id": "7.30", "from_claim_id": "7.1", "to_claim_id": "7.3", "relation": "attack", "active": true},
	  {"location_id": "7.40", "from_claim_id": "7.3", "to_claim_id": "7.4", "relation": "support", "active": true}]}`
	resp, err := http.Post(ts.URL+"/api/kialo/import", "application/json", strings.NewReader(graph))
	if err != nil {
		t.Fatal(err)
	}
	b, _ := io.ReadAll(resp.Body)
	resp.Body.Close()
	if resp.StatusCode != 200 {
		t.Fatalf("the import: HTTP %d: %s", resp.StatusCode, b)
	}
	id := regexp.MustCompile(`"id":"(\d+)"`).FindStringSubmatch(string(b))[1]
	numbers := func(prompt string) map[string]string {
		out := map[string]string{}
		for _, m := range regexp.MustCompile(`\[(s\d+)\] ([^\[\n]*?)\.? \[(?:IN|OUT|UNDECIDED)\]`).FindAllStringSubmatch(prompt, -1) {
			out[strings.TrimSpace(m[2])] = m[1]
		}
		return out
	}
	before := numbers(promptOf(t, ts, id))
	if len(before) < 4 {
		t.Fatalf("the import's statements: %v", before)
	}
	var mr moveReply
	if code := do(t, ts, "POST", "/api/games/"+id+"/move", map[string]any{"action": map[string]any{"type": "support", "scheme_id": "AS:expert_opinion",
		"target_stmt_id": "s1", "variable_bindings": map[string]string{"W": "the WHO", "D": "air quality"}}}, &mr); code != 200 || mr.Result["accepted"] != true {
		t.Fatalf("the move: HTTP %d %+v", code, mr.Result)
	}
	after := numbers(promptOf(t, ts, id))
	for text, n := range before {
		if after[text] != n {
			t.Errorf("%q was [%s] and is [%s] after one move", text, n, after[text])
		}
	}
	if len(after) <= len(before) {
		t.Errorf("the move's statements have no numbers: %v", after)
	}
}

// The prompt says what a refused move costs, what C stands for in a card,
// and when a pass ends a game played alone; and it shows the words of the
// player who asked a question, in the history and to the one who must answer
// (B6, B12, B13, B3).
func TestRevision3SaysWhatRevision2LeftOut(t *testing.T) {
	ts := newTestServer(t)
	defer ts.Close()
	st := newDebate(t, ts, 0, nil)
	var mr moveReply
	do(t, ts, "POST", "/api/games/"+st.ID+"/reply", map[string]string{"reply": `{"action":{"type":"support","target_stmt_id":"s1","scheme_id":"AS:expert_opinion","variable_bindings":{"W":"the IPCC","D":"climate science"}}}`}, &mr)
	if mr.Result["accepted"] != true {
		t.Fatalf("the argument: %+v", mr.Result)
	}
	do(t, ts, "POST", "/api/games/"+st.ID+"/reply", map[string]string{"reply": `{"action":{"type":"question","target_arg_id":"a1","answers_cq_id":"CQ:expertise","target_premise_id":"s2","text":"Which of its reports, and does it cover food?"}}`}, &mr)
	if mr.Result["accepted"] != true {
		t.Fatalf("the question: %+v", mr.Result)
	}
	p := promptOf(t, ts, st.ID) // Alice's, who must answer
	for _, want := range []string{
		"A move the rules refuse is not played: it costs you 5 points, you are told why, and you move again.",
		"(In an argument's premises, C stands for that argument's own conclusion, its line C.)",
		"   In Bob's words: “Which of its reports, and does it cover food?”\n",
		" In Bob's words: “Which of its reports, and does it cover food?”\n\n",
	} {
		if !strings.Contains(p, want) {
			t.Errorf("the prompt lacks %q", want)
		}
	}
	var state State
	do(t, ts, "GET", "/api/games/"+st.ID, nil, &state)
	if len(state.Questions) != 1 || state.Questions[0].Words != "Which of its reports, and does it cover food?" {
		t.Errorf("the state's open question: %+v", state.Questions)
	}
	// Revision 2 says none of it.
	st2 := newDebate(t, ts, 2, nil)
	do(t, ts, "POST", "/api/games/"+st2.ID+"/reply", map[string]string{"reply": `{"action":{"type":"support","target_stmt_id":"s1","scheme_id":"AS:expert_opinion","variable_bindings":{"W":"the IPCC","D":"climate science"}}}`}, &mr)
	do(t, ts, "POST", "/api/games/"+st2.ID+"/reply", map[string]string{"reply": `{"action":{"type":"question","target_arg_id":"a1","answers_cq_id":"CQ:expertise","target_premise_id":"s2","text":"Which of its reports?"}}`}, &mr)
	p2 := promptOf(t, ts, st2.ID)
	for _, absent := range []string{"costs you", "C stands for", "In Bob's words"} {
		if strings.Contains(p2, absent) {
			t.Errorf("revision 2 now says %q", absent)
		}
	}
	// A game played alone ends when its player passes, and says so.
	var solo State
	do(t, ts, "POST", "/api/games", map[string]any{"mode": "solo", "claim": "should_be_performed(tax_meat)",
		"seats": []map[string]string{{"name": "Alice", "kind": "llm"}}}, &solo)
	if ps := promptOf(t, ts, solo.ID); !strings.Contains(ps, "The game ends after round 20, when a side resigns, or when you pass.") {
		i := strings.Index(ps, "The game ends")
		t.Errorf("a solo game's ending: %q", ps[i:min(len(ps), i+120)])
	}
}

// A game played for points says how points are earned, and a game with a
// duty to answer says so, and when: revision 2 said neither, and a seat lost
// a critical-question duel to a rule its prompt never stated.
func TestRevision3SaysHowPointsAndDeadlinesWork(t *testing.T) {
	ts := newTestServer(t)
	defer ts.Close()
	seats := []map[string]string{{"name": "Alice", "kind": "llm"}, {"name": "Bob", "kind": "llm"}}
	var classic, cq State
	do(t, ts, "POST", "/api/games", map[string]any{"mode": "classic", "seats": seats, "allow_other": true}, &classic)
	if p := promptOf(t, ts, classic.ID); !strings.Contains(p, "Points are earned when a move is made: for each argument, 10 × its weight if its conclusion is IN right after the move (2 × if it is UNDECIDED), plus 15 when your undercutter turns its target's conclusion OUT.") {
		t.Errorf("classic says nothing of its points:\n%s", p[:min(len(p), 2500)])
	}
	do(t, ts, "POST", "/api/games", map[string]any{"mode": "cq", "seats": seats, "allow_other": true}, &cq)
	p := promptOf(t, ts, cq.ID)
	for _, want := range []string{
		"Points are counted anew after every move: for each statement you have argued for, 10 × the weight of your best argument for it that is in force while the statement is IN (2 × while it is UNDECIDED).",
		"You must answer a question asked about one of your arguments on your next turn, with a defence that names the question or with any argument for the premise it asks about: if you do not, you lose the game.",
	} {
		if !strings.Contains(p, want) {
			t.Errorf("cq lacks %q", want)
		}
	}
	var mr moveReply
	do(t, ts, "POST", "/api/games/"+cq.ID+"/reply", map[string]string{"reply": `{"action":{"type":"support","scheme_id":"AS:expert_opinion","variable_bindings":{"W":"the IPCC","D":"climate science","S":"emissions are rising"}}}`}, &mr)
	if mr.Result["accepted"] != true {
		t.Fatalf("the argument: %+v", mr.Result)
	}
	do(t, ts, "POST", "/api/games/"+cq.ID+"/reply", map[string]string{"reply": `{"action":{"type":"question","target_arg_id":"a1","answers_cq_id":"CQ:expertise","target_premise_id":"s2"}}`}, &mr)
	if mr.Result["accepted"] != true {
		t.Fatalf("the question: %+v", mr.Result)
	}
	if p := promptOf(t, ts, cq.ID); !strings.Contains(p, "Answer it this turn, or you lose the game.") {
		t.Errorf("the question's deadline is not said to the one who must answer")
	}
	// And it is so: Alice passes, and loses.
	do(t, ts, "POST", "/api/games/"+cq.ID+"/reply", map[string]string{"reply": `{"action":{"type":"abstain"}}`}, &mr)
	if mr.Result["terminated"] != true {
		t.Errorf("an unanswered question in cq: %+v", mr.Result)
	}
	// A debate is not played for points, and has no such duty.
	if p := promptOf(t, ts, newDebate(t, ts, 0, nil).ID); strings.Contains(p, "Points are") || strings.Contains(p, "you lose the game") {
		t.Errorf("a debate's prompt speaks of points or a duty to answer")
	}
}

// When the claim is set as the game is made, no first argument "states the
// claim": a new argument is about its own conclusion, and a part that repeats
// the claim's words makes another statement. Revision 2 said that the first
// argument states the claim, and a tester's opening argument, with the claim
// as its part, left the claim OUT and unargued. Revision 3 says what is so.
func TestRevision3SaysWhenANewArgumentIsForTheClaim(t *testing.T) {
	ts := newTestServer(t)
	defer ts.Close()
	seats := []map[string]string{{"name": "Ada", "kind": "llm"}, {"name": "Ben", "kind": "llm"}}
	const said = "The claim is set already: a new argument is for the claim only if its conclusion is the claim exactly"
	var inq State
	do(t, ts, "POST", "/api/games", map[string]any{"mode": "inquiry", "claim": "exceeded(lead_level)", "allow_other": true, "seats": seats}, &inq)
	p := promptOf(t, ts, inq.ID)
	if !strings.Contains(p, said) || strings.Contains(p, "the first argument states the claim") {
		t.Errorf("an inquiry with its claim set: the new-argument line is not revision 3's")
	}
	if !strings.Contains(p, "(no other scheme now; the schemes named above can argue any referenced statement)") || strings.Contains(p, "(none now)") {
		t.Errorf("an inquiry with its claim set: the list of other schemes still reads as if no statement could be argued")
	}
	// What the line says is so. The claim's words, given as a part, make
	// another statement:
	var mr moveReply
	do(t, ts, "POST", "/api/games/"+inq.ID+"/reply", map[string]string{"reply": `{"action":{"type":"support","scheme_id":"AS:expert_opinion","variable_bindings":{"W":"Dr. Okafor","D":"water chemistry","S":"Exceeded lead level"}}}`}, &mr)
	if mr.Result["accepted"] != true {
		t.Fatalf("the new argument: %+v", mr.Result)
	}
	var st State
	do(t, ts, "GET", "/api/games/"+inq.ID, nil, &st)
	if c := st.Statements[st.Claim]; c == nil || c.Label != "out" {
		t.Errorf("a new argument whose part repeats the claim's words now argues the claim (%+v): the prompt's line is out of date", c)
	}
	// The claim's own formula, given as the expert's statement, is the claim
	// (a statement variable takes the statement its value names, D181): the
	// argument's conclusion is the claim exactly, and argues it.
	do(t, ts, "POST", "/api/games/"+inq.ID+"/reply", map[string]string{"reply": `{"action":{"type":"support","scheme_id":"AS:expert_opinion","variable_bindings":{"W":"Dr. Mensah","D":"water chemistry","S":"exceeded(lead_level)"}}}`}, &mr)
	if mr.Result["accepted"] != true {
		t.Fatalf("the new argument from the claim's formula: %+v", mr.Result)
	}
	do(t, ts, "GET", "/api/games/"+inq.ID, nil, &st)
	if c := st.Statements[st.Claim]; c == nil || c.Label != "in" {
		t.Errorf("a new argument whose conclusion is the claim exactly leaves it %+v", c)
	}
	// The claim, named:
	do(t, ts, "POST", "/api/games/"+inq.ID+"/reply", map[string]string{"reply": `{"action":{"type":"support","target_stmt_id":"s1","scheme_id":"AS:expert_opinion","variable_bindings":{"W":"Dr. Okafor","D":"water chemistry"}}}`}, &mr)
	if mr.Result["accepted"] != true {
		t.Fatalf("the argument for the claim: %+v", mr.Result)
	}
	do(t, ts, "GET", "/api/games/"+inq.ID, nil, &st)
	if c := st.Statements[st.Claim]; c == nil || c.Label != "in" {
		t.Errorf("an argument for the claim by its reference leaves it %+v", c)
	}
	// A debate with its claim set says the same; one without a claim, and
	// revision 2, say what they said.
	if p := promptOf(t, ts, newDebate(t, ts, 0, nil).ID); !strings.Contains(p, said) {
		t.Errorf("a debate with its claim set lacks the line")
	}
	var open State
	do(t, ts, "POST", "/api/games", map[string]any{"mode": "debate", "allow_other": true, "seats": seats}, &open)
	if p := promptOf(t, ts, open.ID); strings.Contains(p, said) || !strings.Contains(p, "In a debate, pro's first argument states the claim.") {
		t.Errorf("a debate with no claim yet: the new-argument line changed")
	}
	if p := promptOf(t, ts, newDebate(t, ts, 2, nil).ID); strings.Contains(p, said) || !strings.Contains(p, "In a debate, pro's first argument states the claim.") {
		t.Errorf("revision 2's new-argument line changed")
	}
}

// What the two sessions that played revision 3 in full still stumbled on (the
// review of 13 December 2026): a question's sources, recorded and shown to no
// one although the reply format says a move's sources are shown; the agent's
// part, listed like any other although the game fills it in (three testers
// bound it and were refused, P2); "where the question permits Other", which no
// question said; and an argument with no question of its own, listed with an
// empty entry.
func TestRevision3SourcesAgentOtherAndBareEntries(t *testing.T) {
	ts := newTestServer(t)
	defer ts.Close()
	st := newDebate(t, ts, 0, nil)
	var mr moveReply
	play := func(reply string) {
		t.Helper()
		do(t, ts, "POST", "/api/games/"+st.ID+"/reply", map[string]string{"reply": reply}, &mr)
		if mr.Result["accepted"] != true {
			t.Fatalf("%s: %+v", reply, mr.Result)
		}
	}
	p := promptOf(t, ts, st.ID)
	for _, want := range []string{
		`Other (AS:other, your own reasons) can back an answer too, unless the question is marked "this question refuses Other".`,
		"P = Agent who would take the action (agent, e.g. \"the city council\"), filled in by the game (‘decider’): leave it out",
		"AS:other — Other (your own scheme) (truth, weight 0.50), can back an answer unless the question is marked as refusing Other",
		`- "declare" (a new action of the agent, under "Who decides") and "comparison" (where a scheme asks for it) go inside "action", beside "type".`,
	} {
		if !strings.Contains(p, want) {
			t.Errorf("the prompt lacks %q", want)
		}
	}
	if strings.Contains(p, "Use Other only where the question permits it.") {
		t.Errorf("revision 3 still says \"where the question permits it\"")
	}
	// A good consequence argued, then questioned with words and a source.
	play(`{"action":{"type":"support","target_stmt_id":"s1","scheme_id":"AS:consequences","variable_bindings":{"G":"lower emissions"}}}`)
	play(`{"action":{"type":"question","target_arg_id":"a1","answers_cq_id":"CQ:likelihood","target_premise_id":"s2","text":"By how much, and by when?","evidence":["IPCC AR6 WG3, ch. 7","FAO 2013"]}}`)
	p = promptOf(t, ts, st.ID) // Alice's, who must answer
	for _, want := range []string{
		"   In Bob's words: “By how much, and by when?”\n   Sources: IPCC AR6 WG3, ch. 7; FAO 2013\n",
		" In Bob's words: “By how much, and by when?” Sources: IPCC AR6 WG3, ch. 7; FAO 2013.",
	} {
		if !strings.Contains(p, want) {
			t.Errorf("the prompt lacks %q", want)
		}
	}
	var state State
	do(t, ts, "GET", "/api/games/"+st.ID, nil, &state)
	if len(state.Questions) != 1 || strings.Join(state.Questions[0].Sources, "|") != "IPCC AR6 WG3, ch. 7|FAO 2013" {
		t.Errorf("the state's open question: %+v", state.Questions)
	}
	// Alice answers; Bob weighs a harm against the good: an argument with no
	// critical question of its own.
	play(`{"action":{"type":"support","target_stmt_id":"s2","scheme_id":"AS:expert_opinion","variable_bindings":{"W":"the IPCC","D":"climate science"}}}`)
	play(`{"action":{"type":"attack","target_arg_id":"a1","answers_cq_id":"CQ:bad_outweighs","scheme_id":"AS:bad_outweighs_good","variable_bindings":{"H":"dearer food for poor households"}}}`)
	p = promptOf(t, ts, st.ID)
	if !regexp.MustCompile(`\(Bob's Weighing a Bad Consequence against a Good One\): C [^\n]*\n  \(no critical question of its own: its premises are under Challenges, below, and any of its statements can be argued against\)\n`).MatchString(p) {
		i := strings.Index(p, "(Bob's Weighing")
		t.Errorf("a weighing argument's entry: %q", p[max(i, 0):min(len(p), max(i, 0)+400)])
	}
	// Revision 2 says none of it.
	st2 := newDebate(t, ts, 2, nil)
	if p2 := promptOf(t, ts, st2.ID); strings.Contains(p2, "leave it out)") && strings.Contains(p2, "filled in by the game (") || strings.Contains(p2, "your own reasons) can back") || !strings.Contains(p2, "Use Other only where the question permits it.") {
		t.Errorf("revision 2's prompt changed")
	}
}
