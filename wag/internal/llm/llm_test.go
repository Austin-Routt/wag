package llm

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/anthropics/anthropic-sdk-go"
)

// fakeServer records the requests it gets and answers with handle.
type fakeServer struct {
	mu     sync.Mutex
	reqs   []*http.Request
	bodies []map[string]any
	*httptest.Server
}

func newFake(t *testing.T, handle func(w http.ResponseWriter, n int)) *fakeServer {
	f := &fakeServer{}
	f.Server = httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		b, _ := io.ReadAll(r.Body)
		var m map[string]any
		_ = json.Unmarshal(b, &m)
		f.mu.Lock()
		f.reqs = append(f.reqs, r)
		f.bodies = append(f.bodies, m)
		n := len(f.reqs)
		f.mu.Unlock()
		handle(w, n)
	}))
	t.Cleanup(f.Close)
	return f
}

func fp(f float64) *float64 { return &f }

func conversation() []Message {
	return []Message{{Role: "user", Content: "the board"}, {Role: "assistant", Content: "my move"}, {Role: "user", Content: "rejected: try again"}}
}

// The Gemini adapter sends the system prompt, the conversation with the
// model's turns as "model", the parameters and the key (in a header, not the
// URL), and reads the answer without its thought parts, with the usage.
func TestGeminiRequestAndResponse(t *testing.T) {
	f := newFake(t, func(w http.ResponseWriter, n int) {
		w.Header().Set("Content-Type", "application/json")
		io.WriteString(w, `{"candidates":[{"content":{"role":"model","parts":[{"text":"hidden","thought":true},{"text":"{\"action\":"},{"text":"{\"type\":\"abstain\"}}"}]},"finishReason":"STOP"}],
			"usageMetadata":{"promptTokenCount":120,"candidatesTokenCount":15,"thoughtsTokenCount":40,"totalTokenCount":175},
			"modelVersion":"gemini-test-001","responseId":"resp-1"}`)
	})
	t.Setenv("GEMINI_API_KEY", "test-key-123")
	t.Setenv("GOOGLE_API_KEY", "")
	c, err := NewClient(Profile{Name: "g", Provider: "gemini", BaseURL: f.URL, Params: Params{Model: "gemini-test", Temperature: fp(0.5), Output: "json", Effort: "low"}})
	if err != nil {
		t.Fatal(err)
	}
	var attempts []Attempt
	resp, err := c.Complete(context.Background(), c.Request("You play WAG.", conversation()), func(a Attempt) { attempts = append(attempts, a) })
	if err != nil {
		t.Fatal(err)
	}
	if resp.Text != `{"action":{"type":"abstain"}}` || resp.FinishReason != "STOP" || resp.Model != "gemini-test-001" || resp.ResponseID != "resp-1" {
		t.Fatalf("response: %+v", resp)
	}
	if *resp.Usage.InputTokens != 120 || *resp.Usage.OutputTokens != 15 || *resp.Usage.ReasoningTokens != 40 || *resp.Usage.TotalTokens != 175 || resp.Usage.CachedTokens != nil {
		t.Fatalf("usage: %+v", resp.Usage)
	}
	r := f.reqs[0]
	if !strings.HasSuffix(r.URL.Path, "/models/gemini-test:generateContent") || strings.Contains(r.URL.String(), "test-key") {
		t.Fatalf("URL %s", r.URL)
	}
	if r.Header.Get("X-Goog-Api-Key") != "test-key-123" {
		t.Fatalf("key header: %v", r.Header)
	}
	body := f.bodies[0]
	contents := body["contents"].([]any)
	roles := []string{}
	for _, c := range contents {
		roles = append(roles, c.(map[string]any)["role"].(string))
	}
	if strings.Join(roles, ",") != "user,model,user" {
		t.Fatalf("roles %v", roles)
	}
	sys, _ := json.Marshal(body["systemInstruction"])
	gc, _ := json.Marshal(body["generationConfig"])
	if !strings.Contains(string(sys), "You play WAG.") || !strings.Contains(string(gc), `"temperature":0.5`) ||
		!strings.Contains(string(gc), `"responseMimeType":"application/json"`) || !strings.Contains(string(gc), `"thinkingLevel":"LOW"`) ||
		strings.Contains(string(gc), "includeThoughts") {
		t.Fatalf("system %s, config %s", sys, gc)
	}
	if len(attempts) != 1 || attempts[0].Response == nil || attempts[0].Request.System != "You play WAG." || len(attempts[0].Request.Messages) != 3 {
		t.Fatalf("attempts: %+v", attempts)
	}
	if b, _ := json.Marshal(attempts[0]); strings.Contains(string(b), "test-key") {
		t.Fatal("the key is in the trace")
	}
}

