package annotate

import (
	"encoding/json"
	"os"
	"os/exec"
	"path/filepath"
	"sort"
	"strings"
	"testing"
)

// Cases SC17-SC20, SC23, AN1 and TS11 (docs/d086-first-gold.md §6; the
// independent check of L and K2, and the parity gap F4 of the external review
// of exchange 3 tracked). validate.py's side of SC17-SC23 is in
// docs/kialo-batch2/test_validate.py (ThesisTextAndIds), agreement.py's of
// TS11 and AN1 in test_agreement.py (EveryFieldEveryShape).

func refusedAs(t *testing.T, items, want string) {
	t.Helper()
	_, err := FromDir(dataset(t, map[string]string{"items.json": items}))
	if err == nil || !strings.Contains(err.Error(), want) {
		t.Errorf("%s: %v, want %q", items, err, want)
	}
}

const thesisItem = `{"kialo_claim_id": "1.1", "text": "A thesis.", "kialo_parents": []}`
const replyItem = `{"kialo_claim_id": "1.2", "text": "A reply.", "kialo_parents": [{"claim_id": "1.1", "relation": "pro"}]}`

func TestSC17TwoSpellingsOfTheThesis(t *testing.T) {
	refusedAs(t, `{"discussion": {"thesis_claim_id": "1.1", "Thesis_Claim_Id": "1.2"}, "items": [`+thesisItem+`, `+replyItem+`]}`,
		`items.json: its discussion: member "Thesis_Claim_Id" is another spelling of "thesis_claim_id"`)
}

func TestSC18ALoneSpellingAndValuesOfAnotherType(t *testing.T) {
	// Read as written, a lone other spelling names no thesis, and the claim
	// with no Kialo parent is then refused (SC19).
	for _, name := range []string{"THESIS_CLAIM_ID", "the\u017fis_claim_id", "Thesis_Claim_Id"} {
		refusedAs(t, `{"discussion": {"`+name+`": "1.1"}, "items": [`+thesisItem+`, `+replyItem+`]}`,
			"1.1: kialo_parents is [], but the discussion names no thesis")
	}
	for _, disc := range []string{`"1.1"`, `["1.1"]`, `3`, `true`} {
		refusedAs(t, `{"discussion": `+disc+`, "items": [`+thesisItem+`]}`, "items.json: its discussion is not an object")
	}
	for _, v := range []string{`3`, `["1.1"]`, `{"id": "1.1"}`, `true`} {
		refusedAs(t, `{"discussion": {"thesis_claim_id": `+v+`}, "items": [`+thesisItem+`]}`,
			"items.json: its discussion's thesis_claim_id is not a text")
	}
}

func TestSC19OnlyTheNamedThesisHasNoKialoParent(t *testing.T) {
	other := `{"kialo_claim_id": "1.3", "text": "Another.", "kialo_parents": []}`
	refusedAs(t, `{"discussion": {"thesis_claim_id": "1.1"}, "items": [`+thesisItem+`, `+replyItem+`, `+other+`]}`,
		"items.json: 1.3: kialo_parents is [], but the thesis the discussion names is 1.1: only the thesis has no Kialo parent")
	refusedAs(t, `{"discussion": {"thesis_claim_id": "1.2"}, "items": [`+replyItem+`]}`,
		"items.json: 1.2: the thesis the discussion names has a Kialo parent")
	// The batch itself, its thesis renamed: 13292.1, with [], is then refused.
	b, err := os.ReadFile("../../../docs/kialo-batch2/items.json")
	if err != nil {
		t.Fatal(err)
	}
	var doc map[string]any
	if err := json.Unmarshal(b, &doc); err != nil {
		t.Fatal(err)
	}
	doc["discussion"].(map[string]any)["thesis_claim_id"] = "13292.115"
	b, _ = json.Marshal(doc)
	refusedAs(t, string(b), "13292.1: kialo_parents is [], but the thesis the discussion names is 13292.115")
	// As the batch has it: read, its thesis 13292.1.
	d, _ := builtin(t)
	if d.thesisID() != "13292.1" {
		t.Errorf("thesis %q", d.thesisID())
	}
}

