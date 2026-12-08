package carneades

import (
	"errors"
	"strings"
	"testing"

	caes "github.com/carneades/carneades-4/src/engine/caes"
	"github.com/carneades/carneades-4/src/engine/validation"
	"github.com/yourorg/wag/data"
)

// Merely declaring metadata must not turn a non-answer scheme's practical
// conclusion into its bare action.
func TestReviewAuthoredAnswerMarkerCannotAuthorizeNonAnswerScheme(t *testing.T) {
	yml := string(data.CoreYAML) + `
statements:
  "brings_about(tax_meat,less_emissions)": Taxing meat brings about fewer emissions.
  good(less_emissions): Fewer emissions are good.
  tax_meat: Meat is taxed.
assumptions: ["brings_about(tax_meat,less_emissions)", good(less_emissions)]
arguments:
  a1:
    scheme: positive_consequences
    parameters: [tax_meat, less_emissions]
    premises: ["brings_about(tax_meat,less_emissions)", good(less_emissions)]
    conclusion: tax_meat
    meta: {wag_answer_variable: A}
`
	plain := strings.Replace(yml, "    meta: {wag_answer_variable: A}\n", "", 1)
	if _, err := NewAdapterFromYAML([]byte(plain)); err == nil {
		t.Fatal("control: unmarked conclusion mismatch was not refused")
	}
	a, err := NewAdapterFromYAML([]byte(yml))
	if err != nil {
		var ae *AdmissionError
		if !errors.As(err, &ae) || !hasProblem(ae.Problems, validation.ARGUMENT, "a1", ConclusionProblem) {
			t.Fatalf("refused for an unrelated reason: %v", err)
		}
		return
	}
	native := 0
	for _, p := range validation.Validate(a.Graph) {
		if p.Category == validation.ARGUMENT && p.Id == "a1" && p.Description == ConclusionProblem {
			native++
		}
	}
	labels, err := a.Evaluate()
	if err != nil {
		t.Fatal(err)
	}
	if native != 1 || labels[a.Graph.Statements["tax_meat"]] != caes.In {
		t.Fatalf("counterexample changed: native conclusion problems=%d, bare action label=%v", native, labels[a.Graph.Statements["tax_meat"]])
	}
	t.Fatalf("metadata alone authorized a non-answer scheme: native conclusion mismatch=%d, WAG bare action=In, profile problems=%v", native, ProfileProblems(a.Graph))
}

func TestReviewRuntimeAnswerRetainsItsFold(t *testing.T) {
	for _, positive := range []bool{true, false} {
		name, premise, want := "positive", "sign_of(s,p)", "p"
		if !positive {
			name, premise, want = "opposing", "sign_of(s,not(p))", "¬p"
		}
		t.Run(name, func(t *testing.T) {
			a, err := NewAdapterFromYAML([]byte(answerTheory + answerStatements + "assumptions: [\"" + premise + "\"]\n"))
			if err != nil {
				t.Fatal(err)
			}
			ids, err := a.AnswerQuestion(Answer{Owner: "player", SchemeID: "sign", Bindings: map[string]string{"A": "s"},
				AnswerVariable: "B", Locus: LocusStatement, LocusStmtID: "p", Positive: positive, Weight: 1})
			if err != nil || len(ids) != 1 {
				t.Fatalf("runtime answer: ids=%v err=%v", ids, err)
			}
			arg := a.Graph.Arguments[ids[0]]
			if arg.Metadata[AnswerKey] != "B" || arg.Conclusion.Id != want {
				t.Fatalf("answer changed: metadata=%v conclusion=%s", arg.Metadata, arg.Conclusion.Id)
			}
			if err := a.Admit(); err != nil {
				t.Fatalf("genuine runtime answer refused: %v", err)
			}
			labels, err := a.Evaluate()
			if err != nil || labels[arg.Conclusion] != caes.In {
				t.Fatalf("runtime answer result: label=%v error=%v", labels[arg.Conclusion], err)
			}
		})
	}
}

