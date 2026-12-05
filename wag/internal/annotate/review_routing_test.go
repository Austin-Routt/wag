package annotate

import (
	"context"
	"encoding/json"
	"path/filepath"
	"slices"
	"testing"

	"github.com/yourorg/wag/internal/llm"
)

// The review's routing (the review of revision 2, D E2; SYNTHESIS §3 row 10):
// a claim goes to the reviewer when its passes differ on the 14 fields, when
// two differ in an instance's premises, read as (role, formula, status,
// cite), or when Go's own record checks find something in any pass's record.
// Free text is not compared.

// oracle is a gold record as review D's probe_pipeline.py copied it from the
// package (calibration/score/oracle/oracle-annotations.json): the gold item
// without its adjudication (and without the readings a gold accepts beside
// its target, which these claims have none of), a fresh copy each time.
func oracle(t *testing.T, d *Dataset, id string) Annotation {
	t.Helper()
	b, err := json.Marshal(annotatorShaped(d.Gold[id]))
	if err != nil {
		t.Fatal(err)
	}
	var a Annotation
	if err := json.Unmarshal(b, &a); err != nil {
		t.Fatal(err)
	}
	delete(a, "adjudication")
	return a
}

// premise is a record's instance i's premise k, to change in place.
func premise(a Annotation, i, k int) map[string]any {
	return a["instances"].([]any)[i].(map[string]any)["premises"].([]any)[k].(map[string]any)
}

// routedRun is a run of two annotators, a and b, on the claims, as review D's
// probe made it (an independent first pass, each claim answered once), each
// annotator answering with the record its function gives for a claim, and a
// reviewer that records what it is asked. It returns the run once both have
// annotated every claim.
func routedRun(t *testing.T, d *Dataset, items []string, recA, recB func(id string) Annotation) (*Run, *[]llm.Request) {
	t.Helper()
	answer := func(rec func(string) Annotation) *llm.Mock {
		return &llm.Mock{Fn: func(req llm.Request) (*llm.Response, error) {
			b, _ := json.Marshal(rec(lastClaim(req)))
			return &llm.Response{Text: string(b)}, nil
		}}
	}
	asked := &[]llm.Request{}
	judge := &llm.Mock{Fn: func(req llm.Request) (*llm.Response, error) {
		*asked = append(*asked, req)
		return &llm.Response{Text: `{"fields":{"role":{"choice":"A","why":"fixture"}},"needs_human":false}`}, nil
	}}
	pa := llm.Profile{Name: "a", Provider: "mock", Params: llm.Params{Model: "m1"}}
	pb := llm.Profile{Name: "b", Provider: "mock", Params: llm.Params{Model: "m2"}}
	pr := llm.Profile{Name: "judge", Provider: "mock", Params: llm.Params{Model: "m3"}}
	r, err := New(filepath.Join(t.TempDir(), "run"), d, Settings{Annotators: []llm.Profile{pa, pb}, Reviewer: &pr, Items: items,
		IndependentFirstPass: true, AnswerOnce: true},
		map[string]*llm.Client{"a": llm.WithProvider(pa, answer(recA)), "b": llm.WithProvider(pb, answer(recB)), "judge": llm.WithProvider(pr, judge)})
	if err != nil {
		t.Fatal(err)
	}
	if err := r.Annotate(context.Background(), nil); err != nil {
		t.Fatal(err)
	}
	for _, p := range r.Status().Progress[:2] {
		if p.Done != len(items) {
			t.Fatalf("fixture: %s annotated %d of %d claims (%s)", p.Name, p.Done, len(items), p.LastError)
		}
	}
	return r, asked
}

// exported lists the claims of `wag-llm prompts --review` (ReviewPrompts),
// in their order.
func exported(r *Run) []string {
	_, ps := r.ReviewPrompts(true)
	var ids []string
	for _, p := range ps {
		ids = append(ids, p.ID)
	}
	return ids
}

