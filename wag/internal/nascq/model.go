// Package nascq implements the Network of Argumentation Schemes and Critical
// Questions (NASCQ), a directed bipartite graph that governs the structural
// validity of moves in the Waltonian Argumentation Game.
//
// The NASCQ is the network of schemes and their questions: which questions a
// scheme raises and which schemes may answer them. With the game's own checks
// (G1, Q2 and the profile's P1-P6; docs/game-rules.md §2) it decides whether a
// move is structurally legal. Carneades evaluates formal acceptability from the
// graph, assumptions, weights and proof standards; neither layer establishes
// source fidelity or factual truth.
//
// Architecture (from the WAG plan, Part I §2):
//
//	NASCQ Layer → validates scheme exists, CQ is applicable, backup edge valid,
//	              semantic type compatible, variables complete
//	Carneades Adapter → translates move into graph operations
//	Carneades Engine → evaluates labels via GroundedLabelling
//	Game Layer → manages turns, scoring, termination
//
// Design decision D1: CQs are NOT Carneades graph nodes. They exist only in
// the NASCQ schema. When a player "answers a CQ," the answer becomes a
// Statement node in the Carneades ArgGraph.
//
// Design decision D2: NASCQ data lives in separate JSON files. Carneades YAML
// is the scheme store for the evaluation engine. NASCQ JSON is the scheme
// network for the game layer. They reference each other by ID (via
// ASNode.CarneadesID). The live game files are generated together from the
// catalogue (docs/c5-game.md); separate runtime formats do not imply separate
// authorities for their shared definitions.
package nascq

// SemanticType classifies the kind of claim a scheme's conclusion makes
// or a CQ's answer expects. Used for thesis-dependent scheme filtering:
// a thesis-dependent scheme can only back up CQs within its semantic domain.
type SemanticType string

const (
	TypeAction      SemanticType = "action"
	TypeCausality   SemanticType = "causality"
	TypeValue       SemanticType = "value"
	TypeProperty    SemanticType = "property"
	TypePossibility SemanticType = "possibility"
	TypeExistence   SemanticType = "existence"
	TypeLikelihood  SemanticType = "likelihood"
	TypeTruth       SemanticType = "truth"
	TypeDefinition  SemanticType = "definition"
	TypeSource      SemanticType = "source"
)

// VariableSpec describes a variable slot in a scheme template.
// The Type and Description fields are used by the UI to guide the player
// in filling variable bindings.
type VariableSpec struct {
	Type        string `json:"type"`                 // e.g., "entity", "goal", "action", "proposition"
	Description string `json:"description"`          // human-readable hint for the UI
	Example     string `json:"example_en,omitempty"` // what a player might type
}

// Variable types the game's profile reads (decision D094 (b)): an agent
// place, which the game binds to the profile's agent, and an action, bound
// to an action the profile declares.
const (
	VarAgent  = "agent"
	VarAction = "action"
)

// VarProposition is the type of a variable that stands for a statement
// (D181): generic support's A and B, the statement an expert asserts. The
// game reads a value given for one as the statement it names, a formula of
// its language as that formula (StatementVariables).
const VarProposition = "proposition"

// StatementVariables returns the variables of the scheme that stand for a
// statement (D181): those its data types proposition (VarProposition), and
// its answer variable, which states its conclusion. A value given for one is
// the statement it names (GraphQuerier.StatementValue), a formula of the
// game's language as that formula; every other value is an atom, as the
// player types it. Other has none: its premises and conclusion are free text
// (EnableOther), which the game keys by their words. The scheme data's types
// are declared from a reviewed list (data/nascq/extended/generate.py,
// STATEMENT_PLACES; the core schemes' own data); a test checks each against
// the scheme's formulas.
func (s *ASNode) StatementVariables() map[string]bool {
	if s == nil || s.Free {
		return nil
	}
	out := map[string]bool{}
	for v, spec := range s.Variables {
		if spec.Type == VarProposition {
			out[v] = true
		}
	}
	if s.AnswerVariable != "" {
		out[s.AnswerVariable] = true
	}
	return out
}

