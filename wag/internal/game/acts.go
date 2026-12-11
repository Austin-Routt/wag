package game

import (
	"fmt"
	"strings"

	caes "github.com/carneades/carneades-4/src/engine/caes"

	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/nascq"
)

// The moves about statements (docs/game-rules.md §10): a bare assertion for
// or against a statement or an argument's inference, with no scheme; why, a
// challenge of an asserted statement; and concede. After the dialogue games
// of the literature: an assertion must be defended once challenged, and
// unchallenged it counts as conceded; a challenge is doubt, not a
// counter-claim (Walton and Krabbe 1995, pp. 137 and 186); a claim is
// attacked by why, surrendered by concede, why is answered by an argument,
// and a move without replies is in (Prakken 2008, ms. p. 7); a statement is
// stated, questioned, accepted or rejected, and an assumption holds until it
// is questioned (Gordon, Prakken and Walton 2007, pp. 15-16 and 19).
const (
	ActAssert  = "assert"
	ActWhy     = "why"
	ActConcede = "concede"
	// ActReveal adds a premise to an argument on the board: a condition it
	// presupposes, an assumption of it (docs/game-rules.md §11).
	ActReveal = "reveal"
	// CQWhy names the question a why asks (OpenQuestion.CQID): why should
	// one accept the asserted statement?
	CQWhy = "why"
)

// IsStatementAct reports whether the move type is one of the moves about
// statements.
func IsStatementAct(t string) bool {
	return t == ActAssert || t == ActWhy || t == ActConcede || t == ActReveal
}

// Assertion is a statement asserted by an assert move: on the board, it
// holds by its asserter's presumption until it is questioned (why), when
// only an argument for it makes it hold, or until another player concedes it,
// when it holds whatever is argued (accepted).
type Assertion struct {
	Stmt        string `json:"stmt"`
	By          string `json:"by"`
	Move        int    `json:"move"`          // the assert move's index in MoveHistory
	Presumption string `json:"presumption"`   // the asserter's presumption of the statement
	Arg         string `json:"arg,omitempty"` // the assertion's argument, from the statement to its target
	// TargetStmt or TargetArg is what it is for or against (Polarity).
	TargetStmt string `json:"target_stmt,omitempty"`
	TargetArg  string `json:"target_arg,omitempty"`
	Polarity   string `json:"polarity,omitempty"`
	// Questioned is the why's question argument; ConcededBy the player who
	// conceded the statement.
	Questioned string `json:"questioned,omitempty"`
	ConcededBy string `json:"conceded_by,omitempty"`
	// RevealedBy is the player who revealed the statement as an assumption of
	// the argument TargetArg (a reveal move, docs/game-rules.md §11), who
	// presumes it and carries its burden: By is that player too, whoever owns
	// the argument.
	RevealedBy string `json:"revealed_by,omitempty"`
}

// AssertionsOf returns the assertions of a statement, in the order made.
func (gs *GameState) AssertionsOf(stmtID string) []Assertion {
	var out []Assertion
	for _, a := range gs.Assertions {
		if a.Stmt == stmtID {
			out = append(out, a)
		}
	}
	return out
}

