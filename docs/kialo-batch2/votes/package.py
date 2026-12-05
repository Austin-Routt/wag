"""Make the voters' package: everything a voter reads, nothing more (VOTERS.md).

    python3 -I package.py WAG_REPO TOOLS_DIR OUT_DIR

OUT_DIR gets the ballots (ballots.json, and two halves, ballots-1.json and ballots-2.json, for voters who work in two
sessions), the gold's records without their adjudication history (draft.json), the files the annotators had
(guidelines.md §1) and the voters' tools and instructions; OUT_DIR.zip gets the same. The ballots' pins name every data
file of the package by its sha256, so a votes file says which package it was made on. Nothing of the EthiX benchmark,
of the adjudication or of any other voter is in it.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

import yaml

# Not rule-cases.yml: guidelines.md §3.1 keeps it from annotators, "because some cases are claims of this batch".
DATA = (  # (path in the WAG repository, name in the package)
    ('docs/kialo-batch2/guidelines.md', 'guidelines.md'),
    ('docs/kialo-batch2/items.json', 'items.json'),
    ('docs/kialo-batch2/case.json', 'case.json'),
    ('docs/kialo-batch2/lexicon.json', 'lexicon.json'),
    ('wag/data/annotation/walton.yml', 'walton.yml'),
    ('wag/data/annotation/questions.json', 'questions.json'),
    ('wag/data/schemes/families.json', 'families.json'),
    ('wag/data/schemes/core.yml', 'core.yml'),
    ('wag/data/nascq/schemes.json', 'schemes.json'),
    ('wag/data/nascq/critical_questions.json', 'critical_questions.json'),
    ('wag/data/nascq/edges.json', 'edges.json'),
)
TOOLS = ('show.py', 'check_votes.py', 'merge_votes.py', 'consensus.py', 'fields.py', 'VOTERS.md', 'README-REVIEWER.md')


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def package_id(ballots):
    """The package's short id: the sha256 of its core pins, the first 12 digits."""
    core = {k: ballots['pins'][k] for k in ballots['core']}
    return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:12]


