package annotate

import (
	"bytes"
	"encoding/json"
	"fmt"
	"reflect"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"unicode"

	"gopkg.in/yaml.v2"
)

// The rules of docs/kialo-batch2/validate.py that the Go check lacked until
// 2026-12-03 (the review of 3 December, §5: a run counted as valid answers
// that the full validator refuses), with R16's field contract (shape.go). On
// a format-2 annotation that keeps the field contract:
//   - R16: an instance names the game's scheme that plays its walton.yml
//     scheme (wag_id), or null when the game plays none; none has fit none;
//   - R4 (D039): a cause_to_effect instance has its has_occurred premise, and
//     its cause is not an action the case deliberates, nor one a modal step
//     of the claim says only may occur (both are cause_to_effect_modal's);
//   - R9 (D075, D089): a better_means instance that is not a fragment
//     compares two actions, records its comparison and, as the claim's
//     primary instance, has its target's goal premise;
//   - R11 (D075): a claim whose primary instance is an answer scheme is at an
//     exception, or is a fragment that backs a premise;
//   - R22 (D138, D147; since R3.1): an attack's primary instance concludes
//     against its target, a conclusion or premise of its target's instance:
//     the formula's negation, or of an evaluation its contrary; a bare
//     assertion (none) at a premise its own statement, never that premise;
//   - R24 (guidelines §3.2; D024, D186; since round 3 of change 6's D047
//     review): a conclusion of the rule family is about one case: no
//     instance binds exception_to_rule's S, or the bridge from an
//     exceptional case's C, for another case than the one an instance of
//     the record or of the annotator's other records binds it for;
//   - R25 (D011; guidelines §8 item 6; since the same round): a bridge from
//     popular opinion, or a supplied premise reason_in_favor(A), has its
//     parent: a secondary popular_opinion instance of the record that
//     concludes it;
//   - R26 (D138; guidelines §6 item 3, §8 R6.1), when it is asked for
//     (Collection.D138Steps, validate.py's --d138-steps): a backing or an
//     amendment takes no generic step over its own argument, so its primary
//     instance is no defeasible_modus_ponens or other step from the
//     conclusion of another of its instances that has a scheme of its own.
//     validate.py reports it when it is not asked for; this check, whose
//     every finding is a problem, does not check it then;
//   - every atom of its formulas and bindings is an atom of the lexicon, or
//     one the record proposes with its English (D142, as amended; change 3),
//     and no atom it proposes is the lexicon's;
//   - a challenge names a question of the game, if any;
//   - R2 for a role's question: at a target's premise or exception, a claim
//     is a cq_answer exactly when a question of the target's scheme is about
//     that formula, and its question is one of those (the game's where the
//     game asks any there, else the book's);
//   - R10: a challenge names an instance of its own or of its target's, and
//     a formula of that instance (or none, for the whole instance);
//   - R2 for a challenge: the game's question it names is one the game asks
//     of the instance's scheme, and where the game asks questions at its
//     formula, one of those; it names one where the game asks any there.
//
// They read what validate.py reads: the lexicon, walton.yml, the case, the
// game's schemes.json, critical_questions.json and edges.json, and the book's
// questions as questions.json has them (generated from links.json as
// validate.py's R2 reads it); those that read the game's or the book's files
// need a dataset that has them all. The messages are validate.py's, without
// its claim prefix.
//
// Where they read another claim's annotation (a target's instance), they
// read the annotator's own (set), as the rest of the check does: a target
// claim not annotated yet is not checked (a run checks each answer when it
// is made), nor is one whose record breaks the field contract (malformed).
// What validate.py does that this check does not: it reads a walton.yml id
// renamed since (id-migrations.json) as its new one, where this check says
// that the old id is not a scheme of walton.yml; it checks a gold's own
// rules (its pins, adjudications, verifications (R17), its English (R21) and
// its accepted readings' targets); it checks R20's rules that read the whole
// file on any file, where this check reads them once every claim is
// annotated (checkDiscussionBatch); and it words some messages of a
// well-formed record otherwise.

// validatorData is what the rules read of a dataset, parsed once.
type validatorData struct {
	// What the dataset's files allow (loadValidatorData): the atoms, an
	// unknown game question, the game's schemes (wag_id), and R2.
	lexOK, cqOK, schemesOK, askOK bool
	lexicon                       map[string]bool
	nullary                       map[string]bool // walton.yml's predicates of no argument: formulas, not atoms
	gameCQ                        map[string]bool // the game's critical questions
	gameOf                        map[string]string
	// The questions the game asks of the scheme that plays each walton.yml
	// scheme, those it asks at its conclusion, and where it asks each: its
	// locus and its pattern's predicate ("" for none).
	gameCQs  map[string]map[string]bool
	conclCQs map[string]map[string]bool
	placeOf  map[[2]string][2]string
	// cqPred: a walton id, then a formula's cq key, then the questions about
	// it: the game's (an edge with a pattern) and the book's (questions.json).
	cqPred map[string]map[string][]cqAt
}

type cqAt struct {
	game         bool
	label, locus string
}

