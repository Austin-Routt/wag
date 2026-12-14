"""Read the replies of the package or Markdown route into one file the relay serves (K28).

    python3 -I import_replies.py PROMPTS.json OUT.json --name NAME --model MODEL --provider PROVIDER
                                 --route package|markdown [--pass PASS] [--kit KIT_DIR | --no-kit] SOURCE [SOURCE ...]

PROMPTS.json is one of:
  - `wag-llm prompts`' output: a claim's reply has its kialo_claim_id and an instances list;
  - `wag-llm prompts --review RUN`'s: a review has its kialo_claim_id and "fields" or "adjudicated";
  - tasks.py's: a task's reply has its id and the task's reply_key, such as the lexicon's "atoms".

A SOURCE is one of, and each reply records which as its "source":
  - a package's replies/ folder: each <kialo_claim_id>.json file is one reply, read whole ("kit-file");
  - a chat service's export of the conversation (a .json file): only the assistant's turns are read,
    and in them the ```json blocks ("export");
  - a saved page of the conversation (any other file): its ```json blocks are read ("saved-page"). Such a page holds
    the user's turns too, so a block that repeats one of the kit's own (a claim, the worked example)
    is refused, as everywhere. A saved page is not refused: its replies say so, and converge.py reports, for each
    annotator, how many of its replies came from each source (revision 3; the review of revision 2, B E4).

**The kit a reply answered** (revision 3; the review of revision 2: A E1, C E1, D E9). A reply is bound to the kit it
answered, not to whatever PROMPTS.json is given at import:
  - a replies/ folder inside a kit (beside the kit's MANIFEST.json) names its own kit; any other SOURCE takes the kit
    of --kit KIT_DIR: the folder kits.py built, or its package/ or markdown/ folder;
  - --kit may be given more than once. Each then binds the SOURCEs after it, up to the next --kit, and a SOURCE before
    the first is refused unless it is a kit's own replies/ folder. So a chat's saved pages (or exports) of the kit a
    claim was first asked in, and of a kit of claims asked again (kits.py --claims), join in one import, each bound to
    its own kit, as the package route's replies/ folders do (stage 2b of wave 2, 14 December 2026: a chat's copy lost
    whole answers, and the claims were asked again by both routes). Given once, --kit binds every such SOURCE, wherever
    it stands, as before;
  - the kit's system_sha256 must be PROMPTS.json's, and the kit's prompt_sha256 of each claim the digest of that
    claim's prompt in PROMPTS.json. A kit of another system prompt is refused whole. A reply to a claim whose prompt
    in the kit is not PROMPTS.json's answered other prompts: it is refused, and listed in answered_other_prompts;
  - the kit's dataset and task must be PROMPTS.json's, its task as kits.py names it (task_of); each kit's, when the
    import reads several. A kit of another dataset or task is refused whole, and the refusal says what the kit and
    PROMPTS.json each say. The kits were compared only with each other, so a kit of another dataset or task, of
    PROMPTS.json's system prompt and claims' prompts, was imported as answering them (the independent review of
    6 December, E2);
  - a reply with no kit is refused. Only --no-kit takes one, and the replies file then records "kit": null, so that
    a run can say so. A kit's own replies/ folder cannot be read with --no-kit, nor with --kit naming another kit
    (the --kit that binds the SOURCEs around it, when --kit is given more than once).

**What binds it** (R3.1; the reviews of revision 3: A E4, B routes W1):
  - the kit at hand must be as kits.py issued it: each file its MANIFEST.json's files map pins (SYSTEM.md, the items, the
    parts, the READMEs) still has its sha256, else the import is refused, since a reply to an edited kit may have answered
    other prompts. The replies/ folder, which the annotator fills, is not checked;
  - a chat export's reply is taken only for a prompt the export's user turns hold (line ends and trailing spaces aside):
    they show that the chat was asked it. Any other is refused, and listed in answered_other_prompts;
  - each reply records who bound it to its kit: "bound_by": "kit" for a kit's own replies/ folder, "operator" for any
    other source (--kit, or --no-kit). Nothing in a reply taken out of its kit says which prompt it answered.

A reply is taken only when it is one JSON object with a kialo_claim_id and an instances list, with
no member given twice (Go refuses those; json.loads would keep the last and hide them), and is not
a block of the outgoing kit. Each reply is kept as its raw text, with its sha256, and bound to the
dataset, the system prompt's sha256 and its claim's prompt's sha256, which the relay checks before
serving it. A claim answered twice the same way keeps one reply; answered twice differently, it
keeps none and is listed as ambiguous. Claims of PROMPTS.json with no reply are listed as missing,
and replies to claims it does not hold as extra. Replies are "imported", not validated: the relay
replays them through `wag-llm annotate`, which parses and checks them; a missing claim is recorded
there as a failure, not an answer.

The tools that read a stored reply later (lexicon.py, tasks.py, align.py) read it as this importer reads one
(reply_object): the JSON object of its ```json blocks, else the whole text. So a reply the API route stored raw, in a
code fence, reads as the package route's does (verifier B of the review of revision 2). A reply whose blocks hold two
different objects answered twice, and is refused on every route, as a claim answered twice differently is refused here
(R3.1; the reviews of revision 3: B routes E3; verifier V2's two_blocks_routes.py).
"""
import hashlib, json, os, re, sys

