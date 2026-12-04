"""The owner's audit sheet of a vote (D137): every field the vote sends to a person, with the gold's value, why it came,
and what the voters put against it; then the sampled items, every field to check.

    python3 -I audit_sheet.py PACKAGE_DIR CONSENSUS_JSON VOTES_DIR OUT_MD
"""
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True  # no __pycache__ beside the tools: the tree stays clean
import show  # noqa: E402


def text(v):
    return show.show_value('target', v) if isinstance(v, dict) else ('-' if v in ('', None) else str(v))


def main(package, consensus, votes_dir, out):
    p = show.Package(package)
    c = json.load(open(consensus, encoding='utf-8'))
    files = {}
    for n in sorted(os.listdir(votes_dir)):
        if n.endswith('.json') and n not in (c.get('not_counted') or {}):
            files[n[:-5]] = json.load(open(os.path.join(votes_dir, n), encoding='utf-8'))
    prov = {k: v['voter']['provider'] for k, v in files.items()}
    lines = ['# Your audit of the gold\'s second vote (D137)', '',
             f"Package `{p.ballots.get('package_id')}` (draft 4). Voters counted: {', '.join(sorted(files))}, from "
             f"{len(set(prov.values()))} providers ({', '.join(sorted(set(prov.values())))}). "
             'For each field: keep the gold\'s value, keep it and record the other reading as also right (D115), or '
             'change it. Write your decision on the line "Your decision:".', '',
             '## A. The fields the vote sends to you', '']
    for cid, fs in c['items'].items():
        held = [(f, x) for f, x in fs.items() if x['decision'] == 'to a person']
        if not held:
            continue
        b = p.by_id[cid]
        lines += [f'### {cid}', '', f'> {b["claim"]}', '']
        for f, x in held:
            gold = p.by_id[cid]['fields'][f]['value']
            why = []
            if x['rejections']:
                why.append(f"rejected by {', '.join(sorted(x['rejections']))}")
            hv = {k: v for k, v in x['held'].items() if k != 'first passes'}
            if hv:
                why.append(f"{'; '.join(sorted(set(v['vote'] for v in hv.values())))} by {', '.join(sorted(hv))}")
            if 'first passes' in x['held']:
                why.append(x['held']['first passes']['why'])
            lines.append(f"**{f}**, the gold's value `{text(gold)}`: {'; '.join(why)}.")
            alts = collections.Counter()
            for k, v in files.items():
                it = next((i for i in v['items'] if i['kialo_claim_id'] == cid), None)
                if it is None:
                    continue
                o = (it.get('own') or {}).get(f)
                if o is not None and not show_same(f, o, gold):
                    alts[text(o) if not isinstance(o, dict) else f"{o.get('claim')} | {o.get('part')}"] += 1
            if alts:
                lines.append('- Blind first passes that differ: ' + '; '.join(f'`{a}` ({n})' for a, n in alts.most_common(4)))
            for k, r in sorted({**x['rejections'], **hv}.items()):
                lines.append(f"- {k}: `{text(r.get('value'))}`: {str(r.get('why') or '')[:300]}")
            lines += ['', 'Your decision:', '']
    lines += ['## B. The sampled items (random, seed `' + str((c.get('audit_sample') or {}).get('seed')) + '`)', '',
              'Every field of each: is the gold\'s value right? One wrong field stops verification by consensus for the '
              'batch until the cut-offs are recalibrated (D137).', '']
    for cid in (c.get('audit_sample') or {}).get('items') or []:
        b = p.by_id[cid]
        lines += [f'### {cid}', '', f'> {b["claim"]}', '']
        lines += [f'- **{f}**: `{text(x["value"])}`' for f, x in b['fields'].items()]
        lines += ['', 'Your verdict (all right, or which field is wrong):', '']
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(lines) + '\n')
    print(out, sum(1 for l in lines if l.startswith('**')), 'fields,', len((c.get('audit_sample') or {}).get('items') or []),
          'sampled items')


def show_same(f, mine, gold):
    import consensus
    return consensus.same_value(f, mine, gold)


if __name__ == '__main__':
    main(*sys.argv[1:5])
