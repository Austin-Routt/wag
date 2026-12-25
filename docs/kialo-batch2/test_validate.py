"""Planted-defect tests of validate.py's rules: R8 to R11 (decisions D075 and
D089; proposal D004-D075), the identity contract's R12 to R17 with the
format-2 forms of R4, R9 and R10 (decision D092, D039;
docs/annotation-records.md), R20 (D096) and R21 (a gold's English), since
round 3 of change 6's D047 review R24 (a rule family conclusion is one case's)
and R25 (popular opinion's reason has its parent), and since change 6 (a)
after that round R26 (a backing or an amendment takes no generic step over its
own argument, D138), reported, or refused with --d138-steps.

    python3 -I test_validate.py

Each test writes a copy of gold.json with one defect planted (and, where the
test needs one, a copy of case.json, the gold's pin following it), runs
validate.py on it, and checks that the rule reports it and nothing else
does; the gold itself must pass, and so must the format-1 gold kept beside it.
"""
import ast
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

DOC = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(DOC, 'gold.json'), encoding='utf-8') as fh:
    GOLD = json.load(fh)
with open(os.path.join(DOC, 'gold-format1.json'), encoding='utf-8') as fh:
    GOLD1 = json.load(fh)
with open(os.path.join(DOC, 'case.json'), encoding='utf-8') as fh:
    CASE = json.load(fh)
with open(os.path.join(DOC, 'items.json'), encoding='utf-8') as fh:
    ITEMS = json.load(fh)
ERROR = re.compile(r'(\d+\.\d+|case\.json|inputs|items\.json): ')
# The walton.yml the format-1 gold was made with (WAG 96c3c5a), and the copy
# of it that validate.py reads for a format-1 file (format1/walton.yml; D092:
# checked as it was made; proposal D008-D074).
WALTON_OF_FORMAT1 = 'bb1edbcc69536bad04dc33ce8e8c3578d3a610e9abb6fadf1ea42d67d1badf42'
with open(os.path.join(DOC, 'format1', 'walton.yml'), 'rb') as fh:
    WALTON_FORMAT1_COPY = hashlib.sha256(fh.read()).hexdigest()
# The game's NASCQ files the format-1 gold was made with (WAG 96c3c5a), which
# validate.py reads for a format-1 file from the frozen data of 2026-10-15 to
# step C5.1's switch (step C5.2 asks questions where they asked none).
REPO = os.path.normpath(os.path.join(DOC, '..', '..'))
NASCQ_OF_FORMAT1 = {'schemes.json': '8616f56cde01fbb4372adb745410f7766cfda756889a4ce422d5979a8cb398b5',
                    'critical_questions.json': 'cbc86ff8be867a5ae21376da4403e566306e9c294e0fb1255ecb133720ab5227',
                    'edges.json': '6f367c9e1efbc3ed16da385f206e4867af5ae4b4e51d1cd5de5c2f23a1c416c8'}


with open(os.path.join(DOC, 'testdata', 'better-means-draft4.json'), encoding='utf-8') as fh:
    _BM = {i['kialo_claim_id']: i for i in json.load(fh)['items']}
# The gold with 13292.104 and 13292.208 as draft 4 coded them: draft 5 recoded 13292.104 as a proposal of another
# course, which left the gold no better_means answer, so the tests of better_means (R8, R9, R11, R14, R15) plant
# draft 4's back (testdata/better-means-draft4.json).
GOLD_BM = copy.deepcopy(GOLD)
GOLD_BM['items'] = [copy.deepcopy(_BM.get(i['kialo_claim_id'], i)) for i in GOLD_BM['items']]

with open(os.path.join(DOC, 'lexicon.json'), encoding='utf-8') as fh:
    LEX = json.load(fh)
with open(os.path.join(REPO, 'docs', 'scheme-registry', 'walton-clean', 'walton.yml'), encoding='utf-8') as fh:
    import yaml
    LANG = yaml.safe_load(fh)['language']


def template_english(f):
    """walton.yml's English for a formula that is one predicate over lexicon atoms, or None (validate.py's R21)."""
    m = re.fullmatch(r'([a-z_][a-z0-9_]*)\(([^()]*)\)', f)
    if not m:
        return None
    atoms = m.group(2).split(',')
    tmpl = LANG.get(f'{m.group(1)}/{len(atoms)}')
    if not isinstance(tmpl, str) or any(a not in LEX for a in atoms):
        return None
    args = ["'" + LEX[a] + "'" for a in atoms]
    seq = iter(args)
    try:
        return re.sub(r'%(?:\[(\d+)\])?s', lambda x: args[int(x.group(1)) - 1] if x.group(1) else next(seq), tmpl)
    except (IndexError, StopIteration):
        return None


def render_english(g):
    """A copy of a format-2 gold whose every formula R21 reads has the English it asks for, so that a defect
    planted in a formula is the only one validate.py reports (the English tests plant theirs and keep it)."""
    if not isinstance(g, dict) or g.get('format') != 'wag-annotation/2' or not isinstance(g.get('items'), list):
        return g
    g = copy.deepcopy(g)
    for it in g['items']:
        for ins in (it.get('instances') if isinstance(it, dict) and isinstance(it.get('instances'), list) else []):
            if not isinstance(ins, dict):
                continue
            slots = list(ins.get('premises') if isinstance(ins.get('premises'), list) else []) + [ins.get('conclusion')]
            for pm in slots:
                # English that is not text is left as planted (R16's tests).
                if isinstance(pm, dict) and isinstance(pm.get('formula'), str) and isinstance(pm.get('en'), str):
                    want = template_english(re.sub(r'\s+', '', pm['formula']))
                    if want is not None:
                        pm['en'] = want
    return g


def run(gold, case=None, pin=True, items=None, english=True, python=sys.executable, args=()):
    """validate.py's exit status, its error lines and its whole output. With
    a case, it is written beside the gold and named with --case, and the
    gold's pin follows it unless pin is false; so with items (--items). Its
    formulas get walton.yml's English first (render_english) unless english
    is false. python is the interpreter it runs under (case SC21); args are
    more of validate.py's arguments (--d138-steps)."""
    if english:
        gold = render_english(gold)
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, 'gold.json')
        cmd = [python, '-I', '-B', os.path.join(DOC, 'validate.py'), path, *args]
        for name, value, flag in (('case.json', case, '--case'), ('items.json', items, '--items')):
            if value is None:
                continue
            cpath = os.path.join(d, name)
            # bytes are written as given (cases SC15 and SC16: JSON as Go reads it, and not UTF-8)
            raw = value if isinstance(value, bytes) else json.dumps(value, ensure_ascii=False, indent=1).encode('utf-8')
            with open(cpath, 'wb') as fh:
                fh.write(raw)
            if pin and 'inputs' in gold:
                gold = dict(gold, inputs=dict(gold['inputs'], **{name: hashlib.sha256(raw).hexdigest()}))
            cmd += [flag, cpath]
        with open(path, 'w', encoding='utf-8') as fh:
            json.dump(gold, fh, ensure_ascii=False)
        r = subprocess.run(cmd, capture_output=True, text=True)
    errors = [line for line in r.stdout.splitlines() if ERROR.match(line)]
    return r.returncode, errors, r.stdout + r.stderr


def item(g, cid):
    return next(i for i in g['items'] if i['kialo_claim_id'] == cid)


def primary(it):
    return next(x for x in it['instances'] if x.get('primary'))


def inst(g, iid):
    return next(x for i in g['items'] for x in i['instances'] if x.get('id') == iid)


def follow(g, old, new, cid='13292.208'):
    """The claim that targets 13292.104#1's premise follows a rename in that instance (in GOLD_BM: draft 4's
    13292.104 and 13292.208; 13292.123, which these tests used until draft 4, had no claim targeting it)."""
    t = item(g, cid)['target']['actual']
    t['formula'] = re.sub(r'\b' + re.escape(old) + r'\b', new, t['formula'])


def rename(it, ins, old, new, records=True):
    """Replace an atom in an instance's bindings and formulas (and in the
    claim's challenge records that name the instance's formulas), keeping
    the instance walton.yml's."""
    def sub(f):
        return re.sub(r'(?<![A-Za-z0-9_])' + re.escape(old) + r'(?![A-Za-z0-9_])', new, f)
    # A fragment's null conclusion is no formula: a record with no formula is not the instance's.
    mine = ({p['formula'] for p in ins['premises']} | {ins['conclusion']['formula']}) - {None}
    ins['bindings'] = {k: (new if v == old else v) for k, v in ins['bindings'].items()}
    for p in ins['premises']:
        p['formula'] = sub(p['formula'])
    if ins['conclusion']['formula'] is not None:  # a fragment's unstated conclusion stays null
        ins['conclusion']['formula'] = sub(ins['conclusion']['formula'])
    for c in it['challenges'] if records else []:
        # A format-2 record names its instance: only the renamed one's follow.
        if c.get('formula') in mine and c.get('instance', ins.get('id')) == ins.get('id'):
            c['formula'] = sub(c['formula'])


def renumber(g, old, new):
    """Give an instance another id, and every record that names it."""
    for it in g['items']:
        for x in it['instances']:
            if x['id'] == old:
                x['id'] = new
        for c in it['challenges']:
            if c.get('instance') == old:
                c['instance'] = new
        t = it['target']
        for o in [t.get('actual') or {}] + (t.get('other_kialo_parents') or []):
            if o.get('instance') == old:
                o['instance'] = new


def as_annotator(g, name='model-x'):
    """The gold as an annotator's record: no adjudication, no accepted
    readings (a gold's field, D115), no retired ids (the gold's history: draft 5 retired 13292.104#1, and an
    annotator's first pass numbers its own primary #1), and each claim's primary instance first, as <claim>#1, as an annotator numbers it (R12); a
    gold keeps the ids its history gave them (a recoded claim's bridge is #2
    or #4), so the primary and #1 swap ids, and every record that names them
    follows."""
    g['annotator'] = name
    for it in g['items']:
        it.pop('adjudication', None)
        it['target'].pop('accepted', None)  # a gold's field (D115)
        it.pop('retired', None)  # the gold's history, not an annotator's
        first = it['kialo_claim_id'] + '#1'
        pid = next(x['id'] for x in it['instances'] if x['primary'])
        if pid != first:
            tmp = it['kialo_claim_id'] + '#0'
            renumber(g, pid, tmp)
            renumber(g, first, pid)
            renumber(g, tmp, first)
        it['instances'].sort(key=lambda x: not x['primary'])
    return g


def next_id(it):
    used = [int(x['id'].split('#')[1]) for x in it['instances']] + [int(x.split('#')[1]) for x in it.get('retired', [])]
    return f"{it['kialo_claim_id']}#{max(used) + 1}"


def environmental(g):
    """The environmental argument for the tax, whole: the discussion's instance at the thesis since D096
    (13292.1#2), 13292.108's primary instance before."""
    for x in item(g, '13292.1')['instances']:
        if x.get('by') == 'the discussion':
            return x
    return primary(item(g, '13292.108'))


def plant_discussion(g, at='13292.1', retarget='13292.13'):
    """The environmental argument as the discussion's (D096; annotation-records.md §13): an instance of
    the claim `at`, marked by the discussion, its circumstances cited to 13292.108, the rest supplied,
    and 13292.13's attack on its efficacy premise retargeted at it (unless retarget is None). The gold
    recoded for D096 has it at the thesis already (13292.1#2): then it is that one, and only the
    retarget is done. Returns the instance."""
    it = item(g, at)
    have = [x for x in it['instances'] if x.get('by') == 'the discussion']
    if have:
        ins = have[0]
    else:
        ins = copy.deepcopy(environmental(g))
        ins.pop('label', None)
        ins['id'], ins['primary'], ins['by'] = next_id(it), False, 'the discussion'
        ins['scheme']['fit'] = 'reconstructed'
        for pm in ins['premises']:
            if pm['status'] == 'explicit':
                pm['status'], pm['cite'] = 'inferred', '13292.108'
        it['instances'].append(ins)
    if retarget:
        t = item(g, retarget)['target']['actual']
        f = next(pm['formula'] for pm in ins['premises'] if pm['formula'].startswith('would_bring_about('))
        t.update(claim=at, instance=ins['id'], part='premise', formula=f)
    return ins


def plant_two_person(g, goal):
    """Plant in 13292.108 a secondary instance of two-person practical
    reasoning (governments, who intend to realize the goal, told by
    nutrition science that the tax is the way), and retarget 13292.104, a
    better means, at its better-means exception, 23/CQ2 (D093(b))."""
    it = item(g, '13292.108')
    iid = next_id(it)
    A, B, X, Y = 'governments', 'nutrition_science', goal, 'tax_meat'
    p = lambda role, f: {'role': role, 'formula': f, 'en': f, 'status': 'supplied'}
    it['instances'].append({
        'id': iid, 'primary': False,
        'scheme': {'walton_id': 'two_person_practical', 'compendium': '23', 'wag_id': None, 'fit': 'reconstructed',
                   'confidence': 0.4, 'alternatives': []},
        'bindings': {'A': A, 'B': B, 'X': X, 'Y': Y},
        'premises': [p('premise', f'tells_intend({A},{X},{B})'), p('premise', f'situation_necessity({B},{Y},{X},{A})'),
                     p('assumption', f'possible_bring_about({A},{Y})'),
                     p('exception', f'realize_more_effectively({A},{X},{Y})'), p('exception', f'incompatible_goal({A},{X})'),
                     p('exception', f'bad_outweighs({Y},{X})')],
        'conclusion': {'formula': f'should_do({A},{Y})', 'en': f'should_do({A},{Y})'},
    })
    ans = item(g, '13292.104')
    ans['target']['actual'] = {'claim': '13292.108', 'instance': iid, 'part': 'exception',
                               'formula': f'realize_more_effectively({A},{X},{Y})'}
    ans['role']['cq'] = '23 CQ2'
    return g


def plant_bridge(g, goal):
    """Plant in 13292.108 a secondary instance of the bridge from continuing
    (governments ought to continue trying to realize the goal, and the tax
    would continue the effort), and retarget 13292.104, a better means, at its
    borrowed better-means exception: an undercutter, with no cq, since no
    question of the book or the game targets it (guidelines §3.1, OC6)."""
    it = item(g, '13292.108')
    iid = next_id(it)
    P_, G, A = 'governments', goal, 'tax_meat'
    p = lambda role, f: {'role': role, 'formula': f, 'en': f, 'status': 'supplied'}
    it['instances'].append({
        'id': iid, 'primary': False,
        'scheme': {'walton_id': 'bridge_from_continuing', 'compendium': None, 'wag_id': None, 'fit': 'reconstructed',
                   'confidence': 0.4, 'alternatives': []},
        'bindings': {'P': P_, 'G': G, 'A': A},
        'premises': [p('premise', f'ought_to_continue({P_},{G})'), p('premise', f'continues_trying({A},{G})'),
                     p('premise', f'deliberating_agent({P_},{A})'), p('assumption', f'possible_bring_about({P_},{A})'),
                     p('exception', f'realize_more_effectively({P_},{G},{A})'), p('exception', f'bad_outweighs({A},{G})')],
        'conclusion': {'formula': f'should_be_performed({A})', 'en': f'should_be_performed({A})'},
    })
    ans = item(g, '13292.104')
    ans['target']['actual'] = {'claim': '13292.108', 'instance': iid, 'part': 'exception',
                               'formula': f'realize_more_effectively({P_},{G},{A})'}
    ans['role']['kind'], ans['role']['cq'] = 'undercutter', None
    return g


def conclusion_target(g, claim, iid=None):
    """A format-2 target at an instance's conclusion (the claim's primary
    instance unless another is named)."""
    ins = inst(g, iid) if iid else primary(item(g, claim))
    return {'claim': claim, 'instance': ins['id'], 'part': 'conclusion', 'formula': ins['conclusion']['formula']}


class EditChain(unittest.TestCase):
    """R2's question table reads links.json through the cleaning's edits of each scheme (edited). D014 swapped
    from_example's premise and conclusion, so its old conclusion has_properties(A,P1,P2) is its new premise:
    the chain of edits stops at a formula the scheme now has (the review of proposal D014-D054, E1)."""

    def table(self):
        here = os.path.dirname(os.path.abspath(__file__))
        src = open(os.path.join(here, 'validate.py'), encoding='utf-8').read()
        cut = src.index('# The questions the game asks of the scheme that plays each walton.yml scheme,')
        argv = sys.argv
        try:
            sys.argv = [os.path.join(here, 'validate.py')]
            g = {'__file__': os.path.join(here, 'validate.py'), '__name__': 'validate_tables'}
            exec(compile(src[:cut], 'validate.py', 'exec'), g)
        finally:
            sys.argv = argv
        return g

    def test_from_example_s_questions_are_at_its_own_formulas(self):
        g = self.table()
        t = g['cq_pred']['from_example']
        self.assertEqual(t['has_properties'], {('comp', '6.1 CQ1', 'premise')})
        self.assertNotIn('usually_properties', t)
        self.assertEqual(g['edited']('from_example', 'both_properties(A,P1,P2)'), 'has_properties(A,P1,P2)')
        self.assertEqual(g['edited']('from_example', 'has_properties(A,P1,P2)'), 'has_properties(A,P1,P2)')

    def test_falsification_s_assumption_reads_as_verification_s(self):
        t = self.table()['cq_pred']['evidence_hypothesis_falsification']
        self.assertEqual(t['sufficient_correlation'], {('comp', '32.2 CQ3', 'assumption')})


class CatalogueErrata(unittest.TestCase):
    """The catalogue's two defects (D154, with D042), read as validate.py reads walton.yml. division_generic had
    composition_generic's formulas, from the parts to the whole, where division runs from the whole to its parts
    (Woods and Walton 1982, pp. 207-208; the compendium's 10.1). from_model's carry_out_act (A,X) and
    abductive_backward's data_account (A1,D) had a space before the bracket, so parse read each as one atom: an
    annotator who copied either as written named an atom the lexicon lacks (the reviews' P3)."""

    @classmethod
    def setUpClass(cls):
        cls.g = EditChain.table(None)

    def formula(self, scheme, pred):
        """The formula of a walton.yml scheme whose predicate, read without spaces, is pred."""
        g = self.g
        for k in ('premises', 'assumptions', 'exceptions', 'conclusions'):
            for f in g['W'][scheme].get(k) or []:
                if g['nows'](f).lstrip('¬').split('(')[0] == pred:
                    return f
        self.fail(f'{scheme} has no formula of {pred}')

    def test_the_two_templates_parse_as_predicates_with_their_arguments(self):
        g = self.g
        for scheme, pred, binding in (('from_model', 'carry_out_act', {'A': 'gandhi', 'X': 'fasting'}),
                                      ('abductive_backward', 'data_account', {'A1': 'drought', 'D': 'crop_failures'})):
            f = self.formula(scheme, pred)
            with self.subTest(scheme=scheme, formula=f):
                self.assertEqual(g['parse'](f), (False, pred, list(binding)))
                # As an annotator copies the template, its atoms are the values bound to its variables.
                self.assertEqual(g['atoms'](g['subst'](f, binding)), list(binding.values()))

    def test_every_formula_is_read_as_walton_yml_s_language_reads_it(self):
        """Every formula of every scheme is a predicate with a template of its arity, a predicate of no argument,
        or a statement variable: none is read as one atom."""
        g = self.g
        lang = g['WALTON'].get('language') or {}
        bad = []
        for s in g['WALTON']['argument_schemes']:
            for k in ('premises', 'assumptions', 'exceptions', 'conclusions'):
                for f in s.get(k) or []:
                    neg, p, args = g['parse'](f)
                    if p is not None:
                        ok = f'{p}/{len(args)}' in lang
                    else:
                        ok = args[0] in g['NULLARY'] or re.fullmatch(r'[A-Z][A-Za-z0-9_]*', args[0]) is not None
                    if not ok:
                        bad.append(f'{s["id"]}: {f!r}')
        self.assertEqual(bad, [])

    def test_division_runs_from_the_whole_to_its_parts(self):
        """Woods and Walton (1982, p. 208) give division as composition's elementary form reversed: the whole has
        the property, so all its parts have it. Whether it holds turns on the property's divisional heredity
        (p. 207), which the compendium's 10.1 CQ1 asks about: division's own assumption (D042)."""
        g = self.g
        div, comp = g['W']['division_generic'], g['W']['composition_generic']
        lang = g['WALTON'].get('language') or {}

        def n(fs):
            return sorted(g['nows'](f) for f in fs or [])
        roles = ('premises', 'assumptions', 'exceptions', 'conclusions')
        self.assertNotEqual([n(div.get(k)) for k in roles], [n(comp.get(k)) for k in roles])
        self.assertEqual(n(div['premises']), ['has_property(A,P)'])
        self.assertEqual(n(div['conclusions']), ['all_parts_property(A,P)'])
        self.assertEqual(n(div['premises']), n(comp['conclusions']))
        self.assertEqual(n(div['conclusions']), n(comp['premises']))
        self.assertEqual(n(div.get('assumptions')), ['divisionally_hereditary(A,P)'])
        self.assertEqual(g['cq_pred']['division_generic'], {'divisionally_hereditary': {('comp', '10.1 CQ1', 'assumption')}})
        # A premise's English is not a conclusion's: no template of its premises or assumption opens "Therefore".
        for f in div['premises'] + div['assumptions']:
            neg, p, args = g['parse'](f)
            self.assertFalse(lang[f'{p}/{len(args)}'].lstrip().startswith('Therefore'), f)

    def test_every_scheme_has_a_title_of_its_own(self):
        """A title reaches the annotator's system prompt and every menu of schemes (D154's change 4; the workspace's
        CATALOGUE-ERRATA.md, sections 10 and 11): verbal_classification_vagueness had
        definition_to_verbal_classification's title, rule_mental_world an empty one, abduction no meta block, and
        slippery_slope_base_case and slippery_slope_inductive_step one title for both. Compared as a reader tells
        titles apart: blanks collapsed, case and a closing full stop ignored. Go's TestBuiltinSchemesHaveTitlesOfTheirOwn
        reads the annotators' copy, which TestBuiltinIsTheDocsCopy keeps equal to this file."""
        seen, bad = {}, []
        for s in self.g['WALTON']['argument_schemes']:
            title = ' '.join(str((s.get('meta') or {}).get('title') or '').split())
            if not title:
                bad.append(f'{s["id"]}: no title')
                continue
            key = title.lower().rstrip('.')
            if key in seen:
                bad.append(f'{seen[key]} and {s["id"]} share {title!r}')
            seen.setdefault(key, s['id'])
        self.assertEqual(bad, [])


