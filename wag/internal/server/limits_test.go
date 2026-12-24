package server

import (
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"github.com/yourorg/wag/data"

	"github.com/carneades/carneades-4/src/engine/terms"
)

// The review of 13 December 2026: what a request may carry (ADV-1, ADV-3),
// claims that read as one thing and are another (B4, B5), and the graph an
// imported game is rebuilt on (ADV-4).

func newGameCode(t *testing.T, ts *httptest.Server, claim string) (int, string) {
	t.Helper()
	b, _ := json.Marshal(map[string]any{"mode": "debate", "claim": claim, "allow_other": true,
		"seats": []map[string]string{{"name": "A", "kind": "human"}, {"name": "B", "kind": "human"}}})
	resp, err := http.Post(ts.URL+"/api/games", "application/json", strings.NewReader(string(b)))
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	out, _ := io.ReadAll(resp.Body)
	return resp.StatusCode, string(out)
}

// A term nested a few thousand levels deep took the board seconds to minutes
// to render, with the server's lock held: 1,600 levels, 4.8 KB, six seconds
// for the request and for every read of the game after it. It is refused at
// once wherever it could enter.
func TestADeeplyNestedStatementIsRefusedAtOnce(t *testing.T) {
	ts := newTestServer(t)
	defer ts.Close()
	deep := strings.Repeat("f(", 1600) + "x" + strings.Repeat(")", 1600)
	start := time.Now()
	if code, body := newGameCode(t, ts, deep); code != 400 || !strings.Contains(body, "nested 1600 levels deep") {
		t.Fatalf("a claim nested 1600 deep: HTTP %d %s", code, body)
	}
	var st State
	do(t, ts, "POST", "/api/games", map[string]any{"mode": "debate", "claim": "should_be_performed(x)", "allow_other": true,
		"seats": []map[string]string{{"name": "A", "kind": "human"}, {"name": "B", "kind": "human"}}}, &st)
	// As a move's asserted statement, bare or in a pasted reply, and in a preview.
	assert := map[string]any{"type": "assert", "statement": deep, "polarity": "for", "target_stmt_id": "s1"}
	var e struct{ Error string }
	if code := do(t, ts, "POST", "/api/games/"+st.ID+"/move", map[string]any{"action": assert}, &e); code != 400 || !strings.Contains(e.Error, "nested") {
		t.Errorf("as a move: HTTP %d %q", code, e.Error)
	}
	// A reply names no statement to assert (the text protocol has no assert
	// move: its "statement" is the statement a move is about), so a reply
	// can carry such a term only as that statement.
	e.Error = ""
	reply, _ := json.Marshal(map[string]any{"action": map[string]any{"type": "attack", "scheme_id": "AS:other", "target_stmt_id": deep,
		"variable_bindings": map[string]string{"P1": "p"}}})
	if code := do(t, ts, "POST", "/api/games/"+st.ID+"/reply", map[string]string{"reply": "My move.\n" + string(reply)}, &e); code != 400 || !strings.Contains(e.Error, "nested") {
		t.Errorf("in a reply: HTTP %d %q", code, e.Error)
	}
	var p Preview
	if code := do(t, ts, "POST", "/api/games/"+st.ID+"/preview", map[string]any{"action": assert}, &p); code != 200 || p.OK || !strings.Contains(p.Error, "nested") {
		t.Errorf("in a preview: HTTP %d %+v", code, p)
	}
	if d := time.Since(start); d > 3*time.Second {
		t.Errorf("the refusals took %v", d)
	}
	var after State
	do(t, ts, "GET", "/api/games/"+st.ID, nil, &after)
	if len(after.Log) != 0 {
		t.Errorf("a refused request changed the game: %d moves", len(after.Log))
	}
	// What players write is far below the limits.
	if code, body := newGameCode(t, ts, "asserts(the_who, not(possible(should_be_performed(tax_meat))))"); code != 200 {
		t.Errorf("a formula nested four deep: HTTP %d %s", code, body)
	}
}

