"""Turn a voter's two plain-text replies to the Markdown package (markdown.py) into a votes file, and check it.

    python3 -I votes_from_md.py BALLOTS_JSON REPLY_1 REPLY_2 OUT_JSON

REPLY_1 holds the voter's own values (its first pass), REPLY_2 its votes, each in the form the parts give: a head
(voter, model, provider, package), then a block per claim ("### 13292.13") with a line per field. The package named
in the replies must be the ballots'. The votes file is written only if check_votes.py finds nothing wrong.
"""
import json
import os
import re
import sys
sys.dont_write_bytecode = True  # no __pycache__ beside check_votes.py: the tree stays clean

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_votes  # noqa: E402

FIELDS = ('scheme', 'fit', 'role', 'polarity', 'cq', 'target')
HEAD = re.compile(r'^\s*(voter|model|provider|package)\s*:\s*(.*?)\s*$', re.I)
BLOCK = re.compile(r'^\s*#{2,4}\s*`?(\d+\.\d+)`?\b')
LINE = re.compile(r'^\s*(?:[-*]\s*)?`?(scheme|fit|role|polarity|cq|target|note)`?\s*:\s*(.*?)\s*$', re.I)
NONE_TARGET = {'claim': None, 'instance': None, 'part': None, 'formula': None}


def clean(x):
    return x.strip().strip('`').strip()


def parse(text):
    """The head and the blocks of a reply: ({key: value}, {claim: {field: raw value}}, [errors])."""
    head, blocks, errors, cur = {}, {}, [], None
    for n, line in enumerate(text.splitlines(), 1):
        m = BLOCK.match(line)
        if m:
            cur = m.group(1)
            if cur in blocks:
                errors.append(f'line {n}: {cur} twice')
            blocks[cur] = {}
            continue
        if cur is None:
            h = HEAD.match(line)
            if h:
                head[h.group(1).lower()] = clean(h.group(2))
            continue
        f = LINE.match(line)
        if f:
            k = f.group(1).lower()
            if k in blocks[cur]:
                errors.append(f'line {n}: {cur} {k} twice')
            blocks[cur][k] = f.group(2)
    return head, blocks, errors


def value(field, parts, first_pass=False):
    """A field's value from its parts (a target has four: claim | instance | part | formula; in the first pass, which
    shows no instance, three: claim | part | the formula or the words of what it targets); the parts it used."""
    if field == 'target':
        if len(parts) >= 1 and clean(parts[0]).lower() in ('-', 'none', ''):
            return ('-' if first_pass else dict(NONE_TARGET)), 1
        if first_pass:
            if len(parts) == 3:
                c, p, f = (clean(x) for x in parts)
                return {'claim': c, 'part': p, 'formula': f}, 3
            if len(parts) != 4:
                raise ValueError('a first-pass target is claim | part | formula or words')
        if len(parts) < 4:
            raise ValueError('a target needs claim | instance | part | formula')
        c, i, p, f = (clean(x) for x in parts[:4])
        return {'claim': c, 'instance': i, 'part': p, 'formula': f}, 4
    v = clean(parts[0]) if parts else ''
    if field == 'cq' and v.lower() in ('-', 'none', ''):
        v = ''
    return v, 1


def own_values(blocks, ballots):
    out, errors = {}, []
    for cid, fields in blocks.items():
        out[cid] = {}
        for f, raw in fields.items():
            if f == 'note':
                continue
            try:
                out[cid][f], _ = value(f, raw.split('|'), first_pass=True)
            except ValueError as e:
                errors.append(f'{cid} {f}: {e}')
    return out, errors


def vote(field, raw):
    parts = raw.split('|')
    v = clean(parts[0]).lower()
    if v == 'accept':
        return {'vote': 'accept'}
    if v == 'abstain':
        return {'vote': 'abstain', 'why': '|'.join(parts[1:]).strip()}
    if v in ('reject', 'reservation'):
        x, used = value(field, parts[1:])
        return {'vote': v, 'value': x, 'why': '|'.join(parts[1 + used:]).strip()}
    raise ValueError(f'"{v}" is not accept, reservation, reject or abstain')


