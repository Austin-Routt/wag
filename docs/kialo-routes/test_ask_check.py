"""Tests of the scheme key and its check (ask_check.py; docs/kialo-protocol.md, K26).

    python3 -I docs/kialo-routes/test_ask_check.py
"""
import contextlib, hashlib, io, json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import ask_check as A  # noqa: E402
import shutil  # noqa: E402
import yaml  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
B2 = os.path.join(ROOT, 'docs', 'kialo-batch2')
WALTON = os.path.join(ROOT, 'wag', 'data', 'annotation', 'walton.yml')
sha = lambda s: hashlib.sha256(s.encode('utf-8')).hexdigest()


def path_to(K, scheme):
    """A path of the key that reaches a family holding the scheme, by search from the start."""
    todo = [(K['start'], [])]
    seen = set()
    while todo:
        node, p = todo.pop(0)
        if node in seen:
            continue
        seen.add(node)
        for a in ('yes', 'no'):
            nxt = K['nodes'][node]['if_' + a]
            q = p + [{'node': node, 'answer': a}]
            if isinstance(nxt, dict):
                if scheme in nxt['schemes']:
                    return q
            else:
                todo.append((nxt, q))
    return None


def reference_constructed(K, G):
    """Review B's reference-constructed replies (the reviews of revision 3: B key W1, audit/key/audit_key.py): for each
    reference record, the key's largest family that holds its primary scheme, by the path B's walk of the key gives
    it, and the first scheme of that family other than the reference's, where it has one. They agree by family on
    every claim, and exactly only where the family holds the reference's scheme alone. {claim: (path, scheme)}"""
    paths = {}

    def visit(node, steps):
        for a in ('yes', 'no'):
            p = steps + [{'node': node, 'answer': a}]
            nxt = K['nodes'][node]['if_' + a]
            if isinstance(nxt, dict):
                paths[node + '/' + a] = (p, nxt['schemes'])
            else:
                visit(nxt, p)
    visit(K['start'], [])
    ends = {}
    for edge, (_, schemes) in paths.items():
        for s in schemes:
            ends.setdefault(s, []).append(edge)
    out = {}
    for it in G['items']:
        s = A.primary_scheme(it)
        path, family = paths[max(ends[s], key=lambda e: len(paths[e][1]))]
        out[it['kialo_claim_id']] = (path, next((x for x in family if x != s), s))
    return out


def steps(*pairs):
    return [{'node': n, 'answer': a} for n, a in pairs]


# The key's version 2 (D148; the reviews of revision 3: A's key study, B E9, key E1 and E2; verifier V3): its
# regression items, each with the path its record implies. Up to the outcome, every item but 13292.233 answers alike:
# its inference argues (k0); it is the claim's own argument, or the larger argument of a fragment, not a step past an
# attack's own argument (k0a); it rests on no source (k1); it concludes a verdict on an action (k17), by no weighing
# (k18) and no finding out first (k18a); it says of no other course that it reaches the goal better (k18c, D089); it
# turns on an outcome (k18b).
TO_THE_OUTCOME = steps(('k0', 'yes'), ('k0a', 'no'), ('k1', 'no'), ('k17', 'yes'), ('k18', 'no'), ('k18a', 'no'),
                       ('k18c', 'no'), ('k18b', 'yes'))
