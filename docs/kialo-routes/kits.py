"""Build the package and Markdown routes from a dataset's first-pass prompts (docs/kialo-protocol.md, K28).

    python3 -I kits.py PROMPTS.json OUT_DIR [--max-kb 90] [--claims-per-part 8] [--claims ID,ID,...] [--tree ITEMS.json
                       [--all-parents]] [--note NOTE.md]

PROMPTS.json is what `wag-llm prompts --dataset D` writes: the system prompt the API route
sends, and each claim's first-pass prompt. Both routes carry that text unchanged:

  OUT_DIR/package/   for an agent that reads and writes files: SYSTEM.md, one file per claim
                     in items/, a replies/ folder to fill, README.md, MANIFEST.json; and package.zip
  OUT_DIR/markdown/  for a chat service: the system prompt in parts of at most --max-kb,
                     then the claims in parts, README.md, MANIFEST.json

Every reply, from either route, is one JSON object per claim, as the API route asks; import_replies.py
reads them back and relay.py replays them through `wag-llm annotate`, so all three routes end in
the same run folder, parsed and checked by the same code.

Each MANIFEST.json pins the system prompt and each claim's prompt by sha256 (system_sha256, prompt_sha256): the
importer takes a reply only for the prompts of the kit it answered (revision 3; the review of revision 2, A E1).

--claims builds the kit of some of PROMPTS.json's claims only, their prompts unchanged: for a claim asked again, such
as the reviewer's own reading that `wag-llm prompts --review --own` left out. import_replies.py reads its replies with
the first kit's in one import, each bound to its own kit (the run-through of revision 3.1 by subagents, F17).

--tree ITEMS.json puts the claims in the tree's order (D161): depth first from the thesis, each claim after its main
parent (its first Kialo parent) and before its children, siblings in items.json's order (a claim whose main parent is
not in items.json starts a tree of its own, in that order), so that a chat holds a parent before its children; with
--claims, the claims named, in that order. Each MANIFEST.json then says so ("order": the rule, and items.json's path
and sha256). Without it the claims keep PROMPTS.json's order, and the kit is as before.

--all-parents, with --tree, puts each claim after every Kialo parent it has among the items, not its main parent
alone: a claim whose other parent (a second link) comes later in the tree's order is moved, with the claims below it,
to just after that parent; the rest keep the tree's order. A review package needs it (D161 as amended): it tells its
reviewer that each parent shown held was reviewed earlier in the package, which the tree's order makes true of the
main link only (round 3c of stage 2b, 15 December: 8 second links in three discussions came after their claim). The
manifests record the rule.

--note NOTE.md adds a note to the package's README.md, under "For this package", after its steps: what the package's
reader is to know beyond the prompts, such as that a review package holds every claim left, in the tree's order, each
parent's review standing for its record (D161 as amended, 13 December). The prompts and the system prompt are
unchanged; the package's MANIFEST.json pins the note (note_sha256). The Markdown route, whose README its chat never
sees, has no note.
"""
import collections, hashlib, heapq, json, os, re, shutil, sys, tempfile, zipfile

TREE = ('depth first from the thesis: each claim after its main parent (its first Kialo parent) and before its children, '
        'siblings in items.json\'s order')
TREE_ALL = (TREE + '; and each claim after every other Kialo parent it has in items.json, a claim whose other parent '
            'comes later moved, with the claims below it, to just after that parent (--all-parents)')

REPLY = ('Reply with exactly one JSON object per claim: the item in the guidelines\' output format '
         '(section 4, with the changes of sections 5 and 6), with its kialo_claim_id, and nothing else. '
         'This is what the system prompt asks; it is repeated here because a chat may lose it.')


