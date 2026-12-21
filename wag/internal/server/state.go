package server

import (
	"fmt"
	"path/filepath"
	"sort"
	"strings"

	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/game"
	"github.com/yourorg/wag/internal/nascq"

	caes "github.com/carneades/carneades-4/src/engine/caes"
)

// State is a game as the browser shows it: the board as statements and the
// arguments for and against them (the shape of a Kialo-style reader), every
// argument's critical questions with what happened to each, the players, the
// log, and the moves the player to move can make.
type State struct {
	ID       string        `json:"id"`
	Version  int           `json:"version"`
	Title    string        `json:"title"`
	Source   string        `json:"source,omitempty"`
	Config   ConfigView    `json:"config"`
	Round    int           `json:"round"`
	Active   string        `json:"active"`    // the player to move
	ActiveAI string        `json:"active_ai"` // "" for a human seat, else the agent kind
	Players  []PlayerState `json:"players"`
	Claim    string        `json:"claim,omitempty"`
	Verdict  string        `json:"verdict,omitempty"`
	Over     bool          `json:"over"`
	Outcome  *game.Outcome `json:"outcome,omitempty"`
	// Verdicts, once the game is over: the claim under each context
	// preset's weights (Session.verdicts).
	Verdicts  []Verdict     `json:"verdicts,omitempty"`
	Pending   *PendingState `json:"pending,omitempty"`
	Rejection string        `json:"last_rejection,omitempty"`
	// Profile is the game's profile (D094 (b)) as play has left it; absent
	// in a game made before step C5.2.
	Profile *game.Profile `json:"profile,omitempty"`
	// Evidence is the game's record set and the bindings made in play
	// (docs/e1-evidence.md); absent in a game without a record set.
	Evidence *EvidenceView `json:"evidence,omitempty"`

	Statements map[string]*StmtState `json:"statements"`
	Arguments  map[string]*ArgState  `json:"arguments"`
	Roots      []string              `json:"roots"` // statements to start reading from: the claim first
	// BoardStatements are the statements a move can argue for or against
	// (game.GameState.BoardStatements).
	BoardStatements []string        `json:"board_statements"`
	Questions       []QuestionState `json:"questions"`
	Log             []LogEntry      `json:"log"`
	// CanMove: a human player is to move (the moves about an argument come
	// from /api/games/{id}/moves?target=...).
	CanMove bool `json:"can_move"`
	// Thinking: a model seat is waiting for its model.
	Thinking bool `json:"thinking,omitempty"`
	// Notes are the testers' remarks on the game.
	Notes []Note `json:"notes"`
	// SavedTo is the folder the game is saved in (games with a model seat,
	// on a server with a data folder), once a save has succeeded.
	SavedTo  string `json:"saved_to,omitempty"`
	SavedRel string `json:"saved_rel,omitempty"` // the same, relative to the data folder
	// SaveError is why the last save failed; Unsaved says so to everyone
	// (the folder and the error are the owner's): the game's model seats
	// wait until it is saved (Server.autosave).
	SaveError string `json:"save_error,omitempty"`
	Unsaved   bool   `json:"unsaved,omitempty"`
	// SeatKind is the kind of the seat to move (human, llm, random, greedy, model, claude).
	SeatKind string `json:"seat_kind,omitempty"`
	// Inspect is set when the game is open read-only: it was played with
	// other scheme data than this server's, with which its moves were
	// replayed (/api/load?inspect=1).
	Inspect *InspectView `json:"inspect,omitempty"`
	// Legacy is set when the game was loaded from an export that names no
	// scheme data (made before 13 October 2026, or a legacy record's own):
	// its moves were replayed with this server's, and it stays a legacy
	// record.
	Legacy *LegacyView `json:"legacy,omitempty"`
}

// LegacyView names the data a legacy record was replayed with, and how many
// of its moves name no data.
type LegacyView struct {
	ReplayedWith string `json:"replayed_with"` // this server's data
	Moves        int    `json:"moves"`         // the moves that name no data
}

// InspectView names the scheme data of a game open read-only.
type InspectView struct {
	PlayedWith   string `json:"played_with"`   // the data the game was played with
	ReplayedWith string `json:"replayed_with"` // this server's data
}

// ConfigView is the game's configuration, for display.
type ConfigView struct {
	Mode          string  `json:"mode"`
	Objective     string  `json:"objective"`
	Scoring       string  `json:"scoring"`
	MaxRounds     int     `json:"max_rounds"`
	TargetScore   float64 `json:"target_score,omitempty"`
	TimeLimit     string  `json:"time_limit,omitempty"`
	MoveTimeLimit string  `json:"move_time_limit,omitempty"`
	AnswerWithin  int     `json:"answer_within,omitempty"`
	Standard      string  `json:"claim_standard,omitempty"`
	ConcedeOnPass bool    `json:"concede_on_pass,omitempty"`
	AllowOther    bool    `json:"allow_other,omitempty"`
	AnyPremise    bool    `json:"any_premise,omitempty"`
	Extended      bool    `json:"extended,omitempty"` // the game plays the extended schemes (docs/game-rules.md §9)
	Context       string  `json:"context,omitempty"`
	// Weights are the scheme weights the game set (the context's and its
	// own); the others keep the data's.
	Weights         map[string]float64 `json:"weights,omitempty"`
	Moderated       bool               `json:"moderated,omitempty"`
	RequireEvidence bool               `json:"require_evidence,omitempty"`
}

// PlayerState is a seat.
type PlayerState struct {
	ID       string  `json:"id"`
	Kind     string  `json:"kind"`            // human, llm, random, greedy, model, claude
	Model    string  `json:"model,omitempty"` // a model seat's profile
	Score    float64 `json:"score"`
	Side     string  `json:"side,omitempty"`
	Resigned bool    `json:"resigned,omitempty"`
}

// PendingState is the move awaiting the moderator.
type PendingState struct {
	Player      string               `json:"player"`
	Action      nascq.ProposedAction `json:"action"`
	Description string               `json:"description"` // what it would do
	Weight      float64              `json:"weight"`      // the scheme's base weight
}

