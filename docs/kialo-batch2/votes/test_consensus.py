"""Tests of consensus.py and check_votes.py, on synthetic votes whose truth is known.

    python3 -I test_consensus.py
"""
import importlib.util
import json
import os
import random
import re
import shutil
import sys
sys.dont_write_bytecode = True  # no __pycache__ beside the tools: the tree stays clean
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_votes as CV  # noqa: E402
import consensus as C  # noqa: E402


def synthetic(seed, n=300, rates=((0.95, 0.9), (0.9, 0.85), (0.92, 0.8), (0.85, 0.75), (0.9, 0.7)), share=0.85,
              fields=('scheme', 'fit', 'role', 'polarity', 'cq', 'target')):
    rng = random.Random(seed)
    units = [(f'c{i // len(fields)}', fields[i % len(fields)]) for i in range(n)]
    truth = {u: 1 if rng.random() < share else 0 for u in units}
    votes = {}
    for k, (s, c) in enumerate(rates):
        votes[f'v{k}'] = {u: (1 if rng.random() < s else 0) if truth[u] else (0 if rng.random() < c else 1) for u in units}
    return units, truth, votes


class Digamma(unittest.TestCase):
    def test_known_values(self):
        for x, want in ((1.0, -0.5772156649015329), (0.5, -1.9635100260214235), (10.0, 2.251752589066721),
                        (2.5, 0.7031566406452432)):
            self.assertAlmostEqual(C.digamma(x), want, places=10)


