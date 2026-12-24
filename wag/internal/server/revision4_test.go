package server

import (
	"crypto/sha256"
	"fmt"
	"strings"
	"testing"
)

// The scheme data and the digests of revision 3's prompts, taken from the build before revision 4 (687b0de, the
// server it built, asked for the same games): TestRevision3PromptIsUnchanged.
const (
	rev3Data     = "8768b69a348c00dc"
	rev3Empty    = "9e8524ffaa29d4fc" // a formula claim, on an empty board
	rev3FreeText = "ecc8cc8b9141286e" // a free-text claim, on an empty board
	rev3Conceded = "a953364dec29582e" // the claim asserted by Alice and conceded by Bob
)

// concededDebate is a debate whose claim Alice asserts and Bob concedes, on the shipped data, or on the frozen
// data named.
func concededDebate(t *testing.T, revision int, frozen ...string) (string, func() string) {
	t.Helper()
	ts := newTestServer(t)
	if len(frozen) > 0 {
		ts = newHandlerServer(t, onFrozen(t, frozen[0]))
	}
	t.Cleanup(ts.Close)
	st := newDebate(t, ts, revision, map[string]any{"title": "revision 3"})
	for _, reply := range []string{`{"action":{"type":"assert","statement":"should_be_performed(tax_meat)"}}`,
		`{"action":{"type":"concede","target_stmt_id":"should_be_performed(tax_meat)"}}`} {
		var mr moveReply
		do(t, ts, "POST", "/api/games/"+st.ID+"/reply", map[string]string{"reply": reply}, &mr)
		if mr.Result["accepted"] != true {
			t.Fatalf("%s: %v", reply, mr.Result)
		}
	}
	return st.ID, func() string { return promptOf(t, ts, st.ID) }
}

// A game made with revision 3 reads as it did, byte for byte (a replay compares prompts by digest), whatever
// revision 4 changed: the sentences, the explanation of a claim no argument has reached, and a concession's. The
// digests are of the data they were taken on, which change 6 (a) changed (position_to_know's exception, D186;
// analogy and sign, A5 and A10): the game is played on its frozen copy, as a game recorded on it replays (--data).
func TestRevision3PromptIsUnchanged(t *testing.T) {
	srv := onFrozen(t, rev3Data)
	ts := newHandlerServer(t, srv)
	if h := srv.data.Hash(); h != rev3Data {
		t.Fatalf("the frozen data %s fingerprints as %s", rev3Data, h)
	}
	sum := func(s string) string { return fmt.Sprintf("%x", sha256.Sum256([]byte(s)))[:16] }
	if got := sum(promptOf(t, ts, newDebate(t, ts, 3, map[string]any{"title": "revision 3"}).ID)); got != rev3Empty {
		t.Errorf("revision 3's prompt on an empty board changed: %s, was %s", got, rev3Empty)
	}
	free := newDebate(t, ts, 3, map[string]any{"title": "revision 3", "claim": "Cities should ban private cars from their centres."})
	if got := sum(promptOf(t, ts, free.ID)); got != rev3FreeText {
		t.Errorf("revision 3's prompt for a free-text claim changed: %s, was %s", got, rev3FreeText)
	}
	_, prompt := concededDebate(t, 3, rev3Data)
	if got := sum(prompt()); got != rev3Conceded {
		t.Errorf("revision 3's prompt after a concession changed: %s, was %s", got, rev3Conceded)
	}
}

// Revision 4 (the third-party review of 21 December 2026, which found both by playing): a premise questioned or
// challenged keeps holding while an argument in force backs it, though its question stays open; argument from
// values concludes reason_retaining_goal(V,G), not should_be_performed(...); the claim line explains a claim no
// argument has reached, and names the player who conceded it.
func TestRevision4CorrectsItsSentences(t *testing.T) {
	ts := newTestServer(t)
	defer ts.Close()
	const oldAsk = "the argument stops counting until its author answers, with any argument for the premise."
	p4 := promptOf(t, ts, newDebate(t, ts, 0, nil).ID) // 0: the current revision, 4
	for _, want := range []string{"unless an argument in force backs it", "the question stays open until the argument's author answers it",
		"A question about the inference stops the argument counting until its author answers.",
		"It is now OUT. At issue under PE: for it nothing in force, against it nothing in force; it does not win.\n"} {
		if !strings.Contains(p4, want) {
			t.Errorf("revision 4 lacks %q", want)
		}
	}
	if strings.Contains(p4, oldAsk) {
		t.Errorf("revision 4 still says %q", oldAsk)
	}
	if p3 := promptOf(t, ts, newDebate(t, ts, 3, nil).ID); !strings.Contains(p3, oldAsk) || !strings.Contains(p3, "It is now OUT. \n") {
		t.Errorf("revision 3 lost its wording")
	}
	free := promptOf(t, ts, newDebate(t, ts, 0, map[string]any{"claim": "Cities should ban private cars from their centres."}).ID)
	if !strings.Contains(free, "argument from values concludes reason_retaining_goal(...)") ||
		strings.Contains(free, "(practical reasoning, consequences, values)") {
		t.Errorf("revision 4's free-text note does not say what argument from values concludes:\n%.2000s", free)
	}
	for revision, want := range map[int]string{0: "It is now IN. Conceded by Bob.", 3: "It is now IN. Accepted by the moderator."} {
		if _, prompt := concededDebate(t, revision); !strings.Contains(prompt(), want) {
			t.Errorf("revision %d after Bob conceded the claim: want %q", revision, want)
		}
	}
}
