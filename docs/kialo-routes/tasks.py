"""Task prompts for a discussion's lexicon, and for the alignment of the atoms its passes propose (docs/kialo-protocol.md,
K11 and K12; D142, amended).

    python3 -I tasks.py lexicon            DATASET_DIR ANNOTATOR_PROMPTS.json --out TASK.json
    python3 -I tasks.py lexicon-check      DATASET_DIR ANNOTATOR_PROMPTS.json --lexicon LEXICON --out TASK.json
    python3 -I tasks.py lexicon-adjudicate DATASET_DIR ANNOTATOR_PROMPTS.json --lexicon LEXICON --check CHECK.json --out TASK.json
    python3 -I tasks.py atoms-align        RUN_DIR DATASET_DIR ANNOTATOR_PROMPTS.json --out TASK.json

**The three tasks.**
1. **The lexicon pass** codes no claim. It reads the case record and every claim the passes will see, and writes the
   discussion's atoms, each with its English. It starts from the case record's atoms only (K12): a folder whose
   lexicon.json holds any other atom is refused. Give the seed folder (revision 3; the review of revision 2, C E2 and
   D E7: on docs/kialo-batch2 the pass saw the gold lexicon it is measured against, in its prompt and in its system).
2. **The check,** by a model of another provider that codes none of the discussion's claims. It reads the case
   record and the lexicon, and says what is wrong with either: an atom, or a field of the case record.
3. **The adjudication,** by another model again, when the check said "revise". It decides each of the check's points
   and writes the lexicon that is frozen. When a decision changes the case record, it gives the whole record as it
   is to be frozen (revision 3; C E3, D E7 and E8).

**The alignment** (D142, as amended: "after all passes, the adjudicator aligns the proposed atoms (one meaning, one
atom), each alignment recorded"; revision 3, A8). `atoms-align` collects every atom the passes of RUN_DIR propose (each
record's proposed_atoms), with the English each pass gave it and the claims whose records propose it, against the
frozen lexicon of DATASET_DIR. The passes are shown as letters. ANNOTATOR_PROMPTS.json must be the prompts the passes
answered (run.json's annotator_system_prompt_sha256), and DATASET_DIR the run's (its pinned case.json, items.json and
lexicon.json). `align.py` writes the alignment from the reply (wag-atom-alignment/1), and records the sha256 of each
pass's file it was made from.

**The files.**
- **ANNOTATOR_PROMPTS.json** is what `wag-llm prompts --dataset DATASET_DIR` writes. Its system prompt (the
  guidelines and their resources) is each task's reference, after the task's own instructions. So a lexicon is
  written by the same rules for atoms that the annotators follow. It must be made from DATASET_DIR, or it is
  refused (revision 3; B E2): its claims are items.json's, in order, and the case record and lexicon its system
  carries are DATASET_DIR's. So the lexicon tasks see only the seed lexicon, in the system as in the prompt.
- **LEXICON** is the lexicon the check and the adjudication read: the lexicon pass's replies file (import_replies.py's
  or `wag-llm ask`'s), whose reply must have answered this folder's lexicon task (its prompt's sha256); or a lexicon
  file (atom to English).
- **CHECK.json** is the check's replies file. Its reply must have answered the check of this lexicon, and said
  "revise".
- **TASK.json** has the format wag-task-prompts/1: one item, the discussion. It runs by any route:
  - `wag-llm ask` (the API);
  - `kits.py` (a package or Markdown parts), read back with import_replies.py.

  It records its `inputs`: the sha256 of DATASET_DIR's case.json, items.json and lexicon.json, the prompts file's
  sha256 and dataset; for the check and the adjudication, the lexicon they read; for the adjudication, the check.
  `lexicon.py` then freezes `lexicon.json` from the reply, and refuses a task whose inputs are no longer DATASET_DIR's.

A stored reply is read as the importer reads one: the first JSON object in a ```json block, else the whole text
(revision 3; verifier B of the review of revision 2).
"""
import hashlib, importlib.util, json, os, re, sys
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
FORMAT = 'wag-task-prompts/1'
sha = lambda s: hashlib.sha256(s.encode('utf-8')).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


