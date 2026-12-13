package server

import (
	"bufio"
	"encoding/json"
	"fmt"
	"io"
	"net"
	"net/http"
	"strconv"
	"strings"
	"testing"
	"time"
)

// A client that sends a move's headers and then stalls its body must not
// stop the server for everyone else. Before the review of 13 December 2026
// (finding B21) handleGame read the body with the server's lock held, and
// the server set no read deadline: one stalled connection froze every game,
// the list of games and /api/meta until it closed.
func TestStalledBodyDoesNotStopTheServer(t *testing.T) {
	ts := newTestServer(t)
	defer ts.Close()
	var st State
	if code := do(t, ts, "POST", "/api/games", map[string]any{"mode": "debate", "claim": "should_be_performed(x)",
		"seats": []map[string]string{{"name": "A", "kind": "human"}, {"name": "B", "kind": "human"}}}, &st); code != 200 {
		t.Fatalf("new game: HTTP %d", code)
	}
	addr := strings.TrimPrefix(ts.URL, "http://")
	c, err := net.Dial("tcp", addr)
	if err != nil {
		t.Fatal(err)
	}
	defer c.Close()
	// The headers of a move and the first bytes of its body; the rest never comes.
	fmt.Fprintf(c, "POST /api/games/%s/move HTTP/1.1\r\nHost: %s\r\nContent-Type: application/json\r\nContent-Length: 200\r\n\r\n{\"action\":", st.ID, addr)
	time.Sleep(200 * time.Millisecond) // the server has the headers and waits for the body

	client := &http.Client{Timeout: 3 * time.Second}
	for _, path := range []string{"/api/games/" + st.ID, "/api/games", "/api/meta"} {
		resp, err := client.Get(ts.URL + path)
		if err != nil {
			t.Fatalf("GET %s while another request's body is stalled: %v (the stalled request holds the server)", path, err)
		}
		io.Copy(io.Discard, resp.Body)
		resp.Body.Close()
		if resp.StatusCode != 200 {
			t.Errorf("GET %s: HTTP %d", path, resp.StatusCode)
		}
	}
}

// A stalled body is given up after bodyReadTimeout, with an answer that says
// so, and the game is as it was.
func TestStalledBodyIsGivenUp(t *testing.T) {
	old := bodyReadTimeout
	bodyReadTimeout = 300 * time.Millisecond
	defer func() { bodyReadTimeout = old }()
	ts := newTestServer(t)
	defer ts.Close()
	var st State
	do(t, ts, "POST", "/api/games", map[string]any{"mode": "debate", "claim": "should_be_performed(x)",
		"seats": []map[string]string{{"name": "A", "kind": "human"}, {"name": "B", "kind": "human"}}}, &st)
	addr := strings.TrimPrefix(ts.URL, "http://")
	c, err := net.Dial("tcp", addr)
	if err != nil {
		t.Fatal(err)
	}
	defer c.Close()
	fmt.Fprintf(c, "POST /api/games/%s/move HTTP/1.1\r\nHost: %s\r\nContent-Type: application/json\r\nContent-Length: 200\r\n\r\n{\"action\":", st.ID, addr)
	c.SetReadDeadline(time.Now().Add(5 * time.Second))
	b, _ := io.ReadAll(c)
	if !strings.Contains(string(b), "408") || !strings.Contains(string(b), "did not arrive") {
		t.Fatalf("a stalled body should be answered 408 with the reason; got %q", string(b))
	}
	var after State
	do(t, ts, "GET", "/api/games/"+st.ID, nil, &after)
	if len(after.Log) != 0 || after.Version != st.Version {
		t.Errorf("the game changed: version %d -> %d, %d moves", st.Version, after.Version, len(after.Log))
	}
}

