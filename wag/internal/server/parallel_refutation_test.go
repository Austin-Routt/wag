package server

import (
	"strings"
	"testing"

	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/game"
	"github.com/yourorg/wag/internal/nascq"
)

// The validator names an argument's undercutter as the engine does.
func TestB3UndercutterNamedAsTheEngineNamesIt(t *testing.T) {
	for _, id := range []string{"a1", "a42", "x"} {
		if nascq.UndercutterOf(id) != carneades.UndercutterID(id) {
			t.Errorf("%s: %s, the engine %s", id, nascq.UndercutterOf(id), carneades.UndercutterID(id))
		}
	}
}

// extendedGame is a game on the shipped data with the extended schemes
// (Config.Extended), Other allowed, no profile.
func extendedGame(t *testing.T) *game.GameState {
	t.Helper()
	d, err := ReadData("")
	if err != nil {
		t.Fatal(err)
	}
	ad, n, err := d.Load(true)
	if err != nil {
		t.Fatal(err)
	}
	cfg := game.DefaultGameConfig()
	cfg.MaxTurns, cfg.AbstentionThreshold = 0, 1000
	cfg.AllowOther, cfg.Extended = true, true
	return game.NewGame(cfg, ad, n, []string{"Pro", "Con"})
}

// turn plays a move, which must be accepted or refused as wanted; it
// returns the move's first argument.
func turn(t *testing.T, gs *game.GameState, a nascq.ProposedAction, accepted bool) string {
	t.Helper()
	r, err := gs.ExecuteTurn(a)
	if err != nil {
		t.Fatalf("%+v: %v", a, err)
	}
	if r.Accepted != accepted {
		t.Fatalf("%s %s: accepted %v, want %v (%s)", a.Type, a.SchemeID, r.Accepted, accepted, gs.LastRejection)
	}
	if len(r.ArgIDs) > 0 {
		return r.ArgIDs[0]
	}
	return ""
}

// Change 6 (b), B3: a scheme that concludes an argument's undercutter
// (refutation by parallel argument concludes undercut(A)) attacks the
// inference of the argument it names. Before, S9 refused at an inference
// every scheme without an answer variable before it read the conclusion,
// so release v2 kept such steps with Other (REGISTER.md §9, K2's correction).
func TestB3ParallelRefutationUndercutsTheInference(t *testing.T) {
	gs := extendedGame(t)
	if gs.NASCQ.GetScheme("AS:parallel_argument_refutation") == nil {
		t.Fatal("no AS:parallel_argument_refutation in the extended data")
	}
	arg := turn(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:other",
		VariableBindings: map[string]string{"P1": "rain", "C": "wet"}}, true)
	r := turn(t, gs, nascq.ProposedAction{Type: "attack", AttackType: "undercutter", SchemeID: "AS:parallel_argument_refutation",
		TargetArgID: arg, VariableBindings: map[string]string{"B": "the_parallel"}}, true)
	a := gs.Adapter.Graph.Arguments[r]
	target := gs.Adapter.Graph.Arguments[arg]
	if a == nil || target == nil || target.Undercutter == nil || a.Conclusion != target.Undercutter {
		t.Fatalf("the refutation does not conclude %s's undercutter: %+v", arg, a)
	}
	found := false
	for _, p := range a.Premises {
		if p.Stmt != nil && p.Stmt.Id == "same_form(the_parallel,"+arg+")" {
			found = true
		}
	}
	if !found {
		t.Errorf("the refutation's premises do not name the argument it undercuts (A = %s)", arg)
	}
}

// B3's bound: a scheme without an answer variable whose conclusion is not
// an undercutter is still refused at an inference (S9), and the refutation
// names the argument it attacks: A given as another argument is refused.
func TestB3OtherSchemesStillRefusedAtAnInference(t *testing.T) {
	gs := extendedGame(t)
	arg := turn(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:other",
		VariableBindings: map[string]string{"P1": "rain", "C": "wet"}}, true)
	turn(t, gs, nascq.ProposedAction{Type: "attack", AttackType: "undercutter", SchemeID: "AS:consequences",
		TargetArgID: arg, VariableBindings: map[string]string{"A": "tax_meat", "G": "emissions_fall"}}, false)
	if !strings.HasPrefix(gs.LastRejection, "S9") {
		t.Errorf("refused, but not by S9: %s", gs.LastRejection)
	}
	turn(t, gs, nascq.ProposedAction{Type: "attack", AttackType: "undercutter", SchemeID: "AS:parallel_argument_refutation",
		TargetArgID: arg, VariableBindings: map[string]string{"A": "a_different_argument", "B": "the_parallel"}}, false)
}
