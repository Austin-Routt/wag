"""The replay's inputs (E8 of the external findings of 2026-12-05): it requires the thesis's record, counts every
claim of the items file, titles the game after the discussion and pins the files it read; and the committed
report is the replay of the gold, items.json and case.json beside it. A capturing transport stands in for the
server: it accepts every move. The discussion here is made up for the tests.

usage: python3 -I test_to_wag_inputs.py
"""
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True  # no __pycache__ beside to_wag.py: the tree stays clean
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('replay', HERE / 'to_wag.py')
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)

CLAIM = 'should_be_performed(run_ferry_at_night)'
TEXT = {'x.1': 'The island ferry should run at night.',
        'x.2': 'Night crossings would let hospital staff get home after late shifts.',
        'x.3': 'A night crew would cost more than the fares would bring in.',
        'x.4': 'The council could pay the night crew from the harbour fund.'}
PARENT = {'x.2': ('x.1', 'pro'), 'x.3': ('x.1', 'con'), 'x.4': ('x.3', 'con')}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def items_file(discussion=None):
    disc = {'id': 'x', 'title': 'Should the island ferry run at night?', 'thesis_claim_id': 'x.1'}
    return {'discussion': disc if discussion is None else discussion,
            'items': [{'kialo_claim_id': c, 'text': t,
                       'kialo_parents': [{'claim_id': PARENT[c][0], 'relation': PARENT[c][1]}] if c in PARENT else []}
                      for c, t in TEXT.items()]}


def thesis(formula=CLAIM):
    return {'kialo_claim_id': 'x.1', 'literal': [TEXT['x.1']],
            'instances': [{'id': 'x.1#1', 'primary': True, 'scheme': {'walton_id': 'none', 'fit': 'none'},
                           'bindings': {}, 'premises': [], 'conclusion': {'formula': formula, 'en': TEXT['x.1']}}]}


def pro():
    return {'kialo_claim_id': 'x.2', 'literal': [TEXT['x.2']],
            'instances': [{'id': 'x.2#1', 'primary': True,
                           'scheme': {'walton_id': 'positive_consequences', 'fit': 'reconstructed'},
                           'bindings': {'A': 'run_ferry_at_night', 'G': 'staff_get_home'},
                           'premises': [{'role': 'premise', 'formula': 'brings_about(run_ferry_at_night,staff_get_home)'},
                                        {'role': 'premise', 'formula': 'good(staff_get_home)'}],
                           'conclusion': {'formula': CLAIM, 'en': TEXT['x.1']}}],
            'role': {'kind': 'independent_pro', 'polarity': 'for', 'cq': None},
            'target': {'actual': {'claim': 'x.1', 'instance': 'x.1#1', 'part': 'conclusion', 'formula': CLAIM}}}


