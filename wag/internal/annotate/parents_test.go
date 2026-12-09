package annotate

import (
	"bufio"
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"reflect"
	"slices"
	"strings"
	"testing"

	"github.com/yourorg/wag/internal/llm"
)

// D161: the review in the tree's order. A run made to show them
// (Settings.ShowParents) shows its reviewer each claim's Kialo parents from a
// parents file, records what it showed, and reviews again a claim whose
// parents' records changed; a run made without them sends what it sent before.

// d161CanonicalInput and d161CanonicalWant are a value and its canonical JSON as
// docs/kialo-routes/converge.py's canonical writes it: json.dumps(json.loads(
// d161CanonicalInput), sort_keys=True, ensure_ascii=False, separators=(',', ':')),
// computed by Python 3, with d161CanonicalDigest the sha256 of its UTF-8.
const d161CanonicalInput = "{\"kialo_claim_id\": \"1.2\", \"numbers\": [1, 1.0, 0.85, 1e-05, 1E16, 1e15, 0.0001, -0.0, -0, 123456789.125, 2.5e-7, 100, 1.5e300, 0.1, 3.0e2, 1.10, 1e22, 12345678901234567890], \"text\": \"quote \\\" backslash \\\\ tab \\t nl \\n cr \\r bs \\b ff \\f nul \\u0000 us \\u001f del \\u007f lt < gt > amp & ls \u2028 ps \u2029 \u00e9 \u6f22 \U0001f600\", \"nested\": {\"z\": null, \"y\": true, \"x\": false, \"\u00e9\": 1, \"e\": 2, \"\": 3, \"B\": [], \"a\": {}}}"

const d161CanonicalWant = "{\"kialo_claim_id\":\"1.2\",\"nested\":{\"\":3,\"B\":[],\"a\":{},\"e\":2,\"x\":false,\"y\":true,\"z\":null,\"\u00e9\":1},\"numbers\":[1,1.0,0.85,1e-05,1e+16,1000000000000000.0,0.0001,-0.0,0,123456789.125,2.5e-07,100,1.5e+300,0.1,300.0,1.1,1e+22,12345678901234567890],\"text\":\"quote \\\" backslash \\\\ tab \\t nl \\n cr \\r bs \\b ff \\f nul \\u0000 us \\u001f del \u007f lt < gt > amp & ls \u2028 ps \u2029 \u00e9 \u6f22 \U0001f600\"}"

const d161CanonicalDigest = "7a6f8d960f9f50cae77bd0b49660ecfc2d587ef5f5e89bcbd2dc6450836c6df4"

func d161Decode(t *testing.T, b []byte) Annotation {
	t.Helper()
	d := json.NewDecoder(bytes.NewReader(b))
	d.UseNumber()
	var a Annotation
	if err := d.Decode(&a); err != nil {
		t.Fatal(err)
	}
	return a
}

