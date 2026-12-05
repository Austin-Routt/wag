package annotate

import (
	"testing"
)

// Change 3's record fields and the thesis's kind (docs/kialo-protocol.md, K18;
// the build spec of revision 3, §1.7) in the Go check, which is validate.py's
// check of an annotator's record: the narrative form (D133), the proposed
// atoms (D142, as amended), the case record's thesis kind with R14 by kind
// (D140 (d)), and a declared contrary in R20's "against" (D138, D140 (d)).
// test_validate.py has the same cases; TestCheckInAgreesWithValidatePy and
// TestKindsAgreeWithValidatePy run both checks on the same files.

// annotatorGold is the gold as the parity test reads it: an annotator's file
// of its records, without the verifications and accepted readings that are a
// gold's.
func annotatorGold(t *testing.T, d *Dataset) map[string]Annotation {
	t.Helper()
	set := clone(t, d.Gold)
	for _, a := range set {
		delete(a, "verified")
		if tg, ok := a["target"].(map[string]any); ok {
			delete(tg, "accepted")
		}
	}
	return set
}

// Cases NF1 and NF2 (test_validate.py): the narrative form is optional, and
// one of four when it is given (D133).
func TestNarrativeForm(t *testing.T) {
	d, c := builtin(t)
	set := annotatorGold(t, d)
	a := set["13292.7"]
	if got := c.CheckIn(a, d, set, 2); len(got) > 0 {
		t.Fatalf("13292.7 as the gold has it: %q", got)
	}
	for _, form := range []string{"story", "anecdote", "example", "none"} {
		a["narrative_form"] = form
		if got := c.CheckIn(a, d, set, 2); len(got) > 0 {
			t.Errorf("narrative_form %q: %q", form, got)
		}
	}
	for _, v := range []any{"parable", "Story", "", " ", nil, float64(5), []any{"story"}, map[string]any{"form": "story"}} {
		a["narrative_form"] = v
		want := []string{"R16 narrative_form is " + pyRepr(v) + ": story, anecdote, example or none (D133)"}
		if got := c.CheckIn(a, d, set, 2); !equalStrings(got, want) {
			t.Errorf("narrative_form %s: %q, want %q", jsonText(v), got, want)
		}
	}
}

// Cases PA1-PA5 (test_validate.py): an atom outside the lexicon is accepted
// only when the same record proposes it with its English, and a proposed atom
// is an atom the lexicon lacks (D142, as amended).
func TestProposedAtoms(t *testing.T) {
	d, c := builtin(t)
	const atom, gloss = "food_supply_shrinks", "less food is available to the people who need it"
	// 13292.36's food_security_decreased, an atom no other record names,
	// renamed to one the lexicon lacks, and proposed if propose.
	planted := func(propose bool) (map[string]Annotation, Annotation) {
		set := annotatorGold(t, d)
		a := set["13292.36"]
		for k, x := range a["instances"].([]any) {
			if p, _ := x.(map[string]any)["primary"].(bool); p {
				renameInRecord(a, k, "food_security_decreased", atom)
			}
		}
		if propose {
			a["proposed_atoms"] = map[string]any{atom: gloss}
		}
		return set, a
	}
	only := func(got []string, msg string) bool {
		for _, g := range got {
			if g != msg {
				return false
			}
		}
		return len(got) > 0
	}
	neither := "atom " + atom + " is neither in the lexicon nor proposed"
	if set, a := planted(true); len(c.CheckIn(a, d, set, 2)) > 0 {
		t.Errorf("PA1, proposed with its English: %q", c.CheckIn(a, d, set, 2))
	}
	if set, a := planted(false); !only(c.CheckIn(a, d, set, 2), neither) {
		t.Errorf("PA2, not proposed: %q", c.CheckIn(a, d, set, 2))
	}
	// PA3: another record's proposal does not admit it; a proposal the record
	// does not use is no error.
	set, a := planted(false)
	set["13292.7"]["proposed_atoms"] = map[string]any{atom: gloss}
	if got := c.CheckIn(a, d, set, 2); !only(got, neither) {
		t.Errorf("PA3, proposed in 13292.7: %q", got)
	}
	if got := c.CheckIn(set["13292.7"], d, set, 2); len(got) > 0 {
		t.Errorf("PA3, 13292.7's proposal: %q", got)
	}
	// PA4: an atom the lexicon has.
	set, a = planted(true)
	a["proposed_atoms"].(map[string]any)["tax_meat"] = "governments put a tax on meat"
	want := []string{"atom tax_meat is proposed, but the lexicon has it: a record proposes only an atom the lexicon lacks (D142)"}
	if got := c.CheckIn(a, d, set, 2); !equalStrings(got, want) {
		t.Errorf("PA4: %q, want %q", got, want)
	}
	// PA5: the field contract.
	noObject := "R16 proposed_atoms is not an object of the atoms the record proposes, each with its English, there only when it proposes one (D142)"
	notAtom := func(k string) string {
		return "R16 proposed_atoms names " + pyRepr(k) + ", which is not an atom: a lower-case letter, then lower-case letters, digits or _ (D142)"
	}
	noEnglish := "R16 proposed_atoms gives " + pyRepr(atom) + " no English: each proposed atom has its gloss (D142)"
	for _, tc := range []struct {
		value any
		want  string
	}{
		{map[string]any{}, noObject}, {[]any{atom}, noObject}, {atom, noObject}, {nil, noObject},
		{map[string]any{"Food_supply_shrinks": gloss}, notAtom("Food_supply_shrinks")},
		{map[string]any{"2nd_harvest_fails": gloss}, notAtom("2nd_harvest_fails")},
		{map[string]any{"_food_supply": gloss}, notAtom("_food_supply")},
		{map[string]any{"food supply": gloss}, notAtom("food supply")},
		{map[string]any{"food-supply": gloss}, notAtom("food-supply")},
		{map[string]any{"shrinks(food_supply)": gloss}, notAtom("shrinks(food_supply)")},
		{map[string]any{atom + "\n": gloss}, notAtom(atom + "\n")},
		{map[string]any{atom: ""}, noEnglish}, {map[string]any{atom: " \t"}, noEnglish},
		{map[string]any{atom: nil}, noEnglish}, {map[string]any{atom: float64(5)}, noEnglish},
		{map[string]any{atom: []any{gloss}}, noEnglish},
	} {
		set, a := planted(true)
		a["proposed_atoms"] = tc.value
		if got := c.CheckIn(a, d, set, 2); !equalStrings(got, []string{tc.want}) {
			t.Errorf("PA5, proposed_atoms %s: %q, want %q", jsonText(tc.value), got, tc.want)
		}
	}
}
