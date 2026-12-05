"""Tests of converge.py (docs/kialo-protocol.md, K19-K27, K41; D144, D145): python3 -I test_converge.py

Each case is a review of revision 2's own (verify/r2-reviews-2026-12-05: A E3, E4, W3, W5, W23, N1, N3; C E4-E6,
E9, E12; D E1, E3-E6, E11), ported onto gold v1's records as the reviews' verifiers ported them: four passes made
from gold v1, each with its own reasons (notes.text), as independent passes write them, and a reviewer's file. The
real run's breaks (review D's, replayed by its verifier) are rebuilt the same way: 13292.1's two instances share one
conclusion; 13292.104, .108 and .127 target its #2; 13292.208 names a premise of a record the reviewer replaced;
13292.180 has a second placement; 13292.8 is D102-unresolved with polarity "for". A diagnostic run, a disclosed.json,
a sample.json, an atom alignment and relay replies files are made in temporary folders.
"""
import collections, contextlib, copy, io, json, os, re, shutil, sys, tempfile, unittest
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
B2 = os.path.join(REPO, 'docs', 'kialo-batch2')
sys.path.insert(0, HERE)
import converge  # noqa: E402



def read(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh) if path.endswith('.json') else fh.read()


GOLD = read(os.path.join(B2, 'gold.json'))
GOLDS = {it['kialo_claim_id']: it for it in GOLD['items']}
HEAD = {k: v for k, v in GOLD.items() if k != 'items'}
NAMED = set(re.findall(r'\b\d+\.\d+\b', read(os.path.join(B2, 'guidelines.md')))) & set(GOLDS)
PROVIDERS = {'drafter': 'anthropic', 'b1': 'openai', 'b2': 'gemini', 'b3': 'deepseek'}
FIELDS8 = ('scheme', 'fit', 'role', 'target', 'polarity', 'premises', 'evidence', 'instances')   # ReviewerSystem's


def dump(doc, path):
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh)


def strip(it):
    """A gold record as a pass writes it: no adjudication, verification or accepted readings."""
    r = copy.deepcopy({k: v for k, v in it.items() if k not in ('adjudication', 'verified')})
    if isinstance(r.get('target'), dict):
        r['target'].pop('accepted', None)
    return r


BASE = collections.OrderedDict((it['kialo_claim_id'], strip(it)) for it in GOLD['items'])


def passes(names=tuple(PROVIDERS)):
    """Passes made from gold v1's records, each with its own reasons: no two are identical."""
    out = {}
    for n in names:
        recs = copy.deepcopy(BASE)
        for r in recs.values():
            r['notes'] = dict(r.get('notes') or {}, text=((r.get('notes') or {}).get('text') or '') + ' [' + n + ']')
        out[n] = recs
    return out


def flip_role(r):
    """Review D's verifier's flip (edgecases.py): another role, and the other polarity."""
    r['role']['kind'] = 'rebuttal' if r['role'].get('kind') != 'rebuttal' else 'independent_con'
    r['role']['polarity'] = 'for' if r['role'].get('polarity') != 'for' else 'against'


def whole(cid, who, letter='B'):
    """A review that chooses one annotator in all eight of ReviewerSystem's fields."""
    return {f: {'choice': letter, 'annotator': who} for f in FIELDS8}


def origin(x):
    """A field's status: its origin (D145), or version 1's status."""
    return x.get('origin') or x.get('status')


def copy_dataset(tmp, **files):
    """A dataset folder holding batch 2's items, case record, lexicon and guidelines, and the given files."""
    ds = os.path.join(tmp, 'dataset')
    os.makedirs(ds)
    for name in ('items.json', 'case.json', 'lexicon.json', 'guidelines.md'):
        shutil.copyfile(os.path.join(B2, name), os.path.join(ds, name))
    for name, doc in files.items():
        dump(doc, os.path.join(ds, name.replace('_', '.', 1) if name.endswith('_json') else name))
    return ds


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='test-converge-')
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.n = 0

    def make(self, ps, providers=None, reviews=None, reviewer=('r', 'alibaba'), items=None, dataset_dir=None,
             commands=None, own_reading=True):
        """A run folder: the passes (name -> {claim: record or None}), run.json, and the reviewer's file."""
        providers = dict(PROVIDERS, **(providers or {}))
        run = os.path.join(self.tmp, 'run')
        shutil.rmtree(run, ignore_errors=True)
        os.makedirs(os.path.join(run, 'annotations'))
        os.makedirs(os.path.join(run, 'review'))
        for name, recs in ps.items():
            with open(os.path.join(run, 'annotations', name + '.json'), 'w', encoding='utf-8') as fh:
                json.dump(dict(HEAD, annotator=name, items=[r for r in recs.values() if r is not None]), fh)
        st = {'annotators': [dict({'name': n, 'provider': providers[n]}, **({'command': commands[n]} if commands and n in commands else {}))
                             for n in ps],
              'items': list(items) if items is not None else list(BASE)}
        if reviewer:
            st['reviewer'] = {'name': reviewer[0], 'provider': reviewer[1]}
            if commands and reviewer[0] in commands:
                st['reviewer']['command'] = commands[reviewer[0]]
            st['own_reading'] = own_reading                      # the reviewer reads first (change 3; K25)
        if dataset_dir:
            st['dataset_dir'] = dataset_dir
        with open(os.path.join(run, 'run.json'), 'w', encoding='utf-8') as fh:
            json.dump({'settings': st}, fh)
        if reviews is not None and reviewer:
            with open(os.path.join(run, 'review', 'model-' + reviewer[0] + '.json'), 'w', encoding='utf-8') as fh:
                json.dump(reviews, fh)
        return run

    def converge(self, run, *extra, drafter='drafter'):
        """converge.py on the run: (status.json, converged records by claim); self.out, self.report, self.release."""
        self.n += 1
        self.out = os.path.join(self.tmp, 'out%d' % self.n)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            converge.main([run, '--drafter', drafter, '--out', self.out, *extra])
        self.report = buf.getvalue()
        st = read(os.path.join(self.out, 'status.json'))
        conv = {r['kialo_claim_id']: r for r in read(os.path.join(self.out, 'converged.json'))['items']}
        p = os.path.join(self.out, 'release.json')
        self.release = read(p) if os.path.exists(p) else None
        p = os.path.join(self.out, 'released.json')
        self.released = read(p) if os.path.exists(p) else None
        return st, conv

    def refused(self, run, *extra):
        with self.assertRaises(SystemExit) as e, contextlib.redirect_stdout(io.StringIO()):
            converge.main([run, '--drafter', 'drafter', '--out', os.path.join(self.tmp, 'refused'), *extra])
        return str(e.exception)


