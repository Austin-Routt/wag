package carneades

import (
	"fmt"
	"strings"
	"time"

	caes "github.com/carneades/carneades-4/src/engine/caes"
	"github.com/carneades/carneades-4/src/engine/terms"

	"github.com/yourorg/wag/internal/language"
)

// The moves about statements (docs/game-rules.md §10): a bare assertion, a
// challenge of one ("why"), and a concession. They need no scheme: an
// assertion is a statement put on the board that holds until it is
// questioned (Walton and Krabbe 1995, pp. 137 and 186; Prakken 2008, ms. p. 7;
// Gordon, Prakken and Walton 2007, pp. 15-16 and 19).

// AssertionSchemeID is the scheme ID of an assertion's argument, the link
// from an asserted statement to the statement or argument it is for or
// against. It maps to no NASCQ scheme, so no critical question applies to it.
const AssertionSchemeID = "wag_assertion"

// AssertionKey marks an assertion's argument (Metadata[AssertionKey] = true).
const AssertionKey = "assertion"

// QuestionedStatementKey names, on a question argument that asks why of an
// asserted statement (QuestionAssertion), the statement it questions.
const QuestionedStatementKey = "statement"

// IsAssertion reports whether the argument is an assertion's argument.
func IsAssertion(arg *caes.Argument) bool {
	if arg == nil || arg.Metadata == nil {
		return false
	}
	b, _ := arg.Metadata[AssertionKey].(bool)
	return b
}

// Asserted is what an assertion put on the board: the statement asserted,
// the presumption that makes it hold until questioned, and the argument that
// links it to its target ("" for an assertion with no target, or of its
// target itself or of the target's opposite, which link to it by an issue).
type Asserted struct {
	Stmt, Presumption, Arg string
}

// AssertedStatementID returns the statement an assertion's text states,
// without creating it: a ground formula, as the engine keys it; any other
// text, free text, as Other's (FreeStatementID).
func (a *Adapter) AssertedStatementID(text string) string {
	a.mu.Lock()
	defer a.mu.Unlock()
	if t := strings.TrimSpace(text); !onlyNegations(t) {
		if term, ok := terms.ReadFormula(t); ok && terms.Ground(term, nil) {
			return term.String()
		}
	}
	return a.freeStatementID(text)
}

// assertedStatement returns, creating it, the statement an assertion's text
// states (AssertedStatementID).
//
// IMPORTANT: Caller must hold a.mu.
func (a *Adapter) assertedStatement(text string) (*caes.Statement, error) {
	t := strings.TrimSpace(text)
	if t == "" || language.NamesNothing(t) {
		return nil, fmt.Errorf("the statement %q names nothing (no letter or digit)", text)
	}
	if !onlyNegations(t) {
		if term, ok := terms.ReadFormula(t); ok && terms.Ground(term, nil) {
			return a.findOrCreateStatement(t), nil
		}
	}
	return a.freeStatement(t), nil
}