class ReplayInputs(unittest.TestCase):
    def replay(self, ann, items=None, extra=(), case=None):
        """to_wag.py on these files through the capturing transport: the report (None if none was written), the
        export, the calls made, and the message it exited with (None if it returned)."""
        state = {'id': 'test', 'active': 'Pro', 'arguments': {}, 'statements': {CLAIM: {'label': 'in'}}}
        calls = []

        def transport(base, path, body=None):
            calls.append((path, copy.deepcopy(body)))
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
                state['arguments'][aid] = {'conclusion': act.get('target_stmt_id') or 'new_statement'}
                return {'result': {'accepted': True, 'arg_ids': [aid]}}
            if '/moves?' in path:
                return []
            return state

        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            files = [('annotations.json', ann), ('items.json', items or items_file()), ('case.json', case or {})]
            for name, value in files:
                (p / name).write_text(json.dumps(value))
            self.paths = {name: p / name for name, _ in files}
            self.hashes = {name: sha256(p / name) for name, _ in files}
            argv = ['to_wag.py', str(p / 'annotations.json'), str(p / 'items.json'), 'http://capture',
                    '--report', str(p / 'report.json'), '--export', str(p / 'game.json'), *extra]
            replay.WALTON_TO_WAG.clear()
            exited = None
            with mock.patch.object(replay, 'call', transport), mock.patch.object(sys, 'argv', argv), \
                    contextlib.redirect_stdout(io.StringIO()):
                try:
                    replay.main()
                except SystemExit as e:
                    exited = e.code
            report = json.loads((p / 'report.json').read_text()) if (p / 'report.json').exists() else None
            export = json.loads((p / 'game.json').read_text()) if (p / 'game.json').exists() else None
        return report, export, calls, exited

    def test_an_empty_annotation_file_is_refused(self):
        # Before, it was played: batch 2's thesis, the meat tax, for any discussion, and 0 played.
        ann = {'format': 'wag-annotation/2', 'annotator': 'probe', 'items': []}
        report, export, calls, exited = self.replay(ann)
        self.assertEqual(exited, f"{self.paths['annotations.json']}: the thesis x.1 has no record")
        self.assertEqual((report, export, calls), (None, None, []))

    def test_a_thesis_with_no_conclusion_formula_is_refused(self):
        for formula in (None, '', ' \t', {'unresolved': 'The thesis is a question.'}):
            with self.subTest(formula=formula):
                report, export, calls, exited = self.replay({'items': [thesis(formula)]})
                self.assertEqual(exited, f"{self.paths['annotations.json']}: the thesis x.1 has no conclusion formula")
                self.assertEqual((report, calls), (None, []))

    def test_a_thesis_only_file_reports_the_missing_claims(self):
        report, export, calls, exited = self.replay({'items': [thesis()]})
        self.assertEqual(exited, f"{self.paths['annotations.json']}: no record for x.2, x.3, x.4 (3 of the 3 claims of "
                                 f"{self.paths['items.json']} other than the thesis): listed as missing in the report; "
                                 "--allow-missing accepts that")
        # The report and the export are written first.
        self.assertEqual(report['missing'], {'count': 3, 'claims': ['x.2', 'x.3', 'x.4']})
        self.assertEqual((report['claim'], report['played'], report['not_played'], report['moves']), (CLAIM, 0, 0, []))
        self.assertIsNotNone(export)
        # --allow-missing: the same report, and no error.
        again, _, _, exited = self.replay({'items': [thesis()]}, extra=['--allow-missing'])
        self.assertIsNone(exited)
        self.assertEqual(again['missing'], report['missing'])

    def test_a_record_of_a_claim_the_items_do_not_hold_is_refused(self):
        stray = dict(pro(), kialo_claim_id='y.9')
        report, export, calls, exited = self.replay({'items': [thesis(), pro(), stray]}, extra=['--allow-missing'])
        self.assertEqual(exited, f"{self.paths['annotations.json']}: records for y.9, which {self.paths['items.json']} "
                                 "does not hold: listed as not_in_items in the report, and not played")
        self.assertEqual(report['not_in_items'], {'count': 1, 'claims': ['y.9']})
        self.assertNotIn('y.9', [m.get('claim') for m in report['moves']])
        clean, _, _, ok = self.replay({'items': [thesis(), pro()]}, extra=['--allow-missing'])
        self.assertIsNone(ok)
        self.assertNotIn('not_in_items', clean)

    def test_a_claim_with_a_record_is_not_missing(self):
        report, _, _, exited = self.replay({'items': [thesis(), pro()]})
        self.assertEqual(report['missing'], {'count': 2, 'claims': ['x.3', 'x.4']})
        self.assertEqual([m['claim'] for m in report['moves']], ['x.2'])
        self.assertEqual(report['played'], 1)
        self.assertIn('no record for x.3, x.4 (2 of the 3 claims', exited)
        # Every claim recorded: nothing missing, and no error.
        three = copy.deepcopy(pro())
        three.update(kialo_claim_id='x.3', literal=[TEXT['x.3']])
        three['instances'][0]['id'] = 'x.3#1'
        four = copy.deepcopy(three)
        four.update(kialo_claim_id='x.4', literal=[TEXT['x.4']])
        four['instances'][0]['id'] = 'x.4#1'
        report, _, _, exited = self.replay({'items': [thesis(), pro(), three, four]})
        self.assertEqual((report['missing'], exited), ({'count': 0, 'claims': []}, None))

    def test_the_title_comes_from_the_discussion(self):
        ann = {'items': [thesis()]}
        for disc, title in (({'id': 'x', 'title': ' Should the island ferry run at night? ', 'thesis_claim_id': 'x.1'},
                             'Kialo x, annotated: Should the island ferry run at night?'),
                            ({'id': 'x', 'thesis_claim_id': 'x.1'}, 'Kialo x, annotated'),
                            ({'id': 'x', 'title': None, 'thesis_claim_id': 'x.1'}, 'Kialo x, annotated'),
                            ({'thesis_claim_id': 'x.1'}, 'Kialo discussion, annotated')):
            with self.subTest(discussion=disc):
                report, export, calls, _ = self.replay(ann, items=items_file(disc), extra=['--allow-missing'])
                made = [body for path, body in calls if path == '/api/games']
                self.assertEqual([b['title'] for b in made], [title])
                self.assertEqual(report['title'], title)
                self.assertNotIn('13292', json.dumps(made))

    def test_the_report_pins_its_files(self):
        report, _, _, _ = self.replay({'items': [thesis(), pro()]}, extra=['--allow-missing'])
        self.assertEqual((report['annotation_sha256'], report['items_sha256'], report['case_sha256']),
                         (self.hashes['annotations.json'], self.hashes['items.json'], self.hashes['case.json']))
        # The case record --case names, not the one beside the items file.
        with tempfile.TemporaryDirectory() as d:
            other = Path(d) / 'other-case.json'
            other.write_text(json.dumps({'id': 'another case'}))
            report, _, _, _ = self.replay({'items': [thesis(), pro()]}, extra=['--allow-missing', '--case', str(other)])
            self.assertEqual(report['case_sha256'], sha256(other))
        self.assertNotEqual(report['case_sha256'], self.hashes['case.json'])


class CommittedReport(unittest.TestCase):
    """wag-report.json is the replay of the gold and items.json beside it: a changed gold, items.json or case
    record cannot sit beside an old report (E8: the report of 2026-12-03 predated gold v1)."""

    def test_the_committed_report_is_of_the_committed_files(self):
        report = json.loads((HERE / 'wag-report.json').read_text(encoding='utf-8'))
        for key, name in (('annotation_sha256', 'gold.json'), ('items_sha256', 'items.json'), ('case_sha256', 'case.json')):
            with self.subTest(file=name):
                self.assertEqual(report.get(key), sha256(HERE / name),
                                 f'wag-report.json was made from another {name}: replay the gold again '
                                 '(README.md, "Checking and replaying, from a clean checkout")')
        self.assertEqual(report['missing'], {'count': 0, 'claims': []})
        self.assertEqual(report['title'], 'Kialo 13292, annotated: Should Governments Put A Tax On Meat?')


if __name__ == '__main__':
    unittest.main(verbosity=2)
