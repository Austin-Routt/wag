package main

import "testing"

// D120 (since 2026-11-29): a price may give cache_read and cache_write rates,
// once each, finite and nonnegative; input and output stay required.
func TestPricesCacheRates(t *testing.T) {
	got, err := decodePrices([]byte(`{"*":{"cache_read":0.2,"input":4,"output":20,"cache_write":5},"m":{"output":2,"input":1}}`))
	if err != nil {
		t.Fatal(err)
	}
	star, m := got["*"], got["m"]
	if star.Input != 4 || star.Output != 20 || star.CacheRead == nil || *star.CacheRead != 0.2 || star.CacheWrite == nil || *star.CacheWrite != 5 {
		t.Errorf("the cache rates were not read: %+v", star)
	}
	if m.Input != 1 || m.Output != 2 || m.CacheRead != nil || m.CacheWrite != nil {
		t.Errorf("a price without cache rates has them: %+v", m)
	}
	zero, err := decodePrices([]byte(`{"*":{"input":1,"output":1,"cache_read":0,"cache_write":0}}`))
	if err != nil || zero["*"].CacheRead == nil || *zero["*"].CacheRead != 0 || zero["*"].CacheWrite == nil || *zero["*"].CacheWrite != 0 {
		t.Errorf("zero cache rates: %+v, %v", zero, err)
	}
	for _, raw := range []string{
		`{"*":{"input":1,"output":1,"cache_read":-1}}`,
		`{"*":{"input":1,"output":1,"cache_write":-0.5}}`,
		`{"*":{"input":1,"output":1,"cache_read":null}}`,
		`{"*":{"input":1,"output":1,"cache_write":"5"}}`,
		`{"*":{"input":1,"output":1,"cache_read":1,"cache_read":2}}`,
		`{"*":{"input":1,"output":1,"cache_write":1,"cache_write":1}}`,
		`{"*":{"output":1,"cache_read":1}}`,
		`{"*":{"input":1,"cache_write":1}}`,
		`{"*":{"input":1,"output":1,"cache":1}}`,
		`{"*":{"input":1,"output":1,"cache_read_5m":1}}`,
	} {
		if _, err := decodePrices([]byte(raw)); err == nil {
			t.Errorf("invalid price table accepted: %s", raw)
		}
	}
}
