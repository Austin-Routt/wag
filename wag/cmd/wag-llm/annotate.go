package main

import (
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"time"
	"unicode"

	"github.com/yourorg/wag/internal/annotate"
	"github.com/yourorg/wag/internal/llm"
)

// annotate has one or more models annotate a dataset's claims (the
// built-in Kialo batch, or a folder with items.json), each claim in its own
// call, the models in parallel; then, with --reviewer, a model reviews
// the claims routed to review: where their records differ, or Go's checks
// find something (annotate.Run.Review). The reviewer first writes its own
// reading of each claim it will review, which its review then shows (change
// 3), unless the run is made with --no-own, a diagnostic run. Everything goes
// in the run's folder (--out; its README.txt says what each file is). Run it
// again on the same folder to continue: annotated claims are skipped. The
// dashboard (wag-server, Annotate) makes the same folders. --only restricts
// the invocation to some claims (a new run is made of them alone), and
// --parents (D161) shows the reviewer, for each claim it reviews, the settled
// record of each of its Kialo parents from a parents file
// (docs/kialo-routes/parents.py), so that the review goes in the tree's
// order, level by level; each review records what it was shown.
func annotateCmd(ctx context.Context, args []string) error {
	fs := flag.NewFlagSet("annotate", flag.ExitOnError)
	specs, file := profilesFlags(fs)
	annotators := fs.String("annotators", "", "the profiles that annotate, comma-separated (default: every profile given, but the reviewer)")
	reviewer := fs.String("reviewer", "", "a profile that reviews the claims routed to review (the annotators' records differ, or Go's checks find something), after writing its own reading of each")
	dataset := fs.String("dataset", "kialo-13292-batch2", "a built-in dataset's ID, or a folder with items.json (and optionally guidelines.md, gold.json, lexicon.json, case.json)")
	out := fs.String("out", "", "the run's folder (created; an existing run there continues)")
	limit := fs.Int("limit", 0, "annotate only the first N claims (0: all)")
	independent := fs.Bool("independent-first-pass", false, "withhold this annotator's earlier answers; preserve source context")
	answerOnce := fs.Bool("answer-once", false, "a claim the model has replied to is not asked again when the run is continued (each claim answered once)")
	all := fs.Bool("review-all", false, "with --reviewer: review every claim two annotators annotated, not only those routed to review")
	noReview := fs.Bool("no-review", false, "do not review in this invocation: a run whose reviewer answers by the package or Markdown route (relay.py) is reviewed when it is continued, after `wag-llm prompts --review --own` and the reviewer's replies")
	noOwn := fs.Bool("no-own", false, "with --reviewer, for a new run: the reviewer does not write its own reading of each claim before it sees the passes, and reviews from the passes alone (a diagnostic run, not the protocol's reviewer)")
	parentsFile := fs.String("parents", "", "a parents file (wag-review-parents/1, docs/kialo-routes/parents.py): the reviewer is shown, for each claim it reviews, the settled record of each of its Kialo parents, or why the parent is not settled (D161). A new run made with it shows them for its life, and each review of it needs one")
	onlySpec := fs.String("only", "", "only these claims: ID,ID,… or @FILE (ids separated by commas or white space). A new run is made of these claims alone; a continued run annotates and reviews only these in this invocation")
	limits := addBudgetFlags(fs)
	_ = fs.Parse(args)
	if *out == "" {
		return fmt.Errorf("annotate needs --out")
	}
	var only []string
	if *onlySpec != "" {
		var err error
		if only, err = onlyClaims(*onlySpec); err != nil {
			return err
		}
	}
	var parents *annotate.Parents
	if *parentsFile != "" {
		var err error
		if parents, err = annotate.ReadParents(*parentsFile); err != nil {
			return err
		}
	}
	ps, err := llm.ProfilesFrom(*file, *specs)
	if err != nil {
		return err
	}
	byName := map[string]llm.Profile{}
	for _, p := range ps {
		byName[p.Name] = p
	}
	var ann []llm.Profile
	if *annotators != "" {
		for _, n := range strings.Split(*annotators, ",") {
			p, ok := byName[strings.TrimSpace(n)]
			if !ok {
				return fmt.Errorf("no profile %q", n)
			}
			ann = append(ann, p)
		}
	} else {
		for _, p := range ps {
			if p.Name != *reviewer {
				ann = append(ann, p)
			}
		}
	}
	var rev *llm.Profile
	if *reviewer != "" {
		p, ok := byName[*reviewer]
		if !ok {
			return fmt.Errorf("no profile %q for the reviewer", *reviewer)
		}
		rev = &p
	}
	budget, err := limits.budget()
	if err != nil {
		return err
	}
	started := time.Now()
	clients := map[string]*llm.Client{}
	for _, p := range append(append([]llm.Profile{}, ann...), ps...) {
		if _, done := clients[p.Name]; done {
			continue
		}
		if n := p.Notice(); n != "" {
			fmt.Fprintln(os.Stderr, "Note:", n)
		}
		c, err := llm.NewClient(p)
		if err != nil {
			return fmt.Errorf("profile %s: %v", p.Name, err)
		}
		c.Budget = budget
		clients[p.Name] = c
	}
	find := findDataset
	var run *annotate.Run
	if _, err := os.Stat(filepath.Join(*out, "run.json")); err == nil {
		if run, err = annotate.Open(*out, func(id, dir string) (*annotate.Dataset, error) {
			if dir != "" {
				return annotate.FromDir(dir)
			}
			return find(id)
		}); err != nil {
			return err
		}
		modeChanged := false
		fs.Visit(func(f *flag.Flag) {
			if f.Name == "independent-first-pass" && *independent != run.Settings.IndependentFirstPass {
				modeChanged = true
			}
			if f.Name == "answer-once" && *answerOnce != run.Settings.AnswerOnce {
				modeChanged = true
			}
			if f.Name == "no-own" && run.Settings.Reviewer != nil && *noOwn == run.Settings.OwnReading {
				modeChanged = true // the reviewer reads first, or does not, for the run's life
			}
		})
		if modeChanged {
			return fmt.Errorf("annotation mode differs from the saved run; create a new run")
		}
		if drift := run.InputDrift(); drift != "" {
			return fmt.Errorf("%s", drift)
		}
		for _, p := range ps {
			if err := run.CheckProfile(p); err != nil {
				return err
			}
		}
		fmt.Printf("Continuing the run in %s.\n", *out)
	} else {
		d, err := find(*dataset)
		if err != nil {
			return err
		}
		if len(ann) == 0 {
			return fmt.Errorf("annotate needs at least one annotator profile (--model)")
		}
		items := d.IDs()
		if *limit > 0 && *limit < len(items) {
			items = items[:*limit]
		}
		if only != nil {
			// A run of some claims of the dataset (D161; a re-coding against an
			// earlier release): its claims are these, in the dataset's order,
			// and the dataset's folder is read as it is.
			if *limit > 0 {
				return fmt.Errorf("--only and --limit: give one")
			}
			if items, err = claimsOf(only, d.IDs(), "the dataset "+d.ID); err != nil {
				return err
			}
		}
		if parents != nil && rev == nil {
			return fmt.Errorf("--parents shows the reviewer each claim's Kialo parents (D161): it needs --reviewer")
		}
		if run, err = annotate.New(*out, d, annotate.Settings{Annotators: ann, Reviewer: rev, Items: items, IndependentFirstPass: *independent,
			AnswerOnce: *answerOnce, OwnReading: rev != nil && !*noOwn, ShowParents: parents != nil}, nil); err != nil {
			return err
		}
	}
	if parents != nil {
		if err := run.UseParents(parents); err != nil {
			return err
		}
	}
	// --only: this invocation annotates and reviews these claims of the run
	// alone, in the run's order (nil: every claim).
	var items []string
	if only != nil {
		var err error
		if items, err = claimsOf(only, run.Settings.Items, "the run"); err != nil {
			return err
		}
	}
	if rp := run.Settings.Reviewer; rp != nil && !*noReview && run.Settings.ShowParents && parents == nil {
		return fmt.Errorf("the run shows its reviewer the record of each Kialo parent of a claim it reviews (D161): give the parents file of the " +
			"claims it reviews now with --parents (docs/kialo-routes/parents.py build), and those claims with --only; or annotate alone with --no-review")
	}
	// The run calls its annotators and reviewer, as profiled now: a continued
	// run, those saved in it, whatever this invocation's --annotators.
	var called []llm.Profile
	for _, s := range run.Settings.Annotators {
		if p, ok := byName[s.Name]; ok {
			called = append(called, p)
		}
	}
	if r := run.Settings.Reviewer; r != nil {
		if p, ok := byName[r.Name]; ok {
			called = append(called, p)
		}
	}
	limits.note(os.Stderr, budget, called)
	defer limits.finish(os.Stderr, run.Dir, "annotate", budget, started)
	for name, c := range clients {
		if err := run.Attach(name, c); err != nil {
			return err
		}
	}
	n := len(run.Settings.Items)
	if items != nil {
		n = len(items)
	}
	fmt.Printf("Annotating %d claims of %s with %d annotators; the files are in %s.\n", n, run.Dataset.Name,
		len(run.Settings.Annotators), run.Dir)
	if err := run.Annotate(ctx, items); err != nil {
		return unsavedNote(run, err)
	}
	// An annotator that stopped before the end (a quota used up, a refused
	// key, replies that keep failing the check) says why: it left claims it
	// did not try.
	for _, p := range run.Status().Progress {
		if p.Role == "annotator" && p.Done+p.Unsaved+p.Failed < p.Total && p.LastError != "" {
			fmt.Fprintf(os.Stderr, "%s: %s\n", p.Name, p.LastError)
		}
	}
	if rp := run.Settings.Reviewer; rp != nil && *noReview {
		if run.Settings.OwnReading {
			// The reading is the reviewer's own (R3.1; the reviews of revision
			// 3: A E4; verifier V2): its replies are imported under its name,
			// which --own checks, and its relay.py profile takes --reviewer.
			fmt.Printf("Not reviewing in this invocation (--no-review): %s first writes its own reading of each claim it reviews. Give it the first-pass prompts "+
				"(`wag-llm prompts`), import its replies under its name (import_replies.py --name %s), then export the review prompts with "+
				"`wag-llm prompts --review %s --own OWN_REPLIES.json`; a relay.py profile for it takes --reviewer %s, so that it serves only its replies.\n",
				rp.Name, rp.Name, run.Dir, rp.Name)
		} else {
			fmt.Printf("Not reviewing in this invocation (--no-review): export the review prompts with `wag-llm prompts --review %s --no-own`.\n", run.Dir)
		}
	}
	if rp := run.Settings.Reviewer; rp != nil && !*noReview {
		if run.Settings.OwnReading {
			fmt.Printf("Reviewing with %s: first its own reading of each claim it reviews (review/own-%s.json), then the review.\n", rp.Name, annotate.FileName(rp.Name))
		} else {
			fmt.Printf("Reviewing with %s, from the passes alone: a run made before revision 3, or with --no-own (diagnostic).\n", rp.Name)
		}
		if parents != nil {
			fmt.Printf("Each claim reviewed is shown its Kialo parents from %s (D161).\n", parents.Path)
		}
		if err := run.Review(ctx, items, !*all); err != nil {
			// A reviewer that stopped before the end (a quota or the budget
			// used up, a refused key, replies that keep failing) says why, as
			// an annotator that stopped does, and the command goes on to its
			// report: what it reviewed is kept, and the rest is reviewed when
			// the run is continued. Since revision 3 the reviewer also gets
			// the claims whose records Go's checks find something in, so it
			// meets a malformed record where it met none before. Anything else
			// stops the command: an interruption, a record or a report that
			// could not be written.
			stopped, ok := err.(*annotate.ReviewerStopped)
			if !ok || ctx.Err() != nil || run.Status().WriteError != "" {
				return unsavedNote(run, err)
			}
			fmt.Fprintf(os.Stderr, "%s: %v\n", rp.Name, stopped)
		}
	}
	rep, err := run.Report()
	if err != nil {
		return err
	}
	for _, a := range rep.Annotators {
		line := fmt.Sprintf("%s: %d annotated, %d failed, %d with no problem found", a.Name, a.Annotated, a.Failed, a.Valid)
		if a.VsGold != nil {
			line += fmt.Sprintf("; scheme agreement with the gold %.2f", a.VsGold.Fields["scheme"].Agreement)
		}
		fmt.Println(line)
	}
	for _, p := range rep.Pairs {
		fmt.Printf("%s and %s: scheme agreement %.2f over %d claims\n", p.A, p.B, p.Fields["scheme"].Agreement, p.Items)
	}
	b, _ := json.Marshal(rep.Verdicts)
	fmt.Printf("Report: %s (verdicts %s)\n", filepath.Join(run.Dir, "report.json"), b)
	return ctx.Err()
}

