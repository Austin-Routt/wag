package annotate

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"math"
	"os"
	"reflect"
	"sort"
	"strconv"
	"strings"
)

// The review in the tree's order (D161, the owner, 8 December): each claim is
// reviewed shown the settled record of each of its Kialo parents, and a claim
// whose parent's record changes after its review is reviewed again. A parents
// file (wag-review-parents/1, written by docs/kialo-routes/parents.py from a
// convergence) gives, for each parent it names, its record or why it is not
// settled. A run made to show them (Settings.ShowParents) puts a block for each
// Kialo parent of the claim after the claim in its review prompt, and records
// in each review what it showed (Review.ParentsShown): each parent's record by
// the sha256 of its canonical JSON (CanonicalJSON), or "held". converge.py
// compares those digests with the parents' records in its convergence.

// ParentsFormat names the format of a parents file.
const ParentsFormat = "wag-review-parents/1"

// ParentHeld is what a review records for a parent it was shown as not
// settled.
const ParentHeld = "held"

// ParentEntry is one parent of a parents file: its record, with the sha256 of
// the record's canonical JSON, or why it is not settled (Held).
type ParentEntry struct {
	Record Annotation
	Digest string
	Held   string
}

// Parents is a parents file: its path, its sha256 and its entries by parent.
type Parents struct {
	Path    string
	SHA256  string
	Entries map[string]ParentEntry
}

// ReadParents reads a parents file: {"format": "wag-review-parents/1",
// "source": {...}, "parents": {PARENT_ID: {"record": RECORD} | {"held":
// REASON}}}. Each entry has one of the two; a record is the parent's own (its
// kialo_claim_id is the parent's id), and is read with its numbers as written,
// so that its digest is the one converge.py computes for it.
func ReadParents(path string) (*Parents, error) {
	b, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	fail := func(f string, x ...any) error { return fmt.Errorf("%s: %s", path, fmt.Sprintf(f, x...)) }
	var top map[string]json.RawMessage
	if err := checkedJSON(b, &top); err != nil {
		return nil, fail("%v", err)
	}
	for k := range top {
		if k != "format" && k != "source" && k != "parents" {
			return nil, fail("%q is not a member of a parents file (format, source, parents)", k)
		}
	}
	var format string
	if json.Unmarshal(top["format"], &format) != nil || format != ParentsFormat {
		return nil, fail("not a parents file (%s, docs/kialo-routes/parents.py)", ParentsFormat)
	}
	var entries map[string]json.RawMessage
	if raw, ok := top["parents"]; !ok || json.Unmarshal(raw, &entries) != nil || entries == nil {
		return nil, fail("its parents are not an object of parents by their ids")
	}
	sum := sha256.Sum256(b)
	p := &Parents{Path: path, SHA256: hex.EncodeToString(sum[:]), Entries: map[string]ParentEntry{}}
	for id, raw := range entries {
		var e map[string]json.RawMessage
		if json.Unmarshal(raw, &e) != nil || len(e) != 1 || (e["record"] == nil) == (e["held"] == nil) {
			return nil, fail("its parent %s is not {\"record\": ...} or {\"held\": REASON}", id)
		}
		if h, ok := e["held"]; ok {
			var why string
			if !isText(h, &why) || strings.TrimSpace(why) == "" {
				return nil, fail("its parent %s is held with no reason", id)
			}
			p.Entries[id] = ParentEntry{Held: why}
			continue
		}
		d := json.NewDecoder(bytes.NewReader(e["record"]))
		d.UseNumber()
		var rec Annotation
		if d.Decode(&rec) != nil || rec == nil {
			return nil, fail("the record of its parent %s is not an object", id)
		}
		if got, _ := rec["kialo_claim_id"].(string); got != id {
			return nil, fail("the record given for its parent %s is the record of %q", id, got)
		}
		digest, err := RecordDigest(rec)
		if err != nil {
			return nil, fail("the record of its parent %s: %v", id, err)
		}
		p.Entries[id] = ParentEntry{Record: rec, Digest: digest}
	}
	return p, nil
}

// kialoParent is one Kialo parent of a claim, as items.json gives it.
type kialoParent struct{ ID, Relation string }

