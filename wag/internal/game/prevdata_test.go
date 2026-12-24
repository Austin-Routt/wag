package game

import (
	"os"
	"testing"

	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/nascq"
)

// The game's data before step C5.2 (wag/data/frozen/afd3335a23f12f41), which
// the tests of the game's mechanics play on: they were written with its
// schemes and questions, which the switch changes (docs/c5-game.md, C5.2).
// Tests of the data the game ships (TestCoreDataLoading, the golden set on the
// new data, item F) read package data.
var prevCore, prevSchemes, prevCQs, prevEdges = readFrozen("afd3335a23f12f41")

// The game's data before change 6 (a) (wag/data/frozen/8768b69a348c00dc),
// whose sign asks CQ:other_event alone at the inference: since change 6 (a)
// the shipped data asks it at sign's exception more_reliable(A,B), the
// critic's to argue (D002), and asks no scheme's question at the inference.
// The tests of a scheme's question at the inference, written on the data
// the game shipped then, play on it.
var before6aCore, before6aSchemes, before6aCQs, before6aEdges = readFrozen("8768b69a348c00dc")

func readFrozen(name string) (core, schemes, cqs, edges []byte) {
	dir := "../../data/frozen/" + name + "/"
	read := func(p string) []byte {
		b, err := os.ReadFile(dir + p)
		if err != nil {
			panic("the frozen data " + name + ": " + err.Error())
		}
		return b
	}
	return read("schemes/core.yml"), read("nascq/schemes.json"), read("nascq/critical_questions.json"), read("nascq/edges.json")
}

// newGameBefore6a is newDataGame on the data before change 6 (a).
func newGameBefore6a(t *testing.T, players ...string) *GameState {
	t.Helper()
	ad, err := carneades.NewAdapterFromYAML(before6aCore)
	if err != nil {
		t.Fatal(err)
	}
	n, err := nascq.LoadFromBytes(before6aSchemes, before6aCQs, before6aEdges)
	if err != nil {
		t.Fatal(err)
	}
	cfg := DefaultGameConfig()
	cfg.MaxTurns = 12
	return NewGame(cfg, ad, n, players)
}
