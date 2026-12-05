// Package annotate has language models annotate argumentative claims as
// instances of Walton's argumentation schemes, under written guidelines,
// and measures and reviews what they produce: several annotators on the
// same claims, each claim in its own call, top-down; validation of each
// annotation against the scheme collection; agreement between annotators
// and with a gold annotation; a model's review of their disagreements; a
// person's verdict on each claim. A run keeps everything in one folder.
//
// The dashboard (internal/server) and wag-llm annotate both use it.
package annotate

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io/fs"
	"os"
	"path"
	"path/filepath"
	"sort"
	"strings"

	"github.com/yourorg/wag/data"
)

// Annotation is one claim's annotation, in the guidelines' output format
// (docs/kialo-batch2/guidelines.md, §4 and §5).
type Annotation = map[string]any

// Item is a claim to annotate: its entry of items.json.
type Item struct {
	ID   string
	Text string
	Raw  json.RawMessage
}

// Resource is a file the annotators are given besides the guidelines.
type Resource struct {
	Name string
	Text string
}

// Dataset is what annotators are given, and what they are scored against.
type Dataset struct {
	ID          string `json:"id"`
	Name        string `json:"name"`
	Description string `json:"description,omitempty"`
	Source      string `json:"source"` // "built in", or the folder it was read from
	NItems      int    `json:"items"`
	HasGold     bool   `json:"has_gold"`
	// Format is the annotation format its guidelines ask for: 2 (the
	// identity contract, docs/annotation-records.md), or 1 for a dataset
	// whose manifest says wag-annotation/1.
	Format int `json:"format"`
	// Case is its case record (case.json), nil if it has none: the contexts,
	// actors and actions the format-2 checks read.
	Case *Case `json:"-"`

	Discussion json.RawMessage       `json:"-"`
	Items      []Item                `json:"-"`
	Guidelines string                `json:"-"`
	Resources  []Resource            `json:"-"`
	Gold       map[string]Annotation `json:"-"`
	// Hashes are the SHA-256 of every input, by name.
	Hashes map[string]string `json:"-"`
	// GoldFile is the name of the gold among Hashes. The gold scores a run but
	// is never shown to an annotator, so it is not part of a run's identity.
	GoldFile string `json:"-"`
	// annotationFiles identifies files actually supplied to annotators, so a
	// file used both for claims/resources and scoring cannot be excluded.
	annotationFiles map[string]bool
	// lineHashes give, for the hash of an input's bytes, the hashes of the
	// same text with LF and with CRLF line endings: a run made from a
	// Windows checkout pinned the CRLF ones.
	lineHashes map[string][2]string
}

// setHash records an input's hashes.
func (d *Dataset) setHash(name string, b []byte) {
	h := sha(b)
	d.Hashes[name] = h
	if d.lineHashes == nil {
		d.lineHashes = map[string][2]string{}
	}
	lf := bytes.ReplaceAll(b, []byte("\r\n"), []byte("\n"))
	d.lineHashes[h] = [2]string{sha(lf), sha(bytes.ReplaceAll(lf, []byte("\n"), []byte("\r\n")))}
}

// sameInput tells whether a pinned hash is the input's, its line endings
// read either way.
func (d *Dataset) sameInput(name, pinned string) bool {
	h := d.Hashes[name]
	if pinned == h {
		return true
	}
	alt, ok := d.lineHashes[h]
	return ok && (pinned == alt[0] || pinned == alt[1])
}

// manifest is a dataset's dataset.json.
type manifest struct {
	ID          string   `json:"id"`
	Name        string   `json:"name"`
	Description string   `json:"description"`
	Items       string   `json:"items"`
	Guidelines  string   `json:"guidelines"`
	Gold        string   `json:"gold"`
	Resources   []string `json:"resources"`
	Format      string   `json:"format"`
}

func sha(b []byte) string { h := sha256.Sum256(b); return hex.EncodeToString(h[:]) }

