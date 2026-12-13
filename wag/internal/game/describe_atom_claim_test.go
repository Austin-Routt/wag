package game

import (
	"testing"

	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/nascq"
)

// The adversarial QA of 2026-12-13 (finding F02): a claim that is a bare word ("peace") read as its own negation once
// someone argued against it. words() took every accepted move's variable bindings for words the player typed, and the
// binding the game itself makes for an answer variable (S = "¬peace" in an argument against the claim) was one of
// them, so sayTerm("peace") found words["peace"] = "¬peace". Labels and verdict were right; only the reading was not.
func TestABareWordClaimKeepsItsWordsWhenArguedAgainst(t *testing.T) {
	ad, err := carneades.NewAdapterFromYAML(data.CoreYAML)
	if err != nil {
		t.Fatal(err)
	}
	n, err := nascq.LoadFromBytes(data.SchemesJSON, data.CQsJSON, data.EdgesJSON)
	if err != nil {
		t.Fatal(err)
	}
	cfg := DefaultGameConfig()
	cfg.MaxTurns, cfg.Objective, cfg.Claim, cfg.ConcedeOnPass = 0, ObjectiveClaim, "peace", false
	gs := NewGame(cfg, ad, n, []string{"Pro", "Con"})
	read := func(when, id, want string) {
		t.Helper()
		if got := gs.Say(id); got != want {
			t.Fatalf("%s: %q reads %q, want %q", when, id, got, want)
		}
	}
	read("at the start", "peace", "Peace.")
	play(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:expert_opinion", TargetStmtID: "peace",
		VariableBindings: vb("W", "the UN", "D", "diplomacy")})
	read("after an argument for it", "peace", "Peace.")
	play(t, gs, nascq.ProposedAction{Type: "attack", SchemeID: "AS:position_to_know", TargetStmtID: "peace",
		VariableBindings: vb("W", "a journalist", "D", "the UN record")})
	read("after an argument against it", "peace", "Peace.")
	read("its negation", "¬peace", "It is not the case that peace.")
	// What the player typed is still the player's wording.
	if got := gs.SayValue("the_un"); got == "" {
		t.Fatalf("SayValue lost the player's words")
	}
}
