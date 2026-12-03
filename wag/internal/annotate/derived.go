package annotate

import (
	"encoding/json"
	"runtime"
	"strings"
	"sync"
	"weak"
)

// derived is what the checks read of a dataset, worked out once for it: the
// files validate.py's rules read (validatorData), each claim's Kialo parents,
// and the claims of the discussion an inferred premise may cite. A run's
// report checks every claim against the same dataset; without it each check
// read every item again. A dataset's items and resources do not change once
// it is loaded; a copy with others (as tests make) is another dataset.
type derived struct {
	validatorOnce, parentsOnce, knownOnce sync.Once
	validator                             *validatorData
	parents                               map[string][][2]string
	known                                 map[string]bool
}

// derivedCache holds a dataset's derived data while the dataset is in use:
// keyed by a weak pointer, so that it does not keep the dataset, and dropped
// when the dataset is collected (the workbench loads datasets per request).
var derivedCache sync.Map // weak.Pointer[Dataset] -> *derived

func (d *Dataset) derived() *derived {
	k := weak.Make(d)
	if v, ok := derivedCache.Load(k); ok {
		return v.(*derived)
	}
	v, loaded := derivedCache.LoadOrStore(k, &derived{})
	if !loaded {
		runtime.AddCleanup(d, func(k weak.Pointer[Dataset]) { derivedCache.Delete(k) }, k)
	}
	return v.(*derived)
}

func (d *Dataset) validatorData() *validatorData {
	if d == nil {
		return &validatorData{}
	}
	x := d.derived()
	x.validatorOnce.Do(func() { x.validator = loadValidatorData(d) })
	return x.validator
}

// kialoParentPairs is a claim's Kialo parents in items.json, each its claim
// id and relation, in its order; none for a claim the dataset lacks.
func (d *Dataset) kialoParentPairs(claim string) [][2]string {
	x := d.derived()
	x.parentsOnce.Do(func() {
		m := map[string][][2]string{}
		for _, it := range d.Items {
			ps, err := readParents(it.Raw)
			if err != nil {
				continue
			}
			out := make([][2]string, 0, len(ps))
			for _, p := range ps {
				i := strings.LastIndex(p, " ") // "claim_id relation" (readParents); a relation has no space
				out = append(out, [2]string{p[:i], p[i+1:]})
			}
			m[it.ID] = out
		}
		x.parents = m
	})
	return x.parents[claim]
}

// discussionClaims are the claims an inferred premise may cite (R19): the
// dataset's, and those of each claim's context (its Kialo parents,
// ancestors, siblings and children). Each entry of a context list that is an
// object with a text claim_id names one; an entry that is not is skipped and
// the rest of its list kept, as validate.py skips it (CT16). An absent or
// null field names none; one that is not a list is refused when the dataset
// is read (checkContext, case SC7).
func (d *Dataset) discussionClaims() map[string]bool {
	x := d.derived()
	x.knownOnce.Do(func() {
		known := map[string]bool{}
		for _, it := range d.Items {
			known[it.ID] = true
			var raw map[string]json.RawMessage
			if json.Unmarshal(it.Raw, &raw) != nil {
				continue
			}
			for _, f := range []string{"kialo_parents", "ancestors", "siblings", "children"} {
				var entries []json.RawMessage
				if json.Unmarshal(raw[f], &entries) != nil {
					continue
				}
				for _, e := range entries {
					// The name as written, as R7 (readParents) and
					// validate.py read it (case SC13): a struct matched any
					// case of claim_id, the last of two spellings winning.
					var ref map[string]json.RawMessage
					if json.Unmarshal(e, &ref) != nil {
						continue
					}
					var id string
					if isText(ref["claim_id"], &id) {
						known[id] = true
					}
				}
			}
		}
		x.known = known
	})
	return x.known
}
