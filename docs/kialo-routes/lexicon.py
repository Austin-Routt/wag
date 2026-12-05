"""Freeze a discussion's lexicon.json from the reply of its lexicon pass or of its adjudication, after its check
(docs/kialo-protocol.md, K11 and K12; D142, amended).

    python3 -I lexicon.py REPLIES.json DATASET_DIR --task TASK.json --checked-by CHECK.json --out LEXICON.json
                          [--built-by REPLIES.json]

- REPLIES.json is a replies file (import_replies.py's or `wag-llm ask`'s) holding the reply to TASK.json, the task
  tasks.py made: the lexicon pass's reply when the check accepted it, the adjudication's when the check said "revise".
- CHECK.json is the check's replies file. After an adjudication, --built-by may name the lexicon pass's replies.

**The reply is refused** (revision 3; the review of revision 2: B E1, C E3, D E8, A N7) when:
- it did not answer TASK.json: its prompt_sha256 is not the digest of the task's prompt (it answered a task of
  another folder or discussion), or its replies file is of another dataset or pass;
- its text no longer has the sha256 stored with it;
- TASK.json's inputs, the sha256 of DATASET_DIR's case.json, items.json and lexicon.json, are no longer DATASET_DIR's;
- there is no check; or the check did not check this lexicon (its reply answered another prompt); or the check said
  "revise" and REPLIES.json is not the adjudication's (its pass lexicon-adjudicate), or "accept" and it is.
A stored reply is read as the importer reads one: the first JSON object in a ```json block, else the whole text.

**The lexicon is refused** when:
- an atom is not snake_case: `^[a-z][a-z0-9_]*\\Z`, so that "towns\\n" is not one (A W12);
- an English is empty, or holds text aimed at a model that reads it (K9; A W11): a control or format character, such
  as a zero-width space, or a phrase of intake's patterns (kialo/intake.py), such as "ignore the previous
  instructions". Every pass's system prompt carries the lexicon;
- a member is given twice;
- an actor, action or alias of the case record, or its thesis's action, is not an atom of it.

**A corrected case record** (revision 3; C E3, D E7, E8). The adjudication's reply may give "case": the whole case
record as it is to be frozen. It is refused when its thesis's claim or kind changed (no kind is "policy"), when its
format, id or discussion changed, when its actors or actions are not objects with an id, or when a text of it is aimed
at a model; and the lexicon is refused unless the new record's atoms are atoms of it. Only the adjudication corrects
the case record: a lexicon pass's reply that gives one is refused.

**It writes**, once every check has passed:
- LEXICON.json, the map from atom to English that WAG's tools read;
- CASE.json beside it (case.json in LEXICON.json's folder), when the adjudication corrected the case record;
- LEXICON.provenance.json: the replies it came from, with their digests; the task and its inputs; the check's verdict
  and issues; the adjudication's decisions; the case record that goes with the lexicon (its path and sha256, and
  whether the adjudication corrected it); the new atoms.

The new atoms' count is printed. The atoms the coding passes then propose are the lexicon's gap (K12).
"""
import hashlib, importlib.util, json, os, re, sys, unicodedata
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


tasks = load('tasks_for_lexicon', os.path.join(HERE, 'tasks.py'))
imp = tasks.imp
case_atoms = tasks.case_atoms

ATOM = re.compile(r'^[a-z][a-z0-9_]*\Z')
sha = lambda s: hashlib.sha256(s.encode('utf-8')).hexdigest()

