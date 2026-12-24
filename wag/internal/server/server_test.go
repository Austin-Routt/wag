package server

import (
	"bytes"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/nascq"
)

func newTestServer(t *testing.T) *httptest.Server {
	t.Helper()
	_, ts := newTestServerWith(t)
	return ts
}

func newTestServerWith(t *testing.T) (*Server, *httptest.Server) {
	t.Helper()
	s, err := New(Data{YAML: data.CoreYAML, Schemes: data.SchemesJSON, CQs: data.CQsJSON, Edges: data.EdgesJSON, Contexts: data.ContextsJSON}, "")
	if err != nil {
		t.Fatal(err)
	}
	ts := httptest.NewServer(s.Handler())
	t.Cleanup(ts.Close)
	return s, ts
}

// direct is the tests' HTTP client: it reaches the test server itself, never
// through a proxy the environment names. Go does not proxy loopback addresses,
// but it would carry a request to this computer's network address
// (TestThisComputerAtItsNetworkAddressIsTheOwner) to an HTTP_PROXY.
var direct = &http.Client{Transport: &http.Transport{Proxy: nil}}

func call(t *testing.T, ts *httptest.Server, method, path string, body interface{}, out interface{}) int {
	t.Helper()
	var r io.Reader
	if body != nil {
		if s, ok := body.(string); ok {
			r = strings.NewReader(s)
		} else {
			b, _ := json.Marshal(body)
			r = bytes.NewReader(b)
		}
	}
	req, _ := http.NewRequest(method, ts.URL+path, r)
	if method == http.MethodPost {
		req.Header.Set("Content-Type", "application/json")
	}
	resp, err := direct.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	if out != nil {
		if err := json.NewDecoder(resp.Body).Decode(out); err != nil {
			t.Fatalf("%s %s: %v", method, path, err)
		}
	}
	return resp.StatusCode
}

// The interface is served, the metadata lists the schemes with their links.
func TestStaticAndMeta(t *testing.T) {
	ts := newTestServer(t)
	for _, p := range []string{"/", "/app.js", "/styles.css"} {
		resp, err := http.Get(ts.URL + p)
		if err != nil || resp.StatusCode != 200 {
			t.Fatalf("GET %s: %v %v", p, err, resp.Status)
		}
	}
	var meta struct {
		Schemes []SchemeMeta
		CQs     []CQMeta `json:"cqs"`
	}
	call(t, ts, "GET", "/api/meta", nil, &meta)
	if len(meta.Schemes) != 18 || len(meta.CQs) != 37 { // 17 game schemes and Other; 34 questions, the challenge and Other's two
		t.Fatalf("%d schemes, %d questions", len(meta.Schemes), len(meta.CQs))
	}
	for _, s := range meta.Schemes {
		if s.ID == "AS:expert_opinion" && (len(s.Asked) != 6 || s.Carneades == nil || s.Carneades.ID != "expert_opinion") {
			t.Fatalf("expert opinion meta: %+v", s)
		}
	}
}

