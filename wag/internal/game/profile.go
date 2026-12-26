package game

// The game's profile (decision D094 (b), applying D089, D091 and D092; D063
// says why no agent may pass unchecked): who deliberates, the actions argued
// about with who performs each, and the situation the alternatives are
// compared in. A game made since step C5.2 has one; a game whose record has
// none (made before it) plays as it was made.

import (
	"encoding/json"
	"errors"
	"fmt"
	"regexp"
	"sort"
	"strings"

	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/language"
	"github.com/yourorg/wag/internal/nascq"
)

// Profile is a game's profile.
type Profile struct {
	// Agent is the actor who deliberates: the one a recommendation
	// should_be_performed(A) is addressed to (D063), and the P of the schemes
	// with an agent place.
	Agent string `json:"agent"`
	// Actors are the parties the game knows, the agent among them.
	Actors []ProfileActor `json:"actors"`
	// Actions are the actions argued about, each with its one actor and its
	// aliases (D091, D092). A move adds the actions it declares.
	Actions []ProfileAction `json:"actions,omitempty"`
	// Situation is the situation the alternatives are compared in (D089: the
	// current one, fixed for the game). It is shown and recorded, not checked
	// move by move.
	Situation string `json:"situation"`
	// Contraries are a case record's value words (D138, D167): good and bad,
	// and each pair of predicates it declares contraries, each word with its
	// contraries. nil for a profile not made from a case record. S9 reads
	// them (ValueReadings): "O is in the group G", instance(O,G), says what
	// "O is G", G(O), says, of a value word G.
	Contraries map[string][]string `json:"contraries,omitempty"`
	// Source says where the profile came from: "case:<id>" for a case
	// record, "" when it was asked or defaulted.
	Source string `json:"source,omitempty"`
}

// ProfileActor is a party of the game.
type ProfileActor struct {
	ID   string `json:"id"`
	Text string `json:"text,omitempty"`
}

// ProfileAction is an action argued about.
type ProfileAction struct {
	ID      string   `json:"id"`
	Actor   string   `json:"actor"`
	Aliases []string `json:"aliases,omitempty"`
}

// DefaultAgent is the agent of a profile no one gave.
const DefaultAgent = "decider"

// DefaultProfile is the profile a game has when none is given: an agent who
// decides, no action yet, the present situation. The board shows it.
func DefaultProfile() *Profile {
	return &Profile{
		Agent:     DefaultAgent,
		Actors:    []ProfileActor{{ID: DefaultAgent, Text: "the one who decides whether to take the actions argued about"}},
		Situation: "the present one",
	}
}

// caseRecord is the part of a case record (format wag-case/1,
// docs/annotation-records.md) a profile is made from.
type caseRecord struct {
	Format string `json:"format"`
	ID     string `json:"id"`
	Thesis struct {
		Action string `json:"action"`
	} `json:"thesis"`
	DefaultContext string `json:"default_context"`
	Contexts       []struct {
		ID   string `json:"id"`
		Text string `json:"text"`
	} `json:"contexts"`
	Actors     []ProfileActor  `json:"actors"`
	Actions    []ProfileAction `json:"actions"`
	Contraries [][]string      `json:"contraries"`
}