imp = load('import_replies_for_tasks', os.path.join(HERE, 'import_replies.py'))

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
    'lexicon-check': """# Your task: check a discussion's lexicon and its case record

You do not annotate claims in this task. Another model wrote the lexicon below for a discussion, from its case
record and claims, for several annotators to share. Check it, and the case record, against the guidelines' rules
for atoms (below, for reference) and these rules.

{rules}

Look for:
- atoms the claims need that are missing;
- two atoms for one thing, or one atom for two things;
- English that is wrong, vague, or says how a claim argues;
- in the case record: a thesis formula, action, actor or context that the thesis does not support; a course of action
  the claims deliberate that its actions lack; a context, or any other text, that tells the annotators how to read the
  claims.

Answer with exactly one JSON object, and nothing else:
{{"id": "<the dataset id given>", "verdict": "accept" | "revise",
 "issues": [{{"atom": "<atom>", "problem": "...", "fix": "..."}}, ...,
            {{"case": "<the case record's field: thesis, actors, actions or contexts>", "problem": "...", "fix": "..."}}, ...]}}
An issue of the lexicon names its atom with "atom"; an issue of the case record names its field with "case".
"accept" when there is nothing to change, in the lexicon or in the case record; then "issues" is empty.

""",
    'lexicon-adjudicate': """# Your task: decide a check of a discussion's lexicon and its case record

You do not annotate claims in this task. One model wrote the lexicon below, and another checked it and the case
record. Decide each of the check's points against the guidelines' rules for atoms (below, for reference) and these
rules: take a fix, or keep the lexicon or the case record as it is, with your reason. Then write the lexicon that
will be frozen, and, if a decision changes the case record, the case record that will be frozen.

{rules}

Answer with exactly one JSON object, and nothing else:
{{"id": "<the dataset id given>",
 "decisions": [{{"atom": "<atom>", "decision": "take" | "keep", "why": "..."}}, {{"case": "<field>", "decision": "take" | "keep", "why": "..."}}, ...],
 "atoms": {{"<atom>": "<its English>", ...}},
 "case": {{<the whole case record, as it is to be frozen>}}}}
"atoms" is the whole lexicon as it is to be frozen. Give "case" only when a decision changes the case record, and
then whole, with every change you take: its thesis keeps its claim and its kind, and each actor's and action's id
(and each action's actor and aliases) is an atom of "atoms". Without "case", the case record stays as it is.

""",
    'atoms-align': """# Your task: align the atoms the annotators proposed

You do not annotate claims in this task. Several annotators coded the discussion's claims independently, each with
the lexicon below. Where it lacked an atom, an annotator proposed one, with its English, in the record of the claim
that needed it. Align the proposals: one meaning, one atom. The guidelines and resources below are for reference:
follow their rules for atoms.

{rules}

Put the proposed atoms that mean one thing in this discussion in one decision, and say the atom they are aligned to:
- an atom of the lexicon, when they mean what it means;
- else a new atom: one of the names proposed, or a better one, with its English.
A proposed atom whose meaning no other shares is a decision of its own: align it to itself when its name is good.
Atoms that mean different things stay apart, however alike their names.

Answer with exactly one JSON object, and nothing else:
{{"id": "<the dataset id given>",
 "decisions": [{{"atoms": ["<proposed atom>", ...], "to": "<the atom they are aligned to>", "why": "..."}}, ...],
 "new_atoms": {{"<an atom not in the lexicon>": "<its English>", ...}}}}
Every proposed atom is in exactly one decision. Every "to" that is not an atom of the lexicon is in "new_atoms", with
its English, and every atom of "new_atoms" is a "to".

""",
}


def sha_file(path):
    """The sha256 of a file's bytes, or None when there is no such file."""
    if not os.path.exists(path):
        return None
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def read_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def dump(obj, **kw):
    return json.dumps(obj, ensure_ascii=False, indent=1, **kw)


