package llm

import (
	"context"
	"errors"
	"net/http"
	"strings"

	"github.com/anthropics/anthropic-sdk-go"
	"github.com/anthropics/anthropic-sdk-go/option"
	"github.com/anthropics/anthropic-sdk-go/shared/constant"
)

// Anthropic calls the Claude API through Anthropic's SDK (Messages). A
// declined request is served again by a model the API picks for the
// refusal's category (server-side fallback), instead of failing; the
// response's model says which served it. The system prompt is marked for
// Anthropic's prompt cache, so that a call within five minutes of the last
// one reads it at the model-specific cache-read rate instead of the full
// input rate (an annotation run sends the same guidelines and scheme collection
// with every claim).
type Anthropic struct {
	client anthropic.Client
}

// anthropicBaseURL is the API's address unless a profile names another
// (base_url). The SDK would otherwise take ANTHROPIC_BASE_URL from the
// environment, where another program (Claude Code, a proxy) may have set
// it: the calls, and the key, would go there while the run records no
// endpoint.
var anthropicBaseURL = "https://api.anthropic.com"

func newAnthropic(p Profile) (*Anthropic, error) {
	// The SDK retries on its own by default; WAG retries (Client), so that
	// every attempt is traced.
	opts := []option.RequestOption{option.WithMaxRetries(0)}
	if p.APIKey != "" || p.APIKeyEnv != "" { // else the SDK's own: ANTHROPIC_API_KEY, or an `ant auth login` profile
		key, _ := p.key()
		if key == "" {
			return nil, &Error{Provider: "anthropic", Kind: KindAuth, Message: "no API key: set " + p.APIKeyEnv + " in the environment"}
		}
		opts = append(opts, option.WithAPIKey(key))
	}
	if p.BaseURL != "" {
		opts = append(opts, option.WithBaseURL(p.BaseURL))
	} else {
		opts = append(opts, option.WithBaseURL(anthropicBaseURL))
	}
	return &Anthropic{client: anthropic.NewClient(opts...)}, nil
}

func (a *Anthropic) Name() string { return "anthropic" }

func (a *Anthropic) Complete(ctx context.Context, req Request) (*Response, error) {
	msgs := make([]anthropic.BetaMessageParam, 0, len(req.Messages))
	for _, m := range req.Messages {
		switch m.Role {
		case "user":
			msgs = append(msgs, anthropic.NewBetaUserMessage(anthropic.NewBetaTextBlock(m.Content)))
		case "assistant":
			msgs = append(msgs, anthropic.BetaMessageParam{Role: anthropic.BetaMessageParamRoleAssistant,
				Content: []anthropic.BetaContentBlockParamUnion{anthropic.NewBetaTextBlock(m.Content)}})
		default:
			return nil, &Error{Provider: "anthropic", Kind: KindInvalid, Message: "unknown role " + m.Role}
		}
	}
	params := anthropic.BetaMessageNewParams{
		Model:     anthropic.Model(req.Model),
		MaxTokens: 16000,
		Messages:  msgs,
		Fallbacks: anthropic.BetaFallbacksParamUnion{OfDefault: constant.ValueOf[constant.Default]()},
		Betas:     []anthropic.AnthropicBeta{anthropic.AnthropicBetaServerSideFallback2026_07_01},
	}
	if req.System != "" {
		params.System = []anthropic.BetaTextBlockParam{{Text: req.System, CacheControl: anthropic.NewBetaCacheControlEphemeralParam()}}
	}
	switch req.ThinkingDisplay {
	case "":
	case "summarized", "omitted":
		params.Thinking = anthropic.BetaThinkingConfigParamUnion{OfAdaptive: &anthropic.BetaThinkingConfigAdaptiveParam{
			Display: anthropic.BetaThinkingConfigAdaptiveDisplay(req.ThinkingDisplay)}}
	default:
		return nil, &Error{Provider: "anthropic", Kind: KindInvalid, Message: "thinking_display is summarized or omitted, not " + req.ThinkingDisplay}
	}
	if req.MaxOutputTokens > 0 {
		params.MaxTokens = int64(req.MaxOutputTokens)
	}
	if req.Effort != "" {
		params.OutputConfig = anthropic.BetaOutputConfigParam{Effort: anthropic.BetaOutputConfigEffort(req.Effort)}
	}
	if req.Temperature != nil {
		params.Temperature = anthropic.Float(*req.Temperature)
	}
	if req.TopP != nil {
		params.TopP = anthropic.Float(*req.TopP)
	}
	if req.TopK != nil {
		params.TopK = anthropic.Int(int64(*req.TopK))
	}
	var httpResp *http.Response
	resp, err := a.client.Beta.Messages.New(ctx, params, option.WithResponseInto(&httpResp))
	if err != nil {
		var ae *anthropic.Error
		if errors.As(err, &ae) {
			e := &Error{Provider: "anthropic", Kind: kindOfStatus(ae.StatusCode), Status: ae.StatusCode, RequestID: ae.RequestID,
				Message: truncate(err.Error(), 500), Err: err}
			if ae.StatusCode == 529 { // overloaded
				e.Kind = KindServer
			}
			return nil, e
		}
		return nil, AsError("anthropic", err)
	}
	// Claude's input_tokens leave out what the cache served and what it wrote;
	// InputTokens counts them all, as the other providers count their input.
	in := resp.Usage.InputTokens + resp.Usage.CacheCreationInputTokens + resp.Usage.CacheReadInputTokens
	out := &Response{Model: string(resp.Model), ResponseID: resp.ID, FinishReason: string(resp.StopReason),
		Usage: Usage{InputTokens: intp(int(in)), OutputTokens: intp(int(resp.Usage.OutputTokens)),
			CachedTokens: intp(int(resp.Usage.CacheReadInputTokens)), CacheWriteTokens: intp(int(resp.Usage.CacheCreationInputTokens))}}
	if httpResp != nil {
		out.RequestID = httpResp.Header.Get("Request-Id")
	}
	// An unusable answer is an error, returned with the partial response:
	// its usage may be billed, and the budget and the trace keep it.
	if resp.StopReason == anthropic.BetaStopReasonRefusal {
		return out, &Error{Provider: "anthropic", Kind: KindBlocked, RequestID: out.RequestID,
			Message: "Claude declined (" + string(resp.StopDetails.Category) + ")"}
	}
	var text, thinking strings.Builder
	for _, b := range resp.Content {
		switch t := b.AsAny().(type) {
		case anthropic.BetaTextBlock:
			text.WriteString(t.Text)
		case anthropic.BetaThinkingBlock:
			if t.Thinking != "" {
				if thinking.Len() > 0 {
					thinking.WriteString("\n\n")
				}
				thinking.WriteString(t.Thinking)
			}
		}
	}
	out.Text = text.String()
	out.Thinking = thinking.String()
	if strings.TrimSpace(out.Text) == "" {
		return out, &Error{Provider: "anthropic", Kind: KindEmpty, RequestID: out.RequestID, Message: "no text in the answer (stop reason " + out.FinishReason + ")"}
	}
	return out, nil
}
