package annotate

import (
	"bufio"
	"bytes"
	"context"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"hash/fnv"
	"os"
	"path/filepath"
	"regexp"
	"runtime"
	"runtime/debug"
	"slices"
	"sort"
	"strings"
	"sync"
	"time"
	"unicode/utf8"

	"github.com/yourorg/wag/internal/fsutil"
	"github.com/yourorg/wag/internal/llm"
)

// RunFormat names the format of a run's run.json.
const RunFormat = "wag-annotation-run/2"

// readme is the README.txt of a run's folder: where everything is.
const readme = `This folder is one annotation run of WAG (docs/llm.md, "Annotation").

run.json                  the run: the dataset and its inputs' SHA-256, the annotators'
                          and reviewer's model profiles (no API keys), the claims, progress
annotations/NAME.json     each annotator's annotations, in the guidelines' output format
                          (docs/kialo-batch2/validate.py and agreement.py read these files)
calls.jsonl               every call to a model, one JSON object a line: the whole request,
                          the answer or the error, token usage, latency, request IDs
review/model-NAME.json    a reviewer model's decisions, claim by claim, field by field
review/own-NAME.json      the reviewer's own reading of each claim it reviews, written
                          before it saw the annotators' (the format of annotations/NAME.json);
                          the review shows it, and it never votes
review/human.json         your verdicts, claim by claim
report.json               validation of every annotation, and agreement: between the
                          annotators, with the gold annotation, with the reviewer
budget.jsonl              each wag-llm annotate invocation's budget, one JSON object a
                          line: its limits, or none, and the calls and usage it counted
                          (D046; the dashboard records none yet)

If a file cannot be written, the run asks the models nothing new and says so; what it
received is kept until the next start writes it, before asking anything. A reply that
reached calls.jsonl is taken from it when the run is opened again, not asked again.
`

// Settings are what a run was started with.
type Settings struct {
	IndependentFirstPass bool          `json:"independent_first_pass"` // withhold earlier annotations, retaining source context
	Dataset              string        `json:"dataset"`
	DatasetDir           string        `json:"dataset_dir,omitempty"` // the folder of a dataset that is not built in
	Annotators           []llm.Profile `json:"annotators"`
	Reviewer             *llm.Profile  `json:"reviewer,omitempty"`
	Items                []string      `json:"items"`
	Created              time.Time     `json:"created"`
	Note                 string        `json:"note,omitempty"`
	// Format is the annotation format the run was made in
	// (docs/annotation-records.md): wag-annotation/2 since the identity
	// contract; a run made before has none, and is format 1.
	Format string `json:"format,omitempty"`
	// AnswerOnce: a claim an annotator's model has replied to is not asked
	// again when the run is continued, whether its reply could be used or
	// not (an unusable, empty or blocked answer is a reply; a call with no
	// response is none). A continued run then asks only the claims never
	// asked and those asked with no reply, so each claim is answered once,
	// as the EthiX protocol scores it, and a claim whose answer fails the
	// same way each time cannot stop every continuation at it.
	AnswerOnce bool `json:"answer_once,omitempty"`
	// OwnReading: before it sees the passes, the reviewer writes its own
	// reading of each claim it will review, as an annotator would (the
	// first-pass prompt, with the annotator's system prompt, sent by its own
	// client), and the review prompt shows that reading before the passes'
	// records (change 3; the review of revision 2, B: models "struggle to
	// self-correct their responses without external feedback", Huang et al.
	// 2024, PDF p. 1, and voters shown the gold accepted it on 1,458 of 1,476
	// fields). The readings are review/own-NAME.json; they never vote. A run
	// made before revision 3, or with wag-llm annotate --no-own (diagnostic),
	// has none: its reviewer reads the passes alone, as it did.
	OwnReading bool `json:"own_reading,omitempty"`
	// ShowParents: the review goes in the tree's order (D161), each claim
	// shown the settled record of each of its Kialo parents, from a parents
	// file the review is given (UseParents; wag-llm annotate --parents), and
	// each review records what it was shown (Review.ParentsShown). The
	// reviewer's system prompt then says what those blocks are. It is set
	// when the run is made, and kept for its life, so that a continued run
	// and the exported review prompts send the same text; a run made without
	// it sends the prompts it sent before.
	ShowParents bool `json:"show_parents,omitempty"`
}

// Progress is how far one annotator, or the reviewer, has got.
type Progress struct {
	Name         string `json:"name"`
	Role         string `json:"role"` // annotator, reviewer
	Total        int    `json:"total"`
	Done         int    `json:"done"`    // results in the files
	Unsaved      int    `json:"unsaved"` // results held in memory that the files lack (a write failed)
	Failed       int    `json:"failed"`
	Current      string `json:"current,omitempty"`
	Running      bool   `json:"running"`
	InputTokens  int    `json:"input_tokens"`
	OutputTokens int    `json:"output_tokens"`
	Calls        int    `json:"calls"`
	LastError    string `json:"last_error,omitempty"`
}

// FieldChoice is a reviewer's decision on one field.
type FieldChoice struct {
	Choice    string `json:"choice"`              // A, B, … or none
	Annotator string `json:"annotator,omitempty"` // whom the letter stands for
	Why       string `json:"why,omitempty"`
}

// Review is a reviewer model's review of one claim's annotations.
type Review struct {
	Item        string                 `json:"item"`
	Reviewer    string                 `json:"reviewer"`
	Letters     map[string]string      `json:"letters"` // A → the annotator it labels
	Fields      map[string]FieldChoice `json:"fields,omitempty"`
	Adjudicated Annotation             `json:"adjudicated,omitempty"`
	Confidence  float64                `json:"confidence,omitempty"`
	NeedsHuman  bool                   `json:"needs_human,omitempty"`
	Notes       string                 `json:"notes,omitempty"`
	Error       string                 `json:"error,omitempty"`
	Raw         string                 `json:"raw,omitempty"` // the reply, when it could not be read
	// ParentsShown, in a run that shows the reviewer each claim's Kialo
	// parents (Settings.ShowParents; D161), is what the review showed of each
	// parent: the sha256 of the parent's record's canonical JSON
	// (RecordDigest), or ParentHeld. It is {} for a claim with no parent, and
	// absent in a run made without them.
	ParentsShown *map[string]string `json:"parents_shown,omitempty"`
}

// Verdict is a person's judgement of one claim's annotations.
type Verdict struct {
	Item   string    `json:"item"`
	Choice string    `json:"choice"` // an annotator's name, "reviewer", "gold", "none" (none is right) or "unsure"
	Note   string    `json:"note,omitempty"`
	By     string    `json:"by,omitempty"`
	At     time.Time `json:"at"`
	// These identify the material available when this later verdict was made.
	InputsSHA256    map[string]string `json:"inputs_sha256,omitempty"`
	InputDrift      string            `json:"input_drift,omitempty"`
	AssessmentBuild string            `json:"assessment_build,omitempty"`
}

// Run is an annotation run. Its folder (Dir) holds everything (readme).
type Run struct {
	ID       string
	Dir      string
	Dataset  *Dataset
	Settings Settings

	mu       sync.Mutex
	clients  map[string]*llm.Client
	anns     map[string]map[string]Annotation // annotator → claim → annotation
	failures map[string]map[string]string
	reviews  map[string]*Review // claim → the reviewer's review
	verdicts map[string]Verdict
	progress map[string]*Progress
	busy     string // what the run is doing: "", "annotating", "reviewing"
	cancel   context.CancelFunc
	coll     *Collection
	// inputHashes and promptHash are the run's identity: the hashes of the
	// inputs and of the annotator's system prompt when the run was created.
	// They are written to run.json unchanged for the run's life.
	inputHashes map[string]string
	promptHash  string
	// drift says why the run's inputs are no longer the ones it was made
	// with ("" if they are). Such a run can be read, reported on and given
	// verdicts, but not continued (begin refuses).
	drift string
	// builds are the WAG builds that have written this run, oldest first.
	builds        []string
	scoringInputs []string // pinned scoring-only filenames, not model inputs
	loadErrors    []string // damaged saved result files: inspectable, never silently overwritten
	curPrompt     string   // digest of the loaded dataset's annotator system prompt (immutable after load)
	// The records the files lack (durable.go): the first write that failed
	// since they were last all written, the call lines not written, what
	// each annotator's file and the reviewer's file hold, whether run.json
	// is older than the run, and the results taken from calls.jsonl.
	writeErr      error
	verdictSync   error // why review/human.json's folder is not synced yet (nil: it is)
	pending       [][]byte
	onDisk        map[string]map[string]bool
	reviewsOnDisk map[string]*Review
	runDirty      bool
	fromLog       map[string]bool
	calls         map[*pendingCall]bool // the model calls under way (call)
	// replied: annotator → the claims its model has replied to, from this
	// process's calls and, for a reopened run, calls.jsonl (AnswerOnce).
	replied map[string]map[string]bool
	// own: claim → the reviewer's own reading of it (Settings.OwnReading);
	// ownOnDisk: the claims whose reading review/own-NAME.json holds.
	own       map[string]Annotation
	ownOnDisk map[string]bool
	// parents is the parents file this process's reviews show (UseParents;
	// Settings.ShowParents), nil when none is given.
	parents *Parents
}

var unsafe = regexp.MustCompile(`[^A-Za-z0-9._-]+`)

// FileName is a name made safe for a file name.
func FileName(name string) string { return strings.Trim(unsafe.ReplaceAllString(name, "_"), "_") }

// reservedNames are names a run gives others than its annotators: the gold
// (the side of an agreement whose accepted readings count, GoldName) and a
// verdict's other choices (Verdict.Choice).
var reservedNames = map[string]bool{GoldName: true, "reviewer": true, "none": true, "unsure": true}

// checkResultNames prevents distinct annotators from sharing a saved file or
// a progress key after filename sanitizing or reviewer-role qualification,
// and an annotator from taking a name the run gives another.
func checkResultNames(s Settings) error {
	files := map[string]string{}
	for _, p := range s.Annotators {
		filename := strings.ToLower(FileName(p.Name)) // one file on case-insensitive file systems
		if filename == "" {
			return fmt.Errorf("annotator %q has no usable result filename", p.Name)
		}
		if reservedNames[filename] || reservedNames[strings.ToLower(p.Name)] {
			return fmt.Errorf("annotator %q takes a name the run gives the gold or a verdict's choice; choose another name", p.Name)
		}
		if other, ok := files[filename]; ok {
			return fmt.Errorf("annotators %q and %q share result filename %q; choose distinct names", other, p.Name, filename)
		}
		files[filename] = p.Name
		if s.Reviewer != nil && p.Name == progressKey("reviewer", s.Reviewer.Name) {
			return fmt.Errorf("annotator %q collides with the reviewer's progress key; choose another name", p.Name)
		}
	}
	return nil
}

