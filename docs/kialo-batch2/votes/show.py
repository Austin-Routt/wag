"""Show a voter what one ballot is about, in two passes (VOTERS.md).

    python3 show.py PACKAGE_DIR CLAIM_ID --blind     the first pass: the claim and its context (its parent, ancestors,
                                                    siblings and replies), and nothing of the gold
    python3 show.py PACKAGE_DIR CLAIM_ID             the second pass: the gold's codings of the claims it may target,
                                                    the gold's values on the ballot, its record and the schemes it names
    python3 show.py PACKAGE_DIR --list [BATCH]       the ballots (of one batch file, ballots-BATCH.json, if given)
    python3 show.py PACKAGE_DIR --claim CLAIM_ID --second-pass
                                                    the gold's coding of another claim (a sibling, say); second pass
                                                    only, since it shows the gold
    python3 show.py PACKAGE_DIR --scheme SCHEME_ID   a scheme of walton.yml, in English, with its critical questions
    python3 show.py PACKAGE_DIR --schemes            every scheme of walton.yml, by id and title
    python3 show.py PACKAGE_DIR --decision D096      a decision the guidelines or the gold's records cite
    python3 show.py PACKAGE_DIR --rule-cases         the constructed worked cases of guidelines §3.1

It reads only the package's files and needs nothing beyond Python 3's standard library.
"""
import json
import os
import re
import sys


def load(folder, name):
    with open(os.path.join(folder, name), encoding='utf-8') as fh:
        return json.load(fh)


class Package:
    def __init__(self, folder):
        self.folder = folder
        self.ballots = load(folder, 'ballots.json')
        self.draft = {it['kialo_claim_id']: it for it in load(folder, 'draft.json')['items']}
        self.items = {it['kialo_claim_id']: it for it in load(folder, 'items.json')['items']}
        self.walton = load(folder, 'walton-schemes.json')
        self.questions = load(folder, 'questions.json')['schemes']
        self.by_id = {b['kialo_claim_id']: b for b in self.ballots['ballots']}
        if os.path.exists(os.path.join(folder, 'gold-values.json')):     # the values, apart since version 2
            for cid, fields in load(folder, 'gold-values.json')['values'].items():
                if cid in self.by_id:
                    self.by_id[cid]['fields'] = fields
        opt = lambda n, k: load(folder, n)[k] if os.path.exists(os.path.join(folder, n)) else {}
        self.decisions = opt('decisions-cited.json', 'decisions')
        self.rule_cases = opt('rule-cases-constructed.json', 'cases')

    def text(self, cid):
        it = self.items.get(cid)
        return it['text'] if it else '(not among the items)'

    def english(self, formula):
        """The walton.yml English template of a formula, its arguments put in."""
        neg = formula.startswith('¬')
        f = formula[1:] if neg else formula
        m = re.match(r'^([a-z_0-9]+)\((.*)\)$', f)
        if not m:
            return ''
        args = [a.strip() for a in split_args(m.group(2))]
        t = self.walton['language'].get(f'{m.group(1)}/{len(args)}')
        if not t:
            return ''
        k = iter(args)

        def put(x):
            if x.group(1):
                i = int(x.group(1)) - 1
                return args[i] if i < len(args) else '?'
            return next(k, '?')
        s = re.sub(r'%(?:\[(\d+)\])?s', put, t).strip()
        return ('NOT: ' + s) if neg else s


def split_args(s):
    out, depth, cur = [], 0, ''
    for ch in s:
        if ch == ',' and depth == 0:
            out.append(cur)
            cur = ''
            continue
        depth += ch == '('
        depth -= ch == ')'
        cur += ch
    if cur.strip():
        out.append(cur)
    return out


def coding(p, cid, indent='  '):
    """The gold's coding of a claim: its instances, with every premise and conclusion formula."""
    it = p.draft.get(cid)
    if it is None:
        return [f'{indent}(no gold record for {cid})']
    out = []
    for inst in it.get('instances') or []:
        s = inst.get('scheme') or {}
        out.append(f"{indent}{inst['id']}{' (primary)' if inst.get('primary') else ''}: scheme {s.get('walton_id')}"
                   f"{' (book ' + s['compendium'] + ')' if s.get('compendium') else ''}, fit {s.get('fit')}")
        if inst.get('bindings'):
            out.append(f"{indent}  bindings: " + ', '.join(f'{k}={v}' for k, v in inst['bindings'].items()))
        for pr in inst.get('premises') or []:
            out.append(f"{indent}  {pr.get('role')}: {pr.get('formula')}   [{pr.get('status')}]")
            if pr.get('en'):
                out.append(f"{indent}      {pr['en']}")
        c = inst.get('conclusion') or {}
        out.append(f"{indent}  conclusion: {c.get('formula')}")
        if c.get('en'):
            out.append(f"{indent}      {c['en']}")
    return out