def sha(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def ident(it):
    """An item's id: a claim's kialo_claim_id, or a task item's id (wag-task-prompts/1, tasks.py)."""
    return it.get('kialo_claim_id') or it['id']


def reply_of(P):
    return P.get('reply') or REPLY


def safe(cid):
    return re.sub(r'[^0-9A-Za-z._-]', '_', cid)


def chunks(text, max_bytes):
    """Split text at line ends into parts of at most max_bytes (UTF-8); a longer line is split as is."""
    parts, cur, size = [], [], 0
    for line in text.splitlines(keepends=True):
        b = len(line.encode('utf-8'))
        if cur and size + b > max_bytes:
            parts.append(''.join(cur)); cur, size = [], 0
        while b > max_bytes:
            cut = line.encode('utf-8')[:max_bytes].decode('utf-8', 'ignore')
            parts.append(cut); line = line[len(cut):]; b = len(line.encode('utf-8'))
        cur.append(line); size += b
    if cur:
        parts.append(''.join(cur))
    return parts


def kind(P):
    """The words a kit's READMEs use for its prompts: what the work is, what an item is, and what a reply holds, by the
    prompts' format and task. Every kit's README spoke of annotating claims, whatever its task, and a review kit's told
    its reviewer to read no other annotator's replies, which its items show (the run-through of revision 3.1 by
    subagents, F1)."""
    fmt, task = P.get('format'), P.get('task')
    if fmt == 'wag-review-prompts/1':
        return {'title': 'Review package', 'chat': 'Review in a chat service', 'unit': 'claims', 'one': 'claim', 'id': 'kialo_claim_id',
                'intro': 'You review annotations of claims of a Kialo discussion. Each item shows a claim, the passes\' annotations of '
                         'it, labelled A, B, C\u2026, and, where the run has it, your own reading of the claim, written before you saw '
                         'them. You decide as `SYSTEM.md` says.',
                'system': 'the reviewer\'s instructions, then the guidelines and their resources',
                'shows': ' (the annotations an item shows are the work you review)',
                'holds': 'its `kialo_claim_id` and its `fields` or `adjudicated`'}
    if fmt == 'wag-task-prompts/1':
        return {'title': 'Task package (%s)' % task, 'chat': 'A task in a chat service (%s)' % task, 'unit': 'items', 'one': 'item', 'id': 'id',
                'intro': 'You do a task on a Kialo discussion, "%s". `SYSTEM.md` says what it is and how to answer. You do not '
                         'annotate claims.' % task,
                'system': 'the task, then, for reference, the annotators\' system prompt',
                'shows': '', 'holds': 'its `id` and its `%s`' % P.get('reply_key', 'answer')}
    return {'title': 'Annotation package', 'chat': 'Annotation in a chat service', 'unit': 'claims', 'one': 'claim', 'id': 'kialo_claim_id',
            'intro': "You annotate claims of a Kialo discussion as instances of Walton's argumentation schemes.",
            'system': 'the guidelines and their resources', 'shows': '', 'holds': 'its `kialo_claim_id` and `instances`'}


def after_all_parents(order, links):
    """ORDER (the tree's order) with each claim after every parent LINKS gives it among ORDER's claims: of the claims whose
    parents are all placed, the one first in ORDER is placed next. A claim whose parents keep the tree's order stays
    where it was; one held back by a later parent follows that parent, and the claims below it follow it. A cycle of
    links, which a Kialo discussion does not have, is broken at the first claim of ORDER still waiting."""
    place = {c: k for k, c in enumerate(order)}
    waits = {c: {p for p in links.get(c, ()) if p in place and p != c} for c in order}
    below = collections.defaultdict(list)
    for c, ps in waits.items():
        for p in ps:
            below[p].append(c)
    ready = [place[c] for c in order if not waits[c]]
    heapq.heapify(ready)
    out, done = [], set()
    while len(out) < len(order):
        c = order[heapq.heappop(ready)] if ready else next(x for x in order if x not in done)
        if c in done:
            continue
        done.add(c)
        out.append(c)
        for k in below[c]:
            waits[k].discard(c)
            if not waits[k] and k not in done:
                heapq.heappush(ready, place[k])
    return out


def tree_order(path, all_parents=False):
    """The claims of ITEMS.json (PATH) in the tree's order (--tree; D161): depth first from the thesis by each claim's
    main link, its first Kialo parent; a claim whose main parent is not an item starts a tree of its own; children and
    roots in items.json's order. With ALL_PARENTS (--all-parents), each claim also after its other Kialo parents
    (after_all_parents). Returns ({claim: its place}, {"by", "items_json", "items_json_sha256"})."""
    with open(path, 'rb') as fh:
        raw = fh.read()
    try:
        doc = json.loads(raw.decode('utf-8'))
        items = [it['kialo_claim_id'] for it in doc['items']]
        main = {it['kialo_claim_id']: next((p.get('claim_id') for p in it.get('kialo_parents') or [] if isinstance(p, dict)), None)
                for it in doc['items']}
        links = {it['kialo_claim_id']: [p.get('claim_id') for p in it.get('kialo_parents') or [] if isinstance(p, dict)]
                 for it in doc['items']}
    except (ValueError, KeyError, TypeError, AttributeError):
        raise SystemExit('--tree %s is not an items.json: {"items": [{"kialo_claim_id", "kialo_parents"}, ...]}' % path)
    children = collections.defaultdict(list)
    for c in items:
        if main[c] in main and main[c] != c:
            children[main[c]].append(c)
    roots = [c for c in items if main[c] not in main or main[c] == c]
    order, seen = [], set()
    for r in roots + items:                       # the roots, then any claim a cycle of main links left out
        stack = [r]
        while stack:
            c = stack.pop()
            if c in seen:
                continue
            seen.add(c)
            order.append(c)
            stack.extend(reversed(children[c]))
    if all_parents:
        order = after_all_parents(order, links)
    return ({c: k for k, c in enumerate(order)},
            {'by': TREE_ALL if all_parents else TREE, 'items_json': os.path.abspath(path),
             'items_json_sha256': hashlib.sha256(raw).hexdigest()})


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def manifest(folder, header):
    files = {}
    for d, _, fs in os.walk(folder):
        for f in sorted(fs):
            if f == 'MANIFEST.json':
                continue
            p = os.path.join(d, f)
            with open(p, 'rb') as fh:
                files[os.path.relpath(p, folder).replace(os.sep, '/')] = hashlib.sha256(fh.read()).hexdigest()
    write(os.path.join(folder, 'MANIFEST.json'), json.dumps(dict(header, files=files), indent=1) + '\n')


def package(P, out, order=None, note=None):
    d = os.path.join(out, 'package')
    write(os.path.join(d, 'SYSTEM.md'), P['system'])
    for i, it in enumerate(P['items'], 1):
        write(os.path.join(d, 'items', '%03d-%s.md' % (i, safe(ident(it)))), it['prompt'])
    os.makedirs(os.path.join(d, 'replies'), exist_ok=True)
    write(os.path.join(d, 'replies', 'README.txt'), 'One file per item: replies/<its id>.json, holding the one JSON object you answer.\n')
    k = kind(P)
    write(os.path.join(d, 'README.md'), """# {title}: dataset {ds}, {n} {unit} (the package route, K28)

{intro}

1. Read `SYSTEM.md` in full before the first item. It is the system prompt the API route sends, unchanged: {system}.
   It is long: read it in parts if you must, but read all of it.
2. Then take the files in `items/` in order, one {one} at a time. Each holds the prompt the API sends for that {one},
   unchanged.
3. For each {one}, write `replies/<{id}>.json`. {reply}
4. Work alone:
   - use only `SYSTEM.md` and the {one}'s own file: read no other kit, and no other annotator's replies{shows};
   - do not change a reply once written;
   - keep any notes or helper files of your own in this folder (in `work/`), never elsewhere.
5. Then pack `replies/` and send it back, with your model's name and provider in `replies/ANNOTATOR.txt`.

`MANIFEST.json` pins every file by sha256. Its `system_sha256` is the system prompt's hash, as the API route's run
records it.
""".format(ds=P['dataset'], n=len(P['items']), reply=reply_of(P), **dict(k, unit=k['one'] if len(P['items']) == 1 else k['unit']))
          + ('\n## For this package\n\n%s\n' % note.strip() if note else ''))
    manifest(d, {'route': 'package', 'task': P.get('task', 'annotation'), 'dataset': P['dataset'], 'system_sha256': P['system_sha256'],
                 'claims': [ident(it) for it in P['items']], 'prompt_sha256': {ident(it): sha(it['prompt']) for it in P['items']},
                 **({'order': order} if order else {}), **({'note_sha256': sha(note)} if note else {})})
    z = os.path.join(out, 'package.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for dd, _, fs in os.walk(d):
            for f in sorted(fs):
                p = os.path.join(dd, f)
                zf.write(p, os.path.join('package', os.path.relpath(p, d)))
    return d


def markdown(P, out, max_kb, per_part, order=None):
    d = os.path.join(out, 'markdown')
    sysparts = chunks(P['system'], max_kb * 1024 - 400)
    names = []
    for i, part in enumerate(sysparts, 1):
        n = '%02d-SYSTEM-%d-of-%d.md' % (i, i, len(sysparts))
        head = ('System prompt, part %d of %d. Read it and reply only "ready %d". The claims come after the last part.\n\n'
                '<<<SYSTEM PART %d\n') % (i, len(sysparts), i, i)
        write(os.path.join(d, n), head + part + ('\n' if not part.endswith('\n') else '') + 'SYSTEM PART %d>>>\n' % i)
        names.append(n)
    groups, cur, size = [], [], 0
    for it in P['items']:
        b = len(it['prompt'].encode('utf-8'))
        if cur and (len(cur) >= per_part or size + b > max_kb * 1024 - 800):
            groups.append(cur); cur, size = [], 0
        cur.append(it); size += b
    if cur:
        groups.append(cur)
    for g, items in enumerate(groups, 1):
        n = '%02d-CLAIMS-%d-of-%d.md' % (len(sysparts) + g, g, len(groups))
        body = ['Claims, part %d of %d: %d claims. %s Answer each claim alone, as if it were the only one, in its own ```json block, in the order given.\n'
                % (g, len(groups), len(items), reply_of(P))]
        for it in items:
            body.append('\n<<<CLAIM %s\n%s\nCLAIM %s>>>\n' % (ident(it), it['prompt'].rstrip('\n'), ident(it)))
        write(os.path.join(d, n), ''.join(body))
        names.append(n)
    k = kind(P)
    write(os.path.join(d, 'README.md'), """# {chat}: dataset {ds}, {n} {unit} (the Markdown route, K28)

**Use one new chat** with no memory or custom instructions. Paste the files in order, each as its own message:
{files}

Paste them; do not attach them. The import takes a reply from the chat's export only for a claim whose prompt the
export's user turns hold, and an attached file may not be kept there.

**How it goes.**
- The `SYSTEM` parts are the system prompt the API route sends, unchanged, split at line ends. After each, the model
  replies only "ready N".
- Each `CLAIMS` part holds {unit}, each with the prompt the API sends for it, unchanged.
- {reply}

**Save the replies,** in one of three ways:
- **Best: the chat service's export** of the conversation (a JSON file). The replies are read from the assistant's
  turns, and each must answer a prompt the user turns hold: a reply to a claim the export does not show was asked is
  refused.
- **One file per {one}:** copy each reply into `replies/<{id}>.json`.
- **A saved page** of the whole conversation. It holds your own messages too, so any block that repeats this kit
  (a claim, the worked example) is refused.

Each reply must be one JSON object with {holds}. A {one} answered twice differently is refused as ambiguous.

**Read them back with this kit:** `import_replies.py … --kit` this folder. A reply is taken only for the prompts this
kit carries, which `MANIFEST.json` pins: replies to a kit built from other prompts are refused.

**How this route differs from the API route.**
- The system prompt arrives as user messages.
- Several claims come in one message.
- The model sees its earlier answers.

The calibration kit measures what these differences cost.

`MANIFEST.json` pins every file by sha256.
""".format(ds=P['dataset'], n=len(P['items']), files='\n'.join('- `%s`' % x for x in names), reply=reply_of(P),
           **dict(k, unit=k['one'] if len(P['items']) == 1 else k['unit'])))
    manifest(d, {'route': 'markdown', 'task': P.get('task', 'annotation'), 'dataset': P['dataset'], 'system_sha256': P['system_sha256'], 'max_kb': max_kb,
                 'system_parts': len(sysparts), 'claim_parts': len(groups), 'claims': [ident(it) for it in P['items']],
                 'prompt_sha256': {ident(it): sha(it['prompt']) for it in P['items']}, **({'order': order} if order else {})})
    return d, sysparts, groups


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    with open(argv[0], encoding='utf-8') as f:
        P = json.load(f)
    if P.get('format') not in ('wag-first-pass-prompts/1', 'wag-review-prompts/1', 'wag-task-prompts/1'):
        raise SystemExit('%s is not the output of `wag-llm prompts` (or of `--review`) or of tasks.py' % argv[0])
    if sha(P['system']) != P['system_sha256']:
        raise SystemExit('the system prompt does not match its sha256')
    if '--claims' in argv:
        want = [c for c in (argv[argv.index('--claims') + 1] if argv.index('--claims') + 1 < len(argv) else '').split(',') if c]
        have = {ident(it) for it in P['items']}
        unknown = [c for c in want if c not in have]
        if not want or unknown:
            raise SystemExit('--claims names %s, which %s does not hold' % (', '.join(unknown) or 'no claim', argv[0]))
        P = dict(P, items=[it for it in P['items'] if ident(it) in set(want)])
    order = None
    if '--all-parents' in argv and '--tree' not in argv:
        raise SystemExit('--all-parents goes with --tree ITEMS.json: it puts each claim after all its parents in the tree\'s order')
    if '--tree' in argv:
        k = argv.index('--tree')
        if k + 1 >= len(argv):
            raise SystemExit('--tree takes the items.json of the claims (ITEMS.json)')
        place, order = tree_order(argv[k + 1], '--all-parents' in argv)
        unknown = [ident(it) for it in P['items'] if ident(it) not in place]
        if unknown:
            raise SystemExit('--tree orders the claims of %s, and %s holds %s, which it does not' % (argv[k + 1], argv[0], ', '.join(unknown[:5])))
        P = dict(P, items=sorted(P['items'], key=lambda it: place[ident(it)]))
    note = None
    if '--note' in argv:
        k = argv.index('--note')
        if k + 1 >= len(argv) or not os.path.isfile(argv[k + 1]):
            raise SystemExit('--note takes a Markdown file, the note for the package\'s README')
        with open(argv[k + 1], encoding='utf-8') as f:
            note = f.read()
        if not note.strip():
            raise SystemExit('--note %s is empty' % argv[k + 1])
    max_kb = int(argv[argv.index('--max-kb') + 1]) if '--max-kb' in argv else 90
    per = int(argv[argv.index('--claims-per-part') + 1]) if '--claims-per-part' in argv else 8
    out = argv[1]
    if os.path.exists(out) and (not os.path.isdir(out) or os.listdir(out)):
        raise SystemExit('%s exists and is not empty: each kit is built into a new, empty folder, so that no file of an '
                         'earlier kit (an item, a reply) is shipped with it' % out)
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    stage = tempfile.mkdtemp(prefix='.kit-staging-', dir=parent)
    try:
        package(P, stage, order, note)
        d, sp, gp = markdown(P, stage, max_kb, per, order)
        if os.path.isdir(out):
            os.rmdir(out)
        os.rename(stage, out)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    print('%s: package (%d %s) and Markdown (%d system parts, %d parts of %s) for dataset %s'
          % (out, len(P['items']), kind(P)['unit'], len(sp), len(gp), kind(P)['unit'], P['dataset']))


if __name__ == '__main__':
    main(sys.argv[1:])
