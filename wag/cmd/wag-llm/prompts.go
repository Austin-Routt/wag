package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"flag"
	"fmt"
	"os"

	"github.com/yourorg/wag/internal/annotate"
)

// PromptsFormat names the format of the file `wag-llm prompts` writes.
const PromptsFormat = "wag-first-pass-prompts/1"

// promptFile is what `wag-llm prompts` writes: the annotator's system prompt,
// its sha256 (the run's pin, run.json's prompt hash), and each claim's
// prompt as an independent first pass sends it.
type promptFile struct {
	Format       string       `json:"format"`
	Dataset      string       `json:"dataset"`
	Annotation   string       `json:"annotation_format"`
	System       string       `json:"system"`
	SystemSHA256 string       `json:"system_sha256"`
	Items        []promptItem `json:"items"`
}

type promptItem struct {
	ID     string `json:"kialo_claim_id"`
	Prompt string `json:"prompt"`
}

// prompts writes a dataset's first-pass prompts, so that the package and
// Markdown routes give a model the very text the API route sends
// (docs/kialo-protocol.md, K28).
func prompts(args []string) error {
	fs := flag.NewFlagSet("prompts", flag.ExitOnError)
	dataset := fs.String("dataset", "kialo-13292-batch2", "a built-in dataset's ID, or a folder with items.json (and optionally guidelines.md, lexicon.json, case.json)")
	out := fs.String("out", "", "the JSON file to write (default: standard output)")
	_ = fs.Parse(args)
	d, err := findDataset(*dataset)
	if err != nil {
		return err
	}
	sys := d.AnnotatorSystem()
	h := sha256.Sum256([]byte(sys))
	pf := promptFile{Format: PromptsFormat, Dataset: d.ID, Annotation: d.FormatName(), System: sys, SystemSHA256: hex.EncodeToString(h[:])}
	for _, id := range d.IDs() {
		pf.Items = append(pf.Items, promptItem{ID: id, Prompt: d.FirstPassPrompt(d.Item(id))})
	}
	b, err := json.MarshalIndent(pf, "", " ")
	if err != nil {
		return err
	}
	b = append(b, '\n')
	if *out == "" {
		_, err = os.Stdout.Write(b)
		return err
	}
	if err := os.WriteFile(*out, b, 0o644); err != nil {
		return err
	}
	fmt.Fprintf(os.Stderr, "%s: %d first-pass prompts of dataset %s (system prompt sha256 %s)\n", *out, len(pf.Items), d.ID, pf.SystemSHA256[:12])
	return nil
}

// findDataset is a built-in dataset by its ID, or a dataset read from a folder.
func findDataset(id string) (*annotate.Dataset, error) {
	if st, err := os.Stat(id); err == nil && st.IsDir() {
		return annotate.FromDir(id)
	}
	ds, err := annotate.Builtin()
	if err != nil {
		return nil, err
	}
	for _, d := range ds {
		if d.ID == id {
			return d, nil
		}
	}
	return nil, fmt.Errorf("no dataset %q: give a built-in ID or a folder", id)
}
