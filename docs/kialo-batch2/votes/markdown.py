"""The voters' package as three Markdown files, for voters who can read only Markdown (D137, version 2).

    python3 -I markdown.py PACKAGE_DIR OUT_DIR [--max-kb N]

Writes, from the package's own files and with the texts show.py prints:
- WAG-gold-vote-part-1.md: how the vote works, the first reply's form, the guidelines verbatim, and every claim in
  order with its context and nothing of the gold (show.py --blind);
- WAG-gold-vote-reference.md: walton.yml's predicates and schemes with their critical questions, the families, the
  case, the lexicon, the game's questions, the decisions the guidelines and the gold cite, the constructed worked
  cases of §3.1, and the package's pins;
- WAG-gold-vote-part-2.md: what a vote means, the second reply's form, and for every claim the gold's codings of the
  claims it may target, the gold's values and the drafter's record (show.py's second pass).
The owner sends Part 1 and the reference together, and Part 2 only after the voter's reply to Part 1: the first pass
is then blind by construction. votes_from_md.py turns the two replies into a votes file that check_votes.py checks.
The examples of the replies' forms are made up (claim 0.1): no claim of the batch is coded in them.

With --max-kb, each part is cut at its headings into numbered files of at most N KB (a reader that cannot hold a whole
part, as one reviewer's could not, reads them in order): WAG-gold-vote-part-1.1.md, .2, ...
"""
import re
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True  # no __pycache__ beside show.py: the tree stays clean
import show  # noqa: E402

FIELD_FORMS = {
    'scheme': 'a walton.yml id (reference, R2), or none, or other',
    'fit': 'explicit, reconstructed, fragment or none',
    'role': 'independent_pro, independent_con, rebuttal, undercutter, premise_attack, premise_backing, cq_answer, '
            'action_amendment or clarification (guidelines §2 item 4)',
    'polarity': 'for or against its actual target (§5 item 8)',
    'cq': 'a question as R2 names it (a book label such as 28 CQ1, a game id such as CQ:likelihood), or - for none',
    'target': 'in Part 1: claim | part | the formula, or the words of what it targets; in Part 2: claim | instance | '
              'part | formula; - for none',
}
EXAMPLE_HEAD = 'voter: YOUR-NAME\nmodel: THE EXACT MODEL NAME (or "person")\nprovider: THE PROVIDER (a person writes person)\n'


def read(folder, name):
    with open(os.path.join(folder, name), encoding='utf-8') as fh:
        return fh.read()


def fence(text, lang=''):
    n = 3
    while '`' * n in text:
        n += 1
    return f"{'`' * n}{lang}\n{text.rstrip()}\n{'`' * n}"


def header(p, title):
    b = p.ballots
    return [f'# WAG gold vote: {title}', '',
            f"Package `{b.get('package_id')}`: {len(b['ballots'])} claims of the Kialo discussion \"Should Governments "
            'Put A Tax On Meat?" (kialo-13292). Three files: Part 1, the reference, and Part 2, which is sent only after '
            'your reply to Part 1. They are made from the same files as the voters\' zip.', '']


