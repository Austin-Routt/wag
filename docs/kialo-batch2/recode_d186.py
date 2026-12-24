"""Recode the batch-2 gold for change 6's catalogue (proposal D186, 2026-12-24): what its formulas change, nothing else.

    python3 -I recode_d186.py

A one-off migration, kept as the record of what changed and why. Proposal D186 applies the register's decided fixes
to walton.yml (docs/proposals/D186.yml). Two of the schemes it changes are used by the gold:
  - alternative_normative (D016, D017): its premise can_be_required(A,B) is exclusive_requirement_alternatives(A,B),
    the alternatives' exclusiveness stated in the premise, and its conclusion not_required(B) is the negation of
    is_required(B). Each instance's formulas are mapped, their English made again from walton.yml's templates and the
    lexicon (a negation has no template: its English reads as the old not_required's did), and the instance's note,
    which names the old conclusion, names the new one;
  - verbal_classification (D032): it gains the exception doubtful_classification(F,G). An instance lists every
    exception of its scheme, so each lists it, status supplied, as recode_c5.py listed change 5's.
No other scheme D186 changes or adds is used by the gold, which the script checks. The draft-4 fixture
(testdata/better-means-draft4.json), which test_validate.py and the Go check plant into the gold, holds draft 4's
13292.104, whose alternative_normative instance is mapped the same way, so that the planted item still differs from the
gold only where the tests mean it to. No coding changes: the gold is
project reference v1, and the formulas mapped say what they said, in the scheme's new words. English renderings
come from walton.yml's templates and lexicon.json, as the gold's were made. It refuses to run on a gold other than
the one it was written for (its SHA-256), adds the gold's history entry, renews the gold's pins (validate.py --repin:
walton.yml and links.json change) and copies the result to the annotation engine's copy
(wag/data/annotation/kialo-13292-batch2/).

Each recoded item has a new revision, and the items agreed in d086-rounds.json at the revisions they have are gold v1
(D086, amended 2026-12-04). The coding agreed is unchanged (its formulas mapped, an exception of the scheme supplied),
so the agreement is carried to the new revision, its exchange saying so, as recode_c5.py did; an item agreed at
another revision than the one it had before the recode is refused.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

import yaml

DOC = os.path.dirname(os.path.abspath(__file__)) + '/'
REPO = os.path.normpath(DOC + '../..') + '/'
WALTON = REPO + 'docs/scheme-registry/walton-clean/walton.yml'
COPY = REPO + 'wag/data/annotation/kialo-13292-batch2/'
GOLD, LEX, ROUNDS = DOC + 'gold.json', DOC + 'lexicon.json', DOC + 'd086-rounds.json'
DRAFT4 = DOC + 'testdata/better-means-draft4.json'
BEFORE = 'a3a469e11e2ea96ba76004b4bad35fe71db758a5ee40abe76206e87e56204b66'  # the gold after change 5 (recode_c5.py)
WHEN = '2026-12-24'
BY = 'proposal D186, change 6 (recode_d186.py)'
# The schemes D186 changes or adds whose instances this script does not recode: none of them is used by the gold.
UNUSED = ('sign', 'position_to_know', 'popular_opinion', 'alternative_cognitive', 'correlation_to_cause',
          'witness_testimony', 'exception_to_rule', 'bridge_from_popular_opinion', 'predicted_to_possible',
          'bridge_from_causal_chain', 'bridge_from_causal_chain_modal', 'precaution', 'greater_good')
# alternative_normative's formulas, mapped (D017, D016).
MAP = {'can_be_required(A,B)': 'exclusive_requirement_alternatives(A,B)', 'not_required(B)': '\u00acis_required(B)'}
NEW_EXC = {'verbal_classification': ['doubtful_classification(F,G)']}
NOTE = ('exception: presumed not to hold unless shown. Since 2026-12-24 (proposal D186, change 6; decision D032): a '
        'classification resting on a definition open to doubt is an exception, the critic\'s to support.')

raw = open(GOLD, 'rb').read()
if hashlib.sha256(raw).hexdigest() != BEFORE:
    raise SystemExit(f'{GOLD} is not the gold this recode was written for (already recoded?)')
gold = json.loads(raw)
lex = json.load(open(LEX, encoding='utf-8'))
W = {s['id']: s for s in yaml.safe_load(open(WALTON, encoding='utf-8'))['argument_schemes']}
LANG = yaml.safe_load(open(WALTON, encoding='utf-8'))['language']
for k in ('exclusive_requirement_alternatives/2', 'is_required/1', 'doubtful_classification/2'):
    if k not in LANG:
        raise SystemExit(f'{WALTON} has no template {k}: apply proposal D186 to walton.yml first')
if W['alternative_normative']['premises'][0] != MAP['can_be_required(A,B)'] or \
        W['alternative_normative']['conclusions'] != [MAP['not_required(B)']]:
    raise SystemExit("walton.yml's alternative_normative is not the one proposal D186 makes")


def item_rev(it):
    """validate.py's item revision: the item without its adjudication and verification, canonical."""
    x = {k: v for k, v in it.items() if k not in ('adjudication', 'verified')}
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()


