"""The replay plays each claim after the claim its target names, whatever the items' order, and a move whose target is
absent is a cascade: cases O1-O7 (R3.1; the reviews of revision 3: A E8, and revision 2's C E10; the verifier V4's
test_replay_order.py, its tests 1-3 here as O1, O2 and O4, and its finding V4-1). A capturing transport stands in for
the server, as in test_to_wag_inputs.py: it accepts every move, and a new argument concludes what the test says. The
discussion is made up. test_to_wag_handler.py checks the same on the gold, through WAG's own handler.

usage: python3 -I test_to_wag_order.py
"""
import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True  # no __pycache__ beside to_wag.py: the tree stays clean
spec = importlib.util.spec_from_file_location('replay', Path(__file__).resolve().parent / 'to_wag.py')
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)

CLAIM = 'should_be_performed(run_ferry_at_night)'
PREMISE = 'brings_about(run_ferry_at_night,staff_get_home)'


def record(cid, target, part='conclusion', formula=CLAIM, kind='independent_pro', polarity='for', cq=None,
           conclusion=CLAIM):
    """A claim's record: positive consequences, concluding `conclusion`, at its target's part and formula."""
    return {'kialo_claim_id': cid, 'literal': ['text of ' + cid],
            'instances': [{'id': cid + '#1', 'primary': True,
                           'scheme': {'walton_id': 'positive_consequences', 'fit': 'reconstructed'},
                           'bindings': {'A': 'run_ferry_at_night', 'G': 'gain_' + cid.replace('.', '_')},
                           'premises': [{'role': 'premise', 'formula': PREMISE}],
                           'conclusion': {'formula': conclusion, 'en': 'text'}}],
            'role': {'kind': kind, 'polarity': polarity, 'cq': cq},
            'target': {'actual': {'claim': target, 'instance': target + '#1', 'part': part, 'formula': formula}}}


THESIS = {'kialo_claim_id': 'x.1', 'literal': ['The ferry should run at night.'],
          'instances': [{'id': 'x.1#1', 'primary': True, 'scheme': {'walton_id': 'none', 'fit': 'none'},
                         'bindings': {}, 'premises': [], 'conclusion': {'formula': CLAIM, 'en': 'text'}}]}


def items(*placed):
    """items.json of the thesis x.1 and the claims (id, parent), in this order."""
    return {'discussion': {'id': 'x', 'title': 'Ferry', 'thesis_claim_id': 'x.1'},
            'items': [{'kialo_claim_id': 'x.1', 'text': 'The ferry should run at night.', 'kialo_parents': []}] +
                     [{'kialo_claim_id': c, 'text': 'text of ' + c, 'kialo_parents': [{'claim_id': p, 'relation': 'pro'}]}
                      for c, p in placed]}


def row(report, cid):
    return next(m for m in report['moves'] if m['claim'] == cid)


