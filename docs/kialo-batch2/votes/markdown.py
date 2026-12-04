"""The voters' package as two Markdown files, for voters who can read only Markdown (D137).

    python3 -I markdown.py PACKAGE_DIR OUT_DIR

Writes OUT_DIR/WAG-gold-vote-part-1.md and OUT_DIR/WAG-gold-vote-part-2.md from the package's own files, with the
same texts show.py prints:
- Part 1: how the vote works, the reply's format, the guidelines verbatim, every claim in order with its context and
  the codings of the claims it may target (show.py --blind), and the reference files (the case, the lexicon, the
  scheme families, every walton.yml scheme in English with its critical questions, the game's files).
- Part 2: what a vote means, the reply's format, and for every claim the gold's values and the drafter's record
  (show.py's second pass).

The owner sends Part 2 only after the voter's reply to Part 1: the first pass is then blind by construction.
votes_from_md.py turns the two replies into a votes file that check_votes.py checks.
"""
import json
import os
import sys
sys.dont_write_bytecode = True  # no __pycache__ beside show.py: the tree stays clean

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import show  # noqa: E402

FIELD_FORMS = {
    'scheme': 'a walton.yml id (Part 1, C.4), or none, or other',
    'fit': 'explicit, reconstructed, fragment or none',
    'role': 'a role kind of guidelines §2 item 4 (as its later sections refine them), or none',
    'polarity': 'for, against or none',
    'cq': 'a question as C.4 names it (a book label such as 28 CQ1, a game id such as CQ:likelihood), or - for none',
    'target': 'claim | instance | part | formula, or - for none',
}


def read(folder, name):
    with open(os.path.join(folder, name), encoding='utf-8') as fh:
        return fh.read()


def fence(text, lang=''):
    n = 3
    while '`' * n in text:
        n += 1
    return f"{'`' * n}{lang}\n{text.rstrip()}\n{'`' * n}"


def header(p, part):
    b = p.ballots
    return [f'# WAG gold vote, part {part} of 2',
            '',
            f"Package `{b.get('package_id')}`, {len(b['ballots'])} claims of the Kialo discussion "
            '"Should Governments Put A Tax On Meat?" (kialo-13292). Made from the same files as the voters\' zip '
            '(the pins are at the end of Part 1); a vote made from these two files counts as one made with the zip.',
            '']


def reply_one(p):
    return ['## Your reply to Part 1',
            '',
            'Reply with plain text in this form: a head, then one block per claim, in the order of section A, with a '
            'line for each field its ballot lists. Write your own values, decided from Part 1 alone.',
            '',
            fence('voter: YOUR-NAME (unique to you, say gpt-A)\nmodel: THE EXACT MODEL NAME (or "person")\n'
                  f"provider: THE PROVIDER (say openai; a person writes person)\npackage: {p.ballots.get('package_id')}\n\n"
                  '### 13292.13\nscheme: none\nfit: none\nrole: premise_attack\npolarity: against\ncq: -\n'
                  'target: 13292.1 | 13292.1#2 | premise | would_bring_about(tax_meat,meat_production_and_consumption_harm_environment,reduced_meat_consumption)'),
            '',
            'The forms of the values:',
            ''] + [f'- `{f}`: {form}' for f, form in FIELD_FORMS.items()] + [
            '',
            'The example only shows the form; it is not a hint. A target names the claim, the id of one of its '
            'instances as section A prints them (13292.1#2), the part (conclusion, premise, exception or inference) '
            'and the formula as the instance writes it.',
            '']


def how_it_works():
    return ['## How this vote works',
            '',
            '- The gold is a drafted coding of each claim as an instance of a Walton argumentation scheme. You check '
            'it in two steps. **Step 1 (this file):** read the guidelines (section B), then code every claim of section '
            'A yourself, in order, and send your reply (below). **Step 2:** you then receive Part 2, which shows the '
            'gold\'s values, and you vote on each.',
            '- Your votes are combined with other voters\' by a Bayesian model (Dawid and Skene\'s) that learns how '
            'often each voter is right; a person audits a sample and every field the model is unsure of. The gold '
            'becomes the reference the WAG game is measured against, so a wrong value accepted is the costliest error.',
            '- **Keep your vote independent.** Use only these two files. Do not search the web or elsewhere for this '
            'discussion\'s annotation, its gold or the WAG project, and do not discuss the claims with another voter '
            'before every vote is sent. Sub-agents of one model vote alone and never see each other\'s work.',
            '',
            '| Field | What it is |',
            '|---|---|',
            '| `scheme` | The `walton.yml` id of the claim\'s primary instance; `none` if no scheme applies; `other` for a real inference that fits no scheme. |',
            '| `fit` | `explicit`, `reconstructed`, `fragment` or `none` (§2 item 2). |',
            '| `role` | What the move does in the discussion (§2 item 4, §3, §5). |',
            '| `polarity` | `for` or `against` its actual target, or `none`. |',
            '| `cq` | The critical question the claim answers when its role is `cq_answer`; none for every other role. |',
            '| `target` | What the claim actually attacks or supports (§2 item 5): the claim, which of its instances, the part and the formula. |',
            '',
            'A field the gold leaves unresolved (decision D102) is not on the ballot.',
            '']


