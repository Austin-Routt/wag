package carneades

import (
	"fmt"
	"strings"

	"github.com/carneades/carneades-4/src/engine/terms"
)

// A scheme variable that stands for a statement (D181), such as generic
// support's A ("if A, then B; A; so B") or the statement an expert asserts,
// has a statement as its value. The game's scheme data declares which
// variables do (the type "proposition", and a scheme's answer variable:
// nascq.ASNode.StatementVariables). A value given for one is read with the
// engine's own formula reader (terms.ReadFormula), so that a value written
// as a formula is that formula, keyed as the board keys its statements ("¬
// p", "¬(p)" and "¬p" are one key, "¬¬p" is "p", and a negation inside it,
// ¬X or not(X), is not(X): change 6 (b), B2). Before, every value was
// made an atom of its letters (SanitizeBinding): "implies(p,q)" became the
// atom implies_p_q, a statement of its own that no move had made, and "¬p"
// became p, its opposite. A value in words is still the one atom the game
// makes of them, as for every other variable.

// StatementValue returns the statement that a value given for a statement
// variable names, or why it names none (statementValue).
func (a *Adapter) StatementValue(val string) (string, error) {
	a.mu.Lock()
	defer a.mu.Unlock()
	return a.statementValue(val)
}

// statementValue returns the statement a value given for a statement
// variable names:
//
//   - a value that reads as a formula (a compound term or a negation) is that
//     formula, as the board keys it, if it has no variable and each of its
//     parts is a statement of the board or has a predicate, at its arity, of
//     the game's language; it is refused if not (a formula outside the
//     language and the board names no statement the game can say, and a
//     misspelt predicate would make a statement nobody argued);
//   - a value without a formula's signs (a bracket or ¬), words or an atom,
//     is the atom the game makes of it (SanitizeBinding), as for any other
//     variable, and so is one that reads as an atom (¬¬p is p);
//   - a value with a formula's signs that reads as no formula is refused:
//     it is not flattened into an atom.
//
// IMPORTANT: Caller must hold a.mu.
func (a *Adapter) statementValue(val string) (string, error) {
	s := strings.TrimSpace(val)
	if !strings.ContainsAny(s, "()¬") {
		// Words, an atom or a name: every formula has a bracket or ¬ (an
		// infix form the term reader would also read, "a = b", is words).
		return SanitizeBinding(s), nil
	}
	if strings.Count(s, "(") == strings.Count(s, ")") && !onlyNegations(s) {
		// (Unbalanced brackets and negation signs alone are not read: the
		// reader would only warn, see findOrCreateStatement.)
		if written, ok := terms.ReadString(s); ok {
			// The value as the board keys it (terms.ReadFormula). The language
			// is checked on the value as it was written (outsideLanguage):
			// the board writes a negation inside a statement not(X) (change 6
			// (b), B2), and a value that writes one so is still refused.
			t := terms.NormalizeNegation(written)
			switch x := t.(type) {
			case terms.Compound:
				if !terms.Ground(x, nil) {
					return "", fmt.Errorf("is a formula with a variable (a name that starts with a capital letter); " +
						"a statement has none: write its atoms in lower case")
				}
				// InstantiateScheme creates undercut(id) itself and would
				// overwrite a statement naming a future argument. Keep
				// references to undercutters already on the board.
				if id := strings.TrimPrefix(x.String(), "¬"); strings.HasPrefix(id, "undercut(") && UndercutterStatement(id) &&
					(a.Graph == nil || a.Graph.Statements[id] == nil) {
					return "", fmt.Errorf("names an undercutter %s that is not on the board", id)
				}
				if bad := a.outsideLanguage(written); bad != "" {
					if bad == "not/1" {
						return "", errWritesNot
					}
					return "", fmt.Errorf("is a formula with %s, which neither the game's language nor a statement of "+
						"the board has: write a formula of the language (p, ¬p, implies(p,q)) or a statement of the "+
						"board, or the statement in words", bad)
				}
				// A statement of the board is taken as it is. Otherwise each
				// atom is written as a value of words is (TextToAtom), so
				// that ¬pA names the opposite of pA, which the game keys pa
				// (the developer review of 23 December, D182).
				if id := x.String(); a.Graph != nil && a.Graph.Statements[id] != nil {
					return id, nil
				}
				return canonicalAtoms(x).String(), nil
			case terms.Atom:
				// ¬¬p is p; not(not(p)) is refused as not(...) is anywhere.
				if a.outsideLanguage(written) == "not/1" {
					return "", errWritesNot
				}
				return SanitizeBinding(x.String()), nil
			}
		}
	}
	return "", fmt.Errorf("does not read as a formula: write a formula of the game's language " +
		"(p, ¬p, implies(p,q)), or the statement in words, without brackets or ¬")
}

