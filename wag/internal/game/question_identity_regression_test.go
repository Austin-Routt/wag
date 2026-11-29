package game_test

import (
	"testing"

	caes "github.com/carneades/carneades-4/src/engine/caes"
	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/game"
	"github.com/yourorg/wag/internal/nascq"
)

// Two generic questions about different premises of one argument share a
// target argument and CQ ID. A response must close only the addressed locus.
func TestQuestionAnswerBindsExactPremise(t *testing.T) {
	for _, byCQ := range []bool{true, false} {
		name := "statement_response"
		if byCQ {
			name = "explicit_cq_response"
		}
		t.Run(name, func(t *testing.T) {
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
			cfg.Claim, cfg.AllowOther, cfg.Profile = "faithful_reconstruction(annotation_a)", true, game.DefaultProfile()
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
				VariableBindings: map[string]string{"C": gs.Claim, "P1": "The annotation preserves the condition.", "P2": "The annotation preserves the modality."}})
			arg := ad.Graph.Arguments[r.ArgIDs[0]]
			p1, p2 := arg.Premises[0].Stmt, arg.Premises[1].Stmt
			play(nascq.ProposedAction{Type: "question", TargetArgID: arg.Id, AnswersCQID: nascq.CQPremiseAcceptable, TargetPremiseID: p1.Id})
			play(nascq.ProposedAction{Type: "abstain"})
			play(nascq.ProposedAction{Type: "question", TargetArgID: arg.Id, AnswersCQID: nascq.CQPremiseAcceptable, TargetPremiseID: p2.Id})
			answer := nascq.ProposedAction{Type: "support", SchemeID: nascq.OtherSchemeID,
				VariableBindings: map[string]string{"P1": "Both texts retain the same if-clause."}}
			if byCQ {
				answer.TargetArgID, answer.AnswersCQID, answer.TargetPremiseID = arg.Id, nascq.CQPremiseAcceptable, p1.Id
			} else {
				answer.TargetStmtID = p1.Id
			}
			a := play(answer)
			if len(gs.Questions) != 2 {
				t.Fatalf("%d questions, want 2", len(gs.Questions))
			}
			if gs.Questions[0].Open() || gs.Questions[0].AnsweredBy != a.ArgIDs[0] {
				t.Fatal("addressed question not answered")
			}
			if !gs.Questions[1].Open() {
				t.Fatalf("unanswered question about %s falsely closed by answer to %s", p2.Id, p1.Id)
			}
			if p1.Label != caes.In || p2.Label != caes.Out || arg.Conclusion.Label != caes.Out {
				t.Fatalf("labels after partial response: p1=%v, p2=%v, conclusion=%v", p1.Label, p2.Label, arg.Conclusion.Label)
			}
		})
	}
}
