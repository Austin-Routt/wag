package annotate

import (
	"encoding/json"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"sync"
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

// kindFiles is test_validate.py's kind_discussion, as the files of a dataset
// folder and an annotator's records of its claims (records.json): a small
// discussion made up for change 3's tests, whose thesis is of value
// (good(public_libraries)) or of fact (causes(evening_screen_use,poor_sleep)),
// with the argument the discussion needs for it (D096) and two replies. In
// the value discussion a fragment of that argument proposes child_literacy,
// an atom its lexicon lacks, and a rebuttal concludes the contrary,
// bad(public_libraries). Both checks pass it.
func kindFiles(kind string) map[string]any {
	pm := func(role, f, status, cite string) any {
		p := map[string]any{"role": role, "formula": f, "en": f, "status": status}
		if cite != "" {
			p["cite"] = cite
		}
		return p
	}
	scheme := func(wid, fit string, confidence float64) map[string]any {
		return map[string]any{"walton_id": wid, "compendium": nil, "wag_id": nil, "fit": fit, "confidence": confidence, "alternatives": []any{}}
	}
	none := func(cid, f string) any {
		return map[string]any{"id": cid + "#1", "primary": true, "scheme": scheme("none", "none", 0.9), "bindings": map[string]any{},
			"premises": []any{}, "conclusion": map[string]any{"formula": f, "en": f}}
	}
	role := func(k string, polarity, cq any) map[string]any {
		return map[string]any{"kind": k, "confidence": 0.8, "cq": cq, "polarity": polarity}
	}
	target := func(parent, relation, claim, instance, part, formula string) map[string]any {
		return map[string]any{"kialo_parent": parent, "kialo_relation": relation,
			"actual": map[string]any{"claim": claim, "instance": instance, "part": part, "formula": formula}}
	}
	record := func(cid, text string, instances []any, r, tg map[string]any, more map[string]any) any {
		out := map[string]any{"kialo_claim_id": cid, "literal": []any{text}, "instances": instances, "role": r, "target": tg,
			"evidence": map[string]any{"status": "assertion", "urls": []any{}}, "challenges": []any{},
			"notes": map[string]any{"text": "A made-up claim.", "candidate_pattern": nil}}
		for k, v := range more {
			out[k] = v
		}
		return out
	}
	thesisTarget := map[string]any{"kialo_parent": nil, "kialo_relation": nil, "actual": nil}
	var p, thesis string
	var ids []string
	var text, relation map[string]string
	var lexicon map[string]any
	var recs []any
	if kind == "policy" {
		return policyFiles()
	}
	if kind == "value" {
		p, thesis = "lv", "good(public_libraries)"
		ids = []string{"lv.1", "lv.2", "lv.3"}
		text = map[string]string{"lv.1": "Public libraries are good for towns.",
			"lv.2": "Every week the library's story hour teaches the town's children to read.",
			"lv.3": "The library takes money the town needs to repair its roads, and bad roads are bad for a town."}
		relation = map[string]string{"lv.2": "pro", "lv.3": "con"}
		lexicon = map[string]any{"public_libraries": "the town's public libraries", "road_repairs_delayed": "the town's road repairs are delayed"}
		means := "means_to_end(public_libraries,child_literacy)"
		gloss := map[string]any{"child_literacy": "the town's children learn to read"}
		recs = []any{
			record("lv.1", text["lv.1"], []any{none("lv.1", thesis), map[string]any{
				"id": "lv.1#2", "primary": false, "by": "the discussion", "scheme": scheme("end_and_means_1", "reconstructed", 0.6),
				"bindings": map[string]any{"X": "public_libraries", "Y": "child_literacy"},
				"premises": []any{pm("premise", means, "inferred", "lv.2"), pm("premise", "good(child_literacy)", "supplied", ""),
					pm("exception", "means_bad_outweighs(public_libraries,child_literacy)", "supplied", ""),
					pm("exception", "end_too_slight(public_libraries,child_literacy)", "supplied", "")},
				"conclusion": map[string]any{"formula": thesis, "en": thesis}}},
				role("none", nil, nil), thesisTarget, map[string]any{"proposed_atoms": gloss}),
			record("lv.2", text["lv.2"], []any{none("lv.2", means)}, role("premise_backing", "for", nil),
				target("lv.1", "pro", "lv.1", "lv.1#2", "premise", means), map[string]any{"narrative_form": "example", "proposed_atoms": gloss}),
			record("lv.3", text["lv.3"], []any{map[string]any{
				"id": "lv.3#1", "primary": true, "scheme": scheme("end_and_means_bad", "explicit", 0.8),
				"bindings": map[string]any{"X": "public_libraries", "Y": "road_repairs_delayed"},
				"premises": []any{pm("premise", "means_to_end(public_libraries,road_repairs_delayed)", "explicit", ""),
					pm("premise", "bad(road_repairs_delayed)", "explicit", ""),
					pm("exception", "means_good_outweighs(public_libraries,road_repairs_delayed)", "supplied", "")},
				"conclusion": map[string]any{"formula": "bad(public_libraries)", "en": "bad(public_libraries)"}}},
				role("rebuttal", "against", nil), target("lv.1", "con", "lv.1", "lv.1#1", "conclusion", thesis),
				map[string]any{"narrative_form": "none"}),
		}
	} else {
		p, thesis = "fx", "causes(evening_screen_use,poor_sleep)"
		ids = []string{"fx.1", "fx.2", "fx.3"}
		text = map[string]string{"fx.1": "Using screens in the evening causes poor sleep.",
			"fx.2": "Surveys find that people who use screens late at night sleep worse.",
			"fx.3": "Stress keeps people both awake and on their phones."}
		relation = map[string]string{"fx.2": "pro", "fx.3": "con"}
		lexicon = map[string]any{"evening_screen_use": "people use screens in the evening", "poor_sleep": "people sleep poorly"}
		corr, both := "correlated(evening_screen_use,poor_sleep)", "causes_both(evening_screen_use,poor_sleep)"
		recs = []any{
			record("fx.1", text["fx.1"], []any{none("fx.1", thesis), map[string]any{
				"id": "fx.1#2", "primary": false, "by": "the discussion", "scheme": scheme("correlation_to_cause", "reconstructed", 0.6),
				"bindings": map[string]any{"E1": "evening_screen_use", "E2": "poor_sleep"},
				"premises": []any{pm("premise", corr, "inferred", "fx.2"),
					pm("assumption", "more_than_coincidence(evening_screen_use,poor_sleep)", "supplied", ""), pm("exception", both, "supplied", "")},
				"conclusion": map[string]any{"formula": thesis, "en": thesis}}},
				role("none", nil, nil), thesisTarget, nil),
			record("fx.2", text["fx.2"], []any{none("fx.2", corr)}, role("cq_answer", "for", "29 CQ1"),
				target("fx.1", "pro", "fx.1", "fx.1#2", "premise", corr), map[string]any{"narrative_form": "none"}),
			record("fx.3", text["fx.3"], []any{none("fx.3", both)}, role("cq_answer", "against", "29 CQ3"),
				target("fx.1", "con", "fx.1", "fx.1#2", "exception", both), nil),
		}
	}
	first, rest := ids[0], ids[1:]
	cs := map[string]any{"format": "wag-case/1", "id": p + "-case", "discussion": p, "title": text[first],
		"thesis":          map[string]any{"claim": first, "kind": kind, "formula": thesis},
		"default_context": "present", "contexts": []any{map[string]any{"id": "present", "text": "The discussion as it stands now."}},
		"actors": []any{}, "actions": []any{}}
	children := []any{}
	for _, c := range rest {
		children = append(children, map[string]any{"claim_id": c, "relation": relation[c], "text": text[c]})
	}
	items := []any{map[string]any{"kialo_claim_id": first, "depth": 0, "text": text[first], "kialo_parents": []any{}, "ancestors": []any{},
		"siblings": []any{}, "children": children}}
	for _, c := range rest {
		siblings := []any{}
		for _, s := range rest {
			if s != c {
				siblings = append(siblings, map[string]any{"claim_id": s, "relation": relation[s], "text": text[s]})
			}
		}
		items = append(items, map[string]any{"kialo_claim_id": c, "depth": 1, "text": text[c],
			"kialo_parents": []any{map[string]any{"claim_id": first, "relation": relation[c]}},
			"ancestors":     []any{map[string]any{"claim_id": first, "relation_of_child": relation[c], "text": text[first]}},
			"siblings":      siblings, "children": []any{}})
	}
	return map[string]any{
		"case.json":    cs,
		"lexicon.json": lexicon,
		"items.json": map[string]any{"discussion": map[string]any{"id": p, "title": text[first], "thesis_claim_id": first, "thesis": text[first]},
			"items": items},
		"records.json": map[string]any{"format": Format2, "annotator": "model-x", "case": cs["id"], "items": recs},
	}
}

// writeFiles writes a made-up discussion's files (kindFiles) to a new folder,
// as JSON: its path.
func writeFiles(t *testing.T, files map[string]any) string {
	t.Helper()
	dir := t.TempDir()
	for name, doc := range files {
		b, err := json.MarshalIndent(doc, "", " ")
		if err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(filepath.Join(dir, name), b, 0o644); err != nil {
			t.Fatal(err)
		}
	}
	return dir
}

// recordIn is the record of a claim among a made-up discussion's records.
func recordIn(files map[string]any, claim string) map[string]any {
	for _, x := range files["records.json"].(map[string]any)["items"].([]any) {
		if it := x.(map[string]any); it["kialo_claim_id"] == claim {
			return it
		}
	}
	return nil
}

// checkGo is the Go check on a made-up discussion's files: the dataset's
// refusal of its case record (FromDir), else CheckIn's findings on each
// record, by claim.
func checkGo(t *testing.T, files map[string]any) (map[string][]string, error) {
	t.Helper()
	return checkGoDir(t, writeFiles(t, files))
}

// checkGoDir is checkGo on the files of a folder.
func checkGoDir(t *testing.T, dir string) (map[string][]string, error) {
	t.Helper()
	d, err := FromDir(dir)
	if err != nil {
		return nil, err
	}
	c, err := LoadCollection(d.WaltonYAML())
	if err != nil {
		t.Fatal(err)
	}
	raw, err := os.ReadFile(filepath.Join(dir, "records.json"))
	if err != nil {
		t.Fatal(err)
	}
	format, anns, err := parseAnnotationFile(raw)
	if err != nil {
		t.Fatal(err)
	}
	out := map[string][]string{}
	for _, id := range d.IDs() {
		if got := c.CheckIn(anns[id], d, anns, format); len(got) > 0 {
			out[id] = got
		}
	}
	return out, nil
}

// Cases KD1-KD8 (test_validate.py) in the Go check: the case record names its
// thesis's kind (D140 (d)), none being policy; policy states its action, and
// value and fact their formula, and neither the other; a value is an
// evaluative predicate (good, bad, or one the case's contraries declare)
// applied to atoms of the lexicon; a fact is a formula over atoms of the
// lexicon that is not an evaluation; contraries are pairs of two different
// predicates. A dataset whose case record breaks one is refused (FromDir).
func TestCaseKinds(t *testing.T) {
	for _, kind := range []string{"value", "fact"} {
		got, err := checkGo(t, kindFiles(kind))
		if err != nil || len(got) > 0 {
			t.Errorf("KD1, the %s discussion: %v %q", kind, err, got)
		}
	}
	thesis := func(kind string, change map[string]any) map[string]any {
		files := kindFiles(kind)
		th := files["case.json"].(map[string]any)["thesis"].(map[string]any)
		for k, v := range change {
			if v == nil {
				delete(th, k)
			} else {
				th[k] = v
			}
		}
		return files
	}
	type null struct{} // a JSON null, where nil removes the member
	for _, tc := range []struct {
		name, kind string
		change     map[string]any
		contraries any
		want       string
	}{
		{"KD3 another kind", "value", map[string]any{"kind": "opinion"}, nil, "its thesis's kind is 'opinion': policy, value or fact (none is policy; D140)"},
		{"KD3 a kind written otherwise", "value", map[string]any{"kind": "Value"}, nil, "its thesis's kind is 'Value'"},
		{"KD3 a kind that is a number", "fact", map[string]any{"kind": float64(5)}, nil, "its thesis's kind is 5"},
		{"KD3 a kind that is null", "fact", map[string]any{"kind": null{}}, nil, "its thesis's kind is None"},
		{"KD4 a value with an action", "value", map[string]any{"action": "open_library_sundays"}, nil, "its thesis is of value, which states no action: it gives its formula, not an action (D140)"},
		{"KD4 a fact with an action", "fact", map[string]any{"action": "open_library_sundays"}, nil, "its thesis is of fact, which states no action"},
		{"KD4 a value with no formula", "value", map[string]any{"formula": nil}, nil, "its thesis is of value, but it gives no formula (D140)"},
		{"KD4 a fact whose formula is blank", "fact", map[string]any{"formula": " "}, nil, "its thesis is of fact, but it gives no formula (D140)"},
		{"KD4 a fact whose formula is null", "fact", map[string]any{"formula": null{}}, nil, "its thesis is of fact, but it gives no formula (D140)"},
		{"KD4 a value whose formula is a number", "value", map[string]any{"formula": float64(5)}, nil, "its thesis is of value, but it gives no formula (D140)"},
		{"KD5 a negated value", "value", map[string]any{"formula": "¬good(public_libraries)"}, nil, "its thesis is of value, but its formula ¬good(public_libraries) is not an evaluative predicate (good, bad, or one its contraries declare) applied to atoms (D140)"},
		{"KD5 a predicate not declared evaluative", "value", map[string]any{"formula": "reliable(public_libraries)"}, nil, "its formula reliable(public_libraries) is not an evaluative predicate"},
		{"KD5 a policy's predicate", "value", map[string]any{"formula": "should_be_performed(public_libraries)"}, nil, "is not an evaluative predicate"},
		{"KD5 a nested formula", "value", map[string]any{"formula": "good(good(public_libraries))"}, nil, "is not an evaluative predicate"},
		{"KD5 a capital", "value", map[string]any{"formula": "good(Public_libraries)"}, nil, "is not an evaluative predicate"},
		{"KD5 no argument", "value", map[string]any{"formula": "good()"}, nil, "is not an evaluative predicate"},
		{"KD5 a bare atom", "value", map[string]any{"formula": "public_libraries"}, nil, "is not an evaluative predicate"},
		{"KD5 a trailing comma", "value", map[string]any{"formula": "good(public_libraries,)"}, nil, "is not an evaluative predicate"},
		{"KD5 a variable", "value", map[string]any{"formula": "good(X)"}, nil, "is not an evaluative predicate"},
		{"KD5 an atom the lexicon lacks", "value", map[string]any{"formula": "good(public_parks)"}, nil, "the thesis's formula names public_parks, which is not an atom of the lexicon"},
		{"KD7 contraries that are a text", "value", nil, "good,bad", `its contraries are not a list of pairs of two different predicates, as [["good", "bad"]] (D140)`},
		{"KD7 contraries null", "value", nil, null{}, "its contraries are not a list of pairs"},
		{"KD7 a pair of one", "value", nil, []any{[]any{"good"}}, "its contraries are not a list of pairs"},
		{"KD7 a pair of three", "value", nil, []any{[]any{"good", "bad", "neutral"}}, "its contraries are not a list of pairs"},
		{"KD7 a predicate its own contrary", "value", nil, []any{[]any{"good", "good"}}, "its contraries are not a list of pairs"},
		{"KD7 a number", "value", nil, []any{[]any{"good", float64(5)}}, "its contraries are not a list of pairs"},
		{"KD7 a null", "value", nil, []any{[]any{"good", null{}}}, "its contraries are not a list of pairs"},
		{"KD7 capitals", "value", nil, []any{[]any{"Good", "Bad"}}, "its contraries are not a list of pairs"},
		{"KD7 an entry that is no pair", "value", nil, []any{[]any{"good", "bad"}, "reliable"}, "its contraries are not a list of pairs"},
		{"KD7 an object", "value", nil, map[string]any{"good": "bad"}, "its contraries are not a list of pairs"},
		{"KD8 a fact atom the lexicon lacks", "fact", map[string]any{"formula": "causes(evening_screen_use,daytime_naps)"}, nil, "the thesis's formula names daytime_naps, which is not an atom of the lexicon"},
		{"KD8 a fact that is an evaluation", "fact", map[string]any{"formula": "good(evening_screen_use)"}, nil, "its thesis is of fact, but its formula good(evening_screen_use) is an evaluation (good is an evaluative predicate): a thesis of value (D140, K2)"},
		{"KD8 a fact that is bad", "fact", map[string]any{"formula": "bad(poor_sleep)"}, nil, "its formula bad(poor_sleep) is an evaluation (bad is an evaluative predicate)"},
	} {
		files := thesis(tc.kind, tc.change)
		th := files["case.json"].(map[string]any)["thesis"].(map[string]any)
		for k, v := range th {
			if _, ok := v.(null); ok {
				th[k] = nil
			}
		}
		if tc.contraries != nil {
			files["case.json"].(map[string]any)["contraries"] = tc.contraries
			if _, ok := tc.contraries.(null); ok {
				files["case.json"].(map[string]any)["contraries"] = nil
			}
			if l, ok := tc.contraries.([]any); ok {
				for _, x := range l {
					if pq, ok := x.([]any); ok {
						for i, y := range pq {
							if _, ok := y.(null); ok {
								pq[i] = nil
							}
						}
					}
				}
			}
		}
		if _, err := checkGo(t, files); err == nil || !strings.Contains(err.Error(), tc.want) {
			t.Errorf("%s: %v, want %q", tc.name, err, tc.want)
		}
	}
	// KD2: a thesis that names no kind is policy, and so is one that names
	// policy; a policy states no formula.
	d, _ := builtin(t)
	var base string
	for _, r := range d.Resources {
		if r.Name == "case.json" {
			base = r.Text
		}
	}
	plain := strings.Replace(base, `"kind": "policy", `, "", 1)
	for name, s := range map[string]string{
		"no kind":     plain,
		"kind policy": strings.Replace(plain, `"action": "tax_meat"}`, `"kind": "policy", "action": "tax_meat"}`, 1),
	} {
		if _, err := parseCase([]byte(s)); err != nil {
			t.Errorf("KD2, %s: %v", name, err)
		}
	}
	withFormula := strings.Replace(plain, `"action": "tax_meat"}`, `"action": "tax_meat", "formula": "should_be_performed(tax_meat)"}`, 1)
	if _, err := parseCase([]byte(withFormula)); err == nil || !strings.Contains(err.Error(), "its thesis is of policy, whose formula is should_be_performed of its action: it gives no formula (D140)") {
		t.Errorf("KD4, a policy with a formula: %v", err)
	}
	// KD6: declared contraries are evaluative predicates of the case.
	files := kindFiles("value")
	files["case.json"].(map[string]any)["contraries"] = []any{[]any{"reliable", "unreliable"}}
	files["case.json"].(map[string]any)["thesis"].(map[string]any)["formula"] = "reliable(public_libraries)"
	th := recordIn(files, "lv.1")
	th["instances"].([]any)[0].(map[string]any)["conclusion"] = map[string]any{"formula": "reliable(public_libraries)", "en": "reliable(public_libraries)"}
	own := th["instances"].([]any)[1].(map[string]any)
	own["scheme"] = map[string]any{"walton_id": "other", "compendium": nil, "wag_id": nil, "fit": "reconstructed", "confidence": 0.5, "alternatives": []any{}}
	own["bindings"] = map[string]any{}
	own["premises"] = own["premises"].([]any)[:1]
	own["conclusion"] = map[string]any{"formula": "reliable(public_libraries)", "en": "reliable(public_libraries)"}
	recordIn(files, "lv.3")["target"].(map[string]any)["actual"].(map[string]any)["formula"] = "reliable(public_libraries)"
	// Its rebuttal concludes against it (R22, R3.1), declared or not: bad is
	// no contrary of reliable.
	con := recordIn(files, "lv.3")["instances"].([]any)[0].(map[string]any)
	con["scheme"] = map[string]any{"walton_id": "other", "compendium": nil, "wag_id": nil, "fit": "reconstructed", "confidence": 0.8, "alternatives": []any{}}
	con["bindings"] = map[string]any{}
	con["conclusion"] = map[string]any{"formula": "¬reliable(public_libraries)", "en": "¬reliable(public_libraries)"}
	if got, err := checkGo(t, files); err != nil || len(got) > 0 {
		t.Errorf("KD6, reliable declared: %v %q", err, got)
	}
	delete(files["case.json"].(map[string]any), "contraries")
	if _, err := checkGo(t, files); err == nil || !strings.Contains(err.Error(), "its formula reliable(public_libraries) is not an evaluative predicate") {
		t.Errorf("KD6, reliable undeclared: %v", err)
	}
}

// Case KD9 (test_validate.py): R14 asks the thesis's primary instance, its
// none instance, to conclude the formula of the thesis's kind (D140 (d)).
func TestThesisConcludesTheFormulaOfItsKind(t *testing.T) {
	for _, tc := range []struct{ kind, claim, other, want string }{
		{"value", "lv.1", "bad(public_libraries)", `R14 the thesis concludes "bad(public_libraries)", not good(public_libraries), the case's thesis formula (a thesis of value)`},
		{"fact", "fx.1", "¬causes(evening_screen_use,poor_sleep)", `R14 the thesis concludes "¬causes(evening_screen_use,poor_sleep)", not causes(evening_screen_use,poor_sleep), the case's thesis formula (a thesis of fact)`},
	} {
		files := kindFiles(tc.kind)
		recordIn(files, tc.claim)["instances"].([]any)[0].(map[string]any)["conclusion"] = map[string]any{"formula": tc.other, "en": tc.other}
		got, err := checkGo(t, files)
		if err != nil || !contains(got[tc.claim], tc.want) {
			t.Errorf("KD9, %s: %v %q, want %q", tc.kind, err, got[tc.claim], tc.want)
		}
	}
}

// policyFiles is test_validate.py's made_up_discussion, as kindFiles writes
// a discussion: a thesis of policy that names no kind, with its pro.
func policyFiles() map[string]any {
	const thesis, pro = "lx.1", "lx.2"
	const action, actor, goal = "open_library_sundays", "village_council", "families_borrow_books"
	text := map[string]string{thesis: "The village library should open on Sundays.", pro: "Opening on Sundays would let working families borrow books."}
	cs := map[string]any{"format": "wag-case/1", "id": "lx-case", "discussion": "lx", "title": "Should the village library open on Sundays?",
		"thesis": map[string]any{"claim": thesis, "action": action}, "default_context": "present",
		"contexts": []any{map[string]any{"id": "present", "text": "A village deciding now whether its library opens on Sundays."}},
		"actors":   []any{map[string]any{"id": actor, "text": "The village council, which runs the library."}},
		"actions":  []any{map[string]any{"id": action, "actor": actor, "aliases": []any{}}}}
	lexicon := map[string]any{actor: "the village council", action: "the village council opens the library on Sundays", goal: "working families borrow books"}
	items := map[string]any{"discussion": map[string]any{"id": "lx", "title": cs["title"], "thesis_claim_id": thesis, "thesis": text[thesis]},
		"items": []any{
			map[string]any{"kialo_claim_id": thesis, "depth": 0, "text": text[thesis], "kialo_parents": []any{}, "ancestors": []any{},
				"siblings": []any{}, "children": []any{map[string]any{"claim_id": pro, "relation": "pro", "text": text[pro]}}},
			map[string]any{"kialo_claim_id": pro, "depth": 1, "text": text[pro],
				"kialo_parents": []any{map[string]any{"claim_id": thesis, "relation": "pro"}},
				"ancestors":     []any{map[string]any{"claim_id": thesis, "relation_of_child": "pro", "text": text[thesis]}},
				"siblings":      []any{}, "children": []any{}}}}
	concl := "should_be_performed(" + action + ")"
	pm := func(role, f, status string) any {
		return map[string]any{"role": role, "formula": f, "en": f, "status": status}
	}
	ann := map[string]any{"format": Format2, "annotator": "model-x", "case": cs["id"], "items": []any{
		map[string]any{"kialo_claim_id": thesis, "literal": []any{text[thesis]},
			"instances": []any{map[string]any{"id": thesis + "#1", "primary": true,
				"scheme":   map[string]any{"walton_id": "none", "compendium": nil, "wag_id": nil, "fit": "none", "confidence": 0.9, "alternatives": []any{}},
				"bindings": map[string]any{}, "premises": []any{}, "conclusion": map[string]any{"formula": concl, "en": concl}}},
			"role":     map[string]any{"kind": "none", "confidence": 0.9, "cq": nil, "polarity": nil},
			"target":   map[string]any{"kialo_parent": nil, "kialo_relation": nil, "actual": nil},
			"evidence": map[string]any{"status": "assertion", "urls": []any{}}, "challenges": []any{},
			"notes": map[string]any{"text": "The thesis.", "candidate_pattern": nil}},
		map[string]any{"kialo_claim_id": pro, "literal": []any{text[pro]},
			"instances": []any{map[string]any{"id": pro + "#1", "primary": true,
				"scheme": map[string]any{"walton_id": "positive_consequences", "compendium": "33.1", "wag_id": "AS:consequences",
					"fit": "reconstructed", "confidence": 0.8, "alternatives": []any{}},
				"bindings": map[string]any{"A": action, "G": goal},
				"premises": []any{pm("premise", "brings_about("+action+","+goal+")", "explicit"), pm("premise", "good("+goal+")", "supplied"),
					pm("exception", "bad_outweighs("+action+","+goal+")", "supplied"), pm("exception", "too_slight("+action+","+goal+")", "supplied"),
					pm("exception", "gain_discounted_by_bearer("+action+","+goal+")", "supplied"),
					pm("exception", "better_alternative("+action+","+goal+")", "supplied"), pm("exception", "net_cost("+action+")", "supplied")},
				"conclusion": map[string]any{"formula": concl, "en": concl}}},
			"role": map[string]any{"kind": "independent_pro", "confidence": 0.8, "cq": nil, "polarity": "for"},
			"target": map[string]any{"kialo_parent": thesis, "kialo_relation": "pro",
				"actual": map[string]any{"claim": thesis, "instance": thesis + "#1", "part": "conclusion", "formula": concl}},
			"evidence": map[string]any{"status": "assertion", "urls": []any{}}, "challenges": []any{},
			"notes": map[string]any{"text": "A good outcome of the action.", "candidate_pattern": nil}}}}
	return map[string]any{"case.json": cs, "lexicon.json": lexicon, "items.json": items, "records.json": ann}
}

// pyErrorsByClaim is validate.py's errors by what each names: a claim, the
// case record (case.json), items.json, inputs, or "" for a line that names
// none; nil if it printed no result.
func pyErrorsByClaim(out string) map[string][]string {
	errs := map[string][]string{}
	in, result := false, false
	for _, line := range strings.Split(out, "\n") {
		switch {
		case strings.HasPrefix(line, "ERRORS"):
			in, result = true, true
		case strings.HasPrefix(line, "UNRESOLVED") || strings.HasPrefix(line, "items "):
			in, result = false, true
		case strings.HasPrefix(line, "OK"):
			result = true
		case in && line != "":
			if who, msg, ok := strings.Cut(line, ": "); ok {
				errs[who] = append(errs[who], msg)
			} else {
				errs[""] = append(errs[""], line)
			}
		}
	}
	if !result {
		return nil
	}
	return errs
}

// kindVariant is a change to a made-up discussion's files (kindFiles), and
// what validate.py refuses then: "" nothing, else case.json or a claim.
type kindVariant struct {
	name, kind, refuses string
	change              func(files map[string]any)
}

// The Go check against validate.py on change 3's made-up discussions
// (kindFiles: a thesis of value, of fact, and of policy), in TS9's style: Go
// writes each variant's files, and both check them. A case record one refuses
// the other refuses (validate.py's case.json errors, FromDir's error). On
// every other variant both refuse the same claims, and say the same of each:
// a record that breaks the field contract with the same breaches, and the
// rules validator_rules.go ports with the same messages (ported).
func TestKindsAgreeWithValidatePy(t *testing.T) {
	py, err := exec.LookPath("python3")
	if err != nil {
		t.Skip("no python3")
	}
	script, err := filepath.Abs("../../../docs/kialo-batch2/validate.py")
	if err != nil {
		t.Fatal(err)
	}
	type outcome struct {
		dir, out string
	}
	variants := kindVariants()
	outcomes := make([]outcome, len(variants))
	for i, v := range variants {
		files := kindFiles(v.kind)
		if v.change != nil {
			v.change(files)
		}
		outcomes[i].dir = writeFiles(t, files)
	}
	var wg sync.WaitGroup
	sem := make(chan struct{}, runtime.NumCPU())
	for i := range outcomes {
		wg.Add(1)
		go func(o *outcome) {
			defer wg.Done()
			sem <- struct{}{}
			defer func() { <-sem }()
			cmd := exec.Command(py, "-I", "-B", script, filepath.Join(o.dir, "records.json"),
				"--case", filepath.Join(o.dir, "case.json"), "--items", filepath.Join(o.dir, "items.json"))
			b, _ := cmd.Output() // it exits 1 when it finds errors
			o.out = string(b)
		}(&outcomes[i])
	}
	wg.Wait()
	compared := 0
	for i, v := range variants {
		o := outcomes[i]
		want := pyErrorsByClaim(o.out)
		if want == nil {
			t.Errorf("%s: validate.py printed no result: %s", v.name, o.out)
			continue
		}
		if v.refuses == "" && len(want) > 0 || v.refuses != "" && len(want[v.refuses]) == 0 {
			t.Errorf("%s: validate.py refuses %q, not what the case is for (%q)", v.name, want, v.refuses)
		}
		d, err := FromDir(o.dir)
		if (err != nil) != (len(want["case.json"]) > 0) {
			t.Errorf("%s: the case record: the Go check says %v, validate.py %q", v.name, err, want["case.json"])
		}
		if err != nil {
			compared++
			continue
		}
		c, err := LoadCollection(d.WaltonYAML())
		if err != nil {
			t.Fatal(err)
		}
		raw, err := os.ReadFile(filepath.Join(o.dir, "records.json"))
		if err != nil {
			t.Fatal(err)
		}
		format, anns, err := parseAnnotationFile(raw)
		if err != nil {
			t.Fatal(err)
		}
		for who := range want {
			if who != "case.json" && d.Item(who) == nil {
				t.Errorf("%s: validate.py's errors of no claim: %q", v.name, want[who])
			}
		}
		for _, id := range d.IDs() {
			got := c.CheckIn(anns[id], d, anns, format)
			switch {
			case len(got) > 0 != (len(want[id]) > 0):
				t.Errorf("%s: %s: the Go check says %q, validate.py %q", v.name, id, got, want[id])
			case len(got) > 0 && equalStrings(got, shapeErrors(anns[id], d)):
				if !sameMessages(got, want[id]) {
					t.Errorf("%s: %s breaks the field contract: the Go check says %q, validate.py %q", v.name, id, got, want[id])
				}
			case !sameMessages(ported(got), ported(want[id])):
				t.Errorf("%s: %s: the Go check's ported rules say %q, validate.py's %q", v.name, id, ported(got), ported(want[id]))
			}
			compared++
		}
	}
	if compared == 0 {
		t.Fatal("nothing compared")
	}
}

// kindVariants are TestKindsAgreeWithValidatePy's variants: each discussion as
// it is, its case record changed (KD2-KD8 of test_validate.py), its thesis's
// record concluding another formula (KD9), and change 3's fields under a
// thesis of value or fact.
func kindVariants() []kindVariant {
	caseOf := func(files map[string]any) map[string]any { return files["case.json"].(map[string]any) }
	thesis := func(key string, value any) func(map[string]any) {
		return func(files map[string]any) { caseOf(files)["thesis"].(map[string]any)[key] = value }
	}
	without := func(key string) func(map[string]any) {
		return func(files map[string]any) { delete(caseOf(files)["thesis"].(map[string]any), key) }
	}
	contraries := func(value any) func(map[string]any) {
		return func(files map[string]any) { caseOf(files)["contraries"] = value }
	}
	against := func(f string) func(map[string]any) {
		return func(files map[string]any) { againstTheThesis(files, f) }
	}
	concludes := func(claim, f string) func(map[string]any) {
		return func(files map[string]any) {
			recordIn(files, claim)["instances"].([]any)[0].(map[string]any)["conclusion"] = map[string]any{"formula": f, "en": f}
		}
	}
	return []kindVariant{
		{"the value discussion", "value", "", nil},
		{"the fact discussion", "fact", "", nil},
		{"the policy discussion, which names no kind", "policy", "", nil},
		{"KD2 the policy discussion, kind policy", "policy", "", thesis("kind", "policy")},
		{"KD3 another kind", "value", "case.json", thesis("kind", "opinion")},
		{"KD3 a kind that is null", "fact", "case.json", thesis("kind", nil)},
		{"KD4 a policy with a formula", "policy", "case.json", thesis("formula", "should_be_performed(open_library_sundays)")},
		{"KD4 a value with an action", "value", "case.json", thesis("action", "open_library_sundays")},
		{"KD4 a fact with no formula", "fact", "case.json", without("formula")},
		{"KD10 a thesis that is not an object", "value", "case.json", func(files map[string]any) { caseOf(files)["thesis"] = []any{"lv.1"} }},
		{"KD5 a negated value", "value", "case.json", thesis("formula", "¬good(public_libraries)")},
		{"KD5 an undeclared predicate", "value", "case.json", thesis("formula", "reliable(public_libraries)")},
		{"KD5 a trailing comma", "value", "case.json", thesis("formula", "good(public_libraries,)")},
		{"KD5 an atom the lexicon lacks", "value", "case.json", thesis("formula", "good(public_parks)")},
		{"KD5 a value written with spaces", "value", "", thesis("formula", " good( public_libraries ) ")},
		{"KD7 a pair of one", "value", "case.json", contraries([]any{[]any{"good"}})},
		{"KD7 contraries declared", "value", "", contraries([]any{[]any{"good", "bad"}, []any{"reliable", "unreliable"}})},
		{"KD8 a fact that is an evaluation", "fact", "case.json", thesis("formula", "good(evening_screen_use)")},
		{"KD8 a fact atom the lexicon lacks", "fact", "case.json", thesis("formula", "causes(evening_screen_use,daytime_naps)")},
		{"KD8 a negated fact", "fact", "fx.1", thesis("formula", "¬causes(evening_screen_use,poor_sleep)")},
		{"KD9 the value thesis concludes its contrary", "value", "lv.1", concludes("lv.1", "bad(public_libraries)")},
		{"KD9 the fact thesis concludes its negation", "fact", "fx.1", concludes("fx.1", "¬causes(evening_screen_use,poor_sleep)")},
		{"KD9 the policy thesis concludes another formula", "policy", "lx.1", concludes("lx.1", "should_be_performed(village_council)")},
		{"PA lv.2 does not propose child_literacy", "value", "lv.2", func(files map[string]any) { delete(recordIn(files, "lv.2"), "proposed_atoms") }},
		{"PA lv.2 proposes an atom the lexicon has", "value", "lv.2", func(files map[string]any) {
			recordIn(files, "lv.2")["proposed_atoms"].(map[string]any)["public_libraries"] = "the town's public libraries"
		}},
		{"PA fx.3 proposes an atom it does not use, which is no error", "fact", "", func(files map[string]any) {
			recordIn(files, "fx.3")["proposed_atoms"] = map[string]any{"stress": "people are under stress"}
		}},
		{"NF lv.3's narrative form is parable", "value", "lv.3", func(files map[string]any) { recordIn(files, "lv.3")["narrative_form"] = "parable" }},
		{"NF fx.2's narrative form is null", "fact", "fx.2", func(files map[string]any) { recordIn(files, "fx.2")["narrative_form"] = nil }},
		{"CN1 the contrary of a value", "value", "", against("bad(public_libraries)")},
		{"CN2 a value's negation", "value", "", against("¬good(public_libraries)")},
		{"CN3 not against a value: its contrary's negation", "value", "lv.1", against("¬bad(public_libraries)")},
		{"CN3 not against a value: an undeclared predicate", "value", "lv.1", against("harmful(public_libraries)")},
		{"CN4 a declared contrary", "value", "", func(files map[string]any) {
			contraries([]any{[]any{"good", "harmful"}})(files)
			againstTheThesis(files, "harmful(public_libraries)")
		}},
		{"CN4 two contraries", "value", "lv.1", func(files map[string]any) {
			contraries([]any{[]any{"good", "harmful"}})(files)
			againstTheThesis(files, "¬bad(public_libraries)")
		}},
		{"CN5 a fact's negation", "fact", "", against("¬causes(evening_screen_use,poor_sleep)")},
		{"CN5 no contrary of a fact", "fact", "fx.1", against("prevents(evening_screen_use,poor_sleep)")},
		{"CN6 a negated evaluation: another evaluation", "fact", "fx.1", func(files map[string]any) {
			thesis("formula", "¬good(evening_screen_use)")(files)
			concludes("fx.1", "¬good(evening_screen_use)")(files)
			againstTheThesis(files, "bad(evening_screen_use)")
		}},
		// R14 by kind (R3.1; the reviews of revision 3: A E11, B change3 E2):
		// KD12-KD14 of test_validate.py.
		{"KD12 A's 00: a verdict on an action as a fact", "fact", "case.json", replacedBy(thesisAlone("fact", "should_be_performed(evening_screen_use)"))},
		{"KD12 a negated verdict as a fact", "fact", "case.json", replacedBy(thesisAlone("fact", "¬should_be_performed(evening_screen_use)"))},
		{"KD12 B's policy-as-fact", "policy", "case.json", replacedBy(policyAsFact())},
		{"KD13 A's 02: a fact with no argument", "fact", "case.json", replacedBy(thesisAlone("fact", "causes()"))},
		{"KD13 A's 03: a fact with a trailing comma", "fact", "case.json", replacedBy(thesisAlone("fact", "causes(evening_screen_use,)"))},
		{"KD13 a fact over a formula", "fact", "case.json", replacedBy(thesisAlone("fact", "causes(evening_screen_use,causes(poor_sleep,evening_screen_use))"))},
		{"KD13 A's 04: a fact over atoms", "fact", "", replacedBy(thesisAlone("fact", "causes(evening_screen_use,poor_sleep)"))},
		{"KD13 an atom alone as a fact", "fact", "", replacedBy(thesisAlone("fact", "poor_sleep"))},
		{"KD14 A's 05: a value of an action of the case", "value", "case.json", replacedBy(valueOfAnAction("public_libraries", nil))},
		{"KD14 a value of an alias of an action", "value", "case.json", replacedBy(valueOfAnAction("fund_public_libraries", []any{"public_libraries"}))},
		{"KD14 a declared action the value does not name", "value", "", replacedBy(valueOfAnAction("fund_public_libraries", nil))},
		// R22 (R3.1; D138, D147; A E11, B change3 E1): OA1 and OA2.
		{"OA1 A's 06: a bare rebuttal concludes its target", "value", "lv.3", replacedBy(aRebuttal("good(public_libraries)"))},
		{"OA1 A's 07: its contrary", "value", "", replacedBy(aRebuttal("bad(public_libraries)"))},
		{"OA1 A's 08: its negation", "value", "", replacedBy(aRebuttal("¬good(public_libraries)"))},
		{"OA1 A's 09: another subject's evaluation", "value", "lv.3", replacedBy(aRebuttal("bad(road_repairs_delayed)"))},
		{"OA2 B's wrong_subject_rebuttal", "value", "lv.3", replacedBy(bRebuttals()["wrong_subject_rebuttal"])},
		{"OA2 B's other_valid_rebuttal_control", "value", "", replacedBy(bRebuttals()["other_valid_rebuttal_control"])},
		{"OA2 B's same_side_rebuttal", "value", "lv.3", replacedBy(bRebuttals()["same_side_rebuttal"])},
		{"OA7 a declared contrary", "value", "", replacedBy(declaredContrary("harmful(public_libraries)"))},
		{"OA7 not a contrary", "value", "lv.3", replacedBy(declaredContrary("¬bad(public_libraries)"))},
	}
}

// againstTheThesis is test_validate.py's against_the_thesis: a second
// argument by the discussion at the thesis of a made-up discussion's files
// (kindFiles), coded with Other, its first premise the first argument's,
// concluding formula; the con claim (lv.3, fx.3) a rebuttal of it at that
// conclusion, whose primary instance is Other and concludes formula's
// negation: since R3.1 an attack concludes against its target (R22, D138),
// and before it the con claim kept its own conclusion, which rebutted some
// of the formulas it was put against with that very formula or another
// subject's. The thesis's claim and the argument's id.
func againstTheThesis(files map[string]any, formula string) (string, string) {
	first := files["case.json"].(map[string]any)["thesis"].(map[string]any)["claim"].(string)
	rec := recordIn(files, first)
	insts := rec["instances"].([]any)
	premise := map[string]any{}
	for k, v := range insts[1].(map[string]any)["premises"].([]any)[0].(map[string]any) {
		premise[k] = v
	}
	id := first + "#3"
	rec["instances"] = append(insts, map[string]any{"id": id, "primary": false, "by": "the discussion",
		"scheme":   map[string]any{"walton_id": "other", "compendium": nil, "wag_id": nil, "fit": "reconstructed", "confidence": 0.5, "alternatives": []any{}},
		"bindings": map[string]any{}, "premises": []any{premise}, "conclusion": map[string]any{"formula": formula, "en": formula}})
	con := recordIn(files, strings.Split(first, ".")[0]+".3")
	con["role"] = map[string]any{"kind": "rebuttal", "confidence": 0.8, "cq": nil, "polarity": "against"}
	con["target"].(map[string]any)["actual"] = map[string]any{"claim": first, "instance": id, "part": "conclusion", "formula": formula}
	against := "¬" + formula
	if f, ok := strings.CutPrefix(formula, "¬"); ok {
		against = f
	}
	own := con["instances"].([]any)[0].(map[string]any)
	own["scheme"] = map[string]any{"walton_id": "other", "compendium": nil, "wag_id": nil, "fit": "reconstructed", "confidence": 0.5, "alternatives": []any{}}
	own["bindings"] = map[string]any{}
	own["conclusion"] = map[string]any{"formula": against, "en": against}
	return first, id
}

// Cases CN1-CN6 (test_validate.py): R20 accepts, as what an argument by the
// discussion concludes, the statement of its claim, its negation, and, when
// the statement is an evaluation (an evaluative predicate, not negated), the
// statement with each of its predicate's contraries in its place (D138, D140
// (d)). A fact is met by its negation only.
func TestContraries(t *testing.T) {
	findings := func(files map[string]any, claim string) []string {
		t.Helper()
		got, err := checkGo(t, files)
		if err != nil {
			t.Fatal(err)
		}
		return got[claim]
	}
	refused := func(id, f, claim, stmt, contraries string) []string {
		nor := ""
		if contraries != "" {
			nor = " nor its contrary (" + contraries + ")"
		}
		return []string{"R20 " + id + " is by the discussion and concludes " + f + ", neither " + claim + "'s statement (" + stmt + ") nor its negation" + nor + ": record it at the claim whose statement it argues"}
	}
	for _, f := range []string{"bad(public_libraries)", "good(public_libraries)", "¬good(public_libraries)"} {
		files := kindFiles("value")
		first, _ := againstTheThesis(files, f)
		if got := findings(files, first); len(got) > 0 {
			t.Errorf("CN1, CN2: at good(public_libraries), %s: %q", f, got)
		}
	}
	for _, f := range []string{"¬bad(public_libraries)", "bad(road_repairs_delayed)", "harmful(public_libraries)"} {
		files := kindFiles("value")
		first, id := againstTheThesis(files, f)
		if got, want := findings(files, first), refused(id, f, first, "good(public_libraries)", "bad(public_libraries)"); !equalStrings(got, want) {
			t.Errorf("CN3: %q, want %q", got, want)
		}
	}
	files := kindFiles("value")
	files["case.json"].(map[string]any)["contraries"] = []any{[]any{"good", "harmful"}}
	if first, _ := againstTheThesis(files, "harmful(public_libraries)"); len(findings(files, first)) > 0 {
		t.Errorf("CN4, a declared contrary: %q", findings(files, first))
	}
	files = kindFiles("value")
	files["case.json"].(map[string]any)["contraries"] = []any{[]any{"good", "harmful"}}
	first, id := againstTheThesis(files, "¬bad(public_libraries)")
	if got, want := findings(files, first), refused(id, "¬bad(public_libraries)", first, "good(public_libraries)", "bad(public_libraries) or harmful(public_libraries)"); !equalStrings(got, want) {
		t.Errorf("CN4, two contraries: %q, want %q", got, want)
	}
	files = kindFiles("fact")
	if first, _ := againstTheThesis(files, "¬causes(evening_screen_use,poor_sleep)"); len(findings(files, first)) > 0 {
		t.Errorf("CN5, a fact's negation: %q", findings(files, first))
	}
	for _, f := range []string{"prevents(evening_screen_use,poor_sleep)", "causes(poor_sleep,evening_screen_use)"} {
		files := kindFiles("fact")
		first, id := againstTheThesis(files, f)
		if got, want := findings(files, first), refused(id, f, first, "causes(evening_screen_use,poor_sleep)", ""); !equalStrings(got, want) {
			t.Errorf("CN5: %q, want %q", got, want)
		}
	}
	// CN6: a negated evaluation, a thesis of fact (KD8), has no contrary.
	for _, tc := range []struct {
		f       string
		refused bool
	}{{"good(evening_screen_use)", false}, {"bad(evening_screen_use)", true}} {
		files := kindFiles("fact")
		files["case.json"].(map[string]any)["thesis"].(map[string]any)["formula"] = "¬good(evening_screen_use)"
		recordIn(files, "fx.1")["instances"].([]any)[0].(map[string]any)["conclusion"] = map[string]any{"formula": "¬good(evening_screen_use)", "en": "x"}
		first, id := againstTheThesis(files, tc.f)
		var mine []string
		for _, e := range findings(files, first) {
			if strings.HasPrefix(e, "R20 "+id+" ") {
				mine = append(mine, e)
			}
		}
		var want []string
		if tc.refused {
			want = refused(id, tc.f, first, "¬good(evening_screen_use)", "")
		}
		if !equalStrings(mine, want) {
			t.Errorf("CN6, %s: %q, want %q", tc.f, mine, want)
		}
	}
}

// replacedBy is a change to a made-up discussion's files (kindVariant) that
// puts other's files in their place.
func replacedBy(other map[string]any) func(files map[string]any) {
	return func(files map[string]any) {
		for k := range files {
			delete(files, k)
		}
		for k, v := range other {
			files[k] = v
		}
	}
}

// thesisAlone is test_validate.py's thesis_alone: Review A's fixture for a
// thesis's kind (the reviews of revision 3, A E11: checks/change3.py's
// thesis), kindFiles(kind) narrowed to its thesis, whose case record states
// f and whose none instance, its only one, concludes it.
func thesisAlone(kind, f string) map[string]any {
	files := kindFiles(kind)
	th := files["case.json"].(map[string]any)["thesis"].(map[string]any)
	th["formula"] = f
	first := th["claim"].(string)
	items := files["items.json"].(map[string]any)
	head := items["items"].([]any)[0].(map[string]any)
	head["children"] = []any{}
	items["items"] = []any{head}
	rec := recordIn(files, first)
	files["records.json"].(map[string]any)["items"] = []any{rec}
	own := rec["instances"].([]any)[0].(map[string]any)
	own["conclusion"] = map[string]any{"formula": f, "en": f}
	rec["instances"] = []any{own}
	delete(rec, "proposed_atoms")
	rec["narrative_form"] = "none"
	return files
}

// valueOfAnAction is Review A's case 05 (A E11): the value thesis
// good(public_libraries) alone (thesisAlone), in a case that declares the
// town an actor and action its action, with these aliases.
func valueOfAnAction(action string, aliases []any) map[string]any {
	files := thesisAlone("value", "good(public_libraries)")
	lex := files["lexicon.json"].(map[string]any)
	lex["town"], lex["fund_public_libraries"] = "the town", "the town funds its public libraries"
	if aliases == nil {
		aliases = []any{}
	}
	cs := files["case.json"].(map[string]any)
	cs["actors"] = []any{map[string]any{"id": "town", "text": "The town."}}
	cs["actions"] = []any{map[string]any{"id": action, "actor": "town", "aliases": aliases}}
	return files
}

// policyAsFact is Review B's policy-as-fact (B change3 E2:
// audit/change3/probe.py): the made-up policy discussion (policyFiles) with
// its thesis relabelled a fact, should_be_performed of its action, and every
// record unchanged.
func policyAsFact() map[string]any {
	files := policyFiles()
	th := files["case.json"].(map[string]any)["thesis"].(map[string]any)
	th["formula"] = "should_be_performed(" + th["action"].(string) + ")"
	delete(th, "action")
	th["kind"] = "fact"
	return files
}

// aRebuttal is test_validate.py's a_rebuttal: Review A's ordinary rebuttal
// (A E11: checks/change3.py's rebuttal, its cases 06-09), the value
// discussion with lv.3's instance replaced by a copy of the thesis's bare
// (none) instance, concluding f; lv.3 stays a rebuttal of
// good(public_libraries).
func aRebuttal(f string) map[string]any {
	files := kindFiles("value")
	ins := map[string]any{}
	for k, v := range recordIn(files, "lv.1")["instances"].([]any)[0].(map[string]any) {
		ins[k] = v
	}
	ins["id"] = "lv.3#1"
	ins["conclusion"] = map[string]any{"formula": f, "en": f}
	recordIn(files, "lv.3")["instances"] = []any{ins}
	return files
}

// bRebuttals is test_validate.py's b_rebuttals: Review B's rebuttals (B
// change3 E1: audit/change3/probe.py), by B's names.
func bRebuttals() map[string]map[string]any {
	wrong := kindFiles("value")
	rec := recordIn(wrong, "lv.3")
	b, _ := json.Marshal(rec["instances"].([]any)[0])
	var swapped map[string]any
	_ = json.Unmarshal([]byte(strings.NewReplacer("public_libraries", "road_repairs_delayed", "road_repairs_delayed", "public_libraries").Replace(string(b))), &swapped)
	rec["instances"] = []any{swapped}
	asOther := func(concl string) map[string]any {
		files := kindFiles("value")
		ins := recordIn(files, "lv.3")["instances"].([]any)[0].(map[string]any)
		sc := ins["scheme"].(map[string]any)
		sc["walton_id"], sc["fit"] = "other", "reconstructed"
		ins["bindings"] = map[string]any{}
		if concl != "" {
			ins["conclusion"] = map[string]any{"formula": concl, "en": concl}
		}
		return files
	}
	return map[string]map[string]any{"wrong_subject_rebuttal": wrong, "other_valid_rebuttal_control": asOther(""),
		"same_side_rebuttal": asOther("good(public_libraries)"), "value_control": kindFiles("value")}
}

// Cases KD12-KD14 (test_validate.py): R14 by kind (R3.1; the reviews of
// revision 3: A E11, B change3 E2; verifier V3). A thesis of fact is no
// verdict on an action, should_be_performed negated or not, whatever its
// argument (A's 00; B's policy-as-fact); it is an atom, or a predicate
// applied to atoms, negated or not, with no empty argument (A's 02, 03);
// and a value evaluates no action of the case, nor an alias of one (A's
// 05). A negated evaluation stays a fact, by design (KD8).
func TestThesisKindsByKind(t *testing.T) {
	verdict := func(f string) string {
		return "its thesis is of fact, but its formula " + f + " is a verdict on an action (should_be_performed): a thesis of policy, which states its action (D140, K2)"
	}
	notProposition := func(f string) string {
		return "its thesis is of fact, but its formula " + f + " is not a proposition over atoms: an atom, or a predicate applied to atoms, negated or not (D140)"
	}
	ofAction := func(what string) string {
		return "its thesis is of value, but its formula good(public_libraries) evaluates public_libraries, " + what + ": a value evaluates a thing, an event or a state that is not an action, and a verdict on an action is a thesis of policy (D140, K2)"
	}
	type refusal struct {
		name  string
		files map[string]any
		want  string
	}
	cases := []refusal{
		{"KD12 A's 00", thesisAlone("fact", "should_be_performed(evening_screen_use)"), verdict("should_be_performed(evening_screen_use)")},
		{"KD12 negated", thesisAlone("fact", "¬should_be_performed(evening_screen_use)"), verdict("¬should_be_performed(evening_screen_use)")},
		{"KD12 B's policy-as-fact", policyAsFact(), verdict("should_be_performed(open_library_sundays)")},
		{"KD14 A's 05", valueOfAnAction("public_libraries", nil), ofAction("an action of the case")},
		{"KD14 an alias", valueOfAnAction("fund_public_libraries", []any{"public_libraries"}), ofAction("an alias of the case's action fund_public_libraries")},
	}
	for _, f := range []string{"causes()", "causes(evening_screen_use,)", "causes(,poor_sleep)", "causes(evening_screen_use,,poor_sleep)",
		"Causes(evening_screen_use,poor_sleep)", "causes(evening_screen_use,¬poor_sleep)",
		"causes(evening_screen_use,causes(poor_sleep,evening_screen_use))", "causes(evening_screen_use",
		"¬¬causes(evening_screen_use,poor_sleep)", "Poor_sleep"} {
		cases = append(cases, refusal{"KD13 " + f, thesisAlone("fact", f), notProposition(f)})
	}
	for _, tc := range cases {
		if _, err := checkGo(t, tc.files); err == nil || !strings.Contains(err.Error(), tc.want) {
			t.Errorf("%s: %v, want %q", tc.name, err, tc.want)
		}
	}
	// The controls: A's 04, its negation, an atom alone, a negated
	// evaluation (KD8) and spaces as a fact; a declared action that the value
	// does not name.
	controls := map[string]map[string]any{"KD14 another action": valueOfAnAction("fund_public_libraries", nil)}
	for _, f := range []string{"causes(evening_screen_use,poor_sleep)", "¬causes(evening_screen_use,poor_sleep)", "poor_sleep",
		"¬good(evening_screen_use)", " causes( evening_screen_use , poor_sleep ) "} {
		controls["KD13 "+f] = thesisAlone("fact", f)
	}
	for name, files := range controls {
		if got, err := checkGo(t, files); err != nil || len(got) > 0 {
			t.Errorf("%s: %v %q", name, err, got)
		}
	}
}

// readByR22 tells whether R22 reads a record: a reply against its target
// (polarity against), not a proposal of another course, an amended action or
// a backing, at a conclusion or a premise whose instance and formula its
// target names (test_validate.py's read_by_r22).
func readByR22(a Annotation) bool {
	r, _ := a["role"].(map[string]any)
	tg, _ := a["target"].(map[string]any)
	act, _ := tg["actual"].(map[string]any)
	kind, _ := r["kind"].(string)
	_, formula := act["formula"].(string)
	_, instance := act["instance"].(string)
	return r["polarity"] == "against" && kind != "action_amendment" && kind != "alternative_means" && kind != "premise_backing" &&
		(act["part"] == "conclusion" || act["part"] == "premise") && formula && instance
}

// Cases OA1-OA7 (test_validate.py): R22 (R3.1; D138, D147; the reviews of
// revision 3: A E11, B change3 E1; verifier V3, whose prototype it follows).
// An attack's primary instance concludes against its target exactly: its
// formula's negation or, of an evaluation, its contrary; a bare assertion
// (none) at a premise concludes its own statement, never the formula it
// attacks (D147). Project reference v1's 17 attacks pass. A claim at an
// exception is R8's, and so is an answer scheme (R11 places it there).
func TestOrdinaryAttacks(t *testing.T) {
	refused := func(f string) map[string][]string {
		return map[string][]string{"lv.3": {"R22 an attack at the conclusion good(public_libraries) concludes " + f + ", not ¬good(public_libraries) or bad(public_libraries) (D138)"}}
	}
	same := func(got, want map[string][]string) bool {
		if len(got) != len(want) {
			return false
		}
		for k, v := range want {
			if !equalStrings(got[k], v) {
				return false
			}
		}
		return true
	}
	// OA1: Review A's cases 06 to 09.
	for _, tc := range []struct {
		n, f string
		ok   bool
	}{{"06", "good(public_libraries)", false}, {"07", "bad(public_libraries)", true}, {"08", "¬good(public_libraries)", true}, {"09", "bad(road_repairs_delayed)", false}} {
		want := map[string][]string{}
		if !tc.ok {
			want = refused(tc.f)
		}
		if got, err := checkGo(t, aRebuttal(tc.f)); err != nil || !same(got, want) {
			t.Errorf("OA1, A's %s (%s): %v %q, want %q", tc.n, tc.f, err, got, want)
		}
	}
	// OA2: Review B's rebuttals and its controls.
	for name, files := range bRebuttals() {
		want := map[string][]string{}
		switch name {
		case "wrong_subject_rebuttal":
			want = refused("bad(road_repairs_delayed)")
		case "same_side_rebuttal":
			want = refused("good(public_libraries)")
		}
		if got, err := checkGo(t, files); err != nil || !same(got, want) {
			t.Errorf("OA2, B's %s: %v %q, want %q", name, err, got, want)
		}
	}
	// OA3: project reference v1, whose 17 attacks pass.
	d, c := builtin(t)
	set := annotatorGold(t, d)
	n := 0
	for _, id := range d.IDs() {
		if readByR22(set[id]) {
			n++
		}
		for _, f := range c.CheckIn(set[id], d, set, 2) {
			if strings.HasPrefix(f, "R22 ") {
				t.Errorf("OA3, %s: %s", id, f)
			}
		}
	}
	if n != 17 {
		t.Errorf("OA3: R22 reads %d of the reference's records, not 17", n)
	}
	// OA4: D147 on 13292.135, a bare assertion at a premise.
	target := "current_circumstances(meat_production_and_consumption_harm_environment)"
	a := set["13292.135"]
	if f := a["target"].(map[string]any)["actual"].(map[string]any)["formula"]; f != target {
		t.Fatalf("OA4: 13292.135's target is %v", f)
	}
	concludeAs(a, target)
	if got, want := c.CheckIn(a, d, set, 2), []string{"R22 a bare assertion (none) at the premise " + target + " concludes that very premise: a bare assertion concludes its own statement, never the formula it attacks (D147)"}; !equalStrings(got, want) {
		t.Errorf("OA4: %q, want %q", got, want)
	}
	concludeAs(a, "¬"+target)
	if got := c.CheckIn(a, d, set, 2); len(got) > 0 {
		t.Errorf("OA4, a bare denial: %q", got)
	}
	// OA5: an attack on a premise whose primary is Other.
	for _, tc := range []struct{ claim, concl string }{
		{"13292.192", "would_be_realized(deforestation_slowed,reduced_meat_consumption)"}, {"13292.33", "other_protein_cheaper_than_meat"}} {
		set := annotatorGold(t, d)
		a := set[tc.claim]
		tf := a["target"].(map[string]any)["actual"].(map[string]any)["formula"].(string)
		concludeAs(a, tc.concl)
		if got, want := c.CheckIn(a, d, set, 2), []string{"R22 an attack at the premise " + tf + " concludes " + tc.concl + ", not ¬" + tf + " (D138)"}; !equalStrings(got, want) {
			t.Errorf("OA5, %s: %q, want %q", tc.claim, got, want)
		}
	}
	// OA6: a target that R13 refuses is not read again.
	set = annotatorGold(t, d)
	a = set["13292.192"]
	a["target"].(map[string]any)["actual"].(map[string]any)["formula"] = "would_be_realized(deforestation_slowed,crop_production_increased)"
	if got := c.CheckIn(a, d, set, 2); len(got) != 1 || !strings.HasPrefix(got[0], "R13 its target names would_be_realized(deforestation_slowed,crop_production_increased), which is not a premise of ") {
		t.Errorf("OA6: %q", got)
	}
	// OA7: a declared contrary is against an evaluation; ¬bad is not.
	for _, tc := range []struct {
		f  string
		ok bool
	}{{"harmful(public_libraries)", true}, {"¬bad(public_libraries)", false}} {
		files := declaredContrary(tc.f)
		want := map[string][]string{}
		if !tc.ok {
			want["lv.3"] = []string{"R22 an attack at the conclusion good(public_libraries) concludes " + tc.f + ", not ¬good(public_libraries) or bad(public_libraries) or harmful(public_libraries) (D138)"}
		}
		if got, err := checkGo(t, files); err != nil || !same(got, want) {
			t.Errorf("OA7, %s: %v %q, want %q", tc.f, err, got, want)
		}
	}
}

// declaredContrary is OA7's discussion (test_validate.py): B's Other
// rebuttal (bRebuttals) concluding f, in a case that declares harmful a
// contrary of good.
func declaredContrary(f string) map[string]any {
	files := bRebuttals()["other_valid_rebuttal_control"]
	files["case.json"].(map[string]any)["contraries"] = []any{[]any{"good", "harmful"}}
	recordIn(files, "lv.3")["instances"].([]any)[0].(map[string]any)["conclusion"] = map[string]any{"formula": f, "en": f}
	return files
}

// concludeAs makes a record's primary instance conclude f, and moves a
// challenge of the claim's own statement (one that names the instance and
// its conclusion) to f with it, so that R10 still holds.
func concludeAs[M ~map[string]any](a M, f string) {
	own := primary(Annotation(a))
	cm := own["conclusion"].(map[string]any)
	if chs, ok := a["challenges"].([]any); ok {
		for _, x := range chs {
			if ch, _ := x.(map[string]any); ch["instance"] == own["id"] && ch["formula"] == cm["formula"] {
				ch["formula"] = f
			}
		}
	}
	cm["formula"] = f
}
