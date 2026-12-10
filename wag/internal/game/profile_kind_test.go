package game

import (
	"reflect"
	"strings"
	"testing"
)

// A case record whose thesis is of value or of fact (D140 (d); played since
// the owner's decision of 10 December 2026) states its formula and no action
// (docs/annotation-records.md §3). Its profile's agent is the default agent;
// its actors and actions load as a policy's do, since a discussion of value
// may still name some; its situation is the default context's. A thesis of
// policy with no action, and a kind that is none of the three, are refused.

const valueCaseJSON = `{
 "format": "wag-case/1", "id": "kialo-value",
 "thesis": {"claim": "1", "kind": "value", "formula": "accurate(depiction_of_men_in_the_man)"},
 "default_context": "present",
 "contexts": [{"id": "present", "text": "Judged now, of men in today's societies."}],
 "actors": [], "actions": [],
 "contraries": [["accurate", "inaccurate"]]
}`

func TestProfileFromCaseOfValueOrFact(t *testing.T) {
	fact := strings.Replace(valueCaseJSON, `"kind": "value", "formula": "accurate(depiction_of_men_in_the_man)"`,
		`"kind": "fact", "formula": "reduces(night_ferry,late_shift_absences)"`, 1)
	for kind, cs := range map[string]string{"value": valueCaseJSON, "fact": fact} {
		p, err := ProfileFromCase([]byte(cs))
		if err != nil {
			t.Fatalf("a thesis of %s: %v", kind, err)
		}
		if p.Agent != DefaultAgent || !reflect.DeepEqual(p.Actors, DefaultProfile().Actors) || len(p.Actions) != 0 ||
			p.Situation != "Judged now, of men in today's societies." || p.Source != "case:kialo-value" || p.Check() != nil {
			t.Errorf("a thesis of %s: %+v %v", kind, p, p.Check())
		}
	}

	// Its actors and actions load as a policy's do; the agent is the default
	// one, added to the actors.
	withActions := strings.Replace(valueCaseJSON, `"actors": [], "actions": []`,
		`"actors": [{"id": "studios", "text": "the studios"}], "actions": [{"id": "recut_the_video", "actor": "studios", "aliases": ["recut"]}]`, 1)
	p, err := ProfileFromCase([]byte(withActions))
	if err != nil {
		t.Fatal(err)
	}
	if p.Agent != DefaultAgent || !reflect.DeepEqual(p.Actors, append([]ProfileActor{{ID: "studios", Text: "the studios"}}, DefaultProfile().Actors...)) ||
		len(p.Actions) != 1 || p.Actions[0].Actor != "studios" {
		t.Errorf("a thesis of value with actors and actions: %+v", p)
	}
	if a, ok := p.Action("recut"); !ok || a.ID != "recut_the_video" {
		t.Errorf("the alias reads as %+v", a)
	}
	// A case that names the default agent among its actors has it once.
	named := strings.Replace(valueCaseJSON, `"actors": []`, `"actors": [{"id": "decider", "text": "the reader"}]`, 1)
	if p, err := ProfileFromCase([]byte(named)); err != nil || p.Agent != DefaultAgent ||
		!reflect.DeepEqual(p.Actors, []ProfileActor{{ID: DefaultAgent, Text: "the reader"}}) {
		t.Errorf("a case that names the default agent: %v %+v", err, p)
	}

	// Refused: a thesis of policy with no action, named or not; a kind that is
	// none of the three, read as written; a thesis of value or fact that names
	// an action, which it does not state.
	thesis := `"thesis": {"claim": "1", "kind": "value", "formula": "accurate(depiction_of_men_in_the_man)"}`
	for name, c := range map[string]struct{ thesis, want string }{
		"a policy with no action":       {`"thesis": {"claim": "1", "kind": "policy"}`, `the case record's thesis action "" is none of its actions`},
		"no kind and no action":         {`"thesis": {"claim": "1"}`, `the case record's thesis action "" is none of its actions`},
		"a policy whose action is none": {`"thesis": {"claim": "1", "kind": "policy", "action": "tax_meat"}`, `the case record's thesis action "tax_meat" is none of its actions`},
		"an unknown kind":               {`"thesis": {"claim": "1", "kind": "opinion", "formula": "good(x)"}`, `the case record's thesis's kind is "opinion", not policy, value or fact`},
		"a kind written otherwise":      {`"thesis": {"claim": "1", "kind": "Value", "formula": "good(x)"}`, `the case record's thesis's kind is "Value", not policy, value or fact`},
		"a null kind":                   {`"thesis": {"claim": "1", "kind": null, "formula": "good(x)"}`, `the case record's thesis's kind is null, not policy, value or fact`},
		"a kind that is no text":        {`"thesis": {"claim": "1", "kind": 5, "formula": "good(x)"}`, `the case record's thesis's kind is 5, not policy, value or fact`},
		"a value with an action":        {`"thesis": {"claim": "1", "kind": "value", "formula": "good(x)", "action": "recut_the_video"}`, `the case record's thesis is of value, which states no action, but it names one, "recut_the_video"`},
	} {
		if _, err := ProfileFromCase([]byte(strings.Replace(valueCaseJSON, thesis, c.thesis, 1))); err == nil || !strings.Contains(err.Error(), c.want) {
			t.Errorf("%s: %v, want %q", name, err, c.want)
		}
	}
}