class Combine(unittest.TestCase):
    def test_it_recovers_the_truth_and_the_rates(self):
        units, truth, votes = synthetic(1)
        q, par, rho, n = C.combine(units, votes, pool=True)
        right = sum(1 for u in units if (q[u] >= 0.5) == bool(truth[u]))
        self.assertGreaterEqual(right / len(units), 0.97)
        a = par[('v0', '*')]
        self.assertAlmostEqual(a[0] / (a[0] + a[1]), 0.95, delta=0.05)
        self.assertLess(n, 500)

    def test_it_beats_the_majority_vote_when_voters_differ(self):
        # Dawid and Skene weigh each voter by its learnt error rates: over 20 samples of voters of unequal quality it
        # is right more often than the majority vote (on one sample of equal voters it need not be).
        ds = mj = 0
        for seed in range(20):
            units, truth, votes = synthetic(seed, rates=((0.97, 0.95), (0.9, 0.6), (0.85, 0.55), (0.8, 0.5), (0.95, 0.9)))
            q, _, _, _ = C.combine(units, votes, pool=True)
            ds += sum(1 for u in units if (q[u] >= 0.5) == bool(truth[u]))
            mj += sum(1 for u in units if (sum(votes[k][u] for k in votes) >= 3) == bool(truth[u]))
        self.assertGreater(ds, mj)

    def test_one_models_sub_agents_are_one_voter(self):
        u = [('a', 'scheme'), ('b', 'scheme'), ('c', 'scheme')]
        votes = {'gpt-A': {u[0]: 1, u[1]: 0, u[2]: 1}, 'gpt-B': {u[0]: 1, u[1]: 1, u[2]: 0}, 'gpt-C': {u[0]: 0, u[1]: 1},
                 'fable': {u[0]: 1, u[1]: 1, u[2]: 1}}
        voters = {k: {'provider': 'openai', 'model': 'gpt-x', 'drafted': False} for k in ('gpt-A', 'gpt-B', 'gpt-C')}
        voters['fable'] = {'provider': 'anthropic', 'model': 'fable', 'drafted': False}
        jv, jm = C.families(votes, voters)
        self.assertEqual(sorted(jv), ['fable', 'openai/gpt-x (3 sub-agents)'])
        g = jv['openai/gpt-x (3 sub-agents)']
        self.assertEqual(g, {u[0]: 1, u[1]: 1})          # 2 of 3 accept a and b; c is 1 to 1, no vote
        self.assertEqual(jm['openai/gpt-x (3 sub-agents)']['members'], ['gpt-A', 'gpt-B', 'gpt-C'])

    def test_disclosed_units_do_not_teach_the_rates(self):
        # Units whose answer the voters may have read are left out of the learning: a voter that is right only there
        # is not believed elsewhere.
        units = [(f'c{i}', 'scheme') for i in range(40)]
        truth = {u: (i % 5 != 0) for i, u in enumerate(units)}
        votes = {'a': {u: int(truth[u]) for u in units}, 'b': {u: int(truth[u]) if i < 20 else 1 for i, u in enumerate(units)}}
        clean = set(units[20:])                    # b is right on the first 20 only (as if it had read them)
        _, par_all, _, _ = C.combine(units, votes)
        _, par_clean, _, _ = C.combine(units, votes, train=clean)
        spec = lambda par: par[('b', 'scheme')][2] / (par[('b', 'scheme')][2] + par[('b', 'scheme')][3])
        self.assertLess(spec(par_clean), spec(par_all))

    def test_the_share_of_right_values_is_learnt_from_training_units_only(self):
        # Review D's target-audit test E (the review of revision 2, D E3; A N3): with 28 training units' votes held
        # fixed, flipping only the 22 excluded units' votes moved a training unit's posterior from 0.9996 to 0.2721,
        # since the share of right values was summed over every unit and fed back into the voters' rates.
        units = [(f'c{i}', 'scheme') for i in range(50)]
        train = set(units[:28])

        def panel(excluded):
            votes = {k: {u: 1 if u in train else excluded for u in units} for k in 'abc'}
            q, par, rho, _ = C.combine(units, votes, train=train)
            return q[units[0]], par[('a', 'scheme')], rho
        (q1, p1, r1), (q0, p0, r0) = panel(1), panel(0)
        self.assertAlmostEqual(q1, q0, places=10)
        self.assertEqual((p1, r1), (p0, r0))
        self.assertAlmostEqual(q1, 0.9993094, places=6)

    def test_an_empty_training_set_stays_empty(self):
        # D E3: an empty training set leaves the priors (converge.py had made it None, "learn from everything").
        # Verifier D: on the priors alone three accepting voters give 0.9526, and five pass 0.99.
        units = [(f'c{i}', 'scheme') for i in range(22)]
        for voters, want in (('abc', 0.9526), ('abcde', 0.9933)):
            votes = {k: {u: 1 for u in units} for k in voters}
            q, par, rho, _ = C.combine(units, votes, train=[])
            self.assertEqual(rho, C.PRIOR_RIGHT)
            self.assertEqual({k: par[(k, 'scheme')] for k in voters}, {k: list(C.PRIOR_VOTER * 2) for k in voters})
            self.assertAlmostEqual(q[units[0]], want, places=4)

    def test_unanimity_and_a_split(self):
        units = [('c1', 'scheme'), ('c2', 'scheme'), ('c3', 'scheme')]
        base, truth, more = synthetic(2, n=240)
        votes = {k: dict(v) for k, v in more.items()}
        for k in votes:
            votes[k][units[0]] = 1                                   # all five accept
            votes[k][units[1]] = 0                                   # all five reject
        for i, k in enumerate(sorted(votes)):
            votes[k][units[2]] = 1 if i < 3 else 0                   # three accept, two reject
        q, _, _, _ = C.combine(base + units, votes, pool=True)
        self.assertGreaterEqual(q[units[0]], 0.99)
        self.assertLessEqual(q[units[1]], 0.01)
        self.assertTrue(0.05 < q[units[2]] < 0.99 or q[units[2]] >= 0.99)

    def test_a_voter_that_accepts_everything_carries_little(self):
        units, truth, votes = synthetic(3, rates=((0.95, 0.9), (0.93, 0.88), (0.94, 0.85)))
        votes['yes'] = {u: 1 for u in units}                        # a voter that never rejects
        q, par, _, _ = C.combine(units, votes, pool=True)
        a = par[('yes', '*')]
        self.assertLess(a[2] / (a[2] + a[3]), 0.3)                   # its specificity is learnt to be low
        right = sum(1 for u in units if (q[u] >= 0.5) == bool(truth[u]))
        self.assertGreaterEqual(right / len(units), 0.95)

    def test_clamped_units_keep_their_value_and_teach_the_rates(self):
        units, truth, votes = synthetic(4)
        clamp = {u: truth[u] for u in units[:60]}
        q, par, _, _ = C.combine(units, votes, clamp, pool=True)
        for u in units[:60]:
            self.assertEqual(q[u], float(truth[u]))
        right = sum(1 for u in units[60:] if (q[u] >= 0.5) == bool(truth[u]))
        self.assertGreaterEqual(right / len(units[60:]), 0.97)

    def test_it_is_deterministic(self):
        units, truth, votes = synthetic(5)
        self.assertEqual(C.combine(units, votes), C.combine(units, votes))

    def test_correlated_voters_make_it_overconfident(self):
        # The model's stated assumption: voters err independently. Three copies of one voter count as three: the
        # posterior is more confident than one voter warrants. This is why the cut-off is checked against audits.
        units, truth, votes = synthetic(6, rates=((0.85, 0.7),))
        copies = {f'copy{i}': dict(votes['v0']) for i in range(3)}
        q1, _, _, _ = C.combine(units, votes, pool=True)
        q3, _, _, _ = C.combine(units, copies, pool=True)
        wrong_accept_1 = sum(1 for u in units if q1[u] >= 0.99 and not truth[u])
        wrong_accept_3 = sum(1 for u in units if q3[u] >= 0.99 and not truth[u])
        self.assertGreater(wrong_accept_3, wrong_accept_1)


