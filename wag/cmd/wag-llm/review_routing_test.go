package main

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"slices"
	"testing"
)

// oracleRecord is a gold record of the built-in dataset as review D's
// probe_pipeline.py used it (the package's oracle-annotations.json): the gold
// item without its adjudication.
func oracleRecord(t *testing.T, id string) map[string]any {
	t.Helper()
	d, err := findDataset("kialo-13292-batch2")
	if err != nil {
		t.Fatal(err)
	}
	b, err := json.Marshal(d.Gold[id])
	if err != nil {
		t.Fatal(err)
	}
	var a map[string]any
	if err := json.Unmarshal(b, &a); err != nil {
		t.Fatal(err)
	}
	delete(a, "adjudication")
	return a
}

// Review D's probe (checks/probe_pipeline.py), through the command as it ran
// it: `wag-llm annotate` with two scripted annotators on the dataset's first
// three claims, an independent first pass, each claim answered once; then
// `wag-llm prompts --review`. b changes 13292.13's role and polarity, and
// 13292.7's rationale and its first premise's status ("inferred", with no
// citation). The probe's review_eligible was ["13292.13"]: 13292.7 was never
// reviewed (the review of revision 2, D E2). Both must be exported now.
func TestProbeCaseIsExportedForReview(t *testing.T) {
	ids := []string{"13292.1", "13292.13", "13292.7"}
	var ra, rb []string
	for _, id := range ids {
		a, b := oracleRecord(t, id), oracleRecord(t, id)
		switch id {
		case "13292.7":
			b["notes"].(map[string]any)["text"] = "The directness of the source premise needs review."
			b["instances"].([]any)[0].(map[string]any)["premises"].([]any)[0].(map[string]any)["status"] = "inferred"
		case "13292.13":
			role := b["role"].(map[string]any)
			role["kind"], role["polarity"] = "rebuttal", "for"
		}
		x, _ := json.Marshal(a)
		y, _ := json.Marshal(b)
		ra, rb = append(ra, string(x)), append(rb, string(y))
	}
	dir := t.TempDir()
	profiles, _ := json.Marshal([]map[string]any{
		{"name": "a", "provider": "mock", "model": "synthetic", "replies": ra},
		{"name": "b", "provider": "mock", "model": "synthetic", "replies": rb},
	})
	prof := filepath.Join(dir, "profiles.json")
	if err := os.WriteFile(prof, profiles, 0o644); err != nil {
		t.Fatal(err)
	}
	run := filepath.Join(dir, "run")
	if err := annotateCmd(context.Background(), []string{"--models", prof, "--annotators", "a,b", "--dataset", "kialo-13292-batch2",
		"--independent-first-pass", "--answer-once", "--limit", "3", "--out", run}); err != nil {
		t.Fatal(err)
	}
	out := filepath.Join(dir, "review-prompts.json")
	if err := prompts([]string{"--review", run, "--out", out}); err != nil {
		t.Fatal(err)
	}
	b, err := os.ReadFile(out)
	if err != nil {
		t.Fatal(err)
	}
	var rf reviewFile
	if err := json.Unmarshal(b, &rf); err != nil {
		t.Fatal(err)
	}
	var eligible []string
	for _, it := range rf.Items {
		eligible = append(eligible, it.ID)
	}
	if want := []string{"13292.13", "13292.7"}; !slices.Equal(eligible, want) {
		t.Fatalf("review_eligible %v, want %v", eligible, want)
	}
}