class ReplayOrder(unittest.TestCase):
    def replay(self, records, items_doc, new=None, extra=()):
        """to_wag.py through the capturing transport: the report. A new argument (a move with no target) concludes
        new[its claim], else night_staff_need_transport; a move at a statement concludes it, or its negation for an
        attack."""
        new = new or {}
        state = {'id': 'test', 'active': 'Pro', 'arguments': {}, 'statements': {CLAIM: {'label': 'in'}}}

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
                if act.get('target_stmt_id'):
                    made = ('¬' if act['type'] == 'attack' else '') + act['target_stmt_id']
                else:
                    made = new.get(act.get('text', '')[len('text of '):], 'night_staff_need_transport')
                state['arguments'][aid] = {'conclusion': made}
                return {'result': {'accepted': True, 'arg_ids': [aid]}}
            if '/moves?' in path:
                return []
            return copy.deepcopy(state)

        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / 'annotations.json').write_text(json.dumps({'items': [THESIS] + records}))
            (p / 'items.json').write_text(json.dumps(items_doc))
            (p / 'case.json').write_text('{}')
            argv = ['to_wag.py', str(p / 'annotations.json'), str(p / 'items.json'), 'http://capture',
                    '--report', str(p / 'report.json'), *extra]
            replay.WALTON_TO_WAG.clear()
            with mock.patch.object(replay, 'call', transport), mock.patch.object(sys, 'argv', argv), \
                    contextlib.redirect_stdout(io.StringIO()):
                replay.main()
            return json.loads((p / 'report.json').read_text())

    def test_o1_a_claim_is_played_after_its_target_whatever_the_items_order(self):
        # V4's test 1: x.5 is listed before its target x.2 (as a claim's further placement can be, in breadth-first
        # order), and x.6, listed after x.5, targets x.5. Revision 3 deferred x.5 once, by position, and played x.6
        # before it, with no target.
        report = self.replay([record('x.5', 'x.2'), record('x.2', 'x.1'), record('x.6', 'x.5')],
                             items(('x.5', 'x.2'), ('x.2', 'x.1'), ('x.6', 'x.5')))
        self.assertEqual([m['claim'] for m in report['moves']], ['x.2', 'x.5', 'x.6'])
        for m in report['moves']:
            self.assertIsNotNone((m.get('executed') or {}).get('target_stmt'), m['claim'])  # each at its target
            self.assertEqual(m['integration'], 'as_intended', m['claim'])

    def test_o2_an_order_that_is_already_parents_first_is_kept(self):
        # V4's test 2: the schedule moves a claim only to put it after its target.
        report = self.replay([record('x.2', 'x.1'), record('x.3', 'x.1'), record('x.5', 'x.2')],
                             items(('x.2', 'x.1'), ('x.3', 'x.1'), ('x.5', 'x.2')))
        self.assertEqual([m['claim'] for m in report['moves']], ['x.2', 'x.3', 'x.5'])

    def test_o3_a_cycle_is_taken_in_the_items_order(self):
        # x.2 and x.3 target each other: neither can follow the other, so the first in the items' order goes first,
        # as in converge.py's parents_first. Revision 3 deferred x.2, whose target came later, and played x.3 first.
        report = self.replay([record('x.2', 'x.3'), record('x.3', 'x.2')], items(('x.2', 'x.1'), ('x.3', 'x.1')))
        self.assertEqual([m['claim'] for m in report['moves']], ['x.2', 'x.3'])

    def test_o4_a_claim_whose_target_is_absent_is_a_cascade(self):
        # V4's test 3 (its finding V4-1): x.3 backs a premise of x.2, and x.2 has no record (a parent not released).
        # Revision 3 played x.3 as a new argument for its own conclusion, which backs nothing on the board, and
        # counted it as intended.
        backing = record('x.3', 'x.2', part='premise', formula=PREMISE, kind='premise_backing',
                         conclusion='night_staff_need_transport')
        report = self.replay([backing], items(('x.2', 'x.1'), ('x.3', 'x.2')), extra=['--allow-missing'])
        self.assertEqual(report['missing']['claims'], ['x.2'])
        m = row(report, 'x.3')
        self.assertEqual((m['played'], m['integration'], m.get('played_without_target')), ('new', 'cascade', 'x.2'))
        self.assertEqual((report['integration']['as_intended'], report['as_intended_not_other']), (0, 0))

    def test_o5_a_move_about_another_statement_than_the_games_claim_does_not_land_on_it(self):
        # x.3 attacks a premise of x.2, which is absent, and its argument concludes the claim's negation: the
        # statement it was about is the premise, which is not on the board, so it is a cascade (as intended before).
        attack = record('x.3', 'x.2', part='premise', formula=PREMISE, kind='premise_attack', polarity='against',
                        conclusion='¬' + CLAIM)
        report = self.replay([attack], items(('x.2', 'x.1'), ('x.3', 'x.2')), new={'x.3': '¬' + CLAIM},
                             extra=['--allow-missing'])
        self.assertEqual((row(report, 'x.3')['played'], row(report, 'x.3')['integration']), ('new', 'cascade'))

    def test_o6_a_question_answered_at_an_absent_target_is_a_cascade(self):
        # A question's answer whose target is absent cannot answer it there: it was played as a new argument and
        # labelled failed, a failed test of the scheme; its target is what failed.
        answer = record('x.3', 'x.2', part='premise', formula=PREMISE, kind='cq_answer', polarity='against',
                        cq='CQ:likelihood', conclusion='¬' + PREMISE)
        report = self.replay([answer], items(('x.2', 'x.1'), ('x.3', 'x.2')), new={'x.3': '¬' + PREMISE},
                             extra=['--allow-missing'])
        self.assertEqual((row(report, 'x.3')['played'], row(report, 'x.3')['integration']), ('new', 'cascade'))

    def test_o7_where_an_absent_target_is_no_cascade(self):
        # The exceptions (V4-1): a move about the game's claim, or its negation, lands on that statement, which is on
        # the board anyway (Walton and Gordon 2015, p. 520: a statement can be the conclusion of more than one
        # argument); an amendment or another course is an argument of its own. Each is as intended, as before.
        cases = {
            'about the claim': (record('x.3', 'x.2', kind='independent_con', polarity='against', conclusion='¬' + CLAIM),
                                '¬' + CLAIM),
            'about its negation': (record('x.3', 'x.2', formula='¬' + CLAIM, kind='rebuttal', polarity='against',
                                          conclusion=CLAIM), CLAIM),
            'an amendment': (record('x.3', 'x.2', kind='action_amendment', conclusion='should_be_performed(run_bus)'),
                             'should_be_performed(run_bus)'),
            'another course': (record('x.3', 'x.2', kind='alternative_means', polarity='against',
                                      conclusion='should_be_performed(run_bus)'), 'should_be_performed(run_bus)'),
        }
        for name, (rec, made) in cases.items():
            with self.subTest(name):
                report = self.replay([rec], items(('x.2', 'x.1'), ('x.3', 'x.2')), new={'x.3': made},
                                     extra=['--allow-missing'])
                m = row(report, 'x.3')
                self.assertEqual((m['played'], m['integration'], m['executed']['target_stmt']), ('new', 'as_intended', None))
                self.assertNotIn('played_without_target', m)


if __name__ == '__main__':
    unittest.main(verbosity=2)
