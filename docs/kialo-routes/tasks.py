"""Task prompts for a discussion's lexicon (docs/kialo-protocol.md, K11 and K12; D142, amended).

    python3 -I tasks.py lexicon            DATASET_DIR ANNOTATOR_PROMPTS.json --out TASK.json
    python3 -I tasks.py lexicon-check      DATASET_DIR ANNOTATOR_PROMPTS.json --lexicon LEXICON.json --out TASK.json
    python3 -I tasks.py lexicon-adjudicate DATASET_DIR ANNOTATOR_PROMPTS.json --lexicon LEXICON.json --check CHECK.json --out TASK.json

**The three tasks.**
1. **The lexicon pass** codes no claim. It reads the case record and every claim the passes will see, and writes the
   discussion's atoms, each with its English.
2. **The check,** by a model of another provider that codes none of the discussion's claims. It reads the case
   record and the lexicon, and says what is wrong.
3. **The adjudication,** by another model again. It decides each of the check's points and writes the lexicon that
   is frozen.

**The files.**
- **ANNOTATOR_PROMPTS.json** is what `wag-llm prompts --dataset DATASET_DIR` writes. Its system prompt (the
  guidelines and their resources) is each task's reference, after the task's own instructions. So a lexicon is
  written by the same rules for atoms that the annotators follow.
- **CHECK.json** is the check's replies file (import_replies.py's output, or `wag-llm ask`'s).
- **TASK.json** has the format wag-task-prompts/1: one item, the discussion. It runs by any route:
  - `wag-llm ask` (the API);
  - `kits.py` (a package or Markdown parts), read back with import_replies.py.

  `lexicon.py` then writes `lexicon.json` from the reply.
"""
import hashlib, json, os, sys

FORMAT = 'wag-task-prompts/1'
sha = lambda s: hashlib.sha256(s.encode('utf-8')).hexdigest()

RULES = """Rules for the lexicon:
- An atom is a short snake_case name (lowercase letters, digits and underscores, starting with a letter), as the
  guidelines below write the values of formulas: actions, actors, goals, values, consequences, circumstances and the
  other things the claims argue about.
- Its English is a short phrase that says what it stands for in this discussion, as the claims say it. Write no
  opinion into it.
- Write one atom for one thing. Two claims that speak of the same thing in other words share its atom. Things that
  differ keep apart.
- Keep every atom of the case record (its actors, actions and their aliases), with the English it has, unless that
  English is wrong.
- Write the atoms the claims need, whether they say them or only imply them: the goal a claim appeals to, the
  consequence it predicts, the value it invokes.
- Do not code the claims: no scheme, no role, no target, no formula. The lexicon must not say how a claim argues."""

HEAD = {
    'lexicon': """# Your task: the discussion's lexicon

You do not annotate claims in this task. You write the lexicon that several annotators will share when they
annotate the discussion's claims independently. The guidelines and resources below are for reference: follow their
rules for atoms.

{rules}

Answer with exactly one JSON object, and nothing else:
{{"id": "<the dataset id given>", "atoms": {{"<atom>": "<its English>", ...}}, "notes": "<what was hard to name>"}}
"atoms" is the whole lexicon: the case record's atoms and the new ones.

""",
    'lexicon-check': """# Your task: check a discussion's lexicon

You do not annotate claims in this task. Another model wrote the lexicon below for a discussion, from its case
record and claims, for several annotators to share. Check it, and the case record, against the guidelines' rules
for atoms (below, for reference) and these rules.

{rules}

Look for:
- atoms the claims need that are missing;
- two atoms for one thing, or one atom for two things;
- English that is wrong, vague, or says how a claim argues;
- in the case record, a thesis formula, action, actor or context that the thesis does not support.

Answer with exactly one JSON object, and nothing else:
{{"id": "<the dataset id given>", "verdict": "accept" | "revise",
 "issues": [{{"atom": "<atom or case-record field>", "problem": "...", "fix": "..."}}, ...]}}
"accept" when there is nothing to change; then "issues" is empty.

""",
    'lexicon-adjudicate': """# Your task: decide a check of a discussion's lexicon

You do not annotate claims in this task. One model wrote the lexicon below, and another checked it. Decide each of
the check's points against the guidelines' rules for atoms (below, for reference) and these rules: take a fix, or
keep the lexicon as it is, with your reason. Then write the lexicon that will be frozen.

{rules}

Answer with exactly one JSON object, and nothing else:
{{"id": "<the dataset id given>", "decisions": [{{"atom": "...", "decision": "take" | "keep", "why": "..."}}, ...],
 "atoms": {{"<atom>": "<its English>", ...}}}}
"atoms" is the whole lexicon as it is to be frozen.

""",
}