// ProfileFromCase makes a profile from a case record: its actors and
// actions; its agent, the thesis action's actor; its situation, the default
// context's text.
//
// A thesis of value or of fact states its formula and no action (D140 (d);
// docs/annotation-records.md §3). It is played since the owner's decision of
// 10 December 2026: a persuasion dialogue starts from a claim to be proved,
// whatever its subject matter (Gordon, Prakken and Walton 2007, p. 4, n. 2;
// Walton 1998, p. 37). Its agent is the default one, added to the case's
// actors unless the case names it; its actors, actions and situation are
// read as a policy's. A thesis of policy with no action, one of value or
// fact that names an action, and a kind that is none of the three are
// refused.
func ProfileFromCase(b []byte) (*Profile, error) {
	var c caseRecord
	if err := json.Unmarshal(b, &c); err != nil {
		return nil, fmt.Errorf("the case record: %v", err)
	}
	if c.Format != "wag-case/1" {
		return nil, fmt.Errorf("the case record's format is %q, not wag-case/1", c.Format)
	}
	kind, err := thesisKind(b)
	if err != nil {
		return nil, err
	}
	p := &Profile{Actors: c.Actors, Actions: c.Actions, Source: "case:" + c.ID}
	if kind == "policy" {
		for _, a := range c.Actions {
			if a.ID == c.Thesis.Action {
				p.Agent = a.Actor
			}
		}
		if p.Agent == "" {
			return nil, fmt.Errorf("the case record's thesis action %q is none of its actions", c.Thesis.Action)
		}
	} else {
		if c.Thesis.Action != "" {
			return nil, fmt.Errorf("the case record's thesis is of %s, which states no action, but it names one, %q (D140)", kind, c.Thesis.Action)
		}
		p.Agent = DefaultAgent
		named := false
		for _, a := range c.Actors {
			named = named || a.ID == DefaultAgent
		}
		if !named {
			p.Actors = append(append([]ProfileActor(nil), c.Actors...), DefaultProfile().Actors...)
		}
	}
	for _, x := range c.Contexts {
		if x.ID == c.DefaultContext {
			p.Situation = x.Text
		}
	}
	if p.Situation == "" {
		return nil, fmt.Errorf("the case record's default context %q is none of its contexts", c.DefaultContext)
	}
	// Its value words (D138, D167): good and bad, contraries whether declared
	// or not, and each pair it declares, both ways, as validate.py's R20 and
	// annotate's Case read them.
	p.Contraries = map[string][]string{"good": {"bad"}, "bad": {"good"}}
	for _, pair := range c.Contraries {
		if len(pair) != 2 || pair[0] == "" || pair[1] == "" || pair[0] == pair[1] {
			return nil, fmt.Errorf("the case record's contraries are not pairs of two different predicates: %q", pair)
		}
		for i := 0; i < 2; i++ {
			if !containsString(p.Contraries[pair[i]], pair[1-i]) {
				p.Contraries[pair[i]] = append(p.Contraries[pair[i]], pair[1-i])
			}
		}
	}
	return p, p.Check()
}

// ValueReadings are the statements an argument may conclude in stmt's stead
// by the case's value words (D167, the owner, 13 December 2026): of G(x),
// G a value word, instance(x,G), "x is in the group G", which says what
// "x is G" says (Walton 2006, p. 137: argument from verbal classification
// concludes "a has property G"; the catalogue writes classes in place of
// properties); of ¬G(x), instance(x,H) for each contrary H of G, as a
// contrary attacks the statement (D138). None of any other statement, nor
// for a profile not made from a case record. S9 tries them after the
// statement itself (graphBridge.Fits).
func (p *Profile) ValueReadings(stmt string) []string {
	if p == nil || len(p.Contraries) == 0 {
		return nil
	}
	s := strings.Join(strings.Fields(stmt), "")
	neg := strings.HasPrefix(s, "¬")
	s = strings.TrimPrefix(s, "¬")
	open := strings.Index(s, "(")
	if open <= 0 || !strings.HasSuffix(s, ")") {
		return nil
	}
	word, x := s[:open], s[open+1:len(s)-1]
	if x == "" || strings.ContainsAny(x, "(),¬") {
		return nil
	}
	others, ok := p.Contraries[word]
	if !ok {
		return nil
	}
	if !neg {
		return []string{"instance(" + x + "," + word + ")"}
	}
	var out []string
	for _, h := range others {
		out = append(out, "instance("+x+","+h+")")
	}
	return out
}

// thesisKind is a case record's thesis's kind: policy, value or fact (D140
// (d)), and policy where the thesis names none. It is read by its name as
// written, as the Go check (annotate's Case.readKind), validate.py and the
// replay read it, so that all four take a case record for the same kind; a
// kind that is none of the three, null among them, is refused, as they
// refuse it. A record that does not read, or whose thesis is neither an
// object nor null, is refused, not read as a thesis of policy (CODE-10 of
// the review of 24 December 2026: the read errors were dropped; its caller,
// ProfileFromCase, had refused such a record already).
func thesisKind(b []byte) (string, error) {
	var top, thesis map[string]json.RawMessage
	if err := json.Unmarshal(b, &top); err != nil {
		return "", fmt.Errorf("the case record: %v", err)
	}
	if raw, ok := top["thesis"]; ok {
		if err := json.Unmarshal(raw, &thesis); err != nil { // null is none: a thesis that names no kind
			return "", fmt.Errorf("the case record's thesis is not an object: %v", err)
		}
	}
	raw, ok := thesis["kind"]
	if !ok {
		return "policy", nil
	}
	var kind any
	_ = json.Unmarshal(raw, &kind) // raw is one JSON value, read whole above
	if s, _ := kind.(string); s == "policy" || s == "value" || s == "fact" {
		return s, nil
	}
	return "", fmt.Errorf("the case record's thesis's kind is %s, not policy, value or fact (D140)", raw)
}

