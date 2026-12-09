package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"os"

	"github.com/yourorg/wag/internal/annotate"
)

// PromptsFormat names the format of the file `wag-llm prompts` writes.
const PromptsFormat = "wag-first-pass-prompts/1"

// ReviewPromptsFormat names the format of `wag-llm prompts --review RUN`.
const ReviewPromptsFormat = "wag-review-prompts/1"

// reviewFile is what `wag-llm prompts --review` writes: the reviewer's system
// prompt and each claim's review prompt, as the run would send them now.
// OwnReading says whether the prompts show the reviewer's own reading of
// each claim (a run whose reviewer reads first, annotate.Settings.OwnReading),
// and OwnReplies names the replies file the readings the run did not hold yet
// were taken from (--own), with its sha256.
type reviewFile struct {
	Format       string                  `json:"format"`
	Dataset      string                  `json:"dataset"`
	Run          string                  `json:"run"`
	System       string                  `json:"system"`
	SystemSHA256 string                  `json:"system_sha256"`
	Reply        string                  `json:"reply"`
	OwnReading   bool                    `json:"own_reading"`
	OwnReplies   *fileRef                `json:"own_replies,omitempty"`
	Parents      *fileRef                `json:"parents,omitempty"` // the parents file the prompts show (--parents; D161)
	Only         []string                `json:"only,omitempty"`    // the claims the export was restricted to (--only)
	Items        []annotate.ReviewPrompt `json:"items"`
	LeftOut      []annotate.LeftOut      `json:"left_out,omitempty"`
}

// fileRef names a file and its contents' sha256.
type fileRef struct {
	Path   string `json:"path"`
	SHA256 string `json:"sha256"`
}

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
	review := fs.String("review", "", "a run's folder: write instead the review prompts the run would send now, for the claims routed to review (their annotations differ, or Go's checks find something) and not yet reviewed")
	reviewAll := fs.Bool("review-all", false, "with --review: every claim the run would review, not only those routed to review")
	own := fs.String("own", "", "with --review: the reviewer's replies to the first-pass prompts of `wag-llm prompts` (OWN_REPLIES.json, a replies file of import_replies.py, imported under the reviewer's name): its own reading of each claim it will review, which the review prompts show")
	noOwn := fs.Bool("no-own", false, "with --review: export the review prompts of a run whose reviewer does not read first (made with `wag-llm annotate --no-own`, or before revision 3), which show no own reading: a diagnostic review")
	parents := fs.String("parents", "", "with --review, for a run made with `wag-llm annotate --parents` (D161): the parents file (docs/kialo-routes/parents.py) whose records of each claim's Kialo parents the prompts show, as the run, continued with it, shows them")
	only := fs.String("only", "", "with --review: only these claims of the run, ID,ID,… or @FILE (ids separated by commas or white space)")
	_ = fs.Parse(args)
	if *review != "" {
		return reviewPrompts(*review, *reviewAll, *out, *own, *noOwn, *parents, *only)
	}
	if *parents != "" || *only != "" {
		return fmt.Errorf("--parents and --only are for --review RUN")
	}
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

