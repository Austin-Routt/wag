"""Regression cases for hash-bound, complete-record replay fidelity (no server needed)."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('fidelity', HERE / 'fidelity.py')
fidelity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fidelity)


def instance(iid, conclusion, premises=(), primary=False):
    return {'id': iid, 'primary': primary, 'scheme': {'walton_id': 'other', 'wag_id': None},
            'conclusion': {'formula': conclusion},
            'premises': [{'role': 'premise', 'formula': p} for p in premises]}


def records(*secondaries):
    return {'items': [{'kialo_claim_id': 'x.2', 'target': {'actual': {'claim': 'x.1'}},
                       'instances': [instance('x.2#1', 'good(library)', ['quiet(library)'], True), *secondaries]}]}


def replay(*secondary):
    return {'annotation_sha256': 'a' * 64, 'claim': 'good(library)',
            'moves': [{'claim': 'x.2', 'integration': 'as_intended', 'secondary': list(secondary)}]}


def played(iid):
    return {'instance': iid, 'played': True, 'integration': 'as_intended', 'how': 'new', 'premise': None}


class Fidelity(unittest.TestCase):
    def test_quoted_spaces_and_escaped_quotes_do_not_create_false_formula_links(self):
        recs = records(instance('x.2#2', 'says("a b")'))
        recs['items'][0]['instances'][0]['premises'][0]['formula'] = 'says("ab")'
        self.assertEqual(fidelity.chain(recs['items'][0])['without_path_to_primary'], ['x.2#2'])
        self.assertEqual(fidelity.formula(' says ( "a \\" b" , `raw text` ) '), 'says("a \\" b",`raw text`)')
        self.assertNotEqual(fidelity.formula('p(a b)'), fidelity.formula('p(ab)'))

    def test_malformed_formulas_and_instance_shapes_fail_clearly(self):
        for value in ['p("unfinished)', 'p(a', 'p([a))', 7]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                fidelity.formula(value)
        recs = records()
        recs['items'][0]['instances'].append('not an instance')
        with self.assertRaisesRegex(ValueError, 'instances are not a list of objects'):
            fidelity.audit(replay(), recs, 'a' * 64)
        recs = records()
        recs['items'][0]['instances'][0]['premises'] = ['not a premise']
        with self.assertRaisesRegex(ValueError, 'premises are not a list of objects'):
            fidelity.audit(replay(), recs, 'a' * 64)
        rep = replay()
        rep['moves'][0]['secondary'] = {'instance': 'x.2#2'}
        with self.assertRaisesRegex(ValueError, 'secondary rows.*not a list'):
            fidelity.audit(rep)
        recs = records()
        recs['items'][0]['target'] = 'not a target'
        with self.assertRaisesRegex(ValueError, 'target is not an object'):
            fidelity.audit(replay(), recs, 'a' * 64)

    def test_disconnected_same_scheme_stage_is_not_complete_connected_execution(self):
        # Real failure shape: event occurrence is not object class membership.
        recs = records(instance('x.2#2', 'will_occur(quiet_library)'))
        out = fidelity.audit(replay(played('x.2#2')), recs, 'a' * 64)
        self.assertEqual(out['primary_moves_as_intended']['numerator'], 1)
        self.assertEqual(out['complete_record_execution']['numerator'], 1)
        self.assertEqual(out['connected_complete_record_execution']['numerator'], 0)
        self.assertEqual(out['records'][0]['without_path_to_primary'], ['x.2#2'])

    def test_expected_not_attempted_secondary_is_in_denominator(self):
        recs = records(instance('x.2#2', 'quiet(library)'))
        out = fidelity.audit(replay(), recs, 'a' * 64)
        self.assertEqual(out['secondary_rows_as_intended']['denominator'], 0)
        self.assertEqual(out['expected_secondary_as_intended']['denominator'], 1)
        self.assertEqual(out['complete_record_execution']['numerator'], 0)
        self.assertEqual(out['records'][0]['missing_secondary_rows'], ['x.2#2'])

    def test_chain_connectivity_is_independent_of_instance_play_order(self):
        recs = records(instance('x.2#2', 'no_events(library)'),
                       instance('x.2#3', 'quiet(library)', ['no_events(library)']))
        out = fidelity.audit(replay(played('x.2#2'), played('x.2#3')), recs, 'a' * 64)
        self.assertEqual(out['connected_complete_record_execution']['numerator'], 1)

    def test_cycle_without_route_to_primary_is_not_support(self):
        recs = records(instance('x.2#2', 'a', ['b']), instance('x.2#3', 'b', ['a']))
        self.assertEqual(fidelity.chain(recs['items'][0])['without_path_to_primary'], ['x.2#2', 'x.2#3'])

    def test_discussion_instance_does_not_become_claims_own_support(self):
        recs = records(instance('x.2#2', 'a'), dict(instance('x.2#3', 'quiet(library)', ['a']), by='the discussion'))
        out = fidelity.chain(recs['items'][0])
        self.assertEqual(out['secondary'], ['x.2#2'])
        self.assertEqual(out['without_path_to_primary'], ['x.2#2'])

    def test_stale_replay_and_duplicate_claims_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'SHA|sha256'):
            fidelity.audit(replay(), records(), 'b' * 64)
        rep = replay()
        rep['moves'] *= 2
        with self.assertRaisesRegex(ValueError, 'repeats'):
            fidelity.audit(rep)

    def test_misleading_aggregate_is_refused(self):
        rep = replay()
        rep['integration'] = {'as_intended': 2}
        with self.assertRaisesRegex(ValueError, 'totals disagree'):
            fidelity.audit(rep)

    def test_empty_denominator_is_null_not_perfect(self):
        out = fidelity.audit({'moves': []})
        self.assertIsNone(out['primary_moves_as_intended']['rate'])

    def test_own_scheme_command_refuses_stale_replay_before_writing(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / 'records.json').write_text(json.dumps(records()))
            (p / 'replay.json').write_text(json.dumps(replay()))
            result = subprocess.run([sys.executable, '-I', str(HERE / 'own_scheme.py'), str(p / 'records.json'),
                                     '--replay', str(p / 'replay.json'), '--out', str(p / 'report.json')],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn('annotation_sha256 does not match', result.stderr)
            self.assertFalse((p / 'report.json').exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