// Builtin lists the datasets built into the program (data/annotation).
func Builtin() ([]*Dataset, error) {
	entries, err := fs.ReadDir(data.Annotation, "annotation")
	if err != nil {
		return nil, err
	}
	var out []*Dataset
	for _, e := range entries {
		if !e.IsDir() {
			continue
		}
		d, err := load(data.Annotation, path.Join("annotation", e.Name()), "built in")
		if err != nil {
			return nil, fmt.Errorf("built-in dataset %s: %v", e.Name(), err)
		}
		out = append(out, d)
	}
	return out, nil
}

// FromDir reads a dataset from a folder: items.json (required), and
// optionally dataset.json, guidelines.md (else the built-in guidelines),
// gold.json, lexicon.json and case.json. The annotators are also given
// walton.yml and the game's NASCQ files.
func FromDir(dir string) (*Dataset, error) {
	if abs, err := filepath.Abs(dir); err == nil {
		dir = abs
	}
	return load(os.DirFS(dir), ".", dir)
}

// load reads the dataset at dir of fsys.
func load(fsys fs.FS, dir, source string) (*Dataset, error) {
	read := func(name string) ([]byte, error) { return fs.ReadFile(fsys, path.Clean(path.Join(dir, name))) }
	var m manifest
	if b, err := read("dataset.json"); err == nil {
		if err := checkedJSON(b, &m); err != nil {
			return nil, fmt.Errorf("dataset.json: %v", err)
		}
		if err := canonicalNames(b, jsonFields(manifest{})); err != nil {
			return nil, fmt.Errorf("dataset.json: %v", err)
		}
	} else if !os.IsNotExist(err) {
		return nil, fmt.Errorf("dataset.json: %v", err)
	}
	explicitGuidelines, explicitGold, explicitResources := m.Guidelines != "", m.Gold != "", len(m.Resources) != 0
	if m.Items == "" {
		m.Items = "items.json"
	}
	if m.ID == "" {
		m.ID = path.Base(dir)
		if source != "built in" {
			m.ID = filepath.Base(source)
		}
	}
	if m.Name == "" {
		m.Name = m.ID
	}
	d := &Dataset{ID: m.ID, Name: m.Name, Description: m.Description, Source: source, Hashes: map[string]string{}, annotationFiles: map[string]bool{}}
	// A manifest that names no format means its gold's format, or format 2,
	// the built-in guidelines', for a dataset without a gold
	// (docs/annotation-records.md §1).
	d.Format = 2
	if m.Format != "" {
		n, err := formatNumber(m.Format)
		if err != nil {
			return nil, fmt.Errorf("dataset.json: %v", err)
		}
		d.Format = n
	}
	b, err := read(m.Items)
	if err != nil {
		return nil, fmt.Errorf("the claims: %v", err)
	}
	d.setHash(m.Items, b)
	d.annotationFiles[m.Items] = true
	// items.json is read by its names as written, as validate.py reads it
	// (cases SC11 and SC12, the independent check of F3, F5 and F6): Go's
	// structs matched any case of a name, and read null and {} as no items.
	var top map[string]json.RawMessage
	if err := checkedJSON(b, &top); err != nil {
		return nil, fmt.Errorf("%s: %v", m.Items, err)
	}
	// Two spellings of one member stay refused (the ingestion review): read
	// by its name as written, the other spelling would be silently unread.
	if err := canonicalNames(b, []string{"discussion", "items"}); err != nil {
		return nil, fmt.Errorf("%s: %v", m.Items, err)
	}
	var items []json.RawMessage
	if raw, ok := top["items"]; !ok || bytes.Equal(bytes.TrimSpace(raw), []byte("null")) || json.Unmarshal(raw, &items) != nil {
		return nil, fmt.Errorf("%s: its items are not a list of objects", m.Items)
	}
	d.Discussion = top["discussion"]
	// The discussion names its thesis by thesis_claim_id, read as written
	// (cases SC17-SC20, the independent check of L and K2: Go read it
	// through a struct, in any case, the last of two spellings read).
	thesis, err := readThesis(d.Discussion)
	if err != nil {
		return nil, fmt.Errorf("%s: %v", m.Items, err)
	}
	seen := map[string]bool{}
	for i, raw := range items {
		var it map[string]json.RawMessage
		// The same rule as an annotation file's (parseAnnotations): an ID of
		// spaces is no ID, so a run never refuses claims it was given.
		var id, text string
		if err := json.Unmarshal(raw, &it); err != nil || !isText(it["kialo_claim_id"], &id) || strings.TrimSpace(id) == "" {
			return nil, fmt.Errorf("%s: item %d has no kialo_claim_id", m.Items, i+1)
		}
		if err := canonicalNames(raw, []string{"kialo_claim_id", "text"}); err != nil {
			return nil, fmt.Errorf("%s: item %d: %v", m.Items, i+1, err)
		}
		if seen[id] {
			return nil, fmt.Errorf("%s: two items are %s", m.Items, id)
		}
		seen[id] = true
		// A claim has a text, and a context the checks can read (F5 of the
		// external review of exchange 3, cases SC7-SC10): before, an absent
		// text was read as empty, a malformed context field was skipped, and
		// R7 skipped a claim whose parents it could not read.
		if !isText(it["text"], &text) {
			return nil, fmt.Errorf("%s: item %d (%s) has no text", m.Items, i+1, id)
		}
		if err := checkContext(raw); err != nil {
			return nil, fmt.Errorf("%s: %s: %v", m.Items, id, err)
		}
		// A claim with no Kialo parent ([]) is the thesis the discussion
		// names, and the thesis it names, where it gives its parents, has
		// none (SC19): so the thesis R16 and R7 read by its name is the claim
		// validate.py finds by its []. A dataset not made from Kialo gives
		// no kialo_parents, and names no thesis or any.
		if empty, given := emptyParents(raw); given {
			switch {
			case empty && id != thesis && thesis == "":
				return nil, fmt.Errorf("%s: %s: kialo_parents is [], but the discussion names no thesis: only the thesis has no Kialo parent", m.Items, id)
			case empty && id != thesis:
				return nil, fmt.Errorf("%s: %s: kialo_parents is [], but the thesis the discussion names is %s: only the thesis has no Kialo parent", m.Items, id, thesis)
			case !empty && id == thesis:
				return nil, fmt.Errorf("%s: %s: the thesis the discussion names has a Kialo parent", m.Items, id)
			}
		}
		d.Items = append(d.Items, Item{ID: id, Text: text, Raw: raw})
	}
	d.NItems = len(d.Items)
	// The guidelines: the dataset's, else the built-in ones.
	if m.Guidelines == "" {
		m.Guidelines = "guidelines.md"
	}
	g, err := read(m.Guidelines)
	if err != nil {
		if explicitGuidelines || !os.IsNotExist(err) {
			return nil, fmt.Errorf("guidelines %s: %v", m.Guidelines, err)
		}
		g, err = fs.ReadFile(data.Annotation, "annotation/kialo-13292-batch2/guidelines.md")
		if err != nil {
			return nil, err
		}
		m.Guidelines = "guidelines.md (built in)"
	}
	d.Guidelines = string(g)
	d.setHash(m.Guidelines, g)
	d.annotationFiles[m.Guidelines] = true
	// The gold annotation, if there is one.
	if m.Gold == "" {
		m.Gold = "gold.json"
	}
	d.GoldFile = m.Gold // identity of the scoring input, even when it is absent
	if b, err := read(m.Gold); err == nil {
		format, anns, err := parseAnnotationFile(b)
		if err != nil {
			return nil, fmt.Errorf("%s: %v", m.Gold, err)
		}
		if m.Format == "" {
			d.Format = format
		} else if format != d.Format {
			return nil, fmt.Errorf("%s is in format %d, but the dataset's guidelines ask for format %d: name its format in dataset.json (\"format\": \"wag-annotation/%d\"), or migrate the gold (docs/annotation-records.md)",
				m.Gold, format, d.Format, format)
		}
		d.Gold, d.HasGold = anns, true
		d.setHash(m.Gold, b)
	} else if explicitGold || !os.IsNotExist(err) {
		return nil, fmt.Errorf("gold %s: %v", m.Gold, err)
	}
	// The resources: the scheme collection and the game's NASCQ, and the
	// dataset's own (a lexicon, a case record).
	if len(m.Resources) == 0 {
		m.Resources = []string{"lexicon.json", "case.json"}
	}
	add := func(name string, b []byte) {
		d.Resources = append(d.Resources, Resource{Name: name, Text: string(b)})
		d.setHash(name, b)
		d.annotationFiles[name] = true
	}
	hasWalton := false
	for _, r := range m.Resources {
		b, err := read(r)
		if err != nil {
			if (r == "lexicon.json" || r == "case.json") && !explicitResources && os.IsNotExist(err) {
				continue // optional only when the manifest did not request it
			}
			return nil, fmt.Errorf("resource %s: %v", r, err)
		}
		if path.Base(r) == "walton.yml" {
			hasWalton = true
		}
		if path.Base(r) == "case.json" {
			c, err := parseCase(b)
			if err != nil {
				return nil, fmt.Errorf("the case record %s: %v", r, err)
			}
			d.Case = c
		}
		add(path.Base(r), b)
	}
	if !hasWalton {
		b, err := fs.ReadFile(data.Annotation, "annotation/walton.yml")
		if err != nil {
			return nil, err
		}
		d.Resources = append([]Resource{{Name: "walton.yml", Text: string(b)}}, d.Resources...)
		d.setHash("walton.yml", b)
		d.annotationFiles["walton.yml"] = true
	}
	add("schemes.json", data.SchemesJSON)
	add("critical_questions.json", data.CQsJSON)
	add("edges.json", data.EdgesJSON)
	// The map of each scheme's critical questions to the formulas they are
	// about, and the scheme families, which the guidelines' §1 lists (D112,
	// since 2026-11-29: they promised a compendium the prompt did not hold).
	qm, err := fs.ReadFile(data.Annotation, "annotation/questions.json")
	if err != nil {
		return nil, err
	}
	add("questions.json", qm)
	add("families.json", data.FamiliesJSON)
	if err := d.checkCase(); err != nil {
		return nil, fmt.Errorf("the case record: %v", err)
	}
	return d, nil
}