// New makes a run in dir (created), for the dataset, with the settings;
// clients are the annotators' and the reviewer's, by profile name.
func New(dir string, d *Dataset, s Settings, clients map[string]*llm.Client) (*Run, error) {
	if len(s.Annotators) == 0 {
		return nil, fmt.Errorf("a run needs at least one annotator")
	}
	// Freeze schema bytes and mutable parameter maps before writing the run.
	s.Annotators = append([]llm.Profile(nil), s.Annotators...)
	for i, p := range s.Annotators {
		q, err := freezeProfile(p)
		if err != nil {
			return nil, err
		}
		s.Annotators[i] = q
	}
	if s.Reviewer != nil {
		q, err := freezeProfile(*s.Reviewer)
		if err != nil {
			return nil, err
		}
		s.Reviewer = &q
	}
	if _, err := os.Stat(filepath.Join(dir, "run.json")); err == nil {
		return nil, fmt.Errorf("a run already exists in %s: open it instead", dir)
	} else if !os.IsNotExist(err) {
		return nil, err
	}
	if err := checkResultNames(s); err != nil {
		return nil, err
	}
	names := map[string]bool{}
	for _, p := range s.Annotators {
		if names[p.Name] {
			return nil, fmt.Errorf("annotator %s is chosen twice", p.Name)
		}
		names[p.Name] = true
	}
	if len(s.Items) == 0 {
		s.Items = d.IDs()
	}
	seenItems := map[string]bool{}
	for _, id := range s.Items {
		if seenItems[id] {
			return nil, fmt.Errorf("claim %s assigned twice", id)
		}
		seenItems[id] = true
		if d.Item(id) == nil {
			return nil, fmt.Errorf("the dataset has no claim %s", id)
		}
	}
	if s.Created.IsZero() {
		s.Created = time.Now().UTC()
	}
	s.Dataset = d.ID
	if d.Source != "built in" {
		s.DatasetDir = d.Source
	}
	if d.Format == 2 {
		s.Format = Format2
	}
	if err := fsutil.MkdirAll(filepath.Join(dir, "annotations"), 0o755); err != nil {
		return nil, err
	}
	if err := fsutil.MkdirAll(filepath.Join(dir, "review"), 0o755); err != nil {
		return nil, err
	}
	if err := fsutil.WriteFile(filepath.Join(dir, "README.txt"), []byte(readme), 0o644); err != nil {
		return nil, err
	}
	r := newRun(dir, d, s)
	for name, c := range clients {
		if err := r.Attach(name, c); err != nil {
			return nil, err
		}
	}
	if err := r.saveRun(); err != nil {
		return nil, err
	}
	return r, nil
}

func newRun(dir string, d *Dataset, s Settings) *Run {
	r := &Run{ID: filepath.Base(dir), Dir: dir, Dataset: d, Settings: s, clients: map[string]*llm.Client{},
		anns: map[string]map[string]Annotation{}, failures: map[string]map[string]string{}, reviews: map[string]*Review{},
		verdicts: map[string]Verdict{}, progress: map[string]*Progress{}, onDisk: map[string]map[string]bool{},
		reviewsOnDisk: map[string]*Review{}, fromLog: map[string]bool{}, calls: map[*pendingCall]bool{},
		replied: map[string]map[string]bool{}, own: map[string]Annotation{}, ownOnDisk: map[string]bool{}}
	r.inputHashes = copyHashes(d.Hashes)
	r.promptHash = sha([]byte(d.AnnotatorSystem()))
	r.curPrompt = r.promptHash
	r.scoringInputs = []string{}
	if d.GoldFile != "" && !d.annotationFiles[d.GoldFile] {
		r.scoringInputs = append(r.scoringInputs, d.GoldFile)
	}
	for _, p := range s.Annotators {
		r.anns[p.Name], r.failures[p.Name], r.onDisk[p.Name] = map[string]Annotation{}, map[string]string{}, map[string]bool{}
		r.replied[p.Name] = map[string]bool{}
		r.progress[p.Name] = &Progress{Name: p.Name, Role: "annotator", Total: len(s.Items)}
	}
	if s.Reviewer != nil {
		r.progress["review:"+s.Reviewer.Name] = &Progress{Name: s.Reviewer.Name, Role: "reviewer"}
	}
	if c, err := LoadCollection(d.WaltonYAML()); err == nil {
		r.coll = c
	}
	return r
}

// Open reads the run in dir (its run.json, annotations, reviews and
// verdicts); datasets finds its dataset by ID and folder ("" if built in).
func Open(dir string, datasets func(id, dir string) (*Dataset, error)) (*Run, error) {
	b, err := os.ReadFile(filepath.Join(dir, "run.json"))
	if err != nil {
		return nil, err
	}
	var f struct {
		Settings      Settings                     `json:"settings"`
		Inputs        map[string]string            `json:"inputs_sha256"`
		Prompt        string                       `json:"annotator_system_prompt_sha256"`
		Builds        []string                     `json:"builds"`
		ScoringInputs []string                     `json:"scoring_only_inputs"`
		Failures      map[string]map[string]string `json:"failures"`
	}
	if !json.Valid(b) {
		return nil, fmt.Errorf("run.json: invalid JSON")
	}
	decoder := json.NewDecoder(bytes.NewReader(b))
	decoder.UseNumber()
	if err := decoder.Decode(&f); err != nil {
		return nil, fmt.Errorf("run.json: %v", err)
	}
	d, err := datasets(f.Settings.Dataset, f.Settings.DatasetDir)
	if err != nil {
		return nil, fmt.Errorf("its dataset %s: %v", f.Settings.Dataset, err)
	}
	r := newRun(dir, d, f.Settings)
	if err := checkResultNames(f.Settings); err != nil {
		r.loadErrors = append(r.loadErrors, err.Error())
	}
	r.builds = f.Builds
	if f.ScoringInputs != nil {
		r.scoringInputs = append([]string{}, f.ScoringInputs...)
	}
	if len(f.Inputs) == 0 || f.Prompt == "" {
		// A run made before its inputs were pinned: readable, not continued.
		r.inputHashes, r.promptHash = nil, ""
	} else {
		r.inputHashes, r.promptHash = copyHashes(f.Inputs), f.Prompt
	}
	if err := r.checkInputs(); err != nil {
		r.drift = err.Error()
	}
	for name := range r.anns {
		if b, err := os.ReadFile(r.annotationsPath(name)); err == nil {
			if m, err := parseAnnotations(b); err == nil {
				r.anns[name] = m
				for id := range m {
					r.onDisk[name][id] = true
				}
			} else {
				r.loadErrors = append(r.loadErrors, "annotations/"+FileName(name)+".json: "+err.Error())
			}
		} else if !os.IsNotExist(err) {
			r.loadErrors = append(r.loadErrors, err.Error())
		}
		for id, e := range f.Failures[name] {
			if r.anns[name][id] == nil {
				r.failures[name][id] = e
			}
		}
	}
	// Reviews and verdicts are read as strictly as annotations: a review or
	// verdict that names no claim, or a second one for the same claim, makes
	// the run damaged instead of being dropped or silently replacing the
	// first. The person's verdicts are the human judgments a gold is made of.
	if s := f.Settings.Reviewer; s != nil {
		name := "review/model-" + FileName(s.Name) + ".json"
		if b, err := os.ReadFile(r.reviewPath(s.Name)); err == nil {
			var list []*Review
			err := checkedJSON(b, &list)
			if err == nil {
				err = canonicalEach(b, jsonFields(Review{}))
			}
			if err == nil {
				for i, rv := range list {
					switch {
					case rv == nil || strings.TrimSpace(rv.Item) == "":
						r.loadErrors = append(r.loadErrors, fmt.Sprintf("%s: review %d names no claim (invalid review entry)", name, i+1))
					case r.reviews[rv.Item] != nil:
						r.loadErrors = append(r.loadErrors, fmt.Sprintf("%s: two reviews of %s", name, rv.Item))
					default:
						r.reviews[rv.Item], r.reviewsOnDisk[rv.Item] = rv, rv
					}
				}
			} else {
				r.loadErrors = append(r.loadErrors, name+": "+err.Error())
			}
		} else if !os.IsNotExist(err) {
			r.loadErrors = append(r.loadErrors, err.Error())
		}
		// The reviewer's own readings, read as strictly as annotations.
		if b, err := os.ReadFile(r.ownPath(s.Name)); err == nil {
			if m, err := parseAnnotations(b); err == nil {
				for id, a := range m {
					r.own[id], r.ownOnDisk[id] = a, true
				}
			} else {
				r.loadErrors = append(r.loadErrors, "review/own-"+FileName(s.Name)+".json: "+err.Error())
			}
		} else if !os.IsNotExist(err) {
			r.loadErrors = append(r.loadErrors, err.Error())
		}
	}
	if b, err := os.ReadFile(filepath.Join(dir, "review", "human.json")); err == nil {
		var list []*Verdict
		err := checkedJSON(b, &list)
		if err == nil {
			err = canonicalEach(b, jsonFields(Verdict{}))
		}
		if err == nil {
			for i, v := range list {
				if v == nil || strings.TrimSpace(v.Item) == "" {
					r.loadErrors = append(r.loadErrors, fmt.Sprintf("review/human.json: verdict %d names no claim", i+1))
				} else if _, dup := r.verdicts[v.Item]; dup {
					r.loadErrors = append(r.loadErrors, fmt.Sprintf("review/human.json: two verdicts for %s", v.Item))
				} else {
					r.verdicts[v.Item] = *v
				}
			}
		} else {
			r.loadErrors = append(r.loadErrors, "review/human.json: "+err.Error())
		}
	} else if !os.IsNotExist(err) {
		r.loadErrors = append(r.loadErrors, err.Error())
	}
	r.refreshDrift()
	if r.drift == "" {
		// Not for a run that cannot be continued: what it could not write
		// could never be written.
		r.recoverFromLog() // a call log it cannot read damages the run (loadErrors)
		if len(r.loadErrors) == 0 {
			r.recoverOwnFromLog()
		}
	}
	if r.Settings.AnswerOnce {
		r.readReplied()
		// A claim left unfinished by a program that ended (its failure was
		// never written) is recorded now; run.json lacks it until the next
		// start writes it, as it writes what recoverFromLog took.
		if r.drift == "" && len(r.loadErrors) == 0 && r.markUnfinished() {
			r.runDirty = true
		}
	}
	r.recount()
	return r, nil
}