// ErrNamesNothing marks a name that names nothing (no letter or digit): an
// actor's, an action's or an alias of a profile or of a declaration. The
// game refuses such names since 2026-11-27, and a server that loads a game
// recorded with one says what build replays it (docs/game-rules.md).
var ErrNamesNothing = errors.New("names nothing (no letter or digit)")

// checkError is what Check reports, ErrNamesNothing if a name it reports
// names nothing.
type checkError struct {
	msg      string
	nameless bool
}

func (e *checkError) Error() string        { return e.msg }
func (e *checkError) Is(target error) bool { return e.nameless && target == ErrNamesNothing }

// Check reports what makes a profile unusable: an agent that is no actor,
// an action without a known actor, an id or alias given twice, a name that
// names nothing.
func (p *Profile) Check() error {
	var errs []string
	nameless := false
	actors := map[string]bool{}
	for _, a := range p.Actors {
		if language.NamesNothing(a.ID) { // blank, punctuation or invisible: no name
			errs = append(errs, fmt.Sprintf("an actor whose id, %q, names nothing (no letter or digit)", a.ID))
			nameless = true
		} else if actors[a.ID] {
			errs = append(errs, fmt.Sprintf("the actor %s twice", a.ID))
		}
		actors[a.ID] = true
	}
	if !actors[p.Agent] {
		errs = append(errs, fmt.Sprintf("the agent %q is none of the actors", p.Agent))
	}
	names := map[string]string{} // by the atom the board names it with
	ids := map[string]bool{}
	for _, a := range p.Actions {
		if ids[carneades.TextToAtom(a.ID)] {
			errs = append(errs, fmt.Sprintf("the action %s twice", a.ID))
		}
		ids[carneades.TextToAtom(a.ID)] = true
		if !actors[a.Actor] {
			errs = append(errs, fmt.Sprintf("the action %s: its actor %q is none of the actors", a.ID, a.Actor))
		}
		for _, n := range append([]string{a.ID}, a.Aliases...) {
			if language.NamesNothing(n) {
				errs = append(errs, fmt.Sprintf("the action %q has a name, %q, that names nothing (no letter or digit)", a.ID, n))
				nameless = true
				continue
			}
			if o, ok := names[carneades.TextToAtom(n)]; ok && o != a.ID {
				errs = append(errs, fmt.Sprintf("%s names both %s and %s", n, o, a.ID))
			}
			names[carneades.TextToAtom(n)] = a.ID
		}
	}
	if len(errs) > 0 {
		sort.Strings(errs)
		return &checkError{msg: "the profile: " + strings.Join(errs, "; "), nameless: nameless}
	}
	return nil
}

// Action returns the action a name (an id or an alias) names. Names are
// compared as the board writes them, as atoms (carneades.TextToAtom): "tax
// meat", "Tax-Meat" and tax_meat name one statement, so one action.
func (p *Profile) Action(name string) (*ProfileAction, bool) {
	atom := carneades.TextToAtom(name)
	for i := range p.Actions {
		a := &p.Actions[i]
		if carneades.TextToAtom(a.ID) == atom {
			return a, true
		}
		for _, al := range a.Aliases {
			if carneades.TextToAtom(al) == atom {
				return a, true
			}
		}
	}
	return nil, false
}

// Comparisons are the ways an alternative can be better (D089): it reaches
// the goal more surely, sooner, or at lower cost.
var Comparisons = []string{"surely", "sooner", "cheaper"}

