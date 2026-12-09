package annotate

import (
	"encoding/json"
	"fmt"
	"strings"
)

// AnnotatorSystem is an annotator's system prompt: the task, the
// guidelines, and the resources.
func (d *Dataset) AnnotatorSystem() string {
	return d.annotatorSystem(func(s string) string { return s })
}

// annotatorSystem is AnnotatorSystem with the files' text converted (their
// line endings: a run made from a Windows checkout pinned that prompt).
func (d *Dataset) annotatorSystem(conv func(string) string) string {
	var s strings.Builder
	s.WriteString("You annotate claims of a Kialo discussion as instances of Walton's argumentation schemes, exactly as the guidelines below say. " +
		"You work alone: there is no other annotator to consult. For each claim, answer with exactly one JSON object, the item in the guidelines' output format " +
		"(section 4, with the changes of sections 5 and 6), with its kialo_claim_id, and nothing else.\n\n# Guidelines\n\n")
	s.WriteString(conv(d.Guidelines))
	s.WriteString("\n\n# Resources\n")
	for _, r := range d.Resources {
		fmt.Fprintf(&s, "\n## %s\n\n```\n%s\n```\n", r.Name, strings.TrimSpace(conv(r.Text)))
	}
	return s.String()
}

// noCaseRecord ends each claim's prompt in a format-2 run on a dataset
// without a case record: the guidelines bind agents and actions by one
// (docs/annotation-records.md §3). It is not in the system prompt, which a
// run pins: a dataset's default format follows its gold, which scoring may
// remove.
const noCaseRecord = "\nThis dataset has no case record (case.json): bind agents and actions to the atoms the claims name, and give no instance a context.\n"

// samePrompt tells whether a pinned hash is the annotator's system prompt,
// its files' line endings read either way.
func (d *Dataset) samePrompt(pinned string) bool {
	lf := func(s string) string { return strings.ReplaceAll(s, "\r\n", "\n") }
	crlf := func(s string) string { return strings.ReplaceAll(lf(s), "\n", "\r\n") }
	return pinned == sha([]byte(d.annotatorSystem(lf))) || pinned == sha([]byte(d.annotatorSystem(crlf)))
}

// AnnotatorPrompt is the message that asks for one claim's annotation: the
// discussion, the instances the annotator gave the claims before it, each
// by its id (so that it can target any of them and their formulas exactly;
// in format 1, their primary instances), and the claim's entry.
// FirstPassPrompt is the prompt an independent first pass sends for one
// claim: AnnotatorPrompt with no earlier annotation, and, in format 2 without
// a case record, the note that says so, as a new run on the dataset sends it
// (Run.annotatorPrompt). The package and Markdown routes give a model this
// text (docs/kialo-protocol.md, K28).
func (d *Dataset) FirstPassPrompt(it *Item) string {
	p := d.AnnotatorPrompt(it, map[string]Annotation{}, nil)
	if d.Format == 2 && d.Case == nil {
		p += noCaseRecord
	}
	return p
}

func (d *Dataset) AnnotatorPrompt(it *Item, before map[string]Annotation, order []string) string {
	var u strings.Builder
	fmt.Fprintf(&u, "The discussion:\n```json\n%s\n```\n\n", d.Discussion)
	if prior := priorInstances(order, before); prior != "" {
		if strings.Contains(prior, "#") {
			fmt.Fprintf(&u, "Your annotations so far (every instance, by its id, for targets):\n%s\n", prior)
		} else {
			fmt.Fprintf(&u, "Your annotations so far (primary instances, for targets):\n%s\n", prior)
		}
	}
	var pretty json.RawMessage = it.Raw
	if b, err := json.MarshalIndent(pretty, "", " "); err == nil {
		pretty = b
	}
	fmt.Fprintf(&u, "Annotate this claim:\n```json\n%s\n```\n", pretty)
	return u.String()
}

// parseAnnotation reads the annotation of the claim id from a reply.
func parseAnnotation(reply, id string) (Annotation, error) {
	got, err := jsonObject(reply)
	if err != nil {
		return nil, err
	}
	if _, ok := got["instances"].([]any); !ok {
		return nil, fmt.Errorf("it has no instances: it is not an annotation in the guidelines' format")
	}
	if v, _ := got["kialo_claim_id"].(string); v == "" {
		got["kialo_claim_id"] = id
	} else if v != id {
		return nil, fmt.Errorf("it is the annotation of %s, not %s", v, id)
	}
	return got, nil
}

// parseReply is parseAnnotation as the run takes a reply: the thesis's target
// read as the guidelines give it (thesisTarget).
func (r *Run) parseReply(reply, id string) (Annotation, error) {
	a, err := parseAnnotation(reply, id)
	if err == nil {
		thesisTarget(a, r.Dataset.thesisID())
	}
	return a, err
}

