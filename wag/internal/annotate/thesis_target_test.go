package annotate

import (
	"context"
	"encoding/json"
	"path/filepath"
	"slices"
	"strings"
	"testing"
)

// The thesis's target as the guidelines give it (the run-through of revision
// 3.1 by subagents, F15). Section 4 says "null means not applicable, and only
// where it is: ... the thesis's polarity and target", and two of the five
// annotators of 13292, the drafter and the reviewer, wrote "target": null for
// the thesis. R16 refused both ("target is not an object"): the drafter's
// thesis went to review on a finding, and the reviewer's own reading of the
// thesis was refused, which refused the whole review export. The run now reads
// the thesis's null target as the record format's three nulls, wherever it
// takes a reply: a pass's record, the reviewer's own reading (the API route and
// the export), and a review's adjudicated record. Another claim's null target,
// and the thesis's target left out, are refused as before.

// nullTarget is the gold record of the claim id with its target null.
func nullTarget(t *testing.T, d *Dataset, id string) Annotation {
	a := oracle(t, d, id)
	a["target"] = nil
	return a
}

func replyText(a any) string {
	b, _ := json.Marshal(a)
	return string(b)
}

func threeNulls(v any) bool {
	tg, ok := v.(map[string]any)
	return ok && len(tg) == 3 && tg["kialo_parent"] == nil && tg["kialo_relation"] == nil && tg["actual"] == nil &&
		hasKeys(tg, "kialo_parent", "kialo_relation", "actual")
}

func hasKeys(m map[string]any, keys ...string) bool {
	for _, k := range keys {
		if _, ok := m[k]; !ok {
			return false
		}
	}
	return true
}

func TestTheThesisTargetIsReadAsTheGuidelinesGiveIt(t *testing.T) {
	r, rv, items := ownRun(t, filepath.Join(t.TempDir(), "run"))
	thesis := r.Dataset.thesisID()
	if thesis != items[0] {
		t.Fatalf("the fixture's first claim %s is not the thesis %s", items[0], thesis)
	}
	// The reading alone (ReadOwnReading, as `wag-llm prompts --review --own` reads it).
	a, err := r.ReadOwnReading(thesis, replyText(nullTarget(t, r.Dataset, thesis)))
	if err != nil {
		t.Fatalf("the thesis with the guidelines' null target: %v", err)
	}
	if !threeNulls(a["target"]) {
		t.Fatalf("the thesis's target read as %v", a["target"])
	}
	if _, err := r.ReadOwnReading(items[1], replyText(nullTarget(t, r.Dataset, items[1]))); err == nil || !strings.Contains(err.Error(), "target") {
		t.Fatalf("a null target on %s, which is not the thesis: %v", items[1], err)
	}
	gone := oracle(t, r.Dataset, thesis)
	delete(gone, "target")
	if _, err := r.ReadOwnReading(thesis, replyText(gone)); err == nil || !strings.Contains(err.Error(), "target") {
		t.Fatalf("the thesis with no target: %v", err)
	}
	// The export (the package route): the thesis's reading is had.
	_, ps, err := r.ReviewPromptsWith(false, func(id, _, _ string) (string, error) {
		if id == thesis {
			return replyText(nullTarget(t, r.Dataset, id)), nil
		}
		return ownOf(t, r.Dataset, id), nil
	})
	if err != nil || len(ps) != len(items) {
		t.Fatalf("the export: %v, %d prompts of %d", err, len(ps), len(items))
	}
	// The API route: the reviewer's own reading of the thesis is taken and written with the object, the thesis is
	// reviewed, and its adjudicated record is read the same way.
	rv.ownReply = func(id string) (string, error) {
		if id == thesis {
			return replyText(nullTarget(t, r.Dataset, id)), nil
		}
		return ownOf(t, r.Dataset, id), nil
	}
	rv.reviewReply = func(id string) (string, error) {
		if id != thesis {
			return fixtureReview, nil
		}
		return replyText(map[string]any{"fields": map[string]any{"role": map[string]any{"choice": "A", "why": "fixture"}},
			"adjudicated": nullTarget(t, r.Dataset, id), "needs_human": false}), nil
	}
	if err := r.Review(context.Background(), nil, false); err != nil {
		t.Fatal(err)
	}
	if rvw := r.reviews[thesis]; rvw == nil || rvw.Error != "" {
		t.Fatalf("the thesis's review: %+v", rvw)
	}
	if _, own := ownFile(t, r); !threeNulls(own[thesis]["target"]) {
		t.Fatalf("the own reading of the thesis written with the target %v", own[thesis]["target"])
	}
	if adj := r.reviews[thesis].Adjudicated; !threeNulls(adj["target"]) {
		t.Fatalf("the adjudicated thesis's target %v", adj["target"])
	}
	// Opened again, the run reads both from its files and its log as it took them.
	again := reopen(t, r, rv)
	if !threeNulls(again.own[thesis]["target"]) || again.reviews[thesis] == nil || !threeNulls(again.reviews[thesis].Adjudicated["target"]) {
		t.Fatalf("reopened: the own reading's target %v; the review %+v", again.own[thesis]["target"], again.reviews[thesis])
	}
}

// A pass's thesis record with the guidelines' null target is taken as the
// other pass's, which gives the three nulls: it has no finding, and the two
// do not differ, so the thesis is not routed to review on it.
func TestAPassThesisWithANullTargetIsNotRoutedOnIt(t *testing.T) {
	ds, err := Builtin()
	if err != nil {
		t.Fatal(err)
	}
	d := ds[0]
	items := d.IDs()[:3]
	thesis := d.thesisID()
	r, _ := routedRun(t, d, items, func(id string) Annotation {
		if id == thesis {
			return nullTarget(t, d, id)
		}
		return oracle(t, d, id)
	}, func(id string) Annotation { return oracle(t, d, id) })
	if !threeNulls(r.anns["a"][thesis]["target"]) {
		t.Fatalf("pass a's thesis target %v", r.anns["a"][thesis]["target"])
	}
	if got := exported(r); slices.Contains(got, thesis) {
		t.Fatalf("the thesis was routed to review: %v", got)
	}
}
