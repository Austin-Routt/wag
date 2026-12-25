package annotate

import (
	"fmt"
	"reflect"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"testing"
)

// Round 3 of change 6 (a)'s D047 review (2026-12-25), in the Go check as
// validate.py words it: R24, a conclusion of the rule family is about one
// case (guidelines §3.2; D024, D186 #3 and X4), and R25, popular opinion's
// reason has its parent in the record (D011; guidelines §8 item 6; D186 6);
// and since, R26, asked for: a backing or an amendment takes no generic step
// over its own argument (D138; guidelines §6 item 3, §8 R6.1).
// test_validate.py has the same cases (RuleFamilyConclusions, PC1-PC6,
// PopularOpinionReason, PO1-PO6, and GenericSteps, GS1-GS7), planted in the
// gold, here read as an annotator's file; TestCheckInAgreesWithValidatePy
// runs both checks on some of them (its aimed defects).

// c6Gloss is test_validate.py's GLOSS: the planted instances' atoms, the
// engine's examples (wag/internal/carneades: change6_round2_test.go's
// precedent, change6_test.go's popular opinion, rules_f20_test.go's
// rule_prescriptive and defeasible modus ponens), each proposed with its
// English by the record that names it (D142).
var c6Gloss = map[string]string{
	"heating_rule":              "the rule that a tenant may withhold rent while the heating is left broken",
	"council_case":              "the council tenancy case",
	"tribunal_case":             "last year's tribunal case",
	"our_tenancy":               "our tenancy",
	"their_tenancy":             "their tenancy",
	"we_may_withhold_rent":      "we may withhold our rent",
	"they_may_withhold_rent":    "they may withhold their rent",
	"tenants_may_withhold_rent": "tenants may withhold rent",
	"tap_water_safe":            "the tap water is safe to drink",
	"warm_greeting_eases":       "a warm greeting eases a meeting",
	"beef_impact_greater":       "beef does more harm to the climate than other meat",
	"tax_beef_higher":           "beef is taxed more highly than other meat",
	"card_paid":                 "the bill is paid by card",
	"payment_recorded":          "the payment is recorded",
	"payment_rule":              "the shop's rule that a card payment is recorded",
}

// planted is an instance to plant in a record: a scheme of walton.yml with
// its bindings, other with its premises and its conclusion, or none with its
// conclusion alone.
type planted struct {
	scheme     string
	bindings   map[string]string
	primary    bool
	status     map[string]string // a formula's status, where it is not supplied
	premises   [][2]string       // other's: role and formula
	conclusion string            // other's and none's
}

var instanceNumber = regexp.MustCompile(`#([0-9]+)$`)

// plant is test_validate.py's plant_instance: the instance in a record, its
// formulas its scheme's with the bindings put in, each supplied but where
// status gives another, its fit reconstructed (none's none), its id the
// record's next (after its instances' and its retired ids); every atom of
// c6Gloss that it names is proposed by the record. It returns the instance.
func (p planted) plant(schemes map[string]waltonScheme, it map[string]any) map[string]any {
	pairs, concl := p.premises, p.conclusion
	if p.scheme != "other" && p.scheme != "none" {
		sc, ok := schemes[p.scheme]
		if !ok {
			panic("walton.yml has no " + p.scheme)
		}
		pairs = nil
		for _, l := range []struct {
			role string
			fs   []string
		}{{"premise", sc.Premises}, {"assumption", sc.Assumptions}, {"exception", sc.Exceptions}} {
			for _, f := range l.fs {
				pairs = append(pairs, [2]string{l.role, subst(f, p.bindings)})
			}
		}
		concl = subst(sc.Conclusions[0], p.bindings)
	}
	insts, _ := it["instances"].([]any)
	ids, _ := it["retired"].([]any)
	for _, x := range insts {
		ids = append(ids, x.(map[string]any)["id"])
	}
	n := 0
	for _, x := range ids {
		if m := instanceNumber.FindStringSubmatch(fmt.Sprint(x)); m != nil {
			if k, _ := strconv.Atoi(m[1]); k > n {
				n = k
			}
		}
	}
	ps := []any{}
	for _, pr := range pairs {
		st := "supplied"
		if s, ok := p.status[pr[1]]; ok {
			st = s
		}
		ps = append(ps, map[string]any{"role": pr[0], "formula": pr[1], "en": pr[1], "status": st})
	}
	bm := map[string]any{}
	for k, v := range p.bindings {
		bm[k] = v
	}
	fit := "reconstructed"
	if p.scheme == "none" {
		fit = "none"
	}
	in := map[string]any{"id": fmt.Sprintf("%s#%d", it["kialo_claim_id"], n+1), "primary": p.primary,
		"scheme":   map[string]any{"walton_id": p.scheme, "compendium": nil, "wag_id": nil, "fit": fit, "confidence": 0.5, "alternatives": []any{}},
		"bindings": bm, "premises": ps, "conclusion": map[string]any{"formula": concl, "en": concl}}
	it["instances"] = append(insts, in)
	named := atomArg.FindAllString(concl, -1)
	for _, pr := range pairs {
		named = append(named, atomArg.FindAllString(pr[1], -1)...)
	}
	for _, w := range named {
		if g, ok := c6Gloss[w]; ok {
			pa, _ := it["proposed_atoms"].(map[string]any)
			if pa == nil {
				pa = map[string]any{}
				it["proposed_atoms"] = pa
			}
			pa[w] = g
		}
	}
	return in
}

