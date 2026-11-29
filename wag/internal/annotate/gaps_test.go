package annotate

import (
	"strings"
	"testing"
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

// D115: only a gold's item (one with an adjudication) has accepted readings
// that agreement honours. An annotator's item that lists its own cannot earn
// agreement with them: at a third place, listing the gold's target among its
// readings, it still disagrees on the target.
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
	p := agree("gold", "annotator", ga, gb, gold, b)
	if got := p.Fields["target_formula"]; got.N != 1 || got.Agreement != 0 {
		t.Errorf("an annotator's own accepted reading counted: target_formula %+v, want 0 over 1", got)
	}
	// The same item with an adjudication is a gold's, and its reading counts.
	b["13292.141"]["adjudication"] = map[string]any{}
	p = agree("gold", "gold-b", ga, gb, gold, b)
	if got := p.Fields["target_formula"]; got.Agreement != 1 {
		t.Errorf("a gold's accepted reading: target_formula %+v, want 1", got)
	}
}
