package game

import (
	"fmt"
	"sort"
	"strings"
	"time"

	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/nascq"

	caes "github.com/carneades/carneades-4/src/engine/caes"
)

// ExecuteTurn processes one player's action through the complete turn pipeline.
//
// Pipeline phases (from WAG plan §16):
//
//	Phase 0: Parse action type (abstain vs. move)
//	Phase 2: NASCQ structural validation (S1–S8)
//	Phase 3: Weight assignment (scheme base_weight in Trusted mode)
//	Phase 4: Apply mutation to graph, check acyclicity, rollback if needed
//	Phase 5: Run GroundedLabelling evaluation
//	Phase 6: Compute score delta
//	Phase 7: Record move, advance turn
//	Phase 8: Check termination conditions
//
// Phase 1 (moderator review) and Phase 7 (WebSocket broadcast) are skipped
// in Phase 1 of the project (CLI trusted mode).
//
// Returns a TurnResult indicating whether the move was accepted, the score
// delta, any arguments created, and whether the game has terminated.
func (gs *GameState) ExecuteTurn(action nascq.ProposedAction) (*TurnResult, error) {
	defer func() { gs.actTime = "" }() // a replayed act's time is for that act alone
	r, err := gs.executeTurn(action)
	if err == nil {
		gs.LastRejection = ""
		if !r.Accepted {
			gs.LastRejection = r.Error
		}
	}
	return r, err
}

