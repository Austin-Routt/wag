package llm

import (
	"math"
	"strings"
	"testing"
)

// D120 (since 2026-11-29): a price may give the rates of the input tokens a
// provider reads from its prompt cache and writes to it, and the receipts
// price those tokens at them. The pilot's phase 1 is the case: its receipts
// said $44.49, priced every input token at the input rate, for a bill of
// $12.73 (wag-workspace verify/ethix-2026-11-27/pilot/results-phase1-2026-11-29/
// REPORT.md, section 2).

func f64(x float64) *float64 { return &x }

// Claude Opus 5.5's rates per million tokens: input $4, output $20, cache
// reads $0.20, five-minute cache writes $5 (1.25 times the input rate).
var opus55 = Price{Input: 4, Output: 20, CacheRead: f64(0.2), CacheWrite: f64(5)}

// The two runs' tokens as the phase-1 report has them. Claude's input count
// leaves out the cache's tokens; the adapter adds them in (anthropic.go), so
// InputTokens is all three.
type runTokens struct{ uncached, read, write, out int }

var phase1 = []runTokens{
	{uncached: 319458, read: 4180729, write: 85321, out: 198520}, // run (a), $6.51
	{uncached: 296501, read: 4221301, write: 86149, out: 187899}, // run (b), $6.22
}

func (r runTokens) usage() Usage {
	return Usage{InputTokens: intp(r.uncached + r.read + r.write), OutputTokens: intp(r.out),
		CachedTokens: intp(r.read), CacheWriteTokens: intp(r.write)}
}

// The receipts of an unlimited run (the kit's) reproduce the bill with the
// cache rates, and the old figure without them.
func TestBudgetCacheRatesPriceTheBill(t *testing.T) {
	for _, c := range []struct {
		name  string
		price Price
		a, ab float64
	}{
		{"cache rates", opus55, 6.5109828, 12.729972},
		{"no cache rates", Price{Input: 4, Output: 20}, 22.312432, 44.486216},
	} {
		b := &Budget{Prices: map[string]Price{"*": c.price}}
		for i, run := range phase1 {
			cl, _ := budgetClient(Profile{Name: "p", Provider: "mock"}, b, run.usage(), 0)
			if err := ask(cl, "x"); err != nil {
				t.Fatal(err)
			}
			if i == 0 && math.Abs(b.Spent().Cost-c.a) > 1e-9 {
				t.Errorf("%s: run (a) priced %.7f, want %.7f", c.name, b.Spent().Cost, c.a)
			}
		}
		s := b.Spent()
		if math.Abs(s.Cost-c.ab) > 1e-9 || s.Calls != 2 || s.Unpriced != 0 || b.Refused() {
			t.Errorf("%s: both runs %+v, want cost %.6f over 2 calls", c.name, s, c.ab)
		}
	}
}

// pricedUsage prices each part of the input at its rate; a cache rate not
// given is the input rate; cache counts that are not a part of the input are
// priced at the dearest input rate.
func TestBudgetPricedUsageParts(t *testing.T) {
	u := func(in, read, write int) Usage {
		return Usage{InputTokens: intp(in), CachedTokens: intp(read), CacheWriteTokens: intp(write)}
	}
	for _, c := range []struct {
		name    string
		in, out int
		u       Usage
		p       Price
		want    float64 // per million
	}{
		{"parts", 1000, 100, u(1000, 900, 50), opus55, 50*4 + 900*0.2 + 50*5 + 100*20},
		{"no cache counts", 1000, 100, Usage{InputTokens: intp(1000)}, opus55, 1000*4 + 100*20},
		{"read rate only", 1000, 0, u(1000, 900, 50), Price{Input: 4, Output: 20, CacheRead: f64(0.2)}, 50*4 + 900*0.2 + 50*4},
		{"write rate only", 1000, 0, u(1000, 900, 50), Price{Input: 4, Output: 20, CacheWrite: f64(5)}, 50*4 + 900*4 + 50*5},
		{"all of it read and written", 100, 0, u(100, 50, 50), opus55, 50*0.2 + 50*5},
		{"read more than the input", 100, 0, u(100, 150, 0), opus55, 100 * 5},
		{"read and written more than the input", 100, 0, u(100, 60, 50), opus55, 100 * 5},
		{"more than the input, no write rate", 100, 0, u(100, 150, 0), Price{Input: 4, Output: 20, CacheRead: f64(0.2)}, 100 * 4},
		{"a negative count is not a count", 100, 0, u(100, -5, -5), opus55, 100 * 4},
	} {
		if got := pricedUsage(c.in, c.out, c.u, c.p); math.Abs(got-c.want/1e6) > 1e-15 {
			t.Errorf("%s: %g, want %g", c.name, got, c.want/1e6)
		}
	}
}

