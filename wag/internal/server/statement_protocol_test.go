package server

import (
	"encoding/json"
	"io"
	"net/http"
	"strings"
	"testing"
)

// The HTTP action contract already supports statement acts. A pasted reply
// must preserve the same statement and polarity instead of interpreting the
// assertion's statement as an argument's target and silently losing polarity.
func TestStatementActsSurviveTheTextProtocol(t *testing.T) {
	for _, tc := range []struct {
		reply, statement, target, polarity string
	}{
		{`{"action":{"type":"assert","statement":"night buses reduce isolation"}}`, "night buses reduce isolation", "", ""},
		{`{"action":{"type":"assert","statement":"residents work after midnight","target_stmt_id":"accessible(night_buses)","polarity":"for"}}`, "residents work after midnight", "accessible(night_buses)", "for"},
		{`{"action":{"type":"reveal","statement":"the route is funded","target_arg_id":"a1"}}`, "the route is funded", "", ""},
		// Existing argument aliases retain their existing meaning.
		{`{"action":{"type":"support","scheme":"sign","statement":"accessible(night_buses)","bindings":{"A":"late riders","B":"night service"}}}`, "", "accessible(night_buses)", ""},
	} {
		a, err := ParseReply(tc.reply)
		if err != nil || a.Statement != tc.statement || a.TargetStmtID != tc.target || a.Polarity != tc.polarity {
			t.Errorf("%s: got %+v, %v", tc.reply, a, err)
		}
	}
	if _, err := ParseReply(`{"action":{"type":"assert","statement":"funded(route)","polarity":["for"]}}`); err == nil {
		t.Fatal("a malformed semantic polarity was silently dropped")
	}
}

func getPrompt(t *testing.T, base, id string) string {
	t.Helper()
	r, err := http.Get(base + "/api/games/" + id + "/prompt")
	if err != nil {
		t.Fatal(err)
	}
	defer r.Body.Close()
	b, err := io.ReadAll(r.Body)
	if err != nil || r.StatusCode != http.StatusOK {
		t.Fatalf("prompt: %d %v", r.StatusCode, err)
	}
	return string(b)
}

func TestPastedAssertionCanBeQuestionedAndConceded(t *testing.T) {
	ts := newTestServer(t)
	var st State
	if code := call(t, ts, "POST", "/api/games", inquiry(2, nil), &st); code != http.StatusOK {
		t.Fatal(code)
	}
	var r moveReply
	if code := call(t, ts, "POST", "/api/games/"+st.ID+"/reply", map[string]string{"reply": `I offer this premise for discussion. {"action":{"type":"assert","statement":"funded(night_service)"}}`}, &r); code != http.StatusOK || r.Result["accepted"] != true {
		t.Fatalf("assertion through the text protocol: %d %+v", code, r.Result)
	}
	prompt := getPrompt(t, ts.URL, st.ID)
	if !strings.Contains(prompt, "### Statement acts") || !strings.Contains(prompt, "funded(night_service)") || !strings.Contains(prompt, `"type":"why"`) {
		t.Fatalf("the next seat is not told how to question the bare statement: %s", prompt)
	}
	for _, a := range []string{
		`{"type":"why","target_stmt_id":"funded(night_service)"}`,
		`{"type":"support","scheme_id":"AS:expert_opinion","target_stmt_id":"funded(night_service)","variable_bindings":{"W":"the municipal auditor","D":"transport budgets"}}`,
		`{"type":"concede","target_stmt_id":"funded(night_service)"}`,
	} {
		if code := call(t, ts, "POST", "/api/games/"+st.ID+"/reply", map[string]string{"reply": `{"action":` + a + `}`}, &r); code != http.StatusOK || r.Result["accepted"] != true {
			t.Fatalf("%s: %d %+v", a, code, r.Result)
		}
	}
	var exported map[string]json.RawMessage
	if code := call(t, ts, "GET", "/api/games/"+st.ID+"/export", nil, &exported); code != http.StatusOK {
		t.Fatal(code)
	}
	if !strings.Contains(string(exported["history"]), `"statement":"funded(night_service)"`) {
		t.Fatal("export lost the statement of the pasted assertion")
	}
}

