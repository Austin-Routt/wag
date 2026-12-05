"""Write the alignment of the atoms a run's passes proposed, from the adjudicator's reply (docs/kialo-protocol.md, K12;
D142, amended; revision 3, A8).

    python3 -I align.py REPLIES.json TASK.json --out ALIGN.json

D142, as amended: "after all passes, the adjudicator aligns the proposed atoms (one meaning, one atom), each alignment
recorded, and targets are compared after alignment, raw and aligned agreement both kept."

- TASK.json is what `tasks.py atoms-align RUN_DIR DATASET_DIR ANNOTATOR_PROMPTS.json` writes: every atom the run's
  passes propose (each record's proposed_atoms), with the English each pass gave it and the claims whose records
  propose it, and the frozen lexicon.
- REPLIES.json holds the adjudicator's reply to it (import_replies.py's or `wag-llm ask`'s). It is read as the
  importer reads a reply: the first JSON object in a ```json block, else the whole text.

**The reply is refused** when:
- it did not answer TASK.json: its prompt_sha256 is not the digest of the task's prompt, or its replies file is of
  another dataset or pass; or its text no longer has the sha256 stored with it;
- the run's passes changed since the task was made (the sha256 of their files, which the task recorded);
- a proposed atom is in no decision, or in two; a decision names an atom no pass proposed;
- a decision's "to" is not snake_case, or is neither an atom of the lexicon nor a new atom with its English, or is a
  proposed atom that is itself aligned to another (an alignment is one step);
- a new atom is not snake_case, is in the lexicon, is the "to" of no decision, or its English is empty or aimed at a
  model (lexicon.py's rules, K9).

**It writes** ALIGN.json, in the format the build spec of revision 3 gives (§1.5):

    {"format": "wag-atom-alignment/1", "dataset": ..., "run": RUN_DIR (absolute),
     "map": {each proposed atom, as some pass wrote it: the atom it is aligned to},
     "new_atoms": {each aligned atom not in the lexicon: its English},
     "decisions": [{"atoms": [...], "to": ..., "why": ...}, ...],
     "from": {"replies": REPLIES.json (absolute), "reply_sha256": ..., "prompt_sha256": ...}}

`converge.py --align ALIGN.json` rewrites each pass's atoms by "map" before it reads any value, and reports agreement
raw and aligned. The new atoms enter the lexicon of a later wave only by a recorded change (K12).
"""
import hashlib, importlib.util, json, os, sys
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


lexicon = load('lexicon_for_align', os.path.join(HERE, 'lexicon.py'))
tasks = lexicon.tasks
FORMAT = 'wag-atom-alignment/1'
sha = lambda s: hashlib.sha256(s.encode('utf-8')).hexdigest()


def alignment(decisions, new, proposed, lex):
    """The map from each proposed atom to the atom it is aligned to, and why the decisions cannot be taken, if they
    cannot."""
    errors, m = [], {}
    for d in decisions:
        for a in d['atoms']:
            if a not in proposed:
                errors.append('%r is in a decision, but no pass proposed it' % a)
            elif a in m:
                errors.append('%s is in two decisions' % a)
            else:
                m[a] = d['to']
    errors += ['%s is in no decision' % a for a in sorted(proposed) if a not in m]
    tos = {d['to'] for d in decisions}
    for t in sorted(tos):
        if not lexicon.ATOM.match(t):
            errors.append('%r is not a snake_case atom' % t)
        elif t not in lex and t not in new:
            errors.append('%s is neither an atom of the lexicon nor a new atom with its English' % t)
        if t in m and m[t] != t:
            errors.append('atoms are aligned to %s, which is itself aligned to %s' % (t, m[t]))
    for a, g in new.items():
        if not lexicon.ATOM.match(a):
            errors.append('the new atom %r is not a snake_case atom' % a)
        if a in lex:
            errors.append('the new atom %s is in the lexicon' % a)
        if a not in tos:
            errors.append('no decision aligns an atom to the new atom %s' % a)
        if not isinstance(g, str) or not g.strip():
            errors.append('the new atom %s has no English' % a)
        elif lexicon.aimed_at_a_model(g):
            errors.append('the English of %s holds text aimed at a model (%s)' % (a, ', '.join(lexicon.aimed_at_a_model(g))))
    return m, errors


def main(argv):
    if len(argv) < 2 or '--out' not in argv:
        raise SystemExit(__doc__)
    path, tpath, out = argv[0], argv[1], argv[argv.index('--out') + 1]
    T = lexicon.read_json(tpath)
    if (not isinstance(T, dict) or T.get('format') != tasks.FORMAT or T.get('task') != 'atoms-align' or len(T.get('items') or []) != 1
            or not isinstance(T.get('align'), dict) or not isinstance((T.get('inputs') or {}).get('run'), dict)):
        raise SystemExit('%s is not an atoms-align task, as tasks.py writes it' % tpath)
    did, item, A = T['dataset'], T['items'][0], T['align']
    R, r = lexicon.replies(path, did)
    if r.get('prompt_sha256') != sha(item['prompt']):
        raise SystemExit('the reply in %s did not answer %s: its prompt\'s sha256 is not the task\'s' % (path, tpath))
    if R.get('pass') != T['task']:
        raise SystemExit('%s holds the replies of the pass %r, not of the task %s' % (path, R.get('pass'), T['task']))
    # The passes are still those the task collected: the alignment covers exactly the atoms the run proposes.
    files = T['inputs']['run'].get('annotations') or {}
    now = {n: tasks.sha_file(os.path.join(A['run'], 'annotations', tasks.file_name(n) + '.json')) for n in files}
    if now != files:
        raise SystemExit('the passes of %s changed since %s was made (%s): make the task again, and align them anew'
                         % (A['run'], tpath, ', '.join(sorted(n for n in files if now[n] != files[n]))))
    obj = lexicon.read_reply(r, 'the reply')
    decisions, new = obj.get('decisions'), obj.get('new_atoms') or {}
    if not isinstance(decisions, list) or not all(isinstance(d, dict) and isinstance(d.get('atoms'), list) and d['atoms']
                                                  and all(isinstance(a, str) for a in d['atoms']) and isinstance(d.get('to'), str) for d in decisions):
        raise SystemExit('the reply\'s "decisions" are not a list of {"atoms": [...], "to": "...", "why": "..."}')
    if not isinstance(new, dict):
        raise SystemExit('the reply\'s "new_atoms" is not a map of atom to English')
    m, errors = alignment(decisions, new, A['proposed'], A['lexicon'])
    if errors:
        raise SystemExit('the alignment is refused:\n  ' + '\n  '.join(errors))
    doc = {'format': FORMAT, 'dataset': did, 'run': A['run'],
           'map': {a: m[a] for a in A['proposed']}, 'new_atoms': {a: new[a].strip() for a in sorted(new)}, 'decisions': decisions,
           'from': {'replies': os.path.abspath(path), 'reply_sha256': r['sha256'], 'prompt_sha256': r['prompt_sha256']}}
    lexicon.publish([(out, json.dumps(doc, ensure_ascii=False, indent=1) + '\n')])
    print('%s: %d proposed atoms aligned to %d, %d of them new' % (out, len(m), len(set(m.values())), len(doc['new_atoms'])))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
