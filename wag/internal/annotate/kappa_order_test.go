package annotate

import "testing"

// Cohen's kappa must be the same figure every time it is computed from the
// same labels. Seven claims, three categories: A's marginals are 1, 2, 4 and
// B's 1, 4, 2, with one agreement, so pe = 17/49, po = 7/49 and kappa is
// exactly -10/32 = -0.3125: a tie at the third decimal. Summing pe term by
// term over a Go map, whose order changes from run to run, gave -0.313 or
// -0.312 by chance (the review of 13 December 2026, finding B1).
func TestKappaDoesNotDependOnMapOrder(t *testing.T) {
	xs := []string{"a", "b", "b", "c", "c", "c", "c"}
	ys := []string{"b", "a", "c", "b", "b", "b", "c"}
	seen := map[float64]int{}
	for i := 0; i < 2000; i++ {
		k := kappa(xs, ys)
		if k.Kappa == nil {
			t.Fatal("kappa is defined here")
		}
		seen[*k.Kappa]++
	}
	if len(seen) != 1 {
		t.Fatalf("kappa of the same labels took %d values over 2000 runs: %v", len(seen), seen)
	}
	// agreement.py computes pe as an integer sum over n*n: 17/49. With the
	// same steps, (7/49 - 17/49) / (1 - 17/49) rounds as agreement.py rounds it.
	for k := range seen {
		if k != -0.313 {
			t.Errorf("kappa = %v; agreement.py's steps give -0.313 (python3: round3((1/7 - 17/49) / (1 - 17/49)))", k)
		}
	}
}