// A game through the API: an argument, a preview, the move options of an
// argument, a question, a defence, the AI's move, and the export.
func TestGameFlow(t *testing.T) {
	ts := newTestServer(t)
	var st State
	call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "cq", Seats: []Seat{{Name: "Alice", Kind: "human"}, {Name: "Bob", Kind: "human"}}, AllowOther: true}, &st)
	if st.ID == "" || st.Active != "Alice" || !st.CanMove {
		t.Fatalf("new game: %+v", st)
	}
	pr := nascq.ProposedAction{Type: "support", SchemeID: "AS:practical_reasoning", Text: "Tax carbon to cut emissions.",
		VariableBindings: map[string]string{"A": "carbon tax", "S1": "status quo", "S2": "lower emissions", "G": "clean air", "V": "health"},
		Declare:          []nascq.ActionDecl{{ID: "carbon tax", Actor: "decider"}}}
	var p Preview
	call(t, ts, "POST", "/api/games/"+st.ID+"/preview", map[string]interface{}{"action": pr}, &p)
	if !p.OK || len(p.Premises) != 8 || len(p.Changes) == 0 { // the agent's goal premise since step C5.2
		t.Fatalf("preview: %+v", p)
	}
	for _, x := range append(append([]string{p.Conclusion}, p.Premises...), p.Changes[0].Text) {
		if strings.ContainsAny(x, "{}_") || x == "" {
			t.Fatalf("preview reads %q", x)
		}
	}
	var mr moveReply
	mr = post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": pr})
	if mr.Result["accepted"] != true || len(mr.State.Arguments) != 1 || mr.State.Arguments["a1"].Text != pr.Text {
		t.Fatalf("move: %+v", mr.Result)
	}
	var opts []MoveOption
	call(t, ts, "GET", "/api/games/"+st.ID+"/moves?target=a1", nil, &opts)
	// Its six critical questions, and the generic premise question about
	// each of the seven premises none of them is about (not
	// possible_bring_about(P,A), which the Possibility Question is about).
	generic := map[string]bool{}
	for _, o := range opts {
		if o.CQ == nascq.CQPremiseAcceptable {
			generic[o.Stmt] = true
		}
	}
	if len(opts) != 13 || len(generic) != 7 || generic["possible_bring_about(decider,carbon_tax)"] || !generic["would_bring_about(carbon_tax,status_quo,lower_emissions)"] {
		t.Fatalf("%d move options on a1, the generic question about %v", len(opts), generic)
	}
	// The board offers no answer the game's profile refuses: sign's answer
	// to practical reasoning's CQ:side_effect is left out (P5, D099 (3);
	// docs/c5-item-f.md A8.5), the source-based schemes are not.
	sideEffect := false
	for _, o := range opts {
		if o.CQ == "CQ:side_effect" {
			sideEffect = true
			if !strings.Contains(strings.Join(o.Schemes, " "), "AS:expert_opinion") || strings.Contains(strings.Join(o.Schemes, " "), "AS:sign") {
				t.Fatalf("CQ:side_effect of a1 offers %v", o.Schemes)
			}
		}
	}
	if !sideEffect {
		t.Fatal("CQ:side_effect is not offered at a1")
	}
	q := nascq.ProposedAction{Type: "question", AnswersCQID: "CQ:possibility", TargetArgID: "a1"}
	mr = post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": q})
	if len(mr.State.Questions) != 1 || mr.State.Statements["possible_bring_about(decider,carbon_tax)"].Label != "out" {
		t.Fatalf("question: %+v", mr.State.Questions)
	}
	cq := mr.State.Arguments["a1"].CQs
	found := false
	for _, c := range cq {
		found = found || (c.CQ == "CQ:possibility" && c.Open && c.AskedBy == "Bob")
	}
	if !found {
		t.Fatalf("the open question is not on a1's card: %+v", cq)
	}
	d := nascq.ProposedAction{Type: "support", AnswersCQID: "CQ:possibility", TargetArgID: "a1", SchemeID: nascq.OtherSchemeID,
		VariableBindings: map[string]string{"P1": "Parliament has a majority for it."}}
	mr = post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": d})
	if mr.Result["accepted"] != true || mr.State.Statements["possible_bring_about(decider,carbon_tax)"].Label != "in" || len(mr.State.Questions) != 0 {
		t.Fatalf("defence: %+v", mr.Result)
	}
	if code := call(t, ts, "POST", "/api/games/"+st.ID+"/ai", map[string]interface{}{}, nil); code != http.StatusConflict {
		t.Fatalf("AI move on a human seat: %d", code)
	}
	var ex map[string]interface{}
	call(t, ts, "GET", "/api/games/"+st.ID+"/export", nil, &ex)
	if mined, _ := ex["other_arguments"].([]interface{}); len(mined) != 1 {
		t.Fatalf("export: %v other arguments", ex["other_arguments"])
	}
	var un map[string]interface{}
	call(t, ts, "GET", "/api/games/"+st.ID+"?since="+itoa(mr.State.Version), nil, &un)
	if un["unchanged"] != true {
		t.Fatalf("poll: %v", un)
	}
}

