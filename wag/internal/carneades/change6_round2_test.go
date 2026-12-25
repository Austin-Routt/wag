package carneades

import (
	"os"
	"reflect"
	"strings"
	"testing"

	caes "github.com/carneades/carneades-4/src/engine/caes"
)

// Change 6 (a) after round 1 of its D047 review (2026-12-25; the workspace's
// verify/change6-2026-12-23/d047/read/VERIFY-REVIEW.md), in the engine, on
// the committed walton.yml (c3's library), every argument at the same weight:
// exception_to_rule's exception names the current case (X4, D186 #3) and
// illustration's conclusion names its rule and not the case (X5, D186 #4), so
// that two illustrations of one rule support one statement, each with a planted
// control on the frozen format-1 walton.yml, whose formulas named neither;
// definition_unfolding's assumption names the thing called by the term (X6,
// settled with X5's form on 2026-12-25 under the owner's rule of that day);
// an established rule's applicable(R) is one statement for every application
// of R, so that a denial about one case goes at has_conclusion(R,C) (RULES #1:
// a known property, pinned here; a formula of applicability that bears its
// case is the owner's choice, for change 7); and a conclusion C that is a
// structured proposition, a negation or a nested term, is carried as that
// term through has_conclusion(R,C), the established rule's two exceptions and
// the bridge's case_of(C,X) (RULES #9).

