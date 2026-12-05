package main

import (
	"context"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

// A relay profile names, when the run is made, every replies file it will
// serve (the run-through of revision 3.1 by subagents, F18). The guides had an
// operator make the reviewer's relay profile, or give it its review file, only
// when continuing the run for the review: the run, which fingerprints each
// profile's command, refused ("profile r is not the one this run was made
// with ...: create a new run") without saying why. The refusal now says so
// when only a relay profile's command changed; another change is refused as
// before, without the hint.
func TestAChangedRelayProfileIsRefusedWithWhy(t *testing.T) {
	dir := t.TempDir()
	own, review := filepath.Join(dir, "own.json"), filepath.Join(dir, "review.json")
	relay := func(files ...string) map[string]any {
		return map[string]any{"name": "r", "provider": "command", "model": "judge", "retries": -1,
			"command": append([]string{os.Args[0], "-test.run=^TestHelperRelay$", "--", "wag-test-relay"}, files...)}
	}
	run := filepath.Join(dir, "run")
	if err := annotateCmd(context.Background(), annotateArgs(passes(t, dir, relay(own)), run, "--no-review")); err != nil {
		t.Fatal(err)
	}
	err := annotateCmd(context.Background(), annotateArgs(passes(t, dir, relay(own, review)), run))
	if err == nil || !strings.Contains(err.Error(), "is not the one this run was made with") ||
		!strings.Contains(err.Error(), "names, when the run is made, every replies file it will serve") {
		t.Fatalf("the reviewer's relay given its review file when the run is continued: %v", err)
	}
	other := relay(own)
	other["model"] = "another judge"
	err = annotateCmd(context.Background(), annotateArgs(passes(t, dir, other), run))
	if err == nil || !strings.Contains(err.Error(), "is not the one this run was made with") || strings.Contains(err.Error(), "replies file") {
		t.Fatalf("another model: %v", err)
	}
}
