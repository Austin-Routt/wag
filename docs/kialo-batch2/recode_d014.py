"""Recode the batch-2 gold for the repaired argument from example and falsification (proposal D014-D054).

    python3 -I recode_d014.py

A one-off migration, kept as the record of what changed and why. Since 2026-12-04 (decisions D014 and D054,
proposal D014-D054) from_example reasons from its case to a rule, and falsification concludes against the
hypothesis. No instance of the gold uses either scheme. One note named the old defect: 13292.61's alternative
from_example said that walton.yml's from_example concluded the particular case, so that it could not express an
example supporting a rule. It now gives the reason that stands: the case is used to conclude about one other
case, a meat tax, not a rule, which is analogy. 13292.137's alternative falsification keeps its reason (no
hypothesis-to-observation conditional is stated). Neither claim is frozen, and 13292.61 is a round-2 claim not yet
drafted, so no review state changes.

It refuses to run on a gold other than the one it was written for (its SHA-256), writes gold.json, checks it with
validate.py --repin, which renews the pins of walton.yml and links.json only when nothing else fails, and copies it
to the annotation engine's copy.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

DOC = os.path.dirname(os.path.abspath(__file__)) + '/'
REPO = os.path.normpath(DOC + '../..') + '/'
COPY = REPO + 'wag/data/annotation/kialo-13292-batch2/'
GOLD = DOC + 'gold.json'
ROUNDS = DOC + 'd086-rounds.json'
BEFORE = 'd141d1b9ea8ac5dad8167d7cffcc7fcafff38e5afad085fe78a80dc694ad8a2e'   # the frozen gold (change 1's run read it)
WHEN = '2026-12-04'
BY = 'proposal D014-D054 (decisions D014 and D054; recode_d014.py)'
OLD = ("walton.yml's from_example concludes the particular case from a generalization, so it cannot express that an "
       "example supports one")
NEW = ("the case is used to conclude about one other case, a meat tax, not a rule about such taxes: analogy "
       "(from_example concludes a rule from its case, since D014)")

raw = open(GOLD, 'rb').read()
if hashlib.sha256(raw).hexdigest() != BEFORE:
    raise SystemExit(f'{GOLD} is not the gold this recode was written for (already recoded?)')
gold = json.loads(raw)
G = {it['kialo_claim_id']: it for it in gold['items']}
alts = [a for ins in G['13292.61']['instances'] for a in (ins['scheme'].get('alternatives') or [])
        if a.get('walton_id') == 'from_example']
if len(alts) != 1 or alts[0].get('why_not') != OLD:
    raise SystemExit("13292.61's alternative from_example is not the one this recode rewrites")
alts[0]['why_not'] = NEW
G['13292.61']['adjudication'].setdefault('recoded', []).append(
    {'date': WHEN, 'by': BY, 'fields': ['instances.scheme.alternatives'],
     'what': "the alternative from_example's reason no longer names the defect D014 repaired: the case is used to "
             "conclude about one other case, which is analogy"})
uses = [it['kialo_claim_id'] for it in gold['items'] for ins in it['instances']
        if ins['scheme'].get('walton_id') in ('from_example', 'evidence_hypothesis_falsification')]
if uses:
    raise SystemExit(f'instances use a repaired scheme: {uses}')
rounds = json.load(open(ROUNDS, encoding='utf-8'))
if rounds['claims']['13292.61']['review'] != 'not drafted':
    raise SystemExit('13292.61 has a review state this recode would leave stale')
gold['history'].append({
    'date': WHEN, 'by': BY,
    'what': ("Argument from example generalizes from its case and falsification concludes against the hypothesis "
             "(decisions D014 and D054; walton.yml through edits.py, EXAMPLE_FALSIFICATION_D014_D054). No instance "
             "uses either scheme; 13292.61's alternative from_example gives the reason that stands. The pins of "
             "walton.yml and links.json renewed.")})
with open(GOLD, 'w', encoding='utf-8') as fh:
    fh.write(json.dumps(gold, indent=1, ensure_ascii=False))
print("13292.61 recoded; gold.json written; checking the gold (validate.py --repin)")
run = subprocess.run([sys.executable, '-I', DOC + 'validate.py', '--repin'], capture_output=True, text=True)
print(run.stdout.strip()[-1500:])
if run.returncode != 0:
    raise SystemExit('validate.py refuses the recoded gold: fix it, then copy it to ' + COPY)
if os.path.isdir(COPY) and os.environ.get('NO_COPY') != '1':
    shutil.copyfile(GOLD, COPY + 'gold.json')
    print('copied to', COPY)