def context(p, cid):
    b = p.by_id[cid]
    out = [f'== {cid}', f'Claim: {b["claim"]}']
    for par in b.get('kialo_parents') or []:
        out.append(f"Kialo files it as a {par.get('relation')} of {par.get('claim_id')}: {p.text(par.get('claim_id'))}")
    if not b.get('kialo_parents'):
        out.append('It is the thesis of the discussion (no Kialo parent).')
    anc = b.get('ancestors') or []
    if anc:
        out.append('Its ancestors, nearest first (each with how its child relates to it):')
        for a in anc:
            out.append(f"  {a.get('claim_id')} ({a.get('relation_of_child')} below it): {a.get('text')}")
    k = p.items.get(cid) or {}
    sib = [s for s in (k.get('siblings') or [])]
    if sib:
        out.append('Its siblings (same Kialo parent):')
        for s in sib:
            sid = s.get('claim_id') if isinstance(s, dict) else s
            rel = s.get('relation') if isinstance(s, dict) else ''
            out.append(f"  {sid} {rel}: {s.get('text') if isinstance(s, dict) and s.get('text') else p.text(sid)}")
    ch = k.get('children') or []
    if ch:
        out.append('Its replies (children):')
        for s in ch:
            sid = s.get('claim_id') if isinstance(s, dict) else s
            rel = s.get('relation') if isinstance(s, dict) else ''
            out.append(f"  {sid} {rel}: {s.get('text') if isinstance(s, dict) and s.get('text') else p.text(sid)}")
    out.append('')
    out.append('Fields on this ballot: ' + ', '.join(b['fields']))
    for f, why in (b.get('left_out_why') or {f: 'the gold leaves the relation unresolved (D102)'
                                            for f in b.get('left_out') or []}).items():
        out.append(f'Not on the ballot: {f} ({why})')
    if b.get('verified_by_a_person'):
        out.append('A person has verified this item: vote on it all the same.')
    return out


def scheme_text(p, sid):
    s = p.walton['schemes'].get(sid)
    if s is None:
        return [f'(no scheme {sid} in walton.yml)']
    out = [f"scheme {sid}: {s.get('title')}   variables {', '.join(s.get('variables') or [])}"]
    for part in ('premises', 'assumptions', 'exceptions', 'conclusions'):
        for f in s.get(part) or []:
            out.append(f'  {part[:-1]}: {f}')
            e = p.english(f)
            if e:
                out.append(f'      {e}')
    q = p.questions.get(sid)
    if q:
        if q.get('book'):
            out.append('  book entries: ' + ', '.join(f"{b['entry']} ({b['match']})" for b in q['book']))
        for kind in ('questions', 'game'):
            for x in q.get(kind) or []:
                at = '; '.join(f'{f} [{part}]' for f, part in x.get('at') or []) or 'the inference as a whole'
                out.append(f"  {'book' if kind == 'questions' else 'game'} question {x['q']}: at {at}")
    else:
        out.append('  no critical question of the book or the game')
    return out


def target_codings(p, cid):
    """The gold's codings of the claims a claim may target: its Kialo parents and ancestors, and its actual target."""
    b = p.by_id[cid]
    t = ((p.draft[cid].get('target') or {}).get('actual') or {}).get('claim')
    ids = [par.get('claim_id') for par in b.get('kialo_parents') or []] + [a.get('claim_id') for a in b.get('ancestors') or []]
    out = []
    for x in dict.fromkeys(i for i in ids + [t] if i):
        out.append(f'-- {x}: {p.text(x)}')
        out += coding(p, x, '  ')
    return out


