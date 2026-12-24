package server

import (
	"fmt"
	"regexp"
	"strings"

	"github.com/yourorg/wag/internal/nascq"

	"github.com/carneades/carneades-4/src/engine/terms"
)

// What a request may carry (the review of 13 December 2026, findings ADV-1
// and ADV-3). The board renders every statement on every read, with the
// server's lock held, so the size of one statement is everyone's waiting
// time:
//   - a term nested a few thousand levels deep (a few kilobytes) took
//     seconds to minutes to render, each level writing out the whole term
//     below it: 800 levels a second, 1,600 six seconds, 4,000 a hundred;
//     100,000 never returned. A claim, a move's asserted statement (a pasted
//     reply's too, and a remote seat's) and a loaded export could carry one;
//   - a 5 MB binding was accepted and came back as a 204 MB state, a 99 MB
//     prompt and a 246 MB export, on every poll.
//
// The limits are far above anything a player writes (a Kialo claim has at
// most 500 characters) and are checked where text enters: a new game's
// claim, a move, a reply, a preview and a loaded export.
const (
	maxStatementChars = 8000  // a claim, a scheme part, a statement, a declared name
	maxTextChars      = 32000 // a move's own words
	maxEvidenceItems  = 64    // sources and binding references of one move
	maxNesting        = 32    // parentheses within one statement
	maxParts          = 64    // scheme parts and declarations of one move
)

// nesting is how deep a text's parentheses go.
func nesting(s string) int {
	depth, most := 0, 0
	for _, r := range s {
		switch r {
		case '(':
			depth++
			if depth > most {
				most = depth
			}
		case ')':
			if depth > 0 {
				depth--
			}
		}
	}
	return most
}

// checkStatement refuses a statement, a scheme part or a name that is too
// long or too deeply nested; what names it in the message.
func checkStatement(what, s string) error {
	if n := len([]rune(s)); n > maxStatementChars {
		return fmt.Errorf("%s has %d characters: at most %d", what, n, maxStatementChars)
	}
	if d := nesting(s); d > maxNesting {
		return fmt.Errorf("%s is nested %d parentheses deep: at most %d", what, d, maxNesting)
	}
	return nil
}

// checkAction refuses a move one of whose texts is too large (above).
func checkAction(a nascq.ProposedAction) error {
	for _, f := range []struct{ what, s string }{
		{"the move's type", a.Type}, {"attack_type", a.AttackType}, {"target_arg_id", a.TargetArgID},
		{"target_premise_id", a.TargetPremiseID}, {"scheme_id", a.SchemeID}, {"answers_cq_id", a.AnswersCQID},
		{"target_stmt_id", a.TargetStmtID}, {"the statement", a.Statement}, {"polarity", a.Polarity},
		{"comparison", a.Comparison}, {"ground", a.Ground}, {"binding_id", a.BindingID}, {"revision", a.Revision},
	} {
		if err := checkStatement(f.what, f.s); err != nil {
			return err
		}
	}
	if n := len([]rune(a.Text)); n > maxTextChars {
		return fmt.Errorf("the move's text has %d characters: at most %d", n, maxTextChars)
	}
	if len(a.VariableBindings) > maxParts {
		return fmt.Errorf("the move has %d parts: at most %d", len(a.VariableBindings), maxParts)
	}
	for k, v := range a.VariableBindings {
		if err := checkStatement("the part's name", k); err != nil {
			return err
		}
		if err := checkStatement("the part "+k, v); err != nil {
			return err
		}
	}
	if len(a.Evidence) > maxEvidenceItems || len(a.EvidenceRefs) > maxEvidenceItems {
		return fmt.Errorf("the move cites %d sources and %d bindings: at most %d of each", len(a.Evidence), len(a.EvidenceRefs), maxEvidenceItems)
	}
	for _, e := range a.Evidence {
		if err := checkStatement("a source", e); err != nil {
			return err
		}
	}
	for _, e := range a.EvidenceRefs {
		if err := checkStatement("a binding reference", e); err != nil {
			return err
		}
	}
	if len(a.Declare) > maxParts {
		return fmt.Errorf("the move declares %d actions: at most %d", len(a.Declare), maxParts)
	}
	for _, d := range a.Declare {
		if len(d.Aliases) > maxParts {
			return fmt.Errorf("the action %s has %d aliases: at most %d", d.ID, len(d.Aliases), maxParts)
		}
		for _, s := range append([]string{d.ID, d.Actor}, d.Aliases...) {
			if err := checkStatement("a declared name", s); err != nil {
				return err
			}
		}
	}
	if o := a.Offer; o != nil {
		for _, f := range []struct{ what, s string }{
			{"the offer's claim", o.ClaimID}, {"the offer's argument", o.ArgumentID}, {"the offer's kind", o.Kind},
			{"the offer's statement", o.Statement}, {"the offer's role", o.Role},
		} {
			if err := checkStatement(f.what, f.s); err != nil {
				return err
			}
		}
		if n := len([]rune(o.Interpretation)) + len([]rune(o.Warrant)); n > maxTextChars {
			return fmt.Errorf("the offer's interpretation and warrant have %d characters: at most %d", n, maxTextChars)
		}
	}
	return nil
}

