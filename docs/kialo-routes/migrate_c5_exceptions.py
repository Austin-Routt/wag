"""Change 5's new exceptions in a released record (D173, D174; the third-party review of 21 December 2026).

usage: python3 -I migrate_c5_exceptions.py RELEASED.json --lexicon LEXICON.json --out OUT.json [--report REPORT.json]

Change 5 (D173, merged on 2026-12-21) added exceptions to three schemes of the catalogue: net_benefit(A) to negative
consequences, net_cost(A) and better_alternative(A,G) to positive consequences, end_too_slight(X,Y) to the first
argument from end and means. A record released before it lists its scheme's exceptions as they were, and the record
contract (validate.py: an instance lists every premise, assumption and exception walton.yml gives its scheme) refused
five of the seven releases for that alone. D174 decided that the releases take the new exceptions; this migration
adds them, apart from release v2's recoding, so that the releases are valid again under change 5 meanwhile.

An instance is migrated when its scheme is one of walton.yml's (not other or none), every variable is bound to an
atom (a fragment, with a variable unstated, lists only what it states, and is left alone), and its premises are those
walton.yml gives the scheme with these bindings except for exceptions it lacks. Each exception it lacks is appended,
in walton.yml's order, as an exception premise in the records' own form: its formula, walton.yml's with the instance's
bindings; its English, walton.yml's template filled from the lexicon and the record's own proposed atoms (as R21
and the game's language.Render fill it); status supplied; and a note that says it was added by this migration,
not by a coder. Nothing else changes.
An instance whose premises differ from walton.yml in any other way, or lack a premise or an assumption, stops the
run: that is not a missing exception, and not this migration's to repair.

The run checks itself before it writes: the same claims in the same order; each changed instance's premises are its
old ones followed by the added ones; with the added premises taken away, the output is the input; a second run adds
nothing. The output keeps the input's formatting (indent 1, its key order, its final newline). The report pins the
inputs and the output by sha256 and lists each addition. validate.py, run on the output with the debate's case,
items and lexicon, is the record contract's check.
"""
import argparse
import collections
import copy
import hashlib
import json
import os
import re
import sys

import yaml

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WALTON_PATH = os.path.join(REPO, 'docs', 'scheme-registry', 'walton-clean', 'walton.yml')
FORMAT = 'wag-migration-c5-exceptions/1'
NOTE = ("The scheme's exception, listed as a defeater slot; the claim does not assert it. Added with change 5's "
        "catalogue (D173, D174) by migrate_c5_exceptions.py, not by a coder.")
ROLES = (('premise', 'premises'), ('assumption', 'assumptions'), ('exception', 'exceptions'))

# The characters Go's strings.Fields takes for space (validate.py's GO_SPACE), and the helpers validate.py uses:
# nows, subst and go_render are copies of its own, so that a formula and its English are what it checks.
GO_SPACE = '\t\n\v\f\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000'


def nows(f):
    return re.sub('[' + re.escape(GO_SPACE) + ']+', '', f or '')


def subst(f, b):
    return re.sub(r'\b[A-Z][A-Za-z0-9_]*\b', lambda m: b[m.group(0)] if isinstance(b.get(m.group(0)), str) else m.group(0), f)


def go_render(tmpl, args):
    """validate.py's go_render: the template filled as Go's language.Render fills it, or None where it refuses."""
    out, used, nxt, i, n = [], set(), 0, 0, len(args)
    while i < len(tmpl):
        if tmpl[i] != '%':
            out.append(tmpl[i])
            i += 1
            continue
        i += 1
        if i >= len(tmpl):
            return None
        if tmpl[i] == '%':
            out.append('%')
            i += 1
            continue
        index = nxt
        if tmpl[i] == '[':
            i += 1
            begin = i
            while i < len(tmpl) and '0' <= tmpl[i] <= '9':
                i += 1
            if begin == i or i >= len(tmpl) or tmpl[i] != ']':
                return None
            k = int(tmpl[begin:i])
            if k < 1 or k > n:
                return None
            index = k - 1
            i += 1
        if i >= len(tmpl) or tmpl[i] != 's' or not 0 <= index < n:
            return None
        used.add(index)
        out.append(args[index])
        nxt = index + 1
        i += 1
    return ''.join(out) if len(used) == n else None


def template_english(f, walton, lex):
    """walton.yml's English for a formula that is one predicate over lexicon atoms, or None (validate.py's)."""
    m = re.fullmatch(r'([a-z_][a-z0-9_]*)\(([^()]*)\)', f)
    if not m:
        return None
    atoms = m.group(2).split(',')
    tmpl = (walton.get('language') or {}).get(f'{m.group(1)}/{len(atoms)}')
    if not isinstance(tmpl, str) or any(a not in lex for a in atoms):
        return None
    return go_render(tmpl, ["'" + lex[a] + "'" for a in atoms])


