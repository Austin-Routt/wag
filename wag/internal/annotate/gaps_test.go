package annotate

import (
	"strings"
	"testing"

	"github.com/yourorg/wag/internal/llm"
)

// The decisions of 29 November 2026 after the pilot's phase 1 (D111, D115):
// the thesis's conclusion is checked on an annotator's record as validate.py
// checks it on the gold, and a gold's accepted reading of a target counts as
// its target where an annotator chose it.

func problemsWith(probs []string, sub string) []string {
	var out []string
	for _, p := range probs {
		if strings.Contains(p, sub) {
			out = append(out, p)
		}
	}
	return out
}

// D111: the thesis's primary instance concludes should_be_performed of the
// case's thesis action (R14). Phase 1's run (b) gave it a null formula; its
// replies then had nothing to target there.
func TestThesisConcludesTheThesisAction(t *testing.T) {
	d, c := builtin(t)
	a := clone(t, d.Gold)
	thesis := d.Case.Thesis.Claim
	if probs := problemsWith(c.CheckIn(a[thesis], d, a, 2), "R14 the thesis concludes"); len(probs) > 0 {
		t.Fatalf("the gold's thesis: %v", probs)
	}
	for _, bad := range []any{nil, "should_be_performed(ration_meat_via_carbon_budgets)", "¬should_be_performed(tax_meat)"} {
		b := clone(t, d.Gold)
		inst(b[thesis], 0)["conclusion"].(map[string]any)["formula"] = bad
		if probs := problemsWith(c.CheckIn(b[thesis], d, b, 2), "R14 the thesis concludes"); len(probs) != 1 {
			t.Errorf("a thesis concluding %v: %v, want one R14 problem", bad, probs)
		}
	}
	// Spaces do not matter, as in every other formula comparison.
	b := clone(t, d.Gold)
	inst(b[thesis], 0)["conclusion"].(map[string]any)["formula"] = "should_be_performed( tax_meat )"
	if probs := problemsWith(c.CheckIn(b[thesis], d, b, 2), "R14 the thesis concludes"); len(probs) > 0 {
		t.Errorf("a thesis written with spaces: %v", probs)
	}
	// Without a case record there is no thesis action to read: nothing is said.
	nd := *d
	nd.Case = nil
	if probs := problemsWith(c.CheckIn(b[thesis], &nd, b, 2), "R14 the thesis concludes"); len(probs) > 0 {
		t.Errorf("no case record: %v", probs)
	}
}

// D115: target.accepted is a gold's field. An annotator's record (one with no
// adjudication) that has it is refused (R16); the gold's own is not.
func TestAcceptedReadingsAreTheGolds(t *testing.T) {
	d, c := builtin(t)
	a := clone(t, d.Gold)
	gold := a["13292.141"]
	if _, ok := gold["target"].(map[string]any)["accepted"]; !ok {
		t.Fatal("13292.141's gold has no accepted reading (D115)")
	}
	if probs := problemsWith(c.CheckIn(gold, d, a, 2), "target.accepted"); len(probs) > 0 {
		t.Fatalf("the gold's accepted reading: %v", probs)
	}
	delete(gold, "adjudication")
	if probs := problemsWith(c.CheckIn(gold, d, a, 2), "target.accepted"); len(probs) != 1 {
		t.Errorf("an annotator's record with target.accepted: %v, want one R16 problem", probs)
	}
}