// The canonical JSON is defined once for Go and Python: Go's is converge.py's,
// on a vector of escapes, non-ASCII text, sorted members and Python's float
// repr, and on every record of gold v1, whose digests python3 computes with
// converge.py's own canonical.
func TestCanonicalJSONIsConvergePys(t *testing.T) {
	v := d161Decode(t, []byte(d161CanonicalInput))
	got, err := CanonicalJSON(v)
	if err != nil {
		t.Fatal(err)
	}
	if string(got) != d161CanonicalWant {
		t.Fatalf("canonical JSON:\n got %q\nwant %q", got, d161CanonicalWant)
	}
	if d, _ := RecordDigest(v); d != d161CanonicalDigest {
		t.Fatalf("digest %s, want %s", d, d161CanonicalDigest)
	}
	py, err := exec.LookPath("python3")
	if err != nil {
		t.Skip("no python3")
	}
	gold, err := filepath.Abs("../../../docs/kialo-batch2/gold.json")
	if err != nil {
		t.Fatal(err)
	}
	conv, err := filepath.Abs("../../../docs/kialo-routes/converge.py")
	if err != nil {
		t.Fatal(err)
	}
	const digests = `import hashlib, importlib.util, json, sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("converge", sys.argv[1])
cv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cv)
items = json.load(open(sys.argv[2], encoding="utf-8"))["items"]
print(json.dumps({r["kialo_claim_id"]: hashlib.sha256(cv.canonical(r).encode("utf-8")).hexdigest() for r in items}))`
	out, err := exec.Command(py, "-I", "-B", "-c", digests, conv, gold).Output()
	if err != nil {
		t.Fatalf("%v: %s", err, out)
	}
	var want map[string]string
	if err := json.Unmarshal(out, &want); err != nil {
		t.Fatal(err)
	}
	b, err := os.ReadFile(gold)
	if err != nil {
		t.Fatal(err)
	}
	var file struct {
		Items []json.RawMessage `json:"items"`
	}
	if err := json.Unmarshal(b, &file); err != nil {
		t.Fatal(err)
	}
	if len(file.Items) == 0 || len(file.Items) != len(want) {
		t.Fatalf("%d records, %d digests", len(file.Items), len(want))
	}
	for _, raw := range file.Items {
		rec := d161Decode(t, raw)
		id, _ := rec["kialo_claim_id"].(string)
		if d, err := RecordDigest(rec); err != nil || d != want[id] {
			t.Errorf("%s: Go's digest %s (%v), converge.py's %s", id, d, err, want[id])
		}
	}
}

// parentsFile writes a parents file of the entries in dir.
func d161ParentsFile(t *testing.T, dir, name string, entries map[string]any) string {
	t.Helper()
	b, err := json.Marshal(map[string]any{"format": ParentsFormat, "source": map[string]any{"made by": t.Name()}, "parents": entries})
	if err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(dir, name)
	if err := os.WriteFile(path, b, 0o644); err != nil {
		t.Fatal(err)
	}
	return path
}

func d161Parents(t *testing.T, path string) *Parents {
	t.Helper()
	p, err := ReadParents(path)
	if err != nil {
		t.Fatal(err)
	}
	return p
}

// treeRun is a run of 13292.180, whose main link is to 13292.7 and whose
// second link is to 13292.121 (both "pro"): annotators a and b give the gold,
// and the scripted reviewer judge, who reads first when own is true, reviews
// it. show makes the run show the reviewer each claim's parents (D161).
func d161Run(t *testing.T, dir string, show, own bool) (*Run, *reviewer) {
	t.Helper()
	ds, err := Builtin()
	if err != nil {
		t.Fatal(err)
	}
	d := ds[0]
	gold := &llm.Mock{Fn: func(req llm.Request) (*llm.Response, error) {
		b, _ := json.Marshal(oracle(t, d, lastClaim(req)))
		return &llm.Response{Text: string(b)}, nil
	}}
	rv := &reviewer{d: d, ownReply: func(id string) (string, error) { return ownOf(t, d, id), nil },
		reviewReply: func(string) (string, error) { return fixtureReview, nil }}
	pa := llm.Profile{Name: "a", Provider: "mock", Params: llm.Params{Model: "m1"}}
	pb := llm.Profile{Name: "b", Provider: "mock", Params: llm.Params{Model: "m2"}}
	pr := llm.Profile{Name: "judge", Provider: "mock", Params: llm.Params{Model: "m3"}}
	judge := llm.WithProvider(pr, rv.provider())
	judge.Sleep = llm.NoWait
	r, err := New(dir, d, Settings{Annotators: []llm.Profile{pa, pb}, Reviewer: &pr, Items: []string{"13292.180"}, IndependentFirstPass: true,
		OwnReading: own, ShowParents: show}, map[string]*llm.Client{"a": llm.WithProvider(pa, gold), "b": llm.WithProvider(pb, gold), "judge": judge})
	if err != nil {
		t.Fatal(err)
	}
	if err := r.Annotate(context.Background(), nil); err != nil {
		t.Fatal(err)
	}
	return r, rv
}

// reviewsOf reads review/model-judge.json as JSON objects.
func d161Reviews(t *testing.T, r *Run) []map[string]any {
	t.Helper()
	b, err := os.ReadFile(filepath.Join(r.Dir, "review", "model-judge.json"))
	if err != nil {
		t.Fatal(err)
	}
	var out []map[string]any
	if err := json.Unmarshal(b, &out); err != nil {
		t.Fatal(err)
	}
	return out
}