// statementAct plays a move about statements: it is checked, made on the
// board, evaluated and recorded as any move is, earns nothing (as a question
// does not), and is refused, with the usual penalty, when it breaks a rule
// (A0-A5, W1-W4, C1-C4, H1-H3). Not in a moderated game, nor in one with a
// record set (docs/e1-evidence.md): their rules for these moves are not
// written yet.
func (gs *GameState) statementAct(player *Player, a nascq.ProposedAction) *TurnResult {
	switch {
	case gs.Config.Moderated:
		return gs.rejectInvalid(player, a, fmt.Sprintf("A0: a moderated game takes no %s yet (docs/game-rules.md §10)", a.Type))
	case gs.Evidence != nil:
		return gs.rejectInvalid(player, a, fmt.Sprintf("A0: a game with a record set takes no %s yet (docs/game-rules.md §10)", a.Type))
	case a.SchemeID != "" || a.AnswersCQID != "" || len(a.VariableBindings) > 0 || a.TargetPremiseID != "" || a.AttackType != "" ||
		len(a.Declare) > 0 || a.Comparison != "" || a.Ground != "" || len(a.EvidenceRefs) > 0 || len(nonEmpty(a.Evidence)) > 0:
		return gs.rejectInvalid(player, a, fmt.Sprintf("A0: %s takes no scheme, bindings, question, premise, attack type, declaration, comparison, ground or citation: "+
			"it names a statement (and, for an assertion, what it is for or against)", a.Type))
	}
	checkpoint := gs.Adapter.Checkpoint()
	labelsBefore := gs.Adapter.StatementLabels()
	var (
		argIDs, presumptions []string
		after                func(moveIndex int)
		err                  error
	)
	switch a.Type {
	case ActAssert:
		argIDs, presumptions, after, err = gs.assert(player, &a)
	case ActWhy:
		argIDs, after, err = gs.why(player, &a)
	case ActConcede:
		after, err = gs.concede(player, &a)
	case ActReveal:
		presumptions, after, err = gs.reveal(player, &a)
	}
	if err != nil {
		gs.Adapter.Restore(checkpoint)
		return gs.rejectInvalid(player, a, err.Error())
	}
	if !gs.Adapter.IsAcyclic() {
		gs.Adapter.Restore(checkpoint)
		return &TurnResult{Accepted: false, Error: "move creates a cycle in the argument graph"}
	}
	gs.Adapter.Evaluate()
	labelsAfter := gs.Adapter.StatementLabels()
	gs.MoveHistory = append(gs.MoveHistory, Move{
		TurnNumber:   gs.CurrentTurn,
		PlayerID:     player.ID,
		Action:       a,
		ArgIDs:       argIDs,
		Presumptions: presumptions,
		Weight:       gs.Config.presumptionWeight(),
		LabelsBefore: labelsBefore,
		LabelsAfter:  labelsAfter,
	})
	if after != nil {
		after(len(gs.MoveHistory) - 1)
	}
	deltas := map[string]float64{}
	if gs.Config.live() {
		deltas = gs.rescore() // others' arguments may have gained or lost force
	}
	m := &gs.MoveHistory[len(gs.MoveHistory)-1]
	m.ScoreDelta, m.ScoreDeltas = deltas[player.ID], deltas
	player.ConsecutiveAbstentions = 0
	gs.roundHadMove = true
	gs.endTurn(player)
	return gs.ended(&TurnResult{Accepted: true, ArgIDs: argIDs, Presumptions: presumptions, ScoreDelta: deltas[player.ID], ScoreDeltas: deltas})
}

