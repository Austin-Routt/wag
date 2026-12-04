"""Check one voter's file against the ballots before it is combined (D137, version 2).

    python3 -I check_votes.py BALLOTS_JSON VOTES_JSON

A votes file (format wag-votes/1) names its voter (name, model, provider; a voter that drafted the gold does not
vote on it) and the package it was made on (its pins), and gives for every ballot:
- "own": the voter's first-pass value for every field on the ballot, written before it saw the gold (VOTERS.md);
- "fields": a vote on each field: "accept" (the gold's value is right), "reservation" (the guidelines allow it, but
  the voter holds another value better supported, or is unsure: with that value and a reason), "reject" (with the
  value the voter would give and a reason) or "abstain" (with a reason);
- optionally a "note".
Every value is checked for its type and, where the guidelines list the values, against that list; a scheme against
walton.yml's ids, a question against questions.json's. The package's files beside BALLOTS_JSON are hashed against the
pins: a changed file is refused. It prints what is wrong and exits 1, or prints a summary and exits 0.
"""
import hashlib
import json
import os
import sys

VOTES = ('accept', 'reservation', 'reject', 'abstain')
ROLES = {'none', 'independent_pro', 'independent_con', 'rebuttal', 'undercutter', 'premise_attack', 'premise_backing',
         'cq_answer', 'action_amendment', 'clarification'}          # guidelines §2 item 4
FITS = {'explicit', 'reconstructed', 'fragment', 'none'}             # guidelines §2 item 2
POLARITIES = {'for', 'against'}                                      # guidelines §5 item 8
PARTS = {'conclusion', 'premise', 'exception', 'inference'}          # guidelines §2 item 5 and §4
TARGET_KEYS = ('claim', 'instance', 'part', 'formula')


def same_package(ballots, votes):
    """The votes were made on these ballots: their pins agree on the ballots' core files (all pins, for ballots made
    before the core was named). A file outside the core, such as one withdrawn from the package, does not count."""
    pins, mine = ballots.get('pins') or {}, votes.get('pins') or {}
    core = ballots.get('core') or sorted(pins)
    return bool(core) and all(k in mine and mine[k] == pins.get(k) for k in core)


def changed_files(folder, ballots):
    """The pinned files beside the ballots whose sha256 is not their pin (a file not there is not checked: gold.json,
    say, which the package names by its hash only)."""
    out = []
    for name, want in sorted((ballots.get('pins') or {}).items()):
        p = os.path.join(folder, name)
        if os.path.isfile(p) and hashlib.sha256(open(p, 'rb').read()).hexdigest() != want:
            out.append(name)
    return out


def vocabulary(folder):
    """The scheme ids and question names of the package beside the ballots, or None where its files are not there."""
    schemes = questions = None
    p = os.path.join(folder, 'walton-schemes.json')
    if os.path.isfile(p):
        schemes = set(json.load(open(p, encoding='utf-8'))['schemes']) | {'none', 'other'}
    p = os.path.join(folder, 'questions.json')
    if os.path.isfile(p):
        questions = {''}
        for q in json.load(open(p, encoding='utf-8'))['schemes'].values():
            for kind in ('questions', 'game'):
                questions |= {x['q'] for x in q.get(kind) or []}
    return schemes, questions


def bad_value(field, v, vocab, first_pass=False):
    """Why v cannot be a value of field, or None."""
    schemes, questions = vocab
    if field == 'target':
        if v is None or v == '-':
            return None if first_pass else 'a target is claim, instance, part and formula'
        if not isinstance(v, dict) or not set(v) <= set(TARGET_KEYS) or (not first_pass and set(v) != set(TARGET_KEYS)):
            return 'a target is {claim, instance, part, formula}'
        if not all(x is None or isinstance(x, str) for x in v.values()):
            return 'a target\'s parts are text'
        if v.get('part') not in (None, *PARTS):
            return f'part {v.get("part")!r} is not one of {sorted(PARTS)}'
        return None
    if not isinstance(v, str):
        return f'{field} is text, not {type(v).__name__}'
    allowed = {'fit': FITS, 'role': ROLES, 'polarity': POLARITIES, 'scheme': schemes, 'cq': questions}.get(field)
    if allowed is not None and v not in allowed:
        return f'{v!r} is not a {field} the guidelines and the package know'
    return None