def claims_block(items):
    rows = [{'kialo_claim_id': it['kialo_claim_id'], 'text': it['text'],
             'parents': [{'claim_id': p['claim_id'], 'relation': p['relation']} for p in it.get('kialo_parents') or []]}
            for it in items]
    return '```json\n' + json.dumps(rows, ensure_ascii=False, indent=1) + '\n```\n'


def main(argv):
    if len(argv) < 3 or argv[0] not in HEAD or '--out' not in argv:
        raise SystemExit(__doc__)
    task, ddir, apf = argv[0], argv[1], argv[2]
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else None
    AP = json.load(open(apf, encoding='utf-8'))
    if AP.get('format') != 'wag-first-pass-prompts/1' or sha(AP['system']) != AP.get('system_sha256'):
        raise SystemExit('%s is not the output of `wag-llm prompts`, or its system prompt does not match its sha256' % apf)
    case = json.load(open(os.path.join(ddir, 'case.json'), encoding='utf-8'))
    items = json.load(open(os.path.join(ddir, 'items.json'), encoding='utf-8'))['items']
    did = AP['dataset']
    if task == 'lexicon':
        lex = json.load(open(os.path.join(ddir, 'lexicon.json'), encoding='utf-8'))
        prompt = ('The dataset: %s\n\nThe case record:\n```json\n%s\n```\n\nThe lexicon so far (the case record\'s atoms):\n```json\n%s\n```\n\n'
                  'The claims the annotators will see, in the discussion\'s order:\n%s' % (
                      did, json.dumps(case, ensure_ascii=False, indent=1), json.dumps(lex, ensure_ascii=False, indent=1), claims_block(items)))
        key = 'atoms'
    else:
        if not opt('--lexicon'):
            raise SystemExit('--lexicon LEXICON.json is needed')
        lex = json.load(open(opt('--lexicon'), encoding='utf-8'))
        prompt = ('The dataset: %s\n\nThe case record:\n```json\n%s\n```\n\nThe lexicon:\n```json\n%s\n```\n\n' % (
            did, json.dumps(case, ensure_ascii=False, indent=1), json.dumps(lex, ensure_ascii=False, indent=1)))
        key = 'verdict'
        if task == 'lexicon-adjudicate':
            if not opt('--check'):
                raise SystemExit('--check CHECK.json (the check\'s replies) is needed')
            C = json.load(open(opt('--check'), encoding='utf-8'))
            reply = (C.get('replies') or {}).get(did)
            if not reply:
                raise SystemExit('%s holds no reply for %s' % (opt('--check'), did))
            check = json.loads(reply['text'])
            prompt += 'The check (verdict "%s"):\n```json\n%s\n```\n\n' % (check.get('verdict'), json.dumps(check.get('issues') or [], ensure_ascii=False, indent=1))
            key = 'atoms'
        prompt += 'The claims the annotators will see, in the discussion\'s order:\n' + claims_block(items)
    system = HEAD[task].format(rules=RULES) + AP['system']
    P = {'format': FORMAT, 'task': task, 'dataset': did, 'system': system, 'system_sha256': sha(system),
         'reply_key': key, 'reply': 'Answer with exactly one JSON object, with "id" and "%s", as the system prompt says, and nothing else.' % key,
         'reference_sha256': AP['system_sha256'], 'items': [{'id': did, 'prompt': prompt}]}
    json.dump(P, open(opt('--out'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('%s: the %s task for %s, %d claims' % (opt('--out'), task, did, len(items)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