def claims_blind(p):
    out = ['## A. The claims, in order',
           '',
           'Code each claim before you read on: decide your own value for every field its ballot lists, from the '
           'claim, its context and the guidelines. A claim\'s possible targets are shown with the gold\'s coding of '
           'them (the claims above it, which you have coded by then): a target names one of their instances.',
           '']
    shown = {}
    for b in p.ballots['ballots']:
        cid = b['kialo_claim_id']
        out.append(f'### {cid}')
        out.append('')
        out.append(f'**Claim:** {b["claim"]}')
        out.append('')
        for par in b.get('kialo_parents') or []:
            out.append(f"- Kialo files it as a **{par.get('relation')}** of {par.get('claim_id')}: "
                       f"{p.text(par.get('claim_id'))}")
        if not b.get('kialo_parents'):
            out.append('- It is the thesis of the discussion (no Kialo parent).')
        anc = b.get('ancestors') or []
        if anc:
            out.append('- Its ancestors, nearest first: ' + '; '.join(
                f"{a.get('claim_id')} ({a.get('relation_of_child')} below it) \"{a.get('text')}\"" for a in anc))
        k = p.items.get(cid) or {}
        for label, key in (('Its siblings (same Kialo parent)', 'siblings'), ('Its replies', 'children')):
            xs = k.get(key) or []
            if xs:
                out.append(f'- {label}:')
                for s in xs:
                    out.append(f"  - {s.get('claim_id')} ({s.get('relation')}): {s.get('text') or p.text(s.get('claim_id'))}")
        targets = [par.get('claim_id') for par in b.get('kialo_parents') or []] + [a.get('claim_id') for a in anc]
        for t in dict.fromkeys(x for x in targets if x):
            if t in shown:
                out.append(f'- The gold\'s coding of {t}, a possible target: under claim {shown[t]} above.')
                continue
            shown[t] = cid
            out.append('')
            out.append(f'The gold\'s coding of **{t}**, a possible target ("{p.text(t)}"):')
            out.append('')
            out.append(fence('\n'.join(show.coding(p, t, ''))))
        out.append('')
        out.append('**Code:** ' + ', '.join(f'`{f}`' for f in b['fields'])
                   + (f" (left out, D102: {', '.join(b['left_out'])})" if b.get('left_out') else ''))
        out.append('')
    out.append('For a target that is a sibling or another claim not shown with it, code the target as best you can '
               'from the claim\'s words; Part 2 prints the coding of every claim the gold targets.')
    out.append('')
    return out


def reference(p, folder):
    out = ['## C. Reference', '']
    out += ['### C.1 The case (`case.json`)', '', fence(read(folder, 'case.json'), 'json'), '']
    out += ['### C.2 The shared vocabulary (`lexicon.json`)', '', fence(read(folder, 'lexicon.json'), 'json'), '']
    fam = json.loads(read(folder, 'families.json'))
    out += ['### C.3 Scheme families (`families.json`)', '', fam.get('_note', ''), '']
    for f in fam['families']:
        out.append(f"- **{f['id']} {f['name']}** (generic: `{f.get('generic')}`): " + '; '.join(
            f"`{m['scheme']}` {m.get('relation')}" + (f" ({m['compendium']})" if m.get('compendium') else '')
            + (f": {m['note']}" if m.get('note') else '') for m in f.get('members') or []))
    out.append('')
    out += ['### C.4 The schemes of `walton.yml`, in English, with their critical questions', '',
            'Each scheme with its premises, assumptions, exceptions and conclusions (formulas and English), the book\'s '
            'entries it formalizes, and its critical questions as `questions.json` gives them: a question "at" a '
            'formula is about that premise, assumption or exception (§5 item 3).', '']
    for sid in sorted(p.walton['schemes']):
        out.append(f'#### {sid}')
        out.append('')
        out.append(fence('\n'.join(show.scheme_text(p, sid))))
        out.append('')
    out += ['### C.5 What the game can play (verbatim)', '']
    for name in ('core.yml', 'schemes.json', 'critical_questions.json', 'edges.json'):
        out += [f'#### `{name}`', '', fence(read(folder, name), 'yaml' if name.endswith('.yml') else 'json'), '']
    out += ['### C.6 The package\'s pins', '', 'The sha256 of each file the package was made from:', '']
    out += [f'- `{k}`: `{v}`' for k, v in sorted(p.ballots['pins'].items())]
    out.append('')
    return out