func (gs *GameState) executeTurn(action nascq.ProposedAction) (*TurnResult, error) {
	if gs.Terminated {
		return nil, fmt.Errorf("game is already terminated: %s", gs.TerminationReason)
	}
	if gs.Pending != nil && !gs.moderating {
		return nil, fmt.Errorf("a move by %s awaits the moderator", gs.Pending.PlayerID)
	}

	player := gs.ActivePlayer()
	action = gs.boardKeys(action)

	// A game without a record set reads no evidence field, as before E1
	// (docs/e1-evidence.md, E1.7, B3): its moves are played and recorded
	// without them, and an act's type is an unknown type (S0).
	if gs.Evidence == nil {
		action = WithoutEvidence(action)
	}

	// ---------------------------------------------------------------
	// Clocks: the game clock ends the game before the move; a late move is
	// void (the turn passes, or the player loses).
	// ---------------------------------------------------------------
	now := gs.now()
	if gs.timeUp(now) {
		return gs.endByClock("time limit reached: the move was not played"), nil
	}
	timedOut := false
	if gs.Config.MoveTimeLimit > 0 && now.Sub(gs.TurnStartedAt) > gs.Config.MoveTimeLimit && action.Type != "resign" {
		if gs.Config.MoveTimeoutLoses {
			gs.MoveHistory = append(gs.MoveHistory, Move{TurnNumber: gs.CurrentTurn, PlayerID: player.ID, Action: action, TimedOut: true})
			gs.forfeit(player, fmt.Sprintf("%s ran out of time (%v a move)", player.ID, gs.Config.MoveTimeLimit))
			return gs.ended(&TurnResult{TimedOut: true, Error: "out of time"}), nil
		}
		action, timedOut = nascq.ProposedAction{Type: "abstain"}, true
	}

	if len(action.EvidenceRefs) > 0 && (action.Type == "resign" || action.Type == "abstain") {
		return gs.rejectInvalid(player, action, "EV: a pass or a resignation cites no binding: it argues nothing"), nil
	}
	if gs.Evidence != nil && IsEvidenceAct(action.Type) {
		return gs.evidenceAct(player, action), nil
	}
	// An act's parts on another move (E1.7, A5, B8): a move cites admitted
	// bindings with evidence_refs.
	if action.Offer != nil || action.BindingID != "" || action.Revision != "" {
		return gs.rejectInvalid(player, action, "EV: offer, binding_id and revision are the parts of an evidence act, not of this move: a move cites admitted bindings with evidence_refs"), nil
	}
	// The moves about statements (docs/game-rules.md §10), which take no
	// scheme; another move takes no statement or polarity.
	if IsStatementAct(action.Type) {
		return gs.statementAct(player, action), nil
	}
	if action.Statement != "" || action.Polarity != "" {
		return gs.rejectInvalid(player, action, "A0: statement and polarity are the parts of an assertion (assert), not of this move"), nil
	}
	switch action.Type {
	case "resign":
		player.Resigned = true
		gs.MoveHistory = append(gs.MoveHistory, Move{TurnNumber: gs.CurrentTurn, PlayerID: player.ID, Action: action, Resigned: true})
		if gs.Config.Cooperative {
			// An inquiry has no loser: a resignation ends it, with the verdict.
			gs.terminate(player.ID + " resigned: the inquiry ends")
			return gs.ended(&TurnResult{Accepted: true}), nil
		}
		active := 0
		for _, p := range gs.Players {
			if !p.Resigned {
				active++
			}
		}
		if active < 2 || gs.Config.Objective == ObjectiveClaim {
			gs.forfeit(player, player.ID+" resigned")
			return gs.ended(&TurnResult{Accepted: true}), nil
		}
		gs.endTurn(player) // the others play on
		return gs.ended(&TurnResult{Accepted: true}), nil

	case "abstain":
		player.ConsecutiveAbstentions++
		gs.MoveHistory = append(gs.MoveHistory, Move{
			TurnNumber: gs.CurrentTurn,
			PlayerID:   player.ID,
			Action:     action,
			Abstained:  true,
			TimedOut:   timedOut,
		})
		// A side that passes while the verdict is against it concedes.
		if gs.Config.ConcedeOnPass && gs.Side(player.ID) != "" && !gs.verdictFavours(player.ID) {
			what := "conceded the claim"
			if gs.Side(player.ID) == "pro" {
				what = "passed without carrying the burden of proof"
			}
			gs.forfeit(player, fmt.Sprintf("%s (%s) %s", player.ID, gs.Side(player.ID), what))
			return gs.ended(&TurnResult{Accepted: true, Abstained: true, TimedOut: timedOut}), nil
		}
		gs.endTurn(player)
		return gs.ended(&TurnResult{Accepted: true, Abstained: true, TimedOut: timedOut}), nil
	}

	// ---------------------------------------------------------------
	// Phase 2: the profile's rules (D094 (b)), then NASCQ structural
	// validation: the move's declarations (P1), the agent bound to an
	// agent place (P2) and an alias read as its action before NASCQ's
	// rules; every action the move binds, its own or fixed by its target
	// (P1, P3, P4), after them.
	// ---------------------------------------------------------------
	action, prof, err := gs.beforeValidation(action)
	if err != nil {
		return gs.rejectInvalid(player, action, err.Error()), nil
	}
	validated, err := gs.NASCQ.Validate(action, gs.bridge)
	if err != nil {
		return gs.rejectInvalid(player, action, err.Error()), nil
	}
	if err := gs.afterValidation(validated, prof); err != nil {
		return gs.rejectInvalid(player, action, err.Error()), nil
	}
	if validated.Type == "question" && gs.raised(validated.TargetArgID, validated.AnswersCQID, validated.LocusStmtID) {
		return gs.rejectInvalid(player, action, fmt.Sprintf("Q2: %s has already been raised about %s",
			validated.AnswersCQID, validated.TargetArgID)), nil
	}
	// H3: a premise revealed in an argument is presumed by its revealer, who
	// attacks it by an argument and asks no question of it (docs/game-rules.md
	// §11); nor does the argument's owner, who did not make it, question a
	// premise another player revealed in its argument (W4 for why). A third
	// player's question of it is the revealer's to answer.
	if validated.Type == "question" && validated.LocusStmtID != "" {
		rev := gs.revealer(validated.TargetArgID, validated.LocusStmtID)
		if rev == player.ID {
			return gs.rejectInvalid(player, action, fmt.Sprintf("H3: %s revealed %s as a premise of %s and presumes it: "+
				"its revealer argues against it, and asks no question of it (docs/game-rules.md §11)",
				player.ID, validated.LocusStmtID, validated.TargetArgID)), nil
		}
		if rev != "" && gs.Adapter.ArgumentOwner(validated.TargetArgID) == player.ID {
			return gs.rejectInvalid(player, action, fmt.Sprintf("H3: %s revealed %s as a premise of %s, your argument, and presumes it: "+
				"its revealer argues against it; back it, or leave it (docs/game-rules.md §11)",
				rev, validated.LocusStmtID, validated.TargetArgID)), nil
		}
	}
	if s := gs.NASCQ.GetScheme(validated.SchemeID); gs.Config.RequireEvidence && s != nil && s.Evidence == "required" &&
		len(nonEmpty(action.Evidence)) == 0 && len(action.EvidenceRefs) == 0 {
		return gs.rejectInvalid(player, action, fmt.Sprintf("E1: an argument from %s must cite a source: %s",
			s.Name, s.EvidenceNoteEN)), nil
	}

	// Moderated play: a valid move is held for the moderator. It is tried
	// first, so the moderator only sees moves the game would accept. A move
	// the trial refuses is refused and recorded as the move itself would be
	// (docs/game-rules.md §2), by the kind of refusal the trial recorded: a
	// graph-stage one (a cycle, an adapter error) as AuditOnly, at no cost
	// (rejectGraphMove); any other (S5, P6, G1, a cited binding's) with the
	// invalid-move penalty (rejectInvalid), even when the penalty is 0. Until
	// the review of 24 December 2026 (CODE-5) the kind was told by comparing
	// the trial's score with the penalty, and a graph-stage refusal, or any
	// refusal in a game whose penalty is 0, went unrecorded.
	if gs.Config.Moderated && !gs.moderating {
		n := len(gs.MoveHistory)
		var tried *Move // what the trial recorded last
		r, err := gs.SimulateThen(action, func(g *GameState) {
			if len(g.MoveHistory) > n {
				m := g.MoveHistory[len(g.MoveHistory)-1]
				tried = &m
			}
		})
		if err != nil {
			return nil, err
		}
		if !r.Accepted {
			switch {
			case tried == nil || tried.Rejection == "":
				return &TurnResult{Error: r.Error}, nil // a refusal the move itself would not record
			case tried.AuditOnly:
				return gs.rejectGraphMove(player, action, r.Error), nil
			}
			return gs.rejectInvalid(player, action, r.Error), nil
		}
		gs.Pending = &PendingMove{PlayerID: player.ID, Action: action, SubmittedAt: gs.now()}
		return &TurnResult{Pending: true}, nil
	}

	// ---------------------------------------------------------------
	// Phase 3: Weight assignment (Trusted mode = scheme base_weight;
	// Moderated mode = the moderator's weight, if they set one)
	// ---------------------------------------------------------------
	weight := validated.Weight
	if gs.weightOverride > 0 {
		weight = gs.weightOverride
		validated.Weight = weight
	}

	// ---------------------------------------------------------------
	// Phase 4: Snapshot labels, apply mutation, validate acyclicity
	// ---------------------------------------------------------------
	labelsBefore := gs.Adapter.StatementLabels()
	// An attack on one's own argument is legal (self-play, belief revision)
	// but earns nothing; nor does an attack on an argument already out of
	// force (weight 0: undercut, or a premise Out), which changes nothing.
	// Undercutting one's own argument used to score 7 + 15, and undercutting
	// an argument that was already Out 7 every time.
	scorable := validated.Type != "question"
	if validated.Type == "attack" && validated.TargetArgID != "" {
		scorable = gs.Adapter.ArgumentOwner(validated.TargetArgID) != player.ID && gs.standing(validated.TargetArgID)
	}
	checkpoint := gs.Adapter.Checkpoint() // a rejected move must leave no trace (review defect #5)

	argIDs, presumptions, err := gs.applyAction(validated, player.ID, weight)
	if err != nil {
		gs.Adapter.Restore(checkpoint) // the move may have failed half-way
		return gs.rejectGraphMove(player, action, fmt.Sprintf("adapter error: %v", err)), nil
	}

	// Acyclicity check (WAG game rule — Carneades handles cycles but WAG forbids them).
	if !gs.Adapter.IsAcyclic() {
		// Rollback: restore the graph exactly as it was before the move. Removing
		// the move's arguments alone left its statements, issues, assumptions and
		// undercutter pointers behind. The refusal names the cycle, read first.
		msg := gs.cycleRefusal(argIDs)
		gs.Adapter.Restore(checkpoint)
		return gs.rejectGraphMove(player, action, msg), nil
	}

	// S5 (D095 (3)): a question that refuses Other refuses it however its
	// exception is argued. No argument of Other may conclude the exception,
	// as a move of its own or about a statement on the board, and no move may
	// presume it as a premise: either would make it out without the answer
	// the question asks for.
	if msg := gs.refusedException(argIDs, validated); msg != "" {
		gs.Adapter.Restore(checkpoint)
		return gs.rejectInvalid(player, action, msg), nil
	}

	// P6 (D099 (4)): in a game with a profile, an undercutter of an argument
	// whose question refuses Other that answers no question declares that it
	// attacks something other than whether the consequence could be found
	// out first, which is the question's.
	if msg := gs.undeclaredUndercut(argIDs, presumptions, validated); msg != "" {
		gs.Adapter.Restore(checkpoint)
		return gs.rejectInvalid(player, action, msg), nil
	}

	// G1: a move must not restate an argument already in the graph (same
	// scheme, conclusion and premises, whoever made it). Repeating a support
	// move used to score it again every turn.
	if dup := gs.duplicateArgument(argIDs); dup != "" {
		gs.Adapter.Restore(checkpoint)
		return gs.rejectInvalid(player, action, fmt.Sprintf("G1: this argument is already in the graph as %s", dup)), nil
	}

	// The bindings the move cites must be admitted, and agree with it
	// (docs/e1-evidence.md, choice 7).
	if msg := gs.evidenceRefsRefusal(action, validated, argIDs); msg != "" {
		gs.Adapter.Restore(checkpoint)
		return gs.rejectInvalid(player, action, msg), nil
	}

	// The player's own wording of the argument, and the sources they cite.
	if len(argIDs) > 0 && validated.Type != "question" {
		if t := strings.TrimSpace(action.Text); t != "" {
			gs.Adapter.SetArgumentMeta(argIDs[0], "text", t)
		}
		if ev := nonEmpty(action.Evidence); len(ev) > 0 {
			gs.Adapter.SetArgumentMeta(argIDs[0], "evidence", ev)
		}
		if len(action.EvidenceRefs) > 0 {
			gs.Adapter.SetArgumentMeta(argIDs[0], "evidence_refs", append([]string{}, action.EvidenceRefs...))
		}
	}

	// The opening argument of a debate states its claim, which is at issue
	// from then on. Its conclusion cannot be made an issue when its opposite
	// is already a position of another issue: play pairs each statement with
	// its own negation, but a graph brought in may not, and an argument of
	// Other, whose conclusion the adapter does not join with its opposite
	// (a scheme's argument meets the refusal above, as it is made), reaches
	// this. An adapter error, it is recorded as the one above is (CODE-5 of
	// the review of 24 December 2026; it went unrecorded before).
	if gs.Config.Objective == ObjectiveClaim && gs.Claim == "" && validated.Type == "support" &&
		validated.TargetArgID == "" && validated.TargetStmtID == "" && (gs.Side(player.ID) != "con") {
		claim, err := gs.Adapter.MakeIssue(gs.Adapter.Graph.Arguments[argIDs[0]].Conclusion.Id, gs.Config.ClaimStandard)
		if err != nil {
			gs.Adapter.Restore(checkpoint)
			return gs.rejectGraphMove(player, action, fmt.Sprintf("adapter error: %v", err)), nil
		}
		gs.Claim = claim
	}

	// The move is accepted: the actions it declared join the profile.
	if prof != nil {
		gs.Profile = prof
	}

	// ---------------------------------------------------------------
	// Phase 5: Evaluation
	// ---------------------------------------------------------------
	gs.Adapter.Evaluate()
	labelsAfter := gs.Adapter.StatementLabels()

	// ---------------------------------------------------------------
	// Phase 6: Scoring
	// ---------------------------------------------------------------
	base, flat := 0.0, 0.0
	if scorable {
		base, flat = gs.computeScore(argIDs, validated, labelsBefore, labelsAfter)
	}
	player.Flat += flat
	var deltas map[string]float64
	gs.MoveHistory = append(gs.MoveHistory, Move{
		TurnNumber:   gs.CurrentTurn,
		PlayerID:     player.ID,
		Action:       validated.ProposedAction, // with the resolved attack type and undermined premise
		ArgIDs:       argIDs,
		Presumptions: presumptions,
		Weight:       weight,
		LabelsBefore: labelsBefore,
		LabelsAfter:  labelsAfter,
		Scorable:     scorable,
	})
	if gs.Config.live() {
		deltas = gs.rescore()
	} else {
		player.Score += base + flat
		deltas = map[string]float64{}
		if base+flat != 0 {
			deltas[player.ID] = base + flat
		}
	}
	m := &gs.MoveHistory[len(gs.MoveHistory)-1]
	m.ScoreDelta, m.ScoreDeltas = deltas[player.ID], deltas
	player.ConsecutiveAbstentions = 0
	gs.roundHadMove = true
	if validated.SchemeID != "" {
		player.SchemeUsageCounts[validated.SchemeID]++
	}

	// ---------------------------------------------------------------
	// Phase 7: Questions, then advance the turn
	// ---------------------------------------------------------------
	switch {
	case validated.Type == "question":
		// The question is owed by the argument's owner; one about a premise
		// another player revealed in it, by that player, who presumes it
		// (docs/game-rules.md §11).
		owner := gs.Adapter.ArgumentOwner(validated.TargetArgID)
		if by := gs.revealer(validated.TargetArgID, validated.LocusStmtID); validated.LocusStmtID != "" && by != "" {
			owner = by
		}
		gs.Questions = append(gs.Questions, OpenQuestion{
			ArgID:       argIDs[0],
			TargetArgID: validated.TargetArgID,
			CQID:        validated.AnswersCQID,
			LocusStmtID: validated.LocusStmtID,
			Asker:       player.ID,
			Owner:       owner,
			AskedAt:     len(gs.MoveHistory) - 1,
			TurnsLeft:   gs.Config.AnswerWithin,
		})
	case validated.Type == "support" || validated.Type == "attack":
		// A defence answers the question it names: the same argument, the
		// same question and, for a question about a premise, the same premise
		// (two challenges of one argument's premises are two questions). Any
		// argument for a premise answers a challenge of that premise, as the
		// claim's proponent answers "why?" with an argument for it (D134):
		// whether the move names the question, names nothing (a standalone
		// argument), or is made as an attack (one on the premise's negation
		// concludes the premise). An argument for something else answers
		// nothing, nor does one for the premise's negation, which attacks it.
		concl := gs.Adapter.Graph.Arguments[argIDs[0]].Conclusion.Id
		for i := range gs.Questions {
			q := &gs.Questions[i]
			if q.Open() && (validated.Type == "support" && validated.AnswersCQID != "" && q.TargetArgID == validated.TargetArgID && q.CQID == validated.AnswersCQID && q.LocusStmtID == validated.LocusStmtID ||
				q.LocusStmtID != "" && q.LocusStmtID == concl) {
				q.AnsweredBy = argIDs[0]
			}
		}
	}
	gs.endTurn(player)

	return gs.ended(&TurnResult{
		Accepted:     true,
		ArgIDs:       argIDs,
		Presumptions: presumptions,
		ScoreDelta:   deltas[player.ID],
		ScoreDeltas:  deltas,
	}), nil
}