// D115: an annotator whose target is the gold's accepted reading agrees with
// the gold on the target fields and on the question; one at a third place,
// or at the reading with another question, does not.
func TestAcceptedReadingCountsAsTheTarget(t *testing.T) {
	d, _ := builtin(t)
	gold := clone(t, d.Gold)
	reading := func(b map[string]Annotation, cq any) {
		act := actualOf(b["13292.141"])
		act["claim"], act["instance"], act["part"], act["formula"] = "13292.2", "13292.2#1", "premise", "instance(meat_production,significant_ghg_source)"
		b["13292.141"]["role"].(map[string]any)["cq"] = cq
		delete(b["13292.141"]["target"].(map[string]any), "accepted")
	}
	fields := []string{"target_claim", "target_part", "target_instance", "target_instance_v2", "target_formula", "cq"}
	one := map[string]Annotation{"13292.141": nil}
	pairOn := func(b map[string]Annotation) Pair {
		ga, gb := map[string]Annotation{}, map[string]Annotation{}
		for id := range one {
			ga[id], gb[id] = gold[id], b[id]
		}
		return agree("gold", "annotator", ga, gb, gold, b)
	}
	// At the accepted reading, with its question: agreement on every target field.
	b := clone(t, d.Gold)
	reading(b, "14 CQ1")
	p := pairOn(b)
	for _, f := range fields {
		if got := p.Fields[f]; got.N != 1 || got.Agreement != 1 {
			t.Errorf("at the accepted reading, %s: %+v, want agreement 1 over 1", f, got)
		}
	}
	// At the reading with another question: the target agrees, the question does not.
	b = clone(t, d.Gold)
	reading(b, "28 CQ1")
	p = pairOn(b)
	if got := p.Fields["target_formula"]; got.Agreement != 1 {
		t.Errorf("at the reading with another question, target_formula: %+v, want 1", got)
	}
	if got := p.Fields["cq"]; got.Agreement != 0 {
		t.Errorf("at the reading with another question, cq: %+v, want 0", got)
	}
	// At the gold's own target: agreement, as before D115.
	b = clone(t, d.Gold)
	delete(b["13292.141"]["target"].(map[string]any), "accepted")
	p = pairOn(b)
	for _, f := range fields {
		if got := p.Fields[f]; got.Agreement != 1 {
			t.Errorf("at the gold's own target, %s: %+v, want 1", f, got)
		}
	}
	// At a third place (13292.2#3's causal premise): no agreement on the formula.
	b = clone(t, d.Gold)
	act := actualOf(b["13292.141"])
	act["instance"], act["formula"] = "13292.2#3", "causes(significant_ghg_emissions,climate_change_driven)"
	delete(b["13292.141"]["target"].(map[string]any), "accepted")
	p = pairOn(b)
	if got := p.Fields["target_formula"]; got.Agreement != 0 {
		t.Errorf("at a third place, target_formula: %+v, want 0", got)
	}
	// The gold's reading is not compared with itself in the other direction:
	// two golds agree as before.
	p = agree("gold", "gold", gold, clone(t, d.Gold), gold, clone(t, d.Gold))
	for _, f := range fields {
		if got := p.Fields[f]; got.Agreement != 1 {
			t.Errorf("the gold with itself, %s: %+v, want 1", f, got)
		}
	}
}

// D115: only the gold's accepted readings count: the side an agreement names
// GoldName, whatever its items carry. An annotator's item that lists its own
// cannot earn agreement with them, with an adjudication or without (the
// independent review of D115's commit, W1: a model's reply may carry any
// key); at a third place, listing the gold's target among its readings, it
// still disagrees on the target.
func TestAnAnnotatorsOwnReadingsDoNotCount(t *testing.T) {
	d, _ := builtin(t)
	gold := clone(t, d.Gold)
	delete(gold["13292.141"]["target"].(map[string]any), "accepted")
	g := gold["13292.141"]["target"].(map[string]any)["actual"].(map[string]any)
	b := clone(t, d.Gold)
	delete(b["13292.141"], "adjudication")
	tb := b["13292.141"]["target"].(map[string]any)
	act := tb["actual"].(map[string]any)
	act["instance"], act["formula"] = "13292.2#3", "causes(significant_ghg_emissions,climate_change_driven)"
	tb["accepted"] = []any{map[string]any{"claim": g["claim"], "instance": g["instance"], "part": g["part"],
		"formula": g["formula"], "cq": b["13292.141"]["role"].(map[string]any)["cq"], "why": "the gold's own target"}}
	ga, gb := map[string]Annotation{"13292.141": gold["13292.141"]}, map[string]Annotation{"13292.141": b["13292.141"]}
	for _, adj := range []bool{false, true} {
		if adj {
			b["13292.141"]["adjudication"] = map[string]any{"changed_fields": []any{}, "reason": "agreed"}
		}
		p := agree(GoldName, "annotator", ga, gb, gold, b)
		if got := p.Fields["target_formula"]; got.N != 1 || got.Agreement != 0 {
			t.Errorf("an annotator's own accepted reading counted (adjudication %v): target_formula %+v, want 0 over 1", adj, got)
		}
		one := []string{"13292.141"}
		if got := AgreeAssigned(GoldName, "annotator", gold, b, one).AllAssignedAgreement["target_formula"]; got != 0 {
			t.Errorf("AgreeAssigned counted an annotator's own reading (adjudication %v): %v, want 0", adj, got)
		}
	}
	// The same item on the gold's side: its reading is the annotator's target, and counts.
	p := agree("annotator", GoldName, ga, gb, gold, b)
	if got := p.Fields["target_formula"]; got.Agreement != 1 {
		t.Errorf("the gold's accepted reading: target_formula %+v, want 1", got)
	}
	if got := AgreeAssigned("annotator", GoldName, gold, b, []string{"13292.141"}).AllAssignedAgreement["target_formula"]; got != 1 {
		t.Errorf("AgreeAssigned, the gold's accepted reading: %v, want 1", got)
	}
}

