"""The replay reads a formula as the board keys it (docs/game-rules.md §1, "One proposition, one statement"; D185): two
formulas the engine keys alike are alike under to_wag.py's norm, and two it keys apart differ. Before (the code review
of 24 December 2026, CODE-3), norm turned not(X) into ¬X but cancelled no double negation, so that ¬¬p, not(not(p)),
¬not(p) and not(¬p), which the board keys p, were other formulas than p to the replay; and the replay built the
negation of the game's claim as "¬" + norm(claim), ¬¬p for a claim ¬p, which the board keys p. Cases N1-N7:

  N1  each formula of the table is, under norm, the formula its engine key is;
  N2  two formulas of the table are alike under norm exactly when the engine keys them alike;
  N3  norm is its own reading: a formula under norm stays so, with one leading negation at most and no double negation;
  N4  a formula's negation, negated first and then normalized (norm("¬" + f)), is negation(norm(f));
  N5  the table is the engine's: the engine's key of each formula, now (it needs Go on PATH);
  N6  a formula's predicate and arity (head) are its negation's, in either spelling;
  N7  a claim with no target lands on the game's claim or its negation when the game's claim is a negation itself:
      the negation of ¬C is C (the capturing transport of test_to_wag_order.py's O7).

The table, testdata/norm-engine-keys.json, holds each formula of FORMULAS below and its negation, with the key the
engine gives it, as the board names a statement (carneades.Adapter's findOrCreateStatement: terms.ReadFormula, then
String). It is made from the engine itself: KEYS_GO, a program of a few lines, is built from this checkout's wag
module with a build overlay into a temporary folder, as test_to_wag_handler.py builds its handler, so that nothing is
written in the checkout, and prints the engine's key of each formula. To remake the table, after a change to FORMULAS
or to the engine's reading of a formula (carneades-4/src/engine/terms/negation.go):

    python3 -I docs/kialo-batch2/test_to_wag_norm.py --write

N5 fails while the committed table is not what --write makes. test_to_wag_moves.py, a step of tools/check-all.sh and
of CI, runs these cases with its own.

usage: python3 -I test_to_wag_norm.py [--write]
"""
import contextlib
import copy
import importlib.util
import io
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True  # no __pycache__ beside to_wag.py: the tree stays clean
HERE = Path(__file__).resolve().parent
MODULE = HERE.parent.parent / 'wag'  # the wag module, whose go.mod the program is built in
TABLE = HERE / 'testdata' / 'norm-engine-keys.json'
spec = importlib.util.spec_from_file_location('replay', HERE / 'to_wag.py')
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)

# The formulas of the table; the table holds each of them and its negation ("¬" + the formula). Made up, as the
# negation identity's own cases are (carneades-4/src/engine/terms/negation_test.go), and of the forms the game's
# formulas take.
FORMULAS = [
    # An atom and a term, negated in either spelling, once to three times, and mixed.
    'p', '¬p', '¬¬p', '¬¬¬p', 'not(p)', 'not(not(p))', '¬not(p)', 'not(¬p)', '¬not(¬p)', 'not(not(not(p)))',
    '¬¬not(p)', 'not(¬¬p)', 'q(a)', '¬q(a)', '¬¬q(a)', 'not(q(a))', 'not(not(q(a)))', '¬not(q(a))', 'not(¬q(a))',
    # Whitespace, which the engine's reader skips and the replay takes out (compact).
    '¬ p', '¬ ¬ p', 'not (p)', 'not( not( p ) )', 'q( a )', 'q(a, b)', '¬\tq(a,\tb)',
    # A bracket that only groups a term.
    '(p)', '¬(p)', '¬(¬p)', '((p))', 'not((p))', '(not(p))', 'q((a))', 'q(a,(¬¬b))', '¬(q(a))',
    # A negation inside a formula, which the board writes not(X), and the formula's own negation outside it.
    'asserts(w,p)', 'asserts(w,¬p)', 'asserts(w,not(p))', 'asserts(w,¬¬p)', 'asserts(w,not(not(p)))',
    'asserts(w,¬not(p))', 'asserts(w,not(¬p))', 'asserts(w,¬¬¬p)', 'asserts(w,¬not(not(p)))', '¬asserts(w,not(p))',
    'not(asserts(w,¬p))', '¬¬asserts(w,¬¬p)', 'not(not(asserts(w,not(not(p)))))', 'implies(a,¬b)', 'implies(a,not(b))',
    'implies(¬¬a,not(not(b)))', 'implies(not(a),¬not(b))', 's(not(¬x))', 's(¬¬x)', 's(t(¬¬x))', 's(t(not(not(x))))',
    's(t(not(x)))', 's(t(¬x))', 'r(¬a,¬¬b,not(c))', 'r(not(a),b,not(not(c)))', 'r(a,b,c)',
    # Names that hold "not": predicates and atoms of their own, no negation.
    'cannot(p)', 'knot(p)', 'not_p', 'is_not(p)', 'notary(p)', 'cannot(not(p))', 'knot(¬p)', 'not(cannot(p))',
    'q(not_p)', 'q(¬not_p)',
    # not of two arguments is a predicate, no negation; of no argument, an atom's term.
    'not(a,b)', 'not(not(a,b))', 's(not(a,b))', 's(not(not(a,b)))', 'not()',
    # Variables, as a scheme's template writes them, and a list.
    'asserts(W,¬¬P)', 'possible_bring_about(P,A)', 'not(possible_bring_about(P,A))', 's([¬¬a,b])', 's([not(a),(b)])',
    # The game's own forms: a thesis of policy, a bridge's exception, an undercutter (docs/game-rules.md §1, §2, §4).
    'should_be_performed(tax_meat)', '¬should_be_performed(tax_meat)', '¬¬should_be_performed(tax_meat)',
    'not(should_be_performed(tax_meat))', 'worth_finding_out_first(should_be_performed(tax_meat),demand_falls)',
    '¬¬worth_finding_out_first(should_be_performed(tax_meat),demand_falls)', 'undercut(a11)', 'undercut(¬¬a11)',
    'undercut((a11))', '¬¬undercut(a11)', 'not(undercut(a11))',
]