// formulaStart: a text that starts as a formula does, a name and an opening
// parenthesis with nothing between ("causes(", "¬should_be_performed(").
var formulaStart = regexp.MustCompile(`^[¬\s]*[A-Za-z_][A-Za-z0-9_]*\(`)

// looksLikeFormula: the claim starts as a formula does and ends as one, or
// its parentheses do not match; "Should(n't) we tax meat?" is a sentence.
func looksLikeFormula(claim string) bool {
	if !formulaStart.MatchString(claim) {
		return false
	}
	c := strings.TrimSpace(claim)
	return strings.HasSuffix(c, ")") || strings.HasSuffix(c, ",") || strings.HasSuffix(c, "(") || strings.Count(c, "(") != strings.Count(c, ")")
}

// checkNewClaim refuses, for a new game, a claim that is too large, and two
// claims that read as one thing on the board and are another to the game
// (findings B4 and B5):
//   - a formula that does not read (an unclosed parenthesis): it became a
//     statement of free text, with no warning, which no scheme could argue
//     for;
//   - a claim written not(p): it is asked for in the spelling the board keys
//     it by, ¬p (for ¬not(p) and not(not(p)), p). Since D185 the engine
//     reads not(...) as ¬, but the game reads a claim as it is written to
//     find the action a recommendation names (canonicalClaim, D063's
//     CheckClaim, the action withClaim declares), and finds it only in the
//     spelling ¬should_be_performed(...). Until the review of 24 December
//     2026 (CODE-4) the refusal said not(p) was a statement of its own,
//     which D185 had made untrue, and advised ¬ of the term inside: ¬p for
//     ¬not(p), whose key is p, the opposite claim.
//
// A game loaded from an export is not checked for these two: it is replayed
// as it was played.
func checkNewClaim(claim string) error {
	if err := checkStatement("the claim", claim); err != nil {
		return err
	}
	if !looksLikeFormula(claim) {
		return nil // a sentence
	}
	t, ok := terms.ReadString(strings.TrimLeft(claim, "¬ \t"))
	if !ok {
		return fmt.Errorf("the claim %q starts as a formula but does not read as one (a parenthesis left open, words with spaces between them, or text after the last parenthesis?): "+
			"write it as predicate(part, ...), each part a name without spaces, such as causes(heavy_use, anxiety), or as a plain sentence", claim)
	}
	if c, isCompound := t.(terms.Compound); isCompound && c.Functor == "not" && len(c.Args) == 1 {
		key := claim
		if k, ok := terms.ReadFormula(claim); ok {
			key = k.String()
		}
		return fmt.Errorf("write the claim as %s, the statement the board keys it by: the engine reads not(...) as the negation ¬ (D185), "+
			"but the game reads the claim as it is written, and finds the action of a recommendation only when its negation is written ¬", key)
	}
	return nil
}

// checkNames refuses a new game whose title or a seat's name is too long:
// both are on every page and in every prompt.
func checkNames(req NewGameRequest) error {
	if n := len([]rune(req.Title)); n > 500 {
		return fmt.Errorf("the title has %d characters: at most 500", n)
	}
	if len(req.Seats) > 16 {
		return fmt.Errorf("%d seats: at most 16", len(req.Seats))
	}
	for _, s := range req.Seats {
		if n := len([]rune(s.Name)); n > 100 {
			return fmt.Errorf("a seat's name has %d characters: at most 100", n)
		}
	}
	return nil
}

// checkExport refuses an export one of whose texts is too large for the
// board (above): a file from elsewhere is read like any other input. Its
// claim is not checked for form: the game is replayed as it was played.
func checkExport(e *Export) error {
	if e.Request != nil {
		if err := checkStatement("the export's claim", e.Request.Claim); err != nil {
			return err
		}
		if err := checkNames(*e.Request); err != nil {
			return err
		}
	}
	for i, m := range e.History {
		if err := checkAction(m.Action); err != nil {
			return fmt.Errorf("move %d of the export: %v", i+1, err)
		}
	}
	return nil
}
