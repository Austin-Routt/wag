package game

import (
	"testing"

	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/nascq"
)

// D134: a question about a premise is answered by any argument whose
// conclusion is that premise, whether the move names the question, names
// nothing (a standalone argument), or is made as an attack (one on the
// premise's negation concludes the premise). Until D134 only a support that
// named a target could answer, so in CQ mode a player who answered in the
// most natural way, with an argument for the premise that named nothing, lost
// the game by forfeit (ChatGPT's audit of 2026-11-30, finding A; its patch
// 0002, widened to attacks by check A of the review of 2026-12-03).

const premiseTax = "may_be_worth_performing(tax,clean_air)"

// standaloneAnswerGame starts a game in the mode given, with the claim
// should_be_performed(tax), and plays the proponent's bridge, whose premise
// premiseTax is questioned below. It returns the game and the bridge's ID.
func standaloneAnswerGame(t *testing.T, mode string) (*GameState, string) {
	t.Helper()
	return standaloneAnswerGameOn(t, mode, data.CoreYAML, data.SchemesJSON, data.CQsJSON, data.EdgesJSON)
}

func standaloneAnswerGameOn(t *testing.T, mode string, core, schemes, cqs, edges []byte) (*GameState, string) {
	t.Helper()
	ad, err := carneades.NewAdapterFromYAML(core)
	if err != nil {
		t.Fatal(err)
	}
	n, err := nascq.LoadFromBytes(schemes, cqs, edges)
	if err != nil {
		t.Fatal(err)
	}
	cfg, err := ModeConfig(mode)
	if err != nil {
		t.Fatal(err)
	}
	cfg.Claim, cfg.Profile, cfg.AllowOther = "should_be_performed(tax)", DefaultProfile(), true
	gs := NewGame(cfg, ad, n, []string{"Proponent", "Critic"})
	r := standaloneAnswerPlay(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:bridge_possible_good",
		VariableBindings: map[string]string{"A": "tax", "G": "clean_air"}})
	return gs, r.ArgIDs[0]
}

func standaloneAnswerPlay(t *testing.T, gs *GameState, a nascq.ProposedAction) *TurnResult {
	t.Helper()
	r, err := gs.ExecuteTurn(a)
	if err != nil || r == nil || !r.Accepted {
		t.Fatalf("move %+v: %+v, %v", a, r, err)
	}
	if errs := gs.CheckInvariants(); len(errs) > 0 {
		t.Fatal(errs)
	}
	return r
}

func askPremise(t *testing.T, gs *GameState, target string) {
	t.Helper()
	standaloneAnswerPlay(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: target,
		AnswersCQID: nascq.CQPremiseAcceptable, TargetPremiseID: premiseTax})
}

func TestStandaloneSupportAnswersExactPremise(t *testing.T) {
	for _, mode := range []string{"inquiry", "cq"} {
		t.Run(mode, func(t *testing.T) {
			gs, target := standaloneAnswerGame(t, mode)
			askPremise(t, gs, target)
			r := standaloneAnswerPlay(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:consequences_modal",
				VariableBindings: map[string]string{"A": "tax", "G": "clean_air"}})
			if gs.Questions[0].Open() || gs.Questions[0].AnsweredBy != r.ArgIDs[0] {
				t.Errorf("exact premise supported but its question is not closed: %+v", gs.Questions[0])
			}
			if gs.Terminated {
				t.Errorf("answering the premise forfeited the game: %s", gs.TerminationReason)
			}
			if got := gs.Adapter.Graph.Statements[premiseTax].Label.String(); got != "in" {
				t.Errorf("the supporting argument did not restore the premise: %s", got)
			}
		})
	}
}

// An attack on the premise's negation concludes the premise, and answers its
// question (check A: with the audit's patch alone, it did not, and CQ mode
// still forfeited).
func TestAttackOnTheNegationAnswersThePremise(t *testing.T) {
	for _, mode := range []string{"inquiry", "cq"} {
		t.Run(mode, func(t *testing.T) {
			gs, target := standaloneAnswerGame(t, mode)
			askPremise(t, gs, target)
			r := standaloneAnswerPlay(t, gs, nascq.ProposedAction{Type: "attack", TargetStmtID: "¬" + premiseTax,
				SchemeID: "AS:consequences_modal", VariableBindings: map[string]string{"A": "tax", "G": "clean_air"}})
			if c := gs.Adapter.Graph.Arguments[r.ArgIDs[0]].Conclusion.Id; c != premiseTax {
				t.Fatalf("the attack's argument concludes %s, not the premise", c)
			}
			if gs.Questions[0].Open() || gs.Questions[0].AnsweredBy != r.ArgIDs[0] {
				t.Errorf("an attack concluding the premise did not answer its question: %+v", gs.Questions[0])
			}
			if gs.Terminated {
				t.Errorf("answering the premise by an attack forfeited the game: %s", gs.TerminationReason)
			}
		})
	}
}