// checkCase checks the case record against the rest of the dataset, as
// validate.py does: its thesis is a claim of the dataset, and its actors,
// actions and aliases, and the atoms of the formula a thesis of value or fact
// states (D140 (d)), are atoms of the lexicon, when there is one.
func (d *Dataset) checkCase() error {
	c := d.Case
	if c == nil {
		return nil
	}
	if d.Item(c.Thesis.Claim) == nil {
		return fmt.Errorf("its thesis %q is not a claim of the dataset", c.Thesis.Claim)
	}
	for _, r := range d.Resources {
		if r.Name != "lexicon.json" {
			continue
		}
		var lex map[string]json.RawMessage
		if err := json.Unmarshal([]byte(r.Text), &lex); err != nil {
			return nil // a lexicon of another shape: the atoms are not checked
		}
		atoms := map[string]string{}
		for _, a := range c.Actors {
			atoms[a.ID] = "actor"
		}
		for _, a := range c.Actions {
			atoms[a.ID] = "action"
			for _, al := range a.Aliases {
				atoms[al] = "alias"
			}
		}
		names := make([]string, 0, len(atoms))
		for k := range atoms {
			names = append(names, k)
		}
		sort.Strings(names)
		for _, k := range names {
			if _, ok := lex[k]; !ok {
				return fmt.Errorf("the %s %s is not an atom of the lexicon", atoms[k], k)
			}
		}
	}
	// The formula of a thesis of value or fact names atoms of the lexicon
	// (D140 (d)), read as the atoms' rule reads a formula's.
	if k := c.thesisKind(); k == "value" || k == "fact" {
		if v := d.validatorData(); v.lexOK {
			for _, x := range v.atomsOf(c.formula) {
				if !v.lexicon[x] {
					return fmt.Errorf("the thesis's formula names %s, which is not an atom of the lexicon", x)
				}
			}
		}
	}
	return nil
}