// Attach gives the run the client of an annotator or of its reviewer (they
// are not saved: a reopened run needs them again to continue).
func (r *Run) Attach(name string, c *llm.Client) error {
	r.mu.Lock()
	defer r.mu.Unlock()
	if c != nil {
		if name != c.Profile.Name {
			delete(r.clients, name)
			return fmt.Errorf("client %s cannot be attached as %s", c.Profile.Name, name)
		}
		if err := r.CheckProfile(c.Profile); err != nil {
			delete(r.clients, name)
			return err
		}
	}
	r.clients[name] = c
	return nil
}

func (r *Run) annotationsPath(name string) string {
	return filepath.Join(r.Dir, "annotations", FileName(name)+".json")
}

func (r *Run) reviewPath(name string) string {
	return filepath.Join(r.Dir, "review", "model-"+FileName(name)+".json")
}

// ownPath is the file of the reviewer's own readings (Settings.OwnReading).
func (r *Run) ownPath(name string) string {
	return filepath.Join(r.Dir, "review", "own-"+FileName(name)+".json")
}

// recount sets the progress counts from the annotations. Caller holds r.mu
// or owns r.
func (r *Run) recount() {
	for name, p := range r.progress {
		if p.Role == "annotator" {
			p.Done, p.Unsaved, p.Failed = 0, 0, 0
			for _, id := range r.Settings.Items {
				switch {
				case r.anns[name][id] != nil && r.onDisk[name][id]:
					p.Done++
				case r.anns[name][id] != nil:
					p.Unsaved++
				case r.failures[name][id] != "":
					p.Failed++
				}
			}
		} else {
			p.Done, p.Unsaved = 0, 0
			for id, rv := range r.reviews {
				if r.reviewsOnDisk[id] == rv {
					p.Done++
				} else {
					p.Unsaved++
				}
			}
		}
	}
}

// saveRun writes run.json. Caller holds r.mu or owns r.
// The identity it writes is always the pinned one, so saving a run whose
// inputs have drifted (a verdict recorded later) misrepresents nothing.
// It first writes the reviewer's own readings when their file lacks one
// (persistOwn): every way the run writes its records ends with run.json, so
// a flush after a failed write (flushAll, Flush) writes them too.
func (r *Run) saveRun() error {
	if r.Settings.Reviewer != nil && len(r.unsavedOwn()) > 0 {
		r.persistOwn() // a failure is the run's write failure (writeFailed)
	}
	if b := buildID(); len(r.builds) == 0 || r.builds[len(r.builds)-1] != b {
		r.builds = append(r.builds, b)
	}
	ps := r.progressList(false)
	b, err := json.MarshalIndent(map[string]any{"format": RunFormat, "id": r.ID, "settings": r.Settings,
		"dataset": r.Dataset, "inputs_sha256": r.inputHashes,
		"annotator_system_prompt_sha256": r.promptHash, "builds": r.builds, "scoring_only_inputs": r.scoringInputs,
		"progress": ps, "failures": r.failures, "saved": time.Now().UTC()}, "", " ")
	if err != nil {
		return err
	}
	return writeFile(filepath.Join(r.Dir, "run.json"), b)
}

// saveAnnotations writes an annotator's file, in the dataset's order.
// Caller holds r.mu.
func (r *Run) saveAnnotations(name string) error {
	var list []Annotation
	for _, id := range r.Dataset.IDs() {
		if a := r.anns[name][id]; a != nil {
			list = append(list, a)
		}
	}
	f := map[string]any{"annotator": name, "items": list}
	if r.format() == 2 {
		f["format"] = Format2
		if r.Dataset.Case != nil {
			f["case"] = r.Dataset.Case.ID // the record its actors, actions and contexts refer to
		}
	}
	b, err := json.MarshalIndent(f, "", " ")
	if err != nil {
		return err
	}
	return writeFile(r.annotationsPath(name), b)
}

// format is the annotation format the run was made in: 2, or 1 for a run
// that records none (made before the identity contract).
func (r *Run) format() int {
	if r.Settings.Format == Format2 {
		return 2
	}
	return 1
}

// check is the check of one annotator's annotation, in the run's format,
// its targets read in that annotator's own annotations. Caller holds r.mu.
func (r *Run) check(name string, a Annotation) []string {
	if r.coll == nil {
		return nil
	}
	return r.coll.CheckIn(a, r.Dataset, r.anns[name], r.format())
}

// disagrees is Disagrees for a claim's annotations, each annotator's
// targets read in its own annotations, and the aliases the case record lists
// read as their actions, as agreement reads them. Caller holds r.mu.
func (r *Run) disagrees(names []string, anns []Annotation) []string {
	cs := r.Dataset.Case
	sets := make([]map[string]Annotation, len(names))
	canon := make([]Annotation, len(anns))
	for i, n := range names {
		sets[i] = cs.CanonicalSet(r.anns[n], r.coll)
		canon[i] = cs.Canonical(anns[i], r.coll)
	}
	return Disagrees(canon, sets...)
}

// routed says why the reviewer reviews a claim whose passes are names'
// anns, read as disagrees reads them (docs/kialo-protocol.md, K25): the
// fields of Fields they differ on; "premises" when two differ in an
// instance's premises, each read as (role, formula, status, cite)
// (premisesOf); "narrative_form" when two give two narrative forms, or, in
// a run of format 2, when one gives a form (none included) and another none
// (R3.1); "findings" when Go's own record checks find something in any pass's
// record (check: R19 among them). Before revision 3 only the
// fields sent a claim, so a pass that made a premise "inferred" without its
// citation was never reviewed (the review of revision 2, D E2). Free text is
// not compared: that would send every claim (verifier D). Nothing: the
// passes agree, and the checks find nothing. Caller holds r.mu.
func (r *Run) routed(names []string, anns []Annotation) []string {
	out := r.disagrees(names, anns)
	cs := r.Dataset.Case
	ways := map[string]bool{}
	for _, a := range anns {
		ways[premisesOf(cs.Canonical(a, r.coll))] = true
	}
	if len(ways) > 1 {
		out = append(out, "premises")
	}
	// The narrative form (change 3), which converge.py votes on as its
	// seventh field and the reviewer decides as a field: two passes that give
	// two forms send the claim. In a run of format 2 a pass that gives none
	// differs from one that gives a form, "none" included (guidelines §6 item
	// 5: every item gives one), and sends it too (R3.1; the reviews of
	// revision 3, B's native control 3: one pass's form left out and the
	// other's "none" sent nothing; verifier V2). Passes that all give none,
	// format 1's and those made before change 3, send nothing; a run of format
	// 1 compares the forms given only, as before.
	forms := map[string]bool{}
	for _, a := range anns {
		f, _ := a["narrative_form"].(string)
		if f != "" || r.format() == 2 {
			forms[f] = true
		}
	}
	if len(forms) > 1 {
		out = append(out, "narrative_form")
	}
	for i, n := range names {
		if len(r.check(n, anns[i])) > 0 {
			out = append(out, "findings")
			break
		}
	}
	return out
}

// reviewTodo is the claims of items the reviewer would review now, in their
// order: annotated by enough annotators (toReview), not reviewed yet or
// reviewed with an error, and, with onlyRouted and more than one annotator,
// those routed to review (routed). Review asks these, and ReviewPrompts
// exports these, so the routes carry what the API's reviewer is asked (K28).
// In a run that shows the reviewer each claim's Kialo parents (D161), a claim
// reviewed against other records of its parents than the parents file given
// now shows is reviewed again, routed or not (reviewAgain).
// Caller holds r.mu.
func (r *Run) reviewTodo(items []string, onlyRouted bool) []string {
	var todo []string
	for _, id := range items {
		names, anns := r.annotationsOf(id)
		if len(names) < r.toReview() {
			continue
		}
		if rv := r.reviews[id]; rv != nil && rv.Error == "" {
			if r.reviewAgain(id, rv) {
				todo = append(todo, id)
			}
			continue
		}
		// With one annotator there is nothing to disagree with: the
		// reviewer checks every annotation.
		if onlyRouted && len(r.Settings.Annotators) > 1 && len(r.routed(names, anns)) == 0 {
			continue
		}
		todo = append(todo, id)
	}
	return todo
}

// UseParents gives the run the parents file its reviews show in this process
// (D161; wag-llm annotate and prompts --review --parents). Only a run made to
// show them (Settings.ShowParents) takes one, and each parent the file names
// must be a claim of the run's dataset.
func (r *Run) UseParents(p *Parents) error {
	if !r.Settings.ShowParents {
		return fmt.Errorf("the run was made without showing its reviewer each claim's Kialo parents (D161), and its review prompts show none: " +
			"a parents file does not apply to it (make a new run with --parents)")
	}
	var unknown []string
	for id := range p.Entries {
		if r.Dataset.Item(id) == nil {
			unknown = append(unknown, id)
		}
	}
	if len(unknown) > 0 {
		sort.Strings(unknown)
		return fmt.Errorf("%s names %s, not a claim of the dataset %s", p.Path, strings.Join(unknown, ", "), r.Dataset.ID)
	}
	r.mu.Lock()
	r.parents = p
	r.mu.Unlock()
	return nil
}

// reviewerSystem is the reviewer's system prompt as the run sends it, with
// the sentence on the parents' blocks in a run that shows them
// (Settings.ShowParents).
func (r *Run) reviewerSystem() string { return r.Dataset.ReviewerSystemShowing(r.Settings.ShowParents) }

// shownFor is what the review of the item shows of its Kialo parents: those
// the parents file names, in a run that shows them (D161); none otherwise.
// Caller holds r.mu.
func (r *Run) shownFor(it *Item) []ParentShown {
	if !r.Settings.ShowParents || r.parents == nil {
		return nil
	}
	shown, _ := r.parents.For(it)
	return shown
}

// reviewAgain says whether the claim's review was made against other records
// of its Kialo parents than the parents file given now shows (D161), as
// converge.py holds it to be reviewed again: the file gives a parent's record
// whose digest is not the one the review recorded (the record changed, or the
// parent shown not settled is settled now), or a parent the review did not
// show. A parent the file gives as not settled is no reason: the review would
// show less. A claim whose parents the file does not all name is not reviewed
// again. Caller holds r.mu.
func (r *Run) reviewAgain(id string, rv *Review) bool {
	if !r.Settings.ShowParents || r.parents == nil {
		return false
	}
	shown, missing := r.parents.For(r.Dataset.Item(id))
	if len(missing) > 0 {
		return false
	}
	var was map[string]string
	if rv.ParentsShown != nil {
		was = *rv.ParentsShown
	}
	for p, now := range shownDigests(shown) {
		if then, ok := was[p]; !ok || now != ParentHeld && now != then {
			return true
		}
	}
	return false
}

