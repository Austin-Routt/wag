package annotate

import (
	"encoding/json"
	"fmt"
	"io/fs"
	"sort"
	"strings"

	"github.com/yourorg/wag/data"
)

// Annotation formats (docs/annotation-records.md): format 1, the batch-2
// format of 2026-10-13, and format 2, the identity contract (D092).
const (
	Format1 = "wag-annotation/1"
	Format2 = "wag-annotation/2"
)

// formatNumber reads a format's name: 2 for wag-annotation/2, 1 for
// wag-annotation/1 or none.
func formatNumber(name string) (int, error) {
	switch name {
	case Format2:
		return 2, nil
	case Format1, "":
		return 1, nil
	}
	return 0, fmt.Errorf("format %q is not %s or %s", name, Format1, Format2)
}

// Case is a dataset's case record, case.json (docs/annotation-records.md
// §3): the contexts the discussion argues about, who can act in it, and the
// actions it deliberates, each with the one actor who would perform it and
// the other atoms that name it.
type Case struct {
	Format     string `json:"format"`
	ID         string `json:"id"`
	Discussion string `json:"discussion"`
	Title      string `json:"title"`
	Thesis     struct {
		Claim  string `json:"claim"`
		Action string `json:"action"`
	} `json:"thesis"`
	DefaultContext string `json:"default_context"`
	Contexts       []struct {
		ID   string `json:"id"`
		Text string `json:"text"`
	} `json:"contexts"`
	Actors []struct {
		ID   string `json:"id"`
		Text string `json:"text"`
	} `json:"actors"`
	Actions []struct {
		ID      string   `json:"id"`
		Actor   string   `json:"actor"`
		Aliases []string `json:"aliases"`
	} `json:"actions"`
	Status string `json:"status"`

	canon    map[string]string // an action or an alias → the action
	actorOf  map[string]string // an action → its actor
	actors   map[string]bool
	contexts map[string]bool
	// The thesis's kind, policy, value or fact (D140 (d); change 3), and,
	// for one of value or fact, the formula it states, without spaces.
	kind, formula string
	// contrary is each evaluative predicate's contraries: good and bad, which
	// are contraries whether declared or not, and the pairs the case
	// declares (contraries).
	contrary map[string][]string
}

// parseCase reads and checks a case record: its ids used once, every
// action's actor declared, no atom both an action and an alias or the alias
// of two actions, its default context and its thesis's action declared.
func parseCase(b []byte) (*Case, error) {
	var c Case
	if err := checkedJSON(b, &c); err != nil {
		return nil, err
	}
	if c.Format != "wag-case/1" {
		return nil, fmt.Errorf("its format is %q, not wag-case/1", c.Format)
	}
	c.canon, c.actorOf, c.actors, c.contexts = map[string]string{}, map[string]string{}, map[string]bool{}, map[string]bool{}
	for _, x := range c.Contexts {
		if x.ID == "" || c.contexts[x.ID] {
			return nil, fmt.Errorf("a context has no id, or one already used (%q)", x.ID)
		}
		c.contexts[x.ID] = true
	}
	if !c.contexts[c.DefaultContext] {
		return nil, fmt.Errorf("its default context %q is not one of its contexts", c.DefaultContext)
	}
	for _, x := range c.Actors {
		if x.ID == "" || c.actors[x.ID] {
			return nil, fmt.Errorf("an actor has no id, or one already used (%q)", x.ID)
		}
		c.actors[x.ID] = true
	}
	for _, x := range c.Actions {
		if x.ID == "" || c.canon[x.ID] != "" {
			return nil, fmt.Errorf("an action has no id, or one already used (%q)", x.ID)
		}
		if c.actors[x.ID] {
			return nil, fmt.Errorf("%q is an actor, so it cannot be an action", x.ID)
		}
		if !c.actors[x.Actor] {
			return nil, fmt.Errorf("the action %s is performed by %q, not an actor of the case", x.ID, x.Actor)
		}
		c.canon[x.ID], c.actorOf[x.ID] = x.ID, x.Actor
	}
	for _, x := range c.Actions {
		if x.Aliases == nil {
			return nil, fmt.Errorf("the action %s has no list of aliases", x.ID)
		}
		for _, al := range x.Aliases {
			if al == "" || c.canon[al] != "" {
				return nil, fmt.Errorf("%q is an action or an alias already, so it cannot be an alias of %s", al, x.ID)
			}
			if c.actors[al] {
				return nil, fmt.Errorf("%q is an actor, so it cannot be an alias of %s", al, x.ID)
			}
			c.canon[al] = x.ID
		}
	}
	if err := c.readKind(b); err != nil {
		return nil, err
	}
	return &c, nil
}

