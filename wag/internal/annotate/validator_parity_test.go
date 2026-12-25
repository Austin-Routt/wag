package annotate

import (
	"encoding/json"
	"fmt"
	"math/rand"
	"os"
	"os/exec"
	"path/filepath"
	"reflect"
	"regexp"
	"runtime"
	"sort"
	"strings"
	"sync"
	"testing"

	"gopkg.in/yaml.v2"
)

// The Go check against docs/kialo-batch2/validate.py on planted defects (the
// review of 3 December 2026, §5: a run counted as valid answers that the full
// validator refuses). The gold, read as an annotator's file (no pins,
// verifications or accepted readings, which are a gold's), is clean to both;
// each planted defect is one change to one claim's record, seeded or aimed at
// a rule, written as its own file. On every file both refuse the same claims,
// and say the same of each: a record that breaks the field contract with the
// same breaches, and the rules validator_rules.go ports with the same
// messages. (Other rules of a well-formed record are worded otherwise by each
// and are compared by what they refuse.) R26 is compared both ways: a file
// planted with R26 asked for (d138) is checked by validate.py --d138-steps
// and by the Go check with Collection.D138Steps, which refuse the same claims
// with the same messages; on every other file validate.py reports, and does
// not refuse, what the Go check asked for would refuse, word for word.
func TestCheckInAgreesWithValidatePy(t *testing.T) {
	py, err := exec.LookPath("python3")
	if err != nil {
		t.Skip("no python3")
	}
	d, c := builtin(t)
	asked := *c
	asked.D138Steps = true
	dir, err := filepath.Abs("../../../docs/kialo-batch2")
	if err != nil {
		t.Fatal(err)
	}
	raw, err := os.ReadFile(filepath.Join(dir, "gold.json"))
	if err != nil {
		t.Fatal(err)
	}
	var base map[string]any
	if err := json.Unmarshal(raw, &base); err != nil {
		t.Fatal(err)
	}
	base["annotator"] = "x"
	delete(base, "inputs")
	for _, x := range base["items"].([]any) {
		it := x.(map[string]any)
		delete(it, "verified")
		if tg, ok := it["target"].(map[string]any); ok {
			delete(tg, "accepted")
		}
	}
	defects := []plantedDefect{{name: "none (the gold as an annotator's file)", plant: func(map[string]map[string]any) bool { return true }}}
	defects = append(defects, aimedDefects()...)
	rng := rand.New(rand.NewSource(parityEnv("WAG_PARITY_SEED", 20261203)))
	ids := d.IDs()
	for i, n := 0, int(parityEnv("WAG_PARITY_N", 160)); i < n; i++ {
		claim := ids[rng.Intn(len(ids))]
		pick, op := rng.Int63(), rng.Intn(len(genericOps))
		defects = append(defects, plantedDefect{name: fmt.Sprintf("seeded %d", i), plant: func(items map[string]map[string]any) bool {
			return plantGeneric(items[claim], pick, op)
		}})
	}

	// Each defect's file, and validate.py's errors on it, run in parallel.
	tmp := t.TempDir()
	type outcome struct {
		file     string
		raw      []byte
		d138     bool
		errors   map[string][]string
		reported map[string][]string
		out      string
	}
	outcomes := make([]*outcome, len(defects))
	for i, df := range defects {
		var doc map[string]any
		b, _ := json.Marshal(base)
		_ = json.Unmarshal(b, &doc)
		items := map[string]map[string]any{}
		for _, x := range doc["items"].([]any) {
			it := x.(map[string]any)
			items[it["kialo_claim_id"].(string)] = it
		}
		if !df.plant(items) {
			continue
		}
		b, err := json.Marshal(doc)
		if err != nil {
			t.Fatal(err)
		}
		f := filepath.Join(tmp, fmt.Sprintf("defect-%03d.json", i))
		if err := os.WriteFile(f, b, 0o644); err != nil {
			t.Fatal(err)
		}
		outcomes[i] = &outcome{file: f, raw: b, d138: df.d138}
	}
	var wg sync.WaitGroup
	sem := make(chan struct{}, runtime.NumCPU())
	for _, o := range outcomes {
		if o == nil {
			continue
		}
		wg.Add(1)
		go func(o *outcome) {
			defer wg.Done()
			sem <- struct{}{}
			defer func() { <-sem }()
			args := []string{"-I", "-B", "validate.py", o.file}
			if o.d138 {
				args = append(args, "--d138-steps")
			}
			cmd := exec.Command(py, args...)
			cmd.Dir = dir
			b, _ := cmd.Output() // it exits 1 when it finds errors
			o.out = string(b)
			o.errors, o.reported = validatePyErrors(o.out), validatePyReported(o.out)
		}(o)
	}
	wg.Wait()

	compared := 0
	for i, o := range outcomes {
		if o == nil {
			continue
		}
		if o.errors == nil {
			t.Errorf("%s: validate.py printed no result: %s", defects[i].name, o.out)
			continue
		}
		format, anns, err := parseAnnotationFile(o.raw)
		if err != nil {
			t.Errorf("%s: %v", defects[i].name, err)
			continue
		}
		check := c
		if o.d138 {
			check = &asked
		}
		for _, id := range ids {
			got := check.CheckIn(anns[id], d, anns, format)
			want := o.errors[id]
			switch {
			case len(got) > 0 != (len(want) > 0):
				t.Errorf("%s: %s: the Go check says %q, validate.py %q", defects[i].name, id, got, want)
			case len(got) > 0 && equalStrings(got, shapeErrors(anns[id], d)):
				if !sameMessages(got, want) {
					t.Errorf("%s: %s breaks the field contract: the Go check says %q, validate.py %q", defects[i].name, id, got, want)
				}
			case !sameMessages(ported(got), ported(want)):
				t.Errorf("%s: %s: the Go check's ported rules say %q, validate.py's %q", defects[i].name, id, ported(got), ported(want))
			}
			// R26: on a file checked without it, what validate.py reports is
			// what the check asked for refuses; with it, validate.py reports
			// nothing (read where either finds a step).
			if len(o.reported[id]) > 0 || genericStep(anns[id]) != "" {
				var refused []string
				for _, m := range asked.CheckIn(anns[id], d, anns, format) {
					if strings.HasPrefix(m, "R26 ") {
						refused = append(refused, m)
					}
				}
				if o.d138 && len(o.reported[id]) > 0 || !o.d138 && !sameMessages(refused, o.reported[id]) {
					t.Errorf("%s: %s: validate.py reports %q, and the Go check asked for refuses %q", defects[i].name, id, o.reported[id], refused)
				}
			}
			compared++
		}
		if len(o.errors[""]) > 0 {
			t.Errorf("%s: validate.py's errors of no claim: %q", defects[i].name, o.errors[""])
		}
	}
	if compared == 0 {
		t.Fatal("nothing compared")
	}
}

