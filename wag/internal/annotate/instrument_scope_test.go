package annotate

import (
	"strings"
	"testing"
)

// The annotator's instrument holds for every case record, not for 13292 alone
// (revision 3.1; the reviews of revision 3: B's change-3 W1, confirmed by its
// verifier): 67251's prompt said "the action is always `tax_meat`" beside a
// case whose action is send_messages_to_aliens. Its system prompt names no
// thesis action as a rule, only the case record's. And change 3's §6 item 3
// says that a bare assertion attacking a premise concludes its own statement,
// as §4 and project reference v1 code it (D147; the verification of the
// reviews of revision 3, V3-1). Track A's own check (R3.1's TRACK-A-CHECK.md)
// found one more rule of 13292 alone (§3's agent) and a wider definition of a
// bare assertion than the reference codes (13292.33 argues from what it states).
func TestTheInstrumentIsScopedToTheCase(t *testing.T) {
	ds, err := Builtin()
	if err != nil {
		t.Fatal(err)
	}
	sys := ds[0].AnnotatorSystem()
	for _, rule := range []string{
		"the action is always `tax_meat`",
		"the thesis's `should_be_performed(tax_meat)`, which the checks require (R14)",
		"whose atom names its being done: `may_occur(tax_meat)`",
		"Bind P to the thesis's agent (`governments` in this batch)",
		"as if the tax had happened",
	} {
		if strings.Contains(sys, rule) {
			t.Errorf("the annotator's system prompt states a rule of 13292 alone: %q", rule)
		}
	}
	for _, want := range []string{
		"for a policy, `should_be_performed(A)` of the case's thesis action",
		"an action is always the case record's atom for it, never an alias or another spelling",
		"Bind P to the thesis's agent, the actor the case record gives for the thesis's action",
		"A bare assertion, a claim that states its own proposition and argues nothing, for it or from it (`none`, §4), concludes that proposition even when it attacks a premise",
	} {
		if !strings.Contains(sys, want) {
			t.Errorf("the annotator's system prompt lacks %q", want)
		}
	}
}
