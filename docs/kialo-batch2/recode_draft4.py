"""Recode the batch-2 gold to its draft 4 (decision M8; GOLD-REVIEW.md; the reviews of the gold's first vote, D137).

    python3 -I recode_draft4.py

A one-off migration, kept as the record of what changed and why. The changes are the ones the runs' second readings
(wag-workspace verify/change1-run-2026-12-03/GOLD-REVIEW.md), both voters of the gold's first vote and the three
reviews of that vote (verify/votes-2026-12-04/reviews/ASSESSMENT.md) agree on, on claims whose review state lets them
change now:
- 13292.121: role side_effect, a retired kind, becomes rebuttal with role.move side_effect (guidelines §5 item 3),
  as 13292.174 and 13292.5 are coded.
- 13292.123: a proposal of another course that states no comparison (D006, OC6): its primary 13292.123#1 becomes
  positive_consequences for that course, an action_amendment (move alternative_means) at 13292.118#1's conclusion,
  as 13292.147 is coded (the reading of the review loop's exchange 3; to the owner, draft 4).
- 13292.190: practical_reasoning2 whose resulting state restates the action (§5 item 4) becomes positive_consequences.
- 13292.45: OC6 codes the claim for the amended action: a primary 13292.45#2, positive_consequences for the tax with
  import safeguards (as 13292.194); the necessary-condition instance stays as a secondary.
- M8 (§5 item 5: the primary instance is the one whose conclusion reaches the target): 13292.14, 13292.192 and
  13292.233 get a primary, other and reconstructed, that concludes the formula at their target; their own arguments
  stay as secondary instances (13292.192 and 13292.233 are with the owner: drafts 4 and 2).
Left for the review loop, since their agreed revisions would lapse: 13292.29 and 13292.141 (M8), 13292.46 and
13292.174 (frozen), and the notes of the agreed 13292.194, .202 and .204.

It refuses to run on a gold other than the one it was written for (its SHA-256), writes gold.json and d086-rounds.json,
checks the gold with validate.py, and copies it to the annotation engine's copy.
"""
import copy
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
BEFORE = '491f29dff5a4a806572e06c403c4b51e2ce036db56ef777510b2f7a003742940'   # the gold after recode_d014.py
WHEN = '2026-12-04'
BY = 'draft 4 (decision M8; GOLD-REVIEW.md; the reviews of the first vote, D137; recode_draft4.py)'
RECORD = ('wag-workspace verify/change1-run-2026-12-03/GOLD-REVIEW.md; verify/votes-2026-12-04/reviews/ASSESSMENT.md')

raw = open(GOLD, 'rb').read()
if hashlib.sha256(raw).hexdigest() != BEFORE:
    raise SystemExit(f'{GOLD} is not the gold this recode was written for (already recoded?)')
gold = json.loads(raw)
G = {it['kialo_claim_id']: it for it in gold['items']}
LEX = json.load(open(DOC + 'lexicon.json', encoding='utf-8'))
rounds = json.load(open(ROUNDS, encoding='utf-8'))
R = rounds['claims']


def sub(text, pairs):
    for a, b in pairs:
        text = text.replace(a, b)
    return text


def recoded(cid, fields, what):
    G[cid].setdefault('adjudication', {}).setdefault('recoded', []).append(
        {'date': WHEN, 'by': BY, 'fields': fields, 'what': what})


def replace_note(cid, old, new):
    n = G[cid]['notes']['text']
    if n.count(old) != 1:
        raise SystemExit(f'{cid}: its note does not hold the sentence this recode replaces')
    G[cid]['notes']['text'] = n.replace(old, new)


def instance(cid, iid):
    return next(i for i in G[cid]['instances'] if i['id'] == iid)


def positive_consequences(iid, a, g, brings, good, alternatives, confidence=0.6):
    """An instance of positive_consequences for action a and good outcome g, cloned from 13292.147#1 (its exceptions
    and their notes are the scheme's), with the two premises' status, cite and note as given; and its challenges."""
    t0 = instance('13292.147', '13292.147#1')
    pairs = [('ration_meat_via_carbon_budgets', a), (LEX['ration_meat_via_carbon_budgets'], LEX[a]),
             ('carbon_emissions_reduced', g), (LEX['carbon_emissions_reduced'], LEX[g]), ('13292.147#1', iid)]
    t = json.loads(sub(json.dumps(t0, ensure_ascii=False), pairs))
    t['primary'] = True
    t['scheme']['confidence'] = confidence
    t['scheme']['alternatives'] = alternatives
    for p, how in zip(t['premises'][:2], (brings, good)):
        for k in ('status', 'cite', 'note'):
            p.pop(k, None)
        p.update(how)
    ch = [json.loads(sub(json.dumps(c, ensure_ascii=False), pairs))
          for c in G['13292.147']['challenges'] if c.get('instance') == '13292.147#1']
    for c in ch:
        if c['formula'].startswith('brings_about('):
            c['note'] = 'stated or inferred, not shown'
    return t, ch


