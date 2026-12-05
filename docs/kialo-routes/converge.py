"""Converge a run's independent passes into one dataset, by models only (docs/kialo-protocol.md, K19-K27; D143).

    python3 -I converge.py RUN_DIR --drafter NAME --out OUT_DIR [--provider NAME=PROVIDER ...] [--items ITEMS_JSON]
                           [--accept 0.99] [--min-providers 3] [--gold GOLD_JSON]

RUN_DIR is a `wag-llm annotate` run with the drafter's and the other providers' passes in annotations/, made by any
route (the API, or the package and Markdown routes through relay.py), and the reviewer's decisions in review/ where
the passes disagree (`--reviewer R`, or `--review-all`). A pass through relay.py has the provider "command" in
run.json: name its real provider with --provider NAME=PROVIDER.

For each claim, and each of the six fields D137 votes on (scheme, fit, role, polarity, cq and target, read as
ballots.py and agreement.py read them):
- **Votes.** Each other provider's value that equals the drafter's (consensus.py's same_value) is an accept, and any
  other value a reject. A missing or unresolved value is no vote. The drafter's provider does not vote, and the
  sessions of one provider are one voter, joined by majority (D137).
- **The posterior.** consensus.py's Bayesian Dawid-Skene combiner gives each field its posterior of being right. It
  learns the voters' rates only from claims the guidelines do not name.
- **Consensus (K25):** a field whose posterior is at least --accept, that every voting provider accepts, and on
  which at least --min-providers providers voted.
- **Contested:** every other field.
- **The reviewer's record.** WAG's reviewer reads the whole records wherever the passes differ: the scheme, premises,
  bindings, target and instances. So a claim it settled takes its adjudicated record, whatever the six fields say,
  provided it did not ask for a person. If it gave no adjudicated record but chose one annotator in every field, the
  claim takes that annotator's record. This is the whole-record check by a model other than the drafter.
  - The fields are then "adjudicated" (by a model), or "consensus" where the record keeps the value every provider
    agreed on.
  - A claim the reviewer did not settle keeps the drafter's record, with its contested fields "unresolved" (K27): no
    person decides in the pilot (D143).
- **Targets.** A record whose target names an instance of a record taken from another pass is renumbered to the
  instance of the converged target with the same conclusion. Where there is none, it is marked unresolved, with the
  reason.

**What it writes:**
- `OUT_DIR/converged.json`: a format-2 annotation file, one record per claim;
- `OUT_DIR/status.json`: each field's status, value, posterior and votes, and each record's source;
- `OUT_DIR/report.txt`: counts by field and status, and each provider's agreement with the drafter.

**With --gold** (the calibration kit on 13292), each status is scored against the gold, field by field, with its
accepted readings: the calibration K26 asks for.
"""
import collections, copy, importlib.util, json, os, re, sys
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
B2 = os.path.normpath(os.path.join(HERE, '..', 'kialo-batch2'))
FIELDS = ('scheme', 'fit', 'role', 'polarity', 'cq', 'target')
RELATION = ('role', 'polarity', 'cq', 'target')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ag = load('agreement_for_converge', os.path.join(B2, 'agreement.py'))
cons = load('consensus_for_converge', os.path.join(B2, 'votes', 'consensus.py'))


def file_name(name):
    return re.sub(r'[^A-Za-z0-9._-]+', '_', name).strip('_')


def value(f, rec, S):
    """A field's value in a record, or None where it is not given or not settled (D102)."""
    if rec is None:
        return None
    if f == 'target':
        if ag.relation_unsettled(rec):
            return None
        a = (rec.get('target') or {}).get('actual') or {}
        return {x: a.get(x) for x in ('claim', 'instance', 'part', 'formula')} if a.get('claim') else None
    if f in RELATION and ag.relation_unsettled(rec):
        return None
    v = ag.field_value(f, rec, S)
    return None if v is ag.UNRESOLVED or v == ag.UNRESOLVED else v


def flat(s):
    return re.sub(r'\s+', '', s) if isinstance(s, str) else s


def instances(rec):
    return [x for x in (rec or {}).get('instances') or [] if isinstance(x, dict)]


def conclusion(inst):
    c = inst.get('conclusion')
    return flat(c.get('formula')) if isinstance(c, dict) else None