func loadValidatorData(d *Dataset) *validatorData {
	res := map[string]string{}
	for _, r := range d.Resources {
		res[r.Name] = r.Text
	}
	v := &validatorData{lexicon: map[string]bool{}, nullary: map[string]bool{}, gameCQ: map[string]bool{}, gameOf: map[string]string{},
		gameCQs: map[string]map[string]bool{}, conclCQs: map[string]map[string]bool{}, placeOf: map[[2]string][2]string{},
		cqPred: map[string]map[string][]cqAt{}}
	// Each rule reads its own files, so a dataset that lacks one loses only
	// the rules that read it (the independent review of 3 December 2026,
	// finding 7): the atoms read the lexicon and walton.yml, an unknown
	// question the game's questions, R2 and wag_id the game's schemes, edges
	// and question map; R10 reads none.
	if lx, ok := res["lexicon.json"]; ok {
		var lex map[string]json.RawMessage
		var w struct {
			Language map[string]any `yaml:"language"`
		}
		if wy, ok := res["walton.yml"]; ok && json.Unmarshal([]byte(lx), &lex) == nil && yaml.Unmarshal([]byte(wy), &w) == nil {
			for k := range lex {
				v.lexicon[k] = true
			}
			for k := range w.Language {
				if p, ok := strings.CutSuffix(k, "/0"); ok {
					v.nullary[p] = true
				}
			}
			v.lexOK = true
		}
	}
	if cq, ok := res["critical_questions.json"]; ok {
		var cqs map[string]json.RawMessage
		if json.Unmarshal([]byte(cq), &cqs) == nil {
			for k := range cqs {
				v.gameCQ[k] = true
			}
			v.cqOK = true
		}
	}
	// schemes.json in its order: GAME_OF keeps the last game scheme that
	// plays a walton id, as a Python dict built in that order does.
	sj, ok := res["schemes.json"]
	if !ok {
		return v
	}
	ids, err := objectKeys([]byte(sj))
	if err != nil {
		return v
	}
	var schemes map[string]struct {
		CarneadesID string `json:"carneades_id"`
	}
	if json.Unmarshal([]byte(sj), &schemes) != nil {
		return v
	}
	w2 := map[string]string{}
	for _, k := range ids {
		w2[k] = schemes[k].CarneadesID
		v.gameOf[schemes[k].CarneadesID] = k
	}
	v.schemesOK = true
	var edges struct {
		Ask []struct {
			Scheme  string  `json:"scheme"`
			CQ      string  `json:"cq"`
			Locus   string  `json:"locus"`
			Pattern *string `json:"pattern"`
		} `json:"ask_edges"`
	}
	var qm struct {
		Schemes map[string]struct {
			Questions []struct {
				Q  string     `json:"q"`
				At [][]string `json:"at"`
			} `json:"questions"`
		} `json:"schemes"`
	}
	ej, ok1 := res["edges.json"]
	qj, ok2 := res["questions.json"]
	if !ok1 || !ok2 || json.Unmarshal([]byte(ej), &edges) != nil || json.Unmarshal([]byte(qj), &qm) != nil {
		return v
	}
	add := func(m map[string]map[string]bool, k, x string) {
		if m[k] == nil {
			m[k] = map[string]bool{}
		}
		m[k][x] = true
	}
	for _, e := range edges.Ask {
		wid := w2[e.Scheme]
		add(v.gameCQs, wid, e.CQ)
		if e.Locus == "conclusion" {
			add(v.conclCQs, wid, e.CQ)
		}
		pred := ""
		if e.Pattern != nil {
			_, pred, _ = parseFormula(*e.Pattern)
			v.addCQ(wid, cqKey(*e.Pattern), cqAt{game: true, label: e.CQ, locus: e.Locus})
		}
		v.placeOf[[2]string{wid, e.CQ}] = [2]string{e.Locus, pred}
	}
	for wid, s := range qm.Schemes {
		for _, q := range s.Questions {
			for _, at := range q.At {
				if len(at) == 2 {
					v.addCQ(wid, cqKey(at[0]), cqAt{label: q.Q, locus: at[1]})
				}
			}
		}
	}
	v.askOK = true
	return v
}

// objectKeys is a JSON object's keys in their order.
func objectKeys(b []byte) ([]string, error) {
	dec := json.NewDecoder(bytes.NewReader(b))
	if t, err := dec.Token(); err != nil || t != json.Delim('{') {
		return nil, fmt.Errorf("not an object")
	}
	var out []string
	for dec.More() {
		t, err := dec.Token()
		if err != nil {
			return nil, err
		}
		k, _ := t.(string)
		out = append(out, k)
		var skip json.RawMessage
		if err := dec.Decode(&skip); err != nil {
			return nil, err
		}
	}
	return out, nil
}

// addCQ adds a question about a formula once (validate.py's sets).
func (v *validatorData) addCQ(wid, key string, q cqAt) {
	if v.cqPred[wid] == nil {
		v.cqPred[wid] = map[string][]cqAt{}
	}
	for _, x := range v.cqPred[wid][key] {
		if x == q {
			return
		}
	}
	v.cqPred[wid][key] = append(v.cqPred[wid][key], q)
}

// labels are the questions' labels, the game's or the book's, sorted.
func labels(qs []cqAt, game bool) []string {
	var out []string
	for _, q := range qs {
		if q.game == game {
			out = append(out, q.label)
		}
	}
	sort.Strings(out)
	return out
}

var predicateCall = regexp.MustCompile(`^([a-z_][A-Za-z0-9_\-]*)\((.*)\)$`)

// parseFormula is validate.py's parse: a formula's negation, its predicate
// ("" for none) and its arguments (the formula itself when it has no
// predicate).
func parseFormula(f string) (neg bool, pred string, args []string) {
	f = pyStrip(f)
	if strings.HasPrefix(f, "¬") {
		neg, f = true, strings.TrimPrefix(f, "¬")
	}
	m := predicateCall.FindStringSubmatch(f)
	if m == nil {
		return neg, "", []string{f}
	}
	return neg, m[1], splitArgs(m[2])
}

// splitArgs is validate.py's split_args: the arguments of a predicate, split
// at its commas outside parentheses.
func splitArgs(s string) []string {
	var out []string
	depth, cur := 0, strings.Builder{}
	for _, ch := range s {
		if ch == ',' && depth == 0 {
			out = append(out, pyStrip(cur.String()))
			cur.Reset()
			continue
		}
		if ch == '(' {
			depth++
		}
		if ch == ')' {
			depth--
		}
		cur.WriteRune(ch)
	}
	if cur.Len() > 0 {
		out = append(out, pyStrip(cur.String()))
	}
	return out
}

// atomsOf is validate.py's atoms: the atoms a formula names.
func (v *validatorData) atomsOf(f string) []string {
	_, p, args := parseFormula(f)
	if p == "" {
		if v.nullary[args[0]] {
			return nil
		}
		return []string{args[0]}
	}
	var out []string
	for _, a := range args {
		if strings.Contains(a, "(") || strings.HasPrefix(a, "¬") {
			out = append(out, v.atomsOf(a)...)
		} else {
			out = append(out, a)
		}
	}
	return out
}

