package terms

import "testing"

func TestNormalizeExplicitNegation(t *testing.T) {
	for _, tc := range []struct{ input, expected string }{
		{"¬¬p", "p"}, {"¬¬¬p", "¬p"}, {"¬¬¬¬p", "p"},
		// A negation inside a term is written not(X) (TestNestedNegationIsOneNegation).
		{"box(¬¬p,[¬¬¬q,1,1.25,\"¬¬p\",'two words'])", "box(p,[not(q),1,1.25,\"¬¬p\",'two words'])"},
		{"p(-2,1.0000001)", "p(-2,1.0000001)"},
	} {
		got, ok := ReadFormula(tc.input)
		want, wok := ReadString(tc.expected)
		if !ok || !wok || !Equal(got, want) {
			t.Errorf("%s: got %v, expected %v", tc.input, got, want)
		}
		if !Equal(got, NormalizeNegation(got)) {
			t.Errorf("normalization not idempotent for %s", tc.input)
		}
	}
}

// A negation is one negation written ¬X or not(X), and double negations
// cancel in either spelling and mixed. A formula's leading negation is its
// sign, written ¬, and a formula that is wholly not(p) is ¬p; inside a term
// a negation is written not(X), as WAG writes a statement that is the value
// of a variable (StatementTerm). The key is the formula as it then prints.
func TestNestedNegationIsOneNegation(t *testing.T) {
	for input, key := range map[string]string{
		// inside a term
		"asserts(w,¬p)":               "asserts(w,not(p))",
		"asserts(w,¬ p)":              "asserts(w,not(p))",
		"asserts(w,¬(p))":             "asserts(w,not(p))",
		"asserts(w,not(p))":           "asserts(w,not(p))",
		"asserts(w,¬¬¬p)":             "asserts(w,not(p))",
		"asserts(w,not(¬¬p))":         "asserts(w,not(p))",
		"asserts(w,¬not(not(p)))":     "asserts(w,not(p))",
		"asserts(w,¬¬p)":              "asserts(w,p)",
		"asserts(w,not(not(p)))":      "asserts(w,p)",
		"asserts(w,not(¬p))":          "asserts(w,p)",
		"asserts(w,¬(not(p)))":        "asserts(w,p)",
		"implies(¬a,¬b(¬c,d))":        "implies(not(a),not(b(not(c),d)))",
		"box([¬p,not(q),¬¬r])":        "box([not(p), not(q), r])", // a list prints so
		"in_domain(¬asserts(w,¬p),d)": "in_domain(not(asserts(w,not(p))),d)",
		// the sign
		"¬p":                 "¬p",
		"¬¬p":                "p",
		"¬asserts(w,¬p)":     "¬asserts(w,not(p))",
		"¬asserts(w,not(p))": "¬asserts(w,not(p))",
		"¬¬asserts(w,¬¬p)":   "asserts(w,p)",
		"not(p)":             "¬p",
		"not(asserts(w,¬p))": "¬asserts(w,not(p))",
		"¬not(p)":            "p",
		"not(not(p))":        "p",
		"not(¬¬p)":           "¬p",
		// what is not a negation
		"cannot(p)":        "cannot(p)",
		"not(p,q)":         "not(p,q)",
		"s(not(p,q))":      "s(not(p,q))",
		"says(w,\"¬p\")":   "says(w,\"¬p\")",
		"says(w,'not(p)')": "says(w,'not(p)')",
	} {
		got, ok := ReadFormula(input)
		if !ok {
			t.Errorf("%s: not read", input)
			continue
		}
		if got.String() != key {
			t.Errorf("%s: key %s, want %s", input, got.String(), key)
		}
		if again := NormalizeNegation(got); again.String() != got.String() {
			t.Errorf("%s: normalization not idempotent: %s, then %s", input, got, again)
		}
		if reread, ok := ReadFormula(got.String()); !ok || reread.String() != key {
			t.Errorf("%s: its key %s reads as %v", input, key, reread)
		}
	}
}

// The rule store's spelling: every negation written with the sign, double
// negations cancelled.
func TestSignedNegation(t *testing.T) {
	for input, want := range map[string]string{
		"asserts(w,not(p))":       "asserts(w,¬p)",
		"says(ann,not(p(a)))":     "says(ann,¬p(a))",
		"not(p)":                  "¬p",
		"¬asserts(w,not(not(p)))": "¬asserts(w,p)",
		"given(X)":                "given(X)",
		"cannot(not(X))":          "cannot(¬X)",
	} {
		in, ok := ReadString(input)
		if !ok {
			t.Fatalf("%s: not read", input)
		}
		if got := SignedNegation(in).String(); got != want {
			t.Errorf("%s: %s, want %s", input, got, want)
		}
		if a, b := NormalizeNegation(in), NormalizeNegation(SignedNegation(in)); !Equal(a, b) {
			t.Errorf("%s: %s and its signed spelling %s are not one formula", input, a, b)
		}
	}
}

func TestFormulaMatchNormalizesBoundNegationWithoutCapture(t *testing.T) {
	x, y := NewVariable("X"), NewVariable("Y")
	pattern, _ := ReadString("¬X")
	negP, _ := ReadString("¬p")
	p, _ := ReadString("p")
	if _, ok := MatchFormula(pattern, p, AddBinding(x, negP, nil)); !ok {
		t.Fatal("X=¬p did not make ¬X match p")
	}
	pattern, _ = ReadString("box(X)")
	actual, _ := ReadString("box(a)")
	if _, ok := MatchFormula(pattern, actual, AddBinding(x, y, nil)); ok {
		t.Fatal("captured a variable inside an already bound value")
	}
}

// MatchFormula's X=¬p makes ¬X mean p whichever way the value is written,
// and a bound value inside a pattern matches the statement whichever way
// either writes the negation.
func TestFormulaMatchReadsBothSpellingsOfANegation(t *testing.T) {
	x := NewVariable("X")
	read := func(s string) Term {
		t.Helper()
		v, ok := ReadString(s)
		if !ok {
			t.Fatalf("%s: not read", s)
		}
		return v
	}
	for _, value := range []string{"¬p", "not(p)", "not(¬¬p)"} {
		env := AddBinding(x, read(value), nil)
		for pattern, instances := range map[string][]string{
			"¬X":           {"p", "¬¬p", "not(not(p))"},
			"X":            {"¬p", "not(p)"},
			"asserts(w,X)": {"asserts(w,¬p)", "asserts(w,not(p))", "asserts(w,¬¬¬p)"},
		} {
			for _, instance := range instances {
				if _, ok := MatchFormula(read(pattern), read(instance), env); !ok {
					t.Errorf("X=%s: %s does not match %s", value, pattern, instance)
				}
			}
		}
		if _, ok := MatchFormula(read("¬X"), read("¬p"), env); ok {
			t.Errorf("X=%s: ¬X matched ¬p", value)
		}
	}
	// An unbound variable binds the value as the statement's key writes it.
	env, ok := MatchFormula(read("asserts(w,X)"), read("asserts(w,¬p)"), nil)
	if v, bound := GetBinding(x, env); !ok || !bound || v.String() != "not(p)" {
		t.Fatalf("asserts(w,X) on asserts(w,¬p): %v %v", ok, v)
	}
}