// The sentence of a statement at issue names, on each side, the strongest
// argument in force that concludes that position, with the weight the engine
// gave it. A question about a premise concludes its opposite: it is against
// the premise and for the opposite, before it is answered and after (it stays
// in force). The sentence read the question on the other statement's list,
// with the presumption weight of the game's settings: against the opposite,
// and missing from the premise's sentence.
func TestExplainQuestionedPresumedPremise(t *testing.T) {
	ts := newTestServer(t)
	var st State
	call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "cq", Seats: []Seat{{Name: "Alice", Kind: "human"}, {Name: "Bob", Kind: "human"}}, AllowOther: true}, &st)
	pr := nascq.ProposedAction{Type: "support", SchemeID: "AS:practical_reasoning", Text: "Tax carbon to cut emissions.",
		VariableBindings: map[string]string{"A": "carbon tax", "S1": "status quo", "S2": "lower emissions", "G": "clean air", "V": "health"},
		Declare:          []nascq.ActionDecl{{ID: "carbon tax", Actor: "decider"}}}
	mr := post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": pr})
	const premise = "possible_bring_about(decider,carbon_tax)"
	p := mr.State.Statements[premise]
	if mr.Result["accepted"] != true || p == nil || p.Issue != "" || len(p.Presumed) != 1 ||
		p.Explain != "Presumed: it holds until someone attacks or questions it." {
		t.Fatalf("before the question: %+v", p)
	}

	q := nascq.ProposedAction{Type: "question", AnswersCQID: "CQ:possibility", TargetArgID: "a1"}
	mr = post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": q})
	p = mr.State.Statements[premise]
	if mr.Result["accepted"] != true || p == nil || len(p.Questions) != 1 || mr.State.Statements[p.Opposite] == nil {
		t.Fatalf("question: %+v, %+v", mr.Result, p)
	}
	qid, neg := p.Questions[0], mr.State.Statements[p.Opposite]
	if a := mr.State.Arguments[qid]; a == nil || a.Conclusion != neg.ID || !a.InForce || a.AnsweredBy != "" {
		t.Errorf("the question %s: %+v", qid, a)
	}
	for _, c := range []struct{ stmt, got, want string }{
		{"the premise", p.Explain, "At issue under PE: for it presumption (0.01), against it question " + qid + " (0.01); a tie: neither side wins."},
		{"its opposite", neg.Explain, "At issue under PE: for it question " + qid + " (0.01), against it presumption (0.01); a tie: neither side wins."},
	} {
		if c.got != c.want {
			t.Errorf("after the question, %s: %q, want %q", c.stmt, c.got, c.want)
		}
	}
	if p.Label != "out" || neg.Label != "out" {
		t.Errorf("after the question: %s %s, %s %s", p.ID, p.Label, neg.ID, neg.Label)
	}

	d := nascq.ProposedAction{Type: "support", AnswersCQID: "CQ:possibility", TargetArgID: "a1", SchemeID: nascq.OtherSchemeID,
		VariableBindings: map[string]string{"P1": "Parliament has a majority for it."}}
	mr = post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": d})
	p, neg = mr.State.Statements[premise], mr.State.Statements[neg.ID]
	if mr.Result["accepted"] != true || p == nil || neg == nil || len(p.Pro) != 1 || len(mr.State.Questions) != 0 {
		t.Fatalf("answer: %+v, %+v", mr.Result, p)
	}
	ans := p.Pro[0]
	if a := mr.State.Arguments[qid]; a == nil || !a.InForce || a.AnsweredBy != ans {
		t.Errorf("the question %s, answered by %s: %+v", qid, ans, a)
	}
	for _, c := range []struct{ stmt, got, want string }{
		{"the premise", p.Explain, "At issue under PE: for it " + ans + " (0.50), against it question " + qid + " (0.01); it wins."},
		{"its opposite", neg.Explain, "At issue under PE: for it question " + qid + " (0.01), against it " + ans + " (0.50); it does not win."},
	} {
		if c.got != c.want {
			t.Errorf("after the answer, %s: %q, want %q", c.stmt, c.got, c.want)
		}
	}
}