// thesisTarget reads the thesis's target as the guidelines' section 4 gives
// it ("null means not applicable, and only where it is: ... the thesis's
// polarity and target"): an annotation of the thesis claim (thesis, the
// dataset's; "" when it names none) whose target is null is read as the
// record format's target of three nulls (docs/annotation-records.md, R16),
// which Go's record checks take and every record the run writes holds. The
// reply is kept as it came (calls.jsonl). Any other claim's null target, and
// the thesis's target left out, are left as they are, and refused (the
// run-through of revision 3.1 by subagents, F15: the drafter and the reviewer
// of 13292 wrote "target": null as the guidelines say, R16 refused both "target
// is not an object", and the reviewer's own reading of the thesis was lost).
func thesisTarget(a Annotation, thesis string) {
	if a == nil || thesis == "" {
		return
	}
	if id, _ := a["kialo_claim_id"].(string); id != thesis {
		return
	}
	if v, has := a["target"]; has && v == nil {
		a["target"] = map[string]any{"kialo_parent": nil, "kialo_relation": nil, "actual": nil}
	}
}

// jsonObject reads the JSON object a reply holds (the whole reply, or from
// its first { to its last }).
func jsonObject(s string) (map[string]any, error) {
	i, j := strings.Index(s, "{"), strings.LastIndex(s, "}")
	if i < 0 || j < i {
		return nil, fmt.Errorf("there is no JSON object in it")
	}
	var m map[string]any
	if err := checkedJSON([]byte(s[i:j+1]), &m); err != nil {
		return nil, fmt.Errorf("its JSON does not parse: %v", err)
	}
	return m, nil
}

// primary returns an annotation's primary instance.
func primary(a Annotation) map[string]any {
	insts, _ := a["instances"].([]any)
	var first map[string]any
	for _, x := range insts {
		in, _ := x.(map[string]any)
		if in == nil {
			continue
		}
		if first == nil {
			first = in
		}
		if p, _ := in["primary"].(bool); p {
			return in
		}
	}
	return first
}

// SchemeOf names an annotation's primary scheme and its fit.
func SchemeOf(a Annotation) string {
	in := primary(a)
	if s, ok := in["scheme"].(map[string]any); ok {
		return fmt.Sprintf("%v (%v)", s["walton_id"], s["fit"])
	}
	return "?"
}

// priorInstances lists the instances of the claims annotated before. An
// annotation whose instances have ids (format 2) is listed instance by
// instance: id, primary or not, scheme, premises, conclusion; one without
// (format 1) by its primary instance, under its claim's id.
func priorInstances(ids []string, done map[string]Annotation) string {
	var b strings.Builder
	line := func(in map[string]any) string {
		var forms []string
		ps, _ := in["premises"].([]any)
		for _, y := range ps {
			if pm, ok := y.(map[string]any); ok {
				forms = append(forms, fmt.Sprintf("%v %v", pm["role"], pm["formula"]))
			}
		}
		concl := ""
		if cm, ok := in["conclusion"].(map[string]any); ok {
			concl = fmt.Sprint(cm["formula"])
		}
		return strings.Join(forms, "; ") + " ⇒ " + concl
	}
	for _, id := range ids {
		it := done[id]
		if it == nil {
			continue
		}
		if !hasInstanceIDs(it) {
			if in := primary(it); in != nil {
				fmt.Fprintf(&b, "- %s: %s; %s\n", id, SchemeOf(it), line(in))
			}
			continue
		}
		insts, _ := it["instances"].([]any)
		for _, x := range insts {
			in, _ := x.(map[string]any)
			if in == nil {
				continue
			}
			s, _ := in["scheme"].(map[string]any)
			tag := ""
			if p, _ := in["primary"].(bool); p {
				tag = ", primary"
			}
			fmt.Fprintf(&b, "- %v (%v (%v)%s): %s\n", in["id"], s["walton_id"], s["fit"], tag, line(in))
		}
	}
	return b.String()
}

// ReviewerSystem is a reviewer's system prompt: it compares independent
// annotations of a claim and decides, field by field, which is right. Since
// revision 3 it says that the reviewer's own reading of the claim, when the
// prompt shows one, was written before it saw the annotations (Run.Review's
// first step, Settings.OwnReading), and that the decision rests on the claim,
// its context and the case, not on how many annotations agree (the review of
// revision 2, B; Huang et al. 2024). The reply it asks for is revision 2's,
// word for word (C3 of revision 3: readReview reads it as it did, and no
// field is required), but for one field decision more the reviewer may give:
// narrative_form, change 3's narrative form, which converge.py votes on as
// its seventh field, so that a contested form is settled by a field choice.
// With no letter for its own reading, the reviewer that keeps it chooses
// "none" and gives it in "adjudicated". One text serves a run whose reviewer
// reads first and one whose reviewer does not, so the routes export the
// system prompt the run sends (K28).
func (d *Dataset) ReviewerSystem() string { return d.ReviewerSystemShowing(false) }

