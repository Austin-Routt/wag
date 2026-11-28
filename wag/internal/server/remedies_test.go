package server

import (
	"encoding/json"
	"errors"
	"os"
	"strings"
	"testing"

	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/game"
	"github.com/yourorg/wag/internal/nascq"
)

// Cases A9.13f-A9.13j and T26 (docs/c5-item-f.md, docs/d086-first-gold.md §6;
// the independent check of L and K2, W3, N4 and N5): each remedy the loader
// gives holds for every game it can be given to.

func readExport(t *testing.T, path string) *Export {
	t.Helper()
	b, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	var e Export
	if err := json.Unmarshal(b, &e); err != nil {
		t.Fatal(err)
	}
	return &e
}

func onFrozen(t *testing.T, frozen string) *Server {
	t.Helper()
	d, err := ReadData("../../data/frozen/" + frozen)
	if err != nil {
		t.Fatal(err)
	}
	s, err := New(d, "")
	if err != nil {
		t.Fatal(err)
	}
	return s
}

func TestA913fOtherDataSaysWhenDataReplaysIt(t *testing.T) {
	// The game a build of 6916369 recorded on data with the question, every
	// move of which replays on data without one: refused as other data, its
	// remedy with the condition this build on that data refuses it under
	// (A9.13d).
	_, err := onFrozen(t, "afd3335a23f12f41").load(readExport(t, "testdata/f1-before-other-data/092b6a6f48a672d2.export.json"), false)
	var od *OtherDataError
	if !errors.As(err, &od) {
		t.Fatalf("%v, want other data", err)
	}
	for _, want := range []string{"start the server with --data on the data of that version to replay it (unless one of its moves argues a protected exception by its form",
		"a WAG build of commit 6916369 or earlier replays it", "or open it read-only"} {
		if !strings.Contains(err.Error(), want) {
			t.Errorf("%q lacks %q", err, want)
		}
	}
	if strings.Contains(err.Error(), "to replay it exactly") {
		t.Errorf("%q still promises an exact replay", err)
	}
}

// unplayable is the A9.13 record with its move's scheme one no data has.
func unplayable(t *testing.T) *Export {
	e := readExport(t, "testdata/f1-before/game.export.json")
	e.History[0].Action.SchemeID = "AS:no_such_scheme"
	return e
}

func TestA913gTheGenericRemedyWithItsCondition(t *testing.T) {
	s, _ := newTestServerWith(t)
	e := unplayable(t)
	e.DataHash = strings.Repeat("1", 64)
	_, err := s.load(e, false)
	if err == nil || errors.Is(err, errExceptionForm) {
		t.Fatalf("%v, want the move's own refusal", err)
	}
	for _, want := range []string{"move 1 (Ann)", "The game was played with other scheme data (1111",
		"start the server with --data on the data of that version to replay it (unless one of its moves argues a protected exception by its form"} {
		if !strings.Contains(err.Error(), want) {
			t.Errorf("%q lacks %q", err, want)
		}
	}
}

func TestA913hARecordThatNamesNoData(t *testing.T) {
	s, _ := newTestServerWith(t)
	// Refused by the form, on its own data, its export naming none.
	e := readExport(t, "testdata/f1-before/game.export.json")
	e.DataHash = ""
	_, err := s.load(e, false)
	if !errors.Is(err, errExceptionForm) {
		t.Fatalf("%v, want the named change", err)
	}
	for _, want := range []string{"The export does not record the scheme data the game was played with (this server's is",
		"if that data's question about this exception does not refuse Other", "6916369 or earlier"} {
		if !strings.Contains(err.Error(), want) {
			t.Errorf("by the form: %q lacks %q", err, want)
		}
	}
	// Refused for another reason.
	e = unplayable(t)
	e.DataHash = ""
	_, err = s.load(e, false)
	if err == nil || errors.Is(err, errExceptionForm) {
		t.Fatalf("%v, want the move's own refusal", err)
	}
	for _, want := range []string{"The export does not record the scheme data the game was played with",
		"start the server with --data on the data it was played with to replay it (unless"} {
		if !strings.Contains(err.Error(), want) {
			t.Errorf("another reason: %q lacks %q", err, want)
		}
	}
	for _, err := range []error{err} {
		if strings.Contains(err.Error(), "played with other scheme data") {
			t.Errorf("%q says other data of a record that names none", err)
		}
	}
}