class Reviews(Case):
    """B1: a review is applied as far as it decides, never spliced (C E5; D E1, E6; A W5)."""

    def test_a_review_of_the_role_alone_takes_no_record_whole(self):
        # Review D's verifier's edge case 1 (edgecases.py): two providers differ on 13292.13's role and polarity;
        # the reviewer decides only the role, choosing b2. Before: b2's whole record, its reversed polarity
        # "adjudicated", though the reviewer never decided it.
        ps = passes()
        for n in ('b2', 'b3'):
            flip_role(ps[n]['13292.13'])
        rv = [{'item': '13292.13', 'reviewer': 'r', 'letters': {'A': 'drafter', 'B': 'b2'},
               'fields': {'role': {'choice': 'B', 'annotator': 'b2', 'why': 'the guidelines'}}}]
        st, conv = self.converge(self.make(ps, reviews=rv))
        s = st['claims']['13292.13']
        self.assertEqual(s['record'], 'drafter')
        self.assertEqual(conv['13292.13']['role'], BASE['13292.13']['role'])          # the drafter's, unspliced
        self.assertEqual(origin(s['fields']['polarity']), 'unresolved')                 # never decided
        self.assertEqual(origin(s['fields']['role']), 'unresolved')                     # decided otherwise: not spliced
        self.assertEqual(s['fields']['role']['reviewer_choice']['annotator'], 'b2')
        self.assertEqual(s['fields']['role']['reviewer_choice']['value'], 'rebuttal')

    def test_a_review_of_the_scheme_alone_promotes_nothing(self):
        # Review D's probe (probe_pipeline.py): the reviewer chose b's letter for the scheme only, and b's whole record,
        # with its "for", became "adjudicated" in all six fields. Here b1 recodes 13292.7's role.
        ps = passes()
        flip_role(ps['b1']['13292.7'])
        rv = [{'item': '13292.7', 'reviewer': 'r', 'letters': {'B': 'b1'},
               'fields': {'scheme': {'choice': 'B', 'annotator': 'b1', 'why': 'Fixture selects the scheme only.'}}}]
        st, conv = self.converge(self.make(ps, reviews=rv))
        s = st['claims']['13292.7']
        self.assertEqual(s['record'], 'drafter')
        self.assertEqual(conv['13292.7']['role']['polarity'], BASE['13292.7']['role']['polarity'])
        self.assertEqual({f: origin(s['fields'][f]) for f in ('scheme', 'role', 'polarity')},
                         {'scheme': 'consensus', 'role': 'unresolved', 'polarity': 'unresolved'})

    def test_a_mixed_review_is_applied_field_by_field(self):
        # Review A's W5 (its harness's 900.5) and D's verifier's edge case 3: choices that name two annotators were
        # thrown away, "not reviewed". Each decided field is now applied as far as the drafter's record carries it.
        ps = passes()
        for n in ('b2', 'b3'):
            flip_role(ps[n]['13292.13'])
        fields = whole('13292.13', 'b2')
        fields.update(role={'choice': 'A', 'annotator': 'drafter'}, polarity={'choice': 'A', 'annotator': 'drafter'})
        rv = [{'item': '13292.13', 'reviewer': 'r', 'letters': {'A': 'drafter', 'B': 'b2'}, 'fields': fields}]
        st, conv = self.converge(self.make(ps, reviews=rv))
        s = st['claims']['13292.13']
        self.assertEqual(s['record'], 'drafter')
        self.assertEqual(origin(s['fields']['role']), 'adjudicated')       # the reviewer chose the drafter's value
        self.assertEqual(origin(s['fields']['polarity']), 'adjudicated')
        self.assertEqual(s['fields']['role']['value'], BASE['13292.13']['role']['kind'])
        self.assertEqual(origin(s['fields']['scheme']), 'consensus')        # b2's scheme is the drafter's
        # The other way round: the decided value is b2's, which a mixed review does not splice in.
        fields.update(role={'choice': 'B', 'annotator': 'b2'})
        st, conv = self.converge(self.make(ps, reviews=[dict(rv[0], fields=fields)]))
        x = st['claims']['13292.13']['fields']['role']
        self.assertEqual((origin(x), x['reviewer_choice']['annotator']), ('unresolved', 'b2'))
        self.assertNotIn('not reviewed', x['why'])
        self.assertEqual(conv['13292.13']['role'], BASE['13292.13']['role'])

    def test_one_annotator_in_every_field_takes_its_record(self):
        # A control (D's edge case 2; A's harness, 900.6): a complete review that names b2 throughout.
        ps = passes()
        for n in ('b2', 'b3'):
            flip_role(ps[n]['13292.13'])
        rv = [{'item': '13292.13', 'reviewer': 'r', 'letters': {'B': 'b2'}, 'fields': whole('13292.13', 'b2')}]
        st, conv = self.converge(self.make(ps, reviews=rv))
        s = st['claims']['13292.13']
        self.assertEqual(s['record'], 'b2')
        self.assertEqual((origin(s['fields']['role']), s['fields']['role']['value']), ('adjudicated', 'rebuttal'))
        self.assertEqual((origin(s['fields']['polarity']), s['fields']['polarity']['value']), ('adjudicated', 'for'))
        self.assertEqual(conv['13292.13'], ps['b2']['13292.13'])

    def test_a_field_the_reviewers_record_leaves_open_is_unresolved(self):
        # Review C's status fixture (regressions.py, left_open_by_reviewer): the reviewer's record leaves a target
        # formula unresolved that every provider gave. Before: "adjudicated" with no value.
        ps = passes()
        adj = copy.deepcopy(BASE['13292.2'])
        adj['target']['actual']['formula'] = {'unresolved': 'The relation cannot be determined.'}
        rv = [{'item': '13292.2', 'reviewer': 'r', 'letters': {}, 'fields': {}, 'adjudicated': adj}]
        st, conv = self.converge(self.make(ps, reviews=rv))
        f = st['claims']['13292.2']['fields']
        for k in ('target', 'role', 'cq'):
            self.assertEqual(origin(f[k]), 'unresolved', k)
        self.assertEqual(origin(f['polarity']), 'consensus')               # D102 leaves the polarity read
        self.assertFalse(any(origin(x) == 'adjudicated' and x.get('value') is None for x in f.values()))

    def test_a_field_the_reviewer_settles_is_adjudicated(self):
        # Review C's status fixture (resolved_by_reviewer) and D's test C (13292.137): the drafter leaves the target
        # formula unresolved, the reviewer's complete record resolves it. Before: "not voted".
        ps = passes()
        ps['drafter']['13292.137']['target']['actual']['formula'] = {'unresolved': 'fixture gap'}
        rv = [{'item': '13292.137', 'reviewer': 'r', 'letters': {}, 'fields': {}, 'adjudicated': BASE['13292.137']}]
        st, conv = self.converge(self.make(ps, reviews=rv))
        f = st['claims']['13292.137']['fields']
        self.assertEqual(origin(f['target']), 'adjudicated')
        self.assertEqual(f['target']['value']['formula'], BASE['13292.137']['target']['actual']['formula'])
        self.assertEqual(origin(f['role']), 'adjudicated')
        self.assertEqual(conv['13292.137']['target']['actual']['formula'], BASE['13292.137']['target']['actual']['formula'])

    def test_a_claim_the_drafter_lacks_takes_a_complete_review(self):
        # Review D's test C (13292.135): the drafter omitted the record; the reviewer settled it with a complete one.
        # Before: dropped from converged.json.
        ps = passes()
        ps['drafter']['13292.135'] = None
        rv = [{'item': '13292.135', 'reviewer': 'r', 'letters': {}, 'fields': {}, 'adjudicated': BASE['13292.135']}]
        st, conv = self.converge(self.make(ps, reviews=rv))
        self.assertIn('13292.135', conv)
        self.assertEqual(st['claims']['13292.135']['record'], 'reviewer')
        self.assertTrue(all(origin(x) == 'adjudicated' for f, x in st['claims']['13292.135']['fields'].items() if f != 'narrative'))
        # Without the review, nothing makes its record.
        st, conv = self.converge(self.make(ps, reviews=[]))
        self.assertNotIn('13292.135', conv)
        self.assertEqual(st['claims']['13292.135']['record'], 'none')