// builtinSchemes is the builtin dataset's walton.yml, by scheme.
func builtinSchemes() map[string]waltonScheme {
	ds, err := Builtin()
	if err != nil || len(ds) == 0 {
		panic(fmt.Sprint("no builtin dataset: ", err))
	}
	c, err := LoadCollection(ds[0].WaltonYAML())
	if err != nil {
		panic(err)
	}
	return c.schemes
}

// precedentOf is exception_to_rule from the precedent c to the current case
// c2, concluding s, by the heating rule.
func precedentOf(s, c, c2 string) planted {
	return planted{scheme: "exception_to_rule", bindings: map[string]string{"S": s, "C": c, "C2": c2, "R": "heating_rule"}}
}

// findings is the Go check's findings on every claim of a set, by claim.
func findings(c *Collection, d *Dataset, set map[string]Annotation) map[string][]string {
	out := map[string][]string{}
	for _, id := range d.IDs() {
		if got := c.CheckIn(set[id], d, set, 2); len(got) > 0 {
			sort.Strings(got)
			out[id] = got
		}
	}
	return out
}

// sortedWant is a case's messages by claim, each claim's sorted, as
// findings gives them (none is an empty map).
func sortedWant(want map[string][]string) map[string][]string {
	if want == nil {
		return map[string][]string{}
	}
	for _, v := range want {
		sort.Strings(v)
	}
	return want
}