# A harm the action prevents (k22 no, k26 yes), which neither frightens (k27) nor happens anyway (k28), and falls on
# others, not on the one who acts (k28a, OC13): positive consequences. A's three readers took the prudential leaf.
HARM_TO_OTHERS = TO_THE_OUTCOME + steps(('k22', 'no'), ('k26', 'yes'), ('k27', 'no'), ('k28', 'no'), ('k28a', 'no'))
# A good the action brings about (k22), to no one in need (k23), not only possible (k24), argued from it alone (k25
# no: a proposal with a purpose, guidelines §5 item 4) or from the agent's goal (k25 yes).
GOOD_OUTCOME = TO_THE_OUTCOME + steps(('k22', 'yes'), ('k23', 'no'), ('k24', 'no'), ('k25', 'no'))
FROM_THE_GOAL = TO_THE_OUTCOME + steps(('k22', 'yes'), ('k23', 'no'), ('k24', 'no'), ('k25', 'yes'))
REGRESSION = {
    # OC13 (A's .115, .45, .147, .194).
    '13292.115': HARM_TO_OTHERS, '13292.45': HARM_TO_OTHERS, '13292.147': HARM_TO_OTHERS, '13292.194': HARM_TO_OTHERS,
    # The unit (A's .11 and .233): a fragment's inference is the larger argument it states a premise of, 13292.118's
    # practical reasoning; an attack whose own argument stops a step short is walked at the unsaid step, which is no
    # bridge that walton.yml names (k0a yes, k0b no): other.
    '13292.11': FROM_THE_GOAL,
    '13292.233': steps(('k0', 'yes'), ('k0a', 'yes'), ('k0b', 'no')),
    # D089 (V3's .104, .123, .190): another course, or an amended action, put forward with no comparison of means:
    # argued by its own good outcome. All six readers of both reviews took better_means on .104 and .123.
    '13292.104': GOOD_OUTCOME, '13292.123': GOOD_OUTCOME, '13292.190': GOOD_OUTCOME,
    # The consequence route for a conclusion that is not about an action, beyond the nine: 13292.3 backs a premise
    # good(X) by the end X serves (k17 no, k17a and k17b yes), which version 1 could not reach.
    '13292.3': steps(('k0', 'yes'), ('k0a', 'no'), ('k1', 'no'), ('k17', 'no'), ('k17a', 'yes'), ('k17b', 'yes')),
}