// A bridge's entry premise is not presumed: a modal argument supports it
// (D008). Questioned, nothing is in force for it, and the question, which
// concludes its opposite, makes that opposite win. The opposite's sentence
// read "for it nothing in force, against it question aN; it wins".
func TestExplainQuestionedBridgeEntryPremise(t *testing.T) {
	ts := newTestServer(t)
	var st State
	call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "cq", Seats: []Seat{{Name: "Alice", Kind: "human"}, {Name: "Bob", Kind: "human"}}, AllowOther: true}, &st)
	b := nascq.ProposedAction{Type: "support", SchemeID: "AS:bridge_possible_good",
		VariableBindings: map[string]string{"A": "tax meat", "G": "demand falls"}, Declare: []nascq.ActionDecl{{ID: "tax meat", Actor: "decider"}}}
	mr := post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": b})
	const entry = "may_be_worth_performing(tax_meat,demand_falls)"
	if p := mr.State.Statements[entry]; mr.Result["accepted"] != true || p == nil || len(p.Presumed) != 0 {
		t.Fatalf("the bridge: %+v, its entry premise %+v", mr.Result, p)
	}
	q := nascq.ProposedAction{Type: "question", AnswersCQID: nascq.CQPremiseAcceptable, TargetArgID: "a1", TargetPremiseID: entry}
	mr = post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": q})
	p := mr.State.Statements[entry]
	if mr.Result["accepted"] != true || p == nil || len(p.Questions) != 1 || mr.State.Statements[p.Opposite] == nil {
		t.Fatalf("question: %+v, %+v", mr.Result, p)
	}
	qid, neg := p.Questions[0], mr.State.Statements[p.Opposite]
	if a := mr.State.Arguments[qid]; a == nil || a.Conclusion != neg.ID || !a.InForce {
		t.Errorf("the question %s: %+v", qid, a)
	}
	if p.Label != "out" || neg.Label != "in" {
		t.Errorf("%s %s, %s %s", p.ID, p.Label, neg.ID, neg.Label)
	}
	for _, c := range []struct{ stmt, got, want string }{
		{"the premise", p.Explain, "At issue under PE: for it nothing in force, against it question " + qid + " (0.01); it does not win."},
		{"its opposite", neg.Explain, "At issue under PE: for it question " + qid + " (0.01), against it nothing in force; it wins."},
	} {
		if c.got != c.want {
			t.Errorf("%s: %q, want %q", c.stmt, c.got, c.want)
		}
	}
}

// moveReply is the answer to a move; post decodes each into a fresh one.
type moveReply struct {
	Result map[string]interface{}
	State  State
}

func post(t *testing.T, ts *httptest.Server, path string, body interface{}) moveReply {
	t.Helper()
	var r moveReply
	call(t, ts, "POST", path, body, &r)
	return r
}

func itoa(n int) string { b, _ := json.Marshal(n); return string(b) }

// An AI seat moves on request; a moderated game holds the move.
func TestAIAndModeration(t *testing.T) {
	ts := newTestServer(t)
	var st State
	call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "classic", Seats: []Seat{{Name: "Bot", Kind: "greedy"}, {Name: "Ann", Kind: "human"}}, Moderated: true, Seed: 1}, &st)
	if st.ActiveAI != "greedy" || st.CanMove {
		t.Fatalf("AI seat: %+v", st)
	}
	var mr moveReply
	mr = post(t, ts, "/api/games/"+st.ID+"/ai", map[string]interface{}{})
	if mr.Result["pending"] != true || mr.State.Pending == nil || mr.State.Pending.Description == "" {
		t.Fatalf("held AI move: %+v %+v", mr.Result, mr.State.Pending)
	}
	mr = post(t, ts, "/api/games/"+st.ID+"/moderate", map[string]interface{}{"approve": true, "weight": 0.4, "note": "ok"})
	if mr.Result["accepted"] != true || mr.State.Active != "Ann" || mr.State.Pending != nil {
		t.Fatalf("approved: %+v", mr.Result)
	}
	var a *ArgState
	for _, x := range mr.State.Arguments {
		a = x
	}
	if a == nil || a.BaseWeight != 0.4 || !strings.HasPrefix(a.Moderation, "approved") {
		t.Fatalf("approved argument: %+v", a)
	}
	stmt := a.Conclusion
	mr = post(t, ts, "/api/games/"+st.ID+"/decide", map[string]interface{}{"statement": stmt, "decision": "rejected"})
	if mr.State.Statements[stmt].Label != "out" || mr.State.Statements[stmt].Decision != "rejected" {
		t.Fatalf("decision: %+v", mr.State.Statements[stmt])
	}
}

