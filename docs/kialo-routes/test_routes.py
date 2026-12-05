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
import converge, kits, import_replies, lexicon, relay, tasks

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

    def test_a_folder_that_is_not_empty_is_refused(self):
        # The external findings' E2: a kit rebuilt over an old one shipped its stale items and a planted reply.
        old = os.path.join(self.tmp, 'old-kit')
        os.makedirs(os.path.join(old, 'package', 'replies'))
        open(os.path.join(old, 'package', 'replies', '1.1.json'), 'w').write('{"planted": true}')
        with self.assertRaises(SystemExit):
            kits.main([self.pfile, old])
        self.assertEqual(os.listdir(os.path.join(old, 'package', 'replies')), ['1.1.json'])
        self.assertFalse([f for f in os.listdir(self.tmp) if f.startswith('.kit-staging-')])

    def test_each_prompt_is_pinned_by_its_digest(self):
        for route in ('package', 'markdown'):
            m = json.load(open(os.path.join(self.kit, route, 'MANIFEST.json')))
            self.assertEqual(m['prompt_sha256'], {it['kialo_claim_id']: kits.sha(it['prompt']) for it in self.P['items']}, route)

    def test_the_outgoing_kit_read_as_a_chat_gives_no_reply(self):
        # The external findings' E1: a saved chat with no assistant turn gave 50 replies of 50.
        d = os.path.join(self.kit, 'markdown')
        chat = os.path.join(self.tmp, 'kit-as-chat.md')
        open(chat, 'w', encoding='utf-8').write(''.join(open(os.path.join(d, n), encoding='utf-8').read()
                                                        for n in sorted(os.listdir(d)) if re.match(r'\d\d-', n)))
        out = os.path.join(self.tmp, 'echo.json')
        import_replies.main([self.pfile, out, '--name', 'n', '--model', 'm', '--provider', 'p', '--route', 'markdown', chat])
        r = json.load(open(out))
        self.assertEqual(r['replies'], {})
        self.assertGreaterEqual(len(r['echoes_refused']), len(self.P['items']))


def made_up_prompts(tmp):
    system = 'The guidelines.\nA worked example:\n```json\n{"kialo_claim_id": "1.4", "instances": [{"id": "1.4#1"}]}\n```\n'
    items = [{'kialo_claim_id': '1.%d' % i, 'prompt': 'Annotate this claim:\n```json\n{"kialo_claim_id": "1.%d", "text": "claim %d"}\n```\n' % (i, i)}
             for i in range(1, 5)]
    P = {'format': 'wag-first-pass-prompts/1', 'dataset': 'd', 'annotation_format': 'wag-annotation/2', 'system': system,
         'system_sha256': kits.sha(system), 'items': items}
    f = os.path.join(tmp, 'p.json')
    json.dump(P, open(f, 'w'))
    return f, P


def fence(s):
    return '```json\n%s\n```\n' % s