// Cases PC1-PC6 (test_validate.py's RuleFamilyConclusions): R24.
func TestRuleFamilyConclusionsAreOneCases(t *testing.T) {
	d, c := builtin(t)
	if got := findings(c, d, annotatorGold(t, d)); len(got) > 0 {
		t.Fatalf("the gold as an annotator's file: %q", got)
	}
	tail := ": bind each case's conclusion to an atom of its own, never to one that another case shares, and name each case with one atom (guidelines §3.2; D024, D186)"
	refused := func(iid, v, s, cs string, others ...[3]string) string {
		named := make([]string, len(others))
		for i, o := range others {
			named[i] = o[0] + " binds " + o[1] + " to it for the case " + o[2]
		}
		return "R24 " + iid + " binds " + v + " to " + s + ", its conclusion about the case " + cs + ", but " + strings.Join(named, ", and ") + tail
	}
	type plantAt struct {
		claim string
		p     planted
	}
	bridge := func(claim, cc, x string) []plantAt {
		return []plantAt{{claim, planted{scheme: "exceptional", bindings: map[string]string{"R": "heating_rule", "X": x}}},
			{claim, planted{scheme: "bridge_from_exceptional_case", bindings: map[string]string{"R": "heating_rule", "X": x, "C": cc}}}}
	}
	try := func(plants []plantAt) (map[string][]string, []string) {
		set := annotatorGold(t, d)
		var ids []string
		for _, pa := range plants {
			ids = append(ids, pyText(pa.p.plant(c.schemes, set[pa.claim])["id"]))
		}
		return findings(c, d, set), ids
	}
	join := func(xs ...[]plantAt) []plantAt {
		var out []plantAt
		for _, x := range xs {
			out = append(out, x...)
		}
		return out
	}
	const we, they, tenants = "we_may_withhold_rent", "they_may_withhold_rent", "tenants_may_withhold_rent"
	// PC1: each case its own conclusion, in two records or one; two precedents
	// for one case; a precedent and the bridge for one case.
	for name, plants := range map[string][]plantAt{
		"two records":    {{"13292.7", precedentOf(we, "council_case", "our_tenancy")}, {"13292.12", precedentOf(they, "council_case", "their_tenancy")}},
		"one record":     {{"13292.7", precedentOf(we, "council_case", "our_tenancy")}, {"13292.7", precedentOf(they, "council_case", "their_tenancy")}},
		"two precedents": {{"13292.7", precedentOf(we, "council_case", "our_tenancy")}, {"13292.12", precedentOf(we, "tribunal_case", "our_tenancy")}},
		"a precedent and the bridge": join([]plantAt{{"13292.7", precedentOf(we, "council_case", "our_tenancy")}},
			bridge("13292.12", we, "our_tenancy")),
	} {
		if got, _ := try(plants); len(got) > 0 {
			t.Errorf("PC1, %s: %q", name, got)
		}
	}
	// PC2: one S for two current cases, refused at each; a third names only
	// those of another case; so too in one record.
	got, ids := try([]plantAt{{"13292.7", precedentOf(tenants, "council_case", "our_tenancy")}, {"13292.12", precedentOf(tenants, "council_case", "their_tenancy")},
		{"13292.11", precedentOf(tenants, "tribunal_case", "their_tenancy")}})
	a, b, x := ids[0], ids[1], ids[2]
	if want := sortedWant(map[string][]string{
		"13292.7":  {refused(a, "S", tenants, "our_tenancy", [3]string{x, "S", "their_tenancy"}, [3]string{b, "S", "their_tenancy"})},
		"13292.12": {refused(b, "S", tenants, "their_tenancy", [3]string{a, "S", "our_tenancy"})},
		"13292.11": {refused(x, "S", tenants, "their_tenancy", [3]string{a, "S", "our_tenancy"})},
	}); !reflect.DeepEqual(got, want) {
		t.Errorf("PC2: %q, want %q", got, want)
	}
	got, ids = try([]plantAt{{"13292.7", precedentOf(tenants, "council_case", "our_tenancy")}, {"13292.7", precedentOf(tenants, "council_case", "their_tenancy")}})
	if want := sortedWant(map[string][]string{"13292.7": {refused(ids[0], "S", tenants, "our_tenancy", [3]string{ids[1], "S", "their_tenancy"}),
		refused(ids[1], "S", tenants, "their_tenancy", [3]string{ids[0], "S", "our_tenancy"})}}); !reflect.DeepEqual(got, want) {
		t.Errorf("PC2, one record: %q, want %q", got, want)
	}
	// PC3: crossed distinct atoms: our tenancy's precedent concluding their
	// conclusion, which their precedent binds, or their bridge's case_of.
	got, ids = try([]plantAt{{"13292.7", precedentOf(they, "council_case", "our_tenancy")}, {"13292.12", precedentOf(they, "council_case", "their_tenancy")}})
	if want := sortedWant(map[string][]string{"13292.7": {refused(ids[0], "S", they, "our_tenancy", [3]string{ids[1], "S", "their_tenancy"})},
		"13292.12": {refused(ids[1], "S", they, "their_tenancy", [3]string{ids[0], "S", "our_tenancy"})}}); !reflect.DeepEqual(got, want) {
		t.Errorf("PC3: %q, want %q", got, want)
	}
	got, ids = try(join([]plantAt{{"13292.7", precedentOf(they, "council_case", "our_tenancy")}}, bridge("13292.12", they, "their_tenancy")))
	if want := sortedWant(map[string][]string{"13292.7": {refused(ids[0], "S", they, "our_tenancy", [3]string{ids[2], "C", "their_tenancy"})},
		"13292.12": {refused(ids[2], "C", they, "their_tenancy", [3]string{ids[0], "S", "our_tenancy"})}}); !reflect.DeepEqual(got, want) {
		t.Errorf("PC3, through the bridge: %q, want %q", got, want)
	}
	// PC4: a crossing that no other binding shows passes (pinned, not
	// endorsed: no formula names C2 with S).
	if got, _ := try([]plantAt{{"13292.7", precedentOf(they, "council_case", "our_tenancy")}, {"13292.12", precedentOf(we, "council_case", "their_tenancy")}}); len(got) > 0 {
		t.Errorf("PC4: %q", got)
	}
	// PC5: two exceptional cases whose bridges share the established rule's C.
	got, ids = try(join(bridge("13292.7", tenants, "our_tenancy"), bridge("13292.12", tenants, "their_tenancy")))
	if want := sortedWant(map[string][]string{"13292.7": {refused(ids[1], "C", tenants, "our_tenancy", [3]string{ids[3], "C", "their_tenancy"})},
		"13292.12": {refused(ids[3], "C", tenants, "their_tenancy", [3]string{ids[1], "C", "our_tenancy"})}}); !reflect.DeepEqual(got, want) {
		t.Errorf("PC5: %q, want %q", got, want)
	}
	// PC6: an established rule that concludes the precedent's S names no case.
	for _, at := range []string{"13292.7", "13292.12"} {
		er := planted{scheme: "established_rule", bindings: map[string]string{"C": we, "R": "heating_rule"}}
		if got, _ := try([]plantAt{{"13292.7", precedentOf(we, "council_case", "our_tenancy")}, {at, er}}); len(got) > 0 {
			t.Errorf("PC6, the established rule in %s: %q", at, got)
		}
	}
}