def case_atoms(case):
    """The case record's atoms: its actors' ids, its actions' ids, actors and aliases, and its thesis's action."""
    out = set()
    for x in case.get('actors') or []:
        out.add(x.get('id') if isinstance(x, dict) else x)
    for a in case.get('actions') or []:
        if isinstance(a, dict):
            out.add(a.get('id'))
            out.update(a.get('aliases') or [])
            out.add(a.get('actor'))
        else:
            out.add(a)
    if isinstance(case.get('thesis'), dict):
        out.add(case['thesis'].get('action'))
    return {a for a in out if isinstance(a, str) and a}


def resources(system):
    """The resources an annotator's system prompt carries, by name. `wag-llm prompts` writes each after "# Resources",
    as a "## NAME" heading and its text in a fence (wag/internal/annotate/prompt.go, annotatorSystem)."""
    tail = system.split('\n\n# Resources\n', 1)[1] if '\n\n# Resources\n' in system else ''
    return {m.group(1): m.group(2) for m in re.finditer(r'\n## ([^\n]+)\n\n```\n(.*?)\n```\n', tail, re.S)}


def dataset_folder(ddir):
    """DATASET_DIR's case record, claims and lexicon (None without one), and their sha256: a task's inputs."""
    case = read_json(os.path.join(ddir, 'case.json'))
    items = read_json(os.path.join(ddir, 'items.json'))['items']
    lp = os.path.join(ddir, 'lexicon.json')
    lex = read_json(lp) if os.path.exists(lp) else None
    return case, items, lex, {f: sha_file(os.path.join(ddir, f)) for f in ('case.json', 'items.json', 'lexicon.json')}


def made_from(AP, apf, ddir, case, items, lex):
    """Refuse prompts that were not made from DATASET_DIR (revision 3; the review of revision 2: B E2, C E3, D E8, A N7):
    one discussion's prompts with another's folder gave a task whose system held one case and lexicon, and whose prompt
    held the other's. The prompts' claims must be items.json's, in order. The case record and lexicon their system
    carries, if any, must be DATASET_DIR's: a task's system is the annotators' system, after the task's own words."""
    want = [it['kialo_claim_id'] for it in items]
    got = [it.get('kialo_claim_id') for it in AP.get('items') or []]
    if got != want:
        at = next((i for i, (a, b) in enumerate(zip(got, want)) if a != b), min(len(got), len(want)))
        raise SystemExit('%s holds the prompts of other claims than %s/items.json: %d prompts for %d claims, the first that '
                         'differs at position %d (%s, not %s). Give the prompts `wag-llm prompts --dataset %s` writes'
                         % (apf, ddir, len(got), len(want), at + 1, got[at] if at < len(got) else 'none',
                            want[at] if at < len(want) else 'none', ddir))
    res = resources(AP['system'])
    for name, mine in (('case.json', case), ('lexicon.json', lex)):
        if name in res:
            try:
                theirs = json.loads(res[name])
            except ValueError:
                theirs = res[name]
            if theirs != mine:
                raise SystemExit('the system prompt of %s carries another %s than %s\'s: the prompts were made from another '
                                 'folder. Give the prompts `wag-llm prompts --dataset %s` writes' % (apf, name, ddir, ddir))


def seed_only(case, lex, ddir, required):
    """The lexicon is built from the case record's atoms only (K12; revision 3, A5; the review of revision 2, C E2 and
    D E7): until it is frozen, DATASET_DIR's lexicon.json holds the case record's actors, actions and aliases, and no
    other atom. On docs/kialo-batch2, the calibration kit, it holds the gold's 111 atoms: a lexicon pass made from it sees
    the answer it is measured against. The lexicon pass needs the seed (REQUIRED); the check and the adjudication take a
    folder without a lexicon."""
    if lex is None:
        if required:
            raise SystemExit('%s has no lexicon.json: the lexicon pass starts from the seed, the case record\'s atoms with '
                             'their English (K12)' % ddir)
        return
    if not isinstance(lex, dict):
        raise SystemExit('%s/lexicon.json is not a map of atom to English' % ddir)
    extra = sorted(set(lex) - case_atoms(case))
    if extra:
        raise SystemExit('%s/lexicon.json holds %d atoms beyond the case record\'s actors, actions and aliases (%s): the '
                         'lexicon is built from the case record\'s atoms only (K12), and its tasks must not see a lexicon '
                         'made before them, such as a gold\'s. Give the seed folder, and prompts made from it'
                         % (ddir, len(extra), ', '.join(extra[:5]) + (', ...' if len(extra) > 5 else '')))