def build(ballots, reply1, reply2, folder=None, partial=False, voter=None):
    """partial: the replies cover only some ballots (a reader that cut the parts short); voter: the voter as the owner
    records it ({name, model, provider}), which replaces the replies' head (a model's report of itself is kept as
    voter.self_reported, since models misreport who they are)."""
    h1, b1, e1 = parse(reply1)
    h2, b2, e2 = parse(reply2)
    errors = [f'reply 1: {e}' for e in e1] + [f'reply 2: {e}' for e in e2]
    pid = ballots.get('package_id')
    for name, h in (('reply 1', h1), ('reply 2', h2)):
        if voter:
            continue
        if h.get('package') != pid:
            errors.append(f'{name}: package {h.get("package")!r}, not these ballots\' {pid!r}')
        for k in ('voter', 'model', 'provider'):
            if not h.get(k):
                errors.append(f'{name}: no {k}')
    if not voter and any(h1.get(k) != h2.get(k) for k in ('voter', 'model', 'provider')):
        errors.append('the two replies name different voters')
    own, oe = own_values(b1, ballots)
    errors += [f'reply 1: {e}' for e in oe]
    items = []
    for b in ballots['ballots']:
        cid = b['kialo_claim_id']
        if partial and cid not in b2:
            continue
        fields = {}
        note = (b2.get(cid) or {}).get('note') or (b1.get(cid) or {}).get('note')
        for f, raw in (b2.get(cid) or {}).items():
            if f == 'note':
                continue
            try:
                fields[f] = vote(f, raw)
            except ValueError as e:
                errors.append(f'reply 2: {cid} {f}: {e}')
        item = {'kialo_claim_id': cid, 'own': own.get(cid) or {f: None for f in b['fields']}, 'fields': fields}
        if note:
            item['note'] = note
        items.append(item)
    for cid in sorted((set(b1) | set(b2)) - {b['kialo_claim_id'] for b in ballots['ballots']}):
        errors.append(f'{cid} is not a ballot')
    who = dict(voter, drafted=False, via='markdown',
               self_reported={k: h2.get(k) for k in ('voter', 'model', 'provider', 'package')}) if voter else \
        {'name': h2.get('voter'), 'model': h2.get('model'), 'provider': h2.get('provider'), 'drafted': False, 'via': 'markdown'}
    if voter and h2.get('package') not in (None, pid):
        errors.append(f"reply 2: package {h2.get('package')!r}, not these ballots' {pid!r}")
    votes = {'format': 'wag-votes/1', 'voter': who,
             'pins': ballots['pins'], 'items': items}
    ce, counts = check_votes.check(ballots, votes, folder, partial=partial)
    return votes, errors + ce, counts


def to_replies(votes, package_id):
    """A votes file written back as the two replies (for tests, and to show a voter the form)."""
    v = votes['voter']
    head = f"voter: {v['name']}\nmodel: {v['model']}\nprovider: {v['provider']}\npackage: {package_id}\n"

    def show(f, x, first_pass=False):
        if f == 'target':
            if not isinstance(x, dict) or not x.get('claim'):
                return '-'
            keys = ('claim', 'part', 'formula') if first_pass and 'instance' not in x else ('claim', 'instance', 'part', 'formula')
            return ' | '.join(x.get(k) or '' for k in keys)
        return '-' if f == 'cq' and x in ('', None) else str(x)
    one, two = [head], [head]
    for it in votes['items']:
        one.append(f"### {it['kialo_claim_id']}")
        one += [f'{f}: {show(f, x, True)}' for f, x in (it.get('own') or {}).items() if x is not None]
        two.append(f"### {it['kialo_claim_id']}")
        for f, x in it['fields'].items():
            if x['vote'] == 'accept':
                two.append(f'{f}: accept')
            elif x['vote'] == 'abstain':
                two.append(f"{f}: abstain | {x.get('why', '')}")
            else:
                two.append(f"{f}: {x['vote']} | {show(f, x.get('value'))} | {x.get('why', '')}")
        if it.get('note'):
            two.append(f"note: {it['note']}")
    return '\n'.join(one) + '\n', '\n'.join(two) + '\n'


def main(bpath, r1, r2, out):
    ballots = json.load(open(bpath, encoding='utf-8'))
    votes, errors, counts = build(ballots, open(r1, encoding='utf-8').read(), open(r2, encoding='utf-8').read(),
                                  os.path.dirname(os.path.abspath(bpath)))
    if errors:
        print('\n'.join(errors[:200]))
        raise SystemExit(f'{len(errors)} error(s); nothing written')
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(votes, fh, indent=1, ensure_ascii=False)
    missing = len(check_votes.without_first_pass(votes))
    print(f"{out}: {votes['voter']['name']} ({votes['voter']['model']}), {sum(counts.values())} votes: "
          + ', '.join(f'{k} {n}' for k, n in counts.items()) + (f'; {missing} without a first pass' if missing else ''))


if __name__ == '__main__':
    main(*sys.argv[1:5])
