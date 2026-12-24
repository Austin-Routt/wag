package carneades

import (
	"crypto/sha1"
	"encoding/hex"
	"fmt"
	"strings"
	"time"

	caes "github.com/carneades/carneades-4/src/engine/caes"
	"github.com/carneades/carneades-4/src/engine/terms"

	"github.com/yourorg/wag/internal/language"
)

// FreeSchemeID is the scheme ID of arguments of the user-defined scheme
// ("Other"), whose premises and conclusion are free text.
const FreeSchemeID = "other"

// FreeStatementID is the ID a free-text statement gets: the text itself if
// it already is the ID of a statement of the graph (so players can reuse a
// statement on the board), or the ID of the statement it names with its
// negations written otherwise (BoardKey: implies(a,¬b) for the board's
// implies(a,not(b)), change 6 (b), B2), else a hash of the text, lowercased
// with its spaces collapsed and a final period dropped, so that the same
// sentence written twice is one statement. Free text is never made a term:
// a capitalized word would be a Prolog variable.
func (a *Adapter) FreeStatementID(text string) string {
	a.mu.Lock()
	defer a.mu.Unlock()
	return a.freeStatementID(text)
}

func (a *Adapter) freeStatementID(text string) string {
	t := strings.TrimSpace(text)
	if k := a.boardKey(t); k != "" {
		return k
	}
	h := sha1.Sum([]byte(NormalText(t)))
	return "text_" + hex.EncodeToString(h[:8])
}

// NormalText is text as free-text statements compare it: lowercased, its
// spaces collapsed, a final period dropped.
func NormalText(text string) string {
	return strings.TrimSuffix(strings.ToLower(strings.Join(strings.Fields(text), " ")), ".")
}

// freeStatement returns the statement for a piece of free text, creating it
// with the text as its display text.
//
// IMPORTANT: Caller must hold a.mu.
func (a *Adapter) freeStatement(text string) *caes.Statement {
	id := a.freeStatementID(text)
	if s, ok := a.Graph.Statements[id]; ok {
		return s
	}
	s := &caes.Statement{Id: id, Text: strings.TrimSpace(text), Metadata: caes.NewMetadata()}
	a.Graph.Statements[id] = s
	return s
}

// AddFreeArgument adds an argument of the user-defined scheme: premises and
// conclusion in free text (or IDs of statements already on the board),
// owned by owner, with a constant weight. It returns the argument's ID.
func (a *Adapter) AddFreeArgument(owner string, premises []string, conclusion string, weight float64) ([]string, error) {
	a.mu.Lock()
	defer a.mu.Unlock()
	if strings.TrimSpace(conclusion) == "" {
		return nil, fmt.Errorf("empty conclusion")
	}
	if err := namesSomething(premises, conclusion); err != nil {
		return nil, err
	}
	return a.addFreeArgument(owner, premises, a.freeStatement(conclusion), weight)
}

// namesSomething refuses a move's free text that names nothing (no letter
// or digit): a statement "?" says nothing (S2 refuses it first). A blank
// premise is left out, as addFreeArgument leaves it. A Kialo discussion's
// claims are taken as they are (AddFreeArgumentOn).
func namesSomething(premises []string, conclusion string) error {
	for _, p := range append([]string{conclusion}, premises...) {
		if strings.TrimSpace(p) != "" && language.NamesNothing(p) {
			return fmt.Errorf("the statement %q names nothing (no letter or digit)", p)
		}
	}
	return nil
}

// IMPORTANT: Caller must hold a.mu.
func (a *Adapter) addFreeArgument(owner string, premises []string, conclusion *caes.Statement, weight float64) ([]string, error) {
	var ps []caes.Premise
	for _, p := range premises {
		if strings.TrimSpace(p) == "" {
			continue
		}
		s := a.freeStatement(p)
		if s == conclusion {
			return nil, fmt.Errorf("the premise %q is the conclusion itself", p)
		}
		ps = append(ps, caes.Premise{Stmt: s})
	}
	if len(ps) == 0 {
		return nil, fmt.Errorf("an argument needs at least one premise")
	}
	id := a.nextArgID()
	arg := &caes.Argument{
		Id:         id,
		Metadata:   caes.Metadata{"owner": owner, RoleKey: RoleMain, "created_at": time.Now().UTC().Format(time.RFC3339)},
		Scheme:     &caes.Scheme{Id: FreeSchemeID, Weight: caes.ConstantWeighingFunction(weight)},
		Premises:   ps,
		Conclusion: conclusion,
	}
	a.Graph.Arguments[id] = arg
	conclusion.Args = append(conclusion.Args, arg)
	return []string{id}, nil
}

// SetArgumentMeta records a value in an argument's metadata (for example the
// player's own wording of it, or the sources they cite).
func (a *Adapter) SetArgumentMeta(argID, key string, value interface{}) {
	a.mu.Lock()
	defer a.mu.Unlock()
	if arg := a.Graph.Arguments[argID]; arg != nil {
		if arg.Metadata == nil {
			arg.Metadata = caes.NewMetadata()
		}
		arg.Metadata[key] = value
	}
}

// Statement decisions: the dialectical status a moderator (an audience, a
// judge) gives a statement, after Gordon and Walton (2006): an accepted
// statement holds and a rejected one does not, whatever is argued; an
// undecided one is left to the arguments.
const (
	DecisionAccepted  = "accepted"
	DecisionRejected  = "rejected"
	DecisionUndecided = "undecided"
)