def how_it_works(p):
    named = [b['kialo_claim_id'] for b in p.ballots['ballots'] if b.get('disclosed')]
    return ['## 1. How this vote works', '',
            '- **What you check.** The gold codes each claim as an instance of a Walton argumentation scheme. It was '
            'drafted by a Claude model. You check six fields of each claim\'s coding (the table below), in two steps:',
            '  1. **Part 1** (this file, with the reference file): read the guidelines (section 3), then code every '
            'claim of section 4 yourself, from the claim, its context and the guidelines, and send your reply. Part 1 '
            'shows nothing of the gold.',
            '  2. **Part 2**, sent after that reply: the gold\'s values, the gold\'s codings of the claims each claim '
            'may target, and the drafter\'s record. You vote on each field.',
            '- **What happens to your votes.**',
            '  - A Bayesian model (Dawid and Skene\'s, binary: is the gold\'s value right?) combines them with other '
            'voters\'. It learns how often each voter is right, and gives each field a probability that the gold is '
            'right.',
            '  - A field is verified when that probability is at least 0.99, a voter from a provider other than '
            'Anthropic voted on it, and no voter made a reservation or abstained on it.',
            '  - At 0.05 or below the field is sent back to be redrafted. Every other field, and every field with a '
            'reservation or an abstention, goes to a person.',
            '  - A person also checks a random sample of the verified fields. These probabilities rest on the model\'s '
            'assumptions, among them that voters err independently: they are checked against the person\'s audit, '
            'and are not by themselves a measure of correctness.',
            '- **What the vote does not check.** The six fields only. The premises, bindings, secondary instances and '
            'the rest of each record are checked otherwise (WAG\'s validator and replay tests, and the person).',
            '- **Keep your vote independent.**',
            '  - Use only these three files. Do not search the web or elsewhere for this discussion\'s annotation, its '
            'gold or the WAG project.',
            '  - Do not discuss the claims with another voter before every vote is sent. Several sessions of one '
            'model are one voter, joined by majority, and never see each other\'s work.',
            f'- **Claims the guidelines name.** The guidelines name {len(named)} claims of this batch, some with their '
            'coding, since they were revised from it: ' + ', '.join(named) + '. That is known and allowed for: '
            'the model does not learn how well voters judge from these claims.',
            '', '| Field | What it is |', '|---|---|',
            '| `scheme` | The `walton.yml` id of the claim\'s primary instance; `none` if no scheme applies; `other` for a real inference that fits no scheme. |',
            '| `fit` | `explicit`, `reconstructed`, `fragment` or `none` (§2 item 2). |',
            '| `role` | What the move does in the discussion (§2 item 4, §3, §5). |',
            '| `polarity` | `for` or `against` its actual target (§5 item 8). |',
            '| `cq` | The critical question the claim answers when its role is `cq_answer`; `-` for every other role. |',
            '| `target` | What the claim actually attacks or supports (§2 item 5): the claim, which of its instances, the part and the formula. An assumption is targeted as part `premise`. |',
            '',
            'The thesis has no relation (§4), so only its scheme and fit are on its ballot. A field the gold leaves '
            'unresolved (D102) is not on the ballot.', '']


def reply_one(p):
    return ['## 2. Your reply to Part 1', '',
            'Plain text: a head, then one block per claim of section 4, in order, with a line for each field its ballot '
            'lists, your own values decided from Part 1 alone. A `note:` line in a block is welcome: what you were '
            'unsure of, or another reading you hold possible. The example is made up (claim 0.1 is not in the batch):',
            '',
            fence(EXAMPLE_HEAD + f"package: {p.ballots.get('package_id')}\n\n"
                  '### 0.1\nscheme: positive_consequences\nfit: reconstructed\nrole: independent_pro\npolarity: for\n'
                  'cq: -\ntarget: 0.0 | conclusion | should_be_performed(build_bike_lanes)\n'
                  'note: it could also be read as practical reasoning, if "safer streets" is the goal'),
            '', 'The forms of the values:', ''] + [f'- `{f}`: {form}' for f, form in FIELD_FORMS.items()] + ['']


def claims_blind(p):
    out = ['## 4. The claims, in order', '',
           'Code each claim from its text, its context and the guidelines. Nothing of the gold is shown here. For the '
           'target, name the claim and the part, and give the formula as you would write it, or say in words what the '
           'claim attacks or supports ("the premise that the tax reduces consumption"): Part 2 shows the instances.', '']
    for b in p.ballots['ballots']:
        out += [f"### {b['kialo_claim_id']}", '', f'**Claim:** {b["claim"]}', '']
        for par in b.get('kialo_parents') or []:
            out.append(f"- Kialo files it as a **{par.get('relation')}** of {par.get('claim_id')}: {p.text(par.get('claim_id'))}")
        if not b.get('kialo_parents'):
            out.append('- It is the thesis of the discussion (no Kialo parent).')
        anc = b.get('ancestors') or []
        if anc:
            out.append('- Its ancestors, nearest first: ' + '; '.join(
                f"{a.get('claim_id')} ({a.get('relation_of_child')} below it) \"{a.get('text')}\"" for a in anc))
        k = p.items.get(b['kialo_claim_id']) or {}
        for label, key in (('Its siblings (same Kialo parent)', 'siblings'), ('Its replies', 'children')):
            for i, s in enumerate(k.get(key) or []):
                if i == 0:
                    out.append(f'- {label}:')
                out.append(f"  - {s.get('claim_id')} ({s.get('relation')}): {s.get('text') or p.text(s.get('claim_id'))}")
        out += ['', '**Code:** ' + ', '.join(f'`{f}`' for f in b['fields'])
                + ''.join(f' (not on the ballot: `{f}`, {why})' for f, why in (b.get('left_out_why') or {}).items()), '']
    return out


