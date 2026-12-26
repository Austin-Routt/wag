package annotate

import (
	"encoding/json"
	"fmt"
	"strings"
	"sync"

	"github.com/yourorg/wag/data"
)

// RetiredFile lists the scheme ids that a decision retired from walton.yml
// with no one successor (a split is not a rename: id-migrations.json maps one
// id to one), each with its successors and the decision. validate.py reads
// the same file (and a gold pins it, R16); since change 6 it lists rule (D026).
const RetiredFile = "annotation/retired.json"

// RetiredScheme is one retired id: what replaced it, and the decision.
type RetiredScheme struct {
	ReplacedBy []string `json:"replaced_by"`
	Decision   string   `json:"decision"`
	Date       string   `json:"date"`
	Note       string   `json:"note"`
}

var (
	retiredOnce sync.Once
	retired     map[string]RetiredScheme
	retiredErr  error
)

// Retired reads the retired ids of the data (RetiredFile), once.
func Retired() (map[string]RetiredScheme, error) {
	retiredOnce.Do(func() {
		b, err := data.Annotation.ReadFile(RetiredFile)
		if err != nil {
			retiredErr = err
			return
		}
		var f struct {
			Format  string                   `json:"format"`
			Schemes map[string]RetiredScheme `json:"schemes"`
		}
		if err := json.Unmarshal(b, &f); err != nil {
			retiredErr = fmt.Errorf("%s: %v", RetiredFile, err)
			return
		}
		if f.Format != "wag-retired-schemes/1" {
			retiredErr = fmt.Errorf("%s: format %q, not wag-retired-schemes/1", RetiredFile, f.Format)
			return
		}
		for id, r := range f.Schemes {
			if len(r.ReplacedBy) == 0 || r.Decision == "" {
				retiredErr = fmt.Errorf("%s: %s names no successor or no decision", RetiredFile, id)
				return
			}
		}
		retired = f.Schemes
	})
	return retired, retiredErr
}

// notAScheme is the check's message for an instance whose walton_id
// walton.yml lacks; for an id a decision retired, it names the successors and
// the decision, as validate.py's "unknown walton_id" does.
func notAScheme(wid string) string {
	msg := fmt.Sprintf("%s is not a scheme of walton.yml", wid)
	r, err := Retired()
	if err != nil {
		return msg + " (the retired ids could not be read: " + err.Error() + ")"
	}
	if x, ok := r[wid]; ok {
		msg += fmt.Sprintf(": retired by %s, replaced by %s", x.Decision, strings.Join(x.ReplacedBy, " or "))
	}
	return msg
}
