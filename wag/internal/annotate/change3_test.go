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
