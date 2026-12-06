"""Write the alignment of the atoms a run's passes proposed, from the adjudicator's reply (docs/kialo-protocol.md, K12;
D142, amended; revision 3, A8).

    python3 -I align.py REPLIES.json TASK.json --out ALIGN.json

D142, as amended: "after all passes, the adjudicator aligns the proposed atoms (one meaning, one atom), each alignment
recorded, and targets are compared after alignment, raw and aligned agreement both kept."

- TASK.json is what `tasks.py atoms-align RUN_DIR DATASET_DIR ANNOTATOR_PROMPTS.json` writes: every atom the run's
  passes propose (each record's proposed_atoms), and every atom the records the reviewer wrote whole in its reviews
  propose (under the name review:NAME), with the English each gave it and the claims whose records propose it, and the
  frozen lexicon.
- REPLIES.json holds the adjudicator's reply to it (import_replies.py's or `wag-llm ask`'s). It is read as the
  importer reads a reply: the first JSON object in a ```json block, else the whole text.

**The reply is refused** when:
- it did not answer TASK.json: its prompt_sha256 is not the digest of the task's prompt, or its replies file is of
  another dataset or pass, or of another system prompt than the task's (R3.1; the reviews of revision 3, B routes E1);
  or its text no longer has the sha256 stored with it; or it holds two different objects (import_replies.py);
- the run's passes, or the reviewer's reviews, changed since the task was made (the sha256 of their files, which the
  task recorded);
- a proposed atom is in no decision and not deferred, or in two decisions; a decision names an atom no pass proposed;
- a decision's "to" is not snake_case, or is neither an atom of the lexicon nor a new atom with its English, or is a
  proposed atom that is itself aligned to another (an alignment is one step), or is deferred;
- a new atom is not snake_case, is in the lexicon, is the "to" of no decision, or its English is empty or aimed at a
  model (lexicon.py's rules, K9);
- **a merge of different English without its reason** (W5; R3.1; the reviews of revision 3: A E7, B routes E5): the
  proposals aligned to one atom, by one decision or by several, gave different English (two wordings are two), and a
  decision that aligns them gives no "same_meaning", why they mean one thing in this discussion. Decisions are keyed by spelling, so two passes
  that proposed "bank", one for a financial institution and one for a river bank, could not be aligned apart, and the
  merge that gives one sense the other's English everywhere was taken: equivocation (Damer 1980, quoted in Walton 1996,
  Fallacies Arising from Ambiguity, printed p. 41). Any reason was taken, "They share an English word." among them, for
  the two senses of "bank" (the independent review of 6 December, W6 and W7). Such proposals cannot be aligned until
  their records are corrected, so the reply defers them instead; claim-scoped decisions come later. converge.py's
  report lists every merge with its reason;
- **a deferral** (W6, W7) that gives no reason ("why", how the meanings of its proposals differ), defers an atom no
  record proposes, or one twice, or one that a decision aligns or aligns others to.

**It writes** ALIGN.json, in the format the build spec of revision 3 gives (§1.5), with R3.1's members (its spec, §1.1):

    {"format": "wag-atom-alignment/1", "dataset": ..., "run": RUN_DIR (absolute),
     "map": {each proposed atom not deferred, as some pass wrote it: the atom it is aligned to},
     "new_atoms": {each aligned atom not in the lexicon: its English},
     "decisions": [{"atoms": [...], "to": ..., "why": ..., "same_meaning": ... (where given)}, ...],
     "deferred": [{"atom": ..., "why": ...}, ...] (only where the reply defers an atom),
     "from": {"replies": REPLIES.json (absolute), "reply_sha256": ..., "prompt_sha256": ...},
     "proposals": [{"pass": ..., "claim": ..., "atom": ..., "english": ...}, ...],
     "inputs": {"<pass name>": sha256 of its file, ..., "review:<reviewer>": sha256 of its review file (where the run
                has a reviewer; null before it has a review), "task": sha256 of TASK.json}}

"proposals" is every proposal it aligned or deferred, the task's (the passes' and the reviewer's records'), sorted by
pass, claim, atom and English (proposal_key). `converge.py --align ALIGN.json` recomputes them from the passes and the
reviews it reads and refuses any difference: an alignment made before a pass changed in place, before a continued run
added a record, or before the review, aligns other proposals (A's alignment_resume.py, B's stale-map probe; E3). It
rewrites each pass's atoms and the reviewer's records' by "map" before it reads any value, and reports agreement raw
and aligned. A deferred atom is in no map: converge.py holds every record that reads it, its target unresolved where
the target's formula reads it, so that no record is released with a merged meaning. A file without "deferred" is read
as before. The new atoms enter the lexicon of a later wave only by a recorded change (K12).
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


def proposal_key(p):
    """The order of ALIGN.json's proposals: by pass, claim, atom and English (an English that is not text, by its JSON)."""
    return tuple(x if isinstance(x, str) else json.dumps(x, sort_keys=True) for x in (p['pass'], p['claim'], p['atom'], p['english']))