// FormatName is the name of the dataset's annotation format.
func (d *Dataset) FormatName() string {
	if d.Format == 2 {
		return Format2
	}
	return Format1
}

// parseAnnotations reads an annotation file ({"annotator": …, "items": […]}).
func parseAnnotations(b []byte) (map[string]Annotation, error) {
	_, m, err := parseAnnotationFile(b)
	return m, err
}

// parseAnnotationFile reads an annotation file and its format: 2 when it
// says "format": "wag-annotation/2", 1 when it names none (or format 1).
func parseAnnotationFile(b []byte) (int, map[string]Annotation, error) {
	// Read by their names as written, as items.json is (case AN1, the
	// independent check of L and K2): a struct matched items and format in
	// any case, so a lone Items was read as the items.
	var top map[string]json.RawMessage
	if err := checkedJSON(b, &top); err != nil {
		return 0, nil, err
	}
	if err := canonicalNames(b, []string{"items", "format"}); err != nil {
		return 0, nil, err
	}
	format := 1
	if raw, ok := top["format"]; ok && !bytes.Equal(bytes.TrimSpace(raw), []byte("null")) {
		var s string
		if json.Unmarshal(raw, &s) != nil {
			return 0, nil, fmt.Errorf("annotation file: its format %s is not %s or %s", raw, Format1, Format2)
		}
		n, err := formatNumber(s)
		if err != nil || s == "" {
			return 0, nil, fmt.Errorf("annotation file: its format %q is not %s or %s", s, Format1, Format2)
		}
		format = n
	}
	rawItems, ok := top["items"]
	if !ok {
		return 0, nil, fmt.Errorf("annotation file requires an items array (legacy null means empty)")
	}
	var items []Annotation
	if err := json.Unmarshal(rawItems, &items); err != nil {
		return 0, nil, fmt.Errorf("annotation items: %v", err)
	}
	out := map[string]Annotation{}
	for i, it := range items {
		id, ok := it["kialo_claim_id"].(string)
		if !ok || strings.TrimSpace(id) == "" {
			return 0, nil, fmt.Errorf("annotation item %d needs a nonempty textual kialo_claim_id", i+1)
		}
		if _, exists := out[id]; exists {
			return 0, nil, fmt.Errorf("duplicate annotation claim ID %q", id)
		}
		out[id] = it
	}
	return format, out, nil
}