class Importer(unittest.TestCase):
    def run_import(self, tmp, pfile, *sources):
        out = os.path.join(tmp, 'r.json')
        import_replies.main([pfile, out, '--name', 'n', '--model', 'm', '--provider', 'p', '--route', 'markdown', '--pass', 'blind-1', *sources])
        return json.load(open(out))

    def test_only_the_models_annotations_are_taken(self):
        tmp = tempfile.mkdtemp()
        pfile, P = made_up_prompts(tmp)
        kit_text = P['system'] + ''.join(it['prompt'] for it in P['items'])
        raw11 = '{"kialo_claim_id": "1.1",  "instances": [{"id": "1.1#1"}], "v": 1}'
        chat = (kit_text + fence(raw11)
                + fence('{"kialo_claim_id": "1.2", "instances": [], "v": 2}') + fence('{"kialo_claim_id": "1.2", "instances": [], "v": 2}')
                + fence('{"kialo_claim_id": "1.3", "instances": [], "v": 3}') + fence('{"kialo_claim_id": "1.3", "instances": [], "v": 4}')
                + fence('{"kialo_claim_id": "1.1", "instances": [], "instances": [1]}')
                + fence('{"kialo_claim_id": "1.2", "v": 5}')
                + fence('{"kialo_claim_id": "9.9", "instances": []}') + fence('{not json}'))
        open(os.path.join(tmp, 'chat.md'), 'w').write(chat)
        r = self.run_import(tmp, pfile, os.path.join(tmp, 'chat.md'))
        self.assertEqual(sorted(r['replies']), ['1.1', '1.2'])
        self.assertEqual(r['replies']['1.1']['text'], raw11)
        self.assertEqual(r['replies']['1.1']['sha256'], kits.sha(raw11))
        self.assertEqual(r['replies']['1.1']['prompt_sha256'], kits.sha(P['items'][0]['prompt']))
        self.assertEqual(r['replies']['1.1']['status'], 'imported')
        self.assertEqual(r['missing'], ['1.3', '1.4'])
        self.assertEqual([a['kialo_claim_id'] for a in r['ambiguous']], ['1.3'])
        self.assertEqual(r['repeated'], ['1.2'])
        self.assertEqual(r['extra'], ['9.9'])
        self.assertEqual(len(r['echoes_refused']), 5)
        errors = ' | '.join(u['error'] for u in r['unparsed'])
        self.assertIn('given twice', errors)
        self.assertIn('no instances', errors)
        self.assertEqual((r['route'], r['pass'], r['system_sha256']), ('markdown', 'blind-1', P['system_sha256']))

    def test_a_chat_export_is_read_for_the_assistants_turns_only(self):
        tmp = tempfile.mkdtemp()
        pfile, P = made_up_prompts(tmp)
        pasted = fence('{"kialo_claim_id": "1.1", "instances": [], "by": "user"}')
        answer = fence('{"kialo_claim_id": "1.1", "instances": [], "by": "assistant"}')
        export = [{'mapping': {'a': {'message': {'author': {'role': 'user'}, 'content': {'parts': [pasted]}}},
                               'b': {'message': {'author': {'role': 'assistant'}, 'content': {'parts': [answer]}}}}},
                  {'chat_messages': [{'sender': 'human', 'text': pasted}, {'sender': 'assistant', 'text': fence('{"kialo_claim_id": "1.2", "instances": []}')}]}]
        json.dump(export, open(os.path.join(tmp, 'conversations.json'), 'w'))
        r = self.run_import(tmp, pfile, os.path.join(tmp, 'conversations.json'))
        self.assertEqual(json.loads(r['replies']['1.1']['text'])['by'], 'assistant')
        self.assertIn('1.2', r['replies'])

    def test_a_package_folder_and_the_route_flag(self):
        tmp = tempfile.mkdtemp()
        pfile, P = made_up_prompts(tmp)
        os.makedirs(os.path.join(tmp, 'replies'))
        open(os.path.join(tmp, 'replies', '1.2.json'), 'w').write('{"kialo_claim_id": "1.2", "instances": []}')
        r = self.run_import(tmp, pfile, os.path.join(tmp, 'replies'))
        self.assertEqual(sorted(r['replies']), ['1.2'])
        with self.assertRaises(SystemExit):
            import_replies.main([pfile, os.path.join(tmp, 'x.json'), os.path.join(tmp, 'replies')])


class Relay(unittest.TestCase):
    def test_it_serves_a_reply_only_for_the_prompts_it_answered(self):
        tmp = tempfile.mkdtemp()
        pfile, P = made_up_prompts(tmp)
        os.makedirs(os.path.join(tmp, 'replies'))
        open(os.path.join(tmp, 'replies', '1.2.json'), 'w').write('{"kialo_claim_id": "1.2", "instances": []}')
        rep = os.path.join(tmp, 'r.json')
        import_replies.main([pfile, rep, '--name', 'n', '--model', 'm', '--provider', 'p', '--route', 'package', os.path.join(tmp, 'replies')])
        def call(system, prompt):
            req = json.dumps({'system': system, 'messages': [{'role': 'user', 'content': prompt}]})
            return subprocess.run([sys.executable, '-I', os.path.join(HERE, 'relay.py'), rep], input=req, capture_output=True, text=True)
        ok = call(P['system'], P['items'][1]['prompt'])
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(json.loads(ok.stdout)['text'], '{"kialo_claim_id": "1.2", "instances": []}')
        self.assertEqual(call(P['system'] + 'changed', P['items'][1]['prompt']).returncode, 1)
        self.assertIn('differs', call(P['system'], P['items'][1]['prompt'].replace('claim 2', 'claim two')).stderr)
        self.assertEqual(call(P['system'], P['items'][2]['prompt']).returncode, 1)