// endTurn ends the player's turn: the questions about their arguments that
// they still have not answered come closer to their deadline, and the turn
// passes on (unless the game is over).
func (gs *GameState) endTurn(player *Player) {
	current := len(gs.MoveHistory) - 1
	for i := range gs.Questions {
		q := &gs.Questions[i]
		if !q.Open() || q.Owner != player.ID || q.AskedAt == current || player.Resigned {
			continue // a resigned player owes nothing more
		}
		q.TurnsLeft--
		if gs.Config.AnswerWithin > 0 && q.TurnsLeft <= 0 && gs.Loser == "" {
			gs.forfeit(player, fmt.Sprintf("%s left %s about %s unanswered", player.ID, q.CQID, q.Subject()))
			return
		}
	}
	gs.advanceTurn()
	gs.checkTermination()
}

// forfeit ends the game: the player loses.
func (gs *GameState) forfeit(player *Player, reason string) {
	gs.Loser = player.ID
	gs.terminate(reason)
}

func (gs *GameState) terminate(reason string) {
	gs.Terminated = true
	gs.TerminationReason = reason
}

// timeUp: the game clock (GameConfig.TimeLimit) has run out at now.
func (gs *GameState) timeUp(now time.Time) bool {
	return gs.Config.TimeLimit > 0 && now.Sub(gs.StartedAt) >= gs.Config.TimeLimit
}