// kialoParents reads an item's Kialo parents in their order, the first its
// main link, each once (readParents reads them for the checks).
func kialoParents(it *Item) []kialoParent {
	var m map[string]json.RawMessage
	if it == nil || json.Unmarshal(it.Raw, &m) != nil {
		return nil
	}
	var entries []map[string]json.RawMessage
	if json.Unmarshal(m["kialo_parents"], &entries) != nil {
		return nil
	}
	var out []kialoParent
	seen := map[string]bool{}
	for _, e := range entries {
		var id, rel string
		if !isText(e["claim_id"], &id) || seen[id] {
			continue
		}
		isText(e["relation"], &rel)
		seen[id] = true
		out = append(out, kialoParent{id, rel})
	}
	return out
}

// ParentShown is a Kialo parent of a claim as the claim's review shows it:
// the parent, whether it is the claim's main link (its first Kialo parent) or
// a second one, the claim's relation to it, and its entry in the parents file.
type ParentShown struct {
	ID       string
	Main     bool
	Relation string
	Entry    ParentEntry
}

// For returns the Kialo parents of the item that the file names, in the
// item's order, and the ids of those it does not name.
func (p *Parents) For(it *Item) (shown []ParentShown, missing []string) {
	for k, kp := range kialoParents(it) {
		e, ok := p.Entries[kp.ID]
		if !ok {
			missing = append(missing, kp.ID)
			continue
		}
		shown = append(shown, ParentShown{ID: kp.ID, Main: k == 0, Relation: kp.Relation, Entry: e})
	}
	return shown, missing
}

// shownDigests is what a review records of the parents it showed: each
// parent's record digest, or ParentHeld.
func shownDigests(shown []ParentShown) map[string]string {
	out := map[string]string{}
	for _, s := range shown {
		if s.Entry.Held != "" {
			out[s.ID] = ParentHeld
		} else {
			out[s.ID] = s.Entry.Digest
		}
	}
	return out
}

// parentBlock is a Kialo parent's block in a review prompt (D161): which link
// it is, and the parent's settled record, or why it has none.
func parentBlock(p ParentShown) string {
	link := "second"
	if p.Main {
		link = "main"
	}
	if p.Entry.Held != "" {
		return fmt.Sprintf("\nThe claim's %s link, to its Kialo parent %s (%s): the parent is not settled, so its record is not shown: %s\n",
			link, p.ID, p.Relation, strings.TrimSpace(p.Entry.Held))
	}
	b, _ := json.MarshalIndent(p.Entry.Record, "", " ")
	return fmt.Sprintf("\nThe claim's %s link, to its Kialo parent %s (%s): the parent's settled record:\n```json\n%s\n```\n", link, p.ID, p.Relation, b)
}

// RecordDigest is the sha256 of a record's canonical JSON (CanonicalJSON), as
// a review records a parent it was shown and converge.py compares it.
func RecordDigest(rec Annotation) (string, error) {
	b, err := CanonicalJSON(rec)
	if err != nil {
		return "", err
	}
	h := sha256.Sum256(b)
	return hex.EncodeToString(h[:]), nil
}

// CanonicalJSON is a JSON value's canonical form, defined once for Go and
// Python: what converge.py's canonical writes, json.dumps(v, sort_keys=True,
// ensure_ascii=False, separators=(',', ':')), in UTF-8, for the value Python's
// json reads from the same text. Object members are sorted by name; a string
// escapes only the quotation mark, the backslash and the control characters
// (\b \f \n \r \t, the others \u00XX); a number written with a point or an
// exponent is a float, written as Python's repr writes it (1.0, 0.85, 1e-05,
// 1e+16), and any other an integer. v holds what encoding/json decodes, with
// numbers as json.Number (UseNumber) or float64.
func CanonicalJSON(v any) ([]byte, error) {
	var b bytes.Buffer
	if err := canonicalTo(&b, v); err != nil {
		return nil, err
	}
	return b.Bytes(), nil
}