def other(iid, premises, conclusion, description, alternatives, confidence):
    return {'id': iid, 'primary': True,
            'scheme': {'walton_id': 'other', 'compendium': None, 'wag_id': None, 'fit': 'reconstructed',
                       'confidence': confidence, 'alternatives': alternatives, 'description': description},
            'bindings': {}, 'premises': premises, 'conclusion': conclusion}


def demote(cid, iid):
    instance(cid, iid)['primary'] = False


def exchange(cid, draft, reviewer, developer):
    e = R[cid]
    e['draft'] = draft
    e.setdefault('exchanges', []).append({'exchange': len(e['exchanges']) + 1, 'date': WHEN, 'draft': draft,
                                          'reviewer': reviewer, 'developer': developer, 'record': RECORD})


en = lambda a: f"'{LEX[a]}'"

# ---- 13292.121: rebuttal, move side_effect ----
c = '13292.121'
assert G[c]['role']['kind'] == 'side_effect' and R[c]['review'] == 'not drafted'
G[c]['role']['kind'] = 'rebuttal'
G[c]['role']['move'] = 'side_effect'
replace_note(c, "It targets 115's conclusion; the game's CQ:side_effect for AS:consequences sits at the conclusion, which "
                "R2 (premises and exceptions) does not cover, so the agreed side_effect role is kept.",
             "It targets 115's conclusion: a further consequence that ranks nothing, argued against that conclusion, is a "
             "rebuttal, with role.move side_effect (§5 item 3), as 13292.174 and 13292.5 are coded (draft 4; before it, "
             "the retired kind side_effect).")
recoded(c, ['role'], 'role side_effect, a retired kind, is a rebuttal with role.move side_effect (§5 item 3)')

# ---- 13292.123: another course, not said to do better (D006, OC6) ----
c = '13292.123'
assert R[c]['review'] == 'to the owner' and R[c]['draft'] == 3
old = instance(c, '13292.123#1')
assert old['scheme']['walton_id'] == 'better_means' and old['primary']
new, ch = positive_consequences(
    '13292.123#1', 'abolish_meat_subsidies', 'meat_price_reflects_real_costs',
    {'status': 'inferred', 'cite': '13292.11',
     'note': '"distortions caused by subsidies should be removed by abolishing those subsidies": the distortion is the '
             'price below the real costs that 13292.11 names'},
    {'status': 'inferred', 'cite': '13292.118', 'note': "13292.118's goal, which the claim answers through 13292.11"},
    [{'walton_id': 'better_means',
      'why_not': "'instead' offers another course and states no comparison (more surely, sooner or at lower cost), which "
                 "better_means needs: a course put forward for the same goal is a proposal of another course (D006, "
                 "OC6), as 13292.147 is coded (the primary until draft 4)"},
     {'walton_id': 'practical_reasoning2',
      'why_not': "kept as the secondary instance 13292.123#2, which carries the circumstances (13292.11's price below the "
                 "real costs); the claim's own point is another course and its purpose"}])
G[c]['instances'][G[c]['instances'].index(old)] = new
G[c]['challenges'] = [x for x in G[c].get('challenges') or [] if x.get('instance') != '13292.123#1'] + ch
G[c]['role'] = {'kind': 'action_amendment', 'confidence': 0.65, 'cq': None, 'polarity': 'against',
                'move': 'alternative_means'}
G[c]['target']['actual'] = {'claim': '13292.118', 'instance': '13292.118#1', 'part': 'conclusion',
                            'formula': 'should_be_performed(tax_meat)'}