// A daily quota used up (the API asks for hours) is not retried: one
// attempt, and the error says it is exhausted.
func TestGeminiQuotaExhausted(t *testing.T) {
	f := newFake(t, func(w http.ResponseWriter, n int) {
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(429)
		io.WriteString(w, `{"error":{"code":429,"message":"Quota exceeded for metric: generate_content_free_tier_requests, limit: 20","status":"RESOURCE_EXHAUSTED",
			"details":[{"@type":"type.googleapis.com/google.rpc.RetryInfo","retryDelay":"26560s"}]}}`)
	})
	t.Setenv("GEMINI_API_KEY", "k")
	c, err := NewClient(Profile{Name: "g", Provider: "gemini", BaseURL: f.URL, Params: Params{Model: "m"}})
	if err != nil {
		t.Fatal(err)
	}
	c.Sleep = NoWait
	var attempts []Attempt
	_, err = c.Complete(context.Background(), c.Request("", []Message{{Role: "user", Content: "hi"}}), func(a Attempt) { attempts = append(attempts, a) })
	e, ok := err.(*Error)
	if !ok || e.Kind != KindRateLimit || !e.Exhausted() || e.Retryable() || len(attempts) != 1 {
		t.Fatalf("%v, %d attempts", err, len(attempts))
	}
	if (&Error{Kind: KindRateLimit, RetryAfter: 30 * time.Second}).Exhausted() {
		t.Fatal("a per-minute limit is not a quota used up")
	}
}

// A rate limit is retried after the delay the API asks for; the trace has
// both attempts.
func TestGeminiRateLimitRetry(t *testing.T) {
	f := newFake(t, func(w http.ResponseWriter, n int) {
		w.Header().Set("Content-Type", "application/json")
		if n == 1 {
			w.WriteHeader(429)
			io.WriteString(w, `{"error":{"code":429,"message":"Quota exceeded","status":"RESOURCE_EXHAUSTED",
				"details":[{"@type":"type.googleapis.com/google.rpc.RetryInfo","retryDelay":"37s"}]}}`)
			return
		}
		io.WriteString(w, `{"candidates":[{"content":{"parts":[{"text":"ok"}]},"finishReason":"STOP"}]}`)
	})
	t.Setenv("GEMINI_API_KEY", "k")
	c, err := NewClient(Profile{Name: "g", Provider: "gemini", BaseURL: f.URL, Params: Params{Model: "m"}})
	if err != nil {
		t.Fatal(err)
	}
	var slept []time.Duration
	c.Sleep = func(_ context.Context, d time.Duration) error { slept = append(slept, d); return nil }
	var attempts []Attempt
	resp, err := c.Complete(context.Background(), c.Request("", []Message{{Role: "user", Content: "hi"}}), func(a Attempt) { attempts = append(attempts, a) })
	if err != nil || resp.Text != "ok" {
		t.Fatalf("%v %+v", err, resp)
	}
	if len(attempts) != 2 || attempts[0].Error == nil || attempts[0].Error.Kind != KindRateLimit || attempts[0].Error.RetryAfter != 37*time.Second || attempts[1].N != 2 {
		t.Fatalf("attempts: %+v", attempts)
	}
	if resp.Usage.InputTokens != nil {
		t.Fatal("unreported usage must stay unknown")
	}
	if len(slept) < 2 || slept[1] != 37*time.Second {
		t.Fatalf("waits %v", slept)
	}
}

