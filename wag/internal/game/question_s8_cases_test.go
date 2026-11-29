package game

import (
	"strings"
	"testing"

	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/nascq"
)

// S8's cases from the independent reviewer's follow-up of 28 November 2026, written against 89d68aa
// (where the three wrong premises were taken) and run here as they were sent: a scheme's question at a
// premise, and its defence and attack, are refused at a premise its pattern does not designate; the
// generic challenge of a premise no scheme question covers, a defence of a premise named directly, and
// a defence at the pattern's premise are taken. The real adapter and the shipped schemes; the fixture
// calls NewGame directly, with an answer deadline an inquiry would refuse.
func s8Fixture(t *testing.T) (*GameState, *nascq.NASCQ, *carneades.Adapter, string) {
	t.Helper()
	ad, err := carneades.NewAdapterFromYAML(data.CoreYAML)
	if err != nil {
		t.Fatal(err)
	}
	n, err := nascq.LoadFromBytes(data.SchemesJSON, data.CQsJSON, data.EdgesJSON)
	if err != nil {
		t.Fatal(err)
	}
	cfg, err := ModeConfig("inquiry")
	if err != nil {
		t.Fatal(err)
	}
	cfg.Claim, cfg.Profile, cfg.AllowOther = "should_be_performed(tax)", DefaultProfile(), true
	cfg.AnswerWithin = 3
	gs := NewGame(cfg, ad, n, []string{"Proponent", "Critic"})
	r := s8Play(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:consequences",
		VariableBindings: map[string]string{"A": "tax", "G": "clean_air"}})
	return gs, n, ad, r.ArgIDs[0]
}

func s8Play(t *testing.T, gs *GameState, action nascq.ProposedAction) *TurnResult {
	t.Helper()
	r, err := gs.ExecuteTurn(action)
	if err != nil || r == nil || !r.Accepted {
		t.Fatalf("move refused: %+v => %+v, %v", action, r, err)
	}
	if problems := gs.CheckInvariants(); len(problems) > 0 {
		t.Fatal(problems)
	}
	return r
}

// CQ:likelihood's pattern designates brings_about(tax,clean_air), whether a move names it or not.
func TestS8PatternQuestionAtItsPremise(t *testing.T) {
	gs, n, _, arg := s8Fixture(t)
	for _, id := range []string{"", "brings_about(tax,clean_air)"} {
		t.Run("target="+id, func(t *testing.T) {
			v, err := n.Validate(nascq.ProposedAction{Type: "question", TargetArgID: arg,
				AnswersCQID: "CQ:likelihood", TargetPremiseID: id}, gs.bridge)
			if err != nil || v == nil || v.LocusStmtID != "brings_about(tax,clean_air)" {
				t.Fatalf("the question at its pattern's premise: %+v, %v", v, err)
			}
		})
	}
}

func TestS8RefusesAnotherPremiseOfTheArgument(t *testing.T) {
	gs, n, _, arg := s8Fixture(t)
	for _, typ := range []string{"question", "support", "attack"} {
		t.Run(typ, func(t *testing.T) {
			a := nascq.ProposedAction{Type: typ, TargetArgID: arg,
				AnswersCQID: "CQ:likelihood", TargetPremiseID: "good(clean_air)"}
			if typ != "question" {
				a.SchemeID = "AS:expert_opinion"
				a.VariableBindings = map[string]string{"W": "dr_lee", "D": "environment"}
			}
			v, err := n.Validate(a, gs.bridge)
			if err == nil {
				t.Fatalf("a %s of CQ:likelihood taken at %s; its pattern is brings_about({A},{G})", typ, v.LocusStmtID)
			}
			if !strings.HasPrefix(err.Error(), "S8:") {
				t.Fatalf("refused by another rule than S8: %v", err)
			}
		})
	}
}

func TestS8GenericChallengeAndDirectDefence(t *testing.T) {
	gs, n, _, arg := s8Fixture(t)
	// The generic challenge has no pattern: it is asked of a premise no scheme question covers.
	v, err := n.Validate(nascq.ProposedAction{Type: "question", TargetArgID: arg,
		AnswersCQID: nascq.CQPremiseAcceptable, TargetPremiseID: "good(clean_air)"}, gs.bridge)
	if err != nil || v == nil || v.LocusStmtID != "good(clean_air)" {
		t.Fatalf("the generic challenge of a premise no question covers: %+v, %v", v, err)
	}
	// A defence of a premise named directly answers no question, and no pattern applies to it.
	v, err = n.Validate(nascq.ProposedAction{Type: "support", SchemeID: "AS:expert_opinion",
		TargetArgID: arg, TargetPremiseID: "good(clean_air)",
		VariableBindings: map[string]string{"W": "dr_lee", "D": "environment"}}, gs.bridge)
	if err != nil || v == nil || v.LocusStmtID != "good(clean_air)" {
		t.Fatalf("a direct defence of good(clean_air): %+v, %v", v, err)
	}
	// The generic challenge does not stand in for a scheme's question of its premise.
	_, err = n.Validate(nascq.ProposedAction{Type: "question", TargetArgID: arg,
		AnswersCQID: nascq.CQPremiseAcceptable, TargetPremiseID: "brings_about(tax,clean_air)"}, gs.bridge)
	if err == nil || !strings.HasPrefix(err.Error(), "S8:") {
		t.Fatalf("the generic challenge of a premise a scheme question covers: %v", err)
	}
}

func TestS8DefenceAtThePatternsPremiseAnswersTheQuestion(t *testing.T) {
	gs, _, ad, arg := s8Fixture(t)
	s8Play(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: arg,
		AnswersCQID: "CQ:likelihood"})
	r := s8Play(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:expert_opinion",
		TargetArgID: arg, AnswersCQID: "CQ:likelihood",
		VariableBindings: map[string]string{"W": "dr_lee", "D": "environment"}})
	if len(gs.Questions) != 1 || gs.Questions[0].Open() {
		t.Fatalf("the defence did not answer the question: %+v", gs.Questions)
	}
	if got := ad.Graph.Arguments[r.ArgIDs[0]].Conclusion.Id; got != "brings_about(tax,clean_air)" {
		t.Fatalf("the defence concluded %s", got)
	}
}