// WaltonYAML is the scheme collection the dataset gives its annotators.
func (d *Dataset) WaltonYAML() []byte {
	for _, r := range d.Resources {
		if r.Name == "walton.yml" {
			return []byte(r.Text)
		}
	}
	return nil
}

// Item returns the item with the ID, nil if none.
func (d *Dataset) Item(id string) *Item {
	for i := range d.Items {
		if d.Items[i].ID == id {
			return &d.Items[i]
		}
	}
	return nil
}

// IDs returns the items' IDs, in order.
func (d *Dataset) IDs() []string {
	out := make([]string, len(d.Items))
	for i, it := range d.Items {
		out[i] = it.ID
	}
	return out
}

// Datasets lists the built-in datasets and those in dir (one folder each).
func Datasets(dir string) ([]*Dataset, []error) {
	var out []*Dataset
	var errs []error
	b, err := Builtin()
	if err != nil {
		errs = append(errs, err)
	}
	out = append(out, b...)
	entries, _ := os.ReadDir(dir)
	for _, e := range entries {
		if !e.IsDir() {
			continue
		}
		d, err := FromDir(filepath.Join(dir, e.Name()))
		if err != nil {
			errs = append(errs, fmt.Errorf("%s: %v", e.Name(), err))
			continue
		}
		d.ID = "folder:" + e.Name()
		out = append(out, d)
	}
	sort.SliceStable(out, func(i, j int) bool {
		return strings.HasPrefix(out[j].ID, "folder:") && !strings.HasPrefix(out[i].ID, "folder:")
	})
	return out, errs
}

