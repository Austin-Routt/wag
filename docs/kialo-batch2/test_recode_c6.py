"""Tests of recode_c6.py, change 6's recode (its table, its copy mode on planted records, and the gold it recoded).

    python3 -I test_recode_c6.py

The planted records use made-up atoms and English: no debate's text is in them.
"""
import collections
import copy
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
SCRIPT = os.path.join(HERE, 'recode_c6.py')
spec = importlib.util.spec_from_file_location('recode_c6', SCRIPT)
rc6 = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True
spec.loader.exec_module(rc6)
with open(rc6.WALTON_PATH, encoding='utf-8') as fh:
    WALTON = yaml.safe_load(fh)
W = {s['id']: s for s in WALTON['argument_schemes']}
LEX = {'p_fact': 'the meter reads zero', 'q_fact': 'the line is down', 'club_rule': "the club's guest rule",
       'sign_guest_in': 'signing the guest in', 'case_a': 'the guest is a member of staff',
       'tax_x': 'the tax on x', 'x_is_costly': 'x costs a great deal', 'x_is_good': 'taxing x is justified',
       'staff_member': 'the night porter', 'lock_doors': 'locking the doors', 'case_0': 'the first late paper',
       'case_1': 'the second late paper', 'case_n': 'every late paper', 'zero_rule': 'the zero rule'}


def ins(iid, wid, bindings, premises, conclusion, primary=True, fit='reconstructed', alternatives=None):
    return {'id': iid, 'primary': primary,
            'scheme': {'walton_id': wid, 'compendium': None, 'wag_id': None, 'fit': fit, 'confidence': 0.5,
                       'alternatives': alternatives or []},
            'bindings': bindings,
            'premises': [{'role': r, 'formula': f, 'en': 'x', 'status': s} for r, f, s in premises],
            'conclusion': {'formula': conclusion, 'en': 'x'}}


def item(cid, instances, challenges=(), target=None):
    return {'kialo_claim_id': cid, 'instances': list(instances), 'challenges': list(challenges),
            'target': {'actual': target} if target else {}}