def reference(p, folder):
    out = ['# WAG gold vote: the reference', '',
           f"Package `{p.ballots.get('package_id')}`. Keep it open through both parts.", '',
           '## R1. The predicates of `walton.yml`, with their English', '',
           'Every predicate (name/arity) the schemes and the gold may use, with its English template.', '',
           fence('\n'.join(f'{k}: {v}' for k, v in sorted(p.walton['language'].items())))]
    out += ['', '## R2. The schemes of `walton.yml`, with their critical questions', '',
            'A question "at" a formula is about that premise, assumption or exception (§5 item 3).', '']
    for sid in sorted(p.walton['schemes']):
        out += [f'### {sid}', '', fence('\n'.join(show.scheme_text(p, sid))), '']
    fam = json.loads(read(folder, 'families.json'))
    out += ['## R3. Scheme families (`families.json`)', '', fam.get('_note', ''), '']
    for f in fam['families']:
        out.append(f"- **{f['id']} {f['name']}** (generic: `{f.get('generic')}`): " + '; '.join(
            f"`{m['scheme']}` {m.get('relation')}" + (f" ({m['compendium']})" if m.get('compendium') else '')
            + (f": {m['note']}" if m.get('note') else '') for m in f.get('members') or []))
    out += ['', '## R4. The case (`case.json`)', '', fence(read(folder, 'case.json'), 'json'), '',
            '## R5. The shared vocabulary (`lexicon.json`)', '', fence(read(folder, 'lexicon.json'), 'json'), '',
            '## R6. The game\'s critical questions', '', 'Each game question\'s id, name and wording (`critical_questions.json`).', '']
    for qid, q in sorted(json.loads(read(folder, 'critical_questions.json')).items()):
        if isinstance(q, dict):
            out.append(f"- `{qid}` {q.get('name', '')}: {q.get('question_template_en', '')}")
    out += ['', '## R7. The decisions the guidelines and the gold cite', '',
            'As WAG\'s register records them; a reason in the gold that cites a decision can be checked here.', '']
    for k, d in sorted(p.decisions.items()):
        out.append(f"- **{k} {d.get('title')}** ({d.get('decided')}): {d.get('decision')}")
    out += ['', '## R8. Worked cases of §3.1, constructed', '',
            'The cases of `rule-cases.yml` that are constructed and name no claim of this batch (the others are kept '
            'from annotators, §3.1).', '', fence(json.dumps(p.rule_cases, indent=1, ensure_ascii=False), 'json'), '',
            '## R9. The package\'s pins', '', 'The sha256 of each file the package was made from:', '']
    out += [f'- `{k}`: `{v}`' for k, v in sorted(p.ballots['pins'].items())]
    return out + ['']


def meaning():
    return ['## 1. What a vote means', '',
            '- **accept**: the gold\'s value is right: the guidelines support it at least as well as any other value.',
            '- **reservation**: the guidelines allow the gold\'s value, but you hold another value better supported, or '
            'you are unsure. Give the value you would give and why. A field with a reservation goes to a person, '
            'whatever the model says.',
            '- **reject**: the gold\'s value breaks a rule of the guidelines or misreads the claim or its context. Give '
            'the value you would give and why (the section or decision, or the claim\'s words).',
            '- **abstain**: you cannot judge the field; say why. It goes to a person.',
            '- **Judge each field taking the others as the gold codes them**: `fit` is the fit of the gold\'s scheme; '
            '`cq` and `target` are judged with the gold\'s role; the target\'s instance and formula are the gold\'s '
            'coding of the target claim, shown above each claim\'s values.',
            '- **Readings the gold also accepts (D115)** come as pairs of a target and its question: a target and a '
            'cq are right if they are the gold\'s, or the same accepted reading\'s.',
            '- **The drafter\'s record is not a reason.** Its appeals to what earlier annotators did, or to a decision, '
            'count only as far as the guidelines (and the decisions in reference R7) support them.',
            '- You may change your mind from your Part 1 values; your Part 1 reply stays as you sent it.', '']


def reply_two(p):
    return ['## 2. Your reply to Part 2', '',
            'Plain text: the same head as your reply to Part 1, then one block per claim, in order, with a vote for each '
            'field its ballot lists, and a `note:` line if you wish. The example is made up (claim 0.1 is not in the '
            'batch):', '',
            fence(EXAMPLE_HEAD + f"package: {p.ballots.get('package_id')}\n\n"
                  '### 0.1\nscheme: accept\nfit: reservation | explicit | the text states both premises\n'
                  'role: accept\npolarity: accept\ncq: abstain | the question depends on a reading I cannot settle\n'
                  'target: reject | 0.0 | 0.0#2 | premise | brings_about(build_bike_lanes,safer_streets) | it backs the '
                  'premise, not the conclusion\nnote: the bike-lane example only shows the form'),
            '',
            '- `accept`; `reservation | YOUR VALUE | WHY`; `reject | YOUR VALUE | WHY`; `abstain | WHY`.',
            '- A target is written `claim | instance | part | formula`, so a rejected target is '
            '`reject | claim | instance | part | formula | WHY`.',
            '- For `cq`, `-` is the value "no question".', '']