// canonicalAtoms returns t with each of its atoms written as the game writes
// a value of words (TextToAtom: lower case, one underscore between words),
// its predicates and the rest of its structure unchanged.
func canonicalAtoms(t terms.Term) terms.Term {
	switch x := t.(type) {
	case terms.Atom:
		return terms.Atom(TextToAtom(string(x)))
	case terms.Compound:
		args := make([]terms.Term, len(x.Args))
		for i, arg := range x.Args {
			args[i] = canonicalAtoms(arg)
		}
		c := x
		c.Args = args
		return c
	case terms.List:
		out := make(terms.List, len(x))
		for i, item := range x {
			out[i] = canonicalAtoms(item)
		}
		return out
	}
	return t
}

// errWritesNot refuses a value that writes a negation not(...) (D181): a
// player writes it ¬. Inside a statement the board keys it not(X) (change 6
// (b), B2), so a statement of the board that has one may be named as the
// board writes it.
var errWritesNot = fmt.Errorf("writes a negation not(...); the game writes it ¬, as in ¬p")

// outsideLanguage returns the first predicate of t (functor/arity, in reading
// order) that the graph's language does not have, in a part of t that is no
// statement of the board, "" if there is none: a part the board has is a
// statement, whatever its predicates (a claim set in words of its own,
// exceeded(lead_level)). t is a value as it was written (terms.ReadString),
// and a part is looked up under the key the board gives it
// (terms.NormalizeNegation: ¬X and not(X) are one negation). A negation
// written ¬ is no predicate; one written not(...) is not/1, which the
// language does not have; an argument that is not a compound term (an atom,
// a number) is none either.
//
// IMPORTANT: Caller must hold a.mu.
func (a *Adapter) outsideLanguage(t terms.Term) string {
	if list, ok := t.(terms.List); ok {
		for _, item := range list {
			if k := a.outsideLanguage(item); k != "" {
				return k
			}
		}
		return ""
	}
	c, ok := t.(terms.Compound)
	if !ok {
		return ""
	}
	if a.Graph != nil {
		if _, on := a.Graph.Statements[terms.NormalizeNegation(c).String()]; on {
			return ""
		}
	}
	if !(c.Functor == "¬" && len(c.Args) == 1) {
		key := fmt.Sprintf("%s/%d", c.Functor, len(c.Args))
		if a.Graph == nil || a.Graph.Theory == nil {
			return key
		}
		if _, ok := a.Graph.Theory.Language[key]; !ok {
			return key
		}
	}
	for _, x := range c.Args {
		if k := a.outsideLanguage(x); k != "" {
			return k
		}
	}
	return ""
}

// statementValues reads the values bindings gives for the variables in
// statements (statementValue), except those in skip (values the adapter
// binds itself: a target's fixed values, an answer variable) and blank ones
// (a missing binding is refused later, as before). It returns them by
// variable, or the first error, in the order of the scheme's variables,
// naming the variable.
//
// IMPORTANT: Caller must hold a.mu.
func (a *Adapter) statementValues(schemeID string, bindings map[string]string, statements, skip map[string]bool) (map[string]string, error) {
	if len(statements) == 0 {
		return nil, nil
	}
	order := []string{}
	if scheme := a.schemeMap[schemeID]; scheme != nil {
		order = scheme.Variables
	}
	out := map[string]string{}
	for _, v := range order {
		val, given := bindings[v]
		if !statements[v] || skip[v] || !given || strings.TrimSpace(val) == "" {
			continue
		}
		s, err := a.statementValue(val)
		if err != nil {
			return nil, fmt.Errorf("S2: the value of %s, %q, %v", v, val, err)
		}
		out[v] = s
	}
	return out, nil
}

// sameStatement reports whether a value given for a variable names the
// statement f that a target fixes it to: the value as it is, as the atom made
// of it, or as the formula it reads as. A value fixed inside a statement
// writes a negation not(X), as the board keys it there (change 6 (b), B2):
// ¬x given for a value not(x) names it.
func sameStatement(given, f string) bool {
	if given == f || SanitizeBinding(given) == f {
		return true
	}
	if onlyNegations(given) {
		return false
	}
	t, ok := terms.ReadFormula(strings.TrimSpace(given))
	return ok && (t.String() == f || t.String() == terms.Normalize(f))
}