// readKind reads the case's contraries and its thesis's kind and formula (D140
// (d); K2; change 3), by their names as written, as validate.py reads the
// case record. Contraries are pairs of two different predicates. A thesis
// that names no kind is policy: it states its action, an action of the case,
// and concludes should_be_performed of it. One of value or fact states its
// formula and no action: a value's is an evaluative predicate (good, bad, or
// one the case's contraries declare) applied to atoms, a fact's any formula
// but an evaluation. Whether their atoms are the lexicon's is checkCase's,
// which reads the lexicon.
//
// By kind (R3.1; the reviews of revision 3: A E11, B change3 E2; verifier
// V3), as validate.py's thesis_formula_errors: a value evaluates a thing, an
// event or a state that is not an action, so it names no action of the case,
// nor an alias of one (A's case 05); a fact is no verdict on an action, so it
// is not should_be_performed, negated or not, whatever it is of (A's case 00,
// B's policy-as-fact), since a verdict on an action is a thesis of policy,
// which states its action; and a fact is written as a value is, but for its
// predicate: an atom, or a predicate applied to atoms with no empty argument,
// negated or not (A's cases 02 and 03). A negated evaluation is a fact (KD8).
func (c *Case) readKind(b []byte) error {
	var top, th map[string]json.RawMessage
	if err := json.Unmarshal(b, &top); err != nil {
		return err
	}
	if raw, ok := top["thesis"]; ok {
		_ = json.Unmarshal(raw, &th) // null is none; another value failed the case's own reading
	}
	c.contrary = map[string][]string{"good": {"bad"}, "bad": {"good"}}
	if raw, ok := top["contraries"]; ok {
		var pairs [][]string
		if json.Unmarshal(raw, &pairs) != nil || pairs == nil || !predicatePairs(pairs) {
			return fmt.Errorf(`its contraries are not a list of pairs of two different predicates, as [["good", "bad"]] (D140)`)
		}
		for _, pq := range pairs {
			c.addContrary(pq[0], pq[1])
			c.addContrary(pq[1], pq[0])
		}
	}
	c.kind = "policy"
	if raw, ok := th["kind"]; ok {
		var k any
		_ = json.Unmarshal(raw, &k)
		if s, _ := k.(string); s != "policy" && s != "value" && s != "fact" {
			return fmt.Errorf("its thesis's kind is %s: policy, value or fact (none is policy; D140)", pyRepr(k))
		}
		c.kind = k.(string)
	}
	_, hasFormula := th["formula"]
	_, hasAction := th["action"]
	if c.kind == "policy" {
		if hasFormula {
			return fmt.Errorf("its thesis is of policy, whose formula is should_be_performed of its action: it gives no formula (D140)")
		}
		if c.actorOf[c.Thesis.Action] == "" {
			return fmt.Errorf("the thesis's action %q is not an action of the case", c.Thesis.Action)
		}
		return nil
	}
	if hasAction {
		return fmt.Errorf("its thesis is of %s, which states no action: it gives its formula, not an action (D140)", c.kind)
	}
	var f any
	if raw, ok := th["formula"]; ok {
		_ = json.Unmarshal(raw, &f)
	}
	if !pyIsText(f) {
		return fmt.Errorf("its thesis is of %s, but it gives no formula (D140)", c.kind)
	}
	c.formula = compact(f.(string))
	neg, p, args := parseFormula(c.formula)
	if c.kind == "value" {
		ok := !neg && len(c.contrary[p]) > 0 && len(args) > 0 && c.formula == p+"("+strings.Join(args, ",")+")"
		for _, a := range args {
			ok = ok && proposedAtom.MatchString(a)
		}
		if !ok {
			return fmt.Errorf("its thesis is of value, but its formula %s is not an evaluative predicate (good, bad, or one its contraries declare) applied to atoms (D140)", c.formula)
		}
		for _, a := range args {
			if act, isAction := c.canon[a]; isAction {
				what := "an action of the case"
				if act != a {
					what = "an alias of the case's action " + act
				}
				return fmt.Errorf("its thesis is of value, but its formula %s evaluates %s, %s: a value evaluates a thing, an event or a state that is not an action, and a verdict on an action is a thesis of policy (D140, K2)", c.formula, a, what)
			}
		}
		return nil
	}
	if !neg && len(c.contrary[p]) > 0 {
		return fmt.Errorf("its thesis is of fact, but its formula %s is an evaluation (%s is an evaluative predicate): a thesis of value (D140, K2)", c.formula, p)
	}
	if p == "should_be_performed" {
		return fmt.Errorf("its thesis is of fact, but its formula %s is a verdict on an action (should_be_performed): a thesis of policy, which states its action (D140, K2)", c.formula)
	}
	bare := strings.TrimPrefix(c.formula, "¬")
	ok := proposedAtom.MatchString(bare)
	if p != "" {
		ok = proposedAtom.MatchString(p) && len(args) > 0 && bare == p+"("+strings.Join(args, ",")+")"
		for _, a := range args {
			ok = ok && proposedAtom.MatchString(a)
		}
	}
	if !ok {
		return fmt.Errorf("its thesis is of fact, but its formula %s is not a proposition over atoms: an atom, or a predicate applied to atoms, negated or not (D140)", c.formula)
	}
	return nil
}