// Review D's probe (checks/probe_pipeline.py), ported: three gold records of
// 13292, the dataset's first three claims, annotated by a and b; b gives
// 13292.13 another role and polarity, and changes 13292.7's rationale
// (notes.text) and makes its first premise "inferred" without a citation (R19).
// The probe found only 13292.13 sent to review ("review_eligible"). 13292.7
// must be sent too: its passes differ in a premise's status, and Go's checks
// find R19 in b's record. 13292.1, the same in both, is not sent.
func TestReviewRoutesProbeCase(t *testing.T) {
	ds, err := Builtin()
	if err != nil {
		t.Fatal(err)
	}
	d := ds[0]
	items := d.IDs()[:3]
	if !slices.Equal(items, []string{"13292.1", "13292.13", "13292.7"}) {
		t.Fatalf("fixture: the dataset's first three claims are %v, not the probe's", items)
	}
	b := func(id string) Annotation {
		a := oracle(t, d, id)
		switch id {
		case "13292.7":
			a["notes"].(map[string]any)["text"] = "The directness of the source premise needs review."
			premise(a, 0, 0)["status"] = "inferred"
		case "13292.13":
			role := a["role"].(map[string]any)
			role["kind"], role["polarity"] = "rebuttal", "for"
		}
		return a
	}
	r, asked := routedRun(t, d, items, func(id string) Annotation { return oracle(t, d, id) }, b)
	want := []string{"13292.13", "13292.7"}
	if got := exported(r); !slices.Equal(got, want) {
		t.Fatalf("the claims exported for review are %v, want %v: 13292.7's passes differ in a premise's status, and b's record has an R19 finding", got, want)
	}
	if err := r.Review(context.Background(), nil, true); err != nil {
		t.Fatal(err)
	}
	var reviewed []string
	for _, req := range *asked {
		reviewed = append(reviewed, lastClaim(req))
	}
	if !slices.Equal(reviewed, want) {
		t.Fatalf("the reviewer reviewed %v, want %v", reviewed, want)
	}
}