def claims_block(items):
    rows = [{'kialo_claim_id': it['kialo_claim_id'], 'text': it['text'],
             'parents': [{'claim_id': p['claim_id'], 'relation': p['relation']} for p in it.get('kialo_parents') or []]}
            for it in items]
    return '```json\n' + json.dumps(rows, ensure_ascii=False, indent=1) + '\n```\n'


def lexicon_prompt(did, case, lex, items):
    return ('The dataset: %s\n\nThe case record:\n```json\n%s\n```\n\nThe lexicon so far (the case record\'s atoms):\n```json\n%s\n```\n\n'
            'The claims the annotators will see, in the discussion\'s order:\n%s' % (did, dump(case), dump(lex), claims_block(items)))


def check_prompt(did, case, lex, items, check=None):
    """The check's prompt, or the adjudication's with the CHECK. The lexicon's atoms are shown sorted, so that one
    lexicon gives one prompt, whichever file it came from: lexicon.py makes the check's prompt again, to know that the
    check checked the lexicon it freezes."""
    p = 'The dataset: %s\n\nThe case record:\n```json\n%s\n```\n\nThe lexicon:\n```json\n%s\n```\n\n' % (did, dump(case), dump(lex, sort_keys=True))
    if check is not None:
        p += 'The check (verdict "%s"):\n```json\n%s\n```\n\n' % (check.get('verdict'), dump(check.get('issues') or []))
    return p + 'The claims the annotators will see, in the discussion\'s order:\n' + claims_block(items)


def lexicon_read(path, did, case, lex, items):
    """The lexicon the check and the adjudication read, and what it was: the lexicon pass's replies file, whose reply
    must have answered this folder's lexicon task (the digest of its prompt, made again), or a lexicon file."""
    doc = read_json(path)
    if isinstance(doc, dict) and doc.get('format') == imp.FORMAT:
        if doc.get('dataset') != did:
            raise SystemExit('%s holds the replies of dataset %s, not of %s' % (path, doc.get('dataset'), did))
        r = imp.stored_reply(doc, did, path)
        if r.get('prompt_sha256') != sha(lexicon_prompt(did, case, lex, items)):
            raise SystemExit('the reply in %s did not answer this folder\'s lexicon task (its prompt\'s sha256 is not the '
                             'task\'s): it is the lexicon of another task, folder or discussion' % path)
        try:
            atoms = imp.reply_object(r['text']).get('atoms')
        except ValueError as e:
            raise SystemExit('the lexicon reply in %s cannot be read: %s' % (path, e))
        if not isinstance(atoms, dict) or not atoms:
            raise SystemExit('the lexicon reply in %s has no "atoms" map' % path)
        return atoms, {'replies': os.path.abspath(path), 'pass': doc.get('pass'), 'reply_sha256': r['sha256'], 'prompt_sha256': r['prompt_sha256']}
    if isinstance(doc, dict) and doc and all(isinstance(v, str) for v in doc.values()):
        return doc, {'file': os.path.abspath(path), 'sha256': sha_file(path)}
    raise SystemExit('%s is neither the lexicon pass\'s replies file nor a lexicon (atom to English)' % path)


