"""The relay for the package and Markdown routes: `wag-llm annotate` calls it as a "command" provider.

    profile: {"name": NAME, "provider": "command", "model": MODEL,
              "command": ["python3", "-I", "relay.py", ["--reviewer", NAME,] "REPLIES.json", "MORE.json", ...]}

It reads the request on standard input (docs/llm.md: the command provider), finds the claim's
kialo_claim_id in the first user message, and prints the reply stored for that claim. As a run's reviewer, it
serves reviews read back from `wag-llm prompts --review`'s kits the same way. So a reply
made in a chat or by an agent goes through the same parser, checks and run folder as an API reply.

**Several replies files** (revision 3). A request is served from the files whose system_sha256 is the sha256 of the
request's system prompt. So one profile serves a reviewer's own reading of a claim (the annotators' system prompt) and
its review (the reviewer's), each read back from its own kit. Two files of one system prompt that answer a claim
differently are refused as ambiguous, as import_replies.py refuses a claim answered twice differently.

**A reviewer's relay** (R3.1; the reviews of revision 3: A E4; verifier V2's own_misattributed.py). With --reviewer
NAME, the profile of the run's reviewer NAME, every replies file must hold NAME's replies (its annotator's name, as
import_replies.py --name records it), or every request is refused: the drafter's replies named in the reviewer's profile
were served as the reviewer's own reading, and the run took that reading as the reviewer's.

A reply is served only for the prompts it answered, and only as it was imported:
- the request's system prompt must have the sha256 its replies file records, and its first user message the sha256
  recorded with the claim's reply (import_replies.py binds them from the kit the reply answered);
- the stored text must still have the sha256 stored with it (revision 3; the review of revision 2: D's patch 0001,
  A W2, C E1). Go's parser then checks that the reply is the claim's (its kialo_claim_id);
- the replies file must record its kit, or "kit": null (--no-kit). A file read before revision 3 bound its replies to
  whatever prompts were given at import, and is refused: read its replies again.
A changed instrument or a changed claim is refused, not answered with an old reply, and so is an edited reply. A claim
with no stored reply, or a refused one, exits 1, which the run records as a failure.

The relay answers from the first user message only. Go sends a second only to repair a reply it could not read; the
same stored reply comes back, and the claim is recorded as a bad reply (the review of revision 2, B E3 and its verifier).
"""
import hashlib, json, re, sys

sha = lambda s: hashlib.sha256(s.encode('utf-8')).hexdigest()


def claim_id(text):
    """The claim's id: from the item block after "Annotate this claim:" (an annotation) or "The claim:" (a review),
    else the first one named."""
    tail = text.split('Annotate this claim:', 1)[-1] if 'Annotate this claim:' in text else text.split('The claim:', 1)[-1]
    ids = re.findall(r'"kialo_claim_id":\s*"([^"]+)"', tail) or re.findall(r'"kialo_claim_id":\s*"([^"]+)"', text)
    return ids[0] if ids else None


def replies_file(path):
    """A replies file of import_replies.py, or the reason it cannot be served from."""
    try:
        with open(path, encoding='utf-8') as f:
            doc = json.load(f)
    except OSError:
        return None, 'no replies file %s yet: import the replies first' % path
    except ValueError as e:
        return None, '%s cannot be read: %s' % (path, e)
    if not isinstance(doc, dict) or doc.get('format') != 'wag-route-replies/2':
        return None, '%s is not a replies file of import_replies.py (wag-route-replies/2)' % path
    if 'kit' not in doc:
        return None, ('%s records no kit: it was read before replies were bound to the kit they answered (revision 3). '
                      'Read its replies again, with --kit KIT_DIR (or --no-kit)' % path)
    return doc, None


def main(argv):
    reviewer = None
    if '--reviewer' in argv:
        i = argv.index('--reviewer')
        reviewer, argv = (argv[i + 1] if i + 1 < len(argv) else ''), argv[:i] + argv[i + 2:]
    if not argv or reviewer == '':
        sys.stderr.write('usage: relay.py [--reviewer NAME] REPLIES.json [MORE.json ...]\n')
        return 1
    docs = []
    for path in argv:
        doc, why = replies_file(path)
        if why:
            sys.stderr.write(why + '\n')
            return 1
        who = (doc.get('annotator') or {}).get('name') if isinstance(doc.get('annotator'), dict) else None
        if reviewer is not None and who != reviewer:
            sys.stderr.write('%s holds the replies of %r, not of the reviewer %s: a reviewer\'s relay (--reviewer) serves only the '
                             'reviewer\'s own replies, its own reading and its review. Import the reviewer\'s replies with '
                             'import_replies.py --name %s\n' % (path, who, reviewer, reviewer))
            return 1
        docs.append((path, doc))
    req = json.load(sys.stdin)
    system = sha(req.get('system') or '')
    mine = [(path, doc) for path, doc in docs if doc.get('system_sha256') == system]
    if not mine:
        sys.stderr.write('the system prompt differs from the one the replies answered (%s): refused\n'
                         % ', '.join(str(doc.get('system_sha256', ''))[:12] for _, doc in docs))
        return 1
    first = next((m['content'] for m in req.get('messages', []) if m.get('role') == 'user'), '')
    cid = claim_id(first)
    if not cid:
        sys.stderr.write('no kialo_claim_id in the request\n')
        return 1
    found = [r for _, doc in mine for r in [(doc.get('replies') or {}).get(cid)] if r is not None]
    if not found:
        sys.stderr.write('no stored reply for %s\n' % cid)
        return 1
    answered = [r for r in found if sha(first) == r.get('prompt_sha256')]
    if not answered:
        sys.stderr.write('the prompt for %s differs from the one its reply answered: refused\n' % cid)
        return 1
    if len({r.get('text') for r in answered}) > 1:
        sys.stderr.write('%d replies files answer %s differently: refused as ambiguous\n' % (len(answered), cid))
        return 1
    r = answered[0]
    text = r.get('text')
    if not isinstance(text, str) or sha(text) != r.get('sha256'):
        sys.stderr.write('the stored reply for %s does not match its digest (sha256): it was changed after import, and is refused\n' % cid)
        return 1
    sys.stdout.write(json.dumps({'text': text, 'model': r.get('model', '')}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
