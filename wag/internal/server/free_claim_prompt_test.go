package server

import (
	"io"
	"strings"
	"testing"
)

// A free-text claim is a statement of its own: a scheme that concludes a formula (should_be_performed(...)) does not
// bear on it, so a debate of "Cities should ban private cars from their centres." leaves it OUT whatever the
// recommendation schemes argue (play probes 2 and 3 of the review of 2026-12-13). Revision 3's prompt says so, and
// names the schemes that conclude any statement; a formula claim, and a game pinned to revision 2, get no such note.
func TestPromptSaysWhatAFreeTextClaimCanBeArguedWith(t *testing.T) {
	ts := newTestServer(t)
	prompt := func(claim string, revision int) string {
		var st State
		call(t, ts, "POST", "/api/games", NewGameRequest{Mode: "debate", Claim: claim, AllowOther: true, PromptRevision: revision,
			Seats: []Seat{{Name: "Pro", Kind: "llm"}, {Name: "Con", Kind: "llm"}}}, &st)
		resp, err := direct.Get(ts.URL + "/api/games/" + st.ID + "/prompt")
		if err != nil {
			t.Fatal(err)
		}
		defer resp.Body.Close()
		b, err := io.ReadAll(resp.Body)
		if err != nil {
			t.Fatal(err)
		}
		return string(b)
	}
	const note = "The claim is free text."
	free := prompt("Cities should ban private cars from their centres.", 0) // 0: the current revision
	if !strings.Contains(free, note) {
		t.Fatalf("a free-text claim's prompt does not say what it can be argued with:\n%.1500s", free)
	}
	for _, want := range []string{"AS:expert_opinion", "AS:other", "should_be_performed(ban_private_cars)"} {
		if !strings.Contains(free, want) {
			t.Errorf("the note leaves out %q", want)
		}
	}
	if i, j := strings.Index(free, "## The claim"), strings.Index(free, note); i < 0 || j < i || strings.Index(free, "## The board") < j {
		t.Errorf("the note is not between the claim and the board (claim %d, note %d)", i, j)
	}
	if got := prompt("should_be_performed(ban_private_cars)", 0); strings.Contains(got, note) {
		t.Errorf("a formula claim's prompt has the free-text note")
	}
	if got := prompt("Cities should ban private cars from their centres.", 2); strings.Contains(got, note) {
		t.Errorf("a game pinned to revision 2 has revision 3's wording")
	}
	if got := prompt("", 0); strings.Contains(got, note) {
		t.Errorf("a game without a claim has the free-text note")
	}
}
