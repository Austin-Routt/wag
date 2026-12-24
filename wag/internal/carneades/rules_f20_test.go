package carneades

import (
	"encoding/json"
	"os"
	"reflect"
	"testing"

	caes "github.com/carneades/carneades-4/src/engine/caes"
)

// The rule family (proposal D019-D020-D024-D026, version 6; decisions D019,
// D020, D024-D026 and D104-D108), in the engine, on walton.yml as changed,
// every argument at the same weight (the proposal's engine effect, written
// before these tests ran). Each exception names what it blocks: defeasible
// modus ponens's rule, the established rule's rule and conclusion, the
// regulative rule's agent and act; the bridge carries an exceptional case
// whose waiver takes effect to the established rule's exception; the
// precedent slope meets the exceptional case's premise for its own rule; the
// actor form's conclusion is the regulative rule's; the exceptional case's
// major premise is general; rule_prescriptive's conclusion is rebutted by
// ¬is_required(C). On the frozen format-1 walton.yml, the planted control:
// the 0-ary excuse undercut every agent's argument.

// f20tie makes stmt an issue and gives it a pro and a con argument of the same
// weight, as a premise attack in the game does (opposingPosition): a tie, so
// stmt is not In.
func f20tie(t *testing.T, a *Adapter, stmt string) {
	t.Helper()
	if _, err := a.MakeIssue(stmt, caes.PE); err != nil {
		t.Fatal(err)
	}
	c3argue(t, a, "pro", stmt)
	c3argue(t, a, "critic", "¬"+stmt)
}

// established is an established-rule argument of owner's for rule r and
// conclusion c, its premises and assumption assumed.
func established(t *testing.T, a *Adapter, owner, r, c string) string {
	t.Helper()
	c3assume(a, "has_conclusion("+r+","+c+")", "applicable("+r+")", "valid("+r+")")
	return c3arg(t, a, owner, "established_rule", map[string]string{"R": r, "C": c}, c)
}

// exceptionalCase is an argument for an exceptional case of rule r at case x,
// its premises and assumption assumed unless skip names one.
func exceptionalCase(t *testing.T, a *Adapter, owner, r, x string, skip ...string) string {
	t.Helper()
	for _, s := range []string{"waivable_for_exceptions(" + r + ")", "case_exception(" + r + "," + x + ")", "exception_backed(" + r + "," + x + ")"} {
		skipped := false
		for _, k := range skip {
			skipped = skipped || k == s
		}
		if !skipped {
			c3assume(a, s)
		}
	}
	return c3arg(t, a, owner, "exceptional", map[string]string{"R": r, "X": x}, "rule_waived("+r+","+x+")")
}

func TestRuleF20DefeasibleModusPonensExceptionNamesItsRule(t *testing.T) {
	a := c3(t)
	c3assume(a, "card_paid", "defeasibly_implies(card_paid,payment_recorded)", "defeasibly_implies(card_paid,receipt_issued)")
	recorded := c3arg(t, a, "pro", "defeasible_modus_ponens", map[string]string{"A": "card_paid", "B": "payment_recorded"}, "payment_recorded")
	receipt := c3arg(t, a, "pro", "defeasible_modus_ponens", map[string]string{"A": "card_paid", "B": "receipt_issued"}, "receipt_issued")
	if got := c3exceptions(a, recorded); !reflect.DeepEqual(got, []string{"rule_excepted(card_paid,payment_recorded)"}) {
		t.Fatalf("the step to the record has the exceptions %v", got)
	}
	c3argue(t, a, "critic", "rule_excepted(card_paid,payment_recorded)")
	a.Evaluate()
	if c3undercut(a, recorded) != caes.In || c3undercut(a, receipt) == caes.In {
		t.Fatalf("an exception to one rule from card_paid undercuts that step %v (want In) and the other %v (want not In)",
			c3undercut(a, recorded), c3undercut(a, receipt))
	}
	if c3lab(a, "payment_recorded") == caes.In || c3lab(a, "receipt_issued") != caes.In {
		t.Fatalf("after the exception: payment_recorded %v (want not In), receipt_issued %v (want In)",
			c3lab(a, "payment_recorded"), c3lab(a, "receipt_issued"))
	}
}