// StmtState is a statement with the arguments for and against it.
type StmtState struct {
	ID          string   `json:"id"`
	Text        string   `json:"text"`
	Label       string   `json:"label"` // in, out, undecided
	Issue       string   `json:"issue,omitempty"`
	Standard    string   `json:"standard,omitempty"`
	Opposite    string   `json:"opposite,omitempty"`   // the other position of its issue
	Decision    string   `json:"decision,omitempty"`   // accepted or rejected, by the moderator or a concession
	DecidedBy   string   `json:"decided_by,omitempty"` // who decided it: "moderator", or the player who conceded
	Pro         []string `json:"pro"`                  // arguments for it that a player made
	Con         []string `json:"con"`                  // arguments for its opposite
	Questions   []string `json:"questions"`            // question arguments against it
	PremiseOf   []string `json:"premise_of"`           // arguments it is a premise of
	ExceptionOf []string `json:"exception_of"`         // arguments it is an exception of
	Presumed    []string `json:"presumed_by"`          // players whose presumption holds it
	Undercuts   []string `json:"undercuts,omitempty"`
	Explain     string   `json:"explain"`
	// explainRev3 is the explanation the prompt's revisions 1 to 3 print (protocol.go), as the state gave it before
	// 21 December 2026: none for a claim no argument has reached, and every decision the moderator's. Their prompts
	// stay byte for byte as recorded, since a replay compares prompts by digest.
	explainRev3 string
}

// ArgState is an argument a player made (or a question).
type ArgState struct {
	ID         string   `json:"id"`
	Owner      string   `json:"owner"`
	Role       string   `json:"role"` // main or question
	Scheme     string   `json:"scheme"`
	SchemeName string   `json:"scheme_name"`
	Free       bool     `json:"free,omitempty"`
	Weight     float64  `json:"weight"`      // evaluated: 0 if out of force
	BaseWeight float64  `json:"base_weight"` // the weight it was made with
	InForce    bool     `json:"in_force"`
	WhyOut     string   `json:"why_out,omitempty"`
	AnsweredBy string   `json:"answered_by,omitempty"` // for a question: the argument that answered it (it stays in force once answered)
	Conclusion string   `json:"conclusion"`
	Premises   []string `json:"premises"`
	Exceptions []string `json:"exceptions,omitempty"`
	// PremiseTexts and ExceptionTexts read the premises and exceptions as
	// the card shows them, with the conclusion as "C" (GameState.SayIn).
	PremiseTexts   []string `json:"premise_texts,omitempty"`
	ExceptionTexts []string `json:"exception_texts,omitempty"`
	Undercutter    string   `json:"undercutter,omitempty"`
	UndercutBy     []string `json:"undercut_by,omitempty"` // arguments for its undercutter
	Text           string   `json:"text,omitempty"`
	Evidence       []string `json:"evidence,omitempty"`
	// EvidenceRefs are the bindings the argument cites, each with whether
	// it is admitted now; Ungrounded: each was withdrawn since it was cited,
	// and the argument cites no string: it is no longer grounded by admitted
	// evidence (docs/e1-evidence.md, choice 8). The mark changes no label.
	EvidenceRefs []RefState `json:"evidence_refs,omitempty"`
	Ungrounded   bool       `json:"ungrounded,omitempty"`
	// Assumptions are, in a game with a record set, the premises that are
	// its scheme's assumptions, which an offer names as kind assumption
	// (docs/e1-evidence.md, E1.7, B6); listed in no other game.
	Assumptions []string     `json:"assumptions,omitempty"`
	Answers     *AnswerOf    `json:"answers,omitempty"` // the critical question this argument answers
	CQs         []CQOnArg    `json:"cqs"`
	Move        int          `json:"move"` // index of the move that made it in the log, -1 if imported
	Moderation  string       `json:"moderation,omitempty"`
	Kialo       *KialoOrigin `json:"kialo,omitempty"`
}

// AnswerOf says which question an answer argument answers.
type AnswerOf struct {
	Target   string `json:"target"`
	CQ       string `json:"cq"`
	CQName   string `json:"cq_name"`
	Positive bool   `json:"positive"` // a defence
	Locus    string `json:"locus"`
}

// KialoOrigin is where an imported argument came from.
type KialoOrigin struct {
	Location string `json:"location"`
	Claim    string `json:"claim"`
}

// CQOnArg is a critical question asked of an argument's scheme, and what
// players did with it.
type CQOnArg struct {
	CQ       string   `json:"cq"`
	Name     string   `json:"name"`
	Question string   `json:"question"`
	Locus    string   `json:"locus"`
	Stmts    []string `json:"stmts,omitempty"` // the premise or exception (several for "any premise")
	AskedBy  string   `json:"asked_by,omitempty"`
	Open     bool     `json:"open,omitempty"`
	Attacks  []string `json:"attacks,omitempty"`
	Defences []string `json:"defences,omitempty"`
}

// QuestionState is an open question.
type QuestionState struct {
	Asker     string `json:"asker"`
	Owner     string `json:"owner"`
	Target    string `json:"target"`
	CQ        string `json:"cq"`
	Question  string `json:"question"`
	Stmt      string `json:"stmt,omitempty"`
	TurnsLeft int    `json:"turns_left,omitempty"`
	// Words are the asker's own words for the question (the move's text).
	Words string `json:"words,omitempty"`
	// Sources are the sources the asker cited with the question.
	Sources []string `json:"sources,omitempty"`
}

// LogEntry is a line of the game's history.
type LogEntry struct {
	Index    int                `json:"index"`
	Round    int                `json:"round"`
	Player   string             `json:"player"`
	Text     string             `json:"text"`
	Accepted bool               `json:"accepted"`
	Deltas   map[string]float64 `json:"deltas,omitempty"`
	Args     []string           `json:"args,omitempty"`
	NL       string             `json:"nl,omitempty"` // the player's own words

	// The move in parts, for the dialogue view.
	Kind     string   `json:"kind"`             // argue, attack, defend, for, against, question, pass, resign, decide, evidence, rejected, timeout
	Target   string   `json:"target,omitempty"` // the argument the move answers or questions
	Stmt     string   `json:"stmt,omitempty"`   // the statement a move for or against a statement is about
	StmtText string   `json:"stmt_text,omitempty"`
	Parent   string   `json:"parent,omitempty"`   // for such a move: the earliest argument the statement is part of
	CQ       string   `json:"cq,omitempty"`       // the critical question
	CQName   string   `json:"cq_name,omitempty"`  // its name
	Question string   `json:"question,omitempty"` // its text, about the target
	About    string   `json:"about,omitempty"`    // what of the target it is about, in words
	Answer   string   `json:"answer,omitempty"`   // what the move argues (its main argument's conclusion)
	Scheme   string   `json:"scheme,omitempty"`   // the scheme of the main argument
	Reason   string   `json:"reason,omitempty"`   // why a rejected move was rejected
	Effects  []string `json:"effects,omitempty"`  // what the move changed: the claim, arguments in or out of force
}

