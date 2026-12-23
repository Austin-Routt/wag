"""The side that makes a claim's move is composed along its target chain to the thesis (D073, the owner's decision of
22 November 2026): cases D1-D13. Before (until 23 December 2026), the side was the claim's stance on its immediate
target, so a reply to Con's argument was moved by Con and a backing of it by Pro (13292.25 and 13292.33 by Con,
13292.180 and 13292.36 by Pro), and an amendment was moved by its Kialo relation, also its stance on its parent. The
decision: "the moving side is composed along the target chain to the thesis; ambiguous, multi-parent and cyclic cases
are flagged, not guessed". D1-D10 read compose_sides on made-up discussions; D11-D13 replay one through a capturing
transport, as test_to_wag_order.py does, which records who made each move. test_to_wag_handler.py replays the gold
through WAG's own handler (H5: the claims D073 names).

usage: python3 -I test_to_wag_sides.py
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
CONTRARY = {'good': {'bad'}, 'bad': {'good'}}


def inst(iid, formula, primary=False, by=None, premises=()):
    x = {'id': iid, 'primary': primary, 'scheme': {'walton_id': 'other', 'fit': 'reconstructed'}, 'bindings': {},
         'premises': [{'role': 'premise', 'formula': p} for p in premises],
         'conclusion': {'formula': formula, 'en': 'text'}}
    if by:
        x['by'] = by
    return x


def rec(cid, target, polarity, instance=None, kind=None, further=None, extra=(), conclusion=None):
    """A claim's record, for or against the instance of its target it names (its target's first, by default)."""
    r = {'kialo_claim_id': cid, 'literal': ['text of ' + cid],
         'instances': [inst(cid + '#1', conclusion or 'c_' + cid.replace('.', '_'), primary=True)] + list(extra),
         'role': {'kind': kind or ('independent_pro' if polarity == 'for' else 'independent_con'),
                  'polarity': polarity, 'cq': None},
         'target': {'actual': {'claim': target, 'instance': instance if instance is not None else target + '#1',
                               'part': 'conclusion', 'formula': None}}}
    if further:
        r['target']['other_kialo_parents'] = further
    return r


THESIS = {'kialo_claim_id': 'x.1', 'literal': ['The ferry should run at night.'],
          'instances': [inst('x.1#1', CLAIM, primary=True)]}


def placed(*rows):
    """The items' claims: (id, (parent, relation), ...), the thesis first."""
    return [{'kialo_claim_id': 'x.1', 'kialo_parents': []}] + [
        {'kialo_claim_id': cid, 'kialo_parents': [{'claim_id': p, 'relation': r} for p, r in ps]} for cid, *ps in rows]


def sides(records, items, thesis=THESIS):
    return replay.compose_sides({r['kialo_claim_id']: r for r in [thesis] + records}, items, 'x.1', CONTRARY)


# Con's argument against the thesis, replies to it, and replies to those.
CHAIN = [rec('x.2', 'x.1', 'against'), rec('x.3', 'x.2', 'against'), rec('x.4', 'x.2', 'for'),
         rec('x.5', 'x.4', 'against'), rec('x.6', 'x.3', 'for')]
CHAIN_ITEMS = placed(('x.2', ('x.1', 'con')), ('x.3', ('x.2', 'con')), ('x.4', ('x.2', 'pro')),
                     ('x.5', ('x.4', 'con')), ('x.6', ('x.3', 'pro')))


