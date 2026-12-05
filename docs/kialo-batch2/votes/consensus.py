"""Combine the voters' votes on the gold's fields: a binary Bayesian Dawid and Skene model, inferred by variational
Bayes (Simpson and Gurevych 2019, the IBCC of their framework, for two classes; Dawid and Skene 1979).

    python3 -I consensus.py BALLOTS_JSON VOTES_DIR OUT_JSON [--accept 0.99] [--redraft 0.05] [--pool]
                            [--audits AUDITS_JSON] [--exclude NAME,...] [--separate]
                            [--drafter-provider PROVIDER] [--audit-sample N --seed SEED]

Each unit is one field of one item. Its hidden truth is whether the gold's value there is right (1) or wrong (0).
Each voter k has, for each field f (or for all fields, with --pool), a sensitivity s, the chance it accepts a right
value, and a specificity c, the chance it rejects a wrong one, with Beta(2, 1) priors (better than random, as the
paper's priors on the confusion matrix's diagonal); the share of right values has a Beta(2, 2) prior. The rates and
the share are learnt only from the units of the claims the guidelines do not name (disclosed ones are left out;
with --train-all, from every unit); none leaves the priors alone (the review of revision 2, D E3). An abstention
is no vote. A unit a person has verified, or an audit has settled, is clamped to its value, which also teaches the
model each voter's error rates (semi-supervised, as the paper's code allows). A unit is "accepted" when its
posterior that the value is right is at least --accept, sent back to be redrafted when it is at most --redraft, and
sent to a person otherwise. The model assumes voters err independently given the truth; models that share training
do not, so its probabilities are checked against the person's audits before its cut-offs are trusted.

Sub-agents of one model are one voter: the votes files of one family (the same provider and model) are joined by
majority, unit by unit, a tie being no vote, before they are combined, since copies of one model err together (with
--separate each file is a voter). A voter that drafted the gold (voter.drafted) does not vote on it.

With --drafter-provider, a field is accepted only if a voter of another provider voted on it (D137): a field the
posterior would accept that no such voter voted on "awaits another provider". With --audit-sample N and --seed, N of
the items verified by consensus are drawn for the person's audit (random.Random(SEED), the seed recorded).
"""
import collections
import json
import math
import os
import random
import sys
sys.dont_write_bytecode = True  # no __pycache__ beside check_votes.py: the tree stays clean

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # check_votes.py beside it, also under python3 -I
import check_votes  # noqa: E402


# The six fields' normaliser, fields.py beside this file, loaded by its path as the batch's scripts load gojson.py
# (case GJ1): not through sys.path or sys.modules, where another folder's copy may be; and without writing bytecode
# into the checkout.
def _load_fields():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'wag_fields', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fields.py'))
    module = importlib.util.module_from_spec(spec)
    before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = before
    return module


_fields = _load_fields()

PRIOR_RIGHT = (2.0, 2.0)
PRIOR_VOTER = (2.0, 1.0)          # Beta(a, b) for both the sensitivity and the specificity: better than random


def digamma(x):
    """psi(x) for x > 0: the recurrence up to 6, then the asymptotic series."""
    r = 0.0
    while x < 6.0:
        r -= 1.0 / x
        x += 1.0
    f = 1.0 / (x * x)
    return r + math.log(x) - 0.5 / x - f * (1.0 / 12 - f * (1.0 / 120 - f * (1.0 / 252 - f * (1.0 / 240 - f / 132))))


def elog(a, b):
    """E[ln p] and E[ln (1 - p)] under Beta(a, b)."""
    d = digamma(a + b)
    return digamma(a) - d, digamma(b) - d


