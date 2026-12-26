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


def record_d186():
    """A planted record for D186's section: one claim for each scheme it maps or reads."""
    return {'format': 'wag-annotation/2', 'items': [
        item('d.1', [ins('d.1#1', 'alternative_normative', {'A': 'lock_doors', 'B': 'sign_guest_in'},
                         [('premise', 'can_be_required(lock_doors,sign_guest_in)', 'explicit'),
                          ('premise', 'is_required(lock_doors)', 'explicit')], 'not_required(sign_guest_in)')]),
        item('d.2', [ins('d.2#1', 'verbal_classification', {'O': 'case_0', 'F': 'case_a', 'G': 'x_is_costly'},
                         [('premise', 'instance(case_0,case_a)', 'explicit'),
                          ('premise', 'subclass(case_a,x_is_costly)', 'supplied')], 'instance(case_0,x_is_costly)')]),
        item('d.3', [ins('d.3#1', 'sign', {'A': 'p_fact', 'B': 'q_fact'},
                         [('premise', 'finding_true(p_fact)', 'explicit'), ('premise', 'indicated_true(q_fact,p_fact)', 'supplied'),
                          ('assumption', 'strong_correlation(p_fact,q_fact)', 'supplied'),
                          ('exception', 'more_reliable', 'supplied')], 'true_in_situation(q_fact)')],
             challenges=[{'instance': 'd.3#1', 'formula': 'more_reliable', 'cq': '30 CQ2', 'type': 'planted',
                          'wag_cq': None, 'note': 'planted'}]),
        item('d.4', [ins('d.4#1', 'position_to_know', {'W': 'staff_member', 'D': 'club_rule', 'S': 'q_fact'},
                         [('premise', 'position_to_know(staff_member,club_rule)', 'explicit'),
                          ('premise', 'asserts(staff_member,q_fact)', 'explicit'),
                          ('premise', 'in_domain(q_fact,club_rule)', 'supplied'),
                          ('exception', 'dishonest(staff_member)', 'supplied')], 'q_fact')]),
        item('d.5', [ins('d.5#1', 'popular_opinion', {'A': 'q_fact'},
                         [('premise', 'generally_true(q_fact)', 'explicit'), ('premise', 'favor(q_fact)', 'supplied'),
                          ('assumption', 'generally_accepted(q_fact)', 'supplied'),
                          ('exception', 'doubting_general(q_fact)', 'supplied')], 'reason_in_favor(q_fact)')]),
        item('d.6', [ins('d.6#1', 'illustration', {'X': 'case_n', 'Y': 'case_1', 'P1': 'p_fact', 'P2': 'q_fact'},
                         [('premise', 'usually_properties(case_n,p_fact,q_fact)', 'explicit'),
                          ('premise', 'same_properties(case_1,p_fact,q_fact)', 'explicit')], 'valid_rule(case_1)')]),
        item('d.7', [ins('d.7#1', 'exception_to_rule', {'S': 'q_fact', 'C': 'case_0', 'R': 'zero_rule'},
                         [('premise', 'similar_case(case_0)', 'explicit'), ('premise', 'rule_of_case(zero_rule,case_0)', 'explicit'),
                          ('premise', 'has_conclusion(zero_rule,q_fact)', 'supplied'),
                          ('exception', 'relevant_differences(zero_rule,case_0)', 'supplied'),
                          ('exception', 'inapplicable_rule(zero_rule)', 'supplied')], 'q_fact')]),
    ]}