def english(e):
    """An English as merges compare it: as written, so that two wordings are two Englishes, as converge.py's report
    compares them when it lists the merges (R3.1 §1.1)."""
    return json.dumps(e, sort_keys=True, ensure_ascii=False)


def merges(decisions, proposed, m):
    """Why the decisions that give one atom to proposals of different English cannot be taken ([] when they can): the
    proposals aligned to one atom, by one decision or by several, gave different English, and a decision that aligns them
    gives no "same_meaning" (W5; R3.1; the reviews of revision 3: A E7, B routes E5)."""
    errors = []
    for t in sorted(set(m.values())):
        said = sorted({u['english'] if isinstance(u['english'], str) else json.dumps(u['english'])
                       for a, b in m.items() if b == t for u in proposed[a]}, key=english)
        if len({english(e) for e in said}) < 2:
            continue
        for d in decisions:
            why = d.get('same_meaning')
            if d['to'] == t and not (isinstance(why, str) and why.strip()):
                errors.append('the decision aligning %s to %s gives one atom to proposals of different English (%s) without '
                              '"same_meaning": if they mean one thing in this discussion, it says why there; if not, they cannot '
                              'be aligned until their records are corrected' % (', '.join(d['atoms']), t, '; '.join(said)))
    return errors


def alignment(decisions, new, proposed, lex, deferred=()):
    """The map from each proposed atom to the atom it is aligned to, and why the decisions and the deferrals cannot be
    taken, if they cannot. DEFERRED is the reply's deferrals, [{"atom", "why"}]: each a proposed atom in no decision and
    aligned to by none, with its reason (W6, W7 of the independent review of 6 December)."""
    errors, m = [], {}
    for d in decisions:
        for a in d['atoms']:
            if a not in proposed:
                errors.append('%r is in a decision, but no pass proposed it' % a)
            elif a in m:
                errors.append('%s is in two decisions' % a)
            else:
                m[a] = d['to']
    later = set()
    for x in deferred:
        a, why = x['atom'], x.get('why')
        if a in later:
            errors.append('%s is deferred twice' % a)
        later.add(a)
        if a not in proposed:
            errors.append('%r is deferred, but no record proposes it' % a)
        if not (isinstance(why, str) and why.strip()):
            errors.append('the deferral of %s gives no reason: its "why" says how the meanings of its proposals differ' % a)
        if a in m:
            errors.append('%s is deferred and in a decision: an atom is aligned or deferred, not both' % a)
    errors += ['%s is in no decision, and not deferred' % a for a in sorted(proposed) if a not in m and a not in later]
    tos = {d['to'] for d in decisions}
    for t in sorted(tos):
        if not lexicon.ATOM.match(t):
            errors.append('%r is not a snake_case atom' % t)
        elif t not in lex and t not in new:
            errors.append('%s is neither an atom of the lexicon nor a new atom with its English' % t)
        if t in m and m[t] != t:
            errors.append('atoms are aligned to %s, which is itself aligned to %s' % (t, m[t]))
        if t in later:
            errors.append('atoms are aligned to %s, which is deferred: its meanings are not one' % t)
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
    errors += merges(decisions, proposed, m)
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
    if R.get('system_sha256') != T.get('system_sha256'):
        raise SystemExit('the reply in %s answered another system prompt (sha256 %s...) than %s\'s (%s...): it was made under '
                         'another instrument' % (path, str(R.get('system_sha256'))[:12], tpath, str(T.get('system_sha256'))[:12]))
    # The passes are still those the task collected: the alignment covers exactly the atoms the run proposes.
    files = T['inputs']['run'].get('annotations') or {}
    if 'task' in files:                       # ALIGN.json's inputs keep the passes' digests by name beside the task's
        raise SystemExit('a pass is named "task", the name ALIGN.json\'s inputs give the task\'s digest: rename the pass')
    now = {n: tasks.sha_file(os.path.join(A['run'], 'annotations', tasks.file_name(n) + '.json')) for n in files}
    if now != files:
        raise SystemExit('the passes of %s changed since %s was made (%s): make the task again, and align them anew'
                         % (A['run'], tpath, ', '.join(sorted(n for n in files if now[n] != files[n]))))
    # And so is the reviewer's file, whose records' proposals the task collected beside the passes' (E3).
    reviewed = T['inputs']['run'].get('review') or {}
    seen = {n: tasks.sha_file(tasks.review_file(A['run'], n)) for n in reviewed}
    if seen != reviewed:
        raise SystemExit('the review of %s changed since %s was made (%s): make the task again, and align them anew'
                         % (A['run'], tpath, ', '.join(os.path.relpath(tasks.review_file(A['run'], n), A['run']) for n in sorted(reviewed))))
    obj = lexicon.read_reply(r, 'the reply')
    decisions, new, deferred = obj.get('decisions'), obj.get('new_atoms') or {}, obj.get('deferred') or []
    if not isinstance(decisions, list) or not all(isinstance(d, dict) and isinstance(d.get('atoms'), list) and d['atoms']
                                                  and all(isinstance(a, str) for a in d['atoms']) and isinstance(d.get('to'), str) for d in decisions):
        raise SystemExit('the reply\'s "decisions" are not a list of {"atoms": [...], "to": "...", "why": "..."}')
    if not isinstance(new, dict):
        raise SystemExit('the reply\'s "new_atoms" is not a map of atom to English')
    if not isinstance(deferred, list) or not all(isinstance(x, dict) and isinstance(x.get('atom'), str) for x in deferred):
        raise SystemExit('the reply\'s "deferred" is not a list of {"atom": "...", "why": "..."}')
    m, errors = alignment(decisions, new, A['proposed'], A['lexicon'], deferred)
    if errors:
        raise SystemExit('the alignment is refused:\n  ' + '\n  '.join(errors))
    # What it aligned (§1.1 of R3.1's spec): every proposal, and the sha256 of each pass's file, of the reviewer's and of
    # the task, so that converge.py --align refuses an alignment of other proposals (the reviews of revision 3: A E7,
    # B routes E4; the independent review of 6 December, E3).
    proposals = sorted(({'pass': u['pass'], 'claim': u['claim'], 'atom': a, 'english': u['english']} for a, us in A['proposed'].items() for u in us),
                       key=proposal_key)
    doc = {'format': FORMAT, 'dataset': did, 'run': A['run'],
           'map': {a: m[a] for a in A['proposed'] if a in m}, 'new_atoms': {a: new[a].strip() for a in sorted(new)}, 'decisions': decisions}
    if deferred:
        doc['deferred'] = [{'atom': x['atom'], 'why': x['why'].strip()} for x in deferred]
    inputs = dict(now)
    inputs.update((tasks.review_pass(n), s) for n, s in sorted(seen.items()))
    inputs['task'] = tasks.sha_file(tpath)
    doc.update({'from': {'replies': os.path.abspath(path), 'reply_sha256': r['sha256'], 'prompt_sha256': r['prompt_sha256']},
                'proposals': proposals, 'inputs': inputs})
    lexicon.publish([(out, json.dumps(doc, ensure_ascii=False, indent=1) + '\n')])
    print('%s: %d proposed atoms aligned to %d, %d of them new%s' % (out, len(m), len(set(m.values())), len(doc['new_atoms']),
                                                                    ', %d deferred' % len(deferred) if deferred else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
