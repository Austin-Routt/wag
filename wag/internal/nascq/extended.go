package nascq

import (
	"encoding/json"
	"fmt"
)

// ExtendedFormat names the format of the game's extended schemes
// (wag/data/nascq/extended/nascq.json, written by its generate.py).
const ExtendedFormat = "wag-nascq-extended/1"

// extendedFile is the extended schemes' NASCQ side: game schemes, their
// critical questions and the ask edges between them, with the generator's
// record of its sources, of what it left out and of the questions whose
// typing is provisional. It has no backup edge.
type extendedFile struct {
	Format      string             `json:"format"`
	Schemes     map[string]*ASNode `json:"schemes"`
	Questions   map[string]*CQNode `json:"critical_questions"`
	AskEdges    []Edge             `json:"ask_edges"`
	BackupEdges []Edge             `json:"backup_edges,omitempty"`
}

// Extend adds the game's extended schemes (docs/game-rules.md §9): the
// walton.yml schemes the base data does not play, each with its critical
// questions, which a game made with GameConfig.Extended plays. It refuses a
// file of another format, a backup edge, a scheme, a question or a Carneades
// identity the NASCQ already has, and an ask edge whose scheme or question
// the file does not define, so that the extension adds to the base data and
// changes nothing of it. Each node it adds is marked Extended. Call it before
// game.NewGame, which adds Other and the premise challenge to every scheme.
func (n *NASCQ) Extend(data []byte) error {
	var f extendedFile
	if err := json.Unmarshal(data, &f); err != nil {
		return fmt.Errorf("the extended schemes: %v", err)
	}
	if f.Format != ExtendedFormat {
		return fmt.Errorf("the extended schemes: format %q, not %q", f.Format, ExtendedFormat)
	}
	if len(f.BackupEdges) > 0 {
		return fmt.Errorf("the extended schemes: a backup edge would change what answers the base data's questions")
	}
	cids := map[string]string{}
	for id, s := range n.Schemes {
		cids[s.CarneadesID] = id
	}
	for _, id := range SortedStringKeys(f.Schemes) {
		s := f.Schemes[id]
		if s == nil {
			return fmt.Errorf("the extended schemes: %s is empty", id)
		}
		if _, ok := n.Schemes[id]; ok {
			return fmt.Errorf("the extended schemes: %s is a scheme of the base data", id)
		}
		if other, ok := cids[s.CarneadesID]; ok || s.CarneadesID == "" {
			return fmt.Errorf("the extended schemes: %s's carneades_id %q is %s's", id, s.CarneadesID, other)
		}
		if s.ThesisIndependent || s.Role != "" || s.Free {
			return fmt.Errorf("the extended schemes: %s would change what the base data's questions take (thesis-independent, a role or free)", id)
		}
		cids[s.CarneadesID] = id
	}
	for _, id := range SortedStringKeys(f.Questions) {
		if f.Questions[id] == nil {
			return fmt.Errorf("the extended schemes: %s is empty", id)
		}
		if _, ok := n.Questions[id]; ok {
			return fmt.Errorf("the extended schemes: %s is a question of the base data", id)
		}
	}
	for i, e := range f.AskEdges {
		if f.Schemes[e.Scheme] == nil || f.Questions[e.CQ] == nil {
			return fmt.Errorf("the extended schemes: ask edge %d (%s of %s) joins no scheme and question of its own", i, e.CQ, e.Scheme)
		}
	}
	// A question whose bare negative presses another (Bare) presses one the
	// same scheme asks, alone, at a premise.
	asked := map[[2]string]string{}
	for _, e := range f.AskEdges {
		asked[[2]string{e.CQ, e.Scheme}] = e.Locus
	}
	for _, e := range f.AskEdges {
		b := f.Questions[e.CQ].Bare
		if b == "" {
			continue
		}
		if l, ok := asked[[2]string{b, e.Scheme}]; !ok || l != LocusPremise || f.Questions[b].Bare != "" {
			return fmt.Errorf("the extended schemes: %s's bare negative presses %s, which %s does not ask alone at a premise", e.CQ, b, e.Scheme)
		}
	}
	for id, s := range f.Schemes {
		s.ID, s.Extended = id, true
		n.Schemes[id] = s
	}
	for id, q := range f.Questions {
		q.ID, q.Extended = id, true
		n.Questions[id] = q
	}
	for _, e := range f.AskEdges {
		e.Type, e.From, e.To = "ask", e.CQ, e.Scheme
		n.AskEdges = append(n.AskEdges, e)
	}
	n.askIndex = make(map[string][]string)
	n.backupIndex = make(map[string][]string)
	n.buildIndexes()
	return nil
}