// cqKey is where R2 looks a formula's questions up: its predicate, or, for a
// formula of no arguments, the formula itself; read without negation and
// without spaces.
func cqKey(f string) string {
	_, p, args := parseFormula(compact(f))
	if p != "" {
		return p
	}
	return args[0]
}

// pyStrip is Python's str.strip(): Go's spaces and U+001C to U+001F.
func pyStrip(s string) string {
	return strings.TrimFunc(s, func(r rune) bool { return unicode.IsSpace(r) || r >= 0x1c && r <= 0x1f })
}

// pyIsText is validate.py's text: a string that is not blank.
func pyIsText(x any) bool {
	s, ok := x.(string)
	return ok && pyStrip(s) != ""
}

// pyTruthy is a value as Python's if reads it.
func pyTruthy(x any) bool {
	switch t := x.(type) {
	case nil:
		return false
	case bool:
		return t
	case string:
		return t != ""
	case float64:
		return t != 0
	case []any:
		return len(t) > 0
	case map[string]any:
		return len(t) > 0
	}
	return true
}

// pyText is a value as validate.py prints it in an f-string (str).
func pyText(x any) string {
	switch t := x.(type) {
	case nil:
		return "None"
	case string:
		return t
	case bool:
		if t {
			return "True"
		}
		return "False"
	case float64:
		if t == float64(int64(t)) {
			return strconv.FormatInt(int64(t), 10) // a JSON integer is a Python int
		}
		return strconv.FormatFloat(t, 'g', -1, 64)
	}
	return jsonText(x)
}

// pyList is a list of labels as validate.py prints one.
func pyList(xs []string) string {
	q := make([]string, len(xs))
	for i, x := range xs {
		q[i] = pyRepr(x)
	}
	return "[" + strings.Join(q, ", ") + "]"
}

func contains(xs []string, x string) bool {
	for _, y := range xs {
		if y == x {
			return true
		}
	}
	return false
}

// answerSchemes are the answer schemes (D075), validate.py's ANSWER_SCHEMES:
// each concludes an exception of another scheme, so R11 places a claim whose
// primary instance is one at an exception, and R22 leaves its conclusion to
// R8. Both rules read this one list; until the review of 24 December 2026
// (CODE-1) each kept its own, and both lacked change 6's
// bridge_from_exceptional_case, which validate.py has.
// TestAnswerSchemesAreValidatePys holds the list to validate.py's.
var answerSchemes = []string{"bad_outweighs_good", "good_outweighs_bad", "better_means", "finding_out_first",
	"factor_interference", "slight_consequence", "relevant_difference", "better_course",
	"bridge_from_exceptional_case", "greater_good"}

// isAnswerScheme reports whether a walton.yml scheme is an answer scheme.
func isAnswerScheme(walton string) bool { return contains(answerSchemes, walton) }

// lookupTarget is the instance a target names, as checkTarget reads it: an
// instance id of the target claim, in the annotator's own annotation of that
// claim; nil if it is none, or the claim is not annotated, or its record
// breaks the field contract (malformed).
func lookupTarget(set map[string]Annotation, claim string, ref any, d *Dataset) map[string]any {
	id, ok := ref.(string)
	if !ok || id == "" {
		return nil
	}
	if m := instanceID.FindStringSubmatch(id); m == nil || m[1] != claim || set[claim] == nil || malformed(set, claim, d) {
		return nil
	}
	return targetInstance(set, claim, id)
}