# The engine's key of each formula on stdin, one JSON string a line, as the board names a statement: one JSON pair
# [formula, key] a line. Built by keys() into a temporary folder, as a package of the wag module that only the build
# overlay has.
KEYS_GO = '''// The engine's key of each formula, as WAG's board names a statement (carneades.Adapter's
// findOrCreateStatement: terms.ReadFormula, then String). Written and built by docs/kialo-batch2/test_to_wag_norm.py.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"os"

	"github.com/carneades/carneades-4/src/engine/terms"
)

func main() {
	in := bufio.NewScanner(os.Stdin)
	out := json.NewEncoder(os.Stdout)
	out.SetEscapeHTML(false)
	for in.Scan() {
		var f string
		if err := json.Unmarshal(in.Bytes(), &f); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(2)
		}
		t, ok := terms.ReadFormula(f)
		if !ok {
			fmt.Fprintf(os.Stderr, "the engine does not read %q as a formula\\n", f)
			os.Exit(1)
		}
		if err := out.Encode([2]string{f, t.String()}); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(2)
		}
	}
	if err := in.Err(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
}
'''


def table_formulas():
    """The table's formulas, in its order: each of FORMULAS, then its negation, each once."""
    return list(dict.fromkeys(x for f in FORMULAS for x in (f, '¬' + f)))


def keys(formulas):
    """The engine's key of each formula, now: [[formula, key], ...], from KEYS_GO built with this checkout's wag
    module (go build -mod=readonly, so that go.mod and go.sum are never changed)."""
    work = Path(tempfile.mkdtemp(prefix='wag-norm-keys-'))
    try:
        (work / 'main.go').write_text(KEYS_GO, encoding='utf-8')
        virtual = MODULE / 'cmd' / 'kialo-batch2-norm-keys' / 'main.go'
        (work / 'overlay.json').write_text(json.dumps({'Replace': {str(virtual): str(work / 'main.go')}}))
        try:
            r = subprocess.run(['go', 'build', '-mod=readonly', '-overlay', str(work / 'overlay.json'), '-o',
                                str(work / 'norm-keys'), './cmd/kialo-batch2-norm-keys'],
                               cwd=MODULE, capture_output=True, text=True, encoding='utf-8', errors='replace')
        except FileNotFoundError:
            raise RuntimeError('the table is made from the engine: this needs Go on PATH') from None
        if r.returncode:
            raise RuntimeError('the engine\'s key printer does not build: ' + (r.stderr or r.stdout).strip()[-2000:])
        r = subprocess.run([str(work / 'norm-keys')], input=''.join(json.dumps(f) + '\n' for f in formulas),
                           capture_output=True, text=True, encoding='utf-8')
        if r.returncode:
            raise RuntimeError('the engine\'s key printer: ' + r.stderr.strip())
        return [json.loads(line) for line in r.stdout.splitlines()]
    finally:
        shutil.rmtree(work, ignore_errors=True)


