package game

import (
	"bytes"
	"math/rand"
	"strings"
	"testing"

	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/nascq"
)

// A scheme's question at a premise is about the premise its pattern designates (S8): a move that
// names another premise for it is refused, so that a question's identity (its argument, question and
// premise; ExecuteTurn closes it by those) is one an answer can meet. The built-in agents' answers due
// are what closes the question, its premise included, and the human command line names the premise
// and the move that answers it. (The independent check of 2m, W6 and N8: CQ:likelihood could be asked
// of good(G); after 89d68aa the agents' defence at brings_about no longer closed it, and the agent that
// owed the answer lost at the question's deadline.)

// consequenceArgument plays Alice's AS:consequences argument and returns the game, the argument, the
// premise CQ:likelihood's pattern designates (brings_about) and another premise of it.
func consequenceArgument(t *testing.T) (gs *GameState, arg, pattern, other string) {
	t.Helper()
	gs = newShippedGame(t, prevEdges, "Alice", "Bob")
	gs.Config.MaxTurns = 0
	gs.Config.AnswerWithin = 2
	arg = play(t, gs, nascq.ProposedAction{Type: "support", SchemeID: "AS:consequences",
		VariableBindings: map[string]string{"A": "tax meat", "G": "lower emissions"}})
	for _, p := range gs.Adapter.Graph.Arguments[arg].Premises {
		if strings.HasPrefix(p.Stmt.Id, "brings_about") {
			pattern = p.Stmt.Id
		} else if other == "" {
			other = p.Stmt.Id
		}
	}
	if pattern == "" || other == "" {
		t.Fatalf("the premises of %s: pattern %q, other %q", arg, pattern, other)
	}
	return gs, arg, pattern, other
}

func TestPatternQuestionNamesTheDesignatedPremise(t *testing.T) {
	gs, arg, pattern, other := consequenceArgument(t)
	r, err := gs.ExecuteTurn(nascq.ProposedAction{Type: "question", TargetArgID: arg, AnswersCQID: "CQ:likelihood", TargetPremiseID: other})
	if err != nil {
		t.Fatal(err)
	}
	want := `S8: CQ "CQ:likelihood" is about premise "` + pattern + `"`
	if r.Accepted || !strings.Contains(r.Error, want) {
		t.Fatalf("CQ:likelihood naming %s: accepted %v, %q; want it refused: %s", other, r.Accepted, r.Error, want)
	}
	// Named as its pattern designates it, the question is asked, about that premise.
	play(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: arg, AnswersCQID: "CQ:likelihood", TargetPremiseID: pattern})
	if len(gs.Questions) != 1 || gs.Questions[0].LocusStmtID != pattern {
		t.Fatalf("questions %+v, want one about %s", gs.Questions, pattern)
	}
	// A defence of the same question, made as the agents make one from its template, is refused when
	// it names another premise, and taken when it names the question's.
	var defence *nascq.ActionTemplate
	for _, d := range dueAnswers(gs.BuildObservation()) {
		if d.AnswersCQID == "CQ:likelihood" && d.TargetArgID == arg {
			defence = &d
			break
		}
	}
	if defence == nil {
		t.Fatal("no defence of CQ:likelihood among the answers due")
	}
	a := gs.forProfile(fill(rand.New(rand.NewSource(1)), *defence, gs.vocabulary()))
	a.TargetPremiseID = other
	r, err = gs.ExecuteTurn(a)
	if err != nil {
		t.Fatal(err)
	}
	if r.Accepted || !strings.Contains(r.Error, want) {
		t.Fatalf("a defence of CQ:likelihood naming %s: accepted %v, %q; want it refused: %s", other, r.Accepted, r.Error, want)
	}
	a.TargetPremiseID = pattern
	play(t, gs, a)
	if gs.Questions[0].Open() {
		t.Errorf("the defence naming %s did not close the question about it", pattern)
	}
}

func TestAgentsAnswerTheQuestionAsked(t *testing.T) {
	gs, arg, pattern, _ := consequenceArgument(t)
	play(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: arg, AnswersCQID: "CQ:likelihood"})
	if gs.Questions[0].LocusStmtID != pattern {
		t.Fatalf("the question is about %q, want %q", gs.Questions[0].LocusStmtID, pattern)
	}
	due := dueAnswers(gs.BuildObservation())
	if len(due) == 0 {
		t.Fatal("no answer due offered for the open question")
	}
	for _, d := range due {
		if d.Type != "support" || d.TargetArgID != arg || d.AnswersCQID != "CQ:likelihood" || d.LocusStmtID != pattern {
			t.Errorf("an answer due that does not close the question: %s %s %s premise %q locus %q stmt %q",
				d.Type, d.SchemeID, d.AnswersCQID, d.TargetPremiseID, d.LocusStmtID, d.TargetStmtID)
		}
	}
	// The agent that owes the answer gives it, and the question closes: no loss at its deadline.
	alice := NewRandomAgent("Alice", 1, 0, 0.5)
	for i := 0; i < 6 && !gs.Terminated; i++ {
		if gs.ActivePlayer().ID == "Bob" {
			if _, err := gs.ExecuteTurn(nascq.ProposedAction{Type: "abstain"}); err != nil {
				t.Fatal(err)
			}
			continue
		}
		if _, err := gs.ExecuteTurn(alice.ChooseAction(gs.BuildObservation())); err != nil {
			t.Fatal(err)
		}
	}
	if gs.Questions[0].Open() {
		t.Errorf("the question about %s is still open after the agent's turns", pattern)
	}
	if gs.Loser == "Alice" && strings.Contains(gs.TerminationReason, "unanswered") {
		t.Errorf("the agent lost at the question's deadline: %s", gs.TerminationReason)
	}
}

