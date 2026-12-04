"""Recode the batch-2 gold to its draft 5 (the five audits of the gold's second vote, D137).

    python3 -I recode_draft5.py

A one-off migration, kept as the record of what changed and why. The second vote (D137) sent 30 fields on 17 claims
to a person; five models audited them for the owner (wag-workspace verify/votes-2026-12-04/audits/, assessed in
AUDITS.md there). Draft 5 takes the developer's recommendation on each field, made on the guidelines, the decisions
and the blind first passes, which the owner decides (D137); every claim with a field left to a person waits for
that decision (d086-rounds.json, `pending`), so none is verified before it.
- 13292.104: a proposal of another course that states no comparison (§2 item 4, §3, OC6, D006, D089; all five
  audits): its positive-consequences instance 13292.104#2 becomes primary, the better_means instance 13292.104#1 is
  retired, and the claim is an action_amendment (move alternative_means) at 13292.1#2's conclusion.
- 13292.208: it grants that a change of method changes the magnitude of the problem and denies that regulation would
  resolve it (all five audits): its target is 13292.104#2's brings_about(regulate_animal_farming_industry,
  meat_problems_resolved), which 33.1 CQ1 asks about, so a cq_answer to CQ:likelihood, against (§5 item 3).
- 13292.190: polarity against, the stance the discussion gives an amendment that narrows the thesis's action
  ("rather than all sources"), as every other amendment of the gold has it (OC6).
- 13292.127: the weighing at 13292.115#1's exception is an accepted reading (D115; OC7: a class comparison weighs
  against every argument of the class).
- 13292.29: the primary is the step from the claim's rule to the verdict against the tax (§5 item 5, M8: a
  rebuttal's primary concludes against its target), other, reconstructed; the rule instance is secondary.
- 13292.3: X is the outcome 13292.115 claims for the tax, so its primary concludes the premise it backs (§5 item 5).
- 13292.192: the offset premise its note names is listed, supplied (§2 item 3: "No premise may go unlisted because it
  is implicit").
- 13292.233: its primary's conclusion says what ¬may_bring_about means here, that the chance is not real (OC9, OC15),
  not that it is impossible; its note and a challenge note no longer narrow the finding to high intakes.
The lexicon gains the two atoms these premises need (both copies; validate.py --repin pins them).

It refuses to run on a gold or lexicon other than the ones it was written for (their SHA-256), writes gold.json,
d086-rounds.json and lexicon.json (both copies), checks the gold with validate.py, and copies it to the annotation
engine's copy.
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
COPY = REPO + 'wag/data/annotation/kialo-13292-batch2/'
GOLD = DOC + 'gold.json'
ROUNDS = DOC + 'd086-rounds.json'
LEXICON = DOC + 'lexicon.json'
BEFORE = '7bbede653edf8ddd715e276299480c81caebfb10a20be5aa5242082a60c1da85'   # the gold after recode_draft4.py
LEX_BEFORE = '6fb4f03112e9553b9bf60b169fd98e30b178ad2b7008956435611da455c6ee7c'
WHEN = '2026-12-04'
BY = 'draft 5 (the five audits of the second vote, D137; recode_draft5.py)'
RECORD = 'wag-workspace verify/votes-2026-12-04/AUDITS.md; audits/TALLY.json'
AUDITS = 'the five audits of the second vote (gpt-5.6-sol, gpt-6, gpt-6.2, qwen4-max, meta-muse)'

for path, want in ((GOLD, BEFORE), (LEXICON, LEX_BEFORE), (COPY + 'lexicon.json', LEX_BEFORE)):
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
LANG = yaml.safe_load(open(REPO + 'docs/scheme-registry/walton-clean/walton.yml', encoding='utf-8'))['language']

NEW_ATOMS = {
    'cropland_clearing_offsets_spared_pasture': 'the forest cleared for the added crops matches or exceeds the forest '
                                                'that less demand for meat spares',
    'tax_meat_involves_state_in_meat_eating': "a tax on meat is the state's involvement in individuals' meat eating",
}
for a, text in NEW_ATOMS.items():
    if a in LEX:
        raise SystemExit(f'the lexicon already has {a}')
    LEX[a] = text


def english(f):
    """walton.yml's English for a formula that is one predicate over lexicon atoms, filled as validate.py's R21
    reads it (%s the next argument, %[n]s the n-th)."""
    m = re.fullmatch(r'([a-z_][a-z0-9_]*)\(([^()]*)\)', f)
    atoms = m.group(2).split(',')
    args = ["'" + LEX[a] + "'" for a in atoms]
    nxt = [0]

    def fill(mt):
        i = int(mt.group(1)) - 1 if mt.group(1) else nxt[0]
        nxt[0] = i + 1
        return args[i]
    return re.sub(r'%(?:\[(\d+)\])?s', fill, LANG[f'{m.group(1)}/{len(atoms)}'])


def instance(cid, iid):
    return next(i for i in G[cid]['instances'] if i['id'] == iid)


def recoded(cid, fields, what):
    G[cid].setdefault('adjudication', {}).setdefault('recoded', []).append(
        {'date': WHEN, 'by': BY, 'fields': fields, 'what': what})


def replace_note(cid, old, new):
    n = G[cid]['notes']['text']
    if n.count(old) != 1:
        raise SystemExit(f'{cid}: its note does not hold the sentence this recode replaces')
    G[cid]['notes']['text'] = n.replace(old, new)


def to_owner(cid, reviewer, developer):
    """The claim changed in draft 5: its agreement, if any, lapses, and it is with the owner."""
    e = R[cid]
    e['draft'] += 1
    e.update(review='to the owner', agreed_rev=None, agreed_by=None, agreed_date=None, objections=[])
    e.setdefault('exchanges', []).append({'exchange': len(e.get('exchanges') or []) + 1, 'date': WHEN,
                                          'draft': e['draft'], 'reviewer': reviewer, 'developer': developer,
                                          'record': RECORD})


# ---- 13292.104: another course, not said to do better (§2 item 4, §3, OC6; D006, D089) ----
c = '13292.104'
assert R[c]['review'] == 'agreed' and [i['id'] for i in G[c]['instances']] == ['13292.104#1', '13292.104#2', '13292.104#3']
old, pc = instance(c, '13292.104#1'), instance(c, '13292.104#2')
assert old['scheme']['walton_id'] == 'better_means' and old['primary'] and pc['scheme']['walton_id'] == 'positive_consequences'
G[c]['instances'].remove(old)
G[c]['retired'] = ['13292.104#1']
pc['primary'] = True
pc['scheme']['confidence'] = 0.65
pc['scheme']['alternatives'] = [
    {'walton_id': 'better_means',
     'why_not': "it states no comparison (more surely, sooner or at lower cost), which better_means needs (D089): 'the "
                "appropriate solution ... rather than penalize those who wish to consume meat' ranks the courses by "
                "fairness to consumers, which ranks values, not means (§3; OC5); a course put forward for the same goal "
                "is a proposal of another course (D006, OC6), as 13292.147 and 13292.123 are coded (13292.104#1, the "
                "primary until draft 5, retired)"}] + pc['scheme']['alternatives']
ch = [x for x in G[c]['challenges'] if x['instance'] != '13292.104#1']
cq1 = next(x for x in ch if x['instance'] == '13292.104#2' and x['cq'] == '33.1 CQ1')
cq1['note'] = ('answered by 13292.208 (non-cultured meat production is itself the problem, and a change of method '
               'changes only its magnitude); can regulation remove harms that scale with consumption?')
G[c]['challenges'] = ch
G[c]['role'] = {'kind': 'action_amendment', 'confidence': 0.65, 'cq': None, 'polarity': 'against',
                'move': 'alternative_means'}
G[c]['target']['actual'] = {'claim': '13292.1', 'instance': '13292.1#2', 'part': 'conclusion',
                            'formula': 'should_be_performed(tax_meat)'}
G[c]['notes']['text'] = (
    "Proposes another action, regulating the animal farming industry, for the goal the thesis's environmental argument "
    "pursues: the problem is the industry, not meat, so act on the industry 'rather than penalize those who wish to "
    "consume meat'. It does not say that regulation reaches the goal more surely, sooner or at lower cost: 'the "
    "appropriate solution ... rather than penalize' ranks the two courses by fairness to consumers, which ranks values, "
    "not means (§3; D089, OC5). So it is a proposal of another course (action_amendment, move alternative_means) at the "
    "conclusion of the argument it replies to, the discussion's environmental argument (13292.1#2; D096, D111), "
    "should_be_performed(tax_meat), polarity against as the discussion places it (D006, OC6), as 13292.147 and "
    "13292.123 are coded; re-parented from 13292.13. Its primary instance is positive consequences for the other course "
    "(13292.104#2: regulating the industry resolves the problems 13292.13 names, a proposal with a purpose, §5 item 4; "
    "its link explicit, 'the appropriate solution', its evaluation supplied), which the replay plays; 'rather than' "
    "ties it to the thesis in a second (13292.104#3, an argument from alternatives). Its own goal is the broader "
    "'problems' of 13292.13, not only environmental harm. It also supports 13292.13 by implying that taxing consumers "
    "misses the source of the problems; 13292.208 replies that meat production is itself the problem. Draft 5 "
    "(2026-12-04) takes the reading all five audits of the gold's second vote chose, with three voters' reservations "
    "and most blind first passes: until then the primary was better_means (13292.104#1, retired), a cq_answer to "
    "CQ:other_means at 13292.1#2's exception, whose comparison the claim does not state and the gold supplied. "
    "13292.1#2's CQ:other_means has no answer in the batch.")
to_owner(c, f'{AUDITS}: all five change scheme, role, cq and target to the proposal of another course; four of them '
            "target 13292.1#2's conclusion",
         "accepted: positive_consequences (13292.104#2 primary, 13292.104#1 retired), action_amendment (move "
         "alternative_means) at 13292.1#2's conclusion (D006, D089, OC6); to the owner (D137)")
recoded(c, ['instances', 'retired', 'challenges', 'role', 'target', 'notes'],
        'a proposal of another course, not said to do better: 13292.104#2 (positive_consequences) primary, 13292.104#1 '
        "(better_means) retired, action_amendment (move alternative_means) at 13292.1#2's conclusion (D006, D089, OC6)")

# ---- 13292.208: it denies that regulation would resolve the problems, not that it would reduce them ----
c = '13292.208'
assert R[c]['review'] == 'not drafted' and G[c]['target']['actual']['instance'] == '13292.104#1'
G[c]['target']['actual'] = {'claim': '13292.104', 'instance': '13292.104#2', 'part': 'premise',
                            'formula': 'brings_about(regulate_animal_farming_industry,meat_problems_resolved)'}
G[c]['role'] = {'kind': 'cq_answer', 'confidence': 0.6, 'cq': 'CQ:likelihood', 'polarity': 'against'}
G[c]['notes']['text'] = (
    "Denies that regulating the industry would resolve the problems, as 13292.104 says it would: non-cultured meat "
    "production is itself the problem at the current population size, and even leaving animal welfare aside a change "
    "of production method changes only the magnitude of the problem, slightly to moderately. It grants that the harm "
    "can be made smaller and denies that it can be resolved, so it answers the link of 13292.104's argument for "
    "regulation (13292.104#2, positive consequences), brings_about(regulate_animal_farming_industry,"
    "meat_problems_resolved), which 33.1 CQ1 asks about (the game's CQ:likelihood): a cq_answer, against (§5 item 3; a "
    "denial of a link answers its likelihood question, §2 item 4, OC6). Its first sentence also contradicts 13292.104's "
    "diagnosis ('meat is not inherently problematic'), which no instance of 13292.104 has as a premise: that reading "
    "is the alternative (D135). 'Non-cultured' exempts cultured meat. Draft 5 (2026-12-04) takes the target all five "
    "audits of the gold's second vote chose, after two rejects and a reservation: until then it targeted 13292.104#1's "
    "brings_about(regulate_animal_farming_industry,environmental_harm_from_meat_reduced), a reduction of the harm the "
    "claim grants (premise_attack); that instance is retired.")
to_owner(c, f'{AUDITS}: all five change the target to 13292.104#2\'s brings_about(regulate_animal_farming_industry,'
            'meat_problems_resolved); two name the role and question that follow (cq_answer, CQ:likelihood)',
         'accepted, with the role and question §5 item 3 then requires; to the owner (D137)')
recoded(c, ['role', 'target', 'notes'],
        "target 13292.104#2's brings_about(regulate_animal_farming_industry,meat_problems_resolved), a cq_answer to "
        'CQ:likelihood, against (§5 item 3)')

# ---- 13292.190: the stance the discussion gives an amendment that narrows the thesis's action ----
c = '13292.190'
assert R[c]['review'] == 'not drafted' and G[c]['role']['polarity'] == 'for'
G[c]['role']['polarity'] = 'against'
replace_note(c, 'Polarity for: a beef-only tax is still a tax on meat.',
             "Polarity against (draft 5): the claim would tax 'merely the largest culprits rather than all sources', "
             "and the lexicon gives its action as a tax on 'only the highest-emitting meats, such as beef, rather than "
             "all meat'; it argues against the thesis's tax as it reads it, and for a narrower one. That is the stance "
             "the discussion gives it (a Kialo con), as every other amendment of the gold has it (OC6): 13292.46, which "
             "grades the tax without narrowing it, is for. Until draft 5 it was for, on the reading that a beef-only tax "
             "is still a tax on meat; 7 of the 8 blind first passes of the gold's second vote, and three of its five "
             "audits, read it against.")
to_owner(c, f'{AUDITS}: three change the polarity to against, two keep for',
         'accepted: against, the stance the discussion gives it (OC6), with 7 of 8 blind first passes; to the owner (D137)')
recoded(c, ['role', 'notes'], "polarity against: the amendment narrows the thesis's action ('rather than all sources')")

# ---- 13292.127: the weighing also stands against 13292.115#1 (OC7; D115) ----
c = '13292.127'
assert R[c]['review'] == 'agreed' and 'accepted' not in G[c]['target']
G[c]['target']['accepted'] = [{
    'claim': '13292.115', 'instance': '13292.115#1', 'part': 'exception',
    'formula': 'bad_outweighs(tax_meat,reduced_unhealthy_meat_consumption)', 'cq': 'CQ:bad_outweighs',
    'why': "the claim ranks starvation above 'any consequence of high meat consumption', so it weighs against every "
           'consequence argument of that class (OC7), and the health argument for the tax is one of them; the gold '
           'records one target, the earliest of the class, as OC7 says it must until its format takes more (D115)'}]
G[c]['notes']['text'] += (
    " Since draft 5 (2026-12-04) the gold also accepts the weighing at 13292.115#1's exception, "
    "bad_outweighs(tax_meat,reduced_unhealthy_meat_consumption), CQ:bad_outweighs (target.accepted, D115): the claim "
    "weighs against every argument of the class (OC7), the health argument among them; blind first passes of three of "
    "the second vote's five providers chose it, and two of its five audits proposed it.")
to_owner(c, f'{AUDITS}: all five keep the target; two record 13292.115#1\'s exception as also right (D115)',
         'accepted: an accepted reading at 13292.115#1\'s exception (D115, OC7); to the owner (D137)')
recoded(c, ['target'], "an accepted reading at 13292.115#1's exception, CQ:bad_outweighs (D115; OC7)")

# ---- 13292.29: a rebuttal's primary concludes against its target (§5 item 5, M8) ----
c = '13292.29'
assert R[c]['review'] == 'agreed' and [i['id'] for i in G[c]['instances']] == ['13292.29#1']
rule = instance(c, '13292.29#1')
rule['primary'] = False
ej = 'evaluation_justified(individual_liberty_over_meat_eating,state_stays_out_of_meat_eating)'
assert rule['conclusion']['formula'] == ej
G[c]['instances'].append({
    'id': '13292.29#2', 'primary': True,
    'scheme': {'walton_id': 'other', 'compendium': None, 'wag_id': None, 'fit': 'reconstructed', 'confidence': 0.5,
               'alternatives': [{'walton_id': 'rule',
                                 'why_not': "kept as the secondary instance 13292.29#1, the claim's own argument "
                                            '(55.2): it concludes that the state should stay out of meat eating, a '
                                            'step short of the verdict against the tax that the rebuttal argues '
                                            '(§5 item 5, M8)'}],
               'description': "From a rule that the state stay out of individuals' meat eating to the verdict that "
                              'governments should not tax meat, a tax being such an involvement: the step that '
                              "rebuts 13292.115's conclusion. No walton.yml scheme concludes a verdict on an action "
                              'from evaluation_justified (M8: other, reconstructed).'},
    'bindings': {},
    'premises': [
        {'role': 'premise', 'formula': ej, 'en': english(ej), 'status': 'explicit',
         'note': '"the state should have nothing to do with it": the conclusion of the claim\'s rule (13292.29#1)'},
        {'role': 'premise', 'formula': 'tax_meat_involves_state_in_meat_eating',
         'en': NEW_ATOMS['tax_meat_involves_state_in_meat_eating'][0].upper()
               + NEW_ATOMS['tax_meat_involves_state_in_meat_eating'][1:] + '.',
         'status': 'supplied', 'note': 'needed for the conclusion: that a tax on meat is the state having to do with '
                                       'individuals\' meat eating, which the claim rules out; not stated'}],
    'conclusion': {'formula': '¬should_be_performed(tax_meat)',
                   'en': "'governments put a tax on meat' should not be done."}})
replace_note(c, "the step 'the state stays out' -> 'no meat tax' is left implicit.",
             "the step 'the state stays out' -> 'no meat tax', which the claim leaves implicit, is its primary instance "
             'since draft 5 (13292.29#2, other, reconstructed: §5 item 5 and M8, a rebuttal\'s primary concludes '
             'against its target), with the rule as a secondary instance (13292.29#1, explicit).')
to_owner(c, f'{AUDITS}: three keep fit explicit (the rule instance states its premises and conclusion), two change it '
            "to reconstructed (the bridge to the tax's verdict is not stated)",
         'accepted in part (M8): the rule instance is explicit and stays, secondary; the primary is the step to '
         "¬should_be_performed(tax_meat), other, reconstructed; to the owner (D137, and M8's scope)")
recoded(c, ['instances', 'notes'],
        'M8: a primary that concludes against the target (other, reconstructed); the rule instance secondary')

# ---- 13292.3: its primary concludes the premise it backs (§5 item 5) ----
c = '13292.3'
assert R[c]['review'] == 'not drafted'
eam = instance(c, '13292.3#1')
assert eam['bindings']['X'] == 'reduced_meat_consumption' and eam['conclusion']['formula'] == 'good(reduced_meat_consumption)'
eam['bindings']['X'] = 'reduced_unhealthy_meat_consumption'
for p in eam['premises']:
    p['formula'] = p['formula'].replace('(reduced_meat_consumption,', '(reduced_unhealthy_meat_consumption,')
    p['en'] = english(p['formula'])
    if p['formula'].startswith('means_to_end('):
        p.update(status='inferred', cite='13292.8',
                 note="'Curbing meat consumption would reduce health care costs', read with its Kialo parent 13292.8 "
                      '(more meat is eaten than the dietary guidelines advise): curbing the unhealthy excess')
eam['conclusion'] = {'formula': 'good(reduced_unhealthy_meat_consumption)',
                     'en': english('good(reduced_unhealthy_meat_consumption)')}
for x in G[c]['challenges']:
    if x.get('formula'):
        x['formula'] = x['formula'].replace('(reduced_meat_consumption,', '(reduced_unhealthy_meat_consumption,')
replace_note(c, "'Curbing meat consumption' is the shared atom reduced_meat_consumption (R5).",
             "'Curbing meat consumption', read with its Kialo parent 13292.8 (more meat is eaten than the dietary "
             'guidelines advise), is curbing the unhealthy excess, the outcome 13292.115 claims for the tax: X is '
             'reduced_unhealthy_meat_consumption, so the instance concludes the premise it backs (§5 item 5; a claim '
             'is coded by what it argues read with its parent, D117). Until draft 5 X was reduced_meat_consumption, '
             'and the instance concluded good(reduced_meat_consumption), an atom short of its target (two audits of '
             "the gold's second vote found it).")
to_owner(c, f'{AUDITS}: all five keep scheme, role and target; two find that the primary concludes '
            'good(reduced_meat_consumption), not its target good(reduced_unhealthy_meat_consumption)',
         "accepted: X is the outcome 13292.115 claims, read with 13292.8 (inferred); to the owner (D137)")
recoded(c, ['instances', 'challenges', 'notes'], 'X is reduced_unhealthy_meat_consumption: the primary concludes its target')

# ---- 13292.192: the premise the attack needs is listed (§2 item 3) ----
c = '13292.192'
assert R[c]['review'] == 'to the owner'
step = instance(c, '13292.192#3')
assert step['primary'] and len(step['premises']) == 2
step['premises'].append({
    'role': 'premise', 'formula': 'cropland_clearing_offsets_spared_pasture',
    'en': NEW_ATOMS['cropland_clearing_offsets_spared_pasture'][0].upper()
          + NEW_ATOMS['cropland_clearing_offsets_spared_pasture'][1:] + '.',
    'status': 'supplied', 'note': 'needed for the conclusion, not stated: that some forest is cleared for crops does not '
                                  'by itself contradict that deforestation slows; 13292.200 replies at this premise'})
replace_note(c, 'the attack needs a further premise the claim does not state, that the land cleared for crops would '
                'match or exceed the pasture spared.',
             'the attack needs a further premise the claim does not state, that the land cleared for crops would match '
             'or exceed the pasture spared, which 13292.192#3 lists as supplied since draft 5 (§2 item 3).')
to_owner(c, f'{AUDITS}: all five keep role, question and target; three find that the primary concludes more than its '
            'two stated links give',
         'accepted: the offset premise the note named is listed, supplied (§2 item 3); still to the owner')
recoded(c, ['instances', 'notes'], 'the offset premise the attack needs, supplied (§2 item 3)')

# ---- 13292.233: what its primary concludes, in words (OC9, OC15) ----
c = '13292.233'
assert R[c]['review'] == 'to the owner'
step = instance(c, '13292.233#2')
assert step['primary'] and step['conclusion']['formula'] == '¬may_bring_about(tax_meat,unhealthy_meat_underconsumption)'
step['conclusion']['en'] = (f"There is no real chance that the action '{LEX['tax_meat']}' brings about "
                            f"'{LEX['unhealthy_meat_underconsumption']}'.")
replace_note(c, "Its qualifier ('especially when high intakes ... are reduced') leaves open people who already eat "
                "little meat, which is 13292.121's worry.",
             "The finding is reported of meat reduction and vegetarianism generally; 'especially when high intakes ... "
             "are reduced' says where the gain is clearest, and whether it holds for people who already eat little "
             "meat, 13292.121's worry, is a question for the studies (the expert-opinion instance's), not a limit the "
             'claim states. The primary concludes ¬may_bring_about: that there is no real chance of the harm, the '
             'denial OC15 reads at a modal premise (OC9: only a denial that the chance is real answers it), not that '
             "the harm is impossible (draft 5's wording; three audits of the second vote read the earlier 'could not' "
             'as impossibility).')
opinion = next(x for x in G[c]['challenges'] if x.get('cq') == '2 CQ3')
assert opinion['note'].startswith('the studies concern reducing high intakes')
opinion['note'] = ("the claim reports meat reduction and vegetarianism generally, the gain clearest at high intakes; "
                   "whether it holds for people who already eat little meat (13292.121's worry) is what to ask")
to_owner(c, f'{AUDITS}: four change the scheme to expert_opinion and the question to CQ:modal_evidence, one keeps '
            'both: the primary\'s conclusion is stronger than the studies show',
         'not accepted: §5 item 5 makes the step that reaches the target primary, and OC15 pairs "the possibility '
         'is not real" with CQ1 (CQ:modal_likelihood); the conclusion\'s words now say "no real chance", as OC9 and '
         'OC15 read it; still to the owner')
recoded(c, ['instances', 'challenges', 'notes'],
        "its primary's conclusion in words (no real chance, OC9, OC15); the finding not narrowed to high intakes")

# ---- Every claim with a field left to a person waits for the owner's decision (D137) ----
PENDING = {
    '13292.13': 'target (draft 5: keep)',
    '13292.127': 'target (draft 5: keep, with an accepted reading at 13292.115#1)',
    '13292.14': 'scheme (draft 5: keep other)',
    '13292.174': 'target (draft 5: keep)',
    '13292.104': 'scheme, role, cq and target (draft 5: changed to a proposal of another course)',
    '13292.2': 'scheme (draft 5: keep verbal_classification)',
    '13292.4': 'scheme (draft 5: keep verbal_classification)',
    '13292.46': 'scheme and fit (draft 5: keep rule, explicit; frozen)',
    '13292.192': 'role, cq and target (draft 5: keep; the offset premise listed)',
    '13292.3': 'scheme, role and target (draft 5: keep; X rebound)',
    '13292.30': 'scheme (draft 5: keep practical_analogy_positive)',
    '13292.141': "scheme and cq (draft 5: keep; and M8's scope)",
    '13292.190': 'scheme and polarity (draft 5: keep positive_consequences; polarity against)',
    '13292.208': 'target, and the role and cq that follow (draft 5: changed)',
    '13292.233': 'scheme, role, cq and target (draft 5: keep)',
    '13292.29': "fit, and the scheme that follows (draft 5: changed by M8; and M8's scope)",
    '13292.123': 'scheme (draft 5: keep positive_consequences)',
}
for cid, what in PENDING.items():
    R[cid]['pending'] = [f"D137: the owner's decision on the field(s) the second vote left to a person: {what}"]

# ---- the history, and the files ----
gold['history'].append({
    'date': WHEN, 'by': BY,
    'what': ('Draft 5, on the five audits of the second vote (D137; the owner decides each field it left to a person, '
             'pending in d086-rounds.json). 13292.104: a proposal of another course (13292.104#2 primary, #1 retired, '
             "action_amendment at 13292.1#2's conclusion). 13292.208: a cq_answer to CQ:likelihood at 13292.104#2's "
             'link. 13292.190: polarity against. 13292.127: an accepted reading at 13292.115#1 (D115). M8 for 13292.29 '
             '(a rebuttal). 13292.3: X rebound so its primary concludes its target. 13292.192: the offset premise '
             "listed. 13292.233: its conclusion in words. The lexicon gains cropland_clearing_offsets_spared_pasture and "
             'tax_meat_involves_state_in_meat_eating.')})
with open(GOLD, 'w', encoding='utf-8') as fh:
    fh.write(json.dumps(gold, indent=1, ensure_ascii=False))
with open(ROUNDS, 'w', encoding='utf-8') as fh:
    fh.write(json.dumps(rounds, indent=1, ensure_ascii=False) + '\n')
for path in (LEXICON, COPY + 'lexicon.json'):
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(LEX, indent=1, ensure_ascii=False))
print('draft 5 written (gold.json, d086-rounds.json, lexicon.json and its copy); checking the gold (validate.py --repin)')
run = subprocess.run([sys.executable, '-I', DOC + 'validate.py', '--repin'], capture_output=True, text=True)
print(run.stdout.strip()[-2500:])
if run.returncode != 0:
    print(run.stderr.strip()[-3000:])
    raise SystemExit('validate.py refuses the recoded gold')
run = subprocess.run([sys.executable, '-I', DOC + 'validate.py'], capture_output=True, text=True)
if run.returncode != 0:
    print(run.stdout.strip()[-3000:], run.stderr.strip()[-3000:])
    raise SystemExit('validate.py refuses the repinned gold')
shutil.copyfile(GOLD, COPY + 'gold.json')
print('copied to', COPY)