// parentsCover refuses, in a run that shows the reviewer each claim's Kialo
// parents (D161), to review the claims of todo without a parents file, or
// with one that does not name every Kialo parent of each: their prompts would
// not show what the run's reviewer is told they show. Caller holds r.mu.
func (r *Run) parentsCover(todo []string) error {
	if !r.Settings.ShowParents {
		return nil
	}
	if r.parents == nil {
		return fmt.Errorf("the run shows its reviewer the record of each Kialo parent of a claim it reviews (D161): give the parents file " +
			"of the claims to review (--parents; docs/kialo-routes/parents.py build)")
	}
	var lack []string
	for _, id := range todo {
		if _, missing := r.parents.For(r.Dataset.Item(id)); len(missing) > 0 {
			lack = append(lack, id+" ("+strings.Join(missing, ", ")+")")
		}
	}
	if len(lack) == 0 {
		return nil
	}
	more := ""
	if len(lack) > 10 {
		lack, more = lack[:10], fmt.Sprintf(" and %d more", len(lack)-10)
	}
	return fmt.Errorf("the parents file %s does not name every Kialo parent of the claims the review would ask: %s%s. Build it for these "+
		"claims (parents.py build --claims), or review only the claims it was built for (--only)", r.parents.Path, strings.Join(lack, "; "), more)
}

// logCall appends a call to calls.jsonl, with a review's letters, which say
// whose annotation each letter labels. A line that cannot be written is
// kept for the next start, and the run asks nothing new meanwhile.
func (r *Run) logCall(role, name, item string, attempt int, a llm.Attempt, letters map[string]string) {
	r.logLine(role, name, item, attempt, a, letters, false, nil)
}

// logReview logs a call for a review: the reviewer's line with its letters
// and, in a run that shows the claim's Kialo parents (D161), what it showed
// of each (Review.ParentsShown), which a review taken back from calls.jsonl
// keeps (recoverFromLog).
func (r *Run) logReview(name, item string, a llm.Attempt, letters map[string]string, shown *map[string]string) {
	r.logLine("reviewer", name, item, 1, a, letters, false, shown)
}

// logOwnCall logs a call for the reviewer's own reading of a claim: the
// reviewer's line (its progress and served models count it), marked
// "own_reading" and with no letters, so that no reader of the log takes it
// for a review, nor for an annotation by an annotator of the same name.
func (r *Run) logOwnCall(name, item string, attempt int, a llm.Attempt) {
	r.logLine("reviewer", name, item, attempt, a, nil, true, nil)
}

func (r *Run) logLine(role, name, item string, attempt int, a llm.Attempt, letters map[string]string, own bool, shown *map[string]string) {
	row := map[string]any{"format": "wag-annotation-call/1", "role": role, "name": name, "item": item, "attempt": attempt, "call": a}
	if letters != nil {
		row["letters"] = letters
	}
	if own {
		row["own_reading"] = true
	}
	if shown != nil {
		row["parents_shown"] = *shown
	}
	if a.Response != nil && !utf8.ValidString(a.Response.Text) {
		// JSON replaces the bytes that are not UTF-8; the reply as it came
		// is kept beside, so that what is read back is what the run read.
		row["reply_base64"] = base64.StdEncoding.EncodeToString([]byte(a.Response.Text))
	}
	line, err := json.Marshal(row)
	if err != nil {
		// Not with what a call holds; if it were, the line says so.
		bare := map[string]any{"format": "wag-annotation-call/1", "role": role, "name": name, "item": item, "attempt": attempt,
			"unrecorded": err.Error()}
		if own {
			bare["own_reading"] = true
		}
		line, _ = json.Marshal(bare)
	}
	r.mu.Lock()
	defer r.mu.Unlock()
	if role == "annotator" && a.Response != nil && r.replied[name] != nil {
		r.replied[name][item] = true // a reply, with an error beside it or not (AnswerOnce)
	}
	if p := r.progress[progressKey(role, name)]; p != nil {
		p.Calls++
		if a.Response != nil {
			if u := a.Response.Usage.InputTokens; u != nil {
				p.InputTokens += *u
			}
			if u := a.Response.Usage.OutputTokens; u != nil {
				p.OutputTokens += *u
			}
		}
	}
	r.pending = append(r.pending, line)
	r.flushCalls()
}

func progressKey(role, name string) string {
	if role == "reviewer" {
		return "review:" + name
	}
	return name
}

// Busy says what the run is doing ("" if nothing).
func (r *Run) Busy() string {
	r.mu.Lock()
	defer r.mu.Unlock()
	return r.busy
}

// begin marks the run busy with what, and returns the context to do it in;
// an error if it is busy already.
// sameHashes reports whether two sets of input hashes name the same inputs
// with the same hashes.
func sameHashes(a, b map[string]string) bool {
	if len(a) != len(b) {
		return false
	}
	for k, v := range a {
		if w, ok := b[k]; !ok || w != v {
			return false
		}
	}
	return true
}

func copyHashes(in map[string]string) map[string]string {
	out := map[string]string{}
	for k, v := range in {
		out[k] = v
	}
	return out
}

// Damaged reports whether saved result files could not be read when the run
// was opened. Such a run can be inspected but not written; a caller that
// keeps runs open should open it again once the files are repaired.
func (r *Run) Damaged() bool {
	r.mu.Lock()
	defer r.mu.Unlock()
	return len(r.loadErrors) > 0
}

// checkInputs compares the run's pinned identity with its inputs as they are
// now, leaving out the scoring-only inputs (a gold file no annotator is given).
func (r *Run) checkInputs() error {
	if len(r.loadErrors) > 0 {
		return fmt.Errorf("saved run data cannot be read (%s); inspect or recover those files before continuing", strings.Join(r.loadErrors, "; "))
	}
	for _, p := range r.profiles() {
		if p.Output == "schema" && len(p.Schema) == 0 {
			return fmt.Errorf("profile %s has no pinned schema contents; it can be read but not continued: create a new run", p.Name)
		}
	}
	if r.inputHashes == nil || r.promptHash == "" {
		return fmt.Errorf("the run was made before its inputs were pinned; it can be read but not continued: create a new run")
	}
	var changed []string
	scoring := map[string]bool{}
	for _, k := range r.scoringInputs {
		scoring[k] = true
	}
	if r.Dataset.GoldFile != "" {
		scoring[r.Dataset.GoldFile] = true
	}
	for _, k := range sortedUnion(r.inputHashes, r.Dataset.Hashes) {
		if scoring[k] && !r.Dataset.annotationFiles[k] {
			continue
		}
		if !r.Dataset.sameInput(k, r.inputHashes[k]) {
			changed = append(changed, k)
		}
	}
	if r.promptHash != r.curPrompt && !r.Dataset.samePrompt(r.promptHash) {
		changed = append(changed, "the annotator's system prompt")
	}
	if len(changed) > 0 {
		return fmt.Errorf("the run's inputs have changed since it was made (%s); it can be read but not continued: create a new run", strings.Join(changed, ", "))
	}
	return nil
}

func sortedUnion(a, b map[string]string) []string {
	seen := map[string]bool{}
	var out []string
	for _, m := range []map[string]string{a, b} {
		for k := range m {
			if !seen[k] {
				seen[k] = true
				out = append(out, k)
			}
		}
	}
	sort.Strings(out)
	return out
}

// InputDrift says why the run's inputs are no longer those it was made with,
// or "" if they are.
func (r *Run) InputDrift() string {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.refreshDrift()
	return r.drift
}

// refreshDrift requires r.mu or exclusive ownership of a newly opened run.
func (r *Run) refreshDrift() {
	r.drift = ""
	if err := r.checkInputs(); err != nil {
		r.drift = err.Error()
	}
}

func (r *Run) profiles() []llm.Profile {
	saved := append([]llm.Profile{}, r.Settings.Annotators...)
	if r.Settings.Reviewer != nil {
		saved = append(saved, *r.Settings.Reviewer)
	}
	return saved
}

// freezeProfile resolves the actual output schema and copies mutable values.
// Saved profiles intentionally exclude the API key, which is operational.
func freezeProfile(p llm.Profile) (llm.Profile, error) {
	if p.Output == "schema" && len(p.Schema) == 0 {
		b, err := os.ReadFile(p.SchemaFile)
		if err != nil {
			return p, fmt.Errorf("profile %s schema: %w", p.Name, err)
		}
		p.Schema = b
	}
	b, err := json.Marshal(p)
	if err != nil {
		return p, fmt.Errorf("profile %s: %w", p.Name, err)
	}
	var q llm.Profile
	decoder := json.NewDecoder(bytes.NewReader(b))
	decoder.UseNumber()
	if err := decoder.Decode(&q); err != nil {
		return p, err
	}
	return q, nil
}

// CheckProfile refuses a profile that would continue the run's annotator or
// reviewer of the same name with another provider, model, endpoint, prompt,
// schema or parameters. Timeouts, call spacing, retries and the key's source
// may change.
func (r *Run) CheckProfile(p llm.Profile) error {
	q, err := freezeProfile(p)
	if err != nil {
		return err
	}
	for _, s := range r.profiles() {
		if s.Name == p.Name && s.Output == "schema" && len(s.Schema) == 0 {
			return fmt.Errorf("profile %s has no saved schema contents: create a new run", p.Name)
		}
		if s.Name == p.Name && callerOf(s) != callerOf(q) {
			return fmt.Errorf("profile %s is not the one this run was made with (provider, model, endpoint, prompt, schema or parameters differ)%s: create a new run", p.Name, relayHint(s, q))
		}
	}
	return nil
}

// relayHint says, when a "command" profile (relay.py) changed only its
// command, that a relay profile names every replies file it will serve when
// the run is made: they need not exist until it is asked. The guides had the
// reviewer's relay profile made, or given its review file, only when the run
// was continued for the review, which the run refuses (the run-through of
// revision 3.1 by subagents, F18).
func relayHint(made, now llm.Profile) string {
	if made.Provider != "command" || now.Provider != "command" || slices.Equal(made.Command, now.Command) {
		return ""
	}
	m, n := made, now
	m.Command, n.Command = nil, nil
	if callerOf(m) != callerOf(n) {
		return ""
	}
	return "; only its command differs. A relay profile (relay.py) names, when the run is made, every replies file it " +
		"will serve, which need not exist until it is asked: the reviewer's names its own reading and its review " +
		"(docs/kialo-routes/README.md, step 3)"
}

func callerOf(p llm.Profile) string {
	b, _ := json.Marshal(struct {
		Provider, BaseURL, System, SchemaFile string
		Command                               []string
		Params                                llm.Params
	}{p.Provider, p.BaseURL, p.System, p.SchemaFile, p.Command, p.Params})
	return string(b)
}

// buildID names the WAG build that is running: its VCS revision, whether the
// tree was modified, and the Go version ("unknown" parts when not recorded).
func buildID() string {
	rev, mod, gov := "unknown", "", runtime.Version()
	if bi, ok := debug.ReadBuildInfo(); ok {
		for _, s := range bi.Settings {
			switch s.Key {
			case "vcs.revision":
				rev = s.Value
			case "vcs.modified":
				if s.Value == "true" {
					mod = "+modified"
				}
			}
		}
	}
	return rev + mod + " " + gov
}

