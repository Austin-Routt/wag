package game

import (
	"encoding/json"
	"fmt"
	"strings"
	"testing"

	caes "github.com/carneades/carneades-4/src/engine/caes"

	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/nascq"
)

// newShippedGame starts a game on the data the game shipped until step
// C5.2, frozen (prevdata_test.go), with the given NASCQ edges: the mechanics
// tests were written with its schemes and questions. A game on the data the
// game ships now is newDataGame's.
func newShippedGame(t *testing.T, edgesJSON []byte, players ...string) *GameState {
	t.Helper()
	ad, err := carneades.NewAdapterFromYAML(prevCore)
	if err != nil {
		t.Fatal(err)
	}
	n, err := nascq.LoadFromBytes(prevSchemes, prevCQs, edgesJSON)
	if err != nil {
		t.Fatal(err)
	}
	cfg := DefaultGameConfig()
	cfg.MaxTurns = 12
	return NewGame(cfg, ad, n, players)
}

// everyCQAsksEverySchemeEdges keeps the shipped backup edges and asks every
// critical question of every scheme. Play on it reaches structures the shipped
// edges do not yet allow (a rebuttal of a rebuttal, an attack on an argument
// made with a thesis-independent scheme), which the NASCQ will allow once it
// grows.
func everyCQAsksEverySchemeEdges(t *testing.T) []byte {
	t.Helper()
	var schemes map[string]json.RawMessage
	var cqs map[string]json.RawMessage
	var edges struct {
		Ask    []map[string]string `json:"ask_edges"`
		Backup []map[string]string `json:"backup_edges"`
	}
	for _, x := range []struct {
		b []byte
		v interface{}
	}{{prevSchemes, &schemes}, {prevCQs, &cqs}, {prevEdges, &edges}} {
		if err := json.Unmarshal(x.b, x.v); err != nil {
			t.Fatal(err)
		}
	}
	edges.Ask = nil
	for _, s := range carneades.SortedKeys(schemes) {
		for _, q := range carneades.SortedKeys(cqs) {
			edges.Ask = append(edges.Ask, map[string]string{"cq": q, "scheme": s})
		}
	}
	out, err := json.Marshal(edges)
	if err != nil {
		t.Fatal(err)
	}
	return out
}

// playCheckingInvariants plays a game of random agents and checks the
// invariants after every accepted move, and that every rejected move leaves
// the graph exactly as it was.
func playCheckingInvariants(t *testing.T, gs *GameState, agents []Agent) {
	t.Helper()
	for it := 0; !gs.Terminated && it < 2000; it++ {
		before := gs.Adapter.Fingerprint()
		act := agents[gs.ActivePlayerIdx].ChooseAction(gs.BuildObservation())
		r, err := gs.ExecuteTurn(act)
		if err != nil {
			t.Fatal(err)
		}
		if !r.Accepted {
			if after := gs.Adapter.Fingerprint(); after != before {
				t.Fatalf("rejected move %+v (%s) changed the graph", act, r.Error)
			}
			if _, err := gs.ExecuteTurn(nascq.ProposedAction{Type: "abstain"}); err != nil {
				t.Fatal(err)
			}
		}
		if errs := gs.CheckInvariants(); len(errs) > 0 {
			t.Fatalf("after move %d (%+v): %v", len(gs.MoveHistory), act, errs)
		}
	}
}

func TestInvariantsHoldInRandomPlay(t *testing.T) {
	fixtures := []struct {
		name  string
		edges []byte
	}{
		{"shipped edges", prevEdges},
		{"every CQ asks every scheme", everyCQAsksEverySchemeEdges(t)},
	}
	games := 60
	if testing.Short() {
		games = 10
	}
	for _, f := range fixtures {
		t.Run(f.name, func(t *testing.T) {
			for i := 0; i < games; i++ {
				gs := newShippedGame(t, f.edges, "A", "B", "C")
				agents := []Agent{
					NewRandomAgent("A", int64(i), 0.05, 0.3),
					NewRandomAgent("B", int64(i+1000), 0.05, 0.3),
					NewRandomAgent("C", int64(i+2000), 0.05, 0.3),
				}
				playCheckingInvariants(t, gs, agents)
			}
		})
	}
}

// newInvariantGame is a game on the data the game ships (package data), made
// as the server makes one (server.Data.Load, then NewGame): with the extended
// schemes if extended, and with the default profile, which every game made
// since step C5.2 has, if profile.
func newInvariantGame(t *testing.T, profile, extended bool, players ...string) *GameState {
	t.Helper()
	ad, err := carneades.NewAdapterFromYAML(data.CoreYAML)
	if err != nil {
		t.Fatal(err)
	}
	n, err := nascq.LoadFromBytes(data.SchemesJSON, data.CQsJSON, data.EdgesJSON)
	if err != nil {
		t.Fatal(err)
	}
	if extended {
		if err := ad.AddTheory(data.ExtendedYAML); err != nil {
			t.Fatal(err)
		}
		if err := n.Extend(data.ExtendedNASCQ); err != nil {
			t.Fatal(err)
		}
	}
	cfg := DefaultGameConfig()
	cfg.MaxTurns = 12
	if profile {
		cfg.Profile = DefaultProfile()
	}
	return NewGame(cfg, ad, n, players)
}