func TestMalformedPastedReplyGivesRepairFeedback(t *testing.T) {
	ts := newTestServer(t)
	var before State
	if code := call(t, ts, "POST", "/api/games", inquiry(2, nil), &before); code != http.StatusOK {
		t.Fatal(code)
	}
	var errReply map[string]string
	if code := call(t, ts, "POST", "/api/games/"+before.ID+"/reply", map[string]string{"reply": "I support night buses."}, &errReply); code != http.StatusBadRequest {
		t.Fatal(code)
	}
	var after State
	call(t, ts, "GET", "/api/games/"+before.ID, nil, &after)
	if after.Version <= before.Version || after.Rejection != errReply["error"] || after.Active != before.Active || len(after.Log) != len(before.Log) {
		t.Fatalf("parse refusal should refresh feedback without consuming a turn: before %+v after %+v error %v", before, after, errReply)
	}
	if !strings.Contains(getPrompt(t, ts.URL, before.ID), errReply["error"]) {
		t.Fatal("the replacement prompt omits the parser feedback")
	}
}

func TestRecordedPromptRevisionsRetainTheirStatementParser(t *testing.T) {
	for _, rev := range []int{1, 2} {
		ts := newTestServer(t)
		req := inquiry(2, nil)
		req.PromptRevision = rev
		var st State
		call(t, ts, "POST", "/api/games", req, &st)
		if strings.Contains(getPrompt(t, ts.URL, st.ID), "### Statement acts") {
			t.Fatalf("revision %d acquired new prompt text", rev)
		}
		var r moveReply
		call(t, ts, "POST", "/api/games/"+st.ID+"/reply", map[string]string{"reply": `{"action":{"type":"assert","statement":"funded(route)"}}`}, &r)
		if r.Result["accepted"] == true || !strings.Contains(r.Result["error"].(string), "A1:") {
			t.Fatalf("revision %d's historical parse changed: %+v", rev, r.Result)
		}
	}
}

func TestStatementActPromptsKeepTheExistingModeRestrictions(t *testing.T) {
	// A0 excludes statement acts in moderated games and in games with a
	// record set. Parsing the fields must not bypass those engine rules.
	check := func(t *testing.T, base string, prompt string, send func() moveReply) {
		t.Helper()
		if strings.Contains(prompt, "### Statement acts") {
			t.Fatalf("%s offers statement acts in an excluded mode", base)
		}
		r := send()
		if r.Result["accepted"] == true || !strings.Contains(r.Result["error"].(string), "A0:") {
			t.Fatalf("mode restriction bypassed: %+v", r.Result)
		}
	}
	t.Run("moderated", func(t *testing.T) {
		ts := newTestServer(t)
		req := inquiry(2, nil)
		req.Moderated = true
		var st State
		call(t, ts, "POST", "/api/games", req, &st)
		check(t, ts.URL, getPrompt(t, ts.URL, st.ID), func() moveReply {
			var r moveReply
			call(t, ts, "POST", "/api/games/"+st.ID+"/reply", map[string]string{"reply": `{"action":{"type":"assert","statement":"funded(route)"}}`}, &r)
			return r
		})
	})
	t.Run("record-set", func(t *testing.T) {
		g := newEG(t)
		check(t, g.ts.URL, getPrompt(t, g.ts.URL, g.id), func() moveReply {
			var r moveReply
			call(t, g.ts, "POST", "/api/games/"+g.id+"/reply", map[string]string{"reply": `{"action":{"type":"assert","statement":"funded(route)"}}`}, &r)
			return r
		})
	})
}

func TestCurrentReplyConfidenceHasTheDeclaredRange(t *testing.T) {
	for _, confidence := range []string{"-0.1", "1.2", `"42"`} {
		raw := `{"action":{"type":"abstain"},"confidence":` + confidence + `}`
		if _, err := ParseReplyFull(raw); err == nil || !strings.Contains(err.Error(), "confidence") {
			t.Fatalf("out-of-range confidence %s was accepted: %v", confidence, err)
		}
		// A recorded older conversation retains the response it accepted.
		if r, err := parseReplyVersion(raw, false, false); err != nil || r.Confidence == nil {
			t.Fatalf("legacy confidence parsing changed: %+v %v", r, err)
		}
	}
	for _, confidence := range []string{"0", "0.5", "1"} {
		if _, err := ParseReplyFull(`{"action":{"type":"abstain"},"confidence":` + confidence + `}`); err != nil {
			t.Fatalf("valid confidence %s: %v", confidence, err)
		}
	}
}
