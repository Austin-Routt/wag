"""Read the replies of the package or Markdown route into one file the relay serves (K28).

    python3 -I import_replies.py PROMPTS.json OUT.json --name NAME --model MODEL --provider PROVIDER
                                 --route package|markdown [--pass PASS] SOURCE [SOURCE ...]

PROMPTS.json is one of:
  - `wag-llm prompts`' output: a claim's reply has its kialo_claim_id and an instances list;
  - `wag-llm prompts --review RUN`'s: a review has its kialo_claim_id and "fields" or "adjudicated";
  - tasks.py's: a task's reply has its id and the task's reply_key, such as the lexicon's "atoms".

A SOURCE is one of:
  - a package's replies/ folder: each <kialo_claim_id>.json file is one reply, read whole;
  - a chat service's export of the conversation (a .json file): only the assistant's turns are read,
    and in them the ```json blocks;
  - a saved page of the conversation (any other file): its ```json blocks are read. Such a page holds
    the user's turns too, so a block that repeats one of the kit's own (a claim, the worked example)
    is refused, as everywhere.

A reply is taken only when it is one JSON object with a kialo_claim_id and an instances list, with
no member given twice (Go refuses those; json.loads would keep the last and hide them), and is not
a block of the outgoing kit. Each reply is kept as its raw text, with its sha256, and bound to the
dataset, the system prompt's sha256 and its claim's prompt's sha256, which the relay checks before
serving it. A claim answered twice the same way keeps one reply; answered twice differently, it
keeps none and is listed as ambiguous. Claims of PROMPTS.json with no reply are listed as missing,
and replies to claims it does not hold as extra. Replies are "imported", not validated: the relay
replays them through `wag-llm annotate`, which parses and checks them; a missing claim is recorded
there as a failure, not an answer.
"""
import hashlib, json, os, re, sys

FENCE = re.compile(r'```(?:json|JSON)?[ \t]*\n(.*?)\n[ \t]*```', re.S)
FORMAT = 'wag-route-replies/2'


