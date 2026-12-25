"""Validate gold.json and lexicon.json (or another annotation file).

    python3 -I validate.py [ANNOTATIONS.json] [--case CASE.json] [--items ITEMS.json] [--lexicon LEXICON.json]
                           [--named-other] [--d138-steps]

--named-other adds R23, a rule of the records made under the guidelines' version 5 (§7, R5.5): an item with an
`other` instance names its pattern in notes.candidate_pattern.

--d138-steps makes R26 an error (D138; the guidelines' §6 item 3 and §8, R6.1): a backing or an amendment takes no
generic step over its own argument. Without it, R26's findings are REPORTED, not errors, and the file passes all the
same: records made before the check, the releases among them, were not held to it.

Everything it reads is in the repository: walton.yml
(docs/scheme-registry/walton-clean/), the compendium links
(docs/scheme-registry/links.json: which walton.yml formula each of the
book's critical questions is about; labels only, no book text), the
game's schemes.json, critical_questions.json and edges.json (wag/data/nascq/),
the lexicon (the file --lexicon names; else, when --case names a case record,
the lexicon.json beside it, if there is one; else lexicon.json beside this
file), and, for format 2, the case record (case.json, beside this file unless
--case names another) and the typed places of the predicates
(wag/data/annotation/positions.json). Paths are relative to this file, so it
runs from any directory. Its summary line gives the sha256 (first 12 hex) of
the annotation file, the case record, the lexicon and items.json it checked.

ANNOTATIONS defaults to gold.json. A file that is not the adjudicated gold
(an annotator's, or a model's from wag-llm annotate) is checked the same way,
except for the adjudication records and the pinned inputs.

A file is format 2 when it says so ("format": "wag-annotation/2";
docs/annotation-records.md, decision D092), else format 1: format 1 is
checked by the rules it was made under (R1-R11), format 2 by R2-R22, R24 and R25, and R26, which it
reports, or with --d138-steps refuses."""
import hashlib, json, os, re, sys
import yaml
# The batch's JSON reader, gojson.py beside this file, loaded by its path (case GJ1): not through
# sys.path, which would put this folder before every later import of the process, nor from sys.modules,
# where another folder's copy may be; and without writing bytecode into the checkout.
def _load_gojson():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'wag_gojson', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gojson.py'))
    module = importlib.util.module_from_spec(spec)
    before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = before
    return module


_gojson = _load_gojson()
go_load, spellings = _gojson.load, _gojson.spellings

DOC = os.path.dirname(os.path.abspath(__file__)) + '/'
REPO = os.path.normpath(DOC + '../..') + '/'
ARGS = sys.argv[1:]
# R23 (guidelines §7, R5.5; change 5, D172): an item with an `other` instance names its pattern in
# notes.candidate_pattern. A rule of the records made under the guidelines' version 5, so it is asked for
# (--named-other): records made before it, the gold among them, were not held to it.
NAMED_OTHER = '--named-other' in ARGS
if NAMED_OTHER:
    ARGS.remove('--named-other')
# R26 (D138; guidelines §6 item 3, §8 R6.1): a backing or an amendment takes no generic step over its own argument.
# Records made before the check, the releases among them, were not held to it, so by default its findings are
# reported (REPORTED, below), not errors; it is asked for as an error (--d138-steps), as R23 is asked for.
D138_STEPS = '--d138-steps' in ARGS
if D138_STEPS:
    ARGS.remove('--d138-steps')
REPIN = '--repin' in ARGS
if REPIN:
    ARGS.remove('--repin')
CASE = DOC + 'case.json'
CASE_GIVEN = '--case' in ARGS
if CASE_GIVEN:
    i = ARGS.index('--case')
    CASE = ARGS[i + 1]
    del ARGS[i:i + 2]
# Another items.json (its claims' Kialo parents) for the planted-defect tests,
# which need a claim with more parents than batch 2 has; pinned like the rest.
ITEMS = DOC + 'items.json'
if '--items' in ARGS:
    i = ARGS.index('--items')
    ITEMS = ARGS[i + 1]
    del ARGS[i:i + 2]
# The case's own lexicon (E3 of the external findings of 2026-12-05: batch 2's was read for every case, so a
# new discussion's actors and actions failed R14): the one --lexicon names, else the one beside the case
# record --case names, else batch 2's.
LEX = DOC + 'lexicon.json'
if '--lexicon' in ARGS:
    i = ARGS.index('--lexicon')
    LEX = ARGS[i + 1]
    del ARGS[i:i + 2]
elif CASE_GIVEN and os.path.exists(os.path.join(os.path.dirname(os.path.abspath(CASE)), 'lexicon.json')):
    LEX = os.path.join(os.path.dirname(os.path.abspath(CASE)), 'lexicon.json')
ANN = ARGS[0] if ARGS else DOC + 'gold.json'
# The file checked is read as Go reads an annotation file (case AN2): its JSON so, and its names as
# written, two spellings of items or format refused (AN1).
try:
    gold = go_load(ANN)
except (OSError, ValueError) as e:
    print(f'ERRORS (1):\n{os.path.basename(ANN)}: {e}'); sys.exit(1)
if not isinstance(gold, dict) or spellings(gold, ('items', 'format')):
    print(f'ERRORS (1):\n{os.path.basename(ANN)}: '
          + (spellings(gold, ('items', 'format')) if isinstance(gold, dict) else 'is not an object')); sys.exit(1)
IS_GOLD = gold.get('annotator') == 'gold'
FORMAT = gold.get('format')
if FORMAT not in (None, 'wag-annotation/1', 'wag-annotation/2'):
    print(f'ERRORS (1):\n{os.path.basename(ANN)}: the file is in format {FORMAT!r}: this reads format 1 (no "format", '
          'or wag-annotation/1) and wag-annotation/2')
    sys.exit(1)
F2 = FORMAT == 'wag-annotation/2'
# The file's items as Go's parseAnnotationFile reads them (cases AN2-AN4): null is none; each an object
# whose numbers are within float64's range, with a claim id Go's TrimSpace leaves something of, given
# once; refused otherwise, one line naming the file (N5 of the check of M: a lone Items was not named so).
try:
    _gojson.annotation_items(gold)
except ValueError as e:
    print(f'ERRORS (1):\n{os.path.basename(ANN)}: {e}'); sys.exit(1)
if gold['items'] is None:
    gold['items'] = []
# A file with no format is format 1, as Go reads it; one whose instances have ids, as only format 2's do,
# has lost its format, and format 1's rules cannot read its records (case AN4b): refused in one line.
if FORMAT is None and any(isinstance(it, dict) and isinstance(it.get('instances'), list)
                  and any(isinstance(x, dict) and 'id' in x for x in it['instances']) for it in gold['items']):
    print(f'ERRORS (1):\n{os.path.basename(ANN)}: has no format, so it is read as format 1, as Go reads it, but its '
          'instances have ids, as format 2\'s do: a format-2 file says "format": "wag-annotation/2"'); sys.exit(1)
WALTON_PATH = REPO + 'docs/scheme-registry/walton-clean/walton.yml'
# A format-1 file is a kept version (D039: the gold before format 2 is kept as
# it was): it is checked against the walton.yml it was made with, which
# format1/ keeps, so that a later change to a scheme does not fail it.
if not F2 and os.path.exists(DOC + 'format1/walton.yml'):
    WALTON_PATH = DOC + 'format1/walton.yml'
try:
    lex = json.load(open(LEX, encoding='utf-8'))
except (OSError, ValueError) as e:
    print(f'ERRORS (1):\nlexicon.json: {LEX}: {getattr(e, "strerror", None) or e}'); sys.exit(1)
if not isinstance(lex, dict):
    print(f'ERRORS (1):\nlexicon.json: {LEX} is not an object of atoms'); sys.exit(1)
# items.json is checked whole before any rule reads it (source_errors, below).
try:
    ITEMS_DOC = go_load(ITEMS)
except (OSError, ValueError) as e:
    print(f'ERRORS (1):\nitems.json: {e}'); sys.exit(1)
WALTON = yaml.safe_load(open(WALTON_PATH, encoding='utf-8'))
W = {s['id']: s for s in WALTON['argument_schemes']}
# walton.yml's predicates of no argument (sign's more_reliable/0): a formula,
# not an atom of the lexicon.
NULLARY = {k[:-2] for k in WALTON.get('language') or {} if k.endswith('/0')}
# Upstream IDs renamed in the cleaned file read as their new ones.
MIGRATED = json.load(open(REPO + 'docs/scheme-registry/walton-clean/id-migrations.json'))['schemes']
for old, new in MIGRATED.items():
    W[old] = W[new]
# Scheme IDs a decision retired with no one successor (a split is not a rename: id-migrations.json maps one id to
# one), each with its successors and the decision: a record that names one is refused with them (since change 6:
# rule, D026). The annotation check reads the same list (wag/internal/annotate).
RETIRED_PATH = REPO + 'wag/data/annotation/retired.json'
RETIRED = json.load(open(RETIRED_PATH, encoding='utf-8'))['schemes']

def unknown_scheme(wid):
    """The message for a walton_id walton.yml lacks: for a retired one, what replaced it and the decision."""
    r = RETIRED.get(wid) if isinstance(wid, str) else None
    if not r:
        return f'unknown walton_id {wid}'
    return f'unknown walton_id {wid}: retired by {r["decision"]}, replaced by {" or ".join(r["replaced_by"])}'
comp = json.load(open(REPO + 'docs/scheme-registry/links.json'))['entries']
NASCQ = REPO + 'wag/data/nascq/'
# A format-1 file is checked against the game's questions the format-1 gold was
# made with (the annotators' files of 2026-10-13 were made with earlier ones):
# since step C5.2 (docs/c5-game.md) the game asks questions at formulas where it
# asked none (the weighing exceptions, too_slight, the modal premises), which R2
# would ask a kept version to name. They are the files frozen in
# wag/data/frozen/e7141ec8dea379bc, the game's data from 2026-10-15 to step
# C5.1's switch: the NASCQ files of WAG 96c3c5a, where the format-1 gold was made.
if not F2:
    NASCQ = REPO + 'wag/data/frozen/e7141ec8dea379bc/nascq/'
edges = json.load(open(NASCQ + 'edges.json'))['ask_edges']
cqs = json.load(open(NASCQ + 'critical_questions.json'))
WAG2W = {k: v['carneades_id'] for k, v in json.load(open(NASCQ + 'schemes.json')).items()}
# The game's scheme that plays each walton.yml scheme (R16: an instance's wag_id).
GAME_OF = {w: k for k, w in WAG2W.items()}
# The answer schemes (D075): each concludes an exception of another scheme. Since change 5 (proposal D173,
# 2026-12-16) also factor_interference, slight_consequence, relevant_difference and better_course.
# Since change 6 (proposal D019-D020-D024-D026, D108, 2026-12-24) also bridge_from_exceptional_case, which concludes
# the established rule's exception rule_exception_or_excuse(R,C); and (proposal D186, 2026-12-24) greater_good,
# good_outweighs_bad's domain version (D083, candidate C013).
ANSWER_SCHEMES = ('bad_outweighs_good', 'good_outweighs_bad', 'better_means', 'finding_out_first',
                  'factor_interference', 'slight_consequence', 'relevant_difference', 'better_course',
                  'bridge_from_exceptional_case', 'greater_good')
errors, unresolved_values = [], []
# R26's findings, when it is not asked for as an error (D138_STEPS): reported before the errors, and no error.
reported = []
def err(m): errors.append(m)

def split_args(s):
    out, d, cur = [], 0, ''
    for ch in s:
        if ch == ',' and d == 0:
            out.append(cur); cur = ''; continue
        d += ch == '('; d -= ch == ')'; cur += ch
    if cur: out.append(cur)
    return [a.strip() for a in out]

def parse(f):
    f = f.strip(); neg = f.startswith('¬'); f = f[1:] if neg else f
    m = re.match(r'^([a-z_][A-Za-z0-9_\-]*)\((.*)\)$', f)
    return (neg, m.group(1), split_args(m.group(2))) if m else (neg, None, [f])

def atoms(f):
    neg, p, args = parse(f)
    if p is None: return [] if args[0] in NULLARY else [args[0]]
    out = []
    for a in args:
        out += atoms(a) if ('(' in a or a.startswith('¬')) else [a]
    return out

def nows(f):
    """A formula without spaces: 'f(a, b)' and 'f(a,b)' are the same formula. Space is what Go's
    strings.Fields takes for it (GO_SPACE, below), as the Go check's compact reads a formula: Python's
    \\s also takes U+001C to U+001F (the independent review of D096's application, N1; RC21)."""
    return re.sub('[' + re.escape(GO_SPACE) + ']+', '', f or '')