// reviewPrompts writes a run's review prompts, so that the package and
// Markdown routes give a reviewer the very text the API's reviewer gets
// (docs/kialo-protocol.md, K28). A review made so is read back with
// import_replies.py, and replayed by relay.py as the run's reviewer.
//
// In a run whose reviewer reads first (annotate.Settings.OwnReading, the
// default of `wag-llm annotate --reviewer` since revision 3), each prompt
// shows the reviewer's own reading of its claim, written before it saw the
// passes: the run's, or else its reply in own (--own), the reviewer's replies
// to the first-pass prompts. Continued, the run asks relay.py for that
// reading and is served the same reply, then asks the review that the
// exported prompt is. So a reply is taken only where relay.py would serve it
// (relayReply) and the run would take it. A claim to review whose reading
// cannot be had from --own (no reply, or one the run would refuse) is left
// out, and listed with why in the file's left_out and on stderr: the run,
// continued, holds it unreviewed while its reading cannot be had (K27), and
// a reading asked again is exported with the others (wave1/API.md, step 3;
// the run-through of revision 3.1 by subagents, F16: one refused reading of
// 50 refused the whole export). With no --own, a claim the run holds no
// reading of refuses the export, which asks for --own. A run whose reviewer
// does not read first is exported with --no-own only: its review is a
// diagnostic one. A run with no reviewer is exported as it was.
//
// A run made with `wag-llm annotate --parents` (D161) shows its reviewer each
// claim's Kialo parents: its prompts are exported with --parents, the parents
// file the run is continued with, and show what the run will send; a claim
// reviewed against other records of its parents than the file shows is
// exported again. --only restricts the export to some claims of the run.
func reviewPrompts(dir string, all bool, out, own string, noOwn bool, parentsFile, onlySpec string) error {
	run, err := annotate.Open(dir, func(id, folder string) (*annotate.Dataset, error) {
		if folder != "" {
			return annotate.FromDir(folder)
		}
		return findDataset(id)
	})
	if err != nil {
		return err
	}
	who := "the run's reviewer"
	if rp := run.Settings.Reviewer; rp != nil {
		who += " " + rp.Name
	}
	reads := run.Settings.OwnReading
	switch {
	case own != "" && noOwn:
		return fmt.Errorf("--own and --no-own: give one")
	case reads && noOwn:
		return fmt.Errorf("%s writes its own reading of each claim before it sees the passes, and the run's review prompts show it: "+
			"prompts without it are not the run's (K28), and it could not take their replies. Give its replies to the first-pass prompts with --own; "+
			"a diagnostic run whose reviewer reads the passes alone is made with `wag-llm annotate --no-own`", who)
	case !reads && own != "":
		return fmt.Errorf("%s does not write its own reading first (a run made before revision 3, or with `wag-llm annotate --no-own`): "+
			"its review prompts show none, so --own does not apply; export them with --no-own (a diagnostic review)", who)
	case !reads && run.Settings.Reviewer != nil && !noOwn:
		return fmt.Errorf("%s does not write its own reading of each claim before it sees the passes (a run made before revision 3, or with "+
			"`wag-llm annotate --no-own`): its review is a diagnostic one, so its prompts are exported with --no-own only", who)
	}
	// D161: the prompts of a run that shows the reviewer each claim's parents
	// show those of the parents file the run is continued with.
	var parentsRef *fileRef
	switch {
	case parentsFile != "" && !run.Settings.ShowParents:
		return fmt.Errorf("the run %s was made without --parents: its review prompts show no claim's Kialo parents (D161), so --parents does not apply", dir)
	case parentsFile == "" && run.Settings.ShowParents:
		return fmt.Errorf("the run %s shows its reviewer the record of each Kialo parent of a claim it reviews (D161): give the parents file the run is "+
			"continued with (--parents; docs/kialo-routes/parents.py build), so that the prompts are the ones it will send", dir)
	case parentsFile != "":
		p, err := annotate.ReadParents(parentsFile)
		if err != nil {
			return err
		}
		if err := run.UseParents(p); err != nil {
			return err
		}
		parentsRef = &fileRef{Path: parentsFile, SHA256: p.SHA256}
	}
	var only []string
	if onlySpec != "" {
		ids, err := onlyClaims(onlySpec)
		if err != nil {
			return err
		}
		if only, err = claimsOf(ids, run.Settings.Items, "the run "+dir); err != nil {
			return err
		}
	}
	var source func(id, system, prompt string) (string, error)
	var ref *fileRef
	if own != "" {
		// The reading is the run's reviewer's (relayReply), and one the run,
		// continued, would take: not empty, and passing Go's record checks
		// (annotate.Run.ReadOwnReading; R3.1).
		if run.Settings.Reviewer == nil {
			return fmt.Errorf("the run %s has no reviewer, so --own does not apply", dir)
		}
		var served func(id, system, prompt string) (string, error)
		if served, ref, err = relayReply(own, run.Dataset, run.Settings.Reviewer.Name); err != nil {
			return err
		}
		source = func(id, system, prompt string) (string, error) {
			text, err := served(id, system, prompt)
			if err != nil {
				return "", err
			}
			if _, err := run.ReadOwnReading(id, text); err != nil {
				return "", fmt.Errorf("its reply is not a reading the run would take: %v", err)
			}
			return text, nil
		}
	}
	system, items, err := run.ReviewPromptsOf(only, !all, source)
	var missing *annotate.OwnReadingsMissing
	switch {
	case err == nil:
	case !errors.As(err, &missing):
		return err // the parents file (D161)
	case own == "":
		return fmt.Errorf("%v. %s writes its own reading of each claim before it sees the passes, and its review prompts show it: "+
			"give it the first-pass prompts of these claims (`wag-llm prompts`), import its replies with import_replies.py, and pass them with --own OWN_REPLIES.json", err, who)
	case !errors.As(err, &missing) || len(items) == 0:
		return fmt.Errorf("%s: %v", own, err)
	}
	var leftOut []annotate.LeftOut
	if missing != nil {
		leftOut = missing.Claims
	}
	h := sha256.Sum256([]byte(system))
	rf := reviewFile{Format: ReviewPromptsFormat, Dataset: run.Dataset.ID, Run: dir, System: system, SystemSHA256: hex.EncodeToString(h[:]),
		Reply:      "Reply with exactly one JSON object per claim, in the reviewer's format the system prompt gives, with its kialo_claim_id, and nothing else.",
		OwnReading: reads, OwnReplies: ref, Parents: parentsRef, Only: only, Items: items, LeftOut: leftOut}
	if rf.Items == nil {
		rf.Items = []annotate.ReviewPrompt{}
	}
	b, err := json.MarshalIndent(rf, "", " ")
	if err != nil {
		return err
	}
	b = append(b, '\n')
	if out == "" {
		_, err = os.Stdout.Write(b)
		return err
	}
	if err := os.WriteFile(out, b, 0o644); err != nil {
		return err
	}
	fmt.Fprintf(os.Stderr, "%s: %d review prompts of run %s (system prompt sha256 %s)\n", out, len(rf.Items), dir, rf.SystemSHA256[:12])
	noteLeftOut(leftOut)
	return nil
}