// predicatePairs tells whether each of a case's contraries is a pair of two
// different predicates, each written as an atom is.
func predicatePairs(pairs [][]string) bool {
	for _, pq := range pairs {
		if len(pq) != 2 || pq[0] == pq[1] || !proposedAtom.MatchString(pq[0]) || !proposedAtom.MatchString(pq[1]) {
			return false
		}
	}
	return true
}

// valueWordReading says whether a conclusion written got stands for want,
// the conclusion its scheme's template gives (D167, the owner, 13 December
// 2026): of instance(x,G), "x is in the group G", G(x), "x is G", where G is
// a value word, an evaluative predicate (good and bad, and each predicate
// the case's contraries declare). Walton (2006, p. 137): argument from
// verbal classification concludes "a has property G"; the catalogue writes
// classes in place of properties. As validate.py's value_word_reading reads
// it, and the game (S9; game.Profile.ValueReadings). got and want are
// written without spaces.
func (c *Case) valueWordReading(got, want string) bool {
	contrary := map[string][]string{"good": {"bad"}, "bad": {"good"}}
	if c != nil && c.contrary != nil {
		contrary = c.contrary
	}
	if !strings.HasPrefix(want, "instance(") || !strings.HasSuffix(want, ")") {
		return false
	}
	args := strings.Split(want[len("instance("):len(want)-1], ",")
	if len(args) != 2 || args[0] == "" || args[1] == "" || strings.ContainsAny(args[0]+args[1], "()") {
		return false
	}
	if _, ok := contrary[args[1]]; !ok {
		return false
	}
	return got == args[1]+"("+args[0]+")"
}

// addContrary records q as a contrary of p, once.
func (c *Case) addContrary(p, q string) {
	for _, x := range c.contrary[p] {
		if x == q {
			return
		}
	}
	c.contrary[p] = append(c.contrary[p], q)
	sort.Strings(c.contrary[p])
}

// thesisKind is the thesis's kind: policy, value or fact (D140 (d)); policy
// for a case that names none.
func (c *Case) thesisKind() string {
	if c.kind == "" {
		return "policy"
	}
	return c.kind
}

// thesisFormula is the formula the thesis's primary instance concludes (R14):
// should_be_performed of the thesis's action for a thesis of policy, the
// formula the case states for one of value or fact.
func (c *Case) thesisFormula() string {
	if c.thesisKind() == "policy" {
		return "should_be_performed(" + c.Thesis.Action + ")"
	}
	return c.formula
}

// contrariesOf is a statement's contraries, which R20 accepts against it as
// it accepts its negation (D138, D140 (d)): of an evaluation, a formula of an
// evaluative predicate that is not negated, the same formula with each of its
// predicate's contraries; none of any other formula, a fact's. Without a
// case, good and bad are contraries. stmt is written without spaces.
func (c *Case) contrariesOf(stmt string) []string {
	contrary := map[string][]string{"good": {"bad"}, "bad": {"good"}}
	if c != nil && c.contrary != nil {
		contrary = c.contrary
	}
	neg, p, args := parseFormula(stmt)
	if neg || len(args) == 0 || !strings.HasPrefix(stmt, p+"(") {
		return nil
	}
	var out []string
	for _, q := range contrary[p] {
		out = append(out, q+stmt[len(p):])
	}
	return out
}

