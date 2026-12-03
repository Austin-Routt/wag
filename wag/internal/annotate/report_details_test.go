package annotate

import (
	"encoding/json"
	"strings"
	"testing"

	"github.com/yourorg/wag/internal/llm"
)

// A completion count alone cannot explain unusable annotations. The JSON
// report must identify the affected assigned claim and its actual diagnostic.
func TestReportIncludesAssignedProblemDetails(t *testing.T) {
	d, _ := builtin(t)
	ids := d.IDs()
	r, err := New(t.TempDir(), d, Settings{
		Annotators: []llm.Profile{{Name: "recorded", Provider: "mock"}},
		Items:      ids[:2],
	}, nil)
	if err != nil {
		t.Fatal(err)
	}
	r.anns["recorded"] = clone(t, d.Gold)
	r.anns["recorded"][ids[0]]["role"].(map[string]any)["kind"] = "not_a_role"
	// Results outside this run's assignment must not enter its diagnostics.
	r.anns["recorded"][ids[2]]["role"].(map[string]any)["kind"] = "also_not_a_role"
	rep, err := r.Report()
	if err != nil {
		t.Fatal(err)
	}
	a := rep.Annotators[0]
	if a.Annotated != 2 || a.Valid != 1 || a.Problems != 1 {
		t.Fatalf("unexpected coverage: %+v", a)
	}
	details := reportProblemDetails(t, rep)
	if len(details) != 1 {
		t.Fatalf("expected diagnostics for one assigned claim, got %v", details)
	}
	if got := details[ids[0]]; len(got) != 1 || !strings.Contains(got[0], `role.kind is 'not_a_role'`) {
		t.Fatalf("missing actionable diagnostic for %s: %v", ids[0], got)
	}
	if _, ok := details[ids[2]]; ok {
		t.Fatal("unassigned claim reported")
	}
	b, err := json.Marshal(rep)
	if err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(string(b), `"problem_details"`) {
		t.Fatal("details omitted from JSON")
	}
	// Re-evaluation after a correction must not keep stale errors.
	r.anns["recorded"] = clone(t, d.Gold)
	rep, err = r.Report()
	if err != nil {
		t.Fatal(err)
	}
	a = rep.Annotators[0]
	if a.Valid != 2 || a.Problems != 0 || len(reportProblemDetails(t, rep)) != 0 {
		t.Fatalf("stale problems: %+v", a)
	}
	b, _ = json.Marshal(rep)
	if strings.Contains(string(b), `"problem_details"`) {
		t.Fatal("empty diagnostic map emitted")
	}
}

func reportProblemDetails(t *testing.T, rep *Report) map[string][]string {
	t.Helper()
	b, err := json.Marshal(rep)
	if err != nil {
		t.Fatal(err)
	}
	var wire struct {
		Annotators []struct {
			Details map[string][]string `json:"problem_details"`
		} `json:"annotators"`
	}
	if err := json.Unmarshal(b, &wire); err != nil {
		t.Fatal(err)
	}
	if len(wire.Annotators) != 1 {
		t.Fatal("expected one annotator")
	}
	return wire.Annotators[0].Details
}
