"""Record the owner's sign-off on the gold's draft 5 (D137), and recode the gold to its draft 6.

    python3 -I recode_draft6.py

A one-off migration, kept as the record of what changed and why.

- The owner's sign-off (wag-workspace verify/votes-2026-12-04/SIGN-OFF-draft5-signed.md, 2026-12-04): every
  recommendation of draft 5 adopted ("I've chosen the recommend options only"), M8's scope as draft 5 reads it, and
  the ten sampled claims right (the owner's answer: "Yes, all ten are right"). The 17 claims that waited for that
  decision (`pending`) are agreed by the owner's choice at the revisions they have.
- 13292.33, .182 and .198, with the owner since exchange 3 (2026-11-28) with both readings
  (verify/chatgpt-x3-2026-11-28/DECISIONS.md §2): the owner chose the recommended one ("Supply the step"). Each claim
  names a remedy (cheaper protein, iron supplements, iron-rich plant foods); that those affected would take it is
  the step the claim implies. It is listed as a supplied premise whose note begins "implicit:" (§2 item 3: "No
  premise may go unlisted because it is implicit"; the convention of OC13), with its weakness as a challenge, so
  that the game can attack it. They are agreed by the owner's choice at their new revisions.
- The 13 claims of rounds 2 and 3 that no draft had changed: the second vote (D137) put each to voters of five
  providers, the other independent reviewer's three ChatGPT models among them, who accepted every field and objected
  to none ("An item the reviewer agrees on is agreed", D086 §4). They are agreed by the reviewer and the developer,
  at draft 1, the revision voted on.
Every claim is then agreed at the revision it has, so the owner's verification in the dashboard (verify_gold.py) can
be written for each.

It refuses to run on files other than the ones it was written for (their SHA-256), writes gold.json,
d086-rounds.json and lexicon.json (both copies), checks the gold with validate.py, and copies it to the annotation
engine's copy.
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
GOLD, ROUNDS, LEXICON = DOC + 'gold.json', DOC + 'd086-rounds.json', DOC + 'lexicon.json'
BEFORE = {GOLD: '431725e9044e954a9dcb051f0a68c9d420a5c4cb54890159761f4d48728c929c',   # draft 5 (recode_draft5.py)
          ROUNDS: '8ee5c55abc69b663c2f0ddb0dafb7903e88223004c013c2ceab8fd46111039a5',
          LEXICON: '11c2c91f9ffff4200005e6820107c66b1621b519ef2e70de7283bdcc22242036',
          COPY + 'lexicon.json': '11c2c91f9ffff4200005e6820107c66b1621b519ef2e70de7283bdcc22242036'}
WHEN = '2026-12-04'
BY = "draft 6 (the owner's sign-off on draft 5, D137; the owner's choice on exchange 3's three readings; recode_draft6.py)"
SIGNOFF = ('wag-workspace verify/votes-2026-12-04/SIGN-OFF-draft5-signed.md (signed by the owner, 2026-12-04: "I\'ve '
           'chosen the recommend options only"); owner-audit.json there')
X3 = ('wag-workspace verify/chatgpt-x3-2026-11-28/DECISIONS.md §2 and ITEMS.md (Kind 1); the owner, 2026-12-04: '
      '"Supply the step (Recommended)"')
VOTE = ('wag-workspace verify/votes-2026-12-04/SECOND-VOTE.md and combined-all/ (D137): every field accepted by the '
        'voters of five providers, GPT-5.6 Sol, GPT-6 and GPT-6.2 among them, and none objected to')

for path, want in BEFORE.items():
    if hashlib.sha256(open(path, 'rb').read()).hexdigest() != want:
        raise SystemExit(f'{path} is not the file this recode was written for (already recoded?)')
gold = json.load(open(GOLD, encoding='utf-8'))
G = {it['kialo_claim_id']: it for it in gold['items']}
raw_lex = open(LEXICON, encoding='utf-8').read()
LEX = json.loads(raw_lex)
if json.dumps(LEX, indent=1, ensure_ascii=False) != raw_lex:
    raise SystemExit('lexicon.json is not written as this recode writes it (indent 1, no newline at the end)')
rounds = json.load(open(ROUNDS, encoding='utf-8'))
R = rounds['claims']


def item_rev(it):
    """validate.py's and verify_gold.py's revision of an item (docs/annotation-records.md §9)."""
    x = {k: v for k, v in it.items() if k not in ('adjudication', 'verified')}
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
                          .encode('utf-8')).hexdigest()


def recoded(cid, fields, what):
    G[cid].setdefault('adjudication', {}).setdefault('recoded', []).append(
        {'date': WHEN, 'by': BY, 'fields': fields, 'what': what})


def sentence(atom):
    return LEX[atom][0].upper() + LEX[atom][1:] + '.'


# ---- 13292.33, .182, .198: the step the claim implies, supplied ("implicit:") ----
STEPS = {
    '13292.33': ('burdened_would_switch_to_other_protein',
                 'those the meat tax would burden would switch to the cheaper protein',
                 "implicit: 'providing alternatives to this added burden' offers switching as what those burdened would "
                 'do; that they would, and so keep their food affordable, is not shown',
                 'availability is not uptake: would those the tax burdens switch, and get enough protein? (13292.56 '
                 'replies that protein intake would still suffer)'),
    '13292.182': ('meat_reducers_would_buy_iron_supplements',
                  'those who would eat less meat would buy iron supplements',
                  "implicit: 'merely just purchase' offers buying them as the obvious response; that those who eat less "
                  'meat would buy them is not shown',
                  'capability is not uptake: would they buy them, and could those who cannot afford meat afford them?'),
    '13292.198': ('meat_reducers_would_eat_iron_rich_plant_foods',
                  'those who would eat less meat would eat iron-rich plant foods instead',
                  "implicit: 'can be substituted' offers substitution as what people would do; that they would is not "
                  'shown',
                  'would they eat them, and enough? (13292.206: such foods are not available or affordable year-round '
                  'in some low-income countries)'),
}
for cid, (atom, text, note, weakness) in STEPS.items():
    assert R[cid]['review'] == 'to the owner' and R[cid]['draft'] == 3 and atom not in LEX
    LEX[atom] = text
    ins = next(i for i in G[cid]['instances'] if i['primary'])
    assert ins['scheme']['walton_id'] == 'other' and ins['id'] == cid + '#1'
    ins['premises'].append({'role': 'premise', 'formula': atom, 'en': sentence(atom), 'status': 'supplied',
                            'note': note})
    G[cid]['challenges'].append({'cq': None, 'wag_cq': None, 'type': 'likelihood', 'instance': ins['id'],
                                 'formula': atom, 'note': weakness})
    G[cid]['notes']['text'] += (
        " Since draft 6 (2026-12-04, the owner's choice of the reading exchange 3 recommended): the step the claim "
        f"implies, that those affected would take the remedy ({atom}), is a supplied premise whose note begins "
        "'implicit:' (§2 item 3; the convention of OC13), with its weakness as a challenge, so that the game can "
        'attack it.')
    recoded(cid, ['instances', 'challenges', 'notes'],
            "the step the claim implies, supplied ('implicit:'): the owner's choice of exchange 3's recommended reading")

# ---- the history, written before the revisions are taken ----
gold['history'].append({
    'date': WHEN, 'by': BY,
    'what': ("Draft 6. The owner signed off draft 5 (D137), adopting every recommendation, M8's scope as draft 5 reads "
             'it (an attack\'s primary concludes against its target; a backing reaches its premise in content), and '
             'found the ten sampled claims right. 13292.33, .182 and .198: the step each implies, that those affected '
             "would take the remedy, supplied ('implicit:'), the owner's choice of exchange 3's recommended reading. "
             'The lexicon gains burdened_would_switch_to_other_protein, meat_reducers_would_buy_iron_supplements and '
             'meat_reducers_would_eat_iron_rich_plant_foods. d086-rounds.json: every claim agreed at the revision it '
             'has.')})

# ---- d086-rounds.json: every claim agreed at the revision it has ----
def agree(cid, by, developer, record, reviewer='not asked again: the owner chose', exchange='owner', draft=None):
    e = R[cid]
    if draft is not None:
        e['draft'] = draft
    elif e['draft'] == 0:
        e['draft'] = 1
    e.pop('pending', None)
    e.update(review='agreed', agreed_rev=item_rev(G[cid]), agreed_by=by, agreed_date=WHEN, objections=[])
    e.setdefault('exchanges', []).append({'exchange': exchange, 'date': WHEN, 'draft': e['draft'],
                                          'reviewer': reviewer, 'developer': developer, 'record': record})


SIGNED = sorted((c for c, e in R.items() if e.get('pending')), key=lambda c: int(c.split('.')[1]))
assert len(SIGNED) == 17, SIGNED
for cid in SIGNED:
    agree(cid, "the owner's choice",
          "the owner's decision on the fields the second vote left to a person (D137): draft 5's recommendation "
          'adopted', SIGNOFF)
for cid in STEPS:
    agree(cid, "the owner's choice", "exchange 3's recommended reading: the step the claim implies, supplied "
                                     "('implicit:')", X3, draft=4)
UNDRAFTED = sorted((c for c, e in R.items() if e['review'] == 'not drafted'), key=lambda c: int(c.split('.')[1]))
assert len(UNDRAFTED) == 13, UNDRAFTED
for cid in UNDRAFTED:
    agree(cid, 'the reviewer and the developer', 'agreed', VOTE,
          reviewer='agreed: every field accepted, no objection (the second vote, D137; D086 §4: "An item the '
                   'reviewer agrees on is agreed")', exchange=1, draft=1)
left = [c for c, e in R.items() if e['review'] != 'agreed' or e['agreed_rev'] != item_rev(G[c])]
if left:
    raise SystemExit(f'not agreed at their revision: {left}')

with open(GOLD, 'w', encoding='utf-8') as fh:
    fh.write(json.dumps(gold, indent=1, ensure_ascii=False))
with open(ROUNDS, 'w', encoding='utf-8') as fh:
    fh.write(json.dumps(rounds, indent=1, ensure_ascii=False) + '\n')
for path in (LEXICON, COPY + 'lexicon.json'):
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(LEX, indent=1, ensure_ascii=False))
print(f'draft 6 written; {len(SIGNED)} claims agreed by the owner\'s sign-off, {len(STEPS)} by the owner\'s choice on '
      f'exchange 3, {len(UNDRAFTED)} by the reviewer and the developer; checking the gold (validate.py --repin)')
run = subprocess.run([sys.executable, '-I', DOC + 'validate.py', '--repin'], capture_output=True, text=True)
print(run.stdout.strip()[-1200:])
if run.returncode != 0:
    print(run.stderr.strip()[-3000:])
    raise SystemExit('validate.py refuses the recoded gold')
run = subprocess.run([sys.executable, '-I', DOC + 'validate.py'], capture_output=True, text=True)
if run.returncode != 0:
    print(run.stdout.strip()[-3000:], run.stderr.strip()[-3000:])
    raise SystemExit('validate.py refuses the repinned gold')
shutil.copyfile(GOLD, COPY + 'gold.json')
print('copied to', COPY)