class Polarity(unittest.TestCase):
    """B2: D102 leaves the polarity voted (A E3; C E5; D E6)."""

    def test_13292_8s_polarity_is_read(self):
        self.assertEqual(converge.value('polarity', GOLDS['13292.8'], GOLDS), 'for')
        self.assertIsNone(converge.value('role', GOLDS['13292.8'], GOLDS))
        self.assertIsNone(converge.value('target', GOLDS['13292.8'], GOLDS))


class PolarityRun(Case):
    def test_13292_8s_polarity_is_voted_and_consensus(self):
        st, _ = self.converge(self.make(passes(), reviews=[]))
        f = st['claims']['13292.8']['fields']
        self.assertEqual((origin(f['polarity']), f['polarity']['value']), ('consensus', 'for'))
        self.assertEqual({k: origin(f[k]) for k in ('role', 'cq', 'target')}, dict.fromkeys(('role', 'cq', 'target'), 'not voted'))


class Targets(Case):
    """B3, D144: targets resolved by the inference's structure, then by part and formula (A E4; C E12; D E4)."""

    def children_of(self, conv, claim):
        return sorted(c for c, r in conv.items() if ((r.get('target') or {}).get('actual') or {}).get('claim') == claim)

    def test_the_thesis_two_instances_of_one_conclusion(self):
        # Review D's test B and its verifier's edge case 5: the reviewer returns 13292.1 as every pass coded it.
        # #1 (none) and #2 (practical_reasoning2, by the discussion) conclude one formula. Before: all 15 children
        # lost their instance, while status.json still named it.
        rv = [{'item': '13292.1', 'reviewer': 'r', 'letters': {}, 'fields': {}, 'adjudicated': BASE['13292.1']}]
        st, conv = self.converge(self.make(passes(), reviews=rv))
        kids = self.children_of(conv, '13292.1')
        self.assertEqual(len(kids), 15)
        for c in kids:
            self.assertEqual(conv[c]['target']['actual']['instance'], BASE[c]['target']['actual']['instance'], c)
            self.assertEqual(st['claims'][c]['fields']['target']['value']['instance'], BASE[c]['target']['actual']['instance'])
        self.assertEqual(st.get('targets_for_review'), [])

    def test_a_record_taken_from_another_pass_keeps_13292_1s_secondary(self):
        # Review A's T1 (e4_renumber.py): the reviewer takes pass b1's record of 13292.13, whose target is 13292.1#2.
        rv = [{'item': '13292.13', 'reviewer': 'r', 'letters': {'B': 'b1'}, 'fields': whole('13292.13', 'b1')}]
        st, conv = self.converge(self.make(passes(), reviews=rv))
        self.assertEqual(st['claims']['13292.13']['record'], 'b1')
        self.assertEqual(conv['13292.13']['target']['actual']['instance'], '13292.1#2')

    def test_the_real_run_104_108_127(self):
        # Review D's real run, replayed by its verifier: the reviewer adjudicated 13292.104, .108 and .127, following
        # pass B's numbering; all passes coded 13292.1 alike, and the three lost 13292.1#2 to "no one instance of the
        # same conclusion" while status.json still said 13292.1#2.
        cids = ('13292.104', '13292.108', '13292.127')
        rv = [{'item': c, 'reviewer': 'r', 'letters': {'B': 'b1'}, 'fields': whole(c, 'b1'), 'adjudicated': BASE[c]}
              for c in cids]
        st, conv = self.converge(self.make(passes(), reviews=rv))
        for c in cids:
            self.assertEqual(st['claims'][c]['record'], 'reviewer')
            self.assertEqual(conv[c]['target']['actual']['instance'], '13292.1#2', c)
            self.assertEqual(st['claims'][c]['fields']['target']['value']['instance'], '13292.1#2', c)

    def test_the_real_run_208_names_a_premise_the_reviewer_removed(self):
        # Review D's real run: the reviewer replaced 13292.104's primary (practical_reasoning2 became
        # positive_consequences), and the drafter's 13292.208 still named a premise of the instance that is gone.
        # Before: renumbered by the conclusion, unchecked, and validate.py's R13 on 13292.208.
        ps = passes()
        prim = next(i for i in ps['drafter']['13292.104']['instances'] if i['primary'])
        prim['scheme']['walton_id'] = 'practical_reasoning2'
        gone = 'current_circumstances(meat_production_and_consumption_harm_environment)'
        prim['premises'].append({'role': 'premise', 'formula': gone, 'en': 'x', 'status': 'supplied'})
        ps['drafter']['13292.208']['target']['actual'].update(formula=gone)
        rv = [{'item': '13292.104', 'reviewer': 'r', 'letters': {'B': 'b1'}, 'fields': whole('13292.104', 'b1'),
               'adjudicated': BASE['13292.104']}]
        st, conv = self.converge(self.make(ps, reviews=rv))
        inst = conv['13292.208']['target']['actual']['instance']
        self.assertIsInstance(inst, dict)
        self.assertIn('unresolved', inst)
        self.assertEqual(origin(st['claims']['13292.208']['fields']['target']), 'unresolved')
        self.assertIn('13292.208', [t['claim'] for t in st['targets_for_review']])
        self.assertFalse([x for x in st['claims']['13292.208']['formal'] if 'R13' in x])

    def test_a_secondary_is_not_moved_to_a_primary(self):
        # Review A's T2: b1 codes 13292.7 with a secondary expert_opinion instance of the drafter's conclusion, and
        # b1's 13292.25 targets it. Before: silently renumbered to the drafter's primary negative_consequences.
        ps = passes()
        b7 = ps['b1']['13292.7']
        sec = copy.deepcopy(b7['instances'][0])
        sec.update(id='13292.7#2', primary=False)
        sec['scheme'] = dict(sec['scheme'], walton_id='expert_opinion')
        b7['instances'][0]['conclusion'] = {'formula': 'bad(food_less_affordable_for_poor)', 'en': 'x'}
        b7['instances'].append(sec)
        ps['b1']['13292.25']['target']['actual']['instance'] = '13292.7#2'
        rv = [{'item': '13292.25', 'reviewer': 'r', 'letters': {'B': 'b1'}, 'fields': whole('13292.25', 'b1')}]
        st, conv = self.converge(self.make(ps, reviews=rv))
        self.assertEqual(st['claims']['13292.25']['record'], 'b1')
        self.assertIsInstance(conv['13292.25']['target']['actual']['instance'], dict)
        self.assertIn('13292.25', [t['claim'] for t in st['targets_for_review']])

    def test_a_premise_the_converged_instance_lacks_is_not_kept(self):
        # Review A's T3: b1's 13292.7#1 has a premise the drafter's lacks, and b1's 13292.25 targets it. Before: the
        # converged target named a formula its instance does not have, unflagged.
        ps = passes()
        f = 'cheap_protein_matters(food_less_affordable_for_poor)'
        ps['b1']['13292.7']['instances'][0]['premises'].append({'role': 'premise', 'formula': f, 'en': 'x', 'status': 'supplied'})
        ps['b1']['13292.25']['target']['actual'].update(instance='13292.7#1', part='premise', formula=f)
        rv = [{'item': '13292.25', 'reviewer': 'r', 'letters': {'B': 'b1'}, 'fields': whole('13292.25', 'b1')}]
        st, conv = self.converge(self.make(ps, reviews=rv))
        self.assertIsInstance(conv['13292.25']['target']['actual']['instance'], dict)
        self.assertEqual(origin(st['claims']['13292.25']['fields']['target']), 'unresolved')

    def test_the_bare_primary(self):
        # Review D's test B: the reviewer keeps only 13292.1's primary. Before: 13292.127's exception was attached to
        # #1 (R13), and status.json still said #2.
        bare = copy.deepcopy(BASE['13292.1'])
        bare['instances'] = [i for i in bare['instances'] if i['primary']]
        bare['challenges'] = []
        st, conv = self.converge(self.make(passes(), reviews=[{'item': '13292.1', 'reviewer': 'r', 'adjudicated': bare}]))
        self.assertIsInstance(conv['13292.127']['target']['actual']['instance'], dict)
        self.assertEqual(origin(st['claims']['13292.127']['fields']['target']), 'unresolved')
        self.assertFalse([x for x in st['claims']['13292.127']['formal'] if 'R13' in x])
        # The children of the primary keep it.
        self.assertEqual(conv['13292.7']['target']['actual']['instance'], '13292.1#1')

    def test_an_additional_placement_is_resolved(self):
        # Review D's test B: the reviewer numbers 13292.121's primary #1 and its secondary #2 (the gold has them the
        # other way round). Before: 13292.180's second placement kept #1, now the primary, and failed R13.
        older = copy.deepcopy(BASE['13292.121'])
        swap = {'13292.121#1': '13292.121#2', '13292.121#2': '13292.121#1'}
        for i in older['instances']:
            i['id'] = swap[i['id']]
        for c in older['challenges']:
            c['instance'] = swap.get(c['instance'], c['instance'])
        st, conv = self.converge(self.make(passes(), reviews=[{'item': '13292.121', 'reviewer': 'r', 'adjudicated': older}]))
        self.assertEqual(conv['13292.180']['target']['other_kialo_parents'][0]['instance'], '13292.121#2')
        self.assertEqual(conv['13292.233']['target']['actual']['instance'], '13292.121#2')
        self.assertEqual(conv['13292.235']['target']['actual']['instance'], '13292.121#1')
        self.assertFalse([x for x in st['claims']['13292.180']['formal'] if 'R13' in x])

    def test_an_inserted_instance_and_the_status_value(self):
        # Review C's identity fixtures (regressions.py), on 13292.121: the reviewer inserts an instance before its
        # secondary, which becomes #3. Before: renumbered, but status.json kept the old id; a changed secondary was
        # taken by its conclusion alone; two equal conclusions left it unresolved though one matched by structure.
        def reviewed(mode):
            r = copy.deepcopy(BASE['13292.121'])
            sec = next(i for i in r['instances'] if not i['primary'])
            other = copy.deepcopy(sec)
            other['premises'] = [dict(p, formula='bad(food_less_affordable_for_poor)') if p['formula'].startswith('may_bring_about') else p
                                 for p in other['premises']]
            other['conclusion'] = {'formula': 'may_be_unwise_to_perform(tax_meat,food_less_affordable_for_poor)', 'en': 'x'}
            sec['id'], other['id'] = '13292.121#3', '13292.121#1'
            if mode == 'two_conclusions_one_structural_match':
                other['conclusion'] = copy.deepcopy(sec['conclusion'])
            if mode == 'changed_scheme':
                sec['scheme'] = dict(sec['scheme'], walton_id='negative_consequences')
            r['instances'].insert(0, other)
            for c in r['challenges']:
                c['instance'] = '13292.121#3' if c['instance'] == '13292.121#1' else c['instance']
            return r
        for mode, want, how in (('same_structure', '13292.121#3', 'structure'),
                                ('two_conclusions_one_structural_match', '13292.121#3', 'structure'),
                                ('changed_scheme', '13292.121#3', 'part and formula')):
            st, conv = self.converge(self.make(passes(), reviews=[{'item': '13292.121', 'reviewer': 'r', 'adjudicated': reviewed(mode)}]))
            self.assertEqual(conv['13292.233']['target']['actual']['instance'], want, mode)
            self.assertEqual(st['claims']['13292.233']['fields']['target']['value']['instance'], want, mode)
            got = [t for t in st['claims']['13292.233'].get('targets', []) if t['where'] == 'its target']
            self.assertEqual(got[0]['how'], how, mode)

    def test_an_independent_first_passs_not_shown_target(self):
        # Verifier C's row 8 (D144): an independent first pass writes a secondary target {"unresolved": "not shown"};
        # nothing settled it. It is now the one non-primary instance with the target's part and formula.
        ps = passes()
        for n in ps:
            ps[n]['13292.13']['target']['actual']['instance'] = {'unresolved': 'not shown'}
        st, conv = self.converge(self.make(ps, reviews=[]))
        self.assertEqual(conv['13292.13']['target']['actual']['instance'], '13292.1#2')
        self.assertEqual(st['claims']['13292.13']['fields']['target']['value']['instance'], '13292.1#2')

    def test_validate_findings_are_each_records_formal(self):
        st, conv = self.converge(self.make(passes(), reviews=[]))
        self.assertEqual(st['claims']['13292.2']['formal'], [])
        self.assertTrue([x for x in st['claims']['13292.233']['formal'] if 'R12' in x])    # gold v1's numbering
        for c in st['claims'].values():
            self.assertEqual((c['replay'], c['source_checked'], c['person_verified']), (None, False, False))


