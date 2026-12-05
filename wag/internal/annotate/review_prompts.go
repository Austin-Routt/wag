package annotate

// ReviewPrompt is one claim's review as the run would ask for it: the prompt,
// and whose annotation each letter labels.
type ReviewPrompt struct {
	ID      string            `json:"kialo_claim_id"`
	Prompt  string            `json:"prompt"`
	Letters map[string]string `json:"letters"`
}

// ReviewPrompts returns the reviewer's system prompt and, for each claim the
// run would review now, the prompt it would send. The claims are Review's
// own (reviewTodo): annotated by enough annotators, not yet reviewed (or
// reviewed with an error), and, with onlyDisagreements and more than one
// annotator, those routed to review (routed). The letters rotate as Review's
// do. The package and Markdown routes carry these texts, so that a review
// made in a chat or by an agent answers exactly what the API's reviewer is
// asked (docs/kialo-protocol.md, K28).
func (r *Run) ReviewPrompts(onlyDisagreements bool) (string, []ReviewPrompt) {
	r.mu.Lock()
	defer r.mu.Unlock()
	var out []ReviewPrompt
	for _, id := range r.reviewTodo(r.Settings.Items, onlyDisagreements) {
		names, _ := r.annotationsOf(id)
		byName := map[string]Annotation{}
		letters := map[string]string{}
		for i, n := range names {
			byName[n] = r.anns[n][id]
			letters[string(Letters[i])] = n
		}
		out = append(out, ReviewPrompt{ID: id, Prompt: r.Dataset.ReviewerPrompt(r.Dataset.Item(id), names, byName), Letters: letters})
	}
	return r.Dataset.ReviewerSystem(), out
}
