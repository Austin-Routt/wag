package server

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net/http/httptest"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"testing"

	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/game"
)

// newExtendedServer serves the data the program ships, the extended schemes
// included (ReadData("")).
func newExtendedServer(t *testing.T) (*Server, string) {
	t.Helper()
	d, err := ReadData("")
	if err != nil {
		t.Fatal(err)
	}
	if !d.HasExtended() {
		t.Fatal("the built-in data has no extended schemes")
	}
	s, err := New(d, "")
	if err != nil {
		t.Fatal(err)
	}
	return s, ""
}

// newHandlerServer serves s's handler for a test.
func newHandlerServer(t *testing.T, s *Server) *httptest.Server {
	t.Helper()
	ts := httptest.NewServer(s.Handler())
	t.Cleanup(ts.Close)
	return ts
}

// extendedRequest is a debate as the replay makes it (to_wag.py): no
// concession on a pass, no round limit.
func extendedRequest(extended bool) NewGameRequest {
	no, zero := false, 0
	return NewGameRequest{Mode: "debate", Seats: []Seat{{Name: "Pro", Kind: "human"}, {Name: "Con", Kind: "human"}},
		AllowOther: true, Claim: "will_occur(price_rise)", Extended: extended, ConcedeOnPass: &no, MaxRounds: &zero}
}

// A game made with "extended" plays the walton.yml schemes the base data
// does not (docs/game-rules.md §9), each with its scheme's formulas and its
// critical questions: an argument from cause to effect has walton.yml's
// premises and exception, its own questions at its causal premise, and a
// provisional question, typed as an assumption by default, puts it out of
// force when asked alone. A game made without it refuses the scheme (S1), as
// before; and the meta lists the extended schemes, each marked, and not as
// optional, so the replay maps their walton.yml ids (to_wag.py's game_schemes).
func TestAnExtendedGamePlaysTheExtendedSchemes(t *testing.T) {
	s, _ := newExtendedServer(t)
	ts := newHandlerServer(t, s)
	var st State
	if code := call(t, ts, "POST", "/api/games", extendedRequest(true), &st); code != 200 || !st.Config.Extended {
		t.Fatalf("new extended game: %d %+v", code, st.Config)
	}
	move := func(gid string, a map[string]interface{}) moveReply {
		return post(t, ts, "/api/games/"+gid+"/move", map[string]interface{}{"action": a})
	}
	r := move(st.ID, map[string]interface{}{"type": "support", "target_stmt_id": "will_occur(price_rise)", "scheme_id": "AS:cause_to_effect",
		"variable_bindings": map[string]string{"E1": "tax", "E2": "price rise"}})
	if r.Result["accepted"] != true {
		t.Fatalf("AS:cause_to_effect refused: %v", r.Result)
	}
	a := r.State.Arguments["a1"]
	if a == nil || a.Scheme != "AS:cause_to_effect" || strings.Join(a.Premises, " ") != "has_occurred(tax) causes(tax,price_rise)" ||
		strings.Join(a.Exceptions, " ") != "interference(tax,price_rise)" {
		t.Fatalf("a1: %+v", a)
	}
	if got := r.State.Statements["will_occur(price_rise)"].Label; got != "in" {
		t.Fatalf("the claim is %s", got)
	}
	var opts []map[string]interface{}
	call(t, ts, "GET", "/api/games/"+st.ID+"/moves?target=a1", nil, &opts)
	asked := map[string]string{}
	for _, o := range opts {
		if o["question"] == true {
			asked[o["cq"].(string)], _ = o["stmt"].(string)
		}
	}
	for cq, stmt := range map[string]string{"CQ:cause_to_effect:28.CQ1": "causes(tax,price_rise)", "CQ:cause_to_effect:28.CQ2": "causes(tax,price_rise)",
		"CQ:premise_acceptable": "has_occurred(tax)"} {
		if asked[cq] != stmt {
			t.Errorf("%s asked at %q, want %q (asked: %v)", cq, asked[cq], stmt, asked)
		}
	}
	// A question of a kind the game does not type keeps walton.yml's typing,
	// an exception, provisionally (the review of 11 December, finding 10):
	// asked alone, it is refused (Q1); argued, with Other, the argument is
	// out of force.
	move(st.ID, map[string]interface{}{"type": "abstain"}) // Con to move
	r = move(st.ID, map[string]interface{}{"type": "support", "scheme_id": "AS:negative_consequences_prudential",
		"variable_bindings": map[string]string{"X": "tax meat", "C": "a health crisis"}})
	if r.Result["accepted"] != true {
		// The default profile has no action "tax meat": declare it.
		r = move(st.ID, map[string]interface{}{"type": "support", "scheme_id": "AS:negative_consequences_prudential",
			"variable_bindings": map[string]string{"X": "tax meat", "C": "a health crisis"},
			"declare":           []map[string]string{{"id": "tax_meat", "actor": "decider"}}})
	}
	if r.Result["accepted"] != true {
		t.Fatalf("AS:negative_consequences_prudential refused: %v", r.Result)
	}
	arg := r.Result["arg_ids"].([]interface{})[0].(string)
	concl := r.State.Arguments[arg].Conclusion
	if r.State.Statements[concl].Label != "in" {
		t.Fatalf("%s is %s before the question", concl, r.State.Statements[concl].Label)
	}
	const fails = "CQ:negative_consequences_prudential:walton.fails_to_avert"
	r = move(st.ID, map[string]interface{}{"type": "question", "target_arg_id": arg, "answers_cq_id": fails})
	if r.Result["accepted"] == true || !strings.HasPrefix(r.Result["error"].(string), "Q1") {
		t.Fatalf("the provisional exception, asked alone: %v", r.Result)
	}
	r = move(st.ID, map[string]interface{}{"type": "attack", "target_arg_id": arg, "answers_cq_id": fails, "scheme_id": "AS:other",
		"variable_bindings": map[string]string{"P1": "the crisis comes whether or not meat is taxed"}})
	if r.Result["accepted"] != true {
		t.Fatalf("the provisional exception, argued: %v", r.Result)
	}
	if got := r.State.Statements[concl].Label; got != "out" {
		t.Errorf("after the exception argued, %s is %s, want out", concl, got)
	}

	// Without "extended" the scheme is unknown, as before.
	var plain State
	call(t, ts, "POST", "/api/games", extendedRequest(false), &plain)
	r = move(plain.ID, map[string]interface{}{"type": "support", "target_stmt_id": "will_occur(price_rise)", "scheme_id": "AS:cause_to_effect",
		"variable_bindings": map[string]string{"E1": "tax", "E2": "price rise"}})
	if r.Result["accepted"] == true || !strings.HasPrefix(r.Result["error"].(string), "S1: unknown scheme") {
		t.Fatalf("a game without the extended schemes: %v", r.Result)
	}

	var meta struct {
		Extended bool `json:"extended"`
		Schemes  []SchemeMeta
	}
	call(t, ts, "GET", "/api/meta", nil, &meta)
	ext := 0
	for _, sm := range meta.Schemes {
		if sm.Extended {
			ext++
			if sm.Optional || sm.Carneades == nil || sm.Carneades.ID != sm.CarneadesID {
				t.Errorf("%s: optional %v, formulas %+v", sm.ID, sm.Optional, sm.Carneades)
			}
		}
	}
	if !meta.Extended || ext < 90 { // 97
		t.Fatalf("meta: extended %v, %d extended schemes", meta.Extended, ext)
	}
}

