package server

import (
	"encoding/json"
	"net/http"
	"os"
	"path/filepath"
	"testing"
)

// An explicit Save game must durably retain manually played data too. Once
// opted in, later moves and a resumed session continue saving to that folder.
func TestExplicitSaveKeepsManualAndPastedGamesAcrossRestart(t *testing.T) {
	for _, kind := range []string{"human", "llm"} {
		t.Run(kind, func(t *testing.T) {
			s, ts := newTestServerWith(t)
			store := t.TempDir()
			if err := s.SetStore(store); err != nil {
				t.Fatal(err)
			}
			req := inquiry(2, nil)
			req.Seats[0].Kind, req.Seats[1].Kind = kind, kind
			var st State
			call(t, ts, "POST", "/api/games", req, &st)
			var saved struct{ State State }
			if code := call(t, ts, "POST", "/api/games/"+st.ID+"/save", map[string]any{}, &saved); code != http.StatusOK || saved.State.SavedTo == "" {
				t.Fatalf("explicit save: HTTP %d, folder %q", code, saved.State.SavedTo)
			}
			poster := func(path string, body any) moveReply { return post(t, ts, path, body) }
			play(t, poster, st.ID, json.RawMessage(`{"type":"assert","statement":"funded(route)"}`))
			var exported Export
			b, err := os.ReadFile(filepath.Join(saved.State.SavedTo, "export.json"))
			if err != nil || json.Unmarshal(b, &exported) != nil || len(exported.History) != 1 {
				t.Fatalf("the next move was not durably saved: %v, history %d", err, len(exported.History))
			}
			if b, err := os.ReadFile(filepath.Join(saved.State.SavedTo, "trace.jsonl")); err != nil || len(b) == 0 {
				t.Fatalf("trace: %v", err)
			}
			// A fresh server has no in-memory game. Resume from the files alone.
			s2, ts2 := newTestServerWith(t)
			if err := s2.SetStore(store); err != nil {
				t.Fatal(err)
			}
			rel, _ := filepath.Rel(store, saved.State.SavedTo)
			var resumed map[string]any
			if code := call(t, ts2, "POST", "/api/store/resume", map[string]string{"path": rel}, &resumed); code != http.StatusOK {
				t.Fatalf("restart resume: %d %v", code, resumed)
			}
			var list []map[string]any
			call(t, ts2, "GET", "/api/games", nil, &list)
			if len(list) != 1 {
				t.Fatalf("resumed sessions: %v", list)
			}
		})
	}
}

func TestExplicitSaveWithoutStoreRefusesInsteadOfClaimingSuccess(t *testing.T) {
	ts := newTestServer(t)
	var st State
	call(t, ts, "POST", "/api/games", inquiry(2, nil), &st)
	if code := call(t, ts, "POST", "/api/games/"+st.ID+"/save", map[string]any{}, nil); code == http.StatusOK {
		t.Fatal("save with no storage returned success")
	}
}