class CheckVotes(unittest.TestCase):
    def setUp(self):
        self.ballots = {'pins': {'gold.json': 'g'}, 'ballots': [
            {'kialo_claim_id': 'c1', 'fields': {'scheme': {'value': 'analogy'}, 'cq': {'value': ''}}}]}

    def votes(self, own=None, **fields):
        return {'format': 'wag-votes/1', 'voter': {'name': 'v', 'model': 'm', 'provider': 'p', 'drafted': False},
                'pins': {'gold.json': 'g'},
                'items': [{'kialo_claim_id': 'c1', 'own': own if own is not None else {'scheme': 'rule', 'cq': ''},
                           'fields': fields}]}

    def test_a_good_file(self):
        e, counts = CV.check(self.ballots, self.votes(scheme={'vote': 'accept'}, cq={'vote': 'reject', 'value': '',
                                                                                    'why': 'no question'}))
        self.assertEqual(e, [])
        self.assertEqual(counts, {'accept': 1, 'reservation': 0, 'reject': 1, 'abstain': 0})
        e, counts = CV.check(self.ballots, self.votes(scheme={'vote': 'reservation', 'value': 'rule', 'why': 'better'},
                                                      cq={'vote': 'abstain', 'why': 'cannot tell'}))
        self.assertEqual((e, counts['reservation'], counts['abstain']), ([], 1, 1))

    def test_what_the_hardened_checker_refuses(self):
        # The third review's probes (4 December): each passed version 1's checker.
        ok = dict(scheme={'vote': 'accept'}, cq={'vote': 'accept'})
        v = self.votes(**ok)
        v['voter']['drafted'] = True
        self.assertTrue(any('drafted the gold' in x for x in CV.check(self.ballots, v)[0]))
        for own in ({}, {'scheme': 'rule'}, {'scheme': None, 'cq': ''}):
            self.assertTrue(any('first pass' in x or 'first-pass' in x for x in CV.check(self.ballots, self.votes(own, **ok))[0]), own)
        e, _ = CV.check(self.ballots, self.votes(scheme={'vote': 'reject', 'value': 7, 'why': 'x'}, cq={'vote': 'accept'}))
        self.assertTrue(any('text, not int' in x for x in e), e)
        d = tempfile.mkdtemp()                                       # a package file changed after it was pinned
        with open(os.path.join(d, 'guidelines.md'), 'w') as fh:
            fh.write('changed')
        b = dict(self.ballots, pins={'gold.json': 'g', 'guidelines.md': 'a' * 64}, core=['gold.json'])
        v = self.votes(**ok)
        self.assertTrue(any('guidelines.md' in x for x in CV.check(b, v, d)[0]))
        with open(os.path.join(d, 'walton-schemes.json'), 'w') as fh:     # a scheme the package does not know
            json.dump({'schemes': {'rule': {}}}, fh)
        e, _ = CV.check(self.ballots, self.votes(scheme={'vote': 'reject', 'value': 'rules', 'why': 'x'}, cq={'vote': 'accept'}), d)
        self.assertTrue(any("'rules' is not a scheme" in x for x in e), e)

    def test_what_it_refuses(self):
        for fields, msg in (({'scheme': {'vote': 'accept'}}, 'cq: no vote'),
                            ({'scheme': {'vote': 'reject', 'why': 'x'}, 'cq': {'vote': 'accept'}}, 'without the value'),
                            ({'scheme': {'vote': 'reject', 'value': 'rule'}, 'cq': {'vote': 'accept'}}, 'without a reason'),
                            ({'scheme': {'vote': 'maybe'}, 'cq': {'vote': 'accept'}}, 'no vote of accept'),
                            ({'scheme': {'vote': 'accept'}, 'cq': {'vote': 'accept'}, 'fit': {'vote': 'accept'}}, 'not on the ballot')):
            e, _ = CV.check(self.ballots, self.votes(**fields))
            self.assertTrue(any(msg in x for x in e), (fields, e))
        v = self.votes(scheme={'vote': 'accept'}, cq={'vote': 'accept'})
        v['pins'] = {'gold.json': 'other'}
        self.assertTrue(any('pins' in x for x in CV.check(self.ballots, v)[0]))