def show_value(f, v):
    """A ballot value as the replies write it: - for none; a target as claim | instance | part | formula."""
    if f == 'target':
        return '-' if not v or not v.get('claim') else ' | '.join(v.get(k) or '' for k in ('claim', 'instance', 'part', 'formula'))
    return '-' if f == 'cq' and v in ('', None) else str(v)


def gold(p, cid):
    b = p.by_id[cid]
    it = p.draft[cid]
    out = ['', '== The gold\'s codings of the claims it may target (its Kialo parents, ancestors and actual target):']
    out += target_codings(p, cid)
    out += ['', '== The gold\'s values on this ballot (vote on each; - is "none"):']
    for f, x in b['fields'].items():
        out.append(f'  {f}: {show_value(f, x["value"])}')
    t = b['fields'].get('target') or {}
    for i, r in enumerate(t.get('accepted_readings') or [], 1):
        out.append(f"  also right (D115), reading {i}: target {show_value('target', r)}"
                   + (f"; cq {show_value('cq', r.get('cq'))} (a reading's target and cq go together)" if 'cq' in r else ''))
    out.append('')
    out.append('== The gold\'s record of this claim (its drafter\'s reasons included):')
    out += coding(p, cid, '  ')
    for inst in it.get('instances') or []:
        s = inst.get('scheme') or {}
        if s.get('description'):
            out.append(f"  {inst['id']} description: {s['description']}")
        for a in s.get('alternatives') or []:
            out.append(f"  {inst['id']} not {a.get('walton_id')}: {a.get('why_not')}")
    r = it.get('role') or {}
    out.append(f"  role: {r.get('kind')}, polarity {r.get('polarity')}, cq {r.get('cq')}")
    t = it.get('target') or {}
    out.append(f"  target: {json.dumps(t.get('actual'), ensure_ascii=False)}")
    for c in it.get('challenges') or []:
        out.append(f"  open to: {c.get('type')} {c.get('cq') or ''} at {c.get('formula')}: {c.get('note') or ''}")
    n = (it.get('notes') or {}).get('text')
    if n:
        out.append(f'  notes: {n}')
    names = []
    for inst in it.get('instances') or []:
        s = inst.get('scheme') or {}
        names.append(s.get('walton_id'))
        names += [a.get('walton_id') for a in s.get('alternatives') or []]
    ta = (t.get('actual') or {})
    if ta.get('instance') and ta.get('claim') in p.draft:
        for inst in p.draft[ta['claim']].get('instances') or []:
            if inst['id'] == ta['instance']:
                names.append((inst.get('scheme') or {}).get('walton_id'))
    out.append('')
    out.append('== The schemes it names (its own, the alternatives it rejects, its target\'s):')
    for n in dict.fromkeys(x for x in names if x and x not in ('none', 'other')):
        out += scheme_text(p, n)
    return out


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    p = Package(argv[0])
    a = argv[1]
    if a == '--list':
        src = p.ballots if len(argv) < 3 else load(argv[0], f'ballots-{argv[2]}.json')
        for b in src['ballots']:
            print(f"{b['kialo_claim_id']}\t{len(b['fields'])} fields\t{b['claim'][:90]}")
        return 0
    if a == '--schemes':
        for sid, s in sorted(p.walton['schemes'].items()):
            print(f"{sid}\t{s.get('title')}")
        return 0
    if a == '--decision':
        d = p.decisions.get(argv[2])
        print(f"{argv[2]} {d['title']} ({d['decided']}): {d['decision']}" if d else f'{argv[2]} is not cited')
        return 0
    if a == '--rule-cases':
        print(json.dumps(p.rule_cases, indent=1, ensure_ascii=False))
        return 0
    if a == '--scheme':
        print('\n'.join(scheme_text(p, argv[2])))
        return 0
    if a == '--claim':
        if '--second-pass' not in argv[3:]:
            print('--claim shows the gold: it is for the second pass only (add --second-pass)')
            return 1
        print(f'{argv[2]}: {p.text(argv[2])}')
        print('\n'.join(coding(p, argv[2])))
        return 0
    if a not in p.by_id:
        print(f'{a} is not a ballot')
        return 1
    out = context(p, a)
    if '--blind' not in argv[2:]:
        out += gold(p, a)
    else:
        out.append('')
        out.append('(first pass: decide your own values for the fields above before you run this without --blind)')
    print('\n'.join(out))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
