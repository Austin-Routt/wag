package game

import (
	"io"
	"os"
	"testing"

	"github.com/yourorg/wag/internal/nascq"
)

// An assertion of negation signs alone is refused, and prints nothing: until
// the review of 24 December 2026 (CODE-9) the claim namespace check
// (CheckClaimNamespace, carneades.UndercutterStatement) sent "¬" to the term
// reader, which printed "EOF missing term" on the server's stderr.
func TestAnAssertionOfNegationSignsAlonePrintsNothing(t *testing.T) {
	gs := newDataGame(t, "Pro", "Con")
	r, w, err := os.Pipe()
	if err != nil {
		t.Fatal(err)
	}
	stderr := os.Stderr
	os.Stderr = w
	var results []*TurnResult
	for _, s := range []string{"¬", "¬¬", " ¬ "} {
		res, err := gs.ExecuteTurn(nascq.ProposedAction{Type: ActAssert, Statement: s})
		if err != nil {
			os.Stderr = stderr
			t.Fatal(err)
		}
		results = append(results, res)
	}
	os.Stderr = stderr
	w.Close()
	out, _ := io.ReadAll(r)
	for _, res := range results {
		if res.Accepted {
			t.Errorf("an assertion of negation signs alone was played: %+v", res)
		}
	}
	if len(out) > 0 {
		t.Errorf("the assertions printed: %q", out)
	}
}