// reviewerParents is the sentence a reviewer's system prompt says of the
// blocks that show a claim's Kialo parents (D161), in a run made to show them
// (Settings.ShowParents); a run made without them sends the system prompt
// without it, as before.
const reviewerParents = "When the prompt shows the claim's main link or a second link to a Kialo parent, it gives that parent's record as it was settled before this review (each parent is reviewed before its children), or says why the parent is not settled yet: read the claim's role and target against that record, which is not one of the annotations and is not under review."

// ReviewerSystemShowing is ReviewerSystem, with parents the sentence that
// explains the blocks of a claim's Kialo parents (D161).
func (d *Dataset) ReviewerSystemShowing(parents bool) string {
	var s strings.Builder
	s.WriteString(`You review annotations of claims of a Kialo discussion as instances of Walton's argumentation schemes. One or more annotators coded each claim independently, under the guidelines below: each annotation is one pass. For one claim at a time you get their annotations, labelled A, B, C… (you are not told who made them). When the prompt shows "Your own reading of this claim", that reading is yours: you wrote it as an annotator would, from the claim, its context and the case record, before you saw any of the annotations, and it comes before them.`)
	if parents {
		s.WriteString(" " + reviewerParents)
	}
	s.WriteString(` Check each annotation against the guidelines, the scheme collection, the claim's context and the case record (when the resources give one), and decide, field by field, which is right; with one annotation, decide field by field whether it is right. The decision rests on what the claim, its context and the case support, not on the number of annotations that agree: two annotators can share a mistake. Do not prefer an annotation because it is longer, more confident, or agrees with another, nor your own reading because it is yours. Your own reading is not one of the annotations and has no letter: where it is right and none of them is, choose "none" and give it in "adjudicated".

Answer with exactly one JSON object, and nothing else:
{"kialo_claim_id": "…",
 "fields": {"scheme": {"choice": "A" | "B" | … | "none", "why": "…"},
            "fit": {…}, "role": {…}, "target": {…}, "polarity": {…}, "premises": {…}, "evidence": {…}, "instances": {…}, "narrative_form": {…}},
 "adjudicated": { the claim's annotation as it should be, in the guidelines' output format },
 "confidence": 0 to 1,
 "needs_human": true | false,
 "notes": "what a person should check"}
"choice" names the annotation that is right for that field, or "none" if none is (then "adjudicated" has your own). "role" includes the question answered, "target" the target's instance and formula, "premises" the bindings, "instances" how the claim is divided into inferences, and "narrative_form" the item's narrative form (story, anecdote, example or none), where the annotations give one. In "adjudicated", a target's instance is named as in the annotation you follow for the target. Set needs_human when the guidelines do not settle it, or you are unsure.

# Guidelines

`)
	s.WriteString(d.Guidelines)
	s.WriteString("\n\n# Resources\n")
	for _, r := range d.Resources {
		fmt.Fprintf(&s, "\n## %s\n\n```\n%s\n```\n", r.Name, strings.TrimSpace(r.Text))
	}
	return s.String()
}

// Letters label the annotations a reviewer sees.
const Letters = "ABCDEFGHIJ"

// ReviewerPrompt asks for the review of one claim's annotations, given in
// the order of names (labelled A, B, …). own, the reviewer's own reading of
// the claim (Settings.OwnReading), is shown after the claim and before the
// passes' records, so that the reviewer reads them against a reading it
// committed to before it saw any (change 3). With no own reading (nil) the
// prompt is revision 2's.
func (d *Dataset) ReviewerPrompt(it *Item, names []string, anns map[string]Annotation, own Annotation) string {
	return d.ReviewerPromptShowing(it, names, anns, own, nil)
}

// ReviewerPromptShowing is ReviewerPrompt with a block for each of the
// claim's Kialo parents in parents (D161), in the item's order, after the
// claim and before the reviewer's own reading: which link it is (the main
// link or a second one), and the parent's settled record as JSON, or why the
// parent is not settled. With no parents it is ReviewerPrompt's text.
func (d *Dataset) ReviewerPromptShowing(it *Item, names []string, anns map[string]Annotation, own Annotation, parents []ParentShown) string {
	var u strings.Builder
	fmt.Fprintf(&u, "The discussion:\n```json\n%s\n```\n\nThe claim:\n```json\n%s\n```\n", d.Discussion, it.Raw)
	for _, p := range parents {
		u.WriteString(parentBlock(p))
	}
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