// assert makes an assertion (A1-A5): a statement that names something, and
// that is not the engine's statement that an argument is undercut; for or
// against (Polarity) a statement on the board or an argument a move made, or
// neither (a claim of its own, with no polarity). Asserting a statement for
// or against itself, or for its own opposite, is refused, and so is the same
// assertion twice. An assertion answers no question (Prakken 2008, ms. p. 7:
// why is answered by an argument for what it questions): a player who owes
// the answer to a why does not assert the statement asked about, nor a
// reason for it (A4). Nor is an exception asserted, or a reason asserted for
// one: the critic argues for an exception, bearing the burden of production
// (Gordon, Prakken and Walton 2007, p. 19), as Q1 asks of an exception's
// question (A5).
func (gs *GameState) assert(player *Player, a *nascq.ProposedAction) ([]string, []string, func(int), error) {
	a.Statement = strings.TrimSpace(a.Statement)
	target := a.TargetStmtID != "" || a.TargetArgID != ""
	switch {
	case a.Statement == "":
		return nil, nil, nil, fmt.Errorf("A1: an assertion states a statement (statement)")
	case target && a.Polarity != "for" && a.Polarity != "against":
		return nil, nil, nil, fmt.Errorf("A1: an assertion for or against a statement or an argument says which (polarity: for or against), not %q", a.Polarity)
	case !target && a.Polarity != "":
		return nil, nil, nil, fmt.Errorf("A1: an assertion with no target has no polarity")
	case a.TargetStmtID != "" && !gs.statementOnBoard(a.TargetStmtID):
		return nil, nil, nil, fmt.Errorf("S7: statement %q is not on the board", a.TargetStmtID)
	case a.TargetArgID != "" && gs.Adapter.Graph.Arguments[a.TargetArgID] == nil:
		return nil, nil, nil, fmt.Errorf("S7: target argument %q not found in graph", a.TargetArgID)
	}
	if err := CheckClaimNamespace(a.Statement); err != nil {
		return nil, nil, nil, fmt.Errorf("A2: %v", err)
	}
	stmt := gs.Adapter.AssertedStatementID(a.Statement)
	for _, x := range gs.AssertionsOf(stmt) {
		if x.By == player.ID && x.TargetStmt == a.TargetStmtID && x.TargetArg == a.TargetArgID && x.Polarity == a.Polarity {
			return nil, nil, nil, fmt.Errorf("A3: %s asserted %s so already (move %d)", player.ID, stmt, x.Move+1)
		}
	}
	// What the assertion holds by presumption: its statement, and the statement
	// its argument concludes (the target for it, the target's opposite against
	// it; an inference's undercutter is no statement of these rules).
	held := []string{stmt}
	if t := a.TargetStmtID; t != "" {
		_, _, _, opp := gs.Adapter.StatementUse(t)
		if a.Polarity == "for" {
			held = appendNew(held, t)
		} else if opp != "" {
			held = appendNew(held, opp)
		}
	}
	for _, h := range held {
		for _, q := range gs.Questions {
			if q.Open() && q.CQID == CQWhy && q.Owner == player.ID && q.LocusStmtID == h {
				return nil, nil, nil, fmt.Errorf("A4: %s owes the answer to why %s (move %d): an assertion answers no question; "+
					"answer it with an argument for it (Prakken 2008, ms. p. 7)", player.ID, h, q.AskedAt+1)
			}
		}
		if args := gs.Adapter.ExceptionOf(h); len(args) > 0 {
			return nil, nil, nil, fmt.Errorf("A5: %s is an exception of %s: an exception is argued for, not asserted: its critic bears "+
				"the burden of producing an argument for it (Gordon, Prakken and Walton 2007, p. 19), as Q1 asks of its question; "+
				"an assertion against it is taken", h, strings.Join(args, ", "))
		}
	}
	got, err := gs.Adapter.Assert(player.ID, a.Statement, a.TargetStmtID, a.TargetArgID, a.Polarity == "against", gs.Config.presumptionWeight())
	if err != nil {
		return nil, nil, nil, fmt.Errorf("A2: %v", err)
	}
	var args []string
	if got.Arg != "" {
		args = []string{got.Arg}
	}
	rec := Assertion{Stmt: got.Stmt, By: player.ID, Presumption: got.Presumption, Arg: got.Arg, TargetStmt: a.TargetStmtID,
		TargetArg: a.TargetArgID, Polarity: a.Polarity}
	return args, []string{got.Presumption}, func(i int) {
		rec.Move = i
		gs.Assertions = append(gs.Assertions, rec)
	}, nil
}