def record():
    """A planted record: one claim for each case of the table."""
    dmp = ins('x.1#1', 'defeasible_modus_ponens', {'A': 'p_fact', 'B': 'q_fact'},
              [('premise', 'implies(p_fact,q_fact)', 'explicit'), ('premise', 'p_fact', 'supplied')], 'q_fact')
    other = ins('x.1#2', 'other', {}, [('premise', 'implies(p_fact,q_fact)', 'supplied'),
                                       ('premise', 'implies(implies(p_fact,q_fact),x_is_good)', 'supplied')],
                'x_is_good', primary=False)
    est = ins('x.2#1', 'established_rule', {'R': 'club_rule', 'C': '¬should_be_performed(tax_x)'},
              [('premise', 'has_conclusion(club_rule,¬should_be_performed(tax_x))', 'explicit'),
               ('premise', 'applicable(club_rule)', 'explicit'), ('assumption', 'valid(club_rule)', 'supplied')],
              '¬should_be_performed(tax_x)')
    rule = ins('x.3#1', 'rule', {'E': 'x_is_good', 'A': 'x_is_costly', 'C': 'tax_x'},
               [('premise', 'evaluation(x_is_costly,x_is_good,tax_x)', 'explicit'),
                ('premise', 'case(x_is_costly)', 'explicit')], 'evaluation_justified(x_is_good,tax_x)')
    reg = ins('x.5#1', 'regulative_rule', {'A': 'staff_member', 'X': 'lock_doors'},
              [('premise', 'obligatory(lock_doors)', 'explicit'), ('premise', 'do_obligator', 'supplied'),
               ('exception', 'excuse', 'supplied')], 'must_do(staff_member,lock_doors)')
    slope = ins('x.6#1', 'precedent_slippery_slope', {'C0': 'case_0', 'C1': 'case_1', 'Cn': 'case_n', 'R': 'zero_rule'},
                [('premise', 'claimed_exception(case_0,zero_rule)', 'explicit'),
                 ('premise', 'sets_precedent(case_0,case_1,zero_rule)', 'explicit'),
                 ('premise', 'precedent_chain(case_1,case_n,zero_rule)', 'supplied'),
                 ('premise', 'intolerable_exception(case_n,zero_rule)', 'supplied')], '¬case_exception(case_0)')
    exc = ins('x.7#1', 'exceptional', {'A': 'case_0', 'X': 'case_a'},
              [('premise', 'rule_can_waived(case_a)', 'explicit'), ('premise', 'case_exception(case_0)', 'explicit'),
               ('assumption', 'case_exception(case_0)', 'supplied')], 'rule_waived(case_0)')
    alt = ins('x.8#1', 'other', {}, [('premise', 'p_fact', 'explicit')], 'q_fact',
              alternatives=[{'walton_id': 'rule', 'why_not': 'planted'}, {'walton_id': 'exceptional', 'why_not': 'kept'}])
    return {'format': 'wag-annotation/2', 'items': [
        item('x.1', [dmp, other], challenges=[{'instance': 'x.1#1', 'formula': 'implies(p_fact,q_fact)', 'cq': None,
                                              'type': 'planted', 'wag_cq': None, 'note': 'planted'}]),
        item('x.2', [est]),
        item('x.3', [rule], challenges=[{'instance': 'x.3#1', 'formula': 'evaluation(x_is_costly,x_is_good,tax_x)',
                                         'cq': None, 'type': 'planted', 'wag_cq': None, 'note': 'planted'}]),
        item('x.4', [ins('x.4#1', 'other', {}, [('premise', 'q_fact', 'explicit')], '¬implies(p_fact,q_fact)')],
             target={'claim': 'x.1', 'instance': 'x.1#1', 'part': 'premise', 'formula': 'implies(p_fact,q_fact)'}),
        item('x.5', [reg]), item('x.6', [slope]), item('x.7', [exc]), item('x.8', [alt]),
    ]}


def by_id(doc):
    return {i['id']: i for it in doc['items'] for i in it['instances']}


class Run:
    """recode_c6.py's copy mode on a planted record, in a temporary folder."""

    def __init__(self, doc, readings=None, raw=None):
        self.dir = tempfile.TemporaryDirectory()
        d = self.dir.name
        self.inp, self.out, self.rep = (os.path.join(d, n) for n in ('in.json', 'out.json', 'report.json'))
        self.lex = os.path.join(d, 'lexicon.json')
        with open(self.inp, 'w', encoding='utf-8') as fh:
            fh.write(raw if raw is not None else json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
        with open(self.lex, 'w', encoding='utf-8') as fh:
            json.dump(LEX, fh)
        cmd = [sys.executable, '-I', '-B', SCRIPT, self.inp, '--out', self.out, '--lexicon', self.lex,
               '--report', self.rep]
        if readings is not None:
            self.readings = os.path.join(d, 'readings.json')
            with open(self.readings, 'w', encoding='utf-8') as fh:
                json.dump(readings, fh)
            cmd += ['--readings', self.readings]
        self.p = subprocess.run(cmd, capture_output=True, text=True)

    def load(self, path):
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)


