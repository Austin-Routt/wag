package carneades

import (
	"bytes"
	"strings"
	"testing"

	caesYaml "github.com/carneades/carneades-4/src/engine/caes/encoding/yaml"
	"github.com/carneades/carneades-4/src/engine/terms"

	"github.com/yourorg/wag/data"
)

// The review of game-moves (b6da10c), its probe of the extended schemes
// (review-probes/carneades_probe_test.go.txt) and finding 4: a scheme with a
// ground formula puts that formula on the board as one statement that every
// instance shares, so one argument for regulative_rule's exception excuse
// undercut every instance of the scheme (the council's and the mayor's). No
// extended scheme has a ground premise, assumption, exception or conclusion:
// such a scheme is left out (generate.py's `excluded`).
func TestNoExtendedSchemeHasAGroundFormula(t *testing.T) {
	ag, err := caesYaml.Import(bytes.NewReader(data.ExtendedYAML))
	if err != nil {
		t.Fatal(err)
	}
	if len(ag.Theory.ArgSchemes) == 0 {
		t.Fatal("no extended scheme")
	}
	for _, s := range ag.Theory.ArgSchemes {
		for role, fs := range map[string][]string{"premise": s.Premises, "assumption": s.Assumptions,
			"exception": s.Exceptions, "conclusion": s.Conclusions} {
			for _, f := range fs {
				term, ok := terms.ReadFormula(strings.TrimPrefix(strings.TrimSpace(f), "¬"))
				if !ok {
					t.Errorf("%s: its %s %q does not read", s.Id, role, f)
				} else if terms.Ground(term, nil) {
					t.Errorf("%s: its %s %s is ground, a statement every instance would share", s.Id, role, f)
				}
			}
		}
	}
	// The probe's scheme is left out: no argument of it can be made.
	ad, err := NewAdapterFromYAML(data.CoreYAML)
	if err != nil {
		t.Fatal(err)
	}
	if err := ad.AddTheory(data.ExtendedYAML); err != nil {
		t.Fatal(err)
	}
	if _, err := ad.AddSupport("Pro", "regulative_rule", map[string]string{"A": "the council", "X": "publish minutes"}, 0.5); err == nil {
		t.Error("an argument of regulative_rule, whose exception excuse is ground, was made")
	}
}