// The nesting limit counts every level of a term the reader builds, not only
// parentheses (the review of 24 December 2026, CODE-8): a claim 3,999 lists
// deep (7,999 characters) was accepted, and each read of its board took
// 78 ms; one of 3,999 prefix operators took a new game more than a minute,
// and one of 2,666 chained operators four seconds, as long for each read of
// the board, and 28 seconds for an assertion of it. Each is refused at once,
// as a claim and as a move's statement.
func TestANestedListOrOperatorChainIsRefusedAtOnce(t *testing.T) {
	ts := newTestServer(t)
	defer ts.Close()
	var st State
	do(t, ts, "POST", "/api/games", map[string]any{"mode": "debate", "claim": "should_be_performed(x)", "allow_other": true,
		"seats": []map[string]string{{"name": "A", "kind": "human"}, {"name": "B", "kind": "human"}}}, &st)
	start := time.Now()
	for name, deep := range map[string]string{
		"lists 3999 deep":           strings.Repeat("[", 3999) + "p" + strings.Repeat("]", 3999),
		"3999 prefix operators":     strings.Repeat("^", 3999) + "p",
		"1999 alternating prefixes": strings.Repeat("!¬", 1999) + "p",
		"2666 chained operators":    strings.Repeat("p-", 2666) + "p",
		"1500 chained or":           strings.Repeat("p or ", 1500) + "p",
		"lists in parentheses":      strings.Repeat("f([", 20) + "p" + strings.Repeat("])", 20),
	} {
		// Checked first on its own: a statement the limit lets through would
		// hold the server for minutes.
		if err := checkStatement("the statement", deep); err == nil || !strings.Contains(err.Error(), "levels deep") {
			t.Errorf("%s: checkStatement says %v", name, err)
			continue
		}
		if code, body := newGameCode(t, ts, deep); code != 400 || !strings.Contains(body, "levels deep") {
			t.Errorf("%s as a claim: HTTP %d %.200s", name, code, body)
		}
		var e struct{ Error string }
		assert := map[string]any{"type": "assert", "statement": deep, "polarity": "for", "target_stmt_id": "should_be_performed(x)"}
		if code := do(t, ts, "POST", "/api/games/"+st.ID+"/move", map[string]any{"action": assert}, &e); code != 400 || !strings.Contains(e.Error, "levels deep") {
			t.Errorf("%s as an assertion: HTTP %d %.200q", name, code, e.Error)
		}
	}
	if d := time.Since(start); d > 3*time.Second {
		t.Errorf("the refusals took %v", d)
	}
}

// termDepth is how deep a term the reader built goes: one level for each
// compound and each list.
func termDepth(t terms.Term) int {
	d := 0
	switch x := t.(type) {
	case terms.Compound:
		for _, a := range x.Args {
			d = max(d, termDepth(a))
		}
		return d + 1
	case terms.List:
		for _, a := range x {
			d = max(d, termDepth(a))
		}
		return d + 1
	}
	return 0
}

// nesting counts the levels of the term the reader would build, never fewer
// (the review of 24 December 2026, CODE-8), on the reader's tokens: text in a
// string, a character or a comment holds no term, and a comma ends an
// argument's chain of operators.
func TestNestingCountsTheLevelsTheReaderBuilds(t *testing.T) {
	for s, want := range map[string]int{
		"should_be_performed(tax_meat)":                                  1,
		"¬should_be_performed(tax_meat)":                                 2,
		"asserts(the_who, not(possible(should_be_performed(tax_meat))))": 4,
		"[[[p]]]":             3,
		"^^^p":                3,
		"p-p-p":               2,
		"p or q or r":         2,
		"f(-p)":               2,
		"f(¬a, ¬b, ¬c, ¬d)":   2,
		`f("((((", '[[[', p)`: 1,
		"p // ((((((((":       0,
		"https://example.org/search?q=a+b+c+d+e+f+g+h+i+j+k+l+m+n+o+p+q+r+s+t+u+v+w+x+y+z+a+b+c+d+e+f+g+h": 0,
		"The city should build bike lanes.":        0,
		"Governments should tax meat (and dairy).": 1,
	} {
		if got := nesting(s); got != want {
			t.Errorf("nesting(%q) = %d, want %d", s, got, want)
		}
	}
	// What the reader reads is no deeper than nesting counts.
	for _, s := range []string{
		strings.Repeat("f(", 40) + "x" + strings.Repeat(")", 40),
		strings.Repeat("[", 40) + "p" + strings.Repeat("]", 40),
		strings.Repeat("^", 40) + "p",
		strings.Repeat("¬", 40) + "p",
		strings.Repeat("!¬", 20) + "p",
		strings.Repeat("p-", 40) + "p",
		strings.Repeat("p or ", 40) + "p",
		strings.Repeat("p div ", 40) + "p",
		strings.Repeat("f([-", 20) + "p" + strings.Repeat("])", 20),
		strings.Repeat("g(a, ", 20) + strings.Repeat("b*", 20) + "c" + strings.Repeat(")", 20),
		"a*b+c/d-e%f&&g||h",
		"x < y && -z >= 2.5",
		"asserts(w, ¬not(not(p)))",
		"f(a-b-c, g(h-i), [j, -k, ¬l])",
	} {
		term, ok := terms.ReadString(s)
		if !ok {
			t.Fatalf("fixture: the reader does not read %q", s)
		}
		if d, n := termDepth(term), nesting(s); n < d {
			t.Errorf("nesting(%.60q) = %d, but the reader builds a term %d deep", s, n, d)
		}
	}
}

