package game

import (
	"strings"
	"testing"

	"github.com/yourorg/wag/data"
	"github.com/yourorg/wag/internal/carneades"
	"github.com/yourorg/wag/internal/nascq"
)

// newFGameExtended is item F's board with the extended schemes, loaded before
// the game is made, as the server makes an extended game (Config.Extended),
// so that every extended scheme takes Other and the premise challenge.
func newFGameExtended(t *testing.T) *fgame {
	t.Helper()
	ad, err := carneades.NewAdapterFromYAML(data.CoreYAML)
	if err != nil {
		t.Fatal(err)
	}
	if err := ad.AddTheory(data.ExtendedYAML); err != nil {
		t.Fatal(err)
	}
	n, err := nascq.LoadFromBytes(data.SchemesJSON, data.CQsJSON, data.EdgesJSON)
	if err != nil {
		t.Fatal(err)
	}
	if err := n.Extend(data.ExtendedNASCQ); err != nil {
		t.Fatal(err)
	}
	cfg := DefaultGameConfig()
	cfg.MaxTurns, cfg.AbstentionThreshold = 0, 1000
	cfg.AllowOther, cfg.AnyPremise, cfg.Extended = true, true, true
	cfg.Profile = itemfProfile()
	return &fgame{t: t, gs: NewGame(cfg, ad, n, []string{"Pro", "Con"})}
}

