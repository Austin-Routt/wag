"""migrate_c5_exceptions.py (D173, D174): change 5's new exceptions are added to a released record's instances that
lack them, and nothing else changes. Cases X1 to X8, on made-up records of the three changed schemes.

usage: python3 -I test_migrate_c5_exceptions.py
"""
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
spec = importlib.util.spec_from_file_location('migrate_c5_exceptions', HERE / 'migrate_c5_exceptions.py')
mig = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mig)

import yaml  # noqa: E402

with open(mig.WALTON_PATH, encoding='utf-8') as fh:
    WALTON = yaml.safe_load(fh)
SCHEMES = {s['id']: s for s in WALTON['argument_schemes']}
LEX = {'tax_meat': 'governments put a tax on meat', 'dearer_food': 'food costing more', 'cleaner_air': 'cleaner air',
       'cycle_lanes': 'cities build cycle lanes', 'safe_streets': 'safer streets'}


def premise(role, f, note=None):
    p = {'en': 'the words of ' + f, 'formula': f, 'role': role, 'status': 'explicit' if role == 'premise' else 'supplied'}
    if note:
        p['note'] = note
    return p


def inst(iid, wid, bindings, premises, conclusion, primary=True):
    return {'bindings': bindings, 'conclusion': {'en': 'the conclusion of ' + iid, 'formula': conclusion}, 'id': iid,
            'premises': premises, 'primary': primary, 'scheme': {'fit': 'reconstructed', 'walton_id': wid}}


def record(cid, *instances, **more):
    return dict({'kialo_claim_id': cid, 'instances': list(instances), 'literal': ['the words of ' + cid],
                 'notes': {'candidate_pattern': None, 'text': 'a note'}}, **more)


def negative(cid='x.2'):
    """Negative consequences as released before change 5: its three old exceptions, not net_benefit."""
    return record(cid, inst(cid + '#1', 'negative_consequences', {'A': 'tax_meat', 'G': 'dearer_food'},
                            [premise('premise', 'brings_about(tax_meat,dearer_food)'), premise('premise', 'bad(dearer_food)'),
                             premise('exception', 'good_outweighs(tax_meat,dearer_food)', 'a slot'),
                             premise('exception', 'too_slight(tax_meat,dearer_food)', 'a slot'),
                             premise('exception', 'harm_discounted_by_bearer(tax_meat,dearer_food)', 'a slot')],
                            '¬should_be_performed(tax_meat)'))


def positive(cid='x.3', a='cycle_lanes', g='safe_streets'):
    return record(cid, inst(cid + '#1', 'positive_consequences', {'A': a, 'G': g},
                            [premise('premise', 'brings_about(%s,%s)' % (a, g)), premise('premise', 'good(%s)' % g),
                             premise('exception', 'bad_outweighs(%s,%s)' % (a, g)),
                             premise('exception', 'too_slight(%s,%s)' % (a, g)),
                             premise('exception', 'gain_discounted_by_bearer(%s,%s)' % (a, g))],
                            'should_be_performed(%s)' % a))


def doc(*records):
    return {'annotator': 'released', 'case': 'x', 'format': 'wag-annotation/2', 'items': list(records)}


def run(d, lex=LEX):
    return mig.migrate(d, SCHEMES, WALTON, lex)


