package carneades

import (
	"testing"

	"github.com/yourorg/wag/data"
)

// AddTheory adds the extended schemes' Carneades side (docs/game-rules.md
// §9) to the game's theory: their schemes, which instantiate with their
// premises, assumptions and exceptions as walton.yml has them, and the
// templates of the predicates core.yml lacks; core.yml's own templates stay,
// so the base data's statements read as before.
func TestAddTheoryAddsTheExtendedSchemesAndKeepsTheGameTemplates(t *testing.T) {
	ad, err := NewAdapterFromYAML(data.CoreYAML)
	if err != nil {
		t.Fatal(err)
	}
	before := len(ad.Graph.Theory.ArgSchemes)
	brings := ad.Graph.Theory.Language["brings_about/2"]
	if err := ad.AddTheory(data.ExtendedYAML); err != nil {
		t.Fatal(err)
	}
	if got := len(ad.Graph.Theory.ArgSchemes); got < before+90 { // the 97 extended schemes
		t.Fatalf("%d schemes after, %d before", got, before)
	}
	if ad.Graph.Theory.Language["brings_about/2"] != brings {
		t.Errorf("core.yml's template of brings_about/2 changed to %q", ad.Graph.Theory.Language["brings_about/2"])
	}
	if ad.Graph.Theory.Language["causes/2"] == "" {
		t.Error("no template for causes/2, a predicate of cause_to_effect")
	}
	ids, err := ad.AddSupport("Pro", "cause_to_effect", map[string]string{"E1": "tax", "E2": "price rise"}, 0.5)
	if err != nil {
		t.Fatal(err)
	}
	arg := ad.Graph.Arguments[ids[0]]
	var prem []string
	for _, p := range arg.Premises {
		prem = append(prem, p.Stmt.Id)
	}
	if arg.Conclusion.Id != "will_occur(price_rise)" || len(prem) != 2 || prem[0] != "has_occurred(tax)" || prem[1] != "causes(tax,price_rise)" {
		t.Errorf("cause_to_effect: %v => %s", prem, arg.Conclusion.Id)
	}
	if got := ad.ExceptionOf("interference(tax,price_rise)"); len(got) != 1 || got[0] != ids[0] {
		t.Errorf("interference(tax,price_rise) is an exception of %v, want [%s]", got, ids[0])
	}
}

// A second scheme file adds schemes only: one that redefines a scheme of the
// theory, or brings a graph, is refused, and the theory is left as it was.
func TestAddTheoryRefusesAFileThatWouldChangeTheTheory(t *testing.T) {
	for name, file := range map[string]string{
		"a scheme of core.yml": "argument_schemes:\n  - id: sign\n    variables: [A]\n    conclusions: [p(A)]\n    premises: [q(A)]\n",
		"a graph":              "statements:\n  p: P\narguments:\n  a1:\n    conclusion: p\n",
	} {
		ad, err := NewAdapterFromYAML(data.CoreYAML)
		if err != nil {
			t.Fatal(err)
		}
		n := len(ad.Graph.Theory.ArgSchemes)
		if err := ad.AddTheory([]byte(file)); err == nil {
			t.Errorf("%s: accepted", name)
		}
		if len(ad.Graph.Theory.ArgSchemes) != n || len(ad.Graph.Statements) != 0 {
			t.Errorf("%s: refused, but the theory or the graph changed", name)
		}
	}
}