func TestA913iTheReservedClaimsRemedy(t *testing.T) {
	s, _ := newTestServerWith(t)
	e := readExport(t, "testdata/f1-before/game.export.json")
	e.Request.Claim, e.History = "undercut(a11)", nil
	_, err := s.load(e, false)
	if !errors.Is(err, game.ErrReservedClaim) {
		t.Fatalf("%v", err)
	}
	for _, want := range []string{"a WAG build of commit f38d189 or earlier can (6916369 or earlier, if one of its moves also argues a protected exception by its form"} {
		if !strings.Contains(err.Error(), want) {
			t.Errorf("%q lacks %q", err, want)
		}
	}
}

func TestA913jOnlyTheFormIsTheNamedError(t *testing.T) {
	ad, err := carneades.NewAdapterFromYAML(data.CoreYAML)
	if err != nil {
		t.Fatal(err)
	}
	n, err := nascq.LoadFromBytes(data.SchemesJSON, data.CQsJSON, data.EdgesJSON)
	if err != nil {
		t.Fatal(err)
	}
	newGame := func() *game.GameState {
		cfg := game.DefaultGameConfig()
		cfg.MaxTurns, cfg.AbstentionThreshold, cfg.AllowOther, cfg.AnyPremise = 0, 1000, true, true
		p := game.DefaultProfile()
		p.Actions = []game.ProfileAction{{ID: "tax_meat", Actor: game.DefaultAgent}}
		cfg.Profile = p
		return game.NewGame(cfg, ad, n, []string{"Pro", "Con"})
	}
	const exc = "worth_finding_out_first(tax_meat,demand_falls)"
	sign := nascq.ProposedAction{Type: "support", SchemeID: "AS:sign", TargetStmtID: exc,
		VariableBindings: map[string]string{"A": "a_pilot_is_planned", "B": exc}}
	// Before any bridge: S5 refuses by the form alone, the named error (the
	// statement put on the board, as an inquiry about it would).
	gs := newGame()
	gs.Adapter.AddStatement(exc, exc)
	var form *exceptionFormError
	if err := replay(gs, game.Move{PlayerID: "Pro", Action: sign, ArgIDs: []string{"a1"}}); !errors.As(err, &form) {
		t.Fatalf("before any bridge: %v, want the named error", err)
	}
	// With a bridge whose exception it is: S5's refusal is the move's own.
	gs = newGame()
	bridge := nascq.ProposedAction{Type: "support", SchemeID: "AS:bridge_possible_good",
		VariableBindings: map[string]string{"A": "tax_meat", "G": "demand_falls"}}
	if res, err := gs.ExecuteTurn(bridge); err != nil || !res.Accepted {
		t.Fatalf("the bridge: %v %+v", err, res)
	}
	err = replay(gs, game.Move{PlayerID: "Con", Action: sign, ArgIDs: []string{"a9"}})
	if err == nil || errors.As(err, &form) || errors.Is(err, errExceptionForm) || !strings.Contains(err.Error(), "S5:") {
		t.Fatalf("with a bridge: %v, want S5's own refusal", err)
	}
	if strings.Contains(err.Error(), nascq.FormOnly) {
		t.Errorf("with a bridge: %q has the form-only note", err)
	}
}

func TestT26NoPlayedSchemeIsOther(t *testing.T) {
	// to_wag.py maps a game scheme by its carneades_id, skipping the optional
	// ones; a claim coded other is played with Other first only if no other
	// scheme the game plays is called other (T24's correction rests on this).
	ts := newTestServer(t)
	var meta struct {
		Schemes []SchemeMeta
	}
	call(t, ts, "GET", "/api/meta", nil, &meta)
	others := 0
	for _, s := range meta.Schemes {
		if s.ASNode != nil && s.CarneadesID == "other" {
			others++
			if !s.Optional {
				t.Errorf("%s: carneades_id other, not optional", s.ID)
			}
		}
	}
	if len(meta.Schemes) == 0 {
		t.Fatal("no schemes")
	}
	t.Logf("%d schemes, %d called other (optional)", len(meta.Schemes), others)
}
