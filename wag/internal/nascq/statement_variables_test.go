package nascq

import (
	"reflect"
	"strings"
	"testing"

	"github.com/carneades/carneades-4/src/engine/terms"
	"github.com/yourorg/wag/data"
	"gopkg.in/yaml.v2"
)

// A scheme's statement variables (D181) are those its data types
// proposition, and its answer variable; Other has none (its premises are
// free text). S2 refuses a value given for one that names no statement (the
// graph says why), and the same value of another variable is an atom, as
// before.
func TestStatementVariablesAndS2(t *testing.T) {
	n := loadValNASCQ(t)
	if got := n.GetScheme("AS:expert_opinion").StatementVariables(); !reflect.DeepEqual(got, map[string]bool{"Proposition": true}) {
		t.Fatalf("expert opinion's statement variables: %v", got)
	}
	if got := n.GetScheme("AS:practical_reasoning").StatementVariables(); len(got) != 0 {
		t.Fatalf("practical reasoning's statement variables: %v", got)
	}
	n.EnableOther()
	if got := n.GetScheme(OtherSchemeID).StatementVariables(); got != nil {
		t.Fatalf("Other's statement variables: %v", got)
	}
	graph := newMockGraph()
	support := func(domain, proposition string) error {
		_, err := n.Validate(ProposedAction{Type: "support", SchemeID: "AS:expert_opinion", VariableBindings: map[string]string{
			"Expert": "IPCC", "Domain": domain, "Proposition": proposition}}, graph)
		return err
	}
	if err := support("climate science", "warming(is real"); err == nil ||
		!strings.HasPrefix(err.Error(), `S2: the value of Proposition, "warming(is real", does not read as a formula`) {
		t.Fatalf("a proposition that does not read: %v", err)
	}
	if err := support("climate (science", "warming is real"); err != nil {
		t.Fatalf("a domain with a bracket, which is no statement: %v", err)
	}
}

// Each variable the game's scheme data types proposition stands for a
// statement in its scheme's formulas (D181): it is the scheme's answer
// variable, a whole premise, assumption, exception or conclusion (or its
// negation), an argument of implies, or the filler of a place the extended
// data's generator reviewed as taking a statement (STATEMENT_PLACES in
// data/nascq/extended/generate.py, which its own test checks); and each
// answer variable is a statement variable.
func TestDeclaredStatementVariablesStandForStatements(t *testing.T) {
	n := shippedNASCQ(t)
	if err := n.Extend(data.ExtendedNASCQ); err != nil {
		t.Fatal(err)
	}
	formulas := map[string][]string{}
	for _, src := range [][]byte{data.CoreYAML, data.ExtendedYAML} {
		var f struct {
			Schemes []struct {
				ID          string   `yaml:"id"`
				Premises    []string `yaml:"premises"`
				Assumptions []string `yaml:"assumptions"`
				Exceptions  []string `yaml:"exceptions"`
				Conclusions []string `yaml:"conclusions"`
			} `yaml:"argument_schemes"`
		}
		if err := yaml.Unmarshal(src, &f); err != nil {
			t.Fatal(err)
		}
		for _, s := range f.Schemes {
			for _, l := range [][]string{s.Premises, s.Assumptions, s.Exceptions, s.Conclusions} {
				formulas[s.ID] = append(formulas[s.ID], l...)
			}
		}
	}
	declared, checked := 0, 0
	for _, id := range SortedStringKeys(n.Schemes) {
		s := n.Schemes[id]
		vars := s.StatementVariables()
		if s.AnswerVariable != "" && !vars[s.AnswerVariable] {
			t.Errorf("%s: the answer variable %s is no statement variable", id, s.AnswerVariable)
		}
		for v := range vars {
			declared++
			if v == s.AnswerVariable {
				continue
			}
			fs, ok := formulas[s.CarneadesID]
			if !ok {
				t.Errorf("%s: no formulas for %s", id, s.CarneadesID)
				continue
			}
			checked++
			if !standsForStatement(v, fs) && !inReviewedPlace(v, fs) {
				t.Errorf("%s: %s is typed proposition but stands for no statement in %v", id, v, fs)
			}
		}
	}
	if declared < 40 || checked < 25 {
		t.Fatalf("only %d statement variables declared, %d checked", declared, checked)
	}
}

// standsForStatement: v is a whole formula (or its negation), or an
// argument (or a negated argument) of implies.
func standsForStatement(v string, formulas []string) bool {
	for _, f := range formulas {
		t, ok := terms.ReadFormula(f)
		if !ok {
			continue
		}
		if isVar(neg(t), v) {
			return true
		}
		if c, ok := neg(t).(terms.Compound); ok && c.Functor == "implies" && len(c.Args) == 2 {
			for _, a := range c.Args {
				if isVar(neg(a), v) {
					return true
				}
			}
		}
	}
	return false
}

// inReviewedPlace: v fills an argument of a predicate other than implies
// and the negation; whether that place takes a statement is the generator's
// reviewed list, checked by its own test (test_generate.py).
func inReviewedPlace(v string, formulas []string) bool {
	for _, f := range formulas {
		t, ok := terms.ReadFormula(f)
		if !ok {
			continue
		}
		if c, ok := neg(t).(terms.Compound); ok {
			for _, a := range c.Args {
				if isVar(neg(a), v) {
					return true
				}
			}
		}
	}
	return false
}

func neg(t terms.Term) terms.Term {
	if c, ok := t.(terms.Compound); ok && c.Functor == "¬" && len(c.Args) == 1 {
		return c.Args[0]
	}
	return t
}

func isVar(t terms.Term, v string) bool {
	x, ok := t.(terms.Variable)
	return ok && x.Name == v
}