// ASNode represents an Argumentation Scheme node in the NASCQ graph.
//
// It carries two kinds of information:
//   - English templates for the UI (PremiseTemplatesEN, ConclusionTemplateEN)
//   - A link to the Carneades engine (CarneadesID → scheme ID in YAML)
//
// This intentional duplication exists because:
//   - Carneades YAML templates use Prolog-syntax predicates (e.g., "credible_source(W,D)")
//   - NASCQ English templates use human-readable text (e.g., "{W} is a credible source")
//   - The UI needs the English version; the engine needs the Prolog version
type ASNode struct {
	ID                   string                  `json:"id"`
	CarneadesID          string                  `json:"carneades_id"`           // links to Scheme.Id in Carneades YAML
	Name                 string                  `json:"name"`                   // human-readable scheme name
	SemanticType         SemanticType            `json:"semantic_type"`          // conclusion semantic category
	ThesisIndependent    bool                    `json:"thesis_independent"`     // if true, backs ALL CQs
	BaseWeight           float64                 `json:"base_weight"`            // default weight for Trusted mode
	Variables            map[string]VariableSpec `json:"variables"`              // variable slots
	PremiseTemplatesEN   []string                `json:"premise_templates_en"`   // English premise patterns
	ConclusionTemplateEN string                  `json:"conclusion_template_en"` // English conclusion pattern

	// AnswerVariable is the variable that states the scheme's conclusion
	// (S of "S is true, since expert W asserts it"). When the scheme backs
	// the answer to a critical question, it is bound to the answer, so the
	// argument's premises are about the answer (asserts(W, ¬possible(A))).
	// A scheme without one concludes something more specific
	// (should_be_performed(A)): it backs only answers of that form (S9).
	AnswerVariable string `json:"answer_variable,omitempty"`

	// Free marks the user-defined scheme ("Other", see EnableOther): the
	// player writes the premises (P1, P2, ...) and the conclusion (C) in
	// their own words; there is no Carneades scheme behind it.
	Free bool `json:"free,omitempty"`

	// PracticalWarrant "unreviewed" marks a scheme whose warrant to a
	// practical conclusion is not reviewed (D103): in a game with a profile,
	// a move made with it that concludes should_be_performed(A) or its
	// negation is refused (P5), by any route, and not offered. "" leaves its
	// moves as they are; data recorded before the mark (data/frozen) has
	// none, so its games replay as they were played.
	PracticalWarrant string `json:"practical_warrant,omitempty"`

	// DescriptionEN says in one sentence what the scheme is for, for players.
	DescriptionEN string `json:"description_en,omitempty"`
	// CuesEN are words and phrases that typically signal the scheme in a
	// natural-language argument ("according to", "expert"); Suggest ranks
	// schemes by them.
	CuesEN []string `json:"cues_en,omitempty"`
	// Evidence is "required" when an argument made with the scheme must cite
	// its source (GameConfig.RequireEvidence enforces it), "recommended", or
	// "". EvidenceNoteEN says what to cite.
	Evidence       string `json:"evidence,omitempty"`
	EvidenceNoteEN string `json:"evidence_note_en,omitempty"`

	// Role is how the game offers the scheme (decision D094 (g)): "" for an
	// argument, offered wherever its conclusion fits (S9); RoleAnswer for an
	// answer scheme, offered only on its backup edges, as the answer to a
	// question whose formula it concludes; RoleModal for a modal variant,
	// whose conclusion a bridge takes to the recommendation; RoleBridge for a
	// bridge, offered for or against the recommendation it concludes, whose
	// EntryPremise the move does not presume: a modal argument, a move of its
	// own made before or after, supports it (D008).
	Role string `json:"role,omitempty"`
	// WeighsAs is the game scheme whose weight a modal variant or a bridge
	// takes (D094 (g): a modal variant weighs as its categorical counterpart,
	// a bridge as its modal variant, with no multiplier). An answer scheme
	// weighs as the scheme of the argument it answers.
	WeighsAs string `json:"weighs_as,omitempty"`
	// EntryPremise is a bridge's premise that the move does not presume, with
	// {Var} placeholders: the modal conclusion it carries
	// (may_be_worth_performing({A},{G})).
	EntryPremise string `json:"entry_premise,omitempty"`

	// Distinct names pairs of the scheme's action variables that must be
	// different actions, aliases included (better_means: A2 is not A; D089).
	Distinct [][]string `json:"distinct,omitempty"`
	// Comparison says that a move made with the scheme records how its
	// alternative is better (better_means: more surely, sooner or at lower
	// cost; D089).
	Comparison bool `json:"comparison,omitempty"`

	// Extended marks a scheme of the game's extended schemes (NASCQ.Extend;
	// docs/game-rules.md §9): a walton.yml scheme the base data does not
	// play, generated with its critical questions, which a game made with
	// GameConfig.Extended plays.
	Extended bool `json:"extended,omitempty"`
}