// Each rule on its own, on 13292.7 (and the thesis's secondary instance,
// 13292.1#2, which is by the discussion): a premise's status, its citation,
// a finding that every pass shares, a secondary instance's premises, a
// narrative form two passes give otherwise (converge.py votes on it), a
// narrative form one pass leaves out (R3.1: it differs from one given, none
// included); and free text, which never sends a claim.
func TestReviewRoutingRules(t *testing.T) {
	ds, err := Builtin()
	if err != nil {
		t.Fatal(err)
	}
	d := ds[0]
	items := d.IDs()[:3]
	coll, err := LoadCollection(d.WaltonYAML())
	if err != nil {
		t.Fatal(err)
	}
	cases := []struct {
		name string
		// a and b change the gold record of their claim, in place.
		a, b func(id string, x Annotation)
		// routed: the claims sent to review; clean: whether both records
		// must pass Go's checks (so that only the premises can send it).
		routed []string
		clean  bool
	}{
		{name: "a premise's status, cited", clean: true, routed: []string{"13292.7"},
			b: func(id string, x Annotation) {
				if id == "13292.7" {
					p := premise(x, 0, 0)
					p["status"], p["cite"] = "inferred", "13292.25"
				}
			}},
		{name: "a premise's citation", clean: true, routed: []string{"13292.7"},
			a: func(id string, x Annotation) {
				if id == "13292.7" {
					p := premise(x, 0, 0)
					p["status"], p["cite"] = "inferred", "13292.25"
				}
			},
			b: func(id string, x Annotation) {
				if id == "13292.7" {
					p := premise(x, 0, 0)
					p["status"], p["cite"] = "inferred", "13292.33"
				}
			}},
		{name: "a finding every pass shares", routed: []string{"13292.7"},
			a: func(id string, x Annotation) {
				if id == "13292.7" {
					premise(x, 0, 0)["status"] = "inferred" // no cite: R19
				}
			},
			b: func(id string, x Annotation) {
				if id == "13292.7" {
					premise(x, 0, 0)["status"] = "inferred"
				}
			}},
		{name: "a secondary instance's premise", clean: true, routed: []string{"13292.1"},
			b: func(id string, x Annotation) {
				if id == "13292.1" {
					// 13292.1#2, by the discussion: its inferred premise cites
					// 13292.108 in the gold; here another claim of the discussion.
					premise(x, 1, 1)["cite"] = "13292.6"
				}
			}},
		{name: "a narrative form two passes give otherwise", clean: true, routed: []string{"13292.7"},
			a: func(id string, x Annotation) {
				if id == "13292.7" {
					x["narrative_form"] = "example"
				}
			},
			b: func(id string, x Annotation) {
				if id == "13292.7" {
					x["narrative_form"] = "anecdote"
				}
			}},
		{name: "a narrative form one pass leaves out", clean: true, routed: []string{"13292.7"},
			a: func(id string, x Annotation) {
				if id == "13292.7" {
					x["narrative_form"] = "none"
				}
			}},
		{name: "free text only", clean: true, routed: nil,
			b: func(id string, x Annotation) {
				if id != "13292.7" {
					return
				}
				x["notes"].(map[string]any)["text"] = "Another rationale altogether."
				p := premise(x, 0, 0)
				p["en"], p["note"] = "Taxing meat makes food dearer for the poor.", "a note of b's own"
				in := x["instances"].([]any)[0].(map[string]any)
				in["note"], in["label"] = "b's note", "b's label"
				for _, y := range in["scheme"].(map[string]any)["alternatives"].([]any) {
					y.(map[string]any)["why_not"] = "b's reason"
				}
				in["conclusion"].(map[string]any)["en"] = "Governments should not tax meat."
			}},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			rec := func(change func(string, Annotation)) func(string) Annotation {
				return func(id string) Annotation {
					x := oracle(t, d, id)
					if change != nil {
						change(id, x)
					}
					return x
				}
			}
			recA, recB := rec(tc.a), rec(tc.b)
			if tc.clean {
				for _, f := range []func(string) Annotation{recA, recB} {
					set := map[string]Annotation{}
					for _, id := range items {
						set[id] = f(id)
					}
					for _, id := range items {
						if p := coll.CheckIn(set[id], d, set, 2); len(p) > 0 {
							t.Fatalf("fixture: %s has Go findings %v; only its premises should differ", id, p)
						}
					}
				}
			}
			r, _ := routedRun(t, d, items, recA, recB)
			if got := exported(r); !slices.Equal(got, tc.routed) {
				t.Fatalf("sent to review: %v, want %v", got, tc.routed)
			}
		})
	}
}

// A pass that gives no narrative form differs from one that gives a form,
// none included, so the claim is sent to review (R3.1; the reviews of
// revision 3, B's native control 3: three clean records, one pass's
// narrative form left out and the other's "none", "generated no default
// review requests"; guidelines §6 item 5: every item gives one; verifier V2).
// Records that give none in every pass (format 1's, and those made before
// change 3) send nothing, and a run of format 1 compares the forms given
// only, as before.
func TestANarrativeFormOnePassLeavesOutIsRouted(t *testing.T) {
	ds, err := Builtin()
	if err != nil {
		t.Fatal(err)
	}
	d := ds[0]
	items := d.IDs()[:3]
	fromA := func(id string) Annotation { return oracle(t, d, id) }
	fromB := func(id string) Annotation {
		a := oracle(t, d, id)
		a["narrative_form"] = "none"
		return a
	}
	r, _ := routedRun(t, d, items, fromA, fromB)
	if got := exported(r); !slices.Equal(got, items) {
		t.Fatalf("sent to review: %v, want %v: one pass gives no narrative form, the other none", got, items)
	}
	if r2, _ := routedRun(t, d, items, fromA, fromA); len(exported(r2)) != 0 {
		t.Fatalf("records that give no narrative form in any pass were sent to review: %v", exported(r2))
	}
	r.mu.Lock()
	defer r.mu.Unlock()
	r.Settings.Format = "" // format 1
	for _, id := range items {
		names, anns := r.annotationsOf(id)
		if why := r.routed(names, anns); slices.Contains(why, "narrative_form") {
			t.Fatalf("%s: a run of format 1 sent it for its narrative form: %v", id, why)
		}
	}
}