G[c]['notes']['text'] = (
    "Accepts 13292.11's diagnosis (subsidies keep the price below the real costs) and proposes another course: "
    "abolish the subsidies (or exempt meat from them) instead of taxing. 'Instead' puts the other course forward "
    "without saying that it reaches the goal more surely, sooner or at lower cost, so it is a proposal of another "
    "course (action_amendment, move alternative_means) at the conclusion of 13292.118's argument, polarity against "
    "(D006, OC6), as 13292.147 is coded: its primary instance is positive_consequences for the other course. Draft 4 "
    "(2026-12-04) takes the reading of the review loop's exchange 3, which both voters of the gold's first vote, the "
    "runs' second readings and the reviews of the vote found; until then the primary was better_means, a cq_answer to "
    "CQ:other_means at 13292.118#1's exception, whose comparison the claim does not state. 13292.123#2 keeps the "
    "circumstances reading (practical reasoning) and 13292.123#3 the incoherence of taxing and subsidising one good.")
exchange(c, 4, 'objection: both voters of the first vote, the runs and the reviews of the vote find the claim states no '
               'comparison', 'accepted: the other reading of exchange 3 (action_amendment, alternative_means, at '
               "13292.118#1's conclusion); still to the owner")
recoded(c, ['instances', 'challenges', 'role', 'target', 'notes'],
        'a proposal of another course, not said to do better: positive_consequences, action_amendment (move '
        "alternative_means) at 13292.118#1's conclusion (D006, OC6)")

# ---- 13292.190: a proposal with a purpose (§5 item 4) ----
c = '13292.190'
assert R[c]['review'] == 'not drafted'
old = instance(c, '13292.190#1')
assert old['scheme']['walton_id'] == 'practical_reasoning2'
rule_alt = [a for a in old['scheme']['alternatives'] if a['walton_id'] == 'rule']
new, ch = positive_consequences(
    '13292.190#1', 'tax_only_highest_emitting_meats', 'meat_ghg_emissions_reduced',
    {'status': 'explicit', 'note': '"merely tax the largest culprits": the largest sources of the emissions, beef above all'},
    {'status': 'inferred', 'cite': '13292.2', 'note': 'the emissions 13292.2 names are the harm the tax is to reduce'},
    [{'walton_id': 'practical_reasoning2',
      'why_not': "its resulting state would restate the action (only the highest-emitting meats taxed), which §5 item 4 "
                 "bars: a proposal with a purpose is positive_consequences (the primary until draft 4)"},
     {'walton_id': 'bridge_from_possible_good',
      'why_not': "'it may be beneficial' hedges the evaluation; the causal fact the proposal rests on (most of the "
                 "emissions come from beef) is stated outright, and the mood follows the causal link (D008)"}] + rule_alt)
G[c]['instances'][G[c]['instances'].index(old)] = new
G[c]['challenges'] = [x for x in G[c].get('challenges') or [] if x.get('instance') != '13292.190#1'] + ch
replace_note(c, "Practical reasoning is kept, as both annotators coded it: the claim states the circumstances and the "
                "restricted action, and the goal is its parent's (R3, immediate context).",
             "A proposal with a purpose is positive_consequences (§5 item 4): practical reasoning would need a resulting "
             "state distinct from the action, and 'only the highest-emitting meats are taxed' restates it (draft 4; "
             "before it, practical_reasoning2). The hedge is on the evaluation, not on the causal link (D008).")
recoded(c, ['instances', 'challenges', 'notes'],
        'practical_reasoning2 whose resulting state restates the action (§5 item 4) is positive_consequences')

# ---- 13292.45: coded for the amended action (OC6) ----
c = '13292.45'
assert R[c]['review'] == 'not drafted' and [i['id'] for i in G[c]['instances']] == ['13292.45#1']
demote(c, '13292.45#1')
new, ch = positive_consequences(
    '13292.45#2', 'tax_meat_with_import_safeguards', 'domestic_producers_protected_from_imports',
    {'status': 'inferred', 'cite': '13292.12',
     'note': '"importation standards have to be maintained at a higher level": the safeguard against the cheaper imports '
             '13292.12 predicts'},
    {'status': 'inferred', 'cite': '13292.12', 'note': 'the harm 13292.12 predicts, averted'},
    [{'walton_id': 'practical_necessary_condition',
      'why_not': "kept as the secondary instance 13292.45#1: the claim names a necessary accompanying measure, and OC6 "
                 "codes the claim for the amended action, the tax with higher import standards, as 13292.194 is coded"}])