class Providers(Case):
    """B4: K19 enforced (A W23; C E4; D E11). B5: identical passes refused (A W3)."""

    def test_a_reviewer_must_name_its_real_provider(self):
        run = self.make(passes(), reviews=[], reviewer=('r', 'command'))
        self.assertIn('--provider r=', self.refused(run))
        st, _ = self.converge(run, '--provider', 'r=mistral')
        self.assertEqual(st['reviewer_provider'], 'mistral')

    def test_a_reviewer_of_an_annotating_provider_is_refused_unless_diagnostic(self):
        ps = passes()
        for n in ('b2', 'b3'):
            flip_role(ps[n]['13292.13'])
        rv = [{'item': '13292.13', 'reviewer': 'r', 'letters': {}, 'fields': {}, 'adjudicated': BASE['13292.13']}]
        run = self.make(ps, reviews=rv, reviewer=('r', 'OpenAI'))
        self.assertIn('K19', self.refused(run))
        st, _ = self.converge(run, '--diagnostic')
        self.assertEqual(origin(st['claims']['13292.13']['fields']['role']),
                         "adjudicated (diagnostic: the reviewer's provider annotated)")
        self.assertEqual(self.release['items'], [])
        self.assertTrue(st['diagnostic'])

    def test_a_review_without_the_reviewers_own_reading_is_refused_unless_diagnostic(self):
        # Change 3 (K25): the reviewer writes its own reading before it reads the passes (wag-llm's own_reading). A
        # review made without it is revision 2's, kept as a diagnostic: refused, or, with --diagnostic, releasing
        # nothing (the verification of review C's Go work, revision 3).
        ps = passes()
        for n in ('b2', 'b3'):
            flip_role(ps[n]['13292.13'])
        rv = [{'item': '13292.13', 'reviewer': 'r', 'letters': {}, 'fields': {}, 'adjudicated': BASE['13292.13']}]
        run = self.make(ps, reviews=rv, own_reading=False)
        self.assertIn('own reading', self.refused(run))
        st, _ = self.converge(run, '--diagnostic')
        self.assertEqual(self.release['items'], [])
        self.assertTrue(any('own reading' in w for w in st['diagnostic']))
        st, _ = self.converge(self.make(ps, reviews=rv))
        self.assertFalse(st['diagnostic'])

    def test_identical_passes_of_two_providers_are_refused(self):
        ps = passes()
        ps['b2'] = copy.deepcopy(ps['b1'])
        run = self.make(ps, reviews=[])
        self.assertIn('identical', self.refused(run))
        st, _ = self.converge(run, '--diagnostic')
        self.assertEqual([p[:2] for p in st['identical_passes']], [['b1', 'b2']])
        self.assertEqual(self.release['items'], [])


