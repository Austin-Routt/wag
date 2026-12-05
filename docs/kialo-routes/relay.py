"""The relay for the package and Markdown routes: `wag-llm annotate` calls it as a "command" provider.

    profile: {"name": NAME, "provider": "command", "model": MODEL, "command": ["python3", "-I", "relay.py", "replies.json"]}

It reads the request on standard input (docs/llm.md: the command provider), finds the claim's
kialo_claim_id in the first user message, and prints the reply stored for that claim. So a reply
made in a chat or by an agent goes through the same parser, checks and run folder as an API
reply. A claim with no stored reply exits 1, which the run records as a failure.
"""
import json, re, sys


def main(argv):
    replies = json.load(open(argv[0], encoding='utf-8'))['replies']
    req = json.load(sys.stdin)
    first = next((m['content'] for m in req.get('messages', []) if m.get('role') == 'user'), '')
    ids = re.findall(r'"kialo_claim_id":\s*"([^"]+)"', first)
    if not ids:
        sys.stderr.write('no kialo_claim_id in the request\n')
        return 1
    cid = ids[0]
    if cid not in replies:
        sys.stderr.write('no stored reply for %s\n' % cid)
        return 1
    sys.stdout.write(json.dumps({'text': replies[cid]['text'], 'model': replies[cid].get('model', '')}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