// A blocked answer, and a missing key, are errors of their kind.
func TestGeminiBlockedAndNoKey(t *testing.T) {
	f := newFake(t, func(w http.ResponseWriter, n int) {
		w.Header().Set("Content-Type", "application/json")
		io.WriteString(w, `{"candidates":[{"finishReason":"SAFETY"}]}`)
	})
	t.Setenv("GEMINI_API_KEY", "k")
	c, _ := NewClient(Profile{Name: "g", Provider: "gemini", BaseURL: f.URL, Params: Params{Model: "m"}})
	_, err := c.Complete(context.Background(), c.Request("", []Message{{Role: "user", Content: "hi"}}), nil)
	if e, ok := err.(*Error); !ok || e.Kind != KindBlocked {
		t.Fatalf("%v", err)
	}
	if len(f.reqs) != 1 {
		t.Fatal("a blocked answer is not retried")
	}
	t.Setenv("GEMINI_API_KEY", "")
	t.Setenv("GOOGLE_API_KEY", "")
	if _, err := NewClient(Profile{Name: "g", Provider: "gemini", Params: Params{Model: "m"}}); err == nil || !strings.Contains(err.Error(), "GEMINI_API_KEY") {
		t.Fatalf("no key: %v", err)
	}
}

// The OpenAI-compatible adapter sends the system prompt as a message, only
// the parameters set, and reads the answer, its usage, and the request ID;
// a reasoning block before the answer is dropped.
func TestOpenAICompatible(t *testing.T) {
	f := newFake(t, func(w http.ResponseWriter, n int) {
		w.Header().Set("X-Request-Id", "req-9")
		io.WriteString(w, `{"id":"chatcmpl-1","model":"qwen3-8b","choices":[{"message":{"content":"<think>long</think>\n{\"action\":{\"type\":\"abstain\"}}","reasoning_content":"x"},"finish_reason":"stop"}],
			"usage":{"prompt_tokens":50,"completion_tokens":9,"total_tokens":59,"completion_tokens_details":{"reasoning_tokens":4}}}`)
	})
	c, err := NewClient(Profile{Name: "local", Provider: "lmstudio", BaseURL: f.URL + "/v1", Params: Params{Model: "qwen3-8b", MaxOutputTokens: 900, Output: "json",
		Extra: map[string]any{"chat_template_kwargs": map[string]any{"enable_thinking": false}}}})
	if err != nil {
		t.Fatal(err)
	}
	resp, err := c.Complete(context.Background(), c.Request("Sys", conversation()), nil)
	if err != nil {
		t.Fatal(err)
	}
	if resp.Text != `{"action":{"type":"abstain"}}` || resp.RequestID != "req-9" || resp.Model != "qwen3-8b" || *resp.Usage.ReasoningTokens != 4 || resp.Meta["reasoning_block_removed"] != true {
		t.Fatalf("%+v", resp)
	}
	if f.reqs[0].URL.Path != "/v1/chat/completions" || f.reqs[0].Header.Get("Authorization") != "" {
		t.Fatalf("%s %v", f.reqs[0].URL.Path, f.reqs[0].Header)
	}
	b := f.bodies[0]
	msgs := b["messages"].([]any)
	if len(msgs) != 4 || msgs[0].(map[string]any)["role"] != "system" || msgs[2].(map[string]any)["role"] != "assistant" {
		t.Fatalf("messages %v", msgs)
	}
	if b["max_tokens"] != 900.0 || b["temperature"] != nil || b["response_format"].(map[string]any)["type"] != "json_object" || b["chat_template_kwargs"] == nil {
		t.Fatalf("body %v", b)
	}
}

// OpenAI itself needs a key, and uses max_completion_tokens; an error's
// Retry-After is kept.
func TestOpenAIKeyAndErrors(t *testing.T) {
	t.Setenv("OPENAI_API_KEY", "")
	if _, err := NewClient(Profile{Name: "o", Provider: "openai", Params: Params{Model: "gpt-x"}}); err == nil || !strings.Contains(err.Error(), "OPENAI_API_KEY") {
		t.Fatalf("%v", err)
	}
	f := newFake(t, func(w http.ResponseWriter, n int) {
		w.Header().Set("Retry-After", "7")
		w.WriteHeader(429)
		io.WriteString(w, `{"error":{"message":"slow down","type":"rate_limit_exceeded"}}`)
	})
	t.Setenv("OPENAI_API_KEY", "sk-test")
	c, err := NewClient(Profile{Name: "o", Provider: "openai", BaseURL: f.URL, Retries: -1, Params: Params{Model: "gpt-x", MaxOutputTokens: 100}})
	if err != nil {
		t.Fatal(err)
	}
	_, err = c.Complete(context.Background(), c.Request("", []Message{{Role: "user", Content: "hi"}}), nil)
	e, ok := err.(*Error)
	if !ok || e.Kind != KindRateLimit || e.RetryAfter != 7*time.Second || !strings.Contains(e.Message, "slow down") {
		t.Fatalf("%v", err)
	}
	if f.reqs[0].Header.Get("Authorization") != "Bearer sk-test" || f.bodies[0]["max_completion_tokens"] != 100.0 || len(f.reqs) != 1 {
		t.Fatalf("%v %v", f.reqs[0].Header, f.bodies[0])
	}
}