// Cases PO1-PO6 (test_validate.py's PopularOpinionReason): R25.
func TestPopularOpinionReasonHasItsParent(t *testing.T) {
	d, c := builtin(t)
	const reason = "reason_in_favor(tap_water_safe)"
	bridged := func(iid, why string) string {
		return "R25 " + iid + " is popular opinion's bridge, but no secondary popular_opinion instance of 13292.7 concludes its premise " + reason + why +
			": the bridge carries the reason that the claim's own popular_opinion instance concludes, and is never counted beside it (D011; guidelines §8 item 6)"
	}
	supplied := func(iid, why string) string {
		return "R25 " + iid + "'s premise " + reason + " is supplied, but no secondary popular_opinion instance of 13292.7 concludes it" + why +
			": popular_opinion is the one scheme that concludes reason_in_favor(A), so a supplied reason for A is the conclusion of the claim's own popular_opinion instance (D011; guidelines §8 item 6)"
	}
	popular := func(a string, primary bool) planted {
		return planted{scheme: "popular_opinion", bindings: map[string]string{"A": a}, primary: primary}
	}
	bridge := func(status map[string]string) planted {
		return planted{scheme: "bridge_from_popular_opinion", bindings: map[string]string{"A": "tap_water_safe"}, status: status}
	}
	step := func(status string) planted {
		return planted{scheme: "other", premises: [][2]string{{"premise", reason}}, conclusion: "tap_water_safe", status: map[string]string{reason: status}}
	}
	check := func(name string, set map[string]Annotation, want map[string][]string) {
		t.Helper()
		if got := findings(c, d, set); !reflect.DeepEqual(got, sortedWant(want)) {
			t.Errorf("%s: %q, want %q", name, got, want)
		}
	}
	plantIn := func(set map[string]Annotation, claim string, ps ...planted) []string {
		var ids []string
		for _, p := range ps {
			ids = append(ids, pyText(p.plant(c.schemes, set[claim])["id"]))
		}
		return ids
	}
	// PO1: the bridge and its parent, the premise written with spaces too; an
	// Other step from a supplied reason, with its parent.
	set := annotatorGold(t, d)
	plantIn(set, "13292.7", popular("tap_water_safe", false), bridge(nil))
	check("PO1", set, nil)
	inst(set["13292.7"], 2)["premises"].([]any)[0].(map[string]any)["formula"] = "reason_in_favor( tap_water_safe )"
	check("PO1, with spaces", set, nil)
	set = annotatorGold(t, d)
	plantIn(set, "13292.7", popular("tap_water_safe", false), step("supplied"))
	check("PO1, an Other step", set, nil)
	// PO2: no parent.
	set = annotatorGold(t, d)
	ids := plantIn(set, "13292.7", bridge(nil))
	check("PO2, the bridge", set, map[string][]string{"13292.7": {bridged(ids[0], "")}})
	set = annotatorGold(t, d)
	ids = plantIn(set, "13292.7", step("supplied"))
	check("PO2, an Other step", set, map[string][]string{"13292.7": {supplied(ids[0], "")}})
	// PO3: a parent for another A, or in another record.
	set = annotatorGold(t, d)
	ids = plantIn(set, "13292.7", popular("warm_greeting_eases", false), bridge(nil))
	check("PO3, the bridge", set, map[string][]string{"13292.7": {bridged(ids[1], " ("+ids[0]+" concludes reason_in_favor(warm_greeting_eases))")}})
	set = annotatorGold(t, d)
	ids = plantIn(set, "13292.7", popular("warm_greeting_eases", false), step("supplied"))
	check("PO3, an Other step", set, map[string][]string{"13292.7": {supplied(ids[1], " ("+ids[0]+" concludes reason_in_favor(warm_greeting_eases))")}})
	set = annotatorGold(t, d)
	plantIn(set, "13292.12", popular("tap_water_safe", false))
	ids = plantIn(set, "13292.7", bridge(nil))
	check("PO3, in another record", set, map[string][]string{"13292.7": {bridged(ids[0], "")}})
	// PO4: a parent that is primary.
	set = annotatorGold(t, d)
	for _, x := range set["13292.7"]["instances"].([]any) {
		x.(map[string]any)["primary"] = false
	}
	ids = plantIn(set, "13292.7", popular("tap_water_safe", true), bridge(nil))
	got := findings(c, d, set)
	if len(got) != 1 || !contains(got["13292.7"], bridged(ids[1], " ("+ids[0]+", which concludes it, is primary)")) {
		t.Errorf("PO4: %q", got)
	}
	// PO5: a reason the claim states or cites is not read in another scheme; a
	// bridge's premise needs its parent whatever its status.
	for _, status := range []string{"explicit", "inferred"} {
		set = annotatorGold(t, d)
		in := step(status).plant(c.schemes, set["13292.7"])
		if status == "inferred" {
			in["premises"].([]any)[0].(map[string]any)["cite"] = "13292.12"
		}
		check("PO5, "+status, set, nil)
	}
	set = annotatorGold(t, d)
	ids = plantIn(set, "13292.7", bridge(map[string]string{reason: "explicit"}))
	check("PO5, an explicit bridge premise", set, map[string][]string{"13292.7": {bridged(ids[0], "")}})
	// PO6: popular_opinion is the one scheme that concludes reason_in_favor(A),
	// and the bridge the one that takes it as a premise.
	var concludes, takes []string
	for id, sc := range c.schemes {
		for _, f := range sc.Conclusions {
			if strings.HasPrefix(f, "reason_in_favor(") {
				concludes = append(concludes, id)
			}
		}
		for _, f := range append(append([]string(nil), sc.Premises...), sc.Assumptions...) {
			if strings.HasPrefix(f, "reason_in_favor(") {
				takes = append(takes, id)
			}
		}
	}
	if !reflect.DeepEqual(concludes, []string{"popular_opinion"}) || !reflect.DeepEqual(takes, []string{"bridge_from_popular_opinion"}) {
		t.Errorf("PO6: reason_in_favor(A) is concluded by %v and taken by %v", concludes, takes)
	}
}

