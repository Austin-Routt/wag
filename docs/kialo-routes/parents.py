"""The review in the tree's order (D161, the owner, 8 December): the claims level by level, and the parents file that
shows a level's review its claims' Kialo parents.

    python3 -I parents.py levels ITEMS.json [--only IDS] [--json]
    python3 -I parents.py build CONVERGED_DIR ITEMS.json --claims IDS --out PARENTS.json [--base-release DIR]

IDS is ID,ID,... or @FILE, a file of ids separated by commas or white space, as `wag-llm annotate --only` reads them.

**levels** prints the claims of ITEMS.json (or of IDS only) level by level, in the tree's order: by depth (the item's
depth, else one more than its main parent's, the thesis 0), and within a level in items.json's order, which is Kialo's.
It prints one level per line, the shallowest first: its claims, comma-separated, so that a line can be given as
--only or --claims as it is. With --json it prints {"format": "wag-tree-levels/1", "items_json": {"path", "sha256"},
"levels": [{"depth": D, "claims": [...]}]}. An item whose depth is not its main parent's and one is refused.

**build** writes the parents file (wag-review-parents/1) of the claims IDS from a convergence (converge.py's OUT_DIR):
for each Kialo parent of each claim, its main link and every second link (D162), once:
- a parent the convergence released, or settled (held back by the release's closure alone: converge.py's
  settled_by), gives its record as converged.json holds it: {"record": RECORD}, the record whose digest converge.py
  compares with what a review was shown;
- a parent the convergence holds back for a reason of its own gives the reasons release.json lists: {"held": "..."};
- a parent of the base release (--base-release DIR, an earlier convergence of the dataset: converge.py's) gives the
  record it released there;
- any other parent is held: it has no converged record yet.
CONVERGED_DIR may be "-", no convergence yet (the thesis's level, or a run against an earlier release whose claims'
parents are all in it): every parent is then the base release's, or held. A convergence made against a base release
needs that release given here too, and one made from another items.json than ITEMS.json is refused.

The file's "source" names what it was built from: the convergence's folder and the sha256 of its converged.json,
release.json and status.json; items.json and its sha256; the base release's folder and the sha256 of its released.json
and release.json; and the claims. `wag-llm annotate --parents` and `wag-llm prompts --review --parents` read it, and
each review records, of each parent shown, its record's digest or "held".
"""
import hashlib, importlib.util, json, os, sys
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
FORMAT = 'wag-review-parents/1'
LEVELS = 'wag-tree-levels/1'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


converge = load('converge_for_parents', os.path.join(HERE, 'converge.py'))


