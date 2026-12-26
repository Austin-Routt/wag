package server

import (
	"strings"
	"testing"
)

// A variable that stands for a statement (D181), such as generic support's
// A ("if A, then B; A; so B"), takes the statement its value names: a
// formula of the game's language as that formula, keyed as the board keys
// it, so that "¬ wage_freeze" is the statement ¬wage_freeze (before, the atom
// wage_freeze, its opposite). A value in words is the atom the game makes of
// them, as before. A value with a formula's signs that reads as no formula,
// a formula outside the language, and a negation written not(...) are
// refused by S2, and the board is as it was.
func TestAStatementVariableTakesTheStatementItsValueNames(t *testing.T) {
	s, _ := newExtendedServer(t)
	ts := newHandlerServer(t, s)
	var st State
	if code := call(t, ts, "POST", "/api/games", extendedRequest(true), &st); code != 200 {
		t.Fatalf("new game: %d", code)
	}
	move := func(a map[string]interface{}) moveReply {
		return post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": a})
	}
	generic := func(ground string) map[string]interface{} {
		return map[string]interface{}{"type": "support", "target_stmt_id": "will_occur(price_rise)",
			"scheme_id": "AS:defeasible_modus_ponens", "variable_bindings": map[string]string{"A": ground}}
	}

	statements := len(st.Statements)
	for ground, why := range map[string]string{
		"wage_freeze(":          "does not read as a formula",
		"price_spiral(economy)": "price_spiral/1, which neither the game's language nor a statement of the board has",
		"not(wage_freeze)":      "the game writes it ¬",
		"implies(X,y)":          "a formula with a variable",
	} {
		r := move(generic(ground))
		e, _ := r.Result["error"].(string)
		if r.Result["accepted"] == true || !strings.HasPrefix(e, "S2: ") || !strings.Contains(e, why) {
			t.Fatalf("generic support from %q: want S2 (%s), got %v", ground, why, r.Result)
		}
		if n := len(r.State.Statements); n != statements {
			t.Fatalf("a refused move from %q changed the board: %d statements, not %d", ground, n, statements)
		}
	}

	// Since change 6 (D020) the rule premise of generic support is defeasibly_implies(A,B), and the
	// argument lists the exception rule_excepted(A,B) (D019), as every instance of the scheme does.
	r := move(generic("¬ wage_freeze"))
	if r.Result["accepted"] != true {
		t.Fatalf("generic support from ¬ wage_freeze: %v", r.Result)
	}
	a := r.State.Arguments[r.Result["arg_ids"].([]interface{})[0].(string)]
	// A negation inside a statement is keyed not(X), as the engine writes it
	// (change 6 (b), B2); the premise ¬wage_freeze keeps its sign.
	if got := strings.Join(a.Premises, " "); got != "defeasibly_implies(not(wage_freeze),will_occur(price_rise)) ¬wage_freeze" ||
		a.Conclusion != "will_occur(price_rise)" {
		t.Fatalf("the argument from ¬ wage_freeze: premises %s, conclusion %s", got, a.Conclusion)
	}
	if r := move(map[string]interface{}{"type": "abstain"}); r.Result["accepted"] != true {
		t.Fatalf("Con's pass: %v", r.Result)
	}

	// A conditional is a statement too, and words are an atom, as before.
	r = move(generic("implies(wage_freeze, ¬price_rise)"))
	if r.Result["accepted"] != true {
		t.Fatalf("generic support from a conditional: %v", r.Result)
	}
	a = r.State.Arguments[r.Result["arg_ids"].([]interface{})[0].(string)]
	if got := strings.Join(a.Premises, " "); got != "defeasibly_implies(implies(wage_freeze,not(price_rise)),will_occur(price_rise)) implies(wage_freeze,not(price_rise))" {
		t.Fatalf("the argument from a conditional: premises %s", got)
	}
	if r := move(map[string]interface{}{"type": "abstain"}); r.Result["accepted"] != true {
		t.Fatalf("Con's pass: %v", r.Result)
	}
	r = move(generic("Wage freeze ends"))
	if r.Result["accepted"] != true {
		t.Fatalf("generic support from words: %v", r.Result)
	}
	a = r.State.Arguments[r.Result["arg_ids"].([]interface{})[0].(string)]
	if got := strings.Join(a.Premises, " "); got != "defeasibly_implies(wage_freeze_ends,will_occur(price_rise)) wage_freeze_ends" {
		t.Fatalf("the argument from words: premises %s", got)
	}
}