G[c]['instances'].append(new)
G[c]['challenges'] = (G[c].get('challenges') or []) + ch
replace_note(c, "How its action is coded is its round's: OC6 codes the claim for the amended action, the tax with higher "
                "import standards, where this coding concludes the added measure alone (the independent review of D098, "
                "W3; rule case OC6-f).",
             "OC6 codes the claim for the amended action: since draft 4 its primary instance 13292.45#2 is "
             "positive_consequences for the tax with higher import standards (tax_meat_with_import_safeguards, as "
             "13292.194), and the necessary-condition instance 13292.45#1, which concludes the added measure alone, is "
             "secondary (the independent review of D098, W3; rule case OC6-f).")
recoded(c, ['instances', 'challenges', 'notes'],
        'coded for the amended action (OC6): a primary positive_consequences for the tax with import safeguards')

# ---- M8: the primary reaches the target ----
c = '13292.14'
assert R[c]['review'] == 'not drafted' and G[c]['role']['kind'] == 'rebuttal'
demote(c, '13292.14#1')
G[c]['instances'].append(other(
    '13292.14#3',
    [{'role': 'premise', 'formula': 'causes(tax_meat,higher_meat_price)',
      'en': f"Event {en('tax_meat')} causes event {en('higher_meat_price')}.", 'status': 'explicit',
      'note': '"(due to their higher price)"'},
     {'role': 'premise', 'formula': 'causes(higher_meat_price,reduced_meat_consumption)',
      'en': f"Event {en('higher_meat_price')} causes event {en('reduced_meat_consumption')}.", 'status': 'explicit',
      'note': '"Tariffs decrease consumption of goods, which would help decrease consumption of meats"'}],
    {'formula': 'would_bring_about(tax_meat,meat_production_and_consumption_harm_environment,reduced_meat_consumption)',
     'en': f"Performing {en('tax_meat')} in {en('meat_production_and_consumption_harm_environment')} would bring about "
           f"{en('reduced_meat_consumption')}."},
    'A causal chain concluding a practical premise: the tax raises the price, and a higher price lowers consumption, so '
    'the tax would bring about less consumption, what 13292.13 denies. No walton.yml scheme concludes would_bring_about '
    'from causal links (M8: other, reconstructed).',
    [{'walton_id': 'cause_to_effect_modal',
      'why_not': 'kept as the secondary steps 13292.14#2 and 13292.14#1: each concludes that an event may occur, not that '
                 'the tax would bring about less consumption, which the reply to the denial argues (§5 item 5, M8)'},
     {'walton_id': 'analogy',
      'why_not': 'tariffs are named as the general case, but the claim argues from what taxes on goods do to prices and '
                 'consumption, not from a similar case\'s verdict'}], 0.55))
replace_note(c, "Hypothetical cause (needs a modal causal scheme, audit N8): kept under R4 because no better walton.yml "
                "scheme expresses the causal claim the reply turns on; fit reconstructed, confidence lowered.",
             "Since draft 4 (M8: the primary instance is the one whose conclusion reaches the target, §5 item 5): "
             "13292.14#3, other, concludes what the denial denies, that the tax would bring about less consumption, "
             "from the two causal links the claim states; the two cause_to_effect_modal steps stay as secondary "
             "instances (each cause only possible, §5 item 11).")
recoded(c, ['instances', 'notes'], 'M8: a primary that concludes what the denial denies (other, reconstructed)')

c = '13292.192'
assert R[c]['review'] == 'to the owner' and R[c]['draft'] == 3
demote(c, '13292.192#2')
G[c]['instances'].append(other(
    '13292.192#3',
    [{'role': 'premise', 'formula': 'causes(reduced_meat_consumption,crop_production_increased)',
      'en': f"Event {en('reduced_meat_consumption')} causes event {en('crop_production_increased')}.",
      'status': 'explicit', 'note': '"declining demand of meat would require increasing crop production"'},
     {'role': 'premise', 'formula': 'causes(crop_production_increased,deforestation_for_cropland)',
      'en': f"Event {en('crop_production_increased')} causes event {en('deforestation_for_cropland')}.",
      'status': 'explicit', 'note': '"Deforestation may still occur for crop production"'}],
    {'formula': '¬would_be_realized(deforestation_slowed,reduced_meat_consumption)',
     'en': f"{en('deforestation_slowed')} would not be realized in {en('reduced_meat_consumption')}."},
    'An offsetting chain against a goal link: less meat demand raises crop production, which may clear forests, so '
    'less meat demand would not by itself slow deforestation. No walton.yml scheme concludes the negation of '
    'would_be_realized from causal links (M8: other, reconstructed).',
    [{'walton_id': 'cause_to_effect_modal',
      'why_not': 'kept as the secondary steps 13292.192#1 and 13292.192#2: they conclude that more crops, and clearing '
                 'for crops, may occur, which does not by itself contradict the link 13292.6 states (§5 item 5, M8)'}],
    0.5))