class MarkdownReplies(unittest.TestCase):
    BALLOTS = {'format': 'wag-ballots/1', 'pins': {'gold.json': 'g'}, 'core': ['gold.json'], 'package_id': 'abc123',
               'ballots': [
                   {'kialo_claim_id': '1.1', 'claim': 'thesis', 'fields': {
                       'scheme': {'value': 'none'}, 'cq': {'value': ''},
                       'target': {'value': {'claim': None, 'instance': None, 'part': None, 'formula': None},
                                  'accepted_readings': []}}},
                   {'kialo_claim_id': '1.2', 'claim': 'a reply', 'fields': {
                       'scheme': {'value': 'negative_consequences'}, 'cq': {'value': 'CQ:likelihood'},
                       'target': {'value': {'claim': '1.1', 'instance': '1.1#2', 'part': 'premise',
                                            'formula': 'brings_about(a,b)'}, 'accepted_readings': []}}}]}

    def votes(self):
        return {'format': 'wag-votes/1', 'voter': {'name': 'gpt-A', 'model': 'm', 'provider': 'openai',
                                                   'drafted': False, 'via': 'markdown'},
                'pins': self.BALLOTS['pins'], 'items': [
                    {'kialo_claim_id': '1.1', 'own': {'scheme': 'none', 'cq': '', 'target': '-'},
                     'fields': {'scheme': {'vote': 'accept'}, 'cq': {'vote': 'accept'}, 'target': {'vote': 'accept'}}},
                    {'kialo_claim_id': '1.2', 'own': {'scheme': 'other', 'cq': '',
                                                      'target': {'claim': '1.1', 'part': 'conclusion',
                                                                 'formula': 'the thesis'}},
                     'fields': {'scheme': {'vote': 'reject', 'value': 'positive_consequences', 'why': 'a good outcome | as said'},
                                'cq': {'vote': 'reject', 'value': '', 'why': 'not a cq_answer'},
                                'target': {'vote': 'reject', 'value': {'claim': '1.1', 'instance': '1.1#1', 'part': 'conclusion',
                                                                       'formula': 'should_be_performed(a)'}, 'why': 'the thesis'}}}]}

    def test_the_replies_give_back_the_votes(self):
        import votes_from_md as M
        v = self.votes()
        r1, r2 = M.to_replies(v, 'abc123')
        got, errors, counts = M.build(self.BALLOTS, r1, r2)
        self.assertEqual(errors, [])
        self.assertEqual(got['items'], v['items'])
        self.assertEqual(counts, {'accept': 3, 'reservation': 0, 'reject': 3, 'abstain': 0})

    def test_a_reply_in_markdown_dress_is_read(self):
        import votes_from_md as M
        r1 = ('voter: gpt-A\nmodel: m\nprovider: openai\npackage: abc123\n\n## `1.1`\n- scheme: `none`\n- cq: -\n- target: -\n'
              '### 1.2\nscheme: other\ncq: -\ntarget: 1.1 | conclusion | the thesis itself\nnote: unsure of the part\n')
        r2 = ('voter: gpt-A\nmodel: m\nprovider: openai\npackage: abc123\n\n### 1.1\n* scheme: accept\n* cq: accept\n'
              '* target: accept\n### 1.2 (a reply)\nscheme: abstain | cannot tell\ncq: accept\ntarget: accept\n')
        got, errors, _ = M.build(self.BALLOTS, r1, r2)
        self.assertEqual(errors, [])
        self.assertEqual(got['items'][0]['own']['target'], '-')
        self.assertEqual(got['items'][1]['own']['target'], {'claim': '1.1', 'part': 'conclusion', 'formula': 'the thesis itself'})
        self.assertEqual(got['items'][1]['note'], 'unsure of the part')
        self.assertEqual(got['items'][1]['fields']['scheme'], {'vote': 'abstain', 'why': 'cannot tell'})

    def test_what_is_refused(self):
        import votes_from_md as M
        r1, r2 = M.to_replies(self.votes(), 'abc123')
        _, errors, _ = M.build(self.BALLOTS, r1.replace('abc123', 'zzz'), r2)
        self.assertTrue(any('package' in e for e in errors))                      # another package
        _, errors, _ = M.build(self.BALLOTS, r1, r2.replace('cq: accept', 'cq: maybe'))
        self.assertTrue(any('not accept, reservation, reject or abstain' in e for e in errors))
        _, errors, _ = M.build(self.BALLOTS, r1, r2.replace('target: reject | 1.1 | 1.1#1 | conclusion | should_be_performed(a) | the thesis',
                                                             'target: reject | 1.1 | 1.1#1'))
        self.assertTrue(errors)                                                    # a target needs its four parts
        _, errors, _ = M.build(self.BALLOTS, r1, r2.replace('### 1.2', '### 9.9'))
        self.assertTrue(any('9.9 is not a ballot' in e for e in errors) and any('1.2' in e for e in errors))
        _, errors, _ = M.build(self.BALLOTS, r1, r2.replace('voter: gpt-A', 'voter: gpt-B'))
        self.assertTrue(any('different voters' in e for e in errors))