// MovesState lists, per argument, the critical questions the player to move
// can raise or answer, and with which schemes; plain arguments can be made
// with any scheme (see the metadata).
type MovesState struct {
	Targets map[string][]MoveOption `json:"targets"`
}

// MoveOption is one critical question about one argument (and one premise,
// for questions about any premise).
type MoveOption struct {
	CQ          string   `json:"cq"`
	Locus       string   `json:"locus"`
	Stmt        string   `json:"stmt,omitempty"`
	Question    bool     `json:"question"` // can be asked alone
	Schemes     []string `json:"schemes"`  // can back an answer either way
	AttackType  string   `json:"attack_type"`
	AttackText  string   `json:"attack_text"`
	DefenceText string   `json:"defence_text"`
	// Fixed: for an answer ("attack" or "support") with a scheme whose
	// conclusion has the answer's form, the parts the answer fixes (scheme
	// -> variable -> the value as the board reads it).
	Fixed map[string]map[string]map[string]string `json:"fixed,omitempty"`
}

// buildState renders a session.
func (s *Session) buildState() *State {
	gs := s.GS
	ag := gs.Adapter.Graph
	st := &State{
		ID: s.ID, Version: s.Version, Title: s.Title, Source: s.Source,
		Round: gs.CurrentTurn, Active: gs.ActivePlayer().ID, ActiveAI: s.Seats[gs.ActivePlayerIdx].aiKind(),
		Claim: gs.Claim, Over: gs.Terminated, Rejection: s.lastRejection(), Profile: gs.Profile, Evidence: evidenceView(gs),
		Statements: map[string]*StmtState{}, Arguments: map[string]*ArgState{},
		Roots: []string{}, Questions: []QuestionState{}, Log: []LogEntry{},
	}
	c := gs.Config
	st.Config = ConfigView{Mode: c.Mode, Objective: c.Objective, Scoring: c.Scoring.Model, MaxRounds: c.MaxTurns,
		TargetScore: c.TargetScore, AnswerWithin: c.AnswerWithin, ConcedeOnPass: c.ConcedeOnPass,
		AllowOther: c.AllowOther, AnyPremise: c.AnyPremise, Extended: c.Extended, Context: c.Context, Weights: c.Weights, Moderated: c.Moderated, RequireEvidence: c.RequireEvidence}
	if st.Config.Objective == "" {
		st.Config.Objective = game.ObjectivePoints
	}
	if st.Config.Scoring == "" {
		st.Config.Scoring = game.ScoringMove
	}
	if c.Objective == game.ObjectiveClaim {
		st.Config.Standard = game.StandardName(c.ClaimStandard)
	}
	if c.TimeLimit > 0 {
		st.Config.TimeLimit = c.TimeLimit.String()
	}
	if c.MoveTimeLimit > 0 {
		st.Config.MoveTimeLimit = c.MoveTimeLimit.String()
	}
	o := gs.Outcome()
	st.Verdict = o.Verdict
	if gs.Terminated {
		st.Outcome = o
		st.Verdicts = s.verdicts(s.contexts)
	}
	for i, p := range gs.Players {
		st.Players = append(st.Players, PlayerState{ID: p.ID, Kind: s.Seats[i].Kind, Model: s.Seats[i].Model, Score: p.Score, Side: gs.Side(p.ID), Resigned: p.Resigned})
	}
	if p := gs.Pending; p != nil {
		st.Pending = &PendingState{Player: p.PlayerID, Action: p.Action, Description: s.describeAction(p.Action)}
		if sc := gs.NASCQ.GetScheme(p.Action.SchemeID); sc != nil {
			st.Pending.Weight = gs.MoveWeight(p.Action)
		}
	}

	// Which move made each argument, and what each move answered.
	madeBy := map[string]int{}
	for i, m := range gs.MoveHistory {
		for _, id := range m.ArgIDs {
			madeBy[id] = i
		}
	}
	// The argument that answered each question, by the question's argument.
	answeredBy := map[string]string{}
	for _, q := range gs.Questions {
		if !q.Open() {
			answeredBy[q.ArgID] = q.AnsweredBy
		}
	}

	nodes := map[string]*caes.Statement{} // each statement shown, as the graph has it
	stmt := func(x *caes.Statement) *StmtState {
		if ss, ok := st.Statements[x.Id]; ok {
			return ss
		}
		nodes[x.Id] = x
		ss := &StmtState{ID: x.Id, Text: gs.Say(x.Id), Label: labelName(x.Label), Pro: []string{}, Con: []string{},
			Questions: []string{}, PremiseOf: []string{}, ExceptionOf: []string{}, Presumed: []string{}}
		if x.Issue != nil {
			ss.Issue = x.Issue.Id
			ss.Standard = game.StandardName(x.Issue.Standard)
			for _, p := range x.Issue.Positions {
				if p != x {
					ss.Opposite = p.Id
				}
			}
		}
		if d := gs.Adapter.Decision(x.Id); d != carneades.DecisionUndecided {
			ss.Decision = d
		}
		st.Statements[x.Id] = ss
		return ss
	}

	ids := carneades.SortedKeys(ag.Arguments)
	carneades.SortArgumentIDs(ids)
	for _, id := range ids {
		arg := ag.Arguments[id]
		if arg.Conclusion == nil {
			continue
		}
		role := carneades.ArgumentRole(arg)
		concl := stmt(arg.Conclusion)
		switch role {
		case carneades.RolePresumption:
			if arg.Weight > 0 || arg.Undercutter == nil { // a questioned assertion's presumption is out of force
				concl.Presumed = append(concl.Presumed, ownerOf(arg))
			}
			continue
		case carneades.RoleException:
			if len(arg.Premises) == 1 {
				stmt(arg.Premises[0].Stmt)
			}
			continue
		case carneades.RoleQuestion:
			st.Arguments[id] = &ArgState{ID: id, Owner: ownerOf(arg), Role: role, Scheme: "question", SchemeName: "Question",
				Weight: arg.Weight, InForce: arg.Weight > 0, AnsweredBy: answeredBy[id], Conclusion: arg.Conclusion.Id, Premises: []string{},
				CQs: []CQOnArg{}, Move: idx(madeBy, id)}
			if pos := opposite(arg.Conclusion); pos != nil && !arg.Conclusion.IsUndercutter {
				stmt(pos).Questions = append(stmt(pos).Questions, id)
			}
			if q, _ := arg.Metadata[carneades.QuestionedStatementKey].(string); q != "" && ag.Statements[q] != nil {
				stmt(ag.Statements[q]).Questions = append(stmt(ag.Statements[q]).Questions, id) // a why of an assertion
			}
			continue
		}
		if role == "" && arg.Conclusion.IsUndercutter {
			continue
		}
		as := &ArgState{ID: id, Owner: ownerOf(arg), Role: carneades.RoleMain, SchemeName: gs.SchemeName(arg),
			Weight: arg.Weight, InForce: arg.Weight > 0, Conclusion: arg.Conclusion.Id, Premises: []string{}, CQs: []CQOnArg{},
			Move: idx(madeBy, id)}
		if arg.Scheme != nil {
			as.Scheme = gs.SchemeID(arg)
			as.Free = arg.Scheme.Id == carneades.FreeSchemeID
		}
		as.Text, _ = arg.Metadata["text"].(string)
		as.Evidence, _ = arg.Metadata["evidence"].([]string)
		if refs, _ := arg.Metadata["evidence_refs"].([]string); len(refs) > 0 && gs.Evidence != nil {
			withdrawn := 0
			for _, r := range refs {
				ok := gs.Evidence.Admitted(r)
				as.EvidenceRefs = append(as.EvidenceRefs, RefState{Binding: r, Admitted: ok})
				if !ok {
					withdrawn++
				}
			}
			as.Ungrounded = withdrawn == len(refs) && len(as.Evidence) == 0
		}
		if gs.Evidence != nil {
			as.Assumptions = gs.OfferStatements(id, "assumption")
		}
		if loc, ok := arg.Metadata["kialo_location"].(string); ok {
			cl, _ := arg.Metadata["kialo_claim"].(string)
			as.Kialo = &KialoOrigin{Location: loc, Claim: cl}
		}
		for _, p := range arg.Premises {
			if p.Stmt != nil {
				as.Premises = append(as.Premises, p.Stmt.Id)
				as.PremiseTexts = append(as.PremiseTexts, gs.SayIn(id, p.Stmt.Id))
				ps := stmt(p.Stmt)
				ps.PremiseOf = append(ps.PremiseOf, id)
			}
		}
		if u := arg.Undercutter; u != nil {
			as.Undercutter = u.Id
			for _, x := range u.Args {
				switch carneades.ArgumentRole(x) {
				case carneades.RoleException:
					if len(x.Premises) == 1 {
						e := stmt(x.Premises[0].Stmt)
						as.Exceptions = append(as.Exceptions, e.ID)
						as.ExceptionTexts = append(as.ExceptionTexts, gs.SayIn(id, e.ID))
						e.ExceptionOf = append(e.ExceptionOf, id)
					}
				default:
					as.UndercutBy = append(as.UndercutBy, x.Id)
				}
			}
		}
		if i, ok := madeBy[id]; ok {
			m := gs.MoveHistory[i]
			as.BaseWeight = m.Weight
			as.Moderation = m.Moderation
			if a := m.Action; a.TargetArgID != "" && a.Type != "question" && id == m.ArgIDs[0] {
				// An assertion for an argument's inference defends it (an
				// assertion's argument for the undercutter's opposite).
				as.Answers = &AnswerOf{Target: a.TargetArgID, CQ: a.AnswersCQID,
					Positive: a.Type == "support" || a.Type == game.ActAssert && a.Polarity == "for"}
				if q := gs.NASCQ.GetCQ(a.AnswersCQID); q != nil {
					as.Answers.CQName = q.Name
				}
				if sid := gs.CurrentSchemeID(gs.Adapter.Graph.Arguments[a.TargetArgID]); sid != "" && a.AnswersCQID != "" {
					as.Answers.Locus = gs.NASCQ.LocusOf(a.AnswersCQID, sid).Kind
				}
			}
		} else if arg.Scheme != nil && arg.Scheme.Weight != nil {
			l := caes.Labelling{} // its weight with every premise In
			for _, p := range arg.Premises {
				l[p.Stmt] = caes.In
			}
			as.BaseWeight = arg.Scheme.Weight(arg, l)
		}
		if !as.InForce {
			as.WhyOut = whyOut(gs, arg)
		}
		st.Arguments[id] = as

		// The conclusion's pro, or its opposite's con.
		concl.Pro = append(concl.Pro, id)
		if pos := opposite(arg.Conclusion); pos != nil {
			ps := stmt(pos)
			ps.Con = append(ps.Con, id)
		}
	}
	// Undercutters: which arguments each undercuts.
	for _, id := range ids {
		arg := ag.Arguments[id]
		if arg.Undercutter != nil {
			if us, ok := st.Statements[arg.Undercutter.Id]; ok {
				us.Undercuts = append(us.Undercuts, id)
			}
		}
	}

	// Critical questions on each argument, from the NASCQ and the history.
	for _, id := range ids {
		as := st.Arguments[id]
		if as == nil || as.Role != carneades.RoleMain {
			continue
		}
		for _, q := range gs.NASCQ.GetAskCQs(as.Scheme) {
			l := gs.NASCQ.LocusOf(q.ID, as.Scheme)
			cq := CQOnArg{CQ: q.ID, Name: q.Name, Question: gs.QuestionText(q.ID, id), Locus: l.Kind}
			switch l.Kind {
			case nascq.LocusPremise:
				if l.Pattern == "" { // any premise no other question is about
					covered := gs.NASCQ.CoveredPremises(gs.Bridge(), id, as.Scheme)
					for _, p := range as.Premises {
						if !covered[p] {
							cq.Stmts = append(cq.Stmts, p)
						}
					}
				} else if p := gs.Adapter.PremiseMatching(id, l.Pattern); p != "" {
					cq.Stmts = []string{p}
				}
			case nascq.LocusException:
				if e := gs.Adapter.ExceptionMatching(id, l.Pattern); e != "" {
					cq.Stmts = []string{e}
				}
			}
			for _, m := range gs.MoveHistory {
				if m.Action.TargetArgID != id || m.Action.AnswersCQID != q.ID || len(m.ArgIDs) == 0 {
					continue
				}
				switch m.Action.Type {
				case "question":
					cq.AskedBy = m.PlayerID
				case "attack":
					cq.Attacks = append(cq.Attacks, m.ArgIDs[0])
				case "support":
					cq.Defences = append(cq.Defences, m.ArgIDs[0])
				}
			}
			for _, oq := range gs.Questions {
				if oq.TargetArgID == id && oq.CQID == q.ID && oq.Open() {
					cq.Open = true
				}
			}
			as.CQs = append(as.CQs, cq)
		}
	}

	// Roots: the claim, then conclusions that are nobody's premise. A claim
	// not on the board (none is, since statements are named by the engine's
	// key: docs/c5-item-f.md, K4) is no root.
	var lateClaim *StmtState // the claim, when no argument has put it on the board
	if gs.Claim != "" {
		if _, ok := st.Statements[gs.Claim]; !ok {
			if x := ag.Statements[gs.Claim]; x != nil {
				lateClaim = stmt(x)
			}
		}
		if st.Statements[gs.Claim] != nil {
			st.Roots = append(st.Roots, gs.Claim)
		}
	}
	var roots []string
	for _, id := range ids {
		as := st.Arguments[id]
		if as == nil || as.Role != carneades.RoleMain || as.Answers != nil {
			continue
		}
		c := st.Statements[as.Conclusion]
		root := c.ID
		if strings.HasPrefix(root, "¬") && c.Opposite != "" {
			root = c.Opposite
		}
		if r := st.Statements[root]; r != nil && len(r.PremiseOf) == 0 && len(r.ExceptionOf) == 0 && root != gs.Claim {
			roots = appendNew(roots, root)
		}
	}
	st.Roots = append(st.Roots, roots...)
	st.BoardStatements = append([]string{}, gs.BoardStatements()...)

	// Explanations of the labels, once every statement is in: the claim is added above as a root when no argument
	// has put it on the board yet, and is explained too (the third-party review of 21 December 2026).
	for id, ss := range st.Statements {
		if ss.Decision != "" {
			ss.DecidedBy, _ = decider(gs, ss)
		}
		ss.Explain = explain(gs, ss, nodes[id], false)
		if ss != lateClaim {
			ss.explainRev3 = explain(gs, ss, nodes[id], true)
		}
	}

	for _, q := range gs.Questions {
		if q.Open() {
			qs := QuestionState{Asker: q.Asker, Owner: q.Owner, Target: q.TargetArgID, CQ: q.CQID,
				Question: gs.QuestionText(q.CQID, q.TargetArgID), Stmt: q.LocusStmtID}
			if q.CQID == game.CQWhy { // a why is about a statement, not a question of a scheme
				qs.Question = gs.QuestionAbout(q.CQID, q.TargetArgID, q.LocusStmtID)
			}
			if gs.Config.AnswerWithin > 0 {
				qs.TurnsLeft = q.TurnsLeft
			}
			if q.AskedAt >= 0 && q.AskedAt < len(gs.MoveHistory) {
				if m := gs.MoveHistory[q.AskedAt]; m.PlayerID == q.Asker && (m.Action.Type == "question" || m.Action.Type == "why") {
					qs.Words = strings.TrimSpace(m.Action.Text)
					qs.Sources = m.Action.Evidence
				}
			}
			st.Questions = append(st.Questions, qs)
		}
	}
	for i, m := range gs.MoveHistory {
		st.Log = append(st.Log, logEntry(gs, i, m, madeBy))
	}
	st.CanMove = !gs.Terminated && gs.Pending == nil && st.ActiveAI == "" && !s.thinking && s.inspectedWith == ""
	if s.legacyReplayedWith != "" {
		st.Legacy = &LegacyView{ReplayedWith: s.legacyReplayedWith, Moves: s.legacyMoves}
	}
	if s.inspectedWith != "" {
		st.Inspect = &InspectView{PlayedWith: s.dataHash, ReplayedWith: s.inspectedWith}
	}
	st.Thinking = s.thinking
	st.Notes = append([]Note{}, s.Notes...)
	if i := gs.ActivePlayerIdx; i >= 0 && i < len(s.Seats) {
		st.SeatKind = s.Seats[i].Kind
	}
	st.SavedTo = s.SavedTo
	if s.SavedTo != "" {
		st.SavedRel = "games/" + filepath.Base(s.SavedTo)
	}
	st.SaveError, st.Unsaved = s.saveErr, s.saveErr != ""
	return st
}