// why questions an asserted statement (W1-W4): one that another player
// asserted or revealed, and not conceded. It withdraws every bare reason
// that holds the statement and is not questioned yet: its asserters' and
// revealers' presumptions of it, the asker's own included, and the
// assertions' arguments that conclude it; from then on it holds only by an
// argument for it. Its asserter must answer (an open question, AnswerWithin),
// and any argument for it answers; an assertion does not (A4). A statement
// another player asserts again afterwards holds on that player's new
// presumption, and can be asked why again, the new asserter owing the answer
// (W2 refuses a why only when every other player's bare reason for it is
// questioned).
func (gs *GameState) why(player *Player, a *nascq.ProposedAction) ([]string, func(int), error) {
	if a.Statement != "" || a.TargetArgID != "" || a.Polarity != "" {
		return nil, nil, fmt.Errorf("W1: why names the asserted statement it questions (target_stmt_id), and nothing else")
	}
	stmt := a.TargetStmtID
	recs := gs.AssertionsOf(stmt)
	other, ownArg := false, false
	for _, x := range recs {
		if x.ConcededBy != "" {
			return nil, nil, fmt.Errorf("W3: %s was conceded by %s: it is no longer in question", stmt, x.ConcededBy)
		}
		// W4: a premise another player revealed in the asker's own argument is
		// not the asker's to question. Its revealer presumes it only so that
		// the argument stays in force, and must argue against it to undo it;
		// the owner did not make it, and does not make the revealer defend it
		// (docs/game-rules.md §11; Walton and Krabbe 1995, pp. 182 and 186).
		if x.RevealedBy != "" && x.By != player.ID && gs.Adapter.ArgumentOwner(x.TargetArg) == player.ID {
			ownArg = true
			continue
		}
		other = other || x.By != player.ID
	}
	if !other && ownArg {
		return nil, nil, fmt.Errorf("W4: %s is a premise another player revealed in your own argument: its revealer presumes it "+
			"and argues against it; back it, or leave it (docs/game-rules.md §11)", stmt)
	}
	if !other {
		return nil, nil, fmt.Errorf("W1: why is asked of a statement another player asserted or revealed (an assert or reveal move); %q is not one: "+
			"challenge a premise with a question, or argue against the statement", stmt)
	}
	var supports []string
	var owed *bareReason
	for _, r := range gs.bareReasons(stmt) {
		supports = append(supports, r.arg)
		if arg := gs.Adapter.Graph.Arguments[r.arg]; owed == nil && r.by != player.ID && arg != nil && arg.Undercutter == nil {
			owed = &r
		}
	}
	if owed == nil {
		last := ""
		for _, x := range recs {
			if x.Questioned != "" {
				last = x.Questioned
			}
		}
		return nil, nil, fmt.Errorf("W2: %s is questioned already (%s): every other player's assertion of it, and every reason "+
			"asserted for it, is questioned", stmt, last)
	}
	open := map[string]bool{}
	for _, id := range supports {
		if arg := gs.Adapter.Graph.Arguments[id]; arg != nil && arg.Undercutter == nil {
			open[id] = true
		}
	}
	qarg, err := gs.Adapter.QuestionAssertion(player.ID, stmt, supports, gs.Config.presumptionWeight())
	if err != nil {
		return nil, nil, fmt.Errorf("W2: %v", err)
	}
	return []string{qarg}, func(i int) {
		for k := range gs.Assertions {
			if x := &gs.Assertions[k]; x.Stmt == stmt && open[x.Presumption] {
				x.Questioned = qarg
			}
		}
		gs.Questions = append(gs.Questions, OpenQuestion{ArgID: qarg, TargetArgID: owed.target, CQID: CQWhy, LocusStmtID: stmt,
			Asker: player.ID, Owner: owed.by, AskedAt: i, TurnsLeft: gs.Config.AnswerWithin})
	}, nil
}

// bareReason is a reason that holds a statement by assertion: an asserter's
// or a revealer's presumption of it, or an assertion's argument that
// concludes it; with its maker, and the argument a why of it is about (the
// assertion's own argument, if it has one).
type bareReason struct{ by, arg, target string }

// bareReasons returns the bare reasons of a statement, in the order made.
func (gs *GameState) bareReasons(stmt string) []bareReason {
	var out []bareReason
	seen := map[string]bool{}
	for _, x := range gs.Assertions {
		if x.Stmt == stmt && x.Presumption != "" && !seen[x.Presumption] {
			seen[x.Presumption] = true
			out = append(out, bareReason{by: x.By, arg: x.Presumption, target: x.Arg})
		}
		if x.Arg == "" || seen[x.Arg] {
			continue
		}
		if arg := gs.Adapter.Graph.Arguments[x.Arg]; arg != nil && arg.Conclusion != nil && arg.Conclusion.Id == stmt {
			seen[x.Arg] = true
			out = append(out, bareReason{by: x.By, arg: x.Arg, target: x.Arg})
		}
	}
	return out
}