func TestRuleF20EstablishedRuleExceptionsNameRuleAndConclusion(t *testing.T) {
	a := c3(t)
	r1 := established(t, a, "p1", "dress_code", "wear_helmet")
	r2 := established(t, a, "p2", "site_rule", "wear_helmet")
	other := established(t, a, "p3", "dress_code", "wear_boots")
	if got := c3exceptions(a, r1); !reflect.DeepEqual(got, []string{"conflicting_or_overriding_rule(dress_code,wear_helmet)",
		"rule_exception_or_excuse(dress_code,wear_helmet)"}) {
		t.Fatalf("the established rule's exceptions: %v", got)
	}
	c3argue(t, a, "critic", "conflicting_or_overriding_rule(dress_code,wear_helmet)")
	a.Evaluate()
	if c3undercut(a, r1) != caes.In || c3undercut(a, r2) == caes.In || c3undercut(a, other) == caes.In {
		t.Fatalf("an overriding rule for dress_code at wear_helmet undercuts that application %v (want In), another rule's "+
			"for the same conclusion %v and the same rule's for another conclusion %v (want neither In)",
			c3undercut(a, r1), c3undercut(a, r2), c3undercut(a, other))
	}
	if c3lab(a, "wear_helmet") != caes.In {
		t.Fatalf("wear_helmet, which another rule's argument still supports, is %v", c3lab(a, "wear_helmet"))
	}
	c3argue(t, a, "critic", "rule_exception_or_excuse(site_rule,wear_helmet)")
	a.Evaluate()
	if c3undercut(a, r2) != caes.In || c3lab(a, "wear_helmet") == caes.In || c3lab(a, "wear_boots") != caes.In {
		t.Fatalf("with both applications to wear_helmet undercut: site rule %v, wear_helmet %v (want not In), wear_boots %v (want In)",
			c3undercut(a, r2), c3lab(a, "wear_helmet"), c3lab(a, "wear_boots"))
	}
}

// The bridge (D108, choice (C5)): an exceptional case for R and X whose waiver
// takes effect undercuts R's argument for the conclusion about X, and not
// another rule's; a refusal under the grantor's discretion, against the
// waiver's effect, leaves the case's being waivable In and R's argument
// standing.
func TestRuleF20BridgeCarriesTheWaiverToTheException(t *testing.T) {
	for _, refused := range []bool{false, true} {
		a := c3(t)
		zero := established(t, a, "board", "zero_rule", "paper_scores_zero")
		other := established(t, a, "board", "resit_rule", "paper_scores_zero")
		exceptionalCase(t, a, "ana", "zero_rule", "anas_paper")
		c3assume(a, "case_of(paper_scores_zero,anas_paper)")
		if refused {
			f20tie(t, a, "waiver_takes_effect(zero_rule,anas_paper)")
		} else {
			c3assume(a, "waiver_takes_effect(zero_rule,anas_paper)")
		}
		c3arg(t, a, "ana", "bridge_from_exceptional_case", map[string]string{"R": "zero_rule", "X": "anas_paper", "C": "paper_scores_zero"},
			"rule_exception_or_excuse(zero_rule,paper_scores_zero)")
		a.Evaluate()
		if c3lab(a, "rule_waived(zero_rule,anas_paper)") != caes.In {
			t.Fatalf("refused %v: the exceptional case is %v", refused, c3lab(a, "rule_waived(zero_rule,anas_paper)"))
		}
		if got := c3undercut(a, zero); (got == caes.In) == refused {
			t.Fatalf("refused %v: the zero rule's argument is undercut %v", refused, got)
		}
		if c3undercut(a, other) == caes.In {
			t.Fatalf("refused %v: another rule's argument for the same conclusion is undercut", refused)
		}
	}
}

