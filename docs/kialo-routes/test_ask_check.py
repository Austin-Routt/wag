"""Tests of the scheme key and its check (ask_check.py; docs/kialo-protocol.md, K26).

    python3 -I docs/kialo-routes/test_ask_check.py
"""
import hashlib, json, os, sys, tempfile, unittest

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


class Key(unittest.TestCase):
    def setUp(self):
        self.K = A.load_key()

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

    def replies(self, answers):
        """A replies file of the task, with a reply for each (claim, path, scheme)."""
        out = {}
        for cid, path, scheme in answers:
            text = json.dumps({'id': cid, 'path': path, 'scheme': scheme, 'why': '…'})
            prompt = next(it['prompt'] for it in self.T['items'] if it['id'] == cid)
            out[cid] = {'text': text, 'sha256': sha(text), 'prompt_sha256': sha(prompt), 'origin': 'test', 'source': 'kit-file'}
        R = {'format': 'wag-route-replies/2', 'dataset': self.T['dataset'], 'system_sha256': self.T['system_sha256'], 'replies': out}
        p = os.path.join(self.tmp, 'replies.json')
        A.write_json(p, R)
        return p

    def test_the_task_asks_no_annotation_and_carries_the_key(self):
        self.assertEqual({it['id'] for it in self.T['items']}, {'13292.7', '13292.2', '13292.3'})
        for it in self.T['items']:
            self.assertNotIn('Annotate this claim', it['prompt'])
            self.assertIn('The claim:', it['prompt'])
        self.assertIn('k0.', self.T['system'])
        self.assertEqual(self.T['reply_key'], 'scheme')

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