class Training(Case):
    """B6: the fit learns only from training units, and needs enough of them (D E3; A N3; verifier D)."""

    def test_a_named_only_run_learns_nothing(self):
        # Review D's test E, its command-line part: 22 named claims, no training unit. Before: train or None trained
        # on everything, and three accepts passed at 0.9998.
        st, _ = self.converge(self.make(passes(), reviews=[], items=sorted(NAMED)))
        x = st['claims']['13292.1']['fields']['scheme']
        self.assertEqual(x['posterior'], 0.9526)
        self.assertNotEqual(origin(x), 'consensus')
        self.assertIn('--min-train', self.report)

    def test_five_accepting_voters_pass_on_the_priors_alone(self):
        # Verifier D: with the priors alone, five accepting voters reach 0.99. The minimum training size holds them.
        names = ('drafter', 'b1', 'b2', 'b3', 'b4', 'b5')
        st, _ = self.converge(self.make(passes(names), providers={'b4': 'mistral', 'b5': 'xai'}, reviews=[], items=sorted(NAMED)))
        x = st['claims']['13292.6']['fields']['scheme']
        self.assertGreaterEqual(x['posterior'], 0.99)
        self.assertEqual(len(x['votes']), 5)
        self.assertNotEqual(origin(x), 'consensus')
        st, _ = self.converge(self.make(passes(names), providers={'b4': 'mistral', 'b5': 'xai'}, reviews=[], items=sorted(NAMED)),
                              '--min-train', '0')
        self.assertEqual(origin(st['claims']['13292.6']['fields']['scheme']), 'consensus')