class Rules(unittest.TestCase):
    def fails(self, g, cid, rules, text, case=None, pin=True, items=None):
        """validate.py fails, on cid only, by the rules given, one error
        containing text."""
        code, errors, out = run(g, case, pin, items)
        self.assertEqual(code, 1, out)
        for e in errors:
            self.assertTrue(any(e.startswith(f'{cid}: {r} ') for r in rules), f'unexpected error: {e}\n{out}')
        self.assertTrue(any(text in e for e in errors), out)

    def passes(self, g, case=None, items=None):
        code, errors, out = run(g, case, items=items)
        self.assertEqual((code, errors), (0, []), out)
        return out

    def test_the_gold_passes(self):
        out = self.passes(GOLD)
        self.assertIn('format 2', out)
        # The gold's one unresolved value: 13292.8's relation to 13292.115's premise (D102).
        self.assertIn('UNRESOLVED (1)', out)
        self.assertIn('13292.8: its target formula', out)

    def test_the_guidelines_worked_example_is_a_valid_record(self):
        # The system review of 24 December 2026 (DOC-4): the guidelines' one complete worked record (§4) is in every
        # annotator's prompt, and it had lacked an exception change 5 added (net_benefit, D173) and the templates R21
        # requires. It must pass validate.py in place of the gold's record for its claim, with the gold's
        # adjudication (a gold's field the example does not show).
        with open(os.path.join(DOC, 'guidelines.md'), encoding='utf-8') as fh:
            text = fh.read()
        section = text[text.index('\n## 4. Output'):text.index('\n## 5. ')]
        blocks = re.findall(r'```json\n(.*?)\n```', section, re.S)
        self.assertEqual(len(blocks), 1, 'one worked record in §4')
        example = json.loads(blocks[0])
        g = copy.deepcopy(GOLD)
        items = g['items']
        at = [k for k, it in enumerate(items) if it['kialo_claim_id'] == example['kialo_claim_id']]
        self.assertEqual(len(at), 1, example['kialo_claim_id'])
        example['adjudication'] = items[at[0]].get('adjudication')
        items[at[0]] = example
        self.passes(g)

    # D115 (2026-11-29): the readings a gold accepts beside its target (target.accepted).
    def accepted(self, g):
        return item(g, '13292.141')['target']['accepted']

    def test_d115_the_golds_accepted_reading(self):
        g = copy.deepcopy(GOLD)
        self.assertEqual([r['cq'] for r in self.accepted(g)], ['14 CQ1'])
        self.passes(g)

    def test_d115_an_annotators_record_has_no_accepted_reading(self):
        # Two claims have one since draft 5 (13292.141 and 13292.127): each fails alone.
        for cid, other in (('13292.141', '13292.127'), ('13292.127', '13292.141')):
            with self.subTest(claim=cid):
                g = copy.deepcopy(GOLD)
                g['annotator'] = 'model-x'
                item(g, other)['target'].pop('accepted')
                self.fails(g, cid, ['R16'], "is a gold's field")

    def test_d115_an_accepted_reading_is_not_the_target_itself(self):
        g = copy.deepcopy(GOLD)
        a = item(g, '13292.141')['target']['actual']
        self.accepted(g)[0].update(claim=a['claim'], instance=a['instance'], part=a['part'], formula=a['formula'], cq='28 CQ1')
        self.fails(g, '13292.141', ['R16'], 'is its own target')

    def test_d115_an_accepted_reading_names_the_question_asked_there(self):
        g = copy.deepcopy(GOLD)
        self.accepted(g)[0]['cq'] = '28 CQ1'
        self.fails(g, '13292.141', ['R2'], "answers ['14 CQ1'], not 28 CQ1")
        g = copy.deepcopy(GOLD)
        self.accepted(g)[0]['cq'] = None
        self.fails(g, '13292.141', ['R2'], "answers ['14 CQ1'], not None")

    def test_d115_an_accepted_reading_fits_the_golds_role(self):
        # The reading is read with the gold's own role, its target and question substituted (the review of
        # D115's commit, W2): a cq_answer's reading is at a formula a question is about, and another role's
        # is not, as R2 has it of any record.
        g = copy.deepcopy(GOLD)
        bad = next(p['formula'] for p in item(g, '13292.7')['instances'][0]['premises'] if p['formula'].startswith('bad('))
        self.accepted(g)[0].update(claim='13292.7', instance='13292.7#1', part='premise', formula=bad, cq=None)
        self.fails(g, '13292.141', ['R2'], "has no question, but the gold's role is cq_answer")
        g = copy.deepcopy(GOLD)
        f = next(p['formula'] for p in item(g, '13292.7')['instances'][0]['premises'] if p['formula'].startswith('brings_about('))
        item(g, '13292.2')['target']['accepted'] = [{'claim': '13292.7', 'instance': '13292.7#1', 'part': 'premise',
                                                     'formula': f, 'cq': 'CQ:likelihood', 'why': 'a probe'}]
        self.fails(g, '13292.2', ['R2'], "but the gold's role is premise_backing")

    def test_d115_an_accepted_reading_names_an_instance_and_its_formula(self):
        g = copy.deepcopy(GOLD)
        self.accepted(g)[0]['instance'] = '13292.2#9'
        self.fails(g, '13292.141', ['R13'], 'names the instance 13292.2#9')
        g = copy.deepcopy(GOLD)
        self.accepted(g)[0]['formula'] = 'instance(meat_production,significant_ghg_emissions)'
        self.fails(g, '13292.141', ['R13'], 'which is not a premise of 13292.2#1')
        g = copy.deepcopy(GOLD)
        self.accepted(g)[0]['claim'] = '13292.999'
        self.fails(g, '13292.141', ['R13'], 'which is not a claim of the gold')

    def test_d115_an_accepted_reading_has_its_fields_and_says_why(self):
        g = copy.deepcopy(GOLD)
        del self.accepted(g)[0]['why']
        self.fails(g, '13292.141', ['R16'], 'needs exactly claim, instance, part, formula, cq and why')
        g = copy.deepcopy(GOLD)
        self.accepted(g)[0]['why'] = ' '
        self.fails(g, '13292.141', ['R16'], 'does not say the reading in words')
        g = copy.deepcopy(GOLD)
        self.accepted(g)[0]['instance'] = {'unresolved': 'which?'}
        self.fails(g, '13292.141', ['R16'], 'is unresolved: an accepted reading names its target')
        g = copy.deepcopy(GOLD)
        item(g, '13292.141')['target']['accepted'] = []
        self.fails(g, '13292.141', ['R16'], 'is not a list of the readings the gold accepts')

    def test_the_format1_copy_is_the_walton_it_was_made_with(self):
        self.assertEqual(WALTON_FORMAT1_COPY, WALTON_OF_FORMAT1,
                         'format1/walton.yml is not the walton.yml the format-1 gold was made with')

    def test_the_format1_gold_passes_as_format1(self):
        # The format-1 gold is kept as it was (D039) and checked as it was
        # made (D092): against the copy of the walton.yml it was made with.
        out = self.passes(GOLD1)
        self.assertIn('format 1', out)

    def test_format1_named(self):
        g = copy.deepcopy(GOLD1)
        g['format'] = 'wag-annotation/1'
        code, errors, out = run(g)
        self.assertIn('format 1', out)
        self.assertEqual((code, errors), (0, []), out)

    def test_the_format1_nascq_is_the_one_it_was_made_with(self):
        # A kept version is checked against the game's questions it was made
        # with: the current ones ask CQ:bad_outweighs and CQ:good_outweighs
        # where the format-1 gold names the book's questions (13292.127,
        # 13292.43), so the format-1 gold passing shows which are read.
        for name, want in NASCQ_OF_FORMAT1.items():
            with open(os.path.join(REPO, 'wag', 'data', 'frozen', 'e7141ec8dea379bc', 'nascq', name), 'rb') as fh:
                self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), want, name)

    # R16 (since step C5.2): an instance names the game's scheme for its
    # walton.yml scheme (wag_id), or null when the game plays none.
    def test_r16_wag_id_of_a_scheme_the_game_plays(self):
        for wag in (None, 'AS:bridge_possible_good'):
            g = copy.deepcopy(GOLD)
            inst(g, '13292.9#4')['scheme']['wag_id'] = wag
            self.fails(g, '13292.9', ['R16'], f"13292.9#4 names the game's scheme {wag!r}, but the game plays "
                       'bridge_from_possible_harm as AS:bridge_possible_harm')

    def test_r16_wag_id_of_a_scheme_the_game_does_not_play(self):
        g = copy.deepcopy(GOLD)
        inst(g, '13292.9#2')['scheme']['wag_id'] = 'AS:consequences'
        self.fails(g, '13292.9', ['R16'], 'but the game plays cause_to_effect_modal with none (null)')

    # R2 for a challenge (since step C5.2): where the game asks questions at
    # its formula, it names one of them; elsewhere, one the game asks of the
    # scheme, or none when the game plays no scheme for it.
    def test_r2_challenge_another_question_than_the_game_asks_there(self):
        g = copy.deepcopy(GOLD)
        c = next(c for c in item(g, '13292.1')['challenges'] if c['wag_cq'] == 'CQ:bad_outweighs')
        c['wag_cq'] = 'CQ:side_effect'
        self.fails(g, '13292.1', ['R2'], "names the game's CQ:side_effect, but the game asks ['CQ:bad_outweighs'] there")

    def test_r2_challenge_no_question_where_the_game_asks_one(self):
        g = copy.deepcopy(GOLD)
        c = next(c for c in item(g, '13292.9')['challenges'] if c['wag_cq'] == 'CQ:modal_evidence')
        c['wag_cq'] = None
        self.fails(g, '13292.9', ['R2'], "names no question of the game, but the game asks ['CQ:modal_evidence', "
                   "'CQ:modal_likelihood'] there")

    def test_r2_challenge_at_a_conclusion(self):
        g = copy.deepcopy(GOLD)
        c = next(c for c in item(g, '13292.7')['challenges'] if c['wag_cq'] == 'CQ:opposite_consequences')
        c['wag_cq'] = 'CQ:likelihood'
        self.fails(g, '13292.7', ['R2'], "names the game's CQ:likelihood, but the game asks ['CQ:opposite_consequences'] there")
        c['wag_cq'] = None
        self.fails(g, '13292.7', ['R2'], "names no question of the game, but the game asks ['CQ:opposite_consequences'] there")

    def test_r2_challenge_a_question_the_game_does_not_ask_of_the_scheme(self):
        # The game's analogy asks at formulas of its own (relevant_differences,
        # more_on_point), so at walton.yml's it cannot place the question, but
        # it is one the game asks of the analogy, as the gold's are.
        g = copy.deepcopy(GOLD)
        c = next(c for c in item(g, '13292.61')['challenges'] if c['wag_cq'] == 'CQ:difference')
        c['wag_cq'] = 'CQ:likelihood'
        self.fails(g, '13292.61', ['R2'], "names the game's CQ:likelihood, which the game does not ask of AS:analogy")

    def test_r2_challenge_a_question_the_game_asks_at_another_formula(self):
        # Where the game asks nothing at a challenge's formula, the question
        # it names may not be one the game asks at another formula of the
        # scheme, at its conclusion, or of the whole argument (the
        # independent check of the switch, W-1).
        for cid, iid, formula, cq, where in (
                ('13292.7', '13292.7#1', 'bad(food_less_affordable_for_poor)', 'CQ:likelihood', 'at brings_about(...)'),
                ('13292.9', '13292.9#4', 'matters_to_decision(tax_meat,tax_revenue_reduced)', 'CQ:worth_finding_out_first',
                 'at worth_finding_out_first(...)'),
                ('13292.9', '13292.9#4', '¬should_be_performed(tax_meat)', 'CQ:worth_finding_out_first',
                 'at worth_finding_out_first(...)'),
                ('13292.1', '13292.1#2', 'goal_of_agent(governments,environmental_harm_from_meat_reduced)', 'CQ:other_means',
                 'at realize_more_effectively(...)'),
                ('13292.115', '13292.115#1', 'good(reduced_unhealthy_meat_consumption)', 'CQ:side_effect', 'at its conclusion')):
            g = copy.deepcopy(GOLD)
            item(g, cid)['challenges'].append({'cq': None, 'wag_cq': cq, 'type': 'planted', 'instance': iid, 'formula': formula})
            self.fails(g, cid, ['R2'], f"names the game's {cq}, which the game asks {where}")

    def test_r2_challenge_a_question_of_the_whole_argument(self):
        # Sign's CQ:other_event was the game's question of the whole argument
        # until change 6 (a); since, the game asks it at sign's exception
        # more_reliable(A,B) (D002), and asks no question of the whole
        # argument. A challenge about the whole instance (formula null) that
        # names it passes R2, which reads a challenge at a formula. One at a
        # premise is refused, as a question the game asks at another formula
        # of the scheme is: walton.yml's exception has its arguments too since
        # proposal D186, so R2 matches it to the game's more_reliable(A,B). The
        # sign instance is planted (the gold has none).
        def plant(formula):
            g = copy.deepcopy(GOLD)
            it = item(g, '13292.9')
            iid = next_id(it)
            b = {'A': 'meat_industry_harmed', 'B': 'tax_revenue_reduced'}
            prem = [('premise', 'finding_true(meat_industry_harmed)'), ('premise', 'indicated_true(tax_revenue_reduced,meat_industry_harmed)'),
                    ('assumption', 'strong_correlation(meat_industry_harmed,tax_revenue_reduced)'),
                    ('exception', 'more_reliable(meat_industry_harmed,tax_revenue_reduced)')]
            it['instances'].append({'id': iid, 'primary': False, 'bindings': b,
                                    'scheme': {'walton_id': 'sign', 'compendium': None, 'wag_id': 'AS:sign', 'fit': 'reconstructed',
                                               'confidence': 0.4, 'alternatives': []},
                                    'premises': [{'role': r, 'formula': f, 'en': f, 'status': 'supplied'} for r, f in prem],
                                    'conclusion': {'formula': 'true_in_situation(tax_revenue_reduced)', 'en': 'planted'}})
            it['challenges'].append({'cq': None, 'wag_cq': 'CQ:other_event', 'type': 'other cause', 'instance': iid, 'formula': formula})
            return g
        self.passes(plant(None))
        self.fails(plant('finding_true(meat_industry_harmed)'), '13292.9', ['R2'],
                   "names the game's CQ:other_event, which the game asks at more_reliable(...)")

    def test_r2_challenge_of_an_answer_scheme(self):
        # The game plays the answer schemes but asks them nothing.
        g = copy.deepcopy(GOLD)
        item(g, '13292.127')['challenges'].append({'cq': None, 'wag_cq': 'CQ:bad_outweighs', 'type': 'planted',
                                                   'instance': '13292.127#1',
                                                   'formula': 'bad(starvation_from_reduced_meat_access)'})
        self.fails(g, '13292.127', ['R2'], 'the game asks no question of AS:bad_outweighs_good (wag_cq null)')

    def test_r2_challenge_of_a_scheme_the_game_does_not_play(self):
        g = copy.deepcopy(GOLD)
        f = inst(g, '13292.9#3')['premises'][2]['formula']
        item(g, '13292.9')['challenges'].append({'cq': '28 CQ3', 'wag_cq': 'CQ:likelihood', 'type': 'causal interference',
                                                 'instance': '13292.9#3', 'formula': f})
        self.fails(g, '13292.9', ['R2'], 'but the game plays cause_to_effect_modal with no scheme')

    # R8: a claim at an exception concludes it.
    def test_r8_an_argument_for_another_course(self):
        g = copy.deepcopy(GOLD_BM)
        it = item(g, '13292.104')                 # a better means at an exception (draft 4's; GOLD_BM)
        for x in it['instances']:
            x['primary'] = x['scheme']['walton_id'] == 'positive_consequences'
        self.fails(g, '13292.104', ['R8'], 'concludes should_be_performed(regulate_animal_farming_industry)')

    def test_r8_whatever_the_role(self):
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.127')
        it['role'].update(kind='rebuttal', cq=None)
        it['target']['actual']['formula'] = 'incompatible_goal(governments,environmental_harm_from_meat_reduced)'
        self.fails(g, '13292.127', ['R2', 'R8'], 'R8 an answer at the exception incompatible_goal(')

    def test_r8_a_defence_concludes_the_negation(self):
        # Polarity for at an exception argues that it does not hold, as the
        # replay plays it: the claim concludes the exception's negation.
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.127')
        f = it['target']['actual']['formula']
        for x in it['instances']:
            x['primary'] = False
        it['instances'].insert(0, {
            'id': next_id(it), 'primary': True,
            'scheme': {'walton_id': 'other', 'compendium': None, 'wag_id': None, 'fit': 'reconstructed', 'confidence': 0.5,
                       'alternatives': []},
            'bindings': {},
            'premises': [{'role': 'premise', 'formula': 'brings_about(tax_meat,starvation_from_reduced_meat_access)',
                          'en': '…', 'status': 'explicit'}],
            'conclusion': {'formula': '¬' + f, 'en': '…'}})
        it['role']['polarity'] = 'for'
        self.passes(g)
        it['instances'][0]['conclusion']['formula'] = f
        self.fails(g, '13292.127', ['R8'], 'not ¬' + f)

    def test_r8_spaces_and_the_order_of_instances(self):
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.127')
        it['target']['actual']['formula'] = it['target']['actual']['formula'].replace(',', ', ')
        it['instances'].reverse()
        self.passes(g)

    # R9: a better means is another action, records its comparison and, as
    # the answer, has the answered argument's goal premise.
    def test_r9_the_same_action(self):
        g = copy.deepcopy(GOLD_BM)
        it = item(g, '13292.104')
        ins = primary(it)
        follow(g, ins['bindings']['A2'], ins['bindings']['A'])
        rename(it, ins, ins['bindings']['A2'], ins['bindings']['A'])
        self.fails(g, '13292.104', ['R9'], 'compares tax_meat with itself')

    def test_r9_an_alias_is_the_same_action(self):
        # Two names for one action do not make another course (D063, D091).
        case = copy.deepcopy(CASE)
        next(a for a in case['actions'] if a['id'] == 'tax_meat')['aliases'] = ['tax_damaging_activity']
        g = copy.deepcopy(GOLD_BM)
        it = item(g, '13292.104')
        ins = primary(it)
        follow(g, ins['bindings']['A2'], 'tax_damaging_activity')
        rename(it, ins, ins['bindings']['A2'], 'tax_damaging_activity')
        self.fails(g, '13292.104', ['R9'], 'compares tax_meat with itself (tax_damaging_activity is its alias)', case=case)

    def test_r9_no_comparison(self):
        for value in (None, 'better', 'more_surely'):
            with self.subTest(value=value):
                g = copy.deepcopy(GOLD_BM)
                ins = primary(item(g, '13292.104'))
                if value is None:
                    del ins['comparison']
                else:
                    ins['comparison'] = value
                self.fails(g, '13292.104', ['R9'], 'records no comparison')

    def test_r9_each_comparison(self):
        for value in ('more surely', 'sooner', 'at lower cost'):
            with self.subTest(value=value):
                g = copy.deepcopy(GOLD_BM)
                primary(item(g, '13292.104'))['comparison'] = value
                self.passes(g)

    def test_r9_another_goal(self):
        # Away from the exception, where R8 does not apply (R11 refuses that
        # too), and whatever the role.
        for kind, cq in (('cq_answer', '22.1 CQ2'), ('rebuttal', None)):
            with self.subTest(kind=kind):
                g = copy.deepcopy(GOLD_BM)
                it = item(g, '13292.104')
                it['target']['actual'] = conclusion_target(g, '13292.1', '13292.1#2')
                it['role'].update(kind=kind, cq=cq)
                ins = primary(it)
                follow(g, ins['bindings']['G'], 'deforestation_slowed')
                rename(it, ins, ins['bindings']['G'], 'deforestation_slowed')
                self.fails(g, '13292.104', ['R9', 'R11'], "is not the answered argument's")

    def test_r9_a_secondary_better_means(self):
        # Only the answer itself must share the answered argument's goal.
        g = copy.deepcopy(GOLD_BM)
        it = item(g, '13292.104')
        dup = copy.deepcopy(primary(it))
        dup['primary'], dup['id'] = False, next_id(it)
        rename(it, dup, dup['bindings']['G'], 'deforestation_slowed', records=False)
        it['instances'].append(dup)
        self.passes(g)

    def test_r9_the_continuing_bridge_states_its_goal_in_ought_to_continue(self):
        # A better means for the bridge's goal, at its borrowed exception
        # (D093(f)): ought_to_continue(P,G) is its goal premise.
        g = plant_bridge(copy.deepcopy(GOLD_BM), 'environmental_harm_from_meat_reduced')
        self.passes(g)

    def test_r9_the_continuing_bridge_another_goal(self):
        g = plant_bridge(copy.deepcopy(GOLD_BM), 'meat_problems_resolved')
        self.fails(g, '13292.104', ['R8', 'R9'], "is not the answered argument's ['goal_of_agent(governments,meat_problems_resolved)']")

    def test_r9_two_person_practical_states_its_goal_in_tells_intend(self):
        # A better means for two-person practical reasoning's goal (23/CQ2):
        # tells_intend(A,X,B) is its goal premise, goal_of_agent(A,X) (D093(b)).
        g = plant_two_person(copy.deepcopy(GOLD_BM), 'environmental_harm_from_meat_reduced')
        self.passes(g)

    def test_r9_two_person_practical_another_goal(self):
        # The same answer to an argument whose agent intends another goal: R8
        # (the answer concludes another exception) and R9 (another goal).
        g = plant_two_person(copy.deepcopy(GOLD_BM), 'meat_problems_resolved')
        self.fails(g, '13292.104', ['R8', 'R9'], "is not the answered argument's ['goal_of_agent(governments,meat_problems_resolved)']")

    # R11: an answer scheme's primary instance is at an exception.
    def test_r11_an_answer_scheme_away_from_the_exception(self):
        for cid in ('13292.127', '13292.43', '13292.104'):
            with self.subTest(claim=cid):
                g = copy.deepcopy(GOLD_BM)
                it = item(g, cid)
                a = it['target']['actual']
                it['target']['actual'] = conclusion_target(g, a['claim'], a['instance'])
                self.fails(g, cid, ['R11'], 'is not at an exception')

    def test_r11_lists_every_scheme_that_concludes_an_exception(self):
        # R11's answer schemes are the schemes of walton.yml that conclude
        # another scheme's exception, and only those: a new answer scheme
        # (proposal D095's finding_out_first) is not left out of R11.
        import yaml
        src = open(os.path.join(DOC, 'validate.py'), encoding='utf-8').read()
        listed = set(re.findall(r"'(\w+)'", re.search(r'ANSWER_SCHEMES = \(([^)]*)\)', src).group(1)))
        with open(os.path.join(DOC, '..', 'scheme-registry', 'walton-clean', 'walton.yml'), encoding='utf-8') as fh:
            schemes = yaml.safe_load(fh)['argument_schemes']
        pred = lambda f: f.lstrip('¬').split('(')[0]
        exceptions = {pred(e) for s in schemes for e in (s.get('exceptions') or [])}
        concluding = {s['id'] for s in schemes if any(pred(c) in exceptions for c in (s.get('conclusions') or []))}
        self.assertIn('finding_out_first', concluding)
        self.assertEqual(listed, concluding)

    def test_r11_a_fragment_backing_an_answer_schemes_premise(self):
        # A claim that states one premise of its parent's answer carries the
        # parent's scheme as a fragment (§2, §3), at that premise: no R9 or
        # R11 for it. The same instance elsewhere, or not a fragment, is.
        def plant(fit, part):
            g = copy.deepcopy(GOLD_BM)
            parent = primary(item(g, '13292.104'))
            it = item(g, '13292.208')
            frag = copy.deepcopy(parent)
            frag['id'] = next_id(it)
            frag['scheme'] = {'walton_id': 'better_means', 'compendium': None, 'wag_id': 'AS:better_means', 'fit': fit,
                              'confidence': 0.5, 'alternatives': []}
            frag.pop('comparison', None)
            it['instances'] = [frag] + [dict(x, primary=False) for x in it['instances']]
            f = 'brings_about(regulate_animal_farming_industry,environmental_harm_from_meat_reduced)'
            it['target']['actual'] = ({'claim': '13292.104', 'instance': '13292.104#1', 'part': 'premise', 'formula': f}
                                      if part == 'premise' else conclusion_target(g, '13292.104'))
            it['role'].update(kind='premise_backing', polarity='for')
            return g
        self.passes(plant('fragment', 'premise'))
        self.fails(plant('fragment', 'conclusion'), '13292.208', ['R11'], 'is not at an exception')
        self.fails(plant('reconstructed', 'premise'), '13292.208', ['R9', 'R11'], 'is not at an exception')

    def test_r11_a_secondary_answer_scheme(self):
        # Only the claim's own argument must be at the exception.
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.127')
        for x in it['instances']:
            x['primary'] = x['scheme']['walton_id'] == 'negative_consequences'
        it['role'].update(kind='rebuttal', cq=None)
        it['target']['actual'] = conclusion_target(g, '13292.1', '13292.1#2')
        code, errors, out = run(g)
        self.assertFalse([e for e in errors if e.startswith('13292.127: R11')], out)

    # R10: a challenge names an instance, its own or its target's, and a
    # formula of that instance.
    def test_r10_a_formula_renamed_in_walton_yml(self):
        g = copy.deepcopy(GOLD)
        rec = next(c for c in item(g, '13292.1')['challenges'] if c.get('cq') == '22.1 CQ5')
        rec['formula'] = 'side_effects(tax_meat,meat_production_and_consumption_harm_environment)'
        self.fails(g, '13292.1', ['R10'], 'names side_effects(tax_meat,')

    def test_r10_the_targets_other_instance(self):
        g = copy.deepcopy(GOLD)
        it, target = item(g, '13292.43'), item(g, '13292.9')
        # Its target instance (since D008, 13292.9's modal argument, not its
        # primary bridge) and another instance of the target claim.
        tinst = next(x for x in target['instances'] if x['id'] == it['target']['actual']['instance'])
        other = next(x for x in target['instances'] if x['id'] != tinst['id'])
        f = other['premises'][0]['formula']
        self.assertNotIn(f, [p['formula'] for p in tinst['premises']])
        it['challenges'].append({'cq': None, 'wag_cq': None, 'type': 'causal interference', 'instance': other['id'], 'formula': f})
        self.fails(g, '13292.43', ['R10'], f"names the instance '{other['id']}', neither one of its own nor its target's")
        it['challenges'][-1]['instance'] = tinst['id']
        self.fails(g, '13292.43', ['R10'], f"names {f}, which is not a formula of {tinst['id']}")

    def test_r10_the_wrong_one_of_its_own_instances(self):
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.127')
        rec = next(c for c in it['challenges'] if c.get('formula', '').startswith('matters_more('))
        rec['instance'] = next(x['id'] for x in it['instances'] if not x['primary'])
        self.fails(g, '13292.127', ['R10'], 'names matters_more(')

    def test_r10_a_challenge_of_a_whole_instance(self):
        g = copy.deepcopy(GOLD)
        rec = next(c for c in item(g, '13292.8')['challenges'] if c.get('formula') is None)
        self.assertEqual(rec['instance'], '13292.8#1')
        rec['instance'] = '13292.8#9'
        self.fails(g, '13292.8', ['R10'], "names the instance '13292.8#9'")

    # R4 (D039): in format 2 a cause that has not occurred is the modal
    # scheme's; format 1 keeps the rule of the N8 note.
    def test_r4_a_cause_the_case_deliberates(self):
        # The deliberated action has not occurred, whatever the status says.
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.9')
        step = next(x for x in it['instances'] if x['bindings'].get('E1') == 'tax_meat')
        step['scheme']['walton_id'] = 'cause_to_effect'
        p0 = next(p for p in step['premises'] if p['formula'].startswith('may_occur('))
        p0['formula'], p0['status'], p0['cite'] = 'has_occurred(tax_meat)', 'inferred', '13292.1'
        step['conclusion']['formula'] = 'will_occur(' + step['bindings']['E2'] + ')'
        self.fails(g, '13292.9', ['R4'], 'an action the case deliberates, which has not occurred')

    def test_r4_a_cause_a_modal_step_concludes(self):
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.9')
        step = next(x for x in it['instances'] if x['bindings'].get('E1') == 'meat_industry_harmed')
        step['scheme']['walton_id'] = 'cause_to_effect'
        p0 = next(p for p in step['premises'] if p['formula'].startswith('may_occur('))
        p0['formula'], p0['status'] = 'has_occurred(meat_industry_harmed)', 'explicit'
        step['conclusion']['formula'] = 'will_occur(tax_revenue_reduced)'
        self.fails(g, '13292.9', ['R4'], 'which a modal step of the claim says only may occur')

    def test_r4_a_supplied_occurrence_that_has_occurred(self):
        # "supplied" says who states the premise, not that the cause is
        # hypothetical: subsidies exist, so cause_to_effect stands.
        g = copy.deepcopy(GOLD)
        ins = next(x for x in item(g, '13292.11')['instances'] if x['scheme']['walton_id'] == 'cause_to_effect')
        next(p for p in ins['premises'] if p['formula'].startswith('has_occurred('))['status'] = 'supplied'
        ins['scheme']['fit'] = 'reconstructed'  # a supplied premise makes it a reconstruction (R18)
        self.passes(g)

    # R18 (guidelines §5 item 6): fit explicit when every premise-role formula
    # is explicit. From the reviewer's patch (D086 exchange 1).
    def test_r18_explicit_fit(self):
        g = copy.deepcopy(GOLD)
        x = inst(g, '13292.11#2')
        self.assertEqual(x['scheme']['fit'], 'explicit')
        pm = next(p for p in x['premises'] if p['role'] == 'premise')
        pm['status'] = 'supplied'
        self.fails(g, '13292.11', ['R18'], 'has fit explicit, but its premise')
        pm['status'], pm['cite'] = 'inferred', '13292.118'
        self.fails(g, '13292.11', ['R18'], 'has fit explicit, but its premise')
        # A reconstruction may supply its premises; an explicit fit, its
        # assumptions and exceptions (13292.11#2's interference is supplied).
        x['scheme']['fit'] = 'reconstructed'
        self.passes(g)
        self.assertTrue(any(p['role'] == 'exception' and p['status'] == 'supplied'
                            for p in inst(GOLD, '13292.11#2')['premises']))

    def test_r18_not_in_format1(self):
        # A format-1 file keeps the rules it was made with.
        g = copy.deepcopy(GOLD1)
        x = next(x for it in g['items'] for x in it['instances'] if x['scheme']['fit'] == 'explicit')
        for p in x['premises']:
            if p['role'] == 'premise':
                p['status'] = 'supplied'
        code, errors, out = run(g)
        self.assertFalse(any(' R18 ' in e for e in errors), out)

    # R19 (guidelines §2 item 3): an inferred premise cites the claim that says it.
    def test_r19_an_inferred_premise_cites_its_claim(self):
        g = copy.deepcopy(GOLD)
        pm = next(p for p in inst(g, '13292.118#1')['premises'] if p.get('cite') == '13292.11')
        self.assertEqual(pm['status'], 'inferred')
        for bad in (None, '13292.99999', '13292.118', 7):
            if bad is None:
                pm.pop('cite', None)
            else:
                pm['cite'] = bad
            self.fails(g, '13292.118', ['R19'], 'is inferred but cites no other claim')
        pm['status'] = 'supplied'
        pm.pop('cite')
        self.passes(g)  # a supplied premise cites nothing

    def test_r19_a_claim_of_the_context_outside_the_batch(self):
        # items.json lists each claim's context with its text (parents, ancestors, siblings, children):
        # 13292.167, a sibling of 13292.123 outside the batch, and 13292.149, a child, are claims of the
        # discussion (guidelines §2 item 3); an id items.json does not list is not.
        items_json = json.load(open(os.path.join(DOC, 'items.json'), encoding='utf-8'))['items']
        context = {c['claim_id'] for i in items_json for k in ('ancestors', 'siblings', 'children')
                   for c in i.get(k) or []}
        self.assertIn('13292.167', context - {i['kialo_claim_id'] for i in items_json})
        # 13292.149 is listed only as a child (of a claim of the batch), not as anyone's sibling.
        siblings = {c['claim_id'] for i in items_json for c in i.get('siblings') or []}
        self.assertIn('13292.149', context - siblings - {i['kialo_claim_id'] for i in items_json})
        g = copy.deepcopy(GOLD)
        pm = next(p for p in inst(g, '13292.118#1')['premises'] if p.get('cite') == '13292.11')
        for listed in ('13292.167', '13292.149'):
            pm['cite'] = listed
            self.passes(g)
        pm['cite'] = '13292.168'
        self.fails(g, '13292.118', ['R19'], 'is inferred but cites no other claim')

    def test_r4_in_format1_is_the_n8_rule(self):
        g = copy.deepcopy(GOLD1)
        ins = item(g, '13292.36')['instances'][1]
        self.assertEqual(ins['scheme']['walton_id'], 'cause_to_effect')
        ins['note'] = 'a causal step'
        self.fails(g, '13292.36', ['R4'], 'R4 not applied to a hypothetical cause_to_effect')

    # R12: ids.
    def test_r12_ids(self):
        cases = {
            'another claim': lambda it: it['instances'][0].update(id='13292.9#9'),
            'a leading zero': lambda it: it['instances'][0].update(id='13292.12#01'),
            'zero': lambda it: it['instances'][0].update(id='13292.12#0'),
            'no number': lambda it: it['instances'][0].update(id='13292.12'),
            'twice': lambda it: it['instances'][1].update(id=it['instances'][0]['id']),
            'retired': lambda it: it.update(retired=[it['instances'][2]['id']]),
        }
        for name, plant in cases.items():
            with self.subTest(name):
                g = copy.deepcopy(GOLD)
                it = item(g, '13292.12')
                it['challenges'] = [c for c in it['challenges'] if c['instance'] != it['instances'][0]['id']]
                plant(it)
                # The claims that target 13292.12#1 lose it when its id changes (R13).
                code, errors, out = run(g)
                self.assertEqual(code, 1, out)
                self.assertTrue(any(e.startswith('13292.12: R12 ') for e in errors), out)
                for e in errors:
                    self.assertTrue(e.startswith('13292.12: R12 ') or re.match(r'13292\.(194|45|12): R1[03] ', e), e)

    def test_r12_no_id(self):
        g = copy.deepcopy(GOLD)
        item(g, '13292.12')['instances'][0].pop('id')
        code, errors, out = run(g)
        # The item is malformed: said once, and the two claims that target
        # 13292.12#1 do not read it (no cascade).
        self.assertEqual(errors, ['13292.12: R16 instances[0].id is not an instance id'], out)

    def test_r12_an_annotators_primary_comes_first_as_1(self):
        # An annotator's record (no adjudication) lists its primary instance
        # first, as <claim>#1, so that a later claim can name it before it is
        # shown; a gold's ids stay as its history made them.
        a = as_annotator(copy.deepcopy(GOLD))
        self.passes(a)
        b = copy.deepcopy(a)
        insts = item(b, '13292.9')['instances']
        insts[0], insts[1] = insts[1], insts[0]
        self.fails(b, '13292.9', ['R12'], 'its primary instance is not listed first as 13292.9#1')
        b = copy.deepcopy(a)
        renumber(b, '13292.7#1', '13292.7#2')
        self.fails(b, '13292.7', ['R12'], 'its primary instance is not listed first as 13292.7#1')
        g = copy.deepcopy(GOLD)
        insts = item(g, '13292.9')['instances']
        insts[0], insts[1] = insts[1], insts[0]
        self.passes(g)

    def test_r12_a_retired_number_is_not_used_again(self):
        # Draft 5 retired 13292.104#1 (its better means): the number is not given again.
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.104')
        self.assertEqual(it['retired'], ['13292.104#1'])
        self.passes(g)
        dup = copy.deepcopy(it['instances'][-1])
        dup['id'] = '13292.104#1'
        dup['primary'] = False
        it['instances'].append(dup)
        self.fails(g, '13292.104', ['R12'], 'the instance 13292.104#1 has a retired id')

    # R13: exact targets.
    def test_r13_an_instance_that_is_not_there(self):
        g = copy.deepcopy(GOLD)
        item(g, '13292.12')['target']['actual']['instance'] = '13292.9#7'
        self.fails(g, '13292.12', ['R13'], 'names the instance 13292.9#7, which is not an instance of 13292.9')

    def test_r13_an_instance_of_another_claim(self):
        g = copy.deepcopy(GOLD)
        item(g, '13292.12')['target']['actual']['instance'] = '13292.7#1'
        self.fails(g, '13292.12', ['R13'], 'not an instance of 13292.9')

    def test_r13_a_formula_of_another_instance_of_the_claim(self):
        # Another instance of the target claim, one that does not have the
        # target's formula (whichever instance the gold names now).
        g = copy.deepcopy(GOLD)
        a = item(g, '13292.12')['target']['actual']
        other = next(x['id'] for x in item(g, '13292.9')['instances']
                     if x['id'] != a['instance'] and a['formula'] not in [p['formula'] for p in x['premises']])
        a['instance'] = other
        self.fails(g, '13292.12', ['R13'], f"{a['formula']}, which is not a premise of {other}")

    def test_d167_a_value_word_reads_as_its_group(self):
        # D167 (the owner, 13 December 2026): a conclusion that something is in a group, instance(x,G), may be written
        # as what it says of a value word G, G(x): "x is G" (Walton 2006, p. 137: argument from verbal classification
        # concludes "a has property G"). A value word is good, bad, or a predicate the case's contraries declare. Any
        # other predicate written so is a conclusion other than the scheme's, as before.
        g = copy.deepcopy(GOLD)
        inst(g, '13292.2#1')['conclusion']['formula'] = 'environmentally_harmful_activity(meat_production)'
        self.fails(g, '13292.2', ['verbal_classification'], 'verbal_classification conclusion differs')
        case = copy.deepcopy(CASE)
        case['contraries'] = list(case.get('contraries') or []) + [['environmentally_harmful_activity', 'environmentally_benign_activity']]
        self.passes(g, case=case)
        # Written of another thing, or of the group F of its premise, it is still another conclusion.
        for wrong in ('environmentally_harmful_activity(north_american_meat_consumption)', 'significant_ghg_source(meat_production)'):
            g2 = copy.deepcopy(g)
            inst(g2, '13292.2#1')['conclusion']['formula'] = wrong
            self.fails(g2, '13292.2', ['verbal_classification'], 'verbal_classification conclusion differs', case=case)

    def test_d008_a_possible_consequence_concludes_no_more_than_it_may(self):
        # D008: a modal argument concludes that the action may be unwise
        # because of G; the thesis is reached only through its bridge. A modal
        # instance that concludes the categorical negation is refused.
        g = copy.deepcopy(GOLD)
        ins = next(x for x in item(g, '13292.174')['instances'] if x['scheme']['walton_id'] == 'negative_consequences_modal')
        ins['conclusion']['formula'] = '¬should_be_performed(tax_meat)'
        self.fails(g, '13292.174', ['negative_consequences_modal'], 'negative_consequences_modal conclusion differs')
        # Nor can a possible consequence fill the categorical premise.
        g = copy.deepcopy(GOLD)
        ins = next(x for x in item(g, '13292.174')['instances'] if x['scheme']['walton_id'] == 'negative_consequences_modal')
        ins['scheme'].update(walton_id='negative_consequences', wag_id='AS:negative_consequences')
        # (Its challenges name the modal questions, which the categorical
        # scheme is not asked: R2 says so too.)
        self.fails(g, '13292.174', ['negative_consequences', 'R2'], 'negative_consequences premises differ from walton.yml')

    def test_premises_that_differ_are_listed_in_order(self):
        """The premises that differ from walton.yml are listed sorted, so that the message is the same on every run: a
        set prints in an order that hash randomization changes from run to run, and -I ignores PYTHONHASHSEED."""
        g = copy.deepcopy(GOLD)
        ins = next(x for x in item(g, '13292.174')['instances'] if x['scheme']['walton_id'] == 'negative_consequences_modal')
        ins['scheme'].update(walton_id='negative_consequences', wag_id='AS:negative_consequences')
        code, errors, out = run(g)
        said = [e.split('premises differ from walton.yml: ', 1)[1] for e in errors if 'premises differ from walton.yml: ' in e]
        self.assertEqual(len(said), 1, out)
        listed = ast.literal_eval(said[0])
        self.assertIsInstance(listed, list, said[0])
        self.assertGreater(len(listed), 1, said[0])
        self.assertEqual(listed, sorted(set(listed)), said[0])

    def test_r13_the_wrong_conclusion(self):
        g = copy.deepcopy(GOLD)
        item(g, '13292.9')['target']['actual']['formula'] = '¬should_be_performed(tax_meat)'
        self.fails(g, '13292.9', ['R13'], '¬should_be_performed(tax_meat), which is not a conclusion of 13292.1#1')

    def test_r13_a_secondary_instance_can_be_targeted(self):
        # The point of instance ids: a reply to a claim's secondary inference.
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.12')
        it['target']['actual'] = {'claim': '13292.9', 'instance': '13292.9#3', 'part': 'premise',
                                  'formula': 'causes(meat_industry_harmed,tax_revenue_reduced)'}
        code, errors, out = run(g)
        self.assertFalse([e for e in errors if ' R13 ' in e], out)
        self.assertTrue(all(e.startswith('13292.12: R2 ') for e in errors), out)

    def test_r13_another_kialo_parent(self):
        g = copy.deepcopy(GOLD)
        missing = next_id(item(g, '13292.121'))
        item(g, '13292.180')['target']['other_kialo_parents'][0]['instance'] = missing
        self.fails(g, '13292.180', ['R13'], f'names the instance {missing}, which is not an instance of 13292.121')
        g = copy.deepcopy(GOLD)
        del item(g, '13292.180')['target']['other_kialo_parents'][0]['instance']
        self.fails(g, '13292.180', ['R16'], 'target.other_kialo_parents[0].instance is not an instance id')

    def test_r13_unresolved_is_kept_not_refused(self):
        g = copy.deepcopy(GOLD)
        item(g, '13292.12')['target']['actual']['instance'] = {'unresolved': 'the step or the consequence argument'}
        out = self.passes(g)
        self.assertIn('UNRESOLVED (2)', out)  # the planted one and 13292.8's (D102)
        self.assertIn('13292.12: its target instance (the step or the consequence argument)', out)
        g = copy.deepcopy(GOLD)
        item(g, '13292.12')['target']['actual']['instance'] = {'unresolved': ''}
        self.fails(g, '13292.12', ['R16'], 'target.actual.instance is not an instance id, or {"unresolved": why}')

    def test_r13_an_unresolved_part_is_kept(self):
        # §8: a target's part may be unresolved; it is kept, not refused.
        g = copy.deepcopy(GOLD)
        item(g, '13292.12')['target']['actual']['part'] = {'unresolved': 'premise or exception'}
        out = self.passes(g)
        self.assertIn('13292.12: its target part (premise or exception)', out)

    def test_a5_a_reason_go_does_not_trim_is_a_reason(self):
        # Case A5 (d086-first-gold.md §6): U+001C to U+001F are not white space to Go's
        # strings.TrimSpace, though Python's str.strip removes them: a reason made of them is a
        # reason, as Go reads it; one made of Go's white space alone is blank.
        g = copy.deepcopy(GOLD)
        item(g, '13292.12')['target']['actual']['instance'] = {'unresolved': '\x1c\x1d\x1e\x1f'}
        out = self.passes(g)
        self.assertIn('UNRESOLVED (2)', out)  # the planted one and 13292.8's (D102)
        g = copy.deepcopy(GOLD)
        item(g, '13292.12')['target']['actual']['instance'] = {'unresolved': '\u3000\t\x85'}
        self.fails(g, '13292.12', ['R16'], 'target.actual.instance is not an instance id, or {"unresolved": why}')

    def test_r13_another_kialo_parents_inference(self):
        # An other parent's exact target is checked whatever its part, the
        # inference included.
        g = copy.deepcopy(GOLD)
        o = item(g, '13292.180')['target']['other_kialo_parents'][0]
        o.update(part='inference', instance='13292.121#99', formula=None)
        self.fails(g, '13292.180', ['R13'], 'names the instance 13292.121#99, which is not an instance of 13292.121')
        o['instance'] = '13292.121#1'
        self.passes(g)

    def test_r4_a_modal_fragment_that_leaves_its_effect_unstated(self):
        # A modal step's unstated effect is not a cause R4 can name.
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.11')
        it['instances'].append({'id': next_id(it), 'primary': False,
                                'scheme': {'walton_id': 'cause_to_effect_modal', 'compendium': '28', 'wag_id': None, 'fit': 'fragment',
                                           'confidence': 0.4, 'alternatives': []},
                                'bindings': {'E1': 'meat_subsidies', 'E2': {'unstated': 'the effect is not said'}},
                                'premises': [{'role': 'premise', 'formula': 'may_occur(meat_subsidies)', 'en': 'x', 'status': 'explicit'}],
                                'conclusion': {'formula': None, 'en': ''}})
        self.passes(g)

    # R14: actors and actions.
    def test_r14_an_agent_who_is_not_an_actor(self):
        # An item whose primary instance binds the agent and into whose
        # formulas naming the agent no other item points (a target or a
        # challenge record), so that the renamed agent is its error alone.
        # (13292.6 served until D086 round 1 made it a fragment that leaves
        # the agent unstated.)
        g = copy.deepcopy(GOLD)
        def pointed_into(cid):
            ids = {x['id'] for x in item(g, cid)['instances']}
            for o in g['items']:
                if o['kialo_claim_id'] == cid:
                    continue
                t = (o.get('target') or {}).get('actual') or {}
                if t.get('claim') == cid and 'governments' in str(t.get('formula')):
                    return True
                if any(c.get('instance') in ids and 'governments' in str(c.get('formula')) for c in o.get('challenges') or []):
                    return True
            return False
        cid = next(i['kialo_claim_id'] for i in g['items']
                   if primary(i)['bindings'].get('P') == 'governments' and primary(i)['scheme']['walton_id'] != 'better_means'
                   and not pointed_into(i['kialo_claim_id']))
        it = item(g, cid)
        rename(it, primary(it), 'governments', 'meat_tax_proponents')
        self.fails(g, cid, ['R14'], 'binds the agent P to meat_tax_proponents, which is not an actor of the case')

    def test_r14_an_action_the_case_does_not_have(self):
        g = copy.deepcopy(GOLD_BM)
        it = item(g, '13292.104')
        ins = primary(it)
        follow(g, ins['bindings']['A2'], 'switch_to_other_protein')
        rename(it, ins, ins['bindings']['A2'], 'switch_to_other_protein')
        self.fails(g, '13292.104', ['R14'], 'binds the action A2 to switch_to_other_protein, which is not an action of the case')

    def test_r14_another_actors_action(self):
        # The wrong actor: people can switch to other protein; governments
        # cannot, so it is no better means of theirs.
        case = copy.deepcopy(CASE)
        case['actors'].append({'id': 'meat_tax_proponents', 'text': 'the proponents'})
        case['actions'].append({'id': 'switch_to_other_protein', 'actor': 'meat_tax_proponents', 'aliases': []})
        g = copy.deepcopy(GOLD_BM)
        it = item(g, '13292.104')
        ins = primary(it)
        follow(g, ins['bindings']['A2'], 'switch_to_other_protein')
        rename(it, ins, ins['bindings']['A2'], 'switch_to_other_protein')
        self.fails(g, '13292.104', ['R14'], "which is meat_tax_proponents's action, not governments's", case=case)

    def test_r7_another_parents_relation(self):
        # The source's pro or con of each Kialo parent, as items.json has it
        # (an external review of 2026-11-25): a reversed relation of a
        # secondary parent is refused, as the primary's always was.
        g = copy.deepcopy(GOLD)
        item(g, '13292.180')['target']['other_kialo_parents'][0]['relation'] = 'con'
        self.fails(g, '13292.180', ['R7'], 'R7 other_kialo_parents record 13292.121 con; items.json has 13292.121 pro')

    def test_r7_each_other_parent_in_any_order_as_often_as_items_has_it(self):
        # The other parents with their relations, as items.json has them, in
        # any order and each as often as it has it (the independent check of
        # ID-k, 2026-11-26: compared as a set, or unsorted, every earlier test
        # passed). Batch 2 has no claim with more than two parents, so the
        # order is tried on an items.json with a third.
        g = copy.deepcopy(GOLD)
        others = item(g, '13292.180')['target']['other_kialo_parents']
        others.append(copy.deepcopy(others[0]))
        self.fails(g, '13292.180', ['R7'], 'R7 other_kialo_parents record 13292.121 pro, 13292.121 pro; items.json has 13292.121 pro')
        items = copy.deepcopy(ITEMS)
        next(i for i in items['items'] if i['kialo_claim_id'] == '13292.180')['kialo_parents'].append(
            {'claim_id': '13292.115', 'relation': 'con', 'location_id': '13292.999'})
        g = copy.deepcopy(GOLD)
        item(g, '13292.180')['target']['other_kialo_parents'].insert(0, {'claim_id': '13292.115', 'relation': 'con'})
        self.passes(g, items=items)
        item(g, '13292.180')['target']['other_kialo_parents'][0]['relation'] = 'pro'
        self.fails(g, '13292.180', ['R7'], 'R7 other_kialo_parents record 13292.115 pro, 13292.121 pro; items.json has 13292.115 con, 13292.121 pro', items=items)

    def test_r14_an_actor_is_no_action_and_no_alias(self):
        # An actor's id names the actor: as an alias of an action, it would be
        # read as that action wherever it stands (an external review of
        # 2026-11-25).
        for name, plant, text in (
                ('an alias', lambda c: next(a for a in c['actions'] if a['id'] == 'tax_meat').update(aliases=['governments']),
                 "'governments' is an actor, so it cannot be an alias of tax_meat"),
                ('an action', lambda c: next(a for a in c['actions'] if a['id'] == 'raise_import_standards').update(id='governments'),
                 "'governments' is an actor, so it cannot be an action")):
            with self.subTest(name):
                case = copy.deepcopy(CASE)
                plant(case)
                code, errors, out = run(copy.deepcopy(GOLD), case)
                self.assertEqual(code, 1, out)
                self.assertTrue(any('case.json: R14 ' in e and text in e for e in errors), out)

    def test_r14_a_consequence_scheme_binds_an_action(self):
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.7')
        rename(it, primary(it), 'tax_meat', 'meat_tax_case')
        code, errors, out = run(g)
        self.assertTrue(any(e.startswith('13292.7: R14 ') and 'binds the action A to meat_tax_case' in e for e in errors), out)

    def test_r14_an_alias_is_its_action(self):
        case = copy.deepcopy(CASE)
        # An atom of the lexicon the gold does not use (meat_subsidies, the
        # state, is a cause in 13292.11: no alias of an action).
        next(a for a in case['actions'] if a['id'] == 'abolish_meat_subsidies')['aliases'] = ['cheap_open_meat_trade']
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.123')
        ins = next(x for x in it['instances'] if x['scheme']['walton_id'] == 'practical_reasoning2')
        rename(it, ins, 'abolish_meat_subsidies', 'cheap_open_meat_trade')
        out = self.passes(g, case=case)
        self.assertIn('format 2', out)

    def test_r14_the_case_record(self):
        def plant(change):
            case = copy.deepcopy(CASE)
            change(case)
            return case
        cases = {
            'an alias that is an action': (lambda c: c['actions'][0]['aliases'].append('raise_import_standards'),
                                           'cannot be an alias of tax_meat'),
            'an actor the case lacks': (lambda c: c['actions'][1].update(actor='people'),
                                        "is performed by 'people', not an actor of the case"),
            'an action not in the lexicon': (lambda c: c['actions'].append({'id': 'tax_fish', 'actor': 'governments', 'aliases': []}),
                                             'the action tax_fish is not an atom of the lexicon'),
            'a thesis action the case lacks': (lambda c: c['thesis'].update(action='tax_fish'),
                                               "the thesis's action 'tax_fish' is not an action of the case"),
        }
        for name, (change, text) in cases.items():
            with self.subTest(name):
                self.fails(copy.deepcopy(GOLD), 'case.json', ['R14'], text, case=plant(change))

    def test_r14_the_thesis_concludes_the_case_action(self):
        case = copy.deepcopy(CASE)
        case['thesis']['action'] = 'abolish_meat_subsidies'
        self.fails(copy.deepcopy(GOLD), '13292.1', ['R14'], 'not should_be_performed(abolish_meat_subsidies)', case=case)

    # R15: contexts.
    def test_r15_a_context_the_case_lacks(self):
        g = copy.deepcopy(GOLD)
        primary(item(g, '13292.7'))['context'] = 'denmark_2005'
        code, errors, out = run(g)
        self.assertTrue(any(e.startswith("13292.7: R15 the instance 13292.7#1 is in the context 'denmark_2005'") for e in errors), out)

    def test_r15_an_answer_in_another_context(self):
        # The wrong context: a better means found for another situation
        # does not answer this one's argument.
        case = copy.deepcopy(CASE)
        case['contexts'].append({'id': 'denmark_2005', 'text': 'Denmark in 2005'})
        g = copy.deepcopy(GOLD_BM)
        primary(item(g, '13292.104'))['context'] = 'denmark_2005'
        code, errors, out = run(g, case)
        # 13292.208, which replies to 13292.104's answer, is now in another
        # context than its target too.
        self.assertEqual(sorted(errors), [
            "13292.104: R15 its primary instance is in the context 'denmark_2005', its target 13292.1#2 in 'present'",
            "13292.208: R15 its primary instance is in the context 'present', its target 13292.104#1 in 'denmark_2005'"], out)
        # Both in the other context: no complaint.
        inst(g, '13292.1#2')['context'] = 'denmark_2005'
        code, errors, out = run(g, case)
        self.assertFalse([e for e in errors if e.startswith('13292.104: R15')], out)

    def test_r15_the_default_context(self):
        case = copy.deepcopy(CASE)
        case['default_context'] = 'denmark_2005'
        self.fails(copy.deepcopy(GOLD), 'case.json', ['R15'], "its default context 'denmark_2005' is not one of its contexts", case=case)

    # R16: no value without its kind. The field contract is checked first; a
    # malformed record is reported, never a traceback, and not checked further.
    def test_r16_the_field_contract(self):
        def ins7(g):
            return primary(item(g, '13292.7'))
        cases = {
            're_parented': ('13292.7', lambda g: item(g, '13292.7')['target'].update(re_parented=False), 'target.re_parented is recorded'),
            'no polarity': ('13292.7', lambda g: item(g, '13292.7')['role'].update(polarity=None), 'role.polarity is None'),
            'a polarity for the thesis': ('13292.1', lambda g: item(g, '13292.1')['role'].update(polarity='for'), 'the thesis has no polarity'),
            'no actual target': ('13292.7', lambda g: item(g, '13292.7')['target'].update(actual=None), 'only the thesis has no actual target'),
            'an empty actual target': ('13292.7', lambda g: item(g, '13292.7')['target'].update(actual={}), 'target.actual is {}'),
            'a target for the thesis': ('13292.1', lambda g: item(g, '13292.1')['target'].update(actual=conclusion_target(g, '13292.7')), 'the thesis has no target'),
            'another relation': ('13292.7', lambda g: item(g, '13292.7')['target'].update(kialo_relation='pro'), "target.kialo_relation is 'pro', not 'con'"),
            'no relation': ('13292.7', lambda g: item(g, '13292.7')['target'].update(kialo_relation=None), 'target.kialo_relation is None'),
            'no kialo_parent': ('13292.7', lambda g: item(g, '13292.7')['target'].pop('kialo_parent'), 'target.kialo_parent is missing'),
            'a binding left null': ('13292.7', lambda g: ins7(g)['bindings'].update(G=None), '13292.7#1.bindings.G is None'),
            'unstated outside a fragment': ('13292.7', lambda g: ins7(g)['bindings'].update(G={'unstated': 'not said'}), "13292.7#1.bindings.G is {'unstated'"),
            'unresolved in a binding': ('13292.7', lambda g: ins7(g)['bindings'].update(G={'unresolved': 'which harm'}), "13292.7#1.bindings.G is {'unresolved'"),
            'no primary flag': ('13292.7', lambda g: ins7(g).pop('primary'), '13292.7#1.primary is not true or false'),
            'no compendium': ('13292.7', lambda g: ins7(g)['scheme'].pop('compendium'), '13292.7#1.scheme.compendium is not text, or null'),
            'no fit': ('13292.7', lambda g: ins7(g)['scheme'].pop('fit'), '13292.7#1.scheme.fit is None'),
            'a null confidence': ('13292.7', lambda g: ins7(g)['scheme'].update(confidence=None), '13292.7#1.scheme.confidence is not a number'),
            'null alternatives': ('13292.7', lambda g: ins7(g)['scheme'].update(alternatives=None), '13292.7#1.scheme.alternatives is not a list'),
            'a marker for a scheme': ('13292.7', lambda g: ins7(g)['scheme'].update(walton_id={'unresolved': 'x'}), '13292.7#1.scheme.walton_id is not a scheme id'),
            'a marker for an id': ('13292.7', lambda g: ins7(g).update(id={'unresolved': 'x'}), 'instances[0].id is not an instance id'),
            'a marker for a context': ('13292.7', lambda g: ins7(g).update(context={'unresolved': 'x'}), '13292.7#1.context is not a context id'),
            'no bindings': ('13292.7', lambda g: ins7(g).pop('bindings'), '13292.7#1.bindings is not an object'),
            'no premises': ('13292.7', lambda g: ins7(g).pop('premises'), '13292.7#1.premises is not a list'),
            'a marker for a premise formula': ('13292.7', lambda g: ins7(g)['premises'][0].update(formula={'unresolved': 'x'}), '13292.7#1.premises[0].formula is not a formula'),
            'a null premise status': ('13292.7', lambda g: ins7(g)['premises'][0].update(status=None), '13292.7#1.premises[0].status is None'),
            'a null premise English': ('13292.7', lambda g: ins7(g)['premises'][0].update(en=None), '13292.7#1.premises[0].en is not text'),
            'a conclusion without English': ('13292.7', lambda g: ins7(g)['conclusion'].pop('en'), '13292.7#1.conclusion is not an object'),
            'a null conclusion': ('13292.7', lambda g: ins7(g)['conclusion'].update(formula=None), 'only other, none and a fragment'),
            'a null literal': ('13292.7', lambda g: item(g, '13292.7').update(literal=None), "literal is not a list of the claim's propositions"),
            'no role kind': ('13292.7', lambda g: item(g, '13292.7')['role'].pop('kind'), 'role.kind is None'),
            'an unknown role kind': ('13292.7', lambda g: item(g, '13292.7')['role'].update(kind='banana'), "role.kind is 'banana'"),
            'a marker for a role': ('13292.7', lambda g: item(g, '13292.7')['role'].update(kind={'unresolved': 'x'}), "role.kind is {'unresolved'"),
            'a null role confidence': ('13292.7', lambda g: item(g, '13292.7')['role'].update(confidence=None), 'role.confidence is not a number'),
            'an empty cq off cq_answer': ('13292.7', lambda g: item(g, '13292.7')['role'].update(cq=''), "role.cq is '': null"),
            'no cq': ('13292.7', lambda g: item(g, '13292.7')['role'].pop('cq'), 'role.cq is missing'),
            'no challenges': ('13292.7', lambda g: item(g, '13292.7').pop('challenges'), 'challenges is not a list'),
            'a challenge without formula': ('13292.7', lambda g: item(g, '13292.7')['challenges'][0].pop('formula'), 'challenges[0].formula is not a formula, or null'),
            'a marker for a challenge formula': ('13292.7', lambda g: item(g, '13292.7')['challenges'][0].update(formula={'unresolved': 'x'}), 'challenges[0].formula is not a formula'),
            'a null challenge type': ('13292.7', lambda g: item(g, '13292.7')['challenges'][0].update(type=None), 'challenges[0].type is not a type'),
            'a challenge without cq': ('13292.7', lambda g: item(g, '13292.7')['challenges'][0].pop('cq'), "challenges[0].cq is not a question's label, or null when there is none"),
            'a marker for a wag_cq': ('13292.7', lambda g: item(g, '13292.7')['challenges'][0].update(wag_cq={'unresolved': 'x'}), "challenges[0].wag_cq is not a question's label"),
            'no evidence urls': ('13292.7', lambda g: item(g, '13292.7')['evidence'].pop('urls'), 'evidence needs status'),
            'no candidate_pattern': ('13292.7', lambda g: item(g, '13292.7')['notes'].pop('candidate_pattern'), 'notes needs text and candidate_pattern'),
            'no actual claim': ('13292.12', lambda g: item(g, '13292.12')['target']['actual'].pop('claim'), 'target.actual.claim is not a claim'),
            'no actual part': ('13292.12', lambda g: item(g, '13292.12')['target']['actual'].pop('part'), 'target.actual.part is None'),
            'a marker for an actual claim': ('13292.12', lambda g: item(g, '13292.12')['target']['actual'].update(claim={'unresolved': 'x'}), 'target.actual.claim is not a claim'),
            'an inference with a formula': ('13292.12', lambda g: item(g, '13292.12')['target']['actual'].update(part='inference'),
                                            'an inference target has no formula'),
            'an inference target without its formula': ('13292.12', lambda g: (item(g, '13292.12')['target']['actual'].update(part='inference'),
                                                                 item(g, '13292.12')['target']['actual'].pop('formula')), 'target.actual.formula is missing'),
            'other parents for one parent': ('13292.7', lambda g: item(g, '13292.7')['target'].update(other_kialo_parents=[]), 'the claim has one Kialo parent or none (R7)'),
            'no polarity key': ('13292.7', lambda g: item(g, '13292.7')['role'].pop('polarity'), 'role.polarity is missing'),
            'retired not a list': ('13292.7', lambda g: item(g, '13292.7').update(retired='13292.7#2'), "retired is not a list of ids of 13292.7's instances"),
            "a retired id of another claim": ('13292.7', lambda g: item(g, '13292.7').update(retired=['13292.9#9']), "retired is not a list of ids of 13292.7's instances"),
        }
        for name, (cid, plant, text) in cases.items():
            with self.subTest(name):
                g = copy.deepcopy(GOLD)
                plant(g)
                code, errors, out = run(g)
                self.assertEqual(code, 1, out)
                self.assertNotIn('Traceback', out)
                self.assertTrue(any(e.startswith(f'{cid}: R16 ') and text in e for e in errors), f'{name}:\n{out}')
                # A malformed item is said once and read by no other item's rule.
                for e in errors:
                    self.assertTrue(e.startswith(f'{cid}: '), f'{name}: {e}')

    def test_r16_no_traceback(self):
        # What the schema pass does not read is read safely: a gold's
        # adjudication, a malformed thesis, a claim items.json does not have,
        # and items that are not objects.
        cases = [
            ('no adjudication', lambda g: item(g, '13292.7').pop('adjudication'), '13292.7: missing adjudication'),
            ('a null adjudication', lambda g: item(g, '13292.7').update(adjudication=None), '13292.7: bad adjudication'),
            ('no changed_fields', lambda g: item(g, '13292.7')['adjudication'].pop('changed_fields'), '13292.7: bad adjudication'),
            ('a string conclusion of the thesis', lambda g: primary(item(g, '13292.1')).update(conclusion='should_be_performed(tax_meat)'),
             '13292.1: R16 13292.1#1.conclusion is not an object'),
            ('a claim items.json does not have', lambda g: item(g, '13292.7').update(kialo_claim_id='13292.999'),
             '13292.999: not a claim of items.json'),
        ]
        for name, plant, text in cases:
            with self.subTest(name):
                g = copy.deepcopy(GOLD)
                plant(g)
                code, errors, out = run(g)
                self.assertEqual(code, 1, out)
                self.assertNotIn('Traceback', out)
                self.assertTrue(any(text in e for e in errors), f'{name}:\n{out}')
                if name.startswith('a string conclusion'):
                    self.assertTrue(all(e.startswith('13292.1: R16 ') for e in errors), out)
        g = copy.deepcopy(GOLD)
        g['items'][3] = 'not an item'
        code, errors, out = run(g)
        self.assertEqual(code, 1, out)
        self.assertNotIn('Traceback', out)
        # One line naming the file, as Go refuses it (N5 of the check of M; the shared reader since then).
        self.assertIn('gold.json: its items are not a list of objects', out)

    def test_r16_a_malformed_target_is_not_read(self):
        # The claims that challenge a malformed claim's instance are not
        # refused for it: its own errors are said once.
        g = copy.deepcopy(GOLD)
        item(g, '13292.108')['role']['confidence'] = None
        code, errors, out = run(g)
        self.assertEqual(errors, ['13292.108: R16 role.confidence is not a number from 0 to 1'], out)

    def test_r16_other_parents_missing(self):
        # A claim with more than one Kialo parent lists the others (R7 then
        # checks the list is complete).
        g = copy.deepcopy(GOLD)
        item(g, '13292.180')['target'].pop('other_kialo_parents')
        self.fails(g, '13292.180', ['R16'], 'target.other_kialo_parents is missing: the claim has more than one Kialo parent (R7)')

    def test_r16_a_challenge_without_a_printed_question(self):
        # A challenge the book prints no question for has cq null (§7, §8).
        g = copy.deepcopy(GOLD)
        self.assertTrue(any(c['cq'] is None for i in g['items'] for c in i['challenges']))
        self.passes(g)

    def test_r16_the_cases_id(self):
        g = copy.deepcopy(GOLD)
        g['case'] = 'kialo-99999'
        self.fails(g, 'case.json', ['R16'], "the file names the case 'kialo-99999'")

    def test_rt1_a_retired_scheme_is_refused_with_its_successors(self):
        # Change 6 (D026; proposal D019-D020-D024-D026): rule is split, not renamed, so a record that names it is
        # refused with its two forms and the decision (wag/data/annotation/retired.json); an id never retired is
        # refused as before, with nothing added.
        for wid, want in (('rule', '13292.46: unknown walton_id rule: retired by D026, replaced by rule_evaluative or '
                                   'rule_prescriptive'),
                          ('rule_of_thumb', '13292.46: unknown walton_id rule_of_thumb')):
            with self.subTest(walton_id=wid):
                g = copy.deepcopy(GOLD)
                primary(item(g, '13292.46'))['scheme']['walton_id'] = wid
                code, errors, out = run(g)
                self.assertEqual(code, 1, out)
                self.assertIn(want, errors, out)

    def test_r13_another_kialo_parents_conclusion(self):
        g = copy.deepcopy(GOLD)
        o = item(g, '13292.180')['target']['other_kialo_parents'][0]
        o.update(part='conclusion', formula='should_be_performed(tax_meat)', role='rebuttal', cq=None)
        self.fails(g, '13292.180', ['R13'], 'should_be_performed(tax_meat), which is not a conclusion of 13292.121#1')

    def test_r16_the_pinned_inputs(self):
        g = copy.deepcopy(GOLD)
        # 11 since change 6: retired.json (D026's retired rule) joined the inputs validate.py reads.
        self.assertEqual(len(g['inputs']), 11, 'every input validate.py reads is pinned')
        g['inputs']['walton.yml'] = '0' * 64
        self.fails(g, 'inputs', ['R16'], 'the gold was checked against another walton.yml')
        g = copy.deepcopy(GOLD)
        g['inputs']['retired.json'] = '0' * 64
        self.fails(g, 'inputs', ['R16'], 'the gold was checked against another retired.json')
        g['inputs']['positions.json'] = '0' * 64
        self.fails(g, 'inputs', ['R16'], 'another positions.json')
        g = copy.deepcopy(GOLD)
        del g['inputs']['lexicon.json']
        self.fails(g, 'inputs', ['R16'], 'a gold pins exactly')
        case = copy.deepcopy(CASE)
        case['status'] += ' Changed.'
        self.fails(copy.deepcopy(GOLD), 'inputs', ['R16'], 'another case.json', case=case, pin=False)

    def test_r16_an_annotators_file_pins_nothing(self):
        g = as_annotator(copy.deepcopy(GOLD), 'A')
        del g['inputs']
        self.passes(g)

    def test_r16_a_fragment_leaves_variables_unstated(self):
        # A fragment that states one premise binds only that premise's
        # variables; the others are unstated, not null.
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.137')
        frag = copy.deepcopy(environmental(g))
        frag.pop('by', None)
        frag.pop('label', None)
        frag.update(id=next_id(it), primary=False)
        frag['scheme'] = {'walton_id': 'practical_reasoning2', 'compendium': '22.1', 'wag_id': 'AS:practical_reasoning_goal',
                          'fit': 'fragment', 'confidence': 0.5, 'alternatives': []}
        for v in ('A', 'S2', 'G', 'P'):
            frag['bindings'][v] = {'unstated': 'the claim states the circumstances only'}
        frag['premises'] = [p for p in frag['premises'] if p['formula'].startswith('current_circumstances(')]
        frag['conclusion'] = {'formula': None, 'en': ''}
        it['instances'].append(frag)
        self.passes(g)
        frag['scheme']['fit'] = 'reconstructed'
        code, errors, out = run(g)
        self.assertTrue(any(e.startswith('13292.137: R16 ') and ".bindings.A is {'unstated'" in e for e in errors), out)

    def test_a_fragment_states_some_of_its_bound_formulas(self):
        # A fragment that binds P, G and S1 may state goal_of_agent(P,G)
        # alone: it need not state current_circumstances(S1). A formula that
        # is not its scheme's is refused all the same.
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.137')
        frag = copy.deepcopy(environmental(g))
        frag.pop('by', None)
        frag.pop('label', None)
        frag.update(id=next_id(it), primary=False)
        frag['scheme'] = {'walton_id': 'practical_reasoning2', 'compendium': '22.1', 'wag_id': 'AS:practical_reasoning_goal',
                          'fit': 'fragment', 'confidence': 0.5, 'alternatives': []}
        for v in ('A', 'S2'):
            frag['bindings'][v] = {'unstated': 'the claim states the goal only'}
        frag['premises'] = [p for p in frag['premises'] if p['formula'].startswith('goal_of_agent(')]
        frag['conclusion'] = {'formula': None, 'en': ''}
        it['instances'].append(frag)
        self.passes(g)
        frag['premises'].append({'role': 'premise', 'formula': 'possible_goal(meat_production)', 'en': '…', 'status': 'supplied'})
        self.fails(g, '13292.137', ['practical_reasoning2'], 'premises differ from walton.yml')

    def test_a_fragments_extra_premises_are_listed_in_order(self):
        """The premises a fragment states that its scheme does not have are listed sorted, as the other premise
        message lists its premises: a set prints in an order that hash randomization changes from run to run, and -I
        ignores PYTHONHASHSEED (the independent review of change 4, finding 3). Two extra premises, so that the order
        shows."""
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.137')
        frag = copy.deepcopy(environmental(g))
        frag.pop('by', None)
        frag.pop('label', None)
        frag.update(id=next_id(it), primary=False)
        frag['scheme'] = {'walton_id': 'practical_reasoning2', 'compendium': '22.1', 'wag_id': 'AS:practical_reasoning_goal',
                          'fit': 'fragment', 'confidence': 0.5, 'alternatives': []}
        for v in ('A', 'S2'):
            frag['bindings'][v] = {'unstated': 'the claim states the goal only'}
        frag['premises'] = [p for p in frag['premises'] if p['formula'].startswith('goal_of_agent(')]
        frag['conclusion'] = {'formula': None, 'en': ''}
        it['instances'].append(frag)
        self.passes(g)
        for f in ('possible_goal(meat_production)', 'current_circumstances(meat_production)'):
            frag['premises'].append({'role': 'premise', 'formula': f, 'en': '…', 'status': 'supplied'})
        code, errors, out = run(g)
        head = '13292.137: practical_reasoning2 premises differ from walton.yml: '
        said = [e[len(head):] for e in errors if e.startswith(head)]
        self.assertEqual((code, len(said)), (1, 1), out)
        listed = ast.literal_eval(said[0])
        self.assertIsInstance(listed, list, said[0])
        self.assertEqual(listed, [('premise', 'current_circumstances(meat_production)'),
                                  ('premise', 'possible_goal(meat_production)')], said[0])

    # R17: verification.
    def test_r17_verification(self):
        # The revision is computed here as the contract states it (§9), not
        # by validate.py's own function.
        def rev(it):
            x = {k: v for k, v in it.items() if k not in ('adjudication', 'verified')}
            return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()
        with open(os.path.join(DOC, 'items.json'), encoding='utf-8') as fh:
            text = next(i['text'] for i in json.load(fh)['items'] if i['kialo_claim_id'] == '13292.25')
        tsha = hashlib.sha256(text.encode('utf-8')).hexdigest()

        def verify(it, **kw):
            it['verified'] = dict({'by': 'owner', 'date': '2026-11-30', 'item_rev': rev(it), 'text_sha256': tsha}, **kw)
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.25')
        verify(it)
        self.passes(g)
        it['adjudication']['reason'] += ' (checked again)'
        self.passes(g)  # the adjudication record is not the item's content
        it['literal'][0] += ' (edited)'
        self.fails(g, '13292.25', ['R17'], 'verify it again')
        # The claim's text changed since: the verification does not hold.
        g = copy.deepcopy(GOLD)
        verify(item(g, '13292.25'), text_sha256='0' * 64)
        self.fails(g, '13292.25', ['R17'], "verified on another text of the claim")
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.25')
        it['target']['actual']['formula'] = {'unresolved': 'which premise'}
        verify(it)
        self.fails(g, '13292.25', ['R17'], 'some of its values are unresolved')
        for bad in ({'date': '30 November'}, {'date': '2026-13-45'}, {'by': 'claude-opus'}, {'text_sha256': None}):
            with self.subTest(bad=bad):
                g = copy.deepcopy(GOLD)
                verify(item(g, '13292.25'), **bad)
                self.fails(g, '13292.25', ['R17'], 'needs by "owner" (D086), a date')

    def test_a_fragment_conclusion_that_names_an_unstated_variable(self):
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.137')
        frag = copy.deepcopy(environmental(g))
        frag.pop('by', None)
        frag.pop('label', None)
        frag.update(id=next_id(it), primary=False)
        frag['scheme'] = {'walton_id': 'practical_reasoning2', 'compendium': '22.1', 'wag_id': 'AS:practical_reasoning_goal',
                          'fit': 'fragment', 'confidence': 0.5, 'alternatives': []}
        frag['bindings']['A'] = {'unstated': 'the claim states the circumstances only'}
        frag['premises'] = [p for p in frag['premises'] if p['formula'].startswith('current_circumstances(')]
        frag['conclusion'] = {'formula': 'should_be_performed(A)', 'en': ''}
        it['instances'].append(frag)
        self.fails(g, '13292.137', ['R16'], 'whose conclusion names a variable it leaves unstated')

    def test_an_unknown_format(self):
        g = copy.deepcopy(GOLD)
        g['format'] = 'wag-annotation/3'
        code, errors, out = run(g)
        self.assertEqual(code, 1, out)
        self.assertIn("the file is in format 'wag-annotation/3'", out)

    # Item F (docs/c5-item-f.md, F): schemes the game does not play in C5.2.
    @staticmethod
    def plant_instance(it, scheme, bindings, premises, conclusion):
        iid = next_id(it)
        it['instances'].append({
            'id': iid, 'primary': False, 'bindings': bindings,
            'scheme': {'walton_id': scheme, 'compendium': None, 'wag_id': None, 'fit': 'reconstructed',
                       'confidence': 0.4, 'alternatives': []},
            'premises': [{'role': r, 'formula': f, 'en': f, 'status': 'supplied'} for r, f in premises],
            'conclusion': {'formula': conclusion, 'en': conclusion}})
        return iid

    def test_itemf_f_context_another_actors_action_in_a_bridge_from_agent(self):
        # F-context: a bridge carrying should_do(P,A) where the case record
        # gives A to another actor is refused (R14), whatever supports
        # should_do elsewhere.
        case = copy.deepcopy(CASE)
        case['actors'].append({'id': 'meat_tax_proponents', 'text': 'the proponents'})
        case['actions'].append({'id': 'switch_to_other_protein', 'actor': 'meat_tax_proponents', 'aliases': []})
        g = copy.deepcopy(GOLD)
        P_, A = 'governments', 'switch_to_other_protein'
        self.plant_instance(item(g, '13292.108'), 'bridge_from_agent', {'P': P_, 'A': A},
                            [('premise', f'should_do({P_},{A})'), ('premise', f'deliberating_agent({P_},{A})')],
                            f'should_be_performed({A})')
        self.fails(g, '13292.108', ['R14'], "which is meat_tax_proponents's action, not governments's", case=case)

    def test_itemf_g_unbound_end_and_means(self):
        # G-unbound: an instance of end_and_means_bad with X or Y unbound (or
        # blank) is refused, not read as a wildcard.
        for b in ({'Y': 'tax_revenue_reduced'}, {'X': '', 'Y': 'tax_revenue_reduced'},
                  {'X': 'meat_industry_harmed'}):
            g = copy.deepcopy(GOLD)
            X, Y = b.get('X', 'X'), b.get('Y', 'Y')
            self.plant_instance(item(g, '13292.108'), 'end_and_means_bad', b,
                                [('premise', f'means_to_end({X},{Y})'), ('premise', f'bad({Y})'),
                                 ('exception', f'means_good_outweighs({X},{Y})')], f'bad({X})')
            code, errors, out = run(g)
            self.assertEqual(code, 1, out)
            self.assertTrue(any(e.startswith('13292.108: ') for e in errors), out)
            if set(b) != {'X', 'Y'}:
                self.assertTrue(any(f"binds {sorted(b)} not ['X', 'Y']" in e for e in errors), out)