// A 5 MB part of a move was accepted and came back as a 204 MB state on
// every read. A part, a statement and a move's own words have limits.
func TestAnOversizedMoveIsRefused(t *testing.T) {
	ts := newTestServer(t)
	defer ts.Close()
	var st State
	do(t, ts, "POST", "/api/games", map[string]any{"mode": "debate", "claim": "should_be_performed(x)", "allow_other": true,
		"seats": []map[string]string{{"name": "A", "kind": "human"}, {"name": "B", "kind": "human"}}}, &st)
	var e struct{ Error string }
	for name, action := range map[string]map[string]any{
		"a part":   {"type": "support", "scheme_id": "AS:other", "variable_bindings": map[string]string{"P1": strings.Repeat("a", maxStatementChars+1), "C": "c"}},
		"the text": {"type": "support", "scheme_id": "AS:other", "variable_bindings": map[string]string{"P1": "p", "C": "c"}, "text": strings.Repeat("a", maxTextChars+1)},
		"a source": {"type": "support", "scheme_id": "AS:other", "variable_bindings": map[string]string{"P1": "p", "C": "c"}, "evidence": []string{strings.Repeat("a", maxStatementChars+1)}},
	} {
		if code := do(t, ts, "POST", "/api/games/"+st.ID+"/move", map[string]any{"action": action}, &e); code != 400 || !strings.Contains(e.Error, "at most") {
			t.Errorf("%s over its limit: HTTP %d %q", name, code, e.Error)
		}
	}
	// At the limit, it is played.
	var mr moveReply
	if code := do(t, ts, "POST", "/api/games/"+st.ID+"/move", map[string]any{"action": map[string]any{"type": "support", "scheme_id": "AS:other",
		"variable_bindings": map[string]string{"P1": strings.Repeat("a", maxStatementChars), "C": "c"}, "text": strings.Repeat("b", maxTextChars)}}, &mr); code != 200 || mr.Result["accepted"] != true {
		t.Errorf("a move at the limits: HTTP %d %+v", code, mr.Result)
	}
	if code, body := newGameCode(t, ts, strings.Repeat("a", maxStatementChars+1)); code != 400 || !strings.Contains(body, "at most") {
		t.Errorf("a claim over the limit: HTTP %d %s", code, body)
	}
}