// A client that asks for the connection to be closed (Python's urllib does)
// and whose request body the handler does not read (an import by id, a
// computer player's move, a save) gets its whole answer. Go closes such a
// connection without draining the unread body, and the kernel then resets it,
// which can cost the client the answer: the full-depth import of discussion
// 13292, 183 KB, failed about one time in four from urllib (finding B9).
// Here the handler ignores a body that arrives after the headers.
func TestUnreadBodyDoesNotResetTheAnswer(t *testing.T) {
	ts := newTestServer(t)
	defer ts.Close()
	var st State
	do(t, ts, "POST", "/api/games", map[string]any{"mode": "debate", "claim": "should_be_performed(x)",
		"seats": []map[string]string{{"name": "A", "kind": "greedy"}, {"name": "B", "kind": "greedy"}}}, &st)
	addr := strings.TrimPrefix(ts.URL, "http://")
	for i := 0; i < 20; i++ {
		c, err := net.Dial("tcp", addr)
		if err != nil {
			t.Fatal(err)
		}
		body := `{"padding":"` + strings.Repeat("x", 4000) + `"}`
		// /ai reads no body: the rule bot to move plays.
		fmt.Fprintf(c, "POST /api/games/%s/ai HTTP/1.1\r\nHost: %s\r\nContent-Type: application/json\r\nConnection: close\r\nContent-Length: %d\r\n\r\n", st.ID, addr, len(body))
		time.Sleep(20 * time.Millisecond) // the body comes in a later packet
		io.WriteString(c, body)
		c.SetReadDeadline(time.Now().Add(10 * time.Second))
		resp, err := http.ReadResponse(bufio.NewReader(c), nil)
		if err != nil {
			c.Close()
			t.Fatalf("request %d: no answer: %v", i, err)
		}
		b, err := io.ReadAll(resp.Body)
		c.Close()
		if err != nil {
			t.Fatalf("request %d: the answer was cut off: %v (after %d bytes)", i, err, len(b))
		}
		if resp.StatusCode != 200 && resp.StatusCode != 409 { // 409: the game is over
			t.Fatalf("request %d: HTTP %d %s", i, resp.StatusCode, b)
		}
		if !json.Valid(b) {
			t.Fatalf("request %d: the answer is incomplete (%d bytes)", i, len(b))
		}
		if cl := resp.Header.Get("Content-Length"); cl != strconv.Itoa(len(b)) {
			t.Fatalf("request %d: Content-Length %q for %d bytes", i, cl, len(b))
		}
	}
}

// What a handler writes reaches the client as it wrote it: status, headers
// and body, for an answer, an error and a download.
func TestBufferedAnswersAreWhatTheHandlersWrote(t *testing.T) {
	ts := newTestServer(t)
	defer ts.Close()
	var st State
	do(t, ts, "POST", "/api/games", map[string]any{"mode": "debate", "claim": "should_be_performed(x)",
		"seats": []map[string]string{{"name": "A", "kind": "human"}, {"name": "B", "kind": "human"}}}, &st)
	for _, c := range []struct {
		path, ctype, disposition string
		status                   int
	}{
		{"/api/games/" + st.ID, "application/json", "", 200},
		{"/api/games/" + st.ID + "/prompt", "text/plain; charset=utf-8", "", 200},
		{"/api/games/" + st.ID + "/export", "application/json", "attachment; filename=wag-game-" + st.ID + ".json", 200},
		{"/api/games/none", "application/json", "", 404},
		{"/api/games/" + st.ID + "/nothing", "application/json", "", 404},
	} {
		resp, err := http.Get(ts.URL + c.path)
		if err != nil {
			t.Fatal(err)
		}
		b, _ := io.ReadAll(resp.Body)
		resp.Body.Close()
		if resp.StatusCode != c.status || resp.Header.Get("Content-Type") != c.ctype || resp.Header.Get("Content-Disposition") != c.disposition || len(b) == 0 {
			t.Errorf("GET %s: HTTP %d, Content-Type %q, Content-Disposition %q, %d bytes; want %d, %q, %q", c.path,
				resp.StatusCode, resp.Header.Get("Content-Type"), resp.Header.Get("Content-Disposition"), len(b), c.status, c.ctype, c.disposition)
		}
	}
	// The page itself is served as before, not through the buffer.
	resp, err := http.Get(ts.URL + "/")
	if err != nil {
		t.Fatal(err)
	}
	resp.Body.Close()
	if resp.StatusCode != 200 || !strings.HasPrefix(resp.Header.Get("Content-Type"), "text/html") {
		t.Errorf("GET /: HTTP %d, %q", resp.StatusCode, resp.Header.Get("Content-Type"))
	}
}