// isText reads v as a JSON string (not null, a number or any other value)
// into s.
func isText(v json.RawMessage, s *string) bool {
	t := bytes.TrimSpace(v)
	return len(t) > 0 && t[0] == '"' && json.Unmarshal(t, s) == nil
}

// readParents reads a claim's Kialo parents from its entry in items.json, by
// their names as written (as validate.py and R19 read the context), each
// "claim_id relation" in its order: none when kialo_parents is absent or null
// (a dataset not made from Kialo has none), an error when it is not a list
// or an entry is not an object with a text claim_id and relation (cases SC7
// and SC9; before, R7 read any spelling of the names and skipped a claim
// whose parents it could not read).
func readParents(raw json.RawMessage) ([]string, error) {
	var m map[string]json.RawMessage
	if err := json.Unmarshal(raw, &m); err != nil {
		return nil, err
	}
	var entries []json.RawMessage
	if v, ok := m["kialo_parents"]; ok && json.Unmarshal(v, &entries) != nil {
		return nil, fmt.Errorf("kialo_parents is not a list")
	}
	out := make([]string, 0, len(entries))
	for k, e := range entries {
		var p map[string]json.RawMessage
		var id, rel string
		if json.Unmarshal(e, &p) != nil || !isText(p["claim_id"], &id) || !isText(p["relation"], &rel) {
			return nil, fmt.Errorf("kialo_parents entry %d is not a Kialo parent (an object with a text claim_id and relation)", k+1)
		}
		out = append(out, id+" "+rel)
	}
	return out, nil
}

// readThesis reads the thesis a discussion names (cases SC17-SC20): its
// thesis_claim_id as written, one spelling, a text where given and not null;
// "" when it names none (no discussion, no thesis_claim_id, null, or a text
// Go's TrimSpace leaves nothing of). The discussion, where given and not null,
// is an object.
func readThesis(raw json.RawMessage) (string, error) {
	if len(raw) == 0 || bytes.Equal(bytes.TrimSpace(raw), []byte("null")) {
		return "", nil
	}
	var m map[string]json.RawMessage
	if json.Unmarshal(raw, &m) != nil {
		return "", fmt.Errorf("its discussion is not an object")
	}
	if err := canonicalNames(raw, []string{"thesis_claim_id"}); err != nil {
		return "", fmt.Errorf("its discussion: %v", err)
	}
	v, ok := m["thesis_claim_id"]
	if !ok || bytes.Equal(bytes.TrimSpace(v), []byte("null")) {
		return "", nil
	}
	var s string
	if !isText(v, &s) {
		return "", fmt.Errorf("its discussion's thesis_claim_id is not a text")
	}
	if strings.TrimSpace(s) == "" {
		return "", nil
	}
	return s, nil
}

// emptyParents tells whether a claim gives its kialo_parents (a list, not
// null) and whether that list is empty.
func emptyParents(raw json.RawMessage) (empty, given bool) {
	var m map[string]json.RawMessage
	if json.Unmarshal(raw, &m) != nil {
		return false, false
	}
	v, ok := m["kialo_parents"]
	var entries []json.RawMessage
	if !ok || json.Unmarshal(v, &entries) != nil || entries == nil {
		return false, false
	}
	return len(entries) == 0, true
}

// checkContext refuses a claim's Kialo context the checks could not read
// (F5 of the external review of exchange 3, case SC7): its parents as
// readParents reads them, and its ancestors, siblings and children lists
// where given and not null. An entry of those three that is not a claim is
// R19's to skip (CT16), not refused.
func checkContext(raw json.RawMessage) error {
	if _, err := readParents(raw); err != nil {
		return err
	}
	var m map[string]json.RawMessage
	if err := json.Unmarshal(raw, &m); err != nil {
		return err
	}
	for _, f := range []string{"ancestors", "siblings", "children"} {
		var entries []json.RawMessage
		if v, ok := m[f]; ok && json.Unmarshal(v, &entries) != nil {
			return fmt.Errorf("%s is not a list", f)
		}
	}
	return nil
}