def sha(path):
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def missing_exceptions(ins, schemes, claim):
    """The exceptions walton.yml gives the instance's scheme that the instance lacks, in walton.yml's order, as
    (formula, its compact form); [] when there are none or the instance is not compared (other, none, a fragment).
    SystemExit when the instance differs from walton.yml in another way."""
    wid = (ins.get('scheme') or {}).get('walton_id')
    if wid in ('other', 'none') or wid not in schemes:
        return []
    b = ins.get('bindings') or {}
    if any(not isinstance(v, str) or not v for v in b.values()):
        return []
    sch = schemes[wid]
    if set(b) != set(sch.get('variables') or []):
        raise SystemExit('%s: %s binds %s, not %s: not this migration\'s to repair'
                         % (claim, ins.get('id'), sorted(b), sorted(sch.get('variables') or [])))
    exp = [(role, f, nows(subst(f, b))) for role, key in ROLES for f in sch.get(key) or []]
    got = collections.Counter((p.get('role'), nows(p.get('formula'))) for p in ins.get('premises') or [])
    extra = got - collections.Counter((r, c) for r, _, c in exp)
    if extra:
        raise SystemExit('%s: %s has premises walton.yml does not give %s: %s; not this migration\'s to repair'
                         % (claim, ins.get('id'), wid, sorted(extra)))
    out, have = [], collections.Counter(got)
    for role, f, c in exp:
        if have[(role, c)] > 0:
            have[(role, c)] -= 1
        elif role != 'exception':
            raise SystemExit('%s: %s lacks the %s %s of %s: only a missing exception is this migration\'s to add'
                             % (claim, ins.get('id'), role, c, wid))
        else:
            out.append((subst(f, b), c))
    return out


def migrate(doc, schemes, walton, lex):
    """(a migrated copy of doc, the additions)."""
    out = copy.deepcopy(doc)
    added = []
    for it in out.get('items') or []:
        claim = it.get('kialo_claim_id')
        # A record's own proposed atoms are atoms for it, with their English (change 3, D142; validate.py's rule).
        proposed = it.get('proposed_atoms') if isinstance(it.get('proposed_atoms'), dict) else {}
        words = dict(proposed, **lex) if proposed else lex
        for ins in it.get('instances') or []:
            new = []
            for formula, compact in missing_exceptions(ins, schemes, claim):
                en = template_english(compact, walton, words)
                if en is None:
                    raise SystemExit('%s: %s: walton.yml has no English for %s with the lexicon\'s atoms'
                                     % (claim, ins.get('id'), compact))
                new.append({'en': en, 'formula': formula, 'note': NOTE, 'role': 'exception', 'status': 'supplied'})
            if new:
                ins['premises'] = list(ins.get('premises') or []) + new
                added.append({'claim': claim, 'instance': ins.get('id'), 'walton_id': ins['scheme']['walton_id'],
                              'added': [p['formula'] for p in new]})
    return out, added


def check(doc, out, added, schemes, walton, lex):
    """The run's own checks; a line saying what failed, or None."""
    a, b = doc.get('items') or [], out.get('items') or []
    if [x.get('kialo_claim_id') for x in a] != [x.get('kialo_claim_id') for x in b]:
        return 'the claims or their order changed'
    back = copy.deepcopy(out)
    n_added = {x['instance']: len(x['added']) for x in added}
    for it0, it1 in zip(a, back['items']):
        for i0, i1 in zip(it0.get('instances') or [], it1.get('instances') or []):
            k = n_added.get(i1.get('id'), 0)
            if k:
                old = i0.get('premises') or []
                if i1['premises'][:len(old)] != old or len(i1['premises']) != len(old) + k:
                    return '%s: its old premises are not kept, in order, before the added ones' % i1.get('id')
                i1['premises'] = old
    if back != doc:
        return 'with the added premises taken away, the output is not the input'
    if migrate(out, schemes, walton, lex)[1]:
        return 'a second run would add more'
    return None


def dumps(doc, like):
    """doc written as the input was: indent 1, its key order, its final newline if it had one."""
    return json.dumps(doc, ensure_ascii=False, indent=1) + ('\n' if like.endswith('\n') else '')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('released')
    ap.add_argument('--lexicon', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--report')
    args = ap.parse_args(argv)
    with open(args.released, encoding='utf-8') as fh:
        raw = fh.read()
    doc = json.loads(raw)
    if dumps(doc, raw) != raw:
        raise SystemExit('%s is not written as json.dumps(indent=1) writes it: its untouched parts would change'
                         % args.released)
    with open(args.lexicon, encoding='utf-8') as fh:
        lex = json.load(fh)
    if not isinstance(lex, dict):
        raise SystemExit('%s is not an object of atoms' % args.lexicon)
    with open(WALTON_PATH, encoding='utf-8') as fh:
        walton = yaml.safe_load(fh)
    schemes = {s['id']: s for s in walton['argument_schemes']}
    out, added = migrate(doc, schemes, walton, lex)
    why = check(doc, out, added, schemes, walton, lex)
    if why:
        raise SystemExit('%s: refused, its own check failed: %s' % (args.released, why))
    text = dumps(out, raw)
    with open(args.out, 'w', encoding='utf-8') as fh:
        fh.write(text)
    by_scheme = collections.Counter(x['walton_id'] for x in added)
    by_predicate = collections.Counter(f.split('(')[0] for x in added for f in x['added'])
    report = {'format': FORMAT, 'released': args.released, 'released_sha256': sha(args.released),
              'lexicon': args.lexicon, 'lexicon_sha256': sha(args.lexicon), 'walton_sha256': sha(WALTON_PATH),
              'out': args.out, 'out_sha256': hashlib.sha256(text.encode('utf-8')).hexdigest(),
              'claims': len({x['claim'] for x in added}), 'instances': len(added),
              'added': sum(len(x['added']) for x in added), 'by_scheme': dict(sorted(by_scheme.items())),
              'by_predicate': dict(sorted(by_predicate.items())), 'note': NOTE, 'migrated': added}
    if args.report:
        with open(args.report, 'w', encoding='utf-8') as fh:
            json.dump(report, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
    print('%s: %d exceptions added to %d instances of %d claims -> %s'
          % (args.released, report['added'], report['instances'], report['claims'], args.out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
