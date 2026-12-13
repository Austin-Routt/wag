"""migrate_d167.py (D167): an Other step that only restates a group as a value word is dropped, and the classification it
carried concludes the value word itself. Cases M1 to M6, on a made-up discussion of value.

usage: python3 -I test_migrate_d167.py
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
spec = importlib.util.spec_from_file_location('migrate_d167', HERE / 'migrate_d167.py')
mig = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mig)

CASE = {'format': 'wag-case/1', 'id': 'x', 'thesis': {'claim': 'x.1', 'kind': 'value', 'formula': 'reliable(wikipedia)'},
        'contraries': [['reliable', 'unreliable']]}


def inst(iid, walton, conclusion, premises, primary, bindings=None):
    return {'id': iid, 'primary': primary, 'bindings': bindings or {},
            'scheme': {'walton_id': walton, 'wag_id': None if walton == 'other' else 'AS:' + walton, 'fit': 'reconstructed'},
            'conclusion': {'formula': conclusion, 'en': 'the words of ' + iid},
            'premises': [{'role': 'premise', 'formula': f, 'status': 'explicit'} for f in premises]}


def bridged(cid, group, f, polarity):
    """A record that reaches the thesis through an Other step from instance(wikipedia,group) to group(wikipedia)."""
    return {'kialo_claim_id': cid, 'literal': ['the words of ' + cid], 'notes': {'text': 'a note', 'candidate_pattern': None},
            'role': {'kind': 'independent_pro' if polarity == 'for' else 'independent_con', 'polarity': polarity, 'cq': None},
            'target': {'actual': {'claim': 'x.1', 'instance': 'x.1#1', 'part': 'conclusion', 'formula': 'reliable(wikipedia)'}},
            'challenges': [{'cq': '14 CQ2', 'formula': 'subclass(%s,%s)' % (f, group), 'instance': cid + '#2', 'type': 'severity or value'}],
            'instances': [inst(cid + '#1', 'other', '%s(wikipedia)' % group, ['instance(wikipedia,%s)' % group], True),
                          inst(cid + '#2', 'verbal_classification', 'instance(wikipedia,%s)' % group,
                               ['instance(wikipedia,%s)' % f, 'subclass(%s,%s)' % (f, group)], False,
                               {'O': 'wikipedia', 'F': f, 'G': group})]}


def doc(*records):
    thesis = {'kialo_claim_id': 'x.1', 'literal': ['Wikipedia is reliable.'], 'role': {'kind': 'thesis'}, 'target': None,
              'instances': [inst('x.1#1', 'none', 'reliable(wikipedia)', [], True)]}
    return {'annotator': 'released', 'case': 'x', 'format': 'wag-annotation/2', 'items': [thesis, *records]}


class Migrate(unittest.TestCase):
    def test_m7_removed_ids_are_retired_and_existing_retirements_survive(self):
        r = bridged('x.2', 'reliable', 'source_tracing', 'for')
        r['retired'] = ['x.2#8']
        before = doc(r)
        after, migrations, _, _ = mig.migrate(before, mig.value_words(CASE))
        self.assertEqual(after['items'][1]['retired'], ['x.2#8', 'x.2#2'])
        self.assertEqual(mig.check(before, after, migrations, mig.value_words(CASE)), [])
        after['items'][1]['retired'].remove('x.2#2')
        self.assertTrue(any('retired ids' in p for p in mig.check(before, after, migrations, mig.value_words(CASE))))

    def test_m8_carrier_conclusion_references_keep_the_new_instances_formula(self):
        r = bridged('x.2', 'reliable', 'source_tracing', 'for')
        r['challenges'].append({'instance': 'x.2#2', 'formula': 'instance(wikipedia,reliable)', 'cq': None})
        reply = {'kialo_claim_id': 'x.3', 'instances': [],
                 'target': {'actual': {'claim': 'x.2', 'instance': 'x.2#2', 'part': 'conclusion',
                                       'formula': 'instance(wikipedia,reliable)'},
                            'other_kialo_parents': [{'claim_id': 'x.2', 'instance': 'x.2#2', 'part': 'conclusion',
                                                    'formula': 'instance(wikipedia,reliable)'}]}}
        before = doc(r, reply)
        after, migrations, _, dangling = mig.migrate(before, mig.value_words(CASE))
        self.assertEqual(dangling, [])
        for ref in [after['items'][1]['challenges'][-1], after['items'][2]['target']['actual'],
                    after['items'][2]['target']['other_kialo_parents'][0]]:
            self.assertEqual((ref['instance'], ref['formula']), ('x.2#1', 'reliable(wikipedia)'))
        self.assertEqual(mig.check(before, after, migrations, mig.value_words(CASE)), [])

    def test_m1_a_notational_step_is_dropped_and_its_classification_concludes_the_value_word(self):
        before = doc(bridged('x.2', 'reliable', 'source_tracing', 'for'), bridged('x.3', 'unreliable', 'open_editing', 'against'))
        reply = {'kialo_claim_id': 'x.4', 'literal': ['x.4'], 'role': {'kind': 'cq_answer', 'polarity': 'against', 'cq': '14 CQ2'},
                 'target': {'actual': {'claim': 'x.3', 'instance': 'x.3#2', 'part': 'premise', 'formula': 'subclass(open_editing,unreliable)'}},
                 'instances': [inst('x.4#1', 'other', '¬subclass(open_editing,unreliable)', ['edits_are_reviewed'], True)]}
        before['items'].append(reply)
        after, migrations, remapped, dangling = mig.migrate(before, mig.value_words(CASE))
        self.assertEqual([m['claim'] for m in migrations], ['x.2', 'x.3'])
        self.assertEqual((remapped, dangling), (3, []))  # the two challenges and x.4's target
        for cid, group in (('x.2', 'reliable'), ('x.3', 'unreliable')):
            rec = next(r for r in after['items'] if r['kialo_claim_id'] == cid)
            self.assertEqual(len(rec['instances']), 1)
            new = rec['instances'][0]
            self.assertEqual((new['id'], new['primary'], new['scheme']['walton_id'], new['conclusion']['formula']),
                             (cid + '#1', True, 'verbal_classification', '%s(wikipedia)' % group))
            self.assertEqual(new['conclusion']['en'], 'the words of %s#1' % cid)  # the step's words, the thesis's form
            self.assertEqual(rec['challenges'][0]['instance'], cid + '#1')
            self.assertEqual(rec['notes'], {'text': 'a note', 'candidate_pattern': None})
        self.assertEqual(after['items'][-1]['target']['actual']['instance'], 'x.3#1')
        self.assertEqual(mig.check(before, after, migrations, mig.value_words(CASE)), [])
        self.assertEqual(before['items'][1]['instances'][0]['scheme']['walton_id'], 'other')  # the input is left as it was

    def test_m2_a_step_that_is_more_than_notation_is_left(self):
        # An Other step from a group to another word (virtue to good), one from an implication (defeasible modus ponens's
        # shape), one into a word that is no value word, and one whose premise two instances conclude: none is notation
        # D167 drops.
        virtue = bridged('x.2', 'virtue', 'free_information', 'for')
        virtue['instances'][0]['conclusion']['formula'] = 'good(wikipedia)'
        implies = bridged('x.3', 'reliable', 'source_tracing', 'for')
        implies['instances'][0]['premises'].append({'role': 'premise', 'formula': 'implies(a,b)', 'status': 'supplied'})
        plain = bridged('x.4', 'popular', 'many_readers', 'for')
        twice = bridged('x.5', 'reliable', 'source_tracing', 'for')
        twice['instances'].append(dict(copy.deepcopy(twice['instances'][1]), id='x.5#3'))
        before = doc(virtue, implies, plain, twice)
        after, migrations, remapped, dangling = mig.migrate(before, mig.value_words(CASE))
        self.assertEqual((migrations, remapped, dangling, after), ([], 0, [], before))

    def test_m3_good_and_bad_are_value_words_whatever_the_case_declares(self):
        rec = bridged('x.2', 'good', 'free_information', 'for')
        after, migrations, _, _ = mig.migrate(doc(rec), mig.value_words({'contraries': []}))
        self.assertEqual([m['claim'] for m in migrations], ['x.2'])

    def test_m4_a_reference_to_the_dropped_premise_or_inference_stops_the_run(self):
        rec = bridged('x.2', 'reliable', 'source_tracing', 'for')
        for part, formula in (('premise', 'instance(wikipedia,reliable)'), ('inference', None)):
            reply = {'kialo_claim_id': 'x.3', 'literal': ['x.3'], 'role': {'kind': 'undercutter', 'polarity': 'against'},
                     'target': {'actual': {'claim': 'x.2', 'instance': 'x.2#1', 'part': part, 'formula': formula}},
                     'instances': [inst('x.3#1', 'other', 'x', ['y'], True)]}
            _, _, _, dangling = mig.migrate(doc(rec, reply), mig.value_words(CASE))
            self.assertEqual([(d['claim'], d['part']) for d in dangling], [('x.3', part)])

    def test_m5_a_second_run_migrates_nothing(self):
        once, m1, _, _ = mig.migrate(doc(bridged('x.2', 'reliable', 'source_tracing', 'for')), mig.value_words(CASE))
        twice, m2, r2, _ = mig.migrate(once, mig.value_words(CASE))
        self.assertEqual((len(m1), m2, r2, twice), (1, [], 0, once))

    def test_m6_the_command_writes_the_file_and_a_report_that_pins_its_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / 'released.json').write_text(json.dumps(doc(bridged('x.2', 'unreliable', 'open_editing', 'against'))))
            (p / 'case.json').write_text(json.dumps(CASE))
            r = subprocess.run([sys.executable, '-I', str(HERE / 'migrate_d167.py'), str(p / 'released.json'), str(p / 'case.json'),
                                '--out', str(p / 'out.json'), '--report', str(p / 'report.json')], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('1 record(s) migrated (x.2)', r.stdout)
            report = json.loads((p / 'report.json').read_text())
            self.assertEqual(report['format'], 'wag-migration-d167/1')
            self.assertEqual([m['claim'] for m in report['migrated']], ['x.2'])
            for k in ('released_sha256', 'case_sha256', 'out_sha256'):
                self.assertRegex(report[k], r'^[0-9a-f]{64}$')
            out = json.loads((p / 'out.json').read_text())
            self.assertEqual(out['items'][1]['instances'][0]['conclusion']['formula'], 'unreliable(wikipedia)')
            # Malformed contraries are refused with one line.
            (p / 'case.json').write_text(json.dumps(dict(CASE, contraries=[['reliable', 'reliable']])))
            r = subprocess.run([sys.executable, '-I', str(HERE / 'migrate_d167.py'), str(p / 'released.json'), str(p / 'case.json'),
                                '--out', str(p / 'out2.json')], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('not pairs of two different predicates', r.stderr)


if __name__ == '__main__':
    unittest.main()