// A Kialo graph.json posted to the import endpoint becomes a game.
func TestKialoImportEndpoint(t *testing.T) {
	ts := newTestServer(t)
	body := `{"id":"9","displayTitle":"Q?","thesis_claim_id":"9.1","claims":{"9.1":{"id":"9.1","text":"Yes."},"9.2":{"id":"9.2","text":"Because."}},
	 "edges":[{"location_id":"9.3","from_claim_id":"9.1","to_claim_id":"9.2","relation":"support","vote_vector":[0,0,0,0,1],"active":true}]}`
	var r struct {
		State  State
		Report map[string]interface{}
	}
	if code := call(t, ts, "POST", "/api/kialo/import", body, &r); code != 200 {
		t.Fatalf("import: %d", code)
	}
	if r.State.Verdict != "In" || len(r.State.Arguments) != 1 || r.Report["arguments"].(float64) != 1 {
		t.Fatalf("imported: verdict %s, %d arguments, %v", r.State.Verdict, len(r.State.Arguments), r.Report)
	}
	if code := call(t, ts, "POST", "/api/kialo/import", `{"nope":1}`, nil); code != 400 {
		t.Fatalf("bad import: %d", code)
	}
}

// A Kialo game keys its claims by claim ID: two claims that say the same
// thing are two statements, and a move on one replays from the export. An
// export made before that (no "keys") is rebuilt with claims merged by
// text, as it was played.
func TestKialoClaimsKeyedByID(t *testing.T) {
	dir := t.TempDir()
	graph := `{"id":"9","displayTitle":"Q?","thesis_claim_id":"9.1","claims":{"9.1":{"id":"9.1","text":"Yes."},
	 "9.2":{"id":"9.2","text":"Because."},"9.3":{"id":"9.3","text":"because"}},
	 "edges":[{"location_id":"9.4","from_claim_id":"9.1","to_claim_id":"9.2","relation":"support","vote_vector":[0,0,0,0,3],"active":true},
	  {"location_id":"9.5","from_claim_id":"9.1","to_claim_id":"9.3","relation":"attack","vote_vector":[3,0,0,0,0],"active":true}]}`
	if err := os.MkdirAll(filepath.Join(dir, "9"), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(dir, "9", "graph.json"), []byte(graph), 0o644); err != nil {
		t.Fatal(err)
	}
	s, err := New(Data{YAML: data.CoreYAML, Schemes: data.SchemesJSON, CQs: data.CQsJSON, Edges: data.EdgesJSON, Contexts: data.ContextsJSON}, dir)
	if err != nil {
		t.Fatal(err)
	}
	ts := httptest.NewServer(s.Handler())
	defer ts.Close()
	var r struct {
		State  State
		Report map[string]interface{}
	}
	if code := call(t, ts, "POST", "/api/kialo/import", graph, &r); code != 200 {
		t.Fatalf("import: %d", code)
	}
	if r.State.Statements["claim_9_2"] == nil || r.State.Statements["claim_9_3"] == nil || len(r.State.Arguments) != 2 || r.Report["keys"] != "claim" {
		t.Fatalf("imported: %d arguments, report %v", len(r.State.Arguments), r.Report)
	}
	var pro string
	for id, a := range r.State.Arguments {
		if len(a.Premises) == 1 && a.Premises[0] == "claim_9_2" {
			pro = id
		}
	}
	post(t, ts, "/api/games/"+r.State.ID+"/move", map[string]interface{}{"action": map[string]interface{}{"type": "abstain"}}) // Pro: the thesis is In
	mr := post(t, ts, "/api/games/"+r.State.ID+"/move", map[string]interface{}{"action": map[string]interface{}{"type": "question",
		"answers_cq_id": nascq.CQPremiseAcceptable, "target_arg_id": pro, "target_premise_id": "claim_9_2"}})
	if mr.Result["accepted"] != true {
		t.Fatalf("question on claim 9.2: %+v", mr.Result)
	}
	var exp map[string]interface{}
	call(t, ts, "GET", "/api/games/"+r.State.ID+"/export", nil, &exp)
	b, _ := json.Marshal(exp)
	var st State
	if code := call(t, ts, "POST", "/api/load", string(b), &st); code != 200 || len(st.Log) != 2 || st.Statements["claim_9_3"] == nil {
		t.Fatalf("load: %d, %d moves", code, len(st.Log))
	}
	delete(exp["import"].(map[string]interface{}), "keys")
	exp["history"] = []interface{}{} // its moves would name the merged statement
	b, _ = json.Marshal(exp)
	var old State
	if code := call(t, ts, "POST", "/api/load", string(b), &old); code != 200 {
		t.Fatalf("load an old export: %d", code)
	}
	texts := 0
	for id := range old.Statements {
		if strings.HasPrefix(id, "text_") {
			texts++
		}
		if strings.HasPrefix(id, "claim_") {
			t.Fatalf("an old export rebuilt with %s", id)
		}
	}
	if texts != 2 { // "Yes." and the one "Because." of both claims
		t.Fatalf("%d text statements in the old export", texts)
	}
}