// stateFor is the state as the role sees it: where and why the game is or
// is not saved is the owner's (the folder names their computer's user).
func (s *Session) stateFor(who role) *State {
	st := s.buildState()
	if !who.owner {
		st.SavedTo, st.SavedRel, st.SaveError = "", "", ""
	}
	return st
}

// moves lists the critical questions the player to move can raise or answer
// about the argument target.
func moves(gs *game.GameState, target string) []MoveOption {
	ms := &MovesState{Targets: map[string][]MoveOption{}}
	index := map[string]int{}
	for _, t := range gs.EnumerateActions([]string{target}) {
		if t.TargetArgID == "" {
			continue
		}
		key := t.TargetArgID + "|" + t.AnswersCQID + "|" + t.LocusStmtID
		i, ok := index[key]
		if !ok {
			opt := MoveOption{CQ: t.AnswersCQID, Locus: t.Locus.Kind, Stmt: t.LocusStmtID, AttackType: t.Locus.AttackType(), Schemes: []string{}}
			att, def := t, t
			att.Type, def.Type = "attack", "support"
			opt.AttackText = gs.AnswerText(att)
			opt.DefenceText = gs.AnswerText(def)
			ms.Targets[t.TargetArgID] = append(ms.Targets[t.TargetArgID], opt)
			i = len(ms.Targets[t.TargetArgID]) - 1
			index[key] = i
		}
		opt := &ms.Targets[t.TargetArgID][i]
		switch t.Type {
		case "question":
			opt.Question = true
		default:
			opt.Schemes = appendNew(opt.Schemes, t.SchemeID)
			if len(t.Fixed) > 0 {
				if opt.Fixed == nil {
					opt.Fixed = map[string]map[string]map[string]string{}
				}
				if opt.Fixed[t.Type] == nil {
					opt.Fixed[t.Type] = map[string]map[string]string{}
				}
				words := map[string]string{}
				for v, val := range t.Fixed {
					words[v] = gs.SayValue(val)
				}
				opt.Fixed[t.Type][t.SchemeID] = words
			}
		}
	}
	if ms.Targets[target] == nil {
		return []MoveOption{}
	}
	return ms.Targets[target]
}