// onlyClaims reads --only: ID,ID,… or @FILE, a file of ids separated by
// commas or white space (as docs/kialo-routes/parents.py writes a level). An
// id given twice, or none, is refused.
func onlyClaims(spec string) ([]string, error) {
	text := spec
	if name, ok := strings.CutPrefix(spec, "@"); ok {
		b, err := os.ReadFile(name)
		if err != nil {
			return nil, fmt.Errorf("--only: %v", err)
		}
		text = string(b)
	}
	ids := strings.FieldsFunc(text, func(c rune) bool { return c == ',' || unicode.IsSpace(c) })
	if len(ids) == 0 {
		return nil, fmt.Errorf("--only %s names no claim", spec)
	}
	seen := map[string]bool{}
	for _, id := range ids {
		if seen[id] {
			return nil, fmt.Errorf("--only names %s twice", id)
		}
		seen[id] = true
	}
	return ids, nil
}

// claimsOf returns the claims of among that ids names, in among's order; an
// id that is not one of them (of what, as the error says) is refused.
func claimsOf(ids, among []string, what string) ([]string, error) {
	want := map[string]bool{}
	for _, id := range ids {
		want[id] = true
	}
	var out []string
	for _, id := range among {
		if want[id] {
			out = append(out, id)
			delete(want, id)
		}
	}
	if len(want) > 0 {
		var unknown []string
		for _, id := range ids {
			if want[id] {
				unknown = append(unknown, id)
			}
		}
		return nil, fmt.Errorf("--only names %s, not a claim of %s", strings.Join(unknown, ", "), what)
	}
	return out, nil
}

// unsavedNote tries once more to write what the run could not write, and
// says what this command's end loses if it still cannot.
func unsavedNote(run *annotate.Run, err error) error {
	if run.Status().WriteError == "" {
		return err
	}
	if run.Flush() == nil {
		fmt.Fprintln(os.Stderr, "Its records are written now: continue the run to carry on.")
		return err
	}
	if u := run.Status().Unsaved; len(u) > 0 {
		fmt.Fprintf(os.Stderr, "Not saved: %s. What did not reach calls.jsonl is lost when this command ends; "+
			"a reply that did is taken from it when the run is continued.\n", strings.Join(u, "; "))
	}
	return err
}