class RealPackage(unittest.TestCase):
    HERE = os.path.dirname(os.path.abspath(__file__))
    ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))

    @unittest.skipUnless(os.path.exists(os.path.join(ROOT, 'docs', 'kialo-batch2', 'gold.json')), 'not in the WAG repository')
    def test_the_package_and_its_two_markdown_parts(self):
        import subprocess
        out = tempfile.mkdtemp()
        pkg, md = os.path.join(out, 'pkg'), os.path.join(out, 'md')
        subprocess.run([sys.executable, '-I', os.path.join(self.HERE, 'package.py'), self.ROOT, self.HERE, pkg],
                       check=True, capture_output=True)
        self.assertNotIn('rule-cases.yml', os.listdir(pkg))       # guidelines §3.1: not given to annotators
        self.assertIn('fields.py', os.listdir(pkg))               # the packaged consensus.py loads it
        for name in ('ballots.json', 'ballots-1.json', 'ballots-2.json'):   # the gold's values are apart
            self.assertNotIn('"value"', open(os.path.join(pkg, name), encoding='utf-8').read(), name)
        self.assertIn('gold-values.json', os.listdir(pkg))
        ballots = json.load(open(os.path.join(pkg, 'ballots.json'), encoding='utf-8'))
        self.assertEqual(sorted(ballots['core']), sorted(k for k in ballots['pins'] if k != 'gold-values.json'))
        subprocess.run([sys.executable, '-I', os.path.join(self.HERE, 'markdown.py'), pkg, md], check=True, capture_output=True)
        one = open(os.path.join(md, 'WAG-gold-vote-part-1.md'), encoding='utf-8').read()
        two = open(os.path.join(md, 'WAG-gold-vote-part-2.md'), encoding='utf-8').read()
        ref = open(os.path.join(md, 'WAG-gold-vote-reference.md'), encoding='utf-8').read()
        claims = one[one.index('## 4. The claims, in order'):]           # Part 1's own text, the guidelines aside
        self.assertNotIn('(primary)', claims)                            # no gold coding of any claim
        self.assertIsNone(re.search(r'\b\d+\.\d+#\d+', claims))       # no instance id: they come from the gold
        ids = {b['kialo_claim_id'] for b in ballots['ballots']}
        for text in (one[:one.index('## 3. The guidelines')], two[:two.index('## 3. The claims')]):
            self.assertFalse(set(re.findall(r'### (\d+\.\d+)', text)) & ids)   # the examples code no claim of the batch
        self.assertIn('## R7. The decisions', ref)
        self.assertNotIn('13292.', ref[ref.index('## R8.'):ref.index('## R9.')])  # the worked cases name no batch claim
        self.assertIn(ballots['package_id'], one)
        self.assertIn(ballots['package_id'], two)
        self.assertIn(open(os.path.join(pkg, 'guidelines.md'), encoding='utf-8').read().strip()[:2000], one)
        draft = json.load(open(os.path.join(pkg, 'draft.json'), encoding='utf-8'))
        for b in ballots['ballots']:
            self.assertIn(f"### {b['kialo_claim_id']}\n", one)
            self.assertIn(f"### {b['kialo_claim_id']}\n", two)
        for it in draft['items']:                                   # Part 1 shows no drafter's reasons
            n = (it.get('notes') or {}).get('text')
            if n:
                self.assertNotIn(n[:80], one, it['kialo_claim_id'])
            for inst in it.get('instances') or []:
                d = (inst.get('scheme') or {}).get('description')
                if d:
                    self.assertNotIn(d[:60], one, it['kialo_claim_id'])
            if n:
                self.assertIn(n[:80], two, it['kialo_claim_id'])     # and Part 2 shows them