// checkValidatorRules is the rules above, on a format-2 annotation.
func (c *Collection) checkValidatorRules(a Annotation, d *Dataset, set map[string]Annotation) []string {
	var out []string
	add := func(f string, x ...any) { out = append(out, fmt.Sprintf(f, x...)) }
	insts, _ := a["instances"].([]any)
	tg, _ := a["target"].(map[string]any)
	act, _ := tg["actual"].(map[string]any)
	others, _ := tg["other_kialo_parents"].([]any)
	challenges, _ := a["challenges"].([]any)
	r, _ := a["role"].(map[string]any)
	var cs *Case
	if d != nil {
		cs = d.Case
	}
	v := d.validatorData()
	// The claim's target instance, as validate.py's R9 reads it.
	var tp map[string]any
	if len(act) > 0 {
		claim, _ := act["claim"].(string)
		tp = lookupTarget(set, claim, act["instance"], d)
	}

	for _, x := range insts {
		in, _ := x.(map[string]any)
		sc, _ := in["scheme"].(map[string]any)
		wid, _ := sc["walton_id"].(string)
		iid := any("?")
		if id, ok := in["id"]; ok {
			iid = id
		}
		// R16: the game's scheme that plays the instance's, or null.
		if got, has := sc["wag_id"]; has && v.schemesOK {
			want, plays := v.gameOf[wid]
			if plays && got != want || !plays && got != nil {
				how := "with none (null)"
				if plays {
					how = "as " + want
				}
				add("R16 the scheme of %s names the game's scheme %s, but the game plays %s %s", pyText(iid), pyRepr(got), wid, how)
			}
		}
		if wid == "none" && sc["fit"] != "none" {
			add("none scheme with fit %s", pyText(sc["fit"]))
		}
		// R4 (D039): an occurred cause.
		if _, known := c.schemes[wid]; known && wid == "cause_to_effect" {
			ps, _ := in["premises"].([]any)
			occurred := false
			for _, y := range ps {
				pm, _ := y.(map[string]any)
				f, _ := pm["formula"].(string)
				occurred = occurred || strings.HasPrefix(f, "has_occurred(")
			}
			bm, _ := in["bindings"].(map[string]any)
			e1, isText := bm["E1"].(string)
			modal := false
			for _, y := range insts {
				o, _ := y.(map[string]any)
				osc, _ := o["scheme"].(map[string]any)
				ob, _ := o["bindings"].(map[string]any)
				if e2, ok := ob["E2"].(string); ok && osc["walton_id"] == "cause_to_effect_modal" && isText && e2 == e1 {
					modal = true
				}
			}
			switch {
			case !occurred:
				add("cause_to_effect lacks has_occurred premise")
			case isText && cs != nil && cs.actorOf[cs.Canon(e1)] != "":
				add("R4 %s has the cause %s, an action the case deliberates, which has not occurred: cause_to_effect_modal (D039)", pyText(iid), e1)
			case isText && modal:
				add("R4 %s has the cause %s, which a modal step of the claim says only may occur: cause_to_effect_modal (D039)", pyText(iid), e1)
			}
		}
		// R9 (D075, D089): a better means.
		if wid == "better_means" && sc["fit"] != "fragment" {
			bm, _ := in["bindings"].(map[string]any)
			canon := func(x any) any {
				if s, ok := x.(string); ok {
					return cs.Canon(s)
				}
				return x
			}
			if reflect.DeepEqual(canon(bm["A2"]), canon(bm["A"])) {
				alias := ""
				if !reflect.DeepEqual(bm["A2"], bm["A"]) {
					alias = fmt.Sprintf(" (%s is its alias)", pyText(bm["A2"]))
				}
				add("R9 better_means compares %s with itself%s", pyText(canon(bm["A"])), alias)
			}
			if cmp := in["comparison"]; cmp != "more surely" && cmp != "sooner" && cmp != "at lower cost" {
				add("R9 better_means records no comparison (more surely, sooner or at lower cost)")
			}
			if p, _ := in["primary"].(bool); p && tp != nil {
				if want, got := goals(tp), goals(in); !equalStrings(got, want) {
					add("R9 better_means goal premise %s is not the answered argument's %s", pyList(got), pyList(want))
				}
			}
		}
	}
	// R25 (D011; proposal D186; guidelines §8 item 6; round 3 of change 6's
	// D047 review, D186 6), as validate.py checks it: popular_opinion, the
	// one scheme of walton.yml that concludes reason_in_favor(A), is the
	// secondary instance of a claim that argues from general acceptance, and
	// the bridge from popular opinion carries its conclusion to A, never
	// counted beside it. So the premise reason_in_favor(A) of a bridge,
	// whatever its status, and a premise or assumption reason_in_favor(A) of
	// any other instance that is supplied, is the conclusion of a secondary
	// popular_opinion instance of the same record, for the same A, read
	// without spaces. Which instance the premise's note names is free text,
	// which no rule reads.
	var pops []int
	for k, x := range insts {
		in, _ := x.(map[string]any)
		if sc, _ := in["scheme"].(map[string]any); sc["walton_id"] == "popular_opinion" {
			pops = append(pops, k)
		}
	}
	for k, x := range insts {
		in, _ := x.(map[string]any)
		sc, _ := in["scheme"].(map[string]any)
		bridge := sc["walton_id"] == "bridge_from_popular_opinion"
		ps, _ := in["premises"].([]any)
		for _, y := range ps {
			pm, _ := y.(map[string]any)
			s, _ := pm["formula"].(string)
			f := compact(s)
			neg, p, args := parseFormula(f)
			if role := pm["role"]; role != "premise" && role != "assumption" || neg || p != "reason_in_favor" || len(args) != 1 {
				continue
			}
			if !bridge && pm["status"] != "supplied" {
				continue
			}
			found, seen := false, []string(nil)
			for _, j := range pops {
				if j == k {
					continue
				}
				o, _ := insts[j].(map[string]any)
				cm, _ := o["conclusion"].(map[string]any)
				g, _ := cm["formula"].(string)
				g = compact(g)
				isPrimary, _ := o["primary"].(bool)
				switch {
				case g == f && !isPrimary:
					found = true
				case g == f:
					seen = append(seen, pyText(o["id"])+", which concludes it, is primary")
				case g == "":
					seen = append(seen, pyText(o["id"])+" concludes nothing")
				default:
					seen = append(seen, pyText(o["id"])+" concludes "+g)
				}
			}
			if found {
				continue
			}
			why := ""
			if len(seen) > 0 {
				why = " (" + strings.Join(seen, "; ") + ")"
			}
			cid := pyText(a["kialo_claim_id"])
			if bridge {
				add("R25 %s is popular opinion's bridge, but no secondary popular_opinion instance of %s concludes its premise %s%s: the bridge carries the reason that the claim's own popular_opinion instance concludes, and is never counted beside it (D011; guidelines §8 item 6)", pyText(in["id"]), cid, f, why)
			} else {
				add("R25 %s's premise %s is supplied, but no secondary popular_opinion instance of %s concludes it%s: popular_opinion is the one scheme that concludes reason_in_favor(A), so a supplied reason for A is the conclusion of the claim's own popular_opinion instance (D011; guidelines §8 item 6)", pyText(in["id"]), f, cid, why)
			}
		}
	}
	// R24 (guidelines §3.2; D024, D186): a conclusion of the rule family is
	// about one case (checkOneCase).
	out = append(out, checkOneCase(a, d, set)...)
	// R11 (D075): an answer scheme's claim is at an exception, or is a
	// fragment that backs a premise.
	if own := primary(a); own != nil {
		osc, _ := own["scheme"].(map[string]any)
		at := func(part string) bool { return len(act) > 0 && act["part"] == part }
		if w, _ := osc["walton_id"].(string); isAnswerScheme(w) {
			if !at("exception") && !(osc["fit"] == "fragment" && at("premise")) {
				add("R11 its primary instance is the answer scheme %s, but it is not at an exception", w)
			}
		}
	}
	// R22 (D138, D147; R3.1, the reviews of revision 3: A E11, B change3 E1;
	// verifier V3, whose prototype it follows): an attack's primary instance
	// concludes against its target exactly, since a reply bears on its target
	// only through an argument that concludes it (D138, after Walton and
	// Gordon 2015, p. 513). A reply against its target (polarity against; not
	// a proposal of another course, an amended action or a backing) at a
	// conclusion or a premise of its target's instance, read as R2 reads it,
	// concludes that formula's negation or, of an evaluation, its contrary, as
	// R20 reads one (contrariesOf). A bare assertion (none) at a premise
	// concludes its own statement, never the formula it attacks: it opposes
	// the premise without an argument, and the replay plays it as a challenge
	// (D147). A claim at an exception is R8's (CheckIn), and so is an answer
	// scheme, which concludes an exception (D075): R11 places it there. A
	// target that R13 refuses is said there. Each defect is said once.
	if kind, _ := r["kind"].(string); len(act) > 0 && r["polarity"] == "against" && kind != "action_amendment" && kind != "alternative_means" && kind != "premise_backing" {
		part, _ := act["part"].(string)
		f, isText := act["formula"].(string)
		claim, _ := act["claim"].(string)
		own := primary(a)
		osc, _ := own["scheme"].(map[string]any)
		w, _ := osc["walton_id"].(string)
		answer := isAnswerScheme(w)
		if ins := lookupTarget(set, claim, act["instance"], d); own != nil && !answer && ins != nil && isText && (part == "conclusion" || part == "premise") && contains(formulasOf(ins, part), compact(f)) {
			tf := compact(f)
			cm, _ := own["conclusion"].(map[string]any)
			got, _ := cm["formula"].(string)
			got = compact(got)
			if osc["walton_id"] == "none" && part == "premise" {
				if got == tf {
					add("R22 a bare assertion (none) at the premise %s concludes that very premise: a bare assertion concludes its own statement, never the formula it attacks (D147)", tf)
				}
			} else {
				negation := "¬" + tf
				if x, ok := strings.CutPrefix(tf, "¬"); ok {
					negation = x
				}
				if want := append([]string{negation}, cs.contrariesOf(tf)...); !contains(want, got) {
					if got == "" {
						got = "nothing"
					}
					add("R22 an attack at the %s %s concludes %s, not %s (D138)", part, tf, got, strings.Join(want, " or "))
				}
			}
		}
	}
	// R26 (D138; guidelines §6 item 3, §8 R6.1), when it is asked for: a
	// backing or an amendment takes no generic step over its own argument
	// (genericStep).
	if c.D138Steps {
		if m := genericStep(a); m != "" {
			out = append(out, m)
		}
	}
	out = append(out, checkDiscussionBatch(a, d, set)...)

	// The atoms of its formulas and bindings (validate.py's step 4), with a
	// lexicon.
	var fs []string
	for _, x := range insts {
		in, _ := x.(map[string]any)
		if in == nil {
			continue
		}
		bm, _ := in["bindings"].(map[string]any)
		keys := make([]string, 0, len(bm))
		for k := range bm {
			keys = append(keys, k)
		}
		sort.Strings(keys)
		for _, k := range keys {
			if s, ok := bm[k].(string); ok && s != "" {
				fs = append(fs, s)
			}
		}
		ps, _ := in["premises"].([]any)
		for _, y := range ps {
			pm, _ := y.(map[string]any)
			if s, ok := pm["formula"].(string); ok {
				fs = append(fs, s)
			}
		}
		cm, _ := in["conclusion"].(map[string]any)
		if s, ok := cm["formula"].(string); ok && s != "" && !c.refusedConclusion(in) {
			fs = append(fs, s)
		}
	}
	if s, ok := act["formula"].(string); ok && s != "" {
		fs = append(fs, s)
	}
	for _, x := range others {
		o, _ := x.(map[string]any)
		if s, ok := o["formula"].(string); ok && s != "" {
			fs = append(fs, s)
		}
	}
	for _, x := range challenges {
		ch, _ := x.(map[string]any)
		if s, ok := ch["formula"].(string); ok && s != "" {
			fs = append(fs, s)
		}
	}
	// An atom outside the lexicon is accepted only when this record proposes
	// it, with its English (D142, as amended; change 3): a proposal is a
	// record's own, so another record's does not admit it. A proposed atom is
	// one the lexicon lacks. The field contract (shape.go) has checked the
	// proposals' shape.
	proposed, _ := a["proposed_atoms"].(map[string]any)
	for _, f := range fs {
		for _, x := range v.atomsOf(f) {
			if _, ok := proposed[x]; v.lexOK && !v.lexicon[x] && !ok {
				add("atom %s is neither in the lexicon nor proposed", x)
			}
		}
	}
	for _, x := range sortedKeys(proposed) {
		if v.lexOK && v.lexicon[x] {
			add("atom %s is proposed, but the lexicon has it: a record proposes only an atom the lexicon lacks (D142)", x)
		}
	}
	for _, x := range challenges {
		ch, _ := x.(map[string]any)
		if q := ch["wag_cq"]; v.cqOK && pyTruthy(q) {
			if s, ok := q.(string); !ok || !v.gameCQ[s] {
				add("unknown game CQ %s", pyText(q))
			}
		}
	}

	// R2 for a role's question at a target's premise or exception: its own
	// target, and each other Kialo parent's that names a part.
	type target struct{ part, formula, kind, cq, claim, ref any }
	var targets []target
	if len(act) > 0 {
		targets = append(targets, target{act["part"], act["formula"], r["kind"], r["cq"], act["claim"], act["instance"]})
	}
	for _, x := range others {
		o, _ := x.(map[string]any)
		if p, ok := o["part"]; ok && (p == "premise" || p == "exception" || p == "conclusion") {
			targets = append(targets, target{p, o["formula"], o["role"], o["cq"], o["claim_id"], o["instance"]})
		}
	}
	for _, t := range targets {
		part, _ := t.part.(string)
		if !v.askOK || part != "premise" && part != "exception" {
			continue
		}
		claim, _ := t.claim.(string)
		ins := lookupTarget(set, claim, t.ref, d)
		f, ok := t.formula.(string)
		if ins == nil || !ok || !contains(formulasOf(ins, part), compact(f)) {
			continue // not read, or R13 says so
		}
		sc, _ := ins["scheme"].(map[string]any)
		twid, _ := sc["walton_id"].(string)
		pred := cqKey(f)
		avail := v.cqPred[twid][pred]
		game, book := labels(avail, true), labels(avail, false)
		kind, _ := t.kind.(string)
		want := game
		if len(want) == 0 {
			want = book
		}
		if len(avail) > 0 && kind != "cq_answer" {
			add("R2 target %s of %s has CQs %s but kind=%s", f, pyText(sc["walton_id"]), pyList(want), pyText(t.kind))
		}
		if len(avail) == 0 && kind == "cq_answer" {
			add("R2 cq_answer but %s.%s has no CQ", pyText(sc["walton_id"]), pred)
		}
		if cq, _ := t.cq.(string); kind == "cq_answer" && !(t.cq != nil && contains(want, cq)) {
			add("R2 cq %s not in %s", pyText(t.cq), pyList(want))
		}
	}

	// R10 and R2 for a challenge.
	mine := map[string]map[string]any{}
	for _, x := range insts {
		if in, _ := x.(map[string]any); in != nil {
			if id, ok := in["id"].(string); ok {
				mine[id] = in
			}
		}
	}
	for _, x := range challenges {
		ch, _ := x.(map[string]any)
		if ch == nil {
			continue
		}
		label := ch["cq"]
		if !pyTruthy(label) {
			label = ch["type"]
		}
		ref := ch["instance"]
		var ci map[string]any
		if s, ok := ref.(string); ok {
			ci = mine[s]
		}
		if ci == nil && len(act) > 0 && reflect.DeepEqual(ref, act["instance"]) {
			claim, _ := act["claim"].(string)
			if set[claim] == nil || malformed(set, claim, d) {
				continue // the target claim is not annotated yet, or not read: its instance cannot be read
			}
			ci = lookupTarget(set, claim, ref, d)
		}
		if ci == nil {
			add("R10 the challenge %s names the instance %s, neither one of its own nor its target's", pyText(label), pyRepr(ref))
			continue
		}
		formula := ch["formula"]
		fstr, isStr := formula.(string)
		if formula != nil {
			all := append(append(formulasOf(ci, "premise"), formulasOf(ci, "exception")...), formulasOf(ci, "conclusion")...)
			if !isStr || !contains(all, compact(fstr)) {
				add("R10 the challenge %s names %s, which is not a formula of %s", pyText(label), pyText(formula), pyText(ref))
				continue
			}
		}
		sc, _ := ci["scheme"].(map[string]any)
		cw, _ := sc["walton_id"].(string)
		var asked []string
		if formula != nil && v.gameCQs[cw] != nil {
			f := compact(fstr)
			if contains(formulasOf(ci, "conclusion"), f) {
				for q := range v.conclCQs[cw] {
					asked = append(asked, q)
				}
				sort.Strings(asked)
			} else if _, p, _ := parseFormula(f); p != "" {
				asked = labels(v.cqPred[cw][p], true)
			}
		}
		wq := ch["wag_cq"]
		wqs, _ := wq.(string)
		if !v.askOK {
			continue // R2 reads the game's schemes, edges and question map
		}
		switch {
		case pyTruthy(wq) && v.gameCQs[cw] == nil:
			why := fmt.Sprintf("the game plays %s with no scheme, so it asks none of %s", pyText(sc["walton_id"]), pyText(ref))
			if g, ok := v.gameOf[cw]; ok {
				why = "the game asks no question of " + g
			}
			add("R2 the challenge %s names the game's %s, but %s (wag_cq null)", pyText(label), pyText(wq), why)
		case pyTruthy(wq) && !v.gameCQs[cw][wqs]:
			add("R2 the challenge %s names the game's %s, which the game does not ask of %s", pyText(label), pyText(wq), v.gameOf[cw])
		case pyTruthy(wq) && len(asked) > 0 && !contains(asked, wqs):
			add("R2 the challenge %s at %s of %s names the game's %s, but the game asks %s there", pyText(label), pyText(formula), pyText(ref), wqs, pyList(asked))
		case pyTruthy(wq) && len(asked) == 0 && formula != nil:
			pl := v.placeOf[[2]string{cw, wqs}]
			where := ""
			switch {
			case pl[0] == "argument":
				where = "of the whole argument (a challenge about the instance, formula null)"
			case pl[0] == "conclusion":
				where = "at its conclusion"
			case c.waltonPredicates(cw)[pl[1]]:
				pred := pl[1]
				if pred == "" {
					pred = "None" // validate.py's: no pattern, and a formula of no arguments in the scheme
				}
				where = "at " + pred + "(...)"
			}
			if where != "" {
				add("R2 the challenge %s at %s of %s names the game's %s, which the game asks %s of %s, not there", pyText(label), pyText(formula), pyText(ref), wqs, where, v.gameOf[cw])
			}
		case !pyTruthy(wq) && len(asked) > 0:
			add("R2 the challenge %s at %s of %s names no question of the game, but the game asks %s there: name the one it is (wag_cq)", pyText(label), pyText(formula), pyText(ref), pyList(asked))
		}
	}
	return out
}