// Annotators cannot take the names a run gives the gold and a verdict's other
// choices: the gold's side of an agreement is the one so named (D115).
func TestReservedAnnotatorNames(t *testing.T) {
	for _, n := range []string{"gold", "Gold", "reviewer", "none", "unsure", "gold!"} {
		if err := checkResultNames(Settings{Annotators: []llm.Profile{{Name: n}}}); err == nil {
			t.Errorf("an annotator named %q was accepted", n)
		}
	}
	for _, n := range []string{"opus", "gold-b", "a"} {
		if err := checkResultNames(Settings{Annotators: []llm.Profile{{Name: n}}}); err != nil {
			t.Errorf("an annotator named %q: %v", n, err)
		}
	}
}

// D118, completed after its review (E4): the fields that apply only somewhere
// are left out elsewhere, never null, and an other or none instance binds no
// variable. WAG's check of a reply says so, as validate.py does; the gold has
// none of these.
func TestFieldsThatApplyOnlySomewhere(t *testing.T) {
	d, c := builtin(t)
	gold := clone(t, d.Gold)
	for _, id := range d.IDs() {
		for _, p := range c.CheckIn(gold[id], d, gold, 2) {
			if strings.Contains(p, "at all") || strings.Contains(p, "binds no variable") {
				t.Errorf("the gold's %s: %s", id, p)
			}
		}
	}
	for _, tc := range []struct {
		name, claim, want string
		plant             func(a Annotation)
	}{
		{"a null move", "13292.7", "R16 role.move is None: side_effect or alternative_means", func(a Annotation) { a["role"].(map[string]any)["move"] = nil }},
		{"another move", "13292.7", "R16 role.move is 'mitigation': side_effect or alternative_means", func(a Annotation) { a["role"].(map[string]any)["move"] = "mitigation" }},
		{"a null label", "13292.7", "R16 13292.7#1.label is not text", func(a Annotation) { inst(a, 0)["label"] = nil }},
		{"a null note", "13292.7", "R16 13292.7#1.note is not text", func(a Annotation) { inst(a, 0)["note"] = nil }},
		{"a null comparison", "13292.7", "R16 13292.7#1.comparison is not text", func(a Annotation) { inst(a, 0)["comparison"] = nil }},
		{"a none instance's binding", "13292.202", "is none, which binds no variable", func(a Annotation) {
			inst(a, 0)["bindings"] = map[string]any{"A": "tax_meat"}
		}},
	} {
		b := clone(t, d.Gold)
		tc.plant(b[tc.claim])
		if got := problemsWith(c.CheckIn(b[tc.claim], d, b, 2), tc.want); len(got) != 1 {
			t.Errorf("%s: %v, want one problem saying %q", tc.name, c.CheckIn(b[tc.claim], d, b, 2), tc.want)
		}
	}
	// A move that applies is kept.
	b := clone(t, d.Gold)
	b["13292.7"]["role"].(map[string]any)["move"] = "side_effect"
	if got := problemsWith(c.CheckIn(b["13292.7"], d, b, 2), "role.move"); len(got) != 0 {
		t.Errorf("a side_effect move: %v", got)
	}
}
