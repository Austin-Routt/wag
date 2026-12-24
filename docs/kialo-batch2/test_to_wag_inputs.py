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


def kind_case(kind):
    """A case record of the discussion here whose thesis is of value or of fact (D140 (d)): it states the thesis's
    formula, and no action. Since D163 (10 December 2026) the game's profile is made from it, with the default agent
    (game.ProfileFromCase); before, the game had none for it."""
    formula = {'value': 'good(night_ferry)', 'fact': 'reduces(night_ferry,late_shift_absences)'}[kind]
    return {'format': 'wag-case/1', 'id': 'x-case', 'discussion': 'x', 'thesis': {'claim': 'x.1', 'kind': kind, 'formula': formula},
            'default_context': 'present', 'contexts': [{'id': 'present', 'text': 'The island deciding now.'}],
            'actors': [], 'actions': []}, formula


def every_claim(formula):
    """Records of every claim of the discussion here: the thesis, concluding formula, with the argument the discussion
    needs for it (D096), and x.2's pro, copied for x.3 and x.4, each concluding formula at the thesis."""
    th = thesis(formula)
    th['instances'].append({'id': 'x.1#2', 'primary': False, 'by': 'the discussion',
                            'scheme': {'walton_id': 'positive_consequences', 'fit': 'reconstructed'}, 'bindings': {},
                            'premises': [], 'conclusion': {'formula': formula, 'en': TEXT['x.1']}})
    out = [th]
    for cid in ('x.2', 'x.3', 'x.4'):
        rec = copy.deepcopy(pro())
        rec.update(kialo_claim_id=cid, literal=[TEXT[cid]])
        rec['instances'][0]['id'] = cid + '#1'
        rec['instances'][0]['conclusion']['formula'] = formula
        rec['target']['actual']['formula'] = formula
        out.append(rec)
    return {'format': 'wag-annotation/2', 'items': out}


class ValueAndFact(unittest.TestCase):
    """D163 (10 December 2026, amending D140 (d)): a discussion whose thesis is of value or of fact is played as one of
    policy is. The game is made with its case record and the thesis's formula as its claim, its claims are played, and
    the report names the thesis's kind (`kind`). Before, no game was made of it: every claim was listed as not played,
    with D087's reason, and counted apart (no_profile; change 3's cases NP1-NP5, which these replace). The report pins
    its files and lists missing and stray claims as before; a thesis of policy plays as before, and its report names no
    kind; a kind that is none of the three is refused. How a reply that concludes a contrary is played and compared is
    tested through WAG's own handler (test_to_wag_value_fact.py). Cases VF1-VF5."""

    replay = ReplayInputs.replay

    def test_vf1_a_value_or_fact_discussion_is_played(self):
        for kind in ('value', 'fact'):
            with self.subTest(kind=kind):
                case, formula = kind_case(kind)
                report, export, calls, exited = self.replay(every_claim(formula), case=case, extra=['--allow-missing'])
                self.assertIsNone(exited)
                made = [body for path, body in calls if path == '/api/games']
                self.assertEqual([(b['claim'], b['case']) for b in made], [(formula, case)])
                self.assertIsNotNone(export)
                self.assertEqual([m['claim'] for m in report['moves']], ['x.2', 'x.3', 'x.4'])
                self.assertEqual((report['kind'], report['claim'], report['played'], report['not_played']),
                                 (kind, formula, 3, 0))
                self.assertNotIn('no_profile', report)
                for m in report['moves']:
                    self.assertNotIn('no_profile', m)
                    self.assertEqual((m['played'], m['integration'], m['conclusion_preserved']),
                                     ('statement', 'as_intended', True))
                    self.assertEqual(m['intended']['walton_id'], 'positive_consequences')  # what was intended is kept
                self.assertEqual(report['missing'], {'count': 0, 'claims': []})
                self.assertEqual(report['case_sha256'], self.hashes['case.json'])

    def test_vf2_missing_claims_are_listed_as_before(self):
        case, formula = kind_case('value')
        report, export, calls, exited = self.replay({'items': every_claim(formula)['items'][:2]}, case=case)
        self.assertIn('no record for x.3, x.4 (2 of the 3 claims', exited)
        self.assertEqual(report['missing'], {'count': 2, 'claims': ['x.3', 'x.4']})
        self.assertEqual((report['kind'], report['played']), ('value', 1))

    def test_vf3_a_policy_thesis_plays_whether_its_kind_is_named_or_not(self):
        for case in ({}, {'thesis': {'claim': 'x.1', 'action': 'run_ferry_at_night'}},
                     {'thesis': {'claim': 'x.1', 'kind': 'policy', 'action': 'run_ferry_at_night'}}):
            with self.subTest(case=case):
                report, export, calls, exited = self.replay({'items': [thesis(), pro()]}, case=case, extra=['--allow-missing'])
                self.assertIsNone(exited)
                self.assertNotIn('no_profile', report)
                self.assertNotIn('kind', report)  # a report of policy is as before
                self.assertEqual(report['played'], 1)
                self.assertEqual([path for path, _ in calls][:2], ['/api/meta', '/api/games'])

    def test_vf4_a_kind_that_is_none_of_the_three_is_refused(self):
        for kind in ('opinion', None, 5):
            with self.subTest(kind=kind):
                case = {'thesis': {'claim': 'x.1', 'kind': kind, 'formula': 'good(night_ferry)'}}
                report, export, calls, exited = self.replay({'items': [thesis(), pro()]}, case=case)
                self.assertEqual(exited, f"{self.paths['case.json']}: its thesis's kind is {kind!r}, not policy, value or "
                                         'fact (D140)')
                self.assertEqual((report, export, calls), (None, None, []))

    def test_vf5_a_stray_record_is_refused_as_before(self):
        case, formula = kind_case('fact')
        stray = dict(pro(), kialo_claim_id='y.9')
        ann = every_claim(formula)
        report, export, calls, exited = self.replay(dict(ann, items=ann['items'] + [stray]), case=case,
                                                    extra=['--allow-missing'])
        self.assertIn('records for y.9', exited)
        self.assertEqual(report['not_in_items'], {'count': 1, 'claims': ['y.9']})
        self.assertNotIn('y.9', [m['claim'] for m in report['moves']])
        self.assertEqual((report['kind'], report['played']), ('fact', 3))