// declared returns a copy of the profile with a move's declarations added,
// or why they cannot be. A declaration names its actor (D094 (b): "a
// journaled move declares an action with its actor"): an actor nobody named
// would let any agent pass (D063). A move declares only the actions it
// argues about (argued: the atoms of the values its action places take),
// in the move that first argues about each. A declaration of an action the
// profile already holds, with the same actor, declares nothing new but the
// aliases it adds; with another actor it is refused.
func (p *Profile) declared(decls []nascq.ActionDecl, argued map[string]bool) (*Profile, error) {
	q := p.clone()
	for _, d := range decls {
		d.ID, d.Actor = strings.TrimSpace(d.ID), strings.TrimSpace(d.Actor)
		if language.NamesNothing(d.ID) {
			return nil, fmt.Errorf("P1: a declared action's id, %q, names nothing (no letter or digit)", d.ID)
		}
		if d.Actor == "" {
			return nil, fmt.Errorf("P1: the declaration of %s names its actor, one of %s (D094 (b))", d.ID, strings.Join(q.actorIDs(), ", "))
		}
		actor, ok := q.actorID(d.Actor)
		if !ok {
			return nil, fmt.Errorf("P1: the declaration of %s names the actor %s, none of %s", d.ID, d.Actor, strings.Join(q.actorIDs(), ", "))
		}
		names := append([]string{d.ID}, d.Aliases...)
		bound := false
		for _, n := range names {
			bound = bound || argued[carneades.TextToAtom(n)]
		}
		if !bound {
			return nil, fmt.Errorf("P1: the move declares %s but argues about no such action: a move declares the actions it argues about (D094 (b))", d.ID)
		}
		var known *ProfileAction
		for _, n := range names {
			a, ok := q.Action(n)
			switch {
			case !ok:
			case known != nil && a.ID != known.ID:
				return nil, fmt.Errorf("P1: %s is already declared (the action %s)", n, a.ID)
			default:
				known = a
			}
		}
		if known == nil {
			q.Actions = append(q.Actions, ProfileAction{ID: d.ID, Actor: actor, Aliases: d.Aliases})
			continue
		}
		if known.Actor != actor {
			return nil, fmt.Errorf("P1: %s is already declared, as %s's action (the action %s), not %s's", d.ID, known.Actor, known.ID, actor)
		}
		for _, n := range names {
			if _, ok := q.Action(n); !ok {
				known.Aliases = append(known.Aliases, n)
			}
		}
	}
	if err := q.Check(); err != nil {
		return nil, fmt.Errorf("P1: %v", err)
	}
	return q, nil
}

// actorID returns the id of the actor a name names, compared as atoms, as
// actions' names are.
func (p *Profile) actorID(name string) (string, bool) {
	atom := carneades.TextToAtom(name)
	for _, a := range p.Actors {
		if carneades.TextToAtom(a.ID) == atom {
			return a.ID, true
		}
	}
	return "", false
}

// actorIDs are the profile's actors' ids, in order.
func (p *Profile) actorIDs() []string {
	var out []string
	for _, a := range p.Actors {
		out = append(out, a.ID)
	}
	return out
}

func (p *Profile) clone() *Profile {
	q := *p
	q.Actors = append([]ProfileActor(nil), p.Actors...)
	q.Actions = make([]ProfileAction, len(p.Actions))
	for i, a := range p.Actions {
		a.Aliases = append([]string(nil), a.Aliases...)
		q.Actions[i] = a
	}
	return &q
}