// D108's tie is case_of(C,X), the conclusion before the case: with
// case_of(x1,c1) alone the bridge for r1 and x1 does not reach r1's argument
// for c1 (a mutation of version 1 that the proposal check accepted).
func TestRuleF20BridgeTieIsTheConclusionThenTheCase(t *testing.T) {
	for _, right := range []bool{true, false} {
		a := c3(t)
		arg := established(t, a, "p", "r1", "c1")
		exceptionalCase(t, a, "q", "r1", "x1")
		c3assume(a, "waiver_takes_effect(r1,x1)")
		if right {
			c3assume(a, "case_of(c1,x1)")
		} else {
			c3assume(a, "case_of(x1,c1)")
		}
		c3arg(t, a, "q", "bridge_from_exceptional_case", map[string]string{"R": "r1", "X": "x1", "C": "c1"}, "rule_exception_or_excuse(r1,c1)")
		a.Evaluate()
		if got := c3undercut(a, arg); (got == caes.In) != right {
			t.Fatalf("with case_of in the right order %v, r1's argument for c1 is undercut %v", right, got)
		}
	}
}

// Point (a): the precedent slope concludes ¬case_exception(R,C0), so it meets
// the exceptional case's premise for its own rule and not another rule's.
func TestRuleF20PrecedentSlopeMeetsTheExceptionalCaseForItsRule(t *testing.T) {
	a := c3(t)
	exceptionalCase(t, a, "pro", "deadline_rule", "first_paper", "case_exception(deadline_rule,first_paper)")
	exceptionalCase(t, a, "pro", "fee_rule", "first_paper")
	if _, err := a.MakeIssue("case_exception(deadline_rule,first_paper)", caes.PE); err != nil {
		t.Fatal(err)
	}
	c3argue(t, a, "pro", "case_exception(deadline_rule,first_paper)")
	c3assume(a, "claimed_exception(first_paper,deadline_rule)", "sets_precedent(first_paper,second_paper,deadline_rule)",
		"precedent_chain(second_paper,every_paper,deadline_rule)", "intolerable_exception(every_paper,deadline_rule)")
	c3arg(t, a, "con", "precedent_slippery_slope", map[string]string{"C0": "first_paper", "C1": "second_paper", "Cn": "every_paper",
		"R": "deadline_rule"}, "¬case_exception(deadline_rule,first_paper)")
	a.Evaluate()
	if c3lab(a, "rule_waived(deadline_rule,first_paper)") == caes.In || c3lab(a, "rule_waived(fee_rule,first_paper)") != caes.In {
		t.Fatalf("after the slope: the deadline rule's exceptional case %v (want not In), the fee rule's %v (want In)",
			c3lab(a, "rule_waived(deadline_rule,first_paper)"), c3lab(a, "rule_waived(fee_rule,first_paper)"))
	}
}

// D105: the excuse names the agent and the act, so it undercuts that agent's
// regulative-rule argument and leaves another agent's standing.
func TestRuleF20RegulativeExcuseIsTheAgents(t *testing.T) {
	a := c3(t)
	c3assume(a, "obligatory(second_check)", "do_obligator", "addressee_of(night_pharmacist,second_check)",
		"addressee_of(day_pharmacist,second_check)")
	night := c3arg(t, a, "p", "regulative_rule", map[string]string{"A": "night_pharmacist", "X": "second_check"}, "must_do(night_pharmacist,second_check)")
	day := c3arg(t, a, "p", "regulative_rule", map[string]string{"A": "day_pharmacist", "X": "second_check"}, "must_do(day_pharmacist,second_check)")
	if got := c3exceptions(a, night); !reflect.DeepEqual(got, []string{"excuse_or_overriding_duty(night_pharmacist,second_check)"}) {
		t.Fatalf("the regulative rule's exceptions: %v", got)
	}
	c3argue(t, a, "critic", "excuse_or_overriding_duty(night_pharmacist,second_check)")
	a.Evaluate()
	if c3undercut(a, night) != caes.In || c3undercut(a, day) == caes.In {
		t.Fatalf("the night pharmacist's excuse undercuts that argument %v (want In) and the day pharmacist's %v (want not In)",
			c3undercut(a, night), c3undercut(a, day))
	}
	if c3lab(a, "must_do(day_pharmacist,second_check)") != caes.In {
		t.Fatalf("the day pharmacist's obligation is %v", c3lab(a, "must_do(day_pharmacist,second_check)"))
	}
}