// validatePyErrors is validate.py's errors by claim ("" for a line that names
// none); nil if it printed no result.
func validatePyErrors(out string) map[string][]string {
	errs := map[string][]string{}
	in, result := false, false
	for _, line := range strings.Split(out, "\n") {
		switch {
		case strings.HasPrefix(line, "ERRORS"):
			in, result = true, true
		case strings.HasPrefix(line, "UNRESOLVED") || strings.HasPrefix(line, "REPORTED") || strings.HasPrefix(line, "items "):
			in, result = false, true
		case strings.HasPrefix(line, "OK"):
			result = true
		case in && line != "":
			if claim, msg, ok := strings.Cut(line, ": "); ok && strings.HasPrefix(claim, "13292.") {
				errs[claim] = append(errs[claim], msg)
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

// validatePyReported is what validate.py reports and does not refuse (R26,
// not asked for), by claim: its REPORTED block's lines, each indented.
func validatePyReported(out string) map[string][]string {
	rep := map[string][]string{}
	in := false
	for _, line := range strings.Split(out, "\n") {
		switch {
		case strings.HasPrefix(line, "REPORTED"):
			in = true
		case in && strings.HasPrefix(line, "  "):
			claim, msg, _ := strings.Cut(strings.TrimPrefix(line, "  "), ": ")
			rep[claim] = append(rep[claim], msg)
		default:
			in = false
		}
	}
	return rep
}

// ported is the messages of the rules validator_rules.go ports with
// validate.py's wording.
func ported(msgs []string) []string {
	var out []string
	for _, m := range msgs {
		for _, p := range []string{"atom ", "unknown game CQ ", "R2 ", "R10 ", "R4 ", "R9 ", "R11 ", "R16 the scheme of ", "none scheme with fit ", "cause_to_effect lacks ", "R20 ", "R22 ", "R24 ", "R25 ", "R26 "} {
			if strings.HasPrefix(m, p) {
				out = append(out, m)
				break
			}
		}
	}
	return out
}

func sameMessages(a, b []string) bool {
	x, y := append([]string(nil), a...), append([]string(nil), b...)
	sort.Strings(x)
	sort.Strings(y)
	return equalStrings(x, y)
}

// genericOps are the seeded changes: a field removed, or given another value.
var genericOps = []string{"delete", "null", "empty", "number", "word", "empty list", "empty object", "blank"}

func genericValue(op string) any {
	switch op {
	case "null":
		return nil
	case "empty":
		return ""
	case "number":
		return float64(5)
	case "word":
		return "zz_bad"
	case "empty list":
		return []any{}
	case "empty object":
		return map[string]any{}
	}
	return "  "
}

// plantGeneric makes one seeded change to a claim's record: at the place
// pick chooses among its places (in a fixed order), the change op names.
func plantGeneric(it map[string]any, pick int64, op int) bool {
	type place struct {
		parent any
		key    any
	}
	var places []place
	var walk func(x any, top bool)
	walk = func(x any, top bool) {
		switch v := x.(type) {
		case map[string]any:
			for _, k := range sortedKeys(v) {
				if top && (k == "kialo_claim_id" || k == "adjudication") {
					continue
				}
				places = append(places, place{v, k})
				walk(v[k], false)
			}
		case []any:
			for i := range v {
				places = append(places, place{v, i})
				walk(v[i], false)
			}
		}
	}
	walk(it, true)
	if len(places) == 0 {
		return false
	}
	p := places[pick%int64(len(places))]
	switch parent := p.parent.(type) {
	case map[string]any:
		if genericOps[op] == "delete" {
			delete(parent, p.key.(string))
		} else {
			parent[p.key.(string)] = genericValue(genericOps[op])
		}
	case []any:
		if genericOps[op] == "delete" {
			parent[p.key.(int)] = nil // a list keeps its length: null in its place
		} else {
			parent[p.key.(int)] = genericValue(genericOps[op])
		}
	}
	return true
}

// plantedDefect is one change to the records of a file, by claim; plant
// returns false when the change does not apply. d138 checks the file with
// R26 asked for, as an error: validate.py --d138-steps, and the Go check with
// Collection.D138Steps.
type plantedDefect struct {
	name  string
	plant func(items map[string]map[string]any) bool
	d138  bool
}

// aimedDefects are changes aimed at the rules ported on 2026-12-03, on the
// gold's records that have them.
func aimedDefects() []plantedDefect {
	in := func(items map[string]map[string]any, claim, id string) map[string]any {
		for _, x := range items[claim]["instances"].([]any) {
			if i := x.(map[string]any); i["id"] == id {
				return i
			}
		}
		return nil
	}
	var out []plantedDefect
	add := func(name string, f func(items map[string]map[string]any) bool) {
		out = append(out, plantedDefect{name: name, plant: f})
	}
	// 13292.104#1, draft 4's better means (13292.123's until draft 4), planted back: draft 5 recoded 13292.104 as a
	// proposal of another course, which left the gold no better_means answer (betterMeansDraft4).
	addBM := func(name string, f func(items map[string]map[string]any) bool) {
		add(name, func(items map[string]map[string]any) bool { plantBetterMeans(items); return f(items) })
	}
	for _, bm := range [][2]string{{"13292.104", "13292.104#1"}} {
		claim, id := bm[0], bm[1]
		addBM("R9 "+id+" compares an action with itself", func(items map[string]map[string]any) bool {
			b := in(items, claim, id)["bindings"].(map[string]any)
			renameIn(in(items, claim, id), b["A2"].(string), b["A"].(string))
			return true
		})
		addBM("R9 "+id+" records no comparison", func(items map[string]map[string]any) bool {
			delete(in(items, claim, id), "comparison")
			return true
		})
		addBM("R9 "+id+" has another goal", func(items map[string]map[string]any) bool {
			b := in(items, claim, id)["bindings"].(map[string]any)
			g, ok := b["G"].(string)
			if ok {
				renameIn(in(items, claim, id), g, "tax_revenue_raised")
			}
			return ok
		})
		addBM("R11 "+claim+" at the conclusion", func(items map[string]map[string]any) bool {
			items[claim]["target"].(map[string]any)["actual"].(map[string]any)["part"] = "conclusion"
			return true
		})
	}
	for _, ce := range [][2]string{{"13292.11", "13292.11#2"}, {"13292.141", "13292.141#1"}} {
		claim, id := ce[0], ce[1]
		add("R4 "+id+"'s cause is an action of the case", func(items map[string]map[string]any) bool {
			i := in(items, claim, id)
			renameIn(i, i["bindings"].(map[string]any)["E1"].(string), "tax_meat")
			return true
		})
		add("R4 "+id+" without its has_occurred premise", func(items map[string]map[string]any) bool {
			i := in(items, claim, id)
			var keep []any
			for _, y := range i["premises"].([]any) {
				if f, _ := y.(map[string]any)["formula"].(string); !strings.HasPrefix(f, "has_occurred(") {
					keep = append(keep, y)
				}
			}
			i["premises"] = keep
			return true
		})
	}
	add("R11 13292.127 at the conclusion", func(items map[string]map[string]any) bool {
		items["13292.127"]["target"].(map[string]any)["actual"].(map[string]any)["part"] = "conclusion"
		return true
	})
	add("wag_id: another game scheme", func(items map[string]map[string]any) bool {
		in(items, "13292.7", "13292.7#1")["scheme"].(map[string]any)["wag_id"] = "AS:sign"
		return true
	})
	add("wag_id: null for a scheme the game plays", func(items map[string]map[string]any) bool {
		in(items, "13292.7", "13292.7#1")["scheme"].(map[string]any)["wag_id"] = nil
		return true
	})
	add("none with fit reconstructed", func(items map[string]map[string]any) bool {
		i := items["13292.7"]["instances"].([]any)[0].(map[string]any)
		sc := i["scheme"].(map[string]any)
		sc["walton_id"], sc["fit"], sc["wag_id"] = "none", "reconstructed", nil
		i["bindings"] = map[string]any{}
		return true
	})
	add("an atom the lexicon lacks", func(items map[string]map[string]any) bool {
		renameIn(in(items, "13292.7", "13292.7#1"), "tax_meat", "zz_unknown_atom")
		return true
	})
	add("R16 notes with a blank candidate pattern", func(items map[string]map[string]any) bool {
		items["13292.9"]["notes"].(map[string]any)["candidate_pattern"] = " "
		return true
	})
	add("R16 notes without its text", func(items map[string]map[string]any) bool {
		delete(items["13292.11"]["notes"].(map[string]any), "text")
		return true
	})
	add("a malformed target claim is not read", func(items map[string]map[string]any) bool {
		delete(items["13292.9"], "notes")
		items["13292.12"]["target"].(map[string]any)["actual"].(map[string]any)["formula"] = "zz(a)"
		return true
	})
	add("R2: a claim at a premise with questions, not a cq_answer", func(items map[string]map[string]any) bool {
		for _, id := range sortedKeys(anyMap(items)) { // in order: the same claim each run
			r := items[id]["role"].(map[string]any)
			if r["kind"] == "cq_answer" {
				r["kind"], r["cq"] = "premise_attack", nil
				return true
			}
		}
		return false
	})
	add("R2: another question", func(items map[string]map[string]any) bool {
		for _, id := range sortedKeys(anyMap(items)) {
			r := items[id]["role"].(map[string]any)
			if r["kind"] == "cq_answer" {
				r["cq"] = "CQ:zz"
				return true
			}
		}
		return false
	})
	add("R10 and R2: a challenge's question and place", func(items map[string]map[string]any) bool {
		for _, id := range sortedKeys(anyMap(items)) {
			if ch, _ := items[id]["challenges"].([]any); len(ch) > 0 {
				c := ch[0].(map[string]any)
				c["wag_cq"] = "CQ:position"
				if len(ch) > 1 {
					ch[1].(map[string]any)["formula"] = "zz(a)"
				}
				return true
			}
		}
		return false
	})
	add("R20: no item targets the discussion's instance", func(items map[string]map[string]any) bool {
		hit := false
		for _, it := range items {
			tg, _ := it["target"].(map[string]any)
			entries := []any{tg["actual"]}
			if o, ok := tg["other_kialo_parents"].([]any); ok {
				entries = append(entries, o...)
			}
			for _, e := range entries {
				if o, ok := e.(map[string]any); ok && o["instance"] == "13292.1#2" {
					o["instance"], hit = "13292.1#1", true
				}
			}
		}
		return hit
	})
	// The four rules the independent review of 3 December found unguarded
	// (finding 4): each planting gives validate.py exactly that rule's
	// message, so disabling the rule in Go fails this test.
	add("R20: the discussion's instance cites no claim", func(items map[string]map[string]any) bool {
		hit := false
		for _, y := range in(items, "13292.1", "13292.1#2")["premises"].([]any) {
			if pm := y.(map[string]any); pm["status"] == "inferred" {
				pm["status"], hit = "supplied", true
				delete(pm, "cite")
			}
		}
		return hit
	})
	addBM("R20: a premise cites the thesis for a formula only the discussion's instance has", func(items map[string]map[string]any) bool {
		for _, y := range in(items, "13292.104", "13292.104#1")["premises"].([]any) {
			if pm := y.(map[string]any); pm["formula"] == "goal_of_agent(governments,environmental_harm_from_meat_reduced)" {
				pm["status"], pm["cite"] = "inferred", "13292.1"
				return true
			}
		}
		return false
	})
	add("R4: a cause that a modal step of the claim says only may occur", func(items map[string]map[string]any) bool {
		in(items, "13292.2", "13292.2#2")["scheme"].(map[string]any)["walton_id"] = "cause_to_effect_modal"
		return true
	})
	add("R2: a challenge names the game's question where the game does not ask it", func(items map[string]map[string]any) bool {
		ch, _ := items["13292.12"]["challenges"].([]any)
		if len(ch) < 3 {
			return false
		}
		ch[2].(map[string]any)["formula"] = "bad(domestic_meat_industry_pushed_out)"
		return true
	})
	// Finding 5: a fragment that states one of its formulas twice, which
	// validate.py accepts (it reads a fragment's formulas as a set).
	add("a fragment states one of its formulas twice", func(items map[string]map[string]any) bool {
		i := in(items, "13292.108", "13292.108#1")
		ps := i["premises"].([]any)
		cp := map[string]any{}
		for k, v := range ps[0].(map[string]any) {
			cp[k] = v
		}
		i["premises"] = append(ps, cp)
		return true
	})
	// Change 3 (K18; the build spec of revision 3, §1.7): the narrative form
	// (D133), each of the four given, which both accept, and values that are
	// none of them.
	add("narrative_form: each of the four forms", func(items map[string]map[string]any) bool {
		for i, form := range []string{"story", "anecdote", "example", "none"} {
			items[[]string{"13292.7", "13292.9", "13292.11", "13292.12"}[i]]["narrative_form"] = form
		}
		return true
	})
	add("narrative_form: none of the four", func(items map[string]map[string]any) bool {
		items["13292.7"]["narrative_form"] = "parable"
		items["13292.9"]["narrative_form"] = nil
		items["13292.11"]["narrative_form"] = []any{"story"}
		items["13292.12"]["narrative_form"] = "Story"
		return true
	})
	// The proposed atoms (D142, as amended): 13292.36's
	// food_security_decreased, an atom no other record names, renamed to one
	// the lexicon lacks, and proposed with its English (both accept), not
	// proposed, or proposed in another record; an atom the lexicon has,
	// proposed; and proposals that break the field contract.
	const newAtom, gloss = "food_supply_shrinks", "less food is available to the people who need it"
	propose := func(items map[string]map[string]any, here bool) {
		a := items["13292.36"]
		for k, x := range a["instances"].([]any) {
			if p, _ := x.(map[string]any)["primary"].(bool); p {
				renameInRecord(a, k, "food_security_decreased", newAtom)
			}
		}
		if here {
			a["proposed_atoms"] = map[string]any{newAtom: gloss}
		}
	}
	add("proposed_atoms: an atom the lexicon lacks, proposed with its English", func(items map[string]map[string]any) bool {
		propose(items, true)
		return true
	})
	add("proposed_atoms: an atom the lexicon lacks, not proposed", func(items map[string]map[string]any) bool {
		propose(items, false)
		return true
	})
	add("proposed_atoms: proposed in another record", func(items map[string]map[string]any) bool {
		propose(items, false)
		items["13292.7"]["proposed_atoms"] = map[string]any{newAtom: gloss}
		return true
	})
	add("proposed_atoms: an atom the lexicon has", func(items map[string]map[string]any) bool {
		propose(items, true)
		items["13292.36"]["proposed_atoms"].(map[string]any)["tax_meat"] = "governments put a tax on meat"
		return true
	})
	add("proposed_atoms: the field contract", func(items map[string]map[string]any) bool {
		items["13292.7"]["proposed_atoms"] = map[string]any{}
		items["13292.9"]["proposed_atoms"] = map[string]any{"Food_supply": gloss, newAtom + "\n": gloss}
		items["13292.11"]["proposed_atoms"] = map[string]any{newAtom: " "}
		items["13292.12"]["proposed_atoms"] = []any{newAtom}
		return true
	})
	// R22 (R3.1; D138, D147; the reviews of revision 3: A E11, B change3 E1):
	// an attack concludes against its target, and a bare assertion at a
	// premise its own statement, never the formula it attacks.
	concludes := func(claim, f string) func(items map[string]map[string]any) bool {
		return func(items map[string]map[string]any) bool {
			concludeAs(items[claim], f)
			return true
		}
	}
	const harm = "current_circumstances(meat_production_and_consumption_harm_environment)"
	add("R22: an attack on a premise concludes that premise", concludes("13292.192", "would_be_realized(deforestation_slowed,reduced_meat_consumption)"))
	add("R22: an answer at a premise, against, concludes a premise of its own", concludes("13292.33", "other_protein_cheaper_than_meat"))
	add("R22: a bare assertion concludes the premise it attacks", concludes("13292.135", harm))
	add("R22: a bare denial of a premise, which both accept", concludes("13292.135", "¬"+harm))
	// R24 and R25 (round 3 of change 6's D047 review; change6_test.go's cases
	// PC and PO): a conclusion of the rule family is one case's, and popular
	// opinion's reason has its parent in the record.
	schemes := builtinSchemes()
	plants := func(ps ...any) func(items map[string]map[string]any) bool {
		return func(items map[string]map[string]any) bool {
			for i := 0; i < len(ps); i += 2 {
				ps[i+1].(planted).plant(schemes, items[ps[i].(string)])
			}
			return true
		}
	}
	const we, they, tenants = "we_may_withhold_rent", "they_may_withhold_rent", "tenants_may_withhold_rent"
	popular := func(a string) planted { return planted{scheme: "popular_opinion", bindings: map[string]string{"A": a}} }
	bridge := planted{scheme: "bridge_from_popular_opinion", bindings: map[string]string{"A": "tap_water_safe"}}
	step := planted{scheme: "other", premises: [][2]string{{"premise", "reason_in_favor(tap_water_safe)"}}, conclusion: "tap_water_safe"}
	add("R24: each case its own conclusion", plants("13292.7", precedentOf(we, "council_case", "our_tenancy"),
		"13292.12", precedentOf(they, "council_case", "their_tenancy")))
	add("R24: one conclusion for two current cases", plants("13292.7", precedentOf(tenants, "council_case", "our_tenancy"),
		"13292.12", precedentOf(tenants, "council_case", "their_tenancy"), "13292.11", precedentOf(tenants, "tribunal_case", "their_tenancy")))
	add("R24: a conclusion crossed with another case's", plants("13292.7", precedentOf(they, "council_case", "our_tenancy"),
		"13292.12", precedentOf(they, "council_case", "their_tenancy")))
	add("R24: a conclusion the bridge's case_of ties to another case", plants("13292.7", precedentOf(they, "council_case", "our_tenancy"),
		"13292.12", planted{scheme: "exceptional", bindings: map[string]string{"R": "heating_rule", "X": "their_tenancy"}},
		"13292.12", planted{scheme: "bridge_from_exceptional_case", bindings: map[string]string{"R": "heating_rule", "X": "their_tenancy", "C": they}}))
	add("R25: the bridge and its parent", plants("13292.7", popular("tap_water_safe"), "13292.7", bridge))
	add("R25: a bridge with no parent", plants("13292.7", bridge))
	add("R25: a parent for another claim", plants("13292.7", popular("warm_greeting_eases"), "13292.7", bridge))
	add("R25: a parent in another record", plants("13292.12", popular("tap_water_safe"), "13292.7", bridge))
	add("R25: an Other step from a supplied reason, with no parent", plants("13292.7", step))
	add("R25: an Other step from a supplied reason, with its parent", plants("13292.7", popular("tap_water_safe"), "13292.7", step))
	// R26 (D138; guidelines §6 item 3, §8 R6.1; change6_test.go's cases
	// GS): a backing or an amendment takes no generic step over its own
	// argument, and an attack takes its step. Each planting is checked twice:
	// as it is, where validate.py reports what the Go check does not read,
	// and with R26 asked for of both, which refuse it; an attack's step is
	// neither reported nor refused.
	lift := func(claim, concl string) func(items map[string]map[string]any) bool {
		return func(items map[string]map[string]any) bool {
			for _, x := range items[claim]["instances"].([]any) {
				x.(map[string]any)["primary"] = false
			}
			planted{scheme: "rule_prescriptive", bindings: map[string]string{"A": "beef_impact_greater", "C": "tax_beef_higher"}}.plant(schemes, items[claim])
			planted{scheme: "defeasible_modus_ponens", bindings: map[string]string{"A": "is_required(tax_beef_higher)", "B": concl}, primary: true}.plant(schemes, items[claim])
			return true
		}
	}
	for _, l := range []struct{ name, claim, concl string }{
		{"R26: a backing's generic step over its own argument", "13292.3", "good(reduced_unhealthy_meat_consumption)"},
		{"R26: an answer's for a premise of its target", "13292.141", "causes(meat_production,significant_ghg_emissions)"},
		{"R26: an amendment's, for its target", "13292.46", "should_be_performed(tax_meat)"},
		{"R26: an amendment's, against its target", "13292.190", "¬should_be_performed(tax_meat)"},
		{"R26: a rebuttal's, which it takes", "13292.5", "¬should_be_performed(tax_meat)"},
		{"R26: a premise attack's, which it takes", "13292.204", "¬brings_about(tax_meat,starvation_from_reduced_meat_access)"},
	} {
		add(l.name, lift(l.claim, l.concl))
		out = append(out, plantedDefect{name: l.name + ", asked for", plant: lift(l.claim, l.concl), d138: true})
	}
	out = append(out, plantedDefect{name: "R26 asked for: the gold as an annotator's file", plant: func(map[string]map[string]any) bool { return true }, d138: true})
	return out
}

func anyMap(m map[string]map[string]any) map[string]any {
	out := map[string]any{}
	for k, v := range m {
		out[k] = v
	}
	return out
}

// A dataset without a lexicon loses only the check that reads it, the atoms:
// R10 reads no file, and R2 reads the game's schemes, edges and question map
// (the independent review of 3 December 2026, finding 7: all three were
// skipped in silence when any one of the six files was missing).
func TestRulesWithoutTheLexicon(t *testing.T) {
	d, c := builtin(t)
	dd := *d
	dd.Resources = nil
	for _, r := range d.Resources {
		if r.Name != "lexicon.json" {
			dd.Resources = append(dd.Resources, r)
		}
	}
	if len(dd.Resources) != len(d.Resources)-1 {
		t.Fatal("the builtin dataset has no lexicon.json to leave out")
	}
	set := clone(t, d.Gold)
	for _, a := range set {
		delete(a, "verified")
		if tg, ok := a["target"].(map[string]any); ok {
			delete(tg, "accepted")
		}
	}
	has := func(got []string, prefix string) bool {
		for _, p := range got {
			if strings.HasPrefix(p, prefix) {
				return true
			}
		}
		return false
	}
	// R10: a challenge names a formula that is not of its instance.
	a := set["13292.12"]
	ch := a["challenges"].([]any)[0].(map[string]any)
	ch["formula"] = "zz(a)"
	if got := c.CheckIn(a, &dd, set, 2); !has(got, "R10 ") {
		t.Errorf("R10 without a lexicon: %v", got)
	}
	// R2: a cq_answer that names another question.
	var cqa Annotation
	for _, id := range dd.IDs() {
		if r := set[id]["role"].(map[string]any); r["kind"] == "cq_answer" {
			cqa = set[id]
			r["cq"] = "CQ:zz"
			break
		}
	}
	if got := c.CheckIn(cqa, &dd, set, 2); !has(got, "R2 ") {
		t.Errorf("R2 without a lexicon: %v", got)
	}
	// The atoms are not checked without a lexicon, and are with one.
	b := set["13292.7"]
	renameIn(inst(b, 0), "tax_meat", "zz_unknown_atom")
	if got := c.CheckIn(b, &dd, set, 2); has(got, "atom ") {
		t.Errorf("atoms checked without a lexicon: %v", got)
	}
	if got := c.CheckIn(b, d, set, 2); !has(got, "atom zz_unknown_atom is neither in the lexicon nor proposed") {
		t.Errorf("atoms not checked with the lexicon: %v", got)
	}
}

// pyQuote writes a string as Python's repr does, a character that is not
// printable escaped (finding 6). The wants are Python 3.13's own reprs.
func TestPyQuoteIsPythonsRepr(t *testing.T) {
	for _, tc := range []struct{ in, want string }{
		{"rebuttal\u00a0", `'rebuttal\xa0'`},
		{"a\u2028b", `'a\u2028b'`},
		{"x\u200by", `'x\u200by'`},
		{"\u00e9", "'\u00e9'"},
		{"\u0085", `'\x85'`},
		{"\U0001f600", "'\U0001f600'"},
		{"\U000e0001", `'\U000e0001'`},
		{"it's", `"it's"`},
		{"tab\there", `'tab\there'`},
		{"\u3000", `'\u3000'`},
		{"\ufeff", `'\ufeff'`},
	} {
		if got := pyQuote(tc.in); got != tc.want {
			t.Errorf("pyQuote(%q) = %s, want %s", tc.in, got, tc.want)
		}
	}
}

// The instrument's formulas are read as walton.yml's language reads them (D154; the reviews' P3): each is a
// predicate with a template of its arity, a predicate of no argument, or a statement variable. from_model's
// carry_out_act (A,X) and abductive_backward's data_account (A1,D) had a space before their bracket, which
// predicateCall, anchored as validate.py's parse is, read as one atom: an annotator who copied either template as
// written named an atom the lexicon lacks. test_validate.py's CatalogueErrata reads the same file through
// validate.py.
func TestInstrumentFormulasAreReadAsPredicates(t *testing.T) {
	d, _ := builtin(t)
	var w struct {
		Language map[string]any `yaml:"language"`
		Schemes  []waltonScheme `yaml:"argument_schemes"`
	}
	if err := yaml.Unmarshal(d.WaltonYAML(), &w); err != nil {
		t.Fatal(err)
	}
	statementVar := regexp.MustCompile(`^[A-Z][A-Za-z0-9_]*$`)
	formulas := func(s waltonScheme) []string {
		var out []string
		for _, l := range [][]string{s.Premises, s.Assumptions, s.Exceptions, s.Conclusions} {
			out = append(out, l...)
		}
		return out
	}
	byID := map[string]waltonScheme{}
	for _, s := range w.Schemes {
		byID[s.ID] = s
		for _, f := range formulas(s) {
			_, p, args := parseFormula(f)
			key := fmt.Sprintf("%s/%d", p, len(args))
			if p == "" {
				key = args[0] + "/0"
			}
			if _, ok := w.Language[key]; !ok && !(p == "" && statementVar.MatchString(args[0])) {
				t.Errorf("%s: %q is read as predicate %q of %q, which walton.yml's language does not have", s.ID, f, p, args)
			}
		}
	}
	// Each of the two, copied as written with its variables bound, names the atoms bound to them.
	v := loadValidatorData(d)
	for _, c := range []struct {
		scheme, pred string
		bind         map[string]string
		want         []string
	}{
		{"from_model", "carry_out_act", map[string]string{"A": "gandhi", "X": "fasting"}, []string{"gandhi", "fasting"}},
		{"abductive_backward", "data_account", map[string]string{"A1": "drought", "D": "crop_failures"}, []string{"drought", "crop_failures"}},
	} {
		f := ""
		for _, x := range formulas(byID[c.scheme]) {
			if strings.HasPrefix(compact(x), c.pred+"(") {
				f = x
			}
		}
		if f == "" {
			t.Errorf("%s has no formula of %s", c.scheme, c.pred)
			continue
		}
		if _, p, args := parseFormula(f); p != c.pred || len(args) != len(c.want) {
			t.Errorf("%s: %q is read as predicate %q of %q", c.scheme, f, p, args)
		}
		if got := v.atomsOf(subst(f, c.bind)); !reflect.DeepEqual(got, c.want) {
			t.Errorf("%s: %q, its variables bound, names the atoms %q, want %q", c.scheme, f, got, c.want)
		}
	}
}