// A new game's claim that starts as a formula must read as one, and its
// negation is written ¬p. Until 13 December 2026 a formula with a
// parenthesis left open became a statement of free text with no warning, and
// not(p) was shown on the board as p's negation while the game held it for a
// statement of its own, which no scheme concludes: in both, no argument from
// consequences or practical reasoning could ever bear on the claim. Since
// D185 the engine keys not(p) as ¬p; the claim is asked for in that
// spelling, the one the game reads a recommendation in
// (TestANotClaimIsAdvisedItsBoardKey).
func TestANewGamesClaimReadsAsItIsShown(t *testing.T) {
	ts := newTestServer(t)
	defer ts.Close()
	for claim, want := range map[string]string{
		"causes(heavy_social_media_use,":              "does not read as one",
		"causes(a,b))":                                "does not read as one",
		"causes(heavy social media use, anxiety)":     "does not read as one",
		"not(should_be_performed(tax_meat))":          "write the claim as ¬should_be_performed(tax_meat),",
		"not(not(should_be_performed(tax_meat)))":     "write the claim as should_be_performed(tax_meat),",
		"should_be_performed(tax_meat) and good(tax)": "does not read as one",
	} {
		if code, body := newGameCode(t, ts, claim); code != 400 || !strings.Contains(body, want) {
			t.Errorf("claim %q: HTTP %d %s; want 400 with %q", claim, code, body, want)
		}
	}
	for _, claim := range []string{
		"should_be_performed(tax_meat)",
		"should_be_performed(tax meat)", // the action's words: read as its id (the profile)
		"¬should_be_performed(tax_meat)",
		"¬ should_be_performed(tax_meat)",
		"causes(heavy_social_media_use, anxiety_in_teenagers)",
		"Governments should put a tax on meat.",
		"Governments should tax meat (and dairy).",
		"Is Wikipedia (the English one) reliable?",
		"Should(n't) we tax meat?", // a sentence: it does not end as a formula does
	} {
		if code, body := newGameCode(t, ts, claim); code != 200 {
			t.Errorf("claim %q: HTTP %d %s", claim, code, body)
		}
	}
}

// A claim written with not(...) is refused with the advice to write it as
// the board keys it (D185: not(p) is ¬p, and two negations cancel), and that
// advice is a claim the server takes. Until the review of 24 December 2026
// (CODE-4) the refusal said not(...) was a statement of its own and advised
// ¬ of the term inside: for ¬not(p), whose key is p, it advised ¬p, the
// opposite claim, and for not(not(p)) it advised ¬not(p), which it refused
// too.
func TestANotClaimIsAdvisedItsBoardKey(t *testing.T) {
	const p = "should_be_performed(tax_meat)"
	for claim, key := range map[string]string{
		"not(" + p + ")":             "¬" + p,
		"¬not(" + p + ")":            p,
		"not(not(" + p + "))":        p,
		"not(¬" + p + ")":            p,
		"¬ ¬not(" + p + ")":          "¬" + p,
		"not(causes(a,b))":           "¬causes(a,b)",
		"¬not(asserts(w,¬p))":        "asserts(w,not(p))",
		"not(not(not(causes(a,b))))": "¬causes(a,b)",
	} {
		t.Run(claim, func(t *testing.T) {
			if k, ok := terms.ReadFormula(claim); !ok || k.String() != key {
				t.Fatalf("fixture: the board keys %s as %v (read: %v), not %s", claim, k, ok, key)
			}
			err := checkNewClaim(claim)
			if err == nil || !strings.HasPrefix(err.Error(), "write the claim as "+key+", ") {
				t.Fatalf("checkNewClaim(%q) = %v; want the advice to write it as %s", claim, err, key)
			}
			if err := checkNewClaim(key); err != nil {
				t.Errorf("the advised claim %s is refused: %v", key, err)
			}
		})
	}
}

// An export from elsewhere is read like any other input: one that carries a
// deeply nested claim or an oversized move is refused, not rendered.
func TestAnExportsTextsAreChecked(t *testing.T) {
	ts := newTestServer(t)
	defer ts.Close()
	var st State
	do(t, ts, "POST", "/api/games", map[string]any{"mode": "debate", "claim": "should_be_performed(x)", "allow_other": true,
		"seats": []map[string]string{{"name": "A", "kind": "human"}, {"name": "B", "kind": "human"}}}, &st)
	var mr moveReply
	do(t, ts, "POST", "/api/games/"+st.ID+"/move", map[string]any{"action": map[string]any{"type": "support", "scheme_id": "AS:other",
		"variable_bindings": map[string]string{"P1": "p", "C": "c"}}}, &mr)
	var export map[string]any
	do(t, ts, "GET", "/api/games/"+st.ID+"/export", nil, &export)
	var loaded State
	if code := do(t, ts, "POST", "/api/load", export, &loaded); code != 200 {
		t.Fatalf("the export as it is: HTTP %d", code)
	}
	deep := strings.Repeat("f(", 1600) + "x" + strings.Repeat(")", 1600)
	export["request"].(map[string]any)["claim"] = deep
	var e struct{ Error string }
	start := time.Now()
	if code := do(t, ts, "POST", "/api/load", export, &e); code == 200 || !strings.Contains(e.Error, "nested") {
		t.Errorf("an export with a nested claim: HTTP %d %q", code, e.Error)
	}
	export["request"].(map[string]any)["claim"] = "should_be_performed(x)"
	export["history"].([]any)[0].(map[string]any)["Action"].(map[string]any)["variable_bindings"].(map[string]any)["P1"] = strings.Repeat("a", maxStatementChars+1)
	if code := do(t, ts, "POST", "/api/load", export, &e); code == 200 || !strings.Contains(e.Error, "move 1 of the export") {
		t.Errorf("an export with an oversized move: HTTP %d %q", code, e.Error)
	}
	if d := time.Since(start); d > 3*time.Second {
		t.Errorf("the refusals took %v", d)
	}
}