// Assert puts a statement on the board as owner's assertion: it holds until
// it is questioned, by owner's presumption (as a move's premise holds). With
// a target statement, it is for or against it (against: it concludes the
// target's opposing position, as an attack does), by an assertion's
// argument from the asserted statement, weighed as a presumption (weight):
// a bare assertion is the weakest reason. Asserting the target itself (for)
// or its opposite (against) adds no argument: the asserted statement is a
// position of the target's issue. With a target argument, it is against the
// argument's inference (its argument concludes the argument's undercutter,
// weighed as a presumption, as a question at the inference is) or for it (the
// undercutter's opposing position, weighed as nothing: an inference holds
// unless it is questioned or undercut, and a bare assertion answers no
// question, Prakken 2008, ms. p. 7, so an assertion for an inference changes
// no label). An assertion for an inference weighs nothing however it names
// it: against the undercutter as a target statement, or for the undercutter's
// opposite, it concludes what the assertion for the argument does. It returns
// what it put on the board.
func (a *Adapter) Assert(owner, text, targetStmt, targetArg string, against bool, weight float64) (Asserted, error) {
	a.mu.Lock()
	defer a.mu.Unlock()
	var out Asserted
	if targetStmt != "" && targetArg != "" {
		return out, fmt.Errorf("an assertion is for or against a statement or an argument, not both")
	}
	s, err := a.assertedStatement(text)
	if err != nil {
		return out, err
	}
	if s.IsUndercutter || UndercutterStatement(s.Id) {
		return out, fmt.Errorf("%s is the engine's statement that an argument is undercut: assert against the argument instead", s.Id)
	}
	var concl *caes.Statement
	argWeight := weight
	switch {
	case targetStmt != "":
		t := a.Graph.Statements[targetStmt]
		if t == nil {
			return out, fmt.Errorf("statement %q is not on the board", targetStmt)
		}
		opp := oppositeOf(t)
		switch {
		case s == t && against:
			return out, fmt.Errorf("an assertion against %s states another statement than it", t.Id)
		case s == t: // the target itself: a position of its own
		case s.Id == opp && !against:
			return out, fmt.Errorf("an assertion for %s states another statement than its opposite, %s", t.Id, s.Id)
		case s.Id == opp: // the target's opposite: the other position of its issue
			if _, err := a.opposingPosition(t, caes.PE); err != nil {
				return out, err
			}
		case against:
			if concl, err = a.opposingPosition(t, caes.PE); err != nil {
				return out, err
			}
		default:
			concl = t
		}
	case targetArg != "":
		ta := a.Graph.Arguments[targetArg]
		if ta == nil || ta.Conclusion == nil || !IsAttackable(ta) {
			return out, fmt.Errorf("%q is no argument a move put on the board", targetArg)
		}
		u := a.ensureUndercutter(ta)
		if against {
			concl = u
		} else if concl, err = a.opposingPosition(u, caes.PE); err != nil {
			return out, err
		}
	}
	// For an inference, by any of the three routes (the review of 24 December
	// 2026, its E2: against the undercutter, or for its opposite, the argument
	// weighed as a presumption, tied a question at the inference or a why's
	// question, and put the argument, or the statement asked why of, back in
	// force with the question open): a commitment, which outweighs nothing.
	if concl != nil && a.opposesUndercutter(concl) {
		argWeight = 0
	}
	if err := a.joinOpposites(s); err != nil {
		return out, err
	}
	out.Stmt = s.Id
	out.Presumption = a.addPresumption(owner, s, weight)
	if concl != nil {
		id := a.nextArgID()
		arg := &caes.Argument{
			Id:         id,
			Metadata:   caes.Metadata{"owner": owner, RoleKey: RoleMain, AssertionKey: true, "created_at": time.Now().UTC().Format(time.RFC3339)},
			Scheme:     &caes.Scheme{Id: AssertionSchemeID, Weight: caes.ConstantWeighingFunction(argWeight)},
			Premises:   []caes.Premise{{Stmt: s}},
			Conclusion: concl,
		}
		a.Graph.Arguments[id] = arg
		concl.Args = append(concl.Args, arg)
		out.Arg = id
	}
	return out, nil
}

// opposesUndercutter reports whether the statement is the opposing position of
// an undercutter, which an argument for an inference concludes.
//
// IMPORTANT: Caller must hold a.mu.
func (a *Adapter) opposesUndercutter(s *caes.Statement) bool {
	o := a.Graph.Statements[oppositeOf(s)]
	return o != nil && o.IsUndercutter
}

// QuestionAssertion asks why of an asserted statement (a challenge: doubt,
// not a counter-claim): a question argument, owned by asker, for the
// undercutter that the statement's bare reasons share: its asserters'
// presumptions, and the assertions' arguments that conclude it, which weigh
// as presumptions (supports). Once questioned, the statement holds only by
// an argument for it: its bare reasons are out of force, and an argument for
// it decides, as any argument does. A bare reason already questioned, or
// already undercut by an attack, is left as it is; one made after the
// question is not questioned until a why questions it. Other presumptions of
// the statement (a move's premise) are not questioned. It returns the
// question argument's ID.
func (a *Adapter) QuestionAssertion(asker, stmtID string, supports []string, weight float64) (string, error) {
	a.mu.Lock()
	defer a.mu.Unlock()
	s := a.Graph.Statements[stmtID]
	if s == nil {
		return "", fmt.Errorf("statement %q is not on the board", stmtID)
	}
	var u *caes.Statement
	for _, pid := range supports {
		p := a.Graph.Arguments[pid]
		if p == nil || p.Conclusion != s || ArgumentRole(p) != RolePresumption && !IsAssertion(p) {
			return "", fmt.Errorf("%s is no presumption of %s, nor an assertion's argument for it", pid, stmtID)
		}
		if p.Undercutter != nil {
			continue // questioned already, or undercut by an attack
		}
		if u == nil {
			u = a.ensureUndercutter(p)
		}
		p.Undercutter = u
	}
	if u == nil {
		return "", fmt.Errorf("%s is questioned already: nothing that holds it by assertion is left", stmtID)
	}
	id := a.nextArgID()
	arg := &caes.Argument{
		Id: id,
		Metadata: caes.Metadata{"owner": asker, RoleKey: RoleQuestion, QuestionedStatementKey: s.Id,
			"created_at": time.Now().UTC().Format(time.RFC3339)},
		Scheme:     &caes.Scheme{Id: QuestionSchemeID, Weight: caes.ConstantWeighingFunction(weight)},
		Conclusion: u,
	}
	a.Graph.Arguments[id] = arg
	u.Args = append(u.Args, arg)
	return id, nil
}