class Converge(unittest.TestCase):
    """converge.py on four passes made from gold v1, with disagreements planted, and a reviewer's file."""

    def test_consensus_adjudication_unresolved_and_renumbered_targets(self):
        import copy
        tmp = tempfile.mkdtemp()
        G = json.load(open(os.path.join(REPO, 'docs', 'kialo-batch2', 'gold.json')))
        strip = lambda it: {k: v for k, v in it.items() if k not in ('adjudication', 'verified')}
        base = [strip(it) for it in G['items']]
        os.makedirs(os.path.join(tmp, 'run', 'annotations')); os.makedirs(os.path.join(tmp, 'run', 'review'))
        def save(name, recs):
            json.dump(dict({k: v for k, v in G.items() if k != 'items'}, annotator=name, items=recs),
                      open(os.path.join(tmp, 'run', 'annotations', name + '.json'), 'w'))
        rec = lambda recs, cid: next(r for r in recs if r['kialo_claim_id'] == cid)
        b1, b2, b3 = copy.deepcopy(base), copy.deepcopy(base), copy.deepcopy(base)
        for ins in rec(b1, '13292.9')['instances']:
            if ins.get('primary'):
                ins['scheme']['walton_id'] = 'argument_from_analogy'      # one provider differs on a scheme
        for b in (b2, b3):
            r = rec(b, '13292.14')['role']
            r['kind'] = 'support' if r.get('kind') != 'support' else 'attack'  # two providers differ on a role
        for name, recs in (('drafter', base), ('b1', b1), ('b2', b2), ('b3', b3)):
            save(name, recs)
        # The reviewer settles 13292.9 with the gold's record, its first two instances numbered the other way round,
        # and asks for a person on 13292.14.
        adj = copy.deepcopy(rec(base, '13292.9'))
        i1, i2 = adj['instances'][0], adj['instances'][1]
        i1['id'], i2['id'] = i2['id'], i1['id']
        json.dump([{'item': '13292.9', 'reviewer': 'r', 'letters': {}, 'fields': {}, 'adjudicated': adj},
                   {'item': '13292.14', 'reviewer': 'r', 'letters': {}, 'fields': {}, 'needs_human': True}],
                  open(os.path.join(tmp, 'run', 'review', 'model-r.json'), 'w'))
        json.dump({'settings': {'annotators': [{'name': 'drafter', 'provider': 'anthropic'}, {'name': 'b1', 'provider': 'openai'},
                                               {'name': 'b2', 'provider': 'gemini'}, {'name': 'b3', 'provider': 'deepseek'}],
                                'reviewer': {'name': 'r', 'provider': 'alibaba'}, 'items': [r['kialo_claim_id'] for r in base]}},
                  open(os.path.join(tmp, 'run', 'run.json'), 'w'))
        out = os.path.join(tmp, 'out')
        converge.main([os.path.join(tmp, 'run'), '--drafter', 'drafter', '--out', out,
                       '--gold', os.path.join(REPO, 'docs', 'kialo-batch2', 'gold.json')])
        s = json.load(open(os.path.join(out, 'status.json')))['claims']
        self.assertEqual(s['13292.9']['record'], 'reviewer')
        self.assertEqual(s['13292.9']['fields']['scheme']['status'], 'adjudicated')
        self.assertEqual(s['13292.9']['fields']['scheme']['votes']['openai'], 'reject')
        self.assertEqual(s['13292.14']['fields']['role']['status'], 'unresolved')
        self.assertEqual(s['13292.2']['fields']['scheme']['status'], 'consensus')
        self.assertEqual(s['13292.1']['fields']['role']['status'], 'not voted')       # the thesis has no relation
        # 13292.12 targets 13292.9#2 in the drafter's numbering: in the reviewer's record that instance is #1.
        conv = {r['kialo_claim_id']: r for r in json.load(open(os.path.join(out, 'converged.json')))['items']}
        self.assertEqual(rec(base, '13292.12')['target']['actual']['instance'], '13292.9#2')
        self.assertEqual(conv['13292.12']['target']['actual']['instance'], '13292.9#1')
        cal = json.load(open(os.path.join(out, 'status.json')))['calibration']
        self.assertEqual(cal['scheme|adjudicated|not named' if '13292.9' not in open(os.path.join(REPO, 'docs', 'kialo-batch2', 'guidelines.md')).read() else 'scheme|adjudicated|named'], {'right': 1, 'n': 1})
        with self.assertRaises(SystemExit):                                          # a relay pass needs its real provider
            json.dump({'settings': {'annotators': [{'name': 'drafter', 'provider': 'command'}], 'items': []}}, open(os.path.join(tmp, 'run', 'run.json'), 'w'))
            converge.main([os.path.join(tmp, 'run'), '--drafter', 'drafter', '--out', out])


