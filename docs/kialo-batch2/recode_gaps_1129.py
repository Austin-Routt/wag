"""Recode the batch-2 gold for the owner's decisions of 29 November 2026 (D115, D123), after the
pilot's phase 1 (wag-workspace verify/ethix-2026-11-27/pilot/results-phase1-2026-11-29/REPORT.md).

    python3 -I recode_gaps_1129.py

A one-off, kept as the record of what changed and why. Two items change; no formula, scheme, role
or target of any item changes:

- 13292.1 (D123; exchange 3's objection "Kind 4", wag-workspace verify/chatgpt-x3-2026-11-28/
  ITEMS.md): the discussion's argument 13292.1#2 cited 13292.14 for its efficacy premise
  would_bring_about(tax_meat,meat_production_and_consumption_harm_environment,reduced_meat_consumption),
  but the lexicon's reduced_meat_consumption also says that less meat is then produced, which
  13292.14 does not state. The premise is supplied, the added step disclosed in its note: the
  reviewer's own correction, adopted as given. 13292.1#2 keeps an inferred premise (its
  circumstances, cited to 13292.108), as R20 asks. The thesis was with the owner; the owner's
  choice of 29 November ("go with your recommendations") makes it agreed.
- 13292.141 (D115): its note named a second reading, as evidence for 13292.2's classification
  premise instance(meat_production,significant_ghg_source) (14 CQ1), which both runs of the pilot's
  phase 1 weighed and one chose. The gold now lists it in target.accepted: agreement counts a target
  that matches it as matching the gold's own (annotation-records.md §6, §11); the replay plays the
  gold's own target.

It refuses to run on a gold other than the one it was written for (its SHA-256), writes gold.json,
records both items in d086-rounds.json as agreed by the owner's choice at their new revisions,
checks the gold with validate.py (which pins the changed case record and lexicon, D119) and copies
it to the annotation engine's copy.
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
# The gold this recode was written for: the pilot's frozen gold (the owner's verdicts of 29 November
# imported, 2161063; unchanged at 240caf0).
BEFORE = 'e2af0913ede4e220547461e0711d8a84c8344c8b2b75cf29353af6a9567ad6e1'
WHEN = '2026-11-29'
BY = "the owner's decisions of 29 November, D115 and D123 (recode_gaps_1129.py)"
OWNER = ('the owner, 2026-11-29: "Based on your analysis, proced the close the remainig gaps. For the decisions, '
         'gi with your recommendations which should be supported by the literature."')  # as written

raw = open(GOLD, 'rb').read()
if hashlib.sha256(raw).hexdigest() != BEFORE:
    raise SystemExit(f'{GOLD} is not the gold this recode was written for (already recoded?)')
gold = json.loads(raw)
G = {it['kialo_claim_id']: it for it in gold['items']}


def refuse(why):
    raise SystemExit(f'{GOLD}: {why}: not the gold this recode was written for')


def swap(text, old, new, where):
    if text.count(old) != 1:
        refuse(f'{where} does not say {old[:60]!r} once')
    return text.replace(old, new)


def item_rev(it):
    """validate.py's and verify_gold.py's revision of an item (annotation-records.md §9)."""
    x = {k: v for k, v in it.items() if k not in ('adjudication', 'verified')}
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()


changes = {}


def recoded(cid, fields, what):
    G[cid]['adjudication'].setdefault('recoded', []).append({'date': WHEN, 'by': BY, 'fields': fields, 'what': what})
    changes[cid] = (fields, what)


# 1. 13292.1: the efficacy premise of the discussion's argument is supplied (D123).
EFFICACY = 'would_bring_about(tax_meat,meat_production_and_consumption_harm_environment,reduced_meat_consumption)'
thesis = G['13292.1']
disc = [ins for ins in thesis['instances'] if ins['id'] == '13292.1#2']
if len(disc) != 1 or disc[0].get('by') != 'the discussion':
    refuse("13292.1 has not one instance 13292.1#2 by the discussion")
eff = [p for p in disc[0]['premises'] if p['formula'] == EFFICACY]
if len(eff) != 1 or eff[0].get('status') != 'inferred' or eff[0].get('cite') != '13292.14':
    refuse('13292.1#2 has not one efficacy premise inferred and cited to 13292.14')
p = eff[0]
p['status'] = 'supplied'
del p['cite']
p['note'] = ("supplied, its step disclosed (exchange 3's objection 'Kind 4'; D123): 13292.14 states that the tax raises "
             "the price of meat and that a higher price lowers consumption, against 13292.13's denial; the lexicon's "
             "reduced_meat_consumption also says that less meat is then produced, which no claim of the discussion states. "
             "13292.61 backs the premise from the tobacco tax.")
if not any(x.get('status') == 'inferred' for x in disc[0]['premises']):
    refuse('13292.1#2 would have no inferred premise (R20)')
thesis['notes']['text'] = swap(
    thesis['notes']['text'],
    '13292.108 states its circumstances (a fragment that backs them), 13292.14 its efficacy premise;',
    "13292.108 states its circumstances (a fragment that backs them); its efficacy premise is supplied, with the step "
    "from less consumption to less production disclosed (exchange 3, 'Kind 4'; D123), 13292.14 stating the tax's "
    "effect on consumption;",
    "13292.1's note")
recoded('13292.1', ['instances', 'notes'],
        "13292.1#2's efficacy premise is supplied, not inferred from 13292.14, with the added step (less production) "
        "disclosed in its note: the reviewer's correction of exchange 3 ('Kind 4'), adopted as given (D123)")

# 2. 13292.141: the second reading its note names is accepted (D115).
it = G['13292.141']
t = it['target']
a = t.get('actual') or {}
if (a.get('claim'), a.get('instance'), a.get('part'), a.get('formula')) != (
        '13292.2', '13292.2#2', 'premise', 'causes(meat_production,significant_ghg_emissions)') or 'accepted' in t:
    refuse("13292.141's target is not 13292.2#2's causal premise, or it already lists accepted readings")
classif = [ins for ins in G['13292.2']['instances'] if ins['id'] == '13292.2#1']
if len(classif) != 1 or classif[0]['scheme']['walton_id'] != 'verbal_classification' or 'instance(meat_production,significant_ghg_source)' not in [x['formula'] for x in classif[0]['premises']]:
    refuse("13292.2#1 is not the classification with the premise instance(meat_production,significant_ghg_source)")
t['accepted'] = [{
    'claim': '13292.2', 'instance': '13292.2#1', 'part': 'premise',
    'formula': 'instance(meat_production,significant_ghg_source)', 'cq': '14 CQ1',
    'why': ("evidence that meat production is a significant source of greenhouse gases (13292.2's classification "
            "premise), through its energy use: a reading the claim supports as well as the mechanism of the causal step "
            "(D115)")}]
it['notes']['text'] = swap(
    it['notes']['text'],
    "It could also be read as evidence for 13292.2's classification premise instance(meat_production,significant_ghg_source) (14 CQ1).",
    "It can also be read as evidence for 13292.2's classification premise instance(meat_production,significant_ghg_source) "
    "(14 CQ1), a reading as reasonable as this one, which the gold accepts (target.accepted; D115, since 2026-11-29): "
    "the pilot's two runs of phase 1 each weighed both readings, and one chose this one.",
    "13292.141's note")
recoded('13292.141', ['target', 'notes'],
        "its target lists the second reading its note named, 13292.2#1's classification premise (14 CQ1), as accepted (D115)")

if set(changes) != {'13292.1', '13292.141'}:
    refuse(f'the items changed are {sorted(changes)}')
gold['history'].append({
    'date': WHEN, 'by': BY,
    'what': ("13292.1#2's efficacy premise supplied, its added step disclosed (exchange 3, 'Kind 4'; D123); 13292.141 "
             "accepts the second reading its note named (target.accepted; D115). No formula, scheme, role or target "
             "changes. The case record and the lexicon list the graded tax 13292.46 proposes (D119); validate.py pins them.")})

# d086-rounds.json: both items agreed by the owner's choice at their new revisions (docs/d086-first-gold.md §4).
rounds = json.load(open(ROUNDS, encoding='utf-8'))
for cid, record in (('13292.1', "D123: the reviewer's correction of exchange 3 adopted as given ('Kind 4')"),
                    ('13292.141', 'D115: the second reading its note named is accepted')):
    e = rounds['claims'][cid]
    if cid == '13292.1' and e['review'] != 'to the owner':
        refuse('13292.1 is not with the owner in d086-rounds.json')
    if cid == '13292.141' and e['review'] != 'agreed':
        refuse('13292.141 is not agreed in d086-rounds.json')
    e['draft'] += 1
    e.update(review='agreed', agreed_rev=item_rev(G[cid]), agreed_by="the owner's choice", agreed_date=WHEN, objections=[])
    e['exchanges'].append({'exchange': 'owner', 'date': WHEN, 'draft': e['draft'],
                           'reviewer': 'not asked again: the owner chose', 'developer': record,
                           'record': ('wag-workspace verify/gaps-2026-11-29/DECISIONS.md; ' + OWNER)})

with open(GOLD, 'w', encoding='utf-8') as fh:
    fh.write(json.dumps(gold, indent=1, ensure_ascii=False))
with open(ROUNDS, 'wb') as fh:
    fh.write(json.dumps(rounds, indent=1, ensure_ascii=False).encode('utf-8') + b'\n')
print(f'{len(changes)} items recoded; gold.json and d086-rounds.json written; checking the gold (validate.py --repin)')
run = subprocess.run([sys.executable, '-I', DOC + 'validate.py', '--repin'], capture_output=True, text=True)
print(run.stdout.strip()[-1500:])
if run.returncode != 0:
    print(run.stderr.strip()[-3000:])
    raise SystemExit('validate.py failed on the recoded gold')
run = subprocess.run([sys.executable, '-I', DOC + 'validate.py'], capture_output=True, text=True)
if run.returncode != 0:
    print(run.stdout.strip()[-3000:], run.stderr.strip()[-3000:])
    raise SystemExit('validate.py failed on the repinned gold')
shutil.copyfile(GOLD, COPY + 'gold.json')
print('copied to', COPY + 'gold.json')