// beforeValidation applies the profile to a move before NASCQ validates it:
// its declarations (P1), the agent bound to every agent place (P2), and each
// action place's alias read as its action. It returns the move to validate
// and the profile the move would leave.
func (gs *GameState) beforeValidation(a nascq.ProposedAction) (nascq.ProposedAction, *Profile, error) {
	if gs.Profile == nil {
		if len(a.Declare) > 0 {
			return a, nil, fmt.Errorf("P1: this game has no profile (it was made before step C5.2), so it declares no action")
		}
		return a, nil, nil
	}
	// A question argues about nothing: it declares nothing, and the scheme
	// and values it may carry are not its own (S0 sets them aside).
	s := gs.NASCQ.GetScheme(a.SchemeID)
	if a.Type == "question" || s == nil {
		if len(a.Declare) > 0 {
			return a, nil, fmt.Errorf("P1: the move declares %s but argues about no action: a move declares the actions it argues about (D094 (b))", a.Declare[0].ID)
		}
		return a, gs.Profile, nil
	}
	argued := map[string]bool{}
	for _, v := range nascq.SortedStringKeys(s.Variables) {
		if x, ok := a.VariableBindings[v]; ok && s.Variables[v].Type == nascq.VarAction {
			argued[carneades.TextToAtom(x)] = true
		}
	}
	p, err := gs.Profile.declared(a.Declare, argued)
	if err != nil {
		return a, nil, err
	}
	if err := gs.noStatementDeclared(a.Declare); err != nil {
		return a, nil, err
	}
	b := make(map[string]string, len(a.VariableBindings)+1)
	for k, v := range a.VariableBindings {
		b[k] = v
	}
	for _, v := range nascq.SortedStringKeys(s.Variables) {
		switch s.Variables[v].Type {
		case nascq.VarAgent:
			if x, ok := b[v]; ok && carneades.TextToAtom(x) != carneades.TextToAtom(p.Agent) {
				return a, nil, fmt.Errorf("P2: %s is the game's agent, %s, not %s (the profile)", v, p.Agent, x)
			}
			b[v] = p.Agent
		case nascq.VarAction:
			if x, ok := b[v]; ok {
				// A value that names nothing is no action, even where the
				// board would write a declared action's name as the same atom.
				if language.NamesNothing(x) {
					return a, nil, fmt.Errorf("P1: %s = %q names no action (no letter or digit)", v, x)
				}
				act, found := p.Action(x)
				if !found {
					return a, nil, fmt.Errorf("P1: %s = %s is no declared action: declare it with the move (declare: its id, actor and aliases)", v, x)
				}
				b[v] = act.ID
			}
		}
	}
	if err := p.noActionStated(s, a); err != nil {
		return a, nil, err
	}
	a.VariableBindings = b
	return a, p, nil
}

// noStatementDeclared refuses a move that declares an action whose id or
// alias names a statement of the board, as the board keys a value in words
// (P1): a statement is no action, so a claim argued on the board does not
// become, by a declaration, an action that a recommendation names
// (should_be_performed of a claim). It is noActionStated's converse, for the
// order in which the claim is on the board first: an action place given a
// statement is refused as no declared action, and P1 refuses to declare it
// one. (A name that is no statement of the board is any new action's.)
func (gs *GameState) noStatementDeclared(decls []nascq.ActionDecl) error {
	for _, d := range decls {
		for _, n := range append([]string{d.ID}, d.Aliases...) {
			if language.NamesNothing(n) {
				continue // the declaration's own check refuses it
			}
			if k := carneades.TextToAtom(n); gs.Adapter.Graph.Statements[k] != nil {
				return fmt.Errorf("P1: the move declares %s an action, but %s is a statement of the board: a claim is no action (an action place takes one of the profile's actions)", n, k)
			}
		}
	}
	return nil
}

// noActionStated refuses a move that gives a variable standing for a
// statement (D181: a variable of type proposition, or the answer variable of
// a move with no target, whose value the mover gives) one of the profile's
// actions, by its id or an alias, as P1 compares them (P1). An action is a
// term of the statements about it (should_be_performed(A), brings_about(A,G)),
// not a statement: the converse of an action place given a statement, which
// P1 refuses as no declared action. So an argument from analogy, whose P1
// and P2 are claims, cannot carry an action from one case to another, as a
// practical analogy does with its actions (X2 an action of the profile): the
// D047 review of change 6 (a), round 3, GAME #5.
func (p *Profile) noActionStated(s *nascq.ASNode, a nascq.ProposedAction) error {
	bound := a.TargetArgID != "" || a.TargetStmtID != "" // the game binds the answer variable to the answer
	for _, v := range nascq.SortedStringKeys(s.StatementVariables()) {
		if v == s.AnswerVariable && bound {
			continue
		}
		x := strings.TrimSpace(a.VariableBindings[v])
		if x == "" || language.NamesNothing(x) {
			continue // S2's to refuse
		}
		if act, ok := p.Action(x); ok {
			return fmt.Errorf("P1: %s = %s names the action %s, which is no statement: %s stands for a claim (D181), such as one about the action (should_be_performed(%s)); an action carried over from a like case is a practical analogy's (its X2, an action)",
				v, x, act.ID, v, act.ID)
		}
	}
	return nil
}

