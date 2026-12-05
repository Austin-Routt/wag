"""Write a discussion's lexicon.json from the reply of its lexicon pass or adjudication (docs/kialo-protocol.md, K12).

    python3 -I lexicon.py REPLIES.json DATASET_DIR --out LEXICON.json [--built-by REPLIES.json] [--checked-by REPLIES.json]

REPLIES.json is a replies file (import_replies.py's or `wag-llm ask`'s) holding the dataset's one reply, with
"atoms". It is the lexicon task's reply, or the adjudication's when the check asked for a revision.

**The lexicon is refused** when:
- an atom is not snake_case;
- an English is empty;
- a member is given twice;
- an actor, action or alias of the case record is missing.

**It writes:**
- `LEXICON.json`, the map from atom to English that WAG's tools read;
- `LEXICON.provenance.json`: the replies it came from, with their digests.

The new atoms' count is printed. The atoms the coding passes then propose are the lexicon's gap (K12).
"""
import hashlib, json, os, re, sys

ATOM = re.compile(r'^[a-z][a-z0-9_]*$')
sha = lambda s: hashlib.sha256(s.encode('utf-8')).hexdigest()


class Duplicate(ValueError):
    pass


def strict(pairs):
    seen = {}
    for k, v in pairs:
        if k in seen:
            raise Duplicate('the member %r is given twice' % k)
        seen[k] = v
    return seen


def case_atoms(case):
    """The case record's atoms: its actors' ids, and its actions' ids, actors and aliases."""
    out = set()
    for x in case.get('actors') or []:
        out.add(x.get('id') if isinstance(x, dict) else x)
    for a in case.get('actions') or []:
        if isinstance(a, dict):
            out.add(a.get('id'))
            out.update(a.get('aliases') or [])
            out.add(a.get('actor'))
        else:
            out.add(a)
    return {a for a in out if isinstance(a, str) and a}


def reply_of(path):
    """The replies file and its one reply: the task's item is the dataset, as the prompts named it (tasks.py)."""
    R = json.load(open(path, encoding='utf-8'))
    if R.get('format') != 'wag-route-replies/2':
        raise SystemExit('%s is not a replies file (wag-route-replies/2)' % path)
    r = (R.get('replies') or {}).get(R.get('dataset'))
    if r is None:
        raise SystemExit('%s holds no reply for its dataset %s' % (path, R.get('dataset')))
    return R, r


def main(argv):
    if len(argv) < 2 or '--out' not in argv:
        raise SystemExit(__doc__)
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else None
    ddir = argv[1]
    case = json.load(open(os.path.join(ddir, 'case.json'), encoding='utf-8'))
    R, r = reply_of(argv[0])
    did = R['dataset']
    try:
        obj = json.loads(r['text'], object_pairs_hook=strict)
    except ValueError as e:
        raise SystemExit('the reply cannot be read: %s' % e)
    atoms = obj.get('atoms') if isinstance(obj, dict) else None
    if not isinstance(atoms, dict) or not atoms:
        raise SystemExit('the reply has no "atoms" map')
    errors = ['%r is not a snake_case atom' % a for a in atoms if not ATOM.match(a)]
    errors += ['%s has no English' % a for a, g in atoms.items() if not isinstance(g, str) or not g.strip()]
    errors += ['the case record\'s %s is missing' % a for a in sorted(case_atoms(case) - set(atoms))]
    if errors:
        raise SystemExit('the lexicon is refused:\n  ' + '\n  '.join(errors))
    old = json.load(open(os.path.join(ddir, 'lexicon.json'), encoding='utf-8')) if os.path.exists(os.path.join(ddir, 'lexicon.json')) else {}
    lex = {a: atoms[a].strip() for a in sorted(atoms)}
    out = opt('--out')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(lex, f, ensure_ascii=False, indent=1)
        f.write('\n')
    prov = {'format': 'wag-lexicon-provenance/1', 'dataset': did, 'lexicon_sha256': hashlib.sha256(open(out, 'rb').read()).hexdigest(),
            'from': {'replies': os.path.abspath(argv[0]), 'pass': R.get('pass'), 'route': R.get('route'), 'annotator': R.get('annotator'),
                     'reply_sha256': r.get('sha256'), 'prompt_sha256': r.get('prompt_sha256'), 'system_sha256': R.get('system_sha256')},
            'atoms': len(lex), 'new_atoms': sorted(set(lex) - set(old))}
    for k in ('--built-by', '--checked-by'):
        if opt(k):
            R2 = json.load(open(opt(k), encoding='utf-8'))
            r2 = (R2.get('replies') or {}).get(R2.get('dataset')) or {}
            prov[k[2:].replace('-', '_')] = {'replies': os.path.abspath(opt(k)), 'annotator': R2.get('annotator'), 'reply_sha256': r2.get('sha256')}
    json.dump(prov, open(os.path.splitext(out)[0] + '.provenance.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('%s: %d atoms, %d new' % (out, len(lex), len(prov['new_atoms'])))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
