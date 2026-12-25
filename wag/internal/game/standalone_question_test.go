package game

import (
	"strings"
	"testing"

	"github.com/yourorg/wag/internal/nascq"
)

// The generic premise question is read apart from the argument's card (the
// open questions, the move history, a prompt's lines), so it names its
// premise in full: two conditionals that differ only in their consequent are
// asked about in two different questions, each naming its consequent
// (docs/game-rules.md: the question names the premise; the researcher's Round
// 7, "display"). Before the fix the card's shorthand made both read "... C".
func TestStandaloneQuestionNamesTheWholePremise(t *testing.T) {
	seen := map[string]string{}
	for _, end := range []string{"the crossing is safer", "traffic moves faster"} {
		g := statementGame(t)
		g.Config.AnyPremise = true
		g.NASCQ.EnablePremiseQuestion()
		id := play(t, g, genericStep("the signal is active", end))
		var rule string
		for _, p := range g.Adapter.Graph.Arguments[id].Premises {
			if p.Stmt != nil && strings.Contains(p.Stmt.Id, "implies(") {
				rule = p.Stmt.Id
			}
		}
		if rule == "" {
			t.Fatalf("%s: the step has no conditional premise", end)
		}
		q := g.QuestionAbout(nascq.CQPremiseAcceptable, id, rule)
		play(t, g, nascq.ProposedAction{Type: "question", TargetArgID: id, TargetPremiseID: rule, AnswersCQID: nascq.CQPremiseAcceptable})
		texts := map[string]string{"the question": q, "the history line": g.DescribeMove(g.MoveHistory[len(g.MoveHistory)-1])}
		for _, oq := range g.BuildView().Questions {
			if oq.PremiseID == rule {
				texts["the open question"] = oq.Question
			}
		}
		if _, ok := texts["the open question"]; !ok {
			t.Errorf("%s: the view lists no open question about %s", end, rule)
		}
		for name, text := range texts {
			if !strings.Contains(text, end) {
				t.Errorf("%s: %s does not name the consequent: %q", end, name, text)
			}
		}
		for other, text := range seen {
			if text == q {
				t.Errorf("the questions about %q and %q read alike: %q", other, end, q)
			}
		}
		seen[end] = q
	}
}
