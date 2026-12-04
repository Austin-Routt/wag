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
TOOLS = ('show.py', 'check_votes.py', 'merge_votes.py', 'VOTERS.md', 'README-REVIEWER.md')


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
    for name in TOOLS:
        shutil.copyfile(os.path.join(tools, name), os.path.join(out, name))
    bpath = os.path.join(out, 'ballots.json')
    ballots = json.load(open(bpath, encoding='utf-8'))
    for _, name in DATA:
        ballots['pins'][name] = sha(os.path.join(out, name))
    ballots['pins']['walton-schemes.json'] = sha(os.path.join(out, 'walton-schemes.json'))
    # What two votes files must share to be combined: the gold, the ballots and every file a voter reads.
    ballots['core'] = sorted(ballots['pins'])
    ballots['package_id'] = package_id(ballots)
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