func (r *Run) begin(ctx context.Context, what string) (context.Context, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.refreshDrift()
	if r.drift != "" {
		return nil, fmt.Errorf("%s", r.drift)
	}
	for _, p := range r.profiles() {
		if c := r.clients[p.Name]; c != nil {
			if c.Profile.Name != p.Name {
				return nil, fmt.Errorf("attached client identity differs for %s", p.Name)
			}
			if err := r.CheckProfile(c.Profile); err != nil {
				return nil, err
			}
		}
	}
	if r.busy != "" {
		return nil, fmt.Errorf("the run is %s already", r.busy)
	}
	if r.needsFlush() {
		if err := r.flushAll(); err != nil {
			return nil, fmt.Errorf("the run cannot write its records, so it asks the models nothing new: %v. "+
				"What it received is kept until they are written: free space or fix the folder, then start again", err)
		}
	}
	ctx, r.cancel = context.WithCancel(ctx)
	r.busy = what
	return ctx, nil
}

// end marks the run idle and writes run.json; it returns the error of a
// record that could not be written while the run was busy, or now.
func (r *Run) end() error {
	r.mu.Lock()
	defer r.mu.Unlock()
	if r.cancel != nil {
		r.cancel()
	}
	r.busy, r.cancel = "", nil
	for _, p := range r.progress {
		p.Running, p.Current = false, ""
	}
	r.recount()
	r.persistRun()
	return r.stoppedByWrite()
}

// finish ends what begin began: the report, then end. The error returned
// joins what stopped the work, the report's failure and a record that could
// not be written.
func (r *Run) finish(err *error) {
	if _, reportErr := r.Report(); reportErr != nil {
		*err = errors.Join(*err, fmt.Errorf("report.json: %w", reportErr))
	}
	if werr := r.end(); werr != nil {
		*err = errors.Join(*err, werr)
	}
}

// Stop stops what the run is doing, after the calls under way.
func (r *Run) Stop() {
	r.mu.Lock()
	defer r.mu.Unlock()
	if r.cancel != nil {
		r.cancel()
	}
}

// Annotate has every annotator annotate the given claims (all the run's
// claims if none), in the dataset's order, skipping those it has already
// annotated; the annotators work in parallel. It returns when they are
// done, or stopped. A claim that fails is recorded and asked again by the
// next call, unless the run was made with AnswerOnce and its model replied
// to it; an annotator whose key or model is refused stops.
func (r *Run) Annotate(ctx context.Context, items []string) (err error) {
	ctx, err = r.begin(ctx, "annotating")
	if err != nil {
		return err
	}
	defer r.finish(&err)
	if len(items) == 0 {
		items = r.Settings.Items
	}
	var wg sync.WaitGroup
	for _, p := range r.Settings.Annotators {
		r.mu.Lock()
		c := r.clients[p.Name]
		r.mu.Unlock()
		if c == nil {
			r.fail(p.Name, "", "no model client: connect its service in Models")
			continue
		}
		wg.Add(1)
		go func(name string, c *llm.Client) {
			defer wg.Done()
			r.annotateAll(ctx, name, c, items)
		}(p.Name, c)
	}
	wg.Wait()
	r.mu.Lock()
	if r.markUnfinished() { // stopped while a claim was under way: it is not asked again
		r.recount()
		r.persistRun()
	}
	r.mu.Unlock()
	return ctx.Err()
}

// badRepliesStop is how many claims in a row may have replies that cannot
// be used (a reply that is still not an annotation of the claim after it was
// sent back once, parseAnnotation; a review that cannot be read) before the
// annotator or the reviewer is stopped: more calls would most likely fail
// the same way, at a cost. A reply that can be used, or a call that fails
// otherwise, ends the row.
const badRepliesStop = 3

// badRepliesStopped says why an annotator or the reviewer was stopped.
func badRepliesStopped(last string) string {
	return fmt.Sprintf("stopped after %d claims in a row whose replies could not be used (the last: %s): more calls would most likely fail the same way. "+
		"Look at the replies in calls.jsonl; change the model, its settings or the prompt; then start again", badRepliesStop, last)
}

// failure says why a call failed, first in plain words if a quota is used
// up (the provider's own message is long, and says it last).
func failure(e *llm.Error, err error) string {
	if e != nil && e.Exhausted() {
		return fmt.Sprintf("quota used up: %s asks to wait %s before the next call, so this stopped; carry on after that. %v",
			e.Provider, e.RetryAfter.Round(time.Minute), err)
	}
	return err.Error()
}

// notFinished is the failure recorded for a claim of a run made with
// AnswerOnce that its model replied to but that is neither annotated nor
// failed: the run stopped (by hand, at a record it could not write, or with
// its program) before the claim was finished, during the repair of an
// unusable reply, say. The claim is not asked again.
const notFinished = "its model replied, but the run stopped before the claim was finished; " +
	"a run made with answer once does not ask it again: its calls are in calls.jsonl"

// answered says whether a run made with AnswerOnce has had the annotator's
// model reply to the claim, and so will not ask it again. Caller holds r.mu.
func (r *Run) answered(name, id string) bool {
	return r.Settings.AnswerOnce && r.replied[name][id]
}

// markUnfinished records as failed (notFinished) each claim of a run made
// with AnswerOnce that an annotator's model replied to and that is neither
// annotated nor failed, so that the run's progress, run.json and the report
// count it; it says whether it recorded one. Caller holds r.mu or owns r.
func (r *Run) markUnfinished() bool {
	marked := false
	for _, p := range r.Settings.Annotators {
		for _, id := range r.Settings.Items {
			if r.answered(p.Name, id) && r.anns[p.Name][id] == nil && r.failures[p.Name][id] == "" {
				r.failures[p.Name][id] = notFinished
				marked = true
			}
		}
	}
	return marked
}

func (r *Run) fail(name, item, msg string) {
	r.mu.Lock()
	defer r.mu.Unlock()
	if item != "" {
		r.failures[name][item] = msg
	}
	if p := r.progress[name]; p != nil {
		p.LastError = msg
	}
	r.recount()
	r.persistRun()
}

func (r *Run) annotateAll(ctx context.Context, name string, c *llm.Client, items []string) {
	order := r.Dataset.IDs()
	system := r.Dataset.AnnotatorSystem()
	r.mu.Lock()
	r.progress[name].Running = true
	r.mu.Unlock()
	bad := 0 // claims in a row whose replies could not be used
	for _, id := range items {
		if ctx.Err() != nil {
			return
		}
		r.mu.Lock()
		if r.writeErr != nil {
			r.mu.Unlock()
			return
		}
		done := r.anns[name][id] != nil
		before := map[string]Annotation{}
		var prior []string
		for _, x := range order {
			if r.Settings.IndependentFirstPass {
				break
			}
			if x == id {
				break
			}
			if a := r.anns[name][x]; a != nil {
				before[x], prior = a, append(prior, x)
			}
		}
		r.progress[name].Current = id
		answered := r.answered(name, id) // replied to already: not asked again
		r.mu.Unlock()
		if done || answered {
			continue
		}
		it := r.Dataset.Item(id)
		a, err := r.annotateOne(ctx, name, c, system, it, before, prior)
		if err != nil {
			if ctx.Err() != nil || r.hasWriteErr() {
				return // stopped: the claim is not failed, it is still to do
			}
			e, _ := err.(*llm.Error)
			r.fail(name, id, failure(e, err))
			if e != nil && !e.Retryable() && e.Kind != llm.KindBadReply {
				return // a refused key or model, or a quota used up, will not pass on the next claim
			}
			if e == nil || e.Kind != llm.KindBadReply {
				bad = 0 // a call that failed otherwise ends the row
				continue
			}
			if bad++; bad >= badRepliesStop {
				r.fail(name, "", badRepliesStopped(failure(e, err)))
				return
			}
			continue
		}
		bad = 0
		r.mu.Lock()
		r.anns[name][id] = a
		delete(r.failures[name], id)
		r.progress[name].LastError = ""
		r.persistAnnotations(name) // a failure stops the loop at its next claim
		r.recount()
		r.persistRun()
		r.mu.Unlock()
	}
}

// annotatorPrompt is the dataset's prompt for one claim, in the run's
// format: a format-2 run on a dataset without a case record says it has none.
func (r *Run) annotatorPrompt(it *Item, before map[string]Annotation, prior []string) string {
	p := r.Dataset.AnnotatorPrompt(it, before, prior)
	if r.format() == 2 && r.Dataset.Case == nil {
		p += noCaseRecord
	}
	return p
}

// annotateOne asks one annotator for one claim's annotation; a reply that
// is not an annotation of the claim is sent back once, with the reason.
func (r *Run) annotateOne(ctx context.Context, name string, c *llm.Client, system string, it *Item, before map[string]Annotation, prior []string) (Annotation, error) {
	return r.askAnnotation(ctx, c, system, r.annotatorPrompt(it, before, prior), it.ID,
		func(attempt int, a llm.Attempt) { r.logCall("annotator", name, it.ID, attempt, a, nil) })
}

// askAnnotation asks a model for the annotation of the claim id, with the
// system prompt and the prompt; a reply that is not an annotation of the
// claim is sent back once, with the reason. log records each attempt of
// each of the two calls.
func (r *Run) askAnnotation(ctx context.Context, c *llm.Client, system, prompt, id string, log func(attempt int, a llm.Attempt)) (Annotation, error) {
	msgs := []llm.Message{{Role: "user", Content: prompt}}
	for attempt := 1; attempt <= 2; attempt++ {
		resp, err := r.call(ctx, c, c.Request(system, msgs), func(a llm.Attempt) { log(attempt, a) })
		if err != nil {
			return nil, err
		}
		a, perr := r.parseReply(resp.Text, id)
		if perr == nil {
			return a, nil
		}
		if attempt == 2 {
			return nil, &llm.Error{Provider: c.Provider.Name(), Kind: llm.KindBadReply, Message: perr.Error()}
		}
		msgs = append(msgs, llm.Message{Role: "assistant", Content: resp.Text},
			llm.Message{Role: "user", Content: "That reply cannot be used: " + perr.Error() + ". Reply with the one JSON object for " + id + " only."})
	}
	return nil, nil
}

// ownRequest is what the reviewer is sent for its own reading of a claim
// (Settings.OwnReading): the annotator's system prompt and the claim's
// first-pass prompt, with no annotation of any claim, as an independent first
// pass of this run sends it (FirstPassPrompt). The package and Markdown routes
// give the reviewer `wag-llm prompts`' kit, and relay.py serves its reply to
// this request.
func (r *Run) ownRequest(it *Item) (system, prompt string) {
	return r.Dataset.AnnotatorSystem(), r.annotatorPrompt(it, map[string]Annotation{}, nil)
}