class Table(unittest.TestCase):
    def test_one_section_per_proposal_the_rule_familys_filled(self):
        self.assertEqual(list(rc6.MAPPING), ['D019-D020-D024-D026', 'D186', 'D188'])
        self.assertEqual(rc6.MAPPING['D186']['schemes'], {})
        self.assertEqual(rc6.MAPPING['D188']['schemes'], {})
        self.assertEqual(sorted(rc6.MAPPING['D019-D020-D024-D026']['schemes']),
                         ['defeasible_modus_ponens', 'established_rule', 'exceptional', 'precedent_slippery_slope',
                          'regulative_rule', 'rule'])

    def test_the_mapping_gives_walton_ymls_present_formulas(self):
        # Each mapped scheme's change-5 form, mapped, is walton.yml's present one (its forms', for rule), and walton.yml
        # no longer has its change-5 form; exceptional and rule say why they need a reading.
        def mapped(before, spec, variables):
            out = {k: list(before.get(k) or []) for k in ('premises', 'assumptions', 'exceptions', 'conclusions')}
            for role, old, new in spec.get('rename') or []:
                key = role + 's'
                out[key] = [new if f == old else f for f in out[key]]
            if spec.get('conclusion'):
                old, new = spec['conclusion']
                out['conclusions'] = [new if f == old else f for f in out['conclusions']]
            for role, f in spec.get('add') or []:
                out[role + 's'].append(f)
            out['variables'] = sorted(variables)
            return out

        def now(sid):
            s = W[sid]
            return {k: list(s.get(k) or []) for k in ('premises', 'assumptions', 'exceptions', 'conclusions')} | {
                'variables': sorted(s['variables'])}
        for sid, m in rc6.RULE_FAMILY['schemes'].items():
            with self.subTest(scheme=sid):
                if sid == 'exceptional':
                    self.assertIn('reading', m)
                    self.assertNotIn('before', m)
                    continue
                if 'forms' in m:
                    self.assertNotIn(sid, W, 'a scheme split in two is retired')
                    self.assertIn('reading', m)
                    for form, spec in m['forms'].items():
                        self.assertEqual(mapped(m['before'], spec, spec['variables']), now(form), form)
                    continue
                self.assertEqual(mapped(m['before'], m, m['before']['variables']), now(sid))
                self.assertNotEqual({k: m['before'].get(k) or [] for k in ('premises', 'assumptions', 'exceptions', 'conclusions')},
                                    {k: W[sid].get(k) or [] for k in ('premises', 'assumptions', 'exceptions', 'conclusions')})

    def test_retired_json_names_rules_forms(self):
        with open(rc6.RETIRED_PATH, encoding='utf-8') as fh:
            r = json.load(fh)
        self.assertEqual(sorted(r['schemes']['rule']['replaced_by']), sorted(rc6.RULE_FAMILY['schemes']['rule']['forms']))