// An imported discussion's export names the graph it was imported from, and
// is rebuilt only on that graph. Until 13 December 2026 a game imported from
// an uploaded graph.json was rebuilt, on load, on whatever the server's
// folder held under the same id: a four-claim upload with the id 13292 came
// back as the 117-statement discussion of that number.
func TestAnImportIsRebuiltOnItsOwnGraph(t *testing.T) {
	graph := func(pro string) string {
		return `{"id": "7", "displayTitle": "T", "thesis_claim_id": "7.1",
		 "claims": {"7.1": {"id": "7.1", "text": "Cities should ban cars."}, "7.2": {"id": "7.2", "text": "` + pro + `"}},
		 "edges": [{"location_id": "7.20", "from_claim_id": "7.1", "to_claim_id": "7.2", "relation": "support", "active": true}]}`
	}
	dir := t.TempDir()
	os.MkdirAll(filepath.Join(dir, "7"), 0o755)
	local := filepath.Join(dir, "7", "graph.json")
	os.WriteFile(local, []byte(graph("The folder's own pro.")), 0o644)
	s, err := New(Data{YAML: data.CoreYAML, Schemes: data.SchemesJSON, CQs: data.CQsJSON, Edges: data.EdgesJSON, Contexts: data.ContextsJSON}, dir)
	if err != nil {
		t.Fatal(err)
	}
	ts := httptest.NewServer(s.Handler())
	defer ts.Close()
	// An uploaded graph with the same id and other claims.
	uploaded := graph("The uploaded pro.")
	resp, err := http.Post(ts.URL+"/api/kialo/import", "application/json", strings.NewReader(uploaded))
	if err != nil {
		t.Fatal(err)
	}
	var imp struct {
		State  State
		Report struct {
			GraphSHA256 string `json:"graph_sha256"`
		}
	}
	json.NewDecoder(resp.Body).Decode(&imp)
	resp.Body.Close()
	if imp.Report.GraphSHA256 != graphHash([]byte(uploaded)) {
		t.Fatalf("the import's report names graph %q", imp.Report.GraphSHA256)
	}
	var export map[string]any
	do(t, ts, "GET", "/api/games/"+imp.State.ID+"/export", nil, &export)
	var e struct{ Error string }
	if code := do(t, ts, "POST", "/api/load", export, &e); code == 200 || !strings.Contains(e.Error, "the one in --kialo-dir") {
		t.Fatalf("loaded on another graph: HTTP %d %q", code, e.Error)
	}
	// With the graph it was imported from in the folder, it loads, as itself.
	os.WriteFile(local, []byte(uploaded), 0o644)
	var loaded State
	if code := do(t, ts, "POST", "/api/load", export, &loaded); code != 200 {
		t.Fatalf("loaded on its own graph: HTTP %d", code)
	}
	found := false
	for _, st := range loaded.Statements {
		found = found || strings.Contains(st.Text, "The uploaded pro")
	}
	if !found {
		t.Errorf("the loaded game lacks the uploaded graph's claim")
	}
	// An export made before the hash was recorded loads as before.
	delete(export["import"].(map[string]any), "graph_sha256")
	os.WriteFile(local, []byte(graph("The folder's own pro.")), 0o644)
	if code := do(t, ts, "POST", "/api/load", export, &loaded); code != 200 {
		t.Errorf("an export without a graph hash: HTTP %d", code)
	}
}