// ownProblem says why an annotation cannot be the reviewer's own reading of
// its claim ("" when it can): an empty instances list is no reading, and a
// reading Go's record checks find something in, read alone in the run's
// format, is refused as the checks refuse an annotator's record (R3.1; the
// reviews of revision 3: B E3 and its native control 1, where a reading of
// {"instances": []} was taken and the claim reviewed with it; A E4; verifier
// V2). Its targets are not looked up in the reviewer's other readings: it
// reads only the claims it reviews, each alone. readFirst, recoverOwnFromLog
// and ReadOwnReading take a reading only when it passes. It reads nothing the
// run's lock guards.
func (r *Run) ownProblem(a Annotation) string {
	if insts, _ := a["instances"].([]any); len(insts) == 0 {
		return "its instances list is empty: an empty reading is no reading"
	}
	if r.coll == nil {
		return ""
	}
	if p := r.coll.CheckIn(a, r.Dataset, nil, r.format()); len(p) > 0 {
		return "Go's record checks refuse it: " + strings.Join(p, "; ")
	}
	return ""
}

// ReadOwnReading reads a reply as the run's reviewer's own reading of the
// claim id, as readFirst takes one: an annotation of the claim
// (parseAnnotation) that ownProblem finds nothing in. `wag-llm prompts
// --review --own` exports a reading only where the run, continued, would
// take it.
func (r *Run) ReadOwnReading(id, reply string) (Annotation, error) {
	a, err := r.parseReply(reply, id)
	if err != nil {
		return nil, err
	}
	if why := r.ownProblem(a); why != "" {
		return nil, errors.New(why)
	}
	return a, nil
}

// ReviewerStopped is what Review returns when its reviewer was stopped
// before every claim was reviewed: a refused key or model, a quota or the
// budget used up, or replies that keep failing (badRepliesStop). What it made
// is kept, and the claims left are reviewed when the run is continued, as an
// annotator that stopped leaves its claims to the next start (wag-llm
// annotate then says why, as it does for an annotator, and goes on to the
// report). Err says why.
type ReviewerStopped struct{ Err error }

func (e *ReviewerStopped) Error() string { return e.Err.Error() }
func (e *ReviewerStopped) Unwrap() error { return e.Err }

// readFirst has the reviewer write its own reading of each claim of todo it
// has none of, in order, before it sees any pass (Settings.OwnReading): the
// first step of the review. A reading is written to review/own-NAME.json as
// it is made. A claim whose reading cannot be had (a call that fails, a reply
// that is not an annotation of it after it was sent back once, or, since
// R3.1, a reading that is empty or that Go's record checks refuse, ownProblem)
// gets a failed review that says so, and is not reviewed: Review then skips
// it, and the next review asks its reading again. Three claims in a row
// whose replies cannot be used stop the reviewer, as three such reviews do.
// It returns what stopped it: the context, a record that could not be
// written, or the reviewer (ReviewerStopped).
func (r *Run) readFirst(ctx context.Context, name string, c *llm.Client, todo []string, p *Progress) error {
	bad := 0 // claims in a row whose readings could not be used
	for _, id := range todo {
		if ctx.Err() != nil {
			return ctx.Err()
		}
		r.mu.Lock()
		if werr := r.stoppedByWrite(); werr != nil {
			r.mu.Unlock()
			return werr
		}
		have := r.own[id] != nil
		names, _ := r.annotationsOf(id)
		p.Current = id
		r.mu.Unlock()
		if have {
			continue
		}
		it := r.Dataset.Item(id)
		system, prompt := r.ownRequest(it)
		a, err := r.askAnnotation(ctx, c, system, prompt, id, func(attempt int, at llm.Attempt) { r.logOwnCall(name, id, attempt, at) })
		if ctx.Err() != nil {
			return ctx.Err()
		}
		if err != nil && r.hasWriteErr() {
			continue // stopped: the claim is still to read (the loop returns the error)
		}
		why := ""
		if err == nil {
			why = r.ownProblem(a)
		}
		if err != nil || why != "" {
			e, _ := err.(*llm.Error)
			msg := "the reviewer's own reading of the claim cannot be used, so it was not asked to review it: " + why
			if err != nil {
				msg = "the reviewer's own reading of the claim could not be made, so it was not asked to review it: " + failure(e, err)
			}
			rv := &Review{Item: id, Reviewer: name, Letters: map[string]string{}, Error: msg}
			for i, n := range names {
				rv.Letters[string(Letters[i])] = n
			}
			if why != "" || e != nil && e.Kind == llm.KindBadReply {
				bad++ // a reply that cannot be used
			} else {
				bad = 0 // a call that failed otherwise ends the row
			}
			r.mu.Lock()
			r.reviews[id], p.LastError = rv, rv.Error
			if bad >= badRepliesStop {
				p.LastError = badRepliesStopped(rv.Error)
			}
			r.persistReviews()
			r.recount()
			r.mu.Unlock()
			if e != nil && !e.Retryable() && e.Kind != llm.KindBadReply {
				return &ReviewerStopped{Err: err} // a refused key or model, or a quota used up, will not pass on the next claim
			}
			if bad >= badRepliesStop {
				return &ReviewerStopped{Err: fmt.Errorf("the reviewer %s was %s", name, badRepliesStopped(rv.Error))}
			}
			continue
		}
		bad = 0
		r.mu.Lock()
		r.own[id] = a
		p.LastError = ""
		r.persistOwn() // a failure stops the loop at its next claim
		r.mu.Unlock()
	}
	return nil
}

// saveOwn writes the reviewer's own readings, in the dataset's order and in
// the format of an annotator's file (saveAnnotations), under the reviewer's
// name. Caller holds r.mu.
func (r *Run) saveOwn() error {
	var list []Annotation
	for _, id := range r.Dataset.IDs() {
		if a := r.own[id]; a != nil {
			list = append(list, a)
		}
	}
	f := map[string]any{"reviewer": r.Settings.Reviewer.Name, "items": list}
	if r.format() == 2 {
		f["format"] = Format2
		if r.Dataset.Case != nil {
			f["case"] = r.Dataset.Case.ID
		}
	}
	b, err := json.MarshalIndent(f, "", " ")
	if err != nil {
		return err
	}
	return writeFile(r.ownPath(r.Settings.Reviewer.Name), b)
}

// persistOwn writes the reviewer's own readings and notes which the file
// holds; a write that fails is the run's write failure (writeFailed), and
// the readings it lacks are written by the next start, or Flush (saveRun).
// Caller holds r.mu.
func (r *Run) persistOwn() {
	if err := r.saveOwn(); err != nil {
		r.writeFailed("review/own-"+FileName(r.Settings.Reviewer.Name)+".json", err)
		return
	}
	held := map[string]bool{}
	for id := range r.own {
		held[id] = true
	}
	r.ownOnDisk = held
	// The file is in review/: its write synced the folder, and with it the
	// entry of human.json (as persistReviews notes).
	r.verdictSync = nil
}

// unsavedOwn lists, in the dataset's order, the claims whose own reading the
// run holds and review/own-NAME.json does not. Caller holds r.mu.
func (r *Run) unsavedOwn() []string {
	var out []string
	for _, id := range r.Dataset.IDs() {
		if r.own[id] != nil && !r.ownOnDisk[id] {
			out = append(out, id)
		}
	}
	return out
}

// recoverOwnFromLog takes from calls.jsonl the reviewer's own readings its
// file lacks (a write that failed, or a file lost), as recoverFromLog takes
// annotations and reviews: for each claim of the run with no reading, whether
// or not its review was done, the last reply to its own-reading request that
// reads as an annotation of it and that ownProblem finds nothing in. Before
// R3.1 it read the log only for a claim not yet reviewed, so a reading lost
// once every review was done was never recovered (the reviews of revision 3,
// B's native control 2: "own recovered=false pending=[]"; KNOWN-ISSUES 16;
// verifier V2). They are held as unsaved (runDirty), and the next start
// writes them instead of asking again. A line that cannot be read is
// skipped; a log that cannot be read through damages the run. Caller owns r.
func (r *Run) recoverOwnFromLog() {
	rp := r.Settings.Reviewer
	if rp == nil || !r.Settings.OwnReading {
		return
	}
	lacking := false
	for _, id := range r.Settings.Items {
		if r.own[id] == nil {
			lacking = true
			break
		}
	}
	if !lacking {
		return
	}
	f, err := os.Open(filepath.Join(r.Dir, "calls.jsonl"))
	if os.IsNotExist(err) {
		return
	}
	if err != nil {
		r.loadErrors = append(r.loadErrors, "calls.jsonl: "+err.Error())
		return
	}
	defer f.Close()
	inRun := map[string]bool{}
	for _, id := range r.Settings.Items {
		inRun[id] = true
	}
	got := map[string]Annotation{}
	sc := bufio.NewScanner(f)
	sc.Buffer(make([]byte, 0, 1<<20), 256<<20)
	for sc.Scan() {
		var row struct { // a call line, without the request (the long part)
			Role  string `json:"role"`
			Name  string `json:"name"`
			Item  string `json:"item"`
			Own   bool   `json:"own_reading"`
			Reply string `json:"reply_base64"`
			Call  struct {
				Error    json.RawMessage `json:"error"`
				Response *llm.Response   `json:"response"`
			} `json:"call"`
		}
		if json.Unmarshal(sc.Bytes(), &row) != nil || !row.Own || row.Role != "reviewer" || row.Name != rp.Name || !inRun[row.Item] ||
			row.Call.Response == nil || len(row.Call.Error) > 0 && string(row.Call.Error) != "null" {
			continue
		}
		if row.Reply != "" { // the reply as it came, not as JSON could hold it
			b, err := base64.StdEncoding.DecodeString(row.Reply)
			if err != nil {
				continue
			}
			row.Call.Response.Text = string(b)
		}
		if a, err := r.parseReply(row.Call.Response.Text, row.Item); err == nil && r.ownProblem(a) == "" {
			got[row.Item] = a
		}
	}
	if err := sc.Err(); err != nil {
		r.loadErrors = append(r.loadErrors, "calls.jsonl: "+err.Error())
		return
	}
	for id, a := range got {
		if r.own[id] == nil {
			r.own[id] = a
			r.fromLog["own\x00"+id] = true
			r.runDirty = true // saveRun writes it
		}
	}
}

