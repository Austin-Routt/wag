package annotate

import (
	"encoding/json"
	"strings"
	"testing"
)

// Change 6 (D026; proposal D019-D020-D024-D026): rule is split into
// rule_evaluative and rule_prescriptive, not renamed, so an annotation that
// names it is refused with its two forms and the decision, from the list
// validate.py reads too (retired.json); an id never retired is refused as
// before, with nothing added (the planted control).
func TestARetiredSchemeIsRefusedWithItsSuccessors(t *testing.T) {
	r, err := Retired()
	if err != nil {
		t.Fatal(err)
	}
	x, ok := r["rule"]
	if !ok || strings.Join(x.ReplacedBy, ",") != "rule_evaluative,rule_prescriptive" || x.Decision != "D026" {
		t.Fatalf("retired.json's rule: %+v", x)
	}
	ds, err := Builtin()
	if err != nil || len(ds) == 0 {
		t.Fatal(err)
	}
	d := ds[0]
	c, err := LoadCollection(d.WaltonYAML())
	if err != nil {
		t.Fatal(err)
	}
	// A retired id is no scheme of walton.yml, and what replaced it is.
	for id, x := range r {
		if _, ok := c.schemes[id]; ok {
			t.Errorf("%s is retired, but walton.yml has it", id)
		}
		for _, s := range x.ReplacedBy {
			if _, ok := c.schemes[s]; !ok {
				t.Errorf("%s is replaced by %s, which walton.yml lacks", id, s)
			}
		}
	}
	for _, tc := range []struct{ wid, want, not string }{
		{"rule", "rule is not a scheme of walton.yml: retired by D026, replaced by rule_evaluative or rule_prescriptive", ""},
		{"rule_of_thumb", "rule_of_thumb is not a scheme of walton.yml", "retired"},
	} {
		var a Annotation
		b, _ := json.Marshal(d.Gold["13292.46"])
		if err := json.Unmarshal(b, &a); err != nil {
			t.Fatal(err)
		}
		ins := a["instances"].([]any)[0].(map[string]any)
		ins["scheme"].(map[string]any)["walton_id"] = tc.wid
		got := c.CheckIn(a, d, d.Gold, 0)
		found := false
		for _, m := range got {
			if strings.Contains(m, tc.want) {
				found = true
				if tc.not != "" && strings.Contains(m, tc.not) {
					t.Errorf("%s: %q says %q", tc.wid, m, tc.not)
				}
			}
		}
		if !found {
			t.Errorf("%s: %q, want %q", tc.wid, got, tc.want)
		}
	}
}