// Under a cost limit, a call's reported tokens are charged at the cache
// rates, and the reservation, priced at the dearest input rate, covers a
// call whose whole input is written to the cache: no overrun is reported.
func TestBudgetCacheRatesUnderACostLimit(t *testing.T) {
	p := Profile{Name: "p", Provider: "mock", Params: Params{MaxOutputTokens: 1000}}
	text := strings.Repeat("x", 997) // with "sys", an estimate of 1000 input tokens
	b := &Budget{MaxCost: 1, Prices: map[string]Price{"*": opus55}}
	c, _ := budgetClient(p, b, Usage{InputTokens: intp(1000), CachedTokens: intp(900), CacheWriteTokens: intp(50), OutputTokens: intp(100)}, 0)
	if err := ask(c, text); err != nil {
		t.Fatal(err)
	}
	if s := b.Spent(); math.Abs(s.Cost-2630e-6) > 1e-15 || b.Halted() != "" {
		t.Fatalf("spent %+v, halted %q; want cost 2630e-6 and no halt", s, b.Halted())
	}
	b = &Budget{MaxCost: 1, Prices: map[string]Price{"*": opus55}}
	c, _ = budgetClient(p, b, Usage{InputTokens: intp(1000), CacheWriteTokens: intp(1000), OutputTokens: intp(1000)}, 0)
	if err := ask(c, text); err != nil {
		t.Fatalf("a call writing its whole input to the cache: %v (halted %q)", err, b.Halted())
	}
	if s := b.Spent(); math.Abs(s.Cost-0.025) > 1e-15 || b.Halted() != "" {
		t.Fatalf("spent %+v, halted %q; want cost 0.025 and no halt", s, b.Halted())
	}
	// The cost limit is checked at the dearest rate: 0.025 is refused under 0.0249.
	b = &Budget{MaxCost: 0.0249, Prices: map[string]Price{"*": opus55}}
	c, calls := budgetClient(p, b, Usage{}, 0)
	refusedByBudget(t, ask(c, text))
	if *calls != 0 {
		t.Fatalf("a refused call reached the provider %d times", *calls)
	}
}

// Without an input count, an unlimited budget prices the total at the
// dearest rate, the cache-write rate included.
func TestBudgetCacheWriteRateBoundsAnUnsplitTotal(t *testing.T) {
	b := &Budget{Prices: map[string]Price{"*": {Input: 4, Output: 3, CacheWrite: f64(5)}}}
	c, _ := budgetClient(Profile{Name: "p", Provider: "mock"}, b, Usage{TotalTokens: intp(100)}, 0)
	if err := ask(c, "x"); err != nil {
		t.Fatal(err)
	}
	if s := b.Spent(); math.Abs(s.Cost-500e-6) > 1e-15 {
		t.Fatalf("spent %+v; want 100 tokens at 5 per million", s)
	}
}

// A cache rate, when given, is finite and nonnegative; zero is a rate.
func TestBudgetCheckCacheRates(t *testing.T) {
	for _, r := range []float64{-1, math.NaN(), math.Inf(1), math.Inf(-1)} {
		for _, p := range []Price{{Input: 1, Output: 1, CacheRead: f64(r)}, {Input: 1, Output: 1, CacheWrite: f64(r)}} {
			if err := (&Budget{Prices: map[string]Price{"*": p}}).Check(); err == nil {
				t.Errorf("a cache rate of %v was accepted", r)
			}
		}
	}
	if err := (&Budget{Prices: map[string]Price{"*": {Input: 1, Output: 1, CacheRead: f64(0), CacheWrite: f64(0)}}}).Check(); err != nil {
		t.Errorf("zero cache rates: %v", err)
	}
}

// Malformed usage keeps at least its reservation: its input, whose split is
// not known, is priced at the dearest input rate, as the reservation was
// (the independent review of D120's commit, E6). A total smaller than the
// input and output reported is malformed.
func TestBudgetMalformedUsageKeepsItsReservation(t *testing.T) {
	p := Profile{Name: "p", Provider: "mock", Params: Params{MaxOutputTokens: 1000}}
	text := strings.Repeat("x", 997) // with "sys", an estimate of 1000 input tokens
	b := &Budget{MaxCost: 1, Prices: map[string]Price{"*": opus55}}
	c, _ := budgetClient(p, b, Usage{InputTokens: intp(1000), OutputTokens: intp(10), TotalTokens: intp(5)}, 0)
	_ = ask(c, text) // an accounting violation may stop later attempts; this one is charged
	if s := b.Spent(); s.Cost < 0.025-1e-12 {
		t.Fatalf("spent %+v: a malformed usage was charged less than its reservation, 0.025", s)
	}
}

// Under a cost limit too, a reply that gives only a total is bounded at the
// dearest rate, the cache-write rate included (the review's N1).
func TestBudgetUnsplitTotalUnderACostLimit(t *testing.T) {
	p := Profile{Name: "p", Provider: "mock", Params: Params{MaxOutputTokens: 10}}
	b := &Budget{MaxCost: 1, Prices: map[string]Price{"*": {Input: 4, Output: 3, CacheWrite: f64(5)}}}
	c, _ := budgetClient(p, b, Usage{TotalTokens: intp(100)}, 0)
	_ = ask(c, "x")
	if s := b.Spent(); math.Abs(s.Cost-500e-6) > 1e-15 {
		t.Fatalf("spent %+v; want 100 tokens at 5 per million", s)
	}
}
