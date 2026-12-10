"""The replay's new moves (docs/game-rules.md §9-§11), on a made-up discussion, with a capturing transport in place of
the server, as in test_to_wag_order.py: cases M1-M2, the extended schemes (a walton.yml scheme the game's own data
does not play is played with its own game scheme when the server has the extended schemes). test_to_wag_handler.py
plays the gold through WAG's own handler.

usage: python3 -I test_to_wag_moves.py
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

CLAIM = 'will_occur(price_rise)'


def instance(cid, walton, conclusion, premises=(), bindings=None):
    return {'id': cid + '#1', 'primary': True, 'scheme': {'walton_id': walton, 'fit': 'reconstructed'},
            'bindings': bindings or {}, 'premises': [{'role': r, 'formula': f} for r, f in premises],
            'conclusion': {'formula': conclusion, 'en': 'text of ' + cid}}


def record(cid, target, inst, part='conclusion', formula=CLAIM, kind='independent_pro', polarity='for', cq=None,
           instance_id=None):
    return {'kialo_claim_id': cid, 'literal': ['text of ' + cid], 'instances': [inst],
            'role': {'kind': kind, 'polarity': polarity, 'cq': cq},
            'target': {'actual': {'claim': target, 'instance': instance_id or target + '#1', 'part': part,
                                  'formula': formula}}}


THESIS = {'kialo_claim_id': 'x.1', 'literal': ['Prices will rise.'],
          'instances': [instance('x.1', 'none', CLAIM)]}

CAUSE = instance('x.2', 'cause_to_effect', CLAIM, [('premise', 'has_occurred(tax)'), ('premise', 'causes(tax,price_rise)'),
                                                   ('exception', 'interference(tax,price_rise)')],
                 {'E1': 'tax', 'E2': 'price_rise'})


def items(*placed):
    return {'discussion': {'id': 'x', 'title': 'Prices', 'thesis_claim_id': 'x.1'},
            'items': [{'kialo_claim_id': 'x.1', 'text': 'Prices will rise.', 'kialo_parents': []}] +
                     [{'kialo_claim_id': c, 'text': 'text of ' + c,
                       'kialo_parents': [{'claim_id': p, 'relation': rel}]} for c, p, rel in placed]}


def row(report, cid):
    return next(m for m in report['moves'] if m['claim'] == cid)


META = {'schemes': [{'id': 'AS:other', 'carneades_id': 'other', 'optional': True}]}
EXTENDED_META = {'extended': True,
                 'schemes': META['schemes'] + [{'id': 'AS:cause_to_effect', 'carneades_id': 'cause_to_effect', 'extended': True}]}


class Replay(unittest.TestCase):
    def replay(self, records, items_doc, meta, refuse=(), extra=()):
        """to_wag.py through the capturing transport: the report and the calls. It accepts every move but those
        whose type, or scheme, is in refuse; a move at a statement concludes it (its negation for an attack), a new
        argument the statement its text names."""
        state = {'id': 'test', 'active': 'Pro', 'arguments': {}, 'statements': {CLAIM: {'label': 'in'}}}
        calls = []

        def transport(base, path, body=None):
            calls.append((path, copy.deepcopy(body)))
            if path == '/api/meta':
                return copy.deepcopy(meta)
            if path.endswith('/export'):
                return {'data_sha256': 'capturing-transport-only'}
            if path == '/api/games':
                return {'id': 'test'}
            if path.endswith('/move'):
                act = body['action']
                state['active'] = 'Con' if state['active'] == 'Pro' else 'Pro'
                if act['type'] == 'abstain':
                    return {'result': {'accepted': True}}
                if act['type'] in refuse or act.get('scheme_id') in refuse:
                    state['active'] = 'Con' if state['active'] == 'Pro' else 'Pro'
                    return {'result': {'accepted': False, 'error': 'refused by the test'}}
                aid = 'a' + str(len(state['arguments']) + 1)
                if act.get('target_stmt_id'):
                    made = ('¬' if act['type'] == 'attack' else '') + act['target_stmt_id']
                else:
                    made = (act.get('variable_bindings') or {}).get('C') or CLAIM
                state['arguments'][aid] = {'conclusion': made, 'premises': [], 'scheme': act.get('scheme_id')}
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
            return json.loads((p / 'report.json').read_text()), calls

    def test_m1_a_server_with_the_extended_schemes_plays_them(self):
        # The game is made with "extended", and a claim coded with a walton.yml scheme the game's own data lacks is
        # played with its game scheme, AS:<walton id>, as intended: before (14258's and 31115's replays, 9 December),
        # with Other, a coverage gap, its critical questions lost.
        report, calls = self.replay([record('x.2', 'x.1', CAUSE)], items(('x.2', 'x.1', 'pro')), EXTENDED_META)
        made = [b for path, b in calls if path == '/api/games']
        self.assertEqual(len(made), 1)
        self.assertIs(made[0].get('extended'), True)
        m = row(report, 'x.2')
        self.assertEqual((m['played'], m['integration'], m['executed']['scheme_id']), ('statement', 'as_intended', 'AS:cause_to_effect'))
        self.assertEqual(m['intended']['wag_id'], 'AS:cause_to_effect')

    def test_m2_a_server_without_them_is_asked_for_none_and_the_claim_is_a_coverage_gap(self):
        # A server on data from before the extended schemes (wag-server --data on a frozen folder) says nothing of
        # them: the game is made as before, and the claim is played with Other, a coverage gap.
        report, calls = self.replay([record('x.2', 'x.1', CAUSE)], items(('x.2', 'x.1', 'pro')), META)
        made = [b for path, b in calls if path == '/api/games']
        self.assertNotIn('extended', made[0])
        m = row(report, 'x.2')
        self.assertEqual((m['played'], m['integration'], m['executed']['scheme_id']), ('other', 'coverage_gap', 'AS:other'))


if __name__ == '__main__':
    unittest.main()