def recorded(cid):
    """x.2's record, copied for another claim of the discussion here."""
    rec = copy.deepcopy(pro())
    rec.update(kialo_claim_id=cid, literal=[TEXT[cid]])
    rec['instances'][0]['id'] = cid + '#1'
    return rec


def statuses(cid):
    """A record's statuses as converge.py writes them in status.json (D145): each field's origin, the formal check,
    the replay's part, and the two checks no model makes."""
    return {'record': 'drafter', 'fields': {'scheme': {'origin': 'consensus', 'status': 'consensus'},
                                            'role': {'origin': 'adjudicated', 'status': 'adjudicated'}},
            'formal': [], 'replay': None, 'source_checked': False, 'person_verified': False, 'made_up_for': cid}


class StatusJoin(unittest.TestCase):
    """The replay's join to the statuses (R3.1; the reviews of revision 3: A W5): with --status, each move's row carries
    its record's statuses from a converge.py run's status.json, and the report pins that file. A status is refused
    unless it is of the replay's files, each by the sha256 its run recorded for it by name: its inputs' items.json and
    case.json are the replay's items file and case record, and the annotation file replayed is the converged.json or
    released.json its run wrote (its inputs' annotations), or a migration of one that a migration report beside the
    status records: the records its statuses describe. Cases S1-S8 (S6-S8 and the role and in-place cases of S2, S3 and
    S5 since the third party's review of the test design, F10)."""

    def converged_run(self, d, inputs=None, claims=None):
        """A made-up dataset folder d/D (items.json, case.json) and a converge.py run's output d/R: converged.json and
        released.json (every claim's record), and status.json, whose inputs pin D's files unless given."""
        D, R = d / 'D', d / 'R'
        D.mkdir()
        R.mkdir()
        (D / 'items.json').write_text(json.dumps(items_file()))
        (D / 'case.json').write_text(json.dumps({'thesis': {'claim': 'x.1', 'action': 'run_ferry_at_night'}}))
        recs = [thesis(), pro(), recorded('x.3'), recorded('x.4')]
        for name in ('converged', 'released'):
            (R / (name + '.json')).write_text(json.dumps({'format': 'wag-annotation/2', 'annotator': name, 'items': recs}))
        if inputs is None:
            # As converge.py records them: each input by its name, and the two files the run wrote.
            inputs = {'items.json': sha256(D / 'items.json'), 'case.json': sha256(D / 'case.json'),
                      'lexicon.json': '0' * 64,
                      'annotations': {'drafter.json': '1' * 64, 'converged.json': sha256(R / 'converged.json'),
                                      'released.json': sha256(R / 'released.json')},
                      'review': {'reviewer.json': '2' * 64}}
        status = {'format': 'wag-converged-status/2', 'drafter': 'drafter', 'claims':
                  {c: statuses(c) for c in ('x.1', 'x.2', 'x.3', 'x.4')} if claims is None else claims}
        if inputs is not False:
            status['inputs'] = inputs
        (R / 'status.json').write_text(json.dumps(status))
        return D, R

    def join(self, annotations, D, R):
        """to_wag.py ANNOTATIONS D/items.json --case D/case.json --status R/status.json through a capturing transport:
        (the report, None if none was written; the calls made; the message it exited with, None if it returned)."""
        state = {'id': 'test', 'active': 'Pro', 'arguments': {}, 'statements': {CLAIM: {'label': 'in'}}}
        calls = []

        def transport(base, path, body=None):
            calls.append(path)
            if path == '/api/meta':
                return {'schemes': [{'id': 'AS:positive_consequences', 'carneades_id': 'positive_consequences'}]}
            if path.endswith('/export'):
                return {'data_sha256': 'capturing-transport-only'}
            if path.endswith('/move'):
                state['active'] = 'Con' if state['active'] == 'Pro' else 'Pro'
                if body['action']['type'] == 'abstain':
                    return {'result': {'accepted': True}}
                aid = 'a' + str(len(state['arguments']) + 1)
                state['arguments'][aid] = {'conclusion': body['action'].get('target_stmt_id') or 'new_statement'}
                return {'result': {'accepted': True, 'arg_ids': [aid]}}
            if '/moves?' in path:
                return []
            return state

        report = D.parent / 'report.json'
        argv = ['to_wag.py', str(annotations), str(D / 'items.json'), 'http://capture', '--case', str(D / 'case.json'),
                '--status', str(R / 'status.json'), '--report', str(report)]
        replay.WALTON_TO_WAG.clear()
        exited = None
        with mock.patch.object(replay, 'call', transport), mock.patch.object(sys, 'argv', argv), \
                contextlib.redirect_stdout(io.StringIO()):
            try:
                replay.main()
            except SystemExit as e:
                exited = e.code
        return (json.loads(report.read_text()) if report.exists() else None), calls, exited

    def test_s1_each_row_carries_its_records_statuses(self):
        for name in ('released.json', 'converged.json'):
            with self.subTest(replayed=name), tempfile.TemporaryDirectory() as d:
                D, R = self.converged_run(Path(d))
                report, calls, exited = self.join(R / name, D, R)
                self.assertIsNone(exited)
                self.assertEqual([m['claim'] for m in report['moves']], ['x.2', 'x.3', 'x.4'])
                for m in report['moves']:
                    self.assertEqual(m['status'], statuses(m['claim']))
                self.assertEqual(report['status_sha256'], sha256(R / 'status.json'))
                self.assertEqual(report['annotation_sha256'], sha256(R / name))
        # Without --status, a row has no status and the report pins no status file, as before.
        report, _, _, _ = ReplayInputs.replay(self, {'items': [thesis(), pro()]}, extra=['--allow-missing'])
        self.assertNotIn('status', report['moves'][0])
        self.assertNotIn('status_sha256', report)

    def test_s2_a_status_of_other_items_is_refused(self):
        # Another items file; and the items file's sha256 under another name than items.json, which the join took
        # before (it looked for the digest among all the inputs).
        for where in ('items.json', 'lexicon.json'):
            with self.subTest(items_sha256_as=where), tempfile.TemporaryDirectory() as d:
                other = Path(d) / 'other-items.json'
                other.write_text(json.dumps(dict(items_file(), note='another sample of the discussion')))
                D, R = self.converged_run(Path(d))
                status = json.loads((R / 'status.json').read_text())
                status['inputs'][where] = status['inputs']['items.json']
                status['inputs']['items.json'] = sha256(other)
                (R / 'status.json').write_text(json.dumps(status))
                report, calls, exited = self.join(R / 'released.json', D, R)
                self.assertEqual(exited, f"{R / 'status.json'}: not a status of {D / 'items.json'}: the items file its "
                                         "run read (items.json) has another sha256")
                self.assertEqual((report, calls), (None, []))

    def test_s3_a_status_of_another_case_record_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            D, R = self.converged_run(Path(d))
            (D / 'case.json').write_text(json.dumps({'thesis': {'claim': 'x.1', 'action': 'run_bus_at_night'}}))
            report, calls, exited = self.join(R / 'released.json', D, R)
            self.assertEqual(exited, f"{R / 'status.json'}: not a status of {D / 'case.json'}: the case record its run "
                                     "read (case.json) has another sha256")
            self.assertEqual((report, calls), (None, []))
        # The new case record's sha256 among the inputs under another name is not the case its run read.
        with tempfile.TemporaryDirectory() as d:
            D, R = self.converged_run(Path(d))
            (D / 'case.json').write_text(json.dumps({'thesis': {'claim': 'x.1', 'action': 'run_bus_at_night'}}))
            status = json.loads((R / 'status.json').read_text())
            status['inputs']['lexicon.json'] = sha256(D / 'case.json')
            (R / 'status.json').write_text(json.dumps(status))
            report, calls, exited = self.join(R / 'released.json', D, R)
            self.assertEqual(exited, f"{R / 'status.json'}: not a status of {D / 'case.json'}: the case record its run "
                                     "read (case.json) has another sha256")
            self.assertEqual((report, calls), (None, []))

    def test_s4_a_status_that_pins_no_inputs_is_refused(self):
        # converge.py's status.json before R3.1 pinned none of the files its run read.
        for inputs in (False, {}, {'items.json': None}):
            with self.subTest(inputs=inputs), tempfile.TemporaryDirectory() as d:
                D, R = self.converged_run(Path(d), inputs=inputs)
                report, calls, exited = self.join(R / 'released.json', D, R)
                self.assertEqual(exited, f"{R / 'status.json'}: it pins no inputs, the sha256 of the files its run read, "
                                         "so it cannot be joined to a replay")
                self.assertEqual((report, calls), (None, []))
        # Inputs that name no items file by its name: no file the join can bind the items to.
        with tempfile.TemporaryDirectory() as d:
            D, R = self.converged_run(Path(d), inputs={'lexicon.json': '0' * 64, 'case.json': '3' * 64})
            report, calls, exited = self.join(R / 'released.json', D, R)
            self.assertEqual(exited, f"{R / 'status.json'}: its inputs name no items file (items.json), the sha256 of "
                                     "the one its run read, so it cannot be joined to a replay")
            self.assertEqual((report, calls), (None, []))

    def test_s5_records_the_run_did_not_write_are_refused(self):
        with tempfile.TemporaryDirectory() as d:
            D, R = self.converged_run(Path(d))
            # A pass of the run, or released.json changed after the run: the statuses describe other records.
            edited = json.loads((R / 'released.json').read_text())
            edited['items'][1]['role']['polarity'] = 'against'
            # released.json itself, changed in place after the run: the join took it before, comparing the file with
            # itself (the third party's review, F10).
            for name, doc in (('drafter.json', dict(edited, annotator='drafter')), ('released-edited.json', edited),
                              ('released.json', edited)):
                with self.subTest(replayed=name):
                    (R / name).write_text(json.dumps(doc))
                    report, calls, exited = self.join(R / name, D, R)
                    self.assertEqual(exited, f"{R / 'status.json'}: {R / name} is neither the converged.json nor the "
                                             "released.json its run wrote (their sha256 are its inputs' annotations), "
                                             "nor a migration of one that a migration report beside it records, nor a "
                                             "recode of either that a recode report beside the file records, so its "
                                             "statuses describe other records")
                    self.assertEqual((report, calls), (None, []))
        # A status that lacks a record's claim is not of these records either.
        with tempfile.TemporaryDirectory() as d:
            D, R = self.converged_run(Path(d), claims={c: statuses(c) for c in ('x.1', 'x.2')})
            report, calls, exited = self.join(R / 'released.json', D, R)
            self.assertEqual(exited, f"{R / 'status.json'}: it has no status for x.3, x.4, which {R / 'released.json'} "
                                     "holds")
            self.assertEqual((report, calls), (None, []))


    def test_s5b_a_claim_key_with_no_status_is_refused_before_game_creation(self):
        for invalid in (None, {}, []):
            with self.subTest(status=invalid), tempfile.TemporaryDirectory() as d:
                claims = {c: statuses(c) for c in ('x.1', 'x.2', 'x.3', 'x.4')}
                claims['x.3'] = invalid
                D, R = self.converged_run(Path(d), claims=claims)
                report, calls, exited = self.join(R / 'released.json', D, R)
                self.assertIn('no status for x.3', exited or '')
                self.assertEqual((report, calls), (None, []))

    def migrated(self, d, report_of=None):
        """A run whose released.json was migrated after it (as migrate_c5_exceptions.py writes one: the file replaced,
        its report beside it). report_of: changes to the report."""
        D, R = self.converged_run(Path(d))
        before = sha256(R / 'released.json')
        doc = json.loads((R / 'released.json').read_text())
        doc['items'][2]['instances'][0]['premises'].append({'role': 'exception', 'formula': 'interference(x,y)'})
        (R / 'released.json').write_text(json.dumps(doc))
        rep = {'format': 'wag-migration-c5-exceptions/1', 'released': 'R/released.json', 'released_sha256': before,
               'out': 'R/released.json', 'out_sha256': sha256(R / 'released.json')}
        rep.update(report_of or {})
        (R / 'migration-report.json').write_text(json.dumps(rep))
        return D, R

    def test_s6_a_migration_of_the_runs_file_is_joined_through_its_report(self):
        with tempfile.TemporaryDirectory() as d:
            D, R = self.migrated(d)
            report, calls, exited = self.join(R / 'released.json', D, R)
            self.assertIsNone(exited)
            self.assertEqual(report['migration_sha256'], sha256(R / 'migration-report.json'))
            self.assertEqual(report['status_sha256'], sha256(R / 'status.json'))
        # Without its report, or with one that does not link the run's file to the file replayed, it is not.
        bad = {'from another file': {'released_sha256': '4' * 64}, 'to another file': {'out_sha256': '5' * 64},
               'of another kind': {'format': 'wag-migration-other/1'}, 'none': None,
               'malformed source hash': {'released_sha256': []}}
        for why, change in bad.items():
            with self.subTest(report=why), tempfile.TemporaryDirectory() as d:
                D, R = self.migrated(d, change or {})
                if change is None:
                    (R / 'migration-report.json').unlink()
                report, calls, exited = self.join(R / 'released.json', D, R)
                self.assertTrue(exited.startswith(f"{R / 'status.json'}: {R / 'released.json'} is neither the "
                                                  "converged.json nor the released.json its run wrote"), exited)
                self.assertEqual((report, calls), (None, []))

    def recoded(self, d, through_migration, report_of=None):
        """A recode of change 6 (recode_c6.py's copy mode) of the run's released.json, or of a migration of it: a copy
        beside it, released-c6.json, with its report released-c6.report.json. report_of: changes to that report."""
        D, R = self.migrated(d) if through_migration else self.converged_run(Path(d))
        source = sha256(R / 'released.json')
        doc = json.loads((R / 'released.json').read_text())
        doc['items'][2]['instances'][0]['premises'].append({'role': 'exception', 'formula': 'interference(y,x)'})
        (R / 'released-c6.json').write_text(json.dumps(doc))
        rec = {'format': 'wag-recode-c6/1', 'mode': 'copy', 'in_sha256': source,
               'out_sha256': sha256(R / 'released-c6.json')}
        rec.update(report_of or {})
        (R / 'released-c6.report.json').write_text(json.dumps(rec))
        return D, R

    def test_s6b_a_recode_of_change_6_is_joined_through_its_report(self):
        # PLAY-2 (the system review of 24 December 2026): change 6's copies are recodes of the runs' files, or of
        # change 5's migrations of them; the join follows the recode's report, and the migration's when there is one.
        for through in (False, True):
            with self.subTest(through_migration=through), tempfile.TemporaryDirectory() as d:
                D, R = self.recoded(d, through)
                report, calls, exited = self.join(R / 'released-c6.json', D, R)
                self.assertIsNone(exited)
                self.assertEqual(report['recode_sha256'], sha256(R / 'released-c6.report.json'))
                if through:
                    self.assertEqual(report['migration_sha256'], sha256(R / 'migration-report.json'))
                else:
                    self.assertNotIn('migration_sha256', report)
        # Without its report, or with one that does not link the file replayed to the run's file, it is not.
        bad = {'from another file': {'in_sha256': '4' * 64}, 'to another file': {'out_sha256': '5' * 64},
               'of another kind': {'format': 'wag-recode-other/1'}, 'not a copy': {'mode': 'gold'},
               'none': None}
        for why, change in bad.items():
            with self.subTest(report=why), tempfile.TemporaryDirectory() as d:
                D, R = self.recoded(d, True, change or {})
                if change is None:
                    (R / 'released-c6.report.json').unlink()
                report, calls, exited = self.join(R / 'released-c6.json', D, R)
                self.assertTrue(exited.startswith(f"{R / 'status.json'}: {R / 'released-c6.json'} is neither the "
                                                  "converged.json nor the released.json its run wrote"), exited)
                self.assertIn('nor a recode of either', exited)
                self.assertEqual((report, calls), (None, []))

    def test_s6c_a_migration_in_a_folder_of_its_own_is_joined_through_its_report(self):
        # D167's migration wrote its output and its report in a folder of their own, beside neither the status nor
        # the run (34335's release; the system review of 24 December 2026, DATA-9). The join finds the report beside
        # the file replayed, and follows a recode of that output too.
        with tempfile.TemporaryDirectory() as d:
            D, R = self.converged_run(Path(d))
            M = Path(d) / 'migrated'
            M.mkdir()
            doc = json.loads((R / 'released.json').read_text())
            doc['items'][1]['role']['polarity'] = 'against'
            (M / 'released.json').write_text(json.dumps(doc))
            self.assertNotEqual(sha256(M / 'released.json'), sha256(R / 'released.json'))
            (M / 'migration-report.json').write_text(json.dumps({
                'format': 'wag-migration-d167/1', 'released_sha256': sha256(R / 'released.json'),
                'out_sha256': sha256(M / 'released.json')}))
            report, calls, exited = self.join(M / 'released.json', D, R)
            self.assertIsNone(exited)
            self.assertEqual(report['migration_sha256'], sha256(M / 'migration-report.json'))
            doc['items'][2]['instances'][0]['premises'].append({'role': 'exception', 'formula': 'interference(y,x)'})
            (M / 'released-c6.json').write_text(json.dumps(doc))
            (M / 'released-c6.report.json').write_text(json.dumps({
                'format': 'wag-recode-c6/1', 'mode': 'copy', 'in_sha256': sha256(M / 'released.json'),
                'out_sha256': sha256(M / 'released-c6.json')}))
            report, calls, exited = self.join(M / 'released-c6.json', D, R)
            self.assertIsNone(exited)
            self.assertEqual((report['migration_sha256'], report['recode_sha256']),
                             (sha256(M / 'migration-report.json'), sha256(M / 'released-c6.report.json')))

    def test_s7_a_copy_of_the_runs_file_is_joined_by_its_content(self):
        # The run's file wherever it lies: the join binds the records by the sha256 the run recorded.
        with tempfile.TemporaryDirectory() as d:
            D, R = self.converged_run(Path(d))
            copy_dir = Path(d) / 'copy'
            copy_dir.mkdir()
            (copy_dir / 'release.json').write_bytes((R / 'released.json').read_bytes())
            report, calls, exited = self.join(copy_dir / 'release.json', D, R)
            self.assertIsNone(exited)
            self.assertNotIn('migration_sha256', report)

    def test_s8_a_status_that_names_neither_file_its_run_wrote_is_refused(self):
        # A status whose run recorded no converged.json or released.json: nothing to bind the records to.
        with tempfile.TemporaryDirectory() as d:
            D, R = self.converged_run(Path(d))
            status = json.loads((R / 'status.json').read_text())
            status['inputs']['annotations'] = {'drafter.json': '1' * 64}
            (R / 'status.json').write_text(json.dumps(status))
            report, calls, exited = self.join(R / 'released.json', D, R)
            self.assertTrue(exited.startswith(f"{R / 'status.json'}: {R / 'released.json'} is neither the converged.json"),
                            exited)
            self.assertEqual((report, calls), (None, []))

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