def cq_key(f):
    """Where R2 looks for a formula's questions, in its table and at a target alike: the formula's
    predicate, or, for a formula of no arguments, the formula itself; read without negation and
    without Go's whitespace, as compact reads it (case MG10: before, a target was looked up by its
    predicate alone, which a formula of no arguments lacks, and one written with a space before its
    parenthesis was not read)."""
    neg, p, args = parse(nows(f))
    return p if p is not None else args[0]

def goals(ins):
    """An instance's goal premises, as goal_of_agent(P,G) (R9). Two-person
    practical reasoning states its agent's goal in its first premise,
    tells_intend(A,X,B), that A intends to realize X, read as
    goal_of_agent(A,X) (D093(b)); the bridge from continuing in
    ought_to_continue(P,G), that P ought to continue trying to realize G,
    read as goal_of_agent(P,G) (D093(f))."""
    out = []
    for p in (ins or {}).get('premises', []):
        neg, name, args = parse(p['formula'])
        if name == 'goal_of_agent':
            out.append(nows(p['formula']))
        elif name == 'tells_intend' and len(args) == 3:
            out.append(('¬' if neg else '') + nows(f'goal_of_agent({args[0]},{args[1]})'))
        elif name == 'ought_to_continue' and len(args) == 2:
            out.append(('¬' if neg else '') + nows(f'goal_of_agent({args[0]},{args[1]})'))
    return sorted(out)

def subst(f, b):
    return re.sub(r'\b[A-Z][A-Za-z0-9_]*\b', lambda m: b[m.group(0)] if isinstance(b.get(m.group(0)), str) else m.group(0), f)

# The characters Go's strings.TrimSpace removes (Python's str.strip also removes U+001C-U+001F).
GO_SPACE = '\t\n\v\f\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000'

def marker(v, kind):
    """{"unresolved": why} or {"unstated": why} (docs/annotation-records.md §8), its reason blank
    exactly when Go finds it blank (strings.TrimSpace; case A5)."""
    return isinstance(v, dict) and set(v) == {kind} and isinstance(v[kind], str) and v[kind].strip(GO_SPACE) != ''

def text(v):
    return isinstance(v, str) and v.strip() != ''

def item_rev(it):
    """An item's revision: the SHA-256 of the item without its adjudication and
    verification, in canonical JSON (docs/annotation-records.md §9)."""
    x = {k: v for k, v in it.items() if k not in ('adjudication', 'verified')}
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()

