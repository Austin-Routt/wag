package carneades

import (
	"os"
	"reflect"
	"testing"

	caes "github.com/carneades/carneades-4/src/engine/caes"
)

// The walton.yml of before the repair (proposal D014-D054): the frozen format-1 copy, whose from_example concludes
// the particular case and whose falsification concludes the negated event.
func libraryBeforeD014(t *testing.T) *Adapter {
	t.Helper()
	b, err := os.ReadFile("../../../docs/kialo-batch2/format1/walton.yml")
	if err != nil {
		t.Fatal(err)
	}
	a, err := NewAdapterFromYAML(b)
	if err != nil {
		t.Fatal(err)
	}
	return a
}

// fromExampleRule argues, from an accepted case that is typical (its assumption granted), for the rule a firm's
// four-day week gives, and says whether the rule is in.
func fromExampleRule(t *testing.T, a *Adapter) (string, caes.Label) {
	t.Helper()
	c3assume(a, "has_properties(firm,four_day_week,steady_output)", "typical_example(firm)")
	arg := c3arg(t, a, "pro", "from_example", map[string]string{"A": "firm", "P1": "four_day_week", "P2": "steady_output"},
		"usually_properties(four_day_week,steady_output)")
	a.Evaluate()
	return arg, c3lab(a, "usually_properties(four_day_week,steady_output)")
}

// D014: from_example concludes the rule from its case, and a circumstance peculiar to the case undercuts it. The
// planted control: on the walton.yml of before, the accepted case is the scheme's conclusion, not its premise, so the
// same argument leaves the rule out.
func TestD014FromExampleConcludesTheRuleFromItsCase(t *testing.T) {
	a := c3(t)
	s := a.schemeMap["from_example"]
	if !reflect.DeepEqual(s.Conclusions, []string{"usually_properties(P1,P2)"}) {
		t.Fatalf("from_example concludes %v", s.Conclusions)
	}
	arg, got := fromExampleRule(t, a)
	if got != caes.In {
		t.Fatalf("the rule from an accepted case: %v, want in", got)
	}
	c3argue(t, a, "critic", "impair_general(firm)")
	a.Evaluate()
	if c3undercut(a, arg) != caes.In || c3lab(a, "usually_properties(four_day_week,steady_output)") == caes.In {
		t.Errorf("a circumstance peculiar to the case leaves the rule in (undercutter %v)", c3undercut(a, arg))
	}
	if _, got := fromExampleRule(t, libraryBeforeD014(t)); got == caes.In {
		t.Errorf("control: before the repair, the accepted case made the rule in")
	}
}

// D054: falsification concludes against the hypothesis, with verification's assumption, so that it opposes a
// verification argument for the same hypothesis; before the repair it concluded the negated event, which its own
// premise reports.
func TestD054FalsificationConcludesAgainstTheHypothesis(t *testing.T) {
	a := c3(t)
	fal, ver := a.schemeMap["evidence_hypothesis_falsification"], a.schemeMap["evidence_hypothesis_verification"]
	if !reflect.DeepEqual(fal.Conclusions, []string{"¬H"}) {
		t.Errorf("falsification concludes %v", fal.Conclusions)
	}
	if !reflect.DeepEqual(fal.Assumptions, ver.Assumptions) || !reflect.DeepEqual(fal.Assumptions, []string{"sufficient_correlation(H,A)"}) {
		t.Errorf("falsification assumes %v, verification %v", fal.Assumptions, ver.Assumptions)
	}
	before := libraryBeforeD014(t).schemeMap["evidence_hypothesis_falsification"]
	if !reflect.DeepEqual(before.Conclusions, []string{"¬A"}) {
		t.Errorf("control: before the repair, falsification concluded %v", before.Conclusions)
	}
	// A verification argument for h1, its premises and assumption granted, makes h1 in; a falsification argument
	// against it at equal weight, its premises and assumption granted too, takes h1 out of in.
	c3assume(a, "hypothesis_event(h1,e2)", "event_true(e2)", "sufficient_correlation(h1,e2)")
	c3arg(t, a, "pro", "evidence_hypothesis_verification", map[string]string{"H": "h1", "A": "e2"}, "h1")
	a.Evaluate()
	if got := c3lab(a, "h1"); got != caes.In {
		t.Fatalf("h1 from a verification alone: %v, want in", got)
	}
	c3assume(a, "hypothesis_event(h1,e1)", "event_false(e1)", "sufficient_correlation(h1,e1)")
	c3arg(t, a, "con", "evidence_hypothesis_falsification", map[string]string{"H": "h1", "A": "e1"}, "¬h1")
	a.Evaluate()
	if c3lab(a, "h1") == caes.In {
		t.Errorf("h1 is in against an equal falsification")
	}
}