def combine(units, votes, clamp=None, pool=False, iters=500, tol=1e-10, train=None):
    """units: [(claim, field)]; votes: {voter: {unit: 1 accept or 0 reject}}; clamp: {unit: 0 or 1}; train: the units
    the model is learnt from (all, if None): a unit whose answer the voters may have read (a claim the guidelines code
    by name) tells nothing of how well they judge, so it is left out of the learning, and only receives what was
    learnt elsewhere. Both the voters' error rates and the share of right values are learnt from the training units
    only, since the share feeds back into the rates; an empty training set leaves the priors alone (the review of
    revision 2, D E3, A N3: the share had been summed over every unit, and flipping only the excluded votes moved a
    training unit's posterior from 0.9996 to 0.2721).
    Returns (q: {unit: P(right)}, params: {(voter, field or '*'): [sa, sb, ca, cb]}, rho: (a, b), iterations)."""
    clamp = clamp or {}
    train = None if train is None else set(train)
    fit_units = units if train is None else [u for u in units if u in train]
    key = (lambda k, f: (k, '*')) if pool else (lambda k, f: (k, f))
    q = {}
    for u in units:
        if u in clamp:
            q[u] = float(clamp[u])
            continue
        vs = [votes[k][u] for k in sorted(votes) if u in votes[k]]
        q[u] = (sum(vs) + 1.0) / (len(vs) + 2.0)
    it = 0
    for it in range(1, iters + 1):
        par = collections.defaultdict(lambda: [PRIOR_VOTER[0], PRIOR_VOTER[1], PRIOR_VOTER[0], PRIOR_VOTER[1]])
        for k in sorted(votes):
            for u, v in votes[k].items():
                if train is not None and u not in train:
                    continue
                p, a = q[u], par[key(k, u[1])]
                if v == 1:
                    a[0] += p          # accepted a right value
                    a[3] += 1.0 - p    # accepted a wrong one
                else:
                    a[1] += p          # rejected a right value
                    a[2] += 1.0 - p    # rejected a wrong one
        r1 = PRIOR_RIGHT[0] + sum(q[u] for u in fit_units)
        r0 = PRIOR_RIGHT[1] + sum(1.0 - q[u] for u in fit_units)
        lr, l1r = elog(r1, r0)
        new = {}
        for u in units:
            if u in clamp:
                new[u] = float(clamp[u])
                continue
            l1, l0 = lr, l1r
            for k in sorted(votes):
                if u not in votes[k]:
                    continue
                a = par[key(k, u[1])]
                es, e1s = elog(a[0], a[1])
                ec, e1c = elog(a[2], a[3])
                if votes[k][u] == 1:
                    l1 += es
                    l0 += e1c
                else:
                    l1 += e1s
                    l0 += ec
            m = max(l1, l0)
            new[u] = math.exp(l1 - m) / (math.exp(l1 - m) + math.exp(l0 - m))
        delta = max((abs(new[u] - q[u]) for u in units), default=0.0)
        q = new
        if delta < tol:
            break
    return q, dict(par), (r1, r0), it


def families(votes, voters, by='model'):
    """Join the voters of one family (provider and model; with by='provider', every model of one provider) by
    majority, unit by unit; a tie is no vote. Models of one provider share training, so the main reading of a vote
    with several of them joins them by provider."""
    groups = collections.defaultdict(list)
    for k in sorted(votes):
        groups[(voters[k].get('provider'), voters[k].get('model') if by == 'model' else '*')].append(k)
    jv, jm = {}, {}
    for (prov, model), ks in sorted(groups.items(), key=lambda g: g[1][0]):
        if len(ks) == 1:
            jv[ks[0]], jm[ks[0]] = votes[ks[0]], voters[ks[0]]
            continue
        name = f'{prov}/{model} ({len(ks)} sub-agents)' if by == 'model' else f'{prov} ({len(ks)} voters)'
        jv[name] = {}
        for u in set().union(*(votes[k] for k in ks)):
            x = [votes[k][u] for k in ks if u in votes[k]]
            if 2 * sum(x) != len(x):
                jv[name][u] = 1 if 2 * sum(x) > len(x) else 0
        jm[name] = {'model': model, 'provider': prov, 'drafted': False, 'members': ks}
    return jv, jm


