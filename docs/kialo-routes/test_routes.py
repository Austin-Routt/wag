"""Tests of the package and Markdown routes (docs/kialo-protocol.md, K28): python3 -I test_routes.py

They check that both kits carry the API route's prompts unchanged, that the importer and the relay
read replies as they say, and, end to end, that gold v1's own records sent through the Markdown
route and replayed by `wag-llm annotate` agree with the gold on every field (needs Go; skipped without it).
"""
import json, os, re, shutil, subprocess, sys, tempfile, unittest
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import kits, import_replies, relay

GO = shutil.which('go')


def prompts(tmp):
    """The built-in 13292 dataset's first-pass prompts, from `wag-llm prompts`, or a made-up set without Go."""
    out = os.path.join(tmp, 'prompts.json')
    if GO:
        subprocess.run([GO, 'run', './cmd/wag-llm', 'prompts', '--dataset', 'kialo-13292-batch2', '--out', out],
                       cwd=os.path.join(REPO, 'wag'), check=True, capture_output=True)
    else:
        system = 'S' * 5000 + '\n' + 'line\n' * 4000
        P = {'format': 'wag-first-pass-prompts/1', 'dataset': 'made-up', 'annotation_format': 'wag-annotation/2', 'system': system,
             'system_sha256': kits.sha(system), 'items': [{'kialo_claim_id': '1.%d' % i, 'prompt': 'claim %d\n```json\n{"kialo_claim_id": "1.%d"}\n```\n' % (i, i)} for i in range(1, 12)]}
        json.dump(P, open(out, 'w'))
    return out


def between(text, start, end):
    return re.findall(re.escape(start) + r'\n(.*?)\n?' + re.escape(end), text, re.S)


class Kits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.pfile = prompts(cls.tmp)
        cls.P = json.load(open(cls.pfile))
        kits.main([cls.pfile, os.path.join(cls.tmp, 'kit'), '--max-kb', '40', '--claims-per-part', '5'])
        cls.kit = os.path.join(cls.tmp, 'kit')

    def test_the_package_carries_the_prompts_unchanged(self):
        d = os.path.join(self.kit, 'package')
        self.assertEqual(open(os.path.join(d, 'SYSTEM.md'), encoding='utf-8').read(), self.P['system'])
        files = sorted(os.listdir(os.path.join(d, 'items')))
        self.assertEqual(len(files), len(self.P['items']))
        for f, it in zip(files, self.P['items']):
            self.assertEqual(open(os.path.join(d, 'items', f), encoding='utf-8').read(), it['prompt'], f)
        m = json.load(open(os.path.join(d, 'MANIFEST.json')))
        self.assertEqual(m['system_sha256'], self.P['system_sha256'])
        for rel, h in m['files'].items():
            self.assertEqual(kits.hashlib.sha256(open(os.path.join(d, rel), 'rb').read()).hexdigest(), h, rel)

    def test_the_markdown_parts_rebuild_the_prompts(self):
        d = os.path.join(self.kit, 'markdown')
        names = sorted(f for f in os.listdir(d) if re.match(r'\d\d-', f))
        sysparts = [n for n in names if '-SYSTEM-' in n]
        rebuilt = ''
        for i, n in enumerate(sysparts, 1):
            t = open(os.path.join(d, n), encoding='utf-8').read()
            self.assertLessEqual(len(t.encode('utf-8')), 40 * 1024, n)
            body = t.split('<<<SYSTEM PART %d\n' % i, 1)[1].rsplit('SYSTEM PART %d>>>\n' % i, 1)[0]
            rebuilt += body
        self.assertEqual(rebuilt.rstrip('\n'), self.P['system'].rstrip('\n'))
        got = {}
        for n in names:
            if '-CLAIMS-' in n:
                t = open(os.path.join(d, n), encoding='utf-8').read()
                for m in re.finditer(r'<<<CLAIM (\S+)\n(.*?)\nCLAIM \1>>>', t, re.S):
                    got[m.group(1)] = m.group(2)
        self.assertEqual(list(got), [it['kialo_claim_id'] for it in self.P['items']])
        for it in self.P['items']:
            self.assertEqual(got[it['kialo_claim_id']], it['prompt'].rstrip('\n'))

    def test_a_prompt_file_that_is_not_wag_llms_is_refused(self):
        bad = os.path.join(self.tmp, 'bad.json')
        json.dump(dict(self.P, system_sha256='0' * 64), open(bad, 'w'))
        with self.assertRaises(SystemExit):
            kits.main([bad, os.path.join(self.tmp, 'k2')])