// StmtMoves are the moves about one statement: arguments for and against it,
// with the schemes that can conclude it (or its opposite), and the
// challenges that can be put to it as a premise of an argument.
type StmtMoves struct {
	Stmt         string       `json:"stmt"`
	Text         string       `json:"text"`
	Opposite     string       `json:"opposite,omitempty"`
	OppositeText string       `json:"opposite_text,omitempty"`
	For          []StmtScheme `json:"for"`
	Against      []StmtScheme `json:"against"`
	Challenges   []Challenge  `json:"challenges"`
}

// StmtScheme is a scheme that can argue for or against a statement, with the
// values the statement fixes (variable -> term, and as the board reads it).
type StmtScheme struct {
	Scheme    string            `json:"scheme"`
	Fixed     map[string]string `json:"fixed,omitempty"`
	FixedText map[string]string `json:"fixed_text,omitempty"`
}

// Challenge is a critical question (the generic challenge, or one of the
// scheme's own) that can be asked about the statement as a premise of an
// argument.
type Challenge struct {
	Arg      string `json:"arg"`
	Owner    string `json:"owner"`
	CQ       string `json:"cq"`
	Name     string `json:"name"`
	Question string `json:"question"`
}

// stmtMoves lists the moves about a statement.
func stmtMoves(gs *game.GameState, stmtID string) *StmtMoves {
	sm := &StmtMoves{Stmt: stmtID, Text: gs.Say(stmtID), For: []StmtScheme{}, Against: []StmtScheme{}, Challenges: []Challenge{}}
	if info := gs.Bridge().Statement(stmtID); info.Opposite != "" {
		sm.Opposite, sm.OppositeText = info.Opposite, gs.Say(info.Opposite)
	}
	for _, t := range gs.NASCQ.EnumerateStatementActions(gs.Bridge(), []string{stmtID}) {
		ss := StmtScheme{Scheme: t.SchemeID, Fixed: t.Fixed}
		for v, val := range t.Fixed {
			if ss.FixedText == nil {
				ss.FixedText = map[string]string{}
			}
			ss.FixedText[v] = gs.SayValue(val)
		}
		if t.Type == "support" {
			sm.For = append(sm.For, ss)
		} else {
			sm.Against = append(sm.Against, ss)
		}
	}
	var argIDs []string
	for id, arg := range gs.Adapter.Graph.Arguments {
		if carneades.IsAttackable(arg) {
			for _, p := range arg.Premises {
				if p.Stmt != nil && p.Stmt.Id == stmtID {
					argIDs = append(argIDs, id)
				}
			}
		}
	}
	carneades.SortArgumentIDs(argIDs)
	for _, t := range gs.EnumerateActions(argIDs) {
		if t.Type == "question" && t.LocusStmtID == stmtID {
			sm.Challenges = append(sm.Challenges, Challenge{Arg: t.TargetArgID, Owner: ownerOf(gs.Adapter.Graph.Arguments[t.TargetArgID]),
				CQ: t.AnswersCQID, Name: t.CQName, Question: gs.QuestionAbout(t.AnswersCQID, t.TargetArgID, stmtID)})
		}
	}
	return sm
}

