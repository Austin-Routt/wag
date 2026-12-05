"""The relay for the package and Markdown routes: `wag-llm annotate` calls it as a "command" provider.

    profile: {"name": NAME, "provider": "command", "model": MODEL, "command": ["python3", "-I", "relay.py", "replies.json"]}

It reads the request on standard input (docs/llm.md: the command provider), finds the claim's
kialo_claim_id in the first user message, and prints the reply stored for that claim. As a run's reviewer, it
serves reviews read back from `wag-llm prompts --review`'s kits the same way. So a reply
made in a chat or by an agent goes through the same parser, checks and run folder as an API reply.

A reply is served only for the prompts it answered: the request's system prompt must have the
sha256 the replies file records, and its first user message the sha256 recorded with the claim's
reply (import_replies.py binds them from PROMPTS.json). A changed instrument or a changed claim is
refused, not answered with an old reply. A claim with no stored reply, or a refused one, exits 1,
which the run records as a failure.
"""
import hashlib, json, re, sys

sha = lambda s: hashlib.sha256(s.encode('utf-8')).hexdigest()


def claim_id(text):
    """The claim's id: from the item block after "Annotate this claim:" (an annotation) or "The claim:" (a review),
    else the first one named."""
    tail = text.split('Annotate this claim:', 1)[-1] if 'Annotate this claim:' in text else text.split('The claim:', 1)[-1]
    ids = re.findall(r'"kialo_claim_id":\s*"([^"]+)"', tail) or re.findall(r'"kialo_claim_id":\s*"([^"]+)"', text)
    return ids[0] if ids else None


def main(argv):
    try:
        doc = json.load(open(argv[0], encoding='utf-8'))
    except OSError:
        sys.stderr.write('no replies file %s yet: import the replies first\n' % argv[0])
        return 1
    if doc.get('format') != 'wag-route-replies/2':
        sys.stderr.write('%s is not a replies file of import_replies.py (wag-route-replies/2)\n' % argv[0])
        return 1
    req = json.load(sys.stdin)
    if sha(req.get('system') or '') != doc.get('system_sha256'):
        sys.stderr.write('the system prompt differs from the one the replies answered (%s): refused\n' % doc.get('system_sha256', '')[:12])
        return 1
    first = next((m['content'] for m in req.get('messages', []) if m.get('role') == 'user'), '')
    cid = claim_id(first)
    if not cid:
        sys.stderr.write('no kialo_claim_id in the request\n')
        return 1
    r = doc['replies'].get(cid)
    if r is None:
        sys.stderr.write('no stored reply for %s\n' % cid)
        return 1
    if sha(first) != r.get('prompt_sha256'):
        sys.stderr.write('the prompt for %s differs from the one its reply answered: refused\n' % cid)
        return 1
    sys.stdout.write(json.dumps({'text': r['text'], 'model': r.get('model', '')}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
