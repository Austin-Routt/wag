package server

import (
	"bytes"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"strconv"
	"strings"
	"time"
)

// No handler of the API reads from or writes to the network itself: outside
// wraps the API so that a request's body is in memory before its handler
// runs, and the handler's answer is sent after it has returned (the review
// of 13 December 2026, findings B9 and B21).
//
// The handlers take the server's lock for the whole request, and one lock
// guards every game. Reading a body or writing an answer with it held made
// every other request wait for that client: a move whose body stalled after
// its headers stopped every game, the list of games and /api/meta until the
// connection closed, and the server set no deadline. Nothing here changes
// what a handler does or answers.
//
// It also ends an intermittent failure for clients that ask for the
// connection to be closed, as Python's urllib does: Go does not drain the
// unread body of such a request, the kernel resets a connection closed with
// unread data, and the client can lose the answer. Several handlers read no
// body (an import by id, a computer player's move, a save).

// bodyLimit is the largest body the API takes for a request, which is what
// its handler reads at most: 8 MB (readJSON), 64 MB for a Kialo graph to
// import, 256 MB for one to make a dataset from. Another computer sends
// moves, replies and notes, which are small, and its body is read before its
// key is: 1 MB, so that a computer without a key cannot fill the memory.
func bodyLimit(r *http.Request) int64 {
	if !fromThisComputer(r) {
		return 1 << 20
	}
	switch {
	case strings.HasPrefix(r.URL.Path, "/api/annotate/"):
		return 256 << 20
	case r.URL.Path == "/api/kialo/import":
		return 64 << 20
	}
	return 8 << 20
}

// bodyReadTimeout is how long a request's body may take to arrive once its
// headers have (a variable so that a test can shorten it).
var bodyReadTimeout = 2 * time.Minute

func outside(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if !strings.HasPrefix(r.URL.Path, "/api/") {
			next.ServeHTTP(w, r) // the page's own files
			return
		}
		if r.Body != nil && r.Body != http.NoBody {
			rc := http.NewResponseController(w)
			_ = rc.SetReadDeadline(time.Now().Add(bodyReadTimeout)) // a writer without a connection (a test's recorder) has none
			limit := bodyLimit(r)
			b, err := io.ReadAll(io.LimitReader(r.Body, limit+1))
			_ = rc.SetReadDeadline(time.Time{})
			if err != nil {
				code := http.StatusBadRequest
				if errors.Is(err, os.ErrDeadlineExceeded) {
					code = http.StatusRequestTimeout
					err = fmt.Errorf("the request's body did not arrive within %v", bodyReadTimeout)
					w.Header().Set("Connection", "close")
				} else {
					err = fmt.Errorf("bad request: the body could not be read: %v", err)
				}
				httpError(w, err, code)
				return
			}
			if int64(len(b)) > limit {
				w.Header().Set("Connection", "close") // the rest of the body is not read
				httpError(w, fmt.Errorf("the request's body is larger than %d MB", limit>>20), http.StatusRequestEntityTooLarge)
				return
			}
			r.Body = io.NopCloser(bytes.NewReader(b))
		}
		bw := &answer{header: http.Header{}}
		next.ServeHTTP(bw, r)
		for k, v := range bw.header {
			w.Header()[k] = v
		}
		if w.Header().Get("Content-Length") == "" { // the whole answer is here: no chunks
			w.Header().Set("Content-Length", strconv.Itoa(bw.body.Len()))
		}
		if bw.status != 0 {
			w.WriteHeader(bw.status)
		}
		_, _ = w.Write(bw.body.Bytes())
	})
}

// answer keeps what a handler writes until the handler has returned.
type answer struct {
	header http.Header
	status int
	body   bytes.Buffer
}

func (a *answer) Header() http.Header { return a.header }

func (a *answer) WriteHeader(code int) {
	if a.status == 0 {
		a.status = code
	}
}

func (a *answer) Write(b []byte) (int, error) {
	if a.status == 0 {
		a.status = http.StatusOK
	}
	return a.body.Write(b)
}
