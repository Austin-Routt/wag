package carneades

import (
	caes "github.com/carneades/carneades-4/src/engine/caes"
)

// Checkpoint is a restorable record of the argument graph's structure: which
// statements, arguments and issues exist, every statement's argument list,
// issue, undercutter flag, text and label, every argument's undercutter and
// weight, every issue's positions and proof standard, and the assumption
// list, default provenance and questioned statements.
//
// Review defect #5: a move rejected as cyclic was undone by RemoveArguments
// only, which left behind the statements, issues, assumptions and undercutter
// pointers the move had created. Restore puts the graph back exactly.
//
// An issue's proof standard is restored too (the review of 24 December 2026,
// its E1): the opening argument of a debate with no claim yet makes its
// conclusion the claim at the claim's standard (MakeIssue), also when the
// conclusion is already a position of an issue, formed under PE; a
// simulation of that argument (a preview, a moderated game's trial) left the
// issue at the claim's standard.
type Checkpoint struct {
	stmts       map[string]stmtState
	args        map[string]*caes.Statement // argument ID -> its undercutter at checkpoint time
	premises    map[string]int             // argument ID -> its number of premises at checkpoint time (Reveal adds one)
	schemes     map[string]*caes.Scheme    // argument ID -> its scheme at checkpoint time (Reveal replaces it)
	weights     map[string]float64         // argument ID -> its weight as last evaluated (a move evaluated before it is refused: reveal's H2)
	issues      map[string]issueState
	assumptions []string
	defaults    map[string]bool
	questioned  []string
}

// issueState is an issue as a checkpoint found it: its positions and its
// proof standard.
type issueState struct {
	positions []*caes.Statement
	standard  caes.Standard
}

type stmtState struct {
	stmt          *caes.Statement
	args          []*caes.Argument
	issue         *caes.Issue
	isUndercutter bool
	text          string
	label         caes.Label
}

// Checkpoint records the graph's current structure.
func (a *Adapter) Checkpoint() *Checkpoint {
	a.mu.Lock()
	defer a.mu.Unlock()
	cp := &Checkpoint{
		stmts:       make(map[string]stmtState, len(a.Graph.Statements)),
		args:        make(map[string]*caes.Statement, len(a.Graph.Arguments)),
		premises:    make(map[string]int, len(a.Graph.Arguments)),
		schemes:     make(map[string]*caes.Scheme, len(a.Graph.Arguments)),
		weights:     make(map[string]float64, len(a.Graph.Arguments)),
		issues:      make(map[string]issueState, len(a.Graph.Issues)),
		assumptions: append([]string{}, a.Graph.Assumptions...),
		defaults:    make(map[string]bool, len(a.Graph.Defaults)),
		questioned:  append([]string{}, a.Graph.Questioned...),
	}
	for id, isDefault := range a.Graph.Defaults {
		cp.defaults[id] = isDefault
	}
	for id, s := range a.Graph.Statements {
		cp.stmts[id] = stmtState{stmt: s, args: append([]*caes.Argument{}, s.Args...), issue: s.Issue,
			isUndercutter: s.IsUndercutter, text: s.Text, label: s.Label}
	}
	for id, arg := range a.Graph.Arguments {
		cp.args[id] = arg.Undercutter
		cp.premises[id] = len(arg.Premises)
		cp.schemes[id] = arg.Scheme
		cp.weights[id] = arg.Weight
	}
	for id, is := range a.Graph.Issues {
		cp.issues[id] = issueState{positions: append([]*caes.Statement{}, is.Positions...), standard: is.Standard}
	}
	return cp
}

// Restore puts the graph back to the checkpoint: everything created since is
// removed and everything changed is reset. The statement, argument and issue
// objects that existed at the checkpoint are kept (pointers held elsewhere
// stay valid).
func (a *Adapter) Restore(cp *Checkpoint) {
	if cp == nil {
		return
	}
	a.mu.Lock()
	defer a.mu.Unlock()
	for id := range a.Graph.Arguments {
		if _, ok := cp.args[id]; !ok {
			delete(a.Graph.Arguments, id)
		}
	}
	a.argSeq = 0 // rescan: argument IDs are free again
	for id, und := range cp.args {
		if arg := a.Graph.Arguments[id]; arg != nil {
			arg.Undercutter = und
			if n, ok := cp.premises[id]; ok && n < len(arg.Premises) {
				arg.Premises = arg.Premises[:n] // a premise revealed since: premises are only ever added
			}
			if sc, ok := cp.schemes[id]; ok {
				arg.Scheme = sc
			}
			if w, ok := cp.weights[id]; ok {
				arg.Weight = w
			}
		}
	}
	for id := range a.Graph.Statements {
		if _, ok := cp.stmts[id]; !ok {
			delete(a.Graph.Statements, id)
		}
	}
	for id, st := range cp.stmts {
		a.Graph.Statements[id] = st.stmt
		st.stmt.Args = append([]*caes.Argument{}, st.args...)
		st.stmt.Issue = st.issue
		st.stmt.IsUndercutter = st.isUndercutter
		st.stmt.Text = st.text
		st.stmt.Label = st.label
	}
	for id, is := range a.Graph.Issues {
		was, ok := cp.issues[id]
		if !ok {
			delete(a.Graph.Issues, id)
			continue
		}
		is.Positions = append([]*caes.Statement{}, was.positions...)
		is.Standard = was.standard
	}
	a.Graph.Assumptions = append([]string{}, cp.assumptions...)
	a.Graph.Defaults = make(map[string]bool, len(cp.defaults))
	for id, isDefault := range cp.defaults {
		a.Graph.Defaults[id] = isDefault
	}
	a.Graph.Questioned = append([]string{}, cp.questioned...)
}