// A request that changes a game must be a JSON POST, which another web page
// cannot send to this server without a preflight it never grants.
func TestCrossSiteRequestsRefused(t *testing.T) {
	ts := newTestServer(t)
	var st State
	call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "classic", Seats: []Seat{{Name: "Bot", Kind: "greedy"}, {Name: "Ann", Kind: "human"}}, Seed: 1}, &st)
	if code := call(t, ts, "GET", "/api/games/"+st.ID+"/ai", nil, nil); code != http.StatusMethodNotAllowed {
		t.Fatalf("GET /ai: %d", code)
	}
	for _, path := range []string{"/api/games", "/api/games/" + st.ID + "/ai", "/api/games/" + st.ID + "/move", "/api/kialo/import"} {
		resp, err := http.Post(ts.URL+path, "text/plain", strings.NewReader(`{}`))
		if err != nil {
			t.Fatal(err)
		}
		resp.Body.Close()
		if resp.StatusCode != http.StatusUnsupportedMediaType {
			t.Fatalf("text/plain POST %s: %d", path, resp.StatusCode)
		}
	}
	var after State
	call(t, ts, "GET", "/api/games/"+st.ID, nil, &after)
	if len(after.Log) != 0 {
		t.Fatalf("a refused request changed the game: %+v", after.Log)
	}
}