// boardKeys names the statements a move names as the board keys them: one
// written with its negations otherwise than the board writes them, ¬X or
// not(X) inside it, or ¬¬X, is the board's statement
// (carneades.Adapter.BoardKey; change 6 (b), B2). A player and the replay
// write a negation ¬; the board keys one inside a statement not(X), as the
// engine writes it. A turn and the preview read a move so: its target
// statement, its target premise, and the statement an evidence offer is for
// (the fields a model's references name, server.refs.resolveAction); the
// offer is copied, not changed where the caller holds it.
func (gs *GameState) boardKeys(a nascq.ProposedAction) nascq.ProposedAction {
	if a.TargetStmtID != "" {
		a.TargetStmtID = gs.Adapter.BoardKey(a.TargetStmtID)
	}
	if a.TargetPremiseID != "" {
		a.TargetPremiseID = gs.Adapter.BoardKey(a.TargetPremiseID)
	}
	if a.Offer != nil && a.Offer.Statement != "" {
		if k := gs.Adapter.BoardKey(a.Offer.Statement); k != a.Offer.Statement {
			o := *a.Offer
			o.Statement = k
			a.Offer = &o
		}
	}
	return a
}

// Validate validates a move as a turn would, without playing it: the
// profile's rules (P1 to P5) around NASCQ's (S0 to S9). The preview uses
// it, so that it accepts the moves the game accepts.
func (gs *GameState) Validate(a nascq.ProposedAction) (*nascq.ValidatedAction, error) {
	a, p, err := gs.beforeValidation(gs.boardKeys(a))
	if err != nil {
		return nil, err
	}
	va, err := gs.NASCQ.Validate(a, gs.bridge)
	if err != nil {
		return nil, err
	}
	if err := gs.afterValidation(va, p); err != nil {
		return nil, err
	}
	return va, nil
}

// afterValidation applies the profile to the values a validated move binds,
// its own and the ones its target fixes: each action declared (P1) and the
// agent's (P3), the actions a scheme keeps apart distinct, and a recorded
// comparison where the scheme asks for one (P4); and it refuses an answer
// the profile leaves out until its warrant is reviewed (P5).
func (gs *GameState) afterValidation(va *nascq.ValidatedAction, p *Profile) error {
	if p == nil {
		return nil
	}
	s := gs.NASCQ.GetScheme(va.SchemeID)
	if s == nil {
		return nil
	}
	value := func(v string) string {
		if x, ok := va.Fixed[v]; ok {
			return x
		}
		return va.VariableBindings[v]
	}
	ids := map[string]string{}
	for _, v := range nascq.SortedStringKeys(s.Variables) {
		if s.Variables[v].Type != nascq.VarAction {
			continue
		}
		x := value(v)
		act, ok := p.Action(x)
		if !ok {
			return fmt.Errorf("P1: %s = %s is no declared action", v, x)
		}
		if act.Actor != p.Agent {
			return fmt.Errorf("P3: %s = %s is %s's action, not the agent's (%s): a recommendation names no agent but the one addressed (D063)", v, act.ID, act.Actor, p.Agent)
		}
		ids[v] = act.ID
	}
	for _, pair := range s.Distinct {
		if len(pair) == 2 && ids[pair[0]] != "" && ids[pair[0]] == ids[pair[1]] {
			return fmt.Errorf("P4: %s and %s are the same action (%s), aliases included: the alternative must be another action (D089)", pair[0], pair[1], ids[pair[0]])
		}
	}
	if s.Comparison && !containsString(Comparisons, va.Comparison) {
		return fmt.Errorf("P4: %s records how the alternative is better (comparison: %s; D089)", s.Name, strings.Join(Comparisons, ", "))
	}
	if why := gs.unreviewedAnswer(va.SchemeID, va.AnswersCQID, va.TargetArgID); why != "" {
		return fmt.Errorf("P5: %s does not answer %s of %s in WAG's first profile: that answer stays a reviewed candidate until its warrant is reviewed (%s)",
			s.Name, va.AnswersCQID, gs.bridge.ArgumentSchemeID(va.TargetArgID), why)
	}
	if stmt, why := gs.unreviewedWarrant(va.SchemeID, va.Type, va.Locus, va.LocusStmtID, va.TargetArgID); why != "" {
		return fmt.Errorf("P5: in WAG's first profile %s does not conclude %s, what should be done, by any route: the warrant from an observed sign to a practical conclusion stays unreviewed (%s); sign still supports the descriptive premises a consequence or practical argument brings",
			s.Name, stmt, why)
	}
	return nil
}

