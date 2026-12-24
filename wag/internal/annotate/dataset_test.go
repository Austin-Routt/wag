package annotate

import (
	"bytes"
	"encoding/json"
	"os"
	"strings"
	"testing"

	"github.com/yourorg/wag/data"
	"gopkg.in/yaml.v2"
)

// The built-in dataset is a copy of docs/kialo-batch2 and of the cleaned
// walton.yml: they must stay equal.
func TestBuiltinIsTheDocsCopy(t *testing.T) {
	for emb, doc := range map[string]string{
		"annotation/kialo-13292-batch2/items.json":    "../../../docs/kialo-batch2/items.json",
		"annotation/kialo-13292-batch2/guidelines.md": "../../../docs/kialo-batch2/guidelines.md",
		"annotation/kialo-13292-batch2/lexicon.json":  "../../../docs/kialo-batch2/lexicon.json",
		"annotation/kialo-13292-batch2/gold.json":     "../../../docs/kialo-batch2/gold.json",
		"annotation/kialo-13292-batch2/case.json":     "../../../docs/kialo-batch2/case.json",
		"annotation/walton.yml":                       "../../../docs/scheme-registry/walton-clean/walton.yml",
	} {
		a, err := data.Annotation.ReadFile(emb)
		if err != nil {
			t.Fatal(err)
		}
		b, err := os.ReadFile(doc)
		if err != nil {
			t.Fatal("the docs are not here:", err)
		}
		if !bytes.Equal(a, b) {
			t.Errorf("wag/data/%s differs from %s: copy it again", emb, doc)
		}
	}
}

// Every scheme of the annotators' walton.yml has a title, and no two share one (D154's change 4; the workspace's
// CATALOGUE-ERRATA.md, sections 10 and 11). A title reaches the annotator's system prompt and every menu of schemes,
// where a scheme with none, or with another's, shows its id alone: verbal_classification_vagueness had
// definition_to_verbal_classification's title, rule_mental_world an empty one, abduction no meta block, and
// slippery_slope_base_case and slippery_slope_inductive_step one title for both. Titles are compared as a reader
// tells them apart: blanks collapsed, case and a closing full stop ignored.
func TestBuiltinSchemesHaveTitlesOfTheirOwn(t *testing.T) {
	b, err := data.Annotation.ReadFile("annotation/walton.yml")
	if err != nil {
		t.Fatal(err)
	}
	var w struct {
		Schemes []struct {
			ID   string `yaml:"id"`
			Meta struct {
				Title string `yaml:"title"`
			} `yaml:"meta"`
		} `yaml:"argument_schemes"`
	}
	if err := yaml.Unmarshal(b, &w); err != nil {
		t.Fatal(err)
	}
	if len(w.Schemes) == 0 {
		t.Fatal("the annotators' walton.yml has no schemes")
	}
	titles, seen := map[string]string{}, map[string]string{}
	for _, s := range w.Schemes {
		title := strings.Join(strings.Fields(s.Meta.Title), " ")
		titles[s.ID] = title
		if title == "" {
			t.Errorf("%s has no title", s.ID)
			continue
		}
		key := strings.ToLower(strings.TrimSuffix(title, "."))
		if other, ok := seen[key]; ok {
			t.Errorf("%s and %s share the title %q", other, s.ID, title)
			continue
		}
		seen[key] = s.ID
	}
	// The four corrected. Two are their compendium entries' names (links.json): 16's, and 54.3's under 54's in its
	// siblings' form. Three add a marker of our own to an entry's name: abduction's to 31's, "(Carneades' form)" (it
	// shares 31.1 with abductive_backward), and the slippery slope's two halves to 49's.
	for id, want := range map[string]string{
		"verbal_classification_vagueness": "Argument From Vagueness of a Verbal Classification",
		"rule_mental_world":               "Argument For Constitutive Rule Claims - Mental World Premise",
		"abduction":                       "Abductive Argumentation Scheme (Carneades' form)",
		"slippery_slope_base_case":        "Slippery Slope Argument - Base Case",
		"slippery_slope_inductive_step":   "Slippery Slope Argument - Inductive Step",
	} {
		if titles[id] != want {
			t.Errorf("%s's title is %q, want %q", id, titles[id], want)
		}
	}
}