class Importer(unittest.TestCase):
    def test_fenced_blocks_last_reply_wins_and_gaps_are_listed(self):
        tmp = tempfile.mkdtemp()
        P = {'dataset': 'd', 'system_sha256': 'x', 'items': [{'kialo_claim_id': c} for c in ('1.1', '1.2', '1.3')]}
        json.dump(P, open(os.path.join(tmp, 'p.json'), 'w'))
        chat = ('```json\n{"kialo_claim_id": "1.1", "v": 1}\n```\ntext\n```json\n{"kialo_claim_id": "1.1", "v": 2}\n```\n'
                '```json\n{"kialo_claim_id": "9.9"}\n```\n```json\n{not json}\n```\n```\n{"no_id": true}\n```\n')
        open(os.path.join(tmp, 'chat.md'), 'w').write(chat)
        os.makedirs(os.path.join(tmp, 'replies'))
        json.dump({'kialo_claim_id': '1.2', 'v': 3}, open(os.path.join(tmp, 'replies', '1.2.json'), 'w'))
        out = os.path.join(tmp, 'r.json')
        import_replies.main([os.path.join(tmp, 'p.json'), out, '--name', 'n', '--model', 'm', '--provider', 'p',
                             os.path.join(tmp, 'chat.md'), os.path.join(tmp, 'replies')])
        r = json.load(open(out))
        self.assertEqual(json.loads(r['replies']['1.1']['text'])['v'], 2)
        self.assertEqual(json.loads(r['replies']['1.2']['text'])['v'], 3)
        self.assertEqual(r['missing'], ['1.3'])
        self.assertEqual(r['extra'], ['9.9'])
        self.assertEqual(r['answered_twice'], ['1.1'])
        self.assertEqual(len(r['unparsed']), 2)
        self.assertEqual(r['annotator'], {'name': 'n', 'model': 'm', 'provider': 'p'})


class Relay(unittest.TestCase):
    def test_it_serves_the_claims_reply_and_fails_on_a_missing_one(self):
        tmp = tempfile.mkdtemp()
        json.dump({'replies': {'1.2': {'text': '{"kialo_claim_id": "1.2"}', 'model': 'm'}}}, open(os.path.join(tmp, 'r.json'), 'w'))
        def call(cid):
            req = json.dumps({'system': 's', 'messages': [{'role': 'user', 'content': 'The discussion ... "kialo_claim_id": "%s" ...' % cid}]})
            return subprocess.run([sys.executable, '-I', os.path.join(HERE, 'relay.py'), os.path.join(tmp, 'r.json')],
                                  input=req, capture_output=True, text=True)
        ok = call('1.2')
        self.assertEqual(ok.returncode, 0)
        self.assertEqual(json.loads(ok.stdout)['text'], '{"kialo_claim_id": "1.2"}')
        self.assertEqual(call('1.3').returncode, 1)


@unittest.skipUnless(GO, 'needs Go to run wag-llm')
class EndToEnd(unittest.TestCase):
    def test_gold_records_through_the_markdown_route_agree_with_the_gold(self):
        tmp = tempfile.mkdtemp()
        pfile = prompts(tmp)
        gold = json.load(open(os.path.join(REPO, 'docs', 'kialo-batch2', 'gold.json')))
        keep = ('kialo_claim_id', 'literal', 'instances', 'role', 'target', 'evidence', 'challenges', 'notes')
        chat = '\n'.join('```json\n%s\n```' % json.dumps({k: it[k] for k in keep if k in it}) for it in gold['items'])
        open(os.path.join(tmp, 'chat.md'), 'w').write(chat)
        rep = os.path.join(tmp, 'replies.json')
        import_replies.main([pfile, rep, '--name', 'oracle', '--model', 'gold-v1', '--provider', 'none', os.path.join(tmp, 'chat.md')])
        prof = os.path.join(tmp, 'profile.json')
        json.dump([{'name': 'oracle', 'provider': 'command', 'model': 'gold-v1', 'command': [sys.executable, '-I', os.path.join(HERE, 'relay.py'), rep]}], open(prof, 'w'))
        run = os.path.join(tmp, 'run')
        r = subprocess.run([GO, 'run', './cmd/wag-llm', 'annotate', '--models', prof, '--dataset', 'kialo-13292-batch2',
                            '--independent-first-pass', '--answer-once', '--out', run], cwd=os.path.join(REPO, 'wag'), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        self.assertIn('50 annotated, 0 failed', r.stdout + r.stderr)
        a = subprocess.run([sys.executable, '-I', 'agreement.py', os.path.join(run, 'annotations', 'oracle.json'), 'gold.json', '--json', os.path.join(tmp, 'ag.json')],
                           cwd=os.path.join(REPO, 'docs', 'kialo-batch2'), capture_output=True, text=True)
        self.assertEqual(a.returncode, 0, a.stderr[-500:])
        f = json.load(open(os.path.join(tmp, 'ag.json')))['fields']
        for k in ('scheme', 'fit', 'role', 'polarity', 'target_claim'):
            self.assertEqual(f[k]['agreement'], 1.0, k)


if __name__ == '__main__':
    unittest.main()