// Cases GS1-GS7 (test_validate.py's GenericSteps): R26, which the Go check
// reads only when it is asked for (Collection.D138Steps, validate.py's
// --d138-steps), since its every finding is a problem: a backing or an
// amendment takes no generic step over its own argument (D138; guidelines §6
// item 3, §8 R6.1). Where validate.py reports a record, the check asked for
// refuses it with validate.py's message, and the check not asked for says
// nothing.
func TestBackingsAndAmendmentsTakeNoGenericStep(t *testing.T) {
	d, c := builtin(t)
	asked := *c
	asked.D138Steps = true
	const ground = "is_required(tax_beef_higher)"
	own := planted{scheme: "rule_prescriptive", bindings: map[string]string{"A": "beef_impact_greater", "C": "tax_beef_higher"}}
	// lift is test_validate.py's: in a claim's record, its instances made
	// secondary, the claim's own argument (a rule_prescriptive instance, or
	// one of the scheme named that concludes the ground) and, as the primary
	// instance, a generic step from from to concl. It returns the step's id
	// and the own instance's.
	lift := func(set map[string]Annotation, claim, concl, step, scheme, from string) (string, string) {
		a := set[claim]
		for _, x := range a["instances"].([]any) {
			x.(map[string]any)["primary"] = false
		}
		o := own
		switch scheme {
		case "defeasible_modus_ponens":
			o = planted{scheme: scheme, bindings: map[string]string{"A": "card_paid", "B": ground}}
		case "other":
			o = planted{scheme: scheme, premises: [][2]string{{"premise", "card_paid"}}, conclusion: ground}
		case "none":
			o = planted{scheme: scheme, conclusion: ground}
		}
		oi := o.plant(c.schemes, a)
		s := planted{scheme: step, bindings: map[string]string{"A": from, "B": concl}, primary: true}
		if step == "other" {
			s = planted{scheme: step, premises: [][2]string{{"premise", from}}, conclusion: concl, primary: true}
		}
		return pyText(s.plant(c.schemes, a)["id"]), pyText(oi["id"])
	}
	message := func(step, oid, w string) string {
		return "R26 " + step + " is a generic step (" + w + ") over its own instance " + oid + " (rule_prescriptive), whose conclusion " + ground +
			" it takes as a premise: a backing or an amendment takes no step; its own argument is the primary instance (D138; guidelines §6 item 3, §8 R6.1)"
	}
	check := func(name string, set map[string]Annotation, want map[string][]string) {
		t.Helper()
		if got := findings(c, d, set); len(got) > 0 {
			t.Errorf("%s, not asked for: %q", name, got)
		}
		if got := findings(&asked, d, set); !reflect.DeepEqual(got, sortedWant(want)) {
			t.Errorf("%s, asked for: %q, want %q", name, got, want)
		}
	}
	const backed = "good(reduced_unhealthy_meat_consumption)"
	// GS1: a premise_backing's step, defeasible_modus_ponens or other, the
	// step's premise written with spaces too.
	for _, w := range []string{"defeasible_modus_ponens", "other"} {
		set := annotatorGold(t, d)
		s, o := lift(set, "13292.3", backed, w, "rule_prescriptive", ground)
		check("GS1, "+w, set, map[string][]string{"13292.3": {message(s, o, w)}})
	}
	if got, want := message("13292.3#3", "13292.3#2", "defeasible_modus_ponens"), "R26 13292.3#3 is a generic step (defeasible_modus_ponens) over its own instance 13292.3#2 (rule_prescriptive), whose conclusion is_required(tax_beef_higher) it takes as a premise: a backing or an amendment takes no step; its own argument is the primary instance (D138; guidelines §6 item 3, §8 R6.1)"; got != want {
		t.Errorf("GS1, the message: %q, want %q", got, want)
	}
	set := annotatorGold(t, d)
	s, o := lift(set, "13292.3", backed, "defeasible_modus_ponens", "rule_prescriptive", ground)
	for _, x := range set["13292.3"]["instances"].([]any) {
		if in := x.(map[string]any); in["id"] == s {
			for _, y := range in["premises"].([]any) {
				if pm := y.(map[string]any); pm["formula"] == ground {
					pm["formula"] = "is_required( tax_beef_higher )"
				}
			}
		}
	}
	check("GS1, with spaces", set, map[string][]string{"13292.3": {message(s, o, "defeasible_modus_ponens")}})
	// GS2: a cq_answer for a premise of its target is a backing.
	set = annotatorGold(t, d)
	s, o = lift(set, "13292.141", "causes(meat_production,significant_ghg_emissions)", "defeasible_modus_ponens", "rule_prescriptive", ground)
	check("GS2", set, map[string][]string{"13292.141": {message(s, o, "defeasible_modus_ponens")}})
	// GS3: an amendment, for its target (13292.46) or against it (13292.190).
	for claim, concl := range map[string]string{"13292.46": "should_be_performed(tax_meat)", "13292.190": "¬should_be_performed(tax_meat)"} {
		set = annotatorGold(t, d)
		s, o = lift(set, claim, concl, "defeasible_modus_ponens", "rule_prescriptive", ground)
		check("GS3, "+claim, set, map[string][]string{claim: {message(s, o, "defeasible_modus_ponens")}})
	}
	// GS4: an attack's step (a rebuttal's, a premise attack's), as the gold's
	// 13292.29 and 13292.233 have theirs, and a defence's at an exception.
	for claim, concl := range map[string]string{"13292.5": "¬should_be_performed(tax_meat)", "13292.204": "¬brings_about(tax_meat,starvation_from_reduced_meat_access)"} {
		set = annotatorGold(t, d)
		lift(set, claim, concl, "defeasible_modus_ponens", "rule_prescriptive", ground)
		check("GS4, "+claim, set, nil)
	}
	set = annotatorGold(t, d)
	set["13292.182"]["role"].(map[string]any)["polarity"] = "for"
	lift(set, "13292.182", "¬interference(reduced_meat_consumption,more_anemia_cases)", "defeasible_modus_ponens", "rule_prescriptive", ground)
	check("GS4, a defence at an exception", set, nil)
	// GS5: a step from a ground that no instance concludes; and the step's
	// conditional, which an established rule of the record concludes.
	set = annotatorGold(t, d)
	lift(set, "13292.3", backed, "defeasible_modus_ponens", "rule_prescriptive", "card_paid")
	check("GS5, a ground no instance concludes", set, nil)
	set = annotatorGold(t, d)
	for _, x := range set["13292.3"]["instances"].([]any) {
		x.(map[string]any)["primary"] = false
	}
	planted{scheme: "established_rule", bindings: map[string]string{"R": "payment_rule", "C": "defeasibly_implies(card_paid,payment_recorded)"}}.plant(c.schemes, set["13292.3"])
	planted{scheme: "defeasible_modus_ponens", bindings: map[string]string{"A": "card_paid", "B": "payment_recorded"}, primary: true}.plant(c.schemes, set["13292.3"])
	check("GS5, the conditional", set, nil)
	// GS6: a step over a none, other or generic instance.
	for _, scheme := range []string{"none", "other", "defeasible_modus_ponens"} {
		set = annotatorGold(t, d)
		lift(set, "13292.3", backed, "defeasible_modus_ponens", scheme, ground)
		check("GS6, "+scheme, set, nil)
	}
	// GS7: the gold, its two steps attacks', and two records at once.
	check("GS7, the gold", annotatorGold(t, d), nil)
	set = annotatorGold(t, d)
	s, o = lift(set, "13292.3", backed, "defeasible_modus_ponens", "rule_prescriptive", ground)
	s2, o2 := lift(set, "13292.46", "should_be_performed(tax_meat)", "defeasible_modus_ponens", "rule_prescriptive", ground)
	check("GS7, two records", set, map[string][]string{"13292.3": {message(s, o, "defeasible_modus_ponens")}, "13292.46": {message(s2, o2, "defeasible_modus_ponens")}})
}