def check_read(path, did, case, atoms, items):
    """The check the adjudication decides: its reply must have answered the check of this lexicon (the digest of its
    prompt, made again), and said "revise"."""
    C = read_json(path)
    if not isinstance(C, dict) or C.get('dataset') != did:
        raise SystemExit('%s is not the check\'s replies file for %s' % (path, did))
    r = imp.stored_reply(C, did, path)
    if r.get('prompt_sha256') != sha(check_prompt(did, case, atoms, items)):
        raise SystemExit('the check in %s did not check this lexicon: its reply answered another prompt than the check of '
                         'the lexicon given with --lexicon' % path)
    try:
        check = imp.reply_object(r['text'])
    except ValueError as e:
        raise SystemExit('the check in %s cannot be read: %s' % (path, e))
    if check.get('verdict') != 'revise':
        raise SystemExit('the check in %s said %r, not "revise": only a revision is adjudicated. After an "accept", '
                         'lexicon.py freezes the lexicon pass\'s reply' % (path, check.get('verdict')))
    return check, {'replies': os.path.abspath(path), 'reply_sha256': r['sha256'], 'prompt_sha256': r['prompt_sha256'], 'verdict': 'revise'}


def file_name(name):
    """A pass's file in a run's annotations/, as `wag-llm annotate` and converge.py name it."""
    return re.sub(r'[^A-Za-z0-9._-]+', '_', name).strip('_')


def proposals(run, names):
    """Every atom the passes NAMES of RUN propose (each record's proposed_atoms, change 3), as each pass wrote it: the
    pass, the claim whose record proposes it and the English it gave, in the passes' order; and the sha256 of each
    pass's file."""
    proposed, files = {}, {}
    for n in names:
        p = os.path.join(run, 'annotations', file_name(n) + '.json')
        if not os.path.exists(p):
            continue
        files[n] = sha_file(p)
        for rec in read_json(p).get('items') or []:
            pa = rec.get('proposed_atoms') if isinstance(rec, dict) else None
            for atom, english in (pa.items() if isinstance(pa, dict) else ()):
                proposed.setdefault(atom, []).append({'pass': n, 'claim': rec.get('kialo_claim_id'), 'english': english})
    return proposed, files


def atoms_align(run, ddir, apf, AP, out):
    """The alignment task of RUN's proposed atoms (D142, as amended; revision 3, A8)."""
    case, items, lex, inputs = dataset_folder(ddir)
    made_from(AP, apf, ddir, case, items, lex)
    if not isinstance(lex, dict) or not lex:
        raise SystemExit('%s has no lexicon: the atoms are aligned against the frozen lexicon the passes coded with' % ddir)
    rj = read_json(os.path.join(run, 'run.json'))
    st = rj.get('settings', rj)
    if rj.get('annotator_system_prompt_sha256') not in (None, AP['system_sha256']):
        raise SystemExit('the passes of %s answered another system prompt (sha256 %s...) than %s\'s: give the prompts they answered'
                         % (run, rj['annotator_system_prompt_sha256'][:12], apf))
    drift = [f for f in ('case.json', 'items.json', 'lexicon.json') if (rj.get('inputs_sha256') or {}).get(f) not in (None, inputs[f])]
    if drift:
        raise SystemExit('%s is not the folder of the run %s: its %s are not the ones the run pinned' % (ddir, run, ' and '.join(drift)))
    names = [a.get('name') for a in st.get('annotators') or [] if isinstance(a, dict) and a.get('name')]
    proposed, files = proposals(run, names)
    if not proposed:
        raise SystemExit('no pass of %s proposes an atom: there is nothing to align' % run)
    letter = {n: chr(ord('A') + i) for i, n in enumerate(n for n in names if n in files)}
    did = AP['dataset']
    inputs['prompts'] = {'sha256': sha_file(apf), 'dataset': did}
    inputs['run'] = {'dir': os.path.abspath(run), 'run.json': sha_file(os.path.join(run, 'run.json')), 'annotations': files}
    shown = [{'atom': a, 'proposed': [{'pass': letter[u['pass']], 'claim': u['claim'], 'english': u['english']} for u in proposed[a]]}
             for a in sorted(proposed)]
    claims = {u['claim'] for uses in proposed.values() for u in uses}
    prompt = ('The dataset: %s\n\nThe lexicon:\n```json\n%s\n```\n\nThe atoms the passes proposed, each with the English '
              'each pass (a letter) gave it, and the claim whose record proposes it:\n```json\n%s\n```\n\nThe claims that '
              'propose them, in the discussion\'s order:\n%s' % (did, dump(lex, sort_keys=True), dump(shown),
                                                              claims_block([it for it in items if it['kialo_claim_id'] in claims])))
    system = HEAD['atoms-align'].format(rules=RULES) + AP['system']
    P = {'format': FORMAT, 'task': 'atoms-align', 'dataset': did, 'system': system, 'system_sha256': sha(system),
         'reply_key': 'decisions', 'reply': 'Answer with exactly one JSON object, with "id", "decisions" and "new_atoms", as the system prompt says, and nothing else.',
         'reference_sha256': AP['system_sha256'], 'inputs': inputs,
         'align': {'run': os.path.abspath(run), 'lexicon': lex, 'proposed': proposed, 'passes': {L: n for n, L in letter.items()}},
         'items': [{'id': did, 'prompt': prompt}]}
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(P, f, ensure_ascii=False, indent=1)
    print('%s: the atoms-align task for %s, %d atoms proposed by %d passes' % (out, did, len(proposed), len(files)))
    return 0


