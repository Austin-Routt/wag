"""Tests of converge.py (docs/kialo-protocol.md, K19-K27, K41; D144, D145): python3 -I test_converge.py

Each case is a review of revision 2's own (verify/r2-reviews-2026-12-05: A E3, E4, W3, W5, W23, N1, N3; C E4-E6,
E9, E12; D E1, E3-E6, E11), ported onto gold v1's records as the reviews' verifiers ported them: four passes made
from gold v1, each with its own reasons (notes.text), as independent passes write them, and a reviewer's file. The
real run's breaks (review D's, replayed by its verifier) are rebuilt the same way: 13292.1's two instances share one
conclusion; 13292.104, .108 and .127 target its #2; 13292.208 names a premise of a record the reviewer replaced;
13292.180 has a second placement; 13292.8 is D102-unresolved with polarity "for". A diagnostic run, a disclosed.json,
a sample.json, an atom alignment and relay replies files are made in temporary folders.

R3.1 (the reviews of revision 3, verify/r3-reviews-2026-12-05: A E1-E3, E7, E10, E12, E13, W5, W6; B E1-E3, W1, W2,
its convergence report's E1-E4, W1, W2; the verifiers V1 and V2) adds a class for each row of the convergence worker's
list, each case a review's or a verifier's own, ported, failing on ab82798. Since R3.1 each pass also has its own
confidence in each role, so that no two passes are one without their free text (the identical-pass guard compares them
so), and the reviewer writes its own reading of each claim it reviews (review/own-NAME.json), made from gold v1's
records as a new record numbers them.
"""
import collections, contextlib, copy, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, unittest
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


def fresh(recs):
    """Records as a new record numbers its instances (R12, docs/annotation-records.md §5): its primary first, as
    <claim>#1, the others after it in their order; every reference to an instance follows (targets, further
    placements, challenges). Gold v1 keeps the ids its history gave nine of its records."""
    new, ids = collections.OrderedDict(), {}
    for c, r in recs.items():
        r = copy.deepcopy(r)
        r['instances'] = [i for i in r['instances'] if i.get('primary') is True] + [i for i in r['instances'] if i.get('primary') is not True]
        for k, i in enumerate(r['instances'], 1):
            ids[i['id']] = '%s#%d' % (c, k)
        r.pop('retired', None)
        new[c] = r
    for r in new.values():
        t = r.get('target') or {}
        for i in r['instances']:
            i['id'] = ids[i['id']]
        for e in [t.get('actual') or {}] + list(t.get('other_kialo_parents') or []) + list(r.get('challenges') or []):
            if isinstance(e.get('instance'), str):
                e['instance'] = ids.get(e['instance'], e['instance'])
    return new


FRESH = fresh(BASE)                      # the reviewer's own readings: an independent first pass's records


def passes(names=tuple(PROVIDERS)):
    """Passes made from gold v1's records, each with its own reasons and its own confidence in each role: no two are
    identical, even without their free text (the identical-pass guard compares them so; B conv W1)."""
    out = {}
    for k, n in enumerate(names):
        recs = copy.deepcopy(BASE)
        for r in recs.values():
            r['notes'] = dict(r.get('notes') or {}, text=((r.get('notes') or {}).get('text') or '') + ' [' + n + ']')
            r['role']['confidence'] = round(r['role']['confidence'] - 0.01 * k, 2)
        out[n] = recs
    return out


def fresh_passes(names=tuple(PROVIDERS)):
    """passes(), made from FRESH: the records as a new record numbers its instances, so that no record fails R12 (gold
    v1 keeps the ids its history gave nine records, and 13292.121 is held for it in passes())."""
    out = {}
    for k, n in enumerate(names):
        recs = copy.deepcopy(FRESH)
        for r in recs.values():
            r['notes'] = dict(r.get('notes') or {}, text=((r.get('notes') or {}).get('text') or '') + ' [' + n + ']')
            r['role']['confidence'] = round(r['role']['confidence'] - 0.01 * k, 2)
        out[n] = recs
    return out