class LexiconPass(unittest.TestCase):
    """tasks.py, the kits and the importer on the lexicon pass (D142, amended), and lexicon.py."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        d = self.d = os.path.join(self.tmp, 'ds')
        os.makedirs(d)
        json.dump({'format': 'wag-case/1', 'id': 'kialo-9', 'discussion': '9', 'thesis': {'claim': '9.1', 'action': 'plant_trees'},
                   'actors': [{'id': 'towns', 'text': 'the towns'}], 'actions': [{'id': 'plant_trees', 'actor': 'towns', 'aliases': []}]},
                  open(os.path.join(d, 'case.json'), 'w'))
        json.dump({'towns': 'the towns', 'plant_trees': 'towns plant trees'}, open(os.path.join(d, 'lexicon.json'), 'w'))
        json.dump({'discussion': {'thesis_claim_id': '9.1'}, 'items': [
            {'kialo_claim_id': '9.1', 'text': 'Towns should plant trees.', 'kialo_parents': []},
            {'kialo_claim_id': '9.2', 'text': 'Trees cool streets.', 'kialo_parents': [{'claim_id': '9.1', 'relation': 'pro'}]}]},
            open(os.path.join(d, 'items.json'), 'w'))
        system = 'The guidelines: write each value as a short snake_case atom.'
        self.ap = os.path.join(self.tmp, 'prompts.json')
        # As `wag-llm prompts` writes them for a folder: the dataset is named "9", the case record "kialo-9".
        json.dump({'format': 'wag-first-pass-prompts/1', 'dataset': '9', 'system': system, 'system_sha256': kits.sha(system), 'items': []},
                  open(self.ap, 'w'))

    def reply(self, task, obj):
        tf = os.path.join(self.tmp, task + '.json')
        tasks.main([task, self.d, self.ap, '--out', tf] + (['--lexicon', os.path.join(self.d, 'lexicon.json')] if task != 'lexicon' else []))
        kits.main([tf, os.path.join(self.tmp, task + '-kit')])
        rd = os.path.join(self.tmp, task + '-replies')
        os.makedirs(rd)
        json.dump(obj, open(os.path.join(rd, '9.json'), 'w'))
        rf = os.path.join(self.tmp, task + '-replies.json')
        import_replies.main([tf, rf, '--name', 'n', '--model', 'm', '--provider', 'p', '--route', 'package', rd])
        return tf, rf

    def test_a_lexicon_from_its_pass(self):
        tf, rf = self.reply('lexicon', {'id': '9', 'atoms': {'towns': 'the towns', 'plant_trees': 'towns plant trees',
                                                             'cool_streets': 'streets are cooler'}})
        P = json.load(open(tf))
        self.assertEqual((P['format'], P['reply_key'], [i['id'] for i in P['items']]), ('wag-task-prompts/1', 'atoms', ['9']))
        self.assertIn('Trees cool streets.', P['items'][0]['prompt'])
        self.assertTrue(P['system'].endswith('The guidelines: write each value as a short snake_case atom.'))
        self.assertIn('9', json.load(open(rf))['replies'])
        out = os.path.join(self.tmp, 'lexicon.json')
        lexicon.main([rf, self.d, '--out', out])
        self.assertEqual(json.load(open(out))['cool_streets'], 'streets are cooler')
        self.assertEqual(json.load(open(os.path.join(self.tmp, 'lexicon.provenance.json')))['new_atoms'], ['cool_streets'])

    def test_a_lexicon_is_refused_without_the_case_records_atoms_or_with_a_bad_atom(self):
        for atoms in ({'plant_trees': 'towns plant trees', 'cool_streets': 'cooler streets'},
                      {'towns': 'the towns', 'plant_trees': 'towns plant trees', 'Cool Streets': 'x'}):
            tmp = self.tmp
            self.tmp = tempfile.mkdtemp()
            os.makedirs(self.d.replace(tmp, self.tmp))
            for f in ('case.json', 'lexicon.json', 'items.json'):
                open(os.path.join(self.d.replace(tmp, self.tmp), f), 'w').write(open(os.path.join(self.d, f)).read())
            open(os.path.join(self.tmp, 'prompts.json'), 'w').write(open(self.ap).read())
            self.d, self.ap = self.d.replace(tmp, self.tmp), os.path.join(self.tmp, 'prompts.json')
            tf, rf = self.reply('lexicon', {'id': '9', 'atoms': atoms})
            with self.assertRaises(SystemExit):
                lexicon.main([rf, self.d, '--out', os.path.join(self.tmp, 'lexicon.json')])

    def test_the_check_takes_a_verdict(self):
        tf, rf = self.reply('lexicon-check', {'id': '9', 'verdict': 'accept', 'issues': []})
        self.assertEqual(json.load(open(tf))['reply_key'], 'verdict')
        self.assertEqual(json.loads(json.load(open(rf))['replies']['9']['text'])['verdict'], 'accept')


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
        import_replies.main([pfile, rep, '--name', 'oracle', '--model', 'gold-v1', '--provider', 'none', '--route', 'markdown', os.path.join(tmp, 'chat.md')])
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


@unittest.skipUnless(GO, 'needs Go to run wag-llm')
class ReviewByAChat(unittest.TestCase):
    def test_a_review_made_from_the_exported_prompts_is_the_runs_review(self):
        tmp = tempfile.mkdtemp()
        pfile = prompts(tmp)
        gold = json.load(open(os.path.join(REPO, 'docs', 'kialo-batch2', 'gold.json')))
        keep = ('kialo_claim_id', 'literal', 'instances', 'role', 'target', 'evidence', 'challenges', 'notes')
        recs = [{k: it[k] for k in keep if k in it} for it in gold['items']]
        changed = '13292.14'
        def replies(name, change):
            rs = json.loads(json.dumps(recs))
            if change:
                r = next(x for x in rs if x['kialo_claim_id'] == changed)
                r['role'] = dict(r['role'], kind='undercutter' if r['role'].get('kind') != 'undercutter' else 'rebuttal')
            open(os.path.join(tmp, name + '.md'), 'w').write('\n'.join('```json\n%s\n```' % json.dumps(x) for x in rs))
            out = os.path.join(tmp, name + '-replies.json')
            import_replies.main([pfile, out, '--name', name, '--model', 'm', '--provider', 'p', '--route', 'markdown', os.path.join(tmp, name + '.md')])
            return out
        relay_py = os.path.join(HERE, 'relay.py')
        profs = [{'name': n, 'provider': 'command', 'model': 'm', 'command': [sys.executable, '-I', relay_py, replies(n, n == 'b')]} for n in ('a', 'b', 'c', 'd')]
        rev_replies = os.path.join(tmp, 'review-replies.json')
        profs.append({'name': 'r', 'provider': 'command', 'model': 'm', 'command': [sys.executable, '-I', relay_py, rev_replies]})
        prof = os.path.join(tmp, 'profiles.json')
        json.dump(profs, open(prof, 'w'))
        run = os.path.join(tmp, 'run')
        go = lambda *a: subprocess.run([GO, 'run', './cmd/wag-llm', *a], cwd=os.path.join(REPO, 'wag'), capture_output=True, text=True)
        args = ['annotate', '--models', prof, '--annotators', 'a,b,c,d', '--reviewer', 'r', '--dataset', 'kialo-13292-batch2',
                '--independent-first-pass', '--answer-once', '--out', run]
        r1 = go(*args, '--no-review')
        self.assertEqual(r1.returncode, 0, r1.stderr[-800:])
        rp = os.path.join(tmp, 'review-prompts.json')
        r2 = go('prompts', '--review', run, '--out', rp)
        self.assertEqual(r2.returncode, 0, r2.stderr[-800:])
        RP = json.load(open(rp))
        self.assertEqual([i['kialo_claim_id'] for i in RP['items']], [changed])
        kits.main([rp, os.path.join(tmp, 'review-kit')])
        letters = RP['items'][0]['letters']
        good = next(L for L, n in sorted(letters.items()) if n != 'b')
        adj = next(x for x in recs if x['kialo_claim_id'] == changed)
        rdir = os.path.join(tmp, 'review-kit', 'package', 'replies')
        json.dump({'kialo_claim_id': changed, 'fields': {'role': {'choice': good, 'why': 'the guidelines'}}, 'adjudicated': adj,
                   'confidence': 0.9, 'needs_human': False, 'notes': ''}, open(os.path.join(rdir, changed + '.json'), 'w'))
        import_replies.main([rp, rev_replies, '--name', 'r', '--model', 'm', '--provider', 'p', '--route', 'package', rdir])
        r3 = go(*args)
        self.assertEqual(r3.returncode, 0, r3.stderr[-800:])
        reviews = json.load(open(os.path.join(run, 'review', 'model-r.json')))
        self.assertEqual([(x['item'], bool(x.get('error'))) for x in reviews], [(changed, False)])
        out = os.path.join(tmp, 'conv')
        converge.main([run, '--drafter', 'a', '--provider', 'a=anthropic', '--provider', 'b=openai', '--provider', 'c=gemini',
                       '--provider', 'd=deepseek', '--out', out, '--gold', os.path.join(REPO, 'docs', 'kialo-batch2', 'gold.json')])
        s = json.load(open(os.path.join(out, 'status.json')))['claims']
        self.assertEqual(s[changed]['record'], 'reviewer')
        self.assertEqual(s[changed]['fields']['role']['status'], 'adjudicated')
        self.assertEqual(s['13292.9']['fields']['scheme']['status'], 'consensus')

if __name__ == '__main__':
    unittest.main()
