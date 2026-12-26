"""check_doc_counts.py: the counts the README and the rulebook state, held to the data (the system review of
24 December 2026, DOC-1 to DOC-3).

usage: python3 -I tools/test_check_doc_counts.py
"""
import contextlib
import copy
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

import yaml

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location('check_doc_counts', os.path.join(HERE, 'check_doc_counts.py'))
chk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(chk)

# A planted tree: five walton.yml schemes; the core plays a, the extended layer b and c; d and e are left out.
WALTON = {'argument_schemes': [{'id': i} for i in ('a', 'b', 'c', 'd', 'e')]}
ENTRIES = {'a': {'tier': 1, 'discrepancies': [{'kind': 'other'}, {'kind': 'other'}]},
           'b': {'tier': 2, 'discrepancies': [{'kind': 'partial-link'}]},
           'c': {'tier': 2}}
CORE = {'AS:a': {'carneades_id': 'a'}}
CORE_QUESTIONS = {'CQ:x': {}, 'CQ:y': {}}
EXTENDED = {'schemes': {'AS:b': {}, 'AS:c': {}},
            'critical_questions': {'CQ:b:1': {}, 'CQ:b:2': {}, 'CQ:c:1': {}},
            'excluded': {'d': 'a ground formula every instance would share: z',
                         'e': 'it has 2 conclusions: the game makes one main argument a move',
                         'c 9/CQ1': 'a question about the inference with no paraphrase: it has no text'}}
REGISTER = {'decisions': [{'id': 'D001', 'status': 'decided'}, {'id': 'D002', 'status': 'decided'},
                          {'id': 'D003', 'status': 'open'}]}
STATUS = {'format': 'wag-decision-status/1', 'decisions': {
    'D001': {'status': 'applied'}, 'D002': {'status': 'no-change'}, 'D003': {'status': 'open'}}}
README = ('# A planted README\n\n'
          'The game plays <!--count:played-->3<!--/count--> of <!--count:schemes-->5<!--/count--> schemes: '
          '<!--count:core_schemes-->1<!--/count--> and <!--count:extended_schemes-->2<!--/count--> more; '
          '<!--count:left_out-->2<!--/count--> wait, <!--count:left_out_ground-->1<!--/count--> for a ground formula.\n'
          '| Part | State |\n|---|---|\n'
          '| Register | <!--count:decisions-->3<!--/count--> decisions, <!--count:status_no_change-->1<!--/count--> kept |\n')
RULES = ('## 9. The extended schemes\n\nThe base data is <!--count:fingerprint_base-->`%s`<!--/count--> '
         '(`data_sha256`), and `walton.yml` has <!--count:schemes-->5<!--/count--> schemes.\n')


