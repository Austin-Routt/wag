package annotate

import (
	"encoding/json"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
	"testing"
)

// The answer schemes (D075) are one list in the Go check (answerSchemes),
// which R11 and R22 read, and validate.py's ANSWER_SCHEMES. Until the review
// of 24 December 2026 (CODE-1) the Go check kept two lists by hand, and both
// lacked change 6's bridge_from_exceptional_case: validate.py refused a claim
// of that scheme that is not at an exception (R11), the Go check that routes
// annotation runs let it pass, and TestCheckInAgreesWithValidatePy could not
// see it, since it plants defects on the gold's records and the gold has no
// instance of that scheme.

// validatePyAnswerSchemes is validate.py's ANSWER_SCHEMES, read from its
// source as test_validate.py reads it.
func validatePyAnswerSchemes(t *testing.T) []string {
	t.Helper()
	src, err := os.ReadFile("../../../docs/kialo-batch2/validate.py")
	if err != nil {
		t.Fatal(err)
	}
	m := regexp.MustCompile(`ANSWER_SCHEMES = \(([^)]*)\)`).FindSubmatch(src)
	if m == nil {
		t.Fatal("validate.py has no ANSWER_SCHEMES = (...) tuple")
	}
	var out []string
	for _, x := range regexp.MustCompile(`'(\w+)'`).FindAllSubmatch(m[1], -1) {
		out = append(out, string(x[1]))
	}
	if len(out) == 0 {
		t.Fatal("validate.py's ANSWER_SCHEMES names no scheme")
	}
	return out
}

func TestAnswerSchemesAreValidatePys(t *testing.T) {
	py := validatePyAnswerSchemes(t)
	set := func(xs []string, who string) map[string]bool {
		m := map[string]bool{}
		for _, x := range xs {
			if m[x] {
				t.Errorf("%s lists %s twice", who, x)
			}
			m[x] = true
		}
		return m
	}
	inPy, inGo := set(py, "validate.py's ANSWER_SCHEMES"), set(answerSchemes, "answerSchemes")
	for _, w := range py {
		if !inGo[w] {
			t.Errorf("validate.py's ANSWER_SCHEMES has %s, the Go check's answerSchemes (validator_rules.go) does not", w)
		}
	}
	for _, w := range answerSchemes {
		if !inPy[w] {
			t.Errorf("the Go check's answerSchemes has %s, validate.py's ANSWER_SCHEMES does not", w)
		}
	}
}

// Each answer scheme, as the primary instance of a claim at its target's
// conclusion, is refused by R11 in both checks, with the same message: claim
// 13292.127, whose primary instance answers at an exception in the gold, is
// moved to the conclusion and its primary instance's scheme renamed, as the
// review's probe did. Its other messages (bindings and premises that are not
// the renamed scheme's) are not compared.
func TestAnAnswerSchemeAtAConclusionIsR11InBothChecks(t *testing.T) {
	py, err := exec.LookPath("python3")
	if err != nil {
		t.Skip("no python3")
	}
	d, c := builtin(t)
	dir, err := filepath.Abs("../../../docs/kialo-batch2")
	if err != nil {
		t.Fatal(err)
	}
	raw, err := os.ReadFile(filepath.Join(dir, "gold.json"))
	if err != nil {
		t.Fatal(err)
	}
	const claim = "13292.127"
	schemes := map[string]bool{}
	for _, w := range append(validatePyAnswerSchemes(t), answerSchemes...) {
		schemes[w] = true
	}
	names := make([]string, 0, len(schemes))
	for w := range schemes {
		names = append(names, w)
	}
	sort.Strings(names)
	tmp := t.TempDir()
	for _, w := range names {
		// The gold read as an annotator's file (TestCheckInAgreesWithValidatePy).
		var doc map[string]any
		if err := json.Unmarshal(raw, &doc); err != nil {
			t.Fatal(err)
		}
		doc["annotator"] = "x"
		delete(doc, "inputs")
		planted := false
		for _, x := range doc["items"].([]any) {
			it := x.(map[string]any)
			delete(it, "verified")
			tg, _ := it["target"].(map[string]any)
			if tg != nil {
				delete(tg, "accepted")
			}
			if it["kialo_claim_id"] != claim {
				continue
			}
			act := tg["actual"].(map[string]any)
			sc := it["instances"].([]any)[0].(map[string]any)["scheme"].(map[string]any)
			if act["part"] != "exception" || !isAnswerScheme(sc["walton_id"].(string)) {
				t.Fatalf("fixture: in the gold, %s is no answer at an exception (%v, %v)", claim, act["part"], sc["walton_id"])
			}
			act["part"] = "conclusion"
			sc["walton_id"] = w
			planted = true
		}
		if !planted {
			t.Fatalf("fixture: the gold has no claim %s", claim)
		}
		b, err := json.Marshal(doc)
		if err != nil {
			t.Fatal(err)
		}
		f := filepath.Join(tmp, w+".json")
		if err := os.WriteFile(f, b, 0o644); err != nil {
			t.Fatal(err)
		}
		cmd := exec.Command(py, "-I", "-B", "validate.py", f)
		cmd.Dir = dir
		out, _ := cmd.Output() // it exits 1 when it finds errors
		pyErrs := validatePyErrors(string(out))
		if pyErrs == nil {
			t.Fatalf("%s: validate.py printed no result: %s", w, out)
		}
		format, anns, err := parseAnnotationFile(b)
		if err != nil {
			t.Fatal(err)
		}
		want := "R11 its primary instance is the answer scheme " + w + ", but it is not at an exception"
		r11 := func(msgs []string) []string {
			var out []string
			for _, m := range msgs {
				if strings.HasPrefix(m, "R11 ") {
					out = append(out, m)
				}
			}
			return out
		}
		goR11, pyR11 := r11(c.CheckIn(anns[claim], d, anns, format)), r11(pyErrs[claim])
		if len(pyR11) != 1 || pyR11[0] != want {
			t.Errorf("%s at the conclusion as %s: validate.py says %q, not %q", claim, w, pyR11, want)
		}
		if len(goR11) != 1 || goR11[0] != want {
			t.Errorf("%s at the conclusion as %s: the Go check says %q, not %q", claim, w, goR11, want)
		}
	}
}