// A game exported by a tester loads, replays move by move, and ends with the
// labels it had when it was exported.
func TestLoadReplaysAnExport(t *testing.T) {
	_, ts := newPrevServer(t) // recorded before the switch of step C5.2
	b, err := os.ReadFile("testdata/user-game-4.json")
	if err != nil {
		t.Fatal(err)
	}
	var exp struct {
		State State `json:"state"`
	}
	if err := json.Unmarshal(b, &exp); err != nil {
		t.Fatal(err)
	}
	var st State
	if code := call(t, ts, "POST", "/api/load", string(b), &st); code != 200 {
		t.Fatalf("load: %d", code)
	}
	if len(st.Log) != len(exp.State.Log) || st.Round != exp.State.Round || st.Active != exp.State.Active {
		t.Fatalf("replayed %d moves to round %d (%s to move), exported %d to round %d (%s)",
			len(st.Log), st.Round, st.Active, len(exp.State.Log), exp.State.Round, exp.State.Active)
	}
	// The game was recorded when the game's expert opinion was Wyner's
	// credible_source; it is walton.yml's expert_opinion since 2026-10-13,
	// so the statements only that scheme made are not replayed (they were
	// unargued premises and exceptions; no label depends on them).
	retired := map[string]bool{"credible_source": true, "biased": true, "dishonest": true, "other_credible_sources_disagree": true}
	for id, s := range exp.State.Statements {
		got := st.Statements[id]
		if pred, _, _ := strings.Cut(strings.TrimPrefix(id, "¬"), "("); got == nil && retired[pred] {
			continue
		}
		if got == nil || got.Label != s.Label {
			t.Errorf("%s: replayed %+v, exported %s", id, got, s.Label)
		}
	}
	for i, p := range exp.State.Players {
		if st.Players[i].Score != p.Score {
			t.Errorf("%s scores %v, exported %v", p.ID, st.Players[i].Score, p.Score)
		}
	}
	// The replayed game exports what it needs to be loaded again.
	var again map[string]interface{}
	call(t, ts, "GET", "/api/games/"+st.ID+"/export", nil, &again)
	if again["request"] == nil || again["build"] == nil || again["format"] != "wag-export/2" {
		t.Fatalf("export lacks request, build or format: %v %v %v", again["request"], again["build"], again["format"])
	}
	// The export names no scheme data (it predates 13 October 2026), so the
	// game stays a legacy record: replayed with this data, not taken for a
	// game played with it, in its state, its export and a load of that.
	here := prevData(t).Hash()
	if st.Legacy == nil || st.Legacy.ReplayedWith != here {
		t.Fatalf("legacy: %+v, want replayed with %s", st.Legacy, here)
	}
	if again["data_sha256"] != "" || again["legacy_replayed_with_data_sha256"] != here {
		t.Fatalf("export: data_sha256 %v, legacy %v", again["data_sha256"], again["legacy_replayed_with_data_sha256"])
	}
	b, err = json.Marshal(again)
	if err != nil {
		t.Fatal(err)
	}
	var st2 State
	if code := call(t, ts, "POST", "/api/load", string(b), &st2); code != 200 || st2.Legacy == nil || st2.Legacy.ReplayedWith != here {
		t.Fatalf("loaded again: %d, legacy %+v", code, st2.Legacy)
	}
}

// A game played with this server's data, as its export names, is not a
// legacy record.
func TestLoadOfACurrentExportIsNotLegacy(t *testing.T) {
	s, ts := newTestServerWith(t)
	e := reviewExport(t, s, NewGameRequest{Mode: "classic", Seats: []Seat{{Name: "Ann", Kind: "human"}, {Name: "Bob", Kind: "human"}}})
	if e.DataHash != s.data.Hash() {
		t.Fatalf("the fixture names data %q, not this server's %q", e.DataHash, s.data.Hash())
	}
	code, st := loadHTTP(t, ts, e, "")
	if code != 200 || st["legacy"] != nil {
		t.Fatalf("load: %d, legacy %v", code, st["legacy"])
	}
	var ex map[string]any
	if code := call(t, ts, "GET", "/api/games/"+st["id"].(string)+"/export", nil, &ex); code != 200 ||
		ex["data_sha256"] != s.data.Hash() || ex["legacy_replayed_with_data_sha256"] != nil {
		t.Fatalf("export: %d, data_sha256 %v, legacy %v", code, ex["data_sha256"], ex["legacy_replayed_with_data_sha256"])
	}
}

// Notes attach to a game and come back in its export.
func TestNotes(t *testing.T) {
	ts := newTestServer(t)
	var st State
	call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "classic", Seats: []Seat{{Name: "Ann", Kind: "human"}, {Name: "Bob", Kind: "human"}}}, &st)
	if code := call(t, ts, "POST", "/api/games/"+st.ID+"/note", map[string]string{"target": "move:1", "kind": "confusing", "text": "What does this mean?", "by": "Ann"}, nil); code != 200 {
		t.Fatalf("note: %d", code)
	}
	if code := call(t, ts, "POST", "/api/games/"+st.ID+"/note", map[string]string{"kind": "bogus", "text": "x"}, nil); code != 400 {
		t.Fatalf("bad note kind: %d", code)
	}
	var exp struct {
		Notes []Note `json:"notes"`
	}
	call(t, ts, "GET", "/api/games/"+st.ID+"/export", nil, &exp)
	if len(exp.Notes) != 1 || exp.Notes[0].Kind != "confusing" || exp.Notes[0].Target != "move:1" {
		t.Fatalf("notes: %+v", exp.Notes)
	}
}