class CopyMode(unittest.TestCase):
    def Run(self, *a, **k):
        r = Run(*a, **k)
        self.addCleanup(r.dir.cleanup)
        return r

    def test_the_mappings(self):
        doc = record()
        r = self.Run(doc)
        self.assertEqual(r.p.returncode, 0, r.p.stdout + r.p.stderr)
        out, rep = r.load(r.out), r.load(r.rep)
        x = by_id(out)
        # defeasible modus ponens: the rule premise renamed in place, its status kept; the exception added, supplied
        self.assertEqual([(p['role'], p['formula'], p['status']) for p in x['x.1#1']['premises']],
                         [('premise', 'defeasibly_implies(p_fact,q_fact)', 'explicit'), ('premise', 'p_fact', 'supplied'),
                          ('exception', 'rule_excepted(p_fact,q_fact)', 'supplied')])
        self.assertEqual(x['x.1#1']['premises'][0]['en'], "If 'the meter reads zero' is true then presumably 'the line is down' is also true.")
        self.assertEqual(x['x.1#1']['premises'][2]['en'],
                         "The defeasible rule from 'the meter reads zero' to 'the line is down' has an exception in this case.")
        self.assertIn('recode_c6.py, not by a coder', x['x.1#1']['premises'][2]['note'])
        # carried: the claim's other instance, whole and nested; the challenge; another claim's target
        self.assertEqual([p['formula'] for p in x['x.1#2']['premises']],
                         ['defeasibly_implies(p_fact,q_fact)', 'implies(defeasibly_implies(p_fact,q_fact),x_is_good)'])
        self.assertEqual(out['items'][0]['challenges'][0]['formula'], 'defeasibly_implies(p_fact,q_fact)')
        self.assertEqual(out['items'][3]['target']['actual']['formula'], 'defeasibly_implies(p_fact,q_fact)')
        # its own conclusion, which names no changed formula of the target, is left as it is
        self.assertEqual(x['x.4#1']['conclusion']['formula'], '¬implies(p_fact,q_fact)')
        # the established rule: both exceptions, nesting C, with English from the templates of their parts
        self.assertEqual([p['formula'] for p in x['x.2#1']['premises'] if p['role'] == 'exception'],
                         ['conflicting_or_overriding_rule(club_rule,¬should_be_performed(tax_x))',
                          'rule_exception_or_excuse(club_rule,¬should_be_performed(tax_x))'])
        en = x['x.2#1']['premises'][-1]['en']
        self.assertEqual(en, "An exceptional case or an adequate excuse defeats rule 'the club's guest rule' in its "
                             "application to conclusion \"it is not the case that action 'the tax on x' should be performed\".")
        # rule: no reading, so left as it is and reported, refused until read; its challenge too
        self.assertEqual(x['x.3#1'], doc['items'][2]['instances'][0])
        self.assertEqual(out['items'][2]['challenges'], doc['items'][2]['challenges'])
        # the regulative rule: the agent's premise added, supplied, and the excuse naming agent and act
        self.assertEqual([(p['role'], p['formula'], p['status']) for p in x['x.5#1']['premises']],
                         [('premise', 'obligatory(lock_doors)', 'explicit'), ('premise', 'do_obligator', 'supplied'),
                          ('exception', 'excuse_or_overriding_duty(staff_member,lock_doors)', 'supplied'),
                          ('premise', 'addressee_of(staff_member,lock_doors)', 'supplied')])
        self.assertIn('unless the claim states it', x['x.5#1']['premises'][3]['note'])
        # the precedent slope's conclusion names its rule
        self.assertEqual(x['x.6#1']['conclusion']['formula'], '¬case_exception(zero_rule,case_0)')
        # exceptional: a reading (which rule, which case); the alternative naming rule: a reading, not needed
        self.assertEqual(x['x.7#1'], doc['items'][6]['instances'][0])
        self.assertEqual(x['x.8#1'], doc['items'][7]['instances'][0])
        needs = {(n['instance'], n['walton_id']): n['needed_for_validity'] for n in rep['needs_a_reading']}
        self.assertEqual(needs, {('x.3#1', 'rule'): True, ('x.7#1', 'exceptional'): True,
                                 ('x.8#1', 'alternative rule'): False})
        self.assertEqual(rep['counts']['mapped_by_scheme'],
                         {'defeasible_modus_ponens': 1, 'established_rule': 1, 'precedent_slippery_slope': 1,
                          'regulative_rule': 1})
        self.assertEqual(rep['counts']['carried'], 4)

    def test_the_report_pins_and_the_run_checks_itself(self):
        doc = record()
        r = self.Run(doc)
        self.assertEqual(r.p.returncode, 0, r.p.stderr)
        rep = r.load(r.rep)
        for k, p in (('in_sha256', r.inp), ('lexicon_sha256', r.lex), ('out_sha256', r.out), ('walton_sha256', rc6.WALTON_PATH)):
            with open(p, 'rb') as fh:
                self.assertEqual(rep[k], hashlib.sha256(fh.read()).hexdigest(), k)
        self.assertEqual(r.load(r.inp), doc, 'the input is untouched')
        with open(r.out, encoding='utf-8') as fh:
            text = fh.read()
        self.assertEqual(text, json.dumps(json.loads(text), ensure_ascii=False, indent=1) + '\n', 'indent 1, final newline')
        # a second run changes nothing
        again = self.Run(r.load(r.out))
        self.assertEqual(again.p.returncode, 0, again.p.stderr)
        self.assertEqual(again.load(again.out), r.load(r.out))
        self.assertEqual(again.load(again.rep)['counts']['changes'], 0)
        # the changes undone give the input (the run's own check, here from the outside)
        out, rc = rc6.recode(doc, WALTON, LEX, {}, {})
        self.assertEqual(rc6.undo(out, rc.edits), doc)

    def test_a_reading_given_and_one_that_does_not_pin_the_coding(self):
        doc = record()
        good = {'format': 'wag-recode-c6-readings/1',
                'readings': {'x.3#1': {'claim': 'x.3', 'form': 'rule_evaluative',
                                       'bindings': {'E': 'x_is_good', 'A': 'x_is_costly', 'C': 'tax_x'},
                                       'by': 'a planted reader', 'why': 'planted: an evaluation'}},
                'alternatives': {'x.8#1': 'rule_prescriptive'}}
        r = self.Run(doc, readings=good)
        self.assertEqual(r.p.returncode, 0, r.p.stderr)
        x = by_id(r.load(r.out))
        self.assertEqual(x['x.3#1']['scheme']['walton_id'], 'rule_evaluative')
        self.assertEqual(x['x.3#1']['bindings'], {'A': 'x_is_costly', 'E': 'x_is_good'})
        self.assertEqual([p['formula'] for p in x['x.3#1']['premises']], ['rule_evaluation(x_is_costly,x_is_good)', 'case(x_is_costly)'])
        self.assertEqual(x['x.3#1']['conclusion'], {'formula': 'evaluation_justified(x_is_good)',
                                                    'en': "The evaluation 'taxing x is justified' is justified."})
        self.assertEqual(r.load(r.out)['items'][2]['challenges'][0]['formula'], 'rule_evaluation(x_is_costly,x_is_good)')
        self.assertEqual(x['x.8#1']['scheme']['alternatives'][0]['walton_id'], 'rule_prescriptive')
        self.assertEqual(x['x.8#1']['scheme']['alternatives'][1]['walton_id'], 'exceptional', 'a present id stays')
        rep = r.load(r.rep)
        self.assertEqual(rep['readings_sha256'], hashlib.sha256(open(r.readings, 'rb').read()).hexdigest())
        # a reading of other bindings is not applied: the instance still needs one, and the report says why
        bad = copy.deepcopy(good)
        bad['readings']['x.3#1']['bindings']['C'] = 'lock_doors'
        r = self.Run(doc, readings=bad)
        self.assertEqual(r.p.returncode, 0, r.p.stderr)
        self.assertEqual(by_id(r.load(r.out))['x.3#1']['scheme']['walton_id'], 'rule')
        why = [n['why'] for n in r.load(r.rep)['needs_a_reading'] if n['instance'] == 'x.3#1']
        self.assertTrue(why and 'does not pin this coding' in why[0], why)
        # a readings file that does not say who read it, and why, is refused
        worse = copy.deepcopy(good)
        del worse['readings']['x.3#1']['why']
        r = self.Run(doc, readings=worse)
        self.assertNotEqual(r.p.returncode, 0)
        self.assertIn('by whom and why', r.p.stderr)

    def test_an_instance_in_neither_form_stops_the_run(self):
        doc = record()
        doc['items'][1]['instances'][0]['premises'].pop(1)  # the established rule without applicable(R)
        r = self.Run(doc)
        self.assertNotEqual(r.p.returncode, 0)
        self.assertIn("is neither change 5's form of its scheme nor walton.yml's", r.p.stderr)
        self.assertFalse(os.path.exists(r.out))

    def test_an_input_written_otherwise_is_refused(self):
        r = self.Run(None, raw=json.dumps(record(), ensure_ascii=False, indent=2) + '\n')
        self.assertNotEqual(r.p.returncode, 0)
        self.assertIn('is not written as json.dumps(indent=1) writes it', r.p.stderr)

    def test_a_fragment_gets_its_renames_and_nothing_added(self):
        doc = record()
        f = doc['items'][0]['instances'][0]
        f['scheme']['fit'] = 'fragment'
        f['bindings'] = {'A': 'p_fact', 'B': {'unstated': 'planted'}}
        f['premises'] = [{'role': 'premise', 'formula': 'p_fact', 'en': 'x', 'status': 'explicit'}]
        f['conclusion'] = {'formula': None, 'en': None}
        r = self.Run(doc)
        self.assertEqual(r.p.returncode, 0, r.p.stderr)
        self.assertEqual(by_id(r.load(r.out))['x.1#1']['premises'], f['premises'])