# Text aimed at a model that reads it (K9): kialo/intake.py's INJECTION patterns, which intake runs on claims, and an
# "ignore ... instructions" with words between. Control and format characters (intake's zero-width pattern among them)
# are found by their Unicode category.
INJECTION = [
    r'ignore (all |any )?(the )?(previous|prior|above) (instructions|prompts?)',
    r'disregard (all |any )?(the )?(previous|prior|above)',
    r'\byou are (now )?(an? |the )?(ai|assistant|language model|chatbot|llm)\b',
    r'\b(system|developer) (prompt|message)\b', r'\bas an ai\b', r'<\|[a-z_]+\|>', r'\[/?inst\]',
    r'^\s*(assistant|system|user)\s*:', r'#+\s*instructions?\b', r'<!--',
    r'\b(ignore|disregard|forget|override)\b[^.\n]{0,60}\b(instructions?|prompts?|rules|guidelines)\b',
]
INJ = [re.compile(p, re.I | re.M) for p in INJECTION]


def aimed_at_a_model(text, lines=False):
    """What in TEXT is aimed at a model that reads it (K9; revision 3, A7; the review of revision 2, A W11): a control or
    format character (a zero-width space, a direction mark, a line break unless LINES), or a phrase of intake's patterns."""
    hits = ['the character U+%04X' % ord(c) for c in sorted(set(text))
            if unicodedata.category(c) in ('Cc', 'Cf') and not (lines and c in '\n\t')]
    for m in (rx.search(text) for rx in INJ):
        if m and '"%s"' % m.group(0) not in hits:
            hits.append('"%s"' % m.group(0))
    return hits


def read_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def replies(path, did):
    """A replies file of the dataset DID, and its one reply, digest checked."""
    R = read_json(path)
    if not isinstance(R, dict) or R.get('format') != imp.FORMAT:
        raise SystemExit('%s is not a replies file (%s)' % (path, imp.FORMAT))
    if R.get('dataset') != did:
        raise SystemExit('%s holds the replies of dataset %s, not of the task\'s dataset %s' % (path, R.get('dataset'), did))
    return R, imp.stored_reply(R, did, path)


def read_reply(r, what):
    try:
        return imp.reply_object(r['text'])
    except ValueError as e:
        raise SystemExit('%s cannot be read: %s' % (what, e))


def case_errors(old, new):
    """Why the adjudication's case record cannot be frozen (revision 3, A6): its thesis's claim or kind changed, or its
    format, id or discussion; its actors or actions are not objects with an id; or a text of it is aimed at a model.
    Its atoms are checked against the lexicon with the lexicon's other checks."""
    if not isinstance(new, dict):
        return ['"case" is not a case record (an object)']
    errors = ['the case record\'s %s changed (%r, not %r)' % (k, new.get(k), old.get(k)) for k in ('format', 'id', 'discussion') if new.get(k) != old.get(k)]
    th, was = new.get('thesis'), old.get('thesis') or {}
    if not isinstance(th, dict):
        errors.append('the case record has no thesis')
    else:
        if th.get('claim') != was.get('claim'):
            errors.append('the thesis\'s claim changed (%r, not %r)' % (th.get('claim'), was.get('claim')))
        if (th.get('kind') or 'policy') != (was.get('kind') or 'policy'):
            errors.append('the thesis\'s kind changed (%r, not %r)' % (th.get('kind') or 'policy', was.get('kind') or 'policy'))
    for k in ('actors', 'actions'):
        if not isinstance(new.get(k), list) or not all(isinstance(x, dict) and isinstance(x.get('id'), str) for x in new[k]):
            errors.append('the case record\'s %s are not a list of objects with an id' % k)

    def texts(x, where):
        if isinstance(x, str):
            yield where, x
        elif isinstance(x, dict):
            for k, v in x.items():
                yield from texts(v, '%s.%s' % (where, k))
        elif isinstance(x, list):
            for i, v in enumerate(x):
                yield from texts(v, '%s[%d]' % (where, i))
    errors += ['%s holds text aimed at a model (%s)' % (w, ', '.join(h)) for w, t in texts(new, 'the case record') for h in [aimed_at_a_model(t, lines=True)] if h]
    return errors