// A context preset weighs the schemes as its audience would.
func TestContext(t *testing.T) {
	ts := newTestServer(t)
	var meta struct {
		Contexts []struct{ ID string } `json:"contexts"`
	}
	call(t, ts, "GET", "/api/meta", nil, &meta)
	if len(meta.Contexts) < 4 {
		t.Fatalf("contexts: %+v", meta.Contexts)
	}
	var st State
	call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "classic", Context: "scientific", Standard: "CCE",
		Seats: []Seat{{Name: "Ann", Kind: "human"}, {Name: "Bob", Kind: "human"}}}, &st)
	if st.Config.Context != "scientific" {
		t.Fatalf("config: %+v", st.Config)
	}
	mr := post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": nascq.ProposedAction{Type: "support", SchemeID: "AS:analogy",
		VariableBindings: map[string]string{"C1": "Denmark's fat tax", "C2": "a food tax here", "P1": "Denmark's fat tax changed diets",
			"P2": "a food tax here would change diets"}}})
	if a := mr.State.Arguments["a1"]; a == nil || a.BaseWeight != 0.45 {
		t.Fatalf("an analogy in a scientific inquiry: %+v", a)
	}
	if code := call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "classic", Context: "nonsense"}, nil); code != http.StatusBadRequest {
		t.Fatalf("unknown context: %d", code)
	}
}

// A game can set its own scheme weights on top of a context's; weights for
// unknown schemes, or out of (0, 1], are refused; when the game ends, the
// state says how the claim would stand under each preset's weights.
func TestCustomWeights(t *testing.T) {
	ts := newTestServer(t)
	var st State
	call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "debate", Context: "policy", Seats: []Seat{{Name: "Ann", Kind: "human"}, {Name: "Bob", Kind: "human"}},
		Weights: map[string]float64{"AS:sign": 0.9}}, &st)
	if st.Config.Weights["AS:sign"] != 0.9 || st.Config.Weights["AS:practical_reasoning"] != 0.7 {
		t.Fatalf("weights: %v", st.Config.Weights)
	}
	for _, w := range []map[string]float64{{"AS:nope": 0.5}, {"AS:sign": 1.5}, {"AS:sign": 0}} {
		if code := call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "debate", Weights: w}, nil); code != http.StatusBadRequest {
			t.Errorf("weights %v: %d", w, code)
		}
	}
	mr := post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": map[string]interface{}{"type": "support", "scheme_id": "AS:consequences",
		"variable_bindings": map[string]string{"A": "tax meat", "G": "cleaner rivers"}, "declare": []map[string]string{{"id": "tax meat", "actor": "decider"}}}})
	if mr.Result["accepted"] != true {
		t.Fatalf("opening: %+v", mr.Result)
	}
	mr = post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": map[string]interface{}{"type": "resign"}})
	if !mr.State.Over || len(mr.State.Verdicts) < 2 || mr.State.Verdicts[0].Context != "this game" {
		t.Fatalf("verdicts: %+v", mr.State.Verdicts)
	}
}

// A game in which a free-text bridge let a move through (recorded on custom
// data before 2026-11-22) stops at that move with a reason that names the
// bridge, and does not send the user to --data, which cannot help (D075).
func TestLoadBridgedGameSaysWhy(t *testing.T) {
	_, ts := newPrevServer(t) // recorded before the switch of step C5.2
	b, err := os.ReadFile(filepath.Join("testdata", "bridged-game.json"))
	if err != nil {
		t.Fatal(err)
	}
	var out map[string]interface{}
	code := call(t, ts, "POST", "/api/load", string(b), &out)
	msg, _ := out["error"].(string)
	if code != http.StatusBadRequest || !strings.Contains(msg, "move 2 (Bob)") || !strings.Contains(msg, "free-text bridge") ||
		!strings.Contains(msg, "a good consequence of another action shows it achieves the goal") || strings.Contains(msg, "--data") {
		t.Fatalf("load: %d %q", code, msg)
	}
}
