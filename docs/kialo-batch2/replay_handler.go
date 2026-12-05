// WAG's own HTTP handler (internal/server) on stdin and stdout, one JSON request a line, {"Method", "Path",
// "Body"}, and one response a line, {"status", "body"}: no listener, no port, no network. It is the replay's
// server in test_to_wag_handler.py, which builds it from this checkout's wag module with a build overlay
// (go build -overlay), so it is not part of the module. It serves the module's built-in data, as wag-server
// does without --data (the verifier V4 of the reviews of revision 3: its pipe_handler.go).
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"fmt"
	"net/http/httptest"
	"os"

	"github.com/yourorg/wag/internal/server"
)

type request struct {
	Method string
	Path   string
	Body   json.RawMessage
}

type response struct {
	Status int    `json:"status"`
	Body   string `json:"body"`
}

func main() {
	d, err := server.ReadData("")
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
	srv, err := server.New(d, "")
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
	h := srv.Handler()
	in := json.NewDecoder(bufio.NewReader(os.Stdin))
	out := json.NewEncoder(os.Stdout)
	for {
		var r request
		if err := in.Decode(&r); err != nil {
			return // the replay is over: its end of the pipe is closed
		}
		var body []byte
		if len(r.Body) > 0 && string(r.Body) != "null" {
			body = r.Body
		}
		rec := httptest.NewRecorder()
		req := httptest.NewRequest(r.Method, "http://localhost"+r.Path, bytes.NewReader(body))
		req.RemoteAddr = "127.0.0.1:1234"
		req.Header.Set("Content-Type", "application/json")
		h.ServeHTTP(rec, req)
		if err := out.Encode(response{rec.Code, rec.Body.String()}); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(2)
		}
	}
}