// Canon is the action an atom names: itself, or the action it is an alias
// of.
func (c *Case) Canon(atom string) string {
	if c != nil {
		if a, ok := c.canon[atom]; ok {
			return a
		}
	}
	return atom
}

// actionPlaces are the places, by predicate and arity, of the formulas of an
// instance of a scheme that hold one of its action variables (typedVars), as
// zero-based argument positions: they cover the places positions.json does
// not type, such as sunk_costs(A,C)'s A, where the scheme says the variable is
// an action elsewhere. Nil for no scheme of the collection.
type actionPlaces map[string]map[int]bool

func schemeActionPlaces(sc waltonScheme) actionPlaces {
	acts := map[string]bool{}
	for v, kind := range typedVars(sc) {
		if kind == "action" {
			acts[v] = true
		}
	}
	out := actionPlaces{}
	for _, fs := range [][]string{sc.Premises, sc.Assumptions, sc.Exceptions, sc.Conclusions} {
		for _, f := range fs {
			name, args := splitFormula(f)
			key := fmt.Sprintf("%s/%d", name, len(args))
			for i, a := range args {
				if acts[a] {
					if out[key] == nil {
						out[key] = map[int]bool{}
					}
					out[key][i] = true
				}
			}
		}
	}
	return out
}

// canonFormula puts each alias in an action's place of a formula back to its
// action: the places positions.json types, by predicate and arity, nested
// terms included, and in an instance of a scheme of the collection, the
// places where the scheme has an action variable (extra). An atom in any other
// place keeps its name, even when it is spelled as an alias: a goal or a
// consequence is not an action. A formula with nothing to put back is
// returned as it is.
func (c *Case) canonFormula(f string, extra actionPlaces) string {
	if c == nil || len(c.canon) == 0 {
		return f
	}
	if out, changed := c.canonTerm(f, extra); changed {
		return out
	}
	return f
}

// canonTerm is canonFormula for one term; changed says whether it put an
// alias back.
func (c *Case) canonTerm(f string, extra actionPlaces) (string, bool) {
	g := strings.TrimSpace(f)
	if strings.HasPrefix(g, "¬") {
		y, changed := c.canonTerm(strings.TrimPrefix(g, "¬"), extra)
		if !changed {
			return f, false
		}
		return "¬" + y, true
	}
	name, args := splitFormula(g)
	if len(args) == 0 {
		return f, false
	}
	key := fmt.Sprintf("%s/%d", name, len(args))
	places := map[int]bool{}
	for _, i := range typedPlaces.Action[key] {
		places[i-1] = true
	}
	for i := range extra[key] {
		places[i] = true
	}
	changed := false
	for i, x := range args {
		switch {
		case strings.Contains(x, "("):
			if y, ch := c.canonTerm(x, extra); ch {
				args[i], changed = y, true
			}
		case places[i]:
			if y := c.Canon(x); y != x {
				args[i], changed = y, true
			}
		}
	}
	if !changed {
		return f, false
	}
	return name + "(" + strings.Join(args, ",") + ")", true
}

// instanceScheme is the scheme of the collection an instance names; false
// without the collection, or when the scheme is not one of its schemes
// (other).
func instanceScheme(inst map[string]any, col *Collection) (waltonScheme, bool) {
	if col == nil {
		return waltonScheme{}, false
	}
	sc, _ := inst["scheme"].(map[string]any)
	id, _ := sc["walton_id"].(string)
	s, ok := col.schemes[id]
	return s, ok
}

// actionVars are the variables of an instance's scheme that stand in an
// action's place; nil without the collection, or when the scheme is not
// one of its schemes (other).
func actionVars(inst map[string]any, col *Collection) map[string]bool {
	s, ok := instanceScheme(inst, col)
	if !ok {
		return nil
	}
	out := map[string]bool{}
	for v, kind := range typedVars(s) {
		if kind == "action" {
			out[v] = true
		}
	}
	return out
}