// endByClock ends the game on its game clock, the result saying why.
func (gs *GameState) endByClock(why string) *TurnResult {
	gs.terminate(fmt.Sprintf("time limit reached (%v)", gs.Config.TimeLimit))
	gs.Truncated = true
	return gs.ended(&TurnResult{Error: why})
}

// CheckClock ends the game if its game clock has run out, as the next move
// would find it, and says so; nil if the game goes on or is already over.
// It is how a game that waits (a resumed game, a model seat about to be
// asked) learns that its time is up before anyone is asked to move.
func (gs *GameState) CheckClock() *TurnResult {
	if gs.Terminated || !gs.timeUp(gs.now()) {
		return nil
	}
	gs.Pending = nil // a move held for the moderator is not played: its time is up too
	return gs.endByClock("time limit reached")
}

// RestartMoveClock starts the move clock of the player to move again: the
// time they could not move (their seat waited) is not theirs.
func (gs *GameState) RestartMoveClock() { gs.TurnStartedAt = gs.now() }

// ended completes a TurnResult with the termination state and, if the game
// is over, its outcome.
func (gs *GameState) ended(r *TurnResult) *TurnResult {
	r.Terminated, r.TerminationReason = gs.Terminated, gs.TerminationReason
	if gs.Terminated {
		r.Outcome = gs.Outcome()
	}
	return r
}