def table_text(pairs):
    """The table as --write writes it: one pair a line."""
    return ('{"about": "The engine\'s key of each formula, as WAG\'s board names a statement (terms.ReadFormula, then '
            'String). Made by docs/kialo-batch2/test_to_wag_norm.py --write; read by its cases N1-N5.",\n "keys": [\n'
            + ',\n'.join('  ' + json.dumps(p, ensure_ascii=False) for p in pairs) + '\n ]}\n')


def table():
    return json.loads(TABLE.read_text(encoding='utf-8'))['keys']


class NormEngineKeys(unittest.TestCase):
    def test_n1_a_formula_is_the_formula_its_engine_key_is(self):
        for f, k in table():
            with self.subTest(f):
                self.assertEqual(replay.norm(f), replay.norm(k), 'the board keys %r as %r' % (f, k))

    def test_n2_two_formulas_are_alike_exactly_when_the_engine_keys_them_alike(self):
        pairs = list(itertools.combinations(table(), 2))
        bad = [(f1, f2, k1 == k2) for (f1, k1), (f2, k2) in pairs if (k1 == k2) != (replay.norm(f1) == replay.norm(f2))]
        self.assertEqual(bad, [], '(formula, formula, keyed alike by the engine) that norm reads otherwise')
        # The table holds formulas the engine keys alike, and formulas it keys apart.
        alike = sum(k1 == k2 for (_, k1), (_, k2) in pairs)
        self.assertTrue(100 < alike < len(pairs) - 100, alike)

    def test_n3_norm_is_its_own_reading(self):
        for f, k in table():
            for x in (f, k):
                n = replay.norm(x)
                with self.subTest(x):
                    self.assertEqual(replay.norm(n), n)
                    self.assertNotIn('¬¬', n)
                    self.assertFalse(n.startswith('¬') and replay.norm(n[1:]).startswith('¬'), n)

    def test_n4_a_negation_is_negated_then_normalized(self):
        for f in FORMULAS + ['', 'text_0123456789abcdef', '¬text_0123456789abcdef']:
            with self.subTest(f):
                self.assertEqual(replay.norm('¬' + f), replay.negation(replay.norm(f)))
        self.assertEqual(replay.norm('¬' + '¬p'), 'p')               # not "¬" + norm("¬p"), which is ¬¬p
        self.assertEqual(replay.norm('¬' + 'not(p)'), 'p')
        self.assertEqual(replay.norm('¬' + 'q(a)'), '¬q(a)')

    def test_n5_the_table_is_the_engines(self):
        self.assertEqual([f for f, _ in table()], table_formulas(),
                         'the table is not made from FORMULAS: python3 -I test_to_wag_norm.py --write')
        self.assertEqual(TABLE.read_text(encoding='utf-8'), table_text(keys(table_formulas())),
                         'the engine keys some formula otherwise than the table: python3 -I test_to_wag_norm.py --write')

    def test_n6_a_formula_has_its_negations_head(self):
        for f, want in [('q(a,b)', ('q', 2)), ('¬q(a,b)', ('q', 2)), ('not(q(a,b))', ('q', 2)), ('¬¬q(a,b)', ('q', 2)),
                        ('not(not(p))', ('p', 0)), ('¬not(p)', ('p', 0)), ('q(not(a),b)', ('q', 2)),
                        ('cannot(p)', ('cannot', 1)), ('not(a,b)', ('not', 2)), ('A', None)]:
            with self.subTest(f):
                self.assertEqual(replay.head(f), want)


# N7: the capturing transport of test_to_wag_order.py, which accepts every move; a new argument concludes what the
# test says.
CLAIM = 'should_be_performed(run_ferry_at_night)'


def record(cid, target, formula, kind, polarity, conclusion):
    """A claim's record, positive consequences, concluding `conclusion`, at its target's conclusion `formula`."""
    return {'kialo_claim_id': cid, 'literal': ['text of ' + cid],
            'instances': [{'id': cid + '#1', 'primary': True,
                           'scheme': {'walton_id': 'positive_consequences', 'fit': 'reconstructed'},
                           'bindings': {'A': 'run_ferry_at_night', 'G': 'gain_' + cid.replace('.', '_')},
                           'premises': [{'role': 'premise', 'formula': 'brings_about(run_ferry_at_night,staff_get_home)'}],
                           'conclusion': {'formula': conclusion, 'en': 'text'}}],
            'role': {'kind': kind, 'polarity': polarity, 'cq': None},
            'target': {'actual': {'claim': target, 'instance': target + '#1', 'part': 'conclusion', 'formula': formula}}}


def thesis(formula):
    return {'kialo_claim_id': 'x.1', 'literal': ['The ferry should not run at night.'],
            'instances': [{'id': 'x.1#1', 'primary': True, 'scheme': {'walton_id': 'none', 'fit': 'none'},
                           'bindings': {}, 'premises': [], 'conclusion': {'formula': formula, 'en': 'text'}}]}