class Disclosed(Case):
    """B7: disclosed.json, else the guidelines' ids of the run's own items (A N1; §1.4)."""

    def test_disclosed_json_is_read_when_present(self):
        ds = copy_dataset(self.tmp, disclosed_json={'format': 'wag-disclosed/1', 'claims': ['13292.2', '13292.3'],
                                                    'why': 'the fixture shows them'})
        st, _ = self.converge(self.make(passes(), reviews=[], dataset_dir=ds), '--gold', os.path.join(B2, 'gold.json'))
        self.assertEqual(st['disclosed']['claims'], ['13292.2', '13292.3'])
        self.assertTrue(st['disclosed']['from'].endswith('disclosed.json'))
        self.assertEqual(st['calibration']['scheme|consensus|named']['n'], 2)

    def test_without_it_the_guidelines_ids_of_the_run(self):
        ds = copy_dataset(self.tmp)
        st, _ = self.converge(self.make(passes(), reviews=[], dataset_dir=ds), '--gold', os.path.join(B2, 'gold.json'))
        self.assertEqual(sorted(st['disclosed']['claims']), sorted(NAMED))             # not 0.5, 3.1, 22.1 ...
        self.assertEqual(len(st['disclosed']['claims']), 22)
        self.assertEqual(st['calibration']['scheme|consensus|named']['n'], 22)

    def test_a_malformed_disclosed_json_is_refused(self):
        ds = copy_dataset(self.tmp, disclosed_json={'format': 'wag-disclosed/2', 'claims': ['13292.2']})
        self.assertIn('disclosed.json', self.refused(self.make(passes(), reviews=[], dataset_dir=ds)))