def nows(f):
    return re.sub(r'\s+', '', f or '')


def en(f):
    neg = f.startswith('\u00ac')
    m = re.fullmatch(r'([a-z_0-9]+)\((.*)\)', nows(f.lstrip('\u00ac')))
    args = m.group(2).split(',')
    if neg and m.group(1) == 'is_required':
        return "'" + lex[args[0]] + "' is not required."  # as the old not_required/1's template read
    return LANG[f'{m.group(1)}/{len(args)}'] % tuple("'" + lex[a] + "'" for a in args)


def subst(f, b):
    return re.sub(r'\b([A-Z][A-Z0-9]*)\b', lambda m: b.get(m.group(1), m.group(1)), f)


def map_normative(ins):
    """alternative_normative's formulas mapped in one instance, its English and its note following; the old conclusion."""
    b = ins['bindings']
    olds = {nows(subst(o, b)): nows(subst(n, b)) for o, n in MAP.items()}
    for p in ins['premises']:
        f = nows(p['formula'])
        if f in olds:
            p['formula'] = olds[f]
            p['en'] = en(olds[f])
    c = nows(ins['conclusion']['formula'])
    if c not in olds:
        raise SystemExit(f'{ins["id"]}: its conclusion {c} is not alternative_normative\'s')
    ins['conclusion']['formula'] = olds[c]
    ins['conclusion']['en'] = en(olds[c])
    if isinstance(ins.get('note'), str):
        ins['note'] = ins['note'].replace(c, olds[c])


used = sorted({ins['scheme']['walton_id'] for it in gold['items'] for ins in it['instances']} & set(UNUSED))
if used:
    raise SystemExit(f'the gold uses {used}, which proposal D186 changes and this recode does not map')
before = {it['kialo_claim_id']: item_rev(it) for it in gold['items']}
done = {}
for it in gold['items']:
    cid = it['kialo_claim_id']
    for ins in it['instances']:
        wid = ins['scheme']['walton_id']
        if ins['scheme'].get('fit') == 'fragment':
            if wid in ('alternative_normative',) + tuple(NEW_EXC):
                raise SystemExit(f'{ins["id"]} is a fragment of {wid}: this recode does not map fragments')
            continue
        b = ins['bindings']
        if wid == 'alternative_normative':
            map_normative(ins)
            done.setdefault(cid, []).append(
                "alternative_normative's formulas mapped (proposal D186; D017, D016): can_be_required to "
                "exclusive_requirement_alternatives, not_required to the negation of is_required; its coding unchanged")
        for f in NEW_EXC.get(wid, []):
            g = nows(subst(f, b))
            if g in {nows(p['formula']) for p in ins['premises']}:
                raise SystemExit(f'{cid}: {g} is there already: recoded?')
            ins['premises'].append({'role': 'exception', 'formula': g, 'en': en(g), 'status': 'supplied', 'note': NOTE})
            done.setdefault(cid, []).append(
                "the new exception of its scheme (proposal D186; D032), supplied; its coding unchanged")