func TestSC20ADatasetThatNamesNoThesis(t *testing.T) {
	// Not made from Kialo (no kialo_parents), it names no thesis: read, and
	// R16's thesis rule is not checked, as before (EthiX's datasets are so).
	for _, disc := range []string{``, `"discussion": null, `, `"discussion": {}, `, `"discussion": {"thesis_claim_id": null}, `,
		`"discussion": {"thesis_claim_id": " 　"}, `, `"discussion": {"source": "a set of arguments"}, `} {
		d, err := FromDir(dataset(t, map[string]string{"items.json": `{` + disc + `"items": [{"kialo_claim_id": "1.1", "text": "A."}]}`}))
		if err != nil || d.thesisID() != "" {
			t.Errorf("%q: %v, thesis %q", disc, err, d.thesisID())
		}
	}
	// A lone other spelling names no thesis there either (thesisID reads the
	// name as written, as FromDir does).
	d, err := FromDir(dataset(t, map[string]string{"items.json": `{"discussion": {"THESIS_CLAIM_ID": "1.1"}, "items": [{"kialo_claim_id": "1.1", "text": "A."}]}`}))
	if err != nil || d.thesisID() != "" {
		t.Errorf("a lone THESIS_CLAIM_ID: %v, thesis %q", err, d.thesisID())
	}
	// Made from Kialo, a claim with [] and no thesis named: refused (SC19).
	refusedAs(t, `{"discussion": {"id": "1"}, "items": [`+thesisItem+`]}`, "1.1: kialo_parents is [], but the discussion names no thesis")
}

func TestSC23AnInstanceIDEndingInANewline(t *testing.T) {
	d, c := builtin(t)
	b, _ := json.Marshal(d.Gold)
	b = []byte(strings.ReplaceAll(string(b), `"13292.1#2"`, `"13292.1#2\n"`))
	var set map[string]Annotation
	if err := json.Unmarshal(b, &set); err != nil {
		t.Fatal(err)
	}
	var r12, r13 []string
	for id, a := range set {
		for _, p := range c.CheckIn(a, d, set, 2) {
			switch {
			case strings.HasPrefix(p, "R12 "):
				r12 = append(r12, id)
			case strings.HasPrefix(p, "R13 ") && strings.Contains(p, "13292.1#2\n"):
				r13 = append(r13, id)
			}
		}
	}
	if len(r12) != 1 || r12[0] != "13292.1" || len(r13) == 0 {
		t.Errorf("R12 %v, R13 %v", r12, r13)
	}
}

func TestAN1AnnotationFileNamesAsWritten(t *testing.T) {
	for body, want := range map[string]string{
		`{"Items": [{"kialo_claim_id": "1.1"}]}`:                               "requires an items array",
		`{"items": [], "Items": [{"kialo_claim_id": "1.1"}]}`:                  `member "Items" is another spelling of "items"`,
		`{"FORMAT": "wag-annotation/2", "items": []}`:                          "",
		`{"format": 2, "items": []}`:                                           "is not wag-annotation/1 or wag-annotation/2",
		`{"format": "wag-annotation/2", "items": null}`:                        "",
		`{"format": "wag-annotation/2", "items": [{"kialo_claim_id": "1.1"}]}`: "",
	} {
		format, anns, err := parseAnnotationFile([]byte(body))
		switch {
		case want == "" && err != nil:
			t.Errorf("%s: %v", body, err)
		case want != "" && (err == nil || !strings.Contains(err.Error(), want)):
			t.Errorf("%s: %v, want %q", body, err, want)
		}
		// A lone FORMAT names no format: format 1, its items read.
		if strings.HasPrefix(body, `{"FORMAT"`) && (format != 1 || len(anns) != 0) {
			t.Errorf("%s: format %d, %d items", body, format, len(anns))
		}
	}
}