// The check of 2026-12-08: an answer whose scheme concludes a predicate of
// its answer variable (holds_in(B) here, as sign's true_in_situation(B)),
// answering a statement of that form, holds_in(p), takes the variable's
// value from the statement by unification: B = p, so the argument is an
// instance of its scheme, with its scheme's premise about p (sign_of(s,p)),
// and is not folded. It used to bind B to the whole statement, with the
// premise sign_of(s,holds_in(p)) and the conclusion holds_in(p) folded in
// for holds_in(holds_in(p)). A value given for B must agree, or nothing is
// made. The opposing answer, ¬holds_in(p), has another form: it is folded as
// before (TestReviewRuntimeAnswerRetainsItsFold for a bare statement).
func TestRuntimeAnswerOfItsSchemesFormIsUnifiedNotFolded(t *testing.T) {
	load := func(t *testing.T) *Adapter {
		t.Helper()
		a, err := NewAdapterFromYAML([]byte(answerTheory + answerStatements + "assumptions: [\"sign_of(s,p)\"]\n"))
		if err != nil {
			t.Fatal(err)
		}
		return a
	}
	sign := func(b map[string]string, positive bool) Answer {
		return Answer{Owner: "player", SchemeID: "sign", Bindings: b, AnswerVariable: "B",
			Locus: LocusStatement, LocusStmtID: "holds_in(p)", Positive: positive, Weight: 1}
	}
	for name, b := range map[string]map[string]string{
		"B left out": {"A": "s"},
		"B given":    {"A": "s", "B": "p"},
	} {
		t.Run(name, func(t *testing.T) {
			a := load(t)
			ids, err := a.AnswerQuestion(sign(b, true))
			if err != nil || len(ids) != 1 {
				t.Fatalf("ids=%v err=%v", ids, err)
			}
			arg := a.Graph.Arguments[ids[0]]
			if got := strings.Join(arg.Parameters, ","); got != "s,p" || arg.Conclusion.Id != "holds_in(p)" ||
				len(arg.Premises) != 1 || arg.Premises[0].Stmt.Id != "sign_of(s,p)" {
				t.Fatalf("parameters %s, premises %v, conclusion %s", got, arg.Premises, arg.Conclusion.Id)
			}
			if _, marked := arg.Metadata[AnswerKey]; marked {
				t.Fatalf("an instance of its scheme is marked as a folded answer: %v", arg.Metadata)
			}
			if err := a.Admit(); err != nil {
				t.Fatal(err)
			}
			labels, err := a.Evaluate()
			if err != nil || labels[arg.Conclusion] != caes.In {
				t.Fatalf("label=%v error=%v", labels[arg.Conclusion], err)
			}
		})
	}
	t.Run("another B", func(t *testing.T) {
		a := load(t)
		n := len(a.Graph.Arguments)
		ids, err := a.AnswerQuestion(sign(map[string]string{"A": "s", "B": "q"}, true))
		if err == nil || !strings.Contains(err.Error(), `makes B p, not "q" (leave B out`) || len(ids) != 0 || len(a.Graph.Arguments) != n {
			t.Fatalf("ids=%v err=%v, %d arguments (were %d)", ids, err, len(a.Graph.Arguments), n)
		}
	})
	t.Run("the opposing answer is folded", func(t *testing.T) {
		a := load(t)
		ids, err := a.AnswerQuestion(sign(map[string]string{"A": "s"}, false))
		if err != nil || len(ids) != 1 {
			t.Fatalf("ids=%v err=%v", ids, err)
		}
		arg := a.Graph.Arguments[ids[0]]
		if got := strings.Join(arg.Parameters, ","); got != "s,not(holds_in(p))" || arg.Conclusion.Id != "¬holds_in(p)" || arg.Metadata[AnswerKey] != "B" {
			t.Fatalf("parameters %s, conclusion %s, metadata %v", got, arg.Conclusion.Id, arg.Metadata)
		}
		if err := a.Admit(); err != nil {
			t.Fatalf("the folded answer is refused: %v", err)
		}
	})
}