class Scoring(Case):
    """B8: the assigned claims, their weights, every applicable field, D115's pairing, a joint measure (C E6, E9;
    D E5, E6; A W4)."""
    GOLD_PATH = os.path.join(B2, 'gold.json')

    def test_only_the_sample_is_scored_with_its_weights(self):
        # Review C's control (E9): the chosen claims right, the context items and the thesis wrong, gave 40/77.
        chosen = ['13292.2', '13292.3', '13292.4', '13292.5', '13292.9', '13292.25', '13292.29', '13292.33']
        strata = {c: ('s1' if i % 2 else 's2') for i, c in enumerate(chosen)}
        sample = {'chosen': chosen, 'stratum_of_chosen': strata, 'inclusion_probability': {'s1': 0.5, 's2': 0.25},
                  'context': ['13292.7', '13292.13'], 'thesis': '13292.1'}
        ds = copy_dataset(self.tmp, sample_json=sample)
        ps = passes()
        for n in ps:
            for c in ps[n]:
                if c not in chosen:
                    for i in ps[n][c]['instances']:
                        if i['primary']:
                            i['scheme']['walton_id'] = 'argument_from_analogy'       # every pass wrong, alike
        st, _ = self.converge(self.make(ps, reviews=[], dataset_dir=ds), '--gold', self.GOLD_PATH)
        sc = st['scoring']['fields']['scheme']['all']
        self.assertEqual((sc['n'], sc['right']), (8, 8))
        self.assertEqual(sc['weighted']['n'], 4 * 2 + 4 * 4)
        self.assertEqual(sum(v['n'] for k, v in st['calibration'].items() if k.startswith('scheme|')), 8)

    def test_a_missing_record_and_a_field_not_voted_count(self):
        # Review D's test C, without the reviews: 28 eligible unnamed slots were scored as 27 schemes and 26 targets.
        ps = passes()
        ps['drafter']['13292.135'] = None
        ps['drafter']['13292.137']['target']['actual']['formula'] = {'unresolved': 'fixture gap'}
        st, _ = self.converge(self.make(ps, reviews=[]), '--gold', self.GOLD_PATH)
        for f in ('scheme', 'target'):
            self.assertEqual(sum(v['n'] for k, v in st['calibration'].items() if k.startswith(f + '|') and k.endswith('|not named')), 28, f)
            self.assertEqual(st['scoring']['fields'][f]['not disclosed']['n'], 28, f)
        self.assertEqual(st['calibration']['scheme|no record|not named'], {'right': 0, 'n': 1})
        # With the complete reviews (D's test C itself), both are adjudicated and scored.
        rv = [{'item': c, 'reviewer': 'r', 'adjudicated': BASE[c]} for c in ('13292.135', '13292.137')]
        st, _ = self.converge(self.make(ps, reviews=rv), '--gold', self.GOLD_PATH)
        self.assertEqual(st['scoring']['fields']['target']['not disclosed']['right'], 28)

    def test_a_question_is_scored_against_the_reading_its_target_matches(self):
        # Review D's test A (d115-cq.patch): 13292.141's canonical target with the accepted reading's question.
        alt = GOLDS['13292.141']['target']['accepted'][0]
        ps = passes()
        for n in ps:
            ps[n]['13292.141']['role']['cq'] = alt['cq']
        st, _ = self.converge(self.make(ps, reviews=[]), '--gold', self.GOLD_PATH)
        self.assertEqual(st['calibration']['cq|consensus|not named'], {'right': 27, 'n': 28})
        self.assertEqual(st['scoring']['joint']['not disclosed']['right'], 27)
        for n in ps:                                                    # the reading's target with its question
            ps[n]['13292.141']['target']['actual'] = {k: alt[k] for k in ('claim', 'instance', 'part', 'formula')}
        st, _ = self.converge(self.make(ps, reviews=[]), '--gold', self.GOLD_PATH)
        self.assertEqual(st['calibration']['cq|consensus|not named'], {'right': 28, 'n': 28})
        self.assertEqual(st['scoring']['joint']['not disclosed']['right'], 28)

    def test_coverage_and_correctness_apart(self):
        # Review D's test D: an unresolved field whose retained value is right scored zero, and nothing said so.
        ps = passes()
        ps['b1']['13292.135']['role']['kind'] = 'none'
        st, _ = self.converge(self.make(ps, reviews=[]), '--gold', self.GOLD_PATH)
        r = st['scoring']['fields']['role']['not disclosed']
        self.assertEqual((r['n'], r['covered'], r['right']), (28, 27, 27))
        self.assertEqual(r['retained_on_unresolved'], {'n': 1, 'right': 1})
        self.assertEqual((r['coverage'], r['correct'], r['correct_given_a_value']), (round(27 / 28, 4), round(27 / 28, 4), 1.0))
        self.assertEqual(st['calibration']['role|unresolved|not named'], {'right': 0, 'n': 1})

    def test_the_narrative_form_is_never_scored_against_gold_v1(self):
        ps = passes()
        for n in ps:
            ps[n]['13292.2']['narrative_form'] = 'example'
        st, _ = self.converge(self.make(ps, reviews=[]), '--gold', self.GOLD_PATH)
        self.assertEqual(st['scoring']['fields']['narrative']['all']['n'], 0)
        self.assertEqual(st['scoring']['fields']['narrative']['all']['gaps'], 50)


class Release(Case):
    """B9, §1.6: the release view (D E11; C S9)."""

    def test_only_settled_and_formally_clean_records(self):
        ps = passes()
        for n in ('b2', 'b3'):
            flip_role(ps[n]['13292.13'])
        st, conv = self.converge(self.make(ps, reviews=[]))
        self.assertEqual(self.release['format'], 'wag-release/1')
        got = {r['kialo_claim_id']: r for r in self.release['items']}
        self.assertIn('13292.2', got)
        self.assertNotIn('13292.13', got)                              # its role is unresolved
        self.assertNotIn('13292.233', got)                             # validate.py's R12 (gold v1's numbering)
        for c, r in got.items():
            s = r['status']
            self.assertEqual(s['formal'], [])
            self.assertTrue(all(origin(x) in ('consensus', 'adjudicated') for x in s['fields'].values() if origin(x) != 'not voted'), c)
            self.assertEqual({k: v for k, v in r.items() if k != 'status'}, conv[c])
        self.assertEqual(len(got) + len(self.release['held_back']), len(conv))
        # released.json: the same records, a format-2 annotation file, for validate.py and the replay
        rel = self.released
        self.assertEqual(rel['format'], 'wag-annotation/2')
        self.assertEqual([r['kialo_claim_id'] for r in rel['items']], [r['kialo_claim_id'] for r in self.release['items']])
        self.assertEqual({r['kialo_claim_id']: r for r in rel['items']}, {c: conv[c] for c in got})