class BlindContest(unittest.TestCase):
    def test_a_field_most_providers_code_otherwise_blind(self):
        own = {('c1', 'scheme'): {'a': 'rule', 'b': 'rule', 'c': 'rule', 'd': 'other'},
               ('c2', 'scheme'): {'a': 'other', 'b': 'rule', 'c': 'other', 'd': 'other'},
               ('c3', 'target'): {'a': {'claim': '1.1', 'part': 'premise', 'formula': 'words'},
                                  'b': {'claim': '1.1', 'part': 'premise', 'formula': 'other words'},
                                  'c': {'claim': '1.1', 'part': 'premise', 'formula': 'x'}}}
        providers = {'a': 'P1', 'b': 'P2', 'c': 'P3', 'd': 'P4'}
        values = {'c1': {'scheme': {'value': 'other'}}, 'c2': {'scheme': {'value': 'other'}},
                  'c3': {'target': {'value': {'claim': '1.1', 'instance': '1.1#2', 'part': 'premise', 'formula': 'f(a)'}}}}
        got = C.contested_blind(values, own, providers)
        self.assertEqual(got, {('c1', 'scheme'): (3, 4)})          # c2: 1 of 4 differ; c3: same claim and part


class SharedNormaliser(unittest.TestCase):
    # fields.py, the six fields' one normaliser, shared by consensus.py and the vote calibration (the external
    # findings' E5, 5 December 2026: the calibration had scored one voter's "13292.7#1" targets as wrong).
    F = C._fields
    GOLD = {'claim': '13292.7', 'instance': '13292.7#2', 'part': 'premise', 'formula': 'f(a)'}

    def test_its_version(self):
        self.assertEqual(self.F.NORMALISER, 'wag-six-fields/1')
        self.assertEqual(self.F.FIELDS, ('scheme', 'fit', 'role', 'polarity', 'cq', 'target'))

    def test_a_target_by_its_claim_without_its_instance_and_its_part(self):
        self.assertEqual(self.F.norm('target', {'claim': ' 13292.7#1 ', 'part': 'premise ', 'formula': 'g(b)'}),
                         ('13292.7', 'premise'))
        self.assertTrue(C.same_value('target', {'claim': '13292.7#1', 'part': 'premise', 'formula': 'other words'}, self.GOLD))
        self.assertFalse(C.same_value('target', {'claim': '13292.7#1', 'part': 'conclusion'}, self.GOLD))
        self.assertFalse(C.same_value('target', {'claim': '13292.70', 'part': 'premise'}, self.GOLD))
        for none in ('-', None, {'claim': None, 'instance': None, 'part': None, 'formula': None}):
            self.assertEqual(self.F.norm('target', none), ('-',))
        # Four providers' "#1" targets at the gold's claim and part do not contest it.
        own = {('c1', 'target'): {k: {'claim': '13292.7#1', 'part': 'premise', 'formula': k} for k in 'abcd'}}
        self.assertEqual(C.contested_blind({'c1': {'target': {'value': self.GOLD}}}, own, {k: k for k in 'abcd'}), {})

    def test_no_question(self):
        for blank in (None, '', '-', 'none'):
            self.assertEqual(self.F.norm('cq', blank), '', blank)
            self.assertTrue(C.same_value('cq', blank, ''), blank)
        self.assertFalse(C.same_value('cq', '', 'CQ:likelihood'))
        self.assertFalse(C.same_value('cq', '-', '28 CQ1'))
        self.assertTrue(C.same_value('cq', ' CQ:likelihood ', 'CQ:likelihood'))

    def test_other_fields_by_their_text_stripped(self):
        self.assertTrue(C.same_value('scheme', ' analogy ', 'analogy'))
        self.assertFalse(C.same_value('scheme', 'Analogy', 'analogy'))       # case counts
        self.assertIsNone(self.F.norm('role', None))

    def test_an_accepted_reading_counts_as_the_same(self):
        # As 13292.141 in gold v1: question 28 CQ1, or the accepted reading (D115) 14 CQ1 at 13292.2#1's premise.
        self.assertFalse(C.same_value('cq', '14 CQ1', '28 CQ1'))
        self.assertTrue(C.same_value('cq', '14 CQ1', '28 CQ1', ['14 CQ1']))
        self.assertFalse(C.same_value('cq', '33 CQ1', '28 CQ1', ['14 CQ1']))
        # As 13292.127: the exception of 13292.1#2, or the accepted reading at 13292.115#1's.
        gold = {'claim': '13292.1', 'instance': '13292.1#2', 'part': 'exception', 'formula': 'f(a)'}
        reading = {'claim': '13292.115', 'instance': '13292.115#1', 'part': 'exception', 'formula': 'h(a)',
                   'cq': 'CQ:bad_outweighs'}
        mine = {'claim': '13292.115#1', 'part': 'exception', 'formula': 'words'}
        self.assertFalse(C.same_value('target', mine, gold))
        self.assertTrue(C.same_value('target', mine, gold, [reading]))
        self.assertTrue(C.same_value('target', mine, gold, (reading,)))

    def test_consensus_loads_the_fields_py_beside_it(self):
        # By its path, as the batch's scripts load gojson.py (GJ1): a module named fields loaded elsewhere is not
        # used, and the load leaves none in sys.modules.
        d = tempfile.mkdtemp()
        here = os.path.dirname(os.path.abspath(__file__))
        for name in ('consensus.py', 'check_votes.py', 'fields.py'):
            shutil.copyfile(os.path.join(here, name), os.path.join(d, name))
        with open(os.path.join(d, 'fields.py'), 'a', encoding='utf-8') as fh:
            fh.write("NORMALISER = 'the copy'\n")
        sentinel, path = type(sys)('fields'), list(sys.path)
        sys.modules['fields'] = sentinel
        try:
            spec = importlib.util.spec_from_file_location('consensus_copy', os.path.join(d, 'consensus.py'))
            copy = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(copy)
            self.assertEqual(copy._fields.NORMALISER, 'the copy')
            self.assertEqual(C._fields.NORMALISER, 'wag-six-fields/1')
            self.assertIs(sys.modules['fields'], sentinel)
            self.assertNotIn('wag_fields', sys.modules)
        finally:
            sys.modules.pop('fields', None)
            sys.path[:] = path