def read_votes(ballots, folder, exclude=(), separate=False, by='model', package=None):
    units = [(b['kialo_claim_id'], f) for b in ballots['ballots'] for f in b['fields']]
    votes, voters, reasons = {}, {}, collections.defaultdict(dict)
    held = collections.defaultdict(dict)       # unit -> {voter: (reservation or abstain, value, why)}
    refused, own = {}, collections.defaultdict(dict)   # files not counted; unit -> {voter: first-pass value}
    for name in sorted(os.listdir(folder)):
        if not name.endswith('.json'):
            continue
        doc = json.load(open(os.path.join(folder, name), encoding='utf-8'))
        if doc.get('format') != 'wag-votes/1':
            continue
        errors, _ = check_votes.check(ballots, doc, package, partial=True)   # a file that fails is not counted
        if errors:
            print(f'{name}: not counted, it fails the check: ' + '; '.join(errors[:3]))
            refused[name] = errors[:10]
            continue
        v = doc['voter']
        k = v['name']
        if k in exclude:
            continue
        if v.get('drafted'):
            print(f'{name}: {k} drafted the gold and does not vote on it')
            continue
        if k in votes:
            raise SystemExit(f'{name}: the voter {k} twice')
        voters[k] = {x: v.get(x) for x in ('model', 'provider', 'drafted')}
        votes[k] = {}
        for it in doc['items']:
            for f, o in (it.get('own') or {}).items():
                own[(it['kialo_claim_id'], f)][k] = o
            for f, x in (it.get('fields') or {}).items():
                u = (it['kialo_claim_id'], f)
                if x.get('vote') in ('accept', 'reject'):      # a reservation is not fitted: it is held (below)
                    votes[k][u] = 0 if x['vote'] == 'reject' else 1
                    if x['vote'] == 'reject':
                        reasons[u][k] = {'value': x.get('value'), 'why': x.get('why')}
                if x.get('vote') in ('reservation', 'abstain'):
                    held[u][k] = {'vote': x['vote'], 'value': x.get('value'), 'why': x.get('why')}
    providers = {k: voters[k].get('provider') for k in voters}
    if not separate:
        votes, voters = families(votes, voters, by)
    return units, votes, voters, reasons, held, refused, own, providers


def same_value(f, mine, gold, readings=()):
    """Whether a first-pass value is the gold's (or an accepted reading's), by the six fields' normaliser (fields.py):
    a target by its claim without its instance, and its part, since the blind pass shows no instance; None, "", "-"
    and "none" are all "no question"."""
    return _fields.same_value(f, mine, gold, readings)


def contested_blind(values, own, providers, least=3):
    """The units whose blind first passes, read provider by provider, mostly differ from the gold's value in most of the
    providers that coded them (at least `least` providers): defensible after the gold is shown, perhaps, but not what
    independent coders produce (the second vote, 4 December 2026). {unit: (providers differing, providers)}."""
    out = {}
    for u, mine in own.items():
        g = (values.get(u[0]) or {}).get(u[1])
        if g is None:
            continue
        readings = g.get('accepted_readings') or []
        by = collections.defaultdict(list)
        for k, o in mine.items():
            if o is not None:
                by[providers.get(k)].append(same_value(u[1], o, g['value'], readings))
        differ = [p for p, xs in by.items() if 2 * sum(xs) < len(xs)]
        if len(by) >= least and 2 * len(differ) > len(by):
            out[u] = (len(differ), len(by))
    return out