class ComposedSides(unittest.TestCase):
    maxDiff = None

    def test_d1_the_side_is_composed_along_the_target_chain(self):
        got = sides(CHAIN, CHAIN_ITEMS)
        # Before: each by its stance on its immediate target (x.3 and x.5 by Con, x.4 and x.6 by Pro).
        self.assertEqual({c: got[c]['side'] for c in ('x.2', 'x.3', 'x.4', 'x.5', 'x.6')},
                         {'x.2': 'con', 'x.3': 'pro', 'x.4': 'con', 'x.5': 'pro', 'x.6': 'pro'})
        self.assertTrue(all(not got[c]['flags'] for c in got))

    def test_d2_an_instance_by_the_discussion_is_the_side_its_direction_gives(self):
        # The thesis's argument by the discussion for its statement is Pro's; one at Con's x.2 that argues against
        # x.2's statement (its negation) is Pro's too (play_discussion plays it by the other side).
        thesis = copy.deepcopy(THESIS)
        thesis['instances'].append(inst('x.1#2', CLAIM, by='the discussion'))
        x2 = rec('x.2', 'x.1', 'against', extra=[inst('x.2#2', '¬c_x_2', by='the discussion')])
        records = [x2, rec('x.7', 'x.1', 'against', instance='x.1#2'), rec('x.8', 'x.2', 'for', instance='x.2#2'),
                   rec('x.9', 'x.2', 'against', instance='x.2#2')]
        got = sides(records, placed(('x.2', ('x.1', 'con')), ('x.7', ('x.1', 'con')), ('x.8', ('x.2', 'con')),
                                    ('x.9', ('x.2', 'pro'))), thesis)
        self.assertEqual({c: got[c]['side'] for c in ('x.7', 'x.8', 'x.9')}, {'x.7': 'con', 'x.8': 'pro', 'x.9': 'con'})
        # A contrary of the statement, as R20 reads one, is against it too.
        x2c = rec('x.2', 'x.1', 'against', conclusion='good(night_runs)',
                  extra=[inst('x.2#2', 'bad(night_runs)', by='the discussion')])
        got = sides([x2c, rec('x.8', 'x.2', 'for', instance='x.2#2')],
                    placed(('x.2', ('x.1', 'con')), ('x.8', ('x.2', 'con'))))
        self.assertEqual(got['x.8']['side'], 'pro')
        # One that concludes neither the statement, its negation nor a contrary is no one's (R20): no side.
        x2n = rec('x.2', 'x.1', 'against', extra=[inst('x.2#2', 'unrelated', by='the discussion')])
        got = sides([x2n, rec('x.8', 'x.2', 'for', instance='x.2#2')],
                    placed(('x.2', ('x.1', 'con')), ('x.8', ('x.2', 'con'))))
        self.assertIsNone(got['x.8']['side'])
        self.assertIn('R20', got['x.8']['why'])

    def test_d3_a_stage_is_its_claims_sides(self):
        x2 = rec('x.2', 'x.1', 'against', extra=[inst('x.2#2', 'c_stage')])
        got = sides([x2, rec('x.3', 'x.2', 'against', instance='x.2#2')],
                    placed(('x.2', ('x.1', 'con')), ('x.3', ('x.2', 'con'))))
        self.assertEqual(got['x.3']['side'], 'pro')

    def test_d4_an_amendment_is_composed_by_its_polarity(self):
        # A mitigation of Con's harm argument, at its conclusion: against it (the stance the discussion gives it), so
        # Pro's. Before, its Kialo relation (con) was taken as its side.
        records = CHAIN[:1] + [rec('x.7', 'x.2', 'against', kind='action_amendment')]
        got = sides(records, placed(('x.2', ('x.1', 'con')), ('x.7', ('x.2', 'con'))))
        self.assertEqual(got['x.7']['side'], 'pro')

    def test_d5_a_held_claim_has_its_placements_side_and_is_flagged(self):
        # x.4 has no record (held back): its placement under Con's x.2, pro, makes it Con's; x.5 against it is Pro's,
        # and x.7, a reply to x.5, is flagged too.
        records = [CHAIN[0], rec('x.5', 'x.4', 'against'), rec('x.7', 'x.5', 'against')]
        items = placed(('x.2', ('x.1', 'con')), ('x.4', ('x.2', 'pro')), ('x.5', ('x.4', 'con')),
                       ('x.7', ('x.5', 'con')))
        got = sides(records, items)
        self.assertEqual((got['x.4']['side'], got['x.5']['side'], got['x.7']['side']), ('con', 'pro', 'con'))
        self.assertEqual((got['x.5']['flags'], got['x.7']['flags']), ({'held': ['x.4']}, {'held': ['x.4']}))
        # Placed in two places that imply different sides, it has none, and nor has a reply to it: not guessed.
        items = placed(('x.2', ('x.1', 'con')), ('x.4', ('x.2', 'pro'), ('x.1', 'pro')), ('x.5', ('x.4', 'con')),
                       ('x.7', ('x.5', 'con')))
        got = sides(records, items)
        self.assertEqual((got['x.5']['side'], got['x.7']['side']), (None, None))
        self.assertIn('imply different sides', got['x.7']['why'])

    def test_d6_further_placements_are_listed_and_a_disagreement_flagged(self):
        agree = rec('x.7', 'x.2', 'against', further=[{'claim_id': 'x.3', 'relation': 'pro', 'role': 'independent_pro',
                                                      'cq': None, 'polarity': 'for', 'part': 'conclusion',
                                                      'instance': 'x.3#1', 'formula': None}])
        disagree = rec('x.8', 'x.2', 'against', further=[{'claim_id': 'x.4', 'relation': 'pro', 'role': 'independent_pro',
                                                         'cq': None, 'polarity': 'for', 'part': 'conclusion',
                                                         'instance': 'x.4#1', 'formula': None}])
        items = CHAIN_ITEMS + [{'kialo_claim_id': 'x.7', 'kialo_parents': [{'claim_id': 'x.2', 'relation': 'con'},
                                                                          {'claim_id': 'x.3', 'relation': 'pro'}]},
                               {'kialo_claim_id': 'x.8', 'kialo_parents': [{'claim_id': 'x.2', 'relation': 'con'},
                                                                          {'claim_id': 'x.4', 'relation': 'pro'},
                                                                          {'claim_id': 'x.6', 'relation': 'con'}]}]
        got = sides(CHAIN + [agree, disagree], items)
        self.assertEqual(got['x.7'], {'side': 'pro', 'why': None,
                                      'flags': {'multi_parent': [{'claim': 'x.3', 'implies': 'pro'}]}})
        # The move at its actual target keeps the side that target implies; the placement that implies the other is
        # named; a further parent its record does not describe is read from its Kialo relation.
        self.assertEqual(got['x.8'], {'side': 'pro', 'why': None, 'flags': {
            'multi_parent': [{'claim': 'x.4', 'implies': 'con'}, {'claim': 'x.6', 'implies': 'con', 'from': 'kialo'}],
            'placements_disagree': ['x.4', 'x.6']}})

    def test_d7_a_cycle_has_no_side_and_is_flagged(self):
        records = [rec('x.7', 'x.8', 'for'), rec('x.8', 'x.7', 'against'), rec('x.9', 'x.7', 'against')]
        got = sides(records, placed(('x.7', ('x.1', 'pro')), ('x.8', ('x.1', 'con')), ('x.9', ('x.7', 'con'))))
        for c in ('x.7', 'x.8', 'x.9'):
            self.assertIsNone(got[c]['side'], c)
            self.assertEqual(got[c]['flags'], {'cycle': ['x.7', 'x.8', 'x.7']}, c)
            self.assertIn('its target chain is a cycle: x.7 → x.8 → x.7', got[c]['why'], c)

    def test_d8_a_target_that_is_no_claim_of_the_discussion_takes_the_claims_placement(self):
        got = sides([CHAIN[0], rec('x.7', 'x.99', 'against')], placed(('x.2', ('x.1', 'con')), ('x.7', ('x.2', 'con'))))
        self.assertEqual((got['x.7']['side'], got['x.7']['flags']), ('pro', {'placed': ['x.7']}))
        no_target = rec('x.7', 'x.2', 'for')
        no_target['target'] = {'actual': None}
        got = sides([CHAIN[0], no_target], placed(('x.2', ('x.1', 'con')), ('x.7', ('x.2', 'pro'))))
        self.assertEqual((got['x.7']['side'], got['x.7']['flags']), ('con', {'placed': ['x.7']}))
        # Unplaced as well: no side.
        got = sides([rec('x.7', 'x.99', 'against')], placed())
        self.assertIsNone(got['x.7']['side'])
        self.assertIn('no placement', got['x.7']['why'])

    def test_d9_an_unresolved_instance_has_its_claims_side_only_where_all_its_instances_have_one(self):
        x2 = rec('x.2', 'x.1', 'against', extra=[inst('x.2#2', 'c_stage')])
        got = sides([x2, rec('x.7', 'x.2', 'against', instance={'unresolved': 'which stage'})],
                    placed(('x.2', ('x.1', 'con')), ('x.7', ('x.2', 'con'))))
        self.assertEqual(got['x.7']['side'], 'pro')
        thesis = copy.deepcopy(THESIS)
        thesis['instances'].append(inst('x.1#2', '¬' + CLAIM, by='the discussion'))
        got = sides([rec('x.7', 'x.1', 'against', instance={'unresolved': 'which'})], placed(('x.7', ('x.1', 'con'))),
                    thesis)
        self.assertIsNone(got['x.7']['side'])
        self.assertIn('not all one side', got['x.7']['why'])

    def test_d10_a_record_with_no_stance_has_no_side(self):
        r = rec('x.7', 'x.1', 'for', kind='clarification')
        r['role']['polarity'] = None
        got = sides([r], [{'kialo_claim_id': 'x.1', 'kialo_parents': []}, {'kialo_claim_id': 'x.7', 'kialo_parents': []}])
        self.assertIsNone(got['x.7']['side'])
        self.assertIn('no polarity', got['x.7']['why'])


