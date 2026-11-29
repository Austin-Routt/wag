package game_test

import (
	"strings"
	"testing"

	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/game"
	"github.com/yourorg/wag/internal/nascq"
)

// Two challenges of one argument's premises are two questions (docs/game-rules.md, the question
// protocol: "a defence that names the question"). Beside TestQuestionAnswerBindsExactPremise: the
// answer deadline holds for the premise not answered, and the view and the text observation name the
// premise each question is about, so that a player told to answer "with a defence (the same target and
// answers_cq_id)" can tell them apart.
func TestPremiseQuestionsStayApart(t *testing.T) {
	ad, err := carneades.NewAdapterFromYAML(data.CoreYAML)
	if err != nil {
		t.Fatal(err)
	}
	n, err := nascq.LoadFromBytes(data.SchemesJSON, data.CQsJSON, data.EdgesJSON)
	if err != nil {
		t.Fatal(err)
	}
	cfg, err := game.ModeConfig("inquiry")
	if err != nil {
		t.Fatal(err)
	}
	cfg.Claim, cfg.AllowOther, cfg.Profile = "the_reading_is_faithful", true, game.DefaultProfile()
	cfg.AnswerWithin = 2
	gs := game.NewGame(cfg, ad, n, []string{"Annotator", "Critic"})
	play := func(action nascq.ProposedAction) *game.TurnResult {
		t.Helper()
		r, err := gs.ExecuteTurn(action)
		if err != nil || !r.Accepted {
			t.Fatalf("move rejected: %+v, %v", r, err)
		}
		if problems := gs.CheckInvariants(); len(problems) > 0 {
			t.Fatal(problems)
		}
		return r
	}
	r := play(nascq.ProposedAction{Type: "support", SchemeID: nascq.OtherSchemeID,
		VariableBindings: map[string]string{"C": gs.Claim, "P1": "The reading keeps the condition.", "P2": "The reading keeps the modality."}})
	arg := ad.Graph.Arguments[r.ArgIDs[0]]
	p1, p2 := arg.Premises[0].Stmt, arg.Premises[1].Stmt
	play(nascq.ProposedAction{Type: "question", TargetArgID: arg.Id, AnswersCQID: nascq.CQPremiseAcceptable, TargetPremiseID: p1.Id})
	play(nascq.ProposedAction{Type: "abstain"})
	play(nascq.ProposedAction{Type: "question", TargetArgID: arg.Id, AnswersCQID: nascq.CQPremiseAcceptable, TargetPremiseID: p2.Id})

	// The view names each question's premise, and its question names the premise's words.
	v := gs.BuildView()
	if len(v.Questions) != 2 {
		t.Fatalf("%d open questions in the view, want 2", len(v.Questions))
	}
	for i, want := range []struct{ id, words string }{{p1.Id, "condition"}, {p2.Id, "modality"}} {
		q := v.Questions[i]
		if q.PremiseID != want.id || !strings.Contains(q.Question, want.words) {
			t.Errorf("view question %d: premise %q, %q; want premise %q and the words %q", i, q.PremiseID, q.Question, want.id, want.words)
		}
	}
	// So does the text observation's list of open questions.
	var asked []string
	for _, l := range strings.Split(game.RenderState(gs), "\n") {
		if strings.HasPrefix(strings.TrimSpace(l), "? Critic asks") {
			asked = append(asked, l)
		}
	}
	if len(asked) != 2 || !strings.Contains(asked[0], "keeps the condition") || !strings.Contains(asked[1], "keeps the modality") {
		t.Errorf("the observation's open questions do not name their premises: %q", asked)
	}

	// The annotator answers the first premise's question only, naming it.
	play(nascq.ProposedAction{Type: "support", SchemeID: nascq.OtherSchemeID, TargetArgID: arg.Id,
		AnswersCQID: nascq.CQPremiseAcceptable, TargetPremiseID: p1.Id,
		VariableBindings: map[string]string{"P1": "Both texts keep the same if-clause."}})
	if gs.Questions[0].Open() || !gs.Questions[1].Open() {
		t.Fatalf("after the answer about %s: open %v and %v, want closed and open", p1.Id, gs.Questions[0].Open(), gs.Questions[1].Open())
	}
	// The second premise's question is left unanswered: the deadline (two of the annotator's turns) holds.
	play(nascq.ProposedAction{Type: "abstain"})
	play(nascq.ProposedAction{Type: "abstain"})
	if gs.Loser != "Annotator" || !gs.Terminated || !strings.Contains(gs.TerminationReason, "unanswered") {
		t.Fatalf("the second question's deadline did not hold: loser %q, terminated %v, %q", gs.Loser, gs.Terminated, gs.TerminationReason)
	}
}
