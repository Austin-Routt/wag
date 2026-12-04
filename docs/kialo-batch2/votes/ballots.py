"""The ballots of the gold's verification by vote (the proposed amendment of D045): for each item of the gold, the
claim with its discussion context, and the values the gold gives in the six fields a voter judges.

    python3 -I ballots.py WAG_REPO OUT_DIR

Writes OUT_DIR/ballots.json and OUT_DIR/draft.json (the gold's records without their adjudication history, which the
voters read for the records a target names). The six fields are agreement.py's: scheme (the primary instance's
walton_id), fit, role (its kind), polarity, cq (the question an answer answers) and target (claim, instance, part
and formula). A field the gold leaves unresolved (D102) is not on the ballot, nor the thesis's relation (it has none,
guidelines §4). The gold's accepted readings of a target (D115) are on it, each with its question: a voter accepts a
target (and a cq) that is the gold's or one reading's. A claim the guidelines code by name is marked "disclosed": a
voter has read its answer, so its votes do not teach the combiner how well the voters judge (D137, version 2).
"""
import hashlib
import importlib.util
import json
import os
import re
import sys
sys.dont_write_bytecode = True  # no __pycache__ beside agreement.py: the tree stays clean

FIELDS = ('scheme', 'fit', 'role', 'polarity', 'cq', 'target')


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def main(repo, out):
    doc = os.path.join(repo, 'docs', 'kialo-batch2')
    spec = importlib.util.spec_from_file_location('agreement_for_ballots', os.path.join(doc, 'agreement.py'))
    ag = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ag)
    gold = json.load(open(os.path.join(doc, 'gold.json'), encoding='utf-8'))
    items = {i['kialo_claim_id']: i for i in json.load(open(os.path.join(doc, 'items.json'), encoding='utf-8'))['items']}
    S = {it['kialo_claim_id']: it for it in gold['items']}
    named = set(re.findall(r'\b\d+\.\d+\b', open(os.path.join(doc, 'guidelines.md'), encoding='utf-8').read()))
    ballots = []
    for it in gold['items']:
        cid = it['kialo_claim_id']
        k = items[cid]
        unresolved = ag.relation_unsettled(it)
        thesis = not k.get('kialo_parents')
        fields, why_out = {}, {}
        for f in FIELDS:
            if f in ('role', 'cq', 'target') and unresolved:
                why_out[f] = 'the gold leaves the relation unresolved (D102)'
                continue
            if f in ('role', 'polarity', 'cq', 'target') and thesis:
                why_out[f] = 'the thesis has no relation (guidelines §4)'
                continue
            if f == 'target':
                actual = (it.get('target') or {}).get('actual') or {}
                fields[f] = {'value': {x: actual.get(x) for x in ('claim', 'instance', 'part', 'formula')},
                             'accepted_readings': [{x: r.get(x) for x in ('claim', 'instance', 'part', 'formula', 'cq')}
                                                   for r in ((it.get('target') or {}).get('accepted') or [])]}
            else:
                fields[f] = {'value': ag.field_value(f, it, S)}
        readings = (fields.get('target') or {}).get('accepted_readings') or []
        if 'cq' in fields and any(r.get('cq') for r in readings):
            fields['cq']['accepted_readings'] = [r.get('cq') or '' for r in readings]   # each with its target reading
        ballots.append({'kialo_claim_id': cid, 'claim': k['text'],
                        'kialo_parents': k.get('kialo_parents'), 'ancestors': k.get('ancestors'),
                        'verified_by_a_person': bool(it.get('verified')),
                        'disclosed': ['the guidelines name it'] if cid in named else [],
                        'fields': fields, 'left_out': [f for f in FIELDS if f not in fields], 'left_out_why': why_out})
    os.makedirs(out, exist_ok=True)
    draft = {'format': gold['format'], 'case': gold['case'],
             'items': [{k: v for k, v in it.items() if k not in ('adjudication', 'verified')} for it in gold['items']]}
    with open(os.path.join(out, 'draft.json'), 'w', encoding='utf-8') as fh:
        json.dump(draft, fh, indent=1, ensure_ascii=False)
    pins = {'gold.json': sha(os.path.join(doc, 'gold.json')), 'guidelines.md': sha(os.path.join(doc, 'guidelines.md')),
            'walton.yml': sha(os.path.join(repo, 'wag', 'data', 'annotation', 'walton.yml')),
            'questions.json': sha(os.path.join(repo, 'wag', 'data', 'annotation', 'questions.json')),
            'items.json': sha(os.path.join(doc, 'items.json')), 'draft.json': sha(os.path.join(out, 'draft.json'))}
    with open(os.path.join(out, 'ballots.json'), 'w', encoding='utf-8') as fh:
        json.dump({'format': 'wag-ballots/1', 'fields': list(FIELDS), 'pins': pins, 'ballots': ballots},
                  fh, indent=1, ensure_ascii=False)
    print(f'{len(ballots)} ballots, {sum(len(b["fields"]) for b in ballots)} fields to vote on; pins: '
          + ', '.join(f'{k} {v[:12]}' for k, v in pins.items()))


if __name__ == '__main__':
    main(*sys.argv[1:3])