func TestStandaloneSupportDoesNotAnswerADifferentPremise(t *testing.T) {
	for _, c := range []struct{ name, scheme, goal string }{
		{"another goal", "AS:consequences_modal", "public_health"},
		{"a negative consequence, another predicate", "AS:negative_consequences_modal", "clean_air"},
	} {
		// In both modes, as the positive tests run (the independent review of
		// 3 December 2026, finding 9: the controls ran in inquiry only).
		for _, mode := range []string{"inquiry", "cq"} {
			t.Run(c.name+"/"+mode, func(t *testing.T) {
				gs, target := standaloneAnswerGame(t, mode)
				askPremise(t, gs, target)
				standaloneAnswerPlay(t, gs, nascq.ProposedAction{Type: "support", SchemeID: c.scheme,
					VariableBindings: map[string]string{"A": "tax", "G": c.goal}})
				if !gs.Questions[0].Open() {
					t.Fatal("a different conclusion closed the question")
				}
			})
		}
	}
}

// The control the audit's tests lacked: an argument for the premise's
// negation attacks the premise and answers nothing. Here the questioned
// premise is the claim, a premise of an argument of Other, and negative
// consequences conclude its negation.
func TestAnArgumentForTheNegationDoesNotAnswer(t *testing.T) {
	for _, mode := range []string{"inquiry", "cq"} {
		t.Run(mode, func(t *testing.T) { negationDoesNotAnswer(t, mode) })
	}
}

func negationDoesNotAnswer(t *testing.T, mode string) {
	gs, _ := standaloneAnswerGame(t, mode)
	standaloneAnswerPlay(t, gs, nascq.ProposedAction{Type: "abstain"})
	r := standaloneAnswerPlay(t, gs, nascq.ProposedAction{Type: "support", SchemeID: nascq.OtherSchemeID,
		VariableBindings: map[string]string{"P1": "should_be_performed(tax)", "C": "good(clean_air)"}})
	other := r.ArgIDs[0]
	standaloneAnswerPlay(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: other,
		AnswersCQID: nascq.CQPremiseAcceptable, TargetPremiseID: "should_be_performed(tax)"})
	// In inquiry the questioner argues for the negation after a pass; in CQ
	// mode a pass would forfeit the question, so the player who must answer
	// argues for it at once.
	if mode != "cq" {
		standaloneAnswerPlay(t, gs, nascq.ProposedAction{Type: "abstain"})
	}
	r = standaloneAnswerPlay(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:negative_consequences",
		VariableBindings: map[string]string{"A": "tax", "G": "food_costlier"}})
	q := gs.Questions[len(gs.Questions)-1]
	if c := gs.Adapter.Graph.Arguments[r.ArgIDs[0]].Conclusion.Id; c != "¬should_be_performed(tax)" {
		t.Fatalf("the control's argument concludes %s, not the premise's negation", c)
	}
	if q.LocusStmtID != "should_be_performed(tax)" || !q.Open() {
		t.Fatalf("an argument for the premise's negation answered its question: %+v", q)
	}
}

func TestStandaloneSupportDoesNotAnswerAnInferenceQuestion(t *testing.T) {
	for _, mode := range []string{"inquiry", "cq"} {
		t.Run(mode, func(t *testing.T) { inferenceQuestionNotAnswered(t, mode) })
	}
}

// Played on the data before change 6 (a), whose sign asks CQ:other_event at
// the inference: the shipped data asks it at sign's exception since (D002).
func inferenceQuestionNotAnswered(t *testing.T, mode string) {
	gs, _ := standaloneAnswerGameOn(t, mode, before6aCore, before6aSchemes, before6aCQs, before6aEdges)
	r := standaloneAnswerPlay(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:sign",
		VariableBindings: map[string]string{"A": "clouds", "B": "rain"}})
	standaloneAnswerPlay(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: r.ArgIDs[0], AnswersCQID: "CQ:other_event"})
	standaloneAnswerPlay(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:consequences_modal",
		VariableBindings: map[string]string{"A": "tax", "G": "clean_air"}})
	if !gs.Questions[0].Open() || gs.Questions[0].LocusStmtID != "" {
		t.Fatalf("standalone support closed an inference question: %+v", gs.Questions[0])
	}
}