def proposals_of(ps, reviews=(), reviewer='r'):
    """R3.1 §1.1: every atom the passes propose, and the records the reviewer wrote whole in REVIEWS (under review:NAME,
    as the alignment task collects them since the independent review of 6 December, E3), as ALIGN.json lists the
    proposals it aligned: [{"pass", "claim", "atom", "english"}], sorted."""
    out = [{'pass': n, 'claim': c, 'atom': a, 'english': e} for n, recs in ps.items() for c, r in recs.items()
           if r is not None for a, e in (r.get('proposed_atoms') or {}).items()]
    out += [{'pass': 'review:' + reviewer, 'claim': r['item'], 'atom': a, 'english': e} for r in reviews
            if isinstance(r.get('adjudicated'), dict) for a, e in (r['adjudicated'].get('proposed_atoms') or {}).items()]
    return sorted(out, key=lambda p: (p['pass'], p['claim'], p['atom']))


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
             commands=None, own_reading=True, own=None):
        """A run folder: the passes (name -> {claim: record or None}), run.json, and the reviewer's files. Where the
        reviewer reads first (own_reading), review/own-NAME.json holds its own reading of each claim it reviewed (a
        review that did not fail), as wag-llm writes it (R3.1 §1.2): own, {claim: record}, or by default each claim's
        fresh reading; own=False writes none."""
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
        if reviewer and own_reading and own is not False and (own or reviews):
            reads = own if own is not None else {r['item']: copy.deepcopy(FRESH[r['item']]) for r in reviews
                                                 if not r.get('error') and r['item'] in FRESH}
            dump({'reviewer': reviewer[0], 'format': HEAD['format'], 'case': HEAD['case'],
                  'items': [reads[c] for c in BASE if reads.get(c) is not None]},
                 os.path.join(run, 'review', 'own-' + reviewer[0] + '.json'))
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

    def test_the_posterior_names_the_value_it_is_of(self):
        # The posterior and the votes are of the drafter's value, the one the combiner scored. Where the record taken
        # gives another value, or none, posterior_of names the drafter's beside the posterior; where the field keeps the
        # drafter's value, as the votes compare it, there is none. Before: b2's "rebuttal", adjudicated, stood beside
        # the posterior of the drafter's premise_attack, as 31115.182's expert_opinion stood beside 0.0033, the
        # posterior of the drafter's other.
        ps = passes()
        for n in ('b2', 'b3'):
            flip_role(ps[n]['13292.13'])
        adj = copy.deepcopy(BASE['13292.2'])
        adj['target']['actual']['formula'] = {'unresolved': 'The relation cannot be determined.'}
        rv = [{'item': '13292.13', 'reviewer': 'r', 'letters': {'B': 'b2'}, 'fields': whole('13292.13', 'b2')},
              {'item': '13292.2', 'reviewer': 'r', 'letters': {}, 'fields': {}, 'adjudicated': adj}]
        st, _ = self.converge(self.make(ps, reviews=rv))
        f = st['claims']['13292.13']['fields']
        for k, final, drafted in (('role', 'rebuttal', 'premise_attack'), ('polarity', 'for', 'against')):
            x = f[k]
            self.assertEqual((origin(x), x['value'], x['posterior_of']), ('adjudicated', final, drafted), k)
            self.assertEqual(x['votes'], {'deepseek': 'reject', 'gemini': 'reject', 'openai': 'accept'}, k)
            self.assertEqual(list(x).index('posterior_of'), list(x).index('posterior') + 1, k)
        self.assertEqual({k for k, x in f.items() if 'posterior_of' in x}, {'role', 'polarity'})
        # A record that leaves the relation open (D102): no value, the posterior the drafter's.
        f = st['claims']['13292.2']['fields']
        drafter = ps['drafter']
        for k in ('target', 'role', 'cq'):
            self.assertEqual((origin(f[k]), f[k]['value'], f[k]['posterior_of']),
                             ('unresolved', None, converge.value(k, drafter['13292.2'], drafter)), k)
        self.assertEqual(f['target']['posterior_of']['formula'], BASE['13292.2']['target']['actual']['formula'])
        self.assertNotIn('posterior_of', f['polarity'])
        # Every field of a claim whose fields keep the drafter's values: consensus, or unresolved by a partial review.
        rv = [{'item': '13292.13', 'reviewer': 'r', 'letters': {'A': 'drafter', 'B': 'b2'},
               'fields': {'role': {'choice': 'B', 'annotator': 'b2', 'why': 'the guidelines'}}}]
        st, _ = self.converge(self.make(ps, reviews=rv))
        f = st['claims']['13292.13']['fields']
        self.assertEqual((origin(f['role']), f['role']['reviewer_choice']['value']), ('unresolved', 'rebuttal'))
        self.assertFalse([(c, k) for c, s in st['claims'].items() for k, x in s['fields'].items()
                          if 'posterior_of' in x])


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
        # With --min-train 0, revision 3 made it consensus. Since R3.1 a field with no training unit of its own is not
        # (A W6; B W1): here no field has one.
        st, _ = self.converge(self.make(passes(names), providers={'b4': 'mistral', 'b5': 'xai'}, reviews=[], items=sorted(NAMED)),
                              '--min-train', '0')
        x = st['claims']['13292.6']['fields']['scheme']
        self.assertEqual((origin(x), st['training_units']['scheme']), ('unresolved', 0))
        self.assertIn('no training unit of its own', x['contested'])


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
            self.assertEqual({k: v for k, v in r.items() if k != 'status'}, converge.release_view(conv[c], self.release['held_back']))
        self.assertEqual(len(got) + len(self.release['held_back']), len(conv))
        # released.json: the same records, a format-2 annotation file, for validate.py and the replay
        rel = self.released
        self.assertEqual(rel['format'], 'wag-annotation/2')
        self.assertEqual([r['kialo_claim_id'] for r in rel['items']], [r['kialo_claim_id'] for r in self.release['items']])
        self.assertEqual({r['kialo_claim_id']: r for r in rel['items']}, {c: converge.release_view(conv[c], self.release['held_back']) for c in got})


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

    def align(self, run, ps=None, rv=(), **doc):
        """ALIGN.json as align.py writes it (R3.1 §1.1): its map, its decisions, and the proposals it aligned, by default
        those of the passes ps and of the reviewer's records in its reviews rv (E3 of the review of 6 December)."""
        p = os.path.join(self.tmp, 'align.json')
        dump(dict({'format': 'wag-atom-alignment/1', 'dataset': 'kialo-13292-batch2', 'run': run,
                        'map': {'meat_industry_hurt': 'meat_industry_harmed'}, 'new_atoms': {},
                        'decisions': [{'atoms': ['meat_industry_hurt', 'meat_industry_harmed'], 'to': 'meat_industry_harmed',
                                       'why': 'one meaning'}],
                        'proposals': proposals_of(ps or {}, rv), 'inputs': {},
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
        # Raw, 13292.12's target was left unresolved. Since R3.1 a run whose passes propose an atom is aligned first (§1.1).
        # The reviewer's record proposes it too, and is rewritten by the map: the alignment lists its proposal (E3).
        self.assertIn('align them first', self.refused(run))
        st, conv = self.converge(run, '--align', self.align(run, ps, rv))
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


# --- R3.1: the convergence worker's rows (verify/r3.1-2026-12-05/SPEC.md §2). Each case is a review's or a verifier's
# own (verify/r3-reviews-2026-12-05), ported; each failed on ab82798. ------------------------------------------------

GOLD_PATH = os.path.join(B2, 'gold.json')
SECONDARY = sorted(c for c, it in GOLDS.items() if 'secondary' in converge.ag.field_value('target_instance_v2', it, GOLDS))
PARAPHRASE = 'Secondary instance not shown in this independent package prompt.'   # the archived revision-2 pass a's words


def sha(path):
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def named_by(rec):
    """The claims a record names: its target, its further placements' exact targets, its challenges' instances (V1's
    names). A further placement kept as a Kialo fact, its claim_id and relation without an exact target, names no
    record of the release (D162)."""
    tg = rec.get('target') or {}
    out = {(tg.get('actual') or {}).get('claim')} | {o.get('claim_id') for o in tg.get('other_kialo_parents') or []
                                                     if set(converge.EXACT) & set(o)}
    out |= {c['instance'].rsplit('#', 1)[0] for c in rec.get('challenges') or [] if isinstance(c.get('instance'), str)}
    return out - {None, rec['kialo_claim_id']}


class UnresolvedTargets(Case):
    """W1 (A E3; B E2, conv E2; V1's UnresolvedTargets): an unresolved instance is resolved by D144 or listed for
    review, never kept."""

    def test_not_shown_in_a_passs_own_words(self):
        # The archived revision-2 pass a wrote all 18 of its markers so. Before: none of gold v1's 17 secondary targets
        # was resolved, 13 were released unresolved under a target "consensus", and the joint measure fell to 20/28.
        ps = passes()
        for n in ps:
            for c in SECONDARY:
                ps[n][c]['target']['actual']['instance'] = {'unresolved': PARAPHRASE}
        st, conv = self.converge(self.make(ps, reviews=[]), '--gold', GOLD_PATH)
        for c in SECONDARY:
            self.assertEqual(conv[c]['target']['actual']['instance'], BASE[c]['target']['actual']['instance'], c)
        self.assertEqual(st['scoring']['joint']['not disclosed']['right'], 28)
        self.assertEqual(st['targets_for_review'], [])

    def test_any_other_unresolved_instance_is_listed_for_review(self):
        # Review A's marker on 13292.13, Review B's on 13292.7. Before: target "consensus" at 0.9999, no entry in
        # targets_for_review, and the record released with the unresolved instance. B's is not resolved by part and
        # formula, which would take 13292.1#2 where gold v1 has #1.
        for cid, why in (('13292.13', 'The secondary instance is not identifiable from the evidence.'),
                         ('13292.7', 'two readings remain plausible')):
            ps = passes()
            for n in ps:
                ps[n][cid]['target']['actual']['instance'] = {'unresolved': why}
            st, conv = self.converge(self.make(ps, reviews=[]))
            self.assertIn(cid, [x['claim'] for x in st['targets_for_review']], cid)
            self.assertEqual(origin(st['claims'][cid]['fields']['target']), 'unresolved', cid)
            self.assertNotIn(cid, {r['kialo_claim_id'] for r in self.release['items']}, cid)
            self.assertIsInstance(conv[cid]['target']['actual']['instance'], dict, cid)


class OmittedKeys(Case):
    """W2 (A E12; V1's OmittedKeys): a required key a record omits is no value, never an explicit "none" or no
    question, and so not covered and not right."""

    def test_the_reviewers_record_without_scheme_and_question(self):
        # Review A's case (checks/scoring.py, removed_required_keys): 13292.135's record without its scheme object and
        # role.cq, taken whole. Before: scheme, fit and cq "adjudicated" as none and no question, covered and right.
        ps = passes()
        ps['drafter']['13292.135'] = None
        adj = copy.deepcopy(BASE['13292.135'])
        del adj['instances'][0]['scheme']
        del adj['role']['cq']
        st, _ = self.converge(self.make(ps, reviews=[{'item': '13292.135', 'reviewer': 'r', 'adjudicated': adj}]), '--gold', GOLD_PATH)
        for f in ('scheme', 'fit', 'cq'):
            self.assertNotIn(origin(st['claims']['13292.135']['fields'][f]), ('adjudicated', 'consensus'), f)
            self.assertEqual(st['scoring']['fields'][f]['not disclosed']['covered'], 27, f)

    def test_the_drafters_record_without_its_scheme(self):
        # V1's v1_missing_keys.py: before, scheme "consensus" with the value none, covered and right 28 of 28.
        ps = passes()
        del next(i for i in ps['drafter']['13292.135']['instances'] if i['primary'])['scheme']
        st, _ = self.converge(self.make(ps, reviews=[]), '--gold', GOLD_PATH)
        self.assertEqual(origin(st['claims']['13292.135']['fields']['scheme']), 'not voted')
        self.assertEqual(st['scoring']['fields']['scheme']['not disclosed']['covered'], 27)

    def test_the_drafters_record_without_its_question(self):
        # V1's v1_missing_keys.py, 13292.2 without role.cq: before, cq "consensus" as no question, 28 of 28.
        ps = passes()
        del ps['drafter']['13292.2']['role']['cq']
        st, _ = self.converge(self.make(ps, reviews=[]), '--gold', GOLD_PATH)
        self.assertEqual(origin(st['claims']['13292.2']['fields']['cq']), 'not voted')
        self.assertEqual(st['scoring']['fields']['cq']['not disclosed']['covered'], 27)


class OwnReading(Case):
    """W6, convergence part (R3.1 §1.2; A E2, E4; B E3, native 1 and 2; V2): each claim reviewed has the reviewer's
    own reading in review/own-NAME.json, a record with instances that passes the record checks; run.json's
    own_reading flag is not enough."""

    def reviewed_whole(self, names=('drafter', 'b1'), **kw):
        # Review A's fixture (checks.py, two_coding_slots_reviewer_review_all_no_own_payloads): a drafter and one other
        # provider, and a reviewer whose 50 complete records are the drafter's; run.json's own_reading is true.
        ps = passes(names=names)
        return self.make(ps, reviews=[dict(item=k, reviewer='r', adjudicated=copy.deepcopy(v)) for k, v in ps['drafter'].items()], **kw)

    def test_the_flag_without_a_reading_is_refused(self):
        # Before: 37 released. Review B's native control 2 is the same run: a reading file lost after every review.
        run = self.reviewed_whole(own=False)
        self.assertIn('reviewed 50 claims without its own reading of them', self.refused(run))
        st, _ = self.converge(run, '--diagnostic')
        self.assertEqual(self.release['items'], [])
        self.assertTrue(any('without its own reading' in w for w in st['diagnostic']))
        r = st['claims']['13292.2']['review']
        self.assertEqual((r['outcome'], r['own_reading']), ('reviewed', False))
        self.assertIn('there is no review/own-r.json', r['why_no_own_reading'])

    def test_an_empty_reading_is_refused(self):
        # Review B's native control 1 (TestAuditEmptyOwnReading): the reviewer replies {"instances": []} for its reading of
        # 13292.13, and its review is taken as read first.
        ps = passes()
        for n in ('b2', 'b3'):
            flip_role(ps[n]['13292.13'])
        rv = [{'item': '13292.13', 'reviewer': 'r', 'letters': {}, 'fields': {}, 'adjudicated': BASE['13292.13']}]
        run = self.make(ps, reviews=rv, own={'13292.13': {'kialo_claim_id': '13292.13', 'instances': []}})
        self.assertIn('13292.13: its reading in review/own-r.json has no instances', self.refused(run))

    def test_a_reading_the_record_checks_refuse_is_refused(self):
        rv = [{'item': '13292.13', 'reviewer': 'r', 'letters': {}, 'fields': {}, 'adjudicated': BASE['13292.13']}]
        bad = copy.deepcopy(FRESH['13292.13'])
        del bad['role']['cq']
        e = self.refused(self.make(passes(), reviews=rv, own={'13292.13': bad}))
        self.assertIn('13292.13: its reading in review/own-r.json fails the record checks: R16 role.cq is missing', e)
        # A file of another case's readings.
        run = self.make(passes(), reviews=rv)
        p = os.path.join(run, 'review', 'own-r.json')
        dump(dict(read(p), case='kialo-67251'), p)
        self.assertIn("13292.13: the record checks refuse review/own-r.json: case.json: R16 the file names the case "
                      "'kialo-67251', not 'kialo-13292'", self.refused(run))

    def test_a_reading_of_each_claim_reviewed(self):
        # The control: every reading there. A reading's target in a claim the reviewer did not read is not looked up,
        # as Go's record checks do not (13292.13 alone; 13292.1 alone, whose discussion's instance no read claim targets).
        st, _ = self.converge(self.reviewed_whole())
        self.assertFalse(st['diagnostic'])
        self.assertEqual({(c['review']['outcome'], c['review']['own_reading']) for c in st['claims'].values()}, {('reviewed', True)})
        for cid in ('13292.13', '13292.1'):
            rv = [{'item': cid, 'reviewer': 'r', 'letters': {}, 'fields': {}, 'adjudicated': BASE[cid]}]
            st, _ = self.converge(self.make(passes(), reviews=rv))
            self.assertEqual(st['claims'][cid]['review'], {'outcome': 'reviewed', 'own_reading': True}, cid)

    def test_readings_made_alone_are_checked_alone(self):
        # R3.1's integration: the reviewer reads each claim with no annotation of another (run.go, ownRequest), and Go
        # takes a reading its record checks pass read alone (ownProblem): its target is not looked up in the reviewer's
        # other readings. Here its reading of 13292.13 names, at 13292.1#2, a formula that its reading of 13292.1 does
        # not hold there, as readings made alone may. Go takes both. Before: converge.py read them together and refused
        # wave 0's run ("R13 the target names brings_about(...), which is not a premise of 13292.1#2"), which Go, having
        # taken the reading, would never ask again: the run could not go on.
        ps = passes()
        own = {c: copy.deepcopy(FRESH[c]) for c in ps['drafter']}
        own['13292.13']['target']['actual']['formula'] = 'brings_about(tax_meat,food_less_affordable_for_poor)'
        st, _ = self.converge(self.make(ps, reviews=RunProfile.every_claim(None, ps), own=own), '--review-all')
        self.assertEqual(st['claims']['13292.13']['review'], {'outcome': 'reviewed', 'own_reading': True})
        self.assertFalse(st['diagnostic'])
        # A reading's own defect is still refused, alone or among the others (a role with no cq, as above).
        del own['13292.7']['role']['cq']
        e = self.refused(self.make(ps, reviews=RunProfile.every_claim(None, ps), own=own), '--review-all')
        self.assertIn('13292.7: its reading in review/own-r.json fails the record checks: R16 role.cq is missing', e)
        self.assertNotIn('13292.13', e)


class RunProfile(Case):
    """Wave 0's run profile (K34, K19; A E2; B W1, conv W1): with --review-all, every claim is reviewed after the
    reviewer's own reading, by a panel of three providers besides the drafter's."""

    def every_claim(self, ps, but=()):
        return [{'item': c, 'reviewer': 'r', 'letters': {'A': 'drafter'}, 'fields': whole(c, 'drafter', 'A')}
                for c in ps['drafter'] if c not in but]

    def test_the_profile(self):
        ps = passes()
        st, _ = self.converge(self.make(ps, reviews=self.every_claim(ps)), '--review-all')
        self.assertEqual((st['diagnostic'], st['review_all']), ([], True))
        self.assertEqual({c['review']['outcome'] for c in st['claims'].values()}, {'reviewed'})
        self.assertTrue(self.release['items'])

    def test_completed_reviews_cannot_hide_a_missing_coding_reply(self):
        ps = passes()
        del ps['b2']['13292.13']
        run = self.make(ps, reviews=self.every_claim(ps))
        self.assertIn('incomplete coding passes', self.refused(run, '--review-all'))
        status, _ = self.converge(run, '--review-all', '--diagnostic')
        self.assertEqual(status['released'], 0)
        # Answer-once runs may finish after a real response that did not yield a record.
        config = os.path.join(run, 'run.json')
        settings = read(config)
        settings['settings']['answer_once'] = True
        dump(settings, config)
        with open(os.path.join(run, 'calls.jsonl'), 'w', encoding='utf-8') as stream:
            stream.write(json.dumps({'role': 'annotator', 'name': 'b2', 'item': '13292.13',
                                     'call': {'response': {'text': 'unable to code'}}}) + '\n')
        self.assertFalse(self.converge(run, '--review-all')[0]['diagnostic'])

    def test_freezer_ancestry_and_roles_are_checked_at_release(self):
        ps = passes()
        ds = copy_dataset(self.tmp)
        run = self.make(ps, reviews=self.every_claim(ps), dataset_dir=ds)
        path = os.path.join(ds, 'lexicon.provenance.json')
        self.assertIn('requires lexicon.provenance.json', self.refused(run, '--require-frozen-lexicon'))
        doc = {'format': 'wag-lexicon-provenance/1', 'diagnostic': [],
               'task': {'inputs': {'items.json': sha(os.path.join(ds, 'items.json'))}},
               'case': {'sha256': sha(os.path.join(ds, 'case.json'))},
               'lexicon_sha256': sha(os.path.join(ds, 'lexicon.json')),
               'from': {'pass': 'lexicon-adjudicate', 'annotator': {'provider': 'alibaba'}},
               'built_by': {'annotator': {'provider': 'separate-builder'}},
               'checked_by': {'verdict': 'revise', 'annotator': {'provider': 'separate-checker'}}}
        dump(doc, path)
        status, _ = self.converge(run, '--review-all', '--require-frozen-lexicon')
        self.assertGreater(status['released'], 0)
        self.assertEqual(self.release['lexicon_receipt']['sha256'], sha(path))
        doc['diagnostic'] = ['builder was unverified']
        dump(doc, path)
        self.assertIn('diagnostic lexicon', self.refused(run, '--review-all'))
        self.assertEqual(self.converge(run, '--review-all', '--diagnostic')[0]['released'], 0)
        doc['diagnostic'] = []
        doc['built_by']['annotator']['provider'] = 'OpenAI'
        dump(doc, path)
        self.assertIn('builder also codes', self.refused(run, '--review-all'))
        doc['case']['sha256'] = '0' * 64
        dump(doc, path)
        self.assertIn('case hash differs', self.refused(run, '--diagnostic'))

    def receipt(self, ds, builder='separate-builder', checker='separate-checker', diagnostic=()):
        """A freezer receipt beside the dataset ds, its builder and checker of the providers given."""
        doc = {'format': 'wag-lexicon-provenance/1', 'diagnostic': list(diagnostic),
               'task': {'inputs': {'items.json': sha(os.path.join(ds, 'items.json'))}},
               'case': {'sha256': sha(os.path.join(ds, 'case.json'))},
               'lexicon_sha256': sha(os.path.join(ds, 'lexicon.json')),
               'from': {'pass': 'lexicon-adjudicate', 'annotator': {'provider': 'alibaba'}},
               'built_by': {'annotator': {'provider': builder}},
               'checked_by': {'verdict': 'revise', 'annotator': {'provider': checker}}}
        dump(doc, os.path.join(ds, 'lexicon.provenance.json'))
        return doc

    def deviations(self, *allows, **extra):
        """A wag-declared-deviations/1 file allowing the overlaps given as (role, provider, overlap)."""
        path = os.path.join(self.tmp, 'deviations%d.json' % len(os.listdir(self.tmp)))
        dev = dict({'id': 'deviation 1', 'rule': 'K12', 'text': 'Five providers, not seven.', 'declared': '2026-12-05',
                    'by': 'owner', 'allows': [{'role': r, 'provider': p, 'overlap': o} for r, p, o in allows]}, **extra)
        dump({'format': 'wag-declared-deviations/1', 'deviations': [dev]}, path)
        return path

    def proxy(self, votes, provider='mistral', sha_=None, **extra):
        """A wag-proxy-votes/1 file of VOTES ({claim: (choice, reason)}) by a proxy of PROVIDER, and the owner's
        declaration of it (D155), naming its provider and the file's sha256 (or SHA_)."""
        vp = os.path.join(self.tmp, 'votes%d.json' % len(os.listdir(self.tmp)))
        dump(dict({'format': 'wag-proxy-votes/1', 'proxy': {'provider': provider, 'model': 'a model'}, 'agreed_by': 'owner',
                   'blind': False, 'votes': [{'claim': c, 'choice': ch, 'reason': why} for c, (ch, why) in votes.items()]},
                  **extra), vp)
        return vp, self.deviations(rule='D155', proxy={'provider': provider, 'votes_sha256': sha_ or sha(vp)})

    def given_to_a_person(self, ps, c, **review):
        """Every claim reviewed, C by a review that asked for a person (K27), its letters naming two passes."""
        return self.every_claim(ps, but=(c,)) + [dict({'item': c, 'reviewer': 'r', 'needs_human': True,
                                                       'letters': {'A': 'drafter', 'B': 'b1'},
                                                       'fields': whole(c, 'drafter', 'A'), 'notes': 'check it'}, **review)]

    def test_a_proxy_vote_closes_a_claim_the_review_gave_to_a_person(self):
        # D155: a claim the review gave to a person is held (K27: no person in the pilot); the proxy the owner declared
        # closes it by choosing one of its readings, taken whole, and the release says so.
        ps = passes()
        c = '13292.13'
        run = self.make(ps, reviews=self.given_to_a_person(ps, c))
        self.converge(run, '--review-all')
        self.assertIn('the reviewer asked for a person (K27; no person in the pilot, D143)', self.release['held_back'][c])
        vp, dev = self.proxy({c: ('B', 'the reading the guidelines give')})
        status, _ = self.converge(run, '--review-all', '--deviations', dev, '--proxy-votes', vp)
        s = status['claims'][c]
        self.assertEqual((s['proxy_vote']['choice'], s['proxy_vote']['record'], s['record']), ('B', 'b1', 'b1'))
        self.assertEqual(s['proxy_vote']['reason'], 'the reading the guidelines give')
        self.assertNotIn(c, self.release['held_back'])
        self.assertIn(c, [x['kialo_claim_id'] for x in self.release['items']])
        self.assertTrue(all(origin(x) in ('consensus', 'closed', 'not voted') for x in s['fields'].values()), s['fields'])
        self.assertEqual(s['fields']['target']['exact']['origin'], 'closed')
        self.assertEqual((self.release['tier'], self.release['proxy_votes']['closed'], self.release['proxy_votes']['blind']),
                         ('declared deviation', [c], False))
        self.assertEqual(status['proxy_votes']['sha256'], sha(vp))
        self.assertIn('PROXY VOTE deviation 1 (D155): 1 claims the review gave to a person closed by the vote of mistral', self.report)
        self.assertIn('not blind', self.report)

    def declared(self, *files):
        """A wag-declared-deviations/1 file declaring each (votes file, provider, kind) of FILES (D155; D166)."""
        path = os.path.join(self.tmp, 'deviations%d.json' % len(os.listdir(self.tmp)))
        dump({'format': 'wag-declared-deviations/1', 'deviations': [
            {'id': 'deviation %d' % i, 'rule': 'D155', 'text': 'The owner agrees to the votes.', 'declared': '2026-12-13',
             'by': 'owner', 'allows': [], 'proxy': dict({'provider': pv, 'votes_sha256': sha(vp)}, **({'kind': k} if k else {}))}
            for i, (vp, pv, k) in enumerate(files, 1)]}, path)
        return path

    def person(self, ps, c, **review):
        return dict({'item': c, 'reviewer': 'r', 'needs_human': True, 'letters': {'A': 'drafter', 'B': 'b1'},
                     'fields': whole(c, 'drafter', 'A'), 'notes': 'check it'}, **review)

    def test_the_developer_settles_what_the_proxy_left_in_a_file_of_its_own(self):
        # D166 (the owner, 13 December): the developer's votes, from the literature, in a file of their own, beside the
        # proxy's; of the reviewer's provider, which a proxy may not be; named apart; a claim voted in two files is refused.
        ps = passes()
        c1, c2 = '13292.13', '13292.7'
        run = self.make(ps, reviews=self.every_claim(ps, but=(c1, c2)) + [self.person(ps, c1), self.person(ps, c2)])
        gemini, _ = self.proxy({c1: ('B', 'the guidelines')})
        dev_, _ = self.proxy({c2: ('A', 'the literature')}, provider='alibaba')
        both = self.declared((gemini, 'mistral', None), (dev_, 'alibaba', 'developer'))
        status, _ = self.converge(run, '--review-all', '--deviations', both, '--proxy-votes', gemini, '--proxy-votes', dev_)
        v1, v2 = status['claims'][c1]['proxy_vote'], status['claims'][c2]['proxy_vote']
        self.assertEqual((v1['choice'], v2['choice'], v2['kind'], 'kind' in v1), ('B', 'A', 'developer', False))
        self.assertEqual([(s['kind'], s['closed']) for s in self.release['proxy_votes']['sources']],
                         [('proxy', [c1]), ('developer', [c2])])
        self.assertIn('PROXY VOTE deviation 1 (D155): 1 claims the review gave to a person closed by the vote of mistral', self.report)
        self.assertIn('DEVELOPER VOTE deviation 2 (D166): 1 claims the review gave to a person, which the proxy left', self.report)
        plain = self.declared((gemini, 'mistral', None), (dev_, 'alibaba', None))
        self.assertIn('has a role in the run',
                      self.refused(run, '--review-all', '--deviations', plain, '--proxy-votes', gemini, '--proxy-votes', dev_))
        twice, _ = self.proxy({c1: ('A', 'again')}, provider='alibaba')
        both2 = self.declared((gemini, 'mistral', None), (twice, 'alibaba', 'developer'))
        self.assertIn('is voted in two files',
                      self.refused(run, '--review-all', '--deviations', both2, '--proxy-votes', gemini, '--proxy-votes', twice))
        odd = self.declared((gemini, 'mistral', 'someone'))
        self.assertIn('a proxy (D155) or the developer (D166)', self.refused(run, '--review-all', '--deviations', odd, '--proxy-votes', gemini))

    def test_a_declared_smaller_panel(self):
        # K34 as the owner may narrow it (wave 2's deviation 7, three coders): refused without the declaration, taken with it
        # for the dataset it names, refused for another dataset.
        ps = passes()
        few = {'drafter': ps['drafter'], 'b1': ps['b1']}
        run = self.make(few, reviews=self.every_claim(few))
        rj = os.path.join(run, 'run.json')
        d = read(rj)
        d.get('settings', d)['dataset'] = 'kialo-13292-batch2'
        dump(d, rj)
        self.assertIn("fewer than the three of wave 0's panel", self.refused(run, '--review-all'))

        def panel(datasets):
            path = os.path.join(self.tmp, 'panel%d.json' % len(os.listdir(self.tmp)))
            dump({'format': 'wag-declared-deviations/1', 'deviations': [
                {'id': 'deviation 7', 'rule': 'K34', 'text': 'Three coders.', 'declared': '2026-12-12', 'by': 'owner',
                 'allows': [{'role': 'adjudicator', 'provider': 'anthropic', 'overlap': 'reviews'}],
                 'panel': {'min': 1, 'datasets': datasets}}]}, path)
            return path
        status, _ = self.converge(run, '--review-all', '--deviations', panel(['kialo-13292-batch2']))
        self.assertTrue(status['claims'])
        self.assertIn("fewer than the three of wave 0's panel",
                      self.refused(run, '--review-all', '--deviations', panel(['another'])))

        # A panel is a deviation of its own (wave 2's deviation 11, D171: stage 2's three voters), which allows no
        # overlap; a malformed one, or one under another rule, is refused.
        def bare(pn, rule='K34'):
            path = os.path.join(self.tmp, 'panel%d.json' % len(os.listdir(self.tmp)))
            dump({'format': 'wag-declared-deviations/1', 'deviations': [
                {'id': 'deviation 11', 'rule': rule, 'text': 'Stage 2\'s voters.', 'declared': '2026-12-14', 'by': 'owner',
                 'allows': [], 'panel': pn}]}, path)
            return path
        status, _ = self.converge(run, '--review-all', '--deviations', bare({'min': 1, 'datasets': ['kialo-13292-batch2']}))
        self.assertTrue(status['claims'])
        for pn, rule in (({'min': 0, 'datasets': ['kialo-13292-batch2']}, 'K34'), ({'min': 1, 'datasets': []}, 'K34'),
                         ({'min': True, 'datasets': ['kialo-13292-batch2']}, 'K34'), ('two', 'K34'),
                         ({'min': 1, 'datasets': ['kialo-13292-batch2']}, 'K12')):
            self.assertIn("narrows K34's panel", self.refused(run, '--review-all', '--deviations', bare(pn, rule)))

    def test_an_interim_convergence_takes_the_votes(self):
        # D161 as amended (13 December): a vote closes a claim between the levels, so its children are shown its record.
        ps = passes()
        c = '13292.13'
        run = self.make(ps, reviews=self.given_to_a_person(ps, c))
        vp, dev = self.proxy({c: ('B', 'the reading the guidelines give')})
        status, conv = self.converge(run, '--interim', '--deviations', dev, '--proxy-votes', vp)
        self.assertEqual(status['claims'][c]['proxy_vote']['choice'], 'B')
        self.assertIn(c, conv)

    def test_a_session_child_is_reviewed_again_only_when_a_vote_takes_another_reading_of_its_parent(self):
        # D161 as amended: 13292.33 reviewed after its parent 13292.7 in one session, shown it "held"; the parent given to a
        # person and closed by a vote: for the review's own reading (E) the child stands; for another, it is reviewed again.
        ps = passes()
        p, c = '13292.7', '13292.33'
        rv = self.every_claim(ps, but=(p,)) + [self.person(ps, p, adjudicated=copy.deepcopy(ps['drafter'][p]))]
        for r in rv:
            if r['item'] == c:
                r['parents_shown'] = {p: 'held'}
        run = self.make(ps, reviews=rv)
        sess = os.path.join(self.tmp, 'sessions.json')
        dump({'format': 'wag-session-parents/1', 'sessions': [{'claims': [p, c]}]}, sess)
        for choice, again in (('E', []), ('B', [c])):
            vp, dev = self.proxy({p: (choice, 'a reason')})
            st, _ = self.converge(run, '--review-all', '--deviations', dev, '--proxy-votes', vp, '--session-parents', sess)
            self.assertEqual([x['claim'] for x in st['review_again']], again, choice)

    def test_a_proxy_vote_may_choose_the_reviews_own_record(self):
        ps = passes()
        c = '13292.13'
        run = self.make(ps, reviews=self.given_to_a_person(ps, c, adjudicated=copy.deepcopy(ps['drafter'][c])))
        vp, dev = self.proxy({c: ('E', "the review's own record")})
        status, _ = self.converge(run, '--review-all', '--deviations', dev, '--proxy-votes', vp)
        self.assertEqual((status['claims'][c]['record'], status['claims'][c]['proxy_vote']['record']), ('reviewer', 'reviewer'))
        self.assertIn(c, [x['kialo_claim_id'] for x in self.release['items']])

    def test_a_closed_value_is_not_given_the_drafters_posterior(self):
        # 31115.182: the drafter's scheme "other", which all three voters rejected, scored 0.0033; the proxy's vote
        # closed the claim with another reading, and status.json showed its scheme, expert_opinion, beside 0.0033, read
        # as the closed value's probability. The posterior stays the drafter's value's, and says so: posterior_of.
        ps = passes()
        c = '13292.13'
        next(i for i in ps['drafter'][c]['instances'] if i['primary'])['scheme']['walton_id'] = 'other'
        run = self.make(ps, reviews=self.given_to_a_person(ps, c))
        vp, dev = self.proxy({c: ('B', 'no scheme of the catalogue: the reading the guidelines give')})
        status, _ = self.converge(run, '--review-all', '--deviations', dev, '--proxy-votes', vp)
        f = status['claims'][c]['fields']
        x = f['scheme']
        self.assertEqual((origin(x), x['value'], x['posterior_of']), ('closed', 'none', 'other'))
        self.assertEqual(set(x['votes'].values()), {'reject'})
        self.assertLess(x['posterior'], 0.5)
        self.assertEqual(list(x).index('posterior_of'), list(x).index('posterior') + 1)
        self.assertEqual({k for k, y in f.items() if 'posterior_of' in y}, {'scheme'})   # the others are the drafter's
        released = next(r for r in self.release['items'] if r['kialo_claim_id'] == c)
        self.assertEqual(released['status']['fields']['scheme']['posterior_of'], 'other')

    def given_a_d102_reading(self, c='13292.174', change=None):
        """C given to a person, the drafter's relation resolved, so that it is voted; b1 (letter B) leaves its relation open
        under D102, changed by CHANGE; the proxy votes B. 13292.174's b1 backs a premise of its Kialo parent 13292.13#1, a
        bare assertion whose record has no premise; 13292.8's b1 is project reference v1's D102 reading, backing a premise
        of 13292.115#1, which has premises (the drafter names one of them)."""
        ps = passes()
        if c == '13292.8':
            ps['drafter'][c]['target']['actual']['formula'] = 'brings_about(tax_meat,reduced_unhealthy_meat_consumption)'
        else:
            for n in ps:                       # numbered as a new record numbers it (R12), as the reviewer's are (fresh)
                ps[n][c] = fresh({c: ps[n][c]})[c]
            r = ps['b1'][c]
            r['role'] = dict(r['role'], kind='premise_backing', polarity='for', cq=None)
            r['target']['actual'] = {'claim': '13292.13', 'instance': '13292.13#1', 'part': 'premise', 'formula': {
                'unresolved': 'the claim states a condition 13292.13 presupposes, which it states no premise for (D102)'}}
        if change:
            change(ps['b1'][c])
        run = self.make(ps, reviews=self.given_to_a_person(ps, c))
        vp, dev = self.proxy({c: ('B', 'it states a condition the parent presupposes, not a premise of it (D102)')})
        status, _ = self.converge(run, '--review-all', '--deviations', dev, '--proxy-votes', vp)
        return c, ps, status['claims'][c]

    def test_a_proxy_vote_for_a_d102_reading_closes_the_claim_with_its_relation_open(self):
        # D155, amended 7 December (31115.166): a reading that leaves its relation open under D102, where the parent record
        # lacks a formula to target, closes the claim with that relation open. Its role, question and target are closed
        # with no value; the record is released as the reading has it. Before the amendment the claim stayed held: a
        # record taken whole that leaves a field without a value leaves it unresolved (K27).
        c, ps, s = self.given_a_d102_reading()
        self.assertEqual((s['record'], s['proxy_vote']['relation']), ('b1', 'open (D102)'))
        for f in ('role', 'cq', 'target'):
            x = s['fields'][f]
            self.assertEqual((origin(x), x.get('open'), x.get('value')), ('closed', 'D102', None), (f, x))
            self.assertIn('its relation stays open under D102', x['why'])
            self.assertEqual(x['posterior_of'], converge.value(f, ps['drafter'][c], ps['drafter']), f)   # not none's
        self.assertTrue(all(origin(x) in ('consensus', 'closed', 'not voted') for x in s['fields'].values()), s['fields'])
        self.assertEqual(s['fields']['target']['exact']['origin'], 'closed')
        self.assertNotIn(c, self.release['held_back'])
        released = {x['kialo_claim_id']: x for x in self.release['items']}
        self.assertEqual(released[c]['target']['actual'], ps['b1'][c]['target']['actual'])
        self.assertEqual((self.release['proxy_votes']['closed'], self.release['proxy_votes']['relation_open']), ([c], [c]))
        self.assertIn('of them, 1 with the relation open under D102', self.report)

    def test_a_d102_reading_stays_unresolved_where_the_parent_has_a_premise_to_back(self):
        # The owner's stricter guardrail (7 December): the relation stays open only "where the parent record lacks a
        # formula to target". Project reference v1's own D102 reading, 13292.8's, backs 13292.115#1, which has premises:
        # a vote for it leaves the relation unresolved, and the claim held (K27).
        c, _, s = self.given_a_d102_reading('13292.8')
        self.assertNotIn('relation', s['proxy_vote'])
        for f in ('role', 'cq', 'target'):
            x = s['fields'][f]
            self.assertEqual((origin(x), x.get('open')), ('unresolved', None), (f, x))
            self.assertIn('lacks a formula to target', x['why'])
            self.assertIn('13292.115', x['why'])
        self.assertIn(c, self.release['held_back'])
        self.assertEqual(self.release['proxy_votes']['relation_open'], [])

    def reviewed_d102_reading(self, c, *flags):
        """As given_a_d102_reading, but no person is asked: the review itself takes b1's reading of C whole (letter B)."""
        ps = passes()
        if c == '13292.8':
            ps['drafter'][c]['target']['actual']['formula'] = 'brings_about(tax_meat,reduced_unhealthy_meat_consumption)'
        else:
            for n in ps:
                ps[n][c] = fresh({c: ps[n][c]})[c]
            r = ps['b1'][c]
            r['role'] = dict(r['role'], kind='premise_backing', polarity='for', cq=None)
            r['target']['actual'] = {'claim': '13292.13', 'instance': '13292.13#1', 'part': 'premise', 'formula': {
                'unresolved': 'the claim states a condition 13292.13 presupposes, which it states no premise for (D102)'}}
        review = {'item': c, 'reviewer': 'r', 'letters': {'A': 'drafter', 'B': 'b1'}, 'fields': whole(c, 'b1', 'B'),
                  'notes': 'it states a condition the parent presupposes (D102)'}
        run = self.make(ps, reviews=self.every_claim(ps, but=(c,)) + [review])
        status, _ = self.converge(run, '--review-all', *flags)
        return status['claims'][c]

    def test_a_review_of_a_d102_reading_keeps_the_relation_open_with_open_by_review(self):
        # D155's rule, deferred for reviews "for the next gated change" (change 4, wave 2): with --open-by-review, a review
        # that takes a reading whose relation is open under D102, where the parent record lacks a formula to target,
        # releases the claim with that relation open. Without the flag (waves 0 and 1) the review leaves it unresolved.
        c = '13292.174'
        s = self.reviewed_d102_reading(c)
        self.assertIn(c, self.release['held_back'])
        self.assertEqual(origin(s['fields']['target']), 'unresolved')
        s = self.reviewed_d102_reading(c, '--open-by-review')
        self.assertEqual((s['record'], s['review'].get('relation')), ('b1', 'open (D102)'))
        for f in ('role', 'cq', 'target'):
            x = s['fields'][f]
            self.assertEqual(x.get('open'), 'D102', (f, x))
            self.assertIn(origin(x), ('adjudicated', 'not voted'), (f, x))
            self.assertIn("D155's rule for reviews", x['why'])
        self.assertNotIn(c, self.release['held_back'])

    def test_a_review_of_a_d102_reading_stays_held_where_the_parent_has_a_premise_to_back(self):
        # The owner's stricter guardrail holds for reviews too: 13292.8 backs 13292.115#1, which has premises, so with
        # --open-by-review its relation is unresolved and the claim held (K27), as a proxy's vote for it would leave it.
        c = '13292.8'
        s = self.reviewed_d102_reading(c, '--open-by-review')
        self.assertNotIn('relation', s['review'])
        for f in ('role', 'cq', 'target'):
            x = s['fields'][f]
            self.assertEqual((origin(x), x.get('open')), ('unresolved', None), (f, x))
            self.assertIn('lacks a formula to target', x['why'])
        self.assertIn(c, self.release['held_back'])

    def test_a_proxy_vote_leaves_unresolved_what_is_not_d102(self):
        # The amendment's guardrail: only D102's shape is closed open. A formula the pass could not look up ("not
        # shown": the alignment's business, never D102), an unresolved instance, a relation that is not a backing of a
        # premise, or a backing that names a question stays unresolved, and the claim held (K27).
        def formula(why):
            return lambda r: r['target']['actual'].update(formula={'unresolved': why})
        for name, change in [('not shown', formula('13292.13 is Not   Shown in this package')),
                             ('not yet annotated', formula('the parent is not yet annotated')),
                             ('instance', lambda r: r['target']['actual'].update(instance={'unresolved': 'two readings remain'})),
                             ('part', lambda r: r['target']['actual'].update(part='conclusion')),
                             ('role', lambda r: r['role'].update(kind='premise_attack', polarity='against')),
                             ('question', lambda r: r['role'].update(cq='CQ:likelihood'))]:
            with self.subTest(name):
                c, _, s = self.given_a_d102_reading(change=change)
                self.assertNotIn('relation', s['proxy_vote'])
                self.assertEqual(origin(s['fields']['role']), 'unresolved', s['fields']['role'])
                self.assertFalse(any(x.get('open') for x in s['fields'].values()), s['fields'])
                self.assertIn(c, self.release['held_back'])
                self.assertEqual(self.release['proxy_votes']['relation_open'], [])

    def test_proxy_votes_are_refused_unless_declared_and_in_scope(self):
        ps = passes()
        c = '13292.13'
        run = self.make(ps, reviews=self.given_to_a_person(ps, c))
        vp, dev = self.proxy({c: ('B', 'why')})
        self.assertIn('no declaration in --deviations agrees to this proxy', self.refused(run, '--review-all', '--proxy-votes', vp))
        _, other = self.proxy({c: ('B', 'why')}, sha_='0' * 64)
        self.assertIn('no declaration in --deviations agrees to this proxy',
                      self.refused(run, '--review-all', '--deviations', other, '--proxy-votes', vp))
        for votes, provider, why in [({c: ('B', 'why')}, 'gemini', 'has a role in the run'),
                                     ({c: ('B', 'why')}, 'alibaba', 'has a role in the run'),
                                     ({'13292.1': ('A', 'why')}, 'mistral', 'the review did not give 13292.1 to a person'),
                                     ({c: ('C', 'why')}, 'mistral', 'names no reading of it'),
                                     ({c: ('E', 'why')}, 'mistral', 'wrote no complete record of it'),
                                     ({c: ('B', ' ')}, 'mistral', 'needs a claim, a choice from A to E and a reason'),
                                     ({c: ('F', 'why')}, 'mistral', 'needs a claim, a choice from A to E and a reason')]:
            vp, dev = self.proxy(votes, provider=provider)
            self.assertIn(why, self.refused(run, '--review-all', '--deviations', dev, '--proxy-votes', vp))
        bad = self.deviations(rule='D155', proxy={'provider': 'mistral', 'votes_sha256': 'not a digest'})
        self.assertIn('declares a proxy (D155)', self.refused(run, '--review-all', '--deviations', bad))

    def test_a_declared_deviation_releases_with_its_tier(self):
        # D150: wave 0's deviation 1 has the lexicon's builder and checker code claims too. The receipt check refuses
        # that (K12); the owner's declaration, given with --deviations, lets the release go ahead and says so.
        ps = passes()
        ds = copy_dataset(self.tmp)
        run = self.make(ps, reviews=self.every_claim(ps), dataset_dir=ds)
        self.receipt(ds, builder='OpenAI')
        self.assertIn('builder also codes', self.refused(run, '--review-all'))
        dev = self.deviations(('builder', 'openai', 'codes'))
        status, _ = self.converge(run, '--review-all', '--deviations', dev)
        self.assertGreater(status['released'], 0)
        self.assertEqual((self.release['tier'], status['tier']), ('declared deviation', 'declared deviation'))
        applied = self.release['deviations']['applied']
        self.assertEqual([(a['role'], a['provider'], a['overlap'], a['deviation']) for a in applied],
                         [('builder', 'openai', 'codes', 'deviation 1')])
        self.assertEqual(self.release['deviations']['sha256'], sha(dev))
        self.assertIn('DECLARED DEVIATION deviation 1', self.report)
        # With no overlap, the same declaration applies nothing and the release is formal.
        self.receipt(ds)
        status, _ = self.converge(run, '--review-all', '--deviations', dev)
        self.assertEqual((self.release['tier'], self.release['deviations']['applied']), ('formal', []))
        status, _ = self.converge(run, '--review-all')
        self.assertEqual((self.release['tier'], self.release['deviations']), ('formal', None))

    def test_a_declaration_allows_only_the_overlaps_it_names(self):
        ps = passes()
        ds = copy_dataset(self.tmp)
        run = self.make(ps, reviews=self.every_claim(ps), dataset_dir=ds)
        self.receipt(ds, builder='OpenAI', checker='Mistral')
        both = self.refused(run, '--review-all', '--deviations', self.deviations(('checker', 'openai', 'codes')))
        self.assertIn('builder also codes', both)
        self.assertIn('builder also codes', self.refused(run, '--review-all', '--deviations',
                                                         self.deviations(('builder', 'openai', 'reviews'))))
        status, _ = self.converge(run, '--review-all', '--deviations', self.deviations(('builder', 'openai', 'codes')))
        self.assertEqual(self.release['tier'], 'declared deviation')

    def test_a_declaration_cannot_excuse_what_is_not_a_role_overlap(self):
        ps = passes()
        ds = copy_dataset(self.tmp)
        run = self.make(ps, reviews=self.every_claim(ps), dataset_dir=ds)
        dev = self.deviations(('builder', 'openai', 'codes'))
        doc = self.receipt(ds, builder='OpenAI', diagnostic=['builder was unverified'])
        self.assertIn('diagnostic lexicon', self.refused(run, '--review-all', '--deviations', dev))
        doc['diagnostic'] = []
        doc['from']['annotator']['provider'] = 'Mistral'          # an adjudicator other than the reviewer
        dump(doc, os.path.join(ds, 'lexicon.provenance.json'))
        self.assertIn('differs from the designated review provider', self.refused(run, '--review-all', '--deviations', dev))
        doc['from']['annotator']['provider'] = 'alibaba'
        doc['case']['sha256'] = '0' * 64
        dump(doc, os.path.join(ds, 'lexicon.provenance.json'))
        self.assertIn('case hash differs', self.refused(run, '--review-all', '--deviations', dev))

    def test_a_declaration_allows_an_adjudicator_of_another_provider_than_the_review(self):
        # Stage 2b (the owner, 16 December): the word lists were adjudicated by a provider that now codes the discussion
        # and is not its reviewer, the review having gone to another provider after the lists were frozen (D171). The
        # receipt check refuses both; a declaration naming both overlaps, for the dataset, lets the release go ahead.
        ps = passes()
        ds = copy_dataset(self.tmp)
        run = self.make(ps, reviews=self.every_claim(ps), dataset_dir=ds)
        rj = os.path.join(run, 'run.json')
        d = read(rj)
        d.get('settings', d)['dataset'] = 'kialo-13292-batch2'
        dump(d, rj)
        doc = self.receipt(ds)
        doc['from']['annotator']['provider'] = 'OpenAI'            # the adjudicator: the drafter's provider, not the review's
        dump(doc, os.path.join(ds, 'lexicon.provenance.json'))
        self.assertIn('lexicon adjudicator also codes this dataset (openai)', self.refused(run, '--review-all'))
        one = self.deviations(('adjudicator', 'openai', 'codes'))
        self.assertIn('lexicon adjudicator differs from the designated review provider (openai, the review alibaba)',
                      self.refused(run, '--review-all', '--deviations', one))
        both = self.deviations(('adjudicator', 'openai', 'codes'), ('adjudicator', 'openai', 'not_reviewer'),
                               datasets=['kialo-13292-batch2'])
        status, _ = self.converge(run, '--review-all', '--deviations', both)
        self.assertGreater(status['released'], 0)
        self.assertEqual(self.release['tier'], 'declared deviation')
        self.assertEqual(sorted((a['overlap'], a['deviation']) for a in self.release['deviations']['applied']),
                         [('codes', 'deviation 1'), ('not_reviewer', 'deviation 1')])
        # A declaration for another dataset allows nothing here.
        other = self.deviations(('adjudicator', 'openai', 'codes'), ('adjudicator', 'openai', 'not_reviewer'), datasets=['another'])
        self.assertIn('also codes this dataset', self.refused(run, '--review-all', '--deviations', other))
        bad = self.deviations(('adjudicator', 'openai', 'codes'), datasets=[])
        self.assertIn('names its datasets as a list', self.refused(run, '--review-all', '--deviations', bad))

    def unreviewed(self, claims, datasets=('kialo-13292-batch2',)):
        """A declaration (K34; D166) naming CLAIMS, each with no review, for DATASETS."""
        path = os.path.join(self.tmp, 'unreviewed%d.json' % len(os.listdir(self.tmp)))
        return path, {'id': 'deviation 13', 'rule': 'K34', 'text': 'A claim with no review, settled by the developer.',
                      'declared': '2026-12-16', 'by': 'owner', 'datasets': list(datasets),
                      'unreviewed': [{'claim': c, 'why': 'its reviewer\'s own reading is refused'} for c in claims]}

    def developer_votes(self, votes, provider='anthropic'):
        """The developer's wag-proxy-votes/1 file: VOTES is [{claim, choice, reason, (pass)}]."""
        vp = os.path.join(self.tmp, 'devvotes%d.json' % len(os.listdir(self.tmp)))
        dump({'format': 'wag-proxy-votes/1', 'dataset': 'kialo-13292-batch2', 'proxy': {'provider': provider, 'model': 'the developer'},
              'agreed_by': 'owner', 'blind': False, 'votes': votes}, vp)
        return vp

    def test_a_declared_claim_with_no_review_is_closed_by_the_developer(self):
        # K34, D166 (the owner, 16 December): 24252.41's own reading was refused, so it had no review, and --review-all
        # refuses the run. A declaration names the claim; the developer's vote closes it, naming the pass whose record it
        # takes (no review lettered the readings); the release names it apart. Undeclared, unvoted or a proxy's: refused.
        ps = passes()
        c = '13292.13'
        run = self.make(ps, reviews=self.every_claim(ps, but=(c,)))
        rj = os.path.join(run, 'run.json')
        d = read(rj)
        d.get('settings', d)['dataset'] = 'kialo-13292-batch2'
        dump(d, rj)
        self.assertIn('have no review with the reviewer\'s own reading before it (K34', self.refused(run, '--review-all'))

        def declared(votes_path, kind='developer', claims=(c,), datasets=('kialo-13292-batch2',), provider='anthropic'):
            path, un = self.unreviewed(claims, datasets)
            decl = {'id': 'deviation 9 (2b)', 'rule': 'D166', 'text': 'The developer settles from the literature.',
                    'declared': '2026-12-16', 'by': 'owner', 'allows': [],
                    'proxy': dict({'provider': provider, 'votes_sha256': sha(votes_path)}, **({'kind': kind} if kind else {}))}
            dump({'format': 'wag-declared-deviations/1', 'deviations': [un, decl]}, path)
            return path
        vp = self.developer_votes([{'claim': c, 'choice': 'B', 'pass': 'b1', 'reason': 'the literature'}])
        status, _ = self.converge(run, '--review-all', '--deviations', declared(vp), '--proxy-votes', vp)
        s = status['claims'][c]
        self.assertEqual((s['record'], s['proxy_vote']['pass'], s['proxy_vote']['kind']), ('b1', 'b1', 'developer'))
        self.assertIn('no review, declared by deviation 13 (K34)', s['review']['declared'])
        self.assertTrue(all(origin(x) in ('consensus', 'closed', 'not voted') for x in s['fields'].values()), s['fields'])
        self.assertIn(c, [x['kialo_claim_id'] for x in self.release['items']])
        self.assertEqual(self.release['unreviewed_declared'],
                         [{'claim': c, 'deviation': 'deviation 13', 'why': 'its reviewer\'s own reading is refused', 'closed_by_pass': 'b1'}])
        self.assertEqual(self.release['tier'], 'declared deviation')
        self.assertIn('UNREVIEWED, DECLARED deviation 13 (K34, D166): %s has no review' % c, self.report)
        # Declared, but not voted: still refused.
        other = self.developer_votes([{'claim': '13292.7', 'choice': 'A', 'pass': 'drafter', 'reason': 'x'}])
        self.assertIn('the review did not give 13292.7 to a person', self.refused(run, '--review-all', '--deviations',
                                                                                  declared(other), '--proxy-votes', other))
        # A vote with no pass, a pass with no record, a proxy's vote, an undeclared claim, another dataset: refused.
        nopass = self.developer_votes([{'claim': c, 'choice': 'B', 'reason': 'x'}])
        self.assertIn('names the pass whose record it takes', self.refused(run, '--review-all', '--deviations', declared(nopass),
                                                                           '--proxy-votes', nopass))
        wrong = self.developer_votes([{'claim': c, 'choice': 'B', 'pass': 'nobody', 'reason': 'x'}])
        self.assertIn("'nobody' is no pass", self.refused(run, '--review-all', '--deviations', declared(wrong), '--proxy-votes', wrong))
        px = self.developer_votes([{'claim': c, 'choice': 'B', 'pass': 'b1', 'reason': 'a proxy'}], provider='mistral')
        self.assertIn('only the developer\'s vote (D166) closes such a claim',
                      self.refused(run, '--review-all', '--deviations', declared(px, kind=None, provider='mistral'), '--proxy-votes', px))
        self.assertIn('the review did not give %s to a person' % c,
                      self.refused(run, '--review-all', '--deviations', declared(vp, claims=('13292.7',)), '--proxy-votes', vp))
        self.assertIn('the review did not give %s to a person' % c,
                      self.refused(run, '--review-all', '--deviations', declared(vp, datasets=('another',)), '--proxy-votes', vp))
        path, un = self.unreviewed((c,))
        del un['datasets']
        dump({'format': 'wag-declared-deviations/1', 'deviations': [un]}, path)
        self.assertIn('with the datasets they are of', self.refused(run, '--review-all', '--deviations', path))

    def test_a_malformed_declaration_is_refused(self):
        ps = passes()
        run = self.make(ps, reviews=self.every_claim(ps))
        bad = os.path.join(self.tmp, 'bad.json')
        dump({'format': 'wag-declared-deviations/1', 'deviations': []}, bad)
        self.assertIn('not a list of declared deviations', self.refused(run, '--review-all', '--deviations', bad))
        self.assertIn('lacks one of', self.refused(run, '--review-all', '--deviations',
                                                   self.deviations(('builder', 'openai', 'codes'), text=' ')))
        self.assertIn('must list the overlaps', self.refused(run, '--review-all', '--deviations',
                                                             self.deviations(('builder', 'openai', 'copies'))))

    def test_a_run_with_no_reviewer(self):
        # Review A's fixture (checks.py, absent_reviewer): before, 41 released.
        run = self.make(passes(), reviewer=None)
        self.assertIn("50 of the run's 50 claims have no review with the reviewer's own reading", self.refused(run, '--review-all'))

    def test_a_claim_not_reviewed(self):
        ps = passes()
        e = self.refused(self.make(ps, reviews=self.every_claim(ps, but=('13292.13',))), '--review-all')
        self.assertIn("1 of the run's 50 claims have no review with the reviewer's own reading before it (K34, K25: wave 0 "
                      "reviews every claim): 13292.13", e)

    def test_an_undersized_panel(self):
        # Review A's two-slot fixture: one provider besides the drafter's.
        ps = passes(names=('drafter', 'b1'))
        run = self.make(ps, reviews=self.every_claim(ps))
        self.assertIn("1 providers besides the drafter's annotated (openai), fewer than the three", self.refused(run, '--review-all'))
        st, _ = self.converge(run, '--review-all', '--diagnostic')
        self.assertEqual(self.release['items'], [])


class NearCopies(Case):
    """Near-copies (B conv W1; V1's one-character copy, v1_eligibility.py): the identical-pass guard compares two
    providers' passes without their free text."""

    def test_a_copy_with_a_character_more_in_each_note(self):
        # Before: b2, b1's pass with "." added to each note, voted as another provider; 41 released.
        ps = passes()
        ps['b2'] = copy.deepcopy(ps['b1'])
        for r in ps['b2'].values():
            r['notes']['text'] += '.'
        run = self.make(ps, reviews=[])
        self.assertIn('b1 (openai) and b2 (gemini) give identical records, but for their free text, on 50 of 50 claims',
                      self.refused(run))
        st, _ = self.converge(run, '--diagnostic')
        self.assertEqual([p[:2] for p in st['identical_passes']], [['b1', 'b2']])
        self.assertEqual(self.release['items'], [])

    def test_a_copy_with_its_english_reworded(self):
        ps = passes()
        ps['b2'] = copy.deepcopy(ps['b1'])
        for r in ps['b2'].values():
            for i in r['instances']:
                for p in i['premises']:
                    p['en'] = 'In other words: ' + p['en']
                for a in i['scheme']['alternatives']:
                    a['why_not'] = a['why_not'].upper()
        self.assertIn('identical records, but for their free text', self.refused(self.make(ps, reviews=[])))


class FieldTraining(Case):
    """A field's own training (A W6; B W1, conv W2): a field with no training unit of its own is never consensus; it goes
    to the reviewer, and the report says why."""

    def test_the_scheme_with_no_training_unit_of_its_own(self):
        # Review A's masking case (checks/scoring.py, field_without_training_votes: 140 training units, none of the
        # scheme's, and 22 schemes met the vote and posterior predicate): no other pass gives a scheme on a claim not
        # disclosed. Before: the 22 disclosed schemes consensus.
        ps = passes()
        for n in ('b1', 'b2', 'b3'):
            for c, r in ps[n].items():
                if c not in NAMED:
                    del next(i for i in r['instances'] if i['primary'])['scheme']['walton_id']
        st, _ = self.converge(self.make(ps, reviews=[]))
        self.assertEqual((st['training']['units_voted_on'], st['training_units']['scheme']), (140, 0))
        xs = [st['claims'][c]['fields']['scheme'] for c in sorted(NAMED)]
        self.assertEqual(sum(1 for x in xs if x['posterior'] >= 0.99 and list(x['votes'].values()) == ['accept'] * 3), 22)
        self.assertEqual({origin(x) for x in xs}, {'unresolved'})
        self.assertIn('no training unit of its own', xs[0]['contested'])
        self.assertIn('scheme has no training unit of its own', self.report)

    def test_the_narrative_form_with_none_of_its_own(self):
        # Review B's control (probe_convergence.py, no_narrative_training_support): every pass gives the disclosed
        # 13292.7 the form "story", and no other claim a form. Before: consensus at 0.9995.
        ps = passes()
        for r in ps.values():
            r['13292.7']['narrative_form'] = 'story'
        st, _ = self.converge(self.make(ps, reviews=[]))
        x = st['claims']['13292.7']['fields']['narrative']
        self.assertEqual((origin(x), st['training_units']['narrative']), ('unresolved', 0))
        self.assertIn('no training unit of its own', x['contested'])
        self.assertEqual(st['training_units']['scheme'], 28)


class OneTargetMatcher(unittest.TestCase):
    """One target matcher (A E13): the question's reading and the joint measure pair readings by one structural
    identity (target_instance_v2)."""

    def test_13292_141_with_its_secondarys_attribution_changed(self):
        # Review A's case (checks/scoring.py, two_legitimate_readings_reordered): the reference lists 13292.141's accepted
        # reading as its own, and its own as accepted; the record codes the latter, at 13292.2#2. Then 13292.2#2 is made
        # by the discussion. Before: the question alone 1/1, the joint 0/1.
        cid = '13292.141'
        g = copy.deepcopy(GOLDS)
        row = g[cid]
        alt = row['target']['accepted'][0]
        old = dict(row['target']['actual'], cq=row['role']['cq'], why=alt['why'])
        row['target']['accepted'] = [old]
        row['target']['actual'] = {k: alt[k] for k in ('claim', 'instance', 'part', 'formula')}
        row['role']['cq'] = alt['cq']
        records = copy.deepcopy(GOLDS)

        def scored():
            status = {cid: {'fields': {f: {'origin': 'adjudicated'} for f in converge.FIELDS}}}
            out = converge.score(g, [cid], {cid: 1.0}, status, records, set(), {'13292.1'})[0]
            return out['fields']['cq']['all']['right'], out['joint']['all']['right']
        self.assertEqual(scored(), (1, 1))
        records['13292.2']['instances'][1]['by'] = 'the discussion'
        self.assertEqual(scored(), (0, 0))


class JointReferenceCoverage(unittest.TestCase):
    def setUp(self):
        self.cid = '13292.141'   # carries an admitted D115 alternative
        self.gold = copy.deepcopy(GOLDS)
        self.records = copy.deepcopy(BASE)
        self.gold_row = self.gold[self.cid]
        self.prediction = self.records[self.cid]
        self.status = {self.cid: {'fields': {f: {'origin': 'adjudicated'} for f in ('target', 'cq')}}}

    def counts(self):
        scores = converge.score(self.gold, [self.cid], {self.cid: 2}, self.status, self.records, set(), set())[0]
        cell = scores['joint']['all']
        self.assertEqual(cell['weighted']['n'], 2 * cell['n'])
        return cell['n'], cell['gaps'], cell['right']

    def test_unjudgeable_reference_instance_is_a_gap(self):
        self.gold_row['target'].pop('accepted')
        self.gold_row['target']['actual']['instance'] = {'unresolved': 'secondary identity unknown'}
        self.assertEqual(self.counts(), (0, 1, 0))

    def test_a_complete_alternative_can_be_the_only_judgeable_reading(self):
        alt = self.gold_row['target']['accepted'][0]
        self.gold_row['target']['actual']['formula'] = {'unresolved': 'unknown'}
        self.prediction['target']['actual'] = {k: alt[k] for k in ('claim', 'instance', 'formula', 'part')}
        self.prediction['role']['cq'] = alt['cq']
        self.assertEqual(self.counts(), (1, 0, 1))
        del alt['cq']
        self.assertEqual(self.counts(), (0, 1, 0))

    def test_absent_cq_and_explicit_null_have_distinct_coverage(self):
        self.gold_row['target'].pop('accepted')
        self.gold_row['role']['cq'] = None
        self.prediction['role']['cq'] = None
        self.assertEqual(self.counts(), (1, 0, 1))
        del self.prediction['role']['cq']
        self.assertEqual(self.counts(), (1, 0, 0))
        del self.gold_row['role']['cq']
        self.assertEqual(self.counts(), (0, 1, 0))

    def test_unknown_prediction_does_not_remove_a_judgeable_reference(self):
        self.prediction['target']['actual']['instance'] = {'unresolved': 'unknown'}
        self.assertEqual(self.counts(), (1, 0, 0))


class SampleScoring(Case):
    """Scoring for samples (A W6): counts by origin weighted beside the unweighted, and a checked sample.json."""

    def test_a_sample_whose_chosen_claims_repeat(self):
        # Review A's malformed sample (checks/scoring.py, malformed_sample_accepted): 13292.135 chosen twice. Before:
        # read, and scored as n 3, weighted 6.
        bad = {'discussion': 'another', 'chosen': ['13292.135', '13292.135', '13292.137'], 'context': ['13292.135'],
               'stratum_of_chosen': {'13292.135': 's', '13292.137': 's'}, 'inclusion_probability': {'s': 0.5},
               'population': {'s': 10}, 'allocation': {'s': 2}}
        ds = copy_dataset(self.tmp, sample_json=bad)
        self.assertIn('its chosen claims repeat (13292.135)', self.refused(self.make(passes(), reviews=[], dataset_dir=ds), '--gold', GOLD_PATH))

    def test_a_sample_with_a_claim_not_in_the_items_or_without_its_stratum(self):
        for bad, said in (({'chosen': ['13292.2', '13292.999'], 'stratum_of_chosen': {'13292.2': 's', '13292.999': 's'},
                            'inclusion_probability': {'s': 0.5}}, 'its chosen claims 13292.999 are not in items.json'),
                          ({'chosen': ['13292.2'], 'stratum_of_chosen': {}, 'inclusion_probability': {'s': 0.5}},
                           'no stratum for the scored claim 13292.2'),
                          ({'chosen': ['13292.2'], 'stratum_of_chosen': {'13292.2': 's'}, 'inclusion_probability': {}},
                           'no inclusion probability for the scored claim 13292.2')):
            tmp = tempfile.mkdtemp(dir=self.tmp)
            ds = copy_dataset(tmp, sample_json=bad)
            self.assertIn(said, self.refused(self.make(passes(), reviews=[], dataset_dir=ds), '--gold', GOLD_PATH))

    def test_counts_by_origin_are_weighted(self):
        # Review A's four-row hand computation (evidence/scoring.json, known_answer): weights 2, 4, 2 and 4; one scheme
        # right, one wrong, one record missing, one field not voted: 4, 2 and 1, weighted 12, 6 and 2. By origin the
        # adjudicated rows are 1 of 2, and 2 of 6 weighted; before, only the first was given.
        ids = ['13292.13', '13292.7', '13292.135', '13292.137']
        records = copy.deepcopy(GOLDS)
        del records['13292.135']
        records['13292.7']['instances'][0]['scheme']['walton_id'] = 'none'
        status = {c: {'fields': {f: {'origin': 'not voted' if (c, f) == ('13292.137', 'scheme') else 'adjudicated'}
                                 for f in converge.FIELDS}} for c in ids}
        res = converge.score(GOLDS, ids, dict(zip(ids, [2.0, 4.0, 2.0, 4.0])), status, records, set(), {'13292.1'})
        x = res[0]['fields']['scheme']['all']
        self.assertEqual((x['n'], x['covered'], x['right'], x['weighted']['n'], x['weighted']['covered'], x['weighted']['right']),
                         (4, 2, 1, 12, 6, 2))
        self.assertEqual(x['by_origin'], {'adjudicated': {'n': 2, 'right': 1, 'weighted': {'n': 6.0, 'right': 2.0}},
                                          'no record': {'n': 1, 'right': 0, 'weighted': {'n': 2.0, 'right': 0.0}},
                                          'not voted': {'n': 1, 'right': 0, 'weighted': {'n': 4.0, 'right': 0.0}}})
        self.assertEqual((res[1]['scheme|adjudicated|not named'], res[2]['scheme|adjudicated|not named']),
                         ({'right': 1, 'n': 2}, {'right': 2.0, 'n': 6.0}))


class ReviewKept(Case):
    """What the review decided, kept (B E2; B conv E3; A W5): the reviewer's choice beside the field's origin, for
    premises and evidence too, and the exact target's own status."""
    LETTERS = {'A': 'drafter', 'B': 'b1', 'C': 'b2', 'D': 'b3'}

    def test_an_escalated_exact_target(self):
        # Review B's .7 case (probe_convergence.py, disputed_exact_target_referred_to_person): three voters on 13292.1#2,
        # the drafter on #1, and the reviewer asks for a person, choosing "none" for the target. Before: the target
        # "consensus" at 0.9999, released.
        ps = passes()
        for n in ('b1', 'b2', 'b3'):
            ps[n]['13292.7']['target']['actual']['instance'] = '13292.1#2'
        rv = [{'item': '13292.7', 'reviewer': 'r', 'needs_human': True, 'letters': self.LETTERS,
               'fields': {'target': {'choice': 'none', 'why': 'Both instances have the conclusion.'}},
               'notes': 'The parent has two distinct instances of the same conclusion.'}]
        st, conv = self.converge(self.make(ps, reviews=rv), '--gold', GOLD_PATH)
        s = st['claims']['13292.7']
        x = s['fields']['target']
        self.assertEqual((origin(x), x['posterior']), ('consensus', 0.9999))           # on its claim and part (K25)
        self.assertEqual(x['exact']['origin'], 'escalated')
        self.assertEqual(x['reviewer_choice'], {'annotator': 'none', 'value': None, 'escalated': True})
        self.assertTrue(s['review']['needs_human'])
        self.assertIn('target: its exact part (instance and formula) is escalated', self.release['held_back']['13292.7'])
        j = st['scoring']['joint']['disclosed']
        self.assertEqual(j['right'], j['n'] - 1)

    def test_a_review_that_asks_for_a_person_holds_its_record(self):
        # K27: "a review that asked for a person" stays unresolved. A review that asks for a person but decides no
        # field escalates no field (R3.1's convergence, Worker 1's noted limit). Before: 13292.7, every field
        # consensus, was released, with only status.json's review.needs_human to say a person was asked for.
        rv = [{'item': '13292.7', 'reviewer': 'r', 'needs_human': True, 'letters': self.LETTERS, 'fields': {},
               'notes': 'I cannot tell which of the parent\'s instances this attacks.'}]
        st, conv = self.converge(self.make(passes(), reviews=rv))
        s = st['claims']['13292.7']
        self.assertTrue(s['review']['needs_human'])
        self.assertEqual(origin(s['fields']['target']), 'consensus')
        self.assertIn('13292.7', self.release['held_back'])
        self.assertIn('the reviewer asked for a person (K27; no person in the pilot, D143)', self.release['held_back']['13292.7'])
        self.assertNotIn('13292.7', {r['kialo_claim_id'] for r in self.released['items']})

    def test_an_exact_target_the_reviewer_changed(self):
        # Review B's control (reviewer_changes_exact_target): the reviewer's complete record of 13292.7 targets 13292.1#2,
        # every pass #1. Before: "consensus" at 0.9999.
        ps = passes()
        adj = copy.deepcopy(ps['drafter']['13292.7'])
        adj['target']['actual']['instance'] = '13292.1#2'
        rv = [{'item': '13292.7', 'reviewer': 'r', 'letters': {'A': 'drafter'}, 'fields': {'target': {'choice': 'none'}}, 'adjudicated': adj}]
        st, conv = self.converge(self.make(ps, reviews=rv))
        x = st['claims']['13292.7']['fields']['target']
        self.assertEqual(conv['13292.7']['target']['actual']['instance'], '13292.1#2')
        self.assertEqual((origin(x), x['exact']['origin']), ('consensus', 'adjudicated'))
        self.assertNotIn('posterior_of', x)            # its posterior is of its claim and part, the drafter's

    def test_a_mixed_reviews_premises_and_evidence(self):
        # Review B's control (mixed_structured_field_review): the reviewer chooses b1's evidence and b2's premises for
        # 13292.7; the drafter's record stays, unspliced. Before: neither choice in status.json.
        ps = passes()
        ps['b1']['13292.7']['evidence']['status'] = 'source'
        ps['b2']['13292.7']['instances'][0]['premises'][1]['status'] = 'explicit'
        rv = [{'item': '13292.7', 'reviewer': 'r', 'letters': self.LETTERS,
               'fields': {'evidence': {'choice': 'B', 'annotator': 'b1'}, 'premises': {'choice': 'C', 'annotator': 'b2'}}}]
        st, conv = self.converge(self.make(ps, reviews=rv))
        s = st['claims']['13292.7']
        self.assertEqual((s['record'], conv['13292.7']['evidence']), ('drafter', BASE['13292.7']['evidence']))
        self.assertEqual(s['parts'], {'evidence': {'reviewer_choice': {'annotator': 'b1'}, 'record': 'drafter'},
                                      'premises': {'reviewer_choice': {'annotator': 'b2'}, 'record': 'drafter'}})

    def test_a_field_chosen_from_another_annotator_than_the_record_taken(self):
        # The reviewer's complete record of 13292.13 is taken, and its role decision names b2.
        ps = passes()
        rv = [{'item': '13292.13', 'reviewer': 'r', 'letters': {'B': 'b2'}, 'fields': {'role': {'choice': 'B', 'annotator': 'b2'}},
               'adjudicated': BASE['13292.13']}]
        st, _ = self.converge(self.make(ps, reviews=rv))
        s = st['claims']['13292.13']
        self.assertEqual(s['record'], 'reviewer')
        self.assertEqual(s['fields']['role']['reviewer_choice'], {'annotator': 'b2', 'value': BASE['13292.13']['role']['kind']})


class AlignmentMadeFrom(Case):
    """W3, convergence part (R3.1 §1.1; A E7; B routes E4; V2): converge.py refuses an alignment made from other
    proposals than the passes', naming them; a run whose passes propose an atom is aligned first; an empty alignment is
    a success."""

    def alignment(self, run, ps, decisions, new_atoms=None, amap=None, rv=(), **doc):
        """ALIGN.json as align.py writes it since R3.1 (§1.1), made from the passes ps and the reviewer's records in its
        reviews rv (E3 of the review of 6 December)."""
        p = os.path.join(self.tmp, 'align-%d.json' % len(os.listdir(self.tmp)))
        dump(dict({'format': 'wag-atom-alignment/1', 'dataset': 'kialo-13292-batch2', 'run': run,
                   'map': {a: d['to'] for d in decisions for a in d['atoms']} if amap is None else amap,
                   'new_atoms': new_atoms or {}, 'decisions': decisions, 'proposals': proposals_of(ps, rv),
                   'inputs': {n: '0' * 64 for n in ps}, 'from': {'replies': 'r.json', 'reply_sha256': '0' * 64, 'prompt_sha256': '1' * 64}},
                  **doc), p)
        return p

    def test_a_proposal_changed_after_the_alignment(self):
        # Review A's alignment_resume.py: the drafter's 13292.13 proposes scenario_flag, aligned to tax_meat; then the
        # claim is annotated again, and its English changes. Before: the alignment taken (exit 0).
        ps = passes()
        ps['drafter']['13292.13']['proposed_atoms'] = {'scenario_flag': 'Policy choice in an early draft.'}
        run = self.make(ps, reviews=[])
        al = self.alignment(run, ps, [{'atoms': ['scenario_flag'], 'to': 'tax_meat', 'why': 'Early-draft proposal.'}])
        st, conv = self.converge(run, '--align', al)                                 # made from these passes: taken
        self.assertNotIn('proposed_atoms', conv['13292.13'])
        ps['drafter']['13292.13']['proposed_atoms']['scenario_flag'] = 'A dietary outcome newly described when the claim was re-annotated.'
        e = self.refused(self.make(ps, reviews=[]), '--align', al)
        self.assertIn("the alignment was made from other proposals: changed drafter's 13292.13 scenario_flag ('Policy choice "
                      "in an early draft.', now 'A dietary outcome newly described when the claim was re-annotated.')", e)

    def test_a_record_added_after_the_alignment(self):
        # Verifier V2's added_record (align_stale_on_continue.py): the drafter's 13292.13 had no reply when the alignment
        # was made; the continued run fills it, proposing tree_shade, and canopy_shade for another meaning.
        ps = passes()
        ps['b1']['13292.7']['proposed_atoms'] = {'canopy_shade': 'shade that trees give'}
        late, ps['drafter']['13292.13'] = ps['drafter']['13292.13'], None
        run = self.make(ps, reviews=[])
        al = self.alignment(run, ps, [{'atoms': ['canopy_shade'], 'to': 'canopy_shade', 'why': 'its own'}],
                            new_atoms={'canopy_shade': 'shade that trees give'})
        self.converge(run, '--align', al)
        ps['drafter']['13292.13'] = dict(late, proposed_atoms={'tree_shade': 'shade that trees give', 'canopy_shade': 'a cover-up by officials'})
        e = self.refused(self.make(ps, reviews=[]), '--align', al)
        self.assertIn("added drafter's 13292.13 canopy_shade ('a cover-up by officials'), drafter's 13292.13 tree_shade "
                      "('shade that trees give')", e)

    def test_a_pass_added_after_the_alignment(self):
        # Verifier V2's added_pass: b3's replies were imported after the alignment; run.json lists b3 throughout.
        ps = passes()
        ps['b1']['13292.7']['proposed_atoms'] = {'canopy_shade': 'shade that trees give'}
        b3 = ps.pop('b3')
        run = self.make(ps, reviews=[])
        rj = read(os.path.join(run, 'run.json'))
        rj['settings']['annotators'].append({'name': 'b3', 'provider': 'deepseek'})
        dump(rj, os.path.join(run, 'run.json'))
        al = self.alignment(run, ps, [{'atoms': ['canopy_shade'], 'to': 'canopy_shade', 'why': 'its own'}],
                            new_atoms={'canopy_shade': 'shade that trees give'})
        self.converge(run, '--align', al)
        b3['13292.13']['proposed_atoms'] = {'tree_shade': 'shade that trees give'}
        dump(dict(HEAD, annotator='b3', items=list(b3.values())), os.path.join(run, 'annotations', 'b3.json'))
        self.assertIn("added b3's 13292.13 tree_shade ('shade that trees give')", self.refused(run, '--align', al))

    def test_passes_that_propose_an_atom_are_aligned_first(self):
        ps = passes()
        ps['b1']['13292.7']['proposed_atoms'] = {'canopy_shade': 'shade that trees give'}
        self.assertIn('the passes propose 1 new atoms (canopy_shade): align them first', self.refused(self.make(ps, reviews=[])))

    def test_an_empty_alignment(self):
        # Review A's E7 (its third point): a run with no proposal has an empty alignment, and it is a success.
        ps = passes()
        run = self.make(ps, reviews=[])
        empty = self.alignment(run, ps, [], amap={})
        st, _ = self.converge(run, '--align', empty)
        self.assertEqual((st['alignment']['atoms_mapped'], st['alignment']['proposals'], st['alignment']['merges']), (0, 0, []))
        ps['b1']['13292.7']['proposed_atoms'] = {'canopy_shade': 'shade that trees give'}
        self.assertIn("added b1's 13292.7 canopy_shade", self.refused(self.make(ps, reviews=[]), '--align', empty))

    def test_an_alignment_that_lists_no_proposals(self):
        ps = passes()
        run = self.make(ps, reviews=[])
        p = self.alignment(run, ps, [], amap={})
        doc = read(p)
        del doc['proposals']
        dump(doc, p)
        self.assertIn('lists no proposals it aligned', self.refused(run, '--align', p))


class AlignmentMerges(Case):
    """W5, convergence part (A E7; B routes E5): the report lists each decision that maps proposals with distinct
    English to one atom, with its same_meaning reason (R3.1 §1.1)."""

    def test_two_meanings_and_a_synonym(self):
        # Review A's and B's "bank" fixtures: b1 and b2 propose bank on 13292.7, for a river's side and for a lender,
        # and one decision merges them, giving no reason. A true synonym beside them: b3's riverside and the drafter's
        # shore, merged with their reason. And b1's dock, alone, which is no merge.
        ps = passes()
        ps['b1']['13292.7']['proposed_atoms'] = {'bank': 'the side of a river', 'dock': 'a place to moor boats'}
        ps['b2']['13292.7']['proposed_atoms'] = {'bank': 'a lender of money'}
        ps['b3']['13292.13']['proposed_atoms'] = {'riverside': 'the land beside a river'}
        ps['drafter']['13292.13']['proposed_atoms'] = {'shore': 'the land along a river'}
        run = self.make(ps, reviews=[])
        decisions = [{'atoms': ['bank'], 'to': 'bank', 'why': 'one spelling'},
                     {'atoms': ['riverside', 'shore'], 'to': 'riverside', 'why': 'one place',
                      'same_meaning': 'both name the land at the edge of a river'},
                     {'atoms': ['dock'], 'to': 'dock', 'why': 'its own'}]
        new = {'bank': 'a bank', 'riverside': 'the land beside a river', 'dock': 'a place to moor boats'}
        al = AlignmentMadeFrom.alignment(self, run, ps, decisions, new_atoms=new)
        st, _ = self.converge(run, '--align', al)
        self.assertEqual(st['alignment']['merges'], [
            {'atoms': ['bank'], 'to': 'bank', 'english': ['a lender of money', 'the side of a river'], 'same_meaning': None},
            {'atoms': ['riverside', 'shore'], 'to': 'riverside', 'english': ['the land along a river', 'the land beside a river'],
             'same_meaning': 'both name the land at the edge of a river'}])
        self.assertIn("decisions that map proposals with distinct English to one atom (W5): 2", self.report)
        self.assertIn("bank -> bank: 'a lender of money' | 'the side of a river'; same meaning: no reason given", self.report)
        self.assertIn("riverside, shore -> riverside: 'the land along a river' | 'the land beside a river'; same meaning: both "
                      "name the land at the edge of a river", self.report)

    def test_a_merge_spread_over_two_decisions(self):
        # R3.1's integration (Worker 2's note): align.py reads a merge by the atom the proposals are given, so two
        # decisions that each give bank one of its meanings need a reason each; converge.py listed merges by decision, and
        # each decision alone gives one English. Before: [].
        ps = passes()
        ps['b1']['13292.7']['proposed_atoms'] = {'bank': 'the side of a river'}
        ps['b2']['13292.7']['proposed_atoms'] = {'lender': 'a lender of money'}
        run = self.make(ps, reviews=[])
        decisions = [{'atoms': ['bank'], 'to': 'bank', 'why': 'its own', 'same_meaning': 'a bank, either way'},
                     {'atoms': ['lender'], 'to': 'bank', 'why': 'a bank too'}]
        al = AlignmentMadeFrom.alignment(self, run, ps, decisions, new_atoms={'bank': 'a bank'})
        st, _ = self.converge(run, '--align', al)
        both = ['a lender of money', 'the side of a river']
        self.assertEqual(st['alignment']['merges'], [
            {'atoms': ['bank'], 'to': 'bank', 'english': both, 'same_meaning': 'a bank, either way'},
            {'atoms': ['lender'], 'to': 'bank', 'english': both, 'same_meaning': None}])
        self.assertIn("lender -> bank: 'a lender of money' | 'the side of a river'; same meaning: no reason given", self.report)


class ReleaseIsClosed(Case):
    """R1 (A E1; B E1, conv E1; V1's ReleaseIsClosed): the release holds every record that names a record held back,
    released.json passes validate.py on its own, and the report lists each record held and why."""

    def validate_released(self):
        keep = {r['kialo_claim_id'] for r in self.released['items']}
        items = read(os.path.join(B2, 'items.json'))
        ip = os.path.join(self.tmp, 'released-items.json')
        dump(dict(items, items=[i for i in items['items'] if i['kialo_claim_id'] in keep]), ip)
        return subprocess.run([sys.executable, '-I', os.path.join(B2, 'validate.py'), os.path.join(self.out, 'released.json'),
                               '--case', os.path.join(B2, 'case.json'), '--lexicon', os.path.join(B2, 'lexicon.json'),
                               '--items', ip], capture_output=True, text=True)

    def test_the_released_file_passes_the_validator_on_its_own(self):
        # Review A's baseline: before, 41 released, and validate.py on released.json found 13 errors on 13292.12, .43,
        # .208, .235 and .180.
        self.converge(self.make(passes(), reviews=[]))
        keep = {r['kialo_claim_id'] for r in self.released['items']}
        self.assertEqual([c for r in self.released['items'] for c in named_by(r) if c not in keep], [])
        p = self.validate_released()
        self.assertEqual(p.returncode, 0, p.stdout[-600:])
        self.assertEqual(self.release['held_back']['13292.43'], ['its target 13292.9 is held back: a release holds what its records name'])
        self.assertIn('  held 13292.43: its target 13292.9 is held back', self.report)
        self.assertIn('  held 13292.9: validate.py: R12', self.report)

    def test_a_parent_held_for_its_role_holds_its_children(self):
        # Review B's control: 13292.108 held for a contested role; before, .2, .4, .135 and .137 were released naming it.
        ps = passes()
        for n in ('b1', 'b2', 'b3'):
            ps[n]['13292.108']['role']['kind'] = 'clarification'
        self.converge(self.make(ps, reviews=[]))
        keep = {r['kialo_claim_id'] for r in self.release['items']}
        self.assertNotIn('13292.108', keep)
        for c in ('13292.2', '13292.4', '13292.135', '13292.137'):
            self.assertNotIn(c, keep, c)
        self.assertEqual(self.validate_released().returncode, 0)


class SecondParentLinks(Case):
    """D162 (the owner, 9 December; 14258): a claim filed under two Kialo parents is released on its main link. A further
    placement D144 cannot resolve, or whose claim is held back, keeps its claim_id and relation, its exact target
    dropped and listed for review; before, it held the whole record."""

    def validate_released(self):
        keep = {r['kialo_claim_id'] for r in self.released['items']}
        items = read(os.path.join(B2, 'items.json'))
        ip = os.path.join(self.tmp, 'released-items.json')
        dump(dict(items, items=[i for i in items['items'] if i['kialo_claim_id'] in keep]), ip)
        return subprocess.run([sys.executable, '-I', os.path.join(B2, 'validate.py'), os.path.join(self.out, 'released.json'),
                               '--case', os.path.join(B2, 'case.json'), '--lexicon', os.path.join(B2, 'lexicon.json'),
                               '--items', ip], capture_output=True, text=True)

    def test_a_run_without_such_a_placement_writes_as_before(self):
        st, conv = self.converge(self.make(fresh_passes(), reviews=[]))
        self.assertNotIn('second_links_for_review', st)
        self.assertNotIn('second_links', self.release)
        self.assertNotIn('(D162)', self.report)
        self.assertTrue(set(converge.EXACT) <= set(conv['13292.180']['target']['other_kialo_parents'][0]))
        self.assertEqual({r['kialo_claim_id']: r for r in self.released['items']}, {c: conv[c] for c in conv})

    def test_a_further_placement_d144_cannot_resolve_is_kept_as_a_kialo_fact(self):
        # 13292.180's second placement names a formula 13292.121's record does not have. Before: listed for review
        # (D144) and the record held, though its argument and its main link were sound.
        ps = fresh_passes()
        for n in ps:
            ps[n]['13292.180']['target']['other_kialo_parents'][0]['formula'] = 'not_a_formula_of_13292_121'
        st, conv = self.converge(self.make(ps, reviews=[]))
        o = conv['13292.180']['target']['other_kialo_parents'][0]
        self.assertEqual(o['claim_id'], '13292.121')
        self.assertEqual(set(converge.EXACT) & set(o), set())
        self.assertNotIn('13292.180', [t['claim'] for t in st['targets_for_review']])
        self.assertEqual([(x['claim'], x['target_claim']) for x in st['second_links_for_review']], [('13292.180', '13292.121')])
        self.assertEqual(st['second_links_for_review'][0]['dropped']['formula'], 'not_a_formula_of_13292_121')
        self.assertTrue(st['second_links_for_review'][0]['why'].startswith('D144: '))
        self.assertIn('kept as a Kialo fact (D162)', [t['how'] for t in st['claims']['13292.180']['targets']])
        self.assertIn('13292.180', {r['kialo_claim_id'] for r in self.release['items']})
        self.assertEqual([x['claim'] for x in self.release['second_links']], ['13292.180'])
        self.assertIn('  13292.180, its target in 13292.121: D144: ', self.report)
        self.assertEqual(self.validate_released().returncode, 0)

    def test_a_held_second_parent_does_not_hold_the_claim(self):
        # 13292.121 held for a contested role alone, as 13292.108 is in ReleaseIsClosed. Before: 13292.180 was held with
        # it ("its further placement 13292.121 is held back"), though its main link is to another parent.
        ps = fresh_passes()
        for n in ('b1', 'b2', 'b3'):
            ps[n]['13292.121']['role']['kind'] = 'clarification'
        st, conv = self.converge(self.make(ps, reviews=[]))
        keep = {r['kialo_claim_id'] for r in self.release['items']}
        self.assertNotIn('13292.121', keep)
        self.assertIn('13292.180', keep)
        rec = next(r for r in self.released['items'] if r['kialo_claim_id'] == '13292.180')
        o = rec['target']['other_kialo_parents'][0]
        self.assertEqual((o['claim_id'], set(converge.EXACT) & set(o)), ('13292.121', set()))
        # converged.json keeps the exact target: only the release drops it, and says so.
        self.assertTrue(set(converge.EXACT) <= set(conv['13292.180']['target']['other_kialo_parents'][0]))
        self.assertEqual([(x['claim'], x['why']) for x in self.release['second_links']],
                         [('13292.180', 'its claim 13292.121 is held back')])
        self.assertEqual(st['second_links_for_review'], self.release['second_links'])
        # A record whose main link names the held claim is still held (13292.233, 13292.235).
        for c in ('13292.233', '13292.235'):
            self.assertNotIn(c, keep, c)
        p = self.validate_released()
        self.assertEqual(p.returncode, 0, p.stdout[-600:])


class DiagnosticReleasesNothing(Case):
    """W9 (A E2; B E3, conv E4; V1's DiagnosticReleasesNothing): K19, "a run marked diagnostic, whose records never
    enter a release"."""

    def test_a_run_marked_diagnostic_releases_nothing(self):
        # Before: 41 released, and status.json's diagnostic was [].
        st, _ = self.converge(self.make(passes(), reviews=[]), '--diagnostic')
        self.assertEqual(self.release['items'], [])
        self.assertTrue(st['diagnostic'])


class StatusRecord(Case):
    """status.json's additions (R3.1 §1.3): the inputs' digests, each claim's review, each field's training units, and
    each record's reasons_complete (K22)."""

    def test_the_inputs_each_claims_review_and_the_training_units(self):
        ps = passes()
        rv = [{'item': '13292.13', 'reviewer': 'r', 'letters': {}, 'fields': {}, 'adjudicated': BASE['13292.13']},
              {'item': '13292.7', 'reviewer': 'r', 'letters': {}, 'error': 'the call failed'}]
        run = self.make(ps, reviews=rv)
        st, _ = self.converge(run, '--gold', GOLD_PATH)
        ann = {n + '.json': sha(os.path.join(run, 'annotations', n + '.json')) for n in ps}
        ann.update({f: sha(os.path.join(self.out, f)) for f in ('converged.json', 'released.json')})
        self.assertEqual(st['inputs'], {
            'items.json': sha(os.path.join(B2, 'items.json')), 'case.json': sha(os.path.join(B2, 'case.json')),
            'lexicon.json': sha(os.path.join(B2, 'lexicon.json')), 'annotations': ann,
            'review': {f: sha(os.path.join(run, 'review', f)) for f in ('model-r.json', 'own-r.json')},
            'alignment': None, 'gold': sha(GOLD_PATH)})
        c = st['claims']
        self.assertEqual((c['13292.13']['review'], c['13292.7']['review'], c['13292.2']['review']),
                         ({'outcome': 'reviewed', 'own_reading': True}, {'outcome': 'failed', 'own_reading': False},
                          {'outcome': 'not reviewed', 'own_reading': False}))
        self.assertEqual(st['training_units'], dict(dict.fromkeys(converge.FIELDS, 28), narrative=0))   # gold v1 has no form

    def test_reasons_complete(self):
        # Review A's K22 control (evidence/record-check/k22_test.go): a blank notes.text and an alternative without its
        # why_not passed every check, and nothing said so. reasons_complete is false, and the record otherwise unchanged.
        ps = passes()
        st0, _ = self.converge(self.make(ps, reviews=[]))
        released = {r['kialo_claim_id'] for r in self.release['items']}
        d = ps['drafter']['13292.2']
        d['notes']['text'] = ''
        d['instances'][0]['scheme']['alternatives'] = [{'walton_id': 'sign'}]
        st, conv = self.converge(self.make(ps, reviews=[]))
        self.assertIs(st['claims']['13292.2']['reasons_complete'], False)
        self.assertEqual(sum(1 for x in st['claims'].values() if x['reasons_complete']), 49)
        for k in ('fields', 'formal', 'record'):
            self.assertEqual(st['claims']['13292.2'][k], st0['claims']['13292.2'][k], k)
        self.assertEqual({r['kialo_claim_id'] for r in self.release['items']}, released)
        self.assertIs(next(r for r in self.release['items'] if r['kialo_claim_id'] == '13292.2')['status']['reasons_complete'], False)


class NarrativeCoverage(Case):
    """The narrative form's coverage for each pass, in the report (change 3; D133)."""

    def test_each_passs_coverage(self):
        ps = passes()
        for r in ps['b1'].values():
            r['narrative_form'] = 'none'
        ps['b2']['13292.2']['narrative_form'] = 'story'
        ps['b3']['13292.2'] = None
        st, _ = self.converge(self.make(ps, reviews=[]))
        self.assertEqual(st['narrative_coverage'], {'drafter': {'given': 0, 'records': 50, 'claims': 50},
                                                     'b1': {'given': 50, 'records': 50, 'claims': 50},
                                                     'b2': {'given': 1, 'records': 50, 'claims': 50},
                                                     'b3': {'given': 0, 'records': 49, 'claims': 50}})
        self.assertIn('narrative form given (change 3), by pass: drafter 0 of 50 records, b1 50 of 50 records, '
                      'b2 1 of 50 records, b3 0 of 49 records', self.report)


# The independent review of 6 December (WAG-2026-12-06): E3, the reviewer's records rewritten by an alignment made
# without their proposals; W6 and W7, one spelling's two senses merged by a map keyed by spelling. Each case failed on
# a3e1d59, but test_a_file_without_deferred_works_as_before, which pins what does not change, and passed there too.

def renamed(rec, old, new):
    """REC with its atom OLD written NEW in each formula and binding, as a pass that wrote it so would have written
    them; its free text as it was."""
    def walk(v, key):
        if isinstance(v, dict):
            return {k: {x: new if b == old else b for x, b in y.items()} if k == 'bindings' and isinstance(y, dict) else walk(y, k)
                    for k, y in v.items()}
        if isinstance(v, list):
            return [walk(y, key) for y in v]
        if isinstance(v, str) and key == 'formula':
            return re.sub(r'(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])' % re.escape(old), new, v)
        return v
    return walk(copy.deepcopy(rec), '')


def reviewer_bank(atom='bank', english='land beside a river', claim='13292.2'):
    """A review of 13292.2 whose record, written whole, proposes ATOM and reads it where the gold reads
    climate_change_driven, which no other record reads."""
    adj = renamed(BASE[claim], 'climate_change_driven', atom)
    adj['proposed_atoms'] = {atom: english}
    return [{'item': claim, 'reviewer': 'r', 'letters': {}, 'fields': {}, 'adjudicated': adj}]


class AlignmentOfTheReview(Case):
    """E3: converge.py --align rewrites the records the reviewer wrote whole by the alignment's map, but the alignment
    task collected the passes' proposals only. converge.py now collects the reviewer's records' proposals too, as the
    task does (under review:NAME), and refuses an alignment made without them."""

    def test_an_alignment_made_without_the_reviewers_proposal(self):
        # The review's case: b1 proposes bank, a financial institution; the reviewer's record of 13292.2 proposes bank,
        # the land beside a river, and reads it. Before: the alignment made from b1's proposal alone (bank ->
        # financial_institution) was taken, and rewrote the reviewer's bank as the lender, its proposal dropped.
        ps = passes()
        ps['b1']['13292.7']['proposed_atoms'] = {'bank': 'a financial institution'}
        rv = reviewer_bank()
        run = self.make(ps, reviews=rv)
        coders = AlignmentMadeFrom.alignment(self, run, ps, [{'atoms': ['bank'], 'to': 'financial_institution', 'why': 'b1 says so'}],
                                             new_atoms={'financial_institution': 'a financial institution'})
        e = self.refused(run, '--align', coders)
        self.assertIn("the alignment was made from other proposals: added review:r's 13292.2 bank ('land beside a river')", e)
        self.assertIn('align them anew', e)
        # Made from both, one spelling cannot be aligned apart: bank is deferred (W6, W7). The reviewer's record, taken
        # whole, keeps its bank and its English, and is held.
        both = AlignmentMadeFrom.alignment(self, run, ps, [], amap={}, rv=rv,
                                           deferred=[{'atom': 'bank', 'why': 'b1 means a lender, the reviewer the side of a river'}])
        st, conv = self.converge(run, '--align', both)
        self.assertEqual((st['claims']['13292.2']['record'], st['alignment']['proposals']), ('reviewer', 2))
        self.assertEqual(conv['13292.2']['proposed_atoms'], {'bank': 'land beside a river'})
        self.assertNotIn('financial_institution', json.dumps(conv['13292.2']))
        self.assertNotIn('13292.2', {r['kialo_claim_id'] for r in self.release['items']})

    def test_one_spelling_aligned_apart_by_pass(self):
        # The word match by pass (the owner, 16 December): b1's bank is a lender, the reviewer's the side of a river. Each
        # is aligned by its own pass's decision; the reviewer's record, rewritten by its own map, is released.
        ps = passes()
        ps['b1']['13292.7']['proposed_atoms'] = {'bank': 'a financial institution'}
        rv = reviewer_bank()
        run = self.make(ps, reviews=rv)
        decisions = [{'atoms': ['bank'], 'passes': ['B'], 'to': 'financial_institution', 'why': 'b1 means a lender'},
                     {'atoms': ['bank'], 'passes': ['D'], 'to': 'riverbank', 'why': 'the reviewer means the side of a river'}]
        new = {'financial_institution': 'a financial institution', 'riverbank': 'land beside a river'}
        by_pass = {'b1': {'bank': 'financial_institution'}, 'review:r': {'bank': 'riverbank'}}
        letters = {'A': 'drafter', 'B': 'b1', 'C': 'b2', 'D': 'review:r'}
        al = AlignmentMadeFrom.alignment(self, run, ps, decisions, new_atoms=new, amap={}, rv=rv, by_pass=by_pass, passes=letters)
        st, conv = self.converge(run, '--align', al)
        self.assertEqual(conv['13292.2']['proposed_atoms'], {'riverbank': 'land beside a river'})
        self.assertNotIn('"bank"', json.dumps(conv['13292.2']))
        self.assertIn('13292.2', {r['kialo_claim_id'] for r in self.release['items']})
        self.assertEqual(st['alignment']['by_pass'], {'b1': ['bank'], 'review:r': ['bank']})
        self.assertEqual(st['alignment']['deferred'], [])
        # Refused: an atom a pass did not propose, one in the map too, a pass left out, a target with no English.
        for bp, amap, why in (
                (dict(by_pass, b2={'bank': 'riverbank'}), {}, 'its by_pass aligns bank in b2, which proposes no such atom'),
                (by_pass, {'bank': 'riverbank'}, 'it aligns bank by pass and in its map'),
                ({'b1': by_pass['b1']}, {}, 'it aligns bank by pass, and not in review:r, which proposes it'),
                (dict(by_pass, b1={'bank': 'lender'}), {}, 'it aligns bank in b1 to lender, which is neither in the lexicon')):
            with self.subTest(why=why):
                bad = AlignmentMadeFrom.alignment(self, run, ps, decisions, new_atoms=new, amap=amap, rv=rv, by_pass=bp, passes=letters)
                self.assertIn(why, self.refused(run, '--align', bad))

    def test_a_merge_by_pass_names_its_passes(self):
        # A merge made in some passes says which: the reviewer's bank and b2's shore, two wordings of the land at a
        # river, are given riverbank, the reviewer's in its own pass only (b1's bank, a lender, apart). The status and
        # the report name the reviewer's pass, so that the merge does not read as every pass's bank.
        ps = passes()
        ps['b1']['13292.7']['proposed_atoms'] = {'bank': 'a financial institution'}
        ps['b2']['13292.7']['proposed_atoms'] = {'shore': 'the land along a river'}
        rv = reviewer_bank()
        run = self.make(ps, reviews=rv)
        same = 'both are the land at the edge of a river'
        decisions = [{'atoms': ['bank'], 'passes': ['B'], 'to': 'financial_institution', 'why': 'b1 means a lender'},
                     {'atoms': ['bank'], 'passes': ['D'], 'to': 'riverbank', 'why': 'the side of a river', 'same_meaning': same},
                     {'atoms': ['shore'], 'to': 'riverbank', 'why': 'the land along a river', 'same_meaning': same}]
        new = {'financial_institution': 'a financial institution', 'riverbank': 'land beside a river'}
        by_pass = {'b1': {'bank': 'financial_institution'}, 'review:r': {'bank': 'riverbank'}}
        letters = {'A': 'drafter', 'B': 'b1', 'C': 'b2', 'D': 'review:r'}
        al = AlignmentMadeFrom.alignment(self, run, ps, decisions, new_atoms=new, amap={'shore': 'riverbank'}, rv=rv,
                                         by_pass=by_pass, passes=letters)
        st, _ = self.converge(run, '--align', al)
        ms = {tuple(m['atoms']): m for m in st['alignment']['merges']}
        self.assertEqual((sorted(ms), ms[('bank',)]['passes']), ([('bank',), ('shore',)], ['review:r']))
        self.assertNotIn('passes', ms[('shore',)])
        with open(os.path.join(self.out, 'report.txt'), encoding='utf-8') as fh:
            report = fh.read()
        self.assertIn('    bank (in review:r) -> riverbank: ', report)
        self.assertIn('    shore -> riverbank: ', report)

    def test_a_reviewers_atom_that_no_pass_proposed(self):
        # The review's second case: an atom only the reviewer's record proposes was left unaligned, with no check: the run
        # converged without --align, and with an alignment of the passes' proposals. Before: both taken.
        ps = passes()
        rv = reviewer_bank('riverbank')
        run = self.make(ps, reviews=rv)
        self.assertIn('the review proposes 1 new atoms (riverbank): align them first', self.refused(run))
        empty = AlignmentMadeFrom.alignment(self, run, ps, [], amap={})
        self.assertIn("added review:r's 13292.2 riverbank ('land beside a river')", self.refused(run, '--align', empty))
        al = AlignmentMadeFrom.alignment(self, run, ps, [{'atoms': ['riverbank'], 'to': 'riverbank', 'why': 'its own'}],
                                         new_atoms={'riverbank': 'land beside a river'}, rv=rv)
        st, conv = self.converge(run, '--align', al)
        self.assertEqual((st['alignment']['proposals'], conv['13292.2']['proposed_atoms']), (1, {'riverbank': 'land beside a river'}))
        self.assertEqual(st['alignment']['deferred'], [])                       # a file without "deferred" defers nothing


class InterimConvergence(Case):
    """D161, between the levels of the review (11 December): the next level's parents file shows each parent's converged
    record, so the run is converged after each level, with the alignment made after the passes. The atoms the review's
    records proposed since are left as written, each with its English, until the final alignment; a record whose such
    atom is a spelling the alignment so far or the lexicon gives another meaning is held; any other difference is refused
    as before; the convergence says it is interim, and is no release. Before: converge.py refused the run, the review
    having proposed atoms the alignment made after the passes did not have, so no level after the first could be shown
    its parents' records (wave 2's rehearsal of round 2, 11 December)."""

    def setUp(self):
        super().setUp()
        self.ps = passes()
        self.ps['b1']['13292.7']['proposed_atoms'] = {'canopy_shade': 'shade that trees give'}

    def after_the_passes(self, run):
        """The alignment made after the passes, before any review: the passes' proposals alone."""
        return AlignmentMadeFrom.alignment(self, run, self.ps, [{'atoms': ['canopy_shade'], 'to': 'canopy_shade', 'why': 'its own'}],
                                           new_atoms={'canopy_shade': 'shade that trees give'})

    def test_the_reviews_later_proposal_is_left_as_written(self):
        run = self.make(self.ps, reviews=reviewer_bank('riverbank'))
        al = self.after_the_passes(run)
        self.assertIn("added review:r's 13292.2 riverbank ('land beside a river')", self.refused(run, '--align', al))
        st, conv = self.converge(run, '--align', al, '--interim')
        self.assertEqual(conv['13292.2']['proposed_atoms'], {'riverbank': 'land beside a river'})
        self.assertIn('riverbank', json.dumps({k: v for k, v in conv['13292.2'].items() if k != 'proposed_atoms'}))   # read as written
        self.assertEqual(st['interim']['unaligned_review_proposals'],
                         [{'pass': 'review:r', 'claim': '13292.2', 'atom': 'riverbank', 'english': 'land beside a river'}])
        self.assertEqual((st['interim']['held'], self.release['interim']['held']), ([], []))
        self.assertIn('no release', self.release['interim']['why'])
        self.assertIn('INTERIM (D161)', self.report)
        self.assertIn('1 proposals of the review made after the alignment are left as written (riverbank)', self.report)
        # The final alignment, made from the complete run, aligns it, and the convergence is no longer interim.
        final = AlignmentMadeFrom.alignment(self, run, self.ps, [{'atoms': ['canopy_shade'], 'to': 'canopy_shade', 'why': 'its own'},
                                                                 {'atoms': ['riverbank'], 'to': 'riverbank', 'why': 'its own'}],
                                            new_atoms={'canopy_shade': 'shade that trees give', 'riverbank': 'land beside a river'},
                                            rv=reviewer_bank('riverbank'))
        st, _ = self.converge(run, '--align', final)
        self.assertNotIn('interim', st)
        self.assertNotIn('interim', self.release)

    def test_a_later_proposal_whose_spelling_the_alignment_gives_another_meaning_is_held(self):
        self.ps['b1']['13292.7']['proposed_atoms'] = {'bank': 'a financial institution'}
        run = self.make(self.ps, reviews=reviewer_bank())
        al = AlignmentMadeFrom.alignment(self, run, self.ps, [{'atoms': ['bank'], 'to': 'financial_institution', 'why': 'b1 says so'}],
                                         new_atoms={'financial_institution': 'a financial institution'})
        st, conv = self.converge(run, '--align', al, '--interim')
        why = self.release['held_back']['13292.2']
        self.assertIn("interim (D161): the review proposes bank ('land beside a river'), which the alignment so far gives another "
                      "meaning (b1's proposal: 'a financial institution'): held until the final alignment", why)
        self.assertEqual(st['interim']['held'], ['13292.2'])
        self.assertNotIn('13292.2', {r['kialo_claim_id'] for r in self.release['items']})
        # A later proposal of an atom the lexicon has, with the lexicon's English, is no clash.
        lex = read(os.path.join(B2, 'lexicon.json'))
        atom = sorted(lex)[0]
        run = self.make(self.ps, reviews=reviewer_bank(atom, lex[atom]))
        st, _ = self.converge(run, '--align', al, '--interim')
        self.assertEqual(st['interim']['held'], [])

    def test_the_lexicon_it_holds_later_proposals_against_is_read(self):
        # The code review of 24 December 2026, CODE-10: without --align, --interim reads the lexicon itself, to hold the
        # review's later proposals against it. Before, a lexicon that could not be read was read as none, and no
        # proposal was held: here the review proposes an atom of the lexicon with another English.
        lex = read(os.path.join(B2, 'lexicon.json'))
        atom = sorted(lex)[0]
        ps = passes()                                    # the passes propose nothing: no alignment is needed
        rv = reviewer_bank(atom, 'something else than the lexicon says')
        good = copy_dataset(os.path.join(self.tmp, 'good'))
        st, _ = self.converge(self.make(ps, reviews=rv, dataset_dir=good), '--interim')
        self.assertEqual(st['interim']['held'], ['13292.2'])
        self.assertIn("interim (D161): the review proposes %s ('something else than the lexicon says'), which the alignment so "
                      "far gives another meaning (the lexicon: %r): held until the final alignment" % (atom, lex[atom]),
                      self.release['held_back']['13292.2'])
        for name, broken, why in (('cut', '{"%s": ' % atom, 'Expecting value'), ('none', None, 'No such file or directory'),
                                  ('list', '["%s"]' % atom, 'it is not a lexicon')):
            with self.subTest(name):
                ds = copy_dataset(os.path.join(self.tmp, name))
                if broken is None:
                    os.remove(os.path.join(ds, 'lexicon.json'))
                else:
                    with open(os.path.join(ds, 'lexicon.json'), 'w', encoding='utf-8') as fh:
                        fh.write(broken)
                run = self.make(ps, reviews=rv, dataset_dir=ds)
                # An earlier step refuses it first: the reviewer's own reading of each claim it reviewed is checked by
                # validate.py with the dataset's lexicon (K25, R3.1 §1.2), which cannot read it.
                self.assertIn('validate.py did not check review/own-r.json: lexicon.json: ', self.refused(run, '--interim'))
                # A --diagnostic run, which releases nothing, goes on past that step; --interim then refuses it.
                e = self.refused(run, '--interim', '--diagnostic')
                self.assertIn("--interim needs the dataset's lexicon.json, to hold the review's later proposals against it: ", e)
                self.assertIn(why, e)
                # With --align, the alignment's own step reads the lexicon, before --interim, and refuses one it cannot read.
                if broken is None or name == 'cut':
                    al = AlignmentMadeFrom.alignment(self, run, ps, [], amap={})
                    self.assertIn("--align needs the dataset's lexicon.json",
                                  self.refused(run, '--align', al, '--interim', '--diagnostic'))

    def test_a_pass_proposal_added_after_the_alignment_is_still_refused(self):
        run = self.make(self.ps, reviews=reviewer_bank('riverbank'))
        al = self.after_the_passes(run)
        self.ps['drafter']['13292.13']['proposed_atoms'] = {'tree_shade': 'shade that trees give'}
        run = self.make(self.ps, reviews=reviewer_bank('riverbank'))
        self.assertIn("added drafter's 13292.13 tree_shade", self.refused(run, '--align', al, '--interim'))

    def test_it_is_not_the_final_convergence(self):
        run = self.make(self.ps, reviews=reviewer_bank('riverbank'))
        al = self.after_the_passes(run)
        self.assertIn('It is not the final convergence', self.refused(run, '--align', al, '--interim', '--review-all'))

    def test_an_interim_convergence_is_no_base_release(self):
        run = self.make(self.ps, reviews=reviewer_bank('riverbank'))
        self.converge(run, '--align', self.after_the_passes(run), '--interim')
        with self.assertRaises(SystemExit) as e:
            converge.read_base_release(self.out, set(BASE), None)
        self.assertIn('it is an interim convergence, made between the levels of a review (D161): it is no release', str(e.exception))


class AlignmentDeferred(Case):
    """W6, W7: the map is keyed by spelling, so one spelling's two senses could only be merged, and merges() took any
    same_meaning ("They share an English word." for the two senses of bank). An alignment may defer the spelling: a
    record that reads it is never released with a merged meaning."""

    REASON = 'the atom bank is deferred by the alignment: its senses differ'
    WHY = 'two passes mean the side of a river, two a lender of money'

    def bank(self):
        """Every pass writes significant_ghg_emissions as bank, in 13292.2's premises and bindings and in the target
        formula of 13292.141, which names that premise; two passes gloss it as a river's side, two as a lender."""
        ps = passes()
        senses = {'drafter': 'the side of a river', 'b1': 'a lender of money', 'b2': 'the side of a river', 'b3': 'a lender of money'}
        for n, recs in ps.items():
            for c in ('13292.2', '13292.141'):
                recs[c] = renamed(recs[c], 'significant_ghg_emissions', 'bank')
                recs[c]['proposed_atoms'] = {'bank': senses[n]}
        return ps

    def test_the_records_that_read_a_deferred_atom_are_held(self):
        # Before: "deferred" was not read; bank, in no map, stayed as written, every pass agreed on it, and both records
        # were released with one spelling for two meanings.
        st0, _ = self.converge(self.make(passes(), reviews=[]))
        base = {r['kialo_claim_id'] for r in self.release['items']}
        self.assertTrue({'13292.2', '13292.141'} <= base)
        ps = self.bank()
        run = self.make(ps, reviews=[])
        st, conv = self.converge(run, '--align', AlignmentMadeFrom.alignment(self, run, ps, [], amap={},
                                                                            deferred=[{'atom': 'bank', 'why': self.WHY}]))
        # 13292.141's target formula reads it: its target is unresolved, with the reason, its exact part too.
        c141, c2 = st['claims']['13292.141'], st['claims']['13292.2']
        self.assertEqual((origin(c141['fields']['target']), c141['fields']['target']['why']), ('unresolved', self.REASON))
        self.assertEqual(c141['fields']['target']['exact']['origin'], 'unresolved')
        self.assertEqual([(d['atom'], d['why']) for d in c141['deferred']], [('bank', self.REASON)])
        self.assertIn('target.actual.formula', c141['deferred'][0]['where'])
        # 13292.2 reads it in its instances' premises and bindings; no field of its own reads an atom there.
        self.assertEqual([d['atom'] for d in c2['deferred']], ['bank'])
        self.assertIn('instances[1].premises[1].formula', c2['deferred'][0]['where'])
        self.assertIn('instances[1].bindings.E2', c2['deferred'][0]['where'])
        self.assertEqual({f: origin(x) for f, x in c2['fields'].items()},
                         {f: origin(x) for f, x in st0['claims']['13292.2']['fields'].items()})
        # The records keep the deferred atom as written, with their own English: no merged meaning, and none released.
        self.assertEqual(conv['13292.2']['proposed_atoms'], {'bank': 'the side of a river'})
        released = {r['kialo_claim_id'] for r in self.release['items']}
        self.assertFalse({'13292.2', '13292.141'} & released)
        self.assertTrue(released < base)
        held = self.release['held_back']
        self.assertIn('target is unresolved', held['13292.141'])
        self.assertIn('%s (%s)' % (self.REASON, ', '.join(c141['deferred'][0]['where'])), held['13292.141'])
        self.assertTrue(any(h.startswith(self.REASON + ' (instances[') for h in held['13292.2']))
        # status.json's alignment and the report say why.
        self.assertEqual(st['alignment']['deferred'], [{'atom': 'bank', 'why': self.WHY, 'english': ['a lender of money', 'the side of a river'],
                                                        'records': ['13292.2', '13292.141']}])
        self.assertIn("atoms the alignment deferred, their senses differing (W6, W7): 1; each record that reads one is held", self.report)
        self.assertIn("bank: 'a lender of money' | 'the side of a river'; why: %s; read by 13292.2, 13292.141" % self.WHY, self.report)
        self.assertIn('  held 13292.141: target is unresolved; %s (' % self.REASON, self.report)

    def test_a_file_without_deferred_works_as_before(self):
        # The same passes, aligned back to the lexicon's atom by a merge with its reason, in a file without "deferred":
        # the run's records, statuses and release are those of the run with no proposal, as on a3e1d59, where this
        # case passes too.
        st0, conv0 = self.converge(self.make(passes(), reviews=[]))
        release0 = self.release
        ps = self.bank()
        run = self.make(ps, reviews=[])
        al = AlignmentMadeFrom.alignment(self, run, ps, [{'atoms': ['bank'], 'to': 'significant_ghg_emissions', 'why': 'the lexicon has it',
                                                          'same_meaning': 'each is the emissions the claims call significant'}])
        self.assertNotIn('deferred', read(al))
        st, conv = self.converge(run, '--align', al)
        self.assertEqual(conv, conv0)
        self.assertEqual(st['claims'], st0['claims'])
        self.assertEqual((self.release['items'], self.release['held_back']), (release0['items'], release0['held_back']))
        self.assertNotIn('deferred', self.report)

    def test_a_deferral_that_is_not_one(self):
        # converge.py reads "deferred" as align.py writes it: each a proposed atom, with its reason, neither aligned nor
        # aligned to.
        ps = self.bank()
        run = self.make(ps, reviews=[])
        merge = [{'atoms': ['bank'], 'to': 'bank', 'why': 'one spelling', 'same_meaning': 'They share an English word.'}]
        for decisions, deferred, why in (
                ([], [{'atom': 'bank', 'why': ' '}], 'its deferral of bank gives no reason'),
                ([], [{'atom': 'bank', 'why': self.WHY}, {'atom': 'river', 'why': self.WHY}], 'it defers river, which none of the proposals'),
                ([], [{'atom': 'bank', 'why': self.WHY}] * 2, 'it defers bank twice'),
                (merge, [{'atom': 'bank', 'why': self.WHY}], 'it defers bank, which its map also aligns'),
                ([], {'bank': self.WHY}, 'its deferred is not a list')):
            with self.subTest(why=why):
                al = AlignmentMadeFrom.alignment(self, run, ps, decisions, new_atoms={'bank': 'a bank'} if decisions else None,
                                                 deferred=deferred)
                self.assertIn(why, self.refused(run, '--align', al))


class ReviewAgain(Case):
    """D161 (the owner, 8 December): a claim reviewed shown its parents' records (its review's parents_shown: each
    parent's record digest, or "held") is held to be reviewed again when a parent's converged record is now another, or
    a parent shown "held" is settled now; a review shown the records the parents have is not held, and a run whose
    reviews show no parents writes as before."""

    def reviewed(self, ps, shown):
        """Every claim reviewed (the drafter's record taken whole), CLAIM's review showing SHOWN ({claim: claim's shown})."""
        return [dict({'item': c, 'reviewer': 'r', 'letters': {'A': 'drafter'}, 'fields': whole(c, 'drafter', 'A')},
                     **({'parents_shown': shown[c]} if c in shown else {})) for c in ps['drafter']]

    def test_a_parent_record_that_changed_holds_its_child_and_one_that_did_not_holds_nothing(self):
        ps = fresh_passes()
        # 13292.14's one Kialo parent is 13292.13 (its main link); its record as this convergence converges it:
        st, conv = self.converge(self.make(ps, reviews=self.reviewed(ps, {})), '--review-all')
        self.assertNotIn('review_again', st)
        self.assertNotIn('(D161)', self.report)
        self.assertIn('13292.14', {r['kialo_claim_id'] for r in self.release['items']})
        now = converge.record_digest(conv['13292.13'])
        # The review was shown the record the parent has now: nothing is held for it.
        st, conv = self.converge(self.make(ps, reviews=self.reviewed(ps, {'13292.14': {'13292.13': now}})), '--review-all')
        self.assertEqual(st['review_again'], [])
        self.assertIn('13292.14', {r['kialo_claim_id'] for r in self.release['items']})
        self.assertIn('to review again (D161): 0', self.report)
        # It was shown another record of the parent: held, listed and counted.
        before = '0' * 64
        st, conv = self.converge(self.make(ps, reviews=self.reviewed(ps, {'13292.14': {'13292.13': before}})), '--review-all')
        self.assertEqual(st['review_again'], [{'claim': '13292.14', 'parents': [{'parent': '13292.13', 'shown': before, 'now': now,
                                                                                  'settled': True}]}])
        self.assertIn(converge.REVIEW_AGAIN, self.release['held_back']['13292.14'])
        self.assertEqual(converge.REVIEW_AGAIN, 'D161: reviewed against a parent record that has since changed; review again')
        self.assertIn('to review again (D161): 1', self.report)
        self.assertIn('  13292.14: 13292.13 shown 000000000000, now %s' % now[:12], self.report)
        # The digest is of the record converged.json holds, which parents.py shows the child's review.
        held = {r['kialo_claim_id']: r for r in read(os.path.join(self.out, 'converged.json'))['items']}
        self.assertEqual(converge.record_digest(held['13292.13']), now)

    def test_a_parent_shown_not_settled_that_is_settled_now(self):
        ps = fresh_passes()
        # 13292.33's main link is to 13292.7, which this convergence settles: a review shown it "held" is reviewed again.
        st, _ = self.converge(self.make(ps, reviews=self.reviewed(ps, {'13292.33': {'13292.7': 'held'}})), '--review-all')
        self.assertEqual([x['claim'] for x in st['review_again']], ['13292.33'])
        self.assertIn(converge.REVIEW_AGAIN, self.release['held_back']['13292.33'])
        # 13292.7 not settled (its review asked for a person): the review shown it "held" stands, and the child is held only
        # by the release's closure, for its target.
        reviews = self.reviewed(ps, {'13292.33': {'13292.7': 'held'}})
        for r in reviews:
            if r['item'] == '13292.7':
                r['needs_human'] = True
        st, _ = self.converge(self.make(ps, reviews=reviews), '--review-all')
        self.assertEqual(st['review_again'], [])
        self.assertEqual(self.release['held_back']['13292.33'], ['its target 13292.7' + converge.CLOSURE_HELD])
        self.assertTrue(converge.settled_by(self.release['held_back']['13292.33']))
        self.assertFalse(converge.settled_by(self.release['held_back']['13292.7']))


    def test_a_parent_reviewed_earlier_in_the_same_session(self):
        # D161 as amended (the owner, 13 December): the last round reviews every claim left in one session, in the tree's
        # order; a child shown its parent "held", reviewed after the parent's review in that session (or shown the review's
        # reading of it), stands; a parent after it in the session does not count; a claim in two sessions is refused.
        ps = fresh_passes()
        sess = os.path.join(self.tmp, 'sessions.json')
        run = self.make(ps, reviews=self.reviewed(ps, {'13292.33': {'13292.7': 'held'}}))
        for sessions, again in (([{'claims': ['13292.7', '13292.33']}], []), ([{'claims': ['13292.33', '13292.7']}], ['13292.33']),
                                ([{'claims': ['13292.33'], 'shown': ['13292.7']}], [])):
            dump({'format': 'wag-session-parents/1', 'sessions': sessions}, sess)
            st, _ = self.converge(run, '--review-all', '--session-parents', sess)
            self.assertEqual([x['claim'] for x in st['review_again']], again, sessions)
        self.assertIn('13292.33', {r['kialo_claim_id'] for r in self.release['items']})
        # D166: the developer checked the child against the parent's settled record after the round, with the reason.
        dump({'format': 'wag-session-parents/1', 'sessions': [{'claims': ['13292.33', '13292.7'], 'checked': [
            {'claim': '13292.33', 'parent': '13292.7', 'why': 'its target is a part the settled record has'}]}]}, sess)
        st, _ = self.converge(run, '--review-all', '--session-parents', sess)
        self.assertEqual(st['review_again'], [])
        dump({'format': 'wag-session-parents/1', 'sessions': [{'claims': ['13292.33'], 'checked': [{'claim': '13292.33'}]}]}, sess)
        self.assertIn('names its claim, its parent and why', self.refused(run, '--review-all', '--session-parents', sess))
        dump({'format': 'wag-session-parents/1', 'sessions': [{'claims': ['13292.33']}, {'claims': ['13292.33']}]}, sess)
        self.assertIn('is in two sessions', self.refused(run, '--review-all', '--session-parents', sess))


class BaseRelease(Case):
    """A run on some claims of a discussion, against an earlier release of it (--base-release; 14258's 22 held claims,
    re-coded in wave 2): the release's records are fixed targets of D144 and records of the assembled discussion that
    validate.py checks; they are never voted on, reviewed or released again; a run claim the release released is
    refused; the outputs name the release and how many targets resolved into it."""
    FIXED = ('13292.1', '13292.7', '13292.13')         # the thesis, and two of its children
    OWN = ('13292.33', '13292.14')                     # children of 13292.7 and of 13292.13

    def base_release(self, claims=FIXED):
        """An earlier convergence's released.json and release.json, releasing CLAIMS' records (in items.json's order)."""
        d = os.path.join(self.tmp, 'base-%d' % len(os.listdir(self.tmp)))
        os.makedirs(d)
        recs = [copy.deepcopy(FRESH[c]) for c in BASE if c in claims]
        dump(dict(HEAD, annotator='released', items=recs), os.path.join(d, 'released.json'))
        dump({'format': 'wag-release/1', 'run': os.path.join(self.tmp, 'wave-1-run'), 'drafter': 'drafter', 'diagnostic': [],
              'tier': 'formal', 'items': [dict(r, status={'record': 'drafter'}) for r in recs], 'held_back': {}},
             os.path.join(d, 'release.json'))
        return d

    def run_of(self, claims):
        """A run whose passes coded CLAIMS alone (`wag-llm annotate --only`), each claim reviewed, the drafter's record taken."""
        ps = {n: collections.OrderedDict((c, recs[c]) for c in recs if c in claims) for n, recs in fresh_passes().items()}
        rv = [{'item': c, 'reviewer': 'r', 'letters': {'A': 'drafter'}, 'fields': whole(c, 'drafter', 'A')} for c in claims]
        return self.make(ps, reviews=rv, items=claims)

    def test_a_run_of_two_claims_resolves_its_targets_in_the_base_release(self):
        base = self.base_release()
        run = self.run_of(self.OWN)
        # Without the base release the two records' targets have no converged record: both are held for review.
        st, _ = self.converge(run, '--review-all')
        self.assertEqual(sorted(t['claim'] for t in st['targets_for_review']), sorted(self.OWN))
        self.assertEqual(self.release['items'], [])
        st, conv = self.converge(run, '--review-all', '--base-release', base)
        self.assertEqual(st['targets_for_review'], [])
        self.assertEqual(sorted(conv), sorted(self.OWN))
        self.assertEqual(conv['13292.33']['target']['actual']['instance'], '13292.7#1')
        self.assertEqual(conv['13292.14']['target']['actual']['instance'], '13292.13#1')
        # Released: the run's records, and nothing of the base release again.
        self.assertEqual(sorted(r['kialo_claim_id'] for r in self.release['items']), sorted(self.OWN))
        self.assertEqual(sorted(r['kialo_claim_id'] for r in self.released['items']), sorted(self.OWN))
        self.assertEqual(self.release['held_back'], {})
        named = {'dir': os.path.abspath(base), 'released.json': sha(os.path.join(base, 'released.json')),
                 'release.json': sha(os.path.join(base, 'release.json')), 'records': 3, 'targets_resolved_into_it': 2}
        self.assertEqual(st['base_release'], named)
        self.assertEqual(self.release['base_release'], named)
        self.assertIn('base release %s (released.json sha256 %s, release.json sha256 %s): 3 records, fixed; 2 targets of the run\'s '
                      'records resolved into it (D144)' % (named['dir'], named['released.json'][:12], named['release.json'][:12]), self.report)
        self.assertEqual(sorted(st['claims']), sorted(self.OWN))      # the base's records are not voted on or reviewed
        # The base release's files are as they were.
        self.assertEqual(sha(os.path.join(base, 'released.json')), named['released.json'])

    def test_a_run_claim_the_base_release_released_is_refused(self):
        base = self.base_release()
        run = self.run_of(('13292.7', '13292.33'))
        why = self.refused(run, '--base-release', base)
        self.assertIn('releases 13292.7, a claim of this run', why)
        # A base release that is not one release's pair of files, or a diagnostic one, is refused too.
        bad = self.base_release()
        rel = read(os.path.join(bad, 'release.json'))
        dump(dict(rel, items=rel['items'][:2]), os.path.join(bad, 'release.json'))
        self.assertIn('not one release', self.refused(self.run_of(self.OWN), '--base-release', bad))
        dump(dict(rel, tier='diagnostic', diagnostic=['a diagnostic run'], items=[]), os.path.join(bad, 'release.json'))
        self.assertIn('diagnostic', self.refused(self.run_of(self.OWN), '--base-release', bad))

    def with_dataset(self, run, dataset='kialo-13292-batch2'):
        """The run, its run.json naming its dataset (as wag-llm writes it; the other cases' name none)."""
        p = os.path.join(run, 'run.json')
        rj = read(p)
        rj['settings']['dataset'] = dataset
        dump(rj, p)
        return run

    def test_the_base_release_is_of_this_runs_dataset(self):
        # The code review of 24 December 2026, CODE-10: the base release's run.json, where its run's folder is here, says
        # which dataset the release was converged from. Before, one that could not be read was read as a run of no
        # dataset, and a release of another dataset's run was taken.
        base = self.base_release()
        run = self.with_dataset(self.run_of(self.OWN))
        wave1 = os.path.join(self.tmp, 'wave-1-run')                 # the run base_release() names
        # Its run's folder is not here (a release copied from another machine): nothing says its dataset; taken.
        st, _ = self.converge(run, '--review-all', '--base-release', base)
        self.assertEqual(st['base_release']['records'], 3)
        os.makedirs(wave1)
        rj = os.path.join(wave1, 'run.json')
        dump({'settings': {'dataset': 'kialo-13292-batch2'}}, rj)     # this run's dataset: taken
        st, _ = self.converge(run, '--review-all', '--base-release', base)
        self.assertEqual(st['base_release']['records'], 3)
        dump({'settings': {'dataset': 'kialo-14258'}}, rj)
        self.assertIn("--base-release %s: it was converged from a run of the dataset kialo-14258, not this run's "
                      "kialo-13292-batch2" % base, self.refused(run, '--review-all', '--base-release', base))
        for broken, why in (('{"settings": {"dataset": "kialo-14258"', 'cannot be read (Expecting'),
                            (b'{"settings": "\xff"}', 'cannot be read ('),
                            ('[{"dataset": "kialo-14258"}]', "is not a run's settings"),
                            ('{"settings": "kialo-14258"}', "is not a run's settings")):
            with self.subTest(broken):
                with open(rj, 'wb') as fh:
                    fh.write(broken if isinstance(broken, bytes) else broken.encode('utf-8'))
                self.assertIn("--base-release %s: its run's run.json %s %s" % (base, rj, why),
                              self.refused(run, '--review-all', '--base-release', base))
        os.remove(rj)
        os.makedirs(rj)                                              # there, and no file
        self.assertIn("its run's run.json %s cannot be read (Is a directory)" % rj,
                      self.refused(run, '--review-all', '--base-release', base))

    def test_a_sample_is_scored_on_the_runs_own_claims(self):
        base = self.base_release()
        sample = {'chosen': list(self.OWN) + ['13292.9'], 'stratum_of_chosen': {c: 's' for c in list(self.OWN) + ['13292.9']},
                  'inclusion_probability': {'s': 0.5}}
        ds = copy_dataset(self.tmp, sample_json=sample)
        ps = {n: collections.OrderedDict((c, recs[c]) for c in recs if c in self.OWN) for n, recs in fresh_passes().items()}
        rv = [{'item': c, 'reviewer': 'r', 'letters': {'A': 'drafter'}, 'fields': whole(c, 'drafter', 'A')} for c in self.OWN]
        run = self.make(ps, reviews=rv, items=self.OWN, dataset_dir=ds)
        st, _ = self.converge(run, '--review-all', '--base-release', base, '--gold', os.path.join(B2, 'gold.json'))
        self.assertEqual(st['scoring']['assigned']['claims'], 2)
        self.assertIn("of them, the run's own claims (--base-release)", st['scoring']['assigned']['from'])


class Assignment(Case):
    """F09 (the third party's review of the test design, 23 December 2026): the run's assignment and its passes name
    each claim once, and only claims of the items file. An assignment of none was read as every claim, a claim the
    items file does not hold was dropped unseen, and a pass's second record of a claim took the first one's place."""

    def run_with(self, items):
        """A run of the passes, whose run.json assigns items (left out where None)."""
        run = self.make(passes(), reviews=[])
        path = os.path.join(run, 'run.json')
        doc = read(path)
        if items is None:
            doc['settings'].pop('items', None)
        else:
            doc['settings']['items'] = items
        dump(doc, path)
        return run

    def test_an_assignment_of_none_is_refused(self):
        self.assertIn('run.json assigns no claims (items: [])', self.refused(self.run_with([])))

    def test_an_assignment_left_out_is_every_claim_of_the_items(self):
        _, every = self.converge(self.run_with(None))
        _, listed = self.converge(self.run_with(list(BASE)))
        self.assertEqual(set(every), set(BASE))
        self.assertEqual(every, listed)

    def test_a_claim_the_items_do_not_hold_or_assigned_twice_is_refused(self):
        self.assertIn('run.json assigns 13292.999, which ', self.refused(self.run_with(list(BASE) + ['13292.999'])))
        self.assertIn('run.json assigns 13292.13 twice', self.refused(self.run_with(list(BASE) + ['13292.13'])))
        self.assertIn("run.json's items are not a list of claim ids", self.refused(self.run_with('13292.13')))

    def test_a_pass_with_two_records_of_a_claim_is_refused(self):
        run = self.make(passes(), reviews=[])
        path = os.path.join(run, 'annotations', 'b1.json')
        doc = read(path)
        doc['items'].append(copy.deepcopy(doc['items'][1]))
        dump(doc, path)
        self.assertIn('gives %s twice: a pass has one record of a claim' % doc['items'][1]['kialo_claim_id'],
                      self.refused(run))

    def test_an_items_file_with_a_claim_twice_is_refused(self):
        items = read(os.path.join(B2, 'items.json'))
        items['items'].append(copy.deepcopy(items['items'][2]))
        ds = copy_dataset(self.tmp, items_json=items)
        run = self.make(passes(), reviews=[], dataset_dir=ds)
        self.assertIn('gives %s twice: a claim is one item' % items['items'][2]['kialo_claim_id'], self.refused(run))

class ProxyDeclarationScope(unittest.TestCase):
    """A proxy's declaration agrees to its votes only for the datasets it names (or every dataset when it names none),
    and a proxy declaration without allows is checked as any other is (the third-party review of 21 December 2026,
    O1). Synthetic declarations and votes, of no discussion."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.votes = os.path.join(self.tmp.name, 'votes.json')
        dump({'format': 'wag-proxy-votes/1', 'dataset': 'B', 'proxy': {'provider': 'gemini', 'model': 'a-model'},
              'agreed_by': 'the owner', 'blind': True, 'votes': [{'claim': 'B.1', 'choice': 'A', 'reason': 'why'}]},
             self.votes)
        self.decl = {'id': 'dev-x', 'rule': 'K34', 'text': 'a proxy', 'declared': '2026-12-21', 'by': 'the owner',
                     'proxy': {'provider': 'gemini', 'votes_sha256': sha(self.votes)}, 'datasets': ['B']}

    def declared(self, *devs):
        path = os.path.join(self.tmp.name, 'deviations.json')
        dump({'format': 'wag-declared-deviations/1', 'deviations': list(devs)}, path)
        return converge.read_deviations(path)

    def test_a_declaration_agrees_for_its_own_datasets_or_for_all(self):
        for scope in (['B'], ['A', 'B'], None):
            with self.subTest(scope=scope):
                d = copy.deepcopy(self.decl)
                if scope is None:
                    del d['datasets']
                else:
                    d['datasets'] = scope
                got = converge.read_proxy_votes(self.votes, self.declared(d), 'B')
                self.assertEqual((got['deviation'], set(got['votes'])), ('dev-x', {'B.1'}))

    def test_a_declaration_for_another_dataset_does_not_agree(self):
        for scope, run in ((['A'], 'B'), (['B'], None)):
            with self.subTest(scope=scope, run=run):
                with self.assertRaisesRegex(SystemExit, 'no declaration in --deviations agrees to this proxy'):
                    converge.read_proxy_votes(self.votes, self.declared(dict(self.decl, datasets=scope)), run)

    def test_the_declaration_for_the_runs_dataset_is_the_one_named(self):
        got = converge.read_proxy_votes(self.votes, self.declared(dict(self.decl, id='dev-a', datasets=['A']),
                                                                  dict(self.decl, id='dev-b')), 'B')
        self.assertEqual(got['deviation'], 'dev-b')

    def test_a_proxy_declaration_without_allows_is_still_checked(self):
        for key, value, why in (('datasets', 'B', 'names its datasets'), ('datasets', [], 'names its datasets'),
                                ('unreviewed', [{'claim': 'B.1', 'why': ' '}], 'names claims with no review'),
                                ('panel', {'min': 0, 'datasets': ['B']}, "narrows K34's panel"),
                                ('panel', {'min': True, 'datasets': ['B']}, "narrows K34's panel")):
            for allows in (None, []):
                with self.subTest(key=key, value=value, allows=allows):
                    d = dict(self.decl, **{key: value})
                    if allows is not None:
                        d['allows'] = allows
                    with self.assertRaisesRegex(SystemExit, why):
                        self.declared(d)

    def test_a_proxy_declaration_without_allows_keeps_its_other_parts(self):
        declared = self.declared(dict(self.decl, unreviewed=[{'claim': 'B.1', 'why': 'no review'}],
                                      panel={'min': 2, 'datasets': ['B']}))
        self.assertEqual(declared['deviations'][0]['allows'], [])
        self.assertEqual(converge.unreviewed_declared(declared, 'B'), {'B.1': ('dev-x', 'no review')})
        self.assertEqual(converge.read_proxy_votes(self.votes, declared, 'B')['deviation'], 'dev-x')


if __name__ == '__main__':
    unittest.main()