// The roles of a scheme in the game (ASNode.Role; decision D094 (g)).
const (
	RoleAnswer = "answer"
	RoleModal  = "modal"
	RoleBridge = "bridge"
)

// CaesMapping specifies how a CQ-directed attack translates into a CAES
// graph operation. This is the critical bridge between NASCQ semantics
// (which CQ is being answered) and Carneades mechanics (what graph mutation
// to perform).
//
// What an answer does depends on the locus it is about (carneades.AnswerQuestion):
//   - Premise: a positive answer backs the premise; a negative one undermines it.
//   - Exception: a negative answer supports the exception and undercuts its
//     target; a positive answer opposes the exception, which becomes an issue.
//   - Conclusion: a positive answer supports the conclusion; a negative one
//     rebuts it.
//   - Inference (the argument): a negative answer argues the undercutter; a
//     positive one opposes it, which becomes an issue.
//
// Positive and negative mean favourable and adverse to the target argument;
// they do not mean a grammatical yes and no. The question's ask edge names its
// locus and formula; without them the locus is the one this mapping implies
// (NASCQ.LocusOf): an undermining is about the premise TargetPremisePattern
// names, an undercutter about the inference, a rebuttal about the conclusion.
// See carneades/answers.go and docs/game-rules.md.
type CaesMapping struct {
	PositiveAnswerType   string `json:"positive_answer_type"`             // "support" or attack type
	NegativeAnswerType   string `json:"negative_answer_type"`             // "undercutter", "rebuttal", or "undermining"
	Target               string `json:"target"`                           // "argument", "conclusion", or "premise"
	TargetPremisePattern string `json:"target_premise_pattern,omitempty"` // for undermining: which premise to negate
}

// CQNode represents a Critical Question node in the NASCQ graph.
//
// CQs serve as bridges between schemes. They encode:
//   - What vulnerability a scheme has (via ask edges)
//   - How that vulnerability can be exploited (via CaesMapping)
//   - Which schemes can provide answers (via backup edges)
type CQNode struct {
	ID                 string       `json:"id"`
	Name               string       `json:"name"`                 // human-readable CQ name
	SemanticType       SemanticType `json:"semantic_type"`        // answer semantic category
	QuestionTemplateEN string       `json:"question_template_en"` // English question pattern
	CaesMapping        CaesMapping  `json:"caes_mapping"`         // how to translate to CAES operations
	// AnswerEN is the literal answer to the question that counts against
	// the argument, and the one in its favour ("yes" to "would it have bad
	// side effects?" is against it; "no" to "is it possible?"): what the
	// answer's support or attack means in the question's words.
	AnswerEN *AnswerWords `json:"answer_en,omitempty"`
	// RefuseOther makes the question refuse Other as an answer (decision
	// D095 (3)): an answer must make out what the question's formula needs,
	// with a typed answer scheme or a scheme that asserts it (an answer
	// variable), each with its own questions; a bare claim cannot.
	RefuseOther bool `json:"refuse_other,omitempty"`

	// The typing of a question of the extended schemes (NASCQ.Extend;
	// docs/game-rules.md §9): the catalogue's question it is (Book), the
	// Carneades premise type it has (TypedAs: premise, assumption or
	// exception), why (Typing: the game's question of the same kind it
	// follows), and, where no such question exists and it was typed as an
	// assumption by default, why that is provisional (Provisional).
	Extended    bool   `json:"extended,omitempty"`
	Book        string `json:"book,omitempty"`
	TypedAs     string `json:"typed_as,omitempty"`
	Typing      string `json:"typing,omitempty"`
	Provisional string `json:"provisional,omitempty"`

	// Bare names the question of the same scheme that a bare negative of
	// this one presses (generate.py's PRESSES): a reply that only denies
	// what this question asks, with no reason, does not answer it at its
	// locus but asks the other, so the game does not ask this one alone
	// (Q1, naming the other), and an answer to it is argued, with a reason.
	// 56 CQ1, whether X is an exception of a recognized kind, at
	// case_exception(R,X), presses 56 CQ2, the evidence that
	// exception_backed(R,X) presumes, and X's qualification stands (the D047
	// review of change 6 (a), round 3, RULES 3).
	Bare string `json:"bare,omitempty"`
}