class Key(unittest.TestCase):
    def setUp(self):
        self.K = A.load_key()

    def test_version_2_states_its_unit(self):
        self.assertEqual(self.K.get('version'), 2)
        self.assertIn("the record's primary one: the step that reaches the claim's target", self.K['unit'])
        self.assertIn('a secondary inference only when the task names it', self.K['unit'])

    def test_the_regression_items_reach_the_reference_by_the_path_their_record_implies(self):
        G = {it['kialo_claim_id']: it for it in A.read_json(os.path.join(B2, 'gold.json'))['items']}
        for cid, path in REGRESSION.items():
            with self.subTest(claim=cid):
                leaf, why = A.walk(self.K, path)
                self.assertIsNone(why, cid)
                self.assertIn(A.primary_scheme(G[cid]), leaf)
        # What each path reads in its record.
        def own(cid):
            return next(i for i in G[cid]['instances'] if i.get('primary'))
        for cid in ('13292.115', '13292.45', '13292.147', '13292.194'):
            # Positive consequences (33.1), which OC13 gives a harm averted for others, not the prudential form (33.4);
            # a pro or an amended action, no attack (k0a).
            self.assertEqual(own(cid)['scheme']['walton_id'], 'positive_consequences', cid)
            self.assertTrue(G[cid]['role']['polarity'] == 'for' or G[cid]['role']['kind'] == 'action_amendment', cid)
        # 13292.11 is a fragment backing 13292.118's premise; that argument is practical reasoning from the goal.
        self.assertEqual((own('13292.11')['scheme']['fit'], G['13292.11']['role']['kind']), ('fragment', 'premise_backing'))
        self.assertEqual(G['13292.11']['target']['actual']['instance'], '13292.118#1')
        self.assertEqual(own('13292.118')['scheme']['walton_id'], 'practical_reasoning2')
        # 13292.233 attacks a premise; its own argument (a secondary instance) concludes a premise of its Other step.
        r, step = G['13292.233']['role'], own('13292.233')
        self.assertEqual((r['polarity'], step['scheme']['walton_id'], step['scheme']['fit']), ('against', 'other', 'reconstructed'))
        premises = {p['formula'] for p in step['premises']}
        self.assertTrue(any(i['conclusion']['formula'] in premises for i in G['13292.233']['instances'] if not i.get('primary')))
        for cid in ('13292.104', '13292.123', '13292.190'):
            # An amended action or another course, which no instance says reaches the goal better (no better_means),
            # argued by its own outcome: should_be_performed of an action that is not its target's.
            self.assertEqual(G[cid]['role']['kind'], 'action_amendment', cid)
            self.assertFalse([i for i in G[cid]['instances'] if i['scheme']['walton_id'] == 'better_means'], cid)
            self.assertNotEqual(own(cid)['conclusion']['formula'], G[cid]['target']['actual']['formula'].lstrip('¬'), cid)
        # 13292.3 backs a premise with an evaluation of a thing, not a verdict on an action.
        self.assertEqual(G['13292.3']['role']['kind'], 'premise_backing')
        self.assertTrue(own('13292.3')['conclusion']['formula'].startswith('good('))

    def test_every_reference_resolves_and_every_node_is_reached(self):
        N = self.K['nodes']
        refs = {n[b] for n in N.values() for b in ('if_yes', 'if_no') if not isinstance(n[b], dict)}
        self.assertEqual(refs - set(N), set())
        self.assertEqual(set(N) - refs - {self.K['start']}, set())
        for nid, n in N.items():
            self.assertEqual(set(n), {'ask', 'if_yes', 'if_no'}, nid)  # a bare yes or no key would be YAML's boolean

    def test_every_scheme_of_walton_yml_is_in_some_family(self):
        ids = {s['id'] for s in A.read_yaml(WALTON)['argument_schemes']}
        leaves = {s for n in self.K['nodes'].values() for b in ('if_yes', 'if_no') if isinstance(n[b], dict) for s in n[b]['schemes']}
        self.assertEqual(ids - leaves, set())
        self.assertEqual(leaves - ids - {'none', 'other'}, set())

    def test_every_scheme_of_the_gold_is_reachable(self):
        G = A.read_json(os.path.join(B2, 'gold.json'))
        for it in G['items']:
            s = A.primary_scheme(it)
            self.assertIsNotNone(path_to(self.K, s), (it['kialo_claim_id'], s))

    def test_the_key_has_no_cycle(self):
        N = self.K['nodes']

        def depth(n, stack):
            self.assertNotIn(n, stack)
            for b in ('if_yes', 'if_no'):
                if not isinstance(N[n][b], dict):
                    depth(N[n][b], stack | {n})
        depth(self.K['start'], frozenset())


class Walk(unittest.TestCase):
    def setUp(self):
        self.K = A.load_key()

    def test_a_path_that_follows_the_key_reaches_its_family(self):
        p = path_to(self.K, 'negative_consequences')
        leaf, why = A.walk(self.K, p)
        self.assertIsNone(why)
        self.assertIn('negative_consequences', leaf)

    def test_a_path_that_skips_a_question_or_runs_on_is_refused(self):
        p = path_to(self.K, 'positive_consequences')
        self.assertIsNone(A.walk(self.K, p[:1] + p[2:])[0])
        self.assertIsNone(A.walk(self.K, p + [{'node': 'k0', 'answer': 'yes'}])[0])
        self.assertIsNone(A.walk(self.K, p[:-1])[0])
        bad = [dict(s) for s in p]
        bad[0]['answer'] = 'maybe'
        self.assertIsNone(A.walk(self.K, bad)[0])
        self.assertIsNone(A.walk(self.K, [])[0])