// AnswerFits is general, not sign's: an answer variable under a function
// symbol is bound by unification wherever the statement has the
// conclusion's form, with the conclusion's other variables, in any place
// (related(A, B)), and a value given for any of them must agree; a one-place
// predicate of it (holds_in(B)) is folded for a statement of another form;
// the bare variable (S) is always the whole statement, whatever is given;
// and a statement the conclusion neither unifies with nor folds into is
// refused, by AnswerQuestion too, before anything is made.
func TestAnswerFitsBindsAnAnswerVariableUnderAFunctionSymbol(t *testing.T) {
	a, err := NewAdapterFromYAML([]byte(answerTheory + answerStatements))
	if err != nil {
		t.Fatal(err)
	}
	for _, c := range []struct {
		scheme, v, stmt string
		given           map[string]string
		want, err       string // want: the values fixed, "V=x" sorted and joined by ","
	}{
		{"expert", "S", "p", nil, "", ""},
		{"expert", "S", "holds_in(p)", map[string]string{"S": "q"}, "", ""},
		{"sign", "B", "p", nil, "", ""},
		{"sign", "B", "¬holds_in(p)", nil, "", ""},
		{"sign", "B", "holds_in(p)", nil, "B=p", ""},
		{"sign", "B", "holds_in(p)", map[string]string{"A": "anything", "B": "p"}, "B=p", ""},
		{"sign", "B", "holds_in(p)", map[string]string{"B": "q"}, "", `makes B p, not "q" (leave B out`},
		{"pair", "B", "related(s,p)", nil, "A=s,B=p", ""},
		{"pair", "B", "related(s,p)", map[string]string{"A": "t"}, "", `makes A s, not "t" (leave A out`},
		{"pair", "B", "p", nil, "", "its conclusion has the form related(A,B)"},
	} {
		fixed, err := a.AnswerFits(c.scheme, c.v, c.stmt, c.given)
		var got []string
		for _, k := range SortedKeys(fixed) {
			got = append(got, k+"="+fixed[k])
		}
		if strings.Join(got, ",") != c.want || (err == nil) != (c.err == "") || err != nil && !strings.Contains(err.Error(), c.err) {
			t.Errorf("AnswerFits(%s, %s, %s, %v) = %v, %v; want %q, %q", c.scheme, c.v, c.stmt, c.given, fixed, err, c.want, c.err)
		}
	}
	n := len(a.Graph.Arguments)
	ids, err := a.AnswerQuestion(Answer{Owner: "player", SchemeID: "pair", Bindings: map[string]string{"A": "s"}, AnswerVariable: "B",
		Locus: LocusStatement, LocusStmtID: "p", Positive: true, Weight: 1})
	if err == nil || len(ids) != 0 || len(a.Graph.Arguments) != n {
		t.Fatalf("pair answering p: ids=%v err=%v, %d arguments (were %d)", ids, err, len(a.Graph.Arguments), n)
	}
}

// An issue scheme is an instruction to construct opposition. CheckContext
// examines its private closure; labelling the untouched graph must not ignore
// the opposition that check just relied on.
func TestReviewAuthoredIssueSchemeMustNotDisappearAtEvaluation(t *testing.T) {
	yml := `language:
  p/0: P
  q/0: Q
issue_schemes:
  choice: [p, q]
statements:
  p: P
  q: Q
arguments:
  ap:
    conclusion: p
    premises: []
  aq:
    conclusion: q
    premises: []
`
	a, err := NewAdapterFromYAML([]byte(yml))
	if err != nil {
		var ae *AdmissionError
		if !errors.As(err, &ae) || !hasProblem(ae.Problems, validation.ISCHEME, "choice", "unsupported") {
			t.Fatalf("refused for an unrelated reason: %v", err)
		}
		// Concrete issues remain supported without running inference.
		concrete := strings.Replace(yml, "issue_schemes:\n  choice: [p, q]\n", "issues:\n  choice:\n    positions: [p, q]\n    standard: PE\n", 1)
		control, err := NewAdapterFromYAML([]byte(concrete))
		if err != nil {
			t.Fatalf("concrete issue refused: %v", err)
		}
		labels, err := control.Evaluate()
		if err != nil || len(control.Graph.Issues) != 1 || labels[control.Graph.Statements["p"]] != caes.Out || labels[control.Graph.Statements["q"]] != caes.Out {
			t.Fatalf("concrete issue control: p=%v q=%v issues=%d error=%v", labels[control.Graph.Statements["p"]], labels[control.Graph.Statements["q"]], len(control.Graph.Issues), err)
		}
		return
	}
	labels, err := a.Evaluate()
	if err != nil {
		t.Fatal(err)
	}
	if labels[a.Graph.Statements["p"]] == caes.In && labels[a.Graph.Statements["q"]] == caes.In {
		native, err := caesImport(yml)
		if err != nil {
			t.Fatal(err)
		}
		if ps := validation.Validate(native); len(ps) != 0 {
			t.Fatalf("native fixture problems: %v", ps)
		}
		if err := native.Infer(); err != nil {
			t.Fatal(err)
		}
		nativeLabels := native.GroundedLabelling()
		if len(native.Issues) != 1 || nativeLabels[native.Statements["p"]] == caes.In && nativeLabels[native.Statements["q"]] == caes.In {
			t.Fatalf("native control changed: issues=%d p=%v q=%v", len(native.Issues), nativeLabels[native.Statements["p"]], nativeLabels[native.Statements["q"]])
		}
		t.Fatalf("declared mutually exclusive positions both In after admission: WAG issues=%d; CheckContext=%v; native issues=%d p=%v q=%v", len(a.Graph.Issues), a.Graph.CheckContext(), len(native.Issues), nativeLabels[native.Statements["p"]], nativeLabels[native.Statements["q"]])
	}
}