class Migrate(unittest.TestCase):
    def test_x1_a_missing_exception_is_added_in_the_records_form(self):
        before = doc(negative())
        after, added = run(before)
        ps = after['items'][0]['instances'][0]['premises']
        self.assertEqual(ps[:5], before['items'][0]['instances'][0]['premises'])
        self.assertEqual(ps[5], {'en': "All told, the benefits of the action 'governments put a tax on meat' outweigh its costs.",
                                 'formula': 'net_benefit(tax_meat)', 'note': mig.NOTE, 'role': 'exception', 'status': 'supplied'})
        self.assertEqual(added, [{'claim': 'x.2', 'instance': 'x.2#1', 'walton_id': 'negative_consequences',
                                  'added': ['net_benefit(tax_meat)']}])
        self.assertIsNone(mig.check(before, after, added, SCHEMES, WALTON, LEX))
        self.assertEqual(run(after)[1], [])  # a second run adds nothing

    def test_x2_positive_consequences_takes_both_in_walton_order(self):
        after, added = run(doc(positive()))
        self.assertEqual(added[0]['added'], ['better_alternative(cycle_lanes,safe_streets)', 'net_cost(cycle_lanes)'])
        self.assertEqual(after['items'][0]['instances'][0]['premises'][5]['en'],
                         "A course that could be taken in place of 'cities build cycle lanes' would bring about "
                         "'safer streets' as fully, at less cost or more easily.")

    def test_x3_end_and_means_takes_end_too_slight(self):
        r = record('x.4', inst('x.4#1', 'end_and_means_1', {'X': 'cycle_lanes', 'Y': 'safe_streets'},
                               [premise('premise', 'means_to_end(cycle_lanes,safe_streets)'),
                                premise('premise', 'good(safe_streets)'),
                                premise('exception', 'means_bad_outweighs(cycle_lanes,safe_streets)')], 'good(cycle_lanes)'))
        self.assertEqual(run(doc(r))[1][0]['added'], ['end_too_slight(cycle_lanes,safe_streets)'])

    def test_x4_a_records_proposed_atom_gives_the_english(self):
        r = positive('x.5', 'cycle_lanes', 'fewer_crashes')
        with self.assertRaisesRegex(SystemExit, 'no English'):
            run(doc(r))
        r['proposed_atoms'] = {'fewer_crashes': 'fewer crashes'}
        after, _ = run(doc(r))
        self.assertIn("'fewer crashes'", after['items'][0]['instances'][0]['premises'][5]['en'])

    def test_x5_other_differences_stop_the_run(self):
        extra = negative()
        extra['instances'][0]['premises'].append(premise('premise', 'costly(tax_meat)'))
        with self.assertRaisesRegex(SystemExit, 'does not give'):
            run(doc(extra))
        lacking = negative()
        del lacking['instances'][0]['premises'][1]  # bad(dearer_food), a premise
        with self.assertRaisesRegex(SystemExit, 'lacks the premise'):
            run(doc(lacking))
        rebound = negative()
        rebound['instances'][0]['bindings'] = {'A': 'tax_meat'}
        with self.assertRaisesRegex(SystemExit, 'binds'):
            run(doc(rebound))

    def test_x6_other_none_and_fragments_are_left_alone(self):
        frag = negative('x.6')
        frag['instances'][0]['bindings']['G'] = {'unstated': 'the claim names no consequence'}
        frag['instances'][0]['scheme']['fit'] = 'fragment'
        frag['instances'][0]['premises'] = [premise('premise', 'brings_about(tax_meat,G)')]
        other = record('x.7', inst('x.7#1', 'other', {}, [premise('premise', 'free text')], 'p'))
        none = record('x.8', inst('x.8#1', 'none', {}, [], 'q'))
        before = doc(frag, other, none)
        after, added = run(before)
        self.assertEqual((after, added), (before, []))

    def test_x7_the_check_refuses_a_changed_record(self):
        before = doc(negative(), positive())
        after, added = run(before)
        bad = copy.deepcopy(after)
        bad['items'][1]['literal'] = ['other words']
        self.assertIn('not the input', mig.check(before, bad, added, SCHEMES, WALTON, LEX))
        bad = copy.deepcopy(after)
        bad['items'].reverse()
        self.assertIn('order', mig.check(before, bad, added, SCHEMES, WALTON, LEX))

    def test_x8_the_command_keeps_the_files_form_and_reports(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            src, lex, out, rep = td / 'released.json', td / 'lexicon.json', td / 'out.json', td / 'report.json'
            before = doc(negative(), positive())
            src.write_text(json.dumps(before, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
            lex.write_text(json.dumps(LEX), encoding='utf-8')
            p = subprocess.run([sys.executable, '-I', str(HERE / 'migrate_c5_exceptions.py'), str(src), '--lexicon', str(lex),
                                '--out', str(out), '--report', str(rep)], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            text = out.read_text(encoding='utf-8')
            self.assertTrue(text.endswith('}\n') and text == json.dumps(json.loads(text), ensure_ascii=False, indent=1) + '\n')
            r = json.loads(rep.read_text(encoding='utf-8'))
            self.assertEqual((r['format'], r['claims'], r['instances'], r['added']), (mig.FORMAT, 2, 2, 3))
            self.assertEqual(r['by_predicate'], {'better_alternative': 1, 'net_benefit': 1, 'net_cost': 1})
            self.assertEqual(r['released_sha256'], mig.sha(str(src)))
            # Its own output, migrated again, is written unchanged.
            again = subprocess.run([sys.executable, '-I', str(HERE / 'migrate_c5_exceptions.py'), str(out), '--lexicon', str(lex),
                                    '--out', str(td / 'again.json')], capture_output=True, text=True)
            self.assertEqual(again.returncode, 0, again.stderr)
            self.assertEqual((td / 'again.json').read_text(encoding='utf-8'), text)


if __name__ == '__main__':
    unittest.main()
