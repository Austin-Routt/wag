package game

import (
	"testing"

	caes "github.com/carneades/carneades-4/src/engine/caes"

	"github.com/yourorg/wag/internal/nascq"
)

// A debate whose claim is not set yet takes the conclusion of Pro's opening
// argument as its claim, at the claim's proof standard (turn.go,
// carneades.Adapter.MakeIssue), also where that conclusion is already a
// position of an issue, formed under PE. A simulation of that argument (the
// board's preview, a planner's look-ahead, a moderated game's trial of a move
// before the moderator sees it) must leave the issue's standard as it was:
// until the review of 24 December 2026 (its E1) a checkpoint restored an
// issue's positions but not its standard, so a preview of the opening argument
// left the issue at the claim's standard (CCE, BRD), and a statement In under
// PE went Out, its arguer's stored score above its live one.

const (
	stormClaim  = "true_in_situation(storm)"
	stormDenied = "¬" + stormClaim
)

// stormSign is Pro's opening argument: a sign of a storm, which concludes
// stormClaim.
func stormSign() nascq.ProposedAction {
	return nascq.ProposedAction{Type: "support", SchemeID: "AS:sign",
		VariableBindings: map[string]string{"A": "distant thunder", "B": "storm"}}
}

// stormIssueDebate is a debate with no claim yet, at the claim standard std,
// in which Pro has asserted stormDenied, so that it and stormClaim are the
// positions of an issue under PE, and Con has argued for it with Other.
func stormIssueDebate(t *testing.T, std caes.Standard) (*GameState, *caes.Issue) {
	t.Helper()
	d := newDataGame(t, "Pro", "Con")
	cfg, err := ModeConfig("debate")
	if err != nil {
		t.Fatal(err)
	}
	cfg.MaxTurns, cfg.ClaimStandard, cfg.AllowOther, cfg.Profile = 0, std, true, DefaultProfile()
	gs := NewGame(cfg, d.Adapter, d.NASCQ, []string{"Pro", "Con"})
	act(t, gs, nascq.ProposedAction{Type: ActAssert, Statement: stormDenied}) // Pro
	play(t, gs, nascq.ProposedAction{Type: "support", SchemeID: nascq.OtherSchemeID, TargetStmtID: stormDenied,
		VariableBindings: map[string]string{"P1": "the sky is clear"}}) // Con
	issue := gs.Adapter.Graph.Statements[stormDenied].Issue
	if gs.Claim != "" || issue == nil || issue.Standard != caes.PE || label(gs, stormDenied) != caes.In || gs.Players[1].Score <= 0 {
		t.Fatalf("the board before the opening argument: claim %q, issue %+v, %s %v, Con %v",
			gs.Claim, issue, stormDenied, label(gs, stormDenied), gs.Players[1].Score)
	}
	return gs, issue
}

func TestASimulatedOpeningArgumentLeavesItsIssuesStandard(t *testing.T) {
	for _, std := range []caes.Standard{caes.PE, caes.CCE, caes.BRD} {
		t.Run(standardName(std), func(t *testing.T) {
			gs, issue := stormIssueDebate(t, std)
			before, con := snapshotOf(gs), gs.Players[1].Score
			r, err := gs.SimulateThen(stormSign(), func(g *GameState) {
				if g.Claim != stormClaim || issue.Standard != std {
					t.Errorf("in the simulation: claim %q at %s, want %s at %s", g.Claim, standardName(issue.Standard), stormClaim, standardName(std))
				}
			})
			if err != nil || !r.Accepted {
				t.Fatalf("the simulated opening argument: %v %+v", err, r)
			}
			if issue.Standard != caes.PE || gs.Claim != "" || label(gs, stormDenied) != caes.In {
				t.Errorf("after the simulation: the issue at %s, claim %q, %s %v; want PE, no claim, in",
					standardName(issue.Standard), gs.Claim, stormDenied, label(gs, stormDenied))
			}
			if after := snapshotOf(gs); after != before {
				t.Errorf("the simulation changed the game:\nbefore %s\nafter  %s", before, after)
			}
			if errs := gs.CheckInvariants(); len(errs) > 0 {
				t.Errorf("after the simulation: %v", errs)
			}
			if live := gs.LiveScores()["Con"]; live != con || gs.Players[1].Score != con {
				t.Errorf("after the simulation: Con's score %v, live %v, was %v", gs.Players[1].Score, live, con)
			}
			// Played, the argument makes its conclusion the claim, at the
			// claim's standard.
			play(t, gs, stormSign())
			if gs.Claim != stormClaim || issue.Standard != std {
				t.Errorf("played: claim %q at %s, want %s at %s", gs.Claim, standardName(issue.Standard), stormClaim, standardName(std))
			}
		})
	}
}

// A moderated game tries a move before it holds it for the moderator (turn.go):
// the opening argument the moderator rejects leaves the issue's standard as it
// was, as it leaves everything else.
func TestARejectedOpeningArgumentLeavesItsIssuesStandard(t *testing.T) {
	gs, issue := stormIssueDebate(t, caes.CCE)
	gs.Config.Moderated = true
	r, err := gs.ExecuteTurn(stormSign())
	if err != nil || !r.Pending {
		t.Fatalf("the opening argument is held for the moderator: %v %+v", err, r)
	}
	if issue.Standard != caes.PE || label(gs, stormDenied) != caes.In {
		t.Errorf("the held move's trial left the issue at %s, %s %v", standardName(issue.Standard), stormDenied, label(gs, stormDenied))
	}
	if _, err := gs.Moderate(false, 0, "not yet"); err != nil {
		t.Fatal(err)
	}
	if issue.Standard != caes.PE || gs.Claim != "" || label(gs, stormDenied) != caes.In {
		t.Errorf("rejected: the issue at %s, claim %q, %s %v; want PE, no claim, in",
			standardName(issue.Standard), gs.Claim, stormDenied, label(gs, stormDenied))
	}
	if errs := gs.CheckInvariants(); len(errs) > 0 {
		t.Errorf("after the rejection: %v", errs)
	}
}