def check(ballots, votes, folder=None, partial=False):
    """With partial, a voter who voted on only some of the ballots (a reader that cut the parts short) is checked on
    those: a ballot with no vote is not an error."""
    errors = []
    vocab = vocabulary(folder) if folder else (None, None)
    if votes.get('format') != 'wag-votes/1':
        errors.append('format is not wag-votes/1')
    v = votes.get('voter') or {}
    for k in ('name', 'model', 'provider'):
        if not isinstance(v.get(k), str) or not v.get(k).strip():
            errors.append(f'voter.{k} missing')
    if v.get('drafted') is not False:
        errors.append('voter.drafted must be false: a voter that drafted the gold does not vote on it (D137)')
    if not same_package(ballots, votes):
        errors.append('the pins are not the ballots\' (voted on other files)')
    for k, x in sorted((votes.get('pins') or {}).items()):     # a pin outside the core may be missing, never wrong
        if k in (ballots.get('pins') or {}) and x != ballots['pins'][k]:
            errors.append(f'the pin of {k} is not the package\'s')
    if folder:
        errors += [f'{n}: the package\'s file is not the one pinned (changed?)' for n in changed_files(folder, ballots)]
    want = {b['kialo_claim_id']: b for b in ballots['ballots']}
    got = {}
    for it in votes.get('items') or []:
        cid = it.get('kialo_claim_id')
        if cid in got:
            errors.append(f'{cid}: voted twice')
        got[cid] = it
    if not partial:
        for cid in sorted(set(want) - set(got)):
            errors.append(f'{cid}: no vote')
    for cid in sorted(set(got) - set(want)):
        errors.append(f'{cid}: not a ballot')
    counts = {x: 0 for x in VOTES}
    for cid, b in want.items():
        it = got.get(cid)
        if it is None:
            continue
        own = it.get('own')
        if not isinstance(own, dict) or set(own) != set(b['fields']):
            errors.append(f'{cid}: the first pass ("own") must give a value for each field on the ballot')
        else:
            for f, x in own.items():
                if x is None or (f != 'cq' and x == ''):
                    errors.append(f'{cid}: own {f}: no first-pass value')
                elif (why := bad_value(f, x, vocab, first_pass=True)):
                    errors.append(f'{cid}: own {f}: {why}')
        fields = it.get('fields') or {}
        for f in sorted(set(fields) - set(b['fields'])):
            errors.append(f'{cid}: {f} is not on the ballot')
        for f in b['fields']:
            x = fields.get(f)
            if not isinstance(x, dict) or x.get('vote') not in VOTES:
                errors.append(f'{cid}: {f}: no vote of accept, reservation, reject or abstain')
                continue
            counts[x['vote']] += 1
            if x['vote'] != 'accept' and not (isinstance(x.get('why'), str) and x['why'].strip()):
                errors.append(f'{cid}: {f}: a {x["vote"]} without a reason')
            if x['vote'] in ('reject', 'reservation'):
                if 'value' not in x or (x['value'] in (None, '') and f != 'cq'):
                    errors.append(f'{cid}: {f}: a {x["vote"]} without the value the voter would give')
                elif (why := bad_value(f, x['value'], vocab)):
                    errors.append(f'{cid}: {f}: {why}')
        if it.get('note') is not None and not isinstance(it.get('note'), str):
            errors.append(f'{cid}: a note that is not text')
    return errors, counts


def without_first_pass(votes):
    """The items whose "own" (the voter's first pass, VOTERS.md) gives no value."""
    return [it.get('kialo_claim_id') for it in votes.get('items') or []
            if not isinstance(it.get('own'), dict) or all(v is None for v in it['own'].values())]


def main(bpath, vpath):
    ballots = json.load(open(bpath, encoding='utf-8'))
    votes = json.load(open(vpath, encoding='utf-8'))
    errors, counts = check(ballots, votes, os.path.dirname(os.path.abspath(bpath)))
    if errors:
        print('\n'.join(errors[:200]))
        print(f'{len(errors)} error(s)')
        sys.exit(1)
    print(f"{votes['voter']['name']} ({votes['voter']['model']}): {sum(counts.values())} votes: "
          + ', '.join(f'{k} {n}' for k, n in counts.items()))


if __name__ == '__main__':
    main(*sys.argv[1:3])