// A bare "no" to 56 CQ1, at the argument from an exceptional case (the D047
// review of change 6 (a), round 3, RULES 3). exceptional: R can be waived for
// any case that is an exception to it, waivable_for_exceptions(R); X is an
// exception to R, case_exception(R,X); presumed, exception_backed(R,X):
// unless X is a recognized kind of exception to R, there is evidence that the
// rule does not reach it; so rule_waived(R,X). Its bridge takes rule_waived(R,X)
// to the established rule's exception, rule_exception_or_excuse(R,C), for a
// conclusion C about the case. 56 CQ1 asks whether X is an exception of a
// kind already recognized under R, at case_exception(R,X); 56 CQ2 asks, of a
// case of no recognized kind, what evidence shows that R does not reach it, at
// exception_backed(R,X). A reply that only denies that X is of a recognized
// kind does not show that it is no exception, since the book asks CQ2 of just
// such a case: it presses CQ2, whose evidence the claimant then owes, and
// qualification, case_exception(R,X), stands (the rule proposal, its example
// 22, the guidelines' OC19, the catalogue's 56/CQ1). A reply that X is no
// exception at all, with a reason, answers CQ1 at case_exception(R,X).
//
// Until this change the game asked CQ1 alone at case_exception(R,X): a bare
// "no" tied that premise's presumption, so that the claimant owed its
// qualification, and CQ2's question stayed unasked. Now the game does not ask
// CQ1 alone (Q1, naming CQ2: generate.py's PRESSES); the bare negative is CQ2
// asked alone.
func TestExceptionalBareNegativeOnRecognition(t *testing.T) {
	const (
		rule      = "the_zero_rule"
		absence   = "anas_operation"
		zero      = "ana_scores_zero"
		qualifies = "case_exception(the_zero_rule,anas_operation)"
		backed    = "exception_backed(the_zero_rule,anas_operation)"
		waived    = "rule_waived(the_zero_rule,anas_operation)"
		excused   = "rule_exception_or_excuse(the_zero_rule,ana_scores_zero)"
		cq1, cq2  = "CQ:exceptional:56.CQ1", "CQ:exceptional:56.CQ2"
	)
	board := func(t *testing.T) (g *fgame, r, ex, br string) {
		t.Helper()
		g = newFGameExtended(t)
		r = g.play("Con", support("AS:established_rule", vb("R", rule, "C", zero)))
		ex = g.play("Pro", support("AS:exceptional", vb("R", rule, "X", absence)))
		br = g.play("Pro", support("AS:bridge_from_exceptional_case", vb("R", rule, "X", absence, "C", zero)))
		if got := g.conclusion(br); got != excused {
			t.Fatalf("the bridge concludes %s", got)
		}
		g.inForce(ex, br)
		g.mustIn(excused)
		g.outOfForce(r) // the exception defeats the rule's application
		g.mustNotIn(zero)
		return g, r, ex, br
	}
	t.Run("the bare negative on recognition presses CQ2", func(t *testing.T) {
		g, r, ex, br := board(t)
		// Asked alone, CQ1 would deny qualification: the game does not ask it
		// so, and names CQ2.
		g.refuse("Con", ask(cq1, ex), "Q1")
		for _, w := range []string{cq1, cq2, "ask that one", "with a reason"} {
			if !strings.Contains(g.gs.LastRejection, w) {
				t.Fatalf("the refusal does not say %q: %s", w, g.gs.LastRejection)
			}
		}
		g.play("Con", ask(cq2, ex))
		// Qualification stands; the evidence is owed, at exception_backed(R,X).
		g.mustIn(qualifies)
		g.mustNotIn(backed)
		open := 0
		for _, q := range g.gs.Questions {
			if q.Open() && q.TargetArgID == ex {
				open++
				if q.CQID != cq2 || q.LocusStmtID != backed || q.Owner != "Pro" {
					t.Fatalf("the open question: %+v", q)
				}
			}
		}
		if open != 1 {
			t.Fatalf("%d open questions of %s", open, ex)
		}
		// While it is owed, the argument from the exceptional case is out of
		// force. The bridge's premise, rule_waived(R,X), is its own mover's
		// presumption; once it is challenged too, the waiver rests on that
		// argument, and the rule applies again.
		g.outOfForce(ex)
		g.inForce(br)
		g.play("Con", nascq.ProposedAction{Type: "question", AnswersCQID: nascq.CQPremiseAcceptable, TargetArgID: br, TargetPremiseID: waived})
		g.mustNotIn(waived)
		g.outOfForce(br)
		g.inForce(r)
		g.mustIn(zero)
		// The claimant's evidence answers CQ2: the waiver, and the exception,
		// stand again.
		g.play("Pro", answer("support", cq2, nascq.OtherSchemeID, ex,
			vb("P1", "the zero rule is there to penalise absences nobody excused, and a booked operation was excused")))
		g.answeredBy(ex, g.gs.MoveHistory[len(g.gs.MoveHistory)-1].ArgIDs[0], cq2)
		g.mustIn(backed)
		g.mustIn(qualifies)
		g.inForce(ex, br)
		g.mustIn(waived)
		g.outOfForce(r)
		g.mustNotIn(zero)
	})
	t.Run("a reasoned denial answers CQ1 at the premise", func(t *testing.T) {
		g, _, ex, _ := board(t)
		g.play("Con", answer("attack", cq1, nascq.OtherSchemeID, ex,
			vb("P1", "her case is no exception at all: the board moves a paper that clashes with a planned absence, and she never asked it to")))
		g.mustNotIn(qualifies)
		g.mustIn(backed) // not asked: the reply is about qualification
		g.outOfForce(ex)
	})
	t.Run("the offers", func(t *testing.T) {
		g, _, ex, _ := board(t)
		var alone, answers []string
		for _, tm := range g.gs.EnumerateActions([]string{ex}) {
			switch {
			case tm.Type == "question":
				alone = append(alone, tm.AnswersCQID)
			case tm.AnswersCQID == cq1:
				answers = append(answers, tm.Type)
			}
		}
		for _, q := range alone {
			if q == cq1 {
				t.Fatalf("CQ1 is offered alone: %v", alone)
			}
		}
		if !strings.Contains(strings.Join(alone, " "), cq2) || len(answers) == 0 {
			t.Fatalf("offered alone %v, answers to CQ1 %v", alone, answers)
		}
	})
}
