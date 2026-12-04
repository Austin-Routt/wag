"""Check one voter's file against the ballots before it is combined.

    python3 -I check_votes.py BALLOTS_JSON VOTES_JSON

A votes file (format wag-votes/1) names its voter (name, model, provider) and the ballots' pins it was made on, and
gives, for every ballot and every field on it, a vote: "accept" (the gold's value is one the guidelines allow, an
accepted reading included) or "reject" (with the value the voter would give and a reason), or "abstain" (with a
reason). It prints what is wrong and exits 1, or prints a summary and exits 0.
"""
import json
import sys

VOTES = ('accept', 'reject', 'abstain')


def same_package(ballots, votes):
    """The votes were made on these ballots: their pins agree on the ballots' core files (all pins, for ballots made
    before the core was named). A file outside the core, such as one withdrawn from the package, does not count."""
    pins, mine = ballots.get('pins') or {}, votes.get('pins') or {}
    core = ballots.get('core') or sorted(pins)
    return bool(core) and all(k in mine and mine[k] == pins.get(k) for k in core)


def check(ballots, votes):
    errors = []
    if votes.get('format') != 'wag-votes/1':
        errors.append('format is not wag-votes/1')
    v = votes.get('voter') or {}
    for k in ('name', 'model', 'provider'):
        if not isinstance(v.get(k), str) or not v.get(k).strip():
            errors.append(f'voter.{k} missing')
    if not same_package(ballots, votes):
        errors.append('the pins are not the ballots\' (voted on other files)')
    want = {b['kialo_claim_id']: b for b in ballots['ballots']}
    got = {}
    for it in votes.get('items') or []:
        cid = it.get('kialo_claim_id')
        if cid in got:
            errors.append(f'{cid}: voted twice')
        got[cid] = it
    for cid in sorted(set(want) - set(got)):
        errors.append(f'{cid}: no vote')
    for cid in sorted(set(got) - set(want)):
        errors.append(f'{cid}: not a ballot')
    counts = {x: 0 for x in VOTES}
    for cid, b in want.items():
        it = got.get(cid)
        if it is None:
            continue
        fields = it.get('fields') or {}
        own = it.get('own')
        if own is not None and not (isinstance(own, dict) and set(own) <= set(b['fields'])):
            errors.append(f'{cid}: "own" is not your first-pass values of the ballot\'s fields')
        for f in sorted(set(fields) - set(b['fields'])):
            errors.append(f'{cid}: {f} is not on the ballot')
        for f in b['fields']:
            x = fields.get(f)
            if not isinstance(x, dict) or x.get('vote') not in VOTES:
                errors.append(f'{cid}: {f}: no vote of accept, reject or abstain')
                continue
            counts[x['vote']] += 1
            if x['vote'] in ('reject', 'abstain') and not (isinstance(x.get('why'), str) and x['why'].strip()):
                errors.append(f'{cid}: {f}: a {x["vote"]} without a reason')
            if x['vote'] == 'reject' and x.get('value') in (None, ''):
                if not (f == 'cq' and 'value' in x):          # "no question" is a value for cq
                    errors.append(f'{cid}: {f}: a reject without the value the voter would give')
    return errors, counts


def without_first_pass(votes):
    """The items whose "own" (the voter's first pass, VOTERS.md) gives no value."""
    return [it.get('kialo_claim_id') for it in votes.get('items') or []
            if not isinstance(it.get('own'), dict) or all(v is None for v in it['own'].values())]


def main(bpath, vpath):
    ballots = json.load(open(bpath, encoding='utf-8'))
    votes = json.load(open(vpath, encoding='utf-8'))
    errors, counts = check(ballots, votes)
    if errors:
        print('\n'.join(errors[:200]))
        print(f'{len(errors)} error(s)')
        sys.exit(1)
    nfp = len(without_first_pass(votes))
    print(f"{votes['voter']['name']} ({votes['voter']['model']}): {sum(counts.values())} votes: "
          + ', '.join(f'{k} {n}' for k, n in counts.items())
          + (f'; {nfp} item(s) without a first pass ("own")' if nfp else ''))


if __name__ == '__main__':
    main(*sys.argv[1:3])