def main(repo, tools, out):
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)
    subprocess.run([sys.executable, '-I', os.path.join(tools, 'ballots.py'), repo, out], check=True)
    for src, name in DATA:
        shutil.copyfile(os.path.join(repo, src), os.path.join(out, name))
    w = yaml.safe_load(open(os.path.join(repo, 'wag/data/annotation/walton.yml'), encoding='utf-8'))
    ws = {'note': 'walton.yml as JSON, for show.py (the package\'s walton.yml is the authority)',
          'language': w['language'],
          'schemes': {s['id']: {'title': (s.get('meta') or {}).get('title'), 'variables': s.get('variables'),
                                **{k: s.get(k) or [] for k in ('premises', 'assumptions', 'exceptions', 'conclusions')}}
                      for s in w['argument_schemes']}}
    with open(os.path.join(out, 'walton-schemes.json'), 'w', encoding='utf-8') as fh:
        json.dump(ws, fh, indent=1, ensure_ascii=False)
    # The decisions the guidelines and the gold's records cite, so that a voter can read what each says (the reviews
    # of 4 December); and the worked cases of guidelines §3.1 that are constructed, not claims of this batch (the
    # others stay out: §3.1 keeps them from annotators).
    draft_text = open(os.path.join(out, 'draft.json'), encoding='utf-8').read()
    cited = set(re.findall(r'\bD\d{3}\b', open(os.path.join(out, 'guidelines.md'), encoding='utf-8').read() + draft_text))
    reg = yaml.safe_load(open(os.path.join(repo, 'docs', 'decisions.yml'), encoding='utf-8'))
    reg = reg if isinstance(reg, list) else reg.get('decisions') or []
    register = {d['id']: d for d in reg if isinstance(d, dict) and 'id' in d}
    decisions = {k: {'title': register[k].get('title'), 'question': register[k].get('question'),
                     'decided': (register[k].get('decided') or {}).get('date'),
                     'decision': (register[k].get('decided') or {}).get('decision')}
                 for k in sorted(cited) if k in register}
    with open(os.path.join(out, 'decisions-cited.json'), 'w', encoding='utf-8') as fh:
        json.dump({'note': 'the decisions of WAG\'s register (docs/decisions.yml) that guidelines.md or the gold\'s '
                           'records cite, as decided', 'decisions': decisions}, fh, indent=1, ensure_ascii=False)
    cases = yaml.safe_load(open(os.path.join(repo, 'docs', 'kialo-batch2', 'rule-cases.yml'), encoding='utf-8'))['cases']
    ids = re.compile(r'\b13292\.\d+\b')
    constructed = [c for c in cases if not c.get('kialo') and not ids.search(json.dumps(c, ensure_ascii=False))]
    with open(os.path.join(out, 'rule-cases-constructed.json'), 'w', encoding='utf-8') as fh:
        json.dump({'note': 'the worked cases of guidelines §3.1 (rule-cases.yml) that are constructed and name no claim '
                           'of this batch; the others are kept from annotators (§3.1)', 'cases': constructed},
                  fh, indent=1, ensure_ascii=False)
    for name in TOOLS:
        shutil.copyfile(os.path.join(tools, name), os.path.join(out, name))
    bpath = os.path.join(out, 'ballots.json')
    ballots = json.load(open(bpath, encoding='utf-8'))
    for _, name in DATA:
        ballots['pins'][name] = sha(os.path.join(out, name))
    for name in ('walton-schemes.json', 'decisions-cited.json', 'rule-cases-constructed.json'):
        ballots['pins'][name] = sha(os.path.join(out, name))
    # What two votes files must share to be combined: the gold, the ballots and every file a voter reads.
    ballots['core'] = sorted(ballots['pins'])
    ballots['package_id'] = package_id(ballots)
    # The gold's values on the ballots go to their own file, which the second pass reads (show.py): a voter who opens
    # the ballots to list the claims does not see them (a voter of the second vote did, 4 December). The file comes
    # from gold.json, which the core pins, so it is pinned but not in the core: the package id stays the same.
    values = {b['kialo_claim_id']: b['fields'] for b in ballots['ballots']}
    with open(os.path.join(out, 'gold-values.json'), 'w', encoding='utf-8') as fh:
        json.dump({'note': "the gold's values on each ballot, for the second pass only (VOTERS.md)", 'values': values},
                  fh, indent=1, ensure_ascii=False)
    ballots['pins']['gold-values.json'] = sha(os.path.join(out, 'gold-values.json'))
    for b in ballots['ballots']:
        b['fields'] = {f: {} for f in b['fields']}
    with open(bpath, 'w', encoding='utf-8') as fh:
        json.dump(ballots, fh, indent=1, ensure_ascii=False)
    half = (len(ballots['ballots']) + 1) // 2
    for k, part in (('1', ballots['ballots'][:half]), ('2', ballots['ballots'][half:])):
        with open(os.path.join(out, f'ballots-{k}.json'), 'w', encoding='utf-8') as fh:
            json.dump({**ballots, 'half': k, 'ballots': part}, fh, indent=1, ensure_ascii=False)
    template = {'format': 'wag-votes/1',
                'voter': {'name': 'CHANGE-ME', 'model': 'CHANGE-ME', 'provider': 'CHANGE-ME', 'drafted': False},
                'pins': ballots['pins'],
                'items': [{'kialo_claim_id': b['kialo_claim_id'],
                           'own': {f: None for f in b['fields']},
                           'fields': {f: {'vote': None} for f in b['fields']}} for b in ballots['ballots']]}
    with open(os.path.join(out, 'votes-template.json'), 'w', encoding='utf-8') as fh:
        json.dump(template, fh, indent=1, ensure_ascii=False)
    names = sorted(os.listdir(out))
    with open(os.path.join(out, 'MANIFEST.sha256'), 'w', encoding='utf-8') as fh:
        for n in names:
            fh.write(f'{sha(os.path.join(out, n))}  {n}\n')
    z = out.rstrip('/') + '.zip'
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for n in sorted(os.listdir(out)):
            zf.write(os.path.join(out, n), os.path.join(os.path.basename(out.rstrip('/')), n))
    print(f'{len(ballots["ballots"])} ballots ({half} + {len(ballots["ballots"]) - half}); {len(names) + 1} files; '
          f'{z} sha256 {sha(z)}')


if __name__ == '__main__':
    main(*sys.argv[1:4])
