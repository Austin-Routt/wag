package server

import (
	"strings"
	"unicode"

	"github.com/yourorg/wag/internal/nascq"
)

// cleanLine makes what a player wrote one line of plain characters: any run of white space, line breaks included,
// becomes one space, and control characters, bidirectional overrides and tag characters are dropped. The other
// player's prompt shows a move's text, sources and bindings inside its own sections, and a line break let one player
// begin a line of "## Your legal moves" or "## Your reply", with a final move of their own choosing, in the other's
// prompt (QA finding F01, 2026-12-13: one header line became twenty). Those characters (F07) also had no use there.
// The full reply stays in the trace, as the player sent it.
func cleanLine(s string) string {
	var b strings.Builder
	space := false
	for _, r := range s {
		switch {
		case unicode.IsSpace(r) || r == ' ' || r == ' ' || r == '\u0085':
			space = true
			continue
		case r < 0x20, r >= 0x7f && r < 0xa0, r >= 0x202a && r <= 0x202e, r >= 0x2066 && r <= 0x2069,
			r >= 0xe0000 && r <= 0xe007f, r == 0xfeff, r == 0xfffd:
			continue
		}
		if space && b.Len() > 0 {
			b.WriteByte(' ')
		}
		space = false
		b.WriteRune(r)
	}
	return b.String()
}

// cleanAction applies cleanLine to the strings of a move that the other player's prompt shows: its words, its asserted
// statement, its sources, its bindings and its declarations. A binding or source that is nothing but dropped characters is left out.
func cleanAction(a *nascq.ProposedAction) {
	a.Text = cleanLine(a.Text)
	// An asserted or revealed statement (prompt revision 3's statement acts) is
	// shown to the other player too. A free-text statement's identity is its
	// text with its spaces collapsed (carneades.FreeStatementID), so collapsing
	// them here changes no statement's identity.
	a.Statement = cleanLine(a.Statement)
	for k, v := range a.VariableBindings {
		if c := cleanLine(v); c != "" {
			a.VariableBindings[k] = c
		} else {
			delete(a.VariableBindings, k)
		}
	}
	var ev []string
	for _, e := range a.Evidence {
		if c := cleanLine(e); c != "" {
			ev = append(ev, c)
		}
	}
	a.Evidence = ev
	for i := range a.Declare {
		d := &a.Declare[i]
		d.ID, d.Actor = cleanLine(d.ID), cleanLine(d.Actor)
		var al []string
		for _, x := range d.Aliases {
			if c := cleanLine(x); c != "" {
				al = append(al, c)
			}
		}
		d.Aliases = al
	}
}