func canonicalTo(b *bytes.Buffer, v any) error {
	switch x := v.(type) {
	case nil:
		b.WriteString("null")
	case bool:
		b.WriteString(strconv.FormatBool(x))
	case string:
		pyString(b, x)
	case json.Number:
		s, err := pyNumber(string(x))
		if err != nil {
			return err
		}
		b.WriteString(s)
	case float64:
		b.WriteString(pyFloat(x))
	case int:
		b.WriteString(strconv.Itoa(x))
	case int64:
		b.WriteString(strconv.FormatInt(x, 10))
	case map[string]any:
		keys := make([]string, 0, len(x))
		for k := range x {
			keys = append(keys, k)
		}
		sort.Strings(keys) // UTF-8's byte order is the code points' order, Python's
		b.WriteByte('{')
		for i, k := range keys {
			if i > 0 {
				b.WriteByte(',')
			}
			pyString(b, k)
			b.WriteByte(':')
			if err := canonicalTo(b, x[k]); err != nil {
				return err
			}
		}
		b.WriteByte('}')
	case []any:
		b.WriteByte('[')
		for i, y := range x {
			if i > 0 {
				b.WriteByte(',')
			}
			if err := canonicalTo(b, y); err != nil {
				return err
			}
		}
		b.WriteByte(']')
	default:
		return fmt.Errorf("canonical JSON: a value of type %v", reflect.TypeOf(v))
	}
	return nil
}

// pyString writes a string as Python's json writes it with ensure_ascii=False.
func pyString(b *bytes.Buffer, s string) {
	const hexDigits = "0123456789abcdef"
	b.WriteByte('"')
	for i := 0; i < len(s); i++ {
		switch c := s[i]; c {
		case '"', '\\':
			b.WriteByte('\\')
			b.WriteByte(c)
		case '\b':
			b.WriteString(`\b`)
		case '\f':
			b.WriteString(`\f`)
		case '\n':
			b.WriteString(`\n`)
		case '\r':
			b.WriteString(`\r`)
		case '\t':
			b.WriteString(`\t`)
		default:
			if c < 0x20 {
				b.WriteString(`\u00`)
				b.WriteByte(hexDigits[c>>4])
				b.WriteByte(hexDigits[c&0xf])
			} else {
				b.WriteByte(c)
			}
		}
	}
	b.WriteByte('"')
}

// pyNumber writes a JSON number as Python writes the value its json reads: a
// float (a point or an exponent) as pyFloat, an integer as written, -0 as 0.
func pyNumber(lit string) (string, error) {
	if strings.ContainsAny(lit, ".eE") {
		f, err := strconv.ParseFloat(lit, 64)
		if err != nil {
			return "", fmt.Errorf("canonical JSON: the number %s: %v", lit, err)
		}
		return pyFloat(f), nil
	}
	if lit == "-0" {
		return "0", nil
	}
	if lit == "" {
		return "", fmt.Errorf("canonical JSON: an empty number")
	}
	return lit, nil
}

// pyFloat writes a float as Python's repr does: the shortest digits that read
// back as the value, in positional notation where the decimal point falls
// within 16 places of the first digit (with ".0" where there is no fraction),
// and otherwise as d.ddde±XX.
func pyFloat(f float64) string {
	switch {
	case math.IsNaN(f):
		return "NaN"
	case math.IsInf(f, 1):
		return "Infinity"
	case math.IsInf(f, -1):
		return "-Infinity"
	}
	s := strconv.FormatFloat(f, 'e', -1, 64) // d.ddde±XX, the shortest digits
	sign := ""
	if strings.HasPrefix(s, "-") {
		sign, s = "-", s[1:]
	}
	mant, exp, _ := strings.Cut(s, "e")
	digits := strings.Replace(mant, ".", "", 1)
	e, _ := strconv.Atoi(exp)
	point := e + 1 // where the decimal point falls, counted from the first digit
	switch {
	case point <= -4 || point > 16:
		m := digits[:1]
		if len(digits) > 1 {
			m += "." + digits[1:]
		}
		es := "+"
		if e < 0 {
			es, e = "-", -e
		}
		return fmt.Sprintf("%s%se%s%02d", sign, m, es, e)
	case point <= 0:
		return sign + "0." + strings.Repeat("0", -point) + digits
	case point >= len(digits):
		return sign + digits + strings.Repeat("0", point-len(digits)) + ".0"
	default:
		return sign + digits[:point] + "." + digits[point:]
	}
}