G[c]['notes']['text'] += (' Since draft 4 (M8, §5 item 5), the primary 13292.192#3, other, concludes the negation of '
                          'the link it attacks from the two causal links the claim states; the modal steps stay as '
                          'secondary instances.')
exchange(c, 4, "objection: the runs' second readings find that the primary does not reach the target (§5 item 5)",
         'accepted (M8): a primary, other, concluding the negation of the target link; still to the owner')
recoded(c, ['instances', 'notes'], 'M8: a primary that concludes the negation of the target link (other, reconstructed)')

c = '13292.233'
assert R[c]['review'] == 'to the owner' and R[c]['draft'] == 1
demote(c, '13292.233#1')
G[c]['instances'].append(other(
    '13292.233#2',
    [{'role': 'premise', 'formula': 'brings_about(tax_meat,reduced_meat_consumption)',
      'en': f"The action {en('tax_meat')} brings about {en('reduced_meat_consumption')}.", 'status': 'supplied',
      'note': 'granted for the reply: the reduction 13292.121 says the tax could make unhealthy'},
     {'role': 'premise', 'formula': 'meat_reduction_improves_health',
      'en': 'Meat reduction and vegetarianism result in better health, lower mortality and longer lifespans, not in '
            'worse health.', 'status': 'explicit',
      'note': '"meat reduction and vegetarianism results not in a decrease of health, but in better health"'}],
    {'formula': '¬may_bring_about(tax_meat,unhealthy_meat_underconsumption)',
     'en': f"Doing {en('tax_meat')} could not bring about {en('unhealthy_meat_underconsumption')}."},
    'A denial of a possible harm from what its cause brings about: the reduction the tax brings is healthy, so the tax '
    'does not risk unhealthy underconsumption. No walton.yml scheme concludes the negation of may_bring_about from it '
    '(M8: other, reconstructed).',
    [{'walton_id': 'expert_opinion',
      'why_not': 'kept as the secondary instance 13292.233#1, which concludes on the studies\' authority that meat '
                 'reduction improves health; that alone does not deny the possibility 13292.121 cites (§5 item 5, M8)'}],
    0.55))
G[c]['notes']['text'] += (' Since draft 4 (M8, §5 item 5), the primary 13292.233#2, other, concludes the negation of the '
                          'modal premise it answers; the expert-opinion instance stays as a secondary one.')
exchange(c, 2, "objection: the runs' second readings find that the primary does not reach the target (§5 item 5)",
         'accepted (M8): a primary, other, concluding the negation of the modal premise; still to the owner')
recoded(c, ['instances', 'notes'], 'M8: a primary that concludes the negation of the modal premise (other, reconstructed)')

gold['history'].append({
    'date': WHEN, 'by': BY,
    'what': ('Draft 4. 13292.121: rebuttal, move side_effect. 13292.123: a proposal of another course '
             "(positive_consequences, action_amendment at 13292.118#1's conclusion). 13292.190: positive_consequences. "
             '13292.45: coded for the amended action. M8 for 13292.14, 13292.192 and 13292.233: a primary that reaches '
             'the target. Left to the review loop: 13292.29 and 13292.141 (agreed), 13292.46 and 13292.174 (frozen).')})
with open(GOLD, 'w', encoding='utf-8') as fh:
    fh.write(json.dumps(gold, indent=1, ensure_ascii=False))
with open(ROUNDS, 'w', encoding='utf-8') as fh:
    fh.write(json.dumps(rounds, indent=1, ensure_ascii=False) + '\n')
print('draft 4 written (gold.json, d086-rounds.json); checking the gold (validate.py)')
run = subprocess.run([sys.executable, '-I', DOC + 'validate.py'], capture_output=True, text=True)
print(run.stdout.strip()[-2500:])
if run.returncode != 0:
    raise SystemExit('validate.py refuses the recoded gold: fix it, then copy it to ' + COPY)
if os.path.isdir(COPY) and os.environ.get('NO_COPY') != '1':
    shutil.copyfile(GOLD, COPY + 'gold.json')
    print('copied to', COPY)
