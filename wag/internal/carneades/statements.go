package carneades

import (
	"fmt"
	"strings"

	caes "github.com/carneades/carneades-4/src/engine/caes"
	"github.com/carneades/carneades-4/src/engine/terms"
)

// LocusStatement is the locus of a move about a statement rather than a part
// of an argument: an argument for or against any statement on the board.
const LocusStatement = "statement"

// Fits returns the values (terms) that the variables of the conclusion of
// the Carneades scheme schemeID take when an argument of the scheme
// concludes the statement stmtID: the unifier of its conclusion formula and
// the statement. Practical reasoning (should_be_performed(A)) fits
// should_be_performed(carbon_tax) with A = carbon_tax, and the opposite
// ¬should_be_performed(carbon_tax) only through a scheme that concludes
// ¬should_be_performed(A). It fails if the two do not unify, or if a value
// in given (the mover's bindings) differs from the one the statement fixes,
// as it is or as an atom (SanitizeBinding).
func (a *Adapter) Fits(schemeID, stmtID string, given map[string]string) (map[string]string, error) {
	a.mu.Lock()
	defer a.mu.Unlock()
	scheme, c, err := a.conclusionOf(schemeID)
	if err != nil {
		return nil, err
	}
	fixed, err := unifier(scheme, c, stmtID)
	if err != nil {
		return nil, err
	}
	if err := agrees(scheme, stmtID, fixed, given); err != nil {
		return nil, err
	}
	return fixed, nil
}

// AnswerFits is Fits for a scheme with an answer variable, answerVar (the
// NASCQ scheme's answer_variable), whose argument answers with the statement
// stmtID (AnswerQuestion). The answer variable is bound to the answer. It
// is the whole statement when the scheme concludes the variable itself (S
// of expert opinion), and when its conclusion is a one-place predicate of
// the variable whose form the statement does not have (sign's
// true_in_situation(B), answering possible(x)): the argument then concludes
// the statement in its scheme's conclusion's stead (answerForm). AnswerFits
// returns nil, and no error, for these, whatever given says. But when the
// variable is under a function symbol of the conclusion and the statement
// has the conclusion's form, the variable is bound by unification, as Fits
// binds a scheme's variables: sign answering true_in_situation(x) takes
// B = x, so that its premises are its scheme's about x (indicated_true(x,A),
// strong_correlation(A,x)), not about true_in_situation(x). AnswerFits then
// returns the values the unification fixes, and fails, as Fits does, if a
// value in given differs from one of them. It fails too for a statement the
// conclusion neither unifies with nor can be folded into.
func (a *Adapter) AnswerFits(schemeID, answerVar, stmtID string, given map[string]string) (map[string]string, error) {
	a.mu.Lock()
	defer a.mu.Unlock()
	return a.answerFits(schemeID, answerVar, stmtID, given)
}

// answerFits is AnswerFits.
//
// IMPORTANT: Caller must hold a.mu.
func (a *Adapter) answerFits(schemeID, answerVar, stmtID string, given map[string]string) (map[string]string, error) {
	scheme, c, err := a.conclusionOf(schemeID)
	if err != nil {
		// Not a scheme of one readable conclusion (the lint's to report):
		// bound to the whole answer, as before unification, and the
		// argument's own construction says what is wrong with it.
		return nil, nil
	}
	if v, ok := c.(terms.Variable); ok && v.Name == answerVar {
		return nil, nil // the scheme concludes its answer variable
	}
	fixed, err := unifier(scheme, c, stmtID)
	if err == nil && fixed[answerVar] != "" {
		if err := agrees(scheme, stmtID, fixed, given); err != nil {
			return nil, err
		}
		return fixed, nil
	}
	if foldsInto(c, answerVar) {
		return nil, nil // the statement has another form: it is the answer variable's value
	}
	if err == nil {
		err = fmt.Errorf("its conclusion %s does not bind %s", scheme.Conclusions[0], answerVar)
	}
	return nil, err
}

// Keeps returns the values (terms) that the argument argID gave its scheme's
// variables vars (its recorded parameters), for a move whose argument keeps
// them: an analogy at the conclusion of an analogy keeps its target case,
// C2 (nascq's S9, keepCase). It fails if a value the mover gave (given)
// differs from one of them, as it is, as an atom (SanitizeBinding) or as the
// formula it reads as, as Fits fails for a value a statement fixes. A
// variable the argument records no value for is left out: an argument not
// made by instantiating a scheme records none.
func (a *Adapter) Keeps(argID string, vars []string, given map[string]string) (map[string]string, error) {
	a.mu.Lock()
	defer a.mu.Unlock()
	b := argumentBindings(a.Graph.Arguments[argID])
	out := map[string]string{}
	for _, v := range vars {
		f, ok := b[v]
		if !ok {
			continue
		}
		if g := strings.TrimSpace(given[v]); g != "" && !sameStatement(g, f) {
			return nil, fmt.Errorf("%s's %s is %s, not %q", argID, v, f, g)
		}
		out[v] = f
	}
	return out, nil
}