// A game's fingerprint is that of the data it reads (docs/game-rules.md §9):
// a game without the extended schemes keeps the base data's, the one games
// recorded before them name, so they load as before; a game with them names
// another, which covers their files. The export of an extended game loads
// again on this server, and a server without the extended schemes refuses
// it, saying so.
func TestAnExtendedGameNamesTheDataItReads(t *testing.T) {
	s, _ := newExtendedServer(t)
	ts := newHandlerServer(t, s)
	base := Data{YAML: data.CoreYAML, Schemes: data.SchemesJSON, CQs: data.CQsJSON, Edges: data.EdgesJSON}
	if s.data.For(false).Hash() != base.Hash() || base.Hash() != "a0352a9944190d8b" {
		t.Fatalf("the base data's fingerprint changed: %s, %s", s.data.For(false).Hash(), base.Hash())
	}
	if s.data.For(true).Hash() == base.Hash() {
		t.Fatal("the extended schemes are not in an extended game's fingerprint")
	}
	for _, ext := range []bool{false, true} {
		var st State
		call(t, ts, "POST", "/api/games", extendedRequest(ext), &st)
		post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": map[string]interface{}{"type": "support",
			"target_stmt_id": "will_occur(price_rise)", "scheme_id": "AS:other", "variable_bindings": map[string]string{"P1": "prices follow costs"}}})
		var exp map[string]interface{}
		call(t, ts, "GET", "/api/games/"+st.ID+"/export", nil, &exp)
		if want := s.data.For(ext).Hash(); exp["data_sha256"] != want {
			t.Errorf("extended %v: the export names %v, want %s", ext, exp["data_sha256"], want)
		}
		b, _ := json.Marshal(exp)
		var again State
		if code := call(t, ts, "POST", "/api/load", string(b), &again); code != 200 || len(again.Log) != len(st.Log)+1 || again.Config.Extended != ext {
			t.Errorf("extended %v: loaded again: %d, %d moves, extended %v", ext, code, len(again.Log), again.Config.Extended)
		}
		if ext {
			_, plain := newTestServerWith(t) // the base data alone
			var e map[string]interface{}
			if code := call(t, plain, "POST", "/api/load", string(b), &e); code == 200 || !strings.Contains(e["error"].(string), "extended schemes") {
				t.Errorf("a server without the extended schemes: %d %v", code, e)
			}
		}
	}
	// A record set's pins do not cover the extended schemes.
	cfg := game.DefaultGameConfig()
	cfg.Cooperative, cfg.Extended = true, true
	if err := checkEvidenceGame(cfg, nil); err == nil || !strings.Contains(err.Error(), "extended") {
		t.Errorf("a record set in an extended game: %v", err)
	}
}

