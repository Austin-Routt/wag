package server

import (
	"bytes"
	"encoding/json"
	"io"
	"testing"

	"github.com/yourorg/wag/internal/game"
)

// A game of a discussion whose thesis is of value or of fact (D140 (d);
// played since the owner's decision of 10 December 2026) is made from its
// case record as the replay makes it (docs/kialo-batch2/to_wag.py): its
// claim is the thesis's formula and its agent the default one, and a pro
// argues for the claim with Other, a con against it. Before, the case record
// was refused: its thesis names no action.
func TestNewGameOfValueOrFact(t *testing.T) {
	ts := newTestServer(t)
	for kind, claim := range map[string]string{"value": "accurate(depiction_of_men_in_the_man)", "fact": "reduces(night_ferry,late_shift_absences)"} {
		cs := `{"format": "wag-case/1", "id": "kialo-` + kind + `",
		 "thesis": {"claim": "1", "kind": "` + kind + `", "formula": "` + claim + `"},
		 "default_context": "present", "contexts": [{"id": "present", "text": "Judged now."}],
		 "actors": [], "actions": [], "contraries": [["accurate", "inaccurate"]]}`
		req, _ := json.Marshal(map[string]interface{}{"title": "A thesis of " + kind, "mode": "debate", "allow_other": true,
			"seats": []Seat{{Name: "Pro", Kind: "human"}, {Name: "Con", Kind: "human"}}, "claim": claim,
			"concede_on_pass": false, "max_rounds": 0, "case": json.RawMessage(cs)})
		resp, err := direct.Post(ts.URL+"/api/games", "application/json", bytes.NewReader(req))
		if err != nil {
			t.Fatal(err)
		}
		body, _ := io.ReadAll(resp.Body)
		resp.Body.Close()
		if resp.StatusCode != 200 {
			t.Fatalf("a game of a thesis of %s: %d %s", kind, resp.StatusCode, body)
		}
		var st State
		if err := json.Unmarshal(body, &st); err != nil {
			t.Fatal(err)
		}
		if p := st.Profile; st.Claim != claim || p == nil || p.Agent != game.DefaultAgent || p.Source != "case:kialo-"+kind ||
			p.Situation != "Judged now." {
			t.Fatalf("a game of a thesis of %s: its claim %q, its profile %+v", kind, st.Claim, p)
		}
		for _, m := range []struct{ typ, concludes, label string }{{"support", claim, "in"}, {"attack", "¬" + claim, ""}} {
			mr := post(t, ts, "/api/games/"+st.ID+"/move", map[string]interface{}{"action": map[string]interface{}{
				"type": m.typ, "target_stmt_id": claim, "scheme_id": "AS:other",
				"variable_bindings": map[string]string{"P1": "a ground the " + m.typ + " gives"}}})
			ids, _ := mr.Result["arg_ids"].([]interface{})
			if mr.Result["accepted"] != true || len(ids) != 1 {
				t.Fatalf("a thesis of %s, the %s: %v", kind, m.typ, mr.Result)
			}
			if arg := mr.State.Arguments[ids[0].(string)]; arg == nil || arg.Conclusion != m.concludes {
				t.Errorf("a thesis of %s, the %s: its argument %+v, not one concluding %s", kind, m.typ, arg, m.concludes)
			}
			if s := mr.State.Statements[claim]; m.label != "" && (s == nil || s.Label != m.label) {
				t.Errorf("a thesis of %s, after the %s: the claim is %+v, not %s", kind, m.typ, s, m.label)
			}
		}
	}
}