def sha256_file(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

def valid_date(d):
    import datetime
    try:
        return isinstance(d, str) and re.match(r'^\d{4}-\d{2}-\d{2}$', d) and bool(datetime.date.fromisoformat(d))
    except ValueError:
        return False

def source_errors(doc):
    """items.json, read whole before any rule reads it (docs/annotation-records.md §1; F5 of the
    external review of exchange 3, cases SC1-SC6, SC12 and SC17-SC20): its discussion an object that
    names its thesis (thesis_claim_id, a text as written, one spelling: this reads only batches made
    from Kialo, whose import names it); its items a list of objects, each with a kialo_claim_id (a text,
    not blank as Go trims it, used once) and a text; its context lists where given and not null;
    kialo_parents a list of objects with a text claim_id and relation, which R7 reads, and [] only for
    the thesis the discussion names, which gives [] (SC19: so the thesis the rules read by its name is
    the claim with no Kialo parent). An entry of ancestors, siblings or children that is not a claim is
    R19's to skip (CT16), not refused."""
    if isinstance(doc, dict) and spellings(doc, ('discussion', 'items')):
        return [f'items.json: {spellings(doc, ("discussion", "items"))}']
    its = doc.get('items') if isinstance(doc, dict) else None
    if not isinstance(its, list) or not all(isinstance(i, dict) for i in its):
        return ['items.json: its items are not a list of objects']
    disc = doc.get('discussion')
    if disc is not None and not isinstance(disc, dict):
        return ['items.json: its discussion is not an object']
    if disc is not None and spellings(disc, ('thesis_claim_id',)):
        return [f'items.json: its discussion: {spellings(disc, ("thesis_claim_id",))}']
    thesis = (disc or {}).get('thesis_claim_id')
    if thesis is not None and not isinstance(thesis, str):
        return ["items.json: its discussion's thesis_claim_id is not a text"]
    if thesis is None or thesis.strip(GO_SPACE) == '':
        return ['items.json: its discussion names no thesis (thesis_claim_id): a batch made from Kialo names it']
    out, seen = [], set()
    for n, it in enumerate(its, 1):
        cid = it.get('kialo_claim_id')
        if not isinstance(cid, str) or cid.strip(GO_SPACE) == '':
            out.append(f'items.json: item {n} has no kialo_claim_id'); continue
        two = spellings(it, ('kialo_claim_id', 'text'))
        if two:
            out.append(f'items.json: item {n}: {two}'); continue
        if cid in seen:
            out.append(f'items.json: two items are {cid}'); continue
        seen.add(cid)
        if not isinstance(it.get('text'), str):
            out.append(f'{cid}: in items.json, its text is not a text')
        parents = it.get('kialo_parents')
        if not isinstance(parents, list):
            out.append(f'{cid}: in items.json, kialo_parents is not a list of its Kialo parents (the thesis has [])')
        else:
            for k, x in enumerate(parents, 1):
                if not (isinstance(x, dict) and isinstance(x.get('claim_id'), str) and isinstance(x.get('relation'), str)):
                    out.append(f'{cid}: in items.json, kialo_parents entry {k} is not a Kialo parent '
                               '(an object with a text claim_id and relation)')
            if parents == [] and cid != thesis:
                out.append(f'{cid}: in items.json, kialo_parents is [], but the thesis the discussion names is {thesis}: '
                           'only the thesis has no Kialo parent')
            if parents and cid == thesis:
                out.append(f'{cid}: in items.json, the thesis the discussion names has a Kialo parent')
        for field in ('ancestors', 'siblings', 'children'):
            if it.get(field) is not None and not isinstance(it[field], list):
                out.append(f'{cid}: in items.json, {field} is not a list')
    return out

SOURCE_ERRORS = source_errors(ITEMS_DOC)
if SOURCE_ERRORS:
    print(f'ERRORS ({len(SOURCE_ERRORS)}):'); print('\n'.join(SOURCE_ERRORS)); sys.exit(1)
items = ITEMS_DOC['items']
# The thesis is the claim the discussion names (SC17-SC20), as Go finds it; SC19 makes it the claim with no
# Kialo parent.
THESIS_ID = ITEMS_DOC['discussion']['thesis_claim_id']

# 1. 50 items, in items.json order
ids = [i['kialo_claim_id'] for i in items]
gids = [i.get('kialo_claim_id') for i in gold['items']]
if gids != ids:
    # A file of a run of some claims (wag-llm annotate --only, a kit of N) holds a part of items.json in its
    # order: the message says what to do, which was nowhere said (the review of 13 December 2026, P1).
    part = ''
    if gids and ITEMS == DOC + 'items.json' and len(gids) < len(ids) and [i for i in ids if i in set(gids)] == gids:
        part = (' (the file holds %d of the %d claims of items.json, in its order: to check a run of some claims, '
                'give their items with --items FILE)' % (len(gids), len(ids)))
    err('items not in items.json order or count differs: %d' % len(gids) + part)
G = {i.get('kialo_claim_id'): i for i in gold['items']}
kp = {i['kialo_claim_id']: i['kialo_parents'] for i in items}
# The claims of the discussion an inferred premise may cite (R19): those items.json lists, the batch's
# and each claim's context, its parents, ancestors, siblings and children, with their texts.
DISCUSSION = set(ids) | {c['claim_id'] for i in items
                         for c in (i.get('kialo_parents') or []) + (i.get('ancestors') or [])
                         + (i.get('siblings') or []) + (i.get('children') or [])
                         if isinstance(c, dict) and isinstance(c.get('claim_id'), str)}
# A claim's text revision (docs/annotation-records.md §9): the SHA-256 of its text in items.json.
TEXT_REV = {i['kialo_claim_id']: hashlib.sha256(i['text'].encode('utf-8')).hexdigest() for i in items}

def primary(it):
    insts = [x for x in it.get('instances') or [] if isinstance(x, dict)]
    p = [x for x in insts if x.get('primary') is True]
    if len(p) != 1: err(f"{it.get('kialo_claim_id')}: {len(p)} primary instances")
    return p[0] if p else (insts[0] if insts else None)

def formulas(ins, part):
    """An instance's formulas in a part of a target: premise (its premises and
    assumptions), exception, or conclusion."""
    if part == 'conclusion':
        f = (ins.get('conclusion') or {}).get('formula')
        return [nows(f)] if isinstance(f, str) and f else []
    roles = {'premise': ('premise', 'assumption'), 'exception': ('exception',)}.get(part, ())
    return [nows(p.get('formula')) for p in ins.get('premises') or []
            if isinstance(p, dict) and p.get('role') in roles and isinstance(p.get('formula'), str)]

def all_formulas(ins):
    return formulas(ins, 'premise') + formulas(ins, 'exception') + formulas(ins, 'conclusion')

# --- Format 2: the case record, the typed places, the instances by id -------
POS = {'agent': {}, 'action': {}}
ACTORS, ACTOR, CANON, CONTEXTS, DEFAULT_CTX, THESIS = set(), {}, {}, set(), None, {}
# The thesis's kind and the formula its record concludes (D140 (d); K2; change 3): policy, a verdict on an action,
# concludes should_be_performed of the case's thesis action; value, an evaluation of a thing that is not an action, an
# evaluative predicate applied to atoms of the lexicon; fact, a proposition over atoms of the lexicon. A thesis that
# names no kind is policy. The evaluative predicates are good and bad, contraries whether declared or not, and those
# the case's contraries declare: each predicate's contraries, which R20 accepts against a statement as it accepts its
# negation (D138, D140 (d)).
KIND, THESIS_FORMULA = 'policy', None
CONTRARY = {'good': {'bad'}, 'bad': {'good'}}

def thesis_formula_errors(f, kind):
    """R14 for the formula a thesis of value or fact states (D140 (d)), written without spaces: a value is an
    evaluative predicate (CONTRARY's) applied to atoms, written as it reads (no trailing comma, no space); a fact is
    any formula but an evaluation, which is a value's; each names atoms of the lexicon.

    By kind (R3.1; the reviews of revision 3: A E11, B change3 E2; verifier V3): a value evaluates a thing, an event or a
    state that is not an action, so it names no action of the case, nor an alias of one (A's case 05); a fact is no
    verdict on an action, so it is not should_be_performed, negated or not, whatever it is of (A's case 00, B's
    policy-as-fact), since a verdict on an action is a thesis of policy, which states its action (D140 (d), K2); and a
    fact is written as a value is, but for its predicate: an atom, or a predicate applied to atoms with no empty
    argument, negated or not (A's cases 02 and 03). A negated evaluation is a fact (KD8)."""
    neg, p, args = parse(f)
    if kind == 'value':
        if neg or p not in CONTRARY or not args or f != f'{p}({",".join(args)})' or not all(ATOM_RE.fullmatch(a) for a in args):
            return [f'its thesis is of value, but its formula {f} is not an evaluative predicate (good, bad, or one its '
                    'contraries declare) applied to atoms (D140)']
        for x in args:
            if x in CANON:
                what = 'an action of the case' if CANON[x] == x else f"an alias of the case's action {CANON[x]}"
                return [f'its thesis is of value, but its formula {f} evaluates {x}, {what}: a value evaluates a thing, an '
                        'event or a state that is not an action, and a verdict on an action is a thesis of policy (D140, K2)']
        names = args
    else:
        if not neg and p in CONTRARY:
            return [f'its thesis is of fact, but its formula {f} is an evaluation ({p} is an evaluative predicate): a '
                    'thesis of value (D140, K2)']
        if p == 'should_be_performed':
            return [f'its thesis is of fact, but its formula {f} is a verdict on an action (should_be_performed): a thesis '
                    'of policy, which states its action (D140, K2)']
        bare = f[1:] if neg else f
        if not (ATOM_RE.fullmatch(bare) if p is None else
                ATOM_RE.fullmatch(p) and args and bare == f'{p}({",".join(args)})' and all(ATOM_RE.fullmatch(a) for a in args)):
            return [f'its thesis is of fact, but its formula {f} is not a proposition over atoms: an atom, or a predicate '
                    'applied to atoms, negated or not (D140)']
        names = atoms(f)
    return [f"the thesis's formula names {x}, which is not an atom of the lexicon" for x in names if x not in lex]

def value_word_reading(got, want):
    """Whether a conclusion written got stands for want, the conclusion its scheme's template gives (D167, the owner,
    13 December 2026): of instance(x,G), "x is in the group G", G(x), "x is G", where G is a value word, an evaluative
    predicate (CONTRARY's: good and bad, and each predicate the case's contraries declare). Walton (2006, p. 137): argument
    from verbal classification concludes "a has property G"; the catalogue writes classes in place of properties. The
    game reads it so (S9; game.Profile.ValueReadings), and the Go check (annotate's Case.valueWordReading)."""
    m = re.fullmatch(r'instance\(([^(),]+),([^(),]+)\)', want or '')
    return bool(m) and m.group(2) in CONTRARY and got == f'{m.group(2)}({m.group(1)})'


def contraries_of(stmt):
    """A statement's contraries, which R20 accepts against it as it accepts its negation (D138, D140 (d)): of an
    evaluation, a formula of an evaluative predicate that is not negated, the same formula with each of its
    predicate's contraries (CONTRARY) in its place, in order; none of any other formula, a fact's. stmt is written
    without spaces."""
    neg, p, args = parse(stmt)
    if neg or p is None or not args or not stmt.startswith(p + '('):
        return []
    return [q + stmt[len(p):] for q in sorted(CONTRARY.get(p, ()))]
INST = {}  # instance id -> (claim, instance)
MALFORMED = set()  # format 2: items that break the field contract (R16)
# Read whole (fullmatch, case SC23): Python's $ also matches before a final newline, where Go's does not.
ID_RE = re.compile(r'(.+)#([1-9][0-9]*)')
# An atom a record may propose (D142, as amended; change 3), and a predicate a case's contraries declare (D140 (d)):
# read whole too, by fullmatch.
ATOM_RE = re.compile(r'[a-z][a-z0-9_]*')
# Every input this check reads, which a gold pins (R16; docs/annotation-records.md §2).
PINNED = {'items.json': ITEMS, 'lexicon.json': LEX, 'case.json': CASE,
          'walton.yml': WALTON_PATH, 'id-migrations.json': REPO + 'docs/scheme-registry/walton-clean/id-migrations.json',
          'retired.json': RETIRED_PATH,
          'links.json': REPO + 'docs/scheme-registry/links.json', 'positions.json': REPO + 'wag/data/annotation/positions.json',
          'nascq/schemes.json': NASCQ + 'schemes.json',
          'nascq/critical_questions.json': NASCQ + 'critical_questions.json',
          'nascq/edges.json': NASCQ + 'edges.json'}
if F2:
    POS = json.load(open(REPO + 'wag/data/annotation/positions.json', encoding='utf-8'))
    case = None
    if not os.path.exists(CASE):
        err(f'case.json: R14 there is no case record ({CASE})')
    else:
        case = json.load(open(CASE, encoding='utf-8'))
        if case.get('format') != 'wag-case/1':
            err(f'case.json: R14 its format is {case.get("format")!r}, not wag-case/1')
        if gold.get('case') != case.get('id'):
            err(f'case.json: R16 the file names the case {gold.get("case")!r}, not {case.get("id")!r}')
        for c in case.get('contexts') or []:
            if not isinstance(c, dict) or not isinstance(c.get('id'), str) or not c['id'] or c['id'] in CONTEXTS:
                err(f'case.json: R15 a context with no id, or one already used: {c!r}'); continue
            CONTEXTS.add(c['id'])
        DEFAULT_CTX = case.get('default_context')
        if DEFAULT_CTX not in CONTEXTS:
            err(f'case.json: R15 its default context {DEFAULT_CTX!r} is not one of its contexts')
        for a in case.get('actors') or []:
            aid = a.get('id') if isinstance(a, dict) else None
            if not isinstance(aid, str) or aid in ACTORS:
                err(f'case.json: R14 an actor with no id, or one already used: {a!r}'); continue
            if aid not in lex: err(f'case.json: R14 the actor {aid} is not an atom of the lexicon')
            ACTORS.add(aid)
        for a in case.get('actions') or []:
            aid = a.get('id') if isinstance(a, dict) else None
            if not isinstance(aid, str) or aid in CANON:
                err(f'case.json: R14 an action with no id, or an id already used: {a!r}'); continue
            if aid in ACTORS:
                err(f'case.json: R14 {aid!r} is an actor, so it cannot be an action'); continue
            if aid not in lex: err(f'case.json: R14 the action {aid} is not an atom of the lexicon')
            if a.get('actor') not in ACTORS: err(f'case.json: R14 the action {aid} is performed by {a.get("actor")!r}, not an actor of the case')
            CANON[aid], ACTOR[aid] = aid, a.get('actor')
        for a in case.get('actions') or []:
            if not isinstance(a, dict) or not isinstance(a.get('aliases'), list):
                err(f'case.json: R14 an action with no list of aliases: {a!r}'); continue
            for al in a['aliases']:
                if not isinstance(al, str) or al in CANON:
                    err(f'case.json: R14 {al!r} is an action or an alias already, so it cannot be an alias of {a.get("id")}'); continue
                if al in ACTORS:
                    err(f'case.json: R14 {al!r} is an actor, so it cannot be an alias of {a.get("id")}'); continue
                if al not in lex: err(f'case.json: R14 the alias {al} is not an atom of the lexicon')
                CANON[al] = a['id']
        THESIS = case.get('thesis') or {}
        if not isinstance(THESIS, dict):
            # Said, not a traceback; Go refuses it when it reads the case record.
            err('case.json: R14 its thesis is not an object: its claim, its kind and its action or formula (D140)')
            THESIS = {}
        # The contraries the case declares (D140 (d)): pairs of two different predicates. good and bad are
        # contraries whether declared or not.
        if 'contraries' in case:
            cx = case['contraries']
            if not (isinstance(cx, list) and all(isinstance(pq, list) and len(pq) == 2 and pq[0] != pq[1]
                                                 and all(isinstance(x, str) and ATOM_RE.fullmatch(x) for x in pq) for pq in cx)):
                err('case.json: R14 its contraries are not a list of pairs of two different predicates, as '
                    '[["good", "bad"]] (D140)')
            else:
                for x, y in cx:
                    CONTRARY.setdefault(x, set()).add(y)
                    CONTRARY.setdefault(y, set()).add(x)
        # The thesis's kind (D140 (d)), and the formula its record concludes (R14): a policy states its action, a
        # value or a fact its formula, and neither the other.
        KIND = THESIS.get('kind', 'policy')
        if KIND not in ('policy', 'value', 'fact'):
            err(f'case.json: R14 its thesis\'s kind is {KIND!r}: policy, value or fact (none is policy; D140)')
        elif KIND == 'policy':
            if 'formula' in THESIS:
                err('case.json: R14 its thesis is of policy, whose formula is should_be_performed of its action: it '
                    'gives no formula (D140)')
            # An action or a claim that is not text is said, not hashed into a traceback.
            if not isinstance(THESIS.get('action'), str) or THESIS['action'] not in ACTOR:
                err(f'case.json: R14 the thesis\'s action {THESIS.get("action")!r} is not an action of the case')
            elif 'formula' not in THESIS:
                THESIS_FORMULA = f'should_be_performed({THESIS["action"]})'
        else:
            if 'action' in THESIS:
                err(f'case.json: R14 its thesis is of {KIND}, which states no action: it gives its formula, not an '
                    'action (D140)')
            if not text(THESIS.get('formula')):
                err(f'case.json: R14 its thesis is of {KIND}, but it gives no formula (D140)')
            else:
                wrong = thesis_formula_errors(nows(THESIS['formula']), KIND)
                for e in wrong:
                    err('case.json: R14 ' + e)
                if not wrong and 'action' not in THESIS:
                    THESIS_FORMULA = nows(THESIS['formula'])
        if not isinstance(THESIS.get('claim'), str) or THESIS['claim'] not in G:
            err(f'case.json: R14 the thesis {THESIS.get("claim")!r} is not a claim of the file')
    for it in gold['items']:
        for ins in it.get('instances') if isinstance(it.get('instances'), list) else []:
            if isinstance(ins, dict) and isinstance(ins.get('id'), str) and ins['id'] not in INST:
                INST[ins['id']] = (it.get('kialo_claim_id'), ins)
    if IS_GOLD:
        pins = gold.get('inputs')
        if not isinstance(pins, dict) or set(pins) != set(PINNED):
            err(f'inputs: R16 a gold pins exactly {sorted(PINNED)}, not {sorted(pins) if isinstance(pins, dict) else pins!r}')
        else:
            for name, p in PINNED.items():
                if os.path.exists(p) and pins[name] != sha256_file(p):
                    err(f'inputs: R16 the gold was checked against another {name} (pinned {pins[name][:12]}…, it is '
                        f'{sha256_file(p)[:12]}…): check it again, and pin the new one (validate.py --repin)')

def target_instance(claim, ref):
    """The instance a target names: in format 1, its claim's primary instance;
    in format 2, the instance with that id, if it is one of that claim's
    (check_target_entry does not look in a malformed item)."""
    if claim not in G:
        return None
    if not F2:
        return primary(G[claim])
    # A well-formed id of that claim, read whole, as Go's R13 reads it (case SC23), then the instance with it.
    m = ID_RE.fullmatch(ref) if isinstance(ref, str) else None
    x = INST.get(ref) if m and m.group(1) == claim else None
    return x[1] if x and x[0] == claim else None

def typed(sch):
    """A scheme's variables in an agent's or an action's place (positions.json)."""
    out = {}
    for key in ('premises', 'assumptions', 'exceptions', 'conclusions'):
        for f in sch.get(key) or []:
            neg, p, args = parse(f)
            for kind in ('agent', 'action'):
                for i in POS[kind].get(f'{p}/{len(args)}', []):
                    if i - 1 < len(args):
                        out.setdefault(args[i - 1], kind)
    return out

def canon(a):
    return CANON.get(a, a)

def context_of(ins):
    return ins.get('context', DEFAULT_CTX)

# The cleaning's edits of each scheme's formulas (walton-clean/changes.json), which the
# catalogue follows to read a links.json formula as walton.yml has it (sources.go, edited):
# five links keep an upstream id and six formulas a predicate the cleaning corrected.
def list_item(line):
    """A YAML list item's text, as sources.go's listItem reads a changes.json line, or None."""
    t = line.strip(GO_SPACE) if isinstance(line, str) else ''
    return t[2:].strip(GO_SPACE) if t.startswith('- ') else None

EDITS = {}
for c in json.load(open(REPO + 'docs/scheme-registry/walton-clean/changes.json', encoding='utf-8')):
    b, a = list_item(c.get('before')), list_item(c.get('after'))
    if b is not None and a is not None and c.get('scheme_after') != 'language':
        EDITS.setdefault(c.get('scheme_after'), {})[nows(b)] = a

def scheme_has(scheme, formula):
    """The scheme, as walton.yml now stands, has the formula in some role."""
    s = W.get(scheme) or {}
    return any(nows(f) == nows(formula) for k in ('premises', 'assumptions', 'exceptions', 'conclusions')
               for f in (s.get(k) or []) if isinstance(f, str))

def edited(scheme, formula):
    """A formula of a scheme as the cleaning's edits leave it (sources.go, edited). A formula the scheme now has
    is taken as it is, wherever the chain of edits reaches it: D014 swapped from_example's premise and conclusion,
    so its old conclusion is its new premise, and the old premise maps to it."""
    for _ in range(8):
        if scheme_has(scheme, formula):
            return formula
        n = EDITS.get(scheme, {}).get(nows(formula))
        if n is None or nows(n) == nows(formula):
            break
        formula = n
    return formula

# CQ tables: walton id -> {predicate: [(cq label or game id)]}. R2 reads links.json as the
# catalogue does: a link's id through id-migrations.json, its formulas through the cleaning's
# edits of that scheme (cases MG1-MG5, d086-first-gold.md §6).
cq_pred = {}
for e in comp:
    for l in e.get('walton_links') or []:
        lid = MIGRATED.get(l['id'], l['id'])
        for m in l.get('cq_map') or []:
            for w in m['walton']:
                f = edited(lid, w['formula'])
                pred = cq_key(f)
                cq_pred.setdefault(lid, {}).setdefault(pred, set()).add(('comp', f"{m.get('printed_under') or e['number']} {m['cq']}", w['locus']))
# The questions the game asks of the scheme that plays each walton.yml scheme,
# those it asks at its conclusion, and where it asks each (R2 for a
# challenge's wag_cq): its locus, and its pattern's predicate.
game_cqs, concl_cqs, place_of = {}, {}, {}
for e in edges:
    wid = WAG2W[e['scheme']]
    game_cqs.setdefault(wid, set()).add(e['cq'])
    if e.get('locus') == 'conclusion':
        concl_cqs.setdefault(wid, set()).add(e['cq'])
    place_of[(wid, e['cq'])] = (e.get('locus'), parse(e['pattern'])[1] if 'pattern' in e else None)
    if 'pattern' in e:
        pred = cq_key(e['pattern'])
        cq_pred.setdefault(wid, {}).setdefault(pred, set()).add(('game', e['cq'], e['locus']))

def walton_predicates(wid):
    """The predicates of a walton.yml scheme's formulas."""
    sch = W.get(wid) or {}
    return {parse(f)[1] for k in ('premises', 'assumptions', 'exceptions', 'conclusions') for f in sch.get(k) or []}

def check_target_entry(cid, where, claim, ref, part, formula):
    """R13 (and R16's shape) for a format-2 target: its instance, part and
    formula. Returns the target instance, or None when it cannot be read."""
    for name, v in (('instance', ref), ('part', part), ('formula', formula)):
        if marker(v, 'unresolved'):
            unresolved_values.append(f'{cid}: {where} {name} ({v["unresolved"]})')
    if marker(ref, 'unresolved'):
        return None
    if not isinstance(ref, str):
        err(f'{cid}: R16 {where} names no instance (an instance id, or {{"unresolved": why}})'); return None
    if claim in MALFORMED:
        return None  # its own errors are said; its instances are not read
    tp = target_instance(claim, ref)
    if tp is None:
        err(f'{cid}: R13 {where} names the instance {ref}, which is not an instance of {claim}'); return None
    if marker(part, 'unresolved') or marker(formula, 'unresolved'):
        return tp
    if part == 'inference':
        if formula is not None: err(f'{cid}: R16 {where} is the inference, which has no formula, but names {formula}')
    elif part in ('premise', 'exception', 'conclusion'):
        if not isinstance(formula, str) or not formula:
            err(f'{cid}: R16 {where} names no formula of its {part}')
        elif nows(formula) not in formulas(tp, part):
            err(f'{cid}: R13 {where} names {formula}, which is not a {part} of {ref}')
    else:
        err(f'{cid}: bad target part {part}')
    return tp


ROLES = ('independent_pro', 'independent_con', 'rebuttal', 'undercutter', 'premise_attack', 'premise_backing',
         'cq_answer', 'side_effect', 'alternative_means', 'action_amendment', 'clarification', 'none')
FITS = ('explicit', 'reconstructed', 'fragment', 'none')
PARTS = ('premise', 'exception', 'conclusion', 'inference')
EVIDENCE = ('source', 'definition', 'example', 'assertion')
# Change 3 (K18; the build spec of revision 3, §1.7): the narrative forms an item may name (D133).
NARRATIVE_FORMS = ('story', 'anecdote', 'example', 'none')

def target_shape(a_, claim_key='claim'):
    """R16 for one exact target: its claim, instance, part and formula
    (docs/annotation-records.md §6)."""
    out = []
    if not text(a_.get(claim_key)): out.append(f'.{claim_key} is not a claim')
    ref, part, f = a_.get('instance'), a_.get('part'), a_.get('formula')
    if not (text(ref) or marker(ref, 'unresolved')): out.append('.instance is not an instance id, or {"unresolved": why}')
    if not (part in PARTS or marker(part, 'unresolved')): out.append(f'.part is {part!r}: premise, exception, conclusion, inference, or {{"unresolved": why}}')
    if 'formula' not in a_:
        out.append('.formula is missing (null for an inference, §8)')
    elif part == 'inference':
        if f is not None: out.append('.formula is not null: an inference target has no formula')
    elif not (text(f) or marker(f, 'unresolved')):
        out.append('.formula is not a formula, or {"unresolved": why}')
    return out

def shape_errors(it):
    """R16 (format 2): the field contract of docs/annotation-records.md §4-§8,
    before any rule reads the record: every required field, each of its type;
    null only where §8 lists it; a marker only where it is allowed. A record
    with any of these is reported and not checked further, so that a
    malformed record is said, not a traceback."""
    out = []
    def bad(path, what):
        out.append(f'R16 {path} {what}')
    def num01(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1
    cid = it.get('kialo_claim_id')
    parents = kp.get(cid) or []
    thesis = cid == THESIS_ID
    lit = it.get('literal')
    if not isinstance(lit, list) or not lit or not all(text(x) for x in lit):
        bad('literal', "is not a list of the claim's propositions")
    if 'retired' in it:
        ok = isinstance(it['retired'], list) and all(isinstance(x, str) and ID_RE.fullmatch(x) and ID_RE.fullmatch(x).group(1) == cid
                                                       for x in it['retired'])
        if not ok: bad('retired', f"is not a list of ids of {cid}'s instances")
    insts = it.get('instances')
    if not isinstance(insts, list) or not insts or not all(isinstance(x, dict) for x in insts):
        bad('instances', 'is not a list of instances (at least one)')
        insts = []
    for n, ins in enumerate(insts):
        where = ins['id'] if text(ins.get('id')) else f'instances[{n}]'
        if not text(ins.get('id')): bad(f'{where}.id', 'is not an instance id')
        if not isinstance(ins.get('primary'), bool): bad(f'{where}.primary', 'is not true or false')
        if 'context' in ins and not text(ins['context']): bad(f'{where}.context', 'is not a context id')
        sc = ins.get('scheme')
        if not isinstance(sc, dict):
            bad(f'{where}.scheme', 'is not an object')
            continue
        if not text(sc.get('walton_id')): bad(f'{where}.scheme.walton_id', 'is not a scheme id, other or none')
        for k in ('compendium', 'wag_id'):
            if k not in sc or not (sc[k] is None or text(sc[k])): bad(f'{where}.scheme.{k}', 'is not text, or null when there is none')
        if sc.get('fit') not in FITS: bad(f'{where}.scheme.fit', f'is {sc.get("fit")!r}: explicit, reconstructed, fragment or none')
        if not num01(sc.get('confidence')): bad(f'{where}.scheme.confidence', 'is not a number from 0 to 1')
        if not isinstance(sc.get('alternatives'), list): bad(f'{where}.scheme.alternatives', 'is not a list')
        bm = ins.get('bindings')
        if not isinstance(bm, dict):
            bad(f'{where}.bindings', 'is not an object')
        else:
            for v, x in bm.items():
                if not (text(x) or (marker(x, 'unstated') and sc.get('fit') == 'fragment')):
                    bad(f'{where}.bindings.{v}', f'is {x!r}: an atom, or in a fragment {{"unstated": why}}')
        ps = ins.get('premises')
        if not isinstance(ps, list) or not all(isinstance(x, dict) for x in ps):
            bad(f'{where}.premises', 'is not a list of premises')
        else:
            for k, pm in enumerate(ps):
                if pm.get('role') not in ('premise', 'assumption', 'exception'): bad(f'{where}.premises[{k}].role', f'is {pm.get("role")!r}')
                if not text(pm.get('formula')): bad(f'{where}.premises[{k}].formula', 'is not a formula')
                if not isinstance(pm.get('en'), str): bad(f'{where}.premises[{k}].en', 'is not text')
                if pm.get('status') not in ('explicit', 'inferred', 'supplied'):
                    bad(f'{where}.premises[{k}].status', f'is {pm.get("status")!r}: explicit, inferred or supplied')
        cm = ins.get('conclusion')
        if not isinstance(cm, dict) or 'formula' not in cm or not isinstance(cm.get('en'), str):
            bad(f'{where}.conclusion', 'is not an object with a formula and its English')
        elif not (text(cm['formula']) or cm['formula'] is None):
            bad(f'{where}.conclusion.formula', 'is not a formula, or null')
        elif cm['formula'] is None and sc.get('walton_id') not in ('other', 'none') and sc.get('fit') != 'fragment':
            bad(f'{where}.conclusion.formula', 'is null, which only other, none and a fragment whose conclusion is unstated may be')
        for k in ('label', 'note', 'comparison'):
            if k in ins and not isinstance(ins[k], str): bad(f'{where}.{k}', 'is not text')
        if 'by' in ins and ins['by'] != 'the discussion':
            bad(f'{where}.by', f'is {ins["by"]!r}: only "the discussion" (an instance that is not the claim\'s own; '
                               'D096), or no by at all')
    r_ = it.get('role')
    if not isinstance(r_, dict):
        bad('role', 'is not an object')
    else:
        kind = r_.get('kind')
        if kind not in ROLES: bad('role.kind', f"is {kind!r}, not one of the guidelines' roles")
        if 'move' in r_ and r_['move'] not in ('side_effect', 'alternative_means'): bad('role.move', f'is {r_["move"]!r}: side_effect or alternative_means')
        if 'cq' not in r_: bad('role.cq', 'is missing (null when the role is not cq_answer)')
        elif kind == 'cq_answer' and not text(r_['cq']): bad('role.cq', 'names no question, but the role is cq_answer')
        elif kind != 'cq_answer' and r_['cq'] is not None: bad('role.cq', f'is {r_["cq"]!r}: null, as the role is not cq_answer')
        if 'polarity' not in r_: bad('role.polarity', 'is missing')
        elif thesis and r_['polarity'] is not None: bad('role.polarity', 'is not null: the thesis has no polarity')
        elif not thesis and r_['polarity'] not in ('for', 'against'): bad('role.polarity', f'is {r_["polarity"]!r}: for or against, null only for the thesis')
        if not num01(r_.get('confidence')): bad('role.confidence', 'is not a number from 0 to 1')
    t_ = it.get('target')
    if not isinstance(t_, dict):
        bad('target', 'is not an object')
    else:
        if 're_parented' in t_: bad('target.re_parented', 'is recorded: it is derived from the target, not recorded')
        for k in ('kialo_parent', 'kialo_relation', 'actual'):
            if k not in t_: bad(f'target.{k}', 'is missing (null only for the thesis)')
        if thesis:
            if any(t_.get(k) is not None for k in ('kialo_parent', 'kialo_relation', 'actual')):
                bad('target', 'is not null: the thesis has no target (its kialo_parent, kialo_relation and actual are null)')
        else:
            # A claim items.json does not have has no Kialo parent there (the thesis is found by its name now,
            # so such a claim is no longer taken for it).
            first = parents[0] if parents else {}
            if t_.get('kialo_parent') != first.get('claim_id'):
                bad('target.kialo_parent', f'is {t_.get("kialo_parent")!r}, not {first.get("claim_id")!r}')
            if t_.get('kialo_relation') != first.get('relation'):
                bad('target.kialo_relation', f'is {t_.get("kialo_relation")!r}, not {first.get("relation")!r}')
            a_ = t_.get('actual')
            if not isinstance(a_, dict) or not a_:
                bad('target.actual', f'is {a_!r}: only the thesis has no actual target')
            else:
                out += [f'R16 target.actual{e}' for e in target_shape(a_)]
        others = t_.get('other_kialo_parents')
        if len(parents) > 1 and not isinstance(others, list):
            bad('target.other_kialo_parents', 'is missing: the claim has more than one Kialo parent (R7)')
        if len(parents) <= 1 and 'other_kialo_parents' in t_:
            bad('target.other_kialo_parents', 'is recorded, but the claim has one Kialo parent or none (R7)')
        for k, o in enumerate(others if isinstance(others, list) else []):
            if not isinstance(o, dict) or not text(o.get('claim_id')) or o.get('relation') not in ('pro', 'con'):
                bad(f'target.other_kialo_parents[{k}]', 'needs claim_id and relation (pro or con)')
            elif 'part' in o:
                out += [f'R16 target.other_kialo_parents[{k}]{e}' for e in target_shape(o, claim_key='claim_id')]
        # D115 (since 2026-11-29): a gold may list the readings it accepts beside its own target;
        # an annotator's file gives one target, or marks it unresolved.
        if 'accepted' in t_:
            acc = t_['accepted']
            if not IS_GOLD:
                bad('target.accepted', "is a gold's field: an annotator gives one target, or marks it unresolved (D115)")
            elif thesis or not isinstance(acc, list) or not acc:
                bad('target.accepted', 'is not a list of the readings the gold accepts beside its target (D115)')
            else:
                for k, o in enumerate(acc):
                    if not isinstance(o, dict) or set(o) != {'claim', 'instance', 'part', 'formula', 'cq', 'why'}:
                        bad(f'target.accepted[{k}]', 'needs exactly claim, instance, part, formula, cq and why (D115)')
                        continue
                    if any(marker(o.get(x), 'unresolved') for x in ('instance', 'part', 'formula')):
                        bad(f'target.accepted[{k}]', 'is unresolved: an accepted reading names its target (D115)')
                        continue
                    out += [f'R16 target.accepted[{k}]{e}' for e in target_shape(o)]
                    if not (o['cq'] is None or text(o['cq'])):
                        bad(f'target.accepted[{k}].cq', "is not a question's label, or null when the reading answers none")
                    if not text(o['why']):
                        bad(f'target.accepted[{k}].why', 'does not say the reading in words')
    ev = it.get('evidence')
    if not (isinstance(ev, dict) and ev.get('status') in EVIDENCE and isinstance(ev.get('urls'), list)
            and all(isinstance(u, str) for u in ev['urls'])):
        bad('evidence', 'needs status (source, definition, example or assertion) and a list of urls (empty when it cites none)')
    ch = it.get('challenges')
    if not isinstance(ch, list) or not all(isinstance(x, dict) for x in ch):
        bad('challenges', 'is not a list of challenges')
    else:
        for k, c in enumerate(ch):
            for key in ('cq', 'wag_cq'):
                if key not in c or not (c[key] is None or text(c[key])):
                    bad(f'challenges[{k}].{key}', "is not a question's label, or null when there is none")
            if not text(c.get('type')): bad(f'challenges[{k}].type', 'is not a type')
            if not text(c.get('instance')): bad(f'challenges[{k}].instance', 'names no instance')
            if 'formula' not in c or not (c['formula'] is None or text(c['formula'])):
                bad(f'challenges[{k}].formula', 'is not a formula, or null for the whole instance')
    no = it.get('notes')
    if not (isinstance(no, dict) and isinstance(no.get('text'), str) and 'candidate_pattern' in no
            and (no['candidate_pattern'] is None or text(no['candidate_pattern']))):
        bad('notes', 'needs text and candidate_pattern (null when it names none)')
    # Change 3's narrative form (D133, K18): optional, since gold v1 has none; when given, one of the four forms
    # whose count ranks the story family after the pilot. Null is not one of them.
    if 'narrative_form' in it and it['narrative_form'] not in NARRATIVE_FORMS:
        bad('narrative_form', f'is {it["narrative_form"]!r}: story, anecdote, example or none (D133)')
    # Change 3's proposed atoms (D142, as amended): an object from each atom the record proposes to its English, there
    # only when it proposes one. Whether the lexicon has a proposed atom is the atoms' rule (step 4), which reads it.
    if 'proposed_atoms' in it:
        pa = it['proposed_atoms']
        if not isinstance(pa, dict) or not pa:
            bad('proposed_atoms', 'is not an object of the atoms the record proposes, each with its English, there only '
                                  'when it proposes one (D142)')
        else:
            for k, v in pa.items():
                if not ATOM_RE.fullmatch(k):
                    bad('proposed_atoms', f'names {k!r}, which is not an atom: a lower-case letter, then lower-case '
                                          'letters, digits or _ (D142)')
                if not text(v):
                    bad('proposed_atoms', f'gives {k!r} no English: each proposed atom has its gloss (D142)')
    return out

counts = {'instances': 0, 'checked_formulas': 0}
REQUIRED = ('literal', 'instances', 'role', 'target', 'evidence', 'challenges', 'notes')
# The field contract first, for every item: a malformed item is reported once,
# and no other item's rule reads it as a target.
SHAPE = {it.get('kialo_claim_id'): shape_errors(it) for it in gold['items']} if F2 else {}
MALFORMED = {cid for cid, e in SHAPE.items() if e}
for it in gold['items']:
    cid = it.get('kialo_claim_id')
    unstated_conclusions = set()  # instances whose conclusion R16 refused (not checked for atoms again)
    if cid not in kp:
        err(f'{cid}: not a claim of items.json'); continue
    if F2 and SHAPE.get(cid):
        for e in SHAPE[cid]:
            err(f'{cid}: {e}')
        continue
    for k in REQUIRED + (('adjudication',) if IS_GOLD else ()):
        if k not in it: err(f'{cid}: missing {k}')
    if IS_GOLD:
        ad = it.get('adjudication')
        if not isinstance(ad, dict) or not isinstance(ad.get('changed_fields'), list) or not ad.get('reason'):
            err(f'{cid}: bad adjudication')
        elif ad['changed_fields'] == [] and ad['reason'] != 'agreed':
            err(f'{cid}: empty changes but reason != agreed')
    thesis = cid == THESIS_ID
    # R23 (asked for with --named-other; guidelines §7, R5.5): an item with an `other` instance names its pattern.
    if NAMED_OTHER and any((ins.get('scheme') or {}).get('walton_id') == 'other' for ins in it.get('instances') or []):
        cp = (it.get('notes') or {}).get('candidate_pattern')
        if not (isinstance(cp, str) and cp.strip()):
            err(f'{cid}: R23 it has an other instance but names no pattern in notes.candidate_pattern (guidelines §7, R5.5)')
    # R12 (format 2): every instance has an id of its own claim, used once and
    # never retired.
    if F2:
        retired = it.get('retired', [])  # its shape is the schema pass's
        # An annotator's record (one with no adjudication: not a gold's,
        # whose ids stay as its history made them) lists its primary
        # instance first, as <claim>#1, so that a target can name another
        # claim's primary instance before it is shown (§5).
        first = it['instances'][0]
        if 'adjudication' not in it and not (first.get('primary') is True and first.get('id') == f'{cid}#1'):
            err(f'{cid}: R12 its primary instance is not listed first as {cid}#1, which a new record numbers it')
        seen = set()
        for ins in it['instances']:
            iid = ins.get('id')
            m = ID_RE.fullmatch(iid) if isinstance(iid, str) else None
            if not m or m.group(1) != cid:
                err(f'{cid}: R12 an instance has the id {iid!r}, not {cid}#<n>')
            elif iid in seen:
                err(f'{cid}: R12 two instances have the id {iid}')
            elif iid in retired:
                err(f'{cid}: R12 the instance {iid} has a retired id')
            seen.add(iid)
            if not isinstance(ins.get('primary'), bool): err(f'{cid}: R16 the instance {iid} says nothing of primary (true or false)')
            if 'context' in ins and ins['context'] not in CONTEXTS:
                err(f'{cid}: R15 the instance {iid} is in the context {ins["context"]!r}, which is not one of the case\'s')
    # 2. schemes and bindings; formulas follow walton.yml
    for ins in it['instances']:
        counts['instances'] += 1
        s = ins['scheme']; wid = s['walton_id']
        iid = ins.get('id', '?')
        if s['fit'] not in ('explicit', 'reconstructed', 'fragment', 'none'): err(f'{cid}: fit {s["fit"]}')
        if F2:
            for pm in ins['premises']:
                # R18 (guidelines §5 item 6): fit explicit when every premise-role formula is explicit;
                # assumptions and exceptions may be supplied. A format-1 file keeps the rules it was made with.
                if s['fit'] == 'explicit' and pm['role'] == 'premise' and pm['status'] != 'explicit':
                    err(f'{cid}: R18 {iid} has fit explicit, but its premise {pm["formula"]} is {pm["status"]}: '
                        'fit reconstructed, or the premise stated (guidelines §5 item 6)')
                # R19 (guidelines §2 item 3): an inferred premise cites the claim of the discussion that says it.
                if pm['status'] == 'inferred' and not (isinstance(pm.get('cite'), str) and pm['cite'] in DISCUSSION
                                                       and pm['cite'] != cid):
                    err(f'{cid}: R19 {iid}\'s premise {pm["formula"]} is inferred but cites no other claim of the '
                        f'discussion (cite {pm.get("cite")!r}): cite the claim that says it, or mark it supplied '
                        '(guidelines §2 item 3)')
        bad_binding = False
        if F2:
            for k in ('compendium', 'wag_id', 'confidence', 'alternatives'):
                if k not in s: err(f'{cid}: R16 the scheme of {iid} says nothing of {k} (null when there is none)')
            # wag_id is the game's scheme that plays walton_id, as the pinned
            # schemes.json maps them, or null when the game plays none: a
            # scheme the game comes to play is named (since step C5.2).
            want_wag = GAME_OF.get(MIGRATED.get(wid, wid))
            if 'wag_id' in s and s['wag_id'] != want_wag:
                err(f'{cid}: R16 the scheme of {iid} names the game\'s scheme {s["wag_id"]!r}, but the game plays {wid} ' +
                    (f'as {want_wag}' if want_wag else 'with none (null)'))
            for v, b in ins['bindings'].items():
                if isinstance(b, str) and b: continue
                if marker(b, 'unstated') and s['fit'] == 'fragment': continue
                err(f'{cid}: R16 {iid} binds {v} to {b!r}: an atom, or in a fragment {{"unstated": why}}')
                bad_binding = True
        if wid in ('other', 'none'):
            if ins['bindings']: err(f'{cid}: {wid} with bindings')
            if wid == 'none' and s['fit'] != 'none': err(f'{cid}: none scheme with fit {s["fit"]}')
            continue
        if wid not in W: err(f'{cid}: {unknown_scheme(wid)}'); continue
        if bad_binding: continue  # its formulas cannot be compared: said once, above
        sch = W[wid]
        if set(ins['bindings']) != set(sch['variables']): err(f'{cid}: {wid} binds {sorted(ins["bindings"])} not {sch["variables"]}')
        unstated = {v for v, b in ins['bindings'].items() if not isinstance(b, str)}
        exp = []
        for role, key in (('premise', 'premises'), ('assumption', 'assumptions'), ('exception', 'exceptions')):
            exp += [(role, nows(subst(f, ins['bindings']))) for f in sch.get(key) or []
                    if not (set(re.findall(r'\b[A-Z][A-Za-z0-9_]*\b', f)) & unstated)]
        got = [(p['role'], nows(p['formula'])) for p in ins['premises']]
        if unstated:
            # A fragment states some of its scheme's formulas, and leaves the
            # variables of the others unstated (docs/annotation-records.md §5).
            extra = [x for x in got if x not in exp]
            if extra: err(f'{cid}: {wid} premises differ from walton.yml: {sorted(set(extra))}')
        elif sorted(exp) != sorted(got): err(f'{cid}: {wid} premises differ from walton.yml: {sorted(set(exp) ^ set(got))}')
        concl = (ins.get('conclusion') or {}).get('formula')
        open_concl = bool(set(re.findall(r'\b[A-Z][A-Za-z0-9_]*\b', sch['conclusions'][0])) & unstated)
        if F2 and open_concl and concl is not None:
            err(f'{cid}: R16 {iid} is a fragment whose conclusion names a variable it leaves unstated: its formula is null')
            unstated_conclusions.add(id(ins))
        elif not (open_concl and concl is None) and nows(concl) != nows(subst(sch['conclusions'][0], ins['bindings'])) \
                and not value_word_reading(nows(concl), nows(subst(sch['conclusions'][0], ins['bindings']))):
            err(f'{cid}: {wid} conclusion differs')
        counts['checked_formulas'] += len(got) + 1
        # R4: hypothetical cause. Format 1: under the N8 note; format 2: a
        # cause that has not occurred is cause_to_effect_modal's (D039).
        if wid == 'cause_to_effect':
            occurrences = [p for p in ins['premises'] if p['formula'].startswith('has_occurred(')]
            if not occurrences:
                err(f'{cid}: cause_to_effect lacks has_occurred premise'); continue
            ho = occurrences[0]
            if F2:
                # Format 2 (D039): by the record, not by a premise's status. A
                # cause that is an action the case deliberates has not
                # occurred, nor has one that a modal step of the same claim
                # concludes may occur: both are cause_to_effect_modal's.
                e1 = ins['bindings'].get('E1')
                modal = {x['bindings'].get('E2') for x in it['instances']
                         if x['scheme']['walton_id'] == 'cause_to_effect_modal' and isinstance(x['bindings'].get('E2'), str)}
                if isinstance(e1, str) and canon(e1) in ACTOR:
                    err(f'{cid}: R4 {iid} has the cause {e1}, an action the case deliberates, which has not occurred: cause_to_effect_modal (D039)')
                elif isinstance(e1, str) and e1 in modal:
                    err(f'{cid}: R4 {iid} has the cause {e1}, which a modal step of the claim says only may occur: cause_to_effect_modal (D039)')
            elif ho['status'] == 'supplied':
                if s['fit'] != 'reconstructed' or s['confidence'] > 0.5 or 'hypothetical cause (needs a modal causal scheme, audit N8)' not in (ins.get('note') or ''):
                    err(f'{cid}: R4 not applied to a hypothetical cause_to_effect')
        # R14 (format 2): an agent's place holds an actor of the case, an
        # action's place an action (or an alias of one), and an instance with
        # an agent binds only its agent's actions (the case's mapping, not
        # the action's name: D063, D091).
        if F2:
            t = typed(sch)
            agents = {ins['bindings'][v] for v, k in t.items() if k == 'agent' and isinstance(ins['bindings'].get(v), str)}
            for v, k in sorted(t.items()):
                b = ins['bindings'].get(v)
                if not isinstance(b, str): continue
                if k == 'agent' and b not in ACTORS:
                    err(f'{cid}: R14 {iid} binds the agent {v} to {b}, which is not an actor of the case')
                elif k == 'action':
                    if b not in CANON:
                        err(f'{cid}: R14 {iid} binds the action {v} to {b}, which is not an action of the case')
                    elif agents and ACTOR[canon(b)] not in agents:
                        err(f'{cid}: R14 {iid} binds {v} to {b}, which is {ACTOR[canon(b)]}\'s action, not {" or ".join(sorted(agents))}\'s')
    # R16's field contract (format 2) is the schema pass's (shape_errors):
    # a malformed item does not reach this point.
    t = it['target']; a = t.get('actual'); r = it['role']
    # 3. target formula in the target instance; R1; R2
    parents = kp[cid]
    if t['kialo_parent'] != (parents[0]['claim_id'] if parents else None): err(f'{cid}: kialo_parent mismatch')
    if len(parents) > 1:
        got = [o for o in t.get('other_kialo_parents') or [] if isinstance(o, dict)]
        if {o.get('claim_id') for o in got} != {p['claim_id'] for p in parents[1:]}:
            err(f'{cid}: other_kialo_parents incomplete (R7)')
        else:
            # Each other parent with its relation, as items.json has them, each
            # as often as it has it: the source's pro or con, not the
            # interpreted polarity (role.polarity), which may differ.
            pairs = lambda xs: sorted((str(x.get('claim_id')), str(x.get('relation'))) for x in xs)
            if pairs(got) != pairs(parents[1:]):
                err(f'{cid}: R7 other_kialo_parents record ' + ', '.join(' '.join(x) for x in pairs(got)) +
                    '; items.json has ' + ', '.join(' '.join(x) for x in pairs(parents[1:])))
    tp = None
    if a:
        if not F2 and t['re_parented'] != (a['claim'] != t['kialo_parent']): err(f'{cid}: R1 re_parented inconsistent')
        if a['claim'] not in G: err(f'{cid}: target claim {a["claim"]} not in gold')
        if F2:
            tp = check_target_entry(cid, 'its target', a['claim'], a.get('instance'), a.get('part'), a.get('formula'))
        else:
            tp = target_instance(a['claim'], None)
        tgt_list = [(a['part'], a.get('formula'), r['kind'], r.get('cq'), a['claim'], tp)]
        for o in t.get('other_kialo_parents') or []:
            if F2:
                # Any entry that names a part is an exact target (its shape is
                # the schema pass's), the inference included.
                if 'part' in o:
                    otp = check_target_entry(cid, f'its target in {o["claim_id"]}', o['claim_id'], o.get('instance'), o['part'], o.get('formula'))
                    if o['part'] in ('premise', 'exception', 'conclusion'):
                        tgt_list.append((o['part'], o['formula'], o.get('role'), o.get('cq'), o['claim_id'], otp))
            elif o.get('part') in ('premise', 'exception'):
                if not o.get('claim_id') or not o.get('formula'):
                    err(f'{cid}: other_kialo_parents target requires claim_id and formula'); continue
                tgt_list.append((o['part'], o['formula'], o.get('role'), o.get('cq'), o['claim_id'], target_instance(o['claim_id'], None)))
        for part, f, kind, cq, tc, ins_t in tgt_list:
            if part in ('premise', 'exception'):
                if tc not in G:
                    err(f'{cid}: target claim {tc} absent'); continue
                if ins_t is None:
                    if not F2: err(f'{cid}: target {tc} has no argument instance')
                    continue
                if marker(f, 'unresolved'): continue
                if not F2:
                    if nows(f) not in formulas(ins_t, part): err(f'{cid}: target {part} {f} is not a {part} of {tc} primary instance'); continue
                elif nows(f) not in formulas(ins_t, part): continue  # R13 said so
                twid = ins_t['scheme']['walton_id']
                twid = MIGRATED.get(twid, twid) if isinstance(twid, str) else twid  # an old id reads as its new one (MG4)
                pred = cq_key(f)
                avail = cq_pred.get(twid, {}).get(pred, set()) if isinstance(twid, str) else set()
                game = sorted(x[1] for x in avail if x[0] == 'game')
                compl = sorted(x[1] for x in avail if x[0] == 'comp')
                if avail and kind != 'cq_answer': err(f'{cid}: R2 target {f} of {twid} has CQs {game or compl} but kind={kind}')
                if not avail and kind == 'cq_answer': err(f'{cid}: R2 cq_answer but {twid}.{pred} has no CQ')
                if kind == 'cq_answer':
                    want = game if game else compl
                    if cq not in want: err(f'{cid}: R2 cq {cq} not in {want}')
            elif part not in ('conclusion', 'inference') and not marker(part, 'unresolved'):
                if not F2: err(f'{cid}: bad target part {part}')
    # D115: each accepted reading names an instance and a formula of it (R13), is not the gold's own
    # target, and names the question that a claim at its formula answers (R2), or none where none is
    # asked there.
    for k, o in enumerate((t.get('accepted') or []) if F2 and a else []):
        if not isinstance(o, dict) or set(o) != {'claim', 'instance', 'part', 'formula', 'cq', 'why'}:
            continue  # its shape error is said
        if o['claim'] not in G:
            err(f'{cid}: R13 its accepted reading {k + 1} names {o["claim"]}, which is not a claim of the gold'); continue
        otp = check_target_entry(cid, f'its accepted reading {k + 1}', o['claim'], o['instance'], o['part'], o['formula'])
        same = (o['claim'], o['instance'], o['part'], nows(o['formula'] or '')) == (a.get('claim'), a.get('instance'), a.get('part'), nows(a.get('formula') or '') if isinstance(a.get('formula'), str) else '')
        if same:
            err(f'{cid}: R16 its accepted reading {k + 1} is its own target (D115)')
        if otp is None or o['part'] not in ('premise', 'exception') or nows(o['formula'] or '') not in formulas(otp, o['part']):
            continue
        owid = otp['scheme']['walton_id']
        owid = MIGRATED.get(owid, owid) if isinstance(owid, str) else owid
        avail = cq_pred.get(owid, {}).get(cq_key(o['formula']), set()) if isinstance(owid, str) else set()
        game = sorted(x[1] for x in avail if x[0] == 'game')
        want = game if game else sorted(x[1] for x in avail if x[0] == 'comp')
        # The reading is read with the gold's own role (agreement substitutes only its target and
        # question), so it is a record R2 allows: a cq_answer exactly where a question is asked, naming
        # it (the review of D115's commit, W2).
        if r.get('kind') == 'cq_answer' and not want:
            err(f'{cid}: R2 its accepted reading {k + 1} at {o["formula"]} of {owid} has no question, but the gold\'s role is cq_answer (D115)')
        elif r.get('kind') != 'cq_answer' and want:
            err(f'{cid}: R2 its accepted reading {k + 1} at {o["formula"]} of {owid} has the questions {want}, but the gold\'s '
                f'role is {r.get("kind")}: a claim there answers them (D115)')
        elif want and o['cq'] not in want:
            err(f'{cid}: R2 its accepted reading {k + 1} at {o["formula"]} of {owid} answers {want}, not {o["cq"]} (D115)')
        elif not want and o['cq'] is not None:
            err(f'{cid}: R2 its accepted reading {k + 1} names {o["cq"]}, but {owid}.{cq_key(o["formula"])} has no question (D115)')
    # R8 (D075): a claim at an exception (an answer, R2) is an argument that
    # the exception holds, so its primary instance concludes the exception;
    # with polarity for, a defence of the argument, it concludes the
    # exception's negation (as to_wag.py plays it).
    own = primary(it)
    if a and a.get('part') == 'exception' and isinstance(a.get('formula'), str):
        got = nows(((own or {}).get('conclusion') or {}).get('formula'))
        want = ('¬' if r.get('polarity') == 'for' else '') + nows(a.get('formula'))
        if got != want: err(f'{cid}: R8 an answer at the exception {a.get("formula")} concludes {got or "nothing"}, not {want} (D075)')
    # R22 (format 2; D138, D147; R3.1, the reviews of revision 3: A E11, B change3 E1; verifier V3, whose prototype it
    # follows): an attack's primary instance concludes against its target exactly, since a reply bears on its target
    # only through an argument that concludes it (D138, after Walton and Gordon 2015, p. 513). A reply against its
    # target (polarity against; not a proposal of another course, an amended action or a backing) at a conclusion or a
    # premise of its target's instance concludes that formula's negation or, of an evaluation, its contrary, as R20
    # reads one (contraries_of). A bare assertion (none) at a premise concludes its own statement (§4), never the
    # formula it attacks: it opposes the premise without an argument, and the replay plays it as a challenge (D147). A
    # claim at an exception is R8's, and so is an answer scheme, which concludes an exception (D075): R11 places it
    # there. A target that R13 refuses is said there. Each defect is said once. Before R3.1 no rule read an ordinary
    # attack's conclusion: a rebuttal concluding its own target, or another subject's evaluation, passed.
    if (F2 and own is not None and tp is not None and r.get('polarity') == 'against'
            and r.get('kind') not in ('action_amendment', 'alternative_means', 'premise_backing')
            and own['scheme'].get('walton_id') not in ANSWER_SCHEMES
            and a.get('part') in ('conclusion', 'premise') and isinstance(a.get('formula'), str)
            and nows(a['formula']) in formulas(tp, a['part'])):
        tf, got = nows(a['formula']), nows((own.get('conclusion') or {}).get('formula'))
        if own['scheme'].get('walton_id') == 'none' and a['part'] == 'premise':
            if got == tf:
                err(f'{cid}: R22 a bare assertion (none) at the premise {tf} concludes that very premise: a bare assertion '
                    'concludes its own statement, never the formula it attacks (D147)')
        else:
            want = [tf[1:] if tf.startswith('¬') else '¬' + tf] + contraries_of(tf)
            if got not in want:
                err(f'{cid}: R22 an attack at the {a["part"]} {tf} concludes {got or "nothing"}, not {" or ".join(want)} '
                    '(D138)')
    # R26 (format 2; D138; guidelines §6 item 3, §8 R6.1): a backing or an amendment takes no generic step over its own
    # argument. Where a claim's own argument stops a step short of its target, the step is its primary instance and its
    # own argument a secondary one (M8): an attack's, which concludes against its target exactly (D138, R22), and a
    # claim's at an exception, which concludes the exception or, in a defence there, its negation (R8; §7, R5.4). A
    # backing (premise_backing, or a cq_answer for a premise or an assumption of its target, polarity for: a target's
    # part premise names both) reaches in content what it backs, and an amendment (action_amendment) is coded for its
    # amended action with its own scheme (OC6): for them no step is added to restate the target's formula (R6.1). So,
    # whatever its polarity, such a record's primary instance is no generic step, defeasible_modus_ponens or other, that
    # takes as a premise (role premise: defeasible_modus_ponens's ground, never its conditional defeasibly_implies(A,B))
    # the conclusion, read without spaces, of another instance of the record that has a scheme of its own (neither
    # defeasible_modus_ponens, other nor none): its own argument is the primary instance. Said once, of the first such
    # instance in the record's order. Records made before the check, the releases among them, were not held to it: it
    # is reported (REPORTED, below), not refused, unless it is asked for (--d138-steps).
    if F2 and own is not None and (r.get('kind') in ('premise_backing', 'action_amendment') or (
            r.get('kind') == 'cq_answer' and r.get('polarity') == 'for' and a and a.get('part') == 'premise')):
        w, grounds = own['scheme'].get('walton_id'), set()
        for pm in own['premises'] if w in ('defeasible_modus_ponens', 'other') else []:
            f = nows(pm['formula'])
            neg, p, _ = parse(f)
            conditional = w == 'defeasible_modus_ponens' and not neg and p == 'defeasibly_implies'
            if pm['role'] == 'premise' and f and not conditional:
                grounds.add(f)
        argument = next((x for x in it['instances'] if x is not own
                         and x['scheme'].get('walton_id') not in ('defeasible_modus_ponens', 'other', 'none')
                         and nows((x.get('conclusion') or {}).get('formula')) in grounds), None)
        if argument is not None:
            m = (f'{cid}: R26 {own.get("id")} is a generic step ({w}) over its own instance {argument.get("id")} '
                 f'({argument["scheme"].get("walton_id")}), whose conclusion {nows(argument["conclusion"]["formula"])} it '
                 'takes as a premise: a backing or an amendment takes no step; its own argument is the primary instance '
                 '(D138; guidelines §6 item 3, §8 R6.1)')
            if D138_STEPS:
                err(m)
            else:
                reported.append(m)
    # R15 (format 2): the claim's own argument is in its target instance's
    # context, so that an answer for another situation does not answer it.
    if F2 and own is not None and tp is not None and context_of(own) != context_of(tp):
        err(f'{cid}: R15 its primary instance is in the context {context_of(own)!r}, its target {a.get("instance")} in {context_of(tp)!r}')
    # R9 (D075, D089): a better means is another action than the one it
    # answers (in format 2, as the case maps them: an alias of A is A),
    # records which comparison it makes, and, as the claim's primary
    # instance, has its target's goal premise, whatever the claim's role
    # (two-person practical reasoning's is in tells_intend(A,X,B), D093(b),
    # the continuing bridge's in ought_to_continue(P,G), D093(f)).
    # A fragment, which states one premise of its parent's argument (§2,
    # §3), is that argument's, and is checked there.
    for ins in it['instances']:
        if ins['scheme']['walton_id'] != 'better_means' or ins['scheme'].get('fit') == 'fragment': continue
        b = ins['bindings']
        if canon(b.get('A2')) == canon(b.get('A')):
            alias = f' ({b.get("A2")} is its alias)' if b.get('A2') != b.get('A') else ''
            err(f'{cid}: R9 better_means compares {canon(b.get("A"))} with itself{alias}')
        if ins.get('comparison') not in ('more surely', 'sooner', 'at lower cost'):
            err(f'{cid}: R9 better_means records no comparison (more surely, sooner or at lower cost)')
        if ins.get('primary') and tp is not None:
            want, got = goals(tp), goals(ins)
            if got != want: err(f'{cid}: R9 better_means goal premise {got} is not the answered argument\'s {want}')
    # R25 (format 2; D011, proposal D186; guidelines §8 item 6, since the D047 review of change 6, round 3, D186 6):
    # popular opinion's reason has its parent in the record. popular_opinion concludes only that general acceptance
    # gives a reason for A, reason_in_favor(A), and it is the one scheme of walton.yml that concludes it (case PO6).
    # Where a claim argues that A holds because it is generally accepted, popular_opinion is its secondary instance and
    # bridge_from_popular_opinion the step from that instance's conclusion to A, the bridge's premise (supplied, with a
    # note that names the instance), so that the bridge is never counted beside the reason it bridges (D011). So the
    # premise reason_in_favor(A) of a bridge, whatever its status, and a premise or assumption reason_in_favor(A) of
    # any other instance that is supplied (an Other step from it, as a released record has), is the conclusion of a
    # secondary popular_opinion instance of the same record, for the same A, read without spaces. A premise the claim
    # states (explicit) or that another claim says (inferred, cited: R19) is not supplied: only a bridge's needs its
    # parent then. Which instance the note names is free text, which no rule reads. Before, nothing checked where a
    # bridge's reason came from: the bridge's bare premise took one from anywhere, or from nothing.
    pops = [x for x in it['instances'] if F2 and MIGRATED.get(x['scheme']['walton_id'], x['scheme']['walton_id'])
            == 'popular_opinion']
    for ins in it['instances'] if F2 else []:
        w = MIGRATED.get(ins['scheme']['walton_id'], ins['scheme']['walton_id'])
        for pm in ins['premises']:
            f = nows(pm['formula'])
            neg, p, args = parse(f)
            if pm['role'] not in ('premise', 'assumption') or neg or p != 'reason_in_favor' or len(args) != 1:
                continue
            if w != 'bridge_from_popular_opinion' and pm['status'] != 'supplied':
                continue
            if any(x is not ins and x.get('primary') is not True and nows((x.get('conclusion') or {}).get('formula')) == f
                   for x in pops):
                continue
            seen = []
            for x in pops:
                g = nows((x.get('conclusion') or {}).get('formula'))
                if x is not ins:
                    seen.append(f'{x.get("id")}, which concludes it, is primary' if g == f else
                                f'{x.get("id")} concludes {g or "nothing"}')
            seen = f' ({"; ".join(seen)})' if seen else ''
            if w == 'bridge_from_popular_opinion':
                err(f'{cid}: R25 {ins.get("id")} is popular opinion\'s bridge, but no secondary popular_opinion instance '
                    f'of {cid} concludes its premise {f}{seen}: the bridge carries the reason that the claim\'s own '
                    'popular_opinion instance concludes, and is never counted beside it (D011; guidelines §8 item 6)')
            else:
                err(f'{cid}: R25 {ins.get("id")}\'s premise {f} is supplied, but no secondary popular_opinion instance '
                    f'of {cid} concludes it{seen}: popular_opinion is the one scheme that concludes reason_in_favor(A), '
                    'so a supplied reason for A is the conclusion of the claim\'s own popular_opinion instance (D011; '
                    'guidelines §8 item 6)')
    # R11 (D075): an answer scheme argues the exception it concludes, so a
    # claim whose primary instance is one is at an exception (R8 then makes
    # it the one it concludes), unless it is a fragment that backs a premise
    # of its parent's argument (§2, §3).
    fragment_backing = own and own['scheme'].get('fit') == 'fragment' and a and a.get('part') == 'premise'
    if own and own['scheme']['walton_id'] in ANSWER_SCHEMES and not (a and a.get('part') == 'exception') and not fragment_backing:
        err(f'{cid}: R11 its primary instance is the answer scheme {own["scheme"]["walton_id"]}, but it is not at an exception')
    # R10: a challenge record names a formula of the claim's own instances or
    # of its target's instance, so that a formula renamed in walton.yml
    # cannot stay behind in a record. In format 2 it names the instance, one
    # of its own or its target's, and a formula of that instance.
    if F2:
        mine = {ins.get('id'): ins for ins in it['instances']}
        for c in it['challenges']:
            ref = c.get('instance')
            ci = mine.get(ref) if isinstance(ref, str) else None
            if ci is None and a and ref == a.get('instance'):
                if a.get('claim') in MALFORMED:
                    continue  # the target claim's own errors are said; its instances are not read
                ci = tp
            if ci is None:
                err(f'{cid}: R10 the challenge {c.get("cq") or c.get("type")} names the instance {ref!r}, neither one of its own nor its target\'s'); continue
            if c['formula'] is not None and nows(c['formula']) not in all_formulas(ci):
                err(f'{cid}: R10 the challenge {c.get("cq") or c.get("type")} names {c["formula"]}, which is not a formula of {ref}')
                continue
            # R2 for a challenge, as for a role's cq (since step C5.2): where
            # the game asks questions at the challenge's formula, the challenge
            # names one of them (wag_cq): at a premise or an exception those
            # whose pattern has its predicate, at the conclusion those asked
            # there. Where the game asks none there, the question it names is
            # one the game asks of the scheme, at a formula of the game's own
            # form that walton.yml's scheme lacks (analogy's
            # relevant_differences): one the game asks at another formula of
            # the scheme, at its conclusion or of the whole argument is not
            # there. It names none (null) when the game asks the scheme none.
            cw = ci['scheme']['walton_id']
            cw = MIGRATED.get(cw, cw)
            label = c.get('cq') or c.get('type')
            asked = []
            if c['formula'] is not None and cw in game_cqs:
                f = nows(c['formula'])
                if f in formulas(ci, 'conclusion'):
                    asked = sorted(concl_cqs.get(cw, ()))
                else:
                    asked = sorted(x[1] for x in cq_pred.get(cw, {}).get(parse(f)[1], set()) if x[0] == 'game')
            if c.get('wag_cq'):
                if cw not in game_cqs:
                    why = (f'the game asks no question of {GAME_OF[cw]}' if cw in GAME_OF else
                           f'the game plays {cw} with no scheme, so it asks none of {ref}')
                    err(f'{cid}: R2 the challenge {label} names the game\'s {c["wag_cq"]}, but {why} (wag_cq null)')
                elif c['wag_cq'] not in game_cqs[cw]:
                    err(f'{cid}: R2 the challenge {label} names the game\'s {c["wag_cq"]}, which the game does not ask of {GAME_OF[cw]}')
                elif asked and c['wag_cq'] not in asked:
                    err(f'{cid}: R2 the challenge {label} at {c["formula"]} of {ref} names the game\'s {c["wag_cq"]}, '
                        f'but the game asks {asked} there')
                elif not asked and c['formula'] is not None:
                    locus, pred = place_of[(cw, c['wag_cq'])]
                    where = ('of the whole argument (a challenge about the instance, formula null)' if locus == 'argument' else
                             'at its conclusion' if locus == 'conclusion' else
                             f'at {pred}(...)' if pred in walton_predicates(cw) else None)
                    if where:
                        err(f'{cid}: R2 the challenge {label} at {c["formula"]} of {ref} names the game\'s {c["wag_cq"]}, '
                            f'which the game asks {where} of {GAME_OF[cw]}, not there')
            elif asked:
                err(f'{cid}: R2 the challenge {label} at {c["formula"]} of {ref} names no question of the game, but the game '
                    f'asks {asked} there: name the one it is (wag_cq)')
    else:
        names = set()
        for ins in it['instances']:
            names |= {nows(p['formula']) for p in ins['premises']}
            if (ins.get('conclusion') or {}).get('formula'): names.add(nows(ins['conclusion']['formula']))
        if tp:
            names |= {nows(p['formula']) for p in tp['premises']}
        for c in it['challenges']:
            if c.get('formula') and nows(c['formula']) not in names:
                err(f'{cid}: R10 the challenge {c.get("cq") or c.get("type")} names {c["formula"]}, a formula of neither its own instances nor its target\'s primary instance')
    if r['kind'] == 'cq_answer' and not r.get('cq'): err(f'{cid}: cq_answer without cq')
    if r['kind'] != 'cq_answer' and r.get('cq'): err(f'{cid}: cq set on non-cq_answer')
    if r['polarity'] not in ('for', 'against', None): err(f'{cid}: polarity {r["polarity"]}')
    # R17 (format 2): a verified item is the revision the person verified,
    # with nothing left unresolved.
    if F2 and 'verified' in it:
        v = it['verified']
        if not (isinstance(v, dict) and v.get('by') == 'owner' and valid_date(v.get('date'))
                and isinstance(v.get('item_rev'), str) and isinstance(v.get('text_sha256'), str)):
            err(f'{cid}: R17 its verification needs by "owner" (D086), a date (YYYY-MM-DD), the item_rev and the text_sha256 verified')
        elif v['item_rev'] != item_rev(it):
            err(f'{cid}: R17 it was verified at revision {v["item_rev"][:12]}…, but it is {item_rev(it)[:12]}… now: verify it again')
        elif v['text_sha256'] != TEXT_REV.get(cid):
            err(f"{cid}: R17 it was verified on another text of the claim (items.json's text has changed): verify it again")
        if any(u.startswith(cid + ':') for u in unresolved_values):
            err(f'{cid}: R17 it is verified, but some of its values are unresolved')
    # 4. atoms
    fs = []
    for ins in it['instances']:
        fs += [v for v in ins['bindings'].values() if isinstance(v, str) and v] + [p['formula'] for p in ins['premises']]
        if (ins.get('conclusion') or {}).get('formula') and id(ins) not in unstated_conclusions:
            fs.append(ins['conclusion']['formula'])  # none/other may have no formula
    if a and isinstance(a.get('formula'), str) and a.get('formula'): fs.append(a['formula'])
    fs += [o['formula'] for o in t.get('other_kialo_parents') or [] if isinstance(o.get('formula'), str) and o.get('formula')]
    fs += [c['formula'] for c in it['challenges'] if c.get('formula')]
    # An atom outside the lexicon is accepted only when this record proposes it, with its English (D142, as amended;
    # change 3): a proposal is a record's own, so another record's does not admit it. A proposed atom is one the
    # lexicon lacks. A format-1 file, which has no proposals, keeps the rule and the message it was made under.
    proposed = it.get('proposed_atoms') if F2 and isinstance(it.get('proposed_atoms'), dict) else {}
    for f in fs:
        for x in atoms(f):
            if x not in lex and x not in proposed:
                err(f'{cid}: atom {x} is neither in the lexicon nor proposed' if F2 else f'{cid}: atom {x} not in lexicon')
    for x in proposed:
        if x in lex: err(f'{cid}: atom {x} is proposed, but the lexicon has it: a record proposes only an atom the '
                         'lexicon lacks (D142)')
    for c in it['challenges']:
        if c.get('wag_cq') and c['wag_cq'] not in cqs: err(f'{cid}: unknown game CQ {c["wag_cq"]}')
# R20 (format 2; D096, docs/annotation-records.md §13): an instance by the discussion is the argument the
# discussion needs for the claim it is recorded at, which no claim states as a whole: not primary, fit
# reconstructed, no premise explicit and some premise cited, concluding that claim's statement or its
# negation, and targeted by an item of the batch. It is not a claim: no premise elsewhere cites the claim
# it is recorded at for a formula that only the discussion's instance has.
if F2:
    DISCUSSION_INSTANCES = {}  # instance id -> (claim, instance)
    for it in gold['items']:
        cid = it.get('kialo_claim_id')
        if cid in MALFORMED:
            continue
        for ins in it['instances']:
            if ins.get('by') == 'the discussion':
                DISCUSSION_INSTANCES[ins.get('id')] = (cid, ins)
    targeted = {}  # instance id -> the items whose target names it
    for it in gold['items']:
        if it.get('kialo_claim_id') in MALFORMED:
            continue
        t = it.get('target') or {}
        for o in [t.get('actual') or {}] + list(t.get('other_kialo_parents') or []):
            if isinstance(o, dict) and isinstance(o.get('instance'), str):
                targeted.setdefault(o['instance'], set()).add(it.get('kialo_claim_id'))
    for iid, (cid, ins) in DISCUSSION_INSTANCES.items():
        if ins.get('primary') is True:
            err(f'{cid}: R20 {iid} is by the discussion and is primary: the claim\'s primary instance is what it states')
        if ins['scheme'].get('fit') != 'reconstructed':
            err(f'{cid}: R20 {iid} is by the discussion, with fit {ins["scheme"].get("fit")!r}: fit reconstructed '
                '(no claim states it as a whole)')
        explicit = [pm['formula'] for pm in ins['premises'] if pm.get('status') == 'explicit']
        if explicit:
            err(f'{cid}: R20 {iid} is by the discussion, but its premise {explicit[0]} is explicit: a premise a claim '
                'states is inferred, citing that claim')
        if not any(pm.get('status') == 'inferred' for pm in ins['premises']):
            err(f'{cid}: R20 {iid} is by the discussion, but it cites no claim (no premise inferred): it rests on what '
                'claims of the discussion state')
        own = (primary(G[cid]) or {}).get('conclusion') or {}
        stmt, concl = nows(own.get('formula') or ''), nows((ins.get('conclusion') or {}).get('formula') or '')
        # Against an evaluation, its contrary too (D138, D140 (d); change 3): an argument against good(x) may
        # conclude bad(x) or ¬good(x). A fact is met by its negation only.
        against = contraries_of(stmt)
        if not stmt or concl not in (stmt, '¬' + stmt, *against) and stmt != '¬' + concl:
            nor = f' nor its contrary ({" or ".join(against)})' if against else ''
            err(f'{cid}: R20 {iid} is by the discussion and concludes {concl or "nothing"}, neither {cid}\'s statement '
                f'({stmt or "none"}) nor its negation{nor}: record it at the claim whose statement it argues')
        # Another item's target: its own claim's does not count (RC19).
        if not targeted.get(iid, set()) - {cid}:
            err(f'{cid}: R20 {iid} is by the discussion, but no item targets it: a reconstruction is recorded for the '
                'claims that answer it')
    ANCHORS = {}
    for iid, (cid, ins) in DISCUSSION_INSTANCES.items():
        ANCHORS.setdefault(cid, set()).update(all_formulas(ins))
    for it in gold['items']:
        cid = it.get('kialo_claim_id')
        if cid in MALFORMED:
            continue
        # Every instance, the discussion's own too (RC18): a reconstruction cannot cite another's claim for
        # what only that reconstruction has.
        for ins in it['instances']:
            for pm in ins['premises']:
                x = pm.get('cite')
                # A cite that is not text is R19's (RC23): it names no claim here.
                if pm.get('status') != 'inferred' or not isinstance(x, str) or x not in ANCHORS:
                    continue
                mine = set()
                for other in G[x]['instances']:
                    if other.get('by') != 'the discussion':
                        mine |= set(all_formulas(other))
                f = nows(pm['formula'])
                if f in ANCHORS[x] and f not in mine:
                    err(f'{cid}: R20 {ins.get("id")}\'s premise {f} cites {x}, but only the discussion\'s instance '
                        f'of {x} has it: a reconstruction is not a claim; cite the claim that states it, or mark it supplied')

# R24 (format 2; guidelines §3.2; D024, D058; proposal D186 #3 and X4, since the D047 review of change 6, round 3): a
# conclusion of the rule family is about one case. exception_to_rule concludes S, what the precedent's rule concludes
# for the current case C2, whose exceptions difference_against(C,C2,S) and inapplicable_rule(R,C2) name C2; the
# established rule's C is the conclusion about its case at hand, which the bridge from an exceptional case ties to that
# case X by case_of(C,X) (OC19). No formula of exception_to_rule ties S to C2: the guidelines do, binding S to an atom
# for C2's conclusion, never to one that another case shares, as the established rule's C (D024), since an exception
# that names C2 leaves a shared S standing through another case's application (D186). So, across the file, a
# conclusion that an instance binds for one case (exception_to_rule's S for its C2, the bridge's C for its X) is bound
# by no instance for another: an S used again for another current case, or crossed with the one another case's
# instance binds, is refused at each instance that binds it, naming the others. What the bindings do not show is not
# refused: an established rule names no case (its C is about the case at hand, which only the bridge's case_of(C,X)
# names), so an established rule that concludes an exception_to_rule's S may be that rule applied to C2 itself, beside
# its precedent (case PC6); and two current cases whose conclusions are crossed, with nothing else binding either
# conclusion, are a permutation of atoms that no formula tells apart (PC4): only a formula that names C2 with S would.
if F2:
    TIES = []  # (conclusion, case, claim, instance id, variable), each without spaces
    for it in gold['items']:
        cid = it.get('kialo_claim_id')
        if cid in MALFORMED or cid not in kp:
            continue
        for ins in it['instances']:
            w = MIGRATED.get(ins['scheme']['walton_id'], ins['scheme']['walton_id'])
            var, of = {'exception_to_rule': ('S', 'C2'), 'bridge_from_exceptional_case': ('C', 'X')}.get(w, (None, None))
            b = ins['bindings']
            if var and text(b.get(var)) and text(b.get(of)):
                TIES.append((nows(b[var]), nows(b[of]), cid, ins.get('id'), var))
    for s, case, cid, iid, var in TIES:
        others = sorted((y[3], y[4], y[1]) for y in TIES if y[0] == s and y[1] != case)
        if others:
            err(f'{cid}: R24 {iid} binds {var} to {s}, its conclusion about the case {case}, but '
                + ', and '.join(f'{o} binds {v} to it for the case {c}' for o, v, c in others)
                + ': bind each case\'s conclusion to an atom of its own, never to one that another case shares, and '
                'name each case with one atom (guidelines §3.2; D024, D186)')

# R21 (a gold; guidelines §4: the English in `en` uses walton.yml's language templates): the English of
# each formula that is one positive predicate over atoms of the lexicon, with a template in walton.yml,
# is that template filled with the atoms' lexicon texts, each in single quotes, as the recode scripts
# write it, filled as Go's language.Render fills it (go_render; case EN13). A negation (walton.yml has no template for one), a nested formula and a bare proposition are
# not checked, nor a file that is not a gold, whose English is its annotator's. Since 2026-11-28 (the
# independent review of proposal D040-D071-D097's application, W6): a template changed with the gold's
# English left as it was passed every check once the gold was re-pinned.
def go_render(tmpl, args):
    """A template filled with its arguments as Go's language.Render fills it (internal/language/template.go),
    or None where Render refuses the template (EN13): %s takes the argument after the last one placed,
    %[n]s the n-th (1 to the arity), %% is a literal %; a template that leaves an argument out, or has any
    other escape, is refused."""
    out, used, nxt, i, n = [], set(), 0, 0, len(args)
    while i < len(tmpl):
        if tmpl[i] != '%':
            out.append(tmpl[i])
            i += 1
            continue
        i += 1
        if i >= len(tmpl):
            return None
        if tmpl[i] == '%':
            out.append('%')
            i += 1
            continue
        index = nxt
        if tmpl[i] == '[':
            i += 1
            begin = i
            while i < len(tmpl) and '0' <= tmpl[i] <= '9':
                i += 1
            if begin == i or i >= len(tmpl) or tmpl[i] != ']':
                return None
            k = int(tmpl[begin:i])
            if k < 1 or k > n:
                return None
            index = k - 1
            i += 1
        if i >= len(tmpl) or tmpl[i] != 's' or not 0 <= index < n:
            return None
        used.add(index)
        out.append(args[index])
        nxt = index + 1
        i += 1
    return ''.join(out) if len(used) == n else None


def template_english(f):
    """walton.yml's English for a formula that is one predicate over lexicon atoms, or None."""
    m = re.fullmatch(r'([a-z_][a-z0-9_]*)\(([^()]*)\)', f)
    if not m:
        return None
    atoms = m.group(2).split(',')
    tmpl = (WALTON.get('language') or {}).get(f'{m.group(1)}/{len(atoms)}')
    if not isinstance(tmpl, str) or any(a not in lex for a in atoms):
        return None
    return go_render(tmpl, ["'" + lex[a] + "'" for a in atoms])

if F2 and IS_GOLD:
    for it in gold['items']:
        cid = it.get('kialo_claim_id')
        if cid in MALFORMED:
            continue
        for ins in it['instances']:
            for pm in list(ins.get('premises') or []) + [ins.get('conclusion') or {}]:
                f = nows(pm.get('formula') or '')
                want = template_english(f) if f else None
                if want is not None and pm.get('en') != want:
                    err(f'{cid}: R21 {ins.get("id")}\'s English for {f} is {pm.get("en")!r}, not walton.yml\'s template '
                        f'filled with the lexicon: {want!r}')

# R14 (format 2): the thesis's primary instance, its none instance, concludes the formula of the thesis's kind: that
# the case's thesis action be done, for a thesis of policy; the case's formula, for one of value or fact (D140 (d)).
if F2 and isinstance(THESIS.get('claim'), str) and THESIS['claim'] in G and THESIS['claim'] not in MALFORMED and THESIS_FORMULA:
    tconc = nows(((primary(G[THESIS['claim']]) or {}).get('conclusion') or {}).get('formula'))
    if tconc != THESIS_FORMULA and KIND == 'policy':
        err(f'{THESIS["claim"]}: R14 the thesis concludes {tconc}, not {THESIS_FORMULA}, the case\'s thesis action')
    elif tconc != THESIS_FORMULA:
        err(f'{THESIS["claim"]}: R14 the thesis concludes {tconc}, not {THESIS_FORMULA}, the case\'s thesis formula (a '
            f'thesis of {KIND})')

# The files checked, named by their sha256 (E3): the case record only where format 2 reads it.
print('items', len(gold['items']), '| instances', counts['instances'], '| walton formulas checked', counts['checked_formulas'],
      '| lexicon atoms', len(lex), '| format', 2 if F2 else 1,
      '| sha256 annotations', sha256_file(ANN)[:12] + ', case',
      (sha256_file(CASE)[:12] if F2 and os.path.isfile(CASE) else 'none') + ', lexicon',
      sha256_file(LEX)[:12] + ', items', sha256_file(ITEMS)[:12])
if unresolved_values:
    print('UNRESOLVED (%d), kept as development material, not scored (docs/annotation-records.md §6):' % len(unresolved_values))
    print('\n'.join('  ' + u for u in unresolved_values))
# R26's findings, none of them an error unless --d138-steps asks for it: indented, and before the errors, as the
# unresolved values are, so that a reader of the errors (converge.py reads every line after ERRORS) takes none of them.
if reported:
    print('REPORTED (%d), not refused: R26, which records made before it were not held to (--d138-steps refuses them; '
          'docs/annotation-records.md §10):' % len(reported))
    print('\n'.join('  ' + u for u in reported))
if REPIN and F2 and IS_GOLD and errors and all(e.startswith('inputs: R16 ') for e in errors):
    # Only the pins are stale: everything else holds on the current inputs,
    # so pin them (written as the gold is: indent 1, no newline at the end).
    gold['inputs'] = {name: sha256_file(p) for name, p in PINNED.items()}
    with open(ANN, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(gold, indent=1, ensure_ascii=False))
    print('re-pinned the inputs of', ANN, 'after checking everything else on them')
    errors = []
if errors:
    print('ERRORS (%d):' % len(errors)); print('\n'.join(errors)); sys.exit(1)
# R26 is named among the checks passed only when it is asked for as an error (--d138-steps); else what it finds is
# REPORTED, above.
R26_OK = 'R26 no generic step over a backing\'s or an amendment\'s own argument, ' if D138_STEPS else ''
if F2 and IS_GOLD:
    print('OK: order, schemes and bindings, premises/conclusions = walton.yml instantiations, R2, R4, R7, R8, R9, R10, R11, '
          'R12 ids, R13 exact targets, R14 actors and actions and the thesis by its kind, R15 contexts, R16 the field contract '
          'and the pinned inputs, R17 verifications, R18 explicit fit, R19 cited inferences, R20 the discussion\'s instances, '
          'R21 the gold\'s English, R22 attacks against their targets, R24 one case for each rule family conclusion, '
          'R25 popular opinion\'s reason from its instance, ' + R26_OK + 'atoms in lexicon or proposed')
elif F2:
    # A file that is not the adjudicated gold is not checked for R21, its adjudication records or the pinned inputs
    # (this file's first lines): the line named them as checked all the same (the review of 13 December 2026, P2).
    print('OK: order, schemes and bindings, premises/conclusions = walton.yml instantiations, R2, R4, R7, R8, R9, R10, R11, '
          'R12 ids, R13 exact targets, R14 actors and actions and the thesis by its kind, R15 contexts, R16 the field contract, '
          'R17 verifications, R18 explicit fit, R19 cited inferences, R20 the discussion\'s instances, R22 attacks against '
          'their targets, R24 one case for each rule family conclusion, R25 popular opinion\'s reason from its instance, '
          + R26_OK + 'atoms in lexicon or proposed (not the adjudicated gold: R21 its English, the adjudication records and '
          'the pinned inputs are not checked)')
else:
    print('OK: order, schemes and bindings, premises/conclusions = walton.yml instantiations, R1, R2, R4, R7, R8, R9, R10, R11, target formulas in primary instances, atoms in lexicon')