// The invariants hold in random play on the data the game ships, with and
// without the default profile and the extended schemes, as on the data
// frozen before step C5.2 (TestInvariantsHoldInRandomPlay), which until the
// review of 24 December 2026 (CODE-6) was the only data played so. A few
// games each, for the package's time (an extended game takes about five
// seconds); the review's 80 games of these four found no violation.
func TestInvariantsHoldInRandomPlayOnTheShippedData(t *testing.T) {
	for _, f := range []struct {
		name              string
		profile, extended bool
		games             int
	}{
		{"shipped", false, false, 5},
		{"shipped, with the default profile", true, false, 5},
		{"shipped and extended", false, true, 2},
		{"shipped and extended, with the default profile", true, true, 2},
	} {
		t.Run(f.name, func(t *testing.T) {
			games := f.games
			if testing.Short() {
				games = 1
			}
			for i := 0; i < games; i++ {
				t.Run(fmt.Sprintf("seed %d", i), func(t *testing.T) {
					gs := newInvariantGame(t, f.profile, f.extended, "A", "B", "C")
					playCheckingInvariants(t, gs, []Agent{
						NewRandomAgent("A", int64(i), 0.05, 0.3),
						NewRandomAgent("B", int64(i+1000), 0.05, 0.3),
						NewRandomAgent("C", int64(i+2000), 0.05, 0.3),
					})
					if len(gs.Adapter.Graph.Arguments) == 0 {
						t.Errorf("fixture: the game made no argument (%d moves)", len(gs.MoveHistory))
					}
				})
			}
		})
	}
}

// The batch statistics add up: wins by seat plus ties is the number of games,
// the move kinds count every accepted move.
func TestBatchStatisticsAddUp(t *testing.T) {
	br := RunBatch(6, DefaultGameConfig(), DefaultRunnerConfig(), prevCore, prevSchemes, prevCQs, prevEdges,
		func(i int) []Agent {
			return []Agent{NewRandomAgent("A", int64(i), 0.1, 0.5), NewRandomAgent("B", int64(i+99), 0.1, 0.5)}
		})
	seats, kinds := br.Ties, 0
	for _, n := range br.SeatWins {
		seats += n
	}
	for _, n := range br.MoveKinds {
		kinds += n
	}
	if br.Panics != 0 || seats != br.GamesPlayed || kinds != br.TotalMoves || len(br.AvgScores) != 2 {
		t.Fatalf("panics %d, seat wins + ties %d of %d games, move kinds %d of %d moves, %d mean scores",
			br.Panics, seats, br.GamesPlayed, kinds, br.TotalMoves, len(br.AvgScores))
	}
}

// The invariants include admission: an argument play made, changed so that it
// is no longer an instance of its scheme, is reported, and so are
// contradictory assumptions; on the data frozen before step C5.2, and, since
// the review of 24 December 2026 (CODE-6), on the data the game ships, with
// the extended schemes too.
func TestInvariantsReportWhatIsNotAdmitted(t *testing.T) {
	for _, f := range []struct {
		name string
		game func(t *testing.T) *GameState
	}{
		{"the frozen data, every CQ asking every scheme", func(t *testing.T) *GameState {
			return newShippedGame(t, everyCQAsksEverySchemeEdges(t), "A", "B")
		}},
		{"the shipped data", func(t *testing.T) *GameState { return newInvariantGame(t, true, false, "A", "B") }},
		{"the shipped and extended data", func(t *testing.T) *GameState { return newInvariantGame(t, true, true, "A", "B") }},
	} {
		t.Run(f.name, func(t *testing.T) { testNotAdmittedIsReported(t, f.game) })
	}
}

// testNotAdmittedIsReported plays games of the fixture until one makes a main
// argument with premises, makes it no instance of its scheme, and requires
// the invariants to report it, then contradictory assumptions.
func testNotAdmittedIsReported(t *testing.T, game func(t *testing.T) *GameState) {
	for seed := int64(0); seed < 40; seed++ {
		gs := game(t)
		playCheckingInvariants(t, gs, []Agent{NewRandomAgent("A", seed, 0.05, 0.3), NewRandomAgent("B", seed+1000, 0.05, 0.3)})
		ag := gs.Adapter.Graph
		for _, id := range carneades.SortedKeys(ag.Arguments) {
			arg := ag.Arguments[id]
			if carneades.ArgumentRole(arg) != carneades.RoleMain || arg.Scheme == nil || len(arg.Premises) == 0 || len(arg.Parameters) == 0 {
				continue
			}
			unrelated := &caes.Statement{Id: "zz_unrelated", Text: "unrelated"}
			ag.Statements[unrelated.Id] = unrelated
			arg.Premises[0].Stmt = unrelated
			joined := fmt.Sprint(gs.CheckInvariants())
			if !strings.Contains(joined, "not admitted") || !strings.Contains(joined, "argument "+id+": premises do not instantiate") {
				t.Fatalf("argument %s with premise %s: %s", id, unrelated.Id, joined)
			}
			// Contradictory assumptions, on a fresh game.
			gs = game(t)
			gs.Adapter.Graph.Assumptions = append(gs.Adapter.Graph.Assumptions, "p", "¬p")
			if joined := fmt.Sprint(gs.CheckInvariants()); !strings.Contains(joined, "the assumptions are not consistent") {
				t.Fatalf("contradictory assumptions: %s", joined)
			}
			return
		}
	}
	t.Fatal("fixture: no game made a main argument with premises")
}