// Review has the reviewer review the annotations of the given claims (all
// the run's if none) that at least two annotators annotated; with
// onlyDisagreements, only those routed to review: whose annotations differ
// on a field or in their premises, or that Go's checks find something in
// (routed). It skips claims it has reviewed. In a run whose reviewer reads
// first (Settings.OwnReading) it goes in two steps: the reviewer's own
// reading of every one of those claims it has none of (readFirst), then each
// review, whose prompt shows that reading before the passes. In a run that
// shows the reviewer each claim's Kialo parents (Settings.ShowParents; D161)
// it needs the parents file (UseParents), which must name every Kialo parent
// of each claim it would ask, and it reviews again a claim reviewed against
// other parents' records than the file shows now (reviewAgain). A reviewer
// that was stopped is ReviewerStopped.
func (r *Run) Review(ctx context.Context, items []string, onlyDisagreements bool) (err error) {
	rp := r.Settings.Reviewer
	if rp == nil {
		return fmt.Errorf("the run has no reviewer")
	}
	r.mu.Lock()
	c := r.clients[rp.Name]
	r.mu.Unlock()
	if c == nil {
		return fmt.Errorf("no model client for the reviewer %s: connect its service in Models", rp.Name)
	}
	if r.Settings.ShowParents {
		// D161: every claim the review would ask is shown each of its Kialo
		// parents, or the review asks nothing.
		list := items
		if len(list) == 0 {
			list = r.Settings.Items
		}
		r.mu.Lock()
		perr := r.parentsCover(r.reviewTodo(list, onlyDisagreements))
		r.mu.Unlock()
		if perr != nil {
			return perr
		}
	}
	ctx, err = r.begin(ctx, "reviewing")
	if err != nil {
		return err
	}
	defer r.finish(&err)
	if len(items) == 0 {
		items = r.Settings.Items
	}
	key := "review:" + rp.Name
	system := r.reviewerSystem()
	r.mu.Lock()
	todo := r.reviewTodo(items, onlyDisagreements)
	p := r.progress[key]
	p.Total, p.Running = len(r.reviews)+len(todo), true
	r.mu.Unlock()
	// The first step (OwnReading): the reviewer's own reading of every claim
	// it will review, before it sees any pass.
	if r.Settings.OwnReading {
		if err := r.readFirst(ctx, rp.Name, c, todo, p); err != nil {
			return err
		}
	}
	bad := 0 // claims in a row whose reviews could not be read
	for _, id := range todo {
		if ctx.Err() != nil {
			return ctx.Err()
		}
		r.mu.Lock()
		if werr := r.stoppedByWrite(); werr != nil {
			r.mu.Unlock()
			return werr
		}
		names, _ := r.annotationsOf(id)
		anns := map[string]Annotation{}
		for _, n := range names {
			anns[n] = r.anns[n][id]
		}
		own := r.own[id]
		shown := r.shownFor(r.Dataset.Item(id))
		p.Current = id
		r.mu.Unlock()
		if r.Settings.OwnReading && own == nil {
			continue // its reading could not be made: readFirst recorded its review as failed
		}
		if !r.Settings.OwnReading {
			own = nil // a reviewer that does not read first is shown none
		}
		rv, err := r.reviewOne(ctx, rp.Name, c, system, r.Dataset.Item(id), names, anns, own, shown)
		if ctx.Err() != nil {
			return ctx.Err()
		}
		if err != nil && r.hasWriteErr() {
			continue // stopped: the claim is still to review (the loop returns the error)
		}
		e, _ := err.(*llm.Error)
		if err != nil {
			rv.Error = failure(e, err)
		}
		// A reply that cannot be read is a failed review (err is nil).
		if err == nil && rv.Error != "" {
			bad++
		} else {
			bad = 0
		}
		r.mu.Lock()
		r.reviews[id] = rv
		if rv.Error != "" {
			p.LastError = rv.Error
		} else {
			p.LastError = "" // as an annotator's: a review made ends what the last failure said
		}
		if bad >= badRepliesStop {
			p.LastError = badRepliesStopped(rv.Error)
		}
		r.persistReviews()
		r.recount()
		r.mu.Unlock()
		if e != nil && !e.Retryable() {
			return &ReviewerStopped{Err: err} // a refused key or model, or a quota used up, will not pass on the next claim
		}
		if bad >= badRepliesStop {
			return &ReviewerStopped{Err: fmt.Errorf("the reviewer %s was %s", rp.Name, badRepliesStopped(rv.Error))}
		}
	}
	return nil
}

// annotationsOf returns the names of the annotators who annotated the claim,
// in a rotating order (so that no annotator is always A), and their
// annotations in that order. Caller holds r.mu.
func (r *Run) annotationsOf(id string) ([]string, []Annotation) {
	var names []string
	for _, p := range r.Settings.Annotators {
		if r.anns[p.Name][id] != nil {
			names = append(names, p.Name)
		}
	}
	if len(names) > len(Letters) {
		names = names[:len(Letters)]
	}
	if n := len(names); n > 1 {
		h := fnv.New32a()
		h.Write([]byte(id))
		k := int(h.Sum32() % uint32(n))
		names = append(append([]string{}, names[k:]...), names[:k]...)
	}
	var anns []Annotation
	for _, n := range names {
		anns = append(anns, r.anns[n][id])
	}
	return names, anns
}

// reviewOne asks the reviewer about one claim, showing it its own reading of
// the claim first when it has one (own; Settings.OwnReading), and before it
// the claim's Kialo parents in a run that shows them (shown; D161), which the
// review records (ParentsShown). A reply it cannot read is recorded in the
// review's Error; the error returned is the call's.
func (r *Run) reviewOne(ctx context.Context, name string, c *llm.Client, system string, it *Item, names []string, anns map[string]Annotation, own Annotation, shown []ParentShown) (*Review, error) {
	rv := &Review{Item: it.ID, Reviewer: name, Letters: map[string]string{}}
	for i, n := range names {
		rv.Letters[string(Letters[i])] = n
	}
	if r.Settings.ShowParents {
		m := shownDigests(shown)
		rv.ParentsShown = &m
	}
	resp, err := r.call(ctx, c, c.Request(system, []llm.Message{{Role: "user", Content: r.Dataset.ReviewerPromptShowing(it, names, anns, own, shown)}}),
		func(a llm.Attempt) { r.logReview(name, it.ID, a, rv.Letters, rv.ParentsShown) })
	if err != nil {
		rv.Error = err.Error()
		return rv, err
	}
	if err := readReview(rv, resp.Text); err != nil {
		rv.Error, rv.Raw = err.Error(), resp.Text
	} else {
		thesisTarget(rv.Adjudicated, r.Dataset.thesisID())
	}
	return rv, nil
}

// readReview fills a review from the reviewer's reply.
func readReview(rv *Review, text string) error {
	obj, err := jsonObject(text)
	if err != nil {
		return fmt.Errorf("the review cannot be read: %v", err)
	}
	var parsed struct {
		Item        json.RawMessage            `json:"kialo_claim_id"`
		Fields      map[string]json.RawMessage `json:"fields"`
		Adjudicated Annotation                 `json:"adjudicated"`
		Confidence  float64                    `json:"confidence"`
		NeedsHuman  bool                       `json:"needs_human"`
		Notes       string                     `json:"notes"`
	}
	b, _ := json.Marshal(obj)
	if err := canonicalNames(b, jsonFields(parsed)); err != nil {
		return fmt.Errorf("the review cannot be read: %v", err)
	}
	if err := json.Unmarshal(b, &parsed); err != nil {
		return fmt.Errorf("the review cannot be read: %v", err)
	}
	// Older useful reviews omit the ID and some fields. Preserve that format,
	// but never relabel an explicitly different claim as this one.
	if len(parsed.Item) > 0 {
		var id string
		if err := json.Unmarshal(parsed.Item, &id); err != nil || id != rv.Item {
			return fmt.Errorf("the review's kialo_claim_id must be %q", rv.Item)
		}
	}
	if len(parsed.Fields) == 0 && parsed.Adjudicated == nil {
		return fmt.Errorf("the review has neither field decisions nor an adjudicated annotation")
	}
	if parsed.Confidence < 0 || parsed.Confidence > 1 {
		return fmt.Errorf("the review's confidence must be between 0 and 1")
	}
	fields := map[string]FieldChoice{}
	for field, raw := range parsed.Fields {
		if strings.TrimSpace(field) == "" {
			return fmt.Errorf("the review has an unnamed field decision")
		}
		if err := canonicalNames(raw, jsonFields(FieldChoice{})); err != nil {
			return fmt.Errorf("the review's %s decision: %v", field, err)
		}
		var ch FieldChoice
		if err := json.Unmarshal(raw, &ch); err != nil {
			return fmt.Errorf("the review's %s decision: %v", field, err)
		}
		choice := strings.ToUpper(strings.TrimSpace(ch.Choice))
		ch.Annotator = rv.Letters[choice]
		if choice != "NONE" && ch.Annotator == "" {
			return fmt.Errorf("the review's %s choice %q names no offered annotation", field, ch.Choice)
		}
		fields[field] = ch
	}
	if parsed.Adjudicated != nil {
		if value, present := parsed.Adjudicated["kialo_claim_id"]; present {
			if id, ok := value.(string); !ok || id != rv.Item {
				return fmt.Errorf("the adjudicated annotation's kialo_claim_id must be %q", rv.Item)
			}
		}
		a, _ := json.Marshal(parsed.Adjudicated)
		if _, err := parseAnnotation(string(a), rv.Item); err != nil {
			return fmt.Errorf("the adjudicated annotation cannot be read: %v", err)
		}
		parsed.Adjudicated["kialo_claim_id"] = rv.Item
	}
	rv.Fields, rv.Adjudicated, rv.Confidence, rv.NeedsHuman, rv.Notes = fields, parsed.Adjudicated, parsed.Confidence, parsed.NeedsHuman, parsed.Notes
	return nil
}

// toReview is how many annotations a claim needs to be reviewed: two to
// compare, or the one of a run with one annotator, to check.
func (r *Run) toReview() int {
	if len(r.Settings.Annotators) == 1 {
		return 1
	}
	return 2
}

// saveReviews writes the reviewer's file. Caller holds r.mu.
func (r *Run) saveReviews() error {
	var list []*Review
	for _, id := range r.Dataset.IDs() {
		if rv := r.reviews[id]; rv != nil {
			list = append(list, rv)
		}
	}
	b, err := json.MarshalIndent(list, "", " ")
	if err != nil {
		return err
	}
	return writeFile(r.reviewPath(r.Settings.Reviewer.Name), b)
}

// ErrStalePage refuses a verdict given on a page that shows other data than
// the run has now (docs/d086-first-gold.md §5).
var ErrStalePage = errors.New("the page shows other data than this run has now (the program was restarted on another build?): reload the claim and give the verdict again")

