package carneades

import (
	"testing"

	"github.com/carneades/carneades-4/src/engine/caes"
)

// Change 6 (proposal D186): the bridges it adds, in the engine, on the
// committed walton.yml (c3's library).

// D011 (the developer's note F4): popular_opinion concludes only that general
// acceptance gives a reason for A; bridge_from_popular_opinion carries that
// reason to A, with an exception of its own that names A. An argument that the
// exception holds for one claim undercuts the bridge for that claim and for no
// other, the reason stays in, and the claim loses only the bridge's support:
// popular opinion gives the claim one argument, the bridge's, never a second
// beside the reason it bridges.
func TestChange6PopularOpinionBridge(t *testing.T) {
	a := c3(t)
	bridges := map[string]string{}
	for _, claim := range []string{"tap_water_safe", "warm_greeting_eases"} {
		c3assume(a, "generally_accepted("+claim+")", "favor("+claim+")")
		c3arg(t, a, "pro", "popular_opinion", map[string]string{"A": claim}, "reason_in_favor("+claim+")")
		bridges[claim] = c3arg(t, a, "pro", "bridge_from_popular_opinion", map[string]string{"A": claim}, claim)
	}
	a.Evaluate()
	for claim := range bridges {
		if got := c3lab(a, claim); got != caes.In {
			t.Fatalf("%s: %v before any exception, want in", claim, got)
		}
	}
	c3argue(t, a, "con", "acceptance_not_evidence(tap_water_safe)")
	a.Evaluate()
	if c3undercut(a, bridges["tap_water_safe"]) != caes.In || c3undercut(a, bridges["warm_greeting_eases"]) == caes.In {
		t.Errorf("the undercutters: %v for the claim whose acceptance is no evidence, %v for the other",
			c3undercut(a, bridges["tap_water_safe"]), c3undercut(a, bridges["warm_greeting_eases"]))
	}
	if got := c3lab(a, "reason_in_favor(tap_water_safe)"); got != caes.In {
		t.Errorf("the reason the bridge carried is %v, want in: the exception is the bridge's, not popular opinion's", got)
	}
	if got := c3lab(a, "tap_water_safe"); got == caes.In {
		t.Error("the claim is still in with its only bridge undercut")
	}
	if got := c3lab(a, "warm_greeting_eases"); got != caes.In {
		t.Errorf("the other claim is %v, want in", got)
	}
	for claim := range bridges {
		n := 0
		for _, x := range a.Graph.Arguments {
			if x.Conclusion != nil && x.Conclusion.Id == claim {
				n++
			}
		}
		if n != 1 {
			t.Errorf("%s has %d arguments, want one: the bridge's", claim, n)
		}
	}
	// The bridge follows the reason it bridges: with popular opinion's own
	// exception made out, the reason goes, and the claim with it.
	c3argue(t, a, "con", "doubting_general(warm_greeting_eases)")
	a.Evaluate()
	if got := c3lab(a, "reason_in_favor(warm_greeting_eases)"); got == caes.In {
		t.Error("the reason is still in with popular opinion's exception made out")
	}
	if got := c3lab(a, "warm_greeting_eases"); got == caes.In {
		t.Error("the claim is still in without the reason its bridge carries")
	}
}

// D038 (the developer's note F13): a causal chain backs a consequence premise
// only through a bridge that keeps the steps' modality. An interference shown
// for one link undercuts the bridge over that link and not a bridge over
// another link to the same effect, which keeps the action's consequence in;
// a possible first step does not fill the categorical bridge, and the modal
// bridge concludes only what may follow.
func TestChange6CausalChainBridges(t *testing.T) {
	a := c3(t)
	c3assume(a, "brings_about(building_bypass,fewer_lorries)", "causes(fewer_lorries,cleaner_air)",
		"brings_about(building_bypass,fewer_cars)", "causes(fewer_cars,cleaner_air)")
	lorries := c3arg(t, a, "pro", "bridge_from_causal_chain",
		map[string]string{"A": "building_bypass", "E": "fewer_lorries", "G": "cleaner_air"}, "brings_about(building_bypass,cleaner_air)")
	cars := c3arg(t, a, "pro", "bridge_from_causal_chain",
		map[string]string{"A": "building_bypass", "E": "fewer_cars", "G": "cleaner_air"}, "brings_about(building_bypass,cleaner_air)")
	c3argue(t, a, "con", "interference(fewer_lorries,cleaner_air)")
	a.Evaluate()
	if c3undercut(a, lorries) != caes.In || c3undercut(a, cars) == caes.In {
		t.Errorf("the undercutters: %v over the link the interference names, %v over the other", c3undercut(a, lorries), c3undercut(a, cars))
	}
	if got := c3lab(a, "brings_about(building_bypass,cleaner_air)"); got != caes.In {
		t.Errorf("the consequence the other link backs is %v, want in", got)
	}

	m := c3(t)
	c3assume(m, "may_bring_about(using_spray,spray_drift)", "causes(spray_drift,birds_without_food)")
	c3arg(t, m, "pro", "bridge_from_causal_chain",
		map[string]string{"A": "using_spray", "E": "spray_drift", "G": "birds_without_food"}, "brings_about(using_spray,birds_without_food)")
	c3arg(t, m, "pro", "bridge_from_causal_chain_modal",
		map[string]string{"A": "using_spray", "E": "spray_drift", "G": "birds_without_food"}, "may_bring_about(using_spray,birds_without_food)")
	m.Evaluate()
	if got := c3lab(m, "brings_about(using_spray,birds_without_food)"); got == caes.In {
		t.Error("a possible first step filled the categorical bridge")
	}
	if got := c3lab(m, "may_bring_about(using_spray,birds_without_food)"); got != caes.In {
		t.Errorf("the modal bridge's conclusion is %v, want in", got)
	}
}
