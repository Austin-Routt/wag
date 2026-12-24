package terms

// NormalizeNegation gives a formula the one identity of its negations. A
// negation is written ¬X, or, as a term, not(X), the spelling a statement has
// as the value of a variable (WAG's StatementTerm); the two are one negation,
// and double negations cancel in either spelling and when mixed. A formula's
// leading negation is its sign, written ¬: ¬p is p's opposite, ¬¬p is p, and
// a formula that is wholly not(p) is ¬p. A negation inside a term is written
// not(X): asserts(w,¬p), asserts(w,not(p)) and asserts(w,¬not(not(p))) are
// asserts(w,not(p)), and s(¬¬x), s(not(not(x))) and s(not(¬x)) are s(x).
// Children are normalized too. It does not evaluate arithmetic, coerce
// values, or reinterpret quoted atoms/strings.
func NormalizeNegation(t Term) Term {
	negated, body := negations(t)
	body = normalizeChildren(body)
	if negated {
		return Compound{Functor: "¬", Args: []Term{body}, Prio: 6}
	}
	return body
}

// IsNegation reports whether t is a negation, in either spelling: ¬X, or
// not(X), the negation as a term.
func IsNegation(t Term) bool {
	c, ok := t.(Compound)
	return ok && (c.Functor == "¬" || c.Functor == "not") && len(c.Args) == 1
}

// negations strips the negations t begins with, in either spelling, and
// reports whether their number is odd.
func negations(t Term) (negated bool, body Term) {
	for IsNegation(t) {
		negated = !negated
		t = t.(Compound).Args[0]
	}
	return negated, t
}

// normalizeChildren normalizes the arguments of a compound and the items of
// a list as terms inside a formula (normalizeInner).
func normalizeChildren(t Term) Term {
	switch x := t.(type) {
	case Compound:
		args := make([]Term, len(x.Args))
		for i, a := range x.Args {
			args[i] = normalizeInner(a)
		}
		x.Args = args
		return x
	case List:
		out := make(List, len(x))
		for i, a := range x {
			out[i] = normalizeInner(a)
		}
		return out
	default:
		return t
	}
}

// normalizeInner normalizes a term inside a formula: an odd number of
// negations is the term not(X), an even number none.
func normalizeInner(t Term) Term {
	negated, body := negations(t)
	body = normalizeChildren(body)
	if negated {
		return Compound{Functor: "not", Args: []Term{body}}
	}
	return body
}

// SignedNegation is a normalized formula with each negation inside it written
// with the sign, ¬X, as its leading negation is: the explicit negation of the
// rule engine (GoCHR's ExplicitNegation), which matches ¬S, also when S comes
// through a variable, but not not(S). Carneades gives the rule store its
// facts and its rules' formulas so (gochr.go), and reads what the store
// derives with NormalizeNegation again.
func SignedNegation(t Term) Term {
	negated, body := negations(t)
	switch x := body.(type) {
	case Compound:
		args := make([]Term, len(x.Args))
		for i, a := range x.Args {
			args[i] = SignedNegation(a)
		}
		x.Args = args
		body = x
	case List:
		out := make(List, len(x))
		for i, a := range x {
			out[i] = SignedNegation(a)
		}
		body = out
	}
	if negated {
		return Compound{Functor: "¬", Args: []Term{body}, Prio: 6}
	}
	return body
}

// ReadFormula uses the ordinary strict reader, then applies the declared
// explicit-negation identity. The syntactic term reader remains unchanged.
func ReadFormula(s string) (Term, bool) {
	t, ok := ReadString(s)
	if !ok {
		return t, false
	}
	return NormalizeNegation(t), true
}

// MatchFormula preserves one-way matching while normalizing the already bound
// parameters before comparison. In particular, X=¬p makes a pattern ¬X mean p,
// whichever way the value is written (X=not(p) as well).
// Unbound variables retain the ordinary Match behavior.
func MatchFormula(pattern, instance Term, env Bindings) (Bindings, bool) {
	// A variable occurring inside a matched value belongs to that value, not
	// to the pattern. Do not turn it into a newly bindable pattern variable.
	for _, v := range pattern.OccurVars() {
		if value, bound := GetBinding(v, env); bound && !Ground(value, nil) {
			return Match(NormalizeNegation(pattern), NormalizeNegation(instance), env)
		}
	}
	return Match(NormalizeNegation(Substitute(pattern, env)), NormalizeNegation(instance), env)
}
