"""D168 (the owner, 13 December 2026): measures and scoring read a claim's own scheme besides its first step.

usage: python3 -I own_scheme.py RECORDS.json [--gold GOLD.json] [--replay REPLAY.json] [--out OUT.json]

A record's first step is its primary instance. Where the claim's own argument stops a step short of its target, that
step is the primary, coded other where no scheme concludes it, and the claim's own argument is a secondary instance (M8;
guidelines.md §6). A measure or a score that reads the first step alone then reads Other where the claim argues by a
named scheme: stage 1's release of 34335 has a game scheme in the first step of 1 of its 62 sampled claims, and a named
scheme in some instance of 45 of its 61 records; 3 of the 7 schemes of 13292 closed by a vote that differ from gold v1's
are gold's scheme behind such a step. The first step's reading stays as registered (K26's statistic is converge.py's,
unchanged); this report gives the own scheme's beside it.

A record's own scheme is its first instance, in the record's order, whose scheme is named (neither other nor none),
not counting the discussion's instances: the primary's when it is named, else the instance its chain reaches first.
A record with no named scheme has none (its primary's other or none).

The report, for the records (RECORDS.json, a release or any wag-annotation file):
  - first step and own scheme, each counted as named, other or none, and the records whose two differ;
  - with --gold, the agreement of each claim's scheme with the gold's, read both ways: first step with first step (as
    K26 reads it), and own scheme with own scheme; and the claims that agree one way only;
  - with --replay (to_wag.py's report of the same records), whether each own scheme was played with that scheme, as
    intended: by the claim's move when it is the primary, by the move of its instance (`secondary`) when it is not.
    The command verifies the replay's annotation SHA-256 before joining it, and includes fidelity.py's complete-
    record and formula-connectivity diagnostics. These do not change D168's first-named-instance definition.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

UNNAMED = ('other', 'none', None)


def instances(rec):
    return [i for i in rec.get('instances') or [] if i.get('by') != 'the discussion']


def first_step(rec):
    ins = instances(rec)
    p = next((i for i in ins if i.get('primary') is True), ins[0] if ins else None)
    return p


def own(rec):
    """The record's own instance: its first named instance in order, else its first step."""
    ins = instances(rec)
    p = first_step(rec)
    if p is not None and (p.get('scheme') or {}).get('walton_id') not in UNNAMED:
        return p
    return next((i for i in ins if (i.get('scheme') or {}).get('walton_id') not in UNNAMED), p)


def scheme(i):
    return (i.get('scheme') or {}).get('walton_id') if i else None


def kind(w):
    return 'named' if w not in UNNAMED else (w or 'none')


def game_scheme(rec, row):
    """The game's scheme for the record's own instance, as the replay mapped it (to_wag.py: the move's intended wag_id, or
    its instance's), else as the record names it; None where the game has none. A record names the base game's schemes
    only (R16's wag_id); the replay maps the extended ones too (game_schemes)."""
    o = own(rec)
    if not o:
        return None
    if row:
        if o is first_step(rec):
            mapped = (row.get('intended') or {}).get('wag_id')
            if mapped:
                return mapped
        for s in row.get('secondary') or []:
            if s.get('instance') == o.get('id') and s.get('wag_id'):
                return s['wag_id']
    return (o.get('scheme') or {}).get('wag_id')


def played_own(rec, row):
    """Whether the record's own scheme was played with its game scheme, as intended (to_wag.py's row)."""
    o = own(rec)
    want = game_scheme(rec, row)
    if not want or not row:
        return False
    if o is first_step(rec):
        ex = row.get('executed') or {}
        return row.get('integration') == 'as_intended' and ex.get('scheme_id') == want
    for s in row.get('secondary') or []:
        if s.get('instance') == o.get('id'):
            return bool(s.get('played')) and s.get('integration') == 'as_intended' and s.get('wag_id') == want \
                and s.get('how') not in ('other', 'other-new')
    return False