class ReplayedSides(unittest.TestCase):
    maxDiff = None

    def replay(self, records, items_doc, moves_at=None):
        """to_wag.py through a capturing transport that accepts every move: the report, and each move's (claim, side,
        type) in order. moves_at: the options the game lists at an argument (each a MoveOption dict)."""
        state = {'id': 'test', 'active': 'Pro', 'arguments': {}, 'statements': {CLAIM: {'label': 'in'}}}
        made = []

        def transport(base, path, body=None):
            if path == '/api/meta':
                return {'schemes': [{'id': 'AS:other', 'carneades_id': 'other', 'optional': True}]}
            if path.endswith('/export'):
                return {'data_sha256': 'capturing-transport-only'}
            if path.endswith('/move'):
                act = body['action']
                mover = state['active']
                state['active'] = 'Con' if mover == 'Pro' else 'Pro'
                if act['type'] == 'abstain':
                    return {'result': {'accepted': True}}
                made.append((body['why'].split(':')[0].replace('Kialo ', ''), mover, act['type']))
                if act['type'] == 'question':
                    return {'result': {'accepted': True}}
                aid = 'a' + str(len(state['arguments']) + 1)
                tgt = act.get('target_stmt_id')
                conc = ('¬' if act['type'] == 'attack' else '') + tgt if tgt else act.get('text', 'new')
                state['arguments'][aid] = {'conclusion': conc}
                return {'result': {'accepted': True, 'arg_ids': [aid]}}
            if '/moves?' in path:
                return (moves_at or {}).get(path.rsplit('target=', 1)[1], [])
            return copy.deepcopy(state)

        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / 'annotations.json').write_text(json.dumps({'items': [THESIS] + records}))
            (p / 'items.json').write_text(json.dumps(items_doc))
            (p / 'case.json').write_text('{}')
            argv = ['to_wag.py', str(p / 'annotations.json'), str(p / 'items.json'), 'http://capture',
                    '--report', str(p / 'report.json')]
            replay.WALTON_TO_WAG.clear()
            with mock.patch.object(replay, 'call', transport), mock.patch.object(sys, 'argv', argv), \
                    contextlib.redirect_stdout(io.StringIO()):
                replay.main()
            return json.loads((p / 'report.json').read_text()), made

    @staticmethod
    def items(rows):
        return {'discussion': {'id': 'x', 'title': 'Ferry', 'thesis_claim_id': 'x.1'},
                'items': [dict(it, text='text') for it in rows]}

    def test_d11_each_move_is_made_by_its_composed_side(self):
        report, made = self.replay(CHAIN, self.items(CHAIN_ITEMS))
        movers = {c: who for c, who, _ in made}
        self.assertEqual(movers, {'x.2': 'Con', 'x.3': 'Pro', 'x.4': 'Con', 'x.5': 'Pro', 'x.6': 'Pro'})
        self.assertEqual({m['claim']: m['side'] for m in report['moves']},
                         {'x.2': 'con', 'x.3': 'pro', 'x.4': 'con', 'x.5': 'pro', 'x.6': 'pro'})
        self.assertEqual(report['sides'], {'pro': 3, 'con': 2, 'none': 0, 'held': 0, 'placed': 0, 'multi_parent': 0,
                                           'placements_disagree': 0, 'cycle': 0})

    def test_d12_a_bare_denial_is_a_challenge_by_its_stance_asked_by_its_composed_side(self):
        # A bare denial of a premise of Con's argument, coded as the answer to the question the game asks alone there
        # (D147): played as that challenge, since it argues against its target; asked by Pro, whose side its chain
        # gives. Before, the route read "against" from the side, and Con asked it of its own argument.
        premise = 'brings_about(run_ferry_at_night,noise)'
        x2 = rec('x.2', 'x.1', 'against', extra=())
        x2['instances'][0]['premises'] = [{'role': 'premise', 'formula': premise}]
        denial = rec('x.3', 'x.2', 'against', kind='cq_answer')
        denial['role']['cq'] = 'CQ:likelihood'
        denial['instances'][0]['scheme'] = {'walton_id': 'none', 'fit': 'none'}
        denial['instances'][0]['conclusion']['formula'] = '¬' + premise
        denial['target']['actual'].update(part='premise', formula=premise)
        report, made = self.replay([x2, denial],
                                   self.items(placed(('x.2', ('x.1', 'con')), ('x.3', ('x.2', 'con')))),
                                   moves_at={'a1': [{'locus': 'premise', 'stmt': premise, 'question': True,
                                                     'cq': 'CQ:likelihood'}]})
        row = next(m for m in report['moves'] if m['claim'] == 'x.3')
        self.assertEqual((row['played'], row['integration'], row['side']), ('challenge', 'as_intended', 'pro'))
        self.assertIn(('x.3', 'Pro', 'question'), made)

    def test_d13_a_claim_on_a_cycle_is_not_played_and_says_why(self):
        records = [rec('x.7', 'x.8', 'for'), rec('x.8', 'x.7', 'against')]
        report, made = self.replay(records, self.items(placed(('x.7', ('x.1', 'pro')), ('x.8', ('x.1', 'con')))))
        self.assertEqual(made, [])
        for m in report['moves']:
            self.assertEqual(m['integration'], 'not_played', m['claim'])
            self.assertTrue(m['played'].startswith('no: no side: its target '), m['played'])
            self.assertIn('cycle: x.7 → x.8 → x.7', m['played'])
            self.assertEqual(m['side_flags'], {'cycle': ['x.7', 'x.8', 'x.7']})
        self.assertEqual((report['sides']['none'], report['sides']['cycle'], report['not_played']), (2, 2, 2))


if __name__ == '__main__':
    unittest.main(verbosity=2)