// The Anthropic adapter, through the SDK, against a fake Messages API.
func TestAnthropic(t *testing.T) {
	f := newFake(t, func(w http.ResponseWriter, n int) {
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("Request-Id", "req_abc")
		io.WriteString(w, `{"id":"msg_1","type":"message","role":"assistant","model":"claude-test","content":[{"type":"text","text":"ok"}],
			"stop_reason":"end_turn","usage":{"input_tokens":30,"output_tokens":2,"cache_read_input_tokens":0}}`)
	})
	t.Setenv("WAG_TEST_ANTHROPIC_KEY", "sk-ant-test")
	c, err := NewClient(Profile{Name: "c", Provider: "anthropic", BaseURL: f.URL, APIKeyEnv: "WAG_TEST_ANTHROPIC_KEY", Params: Params{Model: "claude-test", Effort: "low"}})
	if err != nil {
		t.Fatal(err)
	}
	resp, err := c.Complete(context.Background(), c.Request("Sys", conversation()), nil)
	if err != nil {
		t.Fatal(err)
	}
	if resp.Text != "ok" || resp.RequestID != "req_abc" || resp.FinishReason != "end_turn" || *resp.Usage.InputTokens != 30 {
		t.Fatalf("%+v", resp)
	}
	b := f.bodies[0]
	if b["model"] != "claude-test" || len(b["messages"].([]any)) != 3 || f.reqs[0].Header.Get("X-Api-Key") != "sk-ant-test" {
		t.Fatalf("%v %v", b, f.reqs[0].Header)
	}
}

// The system prompt is marked for Claude's prompt cache; with thinking_display
// the request asks for Claude's reasoning summaries, which the response keeps
// apart from the answer; the usage counts every input token, the cache's reads
// and writes among them, as the other providers count their input.
func TestAnthropicCacheThinkingUsage(t *testing.T) {
	f := newFake(t, func(w http.ResponseWriter, n int) {
		w.Header().Set("Content-Type", "application/json")
		usage := `"usage":{"input_tokens":120,"output_tokens":40,"cache_creation_input_tokens":40000,"cache_read_input_tokens":0}`
		if n > 1 {
			usage = `"usage":{"input_tokens":120,"output_tokens":40,"cache_creation_input_tokens":0,"cache_read_input_tokens":40000}`
		}
		io.WriteString(w, `{"id":"msg_1","type":"message","role":"assistant","model":"claude-test","content":[
			{"type":"thinking","thinking":"The claim cites studies.","signature":"sig1"},
			{"type":"thinking","thinking":"So expert opinion, not sign.","signature":"sig2"},
			{"type":"text","text":"{\"x\":1}"}],"stop_reason":"end_turn",`+usage+`}`)
	})
	t.Setenv("WAG_TEST_ANTHROPIC_KEY", "sk-ant-test")
	c, err := NewClient(Profile{Name: "c", Provider: "anthropic", BaseURL: f.URL, APIKeyEnv: "WAG_TEST_ANTHROPIC_KEY",
		Params: Params{Model: "claude-test", Effort: "high", ThinkingDisplay: "summarized"}})
	if err != nil {
		t.Fatal(err)
	}
	for i := 0; i < 2; i++ {
		resp, err := c.Complete(context.Background(), c.Request("The guidelines", conversation()), nil)
		if err != nil {
			t.Fatal(err)
		}
		if resp.Text != `{"x":1}` || resp.Thinking != "The claim cites studies.\n\nSo expert opinion, not sign." {
			t.Fatalf("answer %q, thinking %q", resp.Text, resp.Thinking)
		}
		u := resp.Usage
		write, read := 40000, 0
		if i == 1 {
			write, read = 0, 40000
		}
		if *u.InputTokens != 40120 || *u.CacheWriteTokens != write || *u.CachedTokens != read || *u.OutputTokens != 40 {
			t.Fatalf("call %d: usage %d in, %d written, %d read, %d out", i+1, *u.InputTokens, *u.CacheWriteTokens, *u.CachedTokens, *u.OutputTokens)
		}
	}
	b := f.bodies[0]
	sys, _ := b["system"].([]any)
	if len(sys) != 1 {
		t.Fatalf("system %v", b["system"])
	}
	block := sys[0].(map[string]any)
	if block["text"] != "The guidelines" || block["cache_control"].(map[string]any)["type"] != "ephemeral" {
		t.Fatalf("system block %v", block)
	}
	if th, _ := b["thinking"].(map[string]any); th["type"] != "adaptive" || th["display"] != "summarized" {
		t.Fatalf("thinking %v", b["thinking"])
	}
	// Without thinking_display the request leaves thinking to the model's default, as before.
	c2, _ := NewClient(Profile{Name: "c2", Provider: "anthropic", BaseURL: f.URL, APIKeyEnv: "WAG_TEST_ANTHROPIC_KEY", Params: Params{Model: "claude-test"}})
	if _, err := c2.Complete(context.Background(), c2.Request("Sys", conversation()), nil); err != nil {
		t.Fatal(err)
	}
	if _, ok := f.bodies[2]["thinking"]; ok {
		t.Fatalf("thinking sent without thinking_display: %v", f.bodies[2]["thinking"])
	}
}