// reviewLines reads calls.jsonl's review lines (the reviewer's, not its own
// readings) as JSON objects.
func d161ReviewLines(t *testing.T, r *Run) []map[string]any {
	t.Helper()
	f, err := os.Open(filepath.Join(r.Dir, "calls.jsonl"))
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	var out []map[string]any
	sc := bufio.NewScanner(f)
	sc.Buffer(make([]byte, 0, 1<<20), 64<<20)
	for sc.Scan() {
		var row map[string]any
		if err := json.Unmarshal(sc.Bytes(), &row); err != nil {
			t.Fatal(err)
		}
		if row["role"] == "reviewer" && row["own_reading"] == nil {
			out = append(out, row)
		}
	}
	return out
}

// The review prompt with the parents' records: after the claim and before the
// reviewer's own reading, a block for each Kialo parent of the claim in the
// item's order, labelled as the main link or a second link, with the parent's
// record or why it is not settled; the system prompt says what the blocks
// are; the review records what it showed, in review/model-NAME.json and in
// calls.jsonl, from which a lost review is taken back with it.
func TestTheReviewShowsTheParentsRecords(t *testing.T) {
	dir := t.TempDir()
	r, rv := d161Run(t, filepath.Join(dir, "run"), true, true)
	d := r.Dataset
	main := oracle(t, d, "13292.7")
	path := d161ParentsFile(t, dir, "parents.json", map[string]any{"13292.7": map[string]any{"record": main},
		"13292.121": map[string]any{"held": "role is unresolved; the reviewer asked for a person"}})
	p := d161Parents(t, path)
	if err := r.UseParents(p); err != nil {
		t.Fatal(err)
	}
	if err := r.Review(context.Background(), nil, false); err != nil {
		t.Fatal(err)
	}
	if got := rv.requests(); !slices.Equal(got, []string{"own 13292.180", "review 13292.180"}) {
		t.Fatalf("the reviewer was asked %v", got)
	}
	req := rv.asked[1]
	if req.System != d.ReviewerSystemShowing(true) || !strings.Contains(req.System, reviewerParents) {
		t.Fatal("the reviewer's system prompt does not say what the parents' blocks are")
	}
	if want := strings.Replace(d.ReviewerSystem(), "and it comes before them.", "and it comes before them. "+reviewerParents, 1); req.System != want {
		t.Fatal("the system prompt with the parents is not the one without them and its one sentence more")
	}
	prompt := req.Messages[0].Content
	mainHead := "\nThe claim's main link, to its Kialo parent 13292.7 (pro): the parent's settled record:\n```json\n"
	second := "\nThe claim's second link, to its Kialo parent 13292.121 (pro): the parent is not settled, so its record is not shown: " +
		"role is unresolved; the reviewer asked for a person\n"
	at := func(s string) int {
		i := strings.Index(prompt, s)
		if i < 0 {
			t.Fatalf("the prompt lacks %q", s)
		}
		return i
	}
	if !(at("The claim:\n") < at(mainHead) && at(mainHead) < at(second) && at(second) < at(ownHeader) && at(ownHeader) < at("Annotation A:")) {
		t.Fatal("the parents' blocks are not after the claim, in their order, before the reviewer's own reading")
	}
	body := prompt[at(mainHead)+len(mainHead):]
	body = body[:strings.Index(body, "\n```\n")]
	var shown, given map[string]any
	gb, _ := json.Marshal(main)
	if json.Unmarshal([]byte(body), &shown) != nil || json.Unmarshal(gb, &given) != nil || !reflect.DeepEqual(shown, given) {
		t.Fatal("the main link's block does not show the parent's record")
	}
	digest, err := RecordDigest(p.Entries["13292.7"].Record)
	if err != nil {
		t.Fatal(err)
	}
	want := map[string]any{"13292.7": digest, "13292.121": ParentHeld}
	if rs := d161Reviews(t, r); len(rs) != 1 || !reflect.DeepEqual(rs[0]["parents_shown"], want) {
		t.Fatalf("review/model-judge.json does not record the parents shown: %v", rs)
	}
	if ls := d161ReviewLines(t, r); len(ls) != 1 || !reflect.DeepEqual(ls[0]["parents_shown"], want) {
		t.Fatalf("calls.jsonl does not record the parents shown: %v", ls)
	}
	// The review file lost: the review is taken back from calls.jsonl with
	// what it showed.
	if err := os.Remove(filepath.Join(r.Dir, "review", "model-judge.json")); err != nil {
		t.Fatal(err)
	}
	again := reopen(t, r, rv)
	rec := again.reviews["13292.180"]
	if rec == nil || rec.ParentsShown == nil || !d161Same(*rec.ParentsShown, want) {
		t.Fatalf("the review taken back from calls.jsonl: %+v", rec)
	}
}