func TestHumanIsToldWhichPremiseAndHowToAnswer(t *testing.T) {
	gs, arg, pattern, _ := consequenceArgument(t)
	play(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: arg, AnswersCQID: "CQ:likelihood"})
	var out bytes.Buffer
	h := NewHumanAgent("Alice", strings.NewReader("6\n"), &out) // [6] Pass
	if a := h.ChooseAction(gs.BuildObservation()); a.Type != "abstain" {
		t.Fatalf("the human's choice %q, want abstain", a.Type)
	}
	var line string
	for _, l := range strings.Split(out.String(), "\n") {
		if strings.Contains(l, "! Bob asks you about") {
			line = l
		}
	}
	if want := gs.QuestionAbout("CQ:likelihood", arg, pattern); !strings.Contains(line, want) {
		t.Errorf("the human's prompt %q does not name the question about the premise (%q)", line, want)
	}
	if !strings.Contains(out.String(), "or For or against → for "+pattern) {
		t.Errorf("the human is not told that an argument for %s answers it:\n%s", pattern, out.String())
	}
}

// The challenge of a premise (CQ:premise_acceptable) has no defence of its own: an argument for the
// premise answers it. The agents' answers due are those arguments, and the human is told so, with the
// premise named (on the data the game ships, in the inquiry setup of TestPremiseQuestionsStayApart).
func TestPremiseChallengeIsAnsweredForItsPremise(t *testing.T) {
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
	cfg.Claim, cfg.AllowOther, cfg.Profile = "the_reading_is_faithful", true, DefaultProfile()
	cfg.AnswerWithin = 2
	gs := NewGame(cfg, ad, n, []string{"Annotator", "Critic"})
	arg := play(t, gs, nascq.ProposedAction{Type: "support", SchemeID: nascq.OtherSchemeID,
		VariableBindings: map[string]string{"C": gs.Claim, "P1": "The reading keeps the condition.", "P2": "The reading keeps the modality."}})
	p1 := ad.Graph.Arguments[arg].Premises[0].Stmt.Id
	play(t, gs, nascq.ProposedAction{Type: "question", TargetArgID: arg, AnswersCQID: nascq.CQPremiseAcceptable, TargetPremiseID: p1})

	due := dueAnswers(gs.BuildObservation())
	if len(due) == 0 {
		t.Fatal("no answer due offered for the challenge of a premise")
	}
	for _, d := range due {
		if d.Type != "support" || d.TargetStmtID != p1 {
			t.Errorf("an answer due that is not an argument for %s: %s %s stmt %q", p1, d.Type, d.SchemeID, d.TargetStmtID)
		}
	}
	var out bytes.Buffer
	if a := NewHumanAgent("Annotator", strings.NewReader("6\n"), &out).ChooseAction(gs.BuildObservation()); a.Type != "abstain" {
		t.Fatalf("the human's choice %q, want abstain", a.Type)
	}
	var prompt string // the prompt's own line (the state printed above it names open questions too)
	for _, l := range strings.Split(out.String(), "\n") {
		if strings.Contains(l, "! Critic asks you about") {
			prompt = l
		}
	}
	if want := gs.QuestionAbout(nascq.CQPremiseAcceptable, arg, p1); !strings.Contains(prompt, want) || !strings.Contains(want, "keeps the condition") {
		t.Errorf("the human's prompt %q does not name the premise challenged (%q)", prompt, want)
	}
	if !strings.Contains(out.String(), "Answer it: For or against → for "+p1+".") {
		t.Errorf("the human is not told that an argument for %s answers it:\n%s", p1, out.String())
	}
	annotator := NewRandomAgent("Annotator", 1, 0, 0.5)
	if _, err := gs.ExecuteTurn(annotator.ChooseAction(gs.BuildObservation())); err != nil {
		t.Fatal(err)
	}
	if gs.Questions[0].Open() {
		t.Errorf("the agent's answer did not close the challenge of %s (%s)", p1, gs.LastRejection)
	}
}

// A defence offered for the generic challenge of a premise is among the answers due when it names the
// premise asked about, and not when it names another premise of the argument. The shipped data offer no
// such defence (the challenge is answered by an argument for the premise), so the templates are set here.
// From the independent reviewer's follow-up of 28 November 2026 (their probe, with the command line's
// fixture, wizardGame). It catches the answers due without the question's premise, which the shipped
// data could not (planted defect Q8 of 79aaaf7).
func TestAnswersDueKeepAnOfferedDefenceOfThePremiseAsked(t *testing.T) {
	gs, arg, premises := wizardGame(t, 1)
	wizardAsk(t, gs, arg, premises[0])
	obs := gs.BuildObservation()
	obs.AvailableActions = nil
	for _, premise := range premises {
		obs.AvailableActions = append(obs.AvailableActions, nascq.ActionTemplate{
			Type: "support", SchemeID: nascq.OtherSchemeID, TargetArgID: arg,
			AnswersCQID: nascq.CQPremiseAcceptable, TargetPremiseID: premise, LocusStmtID: premise,
		})
	}
	due := dueAnswers(obs)
	if len(due) != 1 || due[0].TargetPremiseID != premises[0] {
		t.Fatalf("answers due %+v; want the defence of %s only", due, premises[0])
	}
	wizardPlay(t, gs, due[0].Action(map[string]string{"P1": "The source and the reconstruction keep the same condition."}))
	if gs.Questions[0].Open() {
		t.Fatal("the defence offered did not answer its question")
	}
}