def main(argv):
    args, opts = [], {}
    it = iter(argv)
    for a in it:
        if a in ('--pool', '--separate', '--train-all'):
            opts[a[2:]] = True
        elif a.startswith('--'):
            opts[a[2:]] = next(it)
        else:
            args.append(a)
    bpath, folder, out = args
    t_acc, t_red = float(opts.get('accept', 0.99)), float(opts.get('redraft', 0.05))
    ballots = json.load(open(bpath, encoding='utf-8'))
    units, votes, voters, reasons, held, refused, own, providers = read_votes(ballots, folder,
                                                     tuple(filter(None, opts.get('exclude', '').split(','))),
                                                     separate=bool(opts.get('separate')), by=opts.get('join', 'model'),
                                                     package=os.path.dirname(os.path.abspath(bpath)))
    disclosed = {b['kialo_claim_id'] for b in ballots['ballots'] if b.get('disclosed')}
    train = None if opts.get('train-all') else {u for u in units if u[0] not in disclosed}
    clamp = {}
    for b in ballots['ballots']:
        if b.get('verified_by_a_person'):
            for f in b['fields']:
                clamp[(b['kialo_claim_id'], f)] = 1
    if 'audits' in opts:
        for a in json.load(open(opts['audits'], encoding='utf-8'))['audits']:
            clamp[(a['kialo_claim_id'], a['field'])] = 1 if a['right'] else 0
    q, par, rho, n = combine(units, votes, clamp, pool=bool(opts.get('pool')), train=train)
    other = opts.get('drafter-provider')
    if not other:
        raise SystemExit('--drafter-provider is required: D137 verifies no field without a voter of another provider')
    vpath = os.path.join(os.path.dirname(os.path.abspath(bpath)), 'gold-values.json')
    values = json.load(open(vpath, encoding='utf-8'))['values'] if os.path.exists(vpath) else \
        {b['kialo_claim_id']: b['fields'] for b in ballots['ballots'] if all('value' in x for x in b['fields'].values())}
    blind = contested_blind(values, own, providers)
    for u, (d, n) in blind.items():
        held[u]['first passes'] = {'vote': 'contested blind', 'why': f'{d} of {n} providers\' blind codings differ'}
    decided = {}
    for u in units:
        d = 'person' if u in clamp else 'accept' if q[u] >= t_acc else 'redraft' if q[u] <= t_red else 'to a person'
        if d == 'accept' and (held.get(u) or reasons.get(u)):
            d = 'to a person'                  # a reservation, an abstention or a reject goes to the person (D137 v2):
            #                                    after the gold is shown, voters accept nearly everything, so the model
            #                                    can hold a field right against a reject; a wrong accept costs most
        if d == 'accept' and other and not any(u in votes[k] and voters[k].get('provider') != other for k in votes):
            d = 'awaits another provider'
        decided[u] = d
    items = collections.OrderedDict()
    for (cid, f) in units:
        items.setdefault(cid, {})[f] = {'p_right': round(q[(cid, f)], 6), 'decision': decided[(cid, f)],
                                        'votes': {k: votes[k].get((cid, f)) for k in sorted(votes)},
                                        'rejections': reasons.get((cid, f), {}), 'held': held.get((cid, f), {})}
    status = {cid: ('verified by a person' if all(v['decision'] == 'person' for v in fs.values()) else
                    'verified by consensus' if all(v['decision'] in ('accept', 'person') for v in fs.values()) else
                    'to redraft' if any(v['decision'] == 'redraft' for v in fs.values()) else
                    'to a person' if any(v['decision'] == 'to a person' for v in fs.values()) else
                    'awaits another provider')
              for cid, fs in items.items()}
    sample = None
    if 'audit-sample' in opts:
        if 'seed' not in opts:
            raise SystemExit('--audit-sample needs --seed, which is recorded with the sample')
        pool_ = sorted(c for c, st in status.items() if st == 'verified by consensus')
        k = min(int(opts['audit-sample']), len(pool_))
        sample = {'seed': opts['seed'], 'drawn_from': len(pool_),
                  'items': sorted(random.Random(opts['seed']).sample(pool_, k))}
    rates = {f'{k}|{f}': {'sensitivity': round(a[0] / (a[0] + a[1]), 4), 'specificity': round(a[2] / (a[2] + a[3]), 4)}
             for (k, f), a in sorted(par.items())}
    doc = {'format': 'wag-consensus/1', 'model': 'binary Bayesian Dawid-Skene (IBCC), variational Bayes',
           'pins': ballots['pins'], 'voters': voters, 'thresholds': {'accept': t_acc, 'redraft': t_red},
           'pooled': bool(opts.get('pool')), 'iterations': n, 'share_right': round(rho[0] / sum(rho), 4),
           'clamped': len(clamp), 'voter_rates': rates, 'status': status, 'items': items,
           'counts': dict(collections.Counter(decided.values())), 'item_counts': dict(collections.Counter(status.values())),
           'drafter_provider': other, 'audit_sample': sample,
           'learnt_from': ('every unit' if train is None else
                           f'{len(train)} of {len(units)} units: the claims the guidelines do not name (the voters\' '
                           'rates and the share of right values)'),
           'disclosed': sorted(disclosed), 'not_counted': refused,
           'contested_blind': {f'{c} {f}': f'{d} of {n} providers' for (c, f), (d, n) in sorted(blind.items())}}
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, indent=1, ensure_ascii=False)
    print(f"{len(units)} fields, {len(votes)} voters, {n} iterations; fields: {doc['counts']}; items: {doc['item_counts']}")


if __name__ == '__main__':
    main(sys.argv[1:])
