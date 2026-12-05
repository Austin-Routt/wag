package main

import (
	"context"
	"path/filepath"
	"strings"
	"testing"
)

// A claim whose own reading the run would refuse is left out of the review
// prompts and listed with why; the others are exported (wave1/API.md, step 3:
// the export "leaves out a reading the run would refuse"). In the run-through
// of revision 3.1 by subagents (F16), the reviewer's reading of 13292.1 failed
// R16 and `wag-llm prompts --review --own --review-all` refused all 50 claims:
// "the reviewer's own reading cannot be had for 1 claim it would review". A
// file that is not the reviewer's, or not the run's, still refuses the export
// (TestPromptsReviewOwnIsTheReviewers), and so does an export that would
// leave out every claim (TestPromptsReviewNeedsTheOwnReading).
func TestPromptsReviewLeavesOutAReadingTheRunWouldRefuse(t *testing.T) {
	dir := t.TempDir()
	prof := passes(t, dir, map[string]any{"name": "r", "provider": "mock", "model": "judge", "replies": []string{reviewReply}})
	run := filepath.Join(dir, "run")
	if err := annotateCmd(context.Background(), annotateArgs(prof, run, "--no-review")); err != nil {
		t.Fatal(err)
	}
	pf := firstPassPrompts(t, dir)
	own := ownReplies(t, filepath.Join(dir, "own.json"), pf, map[string]string{
		"13292.1":   ownReading(t, "13292.1"),
		routedClaim: ownReading(t, routedClaim),
		"13292.7":   `{"kialo_claim_id": "13292.7", "instances": []}`,
	}, nil)
	rp := filepath.Join(dir, "review-prompts.json")
	if err := prompts([]string{"--review", run, "--own", own, "--review-all", "--out", rp}); err != nil {
		t.Fatalf("one reading the run would refuse refused the export: %v", err)
	}
	rf := readReviewFile(t, rp)
	var got []string
	for _, it := range rf.Items {
		got = append(got, it.ID)
	}
	if strings.Join(got, ",") != "13292.1,"+routedClaim {
		t.Fatalf("exported %v", got)
	}
	if len(rf.LeftOut) != 1 || rf.LeftOut[0].ID != "13292.7" || !strings.Contains(rf.LeftOut[0].Why, "empty") {
		t.Fatalf("left out %+v", rf.LeftOut)
	}
	raw := rawFile(t, rp)
	if lo, _ := raw["left_out"].([]any); len(lo) != 1 {
		t.Fatalf("the file's left_out: %v", raw["left_out"])
	}
	// Every reading had: no left_out member, as before.
	good := ownReplies(t, filepath.Join(dir, "good.json"), pf, map[string]string{
		"13292.1": ownReading(t, "13292.1"), routedClaim: ownReading(t, routedClaim), "13292.7": ownReading(t, "13292.7"),
	}, nil)
	if err := prompts([]string{"--review", run, "--own", good, "--review-all", "--out", rp}); err != nil {
		t.Fatal(err)
	}
	if raw := rawFile(t, rp); raw["left_out"] != nil || len(raw["items"].([]any)) != 3 {
		t.Fatalf("every reading had: left_out %v, %d items", raw["left_out"], len(raw["items"].([]any)))
	}
}