// format1 is an adapter on the frozen format-1 walton.yml (the planted
// controls', as TestRuleF20ZeroAryExcuseUndercutEveryAgent's).
func format1(t *testing.T) *Adapter {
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

// precedent is an exception_to_rule argument of owner's: rule r, the ruling
// of the precedent c, applied to the current case c2, concluding s, its
// premises assumed.
func precedent(t *testing.T, a *Adapter, owner, r, c, c2, s string) string {
	t.Helper()
	c3assume(a, "similar_to("+c+","+c2+")", "rule_of_case("+r+","+c+")", "has_conclusion("+r+","+s+")")
	return c3arg(t, a, owner, "exception_to_rule", map[string]string{"S": s, "C": c, "C2": c2, "R": r}, s)
}

// X4 (D186 #3): one rule, applied through one precedent to two current cases; an
// argument that the rule does not apply to one of them undercuts that
// application alone, and the other case's conclusion stays In.
func TestChange6R2ExceptionToRuleNamesTheCase(t *testing.T) {
	a := c3(t)
	ours := precedent(t, a, "tenants", "heating_rule", "council_case", "our_tenancy", "we_may_withhold_rent")
	theirs := precedent(t, a, "tenants", "heating_rule", "council_case", "their_tenancy", "they_may_withhold_rent")
	if got := c3exceptions(a, ours); !reflect.DeepEqual(got, []string{"difference_against(council_case,our_tenancy,we_may_withhold_rent)",
		"inapplicable_rule(heating_rule,our_tenancy)"}) {
		t.Fatalf("exception_to_rule's exceptions: %v", got)
	}
	c3argue(t, a, "landlord", "inapplicable_rule(heating_rule,our_tenancy)")
	a.Evaluate()
	if c3undercut(a, ours) != caes.In || c3undercut(a, theirs) == caes.In {
		t.Fatalf("that the rule does not apply to our tenancy undercuts that application %v (want In) and the one to theirs %v (want not In)",
			c3undercut(a, ours), c3undercut(a, theirs))
	}
	if c3lab(a, "we_may_withhold_rent") == caes.In || c3lab(a, "they_may_withhold_rent") != caes.In {
		t.Fatalf("after the exception: our conclusion %v (want not In), theirs %v (want In)",
			c3lab(a, "we_may_withhold_rent"), c3lab(a, "they_may_withhold_rent"))
	}

	// The planted control, on the frozen format-1 walton.yml: inapplicable_rule(R)
	// named the rule alone, so one argument that it does not apply undercut
	// both applications.
	f := format1(t)
	var old []string
	for _, s := range []string{"we_may_withhold_rent", "they_may_withhold_rent"} {
		c3assume(f, "similar_case(council_case)", "rule_of_case(heating_rule,council_case)", "has_conclusion(heating_rule,"+s+")")
		old = append(old, c3arg(t, f, "tenants", "exception_to_rule", map[string]string{"S": s, "C": "council_case", "R": "heating_rule"}, s))
	}
	if got := c3exceptions(f, old[0]); !reflect.DeepEqual(got, []string{"inapplicable_rule(heating_rule)", "relevant_differences(heating_rule,council_case)"}) {
		t.Fatalf("the frozen walton.yml's exception_to_rule has the exceptions %v", got)
	}
	c3argue(t, f, "landlord", "inapplicable_rule(heating_rule)")
	f.Evaluate()
	for i, id := range old {
		if c3undercut(f, id) != caes.In {
			t.Fatalf("control: application %d is not undercut by the rule-wide exception (%v)", i, c3undercut(f, id))
		}
	}
}

// X5 (D186 #4): one individual illustrating two rules concludes two statements,
// one for each rule, so that a rebuttal of one leaves the other In; and two
// individuals illustrating one rule conclude one statement, the rule's
// validity, which both support (6.2's conclusion is about the rule).
func TestChange6R2IllustrationNamesItsRule(t *testing.T) {
	a := c3(t)
	var ids, concl []string
	for _, r := range [][2]string{{"walked_every_day", "calm"}, {"a_sheepdog", "good_with_sheep"}} {
		c3assume(a, "usually_properties("+r[0]+","+r[1]+")", "same_properties(rex,"+r[0]+","+r[1]+")")
		c := "valid_rule(" + r[0] + "," + r[1] + ")"
		concl = append(concl, c)
		ids = append(ids, c3arg(t, a, "pro", "illustration", map[string]string{"Y": "rex", "P1": r[0], "P2": r[1]}, c))
	}
	if x, y := a.Graph.Arguments[ids[0]].Conclusion, a.Graph.Arguments[ids[1]].Conclusion; x == nil || x == y {
		t.Fatalf("the two illustrations conclude one statement: %v, %v", x, y)
	}
	if _, err := a.MakeIssue(concl[1], caes.PE); err != nil {
		t.Fatal(err)
	}
	c3argue(t, a, "con", "¬"+concl[1])
	a.Evaluate()
	if c3lab(a, concl[1]) == caes.In || c3lab(a, concl[0]) != caes.In {
		t.Fatalf("after a rebuttal of the sheepdog rule's illustration: it is %v (want not In), the other rule's %v (want In)",
			c3lab(a, concl[1]), c3lab(a, concl[0]))
	}

	// Two individuals illustrating one rule conclude one statement.
	b := c3(t)
	c3assume(b, "usually_properties(walked_every_day,calm)")
	var two []string
	for _, y := range []string{"rex", "fido"} {
		c3assume(b, "same_properties("+y+",walked_every_day,calm)")
		two = append(two, c3arg(t, b, "pro", "illustration", map[string]string{"Y": y, "P1": "walked_every_day", "P2": "calm"},
			"valid_rule(walked_every_day,calm)"))
	}
	if x, y := b.Graph.Arguments[two[0]].Conclusion, b.Graph.Arguments[two[1]].Conclusion; x == nil || x != y {
		t.Fatalf("two illustrations of one rule conclude two statements: %v, %v", x, y)
	}

	// The planted control: on the frozen format-1 walton.yml both
	// illustrations conclude valid_rule(rex), one statement.
	f := format1(t)
	var old []string
	for _, r := range [][2]string{{"walked_every_day", "calm"}, {"a_sheepdog", "good_with_sheep"}} {
		c3assume(f, "usually_properties(dogs,"+r[0]+","+r[1]+")", "same_properties(rex,"+r[0]+","+r[1]+")")
		old = append(old, c3arg(t, f, "pro", "illustration", map[string]string{"X": "dogs", "Y": "rex", "P1": r[0], "P2": r[1]}, "valid_rule(rex)"))
	}
	if x, y := f.Graph.Arguments[old[0]].Conclusion, f.Graph.Arguments[old[1]].Conclusion; x == nil || x != y {
		t.Fatalf("control: the frozen illustrations conclude two statements: %v, %v", x, y)
	}
}

// RULES #1 (the D047 review of change 6 (a), round 1): applicable(R), like
// valid(R), names R alone, so the established rule's applications to Ana's
// and to Ben's case share it. An argument against has_conclusion(r,c_ben),
// the place for a denial that the rule reaches Ben's case, leaves Ana's
// argument standing; one against applicable(r) takes out both. A known
// property of the decided formula (D106), pinned here.
func TestChange6R2EstablishedRuleSharesApplicability(t *testing.T) {
	const ana, ben = "ana_signs_her_guest_in", "ben_signs_his_guest_in"
	for _, attacked := range []string{"has_conclusion(guest_rule," + ben + ")", "applicable(guest_rule)"} {
		t.Run(attacked, func(t *testing.T) {
			a := c3(t)
			for _, q := range []string{"has_conclusion(guest_rule," + ana + ")", "has_conclusion(guest_rule," + ben + ")",
				"applicable(guest_rule)", "valid(guest_rule)"} {
				if q != attacked {
					c3assume(a, q)
				}
			}
			anas := c3arg(t, a, "club", "established_rule", map[string]string{"R": "guest_rule", "C": ana}, ana)
			bens := c3arg(t, a, "club", "established_rule", map[string]string{"R": "guest_rule", "C": ben}, ben)
			shared := a.Graph.Statements["applicable(guest_rule)"]
			if shared == nil || !hasPremise(a.Graph.Arguments[anas], shared) || !hasPremise(a.Graph.Arguments[bens], shared) {
				t.Fatal("the two applications do not share the statement applicable(guest_rule)")
			}
			f20tie(t, a, attacked)
			a.Evaluate()
			if got := c3lab(a, ben); got == caes.In {
				t.Fatalf("against %s, Ben's conclusion is still %v", attacked, got)
			}
			wantAna := attacked != "applicable(guest_rule)"
			if got := c3lab(a, ana); (got == caes.In) != wantAna {
				t.Fatalf("against %s, Ana's conclusion is %v (want In: %v)", attacked, got, wantAna)
			}
		})
	}
}

// RULES #9: a conclusion C that is a structured proposition, a negation or a
// nested term, as the game binds it from the statement an established-rule
// argument concludes (its answer variable C, S9), is carried as that term
// through has_conclusion(R,C) and both generic exceptions; a bridge answer at
// rule_exception_or_excuse(R,C), its R and C fixed by unification with that
// exception (S9's Fixed), carries it through case_of(C,X), concludes the very
// exception statement, and undercuts the argument; and an argument against
// has_conclusion(R,C), or for the other exception, takes it out too.
func TestChange6R2StructuredConclusionThroughTheRuleFamily(t *testing.T) {
	for _, tc := range []struct{ stmt, positive, term string }{
		{"¬pays(omar,fine_17)", "pays(omar,fine_17)", "not(pays(omar,fine_17))"},
		{"must_do(omar,pay(fine_17))", "must_do(omar,pay(fine_17))", "must_do(omar,pay(fine_17))"},
	} {
		for _, attack := range []string{"bridge", "conflicting rule", "has_conclusion"} {
			t.Run(tc.stmt+" "+attack, func(t *testing.T) {
				a := c3(t)
				a.AddStatement(tc.positive, tc.positive)
				ids, err := a.AnswerQuestion(Answer{Owner: "council", SchemeID: "established_rule", Bindings: map[string]string{"R": "fine_rule"},
					Weight: w, Locus: LocusStatement, LocusStmtID: tc.positive, Positive: tc.stmt == tc.positive, AnswerVariable: "C"})
				if err != nil {
					t.Fatal(err)
				}
				est := ids[0]
				arg := a.Graph.Arguments[est]
				if arg.Conclusion == nil || arg.Conclusion.Id != tc.stmt {
					t.Fatalf("the established rule's argument concludes %v, want %s", arg.Conclusion, tc.stmt)
				}
				has := "has_conclusion(fine_rule," + tc.term + ")"
				var premises []string
				for _, p := range arg.Premises {
					premises = append(premises, p.Stmt.Id)
				}
				if !reflect.DeepEqual(premises, []string{has, "applicable(fine_rule)", "valid(fine_rule)"}) {
					t.Fatalf("the premises: %v", premises)
				}
				conflicting, excuse := "conflicting_or_overriding_rule(fine_rule,"+tc.term+")", "rule_exception_or_excuse(fine_rule,"+tc.term+")"
				if got := c3exceptions(a, est); !reflect.DeepEqual(got, []string{conflicting, excuse}) {
					t.Fatalf("the exceptions: %v", got)
				}
				for _, p := range premises {
					if p != has || attack != "has_conclusion" {
						c3assume(a, p)
					}
				}
				a.Evaluate()
				if attack != "has_conclusion" && c3lab(a, tc.stmt) != caes.In {
					t.Fatalf("before any attack the conclusion is %v", c3lab(a, tc.stmt))
				}
				switch attack {
				case "bridge":
					fixed, err := a.Fits("bridge_from_exceptional_case", excuse, map[string]string{"X": "laptop_loan"})
					if err != nil {
						t.Fatal(err)
					}
					if want := map[string]string{"R": "fine_rule", "C": tc.term}; !reflect.DeepEqual(fixed, want) {
						t.Fatalf("S9 fixes %v, want %v", fixed, want)
					}
					bids, err := a.AnswerQuestion(Answer{Owner: "omar", SchemeID: "bridge_from_exceptional_case", Bindings: map[string]string{"X": "laptop_loan"},
						Fixed: fixed, Weight: w, TargetArgID: est, Locus: LocusException, LocusStmtID: excuse})
					if err != nil {
						t.Fatal(err)
					}
					bridge := a.Graph.Arguments[bids[0]]
					if bridge.Conclusion == nil || bridge.Conclusion != a.Graph.Statements[excuse] {
						t.Fatalf("the bridge concludes %v, not the exception %s", bridge.Conclusion, excuse)
					}
					var bp []string
					for _, p := range bridge.Premises {
						bp = append(bp, p.Stmt.Id)
					}
					if want := []string{"rule_waived(fine_rule,laptop_loan)", "waiver_takes_effect(fine_rule,laptop_loan)",
						"case_of(" + tc.term + ",laptop_loan)"}; !reflect.DeepEqual(bp, want) {
						t.Fatalf("the bridge's premises: %v, want %v", bp, want)
					}
					c3assume(a, bp...)
				case "conflicting rule":
					c3argue(t, a, "omar", conflicting)
				case "has_conclusion":
					f20tie(t, a, has)
				}
				a.Evaluate()
				if attack != "has_conclusion" && c3undercut(a, est) != caes.In {
					t.Fatalf("the established rule's argument is undercut %v", c3undercut(a, est))
				}
				if got := c3lab(a, tc.stmt); got == caes.In {
					t.Fatalf("after the attack the conclusion is still %v", got)
				}
				if strings.Contains(strings.Join(premises, " "), "¬") {
					t.Fatalf("a negation inside a term is written ¬: %v", premises)
				}
			})
		}
	}
}

// X6 (C028; settled after round 1 under the owner's rule of 2026-12-25, and
// checked in round 2): definition_unfolding's assumption names the thing,
// used_in_sense(O,G,D), so that a tie on the sense in which the cup is called
// a round robin leaves In the league's argument, which calls the league one
// in the same sense. A word's sense is fixed use by use (Walton 1996,
// Fallacies Arising from Ambiguity, pp. 5-6).
func TestChange6R2DefinitionUnfoldingBindsItsUse(t *testing.T) {
	a := c3(t)
	const g, d = "round_robins", "every_team_plays_every_other_once"
	c3assume(a, "defined_by("+g+","+d+")", "used_in_sense(the_league,"+g+","+d+")")
	for _, o := range []string{"the_cup", "the_league"} {
		c3assume(a, "instance("+o+","+g+")")
		c3arg(t, a, "pro", "definition_unfolding", map[string]string{"O": o, "G": g, "D": d}, "satisfies_definition("+o+","+d+")")
	}
	f20tie(t, a, "used_in_sense(the_cup,"+g+","+d+")")
	a.Evaluate()
	if c3lab(a, "satisfies_definition(the_cup,"+d+")") == caes.In || c3lab(a, "satisfies_definition(the_league,"+d+")") != caes.In {
		t.Fatalf("after a tie on the cup's sense: the cup's conclusion is %v (want not In), the league's %v (want In)",
			c3lab(a, "satisfies_definition(the_cup,"+d+")"), c3lab(a, "satisfies_definition(the_league,"+d+")"))
	}
}