for cid, whats in done.items():
    it = next(x for x in gold['items'] if x['kialo_claim_id'] == cid)
    it['adjudication'].setdefault('recoded', []).append(
        {'date': WHEN, 'by': BY, 'fields': ['instances'], 'what': '; '.join(dict.fromkeys(whats))})
gold['history'].append({
    'date': WHEN, 'by': BY,
    'what': ("Proposal D186 (change 6; walton.yml through edits.py, CHANGE6_D186) applies the register's decided fixes. "
             "Two of the schemes it changes are used here: alternative_normative's premise is "
             "exclusive_requirement_alternatives(A,B) and its conclusion the negation of is_required(B) (D017, D016), "
             "mapped in its one instance; verbal_classification gains the exception doubtful_classification(F,G) "
             "(D032), which each of its instances lists, status supplied. " + str(len(done)) + " claims, each item's "
             "adjudication says so. No coding changed: the gold is project reference v1. Their agreement in "
             "d086-rounds.json is carried to their new revisions, an exchange 'change 6' saying why. The pins of "
             "walton.yml and links.json renewed.")})
# d086-rounds.json: each recoded item agreed at the revision it had is agreed at its new one, its coding unchanged.
rounds = json.load(open(ROUNDS, encoding='utf-8'))
R = rounds['claims']
G = {it['kialo_claim_id']: it for it in gold['items']}
for cid in done:
    e = R[cid]
    if e['review'] != 'agreed' or e['agreed_rev'] != before[cid]:
        raise SystemExit(f'{cid}: not agreed at the revision it had before this recode ({e["review"]}): carry nothing')
    e.update(agreed_rev=item_rev(G[cid]), agreed_date=WHEN)
    e.setdefault('exchanges', []).append({
        'exchange': 'change 6', 'date': WHEN, 'draft': e['draft'],
        'reviewer': "none: proposal D186 changes the catalogue, not this item's coding",
        'developer': ("its scheme's formulas mapped, or its scheme's new exception supplied, as an instance lists every "
                      "exception of its scheme; the coding agreed is unchanged, so the agreement (" + e['agreed_by'] +
                      ") is carried to the new revision"),
        'record': 'docs/proposals/D186.yml; docs/kialo-batch2/recode_d186.py'})
left = [c for c, e in R.items() if e['review'] == 'agreed' and e['agreed_rev'] != item_rev(G[c])]
if left:
    raise SystemExit(f'agreed at another revision than they have: {left}')
with open(ROUNDS, 'w', encoding='utf-8') as fh:
    fh.write(json.dumps(rounds, indent=1, ensure_ascii=False) + '\n')
# Written as the gold is (indent 1, no newline at the end).
with open(GOLD, 'w', encoding='utf-8') as fh:
    fh.write(json.dumps(gold, indent=1, ensure_ascii=False))
print(f'{len(done)} claims recoded: {", ".join(done)}; checking the gold (validate.py --repin)')
run = subprocess.run([sys.executable, '-I', DOC + 'validate.py', '--repin'], capture_output=True, text=True)
print(run.stdout.strip()[-1500:])
if run.returncode != 0:
    raise SystemExit('validate.py refuses the recoded gold: fix it, then copy it to ' + COPY)
shutil.copyfile(GOLD, COPY + 'gold.json')
print('copied to', COPY)
# The draft-4 fixture: its alternative_normative instance mapped as the gold's (written as it was: indent 1, a newline).
draft = json.load(open(DRAFT4, encoding='utf-8'))
mapped = []
for it in draft['items']:
    for ins in it['instances']:
        if ins['scheme']['walton_id'] in UNUSED + tuple(NEW_EXC):
            raise SystemExit(f'{DRAFT4}: {ins["id"]} uses {ins["scheme"]["walton_id"]}, which this recode does not map there')
        if ins['scheme']['walton_id'] == 'alternative_normative':
            map_normative(ins)
            mapped.append(ins['id'])
with open(DRAFT4, 'w', encoding='utf-8') as fh:
    fh.write(json.dumps(draft, indent=1, ensure_ascii=False) + '\n')
print('draft-4 fixture mapped:', ', '.join(mapped))