// AnswerWords are a critical question's literal answers.
type AnswerWords struct {
	Against string `json:"against"`
	For     string `json:"for"`
}

// Edge represents a connection between an AS-node and a CQ-node.
// The Type field determines the direction and meaning:
//   - "ask": CQ → AS (this CQ challenges arguments using this scheme)
//   - "backup": AS → CQ (this scheme can support an answer to this CQ)
type Edge struct {
	ID          string `json:"id,omitempty"`     // optional edge identifier
	From        string `json:"from,omitempty"`   // source node ID (Python prototype format)
	To          string `json:"to,omitempty"`     // target node ID (Python prototype format)
	Type        string `json:"type,omitempty"`   // "ask" or "backup" (Python prototype format)
	CQ          string `json:"cq,omitempty"`     // CQ node ID (plan format)
	Scheme      string `json:"scheme,omitempty"` // AS node ID (plan format)
	Description string `json:"description,omitempty"`
	// Across names the decided decision that admits a backup edge whose
	// scheme answers a question of another semantic type; the lint does not
	// warn of it (the catalogue checks the decision; step C5.3).
	Across string `json:"across,omitempty"`

	// Locus and Pattern (ask edges only) say which part of the scheme the
	// question is about; see Locus. Without them the CQ's caes_mapping
	// decides (NASCQ.LocusOf).
	Locus   string `json:"locus,omitempty"`
	Pattern string `json:"pattern,omitempty"`

	// Bridge is retained for reading historical profiles. It never grants
	// permission to replace a scheme's conclusion. Nonempty values are lint
	// errors; use a distinct typed answer scheme with explicit premises.
	Bridge string `json:"bridge,omitempty"`
}

// Locus kinds: the part of an argument a critical question is about.
//
// Gordon, Prakken and Walton (2007) model the critical questions of a scheme
// as its premises, assumptions and exceptions, and the Carneades scheme files
// declare exactly these; Pyon and Ri (2022, §6) build on that model: the
// positive answer to a critical question is a premise of the scheme. A
// critical question asked of a scheme is therefore about
//
//   - a premise or assumption P (LocusPremise): the positive answer is P, the
//     negative answer ¬P undermines the argument;
//   - an exception E (LocusException): the negative answer is E, which
//     undercuts the argument through the scheme's exception argument, the
//     positive answer is ¬E;
//   - the conclusion C (LocusConclusion): the negative answer rebuts C, the
//     positive answer supports C;
//   - the inference as a whole, when no formula of the scheme states the
//     question (LocusArgument): the negative answer undercuts the argument,
//     the positive answer denies the undercutter.
//
// A move about a statement rather than an argument (an argument for or
// against any statement on the board, ProposedAction.TargetStmtID) has the
// locus LocusStatement.
const (
	LocusPremise    = "premise"
	LocusException  = "exception"
	LocusConclusion = "conclusion"
	LocusArgument   = "argument"
	LocusStatement  = "statement"
)

// Locus is where a critical question applies to the arguments of one scheme.
type Locus struct {
	Kind    string `json:"kind"`              // LocusPremise, LocusException, LocusConclusion or LocusArgument
	Pattern string `json:"pattern,omitempty"` // the premise or exception, with {Var} placeholders
}