// -------------------------------------------------------------------------
// Action application: translates ValidatedAction into adapter calls
// -------------------------------------------------------------------------

// applyAction translates a NASCQ-validated action into Carneades adapter
// operations and returns the arguments of the move and the presumption
// arguments made for its premises.
//
// A plain support instantiates its scheme with InstantiateScheme. Every move
// with a target (an attack or a defence) answers a critical question about
// it: Adapter.AnswerQuestion makes an instance of the backup scheme whose
// conclusion is the answer, decided by the locus (premise, exception,
// conclusion or the inference) and the polarity.
//
// Premises are presumed, not assumed (review defect #1). Trusted mode used to
// call AddAssumption on every premise of a move, and Carneades labels an
// assumption In whatever is argued against it, so an undermining attack could
// never succeed. Now every premise of a move gets a presumption argument owned
// by the mover (weight GameConfig.PresumptionWeight). The assumptions that
// InstantiateScheme adds for a scheme's declared assumptions (e.g.
// possible(A)) are retracted and presumed in the same way. Exception
// arguments' premises are neither assumed nor presumed: an exception holds
// only if someone argues for it.
func (gs *GameState) applyAction(
	va *nascq.ValidatedAction,
	ownerID string,
	weight float64,
) ([]string, []string, error) {
	var argIDs []string
	var err error
	switch {
	case va.Type == "question":
		id, err := gs.Adapter.RaiseQuestion(ownerID, va.TargetArgID, va.Locus.Kind, va.LocusStmtID,
			gs.Config.presumptionWeight(), caes.PE)
		if err != nil {
			return nil, nil, err
		}
		return []string{id}, nil, nil
	case va.TargetArgID == "" && va.TargetStmtID == "" && va.Type == "support" && va.CarneadesSchemeID == carneades.FreeSchemeID:
		if argIDs, err = gs.Adapter.AddFreeArgument(ownerID, nascq.FreePremises(va.VariableBindings),
			va.VariableBindings["C"], weight); err != nil {
			return nil, nil, err
		}
	case va.TargetArgID == "" && va.TargetStmtID == "" && va.Type == "support":
		nAssumptions := gs.Adapter.AssumptionCount()
		if argIDs, err = gs.Adapter.AddSupportWith(ownerID, va.CarneadesSchemeID, va.VariableBindings,
			gs.NASCQ.GetScheme(va.SchemeID).StatementVariables(), weight); err != nil {
			return nil, nil, err
		}
		gs.Adapter.RetractAssumptionsSince(nAssumptions)
	case va.TargetArgID != "" || va.TargetStmtID != "":
		argIDs, err = gs.Adapter.AnswerQuestion(carneades.Answer{
			Owner:          ownerID,
			SchemeID:       va.CarneadesSchemeID,
			Bindings:       va.VariableBindings,
			Weight:         weight,
			TargetArgID:    va.TargetArgID,
			Locus:          va.Locus.Kind,
			LocusStmtID:    va.LocusStmtID,
			Positive:       va.Type == "support",
			AnswerVariable: va.AnswerVariable,
			Fixed:          va.Fixed,
			FreePremises:   nascq.FreePremises(va.VariableBindings),
			Statements:     gs.NASCQ.GetScheme(va.SchemeID).StatementVariables(),
			Standard:       caes.PE,
		})
		if err != nil {
			return argIDs, nil, err
		}
		if v := va.AnswerVariable; v != "" || len(va.Fixed) > 0 { // record what the adapter bound
			b := make(map[string]string, len(va.VariableBindings)+len(va.Fixed)+1)
			for k, x := range va.VariableBindings {
				b[k] = x
			}
			for k, x := range va.Fixed {
				b[k] = x
			}
			// An answer variable is bound to the whole answer unless S9 fixed
			// it by unification (sign's B, about true_in_situation(x), is x).
			if _, unified := va.Fixed[v]; v != "" && !unified {
				b[v] = gs.Adapter.Graph.Arguments[argIDs[0]].Conclusion.Id
			}
			va.VariableBindings = b
		}
	default:
		return nil, nil, fmt.Errorf("unknown action type %q", va.Type)
	}

	var presumptions []string
	for _, argID := range argIDs {
		arg := gs.Adapter.Graph.Arguments[argID]
		if arg == nil || carneades.ArgumentRole(arg) != carneades.RoleMain {
			continue // exception arguments: their premise holds only if argued for
		}
		if arg.Metadata == nil {
			arg.Metadata = make(caes.Metadata)
		}
		arg.Metadata["nascq_scheme_id"] = va.SchemeID
		// A bridge's entry premise is not presumed: a modal argument, a move
		// of its own made before or after, supports it (D008, D094 (g)).
		entry := ""
		if s := gs.NASCQ.GetScheme(va.SchemeID); s != nil && s.Role == nascq.RoleBridge && s.EntryPremise != "" {
			entry = gs.Adapter.PremiseMatching(argID, s.EntryPremise)
		}
		for _, p := range arg.Premises {
			if p.Stmt == nil || p.Stmt.Id == entry {
				continue
			}
			pid, err := gs.Adapter.AddPresumption(ownerID, p.Stmt.Id, gs.Config.presumptionWeight())
			if err != nil {
				return argIDs, presumptions, err
			}
			presumptions = appendNew(presumptions, pid)
		}
	}
	return argIDs, presumptions, nil
}