def main(argv):
    if len(argv) < 1 or '--drafter' not in argv or '--out' not in argv:
        raise SystemExit(__doc__)
    run = argv[0]
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
    drafter, out = opt('--drafter'), opt('--out')
    accept, least = float(opt('--accept', '0.99')), int(opt('--min-providers', '3'))
    rj = json.load(open(os.path.join(run, 'run.json'), encoding='utf-8'))
    st = rj.get('settings', rj)
    provider = {p['name']: p.get('provider') for p in st.get('annotators') or []}
    for i, a in enumerate(argv):
        if a == '--provider':
            n, _, p = argv[i + 1].partition('=')
            provider[n] = p
    if drafter not in provider:
        raise SystemExit('the drafter %s is not an annotator of the run' % drafter)
    unnamed = [n for n, p in provider.items() if p in ('command', 'mock', None, '')]
    if unnamed:
        raise SystemExit('name the real provider of %s with --provider NAME=PROVIDER (relay.py passes run as "command")' % ', '.join(unnamed))
    items_path = opt('--items') or (os.path.join(st['dataset_dir'], 'items.json') if st.get('dataset_dir') else os.path.join(B2, 'items.json'))
    items = json.load(open(items_path, encoding='utf-8'))['items']
    order = [it['kialo_claim_id'] for it in items if it['kialo_claim_id'] in set(st.get('items') or [it['kialo_claim_id'] for it in items])]
    thesis = {it['kialo_claim_id'] for it in items if not it.get('kialo_parents')}
    A = {}
    for n in provider:
        p = os.path.join(run, 'annotations', file_name(n) + '.json')
        if os.path.exists(p):
            A[n] = {it['kialo_claim_id']: it for it in json.load(open(p, encoding='utf-8'))['items']}
    if drafter not in A:
        raise SystemExit('no annotations of the drafter %s in %s' % (drafter, run))
    reviews = {}
    rv_name = (st.get('reviewer') or {}).get('name')
    if rv_name and os.path.exists(os.path.join(run, 'review', 'model-' + file_name(rv_name) + '.json')):
        for rv in json.load(open(os.path.join(run, 'review', 'model-' + file_name(rv_name) + '.json'), encoding='utf-8')):
            reviews[rv['item']] = rv
    guide = os.path.join(st['dataset_dir'], 'guidelines.md') if st.get('dataset_dir') and os.path.exists(os.path.join(st['dataset_dir'], 'guidelines.md')) else os.path.join(B2, 'guidelines.md')
    named = set(re.findall(r'\b\d+\.\d+\b', open(guide, encoding='utf-8').read()))

    # The votes: each other provider's value against the drafter's, sessions of a provider joined by majority.
    dp = provider[drafter]
    units, raw, dval = [], collections.defaultdict(dict), {}
    for cid in order:
        d = A[drafter].get(cid)
        for f in FIELDS:
            if cid in thesis and f in RELATION:
                continue
            dv = value(f, d, A[drafter])
            if dv is None:
                continue
            u = (cid, f)
            units.append(u); dval[u] = dv
            for n, recs in A.items():
                if n == drafter or provider[n] == dp:
                    continue
                v = value(f, recs.get(cid), recs)
                if v is not None:
                    raw[provider[n]].setdefault(u, []).append(1 if cons.same_value(f, v, dv) else 0)
    votes = {}
    for p, byu in raw.items():
        votes[p] = {}
        for u, vs in byu.items():
            k1, k0 = vs.count(1), vs.count(0)
            if k1 != k0:
                votes[p][u] = 1 if k1 > k0 else 0
    train = [u for u in units if u[0] not in named]
    q, _, _, _ = cons.combine(units, votes, train=train or None)

    # Each claim's record and each field's status.
    conv, status, source = {}, {}, {}
    for cid in order:
        d = A[drafter].get(cid)
        if d is None:
            status[cid] = {'record': 'none', 'why': 'the drafter has no record of it'}
            continue
        fs = {}
        for f in FIELDS:
            u = (cid, f)
            if u not in dval:
                fs[f] = {'status': 'not voted', 'why': 'the thesis has no relation' if cid in thesis and f in RELATION else 'the drafter leaves it unresolved (D102)'}
                continue
            vs = {p: votes[p][u] for p in votes if u in votes[p]}
            ok = q[u] >= accept and len(vs) >= least and all(vs.values())
            fs[f] = {'status': 'consensus' if ok else 'contested', 'value': dval[u], 'posterior': round(q[u], 4),
                     'votes': {p: 'accept' if v else 'reject' for p, v in sorted(vs.items())}}
        rec, src = d, drafter
        rv = reviews.get(cid)
        pick = None
        if rv and not rv.get('error') and not rv.get('needs_human'):
            if isinstance(rv.get('adjudicated'), dict) and rv['adjudicated'].get('instances'):
                pick, src = dict(rv['adjudicated'], kialo_claim_id=cid), 'reviewer'
            else:
                who = {(c or {}).get('annotator') for c in (rv.get('fields') or {}).values()}
                if len(who) == 1 and None not in who and '' not in who and next(iter(who)) in A:
                    src = next(iter(who)); pick = A[src].get(cid)
        if pick is not None:
            # The reviewer read the whole records where the passes differ (the scheme, premises, bindings, target and
            # instances): its record stands, the whole-record check by a model other than the drafter.
            rec = pick
            for f, x in fs.items():
                if x['status'] in ('consensus', 'contested'):
                    v = value(f, rec, A.get(src, {}))
                    kept = v is not None and cons.same_value(f, v, x['value'])
                    if x['status'] == 'contested':
                        x.update(status='adjudicated', value=v)
                    elif not kept:
                        x.update(status='adjudicated', value=v, note='the reviewer changed a value every provider gave')
        else:
            why = 'the reviewer asked for a person' if rv and rv.get('needs_human') else ('the review failed: ' + rv['error'] if rv and rv.get('error') else 'not reviewed')
            for x in fs.values():
                if x['status'] == 'contested':
                    x.update(status='unresolved', why=why + ' (K27; no person in the pilot, D143)')
        conv[cid], source[cid] = copy.deepcopy(rec), src
        status[cid] = {'record': src, 'fields': fs}

    # Targets at an instance of a record from another pass: renumbered by the conclusion, or marked unresolved.
    for cid in order:
        rec = conv.get(cid)
        act = ((rec or {}).get('target') or {}).get('actual') if rec else None
        if not isinstance(act, dict) or not isinstance(act.get('instance'), str) or act.get('claim') not in conv:
            continue
        tc, ref = act['claim'], act['instance']
        follow = source[cid] if source[cid] != 'reviewer' else (((reviews.get(cid) or {}).get('fields') or {}).get('target') or {}).get('annotator') or drafter
        if source[tc] == follow:
            continue
        old = next((x for x in instances(A.get(follow, {}).get(tc)) if x.get('id') == ref), None)
        new = [x for x in instances(conv[tc]) if old is not None and conclusion(x) == conclusion(old)]
        if len(new) == 1:
            act['instance'] = new[0]['id']
        else:
            act['instance'] = {'unresolved': 'its target %s comes from another pass, with no one instance of the same conclusion' % ref}
            status[cid]['target_instance'] = 'unresolved: renumbering found no single instance with the same conclusion'

    os.makedirs(out, exist_ok=True)
    base = json.load(open(os.path.join(run, 'annotations', file_name(drafter) + '.json'), encoding='utf-8'))
    doc = {k: v for k, v in base.items() if k != 'items'}
    doc.update(annotator='converged', items=[conv[c] for c in order if c in conv])
    json.dump(doc, open(os.path.join(out, 'converged.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    meta = {'format': 'wag-converged-status/1', 'run': os.path.abspath(run), 'drafter': drafter, 'drafter_provider': dp,
            'voters': sorted(votes), 'accept': accept, 'min_providers': least, 'reviewer': rv_name, 'claims': status}

    # The report, and the calibration against a gold.
    counts = collections.Counter((f, x['status']) for s in status.values() for f, x in (s.get('fields') or {}).items())
    lines = ['converged %d claims of %d; drafter %s (%s); voting providers: %s' % (len(conv), len(order), drafter, dp, ', '.join(sorted(votes)) or 'none')]
    rp = provider.get(rv_name) or (st.get('reviewer') or {}).get('provider')
    if rv_name and rp in set(provider[n] for n in A):
        lines.append('WARNING: the reviewer %s is of the provider %s, which also annotated: K19 asks for a provider that annotated nothing' % (rv_name, rp))
        meta['warnings'] = lines[-1:]
    for f in FIELDS:
        lines.append('  %-9s ' % f + '  '.join('%s %d' % (s, counts[(f, s)]) for s in ('consensus', 'adjudicated', 'unresolved', 'not voted') if counts[(f, s)]))
    for p in sorted(votes):
        n1 = sum(votes[p].values()); n = len(votes[p])
        lines.append('  %s agrees with the drafter on %d of %d fields' % (p, n1, n))
    if opt('--gold'):
        G = {it['kialo_claim_id']: it for it in json.load(open(opt('--gold'), encoding='utf-8'))['items']}
        score = collections.defaultdict(lambda: [0, 0])
        for cid, s in status.items():
            g = G.get(cid)
            for f, x in (s.get('fields') or {}).items():
                if g is None or x['status'] == 'not voted':
                    continue
                gv = value(f, g, G)
                if gv is None:
                    continue
                readings = []
                if f in ('target', 'cq'):
                    for r in ((g.get('target') or {}).get('accepted') or []):
                        readings.append({k: r.get(k) for k in ('claim', 'instance', 'part', 'formula')} if f == 'target' else (r.get('cq') or ''))
                v = x.get('value')
                right = v is not None and x['status'] != 'unresolved' and cons.same_value(f, v, gv, readings)
                k = (f, x['status'], 'named' if cid in named else 'not named')
                score[k][0] += right; score[k][1] += 1
        meta['calibration'] = {'|'.join(k): {'right': r, 'n': n} for k, (r, n) in sorted(score.items())}
        lines.append('against the gold (right / n), by field, status, and whether the guidelines name the claim:')
        for (f, s, nm), (r, n) in sorted(score.items()):
            lines.append('  %-9s %-11s %-9s %d / %d' % (f, s, nm, r, n))
    json.dump(meta, open(os.path.join(out, 'status.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(os.path.join(out, 'report.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
