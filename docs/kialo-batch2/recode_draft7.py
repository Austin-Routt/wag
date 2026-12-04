"""Recode the gold to its draft 7: the corrections of the independent check of 4 December 2026, made under the
owner's delegation of gold v1's verification (D086, amended).

    python3 -I recode_draft7.py --preview OUT.json     # writes the changes, field by field, and touches nothing
    python3 -I recode_draft7.py                         # writes the draft

A one-off migration, kept as the record of what changed and why.

The owner, on 4 December 2026: "However, I'm not sure if I should spend time on Gold v1's verification; isn't
already settled for now, as I give you authority to handle it given the research." The vote verified six fields of
every item (D137, audited by the owner); the review loop's other reviewer read 31 items whole. The other 19 items
no one but their drafter had read whole, so two models that did not draft them (Claude Sonnet and Claude Fable),
each alone with the guidelines, the catalogue, the case and the claims, checked every field the vote does not
cover (in the workspace, verify/goldcheck-2026-12-04: the brief, the inputs and both findings). What both or one
of them found and the developer confirmed against the claims, the guidelines and the discussion's graph:

- Supplied premises without the note the guidelines require ("When no such claim states it, it is supplied, and
  its note says why it is needed", §4): 13292.3, .45, .224, .235.
- Premises marked inferred whose cited claim does not state them: 13292.3's means_to_end (13292.8 states the
  excess, not the link), 13292.45's goal (13292.12 states an outcome, not a goal) and its amended tax's link
  (13292.12 says nothing of the amended tax). Each is supplied, its note beginning "implicit:" (the convention of
  OC13 and D138).
- 13292.190's link is marked explicit, but the claim names the narrower tax and its grounds, not the link: supplied,
  "implicit:", with the grounds in its note.
- 13292.235's good premise: inferred from 13292.121, the harm averted (OC13), as 13292.45's is from 13292.12.
- Challenge types the guidelines name otherwise (§2 item 7, §5 item 10): possibility at possible_bring_about
  (13292.45, .118 and, by the same rule, 13292.123, which the check did not cover), conflicting goals at
  incompatible_goal (13292.45), severity or value at good(G) (13292.145), other means at realize_more_effectively
  (13292.45, as 13292.1 and .118 have it).
- A reply cited where it does not belong: 13292.149 answers 13292.147 (rationing by carbon budgets), not 13292.45,
  .123 or .190, whose side-effect challenges called it "a child outside the batch"; and 13292.171, filed under
  13292.169 (another means), was filed at 13292.118's possibility question, not at its other-means question.
- 13292.3's opposite-consequences challenge presses the exception the instance has: its formula is now that
  exception.

Two more, from the checkers' confirmations: 13292.14's link notes say that the tariff is read as the tax (checker S),
and 13292.123's possibility note no longer names a better_means instance the record has not had since draft 5
(checker F); each confirmed by the other checker.

Kept, with the reason given to the checkers: 13292.4's classification premise (the claim states the facts it rests
on, coded as the secondary instances that back it, §5 item 5); 13292.13's conclusion (the reading its notes give,
kept by the owner's sign-off of draft 5); 13292.14's price link (stated, read with the tariff the claim offers for
the tax); 13292.224's primary (D138: a backing's primary reaches its premise in content, the owner's choice). The
corrections were put to both checkers before this draft was written; each item is agreed by the reviewer and the
developer at its new revision (D086 §4), the checkers being the reviewer of this check.

It refuses to run on files other than the ones it was written for (their SHA-256), writes gold.json and
d086-rounds.json, checks the gold with validate.py, and copies it to the annotation engine's copy.
"""
import copy
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True

DOC = os.path.dirname(os.path.abspath(__file__)) + '/'
REPO = os.path.normpath(DOC + '../..') + '/'
COPY = REPO + 'wag/data/annotation/kialo-13292-batch2/'
GOLD, ROUNDS = DOC + 'gold.json', DOC + 'd086-rounds.json'
BEFORE = {GOLD: '861667676184702b1827f6ed598a78231905668c8b9af15d78f0a0c7891d25fe',   # draft 6 (recode_draft6.py)
          ROUNDS: '5421715be697ffb4c24bc74bfa9feeb82f06ecd2f29780c9d8b2b41d33f92915',
          COPY + 'gold.json': '861667676184702b1827f6ed598a78231905668c8b9af15d78f0a0c7891d25fe'}
WHEN = '2026-12-04'
BY = ("draft 7 (the independent check of 2026-12-04 under the owner's delegation of gold v1's verification, D086; "
      "recode_draft7.py)")