class Discussion(unittest.TestCase):
    """Cases RC1-RC9 (d086-first-gold.md §6; D096, annotation-records.md §13, R20)."""

    fails = Rules.fails
    passes = Rules.passes

    def test_rc1_the_discussions_instance_passes(self):
        g = copy.deepcopy(GOLD)
        plant_discussion(g)
        self.passes(g)

    def test_rc2_by_has_one_value(self):
        for value in ('the claim', True):
            with self.subTest(value=value):
                g = copy.deepcopy(GOLD)
                plant_discussion(g)['by'] = value
                self.fails(g, '13292.1', ['R16'], '.by is')

    def test_rc3_not_primary(self):
        g = copy.deepcopy(GOLD)
        ins = plant_discussion(g)
        own = primary(item(g, '13292.1'))
        own['primary'], ins['primary'] = False, True
        self.fails(g, '13292.1', ['R20'], 'is primary')

    def test_rc4_fit_reconstructed(self):
        for fit, rules in (('fragment', ['R20']), ('explicit', ['R20', 'R18'])):
            with self.subTest(fit=fit):
                g = copy.deepcopy(GOLD)
                plant_discussion(g)['scheme']['fit'] = fit
                self.fails(g, '13292.1', rules, 'R20 13292.1#')

    def test_rc5_no_explicit_premise(self):
        g = copy.deepcopy(GOLD)
        ins = plant_discussion(g)
        goal = next(pm for pm in ins['premises'] if pm['formula'].startswith('goal_of_agent('))
        goal['status'] = 'explicit'
        self.fails(g, '13292.1', ['R20'], 'explicit')

    def test_rc6_some_premise_cited(self):
        g = copy.deepcopy(GOLD)
        ins = plant_discussion(g)
        for pm in ins['premises']:
            if pm['status'] == 'inferred':
                pm['status'] = 'supplied'
                pm.pop('cite', None)
        self.fails(g, '13292.1', ['R20'], 'cites no claim')

    def test_rc7_concludes_its_claims_statement(self):
        g = copy.deepcopy(GOLD)
        plant_discussion(g, at='13292.2')
        self.fails(g, '13292.2', ['R20'], 'neither')

    def test_rc8_targeted(self):
        # A second instance by the discussion at the thesis that no item targets.
        g = copy.deepcopy(GOLD)
        thesis = item(g, '13292.1')
        extra = copy.deepcopy(plant_discussion(g, retarget=None))
        extra['id'] = next_id(thesis)
        thesis['instances'].append(extra)
        self.fails(g, '13292.1', ['R20'], f'{extra["id"]} is by the discussion, but no item targets it')

    def test_rc8_targeted_planted_on_another_claim(self):
        g = copy.deepcopy(GOLD)
        plant_discussion(g, at='13292.7', retarget=None)
        self.fails(g, '13292.7', ['R20'], 'no item')

    def test_rc9_not_citable_through_its_claim(self):
        g = copy.deepcopy(GOLD_BM)
        ins = plant_discussion(g)
        goal = next(pm['formula'] for pm in ins['premises'] if pm['formula'].startswith('goal_of_agent('))
        citer = next(pm for x in item(g, '13292.104')['instances'] for pm in x['premises'] if pm['formula'] == goal)
        citer['status'], citer['cite'] = 'inferred', '13292.1'
        self.fails(g, '13292.104', ['R20'], 'only the discussion')
        # Citing another claim of the discussion for it stays R19's: no R20 error.
        citer['cite'] = '13292.108'
        code, errors, out = run(g)
        self.assertFalse([e for e in errors if ' R20 ' in e], out)