def main(argv):
    if len(argv) < 3 or argv[0] not in HEAD or '--out' not in argv:
        raise SystemExit(__doc__)
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else None
    if argv[0] == 'atoms-align':
        if len(argv) < 4:
            raise SystemExit(__doc__)
        task, run, ddir, apf = argv[0], argv[1], argv[2], argv[3]
    else:
        task, ddir, apf = argv[0], argv[1], argv[2]
    AP = read_json(apf)
    if AP.get('format') != 'wag-first-pass-prompts/1' or sha(AP['system']) != AP.get('system_sha256'):
        raise SystemExit('%s is not the output of `wag-llm prompts`, or its system prompt does not match its sha256' % apf)
    if task == 'atoms-align':
        return atoms_align(run, ddir, apf, AP, opt('--out'))
    case, items, lex, inputs = dataset_folder(ddir)
    made_from(AP, apf, ddir, case, items, lex)
    seed_only(case, lex, ddir, required=task == 'lexicon')
    did = AP['dataset']
    inputs['prompts'] = {'sha256': sha_file(apf), 'dataset': did}
    if task == 'lexicon':
        prompt, key = lexicon_prompt(did, case, lex, items), 'atoms'
    else:
        if not opt('--lexicon'):
            raise SystemExit('--lexicon LEXICON is needed: the lexicon pass\'s replies file (or a lexicon)')
        atoms, inputs['lexicon'] = lexicon_read(opt('--lexicon'), did, case, lex, items)
        if task == 'lexicon-check':
            prompt, key = check_prompt(did, case, atoms, items), 'verdict'
        else:
            if not opt('--check'):
                raise SystemExit('--check CHECK.json (the check\'s replies) is needed')
            check, inputs['check'] = check_read(opt('--check'), did, case, atoms, items)
            prompt, key = check_prompt(did, case, atoms, items, check), 'atoms'
    system = HEAD[task].format(rules=RULES) + AP['system']
    P = {'format': FORMAT, 'task': task, 'dataset': did, 'system': system, 'system_sha256': sha(system),
         'reply_key': key, 'reply': 'Answer with exactly one JSON object, with "id" and "%s", as the system prompt says, and nothing else.' % key,
         'reference_sha256': AP['system_sha256'], 'inputs': inputs, 'items': [{'id': did, 'prompt': prompt}]}
    with open(opt('--out'), 'w', encoding='utf-8') as f:
        json.dump(P, f, ensure_ascii=False, indent=1)
    print('%s: the %s task for %s, %d claims' % (opt('--out'), task, did, len(items)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
