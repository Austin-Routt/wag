package annotate

import (
	"errors"
	"fmt"
	"strings"
)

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
// asked (docs/kialo-protocol.md, K28). In a run whose reviewer reads first
// (Settings.OwnReading), a prompt shows the reviewer's own reading of its
// claim, and a claim the run holds no reading of is left out: its prompt is
// not known until the reading is (ReviewPromptsWith).
func (r *Run) ReviewPrompts(onlyDisagreements bool) (string, []ReviewPrompt) {
	system, out, _ := r.reviewPrompts(onlyDisagreements, nil)
	return system, out
}

// OwnRequest is what the run's reviewer is sent for its own reading of the
// claim id (Settings.OwnReading): the annotator's system prompt and the
// claim's first-pass prompt, which `wag-llm prompts` exports, so that its
// reply on the package and Markdown routes is served by relay.py.
func (r *Run) OwnRequest(id string) (system, prompt string) {
	it := r.Dataset.Item(id)
	if it == nil {
		return "", ""
	}
	return r.ownRequest(it)
}

// ReviewPromptsWith is ReviewPrompts for the package and Markdown routes, in
// a run whose reviewer reads first: the reviewer's own reading of a claim is
// the one the run holds, or else the one read, as the run reads it, from
// reply, the text own gives for the claim's own-reading request (OwnRequest):
// the reply relay.py serves the run when it is continued. The prompts of the
// claims whose reading is had are returned in every case. The error, an
// *OwnReadingsMissing, names every claim whose reading cannot be had, and
// why: no own (nil), no reply, or a reply that is not a reading the run would
// take. A run whose reviewer does not read first needs none, and own is not
// consulted.
func (r *Run) ReviewPromptsWith(onlyDisagreements bool, own func(id, system, prompt string) (reply string, err error)) (string, []ReviewPrompt, error) {
	system, out, why := r.reviewPrompts(onlyDisagreements, own)
	if len(why) > 0 {
		return system, out, &OwnReadingsMissing{Claims: why}
	}
	return system, out, nil
}

// LeftOut is a claim the review prompts leave out, and why.
type LeftOut struct {
	ID  string `json:"kialo_claim_id"`
	Why string `json:"why"`
}

// OwnReadingsMissing is ReviewPromptsWith's error when the reviewer's own
// reading of claims it would review cannot be had. Their prompts are not
// known until the reading is, so they are left out: the run, continued, asks
// for each reading again, and holds the claim unreviewed while it cannot be
// had (K27). `wag-llm prompts --review --own` writes the prompts of the others
// and lists these (docs/kialo-routes, wave1/API.md step 3; the run-through of
// revision 3.1 by subagents, F16: one refused reading of 50 refused the whole
// export).
type OwnReadingsMissing struct{ Claims []LeftOut }

func (e *OwnReadingsMissing) Error() string {
	claims := "claims"
	if len(e.Claims) == 1 {
		claims = "claim"
	}
	why := make([]string, len(e.Claims))
	for i, c := range e.Claims {
		why[i] = c.ID + ": " + c.Why
	}
	return fmt.Sprintf("the reviewer's own reading cannot be had for %d %s it would review: %s", len(e.Claims), claims, strings.Join(why, "; "))
}

// reviewPrompts is the prompts of ReviewPrompts, each with its own reading
// (from the run, or from own), and why the claims without one have none.
func (r *Run) reviewPrompts(onlyDisagreements bool, own func(id, system, prompt string) (string, error)) (string, []ReviewPrompt, []LeftOut) {
	r.mu.Lock()
	todo := r.reviewTodo(r.Settings.Items, onlyDisagreements)
	held := map[string]Annotation{}
	for _, id := range todo {
		if a := r.own[id]; a != nil && r.Settings.OwnReading {
			held[id] = a
		}
	}
	r.mu.Unlock()
	// The readings the run does not hold, from their replies (outside the
	// lock: own may read files).
	var why []LeftOut
	for _, id := range todo {
		if !r.Settings.OwnReading || held[id] != nil {
			continue
		}
		if own == nil {
			why = append(why, LeftOut{id, "the run holds no reading of it"})
			continue
		}
		system, prompt := r.OwnRequest(id)
		reply, err := own(id, system, prompt)
		if err == nil {
			var a Annotation
			if a, err = r.parseReply(reply, id); err == nil {
				held[id] = a
				continue
			}
			err = errors.New("its reply cannot be used: " + err.Error())
		}
		why = append(why, LeftOut{id, err.Error()})
	}
	r.mu.Lock()
	defer r.mu.Unlock()
	var out []ReviewPrompt
	for _, id := range todo {
		if r.Settings.OwnReading && held[id] == nil {
			continue
		}
		names, _ := r.annotationsOf(id)
		byName := map[string]Annotation{}
		letters := map[string]string{}
		for i, n := range names {
			byName[n] = r.anns[n][id]
			letters[string(Letters[i])] = n
		}
		out = append(out, ReviewPrompt{ID: id, Prompt: r.Dataset.ReviewerPrompt(r.Dataset.Item(id), names, byName, held[id]), Letters: letters})
	}
	return r.Dataset.ReviewerSystem(), out, why
}