// checkDiscussionBatch is R20's rules that read the whole file
// (docs/annotation-records.md §13, D096), as validate.py checks them: an
// instance by the discussion is targeted by an item of another claim, and a
// premise does not cite a claim for a formula that only the discussion's
// instance of that claim has (a reconstruction is not a claim). They are
// checked once the annotator has annotated every claim of the dataset (a
// run's report), as validate.py reads a whole file; before, an item that
// targets the instance may not have been answered yet. Records that break
// the field contract are not read (malformed), as validate.py does not read
// them.
func checkDiscussionBatch(a Annotation, d *Dataset, set map[string]Annotation) []string {
	if d == nil || len(d.Items) == 0 {
		return nil
	}
	for _, it := range d.Items {
		if set[it.ID] == nil {
			return nil
		}
	}
	var out []string
	cid, _ := a["kialo_claim_id"].(string)
	byDiscussion := func(in map[string]any) bool { return in["by"] == "the discussion" }
	own := false // an instance of its own by the discussion, which another item should target
	if xs, ok := a["instances"].([]any); ok {
		for _, y := range xs {
			in, _ := y.(map[string]any)
			own = own || byDiscussion(in)
		}
	}
	all := func(in map[string]any) []string {
		return append(append(formulasOf(in, "premise"), formulasOf(in, "exception")...), formulasOf(in, "conclusion")...)
	}
	instances := func(x Annotation) []map[string]any {
		var out []map[string]any
		xs, _ := x["instances"].([]any)
		for _, y := range xs {
			if in, ok := y.(map[string]any); ok {
				out = append(out, in)
			}
		}
		return out
	}
	// The instance ids that another claim's item targets.
	targeted := map[string]bool{}
	for claim, x := range set {
		if !own || claim == cid || malformed(set, claim, d) {
			continue
		}
		tg, _ := x["target"].(map[string]any)
		entries := []any{tg["actual"]}
		if others, ok := tg["other_kialo_parents"].([]any); ok {
			entries = append(entries, others...)
		}
		for _, e := range entries {
			if o, ok := e.(map[string]any); ok {
				if id, ok := o["instance"].(string); ok {
					targeted[id] = true
				}
			}
		}
	}
	for _, in := range instances(a) {
		if id, _ := in["id"].(string); byDiscussion(in) && !targeted[id] {
			out = append(out, fmt.Sprintf("R20 %s is by the discussion, but no item targets it: a reconstruction is recorded for the claims that answer it", pyText(in["id"])))
		}
	}
	for _, in := range instances(a) {
		ps, _ := in["premises"].([]any)
		for _, y := range ps {
			pm, _ := y.(map[string]any)
			x, ok := pm["cite"].(string)
			if pm["status"] != "inferred" || !ok || set[x] == nil || malformed(set, x, d) {
				continue
			}
			anchors, mine := map[string]bool{}, map[string]bool{}
			for _, other := range instances(set[x]) {
				for _, f := range all(other) {
					if byDiscussion(other) {
						anchors[f] = true
					} else {
						mine[f] = true
					}
				}
			}
			f, _ := pm["formula"].(string)
			if f = compact(f); anchors[f] && !mine[f] {
				out = append(out, fmt.Sprintf("R20 %s's premise %s cites %s, but only the discussion's instance of %s has it: a reconstruction is not a claim; cite the claim that states it, or mark it supplied", pyText(in["id"]), f, x, x))
			}
		}
	}
	return out
}