// The gold annotation passes the check, as it passes validate.py.
func TestGoldChecks(t *testing.T) {
	ds, err := Builtin()
	if err != nil || len(ds) == 0 {
		t.Fatal(err)
	}
	d := ds[0]
	if d.NItems != 50 || !d.HasGold || len(d.Gold) != 50 {
		t.Fatalf("%+v", d)
	}
	c, err := LoadCollection(d.WaltonYAML())
	if err != nil {
		t.Fatal(err)
	}
	for _, id := range d.IDs() {
		// With the gold's own annotations, in which its exact targets are
		// read (format 2, docs/annotation-records.md).
		if p := c.CheckIn(d.Gold[id], d, d.Gold, 0); len(p) > 0 {
			t.Errorf("%s: %v", id, p)
		}
	}
	bad := Annotation{"instances": []any{map[string]any{"primary": true, "scheme": map[string]any{"walton_id": "sign", "fit": "explicit"},
		"bindings": map[string]any{"A": "x"}, "premises": []any{map[string]any{"role": "premise", "formula": "finding_true(y)"}},
		"conclusion": map[string]any{"formula": "true_in_situation(B)"}}}, "role": map[string]any{"kind": "guess"}}
	// In format 2 the field contract refuses it first; the scheme's rules are
	// read in format 1, which has no field contract (the independent review
	// of 3 December 2026, finding 3: the count of four was met by the
	// contract's messages alone).
	if p := strings.Join(c.Check(bad, d), "|"); !strings.Contains(p, "R16 ") {
		t.Fatalf("a bad annotation, format 2: %v, want the field contract's refusal", p)
	}
	p1 := strings.Join(c.CheckIn(bad, d, nil, 1), "|")
	for _, want := range []string{"sign binds", "is not a formula of the scheme", "sign: missing premise", `role "guess" is not one of the guidelines'`} {
		if !strings.Contains(p1, want) {
			t.Errorf("a bad annotation, format 1: %s, want %q", p1, want)
		}
	}
	// Spaces in a formula do not make it another formula (a model wrote
	// "brings_about(tax_meat, x)").
	var spaced Annotation
	b, _ := json.Marshal(d.Gold["13292.7"])
	_ = json.Unmarshal([]byte(strings.ReplaceAll(string(b), ",", ", ")), &spaced)
	if p := c.Check(spaced, d); len(p) > 0 {
		t.Fatalf("spaces after commas: %v", p)
	}
}