// SetVerdict records a person's verdict on a claim. v.InputsSHA256, when the
// client sends it, is the input hashes of the page the verdict was given on
// (ItemView.InputsSHA256): a verdict whose page showed other data than the
// run has now is refused (ErrStalePage), and nothing is saved. The verdict
// then records the run's own hashes, as it always has.
func (r *Run) SetVerdict(v Verdict) error {
	if r.Dataset.Item(v.Item) == nil {
		return fmt.Errorf("no claim %s", v.Item)
	}
	ok := map[string]bool{"reviewer": true, "gold": true, "none": true, "unsure": true, "": true}
	for _, p := range r.Settings.Annotators {
		ok[p.Name] = true
	}
	if !ok[v.Choice] {
		return fmt.Errorf("unknown choice %q", v.Choice)
	}
	if v.At.IsZero() {
		v.At = time.Now().UTC()
	}
	r.mu.Lock()
	defer r.mu.Unlock()
	if len(r.loadErrors) > 0 {
		return fmt.Errorf("saved run data is unreadable; recover it before writing verdicts")
	}
	if v.InputsSHA256 != nil && !sameHashes(v.InputsSHA256, r.Dataset.Hashes) {
		return ErrStalePage
	}
	r.refreshDrift()
	v.InputsSHA256, v.InputDrift, v.AssessmentBuild = copyHashes(r.Dataset.Hashes), r.drift, buildID()
	prev, had := r.verdicts[v.Item]
	if v.Choice == "" && v.Note == "" {
		delete(r.verdicts, v.Item)
	} else {
		r.verdicts[v.Item] = v
	}
	// A verdict that is not written is not kept: the run holds what its
	// file holds, and the person is told to give it again.
	undo := func(err error) error {
		if had {
			r.verdicts[v.Item] = prev
		} else {
			delete(r.verdicts, v.Item)
		}
		return fmt.Errorf("the verdict is not saved: %v", err)
	}
	var list []Verdict
	for _, id := range r.Dataset.IDs() {
		if x, ok := r.verdicts[id]; ok {
			list = append(list, x)
		}
	}
	b, err := json.MarshalIndent(list, "", " ")
	if err != nil {
		return undo(err)
	}
	if err := writeFile(filepath.Join(r.Dir, "review", "human.json"), b); err != nil {
		// The file holds the verdict once only its folder's sync failed: it
		// is kept, as the file and a reopened run keep it, and said to be
		// not yet durable until a later sync of the folder succeeds.
		var fe *fsutil.FolderError
		if errors.As(err, &fe) {
			r.verdictSync = err
			return &NotDurableError{Err: err}
		}
		return undo(err)
	}
	r.verdictSync = nil
	return nil
}

// NotDurableError is a verdict that is in review/human.json, and kept, but
// whose folder could not be synced after the file was written: it may not
// survive a power loss until a later sync of the folder succeeds (the next
// verdict, or Flush). Status says so until then (VerdictsNotSynced).
type NotDurableError struct{ Err error }

func (e *NotDurableError) Error() string {
	return "the verdict is saved in review/human.json, but it may not survive a power loss yet: " + e.Err.Error() +
		"; the folder is synced again with the next verdict, or when the run's records are written"
}

func (e *NotDurableError) Unwrap() error { return e.Err }

// Status is a run at a glance.
type Status struct {
	ID         string      `json:"id"`
	Dir        string      `json:"dir"`
	Dataset    *Dataset    `json:"dataset"`
	Settings   Settings    `json:"settings"`
	Busy       string      `json:"busy,omitempty"`
	Progress   []*Progress `json:"progress"`
	Reviewed   int         `json:"reviewed"`
	Verdicts   int         `json:"verdicts"`
	Missing    []string    `json:"missing_clients,omitempty"` // annotators or reviewer without a client
	NextItem   string      `json:"next_item,omitempty"`       // the first claim an annotator has still to be asked (not annotated; in an AnswerOnce run, not replied to either)
	Files      []string    `json:"files"`
	Disagreed  int         `json:"disagreed"` // claims whose annotations differ on a field
	Annotated2 int         `json:"annotated_by_two"`
	Reviewable int         `json:"reviewable"` // claims with enough annotations to review (Run.Review)
	// InputDrift says why the run can be read but not continued ("" if it can be).
	InputDrift string `json:"input_drift,omitempty"`
	// WriteError is a record the run could not write: it asks the models
	// nothing new until its next start has written what the files lack
	// (Unsaved), which can also be what a reopened run took from calls.jsonl.
	WriteError string   `json:"write_error,omitempty"`
	Unsaved    []string `json:"unsaved,omitempty"`
	// VerdictsNotSynced says why review/human.json, which holds the
	// person's verdicts, may not survive a power loss yet: its folder could
	// not be synced after it was written. The verdicts are kept; Flush, or
	// the next verdict, syncs the folder again.
	VerdictsNotSynced string `json:"verdicts_not_synced,omitempty"`
}

// progressList lists the annotators' progress in their order, then the
// reviewer's (copies, if copy). Caller holds r.mu.
func (r *Run) progressList(copy bool) []*Progress {
	keys := []string{}
	for _, p := range r.Settings.Annotators {
		keys = append(keys, p.Name)
	}
	if rp := r.Settings.Reviewer; rp != nil {
		keys = append(keys, "review:"+rp.Name)
	}
	var out []*Progress
	for _, k := range keys {
		if p := r.progress[k]; p != nil {
			if copy {
				x := *p
				p = &x
			}
			out = append(out, p)
		}
	}
	return out
}

// Status returns the run's status.
func (r *Run) Status() Status {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.refreshDrift()
	s := Status{ID: r.ID, Dir: r.Dir, Dataset: r.Dataset, Settings: r.Settings, Busy: r.busy, Reviewed: len(r.reviews), Verdicts: len(r.verdicts), InputDrift: r.drift,
		Unsaved: r.unsaved()}
	if rp := r.Settings.Reviewer; rp != nil {
		if ids := r.unsavedOwn(); len(ids) > 0 {
			for i, id := range ids {
				if r.fromLog["own\x00"+id] {
					ids[i] += " (taken from calls.jsonl)"
				}
			}
			s.Unsaved = append(s.Unsaved, fmt.Sprintf("own readings of %s: %s", rp.Name, strings.Join(ids, ", ")))
		}
	}
	if r.writeErr != nil {
		s.WriteError = r.writeErr.Error()
	}
	if r.verdictSync != nil {
		s.VerdictsNotSynced = r.verdictSync.Error()
	}
	s.Progress = r.progressList(true)
	for _, p := range r.Settings.Annotators {
		if r.clients[p.Name] == nil {
			s.Missing = append(s.Missing, p.Name)
		}
	}
	if rp := r.Settings.Reviewer; rp != nil && r.clients[rp.Name] == nil {
		s.Missing = append(s.Missing, rp.Name)
	}
	for _, id := range r.Settings.Items {
		left := false // an annotator has still to be asked the claim
		for _, p := range r.Settings.Annotators {
			if r.anns[p.Name][id] == nil && !r.answered(p.Name, id) {
				left = true
			}
		}
		if left && s.NextItem == "" {
			s.NextItem = id
		}
		names, anns := r.annotationsOf(id)
		if len(names) >= 2 {
			s.Annotated2++
			if len(r.disagrees(names, anns)) > 0 {
				s.Disagreed++
			}
		}
		if len(names) >= r.toReview() {
			s.Reviewable++
		}
	}
	s.Files = r.files()
	return s
}

// files lists the run's files, relative to its folder. Caller holds r.mu.
func (r *Run) files() []string {
	var out []string
	_ = filepath.Walk(r.Dir, func(p string, info os.FileInfo, err error) error {
		if err == nil && !info.IsDir() && !strings.HasSuffix(p, ".tmp") {
			rel, _ := filepath.Rel(r.Dir, p)
			out = append(out, filepath.ToSlash(rel))
		}
		return nil
	})
	sort.Strings(out)
	return out
}

// ItemView is one claim with everything about it: its annotations, their
// problems, the review, the verdict, the gold.
type ItemView struct {
	ID          string                `json:"id"`
	Item        json.RawMessage       `json:"item"`
	Annotations map[string]Annotation `json:"annotations"`
	Problems    map[string][]string   `json:"problems"`
	Failures    map[string]string     `json:"failures,omitempty"`
	Disagree    []string              `json:"disagree"`
	Gold        Annotation            `json:"gold,omitempty"`
	Review      *Review               `json:"review,omitempty"`
	// OwnReading is the reviewer's own reading of the claim, written before
	// it saw the annotations (Settings.OwnReading), when it has one.
	OwnReading Annotation `json:"own_reading,omitempty"`
	Verdict    *Verdict   `json:"verdict,omitempty"`
	// Compared and GoldCompared are the values compared, field by field
	// (FieldOf): each annotator's, and the gold's. Some are derived, as
	// re_parented is, rather than the annotation's own field.
	Compared     map[string]map[string]string `json:"compared"`
	GoldCompared map[string]string            `json:"gold_compared,omitempty"`
	// InputsSHA256 is the hashes of the inputs this view shows: the client
	// sends them back with a verdict, which SetVerdict refuses when the run
	// has other data by then.
	InputsSHA256 map[string]string `json:"inputs_sha256,omitempty"`
}

// compared returns an annotation's values of the fields compared, its
// targets read in set, the annotator's own annotations.
func compared(a Annotation, set map[string]Annotation) map[string]string {
	out := map[string]string{}
	for _, f := range Fields {
		out[f] = FieldIn(a, f, set)
	}
	return out
}

// Item returns the view of a claim.
func (r *Run) Item(id string) (*ItemView, error) {
	it := r.Dataset.Item(id)
	if it == nil {
		return nil, fmt.Errorf("no claim %s", id)
	}
	r.mu.Lock()
	defer r.mu.Unlock()
	v := &ItemView{ID: id, Item: it.Raw, Annotations: map[string]Annotation{}, Problems: map[string][]string{}, Failures: map[string]string{},
		Gold: r.Dataset.Gold[id], Review: r.reviews[id], OwnReading: r.own[id], Compared: map[string]map[string]string{}, InputsSHA256: copyHashes(r.Dataset.Hashes)}
	if v.Gold != nil {
		v.GoldCompared = compared(v.Gold, r.Dataset.Gold)
	}
	var anns []Annotation
	var names []string
	for _, p := range r.Settings.Annotators {
		if a := r.anns[p.Name][id]; a != nil {
			v.Annotations[p.Name] = a
			v.Compared[p.Name] = compared(a, r.anns[p.Name])
			anns, names = append(anns, a), append(names, p.Name)
			if r.coll != nil {
				v.Problems[p.Name] = r.check(p.Name, a)
			}
		} else if e := r.failures[p.Name][id]; e != "" {
			v.Failures[p.Name] = e
		}
	}
	v.Disagree = r.disagrees(names, anns)
	if x, ok := r.verdicts[id]; ok {
		v.Verdict = &x
	}
	return v, nil
}