def report(records, gold=None, replay=None):
    recs = [r for r in records.get('items') or [] if instances(r)]
    out = {'records': len(recs), 'first_step': {}, 'own_scheme': {}, 'differ': []}
    for r in recs:
        f, o = scheme(first_step(r)), scheme(own(r))
        out['first_step'][kind(f)] = out['first_step'].get(kind(f), 0) + 1
        out['own_scheme'][kind(o)] = out['own_scheme'].get(kind(o), 0) + 1
        if f != o:
            out['differ'].append({'claim': r['kialo_claim_id'], 'first_step': f, 'own_scheme': o})
    if gold is not None:
        g = {r['kialo_claim_id']: r for r in gold.get('items') or [] if instances(r)}
        both = [r for r in recs if r['kialo_claim_id'] in g]
        first_ok = [r['kialo_claim_id'] for r in both if scheme(first_step(r)) == scheme(first_step(g[r['kialo_claim_id']]))]
        own_ok = [r['kialo_claim_id'] for r in both if scheme(own(r)) == scheme(own(g[r['kialo_claim_id']]))]
        out['gold'] = {'claims': len(both), 'first_step_agrees': len(first_ok), 'own_scheme_agrees': len(own_ok),
                       'own_only': sorted(set(own_ok) - set(first_ok)), 'first_only': sorted(set(first_ok) - set(own_ok))}
    if replay is not None:
        rows = {m.get('claim'): m for m in replay.get('moves') or []}
        game = [r for r in recs if game_scheme(r, rows.get(r['kialo_claim_id']))]
        played = [r['kialo_claim_id'] for r in game if played_own(r, rows.get(r['kialo_claim_id']))]
        out['replay'] = {'own_scheme_in_the_game': len(game), 'played_with_it_as_intended': len(played),
                         'not_played_with_it': sorted(r['kialo_claim_id'] for r in game if r['kialo_claim_id'] not in played)}
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('records')
    ap.add_argument('--gold')
    ap.add_argument('--replay')
    ap.add_argument('--out')
    args = ap.parse_args(argv)
    load = lambda p: json.load(open(p, encoding='utf-8')) if p else None
    records, gold, replay = load(args.records), load(args.gold), load(args.replay)
    if replay is not None:
        # A claim id survives recoding. Joining an old replay by id alone can
        # credit the new record with moves that played a different annotation.
        sha = hashlib.sha256(Path(args.records).read_bytes()).hexdigest()
        if replay.get('annotation_sha256') != sha:
            ap.error('--replay annotation_sha256 does not match the exact records file; replay these records again')
    rep = report(records, gold, replay)
    if replay is not None and records.get('format') == 'wag-annotation/2':
        spec = importlib.util.spec_from_file_location('wag_replay_fidelity', Path(__file__).with_name('fidelity.py'))
        fidelity = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fidelity)
        try:
            rep['fidelity'] = fidelity.audit(replay, records, sha)
        except ValueError as e:
            ap.error(str(e))
    elif replay is not None:
        rep['fidelity'] = {'scope': 'unavailable for legacy records without format-2 instance identities',
                           'complete_record_execution': None, 'connected_complete_record_execution': None}
    rep['inputs'] = {k: v for k, v in (('records', args.records), ('gold', args.gold), ('replay', args.replay)) if v}
    text = json.dumps(rep, ensure_ascii=False, indent=1)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            fh.write(text + '\n')
    line = 'records %d | first step %s | own scheme %s' % (rep['records'], rep['first_step'], rep['own_scheme'])
    if 'gold' in rep:
        line += ' | with gold: first step %d, own scheme %d of %d' % (rep['gold']['first_step_agrees'], rep['gold']['own_scheme_agrees'],
                                                                      rep['gold']['claims'])
    if 'replay' in rep:
        line += ' | own scheme played as intended %d of %d in the game' % (rep['replay']['played_with_it_as_intended'],
                                                                          rep['replay']['own_scheme_in_the_game'])
    print(line)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