// Decide sets the moderator's decision on a statement. Accepting assumes it
// (Carneades labels an assumption In, and the other positions of its issue
// Out). Rejecting makes it an issue with its opposing position and assumes
// that position, so the statement is Out. Undecided withdraws both. It
// returns the statement's ID.
func (a *Adapter) Decide(stmtID, decision string) (string, error) {
	a.mu.Lock()
	defer a.mu.Unlock()
	// Refused moderator input must not withdraw an existing decision.
	switch decision {
	case DecisionAccepted, DecisionRejected, DecisionUndecided:
	default:
		return "", fmt.Errorf("unknown decision %q (accepted, rejected, undecided)", decision)
	}
	// The statement the moderator names, however its negations are written
	// (BoardKey; change 6 (b), B2).
	var s *caes.Statement
	if k := a.boardKey(stmtID); k != "" {
		s = a.Graph.Statements[k]
	}
	if s == nil {
		return "", fmt.Errorf("statement %q not found", stmtID)
	}
	var opp *caes.Statement
	if s.Issue != nil && len(s.Issue.Positions) == 2 {
		opp = s.Issue.Positions[0]
		if opp == s {
			opp = s.Issue.Positions[1]
		}
	}
	// Resolving an opposite can fail (for example, an issue with three
	// positions). Do it before changing the assumptions or their origins.
	if decision == DecisionRejected && opp == nil {
		var err error
		if opp, err = a.opposingPosition(s, caes.PE); err != nil {
			return "", err
		}
	}
	a.unassume(s)
	if opp != nil {
		a.unassume(opp)
	}
	switch decision {
	case DecisionAccepted:
		a.Graph.AddAssumption(terms.Normalize(s.Id))
	case DecisionRejected:
		a.Graph.AddAssumption(terms.Normalize(opp.Id))
	case DecisionUndecided:
	}
	return s.Id, nil
}

// Decision returns the moderator's decision on a statement: accepted if it
// is assumed, rejected if its opposing position is, else undecided.
func (a *Adapter) Decision(stmtID string) string {
	a.mu.Lock()
	defer a.mu.Unlock()
	s := a.Graph.Statements[stmtID]
	if s == nil {
		return DecisionUndecided
	}
	if a.assumed(s) {
		return DecisionAccepted
	}
	if s.Issue != nil {
		for _, p := range s.Issue.Positions {
			if p != s && a.assumed(p) {
				return DecisionRejected
			}
		}
	}
	return DecisionUndecided
}

// IMPORTANT: Caller must hold a.mu.
func (a *Adapter) assumed(s *caes.Statement) bool {
	id := terms.Normalize(s.Id)
	for _, x := range a.Graph.Assumptions {
		if terms.Normalize(x) == id {
			return true
		}
	}
	return false
}

// IMPORTANT: Caller must hold a.mu.
func (a *Adapter) unassume(s *caes.Statement) {
	id := terms.Normalize(s.Id)
	kept := a.Graph.Assumptions[:0]
	for _, x := range a.Graph.Assumptions {
		if terms.Normalize(x) != id {
			kept = append(kept, x)
		}
	}
	a.Graph.Assumptions = kept
	a.forgetRetractedDefaults([]string{id})
}

// AddFreeArgumentOn adds an argument of the user-defined scheme for the
// statement stmtID or, if against, for its opposing position (a rebuttal),
// with premises in free text (or IDs of statements on the board). It returns
// the argument's ID.
func (a *Adapter) AddFreeArgumentOn(owner string, premises []string, stmtID string, against bool, weight float64) ([]string, error) {
	a.mu.Lock()
	defer a.mu.Unlock()
	s := a.Graph.Statements[stmtID]
	if s == nil {
		return nil, fmt.Errorf("statement %q not found", stmtID)
	}
	if against {
		var err error
		if s, err = a.opposingPosition(s, caes.PE); err != nil {
			return nil, err
		}
	}
	return a.addFreeArgument(owner, premises, s, weight)
}

// ClaimPrefix starts the ID of an imported claim's statement (see
// AddClaimStatement).
const ClaimPrefix = "claim_"

// ClaimStatementID is the ID of the statement of the imported claim with
// the given ID (a Kialo claim ID such as "13292.7" gives "claim_13292_7").
func ClaimStatementID(claimID string) string {
	return ClaimPrefix + strings.Map(func(r rune) rune {
		if r < 128 && (r >= 'a' && r <= 'z' || r >= 'A' && r <= 'Z' || r >= '0' && r <= '9') {
			return r
		}
		return '_'
	}, claimID)
}

// AddClaimStatement returns the ID of the statement of an imported claim,
// creating it with the claim's text and the claim's ID in its metadata
// (key "claim"). A claim is keyed by its ID, not by its words: two claims
// that say the same thing in different places stay two statements, unlike
// free text, which is one statement per wording (FreeStatementID).
func (a *Adapter) AddClaimStatement(claimID, text string) string {
	a.mu.Lock()
	defer a.mu.Unlock()
	id := ClaimStatementID(claimID)
	if _, ok := a.Graph.Statements[id]; !ok {
		s := &caes.Statement{Id: id, Text: strings.TrimSpace(text), Metadata: caes.NewMetadata()}
		s.Metadata["claim"] = claimID
		a.Graph.Statements[id] = s
	}
	return id
}

// IsTextID reports whether a statement ID stands for text, not a formula:
// free text, or an imported claim. Such a statement reads as its text.
func IsTextID(id string) bool {
	return strings.HasPrefix(id, "text_") || strings.HasPrefix(id, "stmt_") || strings.HasPrefix(id, ClaimPrefix)
}

// AddFreeStatement returns the ID of the statement for a piece of free text,
// creating it if needed (see FreeStatementID).
func (a *Adapter) AddFreeStatement(text string) string {
	a.mu.Lock()
	defer a.mu.Unlock()
	return a.freeStatement(text).Id
}