def reply_two(p):
    return ['## Your reply to Part 2',
            '',
            'Reply with plain text in this form: the same head as Part 1\'s, then one block per claim, in order, with a '
            'vote for each field its ballot lists:',
            '',
            fence('voter: YOUR-NAME\nmodel: THE EXACT MODEL NAME\nprovider: THE PROVIDER\n'
                  f"package: {p.ballots.get('package_id')}\n\n"
                  '### 13292.13\nscheme: accept\nfit: accept\nrole: reject | rebuttal | the claim argues against the '
                  'conclusion, not a premise (§2 item 4)\npolarity: accept\ncq: abstain | the question depends on the '
                  'role I rejected\ntarget: reject | 13292.1 | 13292.1#1 | conclusion | should_be_performed(tax_meat) | '
                  'it denies the thesis itself'),
            '',
            '- `accept`, or `reject | YOUR VALUE | WHY`, or `abstain | WHY`.',
            '- A rejected target gives its four parts: `reject | claim | instance | part | formula | WHY`.',
            '- For `cq`, `-` is the value "no question".',
            '- The example shows only the form; it is not a hint.',
            '']


def meaning():
    return ['## What a vote means',
            '',
            '- **accept**: the gold\'s value is one the guidelines allow for this claim in its context: a careful '
            'annotator who follows them could give it, and no rule of the guidelines rules it out. It need not be the '
            'value you chose in Part 1: where the guidelines leave two readings open, accept either.',
            '- **reject**: the gold\'s value breaks a rule of the guidelines, misreads the claim or its context, or the '
            'guidelines clearly call for another value (such as the most specific scheme the text supports, §2 '
            'item 2). Give the value you would give and why, in a sentence or two naming the rule (section or '
            'decision) or the claim\'s words.',
            '- **abstain**: you cannot judge the field; say why. Use it rarely: an abstention teaches the model nothing.',
            '- Judge each field on its own, taking the others as the gold codes them: `fit` is the fit of the gold\'s '
            'scheme; `cq` and `target` are judged with the gold\'s role; the target\'s instance and formula are the '
            'gold\'s coding of the target claim. A target with further readings the gold also accepts (D115) is right '
            'if the gold\'s value or one of them is.',
            '- Keep Part 1 open: its guidelines (B) and reference (C) apply here.',
            '']


def claims_gold(p):
    out = ['## The claims, with the gold\'s values', '']
    for b in p.ballots['ballots']:
        cid = b['kialo_claim_id']
        out.append(f'### {cid}')
        out.append('')
        out.append(f'**Claim:** {b["claim"]}')
        out.append('')
        lines = show.gold(p, cid)
        cut = next((i for i, x in enumerate(lines) if x.startswith('== The schemes it names')), len(lines))
        body = [x for x in lines[:cut] if x.strip()]
        out.append(fence('\n'.join(body)))
        t = ((p.draft[cid].get('target') or {}).get('actual') or {})
        anc = {par.get('claim_id') for par in b.get('kialo_parents') or []} | {a.get('claim_id') for a in b.get('ancestors') or []}
        if t.get('claim') and t['claim'] not in anc:
            out.append('')
            out.append(f"Its target, {t['claim']} (\"{p.text(t['claim'])}\"), is not among its parent and ancestors; its coding:")
            out.append('')
            out.append(fence('\n'.join(show.coding(p, t['claim'], ''))))
        named = []
        for inst in p.draft[cid].get('instances') or []:
            s = inst.get('scheme') or {}
            named.append(s.get('walton_id'))
            named += [a.get('walton_id') for a in s.get('alternatives') or []]
        named = [x for x in dict.fromkeys(named) if x and x not in ('none', 'other')]
        if named:
            out.append('')
            out.append('The schemes it names are in Part 1, C.4: ' + ', '.join(f'`{x}`' for x in named) + '.')
        out.append('')
        out.append('**Vote on:** ' + ', '.join(f'`{f}`' for f in b['fields']))
        out.append('')
    return out


def main(folder, out):
    p = show.Package(folder)
    os.makedirs(out, exist_ok=True)
    one = header(p, 1) + how_it_works() + reply_one(p) + [
        '## B. The guidelines (`guidelines.md`, verbatim)', '',
        'Read them in full before the first claim: sections 2 to 5 decide most codings. Their headings are as '
        'written; section A and C follow after them.', '', '---', '', read(folder, 'guidelines.md').rstrip(), '', '---',
        ''] + claims_blind(p) + reference(p, folder)
    two = header(p, 2) + ['**Read this only after you have sent your reply to Part 1.**', ''] + meaning() + \
        reply_two(p) + claims_gold(p)
    paths = []
    for n, lines in ((1, one), (2, two)):
        path = os.path.join(out, f'WAG-gold-vote-part-{n}.md')
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(lines) + '\n')
        paths.append(path)
    for path in paths:
        size = os.path.getsize(path)
        print(f'{path}: {size // 1024} KB, about {size // 4000}k tokens')


if __name__ == '__main__':
    main(*sys.argv[1:3])