// A profile without base_url calls the API's own address, not one another
// program set in ANTHROPIC_BASE_URL (where the key would go too).
func TestAnthropicIgnoresBaseURLFromTheEnvironment(t *testing.T) {
	answer := func(w http.ResponseWriter, n int) {
		w.Header().Set("Content-Type", "application/json")
		io.WriteString(w, `{"id":"m","type":"message","role":"assistant","model":"claude-test","content":[{"type":"text","text":"ok"}],
			"stop_reason":"end_turn","usage":{"input_tokens":3,"output_tokens":1}}`)
	}
	elsewhere, api := newFake(t, answer), newFake(t, answer)
	t.Setenv("ANTHROPIC_BASE_URL", elsewhere.URL)
	t.Setenv("WAG_TEST_ANTHROPIC_KEY", "sk-ant-test")
	defer func(u string) { anthropicBaseURL = u }(anthropicBaseURL)
	anthropicBaseURL = api.URL
	c, err := NewClient(Profile{Name: "c", Provider: "anthropic", APIKeyEnv: "WAG_TEST_ANTHROPIC_KEY", Params: Params{Model: "claude-test"}})
	if err != nil {
		t.Fatal(err)
	}
	if _, err := c.Complete(context.Background(), c.Request("Sys", conversation()), nil); err != nil {
		t.Fatal(err)
	}
	if len(elsewhere.reqs) != 0 || len(api.reqs) != 1 {
		t.Fatalf("%d calls to ANTHROPIC_BASE_URL, %d to the API", len(elsewhere.reqs), len(api.reqs))
	}
}

// thinking_display is Claude's: summarized or omitted, on an anthropic profile
// (or a mock or command one, a dry run of it); refused elsewhere and in any
// other value, from a profiles file or an option.
func TestThinkingDisplayProfiles(t *testing.T) {
	for _, tc := range []struct {
		provider, display string
		ok                bool
	}{{"anthropic", "summarized", true}, {"anthropic", "omitted", true}, {"mock", "summarized", true}, {"anthropic", "", true},
		{"anthropic", "full", false}, {"gemini", "summarized", false}, {"openai", "summarized", false}} {
		p := Profile{Name: "p", Provider: tc.provider, Params: Params{Model: "m", ThinkingDisplay: tc.display}}
		if err := p.Check(); (err == nil) != tc.ok {
			t.Errorf("%s %q: %v", tc.provider, tc.display, err)
		}
	}
}