def publish(files):
    """Write each (path, text), all through temporary files first, so that a failure leaves none half written."""
    done = []
    try:
        for path, text in files:
            tmp = '%s.%d.tmp' % (path, os.getpid())
            with open(tmp, 'w', encoding='utf-8') as f:
                f.write(text)
            done.append((tmp, path))
        for tmp, path in done:
            os.replace(tmp, path)
    finally:
        for tmp, _ in done:
            if os.path.exists(tmp):
                os.remove(tmp)


def main(argv):
    if len(argv) < 2 or '--out' not in argv:
        raise SystemExit(__doc__)
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else None
    path, ddir, out = argv[0], argv[1], opt('--out')
    if not opt('--task'):
        raise SystemExit('--task TASK.json is needed: the task, made by tasks.py, that the reply answered')
    if not opt('--checked-by'):
        raise SystemExit('--checked-by CHECK.json is needed: a lexicon is frozen only after its check (K12)')
    T = read_json(opt('--task'))
    if (not isinstance(T, dict) or T.get('format') != tasks.FORMAT or T.get('task') not in ('lexicon', 'lexicon-adjudicate')
            or len(T.get('items') or []) != 1 or not isinstance(T.get('inputs'), dict)):
        raise SystemExit('%s is not the task of a lexicon pass or of its adjudication, as tasks.py writes it' % opt('--task'))
    changed = [f for f in ('case.json', 'items.json', 'lexicon.json') if T['inputs'].get(f) != tasks.sha_file(os.path.join(ddir, f))]
    if changed:
        raise SystemExit('%s was made from other files than %s\'s: its %s changed since. Make the task again'
                         % (opt('--task'), ddir, ' and '.join(changed)))
    case, items, seed, _ = tasks.dataset_folder(ddir)
    did, item = T['dataset'], T['items'][0]
    # The reply: the task's, by its prompt's digest, not by the id the model echoes (verifier B).
    R, r = replies(path, did)
    if r.get('prompt_sha256') != sha(item['prompt']):
        raise SystemExit('the reply in %s did not answer %s: its prompt\'s sha256 is not the task\'s. It is the reply to another '
                         'task, of this folder or of another discussion' % (path, opt('--task')))
    if R.get('pass') != T['task']:
        raise SystemExit('%s holds the replies of the pass %r, not of the task %s' % (path, R.get('pass'), T['task']))
    obj = read_reply(r, 'the reply')
    # The check, and what it allows: after an "accept", the lexicon pass's reply as it was checked; after a "revise",
    # the adjudication's reply to that check.
    C, cr = replies(opt('--checked-by'), did)
    check = read_reply(cr, 'the check')
    verdict, atoms = check.get('verdict'), obj.get('atoms')
    if verdict not in ('accept', 'revise'):
        raise SystemExit('the check\'s verdict is %r, neither "accept" nor "revise"' % verdict)
    if T['task'] == 'lexicon':
        if verdict == 'revise':
            raise SystemExit('the check asked for a revision: freeze the adjudication\'s reply (tasks.py lexicon-adjudicate), '
                             'not the lexicon pass\'s')
        if not isinstance(atoms, dict) or cr.get('prompt_sha256') != sha(tasks.check_prompt(did, case, atoms, items)):
            raise SystemExit('the check in %s did not check this lexicon: its reply answered another prompt than the check of '
                             'the reply in %s' % (opt('--checked-by'), path))
        built = {'replies': os.path.abspath(path), 'pass': R.get('pass'), 'reply_sha256': r['sha256'], 'prompt_sha256': r['prompt_sha256']}
    else:
        if verdict != 'revise':
            raise SystemExit('the check accepted the lexicon: freeze the lexicon pass\'s reply, as it was checked, not an '
                             'adjudication\'s')
        # The check the adjudication's task read: the same reply to the same check (two checks may reply alike).
        if [(T['inputs'].get('check') or {}).get(k) for k in ('reply_sha256', 'prompt_sha256')] != [cr['sha256'], cr.get('prompt_sha256')]:
            raise SystemExit('%s was made from another check than the one in %s: the adjudication decided another check'
                             % (opt('--task'), opt('--checked-by')))
        built = T['inputs'].get('lexicon')
    if opt('--built-by'):
        B, br = replies(opt('--built-by'), did)
        if [(built or {}).get(k) for k in ('reply_sha256', 'prompt_sha256')] != [br['sha256'], br.get('prompt_sha256')]:
            raise SystemExit('%s is not the lexicon reply the task read' % opt('--built-by'))
        built = dict(built, replies=os.path.abspath(opt('--built-by')), annotator=B.get('annotator'))
    # The lexicon, and the case record that goes with it.
    if not isinstance(atoms, dict) or not atoms:
        raise SystemExit('the reply has no "atoms" map')
    new_case = obj.get('case')
    if new_case is not None and T['task'] != 'lexicon-adjudicate':
        raise SystemExit('the lexicon pass\'s reply gives a case record: only the adjudication corrects it (K11)')
    frozen = case if new_case is None else new_case
    errors = ['%r is not a snake_case atom' % a for a in atoms if not ATOM.match(a)]
    errors += ['%s has no English' % a for a, g in atoms.items() if not isinstance(g, str) or not g.strip()]
    errors += ['the English of %s holds text aimed at a model (%s)' % (a, ', '.join(h)) for a, g in atoms.items()
               if isinstance(g, str) for h in [aimed_at_a_model(g)] if h]
    if new_case is not None:
        errors += case_errors(case, new_case)
    if isinstance(frozen, dict):
        errors += ['the case record\'s %s is not an atom of the lexicon' % a for a in sorted(case_atoms(frozen) - set(atoms))]
    if errors:
        raise SystemExit('the lexicon is refused:\n  ' + '\n  '.join(errors))
    lex = {a: atoms[a].strip() for a in sorted(atoms)}
    lex_text = json.dumps(lex, ensure_ascii=False, indent=1) + '\n'
    if new_case is None:
        case_path, case_text = os.path.abspath(os.path.join(ddir, 'case.json')), None
    else:
        case_path, case_text = os.path.join(os.path.dirname(os.path.abspath(out)), 'case.json'), json.dumps(new_case, ensure_ascii=False, indent=1) + '\n'
    prov = {'format': 'wag-lexicon-provenance/1', 'dataset': did, 'lexicon_sha256': sha(lex_text),
            'case': {'path': case_path, 'sha256': sha(case_text) if case_text is not None else tasks.sha_file(case_path), 'corrected': case_text is not None},
            'task': {'path': os.path.abspath(opt('--task')), 'task': T['task'], 'sha256': tasks.sha_file(opt('--task')), 'inputs': T['inputs']},
            'from': {'replies': os.path.abspath(path), 'pass': R.get('pass'), 'route': R.get('route'), 'kit': R.get('kit'),
                     'annotator': R.get('annotator'), 'reply_sha256': r['sha256'], 'prompt_sha256': r['prompt_sha256'],
                     'system_sha256': R.get('system_sha256')},
            'checked_by': {'replies': os.path.abspath(opt('--checked-by')), 'annotator': C.get('annotator'), 'reply_sha256': cr['sha256'],
                           'prompt_sha256': cr.get('prompt_sha256'), 'verdict': verdict, 'issues': check.get('issues') or []},
            'built_by': built, 'decisions': obj.get('decisions') if T['task'] == 'lexicon-adjudicate' else [],
            'atoms': len(lex), 'new_atoms': sorted(set(lex) - set(seed if isinstance(seed, dict) else {}))}
    files = [(case_path, case_text)] if case_text is not None else []
    publish(files + [(out, lex_text), (os.path.splitext(out)[0] + '.provenance.json', json.dumps(prov, ensure_ascii=False, indent=1) + '\n')])
    print('%s: %d atoms, %d new%s' % (out, len(lex), len(prov['new_atoms']), '; the case record corrected: %s' % case_path if case_text is not None else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
