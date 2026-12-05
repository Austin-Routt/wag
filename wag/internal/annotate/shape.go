package annotate

import (
	"fmt"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"unicode"
)

// shapeErrors is R16's field contract (docs/annotation-records.md §4-§8) on a
// format-2 record, as validate.py's shape pass reads it (shape_errors), with
// its messages: every required field, each of its type; null only where §8
// lists it; a marker only where it is allowed. A record with any of these is
// reported with them alone, and no other record's rule reads it as a target
// (malformed), so that a malformed record is said once, not read as if it
// were well formed.
//
// The dataset gives the claim's Kialo parents and the discussion's thesis;
// without them (no dataset, or a dataset that names no thesis) the rules
// that read them are not checked, as the rest of the check does.
func shapeErrors(a Annotation, d *Dataset) []string {
	var out []string
	bad := func(path, what string) { out = append(out, "R16 "+path+" "+what) }
	num01 := func(v any) bool { f, ok := v.(float64); return ok && f >= 0 && f <= 1 }
	cid, _ := a["kialo_claim_id"].(string)
	var parents [][2]string
	thesisKnown, thesis := false, false
	if d != nil {
		parents = d.kialoParentPairs(cid)
		if t := d.thesisID(); t != "" {
			thesisKnown, thesis = true, cid == t
		}
	}
	if lit, ok := a["literal"].([]any); !ok || len(lit) == 0 || !allOf(lit, pyIsText) {
		bad("literal", "is not a list of the claim's propositions")
	}
	if rv, has := a["retired"]; has {
		list, ok := rv.([]any)
		for _, x := range list {
			s, _ := x.(string)
			if m := instanceID.FindStringSubmatch(s); m == nil || m[1] != cid {
				ok = false
			}
		}
		if !ok {
			bad("retired", fmt.Sprintf("is not a list of ids of %s's instances", cid))
		}
	}
	insts, ok := a["instances"].([]any)
	if !ok || len(insts) == 0 || !allOf(insts, isObject) {
		bad("instances", "is not a list of instances (at least one)")
		insts = nil
	}
	for n, x := range insts {
		in := x.(map[string]any)
		where := fmt.Sprintf("instances[%d]", n)
		if pyIsText(in["id"]) {
			where = in["id"].(string)
		} else {
			bad(where+".id", "is not an instance id")
		}
		if _, ok := in["primary"].(bool); !ok {
			bad(where+".primary", "is not true or false")
		}
		if cx, has := in["context"]; has && !pyIsText(cx) {
			bad(where+".context", "is not a context id")
		}
		sc, ok := in["scheme"].(map[string]any)
		if !ok {
			bad(where+".scheme", "is not an object")
			continue
		}
		if !pyIsText(sc["walton_id"]) {
			bad(where+".scheme.walton_id", "is not a scheme id, other or none")
		}
		for _, k := range []string{"compendium", "wag_id"} {
			if v, has := sc[k]; !has || !(v == nil || pyIsText(v)) {
				bad(where+".scheme."+k, "is not text, or null when there is none")
			}
		}
		if f, ok := sc["fit"].(string); !ok || !fits[f] {
			bad(where+".scheme.fit", fmt.Sprintf("is %s: explicit, reconstructed, fragment or none", pyRepr(sc["fit"])))
		}
		if !num01(sc["confidence"]) {
			bad(where+".scheme.confidence", "is not a number from 0 to 1")
		}
		if _, ok := sc["alternatives"].([]any); !ok {
			bad(where+".scheme.alternatives", "is not a list")
		}
		if bm, ok := in["bindings"].(map[string]any); !ok {
			bad(where+".bindings", "is not an object")
		} else {
			for _, v := range sortedKeys(bm) {
				if x := bm[v]; !(pyIsText(x) || isMarker(x, "unstated") && sc["fit"] == "fragment") {
					bad(where+".bindings."+v, fmt.Sprintf(`is %s: an atom, or in a fragment {"unstated": why}`, pyRepr(x)))
				}
			}
		}
		if ps, ok := in["premises"].([]any); !ok || !allOf(ps, isObject) {
			bad(where+".premises", "is not a list of premises")
		} else {
			for k, y := range ps {
				pm := y.(map[string]any)
				at := fmt.Sprintf("%s.premises[%d]", where, k)
				if r := pm["role"]; r != "premise" && r != "assumption" && r != "exception" {
					bad(at+".role", "is "+pyRepr(r))
				}
				if !pyIsText(pm["formula"]) {
					bad(at+".formula", "is not a formula")
				}
				if _, ok := pm["en"].(string); !ok {
					bad(at+".en", "is not text")
				}
				if s := pm["status"]; s != "explicit" && s != "inferred" && s != "supplied" {
					bad(at+".status", fmt.Sprintf("is %s: explicit, inferred or supplied", pyRepr(s)))
				}
			}
		}
		cm, ok := in["conclusion"].(map[string]any)
		f, hasF := cm["formula"]
		_, enText := cm["en"].(string)
		switch {
		case !ok || !hasF || !enText:
			bad(where+".conclusion", "is not an object with a formula and its English")
		case !(pyIsText(f) || f == nil):
			bad(where+".conclusion.formula", "is not a formula, or null")
		case f == nil && sc["walton_id"] != "other" && sc["walton_id"] != "none" && sc["fit"] != "fragment":
			bad(where+".conclusion.formula", "is null, which only other, none and a fragment whose conclusion is unstated may be")
		}
		for _, k := range []string{"label", "note", "comparison"} {
			if v, has := in[k]; has {
				if _, ok := v.(string); !ok {
					bad(where+"."+k, "is not text")
				}
			}
		}
		if by, has := in["by"]; has && by != "the discussion" {
			bad(where+".by", fmt.Sprintf(`is %s: only "the discussion" (an instance that is not the claim's own; D096), or no by at all`, pyRepr(by)))
		}
	}
	if r, ok := a["role"].(map[string]any); !ok {
		bad("role", "is not an object")
	} else {
		kind := r["kind"]
		if k, ok := kind.(string); !ok || !roles[k] {
			bad("role.kind", fmt.Sprintf("is %s, not one of the guidelines' roles", pyRepr(kind)))
		}
		if mv, has := r["move"]; has && mv != "side_effect" && mv != "alternative_means" {
			bad("role.move", fmt.Sprintf("is %s: side_effect or alternative_means", pyRepr(mv)))
		}
		cq, hasCQ := r["cq"]
		switch {
		case !hasCQ:
			bad("role.cq", "is missing (null when the role is not cq_answer)")
		case kind == "cq_answer" && !pyIsText(cq):
			bad("role.cq", "names no question, but the role is cq_answer")
		case kind != "cq_answer" && cq != nil:
			bad("role.cq", fmt.Sprintf("is %s: null, as the role is not cq_answer", pyRepr(cq)))
		}
		pol, hasP := r["polarity"]
		switch {
		case !hasP:
			bad("role.polarity", "is missing")
		case thesisKnown && thesis && pol != nil:
			bad("role.polarity", "is not null: the thesis has no polarity")
		case thesisKnown && !thesis && pol != "for" && pol != "against", !thesisKnown && pol != nil && pol != "for" && pol != "against":
			bad("role.polarity", fmt.Sprintf("is %s: for or against, null only for the thesis", pyRepr(pol)))
		}
		if !num01(r["confidence"]) {
			bad("role.confidence", "is not a number from 0 to 1")
		}
	}
	if t, ok := a["target"].(map[string]any); !ok {
		bad("target", "is not an object")
	} else {
		if _, has := t["re_parented"]; has {
			bad("target.re_parented", "is recorded: it is derived from the target, not recorded")
		}
		for _, k := range []string{"kialo_parent", "kialo_relation", "actual"} {
			if _, has := t[k]; !has {
				bad("target."+k, "is missing (null only for the thesis)")
			}
		}
		actual, isMap := t["actual"].(map[string]any)
		switch {
		case !thesisKnown:
			if isMap && len(actual) > 0 {
				for _, e := range targetShape(actual, "claim") {
					out = append(out, "R16 target.actual"+e)
				}
			}
		case thesis:
			if t["kialo_parent"] != nil || t["kialo_relation"] != nil || t["actual"] != nil {
				bad("target", "is not null: the thesis has no target (its kialo_parent, kialo_relation and actual are null)")
			}
		default:
			var claim, relation any
			if len(parents) > 0 {
				claim, relation = parents[0][0], parents[0][1]
			}
			if t["kialo_parent"] != claim {
				bad("target.kialo_parent", fmt.Sprintf("is %s, not %s", pyRepr(t["kialo_parent"]), pyRepr(claim)))
			}
			if t["kialo_relation"] != relation {
				bad("target.kialo_relation", fmt.Sprintf("is %s, not %s", pyRepr(t["kialo_relation"]), pyRepr(relation)))
			}
			if !isMap || len(actual) == 0 {
				bad("target.actual", fmt.Sprintf("is %s: only the thesis has no actual target", pyRepr(t["actual"])))
			} else {
				for _, e := range targetShape(actual, "claim") {
					out = append(out, "R16 target.actual"+e)
				}
			}
		}
		others, isList := t["other_kialo_parents"].([]any)
		if _, recorded := t["other_kialo_parents"]; d != nil {
			if len(parents) > 1 && !isList {
				bad("target.other_kialo_parents", "is missing: the claim has more than one Kialo parent (R7)")
			}
			if len(parents) <= 1 && recorded {
				bad("target.other_kialo_parents", "is recorded, but the claim has one Kialo parent or none (R7)")
			}
		}
		for k, x := range others {
			o, ok := x.(map[string]any)
			if rel := o["relation"]; !ok || !pyIsText(o["claim_id"]) || rel != "pro" && rel != "con" {
				bad(fmt.Sprintf("target.other_kialo_parents[%d]", k), "needs claim_id and relation (pro or con)")
			} else if _, has := o["part"]; has {
				for _, e := range targetShape(o, "claim_id") {
					out = append(out, fmt.Sprintf("R16 target.other_kialo_parents[%d]%s", k, e))
				}
			}
		}
		// D115: a gold may list the readings it accepts beside its own
		// target; an annotator's record gives one target, or marks it
		// unresolved. A gold's record is one with an adjudication (validate.py
		// reads the file's annotator, which a record does not carry).
		if acc, has := t["accepted"]; has {
			_, gold := a["adjudication"]
			list, isList := acc.([]any)
			switch {
			case !gold:
				bad("target.accepted", "is a gold's field: an annotator gives one target, or marks it unresolved (D115)")
			case thesis || !isList || len(list) == 0:
				bad("target.accepted", "is not a list of the readings the gold accepts beside its target (D115)")
			default:
				for k, x := range list {
					at := fmt.Sprintf("target.accepted[%d]", k)
					o, ok := x.(map[string]any)
					if !ok || !hasExactly(o, "claim", "instance", "part", "formula", "cq", "why") {
						bad(at, "needs exactly claim, instance, part, formula, cq and why (D115)")
						continue
					}
					if isMarker(o["instance"], "unresolved") || isMarker(o["part"], "unresolved") || isMarker(o["formula"], "unresolved") {
						bad(at, "is unresolved: an accepted reading names its target (D115)")
						continue
					}
					for _, e := range targetShape(o, "claim") {
						out = append(out, "R16 "+at+e)
					}
					if !(o["cq"] == nil || pyIsText(o["cq"])) {
						bad(at+".cq", "is not a question's label, or null when the reading answers none")
					}
					if !pyIsText(o["why"]) {
						bad(at+".why", "does not say the reading in words")
					}
				}
			}
		}
	}
	ev, ok := a["evidence"].(map[string]any)
	st, _ := ev["status"].(string)
	urls, isList := ev["urls"].([]any)
	if !ok || !evidence[st] || !isList || !allOf(urls, isString) {
		bad("evidence", "needs status (source, definition, example or assertion) and a list of urls (empty when it cites none)")
	}
	if ch, ok := a["challenges"].([]any); !ok || !allOf(ch, isObject) {
		bad("challenges", "is not a list of challenges")
	} else {
		for k, x := range ch {
			c := x.(map[string]any)
			at := fmt.Sprintf("challenges[%d]", k)
			for _, key := range []string{"cq", "wag_cq"} {
				if v, has := c[key]; !has || !(v == nil || pyIsText(v)) {
					bad(at+"."+key, "is not a question's label, or null when there is none")
				}
			}
			if !pyIsText(c["type"]) {
				bad(at+".type", "is not a type")
			}
			if !pyIsText(c["instance"]) {
				bad(at+".instance", "names no instance")
			}
			if f, has := c["formula"]; !has || !(f == nil || pyIsText(f)) {
				bad(at+".formula", "is not a formula, or null for the whole instance")
			}
		}
	}
	no, _ := a["notes"].(map[string]any)
	cp, hasCP := no["candidate_pattern"]
	if _, ok := no["text"].(string); !ok || !hasCP || !(cp == nil || pyIsText(cp)) {
		bad("notes", "needs text and candidate_pattern (null when it names none)")
	}
	// Change 3's narrative form (D133, K18): optional, since gold v1 has none;
	// when given, one of the four forms whose count ranks the story family
	// after the pilot. Null is not one of them.
	if nf, has := a["narrative_form"]; has {
		if s, ok := nf.(string); !ok || !narrativeForms[s] {
			bad("narrative_form", fmt.Sprintf("is %s: story, anecdote, example or none (D133)", pyRepr(nf)))
		}
	}
	// Change 3's proposed atoms (D142, as amended): an object from each atom
	// the record proposes to its English, there only when it proposes one.
	// Whether the lexicon has a proposed atom is the atoms' rule
	// (checkValidatorRules), which reads the lexicon.
	if pa, has := a["proposed_atoms"]; has {
		m, ok := pa.(map[string]any)
		if !ok || len(m) == 0 {
			bad("proposed_atoms", "is not an object of the atoms the record proposes, each with its English, there only when it proposes one (D142)")
		}
		for _, k := range sortedKeys(m) {
			if !proposedAtom.MatchString(k) {
				bad("proposed_atoms", fmt.Sprintf("names %s, which is not an atom: a lower-case letter, then lower-case letters, digits or _ (D142)", pyRepr(k)))
			}
			if !pyIsText(m[k]) {
				bad("proposed_atoms", fmt.Sprintf("gives %s no English: each proposed atom has its gloss (D142)", pyRepr(k)))
			}
		}
	}
	return out
}

