package game

import (
	"fmt"
	"strings"
	"testing"

	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/nascq"
)

// The command line's question menu offers a question once for each premise it can be asked about, says
// which premise, marks as asked only the question about that premise, and the move it makes names the
// premise chosen. Before, the menu kept one entry for each question (CQ:premise_acceptable once for all of
// an argument's premises) and its move named no premise, which S8 refuses ("name the premise", −5
// points). From the independent reviewer's follow-up of 28 November 2026 (patch 0003, its tests); the
// independent check of 2n had recorded the same gap (N7).

// These probes play a direct engine fixture (wizardGame), not a configuration an inquiry accepts; they
// use the real menu, observation, validation and game state.
func TestHumanCanAskEachGenericPremise(t *testing.T) {
	for premiseIndex := 0; premiseIndex < 2; premiseIndex++ {
		t.Run(fmt.Sprintf("premise_%d", premiseIndex+1), func(t *testing.T) {
			gs, arg, premises := wizardGame(t, 2)
			obs := gs.BuildObservation()
			seen := map[[2]string]bool{}
			choice, wantChoice := 0, 0
			for _, tmpl := range obs.AvailableActions {
				if tmpl.Type != "question" || tmpl.TargetArgID != arg {
					continue
				}
				key := [2]string{tmpl.AnswersCQID, tmpl.LocusStmtID}
				if seen[key] {
					continue
				}
				seen[key] = true
				choice++
				if tmpl.AnswersCQID == nascq.CQPremiseAcceptable && tmpl.TargetPremiseID == premises[premiseIndex] {
					wantChoice = choice
				}
			}
			if wantChoice == 0 {
				t.Fatal("the fixture has no question template for the premise chosen")
			}
			var out strings.Builder
			input := fmt.Sprintf("5\n1\n%d\n", wantChoice)
			a := NewHumanAgent("Critic", strings.NewReader(input), &out).ChooseAction(obs)
			t.Logf("input=%q action=%+v", input, a)
			t.Logf("terminal output:\n%s", out.String())
			// A question with no premise is played, so that the log shows the game's own answer to it.
			if a.Type == "question" && a.TargetPremiseID == "" {
				r, err := gs.ExecuteTurn(a)
				t.Logf("the game's answer to a question with no premise: %+v, error %v", r, err)
			}
			if a.Type != "question" || a.AnswersCQID != nascq.CQPremiseAcceptable || a.TargetArgID != arg || a.TargetPremiseID != premises[premiseIndex] {
				t.Fatalf("the command line lost the premise chosen: got %+v, want %s", a, premises[premiseIndex])
			}
			questionSection := strings.SplitN(out.String(), "Which critical question?", 2)
			if len(questionSection) != 2 || !strings.Contains(questionSection[1], "preserves the condition") || !strings.Contains(questionSection[1], "preserves the modality") {
				t.Fatal("the question menu does not name both premises")
			}
			wizardPlay(t, gs, a)
			if len(gs.Questions) != 1 || gs.Questions[0].LocusStmtID != premises[premiseIndex] {
				t.Fatalf("the question chosen was not asked: %+v", gs.Questions)
			}
		})
	}
}

func TestHumanAskedMarkerNamesOnlyItsPremise(t *testing.T) {
	gs, arg, premises := wizardGame(t, 3)
	wizardAsk(t, gs, arg, premises[0])
	wizardPlay(t, gs, nascq.ProposedAction{Type: "abstain"})
	var out strings.Builder
	NewHumanAgent("Critic", strings.NewReader("5\n1\n3\n"), &out).ChooseAction(gs.BuildObservation())
	var conditionLine, modalityLine string
	for _, line := range strings.Split(out.String(), "\n") {
		if strings.Contains(line, "Challenge —") && strings.Contains(line, "preserves the condition") {
			conditionLine = line
		}
		if strings.Contains(line, "Challenge —") && strings.Contains(line, "preserves the modality") {
			modalityLine = line
		}
	}
	t.Logf("condition=%q modality=%q", conditionLine, modalityLine)
	if conditionLine == "" || modalityLine == "" {
		t.Fatal("the question menu merges the two challenges of a premise")
	}
	if !strings.Contains(conditionLine, "[asked by Critic]") || strings.Contains(modalityLine, "[asked by Critic]") {
		t.Fatal("the asked marker does not name only the premise challenged")
	}
}