// conclusionOf returns the scheme schemeID and its one conclusion, as a term.
//
// IMPORTANT: Caller must hold a.mu.
func (a *Adapter) conclusionOf(schemeID string) (*caes.Scheme, terms.Term, error) {
	scheme := a.schemeMap[schemeID]
	if scheme == nil {
		return nil, nil, fmt.Errorf("scheme %q is not in the theory", schemeID)
	}
	if len(scheme.Conclusions) != 1 {
		return nil, nil, fmt.Errorf("scheme %s has %d conclusions", schemeID, len(scheme.Conclusions))
	}
	// Read with the negation identity, as the statement it is unified with
	// is keyed (change 6 (b), B2: ¬X inside a term is not(X)).
	c, ok := terms.ReadFormula(scheme.Conclusions[0])
	if !ok {
		return nil, nil, fmt.Errorf("the conclusion %q of scheme %s does not parse", scheme.Conclusions[0], schemeID)
	}
	return scheme, c, nil
}

// unifier returns the values (terms) that the scheme's variables in its
// conclusion c take when c unifies with the statement stmtID, or why they
// do not unify. A value inside the statement writes a negation not(X), as
// the board keys it there.
func unifier(scheme *caes.Scheme, c terms.Term, stmtID string) (map[string]string, error) {
	s, ok := terms.ReadFormula(stmtID)
	if !ok {
		return nil, fmt.Errorf("%s is not a formula", stmtID)
	}
	env, ok := terms.Unify(c, s, nil)
	if !ok {
		return nil, fmt.Errorf("its conclusion has the form %s", scheme.Conclusions[0])
	}
	fixed := map[string]string{}
	for _, v := range scheme.Variables {
		t := terms.Substitute(terms.NewVariable(v), env)
		if tv, isVar := t.(terms.Variable); isVar && tv.Name == v {
			continue // not in the conclusion
		}
		fixed[v] = t.String()
	}
	return fixed, nil
}

// agrees checks the values a mover gave (given) against the ones concluding
// the statement stmtID fixes, as they are, as atoms (SanitizeBinding) or as
// the formulas they read as (sameStatement: a statement variable's value
// written "¬ p" names ¬p, D181), in the order of the scheme's variables.
func agrees(scheme *caes.Scheme, stmtID string, fixed, given map[string]string) error {
	for _, v := range scheme.Variables {
		f, ok := fixed[v]
		if !ok {
			continue
		}
		if g := strings.TrimSpace(given[v]); g != "" && !sameStatement(g, f) {
			return fmt.Errorf("concluding %s makes %s %s, not %q (leave %s out: the statement fixes it)",
				stmtID, v, f, g, v)
		}
	}
	return nil
}

// foldsInto reports whether an answer of a scheme whose conclusion is c,
// answerVar its answer variable, can conclude a statement of another form,
// the variable bound to the whole statement: c is a one-place predicate of
// the variable that is not a negation (true_in_situation(B)). It is the
// shape answerForm admits, besides the variable itself, and the game's lint
// requires of an answer variable's conclusion.
func foldsInto(c terms.Term, answerVar string) bool {
	cc, ok := c.(terms.Compound)
	if !ok || len(cc.Args) != 1 || IsNegationFunctor(cc.Functor) {
		return false
	}
	v, ok := cc.Args[0].(terms.Variable)
	return ok && v.Name == answerVar
}

// StatementUse says whether the statement stmtID is in the graph, whether it
// is a premise of some argument, whether a move's argument (not a
// presumption, an exception or a question) concludes it, and what an
// argument against it concludes (see oppositeOf).
func (a *Adapter) StatementUse(stmtID string) (exists, premise, concluded bool, opposite string) {
	a.mu.Lock()
	defer a.mu.Unlock()
	s := a.Graph.Statements[stmtID]
	if s == nil {
		return false, false, false, ""
	}
	for _, arg := range a.Graph.Arguments {
		if hasPremise(arg, s) {
			premise = true
			break
		}
	}
	for _, arg := range s.Args {
		if r := ArgumentRole(arg); r == RoleMain || r == "" {
			concluded = true
			break
		}
	}
	return true, premise, concluded, oppositeOf(s)
}

// oppositeOf returns the statement that an argument against s concludes,
// without creating it (opposingPosition does, when the move is played): the
// other position of its issue, or ¬s (s for ¬s). It returns "" for one of
// more than two positions of an issue.
func oppositeOf(s *caes.Statement) string {
	if is := s.Issue; is != nil {
		if len(is.Positions) != 2 {
			return ""
		}
		if is.Positions[0] == s {
			return is.Positions[1].Id
		}
		return is.Positions[0].Id
	}
	if rest := strings.TrimPrefix(s.Id, "¬"); rest != s.Id {
		return rest
	}
	return "¬" + s.Id
}

// joinOpposites makes a statement and its negation the two positions of one
// issue when an argument concludes the negation ¬p, or concludes p while ¬p
// exists: otherwise both could be In, as nothing would weigh one against the
// other (a scheme such as negative consequences concludes
// ¬should_be_performed(A) directly). The issue's proof standard is PE; the
// claim's is set by MakeIssue.
//
// IMPORTANT: Caller must hold a.mu.
func (a *Adapter) joinOpposites(s *caes.Statement) error {
	if s == nil || s.Issue != nil || s.IsUndercutter {
		return nil
	}
	if !strings.HasPrefix(s.Id, "¬") {
		if _, exists := a.Graph.Statements["¬"+s.Id]; !exists {
			return nil
		}
	}
	_, err := a.opposingPosition(s, caes.PE)
	return err
}
