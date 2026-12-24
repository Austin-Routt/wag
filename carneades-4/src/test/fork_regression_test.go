// WAG's regression tests of the vendored engine, the file that
// tools/sync_carneades_fork.sh keeps when it replaces the engine:
//   - defects fixed in the kialo-research fork; each of these fails on
//     upstream d19d543;
//   - after them, the rule engine's (GoCHR's) solver path that Carneades
//     relies on (STORY-9, the review of 24 December 2026).
package test

import (
	"math"
	"sort"
	"strings"
	"testing"

	"github.com/carneades/carneades-4/src/engine/caes"
	"github.com/carneades/carneades-4/src/engine/caes/encoding/yaml"
	"github.com/carneades/carneades-4/src/engine/validation"
	chr "github.com/hfried/GoCHR/src/engine/CHR"
	chrterms "github.com/hfried/GoCHR/src/engine/terms"
)

func stmt(ag *caes.ArgGraph, id string) *caes.Statement {
	s := caes.NewStatement()
	s.Id = id
	ag.Statements[id] = s
	return s
}

// A declared, fully matching scheme argument must validate without a panic
// (upstream read the last premise as assumption index -1).
func TestForkValidateSchemeArgumentNoPanic(t *testing.T) {
	ag := caes.NewArgGraph()
	p, q, c := stmt(ag, "p"), stmt(ag, "q"), stmt(ag, "c")
	sc := &caes.Scheme{Id: "s", Weight: caes.LinkedWeighingFunction, Premises: []string{"p", "q"}, Conclusions: []string{"c"}}
	a := caes.NewArgument()
	a.Id, a.Scheme, a.Conclusion = "a", sc, c
	a.Premises = []caes.Premise{{Stmt: p}, {Stmt: q}}
	ag.Arguments["a"] = a
	defer func() {
		if r := recover(); r != nil {
			t.Fatalf("validation panicked: %v", r)
		}
	}()
	if probs := validation.Validate(ag); len(probs) != 0 {
		t.Fatalf("unexpected problems: %v", probs)
	}
}

// A faulty scheme argument must be reported even when a basic-scheme argument
// exists (upstream returned at the first basic-scheme argument, in map order).
func TestForkValidateDoesNotStopAtBasicScheme(t *testing.T) {
	for trial := 0; trial < 50; trial++ {
		ag := caes.NewArgGraph()
		p, c, d := stmt(ag, "p"), stmt(ag, "c"), stmt(ag, "d")
		for i := 0; i < 20; i++ { // many basic-scheme arguments
			b := caes.NewArgument()
			b.Id, b.Scheme, b.Conclusion = "b"+string(rune('a'+i)), caes.BasicSchemes["linked"], d
			b.Premises = []caes.Premise{{Stmt: p}}
			ag.Arguments[b.Id] = b
		}
		sc := &caes.Scheme{Id: "s", Weight: caes.LinkedWeighingFunction, Premises: []string{"p", "q"}, Conclusions: []string{"c"}}
		a := caes.NewArgument()
		a.Id, a.Scheme, a.Conclusion = "bad", sc, c
		a.Premises = []caes.Premise{{Stmt: p}} // one premise missing
		ag.Arguments["bad"] = a
		found := false
		for _, pr := range validation.Validate(ag) {
			if pr.Id == "bad" {
				found = true
			}
		}
		if !found {
			t.Fatalf("trial %d: faulty argument not reported", trial)
		}
	}
}

// Arguments without a scheme (as produced by the CAF importer) must not crash validation.
func TestForkValidateNilScheme(t *testing.T) {
	ag := caes.NewArgGraph()
	p, c := stmt(ag, "p"), stmt(ag, "c")
	a := caes.NewArgument()
	a.Id, a.Scheme, a.Conclusion = "a", nil, c
	a.Premises = []caes.Premise{{Stmt: p}}
	ag.Arguments["a"] = a
	defer func() {
		if r := recover(); r != nil {
			t.Fatalf("validation panicked on a nil scheme: %v", r)
		}
	}()
	validation.Validate(ag)
}

func TestForkInconsistentReported(t *testing.T) {
	src := "statements:\n  p: P\n  np: not P\nissues:\n  i1:\n    positions: [p, np]\nassumptions: [p, np]\n"
	ag, err := yaml.Import(strings.NewReader(src))
	if err != nil {
		t.Fatal(err)
	}
	ag.GroundedLabelling() // initialises the assumption index
	if !ag.Inconsistent() {
		t.Fatal("two assumed positions of one issue were not reported as inconsistent")
	}
}

func TestForkCumulativeNoPremises(t *testing.T) {
	a := caes.NewArgument()
	w := caes.CumulativeWeighingFunction(a, caes.NewLabelling())
	if math.IsNaN(w) || w != 1.0 {
		t.Fatalf("cumulative weight of a premise-less argument = %v, want 1.0", w)
	}
}

// GoCHR's solver paths (STORY-9 of the review of 24 December 2026, confirmed
// by the developer). A rule store with set semantics (Unique) whose rules
// only propagate runs GoCHR's propagation solver (propagate.go); any other
// store, the default (Unique false), runs its general solver, which loses a
// derivation of the two-rule program mineA below. Carneades sets Unique when
// it builds its rule store (caes/gochr.go), so it takes the path that answers
// correctly. The solver is not changed here: these tests pin which path
// Carneades takes, that the path answers, and the general path's wrong answer.