// unreviewedAnswer returns why the profile leaves out the answer made with
// the scheme to the question asked of the target argument (P5), or "" if it
// does not. A move that answers no question is no such answer.
func (gs *GameState) unreviewedAnswer(scheme, cq, targetArg string) string {
	if cq == "" || targetArg == "" {
		return ""
	}
	target := gs.bridge.ArgumentSchemeID(targetArg)
	for _, u := range unreviewedAnswers {
		if u.scheme == scheme && u.cq == cq && containsString(u.targets, target) {
			return u.why
		}
	}
	return ""
}

// unreviewedWarrant returns the statement a move made with the scheme would
// conclude and why the profile refuses it (P5), or "" for why if it does
// not: a move made with a scheme whose practical warrant the data marks
// unreviewed (sign's, nascq.ASNode.PracticalWarrant) that concludes a
// practical claim,
// should_be_performed(A) or its negation, by any route (D103): an answer to
// a side-effect question (of practical reasoning, D099 (3), or of positive
// consequences), a direct rebuttal, or a move about the statement. The
// restriction goes by the claim inferred and its warrant, not by the route:
// sign still supports a descriptive premise, and a consequence or practical
// argument then brings its own premises.
func (gs *GameState) unreviewedWarrant(scheme, typ string, locus nascq.Locus, locusStmt, targetArg string) (string, string) {
	if typ == "question" {
		return "", ""
	}
	if s := gs.NASCQ.GetScheme(scheme); s == nil || s.PracticalWarrant != "unreviewed" {
		return "", ""
	}
	stmt := nascq.ConcludedStatement(typ, locus, locusStmt, targetArg, gs.bridge)
	if claimAction(stmt) == "" {
		return stmt, ""
	}
	return stmt, "D103"
}

// EnumerateActions lists the moves NASCQ offers about the arguments given
// (nascq.EnumerateActions) that the game accepts: in a game with a profile,
// not the moves it leaves out (P5), so that the board and the computer
// players offer no move the profile refuses.
func (gs *GameState) EnumerateActions(argIDs []string) []nascq.ActionTemplate {
	ts := gs.NASCQ.EnumerateActions(gs.bridge, argIDs)
	if gs.Profile == nil {
		return ts
	}
	out := ts[:0]
	for _, t := range ts {
		if t.Type == "question" {
			out = append(out, t)
			continue
		}
		if gs.unreviewedAnswer(t.SchemeID, t.AnswersCQID, t.TargetArgID) != "" {
			continue
		}
		if _, why := gs.unreviewedWarrant(t.SchemeID, t.Type, t.Locus, t.LocusStmtID, t.TargetArgID); why != "" {
			continue
		}
		out = append(out, t)
	}
	return out
}

// EnumerateStatementActions lists the moves for and against the statements
// given that NASCQ offers (nascq.EnumerateStatementActions) and the game
// accepts: in a game with a profile, not the moves P5 refuses (D103), so
// that the board and the computer players offer none of them.
func (gs *GameState) EnumerateStatementActions(stmtIDs []string) []nascq.ActionTemplate {
	ts := gs.NASCQ.EnumerateStatementActions(gs.bridge, stmtIDs)
	if gs.Profile == nil {
		return ts
	}
	out := ts[:0]
	for _, t := range ts {
		if _, why := gs.unreviewedWarrant(t.SchemeID, t.Type, t.Locus, t.LocusStmtID, t.TargetArgID); why == "" {
			out = append(out, t)
		}
	}
	return out
}

// unreviewedAnswers are the answers the data offers (a backup edge) that
// WAG's first profile leaves out until their warrant is reviewed (P5): the
// answer scheme, the question, and the schemes of the arguments it is asked
// of. A game with no profile plays them, as it plays every move the profile
// would refuse.
var unreviewedAnswers = []struct {
	scheme, cq string
	targets    []string
	why        string
}{
	// Sign's answer at practical reasoning's rebuttal route (D099 (3)); at
	// positive consequences' it is played as before (D009).
	{"AS:sign", "CQ:side_effect", []string{"AS:practical_reasoning", "AS:practical_reasoning_goal"}, "D099 (3)"},
}

// practicalClaim matches a recommendation, should_be_performed(A) or its
// negation, and gives its negation sign and its action.
var practicalClaim = regexp.MustCompile(`^(¬?)\s*should_be_performed\s*\(\s*([^(),]*[^(),\s])\s*\)$`)