// refusedException returns why a move's arguments, once placed, make out
// the exception of a question that refuses Other (D095 (3)) by a route D095
// (3)'s list does not bound: an argument that concludes it made with a
// scheme that does not back the question (Other; or sign and analogy, which
// conclude any statement, by a move about it: D099 (4)), or an argument that
// presumes it as a premise; "" if none does. The schemes that back the
// question (its answer scheme, on its backup edge, and the source-based
// schemes, which back every question) conclude it as the answer, which S5
// checks at the question, or by a move about it. An undercutter of the
// question's argument concludes neither, and is kept (D099 (4)).
func (gs *GameState) refusedException(argIDs []string, va *nascq.ValidatedAction) string {
	s := gs.NASCQ.GetScheme(va.SchemeID)
	for _, id := range argIDs {
		arg := gs.Adapter.Graph.Arguments[id]
		if arg == nil || carneades.ArgumentRole(arg) != carneades.RoleMain {
			continue // an exception argument's premise is not presumed
		}
		if arg.Conclusion != nil {
			if cq := gs.NASCQ.RefusingQuestion(arg.Conclusion.Id, gs.bridge); cq != "" && !gs.NASCQ.Backs(cq, s) {
				if s == nil || s.Free {
					return fmt.Sprintf("S5: an argument of Other cannot conclude %s, the exception CQ %q asks about: that question refuses Other (D095 (3)); make it out with a scheme that backs the question (%s)%s",
						arg.Conclusion.Id, cq, strings.Join(gs.NASCQ.BackupNames(cq), ", "), nascq.FormNote(arg.Conclusion.Id, gs.bridge))
				}
				return fmt.Sprintf("S5: an argument of %s cannot conclude %s, the exception CQ %q asks about: only a scheme that backs that question makes it out (D095 (3), D099 (4)): %s%s",
					s.Name, arg.Conclusion.Id, cq, strings.Join(gs.NASCQ.BackupNames(cq), ", "), nascq.FormNote(arg.Conclusion.Id, gs.bridge))
			}
		}
		for _, p := range arg.Premises {
			if p.Stmt == nil {
				continue
			}
			if cq := gs.NASCQ.RefusingQuestion(p.Stmt.Id, gs.bridge); cq != "" {
				return fmt.Sprintf("S5: a move cannot presume %s as a premise: it is the exception CQ %q asks about, and that question refuses Other (D095 (3)); make it out with a scheme that backs the question (%s)%s",
					p.Stmt.Id, cq, strings.Join(gs.NASCQ.BackupNames(cq), ", "), nascq.FormNote(p.Stmt.Id, gs.bridge))
			}
		}
	}
	return ""
}

// undeclaredUndercut returns why a move's arguments, once placed, undercut
// an argument whose question refuses Other (a bridge) without the ground the
// profile asks for (P6, D099 (4)), or "" if they do not: an argument that
// concludes the bridge's undercut statement, made by a move that answers no
// question (a direct undercutter, an argument for the undercut statement, or
// Other's argument whose conclusion is that statement), declares
// "ground": "other", for an attack on something other than whether the
// consequence could be found out first. Whether it could is the question's,
// answered with the schemes that back it; a game reads formulas, not the
// free text, so the declaration is recorded with the move for the review
// (D053). A game with no profile does not ask for it.
func (gs *GameState) undeclaredUndercut(argIDs, presumptions []string, va *nascq.ValidatedAction) string {
	if gs.Profile == nil || va.AnswersCQID != "" || va.Ground == nascq.GroundOther {
		return ""
	}
	// A D181 premise can be the bridge's undercutter. Its presumption
	// concludes that statement just as a direct argument for it does.
	for _, id := range append(argIDs, presumptions...) {
		arg := gs.Adapter.Graph.Arguments[id]
		if arg == nil || arg.Conclusion == nil {
			continue
		}
		role := carneades.ArgumentRole(arg)
		if role != carneades.RoleMain && !(role == carneades.RolePresumption && arg.Conclusion.IsUndercutter) {
			continue
		}
		for _, target := range sortedArgIDs(gs) {
			t := gs.Adapter.Graph.Arguments[target]
			if t.Undercutter == nil || t.Undercutter.Id != arg.Conclusion.Id {
				continue
			}
			cq := gs.NASCQ.RefusingQuestionOf(target, gs.bridge)
			if cq == "" {
				continue
			}
			backs := strings.Join(gs.NASCQ.BackupNames(cq), ", ")
			switch va.Ground {
			case "":
				return fmt.Sprintf("P6: an undercutter of %s, whose question CQ %q refuses Other, declares its ground: \"ground\": \"other\" for an attack on something other than whether the consequence could be found out first, which is the question's, answered with %s (D099 (4))",
					target, cq, backs)
			case nascq.GroundKnowability:
				return fmt.Sprintf("P6: whether the consequence of %s could be found out first is CQ %q's: answer it with %s, not with an undercutter (D095 (3), D099 (4))",
					target, cq, backs)
			default:
				return fmt.Sprintf("P6: an undercutter of %s declares the ground \"other\" (D099 (4)), not %q", target, va.Ground)
			}
		}
	}
	return ""
}