def record_game():
    """A planted record for the game's section: an analogy, two challenges naming the book's questions, a reply whose
    role names the book's first question at the analogy's difference exception, and controls."""
    an = ins('g.1#1', 'analogy', {'P1': 'p_fact', 'P2': 'q_fact', 'C1': 'case_0', 'C2': 'case_1'},
             [('premise', 'similar_to(case_0,case_1)', 'explicit'), ('premise', 'in_case(p_fact,case_0)', 'explicit'),
              ('premise', 'corresponds(p_fact,q_fact)', 'supplied'),
              ('exception', 'difference_against(case_0,case_1,q_fact)', 'supplied')], 'q_fact')
    reply = ins('g.2#1', 'other', {}, [('premise', 'p_fact', 'explicit')], 'difference_against(case_0,case_1,q_fact)')
    doc = {'format': 'wag-annotation/2', 'items': [
        item('g.1', [an], challenges=[
            {'instance': 'g.1#1', 'formula': 'difference_against(case_0,case_1,q_fact)', 'cq': '7 CQ1', 'type': 'planted',
             'wag_cq': None, 'note': 'planted'},
            {'instance': 'g.1#1', 'formula': 'q_fact', 'cq': '7 CQ3', 'type': 'planted', 'wag_cq': None, 'note': 'planted'},
            # controls: a question the game names already, and the book's first question at a premise
            {'instance': 'g.1#1', 'formula': 'difference_against(case_0,case_1,q_fact)', 'cq': '7 CQ1', 'type': 'planted',
             'wag_cq': 'CQ:difference', 'note': 'planted'},
            {'instance': 'g.1#1', 'formula': 'similar_to(case_0,case_1)', 'cq': '7 CQ1', 'type': 'planted',
             'wag_cq': None, 'note': 'planted'}]),
        item('g.2', [reply], target={'claim': 'g.1', 'instance': 'g.1#1', 'part': 'exception',
                                     'formula': 'difference_against(case_0,case_1,q_fact)'}),
    ]}
    doc['items'][1]['role'] = {'kind': 'cq_answer', 'polarity': 'against', 'cq': '7 CQ1'}
    return doc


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
        # Since change 6 (a)'s integration: D186's section holds recode_d186.py's mappings and the other schemes D186
        # changes, and the game's section (item A5) its analogy's questions; D188's stays empty.
        self.assertEqual(list(rc6.MAPPING), ['D019-D020-D024-D026', 'D186', 'D188', 'GAME'])
        self.assertEqual(rc6.MAPPING['D188']['schemes'], {})
        self.assertEqual(rc6.MAPPING['GAME']['schemes'], {})
        self.assertEqual(sorted(rc6.MAPPING['D019-D020-D024-D026']['schemes']),
                         ['defeasible_modus_ponens', 'established_rule', 'exceptional', 'precedent_slippery_slope',
                          'regulative_rule', 'rule'])
        self.assertEqual(sorted(rc6.MAPPING['D186']['schemes']),
                         ['alternative_cognitive', 'alternative_normative', 'correlation_to_cause', 'exception_to_rule',
                          'illustration', 'opposition-normative', 'popular_opinion', 'position_to_know', 'sign',
                          'verbal_classification', 'witness_testimony'])
        self.assertEqual(sorted(rc6.MAPPING['GAME']['questions']), ['analogy', 'sign'])

    def test_d186s_mappings_give_walton_ymls_present_formulas(self):
        # Each D186 mapping, applied to its scheme's change-5 form, is walton.yml's present form; the two whose new
        # form binds a new variable say why they need a reading.
        for sid, m in rc6.D186['schemes'].items():
            with self.subTest(scheme=sid):
                if sid in ('witness_testimony', 'exception_to_rule'):
                    self.assertIn('reading', m)
                    self.assertNotIn('before', m)
                    continue
                before = m['before']
                out = {k: list(before.get(k) or []) for k in ('premises', 'assumptions', 'exceptions', 'conclusions')}
                for role, old in m.get('remove') or []:
                    out[role + 's'].remove(old)
                for role, old, new in m.get('rename') or []:
                    out[role + 's'] = [new if f == old else f for f in out[role + 's']]
                if m.get('conclusion'):
                    old, new = m['conclusion']
                    out['conclusions'] = [new if f == old else f for f in out['conclusions']]
                for role, f in m.get('add') or []:
                    out[role + 's'].append(f)
                now = {k: list(W[sid].get(k) or []) for k in ('premises', 'assumptions', 'exceptions', 'conclusions')}
                self.assertEqual({k: sorted(v) for k, v in out.items()}, {k: sorted(v) for k, v in now.items()})
                self.assertEqual(sorted(m.get('variables') or before['variables']), sorted(W[sid]['variables']))
                self.assertNotEqual({k: before.get(k) or [] for k in ('premises', 'assumptions', 'exceptions', 'conclusions')},
                                    {k: W[sid].get(k) or [] for k in ('premises', 'assumptions', 'exceptions', 'conclusions')})

    def test_the_games_questions_are_the_games(self):
        # The game's section names the questions the game asks its analogy at those loci (the NASCQ files).
        with open(os.path.join(REPO, 'wag', 'data', 'nascq', 'edges.json'), encoding='utf-8') as fh:
            edges = json.load(fh)
        for wid, gid in (('analogy', 'AS:analogy'), ('sign', 'AS:sign')):
            asked = {(e.get('cq'), e.get('locus'), e.get('pattern')) for e in edges.get('ask_edges') or edges.get('ask') or []
                     if e.get('scheme') == gid}
            for q in rc6.GAME['questions'][wid]:
                with self.subTest(scheme=wid, q=q['cq']):
                    self.assertTrue([x for x in asked if x[0] == q['wag_cq'] and x[1] == q['locus']], (q, sorted(asked)))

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

    def test_d186s_mappings(self):
        doc = record_d186()
        r = self.Run(doc)
        self.assertEqual(r.p.returncode, 0, r.p.stdout + r.p.stderr)
        out, rep = r.load(r.out), r.load(r.rep)
        x = by_id(out)
        # alternative_normative: the premise renamed in place, the conclusion the negation of is_required(B), its
        # English as not_required's read (a negation has no template)
        self.assertEqual([p['formula'] for p in x['d.1#1']['premises']],
                         ['exclusive_requirement_alternatives(lock_doors,sign_guest_in)', 'is_required(lock_doors)'])
        self.assertEqual(x['d.1#1']['conclusion'], {'formula': '\u00acis_required(sign_guest_in)', 'en': 'x'})
        # verbal_classification: the exception supplied, with recode_d186.py's note
        self.assertEqual(x['d.2#1']['premises'][-1]['formula'], 'doubtful_classification(case_a,x_is_costly)')
        self.assertEqual(x['d.2#1']['premises'][-1]['status'], 'supplied')
        self.assertIn('a classification resting on a definition open to doubt', x['d.2#1']['premises'][-1]['note'])
        # sign: the 0-ary exception names the finding and the event, and the challenge at it follows, naming the game's
        # question there since item A5 (the game's section)
        self.assertEqual(x['d.3#1']['premises'][-1]['formula'], 'more_reliable(p_fact,q_fact)')
        self.assertEqual(out['items'][2]['challenges'][0]['formula'], 'more_reliable(p_fact,q_fact)')
        self.assertEqual(out['items'][2]['challenges'][0]['wag_cq'], 'CQ:other_event')
        # position_to_know: its new exception supplied, the critic's
        self.assertEqual([p['formula'] for p in x['d.4#1']['premises'] if p['role'] == 'exception'],
                         ['dishonest(staff_member)', 'unreliable_in_domain(staff_member,club_rule)'])
        self.assertIn("the critic's to support", x['d.4#1']['premises'][-1]['note'])
        # popular_opinion: one acceptance premise, its status kept; the assumption that wrote it again goes
        self.assertEqual([(p['role'], p['formula'], p['status']) for p in x['d.5#1']['premises']],
                         [('premise', 'generally_accepted(q_fact)', 'explicit'), ('premise', 'favor(q_fact)', 'supplied'),
                          ('exception', 'doubting_general(q_fact)', 'supplied')])
        # illustration: the rule over any individual, and X gone from the bindings; the conclusion names the rule
        # (X5, D186 #4, the D047 review of change 6 (a), round 1), its English valid_rule/2's
        self.assertEqual(x['d.6#1']['bindings'], {'Y': 'case_1', 'P1': 'p_fact', 'P2': 'q_fact'})
        self.assertEqual(x['d.6#1']['premises'][0]['formula'], 'usually_properties(p_fact,q_fact)')
        self.assertEqual(x['d.6#1']['conclusion']['formula'], 'valid_rule(p_fact,q_fact)')
        self.assertNotEqual(x['d.6#1']['conclusion']['en'], doc['items'][5]['instances'][0]['conclusion']['en'])
        # exception_to_rule: its current case is a new variable, so a reading, left as it is and reported
        self.assertEqual(x['d.7#1'], doc['items'][6]['instances'][0])
        self.assertEqual({(n['instance'], n['walton_id']): n['needed_for_validity'] for n in rep['needs_a_reading']},
                         {('d.7#1', 'exception_to_rule'): True})
        self.assertEqual(rep['counts']['mapped_by_scheme'],
                         {'alternative_normative': 1, 'illustration': 1, 'popular_opinion': 1, 'position_to_know': 1,
                          'sign': 1, 'verbal_classification': 1})
        # each mapped instance is walton.yml's present form now (the second run changes nothing)
        again = self.Run(out)
        self.assertEqual(again.p.returncode, 0, again.p.stderr)
        self.assertEqual(again.load(again.rep)['counts']['changes'], 0)
        out2, rc = rc6.recode(doc, WALTON, LEX, {}, {})
        self.assertEqual(rc6.undo(out2, rc.edits), doc, 'a removal is undone too')

    def test_illustrations_new_conclusion_is_flagged_for_a_check(self):
        # D186 NF2 (the D047 review of change 6 (a), round 2): illustration's conclusion moves from valid_rule(Y), that
        # the rule holds for Y, to valid_rule(P1,P2), that the rule is valid (X5). P1 and P2 are bound, so the mapping is
        # made, but what the conclusion asserts changes: the report entry says what to check.
        doc = {'format': 'wag-annotation/2', 'items': [
            item('i.1', [ins('i.1#1', 'illustration', {'X': 'metals', 'Y': 'the_rail', 'P1': 'p_fact', 'P2': 'q_fact'},
                             [('premise', 'usually_properties(metals,p_fact,q_fact)', 'explicit'),
                              ('premise', 'same_properties(the_rail,p_fact,q_fact)', 'explicit')],
                             'valid_rule(the_rail)')])]}
        r = self.Run(doc)
        self.assertEqual(r.p.returncode, 0, r.p.stdout + r.p.stderr)
        out, rep = r.load(r.out), r.load(r.rep)
        self.assertEqual(by_id(out)['i.1#1']['conclusion']['formula'], 'valid_rule(p_fact,q_fact)')
        checks = {m['instance']: m.get('check') for m in rep['mapped']}
        self.assertIn("check that the record meant the rule's validity", checks['i.1#1'])
        self.assertEqual(rep['counts']['to_check'], 1)

    def test_the_minor_premise_rename_is_flagged_for_a_check(self):
        # D186 #13 (the D047 review of change 6 (a), round 1): opposition-normative's minor premise is renamed
        # mechanically, receives_evaluation(A,X2) -> receives_evaluation(A,X), which changes what a record coded under
        # the old form asserted: the mapping is made as before, and its report entry says what to check.
        doc = {'format': 'wag-annotation/2', 'items': [
            item('o.1', [ins('o.1#1', 'opposition-normative', {'A': 'case_a', 'X': 'p_fact', 'X2': 'q_fact'},
                             [('premise', 'cannot_present_sametime(case_a,p_fact,q_fact)', 'supplied'),
                              ('premise', 'receives_evaluation(case_a,q_fact)', 'explicit')],
                             'cannot_receive_evaluation(case_a,q_fact)')]),
            item('o.2', [ins('o.2#1', 'popular_opinion', {'A': 'q_fact'},
                             [('premise', 'generally_true(q_fact)', 'explicit'), ('premise', 'favor(q_fact)', 'supplied'),
                              ('assumption', 'generally_accepted(q_fact)', 'supplied'),
                              ('exception', 'doubting_general(q_fact)', 'supplied')], 'reason_in_favor(q_fact)')])]}
        r = self.Run(doc)
        self.assertEqual(r.p.returncode, 0, r.p.stdout + r.p.stderr)
        out, rep = r.load(r.out), r.load(r.rep)
        self.assertEqual([p['formula'] for p in by_id(out)['o.1#1']['premises']],
                         ['cannot_opposite_evaluation(case_a,p_fact,q_fact)', 'receives_evaluation(case_a,p_fact)'])
        checks = {m['instance']: m.get('check') for m in rep['mapped']}
        self.assertIn('check which evaluation the record means A to receive', checks['o.1#1'])
        self.assertIsNone(checks['o.2#1'], 'only the rename that may change a record\'s meaning is flagged')
        self.assertEqual(rep['counts']['to_check'], 1)

    def test_d167s_reading_of_a_classifications_conclusion(self):
        # D167: a classification's conclusion instance(x,G) written G(x) is change 5's form all the same; the recode
        # supplies the new exception and leaves the conclusion as written.
        doc = record_d186()
        v = doc['items'][1]['instances'][0]
        v['conclusion'] = {'formula': 'x_is_costly(case_0)', 'en': 'x'}
        out, rc = rc6.recode(doc, WALTON, LEX, {}, {})
        w = by_id(out)['d.2#1']
        self.assertEqual(w['conclusion']['formula'], 'x_is_costly(case_0)')
        self.assertEqual(w['premises'][-1]['formula'], 'doubtful_classification(case_a,x_is_costly)')

    def test_d186_carries_its_formulas_into_the_instances_note(self):
        doc = record_d186()
        doc['items'][0]['instances'][0]['note'] = 'planted: it concludes not_required(sign_guest_in), not not_required_x'
        out, rc = rc6.recode(doc, WALTON, LEX, {}, {})
        self.assertEqual(by_id(out)['d.1#1']['note'],
                         'planted: it concludes \u00acis_required(sign_guest_in), not not_required_x')

    def test_the_games_section_names_the_games_questions(self):
        doc = record_game()
        r = self.Run(doc)
        self.assertEqual(r.p.returncode, 0, r.p.stdout + r.p.stderr)
        out, rep = r.load(r.out), r.load(r.rep)
        ch = out['items'][0]['challenges']
        self.assertEqual([c['wag_cq'] for c in ch], ['CQ:difference', 'CQ:other_case', 'CQ:difference', None])
        self.assertEqual(out['items'][1]['role']['cq'], 'CQ:difference')
        self.assertEqual(rep['counts']['questions_named'], 3)
        self.assertEqual(sorted((q['where'], q['wag_cq']) for q in rep['questions_named']),
                         [('challenge', 'CQ:difference'), ('challenge', 'CQ:other_case'), ('role', 'CQ:difference')])
        # the formulas are untouched, and a second run changes nothing
        self.assertEqual([i['premises'] for it in out['items'] for i in it['instances']],
                         [i['premises'] for it in doc['items'] for i in it['instances']])
        again = self.Run(out)
        self.assertEqual(again.p.returncode, 0, again.p.stderr)
        self.assertEqual(again.load(again.rep)['counts']['changes'], 0)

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

    def test_d186s_items_are_as_recode_d186_made_them(self):
        # D186's section, from the gold of change 5: 13292.104#3's alternative_normative formulas mapped (its English
        # and note following), and verbal_classification's new exception supplied in 13292.2, .4 and .8.
        x = by_id(self.gold)
        i = x['13292.104#3']
        self.assertEqual(i['conclusion']['formula'], '\u00acis_required(tax_meat)')
        self.assertTrue(any(p['formula'].startswith('exclusive_requirement_alternatives(') for p in i['premises']))
        self.assertNotIn('not_required(', json.dumps(i))
        for cid in ('13292.2', '13292.4', '13292.8'):
            vc = [v for v in x.values() if v['id'].startswith(cid + '#') and v['scheme']['walton_id'] == 'verbal_classification'
                  and v['scheme'].get('fit') != 'fragment']
            self.assertTrue(vc, cid)
            for v in vc:
                self.assertEqual([p['status'] for p in v['premises'] if p['formula'].startswith('doubtful_classification(')],
                                 ['supplied'], v['id'])
        for cid in ('13292.104', '13292.2', '13292.4', '13292.8'):
            e = self.rounds[cid]
            self.assertEqual((e['review'], e['exchanges'][-1]['exchange']), ('agreed', 'change 6'), cid)
            self.assertIn('D186', e['exchanges'][-1]['record'], cid)

    def test_one_history_entry_for_every_section(self):
        # The recode writes one entry, which names every section. Later entries of other causes, dated on or after it,
        # may follow it (the gold's re-pin after the system review's CAT-8, 24 December 2026).
        history = self.gold['history']
        at = [i for i, h in enumerate(history) if h['by'] == rc6.BY]
        self.assertEqual(len(at), 1)
        entry = history[at[0]]
        for word in ('rule family', 'D186', 'D188', 'item A5'):
            self.assertIn(word, entry['what'])
        for later in history[at[0] + 1:]:
            self.assertNotEqual(later['by'], rc6.BY)
            self.assertGreaterEqual(later['date'], entry['date'])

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
        # The two the recode sent back to review were agreed again in change 6's D047 review (round 1, 25 December
        # 2026): by the reviewer and the developer, at their recoded revision, with the change 6 exchange before it.
        for cid in rc6.BACK_TO_REVIEW:
            e = self.rounds[cid]
            self.assertEqual((e['review'], e['agreed_rev'], e['agreed_by'], e['agreed_date'], e['objections']),
                             ('agreed', rc6.item_rev(G[cid]), 'the reviewer and the developer', '2026-12-25', []), cid)
            self.assertEqual([x['exchange'] for x in e['exchanges'][-2:]], ['change 6', 'change 6 review'], cid)
            self.assertEqual(e['exchanges'][-1]['draft'], e['draft'], cid)
        e = self.rounds['13292.190']
        self.assertEqual((e['review'], e['agreed_rev'], e['agreed_date']), ('agreed', rc6.item_rev(G['13292.190']), '2026-12-24'))
        self.assertEqual(e['exchanges'][-1]['exchange'], 'change 6')
        agreed = collections.Counter(e['review'] for e in self.rounds.values())
        self.assertEqual(agreed, collections.Counter({'agreed': 50}))
        for cid, e in self.rounds.items():
            if e['review'] == 'agreed':
                self.assertEqual(e['agreed_rev'], rc6.item_rev(G[cid]), cid)

    def test_the_annotation_engines_copy_is_the_gold(self):
        with open(rc6.GOLD, 'rb') as a, open(os.path.join(rc6.COPY, 'gold.json'), 'rb') as b:
            self.assertEqual(a.read(), b.read())


if __name__ == '__main__':
    unittest.main()