class EndToEnd(unittest.TestCase):
    def test_the_command_line(self):
        d = tempfile.mkdtemp()
        ballots = {'format': 'wag-ballots/1', 'pins': {'gold.json': 'g'}, 'ballots': [
            {'kialo_claim_id': f'c{i}', 'verified_by_a_person': i == 0, 'fields': {'scheme': {'value': 'x'}, 'fit': {'value': 'y'}}}
            for i in range(30)]}
        bp = os.path.join(d, 'ballots.json')
        json.dump(ballots, open(bp, 'w'))
        os.makedirs(os.path.join(d, 'votes'))
        rng = random.Random(7)
        for k in range(4):
            items = [{'kialo_claim_id': f'c{i}', 'own': {'scheme': 'x', 'fit': 'reconstructed'},
                      'fields': {f: {'vote': 'accept' if (i % 7 or rng.random() < 0.1) else 'reject',
                                     'value': {'scheme': 'z', 'fit': 'explicit'}[f], 'why': 'w'} for f in ('scheme', 'fit')}}
                     for i in range(30)]
            json.dump({'format': 'wag-votes/1', 'voter': {'name': f'v{k}', 'model': f'm{k}', 'provider': 'p', 'drafted': False},
                       'pins': ballots['pins'],
                       'items': items}, open(os.path.join(d, 'votes', f'v{k}.json'), 'w'))
        out = os.path.join(d, 'consensus.json')
        C.main([bp, os.path.join(d, 'votes'), out, '--drafter-provider', 'q'])
        doc = json.load(open(out))
        self.assertEqual(doc['status']['c0'], 'verified by a person')
        self.assertEqual(doc['items']['c7']['scheme']['decision'], 'redraft')
        self.assertEqual(doc['status']['c1'], 'verified by consensus')
        self.assertEqual(doc['clamped'], 2)
        self.assertEqual(len(doc['voters']), 4)
        # The same four files as sub-agents of one model are one voter, and the one voter cannot redraft c7 alone.
        for k in range(4):
            f = os.path.join(d, 'votes', f'v{k}.json')
            v = json.load(open(f))
            v['voter']['model'] = 'm'
            json.dump(v, open(f, 'w'))
        C.main([bp, os.path.join(d, 'votes'), out, '--drafter-provider', 'q'])
        doc = json.load(open(out))
        self.assertEqual(list(doc['voters']), ['p/m (4 sub-agents)'])
        self.assertEqual(doc['items']['c7']['scheme']['decision'], 'to a person')
        C.main([bp, os.path.join(d, 'votes'), out, '--separate', '--drafter-provider', 'q'])
        self.assertEqual(len(json.load(open(out))['voters']), 4)
        # D137: with the drafter's provider named, a field no other provider voted on is not accepted.
        for k in range(4):
            f = os.path.join(d, 'votes', f'v{k}.json')
            v = json.load(open(f))
            v['voter']['model'] = f'm{k}'
            json.dump(v, open(f, 'w'))
        C.main([bp, os.path.join(d, 'votes'), out, '--drafter-provider', 'p'])
        doc = json.load(open(out))
        self.assertEqual(doc['items']['c1']['scheme']['decision'], 'awaits another provider')
        self.assertEqual(doc['status']['c1'], 'awaits another provider')
        self.assertEqual(doc['items']['c7']['scheme']['decision'], 'redraft')
        C.main([bp, os.path.join(d, 'votes'), out, '--drafter-provider', 'q', '--audit-sample', '5', '--seed', '2026-12-04'])
        doc = json.load(open(out))
        self.assertEqual(doc['status']['c1'], 'verified by consensus')
        a = doc['audit_sample']
        self.assertEqual((a['seed'], len(a['items'])), ('2026-12-04', 5))
        self.assertTrue(all(doc['status'][c] == 'verified by consensus' for c in a['items']))
        C.main([bp, os.path.join(d, 'votes'), out, '--drafter-provider', 'q', '--audit-sample', '5', '--seed', '2026-12-04'])
        self.assertEqual(json.load(open(out))['audit_sample'], a)          # the same seed draws the same sample
        with self.assertRaises(SystemExit):
            C.main([bp, os.path.join(d, 'votes'), out, '--audit-sample', '5', '--drafter-provider', 'q'])
        # Version 2: a reservation or an abstention sends a field the model would accept to a person.
        f = os.path.join(d, 'votes', 'v0.json')
        v = json.load(open(f))
        v['items'][1]['fields']['scheme'] = {'vote': 'reservation', 'value': 'z', 'why': 'w'}
        v['items'][2]['fields']['scheme'] = {'vote': 'abstain', 'why': 'w'}
        json.dump(v, open(f, 'w'))
        C.main([bp, os.path.join(d, 'votes'), out, '--drafter-provider', 'q'])
        doc = json.load(open(out))
        self.assertEqual(doc['items']['c1']['scheme']['decision'], 'to a person')
        self.assertEqual(doc['items']['c2']['scheme']['decision'], 'to a person')
        self.assertEqual(doc['items']['c3']['scheme']['decision'], 'accept')
        self.assertEqual(doc['items']['c1']['scheme']['held']['v0']['vote'], 'reservation')
        # A lone reject among accepts goes to the person too, whatever the posterior.
        v = json.load(open(f))
        v['items'][3]['fields']['scheme'] = {'vote': 'reject', 'value': 'z', 'why': 'w'}
        json.dump(v, open(f, 'w'))
        C.main([bp, os.path.join(d, 'votes'), out, '--drafter-provider', 'q'])
        self.assertEqual(json.load(open(out))['items']['c3']['scheme']['decision'], 'to a person')


if __name__ == '__main__':
    unittest.main()