// caseTie is a conclusion that an instance binds for a case, each without
// spaces: exception_to_rule's S for its current case C2, the bridge from an
// exceptional case's C (the established rule's) for its case X, which its
// case_of(C,X) states.
type caseTie struct{ conclusion, of, id, variable string }

// caseTies is the ties of a record's instances, in its order.
func caseTies(x Annotation) []caseTie {
	var out []caseTie
	xs, _ := x["instances"].([]any)
	for _, y := range xs {
		in, _ := y.(map[string]any)
		sc, _ := in["scheme"].(map[string]any)
		v, of := "", ""
		switch sc["walton_id"] {
		case "exception_to_rule":
			v, of = "S", "C2"
		case "bridge_from_exceptional_case":
			v, of = "C", "X"
		default:
			continue
		}
		bm, _ := in["bindings"].(map[string]any)
		if pyIsText(bm[v]) && pyIsText(bm[of]) {
			out = append(out, caseTie{compact(bm[v].(string)), compact(bm[of].(string)), pyText(in["id"]), v})
		}
	}
	return out
}

// checkOneCase is R24 (guidelines §3.2; D024, D058; proposal D186 #3 and
// X4; round 3 of change 6's D047 review), as validate.py checks it across
// the file: a conclusion of the rule family is about one case. No formula of
// exception_to_rule ties its S to its current case C2; the guidelines bind S
// to an atom for C2's conclusion, never to one that another case shares, as
// the established rule's C, since an exception that names C2 leaves a shared
// S standing through another case's application. So a conclusion that an
// instance of the record binds for one case is bound by no instance, of the
// record or of the annotator's other records of the dataset's claims, for
// another: each such instance is refused, naming the others. Records that
// break the field contract are not read (malformed). What the bindings do
// not show is not refused: an established rule names no case, and two cases
// whose conclusions are crossed, with nothing else binding either, are a
// permutation of atoms that no formula tells apart. A conflict with a record
// annotated later is said when that record is checked, and both are in a
// run's report.
func checkOneCase(a Annotation, d *Dataset, set map[string]Annotation) []string {
	mine := caseTies(a)
	if len(mine) == 0 {
		return nil
	}
	cid, _ := a["kialo_claim_id"].(string)
	all := append([]caseTie(nil), mine...)
	for claim, x := range set {
		if claim == cid || d != nil && d.Item(claim) == nil {
			continue
		}
		if ties := caseTies(x); len(ties) > 0 && !malformed(set, claim, d) {
			all = append(all, ties...)
		}
	}
	var out []string
	for _, t := range mine {
		var others []caseTie
		for _, o := range all {
			if o.conclusion == t.conclusion && o.of != t.of {
				others = append(others, o)
			}
		}
		if len(others) == 0 {
			continue
		}
		sort.Slice(others, func(i, j int) bool {
			x, y := others[i], others[j]
			if x.id != y.id {
				return x.id < y.id
			}
			if x.variable != y.variable {
				return x.variable < y.variable
			}
			return x.of < y.of
		})
		named := make([]string, len(others))
		for i, o := range others {
			named[i] = fmt.Sprintf("%s binds %s to it for the case %s", o.id, o.variable, o.of)
		}
		out = append(out, fmt.Sprintf("R24 %s binds %s to %s, its conclusion about the case %s, but %s: bind each case's conclusion to an atom of its own, never to one that another case shares, and name each case with one atom (guidelines §3.2; D024, D186)",
			t.id, t.variable, t.conclusion, t.of, strings.Join(named, ", and ")))
	}
	return out
}