RECORD = ('wag-workspace verify/goldcheck-2026-12-04 (the brief, the inputs, both checkers\' findings, the '
          'dispositions and the confirmation)')
SIDE_EFFECT_OLD = ('13292.149 (a child outside the batch): harder and costlier to implement than a plain meat tax; ')
SIDE_EFFECT_NEW = 'no claim of the batch argues it; '


def item_rev(it):
    """validate.py's and verify_gold.py's revision of an item (docs/annotation-records.md §9)."""
    x = {k: v for k, v in it.items() if k not in ('adjudication', 'verified')}
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
                          .encode('utf-8')).hexdigest()


def premise(it, iid, formula):
    ins = next(i for i in it['instances'] if i['id'] == iid)
    hits = [p for p in ins['premises'] if p['formula'] == formula]
    assert len(hits) == 1, (iid, formula)
    return hits[0]


def challenge(it, **match):
    hits = [c for c in it['challenges'] if all(c.get(k) == v for k, v in match.items())]
    assert len(hits) == 1, (it['kialo_claim_id'], match, len(hits))
    return hits[0]


def set_supplied(p, note):
    p['status'] = 'supplied'
    p.pop('cite', None)
    p['note'] = note


def recode(G):
    """The corrections, field by field; returns {claim: [field changed, ...]}."""
    done = {}

    def mark(cid, field):
        done.setdefault(cid, []).append(field)

    # 13292.3
    it = G['13292.3']
    set_supplied(premise(it, '13292.3#1', 'means_to_end(reduced_unhealthy_meat_consumption,reduced_health_care_costs)'),
                 "implicit: 'Curbing meat consumption would reduce health care costs' states the link for meat "
                 'consumption; read with its Kialo parent 13292.8 (more meat is eaten than the dietary guidelines '
                 'advise), the consumption curbed is the unhealthy excess. 13292.8 states the excess, not the link')
    mark('13292.3', 'means_to_end: supplied, implicit (was inferred, cite 13292.8)')
    premise(it, '13292.3#1', 'good(reduced_health_care_costs)')['note'] = (
        'the claim offers lower health care costs as a gain; that they are good is not stated (the scheme\'s '
        'premise that the end is good)')
    mark('13292.3', 'good(reduced_health_care_costs): its note')
    c = challenge(it, type='opposite consequences', instance='13292.3#1', formula=None)
    c['formula'] = 'means_bad_outweighs(reduced_unhealthy_meat_consumption,reduced_health_care_costs)'
    mark('13292.3', 'the opposite-consequences challenge: its formula, the exception it presses')

    # 13292.45
    it = G['13292.45']
    set_supplied(premise(it, '13292.45#1', 'goal_of_agent(governments,domestic_producers_protected_from_imports)'),
                 "implicit: 'In which case' makes avoiding the outcome 13292.12 predicts (cheaper imports pushing "
                 'domestic producers out) the goal; 13292.12 states the outcome, not a goal')
    mark('13292.45', 'goal_of_agent: supplied, implicit (was inferred, cite 13292.12)')
    premise(it, '13292.45#1',
            'more_acceptable_bringing(governments,domestic_producers_protected_from_imports,raise_import_standards)'
            )['note'] = ("not stated: the scheme's premise that reaching the goal by this means is more acceptable "
                         "than leaving it unreached; 'this is manageable' bears on it")
    mark('13292.45', 'more_acceptable_bringing: its note')
    set_supplied(premise(it, '13292.45#2',
                         'brings_about(tax_meat_with_import_safeguards,domestic_producers_protected_from_imports)'),
                 "implicit: 'importation standards have to be maintained at a higher level' presents the higher "
                 'standards as what keeps the cheaper imports 13292.12 predicts from pushing domestic producers out; '
                 'no claim states that the amended tax would')
    mark('13292.45', 'brings_about of the amended tax: supplied, implicit (was inferred, cite 13292.12)')
    challenge(it, formula='realize_more_effectively(governments,domestic_producers_protected_from_imports,'
                          'raise_import_standards)')['type'] = 'other means'
    mark('13292.45', 'challenge at realize_more_effectively: type other means (was better means)')
    challenge(it, cq='22.2 CQ3')['type'] = 'possibility'
    mark('13292.45', '22.2 CQ3: type possibility (was efficacy)')
    challenge(it, cq='22.2 CQ5')['type'] = 'conflicting goals'
    mark('13292.45', '22.2 CQ5: type conflicting goals (was severity or value)')
    c = challenge(it, wag_cq='CQ:side_effect')
    assert c['note'].startswith(SIDE_EFFECT_OLD)
    c['note'] = SIDE_EFFECT_NEW + c['note'][len(SIDE_EFFECT_OLD):]
    mark('13292.45', 'CQ:side_effect: 13292.149 no longer cited (it answers 13292.147)')

    # 13292.118
    it = G['13292.118']
    c = challenge(it, cq='22.1 CQ4')
    c['type'] = 'possibility'
    c['note'] = 'no claim of the batch argues it'
    mark('13292.118', '22.1 CQ4: type possibility (was efficacy); 13292.171 moved to the other-means question')
    c = challenge(it, cq='22.1 CQ2')
    c['note'] = ('13292.123: abolish the subsidies instead; 13292.171 (under 13292.169): removing subsidies is '
                 'politically easier than taxing')
    mark('13292.118', '22.1 CQ2: names 13292.171')

    # 13292.123 (not in the check: the same rule as 13292.45's and .118's, and the same misplaced citation)
    it = G['13292.123']
    c = challenge(it, cq='22.1 CQ4')
    c['type'] = 'possibility'
    stale = '; also a premise of the primary better_means instance, possible_bring_about(P,A2) (D089)'
    assert c['note'].endswith(stale)
    c['note'] = c['note'][:-len(stale)]
    mark('13292.123', '22.1 CQ4: type possibility (was efficacy), as at 13292.45 and .118; its note no longer names '
                      'a better_means instance the record has not had since draft 5 (checker F)')
    c = challenge(it, wag_cq='CQ:side_effect')
    assert c['note'].startswith(SIDE_EFFECT_OLD)
    c['note'] = SIDE_EFFECT_NEW + c['note'][len(SIDE_EFFECT_OLD):]
    mark('13292.123', 'CQ:side_effect: 13292.149 no longer cited (it answers 13292.147)')

    # 13292.14 (checker S, on confirming: the note should say that the tariff is read as the tax)
    it = G['13292.14']
    for iid in ('13292.14#2', '13292.14#3'):
        p = premise(it, iid, 'causes(tax_meat,higher_meat_price)')
        assert p['note'] in ('"due to their higher price"', '"(due to their higher price)"')
        p['note'] += (', read with the tariff the claim offers for the tax: it answers 13292.13, on taxes on meat, '
                      'with what tariffs do')
    mark('13292.14', 'causes(tax_meat,higher_meat_price) in #2 and #3: the note says the tariff is read as the tax '
                     '(checker S)')

    # 13292.145
    it = G['13292.145']
    challenge(it, formula='good(synthetic_meat_development_advanced)')['type'] = 'severity or value'
    mark('13292.145', 'challenge at good(G): type severity or value (was efficacy)')

    # 13292.190
    it = G['13292.190']
    set_supplied(premise(it, '13292.190#1', 'brings_about(tax_only_highest_emitting_meats,meat_ghg_emissions_reduced)'),
                 "implicit: 'merely tax the largest culprits' names the narrower tax, and the claim's grounds give "
                 'its benefit: most of these gasses come from beef, and pork, poultry and mutton produce '
                 'significantly less, so taxing the largest sources reaches most of the emissions; no claim states '
                 'the link')
    mark('13292.190', 'brings_about: supplied, implicit, with the grounds (was explicit)')
    c = challenge(it, wag_cq='CQ:side_effect')
    assert c['note'].startswith(SIDE_EFFECT_OLD)
    c['note'] = SIDE_EFFECT_NEW + c['note'][len(SIDE_EFFECT_OLD):]
    mark('13292.190', 'CQ:side_effect: 13292.149 no longer cited (it answers 13292.147)')

    # 13292.224
    it = G['13292.224']
    premise(it, '13292.224#1', 'in_domain(external_ghg_costs_highest_for_animal_products,external_costs_of_food)'
            )['note'] = ("not stated: that the finding on external greenhouse gas costs lies within the analysis's "
                         'field, the external costs of foods (the scheme\'s premise)')
    mark('13292.224', 'in_domain: its note')

    # 13292.235
    it = G['13292.235']
    p = premise(it, '13292.235#1', 'good(unhealthy_underconsumption_prevented)')
    p['status'] = 'inferred'
    p['cite'] = '13292.121'
    p['note'] = 'the harm 13292.121 cites, averted (OC13), as at 13292.45#2'
    mark('13292.235', 'good(G): inferred, cite 13292.121 (was supplied, without a note)')
    return done