// TestTS11ParityWithPythonOnEveryField compares every field FieldIn reads with
// agreement.py's field_value, on items whose fields hold every kind of JSON
// value, on fields that are not objects where objects are read, and on the
// gold and the batch's two annotators, each read against its own file.
func TestTS11ParityWithPythonOnEveryField(t *testing.T) {
	py, err := exec.LookPath("python3")
	if err != nil {
		t.Skip("no python3")
	}
	target := map[string]any{"kialo_claim_id": "t.1", "instances": []any{
		map[string]any{"id": "t.1#1", "primary": true, "scheme": map[string]any{"walton_id": "rule"},
			"premises": []any{map[string]any{"role": "premise", "formula": "p(a,b)"}}, "conclusion": map[string]any{"formula": "q(a)"}},
		map[string]any{"id": "t.1#2", "primary": false, "scheme": map[string]any{"walton_id": "sign"}, "conclusion": map[string]any{"formula": "r(a)"}}}}
	base := func() map[string]any {
		return map[string]any{"kialo_claim_id": "c.1",
			"role":     map[string]any{"kind": "premise_attack", "polarity": "against", "cq": "CQ:likelihood"},
			"evidence": map[string]any{"status": "assertion"},
			"target": map[string]any{"kialo_parent": "t.1", "actual": map[string]any{
				"claim": "t.1", "instance": "t.1#1", "part": "premise", "formula": "p(a,b)"}},
			"instances": []any{map[string]any{"id": "c.1#1", "primary": true,
				"scheme":   map[string]any{"walton_id": "sign", "fit": "explicit"},
				"bindings": map[string]any{"A": "tax", "B": "meat"}, "conclusion": map[string]any{"formula": "s(a)"}}}}
	}
	set := func(m map[string]any, path []string, v any, drop bool) {
		for _, k := range path[:len(path)-1] {
			if k == "#0" {
				m = m["instances"].([]any)[0].(map[string]any)
				continue
			}
			m = m[k].(map[string]any)
		}
		if drop {
			delete(m, path[len(path)-1])
		} else {
			m[path[len(path)-1]] = v
		}
	}
	values := []any{nil, true, false, 0.0, 3.0, 1.5, "", "none", "x", " x ", []any{}, []any{"x"}, map[string]any{}, map[string]any{"a": 1.0}}
	var items []Annotation
	plainPaths := [][]string{{"#0", "scheme", "walton_id"}, {"#0", "scheme", "fit"}, {"role", "kind"}, {"role", "polarity"},
		{"role", "cq"}, {"target", "actual", "claim"}, {"target", "actual", "part"}, {"evidence", "status"}, {"#0", "bindings", "B"}}
	for _, path := range plainPaths {
		it := base()
		set(it, path, nil, true)
		items = append(items, it)
		for _, v := range values {
			it := base()
			set(it, path, v, false)
			items = append(items, it)
		}
	}
	for _, path := range [][]string{{"role"}, {"target"}, {"target", "actual"}, {"evidence"}, {"#0", "scheme"}, {"#0", "bindings"}} {
		for _, v := range []any{nil, "x", 3.0, []any{"x"}, true} {
			it := base()
			set(it, path, v, false)
			items = append(items, it)
		}
	}
	for _, part := range []string{"Premise", " premise", "premise　", "premise: f(x)", "premise(x)", "premises", "argument",
		":premise", "(x)", "　", " : f", "inference", "conclusion", "exception"} {
		it := base()
		set(it, []string{"target", "actual", "part"}, part, false)
		items = append(items, it)
	}
	for _, f := range []string{" p( a , b ) ", "p(a,\tb)", "p(a, b)", "p(a,\x1cb)"} {
		it := base()
		set(it, []string{"target", "actual", "formula"}, f, false)
		items = append(items, it)
	}
	two := base()
	two["instances"] = []any{map[string]any{"id": "c.1#1", "primary": false, "scheme": map[string]any{"walton_id": "a"}},
		map[string]any{"id": "c.1#2", "primary": true, "scheme": map[string]any{"walton_id": "b"}, "bindings": map[string]any{"A": "x"}},
		map[string]any{"id": "c.1#3", "primary": true, "scheme": map[string]any{"walton_id": "c"}, "bindings": map[string]any{"A": "y"}}}
	items = append(items, two)
	type kase struct {
		Name  string                `json:"name"`
		S     map[string]Annotation `json:"S"`
		Items []Annotation          `json:"items"`
	}
	cases := []kase{{"shapes", map[string]Annotation{"t.1": target}, items}}
	for _, f := range []string{"gold.json", "annotator-A.json", "annotator-B.json"} {
		b, err := os.ReadFile(filepath.Join("../../../docs/kialo-batch2", f))
		if err != nil {
			t.Fatal(err)
		}
		m, err := parseAnnotations(b)
		if err != nil {
			t.Fatal(err)
		}
		ids := make([]string, 0, len(m))
		for id := range m {
			ids = append(ids, id)
		}
		sort.Strings(ids)
		var its []Annotation
		for _, id := range ids {
			its = append(its, m[id])
		}
		cases = append(cases, kase{f, m, its})
	}
	b, err := json.Marshal(map[string]any{"fields": Fields, "cases": cases})
	if err != nil {
		t.Fatal(err)
	}
	fixture := filepath.Join(t.TempDir(), "cases.json")
	if err := os.WriteFile(fixture, b, 0o600); err != nil {
		t.Fatal(err)
	}
	script, err := filepath.Abs("../../../docs/kialo-batch2/agreement.py")
	if err != nil {
		t.Fatal(err)
	}
	const read = `import importlib.util, json, sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("agreement", sys.argv[1])
ag = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ag)
doc = json.load(open(sys.argv[2], encoding="utf-8"))
v = lambda x: x if isinstance(x, str) else json.dumps(x)
print(json.dumps([[[v(ag.field_value(f, it, c["S"])) for f in doc["fields"]] for it in c["items"]] for c in doc["cases"]]))`
	out, err := exec.Command(py, "-I", "-B", "-c", read, script, fixture).Output()
	if err != nil {
		t.Fatalf("%v: %s", err, out)
	}
	var want [][][]string
	if err := json.Unmarshal(out, &want); err != nil || len(want) != len(cases) {
		t.Fatalf("%v: %s", err, out)
	}
	var doc struct {
		Cases []kase `json:"cases"`
	}
	if err := json.Unmarshal(b, &doc); err != nil {
		t.Fatal(err)
	}
	compared := 0
	for i, c := range doc.Cases {
		for j, it := range c.Items {
			for k, f := range Fields {
				compared++
				if g := FieldIn(it, f, c.S); g != want[i][j][k] {
					t.Errorf("%s, item %d, %s: go %q, agreement.py %q", c.Name, j, f, g, want[i][j][k])
				}
			}
		}
	}
	if compared < 200*len(Fields) {
		t.Errorf("%d values compared", compared)
	}
}