class DiscussionReview(unittest.TestCase):
    """R20 after the independent review of D096's application: the halves of its conclusion rule, RC9's
    allowed citation, a target through other_kialo_parents, and cases RC18, RC19 and RC21
    (d086-first-gold.md §6)."""

    def environmental(self, g):
        return next(i for i in item(g, '13292.1')['instances'] if i.get('by') == 'the discussion')

    def at_13292_7(self, g):
        """The environmental argument, by the discussion, at 13292.7 (whose statement is the
        negation of the thesis's), targeted by 13292.5."""
        x = copy.deepcopy(self.environmental(g))
        x['id'] = '13292.7#9'
        item(g, '13292.7')['instances'].append(x)
        t = item(g, '13292.5')['target']['actual']
        t['claim'], t['instance'] = '13292.7', '13292.7#9'
        return x

    def test_rc7_its_claims_statement_negated(self):
        # At the thesis (statement S), a reconstruction concluding ¬S: 13292.7#1 by the discussion.
        g = copy.deepcopy(GOLD)
        x = copy.deepcopy(primary(item(g, '13292.7')))
        x.update(id='13292.1#9', primary=False, by='the discussion')
        x['scheme']['fit'] = 'reconstructed'
        for pm in x['premises']:
            if pm['status'] == 'explicit':
                pm['status'], pm['cite'] = 'inferred', '13292.7'
        item(g, '13292.1')['instances'].append(x)
        t = item(g, '13292.33')['target']['actual']
        t['claim'], t['instance'] = '13292.1', '13292.1#9'
        code, errors, out = run(g)
        self.assertEqual((code, errors), (0, []), out)

    def test_rc7_what_a_negated_statement_negates(self):
        g = copy.deepcopy(GOLD)
        self.at_13292_7(g)
        code, errors, out = run(g)
        self.assertEqual((code, errors), (0, []), out)

    def test_rc9_citing_the_claim_for_a_formula_of_its_own_instance(self):
        g = copy.deepcopy(GOLD)
        other = item(g, '13292.204')['instances'][0]
        other['premises'].append({'role': 'premise', 'formula': 'should_be_performed(tax_meat)', 'en': 'x',
                                  'status': 'inferred', 'cite': '13292.1'})
        code, errors, out = run(g)
        self.assertEqual((code, errors), (0, []), out)
        other['premises'][-1]['formula'] = 'current_circumstances(meat_production_and_consumption_harm_environment)'
        code, errors, out = run(g)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("13292.204: R20 13292.204#1's premise current_circumstances(", errors[0])

    def test_a_target_through_other_kialo_parents(self):
        g = copy.deepcopy(GOLD)
        x = copy.deepcopy(self.environmental(g))
        x['id'] = '13292.121#9'
        item(g, '13292.121')['instances'].append(x)
        code, errors, out = run(g)
        self.assertEqual(errors, ['13292.121: R20 13292.121#9 is by the discussion, but no item targets it: a '
                                  'reconstruction is recorded for the claims that answer it'], out)
        entry = item(g, '13292.180')['target']['other_kialo_parents'][0]
        entry.update(instance='13292.121#9', part='conclusion', formula='should_be_performed(tax_meat)', role='rebuttal',
                     cq=None, polarity='against')
        code, errors, out = run(g)
        self.assertEqual((code, errors), (0, []), out)

    def test_rc18_a_reconstruction_cites_anothers_claim(self):
        g = copy.deepcopy(GOLD)
        x = self.at_13292_7(g)
        for pm in x['premises']:
            if pm.get('cite') == '13292.108':
                pm['cite'] = '13292.1'
        code, errors, out = run(g)
        self.assertEqual(code, 1, out)
        self.assertEqual(errors, ["13292.7: R20 13292.7#9's premise current_circumstances(meat_production_and_consumption_"
                                  "harm_environment) cites 13292.1, but only the discussion's instance of 13292.1 has it: a "
                                  "reconstruction is not a claim; cite the claim that states it, or mark it supplied"], out)

    def test_rc19_only_its_own_claim_targets_it(self):
        g = copy.deepcopy(GOLD)
        x = copy.deepcopy(self.environmental(g))
        x['id'] = '13292.7#9'
        item(g, '13292.7')['instances'].append(x)
        item(g, '13292.7')['target']['actual'] = dict(item(g, '13292.7')['target']['actual'], claim='13292.7',
                                                      instance='13292.7#9')
        code, errors, out = run(g)
        self.assertEqual(code, 1, out)
        self.assertIn('13292.7: R20 13292.7#9 is by the discussion, but no item targets it: a reconstruction is '
                      'recorded for the claims that answer it', errors)

    def test_rc21_a_character_go_does_not_take_for_space(self):
        g = copy.deepcopy(GOLD)
        self.environmental(g)['conclusion']['formula'] += '\x1c'
        code, errors, out = run(g)
        self.assertEqual(code, 1, out)
        self.assertIn('13292.1: practical_reasoning2 conclusion differs', errors)


class English(unittest.TestCase):
    """R21: a gold's English follows walton.yml's templates (cases EN1-EN7, d086-first-gold.md §6; the
    independent review of D040-D071-D097's application, W6)."""
    INTERFERENCE = 19  # 17 causal instances' exceptions and the conclusions of 13292.182's and .198's Other

    def r21(self, errors):
        return [e for e in errors if ': R21 ' in e]

    def test_en1_the_gold_passes(self):
        code, errors, out = run(GOLD, english=False)
        self.assertEqual((code, errors), (0, []), out)
        self.assertIn('R21 the gold\'s English', out)

    def test_en2_a_word_changed(self):
        g = copy.deepcopy(GOLD)
        ex = next(p for p in primary(item(g, '13292.9'))['premises'] + item(g, '13292.9')['instances'][1]['premises']
                  if p['formula'].startswith('interference('))
        ex['en'] = ex['en'].replace('keeps, or would keep,', 'keeps')
        code, errors, out = run(g, english=False)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(errors), 1, errors)
        self.assertRegex(errors[0], r"^13292\.9: R21 13292\.9#\d's English for interference\(")
        self.assertIn("not walton.yml's template filled with the lexicon: \"Another causal factor", errors[0])

    def test_en3_a_template_changed_and_the_gold_left_as_it_was(self):
        # The review's mutation: walton.yml's interference/2 changed in a copy of the inputs validate.py reads.
        with tempfile.TemporaryDirectory() as root:
            for rel in ('docs/kialo-batch2/validate.py', 'docs/kialo-batch2/gojson.py', 'docs/kialo-batch2/lexicon.json', 'docs/kialo-batch2/items.json',
                        'docs/kialo-batch2/case.json', 'docs/scheme-registry/walton-clean/walton.yml',
                        'docs/scheme-registry/walton-clean/id-migrations.json', 'docs/scheme-registry/links.json',
                        'docs/scheme-registry/walton-clean/changes.json', 'wag/data/annotation/retired.json',
                        'wag/data/annotation/positions.json', 'wag/data/nascq/schemes.json',
                        'wag/data/nascq/critical_questions.json', 'wag/data/nascq/edges.json'):
                os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
                with open(os.path.join(REPO, rel), 'rb') as src, open(os.path.join(root, rel), 'wb') as dst:
                    dst.write(src.read())
            w = os.path.join(root, 'docs/scheme-registry/walton-clean/walton.yml')
            with open(w, encoding='utf-8') as fh:
                text = fh.read()
            old = 'interference/2: "Another causal factor in this case keeps, or would keep, %s from bringing about %s."'
            self.assertEqual(text.count(old), 1)
            with open(w, 'w', encoding='utf-8') as fh:
                fh.write(text.replace(old, 'interference/2: "Something keeps %s from being brought about by %s."'))
            gpath = os.path.join(root, 'gold.json')
            with open(gpath, 'w', encoding='utf-8') as fh:
                fh.write(json.dumps(GOLD, indent=1, ensure_ascii=False))
            r = subprocess.run([sys.executable, '-I', '-B', os.path.join(root, 'docs/kialo-batch2/validate.py'), gpath],
                               capture_output=True, text=True)
            errors = [line for line in r.stdout.splitlines() if ERROR.match(line)]
            self.assertEqual(r.returncode, 1, r.stdout)
            r21 = self.r21(errors)
            self.assertEqual(len(r21), self.INTERFERENCE, r21)
            self.assertTrue(all('English for interference(' in e for e in r21), r21)
            # --repin renews no pin while R21 fails.
            r = subprocess.run([sys.executable, '-I', '-B', os.path.join(root, 'docs/kialo-batch2/validate.py'), gpath,
                                '--repin'], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stdout)
            with open(gpath, encoding='utf-8') as fh:
                self.assertEqual(json.load(fh)['inputs'], GOLD['inputs'])

    def test_en4_a_negation_is_not_checked(self):
        g = copy.deepcopy(GOLD)
        c = primary(item(g, '13292.7'))['conclusion']
        self.assertEqual(c['formula'], '¬should_be_performed(tax_meat)')
        c['en'] = 'Governments should not tax meat.'
        code, errors, out = run(g, english=False)
        self.assertEqual((code, errors), (0, []), out)

    def test_en5_a_nested_formula_or_a_proposition_is_not_checked(self):
        g = copy.deepcopy(GOLD)
        ins = inst(g, '13292.224#1')
        nested = next(p for p in ins['premises'] if p['formula'].startswith('based_on_evidence('))
        nested['en'] = 'The study rests on evidence.'
        ins['conclusion']['en'] = 'Animal products cost the climate most.'
        code, errors, out = run(g, english=False)
        self.assertEqual((code, errors), (0, []), out)

    def test_en6_an_other_instances_conclusion_is_checked(self):
        g = copy.deepcopy(GOLD)
        c = item(g, '13292.182')['instances'][0]['conclusion']
        self.assertTrue(c['formula'].startswith('interference('))
        c['en'] = 'Iron supplements would stop it.'
        code, errors, out = run(g, english=False)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(errors), 1, errors)
        self.assertTrue(errors[0].startswith("13292.182: R21 13292.182#1's English for interference("), errors)

    def test_en7_a_file_that_is_not_a_gold(self):
        g = copy.deepcopy(GOLD)
        g['annotator'] = 'A'
        g.pop('inputs', None)
        for it in g['items']:
            it.pop('verification', None)
            it['target'].pop('accepted', None)  # a gold's field (D115)
        ex = next(p for p in primary(item(g, '13292.9'))['premises'] + item(g, '13292.9')['instances'][1]['premises']
                  if p['formula'].startswith('interference('))
        ex['en'] = 'Something else could stop it.'
        code, errors, out = run(g, english=False)
        self.assertEqual((code, errors), (0, []), out)
        # And the line that says what was checked does not name R21 or the pins, which were not
        # (the review of 13 December 2026, P2: it named them whatever the file).
        self.assertNotIn("R21 the gold's English", out)
        self.assertNotIn('and the pinned inputs, R17', out)
        self.assertIn('(not the adjudicated gold: R21 its English, the adjudication records and the pinned inputs '
                      'are not checked)', out)


class EnglishCoverage(unittest.TestCase):
    """R21's coverage and rendering (cases EN8-EN13, d086-first-gold.md §6; the independent review of
    D098 and R21, W1 and N3): every arity, role and status it reads, atoms with digits, formulas written
    with spaces, case and period, and templates filled as Go's language.Render fills them."""

    def planted(self, iid, formula, change, g=None):
        """The gold with the English of an instance's formula (a premise's or the conclusion) changed."""
        g = copy.deepcopy(GOLD) if g is None else g
        ins = inst(g, iid)
        pm = next(p for p in list(ins['premises']) + [ins['conclusion']] if p.get('formula') == formula)
        pm['en'] = change(pm['en'])
        return g

    def refused(self, g, iid, formula):
        code, errors, out = run(g, english=False)
        self.assertEqual(code, 1, out)
        r21 = [e for e in errors if ': R21 ' in e]
        self.assertTrue(any(f"R21 {iid}'s English for {formula} " in e for e in r21), errors)

    def word(self, en):
        return en.replace('is ', 'was ', 1) if 'is ' in en else en.replace(' ', '  ', 1)

    def test_en8_arity_one_and_three(self):
        for iid, f in (('13292.7#1', 'bad(food_less_affordable_for_poor)'),
                       ('13292.115#1', 'good(reduced_unhealthy_meat_consumption)'),
                       ('13292.61#1', 'would_bring_about(tax_meat,meat_production_and_consumption_harm_environment,reduced_meat_consumption)')):
            with self.subTest(formula=f):
                self.refused(self.planted(iid, f, lambda en: en.replace('would bring about', 'would cause').replace(' is ', ' was ')), iid, f)

    def test_en9_an_explicit_premise_and_an_assumption(self):
        for iid, f in (('13292.7#1', 'brings_about(tax_meat,food_less_affordable_for_poor)'),
                       ('13292.1#2', 'possible_bring_about(governments,tax_meat)')):
            with self.subTest(formula=f):
                self.refused(self.planted(iid, f, lambda en: en.rstrip('.') + ' indeed.'), iid, f)

    def test_en10_an_atom_with_digits(self):
        f = 'expert(nature_2020_external_cost_study,external_costs_of_food)'
        self.refused(self.planted('13292.224#1', f, lambda en: en.rstrip('.') + ' indeed.'), '13292.224#1', f)

    def test_en11_a_formula_written_with_spaces(self):
        g = copy.deepcopy(GOLD)
        ins = inst(g, '13292.7#1')
        pm = next(p for p in ins['premises'] if p['formula'] == 'brings_about(tax_meat,food_less_affordable_for_poor)')
        pm['formula'] = 'brings_about(tax_meat, food_less_affordable_for_poor)'
        pm['en'] = pm['en'].rstrip('.') + ' indeed.'
        self.refused(g, '13292.7#1', 'brings_about(tax_meat,food_less_affordable_for_poor)')

    def test_en12_case_and_period(self):
        f = 'brings_about(tax_meat,food_less_affordable_for_poor)'
        for name, change in (('case', lambda en: en[0].swapcase() + en[1:]), ('period', lambda en: en.rstrip('.'))):
            with self.subTest(change=name):
                self.refused(self.planted('13292.7#1', f, change), '13292.7#1', f)

    def test_en13_templates_filled_as_go_fills_them(self):
        with tempfile.TemporaryDirectory() as root:
            for rel in ('docs/kialo-batch2/validate.py', 'docs/kialo-batch2/gojson.py', 'docs/kialo-batch2/lexicon.json', 'docs/kialo-batch2/items.json',
                        'docs/kialo-batch2/case.json', 'docs/scheme-registry/walton-clean/walton.yml',
                        'docs/scheme-registry/walton-clean/id-migrations.json', 'docs/scheme-registry/links.json',
                        'docs/scheme-registry/walton-clean/changes.json', 'wag/data/annotation/retired.json',
                        'wag/data/annotation/positions.json', 'wag/data/nascq/schemes.json',
                        'wag/data/nascq/critical_questions.json', 'wag/data/nascq/edges.json'):
                os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
                with open(os.path.join(REPO, rel), 'rb') as src, open(os.path.join(root, rel), 'wb') as dst:
                    dst.write(src.read())
            w = os.path.join(root, 'docs/scheme-registry/walton-clean/walton.yml')
            with open(w, encoding='utf-8') as fh:
                text = fh.read()
            for old, new in (('would_bring_about/3: "Performing %s in %s would bring about %s."',
                              'would_bring_about/3: "%[3]s, from %[1]s then %s."'),
                             ('bad/1: "%s is bad."', 'bad/1: "%s is bad, 100%%."'),
                             ('good/1: "%s is good."', 'good/1: "%[0]s is good."')):
                self.assertEqual(text.count(old), 1, old)
                text = text.replace(old, new)
            with open(w, 'w', encoding='utf-8') as fh:
                fh.write(text)
            gpath = os.path.join(root, 'gold.json')
            with open(gpath, 'w', encoding='utf-8') as fh:
                fh.write(json.dumps(GOLD, indent=1, ensure_ascii=False))
            r = subprocess.run([sys.executable, '-I', '-B', os.path.join(root, 'docs/kialo-batch2/validate.py'), gpath],
                               capture_output=True, text=True)
            r21 = [line for line in r.stdout.splitlines() if ERROR.match(line) and ': R21 ' in line]
            lexicon = json.load(open(os.path.join(DOC, 'lexicon.json'), encoding='utf-8'))
            a, s_, b = (lexicon[x] for x in ('tax_meat', 'meat_production_and_consumption_harm_environment', 'reduced_meat_consumption'))
            # %[3]s, %[1]s, then %s: the argument after the first, as Go's Render takes it.
            self.assertTrue(any(f"'{b}', from '{a}' then '{s_}'." in e for e in r21), r21)
            # %% is a literal %.
            self.assertTrue(any('is bad, 100%."' in e and "100%%" not in e for e in r21), r21)
            # Render refuses %[0]s: nothing is checked for good/1.
            self.assertFalse(any('English for good(' in e for e in r21), r21)


class CiteNotText(unittest.TestCase):
    """RC23: a cite that is a list or an object is an R19 error, with no traceback."""

    def test_rc23(self):
        for bad in (['13292.7'], {'claim': '13292.7'}):
            with self.subTest(cite=bad):
                g = copy.deepcopy(GOLD)
                pm = next(p for it in g['items'] for ins in it['instances'] for p in ins['premises']
                          if p.get('status') == 'inferred' and isinstance(p.get('cite'), str))
                pm['cite'] = bad
                code, errors, out = run(g)
                self.assertEqual(code, 1, out)
                self.assertNotIn('Traceback', out)
                self.assertTrue(any(': R19 ' in e for e in errors), errors)

