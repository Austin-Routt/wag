package server

import (
	"fmt"
	"strings"

	"github.com/yourorg/wag/internal/game"
	"github.com/yourorg/wag/internal/nascq"
)

// promptStatementActs describes the existing HTTP statement moves, without
// extending their rules. A record set or moderation excludes them (A0).
// Bare statements may have no argument and hence no short sN reference;
// show their exact IDs so a model can question or concede the right one.
func (ss *Session) promptStatementActs(w func(string, ...interface{})) {
	gs := ss.GS
	if !ss.statementProtocol() || gs.Config.Moderated || gs.Evidence != nil {
		return
	}
	w(`
### Statement acts
These moves use no scheme, bindings or citation. The game still checks A0–A5, W1–W4, C1–C4 and H1–H3.
- Assert a bare statement: {"type":"assert","statement":"a ground formula or your own words"}. It is presumed until challenged; it does not answer a question and does not itself set the central claim. To offer it as a reason for or against a statement already on the board, add "target_stmt_id" and "polarity":"for" or "against"; use "target_arg_id" instead for an argument's inference. An exception must be argued for, not asserted.
- Ask why: {"type":"why","target_stmt_id":"the exact statement ID"}. This questions another player's bare assertion or revealed premise. Its proponent must answer with an argument; repeating the assertion does not answer it.
- Concede: {"type":"concede","target_stmt_id":"the exact statement ID"}. This accepts another player's assertion as stipulated; it then holds whatever is argued. Only concede when you intend that stronger commitment.
- Reveal a missing premise of an argument: {"type":"reveal","target_arg_id":"a1","statement":"the omitted condition"}. You presume this condition and bear its burden if challenged. It must hold without changing any other label when revealed; the engine checks that it is admissible.
`)
	seen := map[string]bool{}
	shown := 0
	for _, a := range gs.Assertions {
		if seen[a.Stmt] {
			continue
		}
		seen[a.Stmt] = true
		if shown >= promptStatements {
			w("(further bare statements omitted)\n")
			break
		}
		var acts []string
		for _, kind := range []string{game.ActWhy, game.ActConcede} {
			if ss.tryAlternative(nascq.ProposedAction{Type: kind, TargetStmtID: a.Stmt}).Legal {
				acts = append(acts, kind)
			}
		}
		choice := "neither why nor concede is legal for you now"
		if len(acts) > 0 {
			choice = "available now: " + strings.Join(acts, ", ")
		}
		w("- statement ID %s: %s [%s]; %s.\n", fmt.Sprintf("%q", a.Stmt), gs.Say(a.Stmt), ss.buildStatementLabel(a.Stmt), choice)
		shown++
	}
}

func (ss *Session) buildStatementLabel(id string) string {
	if s := ss.GS.Adapter.Graph.Statements[id]; s != nil {
		return strings.ToUpper(labelName(s.Label))
	}
	return "ABSENT"
}