// D025: the actor and action form concludes must_do(P,A), the regulative
// rule's statement, so one rebuttal meets both.
func TestRuleF20ActorFormMeetsTheRegulativeRule(t *testing.T) {
	a := c3(t)
	c3assume(a, "established_action_rule(night_shift,alarm_rule,femi,test_alarms)",
		"established_action_warrant(night_shift,alarm_rule,femi,test_alarms)",
		"obligatory(test_alarms)", "do_obligator", "addressee_of(femi,test_alarms)")
	actor := c3arg(t, a, "p", "established_rule_actor", map[string]string{"C": "night_shift", "R": "alarm_rule", "P": "femi",
		"A": "test_alarms"}, "must_do(femi,test_alarms)")
	reg := c3arg(t, a, "p", "regulative_rule", map[string]string{"A": "femi", "X": "test_alarms"}, "must_do(femi,test_alarms)")
	if x, y := a.Graph.Arguments[actor].Conclusion, a.Graph.Arguments[reg].Conclusion; x == nil || x != y {
		t.Fatalf("the two forms conclude different statements: %v, %v", x, y)
	}
	if _, err := a.MakeIssue("must_do(femi,test_alarms)", caes.PE); err != nil {
		t.Fatal(err)
	}
	c3argue(t, a, "critic", "¬must_do(femi,test_alarms)")
	a.Evaluate()
	if c3lab(a, "must_do(femi,test_alarms)") == caes.In {
		t.Fatalf("one rebuttal at the same weight leaves the obligation %v", c3lab(a, "must_do(femi,test_alarms)"))
	}
}

// Choice (C1): the exceptional case's major premise is general, about R and any
// case: a counter to it defeats R's exceptional cases, every one, and no other
// rule's.
func TestRuleF20ExceptionalMajorPremiseIsGeneral(t *testing.T) {
	a := c3(t)
	exceptionalCase(t, a, "pro", "zero_rule", "anas_paper", "waivable_for_exceptions(zero_rule)")
	exceptionalCase(t, a, "pro", "zero_rule", "bens_paper", "waivable_for_exceptions(zero_rule)")
	exceptionalCase(t, a, "pro", "fee_rule", "anas_paper")
	f20tie(t, a, "waivable_for_exceptions(zero_rule)")
	a.Evaluate()
	for _, x := range []string{"anas_paper", "bens_paper"} {
		if got := c3lab(a, "rule_waived(zero_rule,"+x+")"); got == caes.In {
			t.Fatalf("the counter to the zero rule's major premise leaves its case %s %v", x, got)
		}
	}
	if got := c3lab(a, "rule_waived(fee_rule,anas_paper)"); got != caes.In {
		t.Fatalf("another rule's exceptional case is %v", got)
	}
}

// Choice (C3): rule_prescriptive concludes is_required(C), walton.yml's
// statement, which a rebuttal that C is not required meets.
func TestRuleF20RulePrescriptiveIsRebuttedByNotRequired(t *testing.T) {
	a := c3(t)
	c3assume(a, "rule_conduct(beef_impact_greater,tax_beef_higher)", "case(beef_impact_greater)")
	c3arg(t, a, "pro", "rule_prescriptive", map[string]string{"A": "beef_impact_greater", "C": "tax_beef_higher"}, "is_required(tax_beef_higher)")
	a.Evaluate()
	if got := c3lab(a, "is_required(tax_beef_higher)"); got != caes.In {
		t.Fatalf("the prescriptive form's conclusion is %v before any rebuttal", got)
	}
	if _, err := a.MakeIssue("is_required(tax_beef_higher)", caes.PE); err != nil {
		t.Fatal(err)
	}
	c3argue(t, a, "con", "¬is_required(tax_beef_higher)")
	a.Evaluate()
	if got := c3lab(a, "is_required(tax_beef_higher)"); got == caes.In {
		t.Fatalf("a rebuttal at the same weight leaves the conduct required: %v", got)
	}
}