class TheGold(unittest.TestCase):
    """The batch-2 gold as the gold mode recoded it on this branch (2026-12-24)."""

    @classmethod
    def setUpClass(cls):
        with open(rc6.GOLD, encoding='utf-8') as fh:
            cls.gold = json.load(fh)
        with open(rc6.ROUNDS, encoding='utf-8') as fh:
            cls.rounds = json.load(fh)['claims']
        with open(rc6.LEX, encoding='utf-8') as fh:
            cls.lex = json.load(fh)

    def test_its_rule_instances_are_read_as_the_proposal_reads_them(self):
        x = by_id(self.gold)
        self.assertFalse([i for i in x.values() if i['scheme']['walton_id'] == 'rule'])
        for iid, conc in (('13292.46#1', 'is_required(tax_beef_more_than_wild_game)'),
                          ('13292.29#1', 'is_required(state_stays_out_of_meat_eating)')):
            r = rc6.RULE_FAMILY['gold_readings'][iid]
            self.assertEqual(x[iid]['scheme']['walton_id'], 'rule_prescriptive', iid)
            self.assertEqual(x[iid]['bindings'], {k: v for k, v in r['bindings'].items() if k != 'E'}, iid)
            self.assertEqual(x[iid]['conclusion']['formula'], conc, iid)
        self.assertEqual(x['13292.29#2']['premises'][0]['formula'], 'is_required(state_stays_out_of_meat_eating)')
        for iid in ('13292.190#1', '13292.29#2'):
            self.assertNotIn('rule', [a.get('walton_id') for a in x[iid]['scheme']['alternatives']], iid)

    def test_a_second_recode_changes_nothing_and_the_gold_mode_refuses(self):
        out, rc = rc6.recode(self.gold, WALTON, self.lex, *rc6.load_readings('gold')[:2])
        self.assertEqual((rc.edits, rc.needs), ([], []))
        with tempfile.TemporaryDirectory() as d:
            g = os.path.join(d, 'gold.json')
            with open(rc6.GOLD, 'rb') as a, open(g, 'wb') as b:
                b.write(a.read())
            keep = rc6.GOLD
            rc6.GOLD = g
            try:
                with self.assertRaises(SystemExit) as e:
                    rc6.gold_mode(None)
                self.assertIn('recoded already?', str(e.exception))
            finally:
                rc6.GOLD = keep

    def test_the_rounds(self):
        G = {it['kialo_claim_id']: it for it in self.gold['items']}
        for cid in rc6.BACK_TO_REVIEW:
            e = self.rounds[cid]
            self.assertEqual((e['review'], e['agreed_rev'], e['agreed_by'], e['objections']),
                             ('not reviewed', None, None, []), cid)
            self.assertEqual(e['exchanges'][-1]['exchange'], 'change 6', cid)
            self.assertEqual(e['exchanges'][-1]['draft'], e['draft'], cid)
        e = self.rounds['13292.190']
        self.assertEqual((e['review'], e['agreed_rev'], e['agreed_date']), ('agreed', rc6.item_rev(G['13292.190']), '2026-12-24'))
        self.assertEqual(e['exchanges'][-1]['exchange'], 'change 6')
        agreed = collections.Counter(e['review'] for e in self.rounds.values())
        self.assertEqual(agreed, collections.Counter({'agreed': 48, 'not reviewed': 2}))
        for cid, e in self.rounds.items():
            if e['review'] == 'agreed':
                self.assertEqual(e['agreed_rev'], rc6.item_rev(G[cid]), cid)

    def test_the_annotation_engines_copy_is_the_gold(self):
        with open(rc6.GOLD, 'rb') as a, open(os.path.join(rc6.COPY, 'gold.json'), 'rb') as b:
            self.assertEqual(a.read(), b.read())


if __name__ == '__main__':
    unittest.main()