func d161Same(got map[string]string, want map[string]any) bool {
	if len(got) != len(want) {
		return false
	}
	for k, v := range got {
		if want[k] != v {
			return false
		}
	}
	return true
}

// d161Revision3Prompt is ReviewerPrompt as it was before D161, word for
// word: a run made without the parents sends this text.
func d161Revision3Prompt(d *Dataset, it *Item, names []string, anns map[string]Annotation, own Annotation) string {
	var u strings.Builder
	fmt.Fprintf(&u, "The discussion:\n```json\n%s\n```\n\nThe claim:\n```json\n%s\n```\n", d.Discussion, it.Raw)
	if own != nil {
		b, _ := json.MarshalIndent(own, "", " ")
		fmt.Fprintf(&u, "\nYour own reading of this claim, written before you saw the passes:\n```json\n%s\n```\n", b)
	}
	for i, n := range names {
		b, _ := json.MarshalIndent(anns[n], "", " ")
		fmt.Fprintf(&u, "\nAnnotation %c:\n```json\n%s\n```\n", Letters[i], b)
	}
	return u.String()
}

// d161Revision3SystemHead is the sha256 of the reviewer's system prompt up to its
// guidelines ("# Guidelines\n\n"), the text ReviewerSystem wrote before D161.
const d161Revision3SystemHead = "3da8042ec9825f7185278da402cd009908d341be509ffb47675c6ea849fb5b5a"

// A run made without the parents sends the reviewer what it sent before
// D161, byte for byte: the system prompt, and each prompt, with or without
// the reviewer's own reading; nothing records parents, and an exported
// prompt is the request.
func TestARunWithoutParentsSendsWhatItSentBefore(t *testing.T) {
	for _, own := range []bool{true, false} {
		dir := t.TempDir()
		r, rv := d161Run(t, filepath.Join(dir, "run"), false, own)
		d := r.Dataset
		var consulted string
		system, prompts, err := r.ReviewPromptsWith(false, func(id, _, _ string) (string, error) {
			consulted = id
			return ownOf(t, d, id), nil
		})
		if err != nil || len(prompts) != 1 || own != (consulted != "") {
			t.Fatalf("own %v: exported %d prompts: %v", own, len(prompts), err)
		}
		if err := r.Review(context.Background(), nil, false); err != nil {
			t.Fatal(err)
		}
		reqs := rv.asked[len(rv.asked)-1:]
		req := reqs[0]
		head := req.System[:strings.Index(req.System, "# Guidelines\n\n")+len("# Guidelines\n\n")]
		if h := sha256.Sum256([]byte(head)); hex.EncodeToString(h[:]) != d161Revision3SystemHead || req.System != d.ReviewerSystem() || system != req.System {
			t.Fatalf("own %v: the system prompt is not the one sent before D161", own)
		}
		names, _ := r.annotationsOf("13292.180")
		anns := map[string]Annotation{}
		for _, n := range names {
			anns[n] = r.anns[n]["13292.180"]
		}
		var reading Annotation
		if own {
			reading = r.own["13292.180"]
		}
		it := d.Item("13292.180")
		want := d161Revision3Prompt(d, it, names, anns, reading)
		if req.Messages[0].Content != want || prompts[0].Prompt != want || d.ReviewerPromptShowing(it, names, anns, reading, nil) != want {
			t.Fatalf("own %v: the review prompt is not the one sent before D161", own)
		}
		if prompts[0].ParentsShown != nil {
			t.Fatal("an export of a run without parents records parents")
		}
		for _, rec := range d161Reviews(t, r) {
			if _, ok := rec["parents_shown"]; ok {
				t.Fatal("a review of a run without parents records parents")
			}
		}
		for _, line := range d161ReviewLines(t, r) {
			if _, ok := line["parents_shown"]; ok {
				t.Fatal("a call line of a run without parents records parents")
			}
		}
		b, _ := os.ReadFile(filepath.Join(r.Dir, "run.json"))
		if bytes.Contains(b, []byte("show_parents")) {
			t.Fatal("run.json of a run without parents names them")
		}
		// A run made without them takes no parents file.
		path := d161ParentsFile(t, dir, "parents.json", map[string]any{"13292.7": map[string]any{"held": "not settled"}})
		if err := r.UseParents(d161Parents(t, path)); err == nil || !strings.Contains(err.Error(), "without") {
			t.Fatalf("a run made without parents took a parents file: %v", err)
		}
	}
}

