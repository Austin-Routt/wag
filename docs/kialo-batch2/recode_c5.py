"""Recode the batch-2 gold for change 5 (proposal D173, 2026-12-16): its new exceptions, nothing else.

    python3 -I recode_c5.py

A one-off migration, kept as the record of what changed and why. Proposal D173 adds exceptions to three schemes:
net_cost(A) (candidate C004, decision D083) and better_alternative(A,G) (C017's question, pending under D047) to
positive_consequences, net_benefit(A) (C004) to negative_consequences, and end_too_slight(X,Y) (C005's question at a
good end, pending under D047) to end_and_means_1. An instance lists every exception of its scheme, so each instance
of the three lists the new ones, status supplied, as recode_c3.py listed D065's. No coding changes: the gold is
project reference v1, which change 5's gate reads from its frozen copy, and its `other` steps are the census's
(D174), not this recode's. English renderings come from walton.yml's templates and lexicon.json, as the gold's were
made. It refuses to run on a gold already recoded, adds the gold's history entry, renews the gold's pins
(validate.py --repin: walton.yml and positions.json change) and copies the result to the annotation engine's
copy (wag/data/annotation/kialo-13292-batch2/).

Each recoded item has a new revision, and the items agreed in d086-rounds.json at the revisions they have are gold v1
(D086, amended 2026-12-04). The coding agreed is unchanged and the exceptions are the scheme's, supplied, so the
agreement is carried to the new revision, its exchange saying so, as each draft recorded the revisions it agreed; an
item agreed at another revision than the one it had before the recode is refused.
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
gold = json.load(open(GOLD, encoding='utf-8'))
lex = json.load(open(LEX, encoding='utf-8'))
LANG = yaml.safe_load(open(WALTON, encoding='utf-8'))['language']
WHEN = '2026-12-16'
BY = 'proposal D173, change 5 (recode_c5.py)'
NEW_EXC = {'positive_consequences': ['better_alternative(A,G)', 'net_cost(A)'],
           'negative_consequences': ['net_benefit(A)'],
           'end_and_means_1': ['end_too_slight(X,Y)']}
NOTE = ('exception: presumed not to hold unless shown. Since 2026-12-16 (proposal D173, change 5): the balance of all '
        "of the action's consequences (C004, D083), another course, which could be taken in the action's place, bringing "
        "the same good as fully at less cost (C017's question) and, at a good end, a benefit too slight to justify a "
        "favourable verdict on its means (C005's question) are exceptions, the critic's to support.")
for k in ('better_alternative/2', 'net_cost/1', 'net_benefit/1', 'end_too_slight/2'):
    if k not in LANG:
        raise SystemExit(f'{WALTON} has no template {k}: apply proposal D173 to walton.yml first')


def item_rev(it):
    """validate.py's item revision: the item without its adjudication and verification, canonical."""
    x = {k: v for k, v in it.items() if k not in ('adjudication', 'verified')}
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()


def nows(f):
    return re.sub(r'\s+', '', f or '')


def en(f):
    m = re.fullmatch(r'([a-z_0-9]+)\((.*)\)', nows(f))
    args = m.group(2).split(',')
    return LANG[f'{m.group(1)}/{len(args)}'] % tuple("'" + lex[a] + "'" for a in args)


def subst(f, b):
    return re.sub(r'\b([A-Z][A-Z0-9]*)\b', lambda m: b.get(m.group(1), m.group(1)), f)


before = {it['kialo_claim_id']: item_rev(it) for it in gold['items']}
done = []
for it in gold['items']:
    cid = it['kialo_claim_id']
    for ins in it['instances']:
        new = NEW_EXC.get(ins['scheme']['walton_id'])
        if not new or ins['scheme'].get('fit') == 'fragment':
            continue
        have = {nows(p['formula']) for p in ins['premises']}
        for f in new:
            g = nows(subst(f, ins['bindings']))
            if g in have:
                raise SystemExit(f'{cid}: {g} is there already: recoded?')
            ins['premises'].append({'role': 'exception', 'formula': g, 'en': en(g), 'status': 'supplied', 'note': NOTE})
        if cid not in done:
            done.append(cid)
            it['adjudication'].setdefault('recoded', []).append(
                {'date': WHEN, 'by': BY, 'fields': ['instances'],
                 'what': "the new exceptions of its scheme (proposal D173), supplied; its coding unchanged"})
gold['history'].append({
    'date': WHEN, 'by': BY,
    'what': ("Three schemes gain exceptions (proposal D173, change 5; walton.yml through edits.py, CHANGE5_D173): "
             "positive_consequences better_alternative(A,G) and net_cost(A), negative_consequences net_benefit(A), "
             "end_and_means_1 end_too_slight(X,Y). Every instance of the three lists them, status supplied ("
             + str(len(done)) + " claims, each item's adjudication says so). No coding changed: the gold is project "
             "reference v1, which change 5's gate reads from its frozen copy, and its Other steps are the census's "
             "(D174). Their agreement in d086-rounds.json is carried to their new revisions, an exchange 'change 5' "
             "saying why. The pins of walton.yml and positions.json renewed.")})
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
        'exchange': 'change 5', 'date': WHEN, 'draft': e['draft'],
        'reviewer': "none: proposal D173 changes the catalogue, not this item's coding",
        'developer': ('the new exceptions of its scheme supplied, as an instance lists every exception of its scheme; '
                      'the coding agreed is unchanged, so the agreement (' + e['agreed_by'] + ') is carried to the '
                      'new revision'),
        'record': 'docs/proposals/D173.yml; docs/kialo-batch2/recode_c5.py'})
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