// RevealedRole is the role of a premise revealed in an argument (Reveal).
const RevealedRole = "assumption"

// Reveal adds a premise to an argument on the board: a condition its
// inference presupposes, which a later move states (a hidden premise
// revealed, Gordon and Walton 2006, pp. 5 and 8). It is an assumption of the
// argument (Gordon, Prakken and Walton 2007, p. 7), presumed by the player
// who reveals it (presumer), who carries its burden: it holds until it is
// questioned, and the argument is in force only while it holds; it can then
// be questioned, backed or attacked as any premise. The statement is read as
// an assertion's (AssertedStatementID); the argument is one a move made. The
// statement is refused where, as a premise, it would put the argument out of
// force for good: its conclusion or the conclusion's opposite; a premise or
// an exception it has, or the opposite of one (a statement and its
// complement may be assumed at the same time only as premises of different
// arguments, Gordon, Prakken and Walton 2007, p. 19, n. 11; an exception's
// opposite, presumed, would make the critic's exception the owner's to
// disprove); and a statement that is
// rejected, its opposite accepted (accepting a statement rejects its
// complement, Gordon, Prakken and Walton 2007, p. 16). It returns the
// statement's ID and the presumption's.
func (a *Adapter) Reveal(argID, text, presumer string, weight float64) (string, string, error) {
	a.mu.Lock()
	defer a.mu.Unlock()
	arg := a.Graph.Arguments[argID]
	if arg == nil || arg.Conclusion == nil || ArgumentRole(arg) != RoleMain {
		return "", "", fmt.Errorf("%q is no argument a move put on the board", argID)
	}
	s, err := a.assertedStatement(text)
	if err != nil {
		return "", "", err
	}
	opp := oppositeOf(s)
	switch {
	case s.IsUndercutter || UndercutterStatement(s.Id):
		return "", "", fmt.Errorf("%s is the engine's statement that an argument is undercut", s.Id)
	case s == arg.Conclusion || s.Id == oppositeOf(arg.Conclusion):
		return "", "", fmt.Errorf("%s is the conclusion of %s, or its opposite: no premise of it", s.Id, argID)
	case hasPremise(arg, s):
		return "", "", fmt.Errorf("%s is a premise of %s already", s.Id, argID)
	}
	for _, p := range arg.Premises {
		if p.Stmt != nil && opp != "" && p.Stmt.Id == opp {
			return "", "", fmt.Errorf("%s is the opposite of %s, a premise of %s: a statement and its complement are assumed at once only "+
				"as premises of different arguments (Gordon, Prakken and Walton 2007, p. 19, n. 11), so %s would never be in force again",
				s.Id, opp, argID, argID)
		}
	}
	if u := arg.Undercutter; u != nil {
		for _, x := range u.Args {
			if ArgumentRole(x) != RoleException || len(x.Premises) != 1 {
				continue
			}
			switch e := x.Premises[0].Stmt; {
			case e == s:
				return "", "", fmt.Errorf("%s is an exception of %s: it is argued, not presumed", s.Id, argID)
			case opp != "" && e.Id == opp:
				return "", "", fmt.Errorf("%s is the opposite of %s, an exception of %s: presumed, it would make the exception, which its critic argues, "+
					"the owner's to disprove (Gordon, Prakken and Walton 2007, p. 19)", s.Id, opp, argID)
			}
		}
	}
	if o := a.Graph.Statements[opp]; opp != "" && o != nil && a.assumed(o) {
		return "", "", fmt.Errorf("%s is rejected: its opposite %s is accepted (accepting a statement rejects its complement, Gordon, Prakken "+
			"and Walton 2007, p. 16), so %s would never be in force again", s.Id, opp, argID)
	}
	if err := a.joinOpposites(s); err != nil {
		return "", "", err
	}
	arg.Premises = append(arg.Premises, caes.Premise{Stmt: s, Role: RevealedRole})
	if sc := arg.Scheme; sc != nil && len(sc.Premises)+len(sc.Assumptions)+len(sc.Conclusions) > 0 {
		// An instance of a scheme is checked against its scheme's premises and
		// assumptions (the engine's validation): the argument's own copy of
		// its scheme takes the revealed premise as an assumption of its own, a
		// ground one. A scheme with no pattern (Other's, an assertion's) has
		// nothing to check.
		c := *sc
		c.Assumptions = append(append([]string(nil), sc.Assumptions...), s.Id)
		arg.Scheme = &c
	}
	return s.Id, a.addPresumption(presumer, s, weight), nil
}