// narrativeForms are the narrative forms an item may name (D133; change 3,
// the build spec of revision 3, §1.7).
var narrativeForms = map[string]bool{"story": true, "anecdote": true, "example": true, "none": true}

// proposedAtom is an atom a record may propose (D142, as amended): read whole,
// \z being the text's end, as validate.py's fullmatch reads it (Python's $
// also matches before a final newline).
var proposedAtom = regexp.MustCompile(`\A[a-z][a-z0-9_]*\z`)

// targetShape is R16 for one exact target (validate.py's target_shape): its
// claim, instance, part and formula.
func targetShape(t map[string]any, claimKey string) []string {
	var out []string
	if !pyIsText(t[claimKey]) {
		out = append(out, "."+claimKey+" is not a claim")
	}
	ref, part := t["instance"], t["part"]
	if !(pyIsText(ref) || isMarker(ref, "unresolved")) {
		out = append(out, `.instance is not an instance id, or {"unresolved": why}`)
	}
	if part != "premise" && part != "exception" && part != "conclusion" && part != "inference" && !isMarker(part, "unresolved") {
		out = append(out, fmt.Sprintf(`.part is %s: premise, exception, conclusion, inference, or {"unresolved": why}`, pyRepr(part)))
	}
	f, hasF := t["formula"]
	switch {
	case !hasF:
		out = append(out, ".formula is missing (null for an inference, §8)")
	case part == "inference":
		if f != nil {
			out = append(out, ".formula is not null: an inference target has no formula")
		}
	case !(pyIsText(f) || isMarker(f, "unresolved")):
		out = append(out, `.formula is not a formula, or {"unresolved": why}`)
	}
	return out
}