class Tree:
    """A planted repository in a temporary folder, with the files the check reads."""

    def __init__(self, td, walton=WALTON, core=CORE, extended=EXTENDED, readme=README, rules=None):
        self.root = td
        put = self.put
        put(chk.WALTON, yaml.safe_dump(walton))
        for name, entry in ENTRIES.items():
            put(os.path.join(chk.CATALOGUE, name + '.yml'), yaml.safe_dump(entry))
        put(chk.CORE_SCHEMES, json.dumps(core))
        put(chk.CORE_QUESTIONS, json.dumps(CORE_QUESTIONS))
        put('wag/data/nascq/edges.json', '{"ask_edges": [], "backup_edges": []}\n')
        put('wag/data/schemes/core.yml', 'argument_schemes: []\r\n')
        put(chk.EXTENDED, json.dumps(extended))
        put('wag/data/nascq/extended/schemes.yml', 'argument_schemes: []\n')
        put(chk.REGISTER, yaml.safe_dump(REGISTER))
        put(chk.STATUS, yaml.safe_dump(STATUS))
        self.base = chk.fingerprint(os.path.join(td, 'wag/data'))
        put('README.md', readme)
        rules = RULES if rules is None else rules
        put('docs/game-rules.md', rules % self.base if '%s' in rules else rules)

    def put(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8', newline='') as fh:
            fh.write(text)

    def read(self, rel):
        with open(os.path.join(self.root, rel), encoding='utf-8', newline='') as fh:
            return fh.read()


class Check(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.td)

    def failures(self, **kw):
        Tree(self.td, **kw)
        return chk.problems(self.td)[0]

    def test_n1_the_fingerprint_is_the_games(self):
        # Every frozen folder of the game's data is named by its fingerprint, which the game computes (Data.Hash;
        # a Go test holds each folder to its name): the check computes it the same way, or it would name others.
        frozen = os.path.join(REPO, 'wag', 'data', 'frozen')
        names = [d for d in sorted(os.listdir(frozen)) if os.path.isdir(os.path.join(frozen, d))]
        self.assertTrue(names)
        for d in names:
            self.assertEqual(chk.fingerprint(os.path.join(frozen, d)), d)
        # CRLF is read as LF, as the game reads it.
        t = Tree(self.td)
        crlf = chk.fingerprint(os.path.join(self.td, 'wag/data'))
        t.put('wag/data/schemes/core.yml', 'argument_schemes: []\n')
        self.assertEqual(chk.fingerprint(os.path.join(self.td, 'wag/data')), crlf)

    def test_n2_the_counts_of_a_planted_tree(self):
        t = Tree(self.td)
        got = chk.counts(self.td)
        want = {'schemes': 5, 'entries': 3, 'tier1': 1, 'tier2': 2, 'discrepancies': 3, 'discrepancies_tier1': 2,
                'core_schemes': 1, 'core_questions': 2, 'extended_schemes': 2, 'extended_questions': 3,
                'played': 3, 'left_out': 2, 'left_out_ground': 1, 'fingerprint_base': t.base,
                'decisions': 3, 'decided': 2, 'open': 1, 'status_applied': 1, 'status_partial': 0,
                'status_pending': 0, 'status_policy': 0, 'status_no_change': 1, 'status_research': 0,
                'status_open': 1}
        for k, v in want.items():
            self.assertEqual(got[k], v, k)
        self.assertEqual(sorted(got), sorted(chk.KEYS))
        self.assertNotEqual(got['fingerprint_extended'], got['fingerprint_base'])

    def test_n3_agreeing_files_pass(self):
        self.assertEqual(self.failures(), [])

    def test_n4_a_stale_number_fails_with_its_place_and_both_values(self):
        got = self.failures(readme=README.replace('-->3<!--/count--> of', '-->131<!--/count--> of'))
        self.assertEqual(got, ['README.md:3: played says 131, the data 3'])
        got = self.failures(rules=RULES.replace('`%s`', '`a0352a9944190d8b`'))
        self.assertEqual(len(got), 1)
        self.assertIn('docs/game-rules.md:3: fingerprint_base says a0352a9944190d8b, the data ', got[0])

    def test_n5_faults_of_form_fail(self):
        cases = {
            'an unknown key': (README + '<!--count:nonesuch-->7<!--/count-->\n', "unknown key 'nonesuch'"),
            'a marker left open': (README + 'and <!--count:played-->3 more\n', 'a marker left open'),
            'a stray closing': (README + 'and 3<!--/count--> more\n', 'a closing <!--/count--> with no opening'),
            'a code block': (README + '```\n<!--count:played-->3<!--/count-->\n```\n', 'in a code block'),
            'a code span': (README + 'see `x <!--count:played-->3<!--/count-->` here\n', 'inside a code span'),
            'a code span over two lines': (README + '\nsee `x and\n<!--count:played-->3<!--/count-->` here\n',
                                           'inside a code span'),
        }
        for name, (readme, want) in cases.items():
            got = ' '.join(self.failures(readme=readme))
            self.assertIn(want, got, name)
        # Code spans before a marker, closed, and a value that is a code span, are fine.
        ok = README + 'the `a` and `b` files hold <!--count:played-->`3`<!--/count--> and `c`\n'
        self.assertEqual(self.failures(readme=ok), [])

    def test_n6_a_file_with_no_marker_fails(self):
        got = self.failures(readme='# A README with no count\n')
        self.assertEqual(got, ['README.md: no marked count (<!--count:key-->N<!--/count-->); every file of FILES '
                               'carries its counts'])

    def test_n7_data_that_does_not_add_up_fails(self):
        no_reason = copy.deepcopy(EXTENDED)
        del no_reason['excluded']['e']
        self.assertIn('e is left out of the game with no reason', ' '.join(self.failures(extended=no_reason)))
        stray = copy.deepcopy(EXTENDED)
        stray['schemes']['AS:z'] = {}
        self.assertIn('AS:z is no scheme of', ' '.join(self.failures(extended=stray)))
        twice = copy.deepcopy(EXTENDED)
        twice['schemes']['AS:a'] = {}
        self.assertIn('a is played twice', ' '.join(self.failures(extended=twice)))
        unknown = {'AS:q': {'carneades_id': 'q'}}
        self.assertIn("plays 'q'", ' '.join(self.failures(core=unknown)))

    def test_n8_write_puts_the_computed_values_in_and_keeps_a_code_span(self):
        stale = README.replace('-->3<!--/count--> of', '-->131<!--/count--> of')
        t = Tree(self.td, readme=stale, rules=RULES.replace('`%s`', '`a0352a9944190d8b`'))
        out, n = chk.problems(self.td, write=True)
        self.assertEqual(sorted(line.split(':')[0] for line in out), ['README.md', 'docs/game-rules.md'])
        self.assertIn('README.md:3: played 131 -> 3', out)
        self.assertEqual(t.read('README.md'), README)
        self.assertIn('<!--count:fingerprint_base-->`%s`<!--/count-->' % t.base, t.read('docs/game-rules.md'))
        self.assertEqual(chk.problems(self.td), ([], n))
        self.assertEqual(chk.problems(self.td, write=True), ([], n))

    def test_n9_the_command(self):
        Tree(self.td)
        quiet = contextlib.redirect_stdout(io.StringIO())
        with quiet, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(chk.main(['x', self.td]), 0)
            self.assertEqual(chk.main(['x', '--list', self.td]), 0)
            self.assertEqual(chk.main(['x', '--write', '--list', self.td]), 2)
            self.assertEqual(chk.main(['x', '--bogus', self.td]), 2)
            t = Tree(self.td, readme=README.replace('-->5<!--/count--> schemes', '-->9<!--/count--> schemes'))
            self.assertEqual(chk.main(['x', self.td]), 1)
            self.assertEqual(chk.main(['x', '--write', self.td]), 0)
            self.assertEqual(chk.main(['x', self.td]), 0)
            self.assertEqual(t.read('README.md'), README)


if __name__ == '__main__':
    unittest.main()