// Canonical returns a copy of an annotation in which each alias of an action
// is put back to its action where an action stands, so that agreement reads
// two names of one action as one (docs/annotation-records.md §11): in the
// binding of a variable that stands in an action's place in the instance's
// scheme (walton.yml, positions.json), and in an action's place of a
// formula: one positions.json types, or, in an instance's formulas, one where
// the instance's scheme has an action variable, so that a binding and the
// formulas it fills are read alike. An atom anywhere else keeps its name,
// even when it is spelled as an alias: a goal or a consequence written with
// an action's alias is not that action, and reading it as one would make two
// different annotations agree. Without the collection, the bindings are left
// as they are, and formulas are read by positions.json alone.
func (c *Case) Canonical(a Annotation, col *Collection) Annotation {
	if c == nil || len(c.canon) == 0 || a == nil {
		return a
	}
	var walk func(v any, key string, extra actionPlaces) any
	walk = func(v any, key string, extra actionPlaces) any {
		switch x := v.(type) {
		case map[string]any:
			out := make(map[string]any, len(x))
			var acts map[string]bool
			if _, ok := x["bindings"]; ok {
				acts = actionVars(x, col)
				extra = nil
				if s, ok := instanceScheme(x, col); ok {
					extra = schemeActionPlaces(s)
				}
			}
			for k, y := range x {
				if b, ok := y.(map[string]any); ok && k == "bindings" {
					nb := make(map[string]any, len(b))
					for v, val := range b {
						if s, ok := val.(string); ok && acts[v] {
							nb[v] = c.Canon(s)
						} else {
							nb[v] = val
						}
					}
					out[k] = nb
					continue
				}
				out[k] = walk(y, k, extra)
			}
			return out
		case []any:
			out := make([]any, len(x))
			for i, y := range x {
				out[i] = walk(y, key, extra)
			}
			return out
		case string:
			if key == "formula" {
				return c.canonFormula(x, extra)
			}
		}
		return v
	}
	out, _ := walk(map[string]any(a), "", nil).(map[string]any)
	return out
}

// CanonicalSet is Canonical for each annotation of a set.
func (c *Case) CanonicalSet(set map[string]Annotation, col *Collection) map[string]Annotation {
	if c == nil || len(c.canon) == 0 {
		return set
	}
	out := make(map[string]Annotation, len(set))
	for id, a := range set {
		out[id] = c.Canonical(a, col)
	}
	return out
}

// positions are the places of walton.yml's predicates that hold an agent or
// an action (wag/data/annotation/positions.json), keyed name/arity.
type positions struct {
	Agent  map[string][]int `json:"agent"`
	Action map[string][]int `json:"action"`
}

var typedPlaces = func() positions {
	var p positions
	b, err := fs.ReadFile(data.Annotation, "annotation/positions.json")
	if err == nil {
		err = json.Unmarshal(b, &p)
	}
	if err != nil || len(p.Agent) == 0 || len(p.Action) == 0 {
		panic(fmt.Sprintf("wag/data/annotation/positions.json: %v", err))
	}
	return p
}()

// typedVars gives the scheme's variables that stand in an agent's or an
// action's place ("agent", "action").
func typedVars(sc waltonScheme) map[string]string {
	out := map[string]string{}
	for _, fs := range [][]string{sc.Premises, sc.Assumptions, sc.Exceptions, sc.Conclusions} {
		for _, f := range fs {
			name, args := splitFormula(f)
			key := fmt.Sprintf("%s/%d", name, len(args))
			for _, t := range []struct {
				kind  string
				table map[string][]int
			}{{"agent", typedPlaces.Agent}, {"action", typedPlaces.Action}} {
				for _, i := range t.table[key] {
					if i-1 < len(args) {
						if _, ok := out[args[i-1]]; !ok {
							out[args[i-1]] = t.kind
						}
					}
				}
			}
		}
	}
	return out
}

// splitFormula reads "¬p(a,q(b),c)" as p and its top-level arguments, the
// name and each argument trimmed ("p (a)" is p, as formulas are compared
// without their spaces).
func splitFormula(f string) (string, []string) {
	f = strings.TrimPrefix(strings.TrimSpace(f), "¬")
	i := strings.Index(f, "(")
	if i < 0 || !strings.HasSuffix(f, ")") {
		return f, nil
	}
	var args []string
	depth, cur := 0, strings.Builder{}
	for _, r := range f[i+1 : len(f)-1] {
		switch {
		case r == ',' && depth == 0:
			args = append(args, strings.TrimSpace(cur.String()))
			cur.Reset()
			continue
		case r == '(':
			depth++
		case r == ')':
			depth--
		}
		cur.WriteRune(r)
	}
	if s := strings.TrimSpace(cur.String()); s != "" {
		args = append(args, s)
	}
	return strings.TrimSpace(f[:i]), args
}
