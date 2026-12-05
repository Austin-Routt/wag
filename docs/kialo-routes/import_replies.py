"""Read the replies of the package or Markdown route into one file the relay serves (K28).

    python3 -I import_replies.py PROMPTS.json OUT.json --name NAME --model MODEL --provider PROVIDER SOURCE [SOURCE ...]

A SOURCE is a package's replies/ folder (one JSON object per file), or a text file of a chat:
its ```json blocks are read, and a block that is one JSON object with a kialo_claim_id is a reply.
A claim answered twice keeps its last reply, and is listed. Claims of PROMPTS.json with no reply
are listed as missing, and replies to claims it does not hold as extra. A missing claim is not
replayed (the relay exits 1 for it), so the run records it as a failure, not an answer.
"""
import json, os, re, sys

FENCE = re.compile(r'```(?:json|JSON)?[ \t]*\n(.*?)\n[ \t]*```', re.S)


def objects(text):
    for m in FENCE.finditer(text):
        body = m.group(1).strip()
        if body.startswith('{'):
            yield body


def read_source(src):
    """(origin, raw text) of each candidate reply in a folder or a text file."""
    if os.path.isdir(src):
        for f in sorted(os.listdir(src)):
            if f.endswith('.json'):
                yield '%s/%s' % (src, f), open(os.path.join(src, f), encoding='utf-8').read().strip()
    else:
        text = open(src, encoding='utf-8').read()
        for i, body in enumerate(objects(text), 1):
            yield '%s#%d' % (src, i), body


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else ''
    P = json.load(open(argv[0], encoding='utf-8'))
    expected = [it['kialo_claim_id'] for it in P['items']]
    skip = {i for k in ('--name', '--model', '--provider') if k in argv for i in (argv.index(k), argv.index(k) + 1)}
    sources = [a for i, a in enumerate(argv[2:], 2) if i not in skip]
    replies, seen, unparsed, dupes = {}, {}, [], []
    for src in sources:
        for origin, raw in read_source(src):
            try:
                obj = json.loads(raw)
            except ValueError as e:
                unparsed.append({'origin': origin, 'error': str(e)[:120]})
                continue
            cid = obj.get('kialo_claim_id') if isinstance(obj, dict) else None
            if not cid:
                unparsed.append({'origin': origin, 'error': 'no kialo_claim_id'})
                continue
            if cid in replies:
                dupes.append(cid)
            replies[cid] = {'text': json.dumps(obj, ensure_ascii=False), 'model': opt('--model'), 'origin': origin}
    doc = {'format': 'wag-route-replies/1', 'dataset': P['dataset'], 'system_sha256': P['system_sha256'],
           'annotator': {'name': opt('--name'), 'model': opt('--model'), 'provider': opt('--provider')},
           'replies': {c: replies[c] for c in expected if c in replies},
           'missing': [c for c in expected if c not in replies], 'extra': sorted(c for c in replies if c not in expected),
           'answered_twice': sorted(set(dupes)), 'unparsed': unparsed}
    json.dump(doc, open(argv[1], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('%s: %d replies of %d claims; %d missing, %d extra, %d answered twice, %d unparsed' % (
        argv[1], len(doc['replies']), len(expected), len(doc['missing']), len(doc['extra']), len(doc['answered_twice']), len(unparsed)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