// mineAStore runs mineA (the developer's mine_a.chr): the transitive closure
// of e within each set S, and ok(S) for each S with a path of two e steps,
// p's from x1 to x4 and q's from x1 to x3. It returns the store, sorted,
// each constraint written without spaces.
//
//	t1 @ e(S,X,Y),e(S,Y,Z) ==> e(S,X,Z).
//	t2 @ e(S,X,Y),e(S,Y,Z),w(S) ==> ok(S).
//	w(p),e(p,x1,x2),e(p,x2,x3),e(p,x3,x4),w(q),e(q,x1,x2),e(q,x2,x3).
func mineAStore(t *testing.T, unique, reuse bool) string {
	t.Helper()
	chrterms.CHRtrace = 0
	rs := chr.MakeRuleStore()
	rs.Unique, rs.ReuseConstraints = unique, reuse
	if err := rs.AddRule("t1", []string{"e(S,X,Y)", "e(S,Y,Z)"}, nil, nil, []string{"e(S,X,Z)"}); err != nil {
		t.Fatal(err)
	}
	if err := rs.AddRule("t2", []string{"e(S,X,Y)", "e(S,Y,Z)", "w(S)"}, nil, nil, []string{"ok(S)"}); err != nil {
		t.Fatal(err)
	}
	ok, store, err := rs.Infer([]string{"w(p)", "e(p,x1,x2)", "e(p,x2,x3)", "e(p,x3,x4)", "w(q)", "e(q,x1,x2)", "e(q,x2,x3)"}, 1000)
	if !ok || err != nil {
		t.Fatalf("Infer: ok=%v, err=%v", ok, err)
	}
	out := make([]string, len(store))
	for i, c := range store {
		out[i] = strings.ReplaceAll(c, " ", "")
	}
	sort.Strings(out)
	return strings.Join(out, " ")
}

// With set semantics, as Carneades runs it, mineA's store is its closure,
// each constraint once: ok(q) is derived, as ok(p) is.
func TestGoCHRSetSemanticsDerivesEveryConsequence(t *testing.T) {
	const want = "e(p,x1,x2) e(p,x1,x3) e(p,x1,x4) e(p,x2,x3) e(p,x2,x4) e(p,x3,x4) " +
		"e(q,x1,x2) e(q,x1,x3) e(q,x2,x3) ok(p) ok(q) w(p) w(q)"
	for _, reuse := range []bool{false, true} { // Carneades sets ReuseConstraints too
		if got := mineAStore(t, true, reuse); got != want {
			t.Errorf("Unique, ReuseConstraints %v: the store is\n %s\nwant\n %s", reuse, got, want)
		}
	}
}

// KNOWN GOCHR FAULT, pinned on purpose. On GoCHR's default path (Unique
// false: multiset semantics, the general solver) mineA's store ends with
// ok(p) twice and no ok(q): the derivation of ok(q) is lost. (Its right
// multiset store holds ok(q) once and ok(p) four times, once for each pair of
// e steps of p.) Carneades does not take this path
// (TestCAESBuildsItsRuleStoreWithSetSemantics). This test characterizes the
// fault, so that a change to GoCHR's general solver is noticed: if it fails,
// see whether the new store is right (it holds ok(q)); if so, require the
// right store here, and record the fix in CARNEADES_FORK.md.
func TestGoCHRDefaultPathLosesADerivationKnownFault(t *testing.T) {
	const pinned = "e(p,x1,x2) e(p,x1,x3) e(p,x1,x4) e(p,x1,x4) e(p,x2,x3) e(p,x2,x4) e(p,x3,x4) " +
		"e(q,x1,x2) e(q,x1,x3) e(q,x2,x3) ok(p) ok(p) w(p) w(q)"
	if got := mineAStore(t, false, false); got != pinned {
		t.Errorf("GoCHR's default path no longer gives the known wrong store of mineA (STORY-9): it gives\n %s\nnot\n %s\n"+
			"If the new store holds ok(q), the fault may be fixed: check it, then require the right store here", got, pinned)
	}
}

// WAG's Carneades builds its rule store with set semantics (Unique), the
// path on which GoCHR answers mineA, and its argument construction finds
// the argument for ok(q) that the default path would lose.
func TestCAESBuildsItsRuleStoreWithSetSemantics(t *testing.T) {
	src := `
language:
  e/3: "in %s, %s comes before %s"
  w/1: "%s is watched"
  ok/1: "%s is ok"
argument_schemes:
  - id: t1
    variables: [S, X, Y, Z]
    premises:
      - e(S,X,Y)
      - e(S,Y,Z)
    conclusions:
      - e(S,X,Z)
  - id: t2
    variables: [S, X, Y, Z]
    premises:
      - e(S,X,Y)
      - e(S,Y,Z)
      - w(S)
    conclusions:
      - ok(S)
assumptions:
  - w(p)
  - e(p,x1,x2)
  - e(p,x2,x3)
  - e(p,x3,x4)
  - w(q)
  - e(q,x1,x2)
  - e(q,x2,x3)
`
	ag, err := yaml.Import(strings.NewReader(src))
	if err != nil {
		t.Fatal(err)
	}
	rs, err := caes.RuleStoreOf(ag.Theory)
	if err != nil {
		t.Fatal(err)
	}
	if !rs.Unique {
		t.Fatal("Carneades builds its rule store without Unique: GoCHR's default path, which loses derivations (STORY-9)")
	}
	if err := ag.Infer(); err != nil {
		t.Fatal(err)
	}
	for _, c := range []string{"ok(p)", "ok(q)"} {
		n := 0
		for _, a := range ag.Arguments {
			if a != nil && a.Scheme != nil && a.Scheme.Id == "t2" && a.Conclusion != nil && a.Conclusion.Id == c {
				n++
			}
		}
		if n == 0 {
			t.Errorf("no argument of t2 for %s", c)
		}
	}
}