// AttackType is the CAES attack that a negative answer about this locus makes.
func (l Locus) AttackType() string {
	switch l.Kind {
	case LocusPremise:
		return "undermining"
	case LocusConclusion:
		return "rebuttal"
	case LocusException, LocusArgument:
		return "undercutter"
	}
	return ""
}

// The grounds an undercutter of a bridge declares (ProposedAction.Ground):
// another than knowability, which a game with a profile admits (P6), and
// knowability itself, which it refuses: that is the bridge's question's.
const (
	GroundOther       = "other"
	GroundKnowability = "knowability"
)

// ProposedAction represents a player's intended move before validation.
// The NASCQ layer validates this against its structural rules (S1–S8)
// and produces a ValidatedAction if all checks pass.
type ProposedAction struct {
	Type             string            `json:"type"`              // "support", "attack", "question", "abstain" or "resign"
	AttackType       string            `json:"attack_type"`       // "rebuttal", "undercutter", "undermining" (attacks only)
	TargetArgID      string            `json:"target_arg_id"`     // ID of argument being attacked
	TargetPremiseID  string            `json:"target_premise_id"` // for undermining: which premise
	SchemeID         string            `json:"scheme_id"`         // NASCQ scheme ID (e.g., "AS:expert_opinion")
	AnswersCQID      string            `json:"answers_cq_id"`     // CQ being answered (empty for direct support)
	VariableBindings map[string]string `json:"variable_bindings"` // {VarName: "user text"}

	// TargetStmtID names a statement on the board (the claim, or a premise,
	// conclusion or exception of an argument) that the move argues for
	// (support) or against (attack), as one argues for or against the claim.
	// Such a move names no target argument and no critical question; its
	// scheme must be able to conclude the statement, or its opposite (S9).
	TargetStmtID string `json:"target_stmt_id,omitempty"`

	// Statement is the statement an assertion states (type "assert",
	// docs/game-rules.md §10): a ground formula, or free text as Other's.
	// Polarity says whether the assertion is "for" or "against" its target,
	// a statement (TargetStmtID) or an argument's inference (TargetArgID).
	Statement string `json:"statement,omitempty"`
	Polarity  string `json:"polarity,omitempty"`

	// Text is the argument as the player first put it, in their own words,
	// before breaking it down into the scheme's variables. It is kept with
	// the argument (for display and for argument mining) and plays no part
	// in the evaluation.
	Text string `json:"text,omitempty"`
	// Evidence lists the sources the player cites for the argument
	// (citations or URLs).
	Evidence []string `json:"evidence,omitempty"`

	// Declare declares the actions the move is the first to argue about, each
	// with its actor, which every declaration names, and its aliases
	// (decision D094 (b)); a move declares only actions it binds. The
	// declarations are recorded with the move and join the game's profile
	// when the move is accepted.
	Declare []ActionDecl `json:"declare,omitempty"`
	// Comparison is how the alternative of a scheme that records one is
	// better: "surely", "sooner" or "cheaper" (D089).
	Comparison string `json:"comparison,omitempty"`
	// Ground is what an undercutter of an argument whose question refuses
	// Other (a bridge) attacks, when it answers no question: GroundOther, for
	// an attack on something other than whether the consequence could be
	// found out first, which is the question's (D099 (4); the profile's P6).
	Ground string `json:"ground,omitempty"`

	// An evidence act (docs/e1-evidence.md), of type "evidence_offer",
	// "evidence_consent" or "evidence_withdraw": an offer of a claim of the
	// game's record set for a statement of an argument on the board, or a
	// consent to a binding's exact revision, or the withdrawal of one's
	// consent. The game writes the records; an offer is its player's consent.
	Offer     *EvidenceOffer `json:"offer,omitempty"`
	BindingID string         `json:"binding_id,omitempty"`
	Revision  string         `json:"revision,omitempty"`
	// EvidenceRefs cites bindings admitted for consideration, besides the
	// citation strings of Evidence (docs/e1-evidence.md, choice 7).
	EvidenceRefs []string `json:"evidence_refs,omitempty"`
}