// cycleRefusal is the refusal of a move that would close a cycle in the
// argument graph. It names the cycle's statements, each depending on the
// next (Adapter.Cycle), searched from the conclusions of the move's
// arguments, so that a cycle through the move's own conclusion starts there;
// a statement of text is named by its first words, any other by its id, as
// the board shows them. It is read before the move is undone, while its
// statements are on the board. Until the review of 24 December 2026 (PLAY-7)
// the refusal named no statement, and a person could not see which link
// closes the loop.
func (gs *GameState) cycleRefusal(argIDs []string) string {
	const refusal = "move creates a cycle in the argument graph"
	var from []string
	for _, id := range argIDs {
		if a := gs.Adapter.Graph.Arguments[id]; a != nil && a.Conclusion != nil {
			from = append(from, a.Conclusion.Id)
		}
	}
	cycle := gs.Adapter.Cycle(from...)
	if len(cycle) == 0 {
		return refusal
	}
	names := make([]string, len(cycle))
	for i, id := range cycle {
		names[i] = id
		if t := gs.freeText(id); t != "" {
			names[i] = "“" + shorten(t, 12) + "”"
		}
	}
	return refusal + ": " + strings.Join(names, " → ") + " (each would depend on the next)"
}

// rejectGraphMove records an adapter or graph-cycle refusal without changing
// the established scoring rule: these refusals cost no points and consume
// no turn. Earlier builds omitted them from the history altogether.
func (gs *GameState) rejectGraphMove(player *Player, action nascq.ProposedAction, msg string) *TurnResult {
	gs.MoveHistory = append(gs.MoveHistory, Move{
		TurnNumber: gs.CurrentTurn,
		PlayerID:   player.ID,
		Action:     action,
		Rejection:  msg,
		AuditOnly:  true,
	})
	return &TurnResult{Accepted: false, Error: msg}
}

// rejectInvalid penalizes and records an invalid move. An invalid move does
// not end the turn: the player can try again.
func (gs *GameState) rejectInvalid(player *Player, action nascq.ProposedAction, msg string) *TurnResult {
	pen := gs.Config.Scoring.InvalidActionPenalty
	player.Score += pen
	player.Flat += pen
	gs.MoveHistory = append(gs.MoveHistory, Move{
		TurnNumber:  gs.CurrentTurn,
		PlayerID:    player.ID,
		Action:      action,
		ScoreDelta:  pen,
		ScoreDeltas: map[string]float64{player.ID: pen},
		Rejection:   msg,
	})
	return &TurnResult{Accepted: false, Error: msg, ScoreDelta: pen, ScoreDeltas: map[string]float64{player.ID: pen}}
}

// duplicateArgument returns the ID of an argument that was in the graph before
// the move and that one of the move's arguments restates: a main argument with
// the same scheme, conclusion and premises. It returns "" if there is none.
func (gs *GameState) duplicateArgument(moveArgs []string) string {
	key := func(arg *caes.Argument) string {
		prem := make([]string, 0, len(arg.Premises))
		seen := make(map[string]bool, len(arg.Premises))
		for _, p := range arg.Premises {
			// Repeating a premise supplies no additional reason. Treat the
			// premises as a set so P1=P2 cannot evade G1 and score again.
			if p.Stmt != nil && !seen[p.Stmt.Id] {
				seen[p.Stmt.Id] = true
				prem = append(prem, p.Stmt.Id)
			}
		}
		sort.Strings(prem)
		scheme := ""
		if arg.Scheme != nil {
			scheme = arg.Scheme.Id
		}
		return scheme + "|" + arg.Conclusion.Id + "|" + strings.Join(prem, ",")
	}
	isNew := make(map[string]bool, len(moveArgs))
	keys := map[string]bool{}
	for _, id := range moveArgs {
		isNew[id] = true
		if arg := gs.Adapter.Graph.Arguments[id]; arg != nil && arg.Conclusion != nil && carneades.ArgumentRole(arg) == carneades.RoleMain {
			keys[key(arg)] = true
		}
	}
	for _, id := range sortedArgIDs(gs) {
		arg := gs.Adapter.Graph.Arguments[id]
		if isNew[id] || arg.Conclusion == nil || carneades.ArgumentRole(arg) != carneades.RoleMain {
			continue
		}
		if keys[key(arg)] {
			return id
		}
	}
	return ""
}

// nonEmpty returns the non-blank strings of list, trimmed.
func nonEmpty(list []string) []string {
	var out []string
	for _, x := range list {
		if x = strings.TrimSpace(x); x != "" {
			out = append(out, x)
		}
	}
	return out
}

func appendNew(list []string, id string) []string {
	for _, x := range list {
		if x == id {
			return list
		}
	}
	return append(list, id)
}

// -------------------------------------------------------------------------
// Scoring (Phase 1)
// -------------------------------------------------------------------------