// claimAction returns the action a claim recommends or advises against, as
// written, or "" if it is not a recommendation.
func claimAction(claim string) string {
	if m := practicalClaim.FindStringSubmatch(strings.TrimSpace(claim)); m != nil {
		return m[2]
	}
	return ""
}

// canonicalClaim is a recommendation written with its action's id: the
// claim names the action the moves about it bind (P1 reads an alias as its
// action), so that an argument for the action concludes the claim. A name
// the profile does not hold is written as the atom the board makes of it.
func (p *Profile) canonicalClaim(claim string) string {
	m := practicalClaim.FindStringSubmatch(strings.TrimSpace(claim))
	if m == nil {
		return claim
	}
	id := carneades.TextToAtom(m[2])
	if act, ok := p.Action(m[2]); ok {
		id = act.ID
	}
	return m[1] + "should_be_performed(" + id + ")"
}

// CanonicalClaim is the claim as a game with this profile names it
// (canonicalClaim), for a check made before the game is.
func (p *Profile) CanonicalClaim(claim string) string {
	if p == nil {
		return claim
	}
	return p.canonicalClaim(claim)
}

// CheckClaim reports why a game's claim cannot be argued under the profile:
// a recommendation of an action the profile gives to another actor (D063).
func (p *Profile) CheckClaim(claim string) error {
	a := claimAction(claim)
	if a == "" {
		return nil
	}
	if act, ok := p.Action(a); ok && act.Actor != p.Agent {
		return fmt.Errorf("the claim %s recommends %s, which is %s's action, not the agent's (%s): a recommendation names no agent but the one addressed (D063)",
			claim, act.ID, act.Actor, p.Agent)
	}
	return nil
}

// withClaim is the profile with the action of the game's claim declared, as
// the agent's, if it is a recommendation of an action the profile does not
// hold: the claim is the first thing argued about.
func (p *Profile) withClaim(claim string) *Profile {
	q := p.clone()
	if a := claimAction(claim); a != "" {
		if _, ok := q.Action(a); !ok {
			q.Actions = append(q.Actions, ProfileAction{ID: carneades.TextToAtom(a), Actor: q.Agent})
		}
	}
	return q
}

func containsString(list []string, s string) bool {
	for _, x := range list {
		if x == s {
			return true
		}
	}
	return false
}

// agentFixed is a template's fixed values with its agent places bound to the
// profile's agent (P2): the game binds them, so a player does not.
func (gs *GameState) agentFixed(t nascq.ActionTemplate) map[string]string {
	if gs.Profile == nil {
		return t.Fixed
	}
	var out map[string]string
	for _, v := range nascq.SortedStringKeys(t.Variables) {
		if t.Variables[v].Type != nascq.VarAgent {
			continue
		}
		if out == nil {
			out = make(map[string]string, len(t.Fixed)+1)
			for k, x := range t.Fixed {
				out[k] = x
			}
		}
		out[v] = gs.Profile.Agent
	}
	if out == nil {
		return t.Fixed
	}
	return out
}

// forProfile is a computer player's move made fit for the profile: its
// agent places bound to the agent, and the actions it names that the
// profile does not hold declared, as the agent's (a computer player argues
// about the agent's actions only).
func (gs *GameState) forProfile(a nascq.ProposedAction) nascq.ProposedAction {
	if gs.Profile == nil {
		return a
	}
	s := gs.NASCQ.GetScheme(a.SchemeID)
	if s == nil {
		return a
	}
	b := make(map[string]string, len(a.VariableBindings))
	for k, v := range a.VariableBindings {
		b[k] = v
	}
	seen := map[string]bool{}
	for _, v := range nascq.SortedStringKeys(s.Variables) {
		switch s.Variables[v].Type {
		case nascq.VarAgent:
			b[v] = gs.Profile.Agent
		case nascq.VarAction:
			x, ok := b[v]
			if !ok || seen[x] {
				continue
			}
			if _, declared := gs.Profile.Action(x); !declared {
				a.Declare = append(a.Declare, nascq.ActionDecl{ID: x, Actor: gs.Profile.Agent})
				seen[x] = true
			}
		}
	}
	a.VariableBindings = b
	return a
}