// explain says in a sentence why a statement has its label; x is the
// statement as the graph has it. With rev3 it gives the wording of before
// 21 December 2026, in which every decision is the moderator's (explainRev3).
func explain(gs *game.GameState, ss *StmtState, x *caes.Statement, rev3 bool) string {
	who, conceded := decider(gs, ss)
	if rev3 {
		conceded = ""
	}
	switch {
	case ss.Decision == carneades.DecisionAccepted && conceded == ss.ID:
		return fmt.Sprintf("Conceded by %s.", who)
	case ss.Decision == carneades.DecisionRejected && conceded != "" && conceded == ss.Opposite:
		return fmt.Sprintf("Rejected: %s conceded its opposite, and accepting a statement rejects its complement.", who)
	case ss.Decision == carneades.DecisionAccepted:
		return "Accepted by the moderator."
	case ss.Decision == carneades.DecisionRejected:
		return "Rejected by the moderator."
	}
	if ss.Issue != "" {
		// Each side is the strongest argument in force that concludes that
		// position, whatever its role: a player's argument, a presumption,
		// a question (which concludes the opposite of the premise it asks
		// about, or the undercutter of the argument whose inference it asks
		// about) or an exception's argument (which concludes an undercutter).
		var opp *caes.Statement
		if x != nil {
			opp = opposite(x)
		}
		pro, wp, forIt := strongestInForce(x)
		con, wc, againstIt := strongestInForce(opp)
		side := func(name string, w float64, found bool) string {
			if !found {
				return "nothing in force"
			}
			return fmt.Sprintf("%s (%.2f)", name, w)
		}
		verdict := map[string]string{"in": "it wins", "out": "it does not win", "undecided": "undecided"}[ss.Label]
		if ss.Label == "out" && forIt && againstIt && wp == wc {
			verdict = "a tie: neither side wins"
		}
		return fmt.Sprintf("At issue under %s: for it %s, against it %s; %s.", ss.Standard, side(pro, wp, forIt), side(con, wc, againstIt), verdict)
	}
	// best is the strongest of the arguments in force among args.
	best := func(args []string) (string, float64) {
		id, w := "", 0.0
		for _, a := range args {
			if arg := gs.Adapter.Graph.Arguments[a]; arg != nil && inForce(arg) && (id == "" || arg.Weight > w) {
				id, w = a, arg.Weight
			}
		}
		return id, w
	}
	switch ss.Label {
	case "in":
		if id, w := best(ss.Pro); id != "" {
			return fmt.Sprintf("Argued by %s (weight %.2f), which is in force.", id, w)
		}
		if len(ss.Presumed) > 0 {
			return "Presumed: it holds until someone attacks or questions it."
		}
		return "Assumed."
	case "out":
		if len(ss.Pro) > 0 {
			return "No argument for it is in force."
		}
		if len(ss.ExceptionOf) > 0 {
			return "An exception: it holds only if someone argues for it."
		}
		return "Nobody has argued for it."
	}
	return "Undecided."
}

