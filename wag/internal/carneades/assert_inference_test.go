package carneades

import (
	"testing"
)

// An assertion about an argument's inference weighs the same whichever way it
// names the inference (docs/game-rules.md §10): for it (target_arg_id, against
// the undercutter undercut(a1) as a statement, or for the undercutter's
// opposite), nothing; against it (target_arg_id, for the undercutter, or
// against its opposite), a presumption's weight. Until the review of 24
// December 2026 (its E2) the second and third routes for the inference weighed
// as a presumption.
func TestAnAssertionAboutAnInferenceWeighsAlikeByEveryRoute(t *testing.T) {
	a := makeAdapterWithScheme()
	a.AddStatement("base", "Base")
	a.AddStatement("target", "Target")
	a1, err := a.AddArgumentDirect("Alice", "s", []string{"base"}, "target", 0.6)
	if err != nil {
		t.Fatal(err)
	}
	u := UndercutterID(a1)
	for _, c := range []struct {
		name, text, targetStmt, targetArg string
		against                           bool
		concludes                         string
		weight                            float64
	}{
		{"for the argument", "f1", "", a1, false, "¬" + u, 0},
		{"against its undercutter", "f2", u, "", true, "¬" + u, 0},
		{"for the undercutter's opposite", "f3", "¬" + u, "", false, "¬" + u, 0},
		{"against the argument", "g1", "", a1, true, u, 0.01},
		{"for its undercutter", "g2", u, "", false, u, 0.01},
		{"against the undercutter's opposite", "g3", "¬" + u, "", true, u, 0.01},
	} {
		got, err := a.Assert("Bob", c.text, c.targetStmt, c.targetArg, c.against, 0.01)
		if err != nil {
			t.Fatalf("%s: %v", c.name, err)
		}
		arg := a.Graph.Arguments[got.Arg]
		if arg == nil || arg.Conclusion.Id != c.concludes {
			t.Fatalf("%s: the assertion's argument %q concludes %v, want %s", c.name, got.Arg, arg, c.concludes)
		}
		a.Evaluate()
		if arg.Weight != c.weight {
			t.Errorf("%s: the assertion's argument weighs %v, want %v", c.name, arg.Weight, c.weight)
		}
	}
}