def sha(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


class Duplicate(ValueError):
    pass


def strict(pairs):
    seen = {}
    for k, v in pairs:
        if k in seen:
            raise Duplicate('the member %r is given twice' % k)
        seen[k] = v
    return seen


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def blocks(text):
    for m in FENCE.finditer(text):
        body = m.group(1).strip()
        if body.startswith('{'):
            yield body


def kit_blocks(P):
    """The canonical form of every JSON object in the outgoing kit: the system prompt and each claim's prompt."""
    out = set()
    for text in [P['system']] + [it['prompt'] for it in P['items']]:
        for body in blocks(text):
            try:
                out.add(canonical(json.loads(body)))
            except ValueError:
                pass
    return out


def assistant_texts(doc):
    """The text of every assistant turn in a chat export, whatever its service's shape: a message with
    role, sender or author.role "assistant", its text in content (a string, or parts with text) or text."""
    def text_of(m):
        c = m.get('content')
        if isinstance(c, str):
            return c
        if isinstance(c, dict) and isinstance(c.get('parts'), list):
            return '\n'.join(p for p in c['parts'] if isinstance(p, str))
        if isinstance(c, list):
            return '\n'.join(p.get('text', '') for p in c if isinstance(p, dict) and isinstance(p.get('text'), str))
        return m.get('text') if isinstance(m.get('text'), str) else ''
    found = []
    def walk(x):
        if isinstance(x, dict):
            who = x.get('role') or x.get('sender') or (x.get('author') or {}).get('role') if isinstance(x.get('author') or {}, dict) else None
            if who == 'assistant':
                found.append(text_of(x))
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(doc)
    return found


def read_source(src):
    """(origin, raw text) of each candidate reply in a folder, a chat export or a saved page."""
    if os.path.isdir(src):
        for f in sorted(os.listdir(src)):
            if f.endswith('.json'):
                yield '%s/%s' % (src, f), open(os.path.join(src, f), encoding='utf-8').read().strip()
        return
    text = open(src, encoding='utf-8').read()
    if src.endswith('.json'):
        try:
            doc = json.loads(text)
        except ValueError:
            doc = None
        if isinstance(doc, (dict, list)):
            turns = assistant_texts(doc)
            if not turns:
                raise SystemExit('%s: a JSON file with no assistant turn: give a chat export, or a replies/ folder' % src)
            for t, turn in enumerate(turns, 1):
                for i, body in enumerate(blocks(turn), 1):
                    yield '%s#turn%d.%d' % (src, t, i), body
            return
    for i, body in enumerate(blocks(text), 1):
        yield '%s#%d' % (src, i), body


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else ''
    route = opt('--route')
    if route not in ('package', 'markdown'):
        raise SystemExit('--route must be package or markdown')
    P = json.load(open(argv[0], encoding='utf-8'))
    if P.get('format') not in ('wag-first-pass-prompts/1', 'wag-task-prompts/1', 'wag-review-prompts/1') or sha(P['system']) != P.get('system_sha256'):
        raise SystemExit('%s is not the output of `wag-llm prompts` (or of `--review`) or of tasks.py, or its system prompt does not match its sha256' % argv[0])
    task = P['format'] == 'wag-task-prompts/1'
    idkey, need = ('id', P['reply_key']) if task else ('kialo_claim_id', 'review' if P['format'] == 'wag-review-prompts/1' else 'instances')
    prompt_sha = {it[idkey]: sha(it['prompt']) for it in P['items']}
    expected = list(prompt_sha)
    echoes = kit_blocks(P)
    skip = {i for k in ('--name', '--model', '--provider', '--route', '--pass') if k in argv for i in (argv.index(k), argv.index(k) + 1)}
    sources = [a for i, a in enumerate(argv[2:], 2) if i not in skip]
    if not sources:
        raise SystemExit('no SOURCE given')
    got, unparsed, echoed = {}, [], []
    for src in sources:
        for origin, raw in read_source(src):
            try:
                obj = json.loads(raw, object_pairs_hook=strict)
            except Duplicate as e:
                unparsed.append({'origin': origin, 'error': str(e)}); continue
            except ValueError as e:
                unparsed.append({'origin': origin, 'error': str(e)[:120]}); continue
            cid = obj.get(idkey) if isinstance(obj, dict) else None
            if not isinstance(cid, str) or not cid.strip():
                unparsed.append({'origin': origin, 'error': 'no %s' % idkey}); continue
            if canonical(obj) in echoes:
                echoed.append({'origin': origin, idkey: cid}); continue
            if need == 'instances' and not isinstance(obj.get('instances'), list):
                unparsed.append({'origin': origin, 'error': 'no instances list: not an annotation in the guidelines\' format'}); continue
            if need == 'review' and not ('fields' in obj or 'adjudicated' in obj):
                unparsed.append({'origin': origin, 'error': 'neither "fields" nor "adjudicated": not a review'}); continue
            if need not in ('instances', 'review') and need not in obj:
                unparsed.append({'origin': origin, 'error': 'no "%s": not a reply to the %s task' % (need, P.get('task'))}); continue
            got.setdefault(cid, []).append({'text': raw, 'sha256': sha(raw), 'origin': origin, 'canonical': canonical(obj)})
    replies, repeated, ambiguous = {}, [], []
    for cid, rs in got.items():
        if len({r['canonical'] for r in rs}) > 1:
            ambiguous.append({idkey: cid, 'origins': [r['origin'] for r in rs]}); continue
        if len(rs) > 1:
            repeated.append(cid)
        r = rs[0]
        replies[cid] = {'text': r['text'], 'sha256': r['sha256'], 'origin': r['origin'], 'model': opt('--model'),
                        'prompt_sha256': prompt_sha.get(cid), 'status': 'imported'}
    doc = {'format': FORMAT, 'dataset': P['dataset'], 'system_sha256': P['system_sha256'], 'route': route, 'pass': opt('--pass') or P.get('task', ''),
           'annotator': {'name': opt('--name'), 'model': opt('--model'), 'provider': opt('--provider')},
           'replies': {c: replies[c] for c in expected if c in replies},
           'missing': [c for c in expected if c not in replies], 'extra': sorted(c for c in replies if c not in prompt_sha),
           'repeated': sorted(repeated), 'ambiguous': sorted(ambiguous, key=lambda a: a[idkey]),
           'echoes_refused': echoed, 'unparsed': unparsed}
    json.dump(doc, open(argv[1], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('%s: %d replies imported, not yet validated, of %d claims; %d missing, %d extra, %d ambiguous, %d repeated, '
          '%d blocks of the kit refused, %d unparsed' % (argv[1], len(doc['replies']), len(expected), len(doc['missing']),
          len(doc['extra']), len(ambiguous), len(repeated), len(echoed), len(unparsed)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