class SourceShape(unittest.TestCase):
    """Cases SC1-SC6 (docs/d086-first-gold.md §6; F5 of the external review of
    exchange 3, ChatGPT's patch 03 with the check's changes): items.json is
    read whole before any rule; a malformed one is refused with one line
    naming the claim and the field, exit 1, no traceback. Each case is tried
    at the thesis and at a later claim (the check's planted defect 03-d,
    checking the first item only, survived the patch's own test), with the
    falsy values too (03-b, reading "", 0, false or {} as empty, survived)."""

    CLAIMS = ('13292.1', '13292.115')  # the thesis, and a later claim (the sixth)
    NON_LISTS = ('not a list', 1, True, {'claim_id': '13292.11'}, '', 0, False, {})

    def refused(self, items, line):
        code, errors, out = run(copy.deepcopy(GOLD), items=items, english=False)
        self.assertEqual(code, 1, out)
        self.assertNotIn('Traceback', out)
        self.assertEqual(errors, [line], out)

    def accepted(self, items, gold=None):
        code, errors, out = run(gold or copy.deepcopy(GOLD), items=items, english=False)
        self.assertEqual((code, errors), (0, []), out)
        self.assertNotIn('Traceback', out)

    def source(self, cid, field, value, drop=False):
        items = copy.deepcopy(ITEMS)
        it = next(i for i in items['items'] if i['kialo_claim_id'] == cid)
        if drop:
            del it[field]
        else:
            it[field] = value
        return items

    def test_sc0_both_claims_are_items_with_every_field(self):
        # The cases' claims: 13292.1 is the thesis (no Kialo parent), 13292.115 the sixth item.
        ids = [i['kialo_claim_id'] for i in ITEMS['items']]
        self.assertEqual((ids[0], ids[5]), self.CLAIMS)
        for it in ITEMS['items'][:6:5]:
            self.assertTrue(all(k in it for k in ('kialo_parents', 'ancestors', 'siblings', 'children')))
        self.assertEqual(ITEMS['items'][0]['kialo_parents'], [])

    def test_sc1_a_context_field_that_is_not_a_list(self):
        for cid in self.CLAIMS:
            for field in ('ancestors', 'siblings', 'children'):
                for value in self.NON_LISTS:
                    with self.subTest(claim=cid, field=field, value=value):
                        self.refused(self.source(cid, field, value), f'{cid}: in items.json, {field} is not a list')

    def test_sc2_a_context_field_null_or_absent(self):
        for cid in self.CLAIMS:
            for field in ('ancestors', 'siblings', 'children'):
                for drop in (False, True):
                    with self.subTest(claim=cid, field=field, absent=drop):
                        self.accepted(self.source(cid, field, None, drop=drop))

    def test_sc3_kialo_parents_absent_null_or_not_a_list(self):
        for cid in self.CLAIMS:
            for value in (None, 'absent') + self.NON_LISTS:
                with self.subTest(claim=cid, value=value):
                    items = self.source(cid, 'kialo_parents', value, drop=value == 'absent')
                    self.refused(items, f'{cid}: in items.json, kialo_parents is not a list of its Kialo parents (the thesis has [])')

    def test_sc4_a_kialo_parent_that_is_not_one(self):
        good = {'claim_id': '13292.1', 'relation': 'pro', 'location_id': '13292.999'}
        bad = ['13292.1', None]
        for key in ('claim_id', 'relation'):
            for v in ('absent', None, 3):
                e = dict(good)
                if v == 'absent':
                    del e[key]
                else:
                    e[key] = v
                bad.append(e)
        for entry in bad:
            with self.subTest(entry=entry):
                # 13292.115's own parent first, the bad entry second: the entry is named by its place.
                items = copy.deepcopy(ITEMS)
                it = next(i for i in items['items'] if i['kialo_claim_id'] == '13292.115')
                self.assertEqual(len(it['kialo_parents']), 1)
                it['kialo_parents'].append(entry)
                self.refused(items, '13292.115: in items.json, kialo_parents entry 2 is not a Kialo parent '
                                    '(an object with a text claim_id and relation)')

    def test_sc5_the_items_and_their_ids_and_texts(self):
        whole = [({'discussion': ITEMS['discussion']}, 'items.json: its items are not a list of objects'),
                 ({'discussion': ITEMS['discussion'], 'items': {}}, 'items.json: its items are not a list of objects'),
                 ([], 'items.json: its items are not a list of objects'),
                 (dict(ITEMS, items=ITEMS['items'] + ['13292.999']), 'items.json: its items are not a list of objects')]
        for items, line in whole:
            with self.subTest(items=str(items)[:60]):
                self.refused(items, line)
        for value in ('absent', 7, '\t ', None):
            with self.subTest(id=value):
                items = self.source('13292.115', 'kialo_claim_id', value, drop=value == 'absent')
                self.refused(items, 'items.json: item 6 has no kialo_claim_id')
        items = copy.deepcopy(ITEMS)
        items['items'][5]['kialo_claim_id'] = '13292.1'
        self.refused(items, 'items.json: two items are 13292.1')
        for value in ('absent', 7, None):
            with self.subTest(text=value):
                items = self.source('13292.115', 'text', value, drop=value == 'absent')
                self.refused(items, '13292.115: in items.json, its text is not a text')

    def test_sc5b_an_items_json_that_is_not_json(self):
        # Added with the code (not in the cases written before it): a file that is not JSON is said.
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'items.json')
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write('{"items": [')
            r = subprocess.run([sys.executable, '-I', '-B', os.path.join(DOC, 'validate.py'), '--items', path],
                               capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertNotIn('Traceback', r.stdout + r.stderr)
        self.assertTrue(r.stdout.startswith('ERRORS (1):\nitems.json: is not JSON ('), r.stdout)

    def test_sc6_an_entry_that_is_not_a_claim_is_skipped(self):
        # CT16's dataset, as validate.py reads it: 13292.25#1's inferred premise cites 13292.888888,
        # a claim only a sibling lists, beside an entry that is not a claim.
        g = copy.deepcopy(GOLD)
        pm = next(p for p in inst(g, '13292.25#1')['premises'] if p.get('status') == 'inferred')
        self.assertEqual(pm['cite'], '13292.7')
        pm['cite'] = '13292.888888'
        code, errors, out = run(copy.deepcopy(g), english=False)
        self.assertEqual(code, 1, out)
        self.assertTrue(errors and all(e.startswith('13292.25: R19 ') for e in errors), out)
        items = copy.deepcopy(ITEMS)
        it = next(i for i in items['items'] if i['kialo_claim_id'] == '13292.115')
        it['siblings'] = ['junk', {'claim_id': '13292.888888'}] + it['siblings']
        self.accepted(items, gold=g)

    def test_sc12_items_names_as_written(self):
        # Both tools read items.json's names as written (Go read them through structs, in any case).
        lone = copy.deepcopy(ITEMS)
        lone['Items'] = lone.pop('items')
        self.refused(lone, 'items.json: its items are not a list of objects')
        for spelt in ('KIALO_CLAIM_ID', '\u212aialo_claim_id'):  # the second with a Kelvin sign
            with self.subTest(id=spelt):
                items = copy.deepcopy(ITEMS)
                items['items'][5][spelt] = items['items'][5].pop('kialo_claim_id')
                self.refused(items, 'items.json: item 6 has no kialo_claim_id')
        items = copy.deepcopy(ITEMS)
        items['items'][5]['Text'] = items['items'][5].pop('text')
        self.refused(items, '13292.115: in items.json, its text is not a text')
        # Two spellings of one member in one object: refused, as Go's canonicalNames refuses them.
        for where, name, value, line in (
                (None, 'item\u017f', [], "items.json: member 'item\u017f' is another spelling of 'items'"),
                (None, 'DISCUSSION', {}, "items.json: member 'DISCUSSION' is another spelling of 'discussion'"),
                (5, 'TEXT', 'b', "items.json: item 6: member 'TEXT' is another spelling of 'text'"),
                (5, 'Kialo_Claim_Id', '13292.3',
                 "items.json: item 6: member 'Kialo_Claim_Id' is another spelling of 'kialo_claim_id'"),
                (5, '\u212aialo_claim_id', '13292.3',  # with a Kelvin sign, which Go folds to k
                 "items.json: item 6: member '\u212aialo_claim_id' is another spelling of 'kialo_claim_id'")):
            with self.subTest(member=name):
                items = copy.deepcopy(ITEMS)
                (items if where is None else items['items'][where])[name] = value
                self.refused(items, line)
        # Go folds no rune but K and \u017f to an ASCII letter: \u00df is not ss, so discu\u00dfion is a member of its own.
        items = copy.deepcopy(ITEMS)
        items['discu\u00dfion'] = {}
        self.accepted(items)

    def json_with(self, raw_member=None, **at):
        """items.json as ASCII JSON text (a lone surrogate written as its escape), with a member no
        rule reads first in its object (raw JSON text), and the sixth item's fields set (at)."""
        items = copy.deepcopy(ITEMS)
        items['items'][5].update(at)
        text = json.dumps(items, ensure_ascii=True)
        self.assertTrue(text.startswith('{"discussion"'))
        return (('{' + raw_member + ', ' + text[1:]) if raw_member else text).encode('ascii')

    def test_sc15_json_as_go_reads_it(self):
        # A member given twice in one object: refused (Go's checkedJSON; Python kept the last).
        items = copy.deepcopy(ITEMS)
        items['items'][5]['text'] = '@@'
        items['items'][5]['kialo_parents'][0]['relation'] = '@@'
        text = json.dumps(items, ensure_ascii=True)
        for twice, line in (('{"items": [], ' + text[1:], "items.json: gives the member 'items' twice in one object"),
                            (text.replace('"text": "@@"', '"text": "a", "text": "b"'),
                             "items.json: gives the member 'text' twice in one object"),
                            (text.replace('"relation": "@@"', '"relation": "pro", "relation": "con"'),
                             "items.json: gives the member 'relation' twice in one object"),
                            (self.json_with('"x\\ud800": 1, "x\\udc00": 2').decode(),
                             "items.json: gives the member 'x\ufffd' twice in one object"),
                            (self.json_with('"x\\ufffd": 1, "x\\udbff": 2').decode(),
                             "items.json: gives the member 'x\ufffd' twice in one object")):
            with self.subTest(twice=line):
                self.refused(twice.encode('ascii'), line)
        # NaN and Infinity are not JSON: refused (Python read them).
        for value in ('NaN', 'Infinity', '-Infinity'):
            with self.subTest(value=value):
                self.refused(self.json_with(f'"x": {value}'), f'items.json: is not JSON ({value} is not a JSON value)')
        # An integer of 5,000 digits, and nesting 10,000 deep (Go's bound), in a member no rule reads:
        # read (Python refused the first, beyond its 4,300 digits, and its C reader stops short of the
        # second, how short by version: 994 levels in 3.11, about 9,997 in 3.12 and 9,998 in 3.13; Go reads both).
        self.accepted(self.json_with('"x": ' + '7' * 5000))
        self.accepted(self.json_with('"x": ' + '[' * 9999 + ']' * 9999))
        # One level deeper, and nested 20,000 deep: refused, one line, as Go refuses them (the second
        # raised RecursionError).
        for depth in (10000, 20000):
            with self.subTest(depth=depth + 1):
                self.refused(self.json_with('"x": ' + '[' * depth + ']' * depth),
                             'items.json: is nested deeper than Go reads, 10,000 levels')
        # A bracket in a text is no nesting.
        self.accepted(self.json_with('"x": "' + '[' * 20000 + '"'))
        # A lone surrogate escape is read as U+FFFD, as Go reads it: in a text, read; in an id whose
        # item is refused, the line says it (both raised UnicodeEncodeError); and two ids that differ
        # only there are one id given twice.
        self.accepted(self.json_with(text=ITEMS['items'][5]['text'] + '\udc80'))
        code, _, out = run(copy.deepcopy(GOLD), items=self.json_with(kialo_claim_id='13292.115\ud800', text=7),
                           english=False)
        self.assertEqual((code, out), (1, 'ERRORS (1):\n13292.115\ufffd: in items.json, its text is not a text\n'))
        items = copy.deepcopy(ITEMS)
        items['items'][0]['kialo_claim_id'], items['items'][5]['kialo_claim_id'] = '13292.1\ud800', '13292.1\udbff'
        self.refused(json.dumps(items, ensure_ascii=True).encode('ascii'), 'items.json: two items are 13292.1\ufffd')

    def test_sc16_ids_as_both_tools_read_them(self):
        # Blank as Go trims it (strings.TrimSpace): U+00A0 alone, U+3000 alone. Refused.
        for blank in ('\u00a0', '\u3000', '\t\u3000 '):
            with self.subTest(id=blank):
                self.refused(self.source('13292.115', 'kialo_claim_id', blank), 'items.json: item 6 has no kialo_claim_id')
        # U+001C, which Go keeps (Python's strip() takes it out), and " 13292.1" beside "13292.1"
        # (an id is trimmed only to see that it is blank): read, each, so the gold's ids then differ.
        for cid in ('\x1c', ' 13292.1'):
            with self.subTest(id=cid):
                code, errors, out = run(copy.deepcopy(GOLD), items=self.source('13292.115', 'kialo_claim_id', cid),
                                        english=False)
                self.assertEqual(code, 1, out)
                self.assertNotIn('Traceback', out)
                self.assertFalse([e for e in errors if e.startswith('items.json: ')], out)
                self.assertIn('items not in items.json order or count differs: 50', out)
        # A file that is not UTF-8: refused, one line (Go: "JSON is not valid UTF-8").
        self.refused(self.json_with().replace(b'"13292.115"', b'"13292.115\xff"', 1), 'items.json: is not UTF-8')


class ThesisTextAndIds(unittest.TestCase):
    """Cases SC17-SC23 (docs/d086-first-gold.md §6; the independent check of L and K2, E1, N8, W1, N1
    and W2): the discussion's thesis is read by its name as written, and is the one claim with no Kialo
    parent; a character that is not ASCII outside the strings is refused on any Python; the text is read
    once from left to right; ids and digests are read whole."""
    refused, accepted, source, json_with = SourceShape.refused, SourceShape.accepted, SourceShape.source, SourceShape.json_with
    NONE = 'items.json: its discussion names no thesis (thesis_claim_id): a batch made from Kialo names it'

    def disc(self, discussion, drop=False):
        items = copy.deepcopy(ITEMS)
        if drop:
            del items['discussion']
        else:
            items['discussion'] = discussion
        return items

    def test_sc17_two_spellings_of_the_thesis(self):
        self.refused(self.disc(dict(ITEMS['discussion'], Thesis_Claim_Id='13292.115')),
                     "items.json: its discussion: member 'Thesis_Claim_Id' is another spelling of 'thesis_claim_id'")

    def test_sc18_a_lone_spelling_and_values_of_another_type(self):
        base = {k: v for k, v in ITEMS['discussion'].items() if k != 'thesis_claim_id'}
        for name in ('THESIS_CLAIM_ID', 'theſis_claim_id'):
            with self.subTest(name=name):
                self.refused(self.disc(dict(base, **{name: '13292.1'})), self.NONE)
        for d in ('13292.1', ['13292.1'], 3, True):
            with self.subTest(discussion=d):
                self.refused(self.disc(d), 'items.json: its discussion is not an object')
        for v in (3, ['13292.1'], {'id': '13292.1'}, True):
            with self.subTest(thesis=v):
                self.refused(self.disc(dict(base, thesis_claim_id=v)), "items.json: its discussion's thesis_claim_id is not a text")

    def test_sc19_only_the_named_thesis_has_no_kialo_parent(self):
        code, errors, out = run(copy.deepcopy(GOLD), items=self.source('13292.115', 'kialo_parents', []), english=False)
        self.assertEqual(code, 1, out)
        self.assertNotIn('Traceback', out)
        self.assertEqual(errors, ['13292.115: in items.json, kialo_parents is [], but the thesis the discussion names is '
                                  '13292.1: only the thesis has no Kialo parent'], out)
        code, errors, out = run(copy.deepcopy(GOLD), items=self.disc(dict(ITEMS['discussion'], thesis_claim_id='13292.115')),
                                english=False)
        self.assertEqual(code, 1, out)
        self.assertNotIn('Traceback', out)
        self.assertEqual(errors, ['13292.1: in items.json, kialo_parents is [], but the thesis the discussion names is '
                                  '13292.115: only the thesis has no Kialo parent',
                                  '13292.115: in items.json, the thesis the discussion names has a Kialo parent'], out)

    def test_sc20_a_batch_that_names_no_thesis(self):
        base = {k: v for k, v in ITEMS['discussion'].items() if k != 'thesis_claim_id'}
        for items in (self.disc(base), self.disc(dict(base, thesis_claim_id=None)), self.disc(dict(base, thesis_claim_id='')),
                      self.disc(dict(base, thesis_claim_id=' 　')), self.disc(None), self.disc(None, drop=True)):
            with self.subTest(discussion=items.get('discussion', 'absent')):
                self.refused(items, self.NONE)

    def pythons(self):
        """This Python and the others installed of 3.11, 3.12 and 3.13 (CI has one)."""
        out = [sys.executable]
        for v in ('3.11', '3.12', '3.13'):
            p = shutil.which('python' + v)
            if p and os.path.realpath(p) not in {os.path.realpath(x) for x in out}:
                out.append(p)
        return out

    def test_sc21_not_ascii_outside_a_string_on_every_python(self):
        text = json.dumps(ITEMS, ensure_ascii=True)
        member = lambda raw: ('{' + raw + ', ' + text[1:]).encode('utf-8')
        files = {'U+0662': [member('"x": ' + '[' * n + '1٢' + ']' * n) for n in (1000, 9999)],
                 'U+00A0': [member('"x": 1')],
                 'U+FEFF': [b'\xef\xbb\xbf' + text.encode('ascii')]}
        for python in self.pythons():
            for char, raws in files.items():
                for raw in raws:
                    with self.subTest(python=python, char=char, size=len(raw)):
                        code, errors, out = run(copy.deepcopy(GOLD), items=raw, english=False, python=python)
                        self.assertEqual(code, 1, out)
                        self.assertNotIn('Traceback', out)
                        self.assertEqual(errors, [f'items.json: is not JSON ({char} outside a string)'], out)

    def test_sc22_the_text_read_once(self):
        # An unterminated string of 128 KB of escaped quotes: refused at once (the old reading took a
        # time that grew with the square of its length, about a minute here).
        raw = b'{"discussion": {"thesis_claim_id": "13292.1"}, "items": [{"text": "' + b'\\"' * (64 * 1024)
        start = time.monotonic()
        code, errors, out = run(copy.deepcopy(GOLD), items=raw, english=False)
        self.assertLess(time.monotonic() - start, 15)
        self.assertEqual(code, 1, out)
        self.assertNotIn('Traceback', out)
        self.assertEqual(len(errors), 1, out)
        self.assertTrue(errors[0].startswith('items.json: is not JSON (Unterminated string'), out)
        # A text with an escaped quote and then 10,001 opening brackets: no nesting, read.
        self.accepted(self.json_with(text='he said " ' + '[' * 10001))

    def test_an2_the_file_checked_read_as_go_reads_it(self):
        # Case AN2: the gold (or an annotator's file) validate.py checks is read as Go reads an annotation
        # file: JSON as Go reads it, its items and format by their names as written, one line, no traceback.
        text = json.dumps(GOLD, ensure_ascii=True)
        for raw, why in (('{"items": [], ' + text[1:], "gives the member 'items' twice in one object"),
                         (text[:-1] + ', "x": NaN}', 'is not JSON (NaN is not a JSON value)'),
                         ('{"Items": [], ' + text[1:], "member 'Items' is another spelling of 'items'"),
                         (text[:-1] + ', "x": 1}', 'is not JSON (U+00A0 outside a string)'),
                         ('[' * 10001 + ']' * 10001, 'is nested deeper than Go reads, 10,000 levels'),
                         ('[]', 'is not an object')):
            with self.subTest(why=why):
                with tempfile.TemporaryDirectory() as d:
                    path = os.path.join(d, 'gold.json')
                    with open(path, 'wb') as fh:
                        fh.write(raw.encode('utf-8'))
                    r = subprocess.run([sys.executable, '-I', '-B', os.path.join(DOC, 'validate.py'), path],
                                       capture_output=True, text=True)
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertNotIn('Traceback', r.stdout + r.stderr)
                self.assertEqual(r.stdout, f'ERRORS (1):\ngold.json: {why}\n')
        # A lone surrogate escape in a note is read as U+FFFD, as Go reads it: the gold is checked as usual.
        g = copy.deepcopy(GOLD)
        text = json.dumps(g, ensure_ascii=True).replace('"annotator": "gold"', '"annotator": "gold", "x": "a\\ud800"', 1)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'gold.json')
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write(text)
            r = subprocess.run([sys.executable, '-I', '-B', os.path.join(DOC, 'validate.py'), path], capture_output=True, text=True)
        self.assertNotIn('Traceback', r.stdout + r.stderr)
        self.assertTrue(r.stdout.startswith('items 50'), r.stdout)

    def test_sc23_an_instance_id_ending_in_a_newline(self):
        g = json.loads(json.dumps(GOLD).replace('"13292.1#2"', '"13292.1#2\\n"'))
        code, errors, out = run(g, english=False)
        self.assertEqual(code, 1, out)
        self.assertNotIn('Traceback', out)
        self.assertTrue(any(' R12 ' in e or ': R12' in e for e in errors), out)
        self.assertTrue(any('R13' in e for e in errors), out)


class RenamedLinks(unittest.TestCase):
    """Cases MG1-MG5 (d086-first-gold.md §6): R2 reads links.json as the catalogue does, a link's id
    through id-migrations.json and its formulas through the cleaning's edits of that scheme
    (changes.json), so that a link that keeps an upstream id or a misspelt predicate asks its
    questions where walton.yml has the formulas."""

    # popular_practice (5): its link keeps popular_practise, and its CQ1 the predicate popular_practise.
    PP = {'number': '5', 'bindings': {'A': 'meat_production'},
          'premises': [('premise', 'popular_practice(meat_production)'), ('premise', 'to_think_acceptable(meat_production)'),
                       ('assumption', 'have_grounds_think(meat_production)')],
          'conclusion': 'acceptable_in_case(meat_production)'}
    # exceptional (56): its link keeps exeptional; CQ1 at case_exception(R,X). Since change 6 (D104) every formula
    # names the rule R, and all but the major premise the case X; CQ2 asks the assumption exception_backed(R,X), which
    # replaced the duplicated case_exception(A), and CQ3 the premise case_exception(R,X), as CQ1 does.
    EX = {'number': '56', 'bindings': {'R': 'tax_meat', 'X': 'meat_production'},
          'premises': [('premise', 'waivable_for_exceptions(tax_meat)'),
                       ('premise', 'case_exception(tax_meat,meat_production)'),
                       ('assumption', 'exception_backed(tax_meat,meat_production)')],
          'conclusion': 'rule_waived(tax_meat,meat_production)'}

    # ad_hominem (42): its assumptions attack_well_supported and character_relevant have no arguments; links.json
    # maps 42 CQ2 to the second, misspelt character_revelant (case MG10).
    AH = {'number': '42', 'bindings': {'A': 'meat_production', 'S': 'tax_meat'},
          'premises': [('premise', 'bad_character(meat_production)'), ('assumption', 'attack_well_supported'),
                       ('assumption', 'character_relevant'), ('exception', 'stronger_than_character(tax_meat)')],
          'conclusion': 'bad_not_accepted(meat_production,tax_meat)'}

    def reply(self, wid, shape, formula, kind, cq, part='premise'):
        """The gold with a secondary instance 13292.2#4 of a scheme coded wid, and 13292.141 a reply of
        that kind, naming that question, at one of its formulas (premise-side unless part says)."""
        g = copy.deepcopy(GOLD)
        item(g, '13292.2')['instances'].append({
            'id': '13292.2#4', 'primary': False,
            'scheme': {'walton_id': wid, 'compendium': shape['number'], 'wag_id': None, 'fit': 'reconstructed',
                       'confidence': 0.5, 'alternatives': []},
            'label': 'case MG', 'bindings': shape['bindings'],
            'premises': [{'role': r, 'formula': f, 'en': 'x', 'status': 'explicit'} for r, f in shape['premises']],
            'conclusion': {'formula': shape['conclusion'], 'en': 'x'}})
        r = item(g, '13292.141')
        r['target']['actual'] = {'claim': '13292.2', 'instance': '13292.2#4', 'part': part, 'formula': formula}
        r['role']['kind'], r['role']['cq'] = kind, cq
        return g

    def accepted(self, g):
        code, errors, out = run(g)
        self.assertEqual((code, errors), (0, []), out)

    def refused(self, g, text):
        code, errors, out = run(g)
        self.assertEqual(code, 1, out)
        self.assertTrue(errors and all(e.startswith('13292.141: R2 ') for e in errors), out)
        self.assertTrue(any(text in e for e in errors), out)

    def test_mg1_answers_at_a_renamed_link(self):
        self.accepted(self.reply('popular_practice', self.PP, 'popular_practice(meat_production)', 'cq_answer', '5 CQ1'))
        self.accepted(self.reply('popular_practice', self.PP, 'have_grounds_think(meat_production)', 'cq_answer', '5 CQ2'))

    def test_mg2_an_attack_where_the_book_asks_a_question(self):
        self.refused(self.reply('popular_practice', self.PP, 'popular_practice(meat_production)', 'premise_attack', None),
                     "R2 target popular_practice(meat_production) of popular_practice has CQs ['5 CQ1'] but kind=premise_attack")

    def test_mg3_the_exceptional_case(self):
        self.accepted(self.reply('exceptional', self.EX, 'case_exception(tax_meat,meat_production)', 'cq_answer', '56 CQ1'))
        self.refused(self.reply('exceptional', self.EX, 'case_exception(tax_meat,meat_production)', 'premise_attack', None),
                     "R2 target case_exception(tax_meat,meat_production) of exceptional has CQs ['56 CQ1', '56 CQ3'] "
                     "but kind=premise_attack")

    def test_mg10_a_formula_with_no_arguments_and_one_with_spaces(self):
        # MG10 (the check of proposal version 5 and batch P, W1): R2 reads a formula with no arguments by the
        # formula itself, at a target as in its table, and a formula by its predicate whatever Go's whitespace.
        self.accepted(self.reply('ad_hominem', self.AH, 'character_relevant', 'cq_answer', '42 CQ2'))
        self.accepted(self.reply('ad_hominem', self.AH, 'attack_well_supported', 'cq_answer', '42 CQ1'))
        self.refused(self.reply('ad_hominem', self.AH, 'character_relevant', 'premise_attack', None),
                     "R2 target character_relevant of ad_hominem has CQs ['42 CQ2'] but kind=premise_attack")
        # At the exception, written with a space before its parenthesis: R2 finds 42 CQ3. What is pinned is no R2
        # error: R8 still asks the reply to conclude the exception's negation, which 13292.141 does not, and the
        # lexicon's check reads a formula as written (a limit, annotation-records.md §1).
        code, errors, out = run(self.reply('ad_hominem', self.AH, 'stronger_than_character (tax_meat)', 'cq_answer',
                                           '42 CQ3', part='exception'))
        self.assertEqual(code, 1, out)
        self.assertEqual([e for e in errors if ' R2 ' in e], [], out)
        self.assertIn('13292.141: R8 an answer at the exception stronger_than_character (tax_meat) concludes', out)

    def test_mg4_an_upstream_id_reads_as_its_new_one(self):
        self.accepted(self.reply('popular_practise', self.PP, 'popular_practice(meat_production)', 'cq_answer', '5 CQ1'))
        self.accepted(self.reply('exeptional', self.EX, 'case_exception(tax_meat,meat_production)', 'cq_answer', '56 CQ1'))
        self.refused(self.reply('exeptional', self.EX, 'case_exception(tax_meat,meat_production)', 'premise_attack', None),
                     "has CQs ['56 CQ1', '56 CQ3'] but kind=premise_attack")

    def test_mg5_every_link_formula_is_its_schemes(self):
        # Every formula of links.json's question maps, read as R2 reads it (validate.py's own
        # MIGRATED and edited, from the part of it that builds R2's table, run on the gold), has a
        # predicate of its link's scheme in walton.yml (six did not before: popular_practise, ...).
        code = (
            "import json, sys\n"
            "sys.dont_write_bytecode = True\n"
            f"sys.argv = ['validate.py', {os.path.join(DOC, 'gold.json')!r}]\n"
            "ns = {'__name__': 'mg5', '__file__': " + repr(os.path.join(DOC, 'validate.py')) + "}\n"
            f"src = open({os.path.join(DOC, 'validate.py')!r}, encoding='utf-8').read()\n"
            "cut = src.index('def walton_predicates')\n"
            "exec(compile(src[:cut], 'validate.py', 'exec'), ns)\n"
            "bad = []\n"
            "for e in ns['comp']:\n"
            "    for l in e.get('walton_links') or []:\n"
            "        lid = ns['MIGRATED'].get(l['id'], l['id'])\n"
            "        sch = ns['W'][lid]\n"
            "        preds = {ns['cq_key'](f) for k in ('premises', 'assumptions', 'exceptions', 'conclusions') for f in sch.get(k) or []}\n"
            "        for m in l.get('cq_map') or []:\n"
            "            for w in m['walton']:\n"
            "                f = ns['edited'](lid, w['formula'])\n"
            "                if ns['cq_key'](f) not in preds:\n"
            "                    bad.append((e['number'], l['id'], w['formula']))\n"
            "print(json.dumps(bad))\n")
        r = subprocess.run([sys.executable, '-I', '-B', '-c', code], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout.strip().splitlines()[-1]), [])

    # Cases MG7 and MG8 (the independent check of proposal version 4 and batch N, N4): R2 reads the
    # cleaning's edits as sources.go does, run on a copy of validate.py's inputs whose changes.json
    # writes popular_practice's one edit of its 5/CQ1 formula otherwise.
    INPUTS = ('docs/kialo-batch2/validate.py', 'docs/kialo-batch2/gojson.py', 'docs/kialo-batch2/lexicon.json',
              'docs/kialo-batch2/items.json', 'docs/kialo-batch2/case.json', 'docs/scheme-registry/walton-clean/walton.yml',
              'docs/scheme-registry/walton-clean/id-migrations.json', 'docs/scheme-registry/links.json',
              'docs/scheme-registry/walton-clean/changes.json', 'wag/data/annotation/retired.json',
              'wag/data/annotation/positions.json',
              'wag/data/nascq/schemes.json', 'wag/data/nascq/critical_questions.json', 'wag/data/nascq/edges.json')
    CHANGES = 'docs/scheme-registry/walton-clean/changes.json'

    def run_with_changes(self, g, change):
        """validate.py on gold g in a copy of its inputs, change(entry, entries) applied to changes.json's
        edit of popular_practise(A) under popular_practice (the gold's pin follows it, if it has one)."""
        g = render_english(g)
        with tempfile.TemporaryDirectory() as root:
            for rel in self.INPUTS:
                os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
                shutil.copyfile(os.path.join(REPO, rel), os.path.join(root, rel))
            with open(os.path.join(root, self.CHANGES), encoding='utf-8') as fh:
                entries = json.load(fh)
            hits = [c for c in entries if c.get('scheme_after') == 'popular_practice'
                    and c.get('before') == '      - popular_practise(A)']
            self.assertEqual(len(hits), 1, 'changes.json no longer has the one edit these cases change')
            change(hits[0], entries)
            raw = json.dumps(entries, ensure_ascii=False, indent=1).encode('utf-8')
            with open(os.path.join(root, self.CHANGES), 'wb') as fh:
                fh.write(raw)
            if 'changes.json' in (g.get('inputs') or {}):
                g = dict(g, inputs=dict(g['inputs'], **{'changes.json': hashlib.sha256(raw).hexdigest()}))
            gpath = os.path.join(root, 'gold.json')
            with open(gpath, 'w', encoding='utf-8') as fh:
                json.dump(g, fh, ensure_ascii=False)
            r = subprocess.run([sys.executable, '-I', '-B', os.path.join(root, 'docs/kialo-batch2/validate.py'), gpath],
                               capture_output=True, text=True)
        return r.returncode, [line for line in r.stdout.splitlines() if ERROR.match(line)], r.stdout + r.stderr

    def mg1(self):
        return self.reply('popular_practice', self.PP, 'popular_practice(meat_production)', 'cq_answer', '5 CQ1')

    def test_mg7_an_edit_in_two_steps(self):
        # popular_practise(A) -> popular_practis( A ) -> popular_practice(A): followed to its end, each
        # step's formula compared without spaces (one step, or a lookup with the spaces kept, stops at
        # the intermediate formula, and R2 sees no question at popular_practice).
        def two_steps(e, entries):
            e['after'] = '      - popular_practis( A )'
            entries.append(dict(e, before='      - popular_practis(A)', after='      - popular_practice(A)'))
        code, errors, out = self.run_with_changes(self.mg1(), two_steps)
        self.assertEqual((code, errors), (0, []), out)

    def test_mg8_go_whitespace_around_and_inside_an_edit(self):
        # The item trimmed of Go's whitespace (a tab, two spaces after the dash, a no-break space at the
        # end) and the before-formula compared without its inner spaces: taken.
        def spaced(e, entries):
            e['before'] = '\t-  popular_practise( A )\u00a0'
            e['after'] = '\t-  popular_practice(A)\u00a0'
        code, errors, out = self.run_with_changes(self.mg1(), spaced)
        self.assertEqual((code, errors), (0, []), out)
        # U+001C, which Go's TrimSpace leaves, at the before-item's end: the edit does not match, in Go
        # as here, so R2 reads links.json's misspelt formula and sees no question at popular_practice.
        def unit_separator(e, entries):
            e['before'] = '      - popular_practise(A)\u001c'
        code, errors, out = self.run_with_changes(self.mg1(), unit_separator)
        self.assertEqual(code, 1, out)
        self.assertEqual(errors, ['13292.141: R2 cq_answer but popular_practice.popular_practice has no CQ',
                                  '13292.141: R2 cq 5 CQ1 not in []'], out)