// noteLeftOut says on stderr which claims the review prompts leave out, and
// what to do: the run holds them until their reading is had (K27).
func noteLeftOut(leftOut []annotate.LeftOut) {
	if len(leftOut) == 0 {
		return
	}
	fmt.Fprintf(os.Stderr, "left out, %d claim(s) whose own reading cannot be had (left_out in the file); the run, continued, holds each unreviewed (K27) until its reading is had: ask the reviewer again in a kit of these claims and import its replies with the others (wave1/API.md, step 3):\n", len(leftOut))
	for _, c := range leftOut {
		fmt.Fprintf(os.Stderr, "  %s: %s\n", c.ID, c.Why)
	}
}

// relayReply reads a replies file of the reviewer's first pass (OWN_REPLIES.json,
// wag-route-replies/2 of import_replies.py) and returns the reply relay.py
// would serve for a claim's own-reading request (annotate.Run.OwnRequest):
// the file must be of the run's dataset and of the annotator's system prompt
// (relay.py picks the file by the request's system prompt), and a claim's
// reply must have answered the request's prompt (its prompt_sha256) and still
// be the text imported (its sha256; relay.py checks it before serving, §1.3 of
// revision 3). Otherwise the run, continued, could not be served the reading
// these prompts show. The file must also hold the replies of the run's
// reviewer, its annotator's name (import_replies.py --name): a file of the
// drafter's, named as --own, was exported as the reviewer's own reading, and
// the run took it as such (R3.1; the reviews of revision 3: A E4; verifier
// V2's own_misattributed.py). It also returns the file's name and sha256.
func relayReply(path string, d *annotate.Dataset, reviewer string) (func(id, system, prompt string) (string, error), *fileRef, error) {
	b, err := os.ReadFile(path)
	if err != nil {
		return nil, nil, err
	}
	var doc struct {
		Format       string `json:"format"`
		Dataset      string `json:"dataset"`
		SystemSHA256 string `json:"system_sha256"`
		Annotator    *struct {
			Name *string `json:"name"`
		} `json:"annotator"`
		Replies map[string]struct {
			Text         string `json:"text"`
			SHA256       string `json:"sha256"`
			PromptSHA256 string `json:"prompt_sha256"`
		} `json:"replies"`
	}
	if err := json.Unmarshal(b, &doc); err != nil {
		return nil, nil, fmt.Errorf("%s: %v", path, err)
	}
	sum := func(s string) string { h := sha256.Sum256([]byte(s)); return hex.EncodeToString(h[:]) }
	author := "no one"
	if doc.Annotator != nil && doc.Annotator.Name != nil {
		author = fmt.Sprintf("%q", *doc.Annotator.Name)
	}
	switch {
	case doc.Format != "wag-route-replies/2":
		return nil, nil, fmt.Errorf("%s is not a replies file of import_replies.py (wag-route-replies/2)", path)
	case author != fmt.Sprintf("%q", reviewer):
		return nil, nil, fmt.Errorf("%s holds the replies of %s, not of the run's reviewer %s: the reviewer's own reading is its own. "+
			"Import the reviewer's replies to the first-pass prompts with import_replies.py --name %s", path, author, reviewer, reviewer)
	case doc.Dataset != d.ID:
		return nil, nil, fmt.Errorf("%s holds replies for the dataset %s, not the run's, %s", path, doc.Dataset, d.ID)
	case doc.SystemSHA256 != sum(d.AnnotatorSystem()):
		return nil, nil, fmt.Errorf("%s answered another system prompt (sha256 %.12s) than the annotator's, which the reviewer's own reading is asked with (%.12s): "+
			"give the reviewer the first-pass prompts of `wag-llm prompts` for this dataset", path, doc.SystemSHA256, sum(d.AnnotatorSystem()))
	}
	source := func(id, _, prompt string) (string, error) {
		r, ok := doc.Replies[id]
		switch {
		case !ok:
			return "", fmt.Errorf("no reply for it")
		case sum(r.Text) != r.SHA256:
			return "", fmt.Errorf("its reply is not the text imported (its sha256 differs): relay.py would refuse it")
		case r.PromptSHA256 != sum(prompt):
			return "", fmt.Errorf("its reply answered another prompt than the run's first-pass prompt for it (prompt_sha256): relay.py would refuse it")
		}
		return r.Text, nil
	}
	return source, &fileRef{Path: path, SHA256: sum(string(b))}, nil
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