// decider says who made a statement's decision, from the history: the last decision about the statement or its
// opposite is the one in force, since a moderator may decide after a concession. It is the moderator
// (game.ModeratorID) and "", or the player who conceded and the statement they conceded (the statement itself, or
// for a rejected statement its opposite: accepting a statement rejects its complement). A statement decided
// before any move in the history is the moderator's.
func decider(gs *game.GameState, ss *StmtState) (who, conceded string) {
	about := func(id string) bool { return id != "" && (id == ss.ID || id == ss.Opposite) }
	for i := len(gs.MoveHistory) - 1; i >= 0; i-- {
		m := &gs.MoveHistory[i]
		switch {
		case m.Rejection != "":
			continue // a refused move decided nothing
		case m.PlayerID == game.ModeratorID && m.Decision != "" && about(m.DecisionStmt):
			return game.ModeratorID, ""
		case m.Action.Type == game.ActConcede && about(m.Action.TargetStmtID):
			return m.PlayerID, m.Action.TargetStmtID
		}
	}
	return game.ModeratorID, ""
}

// whyOut says why an argument is out of force.
func whyOut(gs *game.GameState, arg *caes.Argument) string {
	if u := arg.Undercutter; u != nil && u.Label == caes.In {
		return "undercut: " + gs.Say(u.Id)
	}
	var out []string
	for _, p := range arg.Premises {
		if p.Stmt != nil && p.Stmt.Label != caes.In {
			out = append(out, gs.Say(p.Stmt.Id))
		}
	}
	if len(out) > 0 {
		return "premise not In: " + strings.Join(out, "; ")
	}
	return ""
}

// inForce reports whether an argument is in force on the board as last
// evaluated: each of its premises is In, and its undercutter, if it has one,
// is Out (one that is In, or still undecided, leaves it no weight).
func inForce(arg *caes.Argument) bool {
	if u := arg.Undercutter; u != nil && u.Label != caes.Out {
		return false
	}
	for _, p := range arg.Premises {
		if p.Stmt == nil || p.Stmt.Label != caes.In {
			return false
		}
	}
	return true
}

// strongestInForce names the strongest argument in force that concludes the
// statement, whatever its role, and gives its evaluated weight; found is
// false when none is in force. Of arguments of equal weight, the first made
// is named.
func strongestInForce(s *caes.Statement) (name string, weight float64, found bool) {
	if s == nil {
		return "", 0, false
	}
	byID := map[string]*caes.Argument{}
	var ids []string
	for _, arg := range s.Args {
		if arg != nil && inForce(arg) {
			byID[arg.Id] = arg
			ids = append(ids, arg.Id)
		}
	}
	carneades.SortArgumentIDs(ids)
	for _, id := range ids {
		if arg := byID[id]; !found || arg.Weight > weight {
			name, weight, found = sideName(arg), arg.Weight, true
		}
	}
	return name, weight, found
}

// sideName is how the sentence of a statement at issue names an argument on
// one of its sides: a presumption as such (the board lists no presumption as
// an argument), a question or an exception's argument by its role and id, any
// other argument by its id.
func sideName(arg *caes.Argument) string {
	switch carneades.ArgumentRole(arg) {
	case carneades.RolePresumption:
		return "presumption"
	case carneades.RoleQuestion:
		return "question " + arg.Id
	case carneades.RoleException:
		return "exception " + arg.Id
	}
	return arg.Id
}

func opposite(s *caes.Statement) *caes.Statement {
	if s.Issue == nil || len(s.Issue.Positions) != 2 {
		return nil
	}
	if s.Issue.Positions[0] == s {
		return s.Issue.Positions[1]
	}
	return s.Issue.Positions[0]
}

func ownerOf(arg *caes.Argument) string {
	o, _ := arg.Metadata["owner"].(string)
	return o
}

func labelName(l caes.Label) string {
	switch l {
	case caes.In:
		return "in"
	case caes.Out:
		return "out"
	}
	return "undecided"
}

func idx(m map[string]int, id string) int {
	if i, ok := m[id]; ok {
		return i
	}
	return -1
}

func appendNew(list []string, x string) []string {
	for _, y := range list {
		if y == x {
			return list
		}
	}
	return append(list, x)
}

// sortedStrings returns the strings sorted.
func sortedStrings(xs []string) []string {
	out := append([]string{}, xs...)
	sort.Strings(out)
	return out
}