def claims_gold(p):
    out = ['## 3. The claims, with the gold\'s values', '']
    shown = {}
    for b in p.ballots['ballots']:
        cid = b['kialo_claim_id']
        out += [f'### {cid}', '', f'**Claim:** {b["claim"]}', '']
        t = ((p.draft[cid].get('target') or {}).get('actual') or {}).get('claim')
        ids = [x.get('claim_id') for x in b.get('kialo_parents') or []] + [a.get('claim_id') for a in b.get('ancestors') or []]
        for x in dict.fromkeys(i for i in ids + [t] if i):
            if x in shown:
                out.append(f"- The gold's coding of {x}, a claim it may target: under claim {shown[x]} above.")
                continue
            shown[x] = cid
            out += [f'The gold\'s coding of **{x}**, a claim it may target ("{p.text(x)}"):', '',
                    fence('\n'.join(show.coding(p, x, ''))), '']
        lines = show.gold(p, cid)
        start = next(i for i, x in enumerate(lines) if x.startswith("== The gold's values"))
        stop = next((i for i, x in enumerate(lines) if x.startswith('== The schemes it names')), len(lines))
        out.append(fence('\n'.join(x for x in lines[start:stop] if x.strip())))
        named = []
        for inst in p.draft[cid].get('instances') or []:
            s = inst.get('scheme') or {}
            named += [s.get('walton_id')] + [a.get('walton_id') for a in s.get('alternatives') or []]
        named = [x for x in dict.fromkeys(named) if x and x not in ('none', 'other')]
        if named:
            out += ['', 'The schemes it names are in the reference, R2: ' + ', '.join(f'`{x}`' for x in named) + '.']
        out += ['', '**Vote on:** ' + ', '.join(f'`{f}`' for f in b['fields']), '']
    return out


def main(folder, out, *opts):
    max_kb = int(opts[opts.index('--max-kb') + 1]) if '--max-kb' in opts else None
    p = show.Package(folder)
    os.makedirs(out, exist_ok=True)
    one = header(p, 'part 1 of 2 (your own coding, blind)') + how_it_works(p) + reply_one(p) + [
        '## 3. The guidelines (`guidelines.md`, verbatim)', '',
        'Read them in full before the first claim: sections 2 to 5 decide most codings. Their own headings follow as '
        'written; section 4 of this file comes after them.', '', '---', '', read(folder, 'guidelines.md').rstrip(), '',
        '---', ''] + claims_blind(p)
    two = header(p, 'part 2 of 2 (the gold, and your votes)') + [
        '**Read this only after you have sent your reply to Part 1.** Keep the reference file open.', ''] + meaning() + \
        reply_two(p) + claims_gold(p)
    files = (('WAG-gold-vote-part-1', one), ('WAG-gold-vote-reference', reference(p, folder)),
             ('WAG-gold-vote-part-2', two))
    for stem, lines in files:
        text = '\n'.join(lines) + '\n'
        parts = [text] if not max_kb else cut(text, max_kb * 1024)
        for k, chunk in enumerate(parts, 1):
            name = f'{stem}.md' if len(parts) == 1 else f'{stem}.{k}.md'
            if len(parts) > 1:
                chunk = (f'<!-- {stem}, file {k} of {len(parts)}: read the files in order -->\n'
                         f'**{stem}, file {k} of {len(parts)}** (package `{p.ballots.get("package_id")}`): read the '
                         'files of this part in order.\n\n' + chunk)
            path = os.path.join(out, name)
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write(chunk)
            size = os.path.getsize(path)
            print(f'{path}: {size // 1024} KB, about {size // 4000}k tokens')


def cut(text, limit):
    """The text cut before its ## and ### headings into pieces of at most limit bytes (a piece with one block
    longer than the limit is cut at its blank lines)."""
    blocks = re.split(r'(?m)^(?=#{2,3} )', text)
    pieces, cur = [], ''
    for b in blocks:
        while len(b.encode()) > limit:                       # a long block: cut at blank lines
            head, size = '', 0
            for para in re.split(r'(?<=\n\n)', b):
                if head and size + len(para.encode()) > limit:
                    break
                head += para
                size += len(para.encode())
            if cur:
                pieces.append(cur)
                cur = ''
            pieces.append(head)
            b = b[len(head):]
        if cur and len((cur + b).encode()) > limit:
            pieces.append(cur)
            cur = ''
        cur += b
    if cur:
        pieces.append(cur)
    return pieces


if __name__ == '__main__':
    main(*sys.argv[1:])