// concede accepts a statement another player asserted (C1-C4): it holds
// whatever is argued, as an accepted statement does (carneades.Decide), and
// a why the conceder asked of it is closed, answered by the concession. A
// statement that is rejected, its opposite accepted, is not conceded:
// accepting a statement rejects its complement (Gordon, Prakken and Walton
// 2007, p. 16), so a second concession would silently withdraw the first.
func (gs *GameState) concede(player *Player, a *nascq.ProposedAction) (func(int), error) {
	if a.Statement != "" || a.TargetArgID != "" || a.Polarity != "" {
		return nil, fmt.Errorf("C1: concede names the asserted statement it accepts (target_stmt_id), and nothing else")
	}
	stmt := a.TargetStmtID
	other := false
	for _, x := range gs.AssertionsOf(stmt) {
		if x.ConcededBy != "" {
			return nil, fmt.Errorf("C3: %s was conceded already, by %s", stmt, x.ConcededBy)
		}
		other = other || x.By != player.ID
	}
	if !other {
		return nil, fmt.Errorf("C2: concede accepts a statement another player asserted (an assert move); %q is not one", stmt)
	}
	if gs.Adapter.Decision(stmt) == carneades.DecisionRejected {
		_, _, _, opp := gs.Adapter.StatementUse(stmt)
		return nil, fmt.Errorf("C4: %s is rejected: its opposite %s is accepted (conceded), and accepting a statement rejects its "+
			"complement (Gordon, Prakken and Walton 2007, p. 16)", stmt, opp)
	}
	if _, err := gs.Adapter.Decide(stmt, carneades.DecisionAccepted); err != nil {
		return nil, fmt.Errorf("C2: %v", err)
	}
	return func(i int) {
		for k := range gs.Assertions {
			if gs.Assertions[k].Stmt == stmt {
				gs.Assertions[k].ConcededBy = player.ID
			}
		}
		for k := range gs.Questions {
			if q := &gs.Questions[k]; q.Open() && q.CQID == CQWhy && q.LocusStmtID == stmt && q.Asker == player.ID {
				q.AnsweredBy = ConcededAnswer
			}
		}
	}, nil
}

// statementOnBoard reports whether the statement is in the graph.
func (gs *GameState) statementOnBoard(id string) bool {
	exists, _, _, _ := gs.Adapter.StatementUse(id)
	return exists
}