FENCE = re.compile(r'```(?:json|JSON)?[ \t]*\n(.*?)\n[ \t]*```', re.S)
FORMAT = 'wag-route-replies/2'


def sha(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


class Duplicate(ValueError):
    pass


def strict(pairs):
    seen = {}
    for k, v in pairs:
        if k in seen:
            raise Duplicate('the member %r is given twice' % k)
        seen[k] = v
    return seen


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def blocks(text):
    for m in FENCE.finditer(text):
        body = m.group(1).strip()
        if body.startswith('{'):
            yield body


def reply_object(text):
    """The JSON object a stored reply holds, read as this importer reads a reply: the object of its ```json blocks, else
    the whole text. So `wag-llm ask`'s raw replies, which a model often fences, read as the package route's do (revision
    3; verifier B of the review of revision 2, probe 3). A member given twice is refused (Duplicate), and so is anything
    but one object (ValueError): a block that does not parse, and two blocks of two different objects, such as an
    "accept" and, "on reflection", a "revise". The API route read the first and froze on it, where the chat route refuses
    a claim answered twice differently (R3.1; the reviews of revision 3: B routes E3; verifier V2's two_blocks_routes.py).
    One object given twice is one reply."""
    bodies = list(blocks(text))
    found = {}
    for body in bodies or [text]:
        obj = json.loads(body, object_pairs_hook=strict)
        if not isinstance(obj, dict):
            raise ValueError('the reply is not one JSON object')
        found.setdefault(canonical(obj), obj)
    if len(found) > 1:
        raise ValueError('the reply holds %d different JSON objects: it answers twice, differently, and is refused, as a claim '
                         'answered twice differently is (K42)' % len(found))
    return next(iter(found.values()))


def stored_reply(R, key, path):
    """The reply a replies file (wag-route-replies/2, this importer's or `wag-llm ask`'s) stores for KEY, refused
    (SystemExit) when the file is not one, holds no reply for KEY, or the reply's text no longer has the sha256 stored
    with it: it was changed after it was stored (revision 3; the review of revision 2, D E8)."""
    if not isinstance(R, dict) or R.get('format') != FORMAT:
        raise SystemExit('%s is not a replies file (%s)' % (path, FORMAT))
    r = (R.get('replies') or {}).get(key)
    if not isinstance(r, dict) or not isinstance(r.get('text'), str):
        raise SystemExit('%s holds no reply for %s' % (path, key))
    if sha(r['text']) != r.get('sha256'):
        raise SystemExit('the reply for %s in %s no longer has its sha256: it was changed after it was stored' % (key, path))
    return r


def kit_blocks(P):
    """The canonical form of every JSON object in the outgoing kit: the system prompt and each claim's prompt."""
    out = set()
    for text in [P['system']] + [it['prompt'] for it in P['items']]:
        for body in blocks(text):
            try:
                out.add(canonical(json.loads(body)))
            except ValueError:
                pass
    return out


USER_ROLES = ('user', 'human')   # a user's turn: "user" (ChatGPT's export and most), "human" (Claude's chat_messages)


def assistant_texts(doc):
    """The text of every assistant turn in a chat export (turns)."""
    return [t for who, t in turns(doc) if who == 'assistant']


def user_texts(doc):
    """The text of every user turn in a chat export (turns): what the chat was asked."""
    return [t for who, t in turns(doc) if who in USER_ROLES]


def plain(text):
    """Text as a prompt is looked for in a chat export's user turns: its line ends "\\n", each line without trailing spaces,
    and no blank line at either end. A chat service may change those; it does not change a prompt's words."""
    return '\n'.join(line.rstrip() for line in text.replace('\r\n', '\n').replace('\r', '\n').split('\n')).strip('\n')


def turns(doc):
    """(role, text) of every turn in a chat export, whatever its service's shape: a message with role, sender or
    author.role (in lower case), its text in content (a string, or parts with text) or text. A message is a turn, and
    what it holds is not searched for more turns: an object with role "assistant" quoted inside a user's turn is not the
    model's reply (revision 3; the review of revision 2: C E1, and A's sub-audit W8). A turn's role survives an author
    that is a string (A's sub-audit N3)."""
    def role(m):
        a = m.get('author')
        r = m.get('role') or m.get('sender') or (a.get('role') if isinstance(a, dict) else None)
        return r.lower() if isinstance(r, str) else None

    def text_of(m):
        c = m.get('content')
        if isinstance(c, str):
            return c
        if isinstance(c, dict) and isinstance(c.get('parts'), list):
            return '\n'.join(p for p in c['parts'] if isinstance(p, str))
        if isinstance(c, list):
            return '\n'.join(p.get('text', '') for p in c if isinstance(p, dict) and isinstance(p.get('text'), str))
        return m.get('text') if isinstance(m.get('text'), str) else ''
    found = []
    def walk(x):
        if isinstance(x, dict):
            who = role(x)
            if who is not None:
                found.append((who, text_of(x)))
                return
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(doc)
    return found


def read_text(path):
    # utf-8-sig: a byte order mark at the start of a file, which Windows editors write, is not part of the reply (the review
    # of 13 December 2026: such a file was "unparsed" with "Unexpected UTF-8 BOM (decode using utf-8-sig)").
    with open(path, encoding='utf-8-sig') as f:
        return f.read()


def read_source(src):
    """(origin, raw text, source, asked) of each candidate reply in a folder ("kit-file"), a chat export ("export") or a
    saved page ("saved-page"). ASKED is, for an export, its user turns as plain text, which must hold the prompt its reply
    answered (R3.1); None for the others."""
    if os.path.isdir(src):
        for f in sorted(os.listdir(src)):
            if f.endswith('.json'):
                yield '%s/%s' % (src, f), read_text(os.path.join(src, f)).strip(), 'kit-file', None
        return
    text = read_text(src)
    if src.endswith('.json'):
        try:
            doc = json.loads(text)
        except ValueError:
            doc = None
        if isinstance(doc, (dict, list)):
            answers = assistant_texts(doc)
            if not answers:
                raise SystemExit('%s: a JSON file with no assistant turn: give a chat export, or a replies/ folder' % src)
            asked = [plain(t) for t in user_texts(doc)]
            for t, turn in enumerate(answers, 1):
                for i, body in enumerate(blocks(turn), 1):
                    yield '%s#turn%d.%d' % (src, t, i), body, 'export', asked
            return
    for i, body in enumerate(blocks(text), 1):
        yield '%s#%d' % (src, i), body, 'saved-page', None


def kit_manifest(kit, route):
    """The MANIFEST.json of the kit KIT names: its own, or that of its ROUTE's folder (kits.py builds package/ and
    markdown/ from the same prompts)."""
    for m in (os.path.join(kit, 'MANIFEST.json'), os.path.join(kit, route, 'MANIFEST.json')):
        if os.path.isfile(m):
            return m
    raise SystemExit('%s is not a kit: it holds no MANIFEST.json (give the folder kits.py built, or its %s/ folder)' % (kit, route))


def own_kit(src):
    """The MANIFEST.json of the kit a replies/ folder is in, or None."""
    m = os.path.join(os.path.dirname(os.path.abspath(src)), 'MANIFEST.json')
    return m if os.path.isdir(src) and os.path.isfile(m) else None


def read_kit(m):
    """A kit's manifest, and what binds a reply to it: the system prompt's sha256 and each item's prompt's."""
    with open(m, 'rb') as f:
        raw = f.read()
    try:
        M = json.loads(raw)
    except ValueError:
        M = None
    if not isinstance(M, dict) or not isinstance(M.get('system_sha256'), str) or not isinstance(M.get('prompt_sha256'), dict):
        raise SystemExit('%s is not the MANIFEST.json of a kit (kits.py): it pins no system prompt and prompts' % m)
    return M, (M['system_sha256'], canonical(M['prompt_sha256'])), {'path': os.path.abspath(m), 'sha256': hashlib.sha256(raw).hexdigest(), 'route': M.get('route')}


def task_of(doc):
    """The task a prompts file is for, or a kit (its MANIFEST.json) is of, as kits.py names a kit's task: the "task" of a
    task's prompts (wag-task-prompts/1: tasks.py's lexicon, lexicon-check, lexicon-adjudicate and atoms-align, and
    ask_check.py's scheme-check), else "annotation". `wag-llm prompts`' first-pass prompts (which a reviewer's own reading
    answers too) and its review prompts name no task, and kits.py names the kit of either "annotation": a review is told
    from a first pass by its system prompt, which is compared too. A kit built before kits.py named its task (5 December)
    is one of first-pass prompts, the only ones it took."""
    return doc.get('task', 'annotation')


def not_as_issued(M, m):
    """The files of the kit whose MANIFEST.json (M) is at m that are not as kits.py issued them: each file its files map
    pins, missing or of another sha256 (R3.1; the reviews of revision 3, A E4: an item edited after the kit was built, an
    adjudication instruction added, was imported as answering the kit's prompt). The replies/ folder, which the
    annotator fills, is not checked."""
    files = M.get('files')
    if not isinstance(files, dict):
        return ['MANIFEST.json (it pins no files)']
    root, out = os.path.dirname(os.path.abspath(m)), []
    for rel, digest in sorted(files.items()):
        parts = rel.split('/')
        if parts[0] == 'replies':
            continue
        path = os.path.join(root, *parts)
        if os.path.isabs(rel) or '..' in parts or not os.path.isfile(path):
            out.append('%s (missing)' % rel)
            continue
        with open(path, 'rb') as f:
            if hashlib.sha256(f.read()).hexdigest() != digest:
                out.append(rel)
    return out


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else ''
    route = opt('--route')
    if route not in ('package', 'markdown'):
        raise SystemExit('--route must be package or markdown')
    with open(argv[0], encoding='utf-8') as f:
        P = json.load(f)
    if P.get('format') not in ('wag-first-pass-prompts/1', 'wag-task-prompts/1', 'wag-review-prompts/1') or sha(P['system']) != P.get('system_sha256'):
        raise SystemExit('%s is not the output of `wag-llm prompts` (or of `--review`) or of tasks.py, or its system prompt does not match its sha256' % argv[0])
    task = P['format'] == 'wag-task-prompts/1'
    idkey, need = ('id', P['reply_key']) if task else ('kialo_claim_id', 'review' if P['format'] == 'wag-review-prompts/1' else 'instances')
    prompt_sha = {it[idkey]: sha(it['prompt']) for it in P['items']}
    expected = list(prompt_sha)
    echoes = kit_blocks(P)
    kit_at = [i for i, a in enumerate(argv) if a == '--kit']
    if any(i + 1 >= len(argv) for i in kit_at):
        raise SystemExit('--kit needs a KIT_DIR')
    skip = {i for k in ('--name', '--model', '--provider', '--route', '--pass') if k in argv for i in (argv.index(k), argv.index(k) + 1)}
    skip |= {j for i in kit_at for j in (i, i + 1)}
    skip |= {i for i, a in enumerate(argv) if a == '--no-kit'}
    placed = [(i, a) for i, a in enumerate(argv[2:], 2) if i not in skip]
    sources = [a for _, a in placed]
    if not sources:
        raise SystemExit('no SOURCE given')
    # A replies file names who answered: the later steps read the name (relay.py --reviewer, converge.py's votes). Until 13
    # December 2026 an import without --name wrote an annotator named "" and exited 0. (An undeclared provider is refused
    # where it matters, by the lexicon chain.)
    if not (opt('--name') or '').strip():
        raise SystemExit('--name is required: the replies file records who answered (the kit\'s replies/ANNOTATOR.txt says who)')
    # The kit each source answered (revision 3; the review of revision 2, A E1, C E1, D E9): its own, for a kit's
    # replies/ folder, else --kit's. One import reads the replies of the kits of PROMPTS.json's system prompt, dataset
    # and task, each by either of its routes: the kit a claim was first asked in, and a kit of claims asked again
    # (kits.py --claims). Each reply is bound to its own kit's prompt for its claim, and records that kit (the
    # run-through of revision 3.1 by subagents, F17: a reading refused and asked again in a kit of its own could not
    # join the others, "the sources answered 2 kits of different prompts: import each kit's replies apart", and
    # `wag-llm prompts --review --own` takes one file).
    # --kit given more than once binds the sources after each (14 December 2026): a chat's saved pages of two kits, the
    # first and one of claims asked again, could not join in one import, for one --kit bound every page, and a kit's own
    # replies/ folder beside it was refused as answering "a kit of other prompts".
    no_kit = '--no-kit' in argv
    if no_kit and kit_at:
        raise SystemExit('give --kit KIT_DIR or --no-kit, not both')
    kits_given = {i: read_kit(kit_manifest(argv[i + 1], route)) for i in kit_at}

    def kit_given(pos):
        """The kit --kit gives the SOURCE at POS: the one --kit, wherever it stands; of several, the last before it."""
        if len(kit_at) == 1:
            return kits_given[kit_at[0]]
        before = [i for i in kit_at if i < pos]
        return kits_given[before[-1]] if before else None

    kit_of, bindings = {}, {}
    for pos, src in placed:
        own, given_kit = own_kit(src), kit_given(pos)
        if own and no_kit:
            raise SystemExit('%s is the replies/ folder of the kit %s: it names its kit, so --no-kit does not apply' % (src, own))
        k = read_kit(own) if own else given_kit
        if own and given_kit and k[1] != given_kit[1]:
            raise SystemExit('%s is the replies/ folder of the kit %s, but --kit names a kit of other prompts (%s)' % (src, own, given_kit[2]['path']))
        if k is None and not no_kit:
            raise SystemExit('%s has no kit: a reply is bound to the kit it answered. Give it with --kit KIT_DIR (the folder '
                             'kits.py built), or read the replies with --no-kit, which the replies file records%s'
                             % (src, '. --kit is given more than once, and each binds the SOURCEs after it, so give the kit '
                                     'before this one' if len(kit_at) > 1 else ''))
        kit_of[src] = k
        if k is not None:
            bindings.setdefault(k[1], []).append(k)
    used = [k for ks in bindings.values() for k in ks]
    M = used[0][0] if used else None
    for KM, _, info in used:
        if KM['system_sha256'] != P['system_sha256']:
            raise SystemExit('the kit %s answered another system prompt (sha256 %s...) than %s\'s (%s...): its replies answered '
                             'other prompts, and are refused. Read them with the prompts the kit was built from'
                             % (info['path'], KM['system_sha256'][:12], argv[0], P['system_sha256'][:12]))
        if (KM.get('dataset'), KM.get('task')) != (M.get('dataset'), M.get('task')):
            raise SystemExit('the kits %s and %s are of other datasets or tasks (%s, %s; %s, %s): import each kit\'s replies '
                             'apart' % (used[0][2]['path'], info['path'], M.get('dataset'), M.get('task'), KM.get('dataset'), KM.get('task')))
    # Each kit is of PROMPTS.json's dataset and task (the independent review of 6 December, E2). The kits were compared
    # with the first kit only, and each claim's prompt by its digest: a kit of another dataset or task, of PROMPTS.json's
    # system prompt and claims' prompts, was imported as answering them, and its replies recorded as PROMPTS.json's dataset's.
    for KM, _, info in used:
        if (KM.get('dataset'), task_of(KM)) != (P.get('dataset'), task_of(P)):
            raise SystemExit('the kit %s is of the dataset %s and the task %s, but %s is of the dataset %s and the task %s: its '
                             'replies answered the prompts of another dataset or task, and are refused. Read them with the '
                             'prompts the kit was built from' % (info['path'], KM.get('dataset'), task_of(KM), argv[0],
                                                                 P.get('dataset'), task_of(P)))
    # The kit at hand is the kit as issued (R3.1; the reviews of revision 3, A E4).
    for path, KM in sorted({info['path']: KM for KM, _, info in used}.items()):
        changed = not_as_issued(KM, path)
        if changed:
            raise SystemExit('the kit of %s is not as kits.py issued it: %s changed since it was built (its MANIFEST.json pins '
                             'them), so its replies may have answered other prompts than the kit\'s. Build the kit again from '
                             'the prompts, and have its claims answered anew' % (path, ', '.join(changed)))
    prompt_text = {it[idkey]: plain(it['prompt']) for it in P['items']}
    got, unparsed, echoed, other = {}, [], [], []
    for src in sources:
        k = kit_of[src]
        bound_by = 'kit' if own_kit(src) else 'operator'
        for origin, raw, source, asked in read_source(src):
            try:
                obj = json.loads(raw, object_pairs_hook=strict)
            except Duplicate as e:
                unparsed.append({'origin': origin, 'error': str(e)}); continue
            except ValueError as e:
                # A reply a model fenced (```json ... ```) is read as every later reader of a stored reply reads it, and as
                # the README says the importer does: the object of its blocks (reply_object). Until 13 December 2026 a
                # kit's fenced reply file was "unparsed" with "Expecting value: line 1 column 1 (char 0)".
                try:
                    obj = reply_object(raw) if list(blocks(raw)) else None
                except Duplicate as e2:
                    unparsed.append({'origin': origin, 'error': str(e2)}); continue
                except ValueError as e2:
                    unparsed.append({'origin': origin, 'error': str(e2)[:160]}); continue
                if obj is None:
                    unparsed.append({'origin': origin, 'error': 'not one JSON object (%s)' % str(e)[:120]}); continue
            cid = obj.get(idkey) if isinstance(obj, dict) else None
            if not isinstance(cid, str) or not cid.strip():
                unparsed.append({'origin': origin, 'error': 'no %s' % idkey}); continue
            if canonical(obj) in echoes:
                echoed.append({'origin': origin, idkey: cid}); continue
            if need == 'instances' and not isinstance(obj.get('instances'), list):
                unparsed.append({'origin': origin, 'error': 'no instances list: not an annotation in the guidelines\' format'}); continue
            if need == 'review' and not ('fields' in obj or 'adjudicated' in obj):
                unparsed.append({'origin': origin, 'error': 'neither "fields" nor "adjudicated": not a review'}); continue
            if need not in ('instances', 'review') and need not in obj:
                unparsed.append({'origin': origin, 'error': 'no "%s": not a reply to the %s task' % (need, P.get('task'))}); continue
            if k is not None and cid in prompt_sha and k[0]['prompt_sha256'].get(cid) != prompt_sha[cid]:
                kp = k[0]['prompt_sha256'].get(cid)
                other.append({idkey: cid, 'origin': origin, 'why': ('the kit carries no prompt for it' if kp is None else
                              'the kit\'s prompt for it (sha256 %s...) is not %s\'s (%s...)' % (str(kp)[:12], argv[0], prompt_sha[cid][:12]))})
                continue
            # A chat export's reply answered a prompt its user turns hold (R3.1; the reviews of revision 3: A E4, B routes W1).
            if asked is not None and cid in prompt_text and not any(prompt_text[cid] in turn for turn in asked):
                other.append({idkey: cid, 'origin': origin, 'why': 'its prompt is in no user turn of the export: the export does '
                              'not show that the chat was asked it'})
                continue
            got.setdefault(cid, []).append({'text': raw, 'sha256': sha(raw), 'origin': origin, 'source': source, 'bound_by': bound_by,
                                            'kit': None if k is None else k[2]['path'], 'canonical': canonical(obj)})
    replies, repeated, ambiguous = {}, [], []
    for cid, rs in got.items():
        if len({r['canonical'] for r in rs}) > 1:
            ambiguous.append({idkey: cid, 'origins': [r['origin'] for r in rs]}); continue
        if len(rs) > 1:
            repeated.append(cid)
        r = rs[0]
        replies[cid] = {'text': r['text'], 'sha256': r['sha256'], 'origin': r['origin'], 'source': r['source'], 'bound_by': r['bound_by'],
                        'kit': r['kit'], 'model': opt('--model'), 'prompt_sha256': prompt_sha.get(cid), 'status': 'imported'}
    manifests = []
    for _, _, info in used:
        if info not in manifests:
            manifests.append(info)
    kit = None if M is None else {'dataset': M.get('dataset'), 'task': M.get('task'), 'system_sha256': M['system_sha256'], 'manifests': manifests}
    doc = {'format': FORMAT, 'dataset': P['dataset'], 'system_sha256': P['system_sha256'], 'route': route, 'kit': kit,
           'pass': opt('--pass') or P.get('task', ''),
           'annotator': {'name': opt('--name'), 'model': opt('--model'), 'provider': opt('--provider')},
           'replies': {c: replies[c] for c in expected if c in replies},
           'missing': [c for c in expected if c not in replies], 'extra': sorted(c for c in replies if c not in prompt_sha),
           'repeated': sorted(repeated), 'ambiguous': sorted(ambiguous, key=lambda a: a[idkey]),
           'answered_other_prompts': other, 'echoes_refused': echoed, 'unparsed': unparsed}
    with open(argv[1], 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print('%s: %d replies imported, not yet validated, of %d claims; %d missing, %d extra, %d ambiguous, %d repeated, '
          '%d that answered other prompts refused, %d blocks of the kit refused, %d unparsed; %s'
          % (argv[1], len(doc['replies']), len(expected), len(doc['missing']), len(doc['extra']), len(ambiguous), len(repeated),
             len(other), len(echoed), len(unparsed), 'no kit (--no-kit)' if kit is None else
             'bound to the kit %s' % manifests[0]['path'] if len(manifests) == 1 else
             'bound to the %d kits %s' % (len(manifests), ', '.join(m['path'] for m in manifests))))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