class Narrative(Case):
    """B10, §1.7: the narrative form, a seventh field."""

    def test_it_is_voted(self):
        # Every pass gives a narrative form ("none" mostly, so that the combiner can learn the field's rates), but
        # none on 13292.4; b1 differs on 13292.3.
        ps = passes()
        for n in ps:
            for c, r in ps[n].items():
                r['narrative_form'] = 'none'
            ps[n]['13292.2']['narrative_form'] = 'example'
            ps[n]['13292.3']['narrative_form'] = 'story' if n != 'b1' else 'anecdote'
            del ps[n]['13292.4']['narrative_form']
        st, _ = self.converge(self.make(ps, reviews=[]))
        f = {c: st['claims'][c]['fields']['narrative'] for c in ('13292.2', '13292.3', '13292.4')}
        self.assertEqual((origin(f['13292.2']), f['13292.2']['value']), ('consensus', 'example'))
        self.assertEqual((origin(f['13292.3']), f['13292.3']['votes']['openai']), ('unresolved', 'reject'))
        self.assertEqual(origin(f['13292.4']), 'not voted')


class Alignment(Case):
    """B10, §1.5: an atom alignment applied before any value is read, agreement raw and aligned."""

    def align(self, run, **doc):
        p = os.path.join(self.tmp, 'align.json')
        dump(dict({'format': 'wag-atom-alignment/1', 'dataset': 'kialo-13292-batch2', 'run': run,
                        'map': {'meat_industry_hurt': 'meat_industry_harmed'}, 'new_atoms': {},
                        'decisions': [{'atoms': ['meat_industry_hurt', 'meat_industry_harmed'], 'to': 'meat_industry_harmed',
                                       'why': 'one meaning'}],
                        'from': {'replies': 'r.json', 'reply_sha256': '0' * 64, 'prompt_sha256': '1' * 64}}, **doc), p)
        return p

    def test_a_proposed_atom_aligned_to_the_lexicon(self):
        # The reviewer and b1 wrote 13292.9's atom meat_industry_harmed as a proposed atom, meat_industry_hurt; the
        # drafter's 13292.12 targets 13292.9#2's premise in the lexicon's atom. Raw, no instance has its structure.
        def hurt(rec):
            rec = json.loads(json.dumps(rec).replace('meat_industry_harmed', 'meat_industry_hurt'))
            rec['proposed_atoms'] = {'meat_industry_hurt': 'the meat industry is hurt'}
            return rec
        ps = passes()
        ps['b1']['13292.9'] = hurt(ps['b1']['13292.9'])
        rv = [{'item': '13292.9', 'reviewer': 'r', 'letters': {}, 'fields': {}, 'adjudicated': hurt(BASE['13292.9'])}]
        run = self.make(ps, reviews=rv)
        st, conv = self.converge(run)
        self.assertIsInstance(conv['13292.12']['target']['actual']['instance'], dict)           # raw: unresolved
        st, conv = self.converge(run, '--align', self.align(run))
        self.assertEqual(conv['13292.12']['target']['actual']['instance'], '13292.9#2')
        self.assertNotIn('meat_industry_hurt', json.dumps(conv['13292.9']))
        self.assertNotIn('proposed_atoms', conv['13292.9'])                     # the aligned atom is the lexicon's
        a = st['alignment']['agreement']['b1']['instances']
        self.assertLess(a['raw'][0], a['aligned'][0])
        self.assertGreater(st['alignment']['rewritten']['b1'], 0)
        self.assertGreater(st['alignment']['rewritten']['the reviewer'], 0)
        self.assertEqual(st['alignment']['rewritten']['drafter'], 0)

    def test_an_alignment_to_an_unknown_atom_is_refused(self):
        run = self.make(passes(), reviews=[])
        self.assertIn('neither', self.refused(run, '--align', self.align(run, map={'x_y': 'not_an_atom_anywhere'})))
        self.assertIn('wag-atom-alignment/1', self.refused(run, '--align', self.align(run, format='wag-atom-alignment/0')))


class Sources(Case):
    """B11, §1.1: each annotator's replies counted by their source, from relay.py's files."""

    def test_the_sources_of_each_relay_pass(self):
        ps = passes()
        files, commands = {}, {}
        for n, src in (('b1', 'kit-file'), ('b2', 'export'), ('b3', 'saved-page')):
            files[n] = os.path.join(self.tmp, n + '-replies.json')
            replies = {c: {'text': '{}', 'sha256': '0', 'source': src} for c in BASE}
            replies['13292.2']['source'] = 'export'
            dump({'format': 'wag-route-replies/2', 'route': 'package', 'kit': None if n == 'b3' else 'kit-a',
                  'replies': replies}, files[n])
            commands[n] = [sys.executable, '-I', os.path.join(HERE, 'relay.py'), files[n]]
        run = self.make(ps, providers=dict.fromkeys(('b1', 'b2', 'b3'), 'command'), reviews=[], commands=commands)
        st, _ = self.converge(run, '--provider', 'b1=openai', '--provider', 'b2=gemini', '--provider', 'b3=deepseek')
        s = st['sources']
        self.assertEqual(s['b1']['sources'], {'kit-file': 49, 'export': 1})
        self.assertEqual(s['b2']['sources'], {'export': 50})
        self.assertEqual(s['b3']['files'][0]['kit'], None)
        self.assertNotIn('drafter', s)                                           # no relay: nothing to read
        self.assertIn('kit-file 49', self.report)


if __name__ == '__main__':
    unittest.main()
