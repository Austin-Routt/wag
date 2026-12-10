package carneades

import (
	"os"
	"reflect"
	"regexp"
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

// divisionParts argues, from an accepted property of a whole, that every member of the team has it (Woods and
// Walton's example of a divisionally hereditary property, 1982, p. 207), the scheme's assumption presumed by the
// proponent as the game presumes it (game.applyAction: it holds until it is asked about), and says whether that is
// in.
func divisionParts(t *testing.T, a *Adapter) (string, caes.Label) {
	t.Helper()
	b := map[string]string{"A": "team", "P": "canadian"}
	c3assume(a, "has_property(team,canadian)")
	arg := c3arg(t, a, "pro", "division_generic", b, "all_parts_property(team,canadian)")
	bind := regexp.MustCompile(`\b[A-Z][A-Za-z0-9_]*\b`)
	for _, f := range a.schemeMap["division_generic"].Assumptions {
		stmt := bind.ReplaceAllStringFunc(f, func(v string) string {
			if x, ok := b[v]; ok {
				return x
			}
			return v
		})
		if _, err := a.AddPresumption("pro", stmt, w); err != nil {
			t.Fatal(err)
		}
	}
	a.Evaluate()
	return arg, c3lab(a, "all_parts_property(team,canadian)")
}

// D042 (applied with D154): division runs from the whole to its parts, composition's two statements the other way
// round (Woods and Walton 1982, p. 208), and its own assumption is what the compendium's 10.1 CQ1 asks: whether the
// property passes from this whole to its parts. Asked, the question takes the conclusion out of in until the
// proponent backs the heredity. The planted control: on the walton.yml of before (the frozen format-1 copy),
// division_generic had composition's formulas, so the accepted whole's property leaves the parts' out.
func TestD042DivisionRunsFromTheWholeToItsParts(t *testing.T) {
	a := c3(t)
	s := a.schemeMap["division_generic"]
	if !reflect.DeepEqual(s.Premises, []string{"has_property(A,P)"}) || !reflect.DeepEqual(s.Conclusions, []string{"all_parts_property(A,P)"}) ||
		!reflect.DeepEqual(s.Assumptions, []string{"divisionally_hereditary(A,P)"}) {
		t.Fatalf("division_generic: premises %v, assumptions %v, conclusions %v", s.Premises, s.Assumptions, s.Conclusions)
	}
	arg, got := divisionParts(t, a)
	if got != caes.In {
		t.Fatalf("all the parts from the whole, its heredity presumed: %v, want in", got)
	}
	if _, err := a.RaiseQuestion("critic", arg, LocusPremise, "divisionally_hereditary(team,canadian)", w, caes.PE); err != nil {
		t.Fatal(err)
	}
	a.Evaluate()
	if got := c3lab(a, "all_parts_property(team,canadian)"); got == caes.In {
		t.Errorf("all the parts are in once the heredity is asked about (heredity %v)", c3lab(a, "divisionally_hereditary(team,canadian)"))
	}
	if _, got := divisionParts(t, libraryBeforeD014(t)); got == caes.In {
		t.Errorf("control: before the repair, the whole's property made all the parts' in")
	}
}