// malformed tells whether the annotator's record of a claim breaks the field
// contract: validate.py says so once, and no rule reads it as a target.
func malformed(set map[string]Annotation, claim string, d *Dataset) bool {
	t := set[claim]
	return t != nil && len(shapeErrors(t, d)) > 0
}

func allOf(xs []any, f func(any) bool) bool {
	for _, x := range xs {
		if !f(x) {
			return false
		}
	}
	return true
}

func isObject(x any) bool { _, ok := x.(map[string]any); return ok }

func isString(x any) bool { _, ok := x.(string); return ok }

func hasExactly(m map[string]any, keys ...string) bool {
	if len(m) != len(keys) {
		return false
	}
	for _, k := range keys {
		if _, ok := m[k]; !ok {
			return false
		}
	}
	return true
}

func sortedKeys(m map[string]any) []string {
	out := make([]string, 0, len(m))
	for k := range m {
		out = append(out, k)
	}
	sort.Strings(out)
	return out
}

// pyRepr is a value as validate.py prints it with !r (Python's repr): a
// string quoted as Python quotes it, None, True and False, a number, and a
// list or an object of these (an object's keys sorted: Python keeps the
// file's order, which a decoded record does not).
func pyRepr(x any) string {
	switch t := x.(type) {
	case string:
		return pyQuote(t)
	case []any:
		parts := make([]string, len(t))
		for i, y := range t {
			parts[i] = pyRepr(y)
		}
		return "[" + strings.Join(parts, ", ") + "]"
	case map[string]any:
		parts := make([]string, 0, len(t))
		for _, k := range sortedKeys(t) {
			parts = append(parts, pyQuote(k)+": "+pyRepr(t[k]))
		}
		return "{" + strings.Join(parts, ", ") + "}"
	}
	return pyText(x)
}