// A Claude profile may ask for up to the most a Claude model writes in one
// answer. Its calls are sent in one response unless the SDK would not send their
// output limit so (it expects such a call to take more than ten minutes, at an
// hour for 128,000 tokens); those are streamed (TestAnthropicStreamsALargeOutputLimit).
func TestAnthropicOutputLimitProfiles(t *testing.T) {
	for _, tc := range []struct {
		provider string
		limit    int
		ok       bool
	}{{"anthropic", 0, true}, {"anthropic", 16000, true}, {"anthropic", 21333, true}, {"anthropic", 32000, true},
		{"anthropic", MaxAnthropicOutput, true}, {"anthropic", MaxAnthropicOutput + 1, false},
		{"mock", 32000, true}, {"command", 32000, true}, {"gemini", 32000, true}} {
		p := Profile{Name: "p", Provider: tc.provider, Command: []string{"true"}, Params: Params{Model: "m", MaxOutputTokens: tc.limit}}
		if err := p.Check(); (err == nil) != tc.ok {
			t.Errorf("%s %d: %v", tc.provider, tc.limit, err)
		}
	}
	// The bound between a call in one response and a streamed one is the SDK's own.
	at := func(n int64) anthropic.BetaMessageNewParams {
		return anthropic.BetaMessageNewParams{Model: "claude-opus-5-5", MaxTokens: n}
	}
	if streams(at(16000)) || streams(at(21333)) || !streams(at(21334)) || !streams(at(MaxAnthropicOutput)) {
		t.Errorf("streamed: 16000 %v, 21333 %v, 21334 %v, %d %v", streams(at(16000)), streams(at(21333)), streams(at(21334)),
			MaxAnthropicOutput, streams(at(MaxAnthropicOutput)))
	}
	if _, err := anthropic.CalculateNonStreamingTimeout(21333, "claude-opus-5-5", nil); err != nil {
		t.Errorf("the SDK refuses 21333 without streaming: %v", err)
	}
}

// A call whose output limit the SDK would not send in one response is streamed,
// and its events are put back together into the answer, the reasoning, the stop
// reason, the request id and the usage a call in one response gives; a call
// under the bound is sent as before. A stream cut before its message ends is an
// error asked again (a network one), not a short answer; an error event inside
// the stream (overloaded) is the server's, asked again too.
func TestAnthropicStreamsALargeOutputLimit(t *testing.T) {
	start := `{"type":"message_start","message":{"id":"msg_s","type":"message","role":"assistant","model":"claude-test","content":[],` +
		`"stop_reason":null,"usage":{"input_tokens":120,"output_tokens":1,"cache_creation_input_tokens":0,"cache_read_input_tokens":40000}}}`
	whole := []string{start,
		`{"type":"content_block_start","index":0,"content_block":{"type":"thinking","thinking":"","signature":""}}`,
		`{"type":"content_block_delta","index":0,"delta":{"type":"thinking_delta","thinking":"Align the "}}`,
		`{"type":"content_block_delta","index":0,"delta":{"type":"thinking_delta","thinking":"synonyms."}}`,
		`{"type":"content_block_delta","index":0,"delta":{"type":"signature_delta","signature":"sig"}}`,
		`{"type":"content_block_stop","index":0}`,
		`{"type":"content_block_start","index":1,"content_block":{"type":"text","text":""}}`,
		`{"type":"content_block_delta","index":1,"delta":{"type":"text_delta","text":"{\"decisions\":"}}`,
		`{"type":"content_block_delta","index":1,"delta":{"type":"text_delta","text":"[]}"}}`,
		`{"type":"content_block_stop","index":1}`,
		`{"type":"message_delta","delta":{"stop_reason":"end_turn","stop_sequence":null},"usage":{"output_tokens":30000}}`,
		`{"type":"message_stop"}`}
	var mu sync.Mutex
	serve := whole
	f := newFake(t, func(w http.ResponseWriter, n int) {
		mu.Lock()
		events := serve
		mu.Unlock()
		if events == nil {
			w.Header().Set("Content-Type", "application/json")
			io.WriteString(w, `{"id":"msg_1","type":"message","role":"assistant","model":"claude-test","content":[{"type":"text","text":"ok"}],`+
				`"stop_reason":"end_turn","usage":{"input_tokens":3,"output_tokens":1}}`)
			return
		}
		w.Header().Set("Content-Type", "text/event-stream")
		w.Header().Set("Request-Id", "req_stream")
		for _, e := range events {
			var m map[string]any
			_ = json.Unmarshal([]byte(e), &m)
			fmt.Fprintf(w, "event: %s\ndata: %s\n\n", m["type"], e)
		}
	})
	t.Setenv("WAG_TEST_ANTHROPIC_KEY", "sk-ant-test")
	client := func(limit int) *Client {
		c, err := NewClient(Profile{Name: "c", Provider: "anthropic", BaseURL: f.URL, APIKeyEnv: "WAG_TEST_ANTHROPIC_KEY", Retries: -1,
			Params: Params{Model: "claude-test", MaxOutputTokens: limit, Effort: "high", ThinkingDisplay: "summarized"}})
		if err != nil {
			t.Fatal(err)
		}
		return c
	}
	resp, err := client(64000).Complete(context.Background(), client(64000).Request("Sys", conversation()), nil)
	if err != nil {
		t.Fatal(err)
	}
	u := resp.Usage
	if resp.Text != `{"decisions":[]}` || resp.Thinking != "Align the synonyms." || resp.FinishReason != "end_turn" ||
		resp.RequestID != "req_stream" || resp.ResponseID != "msg_s" || resp.Model != "claude-test" ||
		*u.InputTokens != 40120 || *u.CachedTokens != 40000 || *u.CacheWriteTokens != 0 || *u.OutputTokens != 30000 {
		t.Fatalf("%+v usage %d in, %d read, %d written, %d out", resp, *u.InputTokens, *u.CachedTokens, *u.CacheWriteTokens, *u.OutputTokens)
	}
	if b := f.bodies[0]; b["stream"] != true || b["max_tokens"] != float64(64000) {
		t.Fatalf("stream %v, max_tokens %v", b["stream"], b["max_tokens"])
	}
	// Under the bound: one response, as before.
	mu.Lock()
	serve = nil
	mu.Unlock()
	if resp, err := client(20000).Complete(context.Background(), client(20000).Request("Sys", conversation()), nil); err != nil || resp.Text != "ok" {
		t.Fatalf("%v %+v", err, resp)
	}
	if b := f.bodies[1]; b["stream"] != nil || b["max_tokens"] != float64(20000) {
		t.Fatalf("stream %v, max_tokens %v", b["stream"], b["max_tokens"])
	}
	// A stream cut before its message ends, and an error event inside it.
	for _, tc := range []struct {
		events []string
		kind   string
	}{{whole[:9], KindNetwork}, {[]string{start, `{"type":"error","error":{"type":"overloaded_error","message":"Overloaded"}}`}, KindServer}} {
		mu.Lock()
		serve = tc.events
		mu.Unlock()
		_, err := client(64000).Complete(context.Background(), client(64000).Request("Sys", conversation()), nil)
		var e *Error
		if !errors.As(err, &e) || e.Kind != tc.kind || !e.Retryable() {
			t.Errorf("%d events: %v (want a %s error, asked again)", len(tc.events), err, tc.kind)
		}
	}
}