ITEMS = {'discussion': {'id': 'x', 'title': 'Ferry', 'thesis_claim_id': 'x.1'},
         'items': [{'kialo_claim_id': 'x.1', 'text': 'The ferry should not run at night.', 'kialo_parents': []},
                   {'kialo_claim_id': 'x.2', 'text': 'text of x.2', 'kialo_parents': [{'claim_id': 'x.1', 'relation': 'pro'}]},
                   {'kialo_claim_id': 'x.3', 'text': 'text of x.3', 'kialo_parents': [{'claim_id': 'x.2', 'relation': 'pro'}]}]}


def play(claim, rec, made):
    """to_wag.py on the thesis CLAIM and the record REC (x.3, whose target x.2 has no record), through the capturing
    transport, x.3's new argument concluding MADE: x.3's row."""
    state = {'id': 'test', 'active': 'Pro', 'arguments': {}, 'statements': {}}

    def transport(base, path, body=None):
        if path == '/api/meta':
            return {'schemes': [{'id': 'AS:positive_consequences', 'carneades_id': 'positive_consequences'},
                                {'id': 'AS:other', 'carneades_id': 'other', 'optional': True}]}
        if path.endswith('/export'):
            return {'data_sha256': 'capturing-transport-only'}
        if path.endswith('/move'):
            act = body['action']
            state['active'] = 'Con' if state['active'] == 'Pro' else 'Pro'
            if act['type'] == 'abstain':
                return {'result': {'accepted': True}}
            aid = 'a' + str(len(state['arguments']) + 1)
            state['arguments'][aid] = {'conclusion': made}
            return {'result': {'accepted': True, 'arg_ids': [aid]}}
        if '/moves?' in path:
            return []
        return copy.deepcopy(state)

    with tempfile.TemporaryDirectory() as d:
        p = Path(d)
        (p / 'annotations.json').write_text(json.dumps({'items': [thesis(claim), rec]}, ensure_ascii=False), encoding='utf-8')
        (p / 'items.json').write_text(json.dumps(ITEMS), encoding='utf-8')
        (p / 'case.json').write_text('{}', encoding='utf-8')
        argv = ['to_wag.py', str(p / 'annotations.json'), str(p / 'items.json'), 'http://capture',
                '--report', str(p / 'report.json'), '--allow-missing']
        replay.WALTON_TO_WAG.clear()
        with mock.patch.object(replay, 'call', transport), mock.patch.object(sys, 'argv', argv), \
                contextlib.redirect_stdout(io.StringIO()):
            replay.main()
        report = json.loads((p / 'report.json').read_text(encoding='utf-8'))
    return next(m for m in report['moves'] if m['claim'] == 'x.3')


class NormNegatedClaim(unittest.TestCase):
    def test_n7_a_claim_with_no_target_lands_on_a_negated_claim_or_its_negation(self):
        # The game's claim is ¬C (or not(C)): its negation is C. A move about the claim's negation, C, concluding the
        # claim, and one about the claim concluding C, land there (test_to_wag_order.py's O7). Before, the replay took
        # the claim's negation for ¬¬C, and both were a cascade.
        for claim in ('¬' + CLAIM, 'not(%s)' % CLAIM):
            cases = {
                'about the claim': (record('x.3', 'x.2', claim, 'independent_con', 'against', CLAIM), CLAIM),
                'about its negation': (record('x.3', 'x.2', CLAIM, 'rebuttal', 'against', claim), '¬' + CLAIM),
            }
            for name, (rec, made) in cases.items():
                with self.subTest(claim=claim, case=name):
                    m = play(claim, rec, made)
                    self.assertEqual((m['played'], m['integration'], m['executed']['target_stmt']), ('new', 'as_intended', None))
                    self.assertNotIn('played_without_target', m)
        # A move about another statement, concluding the claim's negation, is still a cascade.
        m = play('¬' + CLAIM, record('x.3', 'x.2', 'brings_about(run_ferry_at_night,staff_get_home)', 'independent_con',
                                     'against', CLAIM), CLAIM)
        self.assertEqual((m['played'], m['integration'], m.get('played_without_target')), ('new', 'cascade', 'x.2'))


if __name__ == '__main__':
    if sys.argv[1:] == ['--write']:
        TABLE.write_text(table_text(keys(table_formulas())), encoding='utf-8')
        print('wrote %s: %d formulas' % (TABLE, len(table_formulas())))
    else:
        unittest.main(verbosity=2)
