package main

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"reflect"
	"slices"
	"strings"
	"testing"

	"github.com/yourorg/wag/internal/annotate"
)

// D161 on the routes: `wag-llm annotate --parents` and `wag-llm prompts
// --review --parents` show the reviewer each claim's Kialo parents from a
// parents file, and --only restricts either to some claims.

// d161WriteParents writes a parents file (wag-review-parents/1) of the entries.
func d161WriteParents(t *testing.T, path string, entries map[string]any) string {
	t.Helper()
	b, _ := json.Marshal(map[string]any{"format": annotate.ParentsFormat, "source": map[string]any{"made by": t.Name()}, "parents": entries})
	if err := os.WriteFile(path, b, 0o644); err != nil {
		t.Fatal(err)
	}
	return path
}

// The chat route of a run made to show the parents: `prompts --review
// --parents --only` exports the prompt a continued `annotate --parents
// --only` sends, byte for byte, so relay.py serves the review made from it;
// the review records the parent it was shown. Without the parents file both
// refuse.
func TestPromptsAndAContinuedRunShowTheSameParents(t *testing.T) {
	dir := t.TempDir()
	own, review := filepath.Join(dir, "own-replies.json"), filepath.Join(dir, "review-replies.json")
	prof := passes(t, dir, map[string]any{"name": "r", "provider": "command", "model": "judge", "retries": -1,
		"command": []string{os.Args[0], "-test.run=^TestHelperRelay$", "--", "wag-test-relay", own, review}})
	run := filepath.Join(dir, "run")
	d, err := findDataset("kialo-13292-batch2")
	if err != nil {
		t.Fatal(err)
	}
	// 13292.13's one Kialo parent is the thesis, 13292.1 (con).
	pfile := d161WriteParents(t, filepath.Join(dir, "parents.json"), map[string]any{"13292.1": map[string]any{"record": oracleRecord(t, "13292.1")}})
	if err := annotateCmd(context.Background(), annotateArgs(prof, run, "--no-review", "--parents", pfile)); err != nil {
		t.Fatal(err)
	}
	pf := firstPassPrompts(t, dir)
	texts := map[string]string{}
	for _, it := range pf.Items[:3] {
		texts[it.ID] = ownReading(t, it.ID)
	}
	ownReplies(t, own, pf, texts, nil)
	rp := filepath.Join(dir, "review-prompts.json")
	if err := prompts([]string{"--review", run, "--own", own, "--out", rp}); err == nil || !strings.Contains(err.Error(), "--parents") {
		t.Fatalf("the prompts of a run that shows the parents were exported without them: %v", err)
	}
	if err := prompts([]string{"--review", run, "--own", own, "--parents", pfile, "--only", routedClaim, "--review-all", "--out", rp}); err != nil {
		t.Fatal(err)
	}
	rf := readReviewFile(t, rp)
	if len(rf.Items) != 1 || rf.Items[0].ID != routedClaim || rf.System != d.ReviewerSystemShowing(true) || !slices.Equal(rf.Only, []string{routedClaim}) {
		t.Fatalf("exported %d prompts (only %v), or not with the system prompt of a run that shows the parents", len(rf.Items), rf.Only)
	}
	if !strings.Contains(rf.Items[0].Prompt, "\nThe claim's main link, to its Kialo parent 13292.1 (con): the parent's settled record:\n```json\n") {
		t.Fatal("the exported prompt does not show the claim's parent")
	}
	p, err := annotate.ReadParents(pfile)
	if err != nil {
		t.Fatal(err)
	}
	if rf.Parents == nil || rf.Parents.SHA256 != p.SHA256 || rf.Items[0].ParentsShown == nil ||
		!reflect.DeepEqual(*rf.Items[0].ParentsShown, map[string]string{"13292.1": p.Entries["13292.1"].Digest}) {
		t.Fatalf("the export does not say which parents file it shows: %+v", rf.Parents)
	}
	// The review made from the exported prompt, imported against it.
	ownReplies(t, review, promptFile{Dataset: rf.Dataset, SystemSHA256: rf.SystemSHA256,
		Items: []promptItem{{ID: routedClaim, Prompt: rf.Items[0].Prompt}}}, map[string]string{routedClaim: reviewReply}, nil)
	if err := annotateCmd(context.Background(), annotateArgs(prof, run)); err == nil || !strings.Contains(err.Error(), "--parents") {
		t.Fatalf("a run that shows the parents was reviewed without them: %v", err)
	}
	if err := annotateCmd(context.Background(), annotateArgs(prof, run, "--parents", pfile, "--only", routedClaim)); err != nil {
		t.Fatal(err)
	}
	var reviews []map[string]any
	b, _ := os.ReadFile(filepath.Join(run, "review", "model-r.json"))
	if err := json.Unmarshal(b, &reviews); err != nil || len(reviews) != 1 || reviews[0]["item"] != routedClaim || reviews[0]["error"] != nil {
		t.Fatalf("the reviews: %v %s", err, b)
	}
	if got := reviews[0]["parents_shown"]; !reflect.DeepEqual(got, map[string]any{"13292.1": p.Entries["13292.1"].Digest}) {
		t.Fatalf("the review records %v", got)
	}
	var asked []string
	for _, c := range callsOf(t, run) {
		if c.Role != "reviewer" || c.Own {
			continue
		}
		asked = append(asked, c.Item)
		if c.Req.System != rf.System || c.Req.Messages[0].Content != rf.Items[0].Prompt {
			t.Fatal("the review the run asked is not the exported prompt")
		}
	}
	if !slices.Equal(asked, []string{routedClaim}) {
		t.Fatalf("reviews asked: %v", asked)
	}
}