def diff(before, after):
    """The fields that differ, item by item, as (path, before, after)."""
    out = []

    def walk(a, b, path):
        if isinstance(a, dict) and isinstance(b, dict):
            for k in sorted(set(a) | set(b)):
                walk(a.get(k, '<absent>'), b.get(k, '<absent>'), f'{path}.{k}' if path else k)
        elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
            for i, (x, y) in enumerate(zip(a, b)):
                walk(x, y, f'{path}[{i}]')
        elif a != b:
            out.append({'field': path, 'before': a, 'after': b})
    walk(before, after, '')
    return out


def main(argv):
    preview = None
    if argv[:1] == ['--preview'] and len(argv) == 2:
        preview = argv[1]
    elif argv:
        raise SystemExit(__doc__)
    for path, want in BEFORE.items():
        if hashlib.sha256(open(path, 'rb').read()).hexdigest() != want:
            raise SystemExit(f'{path} is not the file this recode was written for (already recoded?)')
    gold = json.load(open(GOLD, encoding='utf-8'))
    G = {it['kialo_claim_id']: it for it in gold['items']}
    old = {c: copy.deepcopy(it) for c, it in G.items()}
    done = recode(G)
    if preview:
        doc = {'draft': 7, 'items': [{'kialo_claim_id': c, 'changes': fields,
                                      'diff': diff({k: v for k, v in old[c].items() if k != 'adjudication'},
                                                   {k: v for k, v in G[c].items() if k != 'adjudication'})}
                                     for c, fields in done.items()]}
        with open(preview, 'w', encoding='utf-8') as fh:
            json.dump(doc, fh, indent=1, ensure_ascii=False)
            fh.write('\n')
        print(f'{len(done)} items, {sum(len(v) for v in done.values())} changes; nothing written but {preview}')
        return
    rounds = json.load(open(ROUNDS, encoding='utf-8'))
    R = rounds['claims']
    for cid, fields in done.items():
        G[cid].setdefault('adjudication', {}).setdefault('recoded', []).append(
            {'date': WHEN, 'by': BY, 'fields': ['instances', 'challenges'],
             'what': '; '.join(fields)})
    spec = importlib.util.spec_from_file_location('verify_gold', DOC + 'verify_gold.py')
    vg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vg)
    gold['history'].append({
        'date': WHEN, 'by': BY,
        'what': ("Draft 7. The owner delegated gold v1's verification to the developer (D086, amended 2026-12-04). "
                 'The 19 items no reviewer had read whole were checked field by field by two models that did not '
                 'draft them (Claude Sonnet and Claude Fable); their confirmed corrections are this draft: '
                 'notes for supplied premises (13292.3, .45, .224, .235), premises cited to claims that do not '
                 "state them made supplied, 'implicit:' (13292.3, .45) or explicit ones not stated (13292.190), an "
                 'averted harm inferred as at 13292.45 (13292.235), challenge types by §2 item 7 and §5 item 10 '
                 '(13292.45, .118, .123, .145), and two misplaced citations (13292.149 at 13292.45, .123 and .190; '
                 '13292.171 at 13292.118); two notes made plain on confirming (13292.14, .123). Each changed item agreed by the reviewer and the developer at its new '
                 'revision, the checkers being the reviewer.')})
    verified = sum(1 for it in gold['items'] if it.get('verified'))
    gold['status'] = vg.status_text(verified, len(gold['items']))
    for cid in done:
        e = R[cid]
        if e['review'] != 'agreed':
            raise SystemExit(f'{cid}: not agreed in d086-rounds.json before this draft')
        e['draft'] = e['draft'] + 1
        e.update(review='agreed', agreed_rev=item_rev(G[cid]), agreed_by='the reviewer and the developer',
                 agreed_date=WHEN, objections=[])
        e.setdefault('exchanges', []).append({
            'exchange': 'check', 'date': WHEN, 'draft': e['draft'],
            'reviewer': ('the independent check (Claude Sonnet and Claude Fable, under the owner\'s delegation, '
                         'D086): objected, then confirmed the corrections'),
            'developer': 'the corrections adopted as the check gave them' + (
                '' if cid != '13292.123' else '; this item by the same rule as 13292.45 and .118, confirmed'),
            'record': RECORD})
    left = [c for c, e in R.items() if e['review'] == 'agreed' and e['agreed_rev'] != item_rev(G[c])]
    if left:
        raise SystemExit(f'agreed at another revision than they have: {left}')
    with open(GOLD, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(gold, indent=1, ensure_ascii=False))
    with open(ROUNDS, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(rounds, indent=1, ensure_ascii=False) + '\n')
    print(f'draft 7 written: {len(done)} items recoded; checking the gold (validate.py --repin)')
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


if __name__ == '__main__':
    main(sys.argv[1:])