class TaskAndScore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.items = A.read_json(os.path.join(B2, 'items.json'))['items']
        system = 'the annotators\' system prompt'
        self.prompts = {'format': 'wag-first-pass-prompts/1', 'dataset': 'kialo-13292-batch2', 'system': system,
                        'system_sha256': sha(system),
                        'items': [{'kialo_claim_id': it['kialo_claim_id'],
                                   'prompt': 'The discussion: …\n\nAnnotate this claim:\n```json\n{"kialo_claim_id": "%s"}\n```\n' % it['kialo_claim_id']}
                                  for it in self.items]}
        self.apf = os.path.join(self.tmp, 'prompts.json')
        A.write_json(self.apf, self.prompts)
        self.task = os.path.join(self.tmp, 'task.json')
        self.assertEqual(A.main(['task', B2, self.apf, '--out', self.task, '--claims', '13292.7,13292.2,13292.3']), 0)
        self.T = A.read_json(self.task)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def replies(self, answers, T=None):
        """A replies file of the task (or of T), with a reply for each (claim, path, scheme)."""
        T = T or self.T
        out = {}
        for cid, path, scheme in answers:
            text = json.dumps({'id': cid, 'path': path, 'scheme': scheme, 'why': '…'})
            prompt = next(it['prompt'] for it in T['items'] if it['id'] == cid)
            out[cid] = {'text': text, 'sha256': sha(text), 'prompt_sha256': sha(prompt), 'origin': 'test', 'source': 'kit-file'}
        R = {'format': 'wag-route-replies/2', 'dataset': T['dataset'], 'system_sha256': T['system_sha256'], 'replies': out}
        p = os.path.join(self.tmp, 'replies.json')
        A.write_json(p, R)
        return p

    def score(self, task, rp, *more):
        """ask_check.py score on the gold's records, with more arguments: its report and what it printed."""
        out = os.path.join(self.tmp, 'report.json')
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            self.assertEqual(A.main(['score', task, rp, os.path.join(B2, 'gold.json'), *more, '--out', out]), 0)
        return A.read_json(out), printed.getvalue()

    # W8 (D148; the reviews of revision 3: A's key study, B E9, key W1; verifier V3): the scheme check is advisory. It
    # routes nothing and sets no bound, and reports exact agreement beside family agreement, each of every claim
    # assigned, a claim with no reply or an invalid reply included.
    def test_w8_family_and_exact_agreement_reported_apart(self):
        # B's fixture, every claim of the reference: it agrees by family on all 50 and exactly where the family holds
        # the reference's scheme alone; on the key of revision 3, B found family 50 and exact 30.
        task = os.path.join(self.tmp, 'task-all.json')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(A.main(['task', B2, self.apf, '--out', task]), 0)
        T = A.read_json(task)
        G = A.read_json(os.path.join(B2, 'gold.json'))
        made = reference_constructed(A.load_key(), G)
        exact = sum(made[it['kialo_claim_id']][1] == A.primary_scheme(it) for it in G['items'])
        self.assertEqual((len(made), exact), (50, 30))
        rep, printed = self.score(task, self.replies([(c, p, s) for c, (p, s) in made.items()], T),
                                  '--gold', os.path.join(B2, 'gold.json'))
        want = {'assigned': 50, 'family': 50, 'exact': 30}
        self.assertEqual(rep['agreement'], {'records': want, 'gold': want})
        self.assertIn('with the records, of the 50 claims assigned: the family 50, the exact scheme 30', printed)
        self.assertIn('with the gold, of the 50 claims assigned: the family 50, the exact scheme 30', printed)

    def test_w8_every_claim_assigned_is_in_the_denominator(self):
        # One reply agrees, one is invalid, one claim has no reply: 1 of 3, by family and exactly.
        K = A.load_key()
        G = {it['kialo_claim_id']: it for it in A.read_json(os.path.join(B2, 'gold.json'))['items']}
        g7 = A.primary_scheme(G['13292.7'])
        rp = self.replies([('13292.7', path_to(K, g7), g7), ('13292.3', path_to(K, 'sign')[:-1], 'sign')])
        rep, printed = self.score(self.task, rp, '--gold', os.path.join(B2, 'gold.json'))
        self.assertEqual(rep['counts'], {'agrees': 1, 'differs': 0, 'invalid': 1, 'no reply': 1, 'no record': 0})
        want = {'assigned': 3, 'family': 1, 'exact': 1}
        self.assertEqual(rep['agreement'], {'records': want, 'gold': want})
        self.assertIn('with the records, of the 3 claims assigned: the family 1, the exact scheme 1', printed)

    def test_w8_advisory_it_routes_nothing(self):
        K = A.load_key()
        rp = self.replies([('13292.2', path_to(K, 'expert_opinion'), 'expert_opinion')])
        rep, printed = self.score(self.task, rp)
        self.assertEqual(rep['advisory'], 'advisory (D148): routes nothing and sets no bound')
        self.assertIn('advisory (D148): routes nothing and sets no bound', printed.splitlines())
        self.assertNotIn('a claim for the reviewer', A.__doc__)

    def test_the_task_asks_no_annotation_and_carries_the_key(self):
        self.assertEqual({it['id'] for it in self.T['items']}, {'13292.7', '13292.2', '13292.3'})
        for it in self.T['items']:
            self.assertNotIn('Annotate this claim', it['prompt'])
            self.assertIn('The claim:', it['prompt'])
        self.assertIn('k0.', self.T['system'])
        self.assertEqual(self.T['reply_key'], 'scheme')

    def test_the_task_carries_the_keys_unit(self):
        # The key's version 2 states what its walk classifies; version 1's task asked for "the reason the claim
        # itself gives", where the guidelines make primary the step that reaches the target (V3).
        self.assertIn(' '.join(A.load_key()['unit'].split()), ' '.join(self.T['system'].split()))
        self.assertNotIn('the reason the claim itself gives', self.T['system'])

    def test_prompts_of_another_folder_are_refused(self):
        P = dict(self.prompts, items=self.prompts['items'][:-1])
        bad = os.path.join(self.tmp, 'other.json')
        A.write_json(bad, P)
        with self.assertRaises(SystemExit):
            A.main(['task', B2, bad, '--out', os.path.join(self.tmp, 'x.json')])

    def test_score_counts_agreement_difference_and_an_invalid_path(self):
        K = A.load_key()
        G = {it['kialo_claim_id']: it for it in A.read_json(os.path.join(B2, 'gold.json'))['items']}
        g7 = A.primary_scheme(G['13292.7'])
        rp = self.replies([
            ('13292.7', path_to(K, g7), g7),                                   # agrees with the record and the gold
            ('13292.2', path_to(K, 'expert_opinion'), 'expert_opinion'),       # differs, unless the gold's is in its family
            ('13292.3', path_to(K, 'sign')[:-1], 'sign'),                       # the path stops short: invalid
        ])
        out = os.path.join(self.tmp, 'report.json')
        self.assertEqual(A.main(['score', self.task, rp, os.path.join(B2, 'gold.json'), '--gold', os.path.join(B2, 'gold.json'), '--out', out]), 0)
        rep = A.read_json(out)
        v = {r['claim']: r['verdict'] for r in rep['claims']}
        self.assertEqual(v['13292.7'], 'agrees')
        self.assertEqual(v['13292.3'], 'invalid')
        g2 = A.primary_scheme(G['13292.2'])
        self.assertEqual(v['13292.2'], 'agrees' if g2 in ('expert_opinion', 'credible_source') else 'differs')
        self.assertEqual(rep['counts']['invalid'], 1)

    def test_a_reply_edited_after_import_is_invalid(self):
        K = A.load_key()
        rp = self.replies([('13292.7', path_to(K, 'analogy'), 'analogy')])
        R = A.read_json(rp)
        R['replies']['13292.7']['text'] = R['replies']['13292.7']['text'].replace('analogy', 'sign')
        A.write_json(rp, R)
        out = os.path.join(self.tmp, 'r2.json')
        A.main(['score', self.task, rp, os.path.join(B2, 'gold.json'), '--out', out])
        self.assertEqual({r['claim']: r['verdict'] for r in A.read_json(out)['claims']}['13292.7'], 'invalid')

    def test_a_fenced_reply_is_read(self):
        obj = A.json_object('Here it is:\n```json\n{"id": "x", "scheme": "sign"}\n```\n')
        self.assertEqual(obj['scheme'], 'sign')


if __name__ == '__main__':
    unittest.main(verbosity=1)