// D161's "reviewed again": a claim reviewed against a parent's record is
// reviewed again when the parents file shows another record of that parent,
// or a parent it was shown not settled is settled now; not when it shows the
// same, nor when a parent it was shown is not settled now. A file that does
// not name every Kialo parent of a claim to review is refused, before
// anything is asked, and so is a review without a file.
func TestAClaimIsReviewedAgainWhenItsParentsRecordChanges(t *testing.T) {
	dir := t.TempDir()
	r, rv := d161Run(t, filepath.Join(dir, "run"), true, false)
	d := r.Dataset
	if err := r.Review(context.Background(), nil, false); err == nil || !strings.Contains(err.Error(), "--parents") {
		t.Fatalf("a run that shows the parents reviewed without a parents file: %v", err)
	}
	main, second := oracle(t, d, "13292.7"), oracle(t, d, "13292.121")
	changed := oracle(t, d, "13292.7")
	changed["notes"].(map[string]any)["text"] = "The parent's record as its own review changed it."
	files := map[string]string{
		"first": d161ParentsFile(t, dir, "p1.json", map[string]any{"13292.7": map[string]any{"record": main}, "13292.121": map[string]any{"held": "not reviewed yet"}}),
		"same": d161ParentsFile(t, dir, "p2.json", map[string]any{"13292.121": map[string]any{"held": "still not reviewed"},
			"13292.7": map[string]any{"record": main}, "13292.1": map[string]any{"held": "another claim's parent"}}),
		"settled": d161ParentsFile(t, dir, "p3.json", map[string]any{"13292.7": map[string]any{"record": main}, "13292.121": map[string]any{"record": second}}),
		"changed": d161ParentsFile(t, dir, "p4.json", map[string]any{"13292.7": map[string]any{"record": changed}, "13292.121": map[string]any{"record": second}}),
		"partial": d161ParentsFile(t, dir, "p5.json", map[string]any{"13292.7": map[string]any{"record": changed}}),
		"unsettled": d161ParentsFile(t, dir, "p6.json", map[string]any{"13292.7": map[string]any{"held": "reviewed again, and given to a person"},
			"13292.121": map[string]any{"record": second}}),
	}
	reviewed := func() int { return len(rv.requests()) }
	for _, step := range []struct {
		file     string
		exported int // the prompts exported before the review (ReviewPromptsOf)
		asked    int // the reviews asked in all, after it
	}{{"first", 1, 1}, {"same", 0, 1}, {"settled", 1, 2}, {"changed", 1, 3}, {"changed", 0, 3}, {"unsettled", 0, 3}} {
		p := d161Parents(t, files[step.file])
		if err := r.UseParents(p); err != nil {
			t.Fatal(err)
		}
		_, exported, err := r.ReviewPromptsOf([]string{"13292.180"}, false, nil)
		if err != nil || len(exported) != step.exported {
			t.Fatalf("with the %s parents %d prompts were exported, want %d: %v", step.file, len(exported), step.exported, err)
		}
		if err := r.Review(context.Background(), nil, false); err != nil {
			t.Fatal(err)
		}
		if reviewed() != step.asked {
			t.Fatalf("with the %s parents the reviewer was asked %d times in all, want %d", step.file, reviewed(), step.asked)
		}
		if step.exported == 1 && rv.asked[len(rv.asked)-1].Messages[0].Content != exported[0].Prompt {
			t.Fatalf("with the %s parents the exported prompt is not the review asked", step.file)
		}
		if step.file == "unsettled" { // not reviewed again: the review keeps what it was shown
			continue
		}
		shown, _ := p.For(d.Item("13292.180"))
		rs := d161Reviews(t, r)
		if len(rs) != 1 || !reflect.DeepEqual(rs[0]["parents_shown"], d161JSON(shownDigests(shown))) {
			t.Fatalf("with the %s parents the review records %v", step.file, rs[0]["parents_shown"])
		}
	}
	// A run not reviewed yet, given a file that does not name the claim's
	// second parent: nothing is asked or exported.
	r2, rv2 := d161Run(t, filepath.Join(dir, "run2"), true, false)
	if err := r2.UseParents(d161Parents(t, files["partial"])); err != nil {
		t.Fatal(err)
	}
	if err := r2.Review(context.Background(), nil, false); err == nil || !strings.Contains(err.Error(), "13292.180 (13292.121)") {
		t.Fatalf("a review whose parents file lacks a parent: %v", err)
	}
	if _, _, err := r2.ReviewPromptsOf(nil, false, nil); err == nil || !strings.Contains(err.Error(), "13292.180 (13292.121)") {
		t.Fatalf("an export whose parents file lacks a parent: %v", err)
	}
	if n := len(rv2.requests()); n != 0 {
		t.Fatalf("the reviewer was asked %d times", n)
	}
}