// genericStep is R26 (D138; guidelines §6 item 3, §8 R6.1), as validate.py
// checks it: its message for a record whose primary instance is a generic
// step over its own argument, "" for none. Where a claim's own argument stops
// a step short of its target, the step is its primary instance and its own
// argument a secondary one (M8): an attack's, which concludes against its
// target exactly (D138, R22), and a claim's at an exception, which concludes
// the exception or, in a defence there, its negation (R8). A backing
// (premise_backing, or a cq_answer for a premise or an assumption of its
// target, polarity for: a target's part premise names both) reaches in
// content what it backs, and an amendment (action_amendment) is coded for its
// amended action with its own scheme (OC6): for them no step is added to
// restate the target's formula (R6.1). So, whatever its polarity, such a
// record's primary instance (primary) is no defeasible_modus_ponens or other
// step that takes as a premise (role premise: defeasible_modus_ponens's
// ground, never its conditional defeasibly_implies(A,B)) the conclusion, read
// without spaces, of another instance of the record that has a scheme of its
// own (neither defeasible_modus_ponens, other nor none). It is said once, of
// the first such instance in the record's order.
func genericStep(a Annotation) string {
	r, _ := a["role"].(map[string]any)
	kind, _ := r["kind"].(string)
	tg, _ := a["target"].(map[string]any)
	act, _ := tg["actual"].(map[string]any)
	if kind != "premise_backing" && kind != "action_amendment" && !(kind == "cq_answer" && r["polarity"] == "for" && act["part"] == "premise") {
		return ""
	}
	// The primary instance, as primary reads it: the first one marked so,
	// else the first.
	insts, _ := a["instances"].([]any)
	at := -1
	for k, x := range insts {
		in, _ := x.(map[string]any)
		if in == nil {
			continue
		}
		if at < 0 {
			at = k
		}
		if p, _ := in["primary"].(bool); p {
			at = k
			break
		}
	}
	if at < 0 {
		return ""
	}
	step := insts[at].(map[string]any)
	ssc, _ := step["scheme"].(map[string]any)
	w, _ := ssc["walton_id"].(string)
	if w != "defeasible_modus_ponens" && w != "other" {
		return ""
	}
	grounds := map[string]bool{}
	ps, _ := step["premises"].([]any)
	for _, y := range ps {
		pm, _ := y.(map[string]any)
		s, _ := pm["formula"].(string)
		f := compact(s)
		neg, p, _ := parseFormula(f)
		conditional := w == "defeasible_modus_ponens" && !neg && p == "defeasibly_implies"
		if pm["role"] == "premise" && f != "" && !conditional {
			grounds[f] = true
		}
	}
	// The claim's own argument: the first other instance with a scheme of
	// its own whose conclusion the step takes as a premise.
	for k, x := range insts {
		in, _ := x.(map[string]any)
		sc, _ := in["scheme"].(map[string]any)
		if k == at || in == nil || sc["walton_id"] == "defeasible_modus_ponens" || sc["walton_id"] == "other" || sc["walton_id"] == "none" {
			continue
		}
		cm, _ := in["conclusion"].(map[string]any)
		g, _ := cm["formula"].(string)
		if g = compact(g); grounds[g] {
			return fmt.Sprintf("R26 %s is a generic step (%s) over its own instance %s (%s), whose conclusion %s it takes as a premise: a backing or an amendment takes no step; its own argument is the primary instance (D138; guidelines §6 item 3, §8 R6.1)",
				pyText(step["id"]), w, pyText(in["id"]), pyText(sc["walton_id"]), g)
		}
	}
	return ""
}