// reveal adds a premise to an argument a move made (H1, H2): a condition its
// inference presupposes, which a later claim states (Gordon and Walton 2006,
// pp. 5 and 8: hidden premises can be revealed incrementally, and the
// protocol regulates when). It is an assumption of the argument (Gordon,
// Prakken and Walton 2007, p. 7), and the player who reveals it presumes it
// and carries its burden (the coordinator's decision for D164, 11 December
// 2026): revealed by the argument's owner, it is an assumption the owner
// must prove once questioned (Gordon, Prakken and Walton 2007, p. 19; Walton
// and Gordon 2015, p. 522); revealed by a critic, it holds on the critic's
// own presumption, which the critic does not question (W1, H3) but attacks by
// an argument, bearing the burden of production as for an exception (Gordon,
// Prakken and Walton 2007, p. 19), and the owner is never obliged to defend a
// statement it did not make (Walton and Krabbe 1995, pp. 182 and 186:
// dark-side commitments cannot be challenged directly, nor is their holder
// directly obliged to defend them). Another player's why or challenge of it
// is owed by its revealer. A reveal changes nothing on the board but the
// argument's premises, so it earns and costs nothing: the statement must hold
// once revealed, and no other label may change (H2).
func (gs *GameState) reveal(player *Player, a *nascq.ProposedAction) ([]string, func(int), error) {
	a.Statement = strings.TrimSpace(a.Statement)
	switch {
	case a.TargetArgID == "" || a.Statement == "" || a.TargetStmtID != "" || a.Polarity != "":
		return nil, nil, fmt.Errorf("H1: a reveal names an argument (target_arg_id) and the premise it presupposes (statement), and nothing else")
	case gs.Adapter.Graph.Arguments[a.TargetArgID] == nil:
		return nil, nil, fmt.Errorf("S7: target argument %q not found in graph", a.TargetArgID)
	}
	if err := CheckClaimNamespace(a.Statement); err != nil {
		return nil, nil, fmt.Errorf("H2: %v", err)
	}
	before := gs.Adapter.StatementLabels()
	stmt, pid, err := gs.Adapter.Reveal(a.TargetArgID, a.Statement, player.ID, gs.Config.presumptionWeight())
	if err != nil {
		return nil, nil, fmt.Errorf("H2: %v", err)
	}
	if gs.Adapter.IsAcyclic() { // a cycle is refused as any move's (statementAct)
		gs.Adapter.Evaluate()
		after := gs.Adapter.StatementLabels()
		if after[stmt] != caes.In {
			return nil, nil, fmt.Errorf("H2: %s would not hold once revealed (its opposite holds, or it is questioned or argued against), "+
				"so %s would go out of force: a reveal changes nothing but the argument's premises; reveal a condition that holds, "+
				"and argue against it after (docs/game-rules.md §11)", stmt, a.TargetArgID)
		}
		for _, id := range carneades.SortedKeys(before) {
			if after[id] != before[id] {
				return nil, nil, fmt.Errorf("H2: revealing %s would change the label of %s (%s, was %s): a reveal changes nothing "+
					"but the argument's premises (docs/game-rules.md §11)", stmt, id, after[id], before[id])
			}
		}
	}
	rec := Assertion{Stmt: stmt, By: player.ID, Presumption: pid, TargetArg: a.TargetArgID, RevealedBy: player.ID}
	return []string{pid}, func(i int) {
		rec.Move = i
		gs.Assertions = append(gs.Assertions, rec)
	}, nil
}

// revealer returns the player who revealed the statement as a premise of the
// argument (a reveal move, docs/game-rules.md §11): the player who presumes
// it, and owes the answer to a question about it; "" for a premise the
// argument's own move made.
func (gs *GameState) revealer(argID, stmtID string) string {
	for _, x := range gs.Assertions {
		if x.RevealedBy != "" && x.TargetArg == argID && x.Stmt == stmtID {
			return x.By
		}
	}
	return ""
}

// ConcededAnswer is what a why its asker conceded is answered by
// (OpenQuestion.AnsweredBy): the concession, not an argument.
const ConcededAnswer = "conceded"

// describeStatementAct is the log's line for a move about statements.
func (gs *GameState) describeStatementAct(m Move) string {
	a := m.Action
	quote := func(id string) string { return "“" + strings.TrimSuffix(gs.Say(id), ".") + "”" }
	switch a.Type {
	case ActWhy:
		return fmt.Sprintf("%s asks why %s", m.PlayerID, quote(a.TargetStmtID))
	case ActConcede:
		return fmt.Sprintf("%s concedes %s", m.PlayerID, quote(a.TargetStmtID))
	case ActReveal:
		return fmt.Sprintf("%s reveals %s, an assumption of %s", m.PlayerID, quote(gs.Adapter.AssertedStatementID(a.Statement)), a.TargetArgID)
	}
	stmt := gs.Adapter.AssertedStatementID(a.Statement)
	line := fmt.Sprintf("%s asserts %s", m.PlayerID, quote(stmt))
	switch {
	case a.TargetStmtID != "":
		line += fmt.Sprintf(" %s %s", a.Polarity, quote(a.TargetStmtID))
	case a.TargetArgID != "":
		line += fmt.Sprintf(" %s the inference of %s", a.Polarity, a.TargetArgID)
	}
	if len(m.ArgIDs) > 0 {
		line += " [assertion, " + m.ArgIDs[0] + "]"
	}
	return line
}