// The base data with the extended schemes added lints as the base data does:
// no error (game.LintLoaded: every carneades_id a scheme of the theory, the
// NASCQ variables the Carneades ones, every premise or exception locus a
// formula of its scheme in that role, every template's places its
// predicate's arguments).
func TestTheExtendedDataLints(t *testing.T) {
	d, err := ReadData("")
	if err != nil {
		t.Fatal(err)
	}
	ad, n, err := d.Load(true)
	if err != nil {
		t.Fatal(err)
	}
	for _, i := range game.LintLoaded(ad, n) {
		if i.Error {
			t.Errorf("lint: %s", i)
		}
	}
}

// The extended schemes are current: the sha256 their file records of each
// source generate.py read is that source's now (walton.yml, core.yml, the
// NASCQ files and the extended schemes' catalogue entries). A source that
// changed calls for `python3 -I wag/data/nascq/extended/generate.py`.
func TestTheExtendedSchemesAreCurrent(t *testing.T) {
	var f struct {
		Sources map[string]string `json:"sources"`
		Schemes map[string]struct {
			CarneadesID string `json:"carneades_id"`
		} `json:"schemes"`
	}
	if err := json.Unmarshal(data.ExtendedNASCQ, &f); err != nil {
		t.Fatal(err)
	}
	root := filepath.Join("..", "..", "..")
	const entries = "wag/data/catalogue/schemes/<the extended schemes' entries>"
	for path, want := range f.Sources {
		var got string
		if path == entries {
			// generate.py's digest: each entry's path, a NUL, its bytes, a NUL,
			// in walton.yml's order of the schemes, which the extended file
			// keeps (by carneades_id).
			var ids []string
			for _, s := range f.Schemes {
				ids = append(ids, s.CarneadesID)
			}
			order := waltonOrder(t, root)
			sort.Slice(ids, func(i, j int) bool { return order[ids[i]] < order[ids[j]] })
			h := sha256.New()
			for _, id := range ids {
				p := "wag/data/catalogue/schemes/" + id + ".yml"
				b, err := os.ReadFile(filepath.Join(root, filepath.FromSlash(p)))
				if err != nil {
					t.Fatal(err)
				}
				h.Write([]byte(p + "\x00"))
				h.Write(b)
				h.Write([]byte{0})
			}
			got = hex.EncodeToString(h.Sum(nil))
		} else {
			b, err := os.ReadFile(filepath.Join(root, filepath.FromSlash(path)))
			if err != nil {
				t.Fatal(err)
			}
			sum := sha256.Sum256(b)
			got = hex.EncodeToString(sum[:])
		}
		if got != want {
			t.Errorf("%s changed since the extended schemes were generated: run python3 -I wag/data/nascq/extended/generate.py", path)
		}
	}
	if len(f.Sources) != 6 {
		t.Errorf("%d sources recorded, want 6", len(f.Sources))
	}
}

// waltonOrder is each walton.yml scheme's place in the file.
func waltonOrder(t *testing.T, root string) map[string]int {
	t.Helper()
	b, err := os.ReadFile(filepath.Join(root, "wag", "data", "annotation", "walton.yml"))
	if err != nil {
		t.Fatal(err)
	}
	out := map[string]int{}
	for _, line := range strings.Split(string(b), "\n") {
		if id, ok := strings.CutPrefix(strings.TrimSpace(line), "- id:"); ok && strings.HasPrefix(line, "  - id:") {
			out[strings.TrimSpace(id)] = len(out)
		}
	}
	return out
}
