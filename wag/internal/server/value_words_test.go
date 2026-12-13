package server

import (
	"encoding/json"
	"strings"
	"testing"
)

// wikipediaCase is a case record of value (D140 (d)) whose value words are
// reliable and unreliable, declared contraries (D138), as 34335's case
// record declares them.
const wikipediaCase = `{
 "format": "wag-case/1", "id": "kialo-34335",
 "thesis": {"claim": "34335.3", "kind": "value", "formula": "reliable(wikipedia)"},
 "default_context": "present",
 "contexts": [{"id": "present", "text": "Wikipedia as it is now."}],
 "actors": [], "actions": [],
 "contraries": [["reliable", "unreliable"]]
}`

// D167 (the owner, 13 December 2026): an argument from verbal
// classification concludes that something is in a group, instance(O,G),
// which says what "O is G" says of a case's value word G (Walton 2006,
// p. 137: "a has property G"). A game made from a case record plays it for
// the thesis, G(O), and, through a contrary of G, against it (D138), with
// its own scheme, so that its critical questions can be asked at its
// premises. Before, S9 refused it at the thesis: its conclusion has the form
// instance(O,G), and the records reached the thesis through an Other step
// that only restated the group as the value word (34335's stage-1 release).
// A classification into the value word itself does not attack the thesis,
// one into its contrary does not support it, and a game whose case declares
// no such pair, or none at all, refuses it as before.
func TestAValueWordReadsAsItsGroup(t *testing.T) {
	s, _ := newExtendedServer(t)
	ts := newHandlerServer(t, s)
	newGame := func(cs string) string {
		t.Helper()
		req := extendedRequest(true)
		req.Claim = "reliable(wikipedia)"
		if cs != "" {
			req.Case = json.RawMessage(cs)
		}
		var st State
		if code := call(t, ts, "POST", "/api/games", req, &st); code != 200 {
			t.Fatalf("new game: %d", code)
		}
		return st.ID
	}
	move := func(gid string, a map[string]interface{}) moveReply {
		return post(t, ts, "/api/games/"+gid+"/move", map[string]interface{}{"action": a})
	}
	classify := func(typ, f, g string) map[string]interface{} {
		return map[string]interface{}{"type": typ, "target_stmt_id": "reliable(wikipedia)", "scheme_id": "AS:verbal_classification",
			"variable_bindings": map[string]string{"O": "wikipedia", "F": f, "G": g}}
	}

	gid := newGame(wikipediaCase)
	// For the thesis, a classification into the value word itself, by Pro.
	r := move(gid, classify("support", "source_tracing", "reliable"))
	if r.Result["accepted"] != true {
		t.Fatalf("a classification into reliable, for reliable(wikipedia): %v", r.Result)
	}
	a := r.State.Arguments[r.Result["arg_ids"].([]interface{})[0].(string)]
	if a.Scheme != "AS:verbal_classification" || a.Conclusion != "reliable(wikipedia)" ||
		strings.Join(a.Premises, " ") != "instance(wikipedia,source_tracing) subclass(source_tracing,reliable)" {
		t.Fatalf("the argument for the thesis: %+v", a)
	}
	// Against it, by Con: a classification into its contrary, unreliable.
	// One into reliable does not attack it, and is refused first.
	if r := move(gid, classify("attack", "accuracy_not_guaranteed", "reliable")); r.Result["accepted"] == true ||
		!strings.HasPrefix(r.Result["error"].(string), "S9") {
		t.Fatalf("a classification into reliable, against reliable(wikipedia): %v", r.Result)
	}
	r = move(gid, classify("attack", "accuracy_not_guaranteed", "unreliable"))
	if r.Result["accepted"] != true {
		t.Fatalf("a classification into unreliable, against reliable(wikipedia): %v", r.Result)
	}
	con := r.Result["arg_ids"].([]interface{})[0].(string)
	a = r.State.Arguments[con]
	if a.Scheme != "AS:verbal_classification" || a.Conclusion != "¬reliable(wikipedia)" ||
		strings.Join(a.Premises, " ") != "instance(wikipedia,accuracy_not_guaranteed) subclass(accuracy_not_guaranteed,unreliable)" {
		t.Fatalf("the argument against the thesis: %+v", a)
	}
	// Its own scheme's critical questions are asked at its premises, which are
	// formulas of the board (not free text, as an Other step's premise was).
	var opts []map[string]interface{}
	call(t, ts, "GET", "/api/games/"+gid+"/moves?target="+con, nil, &opts)
	asked := map[string]bool{}
	for _, o := range opts {
		if o["question"] == true {
			cq, _ := o["cq"].(string)
			stmt, _ := o["stmt"].(string)
			asked[cq+" @ "+stmt] = true
		}
	}
	found := false
	for k := range asked {
		if strings.Contains(k, "verbal_classification") && strings.HasSuffix(k, "@ subclass(accuracy_not_guaranteed,unreliable)") {
			found = true
		}
	}
	if !found {
		t.Errorf("no question of verbal classification at its classification premise: %v", asked)
	}

	// For the thesis, a classification into its contrary does not support it.
	gid = newGame(wikipediaCase)
	if r := move(gid, classify("support", "accuracy_not_guaranteed", "unreliable")); r.Result["accepted"] == true {
		t.Fatalf("a classification into unreliable, for reliable(wikipedia): %v", r.Result)
	}
	// A case that declares no such pair, and a game made from no case record,
	// read no value word but good and bad, or none: refused, as before.
	for name, cs := range map[string]string{
		"a case with no contraries": strings.Replace(wikipediaCase, `"contraries": [["reliable", "unreliable"]]`, `"contraries": []`, 1),
		"no case record":            "",
	} {
		gid = newGame(cs)
		if r := move(gid, classify("support", "source_tracing", "reliable")); r.Result["accepted"] == true ||
			!strings.HasPrefix(r.Result["error"].(string), "S9") {
			t.Errorf("%s: a classification into reliable, for reliable(wikipedia): %v", name, r.Result)
		}
	}
}