// `annotate --only`: a new run is made of the claims named, which alone are
// coded and reviewed; a continued run annotates and reviews only those named
// in this invocation. A claim that is not the dataset's, or the run's, is
// refused, and so is --only with --limit.
func TestAnnotateOnlyCodesAndReviewsTheNamedClaims(t *testing.T) {
	dir := t.TempDir()
	twoRecords := func(name string) map[string]any {
		var replies []string
		for _, id := range []string{"13292.13", "13292.7"} {
			b, _ := json.Marshal(oracleRecord(t, id))
			replies = append(replies, string(b))
		}
		return map[string]any{"name": name, "provider": "mock", "model": "synthetic", "replies": replies}
	}
	r := map[string]any{"name": "r", "provider": "mock", "model": "judge", "replies": []string{ownReading(t, "13292.13"), ownReading(t, "13292.7"),
		reviewReply, `{"fields": {"scheme": {"choice": "A", "why": "fixture"}}, "confidence": 0.8, "needs_human": false, "notes": ""}`}}
	profiles, _ := json.Marshal([]map[string]any{twoRecords("a"), twoRecords("b"), r})
	prof := filepath.Join(dir, "profiles.json")
	if err := os.WriteFile(prof, profiles, 0o644); err != nil {
		t.Fatal(err)
	}
	base := []string{"--models", prof, "--annotators", "a,b", "--reviewer", "r", "--dataset", "kialo-13292-batch2",
		"--independent-first-pass", "--answer-once", "--review-all"}
	run := filepath.Join(dir, "run")
	if err := annotateCmd(context.Background(), append(base, "--only", "13292.7,13292.13", "--out", run)); err != nil {
		t.Fatal(err)
	}
	want := []string{"13292.13", "13292.7"} // the dataset's order
	var st struct {
		Settings annotate.Settings `json:"settings"`
	}
	b, _ := os.ReadFile(filepath.Join(run, "run.json"))
	if err := json.Unmarshal(b, &st); err != nil || !slices.Equal(st.Settings.Items, want) {
		t.Fatalf("the run's claims: %v %v", st.Settings.Items, err)
	}
	ids := func(path, key string) []string {
		b, err := os.ReadFile(path)
		if err != nil {
			t.Fatal(err)
		}
		var list []map[string]any
		var file struct {
			Items []map[string]any `json:"items"`
		}
		if json.Unmarshal(b, &file) == nil && file.Items != nil {
			list = file.Items
		} else if err := json.Unmarshal(b, &list); err != nil {
			t.Fatal(err)
		}
		var out []string
		for _, x := range list {
			out = append(out, x[key].(string))
		}
		return out
	}
	for _, f := range []string{"annotations/a.json", "annotations/b.json", "review/own-r.json"} {
		if got := ids(filepath.Join(run, f), "kialo_claim_id"); !slices.Equal(got, want) {
			t.Fatalf("%s holds %v", f, got)
		}
	}
	if got := ids(filepath.Join(run, "review", "model-r.json"), "item"); !slices.Equal(got, want) {
		t.Fatalf("the reviews: %v", got)
	}
	for _, bad := range [][]string{{"--only", "13292.7,99999.1"}, {"--only", "13292.7", "--limit", "3"}, {"--only", ",,"}, {"--only", "13292.7,13292.7"}} {
		if err := annotateCmd(context.Background(), append(append([]string{}, base...), append(bad, "--out", filepath.Join(dir, "bad"))...)); err == nil {
			t.Errorf("%v was accepted", bad)
		}
	}
	// A continued run: made of three claims, not reviewed; then only 13292.7
	// is reviewed, named in a file.
	three := filepath.Join(dir, "three")
	prof3 := passes(t, dir, map[string]any{"name": "r", "provider": "mock", "model": "judge", "replies": []string{reviewReply}})
	if err := annotateCmd(context.Background(), annotateArgs(prof3, three, "--no-review")); err != nil {
		t.Fatal(err)
	}
	only := filepath.Join(dir, "only.txt")
	if err := os.WriteFile(only, []byte("13292.7\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	passes(t, dir, map[string]any{"name": "r", "provider": "mock", "model": "judge", "replies": []string{ownReading(t, "13292.7"),
		`{"fields": {"scheme": {"choice": "A", "why": "fixture"}}, "confidence": 0.8, "needs_human": false, "notes": ""}`}})
	if err := annotateCmd(context.Background(), annotateArgs(prof3, three, "--review-all", "--only", "@"+only)); err != nil {
		t.Fatal(err)
	}
	if got := ids(filepath.Join(three, "review", "model-r.json"), "item"); !slices.Equal(got, []string{"13292.7"}) {
		t.Fatalf("the continued run reviewed %v", got)
	}
	if err := annotateCmd(context.Background(), annotateArgs(prof3, three, "--only", "13292.9")); err == nil || !strings.Contains(err.Error(), "not a claim of the run") {
		t.Fatalf("a claim not of the run: %v", err)
	}
	// `prompts --review --only` exports only the claims named.
	pf := firstPassPrompts(t, dir)
	ownFile := ownReplies(t, filepath.Join(dir, "own.json"), pf, map[string]string{"13292.1": ownReading(t, "13292.1"), routedClaim: ownReading(t, routedClaim)}, nil)
	rp := filepath.Join(dir, "rp.json")
	if err := prompts([]string{"--review", three, "--own", ownFile, "--review-all", "--only", "13292.1", "--out", rp}); err != nil {
		t.Fatal(err)
	}
	if rf := readReviewFile(t, rp); len(rf.Items) != 1 || rf.Items[0].ID != "13292.1" || rf.Parents != nil {
		t.Fatalf("exported %d prompts", len(rf.Items))
	}
}
