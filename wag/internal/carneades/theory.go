package carneades

import (
	"bytes"
	"fmt"
	"sort"

	caesYaml "github.com/carneades/carneades-4/src/engine/caes/encoding/yaml"
)

// AddTheory adds the schemes and Language templates of a second scheme file
// to the adapter's theory (the game's extended schemes, docs/game-rules.md
// §9): a file of schemes and templates only. It refuses a file with a graph
// (statements, arguments, issues, assumptions), with a weighing function or
// an issue scheme, and a scheme whose id the theory already has, so that the
// file adds schemes and changes none. A template is added for a
// predicate/arity the theory has none for; the theory's own template stays,
// so the base data's statements read as before. Call it before any argument
// is made.
func (a *Adapter) AddTheory(yamlBytes []byte) error {
	a.mu.Lock()
	defer a.mu.Unlock()
	ag, err := caesYaml.Import(bytes.NewReader(yamlBytes))
	if err != nil {
		return fmt.Errorf("yaml import failed: %w", err)
	}
	switch {
	case len(ag.Statements) > 0 || len(ag.Arguments) > 0 || len(ag.Issues) > 0 || len(ag.Assumptions) > 0:
		return fmt.Errorf("the scheme file has a graph (statements, arguments, issues or assumptions): it adds schemes only")
	case ag.Theory == nil:
		return nil
	case len(ag.Theory.WeighingFunctions) > 0 || len(ag.Theory.IssueSchemes) > 0:
		return fmt.Errorf("the scheme file has weighing functions or issue schemes: it adds schemes and templates only")
	}
	if a.Graph.Theory == nil {
		return fmt.Errorf("no theory to add to")
	}
	for _, s := range ag.Theory.ArgSchemes {
		if s == nil {
			continue
		}
		if a.schemeMap[s.Id] != nil {
			return fmt.Errorf("the scheme file's %s is a scheme of the theory already", s.Id)
		}
	}
	keys := make([]string, 0, len(ag.Theory.Language))
	for k := range ag.Theory.Language {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	for _, k := range keys {
		if _, ok := a.Graph.Theory.Language[k]; !ok {
			a.Graph.Theory.Language[k] = ag.Theory.Language[k]
		}
	}
	for _, s := range ag.Theory.ArgSchemes {
		if s != nil {
			a.Graph.Theory.ArgSchemes = append(a.Graph.Theory.ArgSchemes, s)
		}
	}
	a.Graph.Theory.InitSchemeIndex()
	a.buildSchemeMap()
	return nil
}
