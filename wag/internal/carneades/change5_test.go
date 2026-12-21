package carneades

import (
	"testing"

	"github.com/carneades/carneades-4/src/engine/caes"
)

// Change 5 (proposal D173): parallel_argument_refutation's undercut(A) and
// treat_alike's ¬decides(R,C1) are undercutters at the inference of the
// argument they answer (role undercutter, target part inference, its instance
// named). The engine undercuts the argument the target names, whatever the
// undercutter's conclusion formula: that argument loses its support, and a
// second argument for the same conclusion keeps it In, as for OC18's
// undercutter (TestConsequencesAppealUndercutsOneArgument). It does not, and
// cannot, check that the undercutter's premises name the argument its target
// names (the refutation's A, treat_alike's R and C1): the engine reads the
// target, not the constants in the premises. A record ties them only by the
// guidelines' binding rule (§3), which no validator checks.
func TestChange5UndercuttersReachOneArgument(t *testing.T) {
	for _, u := range []struct {
		scheme   string
		premises []string
	}{
		{"parallel_argument_refutation", []string{
			"same_form(no_operation_argument,implant_risk_argument)",
			"acceptable_premises(no_operation_argument)",
			"unacceptable_conclusion(no_operation_argument)"}},
		{"treat_alike", []string{
			"applied_to(risk_rule,offering_implant)",
			"¬applied_to(risk_rule,offering_operations)",
			"alike_for(offering_implant,offering_operations,risk_rule)"}},
	} {
		a := c3(t)
		c3assume(a, "brings_about(offering_implant,surgical_risk)", "bad(surgical_risk)",
			"brings_about(offering_implant,high_cost)", "bad(high_cost)")
		answered := c3arg(t, a, "con1", "negative_consequences", map[string]string{"A": "offering_implant", "G": "surgical_risk"}, "¬should_be_performed(offering_implant)")
		other := c3arg(t, a, "con2", "negative_consequences", map[string]string{"A": "offering_implant", "G": "high_cost"}, "¬should_be_performed(offering_implant)")
		c3assume(a, u.premises...)
		if _, err := a.AddUndercutter("critic", u.scheme, answered, u.premises, w); err != nil {
			t.Fatal(u.scheme, err)
		}
		a.Evaluate()
		if c3undercut(a, answered) != caes.In || c3undercut(a, other) == caes.In {
			t.Errorf("%s: the answered argument's undercutter is %v, the other's %v", u.scheme, c3undercut(a, answered), c3undercut(a, other))
		}
		if got := c3lab(a, "¬should_be_performed(offering_implant)"); got != caes.In {
			t.Errorf("%s: the conclusion the other argument supports is %v", u.scheme, got)
		}
	}
}