// computeScore returns the ScoringMove points of a scorable move: base, for
// the arguments it put forward, and flat, for its bonuses.
//
// Formula: score_delta = base_points[conclusion_label] × weight + flat_bonus
//
// Where:
//   - conclusion_label is the label of the new argument's conclusion AFTER evaluation
//   - weight is the scheme's base_weight
//   - flat_bonus is +UndercutterBonus if the undercutter flipped the target
//     from In/Undecided to Out, and +ProlepticBonus for a positive answer to
//     a critical question about one's own argument that nobody has raised
//
// The SRD's multipliers (scheme, consistency, chain, repetition) are not
// implemented.
func (gs *GameState) computeScore(
	argIDs []string,
	va *nascq.ValidatedAction,
	labelsBefore, labelsAfter map[string]caes.Label,
) (base, flat float64) {
	cfg := gs.Config.Scoring

	// Proleptic defence (SRD §16.4): a positive answer to a critical question
	// about one's own argument that nobody has raised yet.
	if va.IsDefence() && va.AnswersCQID != "" && cfg.ProlepticBonus != 0 &&
		gs.Adapter.ArgumentOwner(va.TargetArgID) == gs.ActivePlayer().ID && !gs.raised(va.TargetArgID, va.AnswersCQID, va.LocusStmtID) {
		flat += cfg.ProlepticBonus
	}

	// Base points for each argument the player put forward. Exception
	// arguments (part of the scheme) and presumptions earn nothing: an
	// exception's conclusion is the mover's own undercutter.
	for _, argID := range argIDs {
		arg := gs.Adapter.Graph.Arguments[argID]
		if arg == nil || arg.Conclusion == nil || carneades.ArgumentRole(arg) != carneades.RoleMain {
			continue
		}
		label := labelsAfter[arg.Conclusion.Id]
		base += basePoints(label, cfg) * va.Weight
	}

	// Undercutter bonus: if the target argument's conclusion flipped to Out.
	if va.CaesAttackType == "undercutter" && va.TargetArgID != "" {
		targetArg := gs.Adapter.Graph.Arguments[va.TargetArgID]
		if targetArg != nil && targetArg.Conclusion != nil {
			cid := targetArg.Conclusion.Id
			before := labelsBefore[cid]
			after := labelsAfter[cid]
			if (before == caes.In || before == caes.Undecided) && after == caes.Out {
				flat += cfg.UndercutterBonus
			}
		}
	}

	return base, flat
}

// standing reports whether the argument is in force: it exists and its
// weight is above 0 (it is not undercut and its premises are In). Its
// conclusion may still be Out, outweighed or tied on an issue: attacking it
// then can change the verdict.
func (gs *GameState) standing(argID string) bool {
	arg := gs.Adapter.Graph.Arguments[argID]
	return arg != nil && arg.Weight > 0
}

// raised reports whether an accepted move has already raised the critical
// question about the argument, and about the same premise for a question
// asked of any premise (the challenge): asked it, or answered it either way.
func (gs *GameState) raised(argID, cqID, premiseID string) bool {
	for _, m := range gs.MoveHistory {
		if len(m.ArgIDs) > 0 && m.Action.TargetArgID == argID && m.Action.AnswersCQID == cqID &&
			(premiseID == "" || m.Action.TargetPremiseID == "" || m.Action.TargetPremiseID == premiseID) {
			return true
		}
	}
	return false
}

// basePoints returns the Phase 1 base points for a given label.
func basePoints(label caes.Label, cfg ScoringConfig) float64 {
	switch label {
	case caes.In:
		return cfg.BasePointsIn
	case caes.Undecided:
		return cfg.BasePointsUndecided
	default: // caes.Out
		return cfg.BasePointsOut
	}
}

// -------------------------------------------------------------------------
// Turn management
// -------------------------------------------------------------------------

// advanceTurn moves to the next player and increments the turn counter
// when a full round completes. Also tracks consecutive all-abstain rounds.
func (gs *GameState) advanceTurn() {
	defer func() { gs.TurnStartedAt = gs.now() }()
	for range gs.Players {
		gs.nextSeat()
		if !gs.ActivePlayer().Resigned {
			return
		}
	}
}

// nextSeat moves to the next seat, counting rounds.
func (gs *GameState) nextSeat() {
	gs.ActivePlayerIdx++

	// If we've gone through all players, that's one full round.
	if gs.ActivePlayerIdx >= len(gs.Players) {
		gs.ActivePlayerIdx = 0
		gs.CurrentTurn++

		// Every turn ends with an accepted move or an abstention (a rejected
		// move does not end the turn), so all players abstained this round
		// exactly when no move was accepted in it. The history cannot be used
		// for this: it also records rejected moves, so a rejected move followed
		// by an abstention hid an all-abstain round.
		if gs.roundHadMove {
			gs.ConsecAllAbstain = 0
		} else {
			gs.ConsecAllAbstain++
		}
		gs.roundHadMove = false
	}
}

// -------------------------------------------------------------------------
// Termination
// -------------------------------------------------------------------------

// checkTermination evaluates the termination conditions that hold between
// turns, in priority order, and returns the reason if the game ends (or has
// ended), "" otherwise. A forfeit (resignation, unanswered question, late
// move), the game clock and a concession end the game where they happen.
//
//  1. Target score reached (the highest score at or above it wins)
//  2. Fewer than two players left (the others resigned)
//  3. Max rounds reached
//  4. All-abstain threshold reached
func (gs *GameState) checkTermination() string {
	if gs.Terminated {
		return gs.TerminationReason
	}
	if t := gs.Config.TargetScore; t > 0 {
		for _, p := range gs.Players {
			if p.Score >= t {
				gs.terminate(fmt.Sprintf("target score %.0f reached", t))
				return gs.TerminationReason
			}
		}
	}
	active := 0
	for _, p := range gs.Players {
		if !p.Resigned {
			active++
		}
	}
	if len(gs.Players) > 1 && active < 2 {
		gs.terminate("the other players resigned")
		return gs.TerminationReason
	}

	if gs.Config.MaxTurns > 0 && gs.CurrentTurn > gs.Config.MaxTurns {
		gs.terminate(fmt.Sprintf("max rounds reached (%d)", gs.Config.MaxTurns))
		gs.Truncated = true
		return gs.TerminationReason
	}

	if gs.Config.AbstentionThreshold > 0 && gs.ConsecAllAbstain >= gs.Config.AbstentionThreshold {
		gs.terminate(fmt.Sprintf("all players abstained for %d consecutive rounds", gs.ConsecAllAbstain))
		return gs.TerminationReason
	}

	return ""
}