// A claim at an exception, an answer, concludes the exception it answers,
// or its negation when it defends the argument (D075; rule R8 of
// validate.py): an argument for another course, or against the action, is
// not an answer there.
func TestAnswerAtAnExceptionConcludesIt(t *testing.T) {
	ds, err := Builtin()
	if err != nil || len(ds) == 0 {
		t.Fatal(err)
	}
	d := ds[0]
	c, err := LoadCollection(d.WaltonYAML())
	if err != nil {
		t.Fatal(err)
	}
	const exc = "realize_more_effectively(governments, meat_price_reflects_real_costs, tax_meat)"
	answer := func(kind, part, concludes string, primary bool, more ...map[string]any) Annotation {
		insts := []any{map[string]any{"primary": primary, "scheme": map[string]any{"walton_id": "other", "fit": "reconstructed"},
			"bindings": map[string]any{}, "premises": []any{}, "conclusion": map[string]any{"formula": concludes}}}
		for _, m := range more {
			insts = append(insts, m)
		}
		return Annotation{
			"instances": insts,
			"role":      map[string]any{"kind": kind, "cq": "CQ:other_means", "polarity": "against"},
			"target": map[string]any{"kialo_parent": "13292.1", "actual": map[string]any{"claim": "13292.118", "part": part,
				"formula": exc}},
			"evidence": map[string]any{"status": "assertion"},
		}
	}
	// These minimal records are not format 2's, whose field contract would
	// refuse them first; R8 is the same rule in format 1's check.
	check := func(a Annotation) []string { return c.CheckIn(a, d, nil, 1) }
	r8 := func(a Annotation) bool {
		for _, p := range check(a) {
			if strings.Contains(p, "an answer at the exception") {
				return true
			}
		}
		return false
	}
	other := map[string]any{"primary": false, "scheme": map[string]any{"walton_id": "other", "fit": "reconstructed"},
		"bindings": map[string]any{}, "premises": []any{}, "conclusion": map[string]any{"formula": "should_be_performed(abolish_meat_subsidies)"}}
	defend := func(concludes string) Annotation {
		a := answer("cq_answer", "exception", concludes, true)
		a["role"].(map[string]any)["polarity"] = "for"
		return a
	}
	secondFirst := answer("cq_answer", "exception", "should_be_performed(abolish_meat_subsidies)", true)
	secondFirst["instances"] = append([]any{map[string]any{"primary": false, "scheme": map[string]any{"walton_id": "other", "fit": "reconstructed"},
		"bindings": map[string]any{}, "premises": []any{}, "conclusion": map[string]any{"formula": exc}}}, secondFirst["instances"].([]any)...)
	for _, tc := range []struct {
		name string
		a    Annotation
		want bool
	}{
		{"concludes the exception", answer("cq_answer", "exception", "realize_more_effectively(governments,meat_price_reflects_real_costs,tax_meat)", true), false},
		{"its only instance, not marked primary", answer("cq_answer", "exception", "realize_more_effectively(governments,meat_price_reflects_real_costs,tax_meat)", false), false},
		{"the primary among others", answer("cq_answer", "exception", "realize_more_effectively(governments,meat_price_reflects_real_costs,tax_meat)", true, other), false},
		{"an argument for another course", answer("cq_answer", "exception", "should_be_performed(abolish_meat_subsidies)", true), true},
		{"bound to another agent", answer("cq_answer", "exception", "realize_more_effectively(the_city,meat_price_reflects_real_costs,tax_meat)", true), true},
		{"whatever the role", answer("rebuttal", "exception", "should_be_performed(abolish_meat_subsidies)", true), true},
		{"no conclusion", answer("cq_answer", "exception", "", true), true},
		{"a secondary that concludes it", answer("cq_answer", "exception", "should_be_performed(abolish_meat_subsidies)", true, map[string]any{
			"primary": false, "scheme": map[string]any{"walton_id": "other", "fit": "reconstructed"}, "bindings": map[string]any{},
			"premises": []any{}, "conclusion": map[string]any{"formula": exc}}), true},
		{"a secondary listed first that concludes it", secondFirst, true},
		{"a defence concluding the negation", defend("¬realize_more_effectively(governments,meat_price_reflects_real_costs,tax_meat)"), false},
		{"a defence concluding the exception", defend("realize_more_effectively(governments,meat_price_reflects_real_costs,tax_meat)"), true},
		// Two primaries are refused anyway; the first is the one read, as
		// validate.py reads it.
		{"two primaries, the first concluding it", answer("cq_answer", "exception", "realize_more_effectively(governments,meat_price_reflects_real_costs,tax_meat)", true, map[string]any{
			"primary": true, "scheme": map[string]any{"walton_id": "other", "fit": "reconstructed"}, "bindings": map[string]any{},
			"premises": []any{}, "conclusion": map[string]any{"formula": "should_be_performed(abolish_meat_subsidies)"}}), false},
		{"at a premise", answer("cq_answer", "premise", "should_be_performed(abolish_meat_subsidies)", true), false},
	} {
		if got := r8(tc.a); got != tc.want {
			t.Errorf("%s: R8 reported %v, want %v: %v", tc.name, got, tc.want, check(tc.a))
		}
	}
	// An instance with no conclusion formula concludes nothing.
	none := answer("cq_answer", "exception", "", true)
	none["instances"].([]any)[0].(map[string]any)["conclusion"] = map[string]any{}
	if p := check(none); !strings.Contains(strings.Join(p, "; "), "concludes nothing, not realize_more_effectively(") {
		t.Errorf("no conclusion: %v", p)
	}
}