// D106: links.json maps 55.1's CQ1 of established_rule to has_conclusion(R,C)
// and applicable(R), and each is a premise of the engine's established-rule
// argument, so an argument against either takes its conclusion out (a
// mutation of version 1 that the proposal check accepted).
func TestRuleF20EstablishedRuleCQ1MapsBothPremises(t *testing.T) {
	b, err := os.ReadFile("../../../docs/scheme-registry/links.json")
	if err != nil {
		t.Fatal(err)
	}
	var f struct {
		Entries []struct {
			Number string `json:"number"`
			Links  []struct {
				ID    string `json:"id"`
				CQMap []struct {
					CQ     string `json:"cq"`
					Walton []struct {
						Formula string `json:"formula"`
						Locus   string `json:"locus"`
					} `json:"walton"`
				} `json:"cq_map"`
			} `json:"walton_links"`
		} `json:"entries"`
	}
	if err := json.Unmarshal(b, &f); err != nil {
		t.Fatal(err)
	}
	var cq1 []string
	for _, e := range f.Entries {
		for _, l := range e.Links {
			if e.Number == "55.1" && l.ID == "established_rule" {
				for _, m := range l.CQMap {
					if m.CQ == "CQ1" {
						for _, w := range m.Walton {
							cq1 = append(cq1, w.Formula+" "+w.Locus)
						}
					}
				}
			}
		}
	}
	if want := []string{"has_conclusion(R,C) premise", "applicable(R) premise"}; !reflect.DeepEqual(cq1, want) {
		t.Fatalf("links.json maps 55.1 CQ1 of established_rule to %v, want %v", cq1, want)
	}
	for _, p := range []string{"has_conclusion(r1,c1)", "applicable(r1)"} {
		a := c3(t)
		for _, q := range []string{"has_conclusion(r1,c1)", "applicable(r1)", "valid(r1)"} {
			if q != p {
				c3assume(a, q)
			}
		}
		c3arg(t, a, "p", "established_rule", map[string]string{"R": "r1", "C": "c1"}, "c1")
		f20tie(t, a, p)
		a.Evaluate()
		if got := c3lab(a, "c1"); got == caes.In {
			t.Fatalf("an argument against the premise %s leaves the conclusion %v", p, got)
		}
	}
}

// The planted control, on the walton.yml the format-1 gold is checked against
// (frozen): the 0-ary excuse is one statement, so one argument for it
// undercuts every agent's regulative-rule argument.
func TestRuleF20ZeroAryExcuseUndercutEveryAgent(t *testing.T) {
	b, err := os.ReadFile("../../../docs/kialo-batch2/format1/walton.yml")
	if err != nil {
		t.Fatal(err)
	}
	a, err := NewAdapterFromYAML(b)
	if err != nil {
		t.Fatal(err)
	}
	var ids []string
	for _, ag := range []string{"night_pharmacist", "day_pharmacist"} {
		ids = append(ids, c3arg(t, a, "p", "regulative_rule", map[string]string{"A": ag, "X": "second_check"}, "must_do("+ag+",second_check)"))
	}
	if got := c3exceptions(a, ids[0]); !reflect.DeepEqual(got, []string{"excuse"}) {
		t.Fatalf("the frozen walton.yml's regulative rule has the exceptions %v", got)
	}
	c3argue(t, a, "critic", "excuse")
	a.Evaluate()
	for i, id := range ids {
		if c3undercut(a, id) != caes.In {
			t.Fatalf("argument %d: the 0-ary excuse does not undercut it (%v)", i, c3undercut(a, id))
		}
	}
}