// pyQuote is a string as Python's repr writes it.
func pyQuote(s string) string {
	q := '\''
	if strings.ContainsRune(s, '\'') && !strings.ContainsRune(s, '"') {
		q = '"'
	}
	var b strings.Builder
	b.WriteRune(q)
	for _, r := range s {
		switch {
		case r == '\\' || r == q:
			b.WriteRune('\\')
			b.WriteRune(r)
		case r == '\n':
			b.WriteString(`\n`)
		case r == '\r':
			b.WriteString(`\r`)
		case r == '\t':
			b.WriteString(`\t`)
		case r < 0x20 || r == 0x7f:
			b.WriteString(`\x` + strconv.FormatInt(int64(r)+0x100, 16)[1:])
		case r >= 0x80 && !unicode.IsPrint(r):
			// Python escapes every character that is not printable: the
			// Unicode "Other" and "Separator" categories but the ASCII space,
			// as Go's IsPrint reads them (the review of 3 December 2026,
			// finding 6: a no-break space was written as itself).
			switch {
			case r < 0x100:
				fmt.Fprintf(&b, `\x%02x`, r)
			case r < 0x10000:
				fmt.Fprintf(&b, `\u%04x`, r)
			default:
				fmt.Fprintf(&b, `\U%08x`, r)
			}
		default:
			b.WriteRune(r)
		}
	}
	b.WriteRune(q)
	return b.String()
}