// wizardGame plays an argument with two premises (Other, an inquiry's claim) through NewGame directly,
// with an answer deadline, which CheckInquiry refuses in an inquiry: an engine fixture for the menu,
// not a configuration offered. TestHumanOrdinaryQuestionStillWorks plays the cq mode.
func wizardGame(t *testing.T, deadline int) (*GameState, string, []string) {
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
	cfg.Claim = "reading_is_faithful"
	cfg.AllowOther = true
	cfg.Profile = DefaultProfile()
	cfg.AnswerWithin = deadline
	gs := NewGame(cfg, ad, n, []string{"Annotator", "Critic"})
	r := wizardPlay(t, gs, nascq.ProposedAction{Type: "support", SchemeID: nascq.OtherSchemeID,
		VariableBindings: map[string]string{"C": cfg.Claim, "P1": "The reconstruction preserves the condition.", "P2": "The reconstruction preserves the modality."}})
	arg := ad.Graph.Arguments[r.ArgIDs[0]]
	return gs, arg.Id, []string{arg.Premises[0].Stmt.Id, arg.Premises[1].Stmt.Id}
}

func wizardPlay(t *testing.T, gs *GameState, a nascq.ProposedAction) *TurnResult {
	t.Helper()
	r, err := gs.ExecuteTurn(a)
	if err != nil || (!r.Accepted && !r.Abstained) {
		t.Fatalf("move %+v: result %+v, error %v", a, r, err)
	}
	if p := gs.CheckInvariants(); len(p) > 0 {
		t.Fatal(p)
	}
	return r
}

func wizardAsk(t *testing.T, gs *GameState, arg, premise string) {
	t.Helper()
	wizardPlay(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: arg,
		AnswersCQID: nascq.CQPremiseAcceptable, TargetPremiseID: premise})
}

// A scheme's question at a premise is asked through the same menu: its move names the premise its
// pattern designates, as S8 asks.
func TestHumanOrdinaryQuestionStillWorks(t *testing.T) {
	ad, err := carneades.NewAdapterFromYAML(data.CoreYAML)
	if err != nil {
		t.Fatal(err)
	}
	n, err := nascq.LoadFromBytes(data.SchemesJSON, data.CQsJSON, data.EdgesJSON)
	if err != nil {
		t.Fatal(err)
	}
	cfg, err := ModeConfig("cq")
	if err != nil {
		t.Fatal(err)
	}
	cfg.Profile = DefaultProfile()
	gs := NewGame(cfg, ad, n, []string{"Alice", "Bob"})
	r := wizardPlay(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:consequences", VariableBindings: map[string]string{"A": "tax_meat", "G": "less_harm"}, Declare: []nascq.ActionDecl{{ID: "tax_meat", Actor: DefaultAgent}}})
	arg := r.ArgIDs[0]
	obs := gs.BuildObservation()
	seen := map[[2]string]bool{}
	choice, wantChoice := 0, 0
	var premise string
	for _, tmpl := range obs.AvailableActions {
		if tmpl.Type != "question" || tmpl.TargetArgID != arg {
			continue
		}
		key := [2]string{tmpl.AnswersCQID, tmpl.LocusStmtID}
		if seen[key] {
			continue
		}
		seen[key] = true
		choice++
		if tmpl.AnswersCQID == "CQ:likelihood" {
			wantChoice = choice
			premise = tmpl.LocusStmtID
		}
	}
	if wantChoice == 0 {
		t.Fatal("no CQ:likelihood question in the fixture")
	}
	var out strings.Builder
	a := NewHumanAgent("Bob", strings.NewReader(fmt.Sprintf("5\n1\n%d\n", wantChoice)), &out).ChooseAction(obs)
	if a.Type != "question" || a.AnswersCQID != "CQ:likelihood" || a.TargetArgID != arg {
		t.Fatalf("the wrong question: %+v", a)
	}
	wizardPlay(t, gs, a)
	if len(gs.Questions) != 1 || gs.Questions[0].LocusStmtID != premise {
		t.Fatalf("the wrong premise: %+v", gs.Questions)
	}
}