// Cases SC24 and CK1 (docs/d086-first-gold.md §6; the independent check of
// batch M, W3): the thesis's name is read as written, not trimmed; the
// Check's target-claim rule reads the raw value, not the measure's none.
// validate.py's side of SC24 is in test_validate.py (CheckOfM).

func TestSC24AThesisNameWithASpaceReadAsWritten(t *testing.T) {
	refusedAs(t, `{"discussion": {"thesis_claim_id": " 1.1"}, "items": [`+thesisItem+`, `+replyItem+`]}`,
		"items.json: 1.1: kialo_parents is [], but the thesis the discussion names is  1.1: only the thesis has no Kialo parent")
}

func TestCK1TheCheckReadsTheTargetClaimAsWritten(t *testing.T) {
	d, c := builtin(t)
	item := func(target any, set bool) Annotation {
		var a Annotation
		b, _ := json.Marshal(d.Gold["13292.7"])
		_ = json.Unmarshal(b, &a)
		actual := map[string]any{}
		if tg, _ := a["target"].(map[string]any); tg != nil {
			if act, _ := tg["actual"].(map[string]any); act != nil {
				for k, v := range act {
					actual[k] = v
				}
			}
		}
		if set {
			actual["claim"] = target
		} else {
			delete(actual, "claim")
		}
		a["target"].(map[string]any)["actual"] = actual
		return a
	}
	// The rule itself is read in format 1, where no field contract comes
	// first: in format 2 the contract refuses an empty, null or missing
	// claim before the rule is reached, so a format-2 check alone could not
	// tell whether the rule reads such a claim (the independent review of 3
	// December 2026, finding 3).
	reported := func(a Annotation, format int) []string {
		var out []string
		for _, p := range c.CheckIn(a, d, nil, format) {
			if strings.Contains(p, "is not a claim of the dataset") {
				out = append(out, p)
			}
		}
		return out
	}
	for _, tc := range []struct {
		target       any
		set          bool
		want1, want2 string
	}{
		// A number breaks the field contract (R16: target.actual.claim is not
		// a claim), which is said first, as validate.py says it; in format 1
		// the rule reads it as written.
		{float64(3), true, "its target 3 is not a claim of the dataset", ""},
		{"none", true, "its target none is not a claim of the dataset", "its target none is not a claim of the dataset"},
		{"", true, "", ""},
		{nil, true, "", ""},
		{nil, false, "", ""},
		{"13292.115", true, "", ""},
	} {
		if n, ok := tc.target.(float64); ok && tc.set {
			if p := strings.Join(c.Check(item(n, true), d), "|"); !strings.Contains(p, "R16 target.actual.claim is not a claim") {
				t.Errorf("target %v: %s, want the field contract's refusal", n, p)
			}
		}
		for _, f := range []struct {
			format int
			want   string
		}{{1, tc.want1}, {2, tc.want2}} {
			got := reported(item(tc.target, tc.set), f.format)
			switch {
			case f.want == "" && len(got) > 0:
				t.Errorf("format %d, target %#v (set %v): reported %v, want nothing", f.format, tc.target, tc.set, got)
			case f.want != "" && (len(got) != 1 || got[0] != f.want):
				t.Errorf("format %d, target %#v: reported %v, want %q", f.format, tc.target, got, f.want)
			}
		}
	}
}

// Case AN4's Go side (W3 of the check of M, RM-D3): an annotation file whose
// format is null is format 1, and null items are no items.
func TestAN4NullFormatAndNullItems(t *testing.T) {
	format, items, err := parseAnnotationFile([]byte(`{"format": null, "items": null}`))
	if err != nil || format != 1 || len(items) != 0 {
		t.Errorf("format %d, %d items, %v; want format 1, no items, no error", format, len(items), err)
	}
	for _, raw := range []string{`{"format": "", "items": []}`, `{"format": 2, "items": []}`, `{"format": "wag-annotation/3", "items": []}`,
		`{"items": [{"kialo_claim_id": "x", "n": 1e400}]}`, `{"items": [{"kialo_claim_id": "x"}, {"kialo_claim_id": "x"}]}`} {
		if _, _, err := parseAnnotationFile([]byte(raw)); err == nil {
			t.Errorf("%s: read, want refused (AN3, AN4)", raw)
		}
	}
	if _, items, err := parseAnnotationFile([]byte("{\"items\": [{\"kialo_claim_id\": \"\\u001c\"}]}")); err != nil || len(items) != 1 {
		t.Errorf("an id U+001C: %v, %d items; want read (Go's TrimSpace leaves it)", err, len(items))
	}
}