def read(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def digest(path):
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def ids_of(spec, what):
    """IDS: ID,ID,... or @FILE (ids separated by commas or white space); an id given twice, or none, is refused."""
    text = spec
    if spec.startswith('@'):
        try:
            with open(spec[1:], encoding='utf-8') as fh:
                text = fh.read()
        except OSError as e:
            raise SystemExit('%s %s: %s' % (what, spec, e.strerror or e))
    ids = [x for x in text.replace(',', ' ').split() if x]
    if not ids:
        raise SystemExit('%s %s names no claim' % (what, spec))
    twice = sorted({x for x in ids if ids.count(x) > 1})
    if twice:
        raise SystemExit('%s names %s twice' % (what, ', '.join(twice)))
    return ids


def items_of(path):
    """ITEMS.json's items, by claim, in its order."""
    doc = read(path)
    items = doc.get('items') if isinstance(doc, dict) else None
    if not isinstance(items, list) or not all(isinstance(it, dict) and isinstance(it.get('kialo_claim_id'), str) for it in items):
        raise SystemExit('%s is not an items.json: {"items": [{"kialo_claim_id": ...}, ...]}' % path)
    return {it['kialo_claim_id']: it for it in items}


def parents_of(it):
    """A claim's Kialo parents in their order, the first its main link, each once."""
    out = []
    for p in it.get('kialo_parents') or []:
        c = p.get('claim_id') if isinstance(p, dict) else None
        if isinstance(c, str) and c not in out:
            out.append(c)
    return out


def depths(items):
    """Each claim's depth: the item's depth, else one more than its main parent's (the thesis, with no parent, 0).
    Refused: an item whose depth is not one more than its main parent's, and one whose depth cannot be had."""
    out = {}

    def depth(c, seen=()):
        if c in out:
            return out[c]
        it, ps = items[c], parents_of(items[c])
        given = it.get('depth') if isinstance(it.get('depth'), int) and not isinstance(it.get('depth'), bool) else None
        main = ps[0] if ps else None
        derived = 0 if not ps else depth(main, seen + (c,)) + 1 if main in items and main not in seen + (c,) else None
        if given is not None and derived is not None and given != derived:
            raise SystemExit('%s: its depth is %d, but its main parent %s is at depth %d' % (c, given, main, derived - 1))
        if given is None and derived is None:
            raise SystemExit('%s: no depth, and its main parent %s is not an item' % (c, main))
        out[c] = given if given is not None else derived
        return out[c]
    for c in items:
        depth(c)
    return out


def levels(argv):
    if not argv or argv[0].startswith('--'):
        raise SystemExit(__doc__)
    items = items_of(argv[0])
    claims = list(items)
    if '--only' in argv:
        k = argv.index('--only')
        only = ids_of(argv[k + 1] if k + 1 < len(argv) else '', '--only')
        unknown = [c for c in only if c not in items]
        if unknown:
            raise SystemExit('--only names %s, not a claim of %s' % (', '.join(unknown), argv[0]))
        claims = [c for c in claims if c in set(only)]
    d = depths(items)
    by = {}
    for c in claims:                                   # items.json's order within a level
        by.setdefault(d[c], []).append(c)
    rows = [{'depth': k, 'claims': by[k]} for k in sorted(by)]
    if '--json' in argv:
        print(json.dumps({'format': LEVELS, 'items_json': {'path': os.path.abspath(argv[0]), 'sha256': digest(argv[0])},
                          'levels': rows}, ensure_ascii=False, indent=1))
    else:
        for r in rows:
            print(','.join(r['claims']))
    return 0


def build(argv):
    if len(argv) < 2 or argv[0].startswith('--') or argv[1].startswith('--'):
        raise SystemExit(__doc__)
    conv_dir, items_path = argv[0], argv[1]
    opt = lambda k: argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else None
    if not opt('--claims') or not opt('--out'):
        raise SystemExit('build takes --claims IDS and --out PARENTS.json\n\n' + __doc__)
    items = items_of(items_path)
    claims = ids_of(opt('--claims'), '--claims')
    unknown = [c for c in claims if c not in items]
    if unknown:
        raise SystemExit('--claims names %s, not a claim of %s' % (', '.join(unknown), items_path))
    base = converge.read_base_release(opt('--base-release'), set(items), None) if opt('--base-release') else None
    conv, released, held_back, status, source_conv = {}, set(), {}, {}, None
    if conv_dir != '-':
        try:
            conv = {r['kialo_claim_id']: r for r in read(os.path.join(conv_dir, 'converged.json'))['items']}
            release, st = read(os.path.join(conv_dir, 'release.json')), read(os.path.join(conv_dir, 'status.json'))
        except (OSError, ValueError, KeyError, TypeError) as e:
            raise SystemExit('%s is not a convergence (converge.py\'s converged.json, release.json and status.json): %s'
                             % (conv_dir, getattr(e, 'strerror', None) or e))
        made = ((st.get('inputs') or {}).get('items.json'))
        if made and made != digest(items_path):
            raise SystemExit('%s was converged from another items.json than %s (sha256 %s, not %s)' % (conv_dir, items_path, made[:12],
                                                                                                     digest(items_path)[:12]))
        b = st.get('base_release')
        if b and (base is None or b.get('released.json') != base['released.json'] or b.get('release.json') != base['release.json']):
            raise SystemExit('%s was converged against the base release %s: give it with --base-release, so that its records are '
                             'the ones the convergence compares' % (conv_dir, b.get('dir')))
        released = {r.get('kialo_claim_id') for r in release.get('items') or [] if isinstance(r, dict)}
        held_back = release.get('held_back') or {}
        status = st.get('claims') or {}
        source_conv = {'dir': os.path.abspath(conv_dir), 'converged.json': digest(os.path.join(conv_dir, 'converged.json')),
                       'release.json': digest(os.path.join(conv_dir, 'release.json')),
                       'status.json': digest(os.path.join(conv_dir, 'status.json'))}
    out = {}
    for c in [c for c in items if c in set(claims)]:
        for p in parents_of(items[c]):
            if p in out:
                continue
            if p in conv:
                if p in released or converge.settled_by(held_back.get(p)):
                    out[p] = {'record': conv[p]}
                else:
                    out[p] = {'held': '; '.join(held_back.get(p) or ['not released by %s' % conv_dir])}
            elif base and p in base['records']:
                out[p] = {'record': base['records'][p]}
            elif p in status:
                out[p] = {'held': 'no converged record: %s' % (status[p].get('why') or 'none')}
            else:
                out[p] = {'held': 'no converged record yet: it is not a claim of %s%s' % (
                    'the convergence %s' % conv_dir if conv_dir != '-' else 'a convergence (none was given)',
                    ' nor released by the base release' if base else '')}
    doc = {'format': FORMAT,
           'source': {'made_by': 'parents.py build', 'convergence': source_conv,
                      'items_json': {'path': os.path.abspath(items_path), 'sha256': digest(items_path)},
                      'base_release': {k: base[k] for k in ('dir', 'released.json', 'release.json')} if base else None,
                      'claims': [c for c in items if c in set(claims)]},
           'parents': out}
    with open(opt('--out'), 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    shown = sum(1 for e in out.values() if 'record' in e)
    print('%s: the parents of %d claims: %d parents, %d with a settled record, %d held' % (
        opt('--out'), len(claims), len(out), shown, len(out) - shown))
    return 0


def main(argv):
    if not argv or argv[0] not in ('levels', 'build'):
        raise SystemExit(__doc__)
    return levels(argv[1:]) if argv[0] == 'levels' else build(argv[1:])


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