// EvidenceOffer is what an offer proposes: a claim of the record set, bound
// to a statement of an argument on the board (its premise, assumption,
// exception or conclusion, or its inference) with a role, an interpretation
// and a warrant.
type EvidenceOffer struct {
	ClaimID        string `json:"claim_id"`
	ArgumentID     string `json:"argument_id"`
	Kind           string `json:"kind"`                // premise, assumption, exception, conclusion, inference
	Statement      string `json:"statement,omitempty"` // the statement's id (implied for a conclusion and an inference)
	Role           string `json:"role"`                // support, oppose, context, definition
	Interpretation string `json:"interpretation"`
	Warrant        string `json:"warrant"`
}

// ActionDecl declares an action: its id, its actor (required: D094 (b))
// and its aliases.
type ActionDecl struct {
	ID      string   `json:"id"`
	Actor   string   `json:"actor"`
	Aliases []string `json:"aliases,omitempty"`
}

// ValidatedAction is the output of NASCQ validation. It contains
// the resolved Carneades scheme ID, instantiated templates, the CAES
// attack type (from CaesMapping), and the scheme's base weight.
// This is passed to the Carneades adapter for execution.
type ValidatedAction struct {
	ProposedAction
	CarneadesSchemeID string   `json:"carneades_scheme_id"` // resolved from ASNode.CarneadesID
	InstPremises      []string `json:"inst_premises"`       // substituted English premises
	InstConclusion    string   `json:"inst_conclusion"`     // substituted English conclusion
	CaesAttackType    string   `json:"caes_attack_type"`    // attack type implied by the locus ("" for supports and defences)
	Weight            float64  `json:"weight"`              // scheme BaseWeight

	// For a move with a target: the part of the target it is about, and the
	// premise or exception statement for those loci.
	Locus       Locus  `json:"locus"`
	LocusStmtID string `json:"locus_stmt_id,omitempty"`

	// AnswerVariable is the backing scheme's AnswerVariable on a move with a
	// target: the adapter binds it to the answer (S2 does not require it).
	AnswerVariable string `json:"answer_variable,omitempty"`

	// Fixed holds the values (terms) that the variables of the scheme's
	// conclusion take for its argument to conclude the statement the move
	// concludes (S9): for a move made with a scheme that has no answer
	// variable, and for one whose answer variable is under a function symbol
	// of its conclusion when the statement has the conclusion's form (sign's
	// B = x, concluding true_in_situation(x)). The mover need not give them.
	Fixed map[string]string `json:"fixed,omitempty"`

	// Bridge is retained for decoding historical moves. New moves never
	// use a prose bridge to waive conclusion checking.
	Bridge string `json:"bridge,omitempty"`

	// Free marks the user-defined scheme ("Other", see EnableOther): the
	// player writes the premises (P1, P2, ...) and the conclusion (C) in
	// their own words; there is no Carneades scheme behind it.
	Free bool `json:"free,omitempty"`

	// DescriptionEN says in one sentence what the scheme is for, for players.
	DescriptionEN string `json:"description_en,omitempty"`
	// CuesEN are words and phrases that typically signal the scheme in a
	// natural-language argument ("according to", "expert"); Suggest ranks
	// schemes by them.
	CuesEN []string `json:"cues_en,omitempty"`
	// Evidence is "required" when an argument made with the scheme must cite
	// its source (GameConfig.RequireEvidence enforces it), "recommended", or
	// "". EvidenceNoteEN says what to cite.
	Evidence       string `json:"evidence,omitempty"`
	EvidenceNoteEN string `json:"evidence_note_en,omitempty"`

	// targetScheme is the game scheme of the argument a move answers (S3),
	// whose weight an answer scheme takes.
	targetScheme string
}

// IsDefence reports whether the move answers in the target's favour.
func (v *ValidatedAction) IsDefence() bool { return v.Type == "support" && v.TargetArgID != "" }

// Direct reports whether the move is about a part of an argument or a
// statement without answering a critical question: a direct attack or
// defence, or an argument for or against a statement.
func (v *ValidatedAction) Direct() bool {
	return v.AnswersCQID == "" && (v.TargetArgID != "" || v.TargetStmtID != "") && v.Type != "question"
}