// The command provider passes the request on standard input.
func TestCommand(t *testing.T) {
	c, err := NewClient(Profile{Name: "x", Provider: "command", Command: []string{"sh", "-c", `grep -q '"content":"hi"' && echo '{"text":"fine","model":"script"}'`}})
	if err != nil {
		t.Fatal(err)
	}
	resp, err := c.Complete(context.Background(), c.Request("", []Message{{Role: "user", Content: "hi"}}), nil)
	if err != nil || resp.Text != "fine" || resp.Model != "script" {
		t.Fatalf("%v %+v", err, resp)
	}
	c, _ = NewClient(Profile{Name: "x", Provider: "command", Retries: -1, Command: []string{"sh", "-c", "echo broken >&2; exit 3"}})
	if _, err := c.Complete(context.Background(), c.Request("", nil), nil); err == nil || !strings.Contains(err.Error(), "broken") {
		t.Fatalf("%v", err)
	}
}

// Not every error is retried; min_interval spaces calls.
func TestClientPolicy(t *testing.T) {
	calls := 0
	m := &Mock{Fn: func(Request) (*Response, error) {
		calls++
		return nil, &Error{Provider: "mock", Kind: KindAuth, Message: "bad key"}
	}}
	c := WithProvider(Profile{Name: "m", Provider: "mock"}, m)
	if _, err := c.Complete(context.Background(), c.Request("", nil), nil); err == nil || calls != 1 {
		t.Fatalf("an auth error is not retried: %v, %d calls", err, calls)
	}
	c = WithProvider(Profile{Name: "m", Provider: "mock", MinInterval: Duration(time.Hour)}, &Mock{})
	var waits []time.Duration
	c.Sleep = func(_ context.Context, d time.Duration) error { waits = append(waits, d); return nil }
	for i := 0; i < 2; i++ {
		if _, err := c.Complete(context.Background(), c.Request("", nil), nil); err != nil {
			t.Fatal(err)
		}
	}
	if waits[len(waits)-1] < 59*time.Minute {
		t.Fatalf("the second call should wait about an hour: %v", waits)
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, err := WithProvider(Profile{Name: "m", Provider: "mock"}, &Mock{}).Complete(ctx, Request{}, nil); err == nil || err.(*Error).Kind != KindCanceled {
		t.Fatalf("canceled: %v", err)
	}
}

func TestProfiles(t *testing.T) {
	ps, err := ParseProfiles([]byte(`{"profiles":[{"name":"flash","provider":"gemini","model":"gemini-2.5-flash","temperature":0.7,"min_interval":"6s","output":"json"},
		{"name":"local","provider":"lmstudio","model":"qwen3-8b","timeout":120}]}`))
	if err != nil || len(ps) != 2 || *ps[0].Temperature != 0.7 || time.Duration(ps[0].MinInterval) != 6*time.Second || time.Duration(ps[1].Timeout) != 2*time.Minute {
		t.Fatalf("%v %+v", err, ps)
	}
	for _, bad := range []string{
		`[{"name":"a","provider":"gemini","model":"m","api_key":"AIza…"}]`,
		`[{"name":"a","provider":"gemini","model":"m","temprature":1}]`,
		`[{"name":"a","provider":"nope","model":"m"}]`,
		`[{"name":"a","provider":"gemini"}]`,
		`[{"name":"a","provider":"openai-compatible","model":"m"}]`,
		`[{"name":"a","provider":"gemini","model":"m"},{"name":"a","provider":"gemini","model":"n"}]`,
	} {
		if _, err := ParseProfiles([]byte(bad)); err == nil {
			t.Errorf("accepted %s", bad)
		}
	}
	p, err := ParseSpec("fast=gemini:gemini-2.5-flash,temperature=0.2,min_interval=4s,seed=7,output=json")
	if err != nil || p.Name != "fast" || p.Model != "gemini-2.5-flash" || *p.Seed != 7 || time.Duration(p.MinInterval) != 4*time.Second {
		t.Fatalf("%v %+v", err, p)
	}
	if p, err := ParseSpec("lmstudio:qwen3-8b,base_url=http://127.0.0.1:1234/v1"); err != nil || p.Name != "lmstudio:qwen3-8b" || p.BaseURL != "http://127.0.0.1:1234/v1" {
		t.Fatalf("%v %+v", err, p)
	}
	if p, err := ParseSpec("anthropic:claude-opus-5-5,effort=high,thinking_display=summarized"); err != nil || p.ThinkingDisplay != "summarized" || p.Effort != "high" {
		t.Fatalf("%v %+v", err, p)
	}
	if _, err := ParseSpec("gemini:m,thinking_display=summarized"); err == nil {
		t.Fatal("thinking_display taken on a gemini profile")
	}
	if _, err := ParseSpec("gemini:m,api_key=AIza"); err == nil {
		t.Fatal("a key on the command line")
	}
	t.Setenv("GEMINI_API_KEY", "a")
	t.Setenv("GOOGLE_API_KEY", "b")
	if k, v := (&Profile{Provider: "gemini"}).key(); k != "a" || v != "GEMINI_API_KEY" {
		t.Fatalf("GEMINI_API_KEY comes first: %s %s", k, v)
	}
}

func TestStripThink(t *testing.T) {
	for in, want := range map[string]string{"plain": "plain", "<think>a</think>\n\nb": "b", "  <think>a": "", "x <think>y</think>": "x <think>y</think>"} {
		if got, _ := stripThink(in); got != want {
			t.Errorf("%q: %q", in, got)
		}
	}
}

// Gemini answers a wrong key with HTTP 400: it is an auth error.
func TestGeminiWrongKey(t *testing.T) {
	f := newFake(t, func(w http.ResponseWriter, n int) {
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(400)
		io.WriteString(w, `{"error":{"code":400,"message":"API key not valid. Please pass a valid API key.","status":"INVALID_ARGUMENT"}}`)
	})
	c, _ := NewClient(Profile{Name: "g", Provider: "gemini", BaseURL: f.URL, APIKey: "wrong", Params: Params{Model: "m"}})
	_, err := c.Complete(context.Background(), c.Request("", []Message{{Role: "user", Content: "hi"}}), nil)
	if e, ok := err.(*Error); !ok || e.Kind != KindAuth || len(f.reqs) != 1 {
		t.Fatalf("%v, %d requests", err, len(f.reqs))
	}
	if f.reqs[0].Header.Get("X-Goog-Api-Key") != "wrong" {
		t.Fatal("the dashboard's key is not used")
	}
}
