package server

import (
	"fmt"
	"os"
	"path/filepath"

	"github.com/yourorg/wag/data"
)

// ReadData reads the game data from a directory laid out as wag/data
// (schemes/core.yml, nascq/*.json, contexts.json); from the data built into
// the program if dir is "".
func ReadData(dir string) (Data, error) {
	d := Data{YAML: data.CoreYAML, Schemes: data.SchemesJSON, CQs: data.CQsJSON, Edges: data.EdgesJSON, Contexts: data.ContextsJSON,
		ExtYAML: data.ExtendedYAML, ExtNASCQ: data.ExtendedNASCQ}
	if dir == "" {
		return d, nil
	}
	// The extended schemes are the folder's own, if it has them (a frozen
	// folder of the data before them has none, so its fingerprint is its
	// name): nascq/extended/schemes.yml and nascq.json, both or neither.
	d.ExtYAML, d.ExtNASCQ = nil, nil
	ey, errY := os.ReadFile(filepath.Join(dir, "nascq", "extended", "schemes.yml"))
	en, errN := os.ReadFile(filepath.Join(dir, "nascq", "extended", "nascq.json"))
	switch {
	case errY == nil && errN == nil:
		d.ExtYAML, d.ExtNASCQ = ey, en
	case errY == nil || errN == nil || !os.IsNotExist(errY) || !os.IsNotExist(errN):
		return d, fmt.Errorf("reading the data: the extended schemes need both nascq/extended/schemes.yml and nascq.json (%v; %v)", errY, errN)
	}
	for _, x := range []struct {
		dst  *[]byte
		path string
	}{{&d.YAML, "schemes/core.yml"}, {&d.Schemes, "nascq/schemes.json"}, {&d.CQs, "nascq/critical_questions.json"}, {&d.Edges, "nascq/edges.json"}, {&d.Contexts, "contexts.json"}} {
		b, err := os.ReadFile(filepath.Join(dir, x.path))
		if err != nil {
			return d, fmt.Errorf("reading the data: %v", err)
		}
		*x.dst = b
	}
	return d, nil
}