// goals is an instance's goal premises, as goal_of_agent(P,G), sorted
// (validate.py's goals, R9): two-person practical reasoning's
// tells_intend(A,X,B) reads as goal_of_agent(A,X) (D093(b)), the continuing
// bridge's ought_to_continue(P,G) as goal_of_agent(P,G) (D093(f)).
func goals(in map[string]any) []string {
	var out []string
	ps, _ := in["premises"].([]any)
	for _, y := range ps {
		pm, _ := y.(map[string]any)
		f, _ := pm["formula"].(string)
		neg, name, args := parseFormula(f)
		not := ""
		if neg {
			not = "¬"
		}
		switch {
		case name == "goal_of_agent":
			out = append(out, compact(f))
		case name == "tells_intend" && len(args) == 3, name == "ought_to_continue" && len(args) == 2:
			out = append(out, not+compact("goal_of_agent("+args[0]+","+args[1]+")"))
		}
	}
	sort.Strings(out)
	return out
}

func equalStrings(a, b []string) bool {
	if len(a) != len(b) {
		return false
	}
	for i := range a {
		if a[i] != b[i] {
			return false
		}
	}
	return true
}

// waltonPredicates is the predicates of a walton.yml scheme's formulas, ""
// for a formula of no arguments (validate.py's None).
func (c *Collection) waltonPredicates(wid string) map[string]bool {
	out := map[string]bool{}
	sc, ok := c.schemes[wid]
	if !ok {
		return out
	}
	for _, fs := range [][]string{sc.Premises, sc.Assumptions, sc.Exceptions, sc.Conclusions} {
		for _, f := range fs {
			_, p, _ := parseFormula(f)
			out[p] = true
		}
	}
	return out
}

// refusedConclusion tells whether an instance's conclusion is one R16
// refuses: a fragment's whose scheme's conclusion names a variable it leaves
// unstated, so that its formula is null (CheckIn says so). validate.py does
// not read such a formula for atoms. An instance with a binding R16 refuses
// is not read that far (its formulas are not compared).
func (c *Collection) refusedConclusion(in map[string]any) bool {
	s, _ := in["scheme"].(map[string]any)
	fit, _ := s["fit"].(string)
	wid, _ := s["walton_id"].(string)
	sc, ok := c.schemes[wid]
	if !ok || len(sc.Conclusions) == 0 {
		return false
	}
	unstated := map[string]bool{}
	bm, _ := in["bindings"].(map[string]any)
	for k, x := range bm {
		if s, ok := x.(string); ok && s != "" {
			continue
		}
		if isMarker(x, "unstated") && fit == "fragment" {
			unstated[k] = true
			continue
		}
		return false
	}
	return namesAny(sc.Conclusions[0], unstated)
}