func d161JSON(m map[string]string) map[string]any {
	out := map[string]any{}
	for k, v := range m {
		out[k] = v
	}
	return out
}

// A parents file is read strictly: its format, one of "record" or "held" for
// each parent, a record that is the parent's own, a reason for a held one,
// and parents that are claims of the run's dataset.
func TestAParentsFileIsReadStrictly(t *testing.T) {
	dir := t.TempDir()
	rec := map[string]any{"kialo_claim_id": "13292.7", "instances": []any{}}
	for name, tc := range map[string]struct {
		doc  map[string]any
		want string
	}{
		"another format":   {map[string]any{"format": "wag-review-parents/2", "parents": map[string]any{}}, "not a parents file"},
		"no parents":       {map[string]any{"format": ParentsFormat}, "not an object"},
		"a member more":    {map[string]any{"format": ParentsFormat, "parents": map[string]any{}, "parent": 1}, "not a member"},
		"record and held":  {map[string]any{"format": ParentsFormat, "parents": map[string]any{"13292.7": map[string]any{"record": rec, "held": "x"}}}, "13292.7"},
		"another's record": {map[string]any{"format": ParentsFormat, "parents": map[string]any{"13292.9": map[string]any{"record": rec}}}, "record of \"13292.7\""},
		"no reason":        {map[string]any{"format": ParentsFormat, "parents": map[string]any{"13292.7": map[string]any{"held": " "}}}, "no reason"},
	} {
		b, _ := json.Marshal(tc.doc)
		path := filepath.Join(dir, "bad.json")
		if err := os.WriteFile(path, b, 0o644); err != nil {
			t.Fatal(err)
		}
		if _, err := ReadParents(path); err == nil || !strings.Contains(err.Error(), tc.want) {
			t.Errorf("%s: %v", name, err)
		}
	}
	r, _ := d161Run(t, filepath.Join(dir, "run"), true, false)
	path := d161ParentsFile(t, dir, "other.json", map[string]any{"31115.4": map[string]any{"held": "another discussion's"}})
	if err := r.UseParents(d161Parents(t, path)); err == nil || !strings.Contains(err.Error(), "31115.4") {
		t.Fatalf("a parents file of another dataset's claims was taken: %v", err)
	}
}