// logEntry is a move of the history, in parts and in words.
func logEntry(gs *game.GameState, i int, m game.Move, madeBy map[string]int) LogEntry {
	a := m.Action
	// A move about statements may make no argument (a concession, a revealed
	// premise, an assertion with no target or of its target itself,
	// docs/game-rules.md §10-§11): it was played unless it was refused, as the
	// loader reads it (load.go).
	e := LogEntry{Index: i, Round: m.TurnNumber, Player: m.PlayerID, Text: gs.DescribeMove(m),
		Accepted: len(m.ArgIDs) > 0 || m.Abstained || m.Resigned || a.Type == "decide" || m.Evidence != nil ||
			game.IsStatementAct(a.Type) && m.Rejection == "",
		Deltas: m.ScoreDeltas, Args: m.ArgIDs, NL: a.Text, Target: a.TargetArgID, CQ: a.AnswersCQID}
	if q := gs.NASCQ.GetCQ(a.AnswersCQID); q != nil {
		e.CQName = q.Name
		if a.TargetArgID != "" {
			e.Question = gs.QuestionAbout(a.AnswersCQID, a.TargetArgID, a.TargetPremiseID)
		}
	}
	switch {
	case a.Type == "decide":
		e.Kind = "decide"
	case m.Evidence != nil:
		e.Kind = "evidence"
	case m.Resigned:
		e.Kind = "resign"
	case m.TimedOut:
		e.Kind = "timeout"
	case m.Abstained:
		e.Kind = "pass"
	case !e.Accepted:
		e.Kind, e.Reason = "rejected", m.Rejection
		if e.Reason == "" && m.Moderation != "" {
			e.Reason = m.Moderation
		}
		e.Text = fmt.Sprintf("%s's move was rejected", m.PlayerID)
		if e.Reason != "" {
			e.Text += ": " + e.Reason
		}
	case a.Type == game.ActWhy:
		e.Kind, e.CQ = "question", game.CQWhy
		e.Question = gs.QuestionAbout(game.CQWhy, "", a.TargetStmtID)
	case a.Type == game.ActConcede, a.Type == game.ActReveal:
		e.Kind = a.Type
	case a.Type == game.ActAssert && a.TargetStmtID != "":
		// An assertion for or against a statement: as an argument for or
		// against it reads.
		e.Kind = a.Polarity
		e.Stmt, e.StmtText = a.TargetStmtID, gs.Say(a.TargetStmtID)
		e.Parent = partOf(gs, a.TargetStmtID, m.ArgIDs)
	case a.Type == game.ActAssert && a.TargetArgID != "":
		e.Kind = map[string]string{"for": "defend", "against": "attack"}[a.Polarity]
	case a.Type == game.ActAssert:
		e.Kind = "assert"
	case a.TargetStmtID != "":
		e.Kind = map[string]string{"support": "for", "attack": "against"}[a.Type]
		e.Stmt, e.StmtText = a.TargetStmtID, gs.Say(a.TargetStmtID)
		e.Parent = partOf(gs, a.TargetStmtID, m.ArgIDs)
	case a.Type == "question":
		e.Kind = "question"
	case a.Type == "attack":
		e.Kind = "attack"
	case a.TargetArgID != "":
		e.Kind = "defend"
	default:
		e.Kind = "argue"
	}
	if len(m.ArgIDs) > 0 && e.Kind != "question" {
		main := gs.Adapter.Graph.Arguments[m.ArgIDs[0]]
		if main != nil && main.Conclusion != nil {
			e.Answer = gs.Say(main.Conclusion.Id)
			e.Scheme = gs.SchemeName(main)
		}
	}
	if a.TargetArgID != "" && a.AnswersCQID != "" {
		if t := gs.Adapter.Graph.Arguments[a.TargetArgID]; t != nil && t.Scheme != nil {
			if sid := gs.CurrentSchemeID(t); sid != "" {
				e.About = aboutWords(gs.NASCQ.LocusOf(a.AnswersCQID, sid).Kind)
			}
		}
	}
	if e.Accepted {
		e.Effects = effects(gs, m, madeBy)
	}
	return e
}

// partOf returns the earliest argument made by a move, other than those in
// mine, that has the statement as its conclusion or a premise.
func partOf(gs *game.GameState, stmtID string, mine []string) string {
	skip := map[string]bool{}
	for _, id := range mine {
		skip[id] = true
	}
	for _, m := range gs.MoveHistory {
		for _, id := range m.ArgIDs {
			arg := gs.Adapter.Graph.Arguments[id]
			if arg == nil || skip[id] || carneades.ArgumentRole(arg) != carneades.RoleMain {
				continue
			}
			if arg.Conclusion != nil && arg.Conclusion.Id == stmtID {
				return id
			}
			for _, p := range arg.Premises {
				if p.Stmt != nil && p.Stmt.Id == stmtID {
					return id
				}
			}
		}
	}
	return ""
}

func aboutWords(locus string) string {
	return map[string]string{nascq.LocusPremise: "a premise", nascq.LocusException: "an exception",
		nascq.LocusConclusion: "the conclusion", nascq.LocusArgument: "the inference"}[locus]
}

// effects says what a move changed: the claim's label, and which arguments
// that were already on the board went out of force or came back into it.
// An argument is in force when its premises are In and its undercutter is
// not (exceptions undercut).
func effects(gs *game.GameState, m game.Move, madeBy map[string]int) []string {
	var out []string
	before, after := m.LabelsBefore, m.LabelsAfter
	if before == nil || after == nil {
		return nil
	}
	if c := gs.Claim; c != "" {
		if b, a := before[c], after[c]; b != a {
			out = append(out, fmt.Sprintf("The claim is now %s (it was %s).", strings.ToUpper(labelName(a)), labelName(b)))
		}
	}
	mine := map[string]bool{}
	for _, id := range m.ArgIDs {
		mine[id] = true
	}
	inForce := func(arg *caes.Argument, labels map[string]caes.Label) bool {
		for _, p := range arg.Premises {
			if p.Stmt != nil && labels[p.Stmt.Id] != caes.In {
				return false
			}
		}
		return arg.Undercutter == nil || labels[arg.Undercutter.Id] != caes.In
	}
	var ids []string
	for id := range madeBy {
		ids = append(ids, id)
	}
	carneades.SortArgumentIDs(ids)
	for _, id := range ids {
		arg := gs.Adapter.Graph.Arguments[id]
		if arg == nil || mine[id] || carneades.ArgumentRole(arg) != carneades.RoleMain {
			continue
		}
		if _, existed := before[arg.Conclusion.Id]; !existed {
			continue
		}
		b, a := inForce(arg, before), inForce(arg, after)
		switch {
		case b && !a:
			out = append(out, fmt.Sprintf("%s (%s's) no longer holds.", id, ownerOf(arg)))
		case !b && a:
			out = append(out, fmt.Sprintf("%s (%s's) holds again.", id, ownerOf(arg)))
		}
	}
	return out
}
