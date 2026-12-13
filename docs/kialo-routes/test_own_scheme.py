"""own_scheme.py (D168): a claim's own scheme read beside its first step. Cases O1 to O4.

usage: python3 -I test_own_scheme.py
"""
import importlib.util
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('own_scheme', Path(__file__).resolve().parent / 'own_scheme.py')
own = importlib.util.module_from_spec(spec)
spec.loader.exec_module(own)


def inst(iid, walton, primary, wag=None, by=None):
    i = {'id': iid, 'primary': primary, 'scheme': {'walton_id': walton, 'wag_id': wag}}
    if by:
        i['by'] = by
    return i


def rec(cid, *ins):
    return {'kialo_claim_id': cid, 'instances': list(ins)}


RECORDS = {'items': [
    rec('x.2', inst('x.2#1', 'other', True), inst('x.2#2', 'cause_to_effect', False, 'AS:cause_to_effect')),
    rec('x.3', inst('x.3#1', 'verbal_classification', True, 'AS:verbal_classification')),
    rec('x.4', inst('x.4#1', 'none', True)),
    rec('x.5', inst('x.5#1', 'other', True), inst('x.5#9', 'rule', False, None, by='the discussion')),
]}


class OwnScheme(unittest.TestCase):
    def test_o1_the_own_scheme_is_the_first_named_instance(self):
        r = own.report(RECORDS)
        self.assertEqual(r['first_step'], {'other': 2, 'named': 1, 'none': 1})
        self.assertEqual(r['own_scheme'], {'named': 2, 'none': 1, 'other': 1})  # the discussion's instance is not the claim's
        self.assertEqual(r['differ'], [{'claim': 'x.2', 'first_step': 'other', 'own_scheme': 'cause_to_effect'}])

    def test_o2_gold_is_read_both_ways(self):
        gold = {'items': [rec('x.2', inst('x.2#1', 'cause_to_effect', True)), rec('x.3', inst('x.3#1', 'expert_opinion', True)),
                          rec('x.4', inst('x.4#1', 'none', True))]}
        g = own.report(RECORDS, gold)['gold']
        self.assertEqual((g['claims'], g['first_step_agrees'], g['own_scheme_agrees'], g['own_only'], g['first_only']),
                         (3, 1, 2, ['x.2'], []))

    def test_o3_the_replay_says_whether_the_own_scheme_was_played_with_it(self):
        replay = {'moves': [
            {'claim': 'x.2', 'integration': 'as_intended', 'executed': {'scheme_id': 'AS:other'},
             'secondary': [{'instance': 'x.2#2', 'played': True, 'how': 'statement', 'wag_id': 'AS:cause_to_effect',
                            'integration': 'as_intended'}]},
            {'claim': 'x.3', 'integration': 'failed', 'executed': {'scheme_id': 'AS:other'}}]}
        r = own.report(RECORDS, replay=replay)['replay']
        self.assertEqual((r['own_scheme_in_the_game'], r['played_with_it_as_intended'], r['not_played_with_it']), (2, 1, ['x.3']))

    def test_o4_a_stage_played_with_other_is_not_its_own_scheme_played(self):
        replay = {'moves': [{'claim': 'x.2', 'integration': 'as_intended', 'executed': {'scheme_id': 'AS:other'},
                             'secondary': [{'instance': 'x.2#2', 'played': True, 'how': 'other', 'wag_id': 'AS:cause_to_effect',
                                            'integration': 'failed'}]}]}
        self.assertEqual(own.report(RECORDS, replay=replay)['replay']['played_with_it_as_intended'], 0)

    def test_o5_an_extended_scheme_is_in_the_game_as_the_replay_maps_it(self):
        # A record names the base game's schemes only (R16: wag_id null for verbal classification, an extended scheme);
        # the replay maps it (its row's intended wag_id), and the report reads that mapping.
        records = {'items': [rec('x.6', inst('x.6#1', 'verbal_classification', True))]}
        replay = {'moves': [{'claim': 'x.6', 'integration': 'as_intended', 'intended': {'wag_id': 'AS:verbal_classification'},
                             'executed': {'scheme_id': 'AS:verbal_classification'}}]}
        r = own.report(records, replay=replay)['replay']
        self.assertEqual((r['own_scheme_in_the_game'], r['played_with_it_as_intended']), (1, 1))
        self.assertEqual(own.report(records, replay={'moves': []})['replay']['own_scheme_in_the_game'], 0)


if __name__ == '__main__':
    unittest.main()