class CheckOfM(unittest.TestCase):
    """Cases AN3, AN4, SC24 and SC25 (d086-first-gold.md §6; the independent check of batch M), and N5's
    one line naming the file for a lone Items."""

    def raw_run(self, raw):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'gold.json')
            with open(path, 'wb') as fh:
                fh.write(raw)
            return subprocess.run([sys.executable, '-I', '-B', os.path.join(DOC, 'validate.py'), path],
                                  capture_output=True, text=True)

    def test_n5_a_lone_items_named_with_its_file(self):
        text = json.dumps(GOLD, ensure_ascii=True)
        r = self.raw_run(('{"Items": ' + text[text.index('"items": ') + 9:]).encode('utf-8'))
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertEqual(r.stdout, 'ERRORS (1):\ngold.json: requires an items array\n')

    def test_an3_a_number_beyond_float64_in_an_item(self):
        text = json.dumps(GOLD, ensure_ascii=True)
        first = text.index('"kialo_claim_id": "13292.1"')
        for number in ('1e400', '-1e400', '1.7976931348623159e308', '1' + '0' * 309):
            with self.subTest(number=number[:24]):
                raw = text[:first] + '"x": [' + number + '], ' + text[first:]
                r = self.raw_run(raw.encode('utf-8'))
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertEqual(r.stdout, "ERRORS (1):\ngold.json: item 1 holds a number beyond float64's range, "
                                           "which Go refuses there\n")
        for number in ('1.7976931348623158e308', '1e-400', str(int(1.7976931348623157e308))):
            with self.subTest(read=number[:24]):
                raw = text[:first] + '"x": ' + number + ', ' + text[first:]
                r = self.raw_run(raw.encode('utf-8'))
                self.assertNotIn('Traceback', r.stdout + r.stderr)
                self.assertTrue(r.stdout.startswith('items 50'), r.stdout[:200])
        # Outside the items, a number is read raw, as Go reads it.
        r = self.raw_run((text[:-1] + ', "x": 1e400}').encode('utf-8'))
        self.assertTrue(r.stdout.startswith('items 50'), r.stdout[:200])

    def test_a_run_of_some_claims_is_told_of_items(self):
        """A file that holds a part of items.json, in its order, is the file of a run of some claims: the
        refusal says so and names --items (the review of 13 December 2026, P1: the message gave a count and
        no way on). A file in another order, or with a claim items.json lacks, gets the message as it was."""
        g = copy.deepcopy(GOLD)
        g['items'] = g['items'][:8]
        code, errors, out = run(g)
        self.assertEqual(code, 1, out)
        self.assertIn('items not in items.json order or count differs: 8 (the file holds 8 of the 50 claims of '
                      'items.json, in its order: to check a run of some claims, give their items with --items FILE)', out)
        g = copy.deepcopy(GOLD)
        g['items'] = list(reversed(g['items'][:8]))
        code, errors, out = run(g)
        self.assertIn('items not in items.json order or count differs: 8', out)
        self.assertNotIn('--items FILE', out)

    def test_an4_items_null_a_claim_twice_an_odd_id(self):
        g = copy.deepcopy(GOLD)
        g['items'] = None
        code, errors, out = run(g)
        self.assertNotIn('Traceback', out)
        self.assertIn('items not in items.json order or count differs: 0', out)
        g = copy.deepcopy(GOLD)
        g['items'].append(copy.deepcopy(g['items'][3]))
        r = self.raw_run(json.dumps(render_english(g)).encode('utf-8'))
        self.assertEqual(r.stdout, f"ERRORS (1):\ngold.json: two items are {g['items'][3]['kialo_claim_id']}\n")
        g = copy.deepcopy(GOLD)
        g['items'][3]['kialo_claim_id'] = '\u001c'
        code, errors, out = run(g)
        self.assertNotIn('needs a nonempty textual kialo_claim_id', out)
        self.assertIn('\u001c: not a claim of items.json', out)

    def test_sc24_a_thesis_name_with_a_space_read_as_written(self):
        items = copy.deepcopy(ITEMS)
        items['discussion'] = dict(items['discussion'], thesis_claim_id=' 13292.1')
        code, errors, out = run(copy.deepcopy(GOLD), items=items, english=False)
        self.assertEqual(code, 1, out)
        self.assertNotIn('Traceback', out)
        self.assertEqual(errors, ['13292.1: in items.json, kialo_parents is [], but the thesis the discussion names is '
                                  ' 13292.1: only the thesis has no Kialo parent'], out)

    def test_sc25_a_claim_items_json_lacks_is_not_taken_for_the_thesis(self):
        items = copy.deepcopy(ITEMS)
        items['items'] = [i for i in items['items'] if i['kialo_claim_id'] != '13292.61']
        code, errors, out = run(copy.deepcopy(GOLD), items=items, english=False)
        self.assertEqual(code, 1, out)
        self.assertIn('13292.61: not a claim of items.json', errors, out)
        self.assertFalse([e for e in errors if e.startswith('13292.61: R16')], errors)

    def test_sc25b_a_target_into_a_claim_items_json_lacks(self):
        # SC25b (the check of batch O, E1): the claim items.json lacks is judged by its record's shape, as
        # any claim is; the thesis is the claim of that name, not one with no parents (O17).
        items = copy.deepcopy(ITEMS)
        items['items'] = [i for i in items['items'] if i['kialo_claim_id'] != '13292.13']
        r13 = '13292.14: R13 its target names no_such_formula(tax_meat), which is not a conclusion of 13292.13#1'
        for shape, read in (('parents null', True), ('like the thesis', False)):
            with self.subTest(shape=shape):
                g = copy.deepcopy(GOLD)
                item(g, '13292.14')['target']['actual']['formula'] = 'no_such_formula(tax_meat)'
                t = item(g, '13292.13')['target']
                t['kialo_parent'] = t['kialo_relation'] = None
                if not read:
                    t['actual'] = None
                    item(g, '13292.13')['role']['polarity'] = None
                code, errors, out = run(g, items=items, english=False)
                self.assertEqual(code, 1, out)
                self.assertIn('13292.13: not a claim of items.json', errors, out)
                self.assertEqual(r13 in errors, read, errors)

    def test_an3b_go_limits_a_second_item_and_the_formats_near_misses(self):
        # AN3b: the halfway point above the largest float64 refused, the two below it read, a second item's
        # number refused by its place; the format's near misses refused, the file named (N3 of the check of O).
        text = json.dumps(GOLD, ensure_ascii=True)
        first = text.index('"kialo_claim_id": "13292.1"')
        limit = 2 ** 1024 - 2 ** 970
        for number, read in ((str(limit), False), (str(limit - 1), True), (str(int(1.7976931348623157e308) + 1), True)):
            with self.subTest(number=number[-12:], read=read):
                r = self.raw_run((text[:first] + '"x": ' + number + ', ' + text[first:]).encode('utf-8'))
                if read:
                    self.assertTrue(r.stdout.startswith('items 50'), r.stdout[:200])
                else:
                    self.assertEqual(r.stdout, "ERRORS (1):\ngold.json: item 1 holds a number beyond float64's range, "
                                               "which Go refuses there\n")
        second = text.index('"kialo_claim_id"', first + 1)
        r = self.raw_run((text[:second] + '"x": 1e400, ' + text[second:]).encode('utf-8'))
        self.assertEqual(r.stdout, "ERRORS (1):\ngold.json: item 2 holds a number beyond float64's range, which Go refuses there\n")
        for fmt in (' wag-annotation/1', 'WAG-annotation/1', 'wag-annotation/2 '):
            with self.subTest(format=fmt):
                g = dict(copy.deepcopy(GOLD), format=fmt)
                r = self.raw_run(json.dumps(g).encode('utf-8'))
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertTrue(r.stdout.startswith(f"ERRORS (1):\ngold.json: the file is in format {fmt!r}:"), r.stdout)

    def test_an4b_the_gold_with_no_format(self):
        # AN4b: a format-2 file that has lost its format is refused in one line, not a traceback.
        for how in ('null', 'absent'):
            with self.subTest(format=how):
                g = copy.deepcopy(GOLD)
                if how == 'null':
                    g['format'] = None
                else:
                    del g['format']
                r = self.raw_run(json.dumps(g).encode('utf-8'))
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertNotIn('Traceback', r.stdout + r.stderr)
                self.assertEqual(r.stdout, 'ERRORS (1):\ngold.json: has no format, so it is read as format 1, as Go reads '
                                           'it, but its instances have ids, as format 2\'s do: a format-2 file says '
                                           '"format": "wag-annotation/2"\n')
        # A file that says format 1 is not told it has none (its format-2 records stop format 1's rules: §1's limits).
        r = self.raw_run(json.dumps(dict(copy.deepcopy(GOLD), format='wag-annotation/1')).encode('utf-8'))
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertNotIn('has no format', r.stdout + r.stderr)

    def test_gj1b_no_bytecode_beside_validate(self):
        # GJ1b: run as CI runs it (-I without -B), validate.py writes no bytecode beside it: it loads its
        # reader by its path. (In a folder of its own it finds no gold, after the reader is loaded.)
        import shutil
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        for name in ('validate.py', 'gojson.py'):
            shutil.copy(os.path.join(DOC, name), d)
        r = subprocess.run([sys.executable, '-I', os.path.join(d, 'validate.py')], capture_output=True, text=True)
        self.assertNotIn('Traceback', r.stdout + r.stderr)
        self.assertFalse(os.path.exists(os.path.join(d, '__pycache__')), os.listdir(d))


class Repin(unittest.TestCase):
    """--repin pins the inputs only when nothing else is wrong."""
    def repin(self, g):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'gold.json')
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write(json.dumps(g, indent=1, ensure_ascii=False))
            r = subprocess.run([sys.executable, '-I', '-B', os.path.join(DOC, 'validate.py'), path, '--repin'], capture_output=True, text=True)
            with open(path, encoding='utf-8') as fh:
                return r.returncode, r.stdout, json.load(fh)

    def test_stale_pins_are_repinned(self):
        g = copy.deepcopy(GOLD)
        g['inputs']['links.json'] = '0' * 64
        code, out, after = self.repin(g)
        self.assertEqual(code, 0, out)
        self.assertEqual(after['inputs'], GOLD['inputs'])
        self.assertEqual(after['items'], GOLD['items'])

    def test_no_repin_while_something_else_is_wrong(self):
        g = copy.deepcopy(GOLD)
        g['inputs']['links.json'] = '0' * 64
        item(g, '13292.7')['role']['polarity'] = None
        code, out, after = self.repin(g)
        self.assertEqual(code, 1, out)
        self.assertEqual(after['inputs']['links.json'], '0' * 64)


def made_up_discussion():
    """A small discussion made up for these tests (its text is invented, not Kialo's): its case record, lexicon,
    items.json and an annotator's records of its two claims, which validate.py passes with this lexicon."""
    thesis, pro = 'lx.1', 'lx.2'
    action, actor, goal = 'open_library_sundays', 'village_council', 'families_borrow_books'
    text = {thesis: 'The village library should open on Sundays.',
            pro: 'Opening on Sundays would let working families borrow books.'}
    case = {'format': 'wag-case/1', 'id': 'lx-case', 'discussion': 'lx', 'title': 'Should the village library open on Sundays?',
            'thesis': {'claim': thesis, 'action': action}, 'default_context': 'present',
            'contexts': [{'id': 'present', 'text': 'A village deciding now whether its library opens on Sundays.'}],
            'actors': [{'id': actor, 'text': 'The village council, which runs the library.'}],
            'actions': [{'id': action, 'actor': actor, 'aliases': []}]}
    lexicon = {actor: 'the village council', action: 'the village council opens the library on Sundays',
               goal: 'working families borrow books'}
    items = {'discussion': {'id': 'lx', 'title': case['title'], 'thesis_claim_id': thesis, 'thesis': text[thesis]},
             'items': [{'kialo_claim_id': thesis, 'depth': 0, 'text': text[thesis], 'kialo_parents': [], 'ancestors': [],
                        'siblings': [], 'children': [{'claim_id': pro, 'relation': 'pro', 'text': text[pro]}]},
                       {'kialo_claim_id': pro, 'depth': 1, 'text': text[pro],
                        'kialo_parents': [{'claim_id': thesis, 'relation': 'pro'}],
                        'ancestors': [{'claim_id': thesis, 'relation_of_child': 'pro', 'text': text[thesis]}],
                        'siblings': [], 'children': []}]}
    concl = f'should_be_performed({action})'
    pm = lambda role, f, status='supplied': {'role': role, 'formula': f, 'en': f, 'status': status}
    ann = {'format': 'wag-annotation/2', 'annotator': 'model-x', 'case': case['id'], 'items': [
        {'kialo_claim_id': thesis, 'literal': [text[thesis]],
         'instances': [{'id': thesis + '#1', 'primary': True,
                        'scheme': {'walton_id': 'none', 'compendium': None, 'wag_id': None, 'fit': 'none',
                                   'confidence': 0.9, 'alternatives': []},
                        'bindings': {}, 'premises': [], 'conclusion': {'formula': concl, 'en': concl}}],
         'role': {'kind': 'none', 'confidence': 0.9, 'cq': None, 'polarity': None},
         'target': {'kialo_parent': None, 'kialo_relation': None, 'actual': None},
         'evidence': {'status': 'assertion', 'urls': []}, 'challenges': [],
         'notes': {'text': 'The thesis.', 'candidate_pattern': None}},
        {'kialo_claim_id': pro, 'literal': [text[pro]],
         'instances': [{'id': pro + '#1', 'primary': True,
                        'scheme': {'walton_id': 'positive_consequences', 'compendium': '33.1', 'wag_id': 'AS:consequences',
                                   'fit': 'reconstructed', 'confidence': 0.8, 'alternatives': []},
                        'bindings': {'A': action, 'G': goal},
                        'premises': [pm('premise', f'brings_about({action},{goal})', 'explicit'), pm('premise', f'good({goal})'),
                                     pm('exception', f'bad_outweighs({action},{goal})'),
                                     pm('exception', f'too_slight({action},{goal})'),
                                     pm('exception', f'gain_discounted_by_bearer({action},{goal})'),
                                     pm('exception', f'better_alternative({action},{goal})'),
                                     pm('exception', f'net_cost({action})')],
                        'conclusion': {'formula': concl, 'en': concl}}],
         'role': {'kind': 'independent_pro', 'confidence': 0.8, 'cq': None, 'polarity': 'for'},
         'target': {'kialo_parent': thesis, 'kialo_relation': 'pro',
                    'actual': {'claim': thesis, 'instance': thesis + '#1', 'part': 'conclusion', 'formula': concl}},
         'evidence': {'status': 'assertion', 'urls': []}, 'challenges': [],
         'notes': {'text': 'A good outcome of the action.', 'candidate_pattern': None}}]}
    return {'case.json': case, 'lexicon.json': lexicon, 'items.json': items, 'annotations.json': ann}


class CaseLexicon(unittest.TestCase):
    """E3 of the external findings of 2026-12-05: validate.py read batch 2's lexicon whatever --case named, so a
    new discussion's own actor and action failed R14. It reads the lexicon beside the case record, or the one
    --lexicon names, else batch 2's; its summary line names the sha256 of the files it checked."""

    def write(self, d, where=None):
        """The made-up discussion's files in folder d (the lexicon at where, if given): their paths."""
        paths = {}
        for name, doc in made_up_discussion().items():
            p = where if name == 'lexicon.json' and where else os.path.join(d, name)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as fh:
                json.dump(doc, fh, indent=1)
            paths[name] = p
        return paths

    def validate(self, *args):
        r = subprocess.run([sys.executable, '-I', '-B', os.path.join(DOC, 'validate.py'), *args], capture_output=True, text=True)
        self.assertNotIn('Traceback', r.stdout + r.stderr)
        return r

    def summary(self, r, p):
        """The summary line, checked to name each file of p by its sha256."""
        line = next(x for x in r.stdout.splitlines() if x.startswith('items '))

        def h(name):
            with open(p[name], 'rb') as fh:
                return hashlib.sha256(fh.read()).hexdigest()[:12]
        self.assertIn(f"| sha256 annotations {h('annotations.json')}, case {h('case.json')}, lexicon {h('lexicon.json')}, "
                      f"items {h('items.json')}", line)
        return line

    def test_lx1_the_lexicon_beside_the_case(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.write(d)
            r = self.validate(p['annotations.json'], '--case', p['case.json'], '--items', p['items.json'])
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertNotIn('not an atom of the lexicon', r.stdout)
            self.assertIn('| lexicon atoms 3 |', self.summary(r, p))
            # With no lexicon beside the case, batch 2's is read, which lacks the case's atoms: R14 fails, as it
            # did for every case before.
            os.remove(p['lexicon.json'])
            r = self.validate(p['annotations.json'], '--case', p['case.json'], '--items', p['items.json'])
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn('case.json: R14 the actor village_council is not an atom of the lexicon', r.stdout)
            self.assertIn('case.json: R14 the action open_library_sundays is not an atom of the lexicon', r.stdout)
            self.summary(r, dict(p, **{'lexicon.json': os.path.join(DOC, 'lexicon.json')}))

    def test_lx2_the_lexicon_given(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.write(d, where=os.path.join(d, 'elsewhere', 'words.json'))
            args = (p['annotations.json'], '--case', p['case.json'], '--items', p['items.json'])
            r = self.validate(*args, '--lexicon', p['lexicon.json'])
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertNotIn('not an atom of the lexicon', r.stdout)
            self.summary(r, p)
            # It is read before a lexicon beside the case (here batch 2's).
            shutil.copyfile(os.path.join(DOC, 'lexicon.json'), os.path.join(d, 'lexicon.json'))
            r = self.validate(*args, '--lexicon', p['lexicon.json'])
            self.assertEqual(r.returncode, 0, r.stdout)
            self.summary(r, p)
            # A lexicon that cannot be read: one line naming it.
            missing = os.path.join(d, 'no-such-lexicon.json')
            r = self.validate(*args, '--lexicon', missing)
            self.assertEqual((r.returncode, r.stdout), (1, f'ERRORS (1):\nlexicon.json: {missing}: No such file or directory\n'))

    def test_lx3_batch_2_reads_its_own(self):
        # No argument: gold.json, checked against batch 2's case record, lexicon and items.json.
        r = self.validate()
        self.assertEqual(r.returncode, 0, r.stdout)
        p = {name: os.path.join(DOC, name) for name in ('case.json', 'lexicon.json', 'items.json')}
        p['annotations.json'] = os.path.join(DOC, 'gold.json')
        self.assertIn(f'| lexicon atoms {len(LEX)} |', self.summary(r, p))


class NarrativeForm(unittest.TestCase):
    """Change 3's narrative-form field (D133, K18; the build spec of revision 3, §1.7): an item may say whether its
    claim tells a story, an anecdote or an example, or none. It is optional, since gold v1 has none; when it is given,
    it is one of the four (R16). Cases NF1-NF3."""

    fails = Rules.fails
    passes = Rules.passes

    def test_nf1_each_form_is_accepted(self):
        g = copy.deepcopy(GOLD)
        for cid, form in zip(('13292.7', '13292.9', '13292.11', '13292.12'), ('story', 'anecdote', 'example', 'none')):
            item(g, cid)['narrative_form'] = form
        self.passes(g)

    def test_nf2_another_value_is_refused(self):
        for value in ('parable', 'Story', '', ' ', None, 5, ['story'], {'form': 'story'}):
            with self.subTest(value=value):
                g = copy.deepcopy(GOLD)
                item(g, '13292.7')['narrative_form'] = value
                self.fails(g, '13292.7', ['R16'], f'R16 narrative_form is {value!r}: story, anecdote, example or none (D133)')

    def test_nf3_gold_v1_has_none(self):
        self.assertFalse([it['kialo_claim_id'] for it in GOLD['items'] if 'narrative_form' in it])
        self.passes(copy.deepcopy(GOLD))


class ProposedAtoms(unittest.TestCase):
    """D142 as amended, in change 3 (K12, K18; the build spec of revision 3, §1.7): a record proposes each atom it
    uses that the lexicon lacks, with its English, in proposed_atoms, an object there only when it proposes one. Each
    proposed atom is an atom (^[a-z][a-z0-9_]*\\Z), glossed, and not the lexicon's; an atom outside the lexicon is
    accepted only when the same record proposes it. Cases PA1-PA6."""

    fails = Rules.fails
    passes = Rules.passes
    NEW = 'food_supply_shrinks'
    GLOSS = 'less food is available to the people who need it'

    def planted(self, propose=True):
        """The gold with 13292.36's food_security_decreased, an atom no other record names, renamed to an atom the
        lexicon lacks, and proposed in 13292.36's record with its English unless propose is false."""
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.36')
        rename(it, primary(it), 'food_security_decreased', self.NEW)
        if propose:
            it['proposed_atoms'] = {self.NEW: self.GLOSS}
        return g, it

    def test_pa1_an_atom_proposed_with_its_english(self):
        self.assertNotIn(self.NEW, LEX)
        g, _ = self.planted()
        self.passes(g)

    def test_pa2_an_atom_neither_in_the_lexicon_nor_proposed(self):
        g, _ = self.planted(propose=False)
        self.fails(g, '13292.36', ['atom'], f'atom {self.NEW} is neither in the lexicon nor proposed')

    def test_pa3_proposed_in_another_record(self):
        # The same record: 13292.7's proposal does not admit the atom in 13292.36.
        g, _ = self.planted(propose=False)
        item(g, '13292.7')['proposed_atoms'] = {self.NEW: self.GLOSS}
        self.fails(g, '13292.36', ['atom'], f'atom {self.NEW} is neither in the lexicon nor proposed')

    def test_pa4_an_atom_the_lexicon_has(self):
        g, it = self.planted()
        it['proposed_atoms']['tax_meat'] = 'governments put a tax on meat'
        self.fails(g, '13292.36', ['atom'], 'atom tax_meat is proposed, but the lexicon has it: a record proposes only '
                                            'an atom the lexicon lacks (D142)')

    def test_pa5_the_field_contract(self):
        no_object = ('R16 proposed_atoms is not an object of the atoms the record proposes, each with its English, there '
                     'only when it proposes one (D142)')
        def not_atom(k):
            return (f'R16 proposed_atoms names {k!r}, which is not an atom: a lower-case letter, then lower-case letters, '
                    'digits or _ (D142)')
        no_english = f'R16 proposed_atoms gives {self.NEW!r} no English: each proposed atom has its gloss (D142)'
        cases = {
            'empty': ({}, no_object), 'a list': ([self.NEW], no_object), 'a text': (self.NEW, no_object),
            'null': (None, no_object),
            'a capital': ({'Food_supply_shrinks': self.GLOSS}, not_atom('Food_supply_shrinks')),
            'a digit first': ({'2nd_harvest_fails': self.GLOSS}, not_atom('2nd_harvest_fails')),
            'an underscore first': ({'_food_supply': self.GLOSS}, not_atom('_food_supply')),
            'a space': ({'food supply': self.GLOSS}, not_atom('food supply')),
            'a hyphen': ({'food-supply': self.GLOSS}, not_atom('food-supply')),
            'a formula': ({'shrinks(food_supply)': self.GLOSS}, not_atom('shrinks(food_supply)')),
            'a final newline (\\Z)': ({self.NEW + '\n': self.GLOSS}, not_atom(self.NEW + '\n')),
            'empty English': ({self.NEW: ''}, no_english), 'blank English': ({self.NEW: ' \t'}, no_english),
            'null English': ({self.NEW: None}, no_english), 'English a number': ({self.NEW: 5}, no_english),
            'English a list': ({self.NEW: [self.GLOSS]}, no_english),
        }
        for name, (value, text) in cases.items():
            with self.subTest(name):
                g, it = self.planted()
                it['proposed_atoms'] = value
                self.fails(g, '13292.36', ['R16'], text)

    def test_pa6_gold_v1_proposes_none(self):
        self.assertFalse([it['kialo_claim_id'] for it in GOLD['items'] if 'proposed_atoms' in it])


def kind_discussion(kind):
    """A small discussion made up for change 3's tests (its text is invented, not Kialo's), whose thesis is of value or
    of fact (D140 (d); K2): its case record, lexicon, items.json and an annotator's records of its three claims, which
    validate.py passes. Each thesis has the argument the discussion needs for it (D096), which concludes its statement,
    and two replies. The value discussion's thesis is good(public_libraries): a fragment of its argument states the
    means, and proposes child_literacy, an atom its lexicon lacks (D142, as amended); a rebuttal concludes the
    contrary, bad(public_libraries). The fact discussion's thesis is causes(evening_screen_use,poor_sleep): its
    argument is from correlation to cause, and its replies answer two of the book's questions about it.
    TestKindsAgreeWithValidatePy, in Go, has the same discussions."""
    p, items, recs = ('lv', {}, []) if kind == 'value' else ('fx', {}, [])
    def pm(role, f, status='supplied', cite=None):
        return dict({'role': role, 'formula': f, 'en': f, 'status': status}, **({'cite': cite} if cite else {}))
    def scheme(wid, fit, confidence=0.8):
        return {'walton_id': wid, 'compendium': None, 'wag_id': None, 'fit': fit, 'confidence': confidence,
                'alternatives': []}
    def none(cid, f):
        return {'id': cid + '#1', 'primary': True, 'scheme': scheme('none', 'none', 0.9), 'bindings': {}, 'premises': [],
                'conclusion': {'formula': f, 'en': f}}
    def record(cid, text, instances, role, target, **more):
        return dict({'kialo_claim_id': cid, 'literal': [text], 'instances': instances, 'role': role, 'target': target,
                     'evidence': {'status': 'assertion', 'urls': []}, 'challenges': [],
                     'notes': {'text': 'A made-up claim.', 'candidate_pattern': None}}, **more)
    def role(kind_, polarity, cq=None):
        return {'kind': kind_, 'confidence': 0.8, 'cq': cq, 'polarity': polarity}
    def target(parent, relation, claim, instance, part, formula):
        return {'kialo_parent': parent, 'kialo_relation': relation,
                'actual': {'claim': claim, 'instance': instance, 'part': part, 'formula': formula}}
    thesis_target = {'kialo_parent': None, 'kialo_relation': None, 'actual': None}
    if kind == 'value':
        thesis = 'good(public_libraries)'
        text = {'lv.1': 'Public libraries are good for towns.',
                'lv.2': "Every week the library's story hour teaches the town's children to read.",
                'lv.3': 'The library takes money the town needs to repair its roads, and bad roads are bad for a town.'}
        relation = {'lv.2': 'pro', 'lv.3': 'con'}
        lexicon = {'public_libraries': "the town's public libraries",
                   'road_repairs_delayed': "the town's road repairs are delayed"}
        means = 'means_to_end(public_libraries,child_literacy)'
        recs = [
            record('lv.1', text['lv.1'], [none('lv.1', thesis), {
                'id': 'lv.1#2', 'primary': False, 'by': 'the discussion', 'scheme': scheme('end_and_means_1', 'reconstructed', 0.6),
                'bindings': {'X': 'public_libraries', 'Y': 'child_literacy'},
                'premises': [pm('premise', means, 'inferred', 'lv.2'), pm('premise', 'good(child_literacy)'),
                             pm('exception', 'means_bad_outweighs(public_libraries,child_literacy)'),
                             pm('exception', 'end_too_slight(public_libraries,child_literacy)')],
                'conclusion': {'formula': thesis, 'en': thesis}}],
                role('none', None), thesis_target, proposed_atoms={'child_literacy': "the town's children learn to read"}),
            record('lv.2', text['lv.2'], [none('lv.2', means)], role('premise_backing', 'for'),
                   target('lv.1', 'pro', 'lv.1', 'lv.1#2', 'premise', means), narrative_form='example',
                   proposed_atoms={'child_literacy': "the town's children learn to read"}),
            record('lv.3', text['lv.3'], [{
                'id': 'lv.3#1', 'primary': True, 'scheme': scheme('end_and_means_bad', 'explicit'),
                'bindings': {'X': 'public_libraries', 'Y': 'road_repairs_delayed'},
                'premises': [pm('premise', 'means_to_end(public_libraries,road_repairs_delayed)', 'explicit'),
                             pm('premise', 'bad(road_repairs_delayed)', 'explicit'),
                             pm('exception', 'means_good_outweighs(public_libraries,road_repairs_delayed)')],
                'conclusion': {'formula': 'bad(public_libraries)', 'en': 'bad(public_libraries)'}}],
                role('rebuttal', 'against'), target('lv.1', 'con', 'lv.1', 'lv.1#1', 'conclusion', thesis),
                narrative_form='none')]
    else:
        thesis = 'causes(evening_screen_use,poor_sleep)'
        text = {'fx.1': 'Using screens in the evening causes poor sleep.',
                'fx.2': 'Surveys find that people who use screens late at night sleep worse.',
                'fx.3': 'Stress keeps people both awake and on their phones.'}
        relation = {'fx.2': 'pro', 'fx.3': 'con'}
        lexicon = {'evening_screen_use': 'people use screens in the evening', 'poor_sleep': 'people sleep poorly'}
        corr, both = 'correlated(evening_screen_use,poor_sleep)', 'causes_both(evening_screen_use,poor_sleep)'
        recs = [
            record('fx.1', text['fx.1'], [none('fx.1', thesis), {
                'id': 'fx.1#2', 'primary': False, 'by': 'the discussion', 'scheme': scheme('correlation_to_cause', 'reconstructed', 0.6),
                'bindings': {'E1': 'evening_screen_use', 'E2': 'poor_sleep'},
                'premises': [pm('premise', corr, 'inferred', 'fx.2'),
                             pm('assumption', 'more_than_coincidence(evening_screen_use,poor_sleep)'), pm('exception', both)],
                'conclusion': {'formula': thesis, 'en': thesis}}], role('none', None), thesis_target),
            record('fx.2', text['fx.2'], [none('fx.2', corr)], role('cq_answer', 'for', '29 CQ1'),
                   target('fx.1', 'pro', 'fx.1', 'fx.1#2', 'premise', corr), narrative_form='none'),
            record('fx.3', text['fx.3'], [none('fx.3', both)], role('cq_answer', 'against', '29 CQ3'),
                   target('fx.1', 'con', 'fx.1', 'fx.1#2', 'exception', both))]
    first = p + '.1'
    case = {'format': 'wag-case/1', 'id': p + '-case', 'discussion': p, 'title': text[first],
            'thesis': {'claim': first, 'kind': kind, 'formula': thesis}, 'default_context': 'present',
            'contexts': [{'id': 'present', 'text': 'The discussion as it stands now.'}], 'actors': [], 'actions': []}
    rest = [c for c in text if c != first]
    items = {'discussion': {'id': p, 'title': text[first], 'thesis_claim_id': first, 'thesis': text[first]},
             'items': [{'kialo_claim_id': first, 'depth': 0, 'text': text[first], 'kialo_parents': [], 'ancestors': [],
                        'siblings': [], 'children': [{'claim_id': c, 'relation': relation[c], 'text': text[c]} for c in rest]}]
             + [{'kialo_claim_id': c, 'depth': 1, 'text': text[c], 'kialo_parents': [{'claim_id': first, 'relation': relation[c]}],
                 'ancestors': [{'claim_id': first, 'relation_of_child': relation[c], 'text': text[first]}],
                 'siblings': [{'claim_id': s, 'relation': relation[s], 'text': text[s]} for s in rest if s != c],
                 'children': []} for c in rest]}
    ann = {'format': 'wag-annotation/2', 'annotator': 'model-x', 'case': case['id'], 'items': recs}
    return {'case.json': case, 'lexicon.json': lexicon, 'items.json': items, 'records.json': ann}


def check_discussion(files):
    """validate.py on a made-up discussion's files (kind_discussion, made_up_discussion), written to a folder: its
    exit status, its error lines and its whole output. The lexicon is the one beside the case record."""
    with tempfile.TemporaryDirectory() as d:
        for name, doc in files.items():
            with open(os.path.join(d, 'records.json' if name == 'annotations.json' else name), 'w', encoding='utf-8') as fh:
                json.dump(doc, fh, ensure_ascii=False, indent=1)
        r = subprocess.run([sys.executable, '-I', '-B', os.path.join(DOC, 'validate.py'), os.path.join(d, 'records.json'),
                            '--case', os.path.join(d, 'case.json'), '--items', os.path.join(d, 'items.json')],
                           capture_output=True, text=True)
    errors = [line for line in r.stdout.splitlines() if re.match(r'(lv|fx|lx)\.\d+: |case\.json: |items\.json: ', line)]
    return r.returncode, errors, r.stdout + r.stderr


def record_of(files, cid):
    return next(i for i in files['records.json' if 'records.json' in files else 'annotations.json']['items']
                if i['kialo_claim_id'] == cid)


def thesis_alone(kind, formula):
    """Review A's fixture for a thesis's kind (the reviews of revision 3, A E11: checks/change3.py's thesis):
    kind_discussion(kind) narrowed to its thesis, whose case record states formula and whose none instance, its only
    one, concludes it."""
    files = kind_discussion(kind)
    first = files['case.json']['thesis']['claim']
    files['case.json']['thesis']['formula'] = formula
    files['items.json']['items'] = [files['items.json']['items'][0]]
    files['items.json']['items'][0]['children'] = []
    rec = record_of(files, first)
    files['records.json']['items'] = [rec]
    rec['instances'] = [rec['instances'][0]]
    rec.pop('proposed_atoms', None)
    rec['instances'][0]['conclusion'] = {'formula': formula, 'en': formula}
    rec['narrative_form'] = 'none'
    return files


class ThesisKinds(unittest.TestCase):
    """D140 (d) in change 3 (K2, K11, K18; the build spec of revision 3, §1.7): the case record names its thesis's kind,
    policy (none is policy), value or fact. Policy states the action, and the thesis concludes should_be_performed of
    it; value states its formula, an evaluative predicate (good, bad, or one the case's contraries declare) applied to
    atoms of the lexicon; fact states a formula whose atoms are the lexicon's, not an evaluation. R14 asks the thesis's
    primary instance, its none instance, to conclude the formula of its kind. Cases KD1-KD11."""

    def passes(self, files):
        code, errors, out = check_discussion(files)
        self.assertEqual((code, errors), (0, []), out)
        self.assertNotIn('Traceback', out)
        return out

    def fails(self, files, prefix, text):
        """validate.py refuses the files, every error line starting with prefix, one containing text."""
        code, errors, out = check_discussion(files)
        self.assertEqual(code, 1, out)
        self.assertNotIn('Traceback', out)
        for e in errors:
            self.assertTrue(e.startswith(prefix), f'unexpected error: {e}\n{out}')
        self.assertTrue(any(text in e for e in errors), out)

    def case_with(self, discussion, **thesis):
        """kind_discussion(discussion) with its case record's thesis changed: each field given, set; KeyError, removed."""
        files = kind_discussion(discussion)
        th = files['case.json']['thesis']
        for k, v in thesis.items():
            if v is KeyError:
                th.pop(k, None)
            else:
                th[k] = v
        return files

    def test_kd1_a_value_and_a_fact_discussion_pass(self):
        for kind in ('value', 'fact'):
            with self.subTest(kind=kind):
                self.passes(kind_discussion(kind))

    def test_kd2_no_kind_is_policy(self):
        files = made_up_discussion()
        self.assertNotIn('kind', files['case.json']['thesis'])
        self.passes(files)
        files['case.json']['thesis']['kind'] = 'policy'
        self.passes(files)
        # Batch 2's case record, with its kind named: the gold passes (its pin follows the case record).
        case = copy.deepcopy(CASE)
        case['thesis']['kind'] = 'policy'
        code, errors, out = run(copy.deepcopy(GOLD), case)
        self.assertEqual((code, errors), (0, []), out)

    def test_kd3_a_kind_that_is_none_of_the_three(self):
        for value in ('opinion', 'Value', '', None, 5, ['value']):
            with self.subTest(kind=value):
                self.fails(self.case_with('value', kind=value), 'case.json: R14 ',
                           f"its thesis's kind is {value!r}: policy, value or fact (none is policy; D140)")

    def test_kd4_each_kind_states_its_own_formula(self):
        files = made_up_discussion()
        files['case.json']['thesis']['formula'] = 'should_be_performed(open_library_sundays)'
        self.fails(files, 'case.json: R14 ', 'its thesis is of policy, whose formula is should_be_performed of its action: '
                                             'it gives no formula (D140)')
        for kind in ('value', 'fact'):
            with self.subTest(kind=kind):
                self.fails(self.case_with(kind, action='open_library_sundays'), 'case.json: R14 ',
                           f'its thesis is of {kind}, which states no action: it gives its formula, not an action (D140)')
                for value in (KeyError, None, '', ' ', 5, ['good(public_libraries)']):
                    self.fails(self.case_with(kind, formula=value), 'case.json: R14 ',
                               f'its thesis is of {kind}, but it gives no formula (D140)')

    def test_kd5_a_value_is_an_evaluative_predicate_applied_to_atoms(self):
        not_value = ('its thesis is of value, but its formula {} is not an evaluative predicate (good, bad, or one its '
                     'contraries declare) applied to atoms (D140)')
        for f in ('¬good(public_libraries)', 'reliable(public_libraries)', 'should_be_performed(public_libraries)',
                  'good(good(public_libraries))', 'good(Public_libraries)', 'good()', 'good', 'public_libraries',
                  'good(public_libraries,)', 'good(X)'):
            with self.subTest(formula=f):
                self.fails(self.case_with('value', formula=f), 'case.json: R14 ', not_value.format(f))
        self.fails(self.case_with('value', formula='good(public_parks)'), 'case.json: R14 ',
                   "the thesis's formula names public_parks, which is not an atom of the lexicon")
        # Written with spaces, it is the same formula.
        self.passes(self.case_with('value', formula=' good( public_libraries ) '))

    def test_kd6_declared_contraries_are_evaluative(self):
        # reliable/unreliable declared: reliable(public_libraries) is a value thesis.
        files = kind_discussion('value')
        files['case.json']['contraries'] = [['reliable', 'unreliable']]
        files['case.json']['thesis']['formula'] = 'reliable(public_libraries)'
        thesis = record_of(files, 'lv.1')
        thesis['instances'][0]['conclusion']['formula'] = 'reliable(public_libraries)'
        own = thesis['instances'][1]
        own['scheme'] = {'walton_id': 'other', 'compendium': None, 'wag_id': None, 'fit': 'reconstructed',
                         'confidence': 0.5, 'alternatives': []}
        own['bindings'] = {}
        own['premises'] = own['premises'][:1]
        own['conclusion'] = {'formula': 'reliable(public_libraries)', 'en': 'reliable(public_libraries)'}
        record_of(files, 'lv.3')['target']['actual']['formula'] = 'reliable(public_libraries)'
        # Its rebuttal concludes against it (R22, R3.1), declared or not: bad is no contrary of reliable.
        con = record_of(files, 'lv.3')['instances'][0]
        con['scheme'] = dict(con['scheme'], walton_id='other', fit='reconstructed')
        con['bindings'] = {}
        con['conclusion'] = {'formula': '¬reliable(public_libraries)', 'en': '¬reliable(public_libraries)'}
        self.passes(files)
        # Undeclared, it is not.
        del files['case.json']['contraries']
        self.fails(files, 'case.json: R14 ', 'its formula reliable(public_libraries) is not an evaluative predicate')

    def test_kd7_contraries_are_pairs_of_predicates(self):
        for value in ('good,bad', None, [['good']], [['good', 'bad', 'neutral']], [['good', 'good']], [['good', 5]],
                      [['Good', 'Bad']], [['good', 'bad'], 'reliable'], {'good': 'bad'}):
            with self.subTest(contraries=value):
                files = kind_discussion('value')
                files['case.json']['contraries'] = value
                self.fails(files, 'case.json: R14 ', 'its contraries are not a list of pairs of two different '
                                                     'predicates, as [["good", "bad"]] (D140)')
        files = kind_discussion('value')
        files['case.json']['contraries'] = [['good', 'bad'], ['reliable', 'unreliable']]
        self.passes(files)

    def test_kd8_a_fact_is_a_formula_over_atoms_of_the_lexicon_not_an_evaluation(self):
        self.fails(self.case_with('fact', formula='causes(evening_screen_use,daytime_naps)'), 'case.json: R14 ',
                   "the thesis's formula names daytime_naps, which is not an atom of the lexicon")
        for f, p in (('good(evening_screen_use)', 'good'), ('bad(poor_sleep)', 'bad')):
            with self.subTest(formula=f):
                self.fails(self.case_with('fact', formula=f), 'case.json: R14 ',
                           f'its thesis is of fact, but its formula {f} is an evaluation ({p} is an evaluative predicate): '
                           'a thesis of value (D140, K2)')
        # A negated evaluation is no thesis of value; a fact may be negated, and a bare proposition.
        for f in ('¬good(evening_screen_use)', '¬causes(evening_screen_use,poor_sleep)', 'poor_sleep'):
            with self.subTest(formula=f):
                code, errors, out = check_discussion(self.case_with('fact', formula=f))
                self.assertFalse([e for e in errors if e.startswith('case.json')], out)
                self.assertTrue(errors, out)  # the thesis's record concludes another formula (R14)

    def test_kd10_a_thesis_that_is_not_an_object(self):
        # Said, not a traceback (Go refuses it when it reads the case record).
        for value in (['lv.1'], 'lv.1', 5):
            with self.subTest(thesis=value):
                files = kind_discussion('value')
                files['case.json']['thesis'] = value
                self.fails(files, 'case.json: R14 ', 'its thesis is not an object: its claim, its kind and its action or '
                                                     'formula (D140)')

    def test_kd11_an_action_or_claim_that_is_not_text(self):
        # Said, not a traceback (before change 3, a list was hashed against the case's actions and claims).
        files = made_up_discussion()
        files['case.json']['thesis']['action'] = ['open_library_sundays']
        self.fails(files, 'case.json: R14 ', "the thesis's action ['open_library_sundays'] is not an action of the case")
        files = made_up_discussion()
        files['case.json']['thesis']['claim'] = ['lx.1']
        self.fails(files, 'case.json: R14 ', "the thesis ['lx.1'] is not a claim of the file")

    def test_kd9_r14_the_thesis_concludes_the_formula_of_its_kind(self):
        for kind, other, want in (('value', 'bad(public_libraries)', 'good(public_libraries)'),
                                  ('fact', '¬causes(evening_screen_use,poor_sleep)', 'causes(evening_screen_use,poor_sleep)')):
            with self.subTest(kind=kind):
                files = kind_discussion(kind)
                first = files['case.json']['thesis']['claim']
                record_of(files, first)['instances'][0]['conclusion']['formula'] = other
                code, errors, out = check_discussion(files)
                self.assertEqual(code, 1, out)
                self.assertIn(f"{first}: R14 the thesis concludes {other}, not {want}, the case's thesis formula (a thesis "
                              f'of {kind})', errors)

    # R14 by kind (R3.1; the reviews of revision 3: A E11, B change3 E2; verifier V3). Cases KD12-KD14.
    def test_kd12_a_verdict_on_an_action_is_no_fact(self):
        # A's case 00: should_be_performed under fact, of an atom that is no action of the case; negated too.
        for f in ('should_be_performed(evening_screen_use)', '¬should_be_performed(evening_screen_use)'):
            with self.subTest(formula=f):
                self.fails(thesis_alone('fact', f), 'case.json: R14 ',
                           f'its thesis is of fact, but its formula {f} is a verdict on an action (should_be_performed): '
                           'a thesis of policy, which states its action (D140, K2)')
        # B's policy-as-fact: the made-up policy's case record, its thesis relabelled fact, every record unchanged.
        files = made_up_discussion()
        th = files['case.json']['thesis']
        th['formula'] = 'should_be_performed(%s)' % th.pop('action')
        th['kind'] = 'fact'
        self.fails(files, 'case.json: R14 ', 'its thesis is of fact, but its formula should_be_performed('
                                             'open_library_sundays) is a verdict on an action (should_be_performed)')

    def test_kd13_a_fact_is_a_proposition_over_atoms(self):
        # A's cases 02 and 03, and their kin: the value branch's syntax, but for its evaluative predicate.
        # The case record's error is this one; a record that concludes a malformed formula meets the atoms' rule too.
        for f in ('causes()', 'causes(evening_screen_use,)', 'causes(,poor_sleep)', 'causes(evening_screen_use,,poor_sleep)',
                  'Causes(evening_screen_use,poor_sleep)', 'causes(evening_screen_use,¬poor_sleep)',
                  'causes(evening_screen_use,causes(poor_sleep,evening_screen_use))', 'causes(evening_screen_use',
                  '¬¬causes(evening_screen_use,poor_sleep)', 'Poor_sleep'):
            with self.subTest(formula=f):
                code, errors, out = check_discussion(thesis_alone('fact', f))
                self.assertEqual(code, 1, out)
                self.assertEqual([e for e in errors if e.startswith('case.json')],
                                 [f'case.json: R14 its thesis is of fact, but its formula {f} is not a proposition over '
                                  'atoms: an atom, or a predicate applied to atoms, negated or not (D140)'], out)
        # A's case 04 and KD8's: a predicate over atoms, negated or not, and an atom alone pass the case record; a
        # negated evaluation is a fact by design (KD8).
        for f in ('causes(evening_screen_use,poor_sleep)', '¬causes(evening_screen_use,poor_sleep)', 'poor_sleep',
                  '¬good(evening_screen_use)', ' causes( evening_screen_use , poor_sleep ) '):
            with self.subTest(formula=f):
                code, errors, out = check_discussion(thesis_alone('fact', f))
                self.assertEqual((code, errors), (0, []), out)

    def test_kd14_a_value_does_not_evaluate_an_action_of_the_case(self):
        # A's case 05: the value discussion's thesis, good(public_libraries), where the case declares public_libraries
        # an action; and the same through an alias of it.
        for action, aliases, what in (('public_libraries', [], 'an action of the case'),
                                      ('fund_public_libraries', ['public_libraries'],
                                       "an alias of the case's action fund_public_libraries")):
            with self.subTest(action=action):
                files = thesis_alone('value', 'good(public_libraries)')
                files['lexicon.json'].update(town='the town', fund_public_libraries='the town funds its public libraries')
                files['case.json'].update(actors=[{'id': 'town', 'text': 'The town.'}],
                                          actions=[{'id': action, 'actor': 'town', 'aliases': aliases}])
                self.fails(files, 'case.json: R14 ',
                           f'its thesis is of value, but its formula good(public_libraries) evaluates public_libraries, '
                           f'{what}: a value evaluates a thing, an event or a state that is not an action, and a verdict '
                           'on an action is a thesis of policy (D140, K2)')
        # Its control: a declared action the formula does not name.
        files = thesis_alone('value', 'good(public_libraries)')
        files['lexicon.json'].update(town='the town', fund_public_libraries='the town funds its public libraries')
        files['case.json'].update(actors=[{'id': 'town', 'text': 'The town.'}],
                                  actions=[{'id': 'fund_public_libraries', 'actor': 'town', 'aliases': []}])
        code, errors, out = check_discussion(files)
        self.assertEqual((code, errors), (0, []), out)


def against_the_thesis(kind, formula, files=None):
    """kind_discussion(kind) (or files given) with a second argument by the discussion at its thesis (D096), coded
    with Other: its first premise the first argument's, it concludes formula, and the con claim (lv.3, fx.3) is a
    rebuttal of it at that conclusion, so that R20's reading of what the argument concludes is the only rule it
    meets. The rebuttal's primary instance is Other and concludes formula's negation: since R3.1, an attack concludes
    against its target (R22, D138), and before it the con claim kept its own conclusion, which rebutted some of the
    formulas it was put against with that very formula or another subject's. The files, the thesis's claim and the
    argument's id."""
    files = files or kind_discussion(kind)
    first = files['case.json']['thesis']['claim']
    thesis = record_of(files, first)
    ins = {'id': first + '#3', 'primary': False, 'by': 'the discussion',
           'scheme': {'walton_id': 'other', 'compendium': None, 'wag_id': None, 'fit': 'reconstructed', 'confidence': 0.5,
                      'alternatives': []},
           'bindings': {}, 'premises': [copy.deepcopy(thesis['instances'][1]['premises'][0])],
           'conclusion': {'formula': formula, 'en': formula}}
    thesis['instances'].append(ins)
    con = record_of(files, first.split('.')[0] + '.3')
    con['role'] = {'kind': 'rebuttal', 'confidence': 0.8, 'cq': None, 'polarity': 'against'}
    con['target']['actual'] = {'claim': first, 'instance': ins['id'], 'part': 'conclusion', 'formula': formula}
    against = formula[1:] if formula.startswith('¬') else '¬' + formula
    own = con['instances'][0]
    own['scheme'] = {'walton_id': 'other', 'compendium': None, 'wag_id': None, 'fit': 'reconstructed', 'confidence': 0.5,
                     'alternatives': []}
    own['bindings'] = {}
    own['conclusion'] = {'formula': against, 'en': against}
    return files, first, ins['id']


class Contraries(unittest.TestCase):
    """D138 and D140 (d) in change 3 (the build spec of revision 3, §1.7): where R20 accepts, as what an argument by the
    discussion concludes, the statement of the claim it is recorded at or its negation, it accepts too the statement
    with its predicate swapped for a contrary, when the statement is an evaluation (an evaluative predicate, not
    negated): an argument against good(x) may conclude bad(x) or ¬good(x). good and bad are contraries whether declared
    or not; the case may declare more. A fact is met by its negation only. Cases CN1-CN7."""

    def r20(self, files):
        code, errors, out = check_discussion(files)
        self.assertNotIn('Traceback', out)
        return code, [e for e in errors if ' R20 ' in e], errors, out

    def test_cn1_the_contrary_of_a_value(self):
        files, first, iid = against_the_thesis('value', 'bad(public_libraries)')
        code, r20, errors, out = self.r20(files)
        self.assertEqual((code, errors), (0, []), out)

    def test_cn2_the_statement_and_its_negation_as_before(self):
        for f in ('good(public_libraries)', '¬good(public_libraries)'):
            with self.subTest(formula=f):
                code, r20, errors, out = self.r20(against_the_thesis('value', f)[0])
                self.assertEqual((code, errors), (0, []), out)

    def test_cn3_what_is_not_against_an_evaluation(self):
        # ¬bad(x) is not against good(x): both may hold. Nor is another thing's evaluation, or an undeclared predicate.
        for f in ('¬bad(public_libraries)', 'bad(road_repairs_delayed)', 'harmful(public_libraries)'):
            with self.subTest(formula=f):
                files, first, iid = against_the_thesis('value', f)
                code, r20, errors, out = self.r20(files)
                self.assertEqual(code, 1, out)
                self.assertEqual(errors, [f"{first}: R20 {iid} is by the discussion and concludes {f}, neither {first}'s "
                                          "statement (good(public_libraries)) nor its negation nor its contrary "
                                          "(bad(public_libraries)): record it at the claim whose statement it argues"], out)

    def test_cn4_a_declared_contrary(self):
        files, first, iid = against_the_thesis('value', 'harmful(public_libraries)')
        files['case.json']['contraries'] = [['good', 'harmful']]
        code, r20, errors, out = self.r20(files)
        self.assertEqual((code, errors), (0, []), out)
        files, first, iid = against_the_thesis('value', '¬bad(public_libraries)')
        files['case.json']['contraries'] = [['good', 'harmful']]
        code, r20, errors, out = self.r20(files)
        self.assertEqual(errors, [f"{first}: R20 {iid} is by the discussion and concludes ¬bad(public_libraries), neither "
                                  f"{first}'s statement (good(public_libraries)) nor its negation nor its contrary "
                                  "(bad(public_libraries) or harmful(public_libraries)): record it at the claim whose "
                                  "statement it argues"], out)

    def test_cn5_a_fact_is_met_by_its_negation_only(self):
        code, r20, errors, out = self.r20(against_the_thesis('fact', '¬causes(evening_screen_use,poor_sleep)')[0])
        self.assertEqual((code, errors), (0, []), out)
        for f in ('prevents(evening_screen_use,poor_sleep)', 'causes(poor_sleep,evening_screen_use)'):
            with self.subTest(formula=f):
                files, first, iid = against_the_thesis('fact', f)
                code, r20, errors, out = self.r20(files)
                self.assertEqual(errors, [f"{first}: R20 {iid} is by the discussion and concludes {f}, neither {first}'s "
                                          "statement (causes(evening_screen_use,poor_sleep)) nor its negation: record it "
                                          "at the claim whose statement it argues"], out)

    def test_cn6_a_negated_evaluation_has_no_contrary(self):
        # A thesis of fact may be a negated evaluation (KD8): ¬good(x) is met by good(x), its negation, not by bad(x),
        # which both may hold with it.
        files = kind_discussion('fact')
        files['case.json']['thesis']['formula'] = '¬good(evening_screen_use)'
        record_of(files, 'fx.1')['instances'][0]['conclusion']['formula'] = '¬good(evening_screen_use)'
        for f, refused in (('good(evening_screen_use)', False), ('bad(evening_screen_use)', True)):
            with self.subTest(formula=f):
                g, first, iid = against_the_thesis('fact', f, copy.deepcopy(files))
                code, r20, errors, out = self.r20(g)
                mine = [e for e in r20 if e.startswith(f'{first}: R20 {iid} ')]
                self.assertEqual(mine, [f"{first}: R20 {iid} is by the discussion and concludes {f}, neither {first}'s "
                                        "statement (¬good(evening_screen_use)) nor its negation: record it at the claim "
                                        "whose statement it argues"] if refused else [], out)

    def test_cn7_gold_v1_unchanged(self):
        # The policy gold's argument by the discussion concludes the thesis's statement, should_be_performed(tax_meat),
        # which is no evaluation: its R20 reading is as before.
        code, errors, out = run(copy.deepcopy(GOLD))
        self.assertEqual((code, errors), (0, []), out)


def a_rebuttal(formula):
    """Review A's ordinary rebuttal (the reviews of revision 3, A E11: checks/change3.py's rebuttal, its cases 06-09): the
    value discussion with lv.3's instance replaced by a copy of the thesis's bare (none) instance, concluding formula,
    so that no scheme's template supplies the answer; lv.3 stays a rebuttal of good(public_libraries)."""
    files = kind_discussion('value')
    ins = copy.deepcopy(record_of(files, 'lv.1')['instances'][0])
    ins.update(id='lv.3#1', conclusion={'formula': formula, 'en': formula})
    record_of(files, 'lv.3')['instances'] = [ins]
    return files


def b_rebuttals():
    """Review B's rebuttals (the reviews of revision 3, B change3 E1: audit/change3/probe.py), by B's names: lv.3's
    complete instance with its two subjects swapped, so that it concludes bad(road_repairs_delayed), another subject's
    evaluation (wrong_subject_rebuttal); lv.3's instance as Other, concluding the contrary bad(public_libraries)
    (other_valid_rebuttal_control) or the very formula it rebuts (same_side_rebuttal); the value discussion as it is
    (value_control)."""
    value = kind_discussion('value')
    wrong = copy.deepcopy(value)
    text = json.dumps(record_of(wrong, 'lv.3')['instances'][0])
    text = text.replace('public_libraries', '<swap>').replace('road_repairs_delayed', 'public_libraries').replace(
        '<swap>', 'road_repairs_delayed')
    record_of(wrong, 'lv.3')['instances'][0] = json.loads(text)
    other = copy.deepcopy(value)
    ins = record_of(other, 'lv.3')['instances'][0]
    ins['scheme'].update(walton_id='other', fit='reconstructed')
    ins['bindings'] = {}
    same = copy.deepcopy(other)
    record_of(same, 'lv.3')['instances'][0]['conclusion'] = {'formula': 'good(public_libraries)',
                                                            'en': 'good(public_libraries)'}
    return {'wrong_subject_rebuttal': wrong, 'other_valid_rebuttal_control': other, 'same_side_rebuttal': same,
            'value_control': value}


def read_by_r22(it):
    """Whether R22 reads a record: a reply against its target (polarity against), not a proposal of another course, an
    amended action or a backing, at a conclusion or a premise whose instance and formula its target names."""
    r, a = it.get('role') or {}, (it.get('target') or {}).get('actual') or {}
    return (r.get('polarity') == 'against' and r.get('kind') not in ('action_amendment', 'alternative_means', 'premise_backing')
            and a.get('part') in ('conclusion', 'premise') and isinstance(a.get('formula'), str)
            and isinstance(a.get('instance'), str))


class OrdinaryAttacks(unittest.TestCase):
    """R22 (R3.1; D138, D147; the reviews of revision 3: A E11, B change3 E1; verifier V3, whose prototype it follows):
    an attack's primary instance concludes against its target exactly. A reply against its target (polarity against;
    not a proposal of another course, an amended action or a backing) at a conclusion or a premise, whose formula is
    one of its target instance's (R13), concludes that formula's negation or, of an evaluation, its contrary (good and
    bad, and the case's contraries); a bare assertion (none) at a premise concludes its own statement, never the
    formula it attacks (D147). A claim at an exception is R8's, and so is an answer scheme (R11 places it there).
    Before R3.1 nothing read an ordinary attack's conclusion: a rebuttal that concluded its own target, or another
    subject's evaluation, passed both validators. Cases OA1-OA7."""

    fails = Rules.fails
    passes = Rules.passes
    REFUSED = ('lv.3: R22 an attack at the conclusion good(public_libraries) concludes {}, not ¬good(public_libraries) or '
               'bad(public_libraries) (D138)')

    def check(self, files):
        code, errors, out = check_discussion(files)
        self.assertNotIn('Traceback', out)
        return code, errors, out

    def test_oa1_review_a_rebuttals(self):
        # A's cases 06 to 09: a bare rebuttal of good(public_libraries) concluding it (06) or another subject's
        # evaluation (09) is refused; the contrary (07) and the negation (08) pass.
        for n, f, ok in (('06', 'good(public_libraries)', False), ('07', 'bad(public_libraries)', True),
                         ('08', '¬good(public_libraries)', True), ('09', 'bad(road_repairs_delayed)', False)):
            with self.subTest(case=n, formula=f):
                code, errors, out = self.check(a_rebuttal(f))
                self.assertEqual((code, errors), (0, []) if ok else (1, [self.REFUSED.format(f)]), out)

    def test_oa2_review_b_rebuttals(self):
        # B's same-side and wrong-subject rebuttals are refused; its other-valid control and the value discussion pass.
        want = {'wrong_subject_rebuttal': [self.REFUSED.format('bad(road_repairs_delayed)')],
                'same_side_rebuttal': [self.REFUSED.format('good(public_libraries)')]}
        for name, files in b_rebuttals().items():
            with self.subTest(case=name):
                code, errors, out = self.check(files)
                self.assertEqual((code, errors), (1, want[name]) if name in want else (0, []), out)

    def test_oa3_project_reference_v1_passes(self):
        # Its 17 attacks at a conclusion or a premise are read, and none is refused (V3: 0 of 17).
        attacks = [it['kialo_claim_id'] for it in GOLD['items'] if read_by_r22(it)]
        self.assertEqual(len(attacks), 17, attacks)
        code, errors, out = run(copy.deepcopy(GOLD))
        self.assertEqual((code, errors), (0, []), out)
        # Among them its three bare assertions at a premise (D147), each concluding its own statement.
        for cid in ('13292.135', '13292.137', '13292.208'):
            it = item(GOLD, cid)
            self.assertIn(cid, attacks)
            self.assertEqual((primary(it)['scheme']['walton_id'], it['target']['actual']['part']), ('none', 'premise'))
            self.assertNotEqual(primary(it)['conclusion']['formula'], it['target']['actual']['formula'])

    def test_oa4_a_bare_assertion_at_a_premise(self):
        # D147: 13292.135 concludes its own statement; concluding the premise it attacks is refused, and its negation,
        # a bare denial (§4), passes.
        target = 'current_circumstances(meat_production_and_consumption_harm_environment)'
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.135')
        self.assertEqual(it['target']['actual']['formula'], target)

        def conclude(f):
            # Its challenge of its own statement (evidence: "unsupported") follows the statement (R10).
            own = primary(it)
            for ch in it['challenges']:
                if ch['instance'] == own['id'] and ch['formula'] == own['conclusion']['formula']:
                    ch['formula'] = f
            own['conclusion']['formula'] = f
        conclude(target)
        self.fails(g, '13292.135', ['R22'], f'R22 a bare assertion (none) at the premise {target} concludes that very '
                                            'premise: a bare assertion concludes its own statement, never the formula '
                                            'it attacks (D147)')
        conclude('¬' + target)
        self.passes(g)

    def test_oa5_an_attack_on_a_premise_with_a_scheme(self):
        # 13292.192 (Other, an attack on a premise) concluding the premise it attacks, and 13292.33 (Other, an answer
        # at a premise, against) concluding a premise of its own: refused.
        for cid, concl in (('13292.192', 'would_be_realized(deforestation_slowed,reduced_meat_consumption)'),
                           ('13292.33', 'other_protein_cheaper_than_meat')):
            with self.subTest(claim=cid):
                g = copy.deepcopy(GOLD)
                it = item(g, cid)
                tf = it['target']['actual']['formula']
                primary(it)['conclusion']['formula'] = concl
                self.fails(g, cid, ['R22'], f'R22 an attack at the premise {tf} concludes {concl}, not ¬{tf} (D138)')

    def test_oa6_a_target_r13_refuses_is_not_read_again(self):
        # One defect, one message: a target formula that is not its instance's is R13's alone, and an answer scheme
        # away from the exception R11's (test_r11_an_answer_scheme_away_from_the_exception).
        g = copy.deepcopy(GOLD)
        it = item(g, '13292.192')
        it['target']['actual']['formula'] = 'would_be_realized(deforestation_slowed,crop_production_increased)'
        self.fails(g, '13292.192', ['R13'], 'R13 its target names would_be_realized(deforestation_slowed,'
                                            'crop_production_increased), which is not a premise of')

    def test_oa7_a_declared_contrary(self):
        # Against an evaluation is its declared contrary too: with harmful declared good's contrary, B's Other rebuttal
        # concluding harmful(public_libraries) passes; ¬bad(public_libraries), which may hold with
        # good(public_libraries), is refused.
        for f, ok in (('harmful(public_libraries)', True), ('¬bad(public_libraries)', False)):
            with self.subTest(formula=f):
                files = b_rebuttals()['other_valid_rebuttal_control']
                files['case.json']['contraries'] = [['good', 'harmful']]
                record_of(files, 'lv.3')['instances'][0]['conclusion'] = {'formula': f, 'en': f}
                code, errors, out = self.check(files)
                self.assertEqual((code, errors), (0, []) if ok else (1, [
                    f'lv.3: R22 an attack at the conclusion good(public_libraries) concludes {f}, not ¬good(public_libraries) '
                    'or bad(public_libraries) or harmful(public_libraries) (D138)']), out)


with open(os.path.join(REPO, 'docs', 'scheme-registry', 'walton-clean', 'walton.yml'), encoding='utf-8') as fh:
    SCHEMES = {s['id']: s for s in yaml.safe_load(fh)['argument_schemes']}
# Atoms of our own for the planted instances of R24, R25 and R26, the engine's examples (wag/internal/carneades:
# change6_round2_test.go's precedent, change6_test.go's popular opinion, rules_f20_test.go's rule_prescriptive and
# defeasible modus ponens), each proposed with its English by the record that names it (D142).
GLOSS = {'heating_rule': 'the rule that a tenant may withhold rent while the heating is left broken',
         'council_case': 'the council tenancy case', 'tribunal_case': "last year's tribunal case",
         'our_tenancy': 'our tenancy', 'their_tenancy': 'their tenancy',
         'we_may_withhold_rent': 'we may withhold our rent', 'they_may_withhold_rent': 'they may withhold their rent',
         'tenants_may_withhold_rent': 'tenants may withhold rent',
         'tap_water_safe': 'the tap water is safe to drink', 'warm_greeting_eases': 'a warm greeting eases a meeting',
         'beef_impact_greater': 'beef does more harm to the climate than other meat',
         'tax_beef_higher': 'beef is taxed more highly than other meat', 'card_paid': 'the bill is paid by card',
         'payment_recorded': 'the payment is recorded', 'payment_rule': "the shop's rule that a card payment is recorded"}


def plant_instance(g, cid, scheme, bindings=None, primary=False, status=None, premises=None, conclusion=None):
    """Plant in cid's record an instance of a scheme of walton.yml, secondary unless primary is asked: its formulas the
    scheme's with the bindings put in, each supplied but where status gives a formula another, its fit reconstructed.
    An other instance has the premises given, as (role, formula) pairs, and the conclusion given; a none instance, a
    bare assertion, the conclusion alone, its fit none. Every atom of GLOSS that it names is proposed by the record,
    with its English (D142). Returns the instance."""
    it = item(g, cid)
    bindings = dict(bindings or {})
    sub = lambda f: re.sub(r'\b[A-Z][A-Za-z0-9_]*\b', lambda m: bindings.get(m.group(0), m.group(0)), f)
    if scheme in ('other', 'none'):
        pairs, concl = premises or [], conclusion
    else:
        sch = SCHEMES[scheme]
        pairs = [(role, sub(f)) for role, key in (('premise', 'premises'), ('assumption', 'assumptions'),
                                                    ('exception', 'exceptions')) for f in sch.get(key) or []]
        concl = sub(sch['conclusions'][0])
    ins = {'id': next_id(it), 'primary': primary,
           'scheme': {'walton_id': scheme, 'compendium': None, 'wag_id': None,
                      'fit': 'none' if scheme == 'none' else 'reconstructed', 'confidence': 0.5, 'alternatives': []},
           'bindings': bindings,
           'premises': [{'role': role, 'formula': f, 'en': f, 'status': (status or {}).get(f, 'supplied')}
                        for role, f in pairs],
           'conclusion': {'formula': concl, 'en': concl}}
    it['instances'].append(ins)
    for x in sorted(set(re.findall(r'[a-z][a-z0-9_]*', json.dumps([pairs, concl]))) & set(GLOSS)):
        it.setdefault('proposed_atoms', {})[x] = GLOSS[x]
    return ins


class RuleFamilyConclusions(unittest.TestCase):
    """R24 (guidelines §3.2; D024, D058; proposal D186 #3 and X4; the D047 review of change 6, round 3): a conclusion of
    the rule family is about one case. exception_to_rule's S is its conclusion for its current case C2; the established
    rule's C is the conclusion about its case at hand, which the bridge from an exceptional case ties to that case X by
    case_of(C,X) (OC19). Across the file, none is bound for two cases. No formula of exception_to_rule ties S to C2, so
    a precedent's similarity to c2 combines with has_conclusion(R,s3) where s3 is c3's: refused wherever a binding of
    the file ties s3 to c3, crossed or reused alike, and not where none does (cases PC1-PC6). The instances are planted
    in the gold, secondary, their atoms proposed; examples of our own (the engine's, change6_round2_test.go)."""

    TAIL = (": bind each case's conclusion to an atom of its own, never to one that another case shares, and name each "
            'case with one atom (guidelines §3.2; D024, D186)')

    def precedent(self, g, cid, s, c2, c='council_case'):
        return plant_instance(g, cid, 'exception_to_rule', {'S': s, 'C': c, 'C2': c2, 'R': 'heating_rule'})['id']

    def bridge(self, g, cid, c, x):
        """OC19's two instances: the exceptional case X, and the bridge from it, whose case_of(C,X) ties C to X."""
        plant_instance(g, cid, 'exceptional', {'R': 'heating_rule', 'X': x})
        return plant_instance(g, cid, 'bridge_from_exceptional_case', {'R': 'heating_rule', 'X': x, 'C': c})['id']

    def refused(self, cid, iid, var, s, case, *others):
        """R24's message at iid, whose var binds s for case, naming the others ((instance, variable, case))."""
        return (f'{cid}: R24 {iid} binds {var} to {s}, its conclusion about the case {case}, but '
                + ', and '.join(f'{o} binds {v} to it for the case {c}' for o, v, c in others) + self.TAIL)

    def check(self, g, want):
        code, errors, out = run(g)
        self.assertNotIn('Traceback', out)
        self.assertEqual((code, sorted(errors)), (1 if want else 0, sorted(want)), out)

    def test_pc1_each_case_its_own_conclusion(self):
        # Two current cases of one precedent, each its own conclusion, in two records or in one; two precedents for
        # one case, which share its conclusion; a precedent and an exceptional case for one case, its conclusion the
        # bridge's C: one case, one conclusion. All pass.
        for name, plant in (
                ('two records', lambda g: (self.precedent(g, '13292.7', 'we_may_withhold_rent', 'our_tenancy'),
                                           self.precedent(g, '13292.12', 'they_may_withhold_rent', 'their_tenancy'))),
                ('one record', lambda g: (self.precedent(g, '13292.7', 'we_may_withhold_rent', 'our_tenancy'),
                                          self.precedent(g, '13292.7', 'they_may_withhold_rent', 'their_tenancy'))),
                ('two precedents', lambda g: (
                    self.precedent(g, '13292.7', 'we_may_withhold_rent', 'our_tenancy'),
                    self.precedent(g, '13292.12', 'we_may_withhold_rent', 'our_tenancy', c='tribunal_case'))),
                ('a precedent and the bridge', lambda g: (
                    self.precedent(g, '13292.7', 'we_may_withhold_rent', 'our_tenancy'),
                    self.bridge(g, '13292.12', 'we_may_withhold_rent', 'our_tenancy')))):
            with self.subTest(case=name):
                g = copy.deepcopy(GOLD)
                plant(g)
                self.check(g, [])

    def test_pc2_a_conclusion_reused_for_another_case(self):
        # One S for two current cases (D186: an exception that names one leaves it standing through the other's
        # application): refused at each, naming the other; a third instance names only those of another case.
        g = copy.deepcopy(GOLD)
        a = self.precedent(g, '13292.7', 'tenants_may_withhold_rent', 'our_tenancy')
        b = self.precedent(g, '13292.12', 'tenants_may_withhold_rent', 'their_tenancy')
        self.check(g, [self.refused('13292.7', a, 'S', 'tenants_may_withhold_rent', 'our_tenancy', (b, 'S', 'their_tenancy')),
                       self.refused('13292.12', b, 'S', 'tenants_may_withhold_rent', 'their_tenancy', (a, 'S', 'our_tenancy'))])
        self.assertEqual(self.refused('13292.7', a, 'S', 'tenants_may_withhold_rent', 'our_tenancy', (b, 'S', 'their_tenancy')),
                         f'13292.7: R24 {a} binds S to tenants_may_withhold_rent, its conclusion about the case our_tenancy, '
                         f'but {b} binds S to it for the case their_tenancy: bind each case\'s conclusion to an atom of its '
                         'own, never to one that another case shares, and name each case with one atom (guidelines §3.2; '
                         'D024, D186)')
        c = self.precedent(g, '13292.11', 'tenants_may_withhold_rent', 'their_tenancy', c='tribunal_case')
        self.check(g, [self.refused('13292.7', a, 'S', 'tenants_may_withhold_rent', 'our_tenancy',
                                    (c, 'S', 'their_tenancy'), (b, 'S', 'their_tenancy')),
                       self.refused('13292.12', b, 'S', 'tenants_may_withhold_rent', 'their_tenancy', (a, 'S', 'our_tenancy')),
                       self.refused('13292.11', c, 'S', 'tenants_may_withhold_rent', 'their_tenancy', (a, 'S', 'our_tenancy'))])
        # In one record, so too.
        g = copy.deepcopy(GOLD)
        a = self.precedent(g, '13292.7', 'tenants_may_withhold_rent', 'our_tenancy')
        b = self.precedent(g, '13292.7', 'tenants_may_withhold_rent', 'their_tenancy')
        self.check(g, [self.refused('13292.7', a, 'S', 'tenants_may_withhold_rent', 'our_tenancy', (b, 'S', 'their_tenancy')),
                       self.refused('13292.7', b, 'S', 'tenants_may_withhold_rent', 'their_tenancy', (a, 'S', 'our_tenancy'))])

    def test_pc3_crossed_distinct_atoms(self):
        # The review's case: a similarity for our_tenancy combined with has_conclusion(R,they_may_withhold_rent), the
        # conclusion that their_tenancy's own precedent binds, or that their exceptional case's bridge ties to their
        # tenancy by case_of: refused at both, since which of the two is crossed no binding says.
        g = copy.deepcopy(GOLD)
        a = self.precedent(g, '13292.7', 'they_may_withhold_rent', 'our_tenancy')
        b = self.precedent(g, '13292.12', 'they_may_withhold_rent', 'their_tenancy')
        self.check(g, [self.refused('13292.7', a, 'S', 'they_may_withhold_rent', 'our_tenancy', (b, 'S', 'their_tenancy')),
                       self.refused('13292.12', b, 'S', 'they_may_withhold_rent', 'their_tenancy', (a, 'S', 'our_tenancy'))])
        g = copy.deepcopy(GOLD)
        a = self.precedent(g, '13292.7', 'they_may_withhold_rent', 'our_tenancy')
        b = self.bridge(g, '13292.12', 'they_may_withhold_rent', 'their_tenancy')
        self.check(g, [self.refused('13292.7', a, 'S', 'they_may_withhold_rent', 'our_tenancy', (b, 'C', 'their_tenancy')),
                       self.refused('13292.12', b, 'C', 'they_may_withhold_rent', 'their_tenancy', (a, 'S', 'our_tenancy'))])

    def test_pc4_a_crossing_no_binding_shows(self):
        # What no record check can see: our tenancy's precedent concluding their conclusion, and theirs ours, with no
        # other binding of either. Each S is bound for one case, and nothing in the formulas or the bindings says which
        # case an atom is about; only a formula of exception_to_rule that names C2 with S would make the crossing a
        # premise of the record, which a reply can attack and this rule read. It passes: pinned, not endorsed.
        g = copy.deepcopy(GOLD)
        self.precedent(g, '13292.7', 'they_may_withhold_rent', 'our_tenancy')
        self.precedent(g, '13292.12', 'we_may_withhold_rent', 'their_tenancy')
        self.check(g, [])

    def test_pc5_the_established_rules_conclusion_through_the_bridge(self):
        # The established rule's C, as the bridge's case_of(C,X) ties it to the case at hand, is one case's too (D024,
        # OC19): two exceptional cases whose bridges share one C are refused at each.
        g = copy.deepcopy(GOLD)
        a = self.bridge(g, '13292.7', 'tenants_may_withhold_rent', 'our_tenancy')
        b = self.bridge(g, '13292.12', 'tenants_may_withhold_rent', 'their_tenancy')
        self.check(g, [self.refused('13292.7', a, 'C', 'tenants_may_withhold_rent', 'our_tenancy', (b, 'C', 'their_tenancy')),
                       self.refused('13292.12', b, 'C', 'tenants_may_withhold_rent', 'their_tenancy', (a, 'C', 'our_tenancy'))])

    def test_pc6_an_established_rule_names_no_case(self):
        # An established rule that concludes a precedent's S, in the same record or another, is not refused: it names no
        # case (its C is about the case at hand, which only the bridge's case_of names), and it may be the rule applied to
        # the current case itself, beside its precedent, which §3.2 allows.
        for at in ('13292.7', '13292.12'):
            with self.subTest(established_rule_in=at):
                g = copy.deepcopy(GOLD)
                self.precedent(g, '13292.7', 'we_may_withhold_rent', 'our_tenancy')
                plant_instance(g, at, 'established_rule', {'C': 'we_may_withhold_rent', 'R': 'heating_rule'})
                self.check(g, [])


class PopularOpinionReason(unittest.TestCase):
    """R25 (D011; proposal D186; guidelines §8 item 6; the D047 review of change 6, round 3, D186 6): popular opinion's
    reason has its parent in the record. The premise reason_in_favor(A) of bridge_from_popular_opinion, whatever its
    status, and a supplied premise reason_in_favor(A) of any other instance, is the conclusion of a secondary
    popular_opinion instance of the same record, for the same A: refused when there is none, when the record's
    popular_opinion is for another A, or is in another record, or is primary; accepted with its parent, a premise the
    claim states or cites not read (cases PO1-PO6). The instances are planted in 13292.7's record, examples of our own
    (the engine's, change6_test.go)."""

    REASON = 'reason_in_favor(tap_water_safe)'

    def bridged(self, why=''):
        return (f"R25 {{}} is popular opinion's bridge, but no secondary popular_opinion instance of 13292.7 concludes its "
                f"premise {self.REASON}{why}: the bridge carries the reason that the claim's own popular_opinion instance "
                'concludes, and is never counted beside it (D011; guidelines §8 item 6)')

    def supplied(self, why=''):
        return (f"R25 {{}}'s premise {self.REASON} is supplied, but no secondary popular_opinion instance of 13292.7 "
                f'concludes it{why}: popular_opinion is the one scheme that concludes reason_in_favor(A), so a supplied '
                "reason for A is the conclusion of the claim's own popular_opinion instance (D011; guidelines §8 item 6)")

    def popular(self, g, a='tap_water_safe', cid='13292.7', primary=False):
        return plant_instance(g, cid, 'popular_opinion', {'A': a}, primary=primary)['id']

    def bridge(self, g, a='tap_water_safe', status=None):
        return plant_instance(g, '13292.7', 'bridge_from_popular_opinion', {'A': a}, status=status)['id']

    def step(self, g, status='supplied', cite=None):
        """An Other step from the reason to A, as a released record codes one: its premise reason_in_favor(A)."""
        ins = plant_instance(g, '13292.7', 'other', premises=[('premise', self.REASON)], conclusion='tap_water_safe',
                             status={self.REASON: status})
        if cite:
            ins['premises'][0]['cite'] = cite
        return ins['id']

    def check(self, g, want):
        code, errors, out = run(g)
        self.assertNotIn('Traceback', out)
        self.assertEqual((code, errors), (1 if want else 0, want), out)

    def test_po1_the_reason_with_its_parent(self):
        # The bridge and its secondary popular_opinion for the same A pass, the premise written with spaces too; so
        # does an Other step from a supplied reason, with its parent.
        g = copy.deepcopy(GOLD)
        self.popular(g)
        self.bridge(g)
        self.check(g, [])
        inst(g, '13292.7#3')['premises'][0]['formula'] = 'reason_in_favor( tap_water_safe )'
        self.check(g, [])
        g = copy.deepcopy(GOLD)
        self.popular(g)
        self.step(g)
        self.check(g, [])

    def test_po2_no_parent(self):
        g = copy.deepcopy(GOLD)
        b = self.bridge(g)
        self.check(g, ['13292.7: ' + self.bridged().format(b)])
        g = copy.deepcopy(GOLD)
        o = self.step(g)
        self.check(g, ['13292.7: ' + self.supplied().format(o)])

    def test_po3_a_parent_for_another_a_or_in_another_record(self):
        # The record's popular_opinion argues for another A: refused, naming it and what it concludes.
        g = copy.deepcopy(GOLD)
        p = self.popular(g, a='warm_greeting_eases')
        b = self.bridge(g)
        self.check(g, ['13292.7: ' + self.bridged(f' ({p} concludes reason_in_favor(warm_greeting_eases))').format(b)])
        g = copy.deepcopy(GOLD)
        p = self.popular(g, a='warm_greeting_eases')
        o = self.step(g)
        self.check(g, ['13292.7: ' + self.supplied(f' ({p} concludes reason_in_favor(warm_greeting_eases))').format(o)])
        # Another claim's popular_opinion is not the claim's own: the bridge counts its own claim's argument once.
        g = copy.deepcopy(GOLD)
        self.popular(g, cid='13292.12')
        b = self.bridge(g)
        self.check(g, ['13292.7: ' + self.bridged().format(b)])

    def test_po4_the_parent_is_secondary(self):
        # A popular_opinion that is the claim's primary instance, the bridge beside it: refused, whatever else its
        # primary conclusion makes of the claim's role.
        g = copy.deepcopy(GOLD)
        for x in item(g, '13292.7')['instances']:
            x['primary'] = False
        p = self.popular(g, primary=True)
        b = self.bridge(g)
        code, errors, out = run(g)
        self.assertEqual(code, 1, out)
        self.assertIn('13292.7: ' + self.bridged(f' ({p}, which concludes it, is primary)').format(b), errors)
        self.assertTrue(all(e.startswith('13292.7: ') for e in errors), errors)

    def test_po5_a_reason_the_claim_states_or_cites(self):
        # Only a supplied reason is read in another scheme: one the claim states, or cites from another claim (R19), has
        # no parent to find. A bridge's premise needs its parent whatever its status.
        for status, cite in (('explicit', None), ('inferred', '13292.12')):
            with self.subTest(status=status):
                g = copy.deepcopy(GOLD)
                self.step(g, status, cite)
                self.check(g, [])
        g = copy.deepcopy(GOLD)
        b = self.bridge(g, status={self.REASON: 'explicit'})
        self.check(g, ['13292.7: ' + self.bridged().format(b)])

    def test_po6_popular_opinion_alone_concludes_the_reason(self):
        # R25 names popular_opinion as the parent, since it is walton.yml's one scheme that concludes reason_in_favor(A),
        # and the bridge its one scheme with that premise: a scheme added to either is R25's to read.
        concludes = sorted(k for k, s in SCHEMES.items() if any(re.match(r'reason_in_favor\(', f) for f in s['conclusions']))
        takes = sorted(k for k, s in SCHEMES.items()
                       if any(re.match(r'reason_in_favor\(', f) for f in (s.get('premises') or []) + (s.get('assumptions') or [])))
        self.assertEqual((concludes, takes), (['popular_opinion'], ['bridge_from_popular_opinion']))


def reported_lines(out):
    """validate.py's REPORTED lines, R26's findings where it is not asked for as an error, without their indent: as
    many as its heading counts. [] when it reports nothing."""
    lines = out.splitlines()
    at = [k for k, line in enumerate(lines) if line.startswith('REPORTED (')]
    if not at:
        return []
    block = []
    for line in lines[at[0] + 1:]:
        if not line.startswith('  '):
            break
        block.append(line[2:])
    assert len(at) == 1 and re.match(r'REPORTED \((\d+)\)', lines[at[0]]).group(1) == str(len(block)), out
    return block


class GenericSteps(unittest.TestCase):
    """R26 (D138; guidelines §6 item 3, §8 R6.1): a backing or an amendment takes no generic step over its own argument.
    A record whose role is premise_backing or action_amendment, of either polarity, or a cq_answer for a premise of its
    target (polarity for), whose primary instance is a defeasible_modus_ponens or other step that takes as a premise the
    conclusion of another of its instances, one with a scheme of its own, is REPORTED once, naming both, and passes; with
    --d138-steps it is refused (cases GS1-GS3). An attack's step is D138's, and a defence's at an exception R8's: not read
    (GS4); nor is a step from what no such instance concludes, defeasible_modus_ponens's conditional not read (GS5), nor
    one over a none, other or generic instance (GS6). Every case is checked with and without the flag, and the gold
    passes both ways, reporting nothing (GS7). The instances are planted in the gold, the record's own made secondary;
    examples of our own (the engine's, rules_f20_test.go)."""

    OWN = {'A': 'beef_impact_greater', 'C': 'tax_beef_higher'}  # rule_prescriptive's bindings, concluding GROUND
    GROUND = 'is_required(tax_beef_higher)'

    def lift(self, g, cid, concl, step='defeasible_modus_ponens', own='rule_prescriptive', ground=None):
        """In cid's record, its instances made secondary: the claim's own argument (a rule_prescriptive instance, or one
        of own's scheme that concludes GROUND) and, as the primary instance, a generic step of step's scheme from ground
        (GROUND unless it is given) to concl. Returns the step's id and the own instance's."""
        ground = ground or self.GROUND
        for x in item(g, cid)['instances']:
            x['primary'] = False
        if own == 'rule_prescriptive':
            o = plant_instance(g, cid, own, self.OWN)
        elif own == 'defeasible_modus_ponens':
            o = plant_instance(g, cid, own, {'A': 'card_paid', 'B': self.GROUND})
        else:
            o = plant_instance(g, cid, own, premises=[('premise', 'card_paid')] if own == 'other' else [],
                               conclusion=self.GROUND)
        if step == 'defeasible_modus_ponens':
            s = plant_instance(g, cid, step, {'A': ground, 'B': concl}, primary=True)
        else:
            s = plant_instance(g, cid, 'other', premises=[('premise', ground)], conclusion=concl, primary=True)
        return s['id'], o['id']

    def message(self, cid, step, own, w='defeasible_modus_ponens'):
        return (f'{cid}: R26 {step} is a generic step ({w}) over its own instance {own} (rule_prescriptive), whose '
                f'conclusion {self.GROUND} it takes as a premise: a backing or an amendment takes no step; its own argument '
                'is the primary instance (D138; guidelines §6 item 3, §8 R6.1)')

    def check(self, g, want):
        """validate.py passes g with R26's findings want REPORTED, and no error; with --d138-steps it refuses them, the
        same lines its errors, and reports nothing."""
        code, errors, out = run(g)
        self.assertNotIn('Traceback', out)
        self.assertEqual((code, errors, reported_lines(out)), (0, [], want), out)
        code, errors, out = run(g, args=['--d138-steps'])
        self.assertNotIn('Traceback', out)
        self.assertEqual((code, errors, reported_lines(out)), (1 if want else 0, want, []), out)

    def test_gs1_a_backings_step(self):
        # A premise_backing whose primary instance is a generic step from its own argument's conclusion to the premise
        # it backs, defeasible_modus_ponens or other, the step's premise written with spaces too.
        for w in ('defeasible_modus_ponens', 'other'):
            with self.subTest(step=w):
                g = copy.deepcopy(GOLD)
                s, o = self.lift(g, '13292.3', 'good(reduced_unhealthy_meat_consumption)', step=w)
                self.check(g, [self.message('13292.3', s, o, w)])
        self.assertEqual(self.message('13292.3', '13292.3#3', '13292.3#2'),
                         '13292.3: R26 13292.3#3 is a generic step (defeasible_modus_ponens) over its own instance '
                         '13292.3#2 (rule_prescriptive), whose conclusion is_required(tax_beef_higher) it takes as a premise: '
                         'a backing or an amendment takes no step; its own argument is the primary instance (D138; '
                         'guidelines §6 item 3, §8 R6.1)')
        g = copy.deepcopy(GOLD)
        s, o = self.lift(g, '13292.3', 'good(reduced_unhealthy_meat_consumption)')
        for pm in inst(g, s)['premises']:
            if pm['formula'] == self.GROUND:
                pm['formula'] = 'is_required( tax_beef_higher )'
        self.check(g, [self.message('13292.3', s, o)])

    def test_gs2_an_answer_for_a_premise(self):
        # A cq_answer for a premise of its target (polarity for) is a backing (§8, R6.1).
        g = copy.deepcopy(GOLD)
        s, o = self.lift(g, '13292.141', 'causes(meat_production,significant_ghg_emissions)')
        self.check(g, [self.message('13292.141', s, o)])

    def test_gs3_an_amendments_step(self):
        # An amendment is coded for its amended action with its own scheme (OC6), whether it is for its target
        # (13292.46) or against it (13292.190).
        for cid, concl in (('13292.46', 'should_be_performed(tax_meat)'), ('13292.190', '¬should_be_performed(tax_meat)')):
            with self.subTest(claim=cid):
                g = copy.deepcopy(GOLD)
                s, o = self.lift(g, cid, concl)
                self.check(g, [self.message(cid, s, o)])

    def test_gs4_an_attack_and_a_defence_at_an_exception_take_their_step(self):
        # D138 wants an attack's step: a rebuttal's, to the opposite of its target's conclusion, and a premise attack's,
        # to its premise's negation (R22), as the gold's 13292.29 and 13292.233 have theirs. A defence at an exception
        # (a cq_answer for it) steps to the exception's negation (R8; §7, R5.4). None is read.
        for cid, concl in (('13292.5', '¬should_be_performed(tax_meat)'),
                           ('13292.204', '¬brings_about(tax_meat,starvation_from_reduced_meat_access)')):
            with self.subTest(claim=cid):
                g = copy.deepcopy(GOLD)
                self.lift(g, cid, concl)
                self.check(g, [])
        g = copy.deepcopy(GOLD)
        item(g, '13292.182')['role']['polarity'] = 'for'
        self.lift(g, '13292.182', '¬interference(reduced_meat_consumption,more_anemia_cases)')
        self.check(g, [])

    def test_gs5_a_step_from_what_no_instance_concludes(self):
        # A backing's defeasible_modus_ponens from a ground that no instance of the record concludes, its own argument
        # concluding another formula, is not read; nor is the step's conditional, which an instance of the record
        # concludes here (an established rule that a card payment is recorded): the ground is its premise read.
        g = copy.deepcopy(GOLD)
        self.lift(g, '13292.3', 'good(reduced_unhealthy_meat_consumption)', ground='card_paid')
        self.check(g, [])
        g = copy.deepcopy(GOLD)
        for x in item(g, '13292.3')['instances']:
            x['primary'] = False
        plant_instance(g, '13292.3', 'established_rule', {'R': 'payment_rule', 'C': 'defeasibly_implies(card_paid,payment_recorded)'})
        plant_instance(g, '13292.3', 'defeasible_modus_ponens', {'A': 'card_paid', 'B': 'payment_recorded'}, primary=True)
        self.check(g, [])

    def test_gs6_a_step_over_a_none_other_or_generic_instance(self):
        # The instance whose conclusion the step takes is the claim's own argument only when it has a scheme of its own:
        # a bare assertion (none), an other step or a defeasible_modus_ponens step is none.
        for own in ('none', 'other', 'defeasible_modus_ponens'):
            with self.subTest(own=own):
                g = copy.deepcopy(GOLD)
                self.lift(g, '13292.3', 'good(reduced_unhealthy_meat_consumption)', own=own)
                self.check(g, [])

    def test_gs7_the_gold_and_the_flag(self):
        # The gold reports nothing and passes with the flag too: its two generic steps over a claim's own argument are
        # attacks' (13292.29, a rebuttal, and 13292.233, an answer against a premise). The OK line names R26 only when it
        # is asked for. Two records' findings are reported in the file's order, counted in the heading.
        for args in ([], ['--d138-steps']):
            with self.subTest(args=args):
                code, errors, out = run(GOLD, args=args)
                self.assertEqual((code, errors, reported_lines(out)), (0, [], []), out)
                self.assertEqual(('R26 ' in out.splitlines()[-1], out.splitlines()[-1].startswith('OK: ')), (bool(args), True), out)
        g = copy.deepcopy(GOLD)
        a = self.lift(g, '13292.3', 'good(reduced_unhealthy_meat_consumption)')
        b = self.lift(g, '13292.46', 'should_be_performed(tax_meat)')
        self.check(g, [self.message('13292.46', *b), self.message('13292.3', *a)])
        code, errors, out = run(g)
        self.assertIn('\nREPORTED (2), not refused: R26, which records made before it were not held to (--d138-steps '
                      'refuses them; docs/annotation-records.md §10):\n  13292.46: R26 ', out)


if __name__ == '__main__':
    unittest.main()
