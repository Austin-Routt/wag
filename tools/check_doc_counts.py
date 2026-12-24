"""The counts that README.md and docs/game-rules.md state agree with the data and the register.

usage: python3 -I tools/check_doc_counts.py [--write | --list] [ROOT]

The system review of 24 December 2026 (its DOC-1 to DOC-3) found the README's status and the rulebook's §9 counting
schemes, questions and decisions the tree no longer had, and naming a data fingerprint it no longer had: the numbers
were written by hand, and nothing compared them with the data. A number that a document states as current is now
marked by an invisible HTML comment on each side of it, which names what it counts:

    The game plays <!--count:played-->142<!--/count--> of the catalogue's <!--count:schemes-->157<!--/count--> schemes

The value may be a code span: <!--count:fingerprint_base-->`b29eb8c00eac6df8`<!--/count-->. This check computes each
key of KEYS from the tree and compares it with every marked value in FILES. It fails on:
  - a marked value that is not the computed one;
  - a key it does not know, a marker left open, or a closing marker with no opening;
  - a marker inside a code block or a code span, where the page would show it;
  - a file of FILES with no marker at all;
  - data that does not add up (a played scheme walton.yml lacks, a scheme left out with no reason recorded).
--write puts the computed values in the files instead (a code span stays one); --list prints every key, its value
and what it counts. ROOT is the repository (default: the one this file is in).

Exit 0 when every marked value agrees; else each failure on a line of its own, and exit 1.
"""
import glob
import hashlib
import json
import os
import re
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ('README.md', 'docs/game-rules.md')
WALTON = 'docs/scheme-registry/walton-clean/walton.yml'
CATALOGUE = 'wag/data/catalogue/schemes'
DATA = 'wag/data'
CORE_SCHEMES = 'wag/data/nascq/schemes.json'
CORE_QUESTIONS = 'wag/data/nascq/critical_questions.json'
EXTENDED = 'wag/data/nascq/extended/nascq.json'
REGISTER = 'docs/decisions.yml'
STATUS = 'docs/decision-status.yml'
# The game's data fingerprint (wag/internal/server/server.go, Data.Hash): these files of a data folder laid out as
# wag/data, in this order; an extended game's adds the extended layer's two.
BASE_FILES = ('schemes/core.yml', 'nascq/schemes.json', 'nascq/critical_questions.json', 'nascq/edges.json')
EXTENDED_FILES = ('nascq/extended/schemes.yml', 'nascq/extended/nascq.json')
STATUSES = ('applied', 'partial', 'pending', 'policy', 'no-change', 'research', 'open')

KEYS = {
    'schemes': "walton.yml's schemes (%s)" % WALTON,
    'entries': "the catalogue's entries (%s/*.yml)" % CATALOGUE,
    'tier1': 'the entries of tier 1',
    'tier2': 'the entries of tier 2',
    'discrepancies': "the discrepancies the entries record: the items of every entry's discrepancies list",
    'discrepancies_tier1': "the items of tier 1's entries' discrepancies lists",
    'core_schemes': "the game's own schemes, in every game (%s)" % CORE_SCHEMES,
    'core_questions': 'their critical questions (%s)' % CORE_QUESTIONS,
    'extended_schemes': 'the schemes of the extended layer, which a game made with "extended" plays (%s)' % EXTENDED,
    'extended_questions': "the extended layer's critical questions",
    'played': "walton.yml's schemes the game plays: the core's (by carneades_id) and the extended layer's (AS:<id>)",
    'left_out': "walton.yml's schemes the game does not play, each in the extended layer's excluded list with its reason",
    'left_out_ground': 'those left out for a ground formula (their reason begins "a ground formula")',
    'fingerprint_base': "the base data's fingerprint, a game's data_sha256 without the extended layer, as the game "
                        "computes it (Data.Hash) and `wag-cli --catalogue-gen` prints it (\"data ...\")",
    'fingerprint_extended': "an extended game's data_sha256: the base data's files and the extended layer's two",
    'decisions': "the register's decisions (%s)" % REGISTER,
    'decided': 'the decisions taken',
    'open': 'the decisions open',
}
for _s in STATUSES:
    KEYS['status_' + _s.replace('-', '_')] = 'the decisions whose status is %s (%s)' % (_s, STATUS)

OPEN, CLOSE = '<!--count:', '<!--/count-->'
MARKER = re.compile(r'<!--count:([^>]*?)-->(.*?)<!--/count-->')
FENCE = re.compile(r'^\s*(```|~~~)')
BLOCK_START = re.compile(r'^\s*(?:\||#|[-*+] |\d+[.)] |>)')


class DataError(Exception):
    """The data does not add up, so a count would mean nothing."""


def _yaml(path):
    loader = getattr(yaml, 'CSafeLoader', yaml.SafeLoader)
    with open(path, encoding='utf-8') as fh:
        return yaml.load(fh, Loader=loader)


def _json(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def fingerprint(data_dir, files=BASE_FILES):
    """A data folder's fingerprint, as the game's Data.Hash makes it: the sha256 of the files in their order, each
    read with CRLF as LF and followed by a NUL byte, to its first 16 hex digits."""
    h = hashlib.sha256()
    for name in files:
        with open(os.path.join(data_dir, name), 'rb') as fh:
            h.update(fh.read().replace(b'\r\n', b'\n'))
        h.update(b'\0')
    return h.hexdigest()[:16]


def counts(root=ROOT):
    """Every key of KEYS with its value, computed from the tree at root; DataError if the data does not add up."""
    p = lambda rel: os.path.join(root, rel)
    walton = [s['id'] for s in _yaml(p(WALTON))['argument_schemes']]
    out = {'schemes': len(walton)}
    tiers, disc, disc1 = {}, 0, 0
    names = sorted(glob.glob(os.path.join(p(CATALOGUE), '*.yml')))
    for name in names:
        entry = _yaml(name) or {}
        tier = entry.get('tier')
        tiers[tier] = tiers.get(tier, 0) + 1
        n = len(entry.get('discrepancies') or [])
        disc += n
        if tier == 1:
            disc1 += n
    out.update(entries=len(names), tier1=tiers.get(1, 0), tier2=tiers.get(2, 0), discrepancies=disc,
               discrepancies_tier1=disc1)
    core = _json(p(CORE_SCHEMES))
    ext = _json(p(EXTENDED))
    out.update(core_schemes=len(core), core_questions=len(_json(p(CORE_QUESTIONS))),
               extended_schemes=len(ext['schemes']), extended_questions=len(ext['critical_questions']))
    known = set(walton)
    core_ids = {}
    for gid, s in core.items():
        cid = s.get('carneades_id')
        if cid not in known:
            raise DataError('the core game scheme %s plays %r, which %s does not have' % (gid, cid, WALTON))
        core_ids[cid] = gid
    ext_ids = set()
    for gid in ext['schemes']:
        wid = gid[3:] if gid.startswith('AS:') else gid
        if wid not in known:
            raise DataError('the extended scheme %s is no scheme of %s' % (gid, WALTON))
        if wid in core_ids:
            raise DataError('%s is played twice, by the core (%s) and by the extended layer' % (wid, core_ids[wid]))
        ext_ids.add(wid)
    played = [w for w in walton if w in core_ids or w in ext_ids]
    left = [w for w in walton if w not in core_ids and w not in ext_ids]
    excluded = ext.get('excluded') or {}
    ground = 0
    for w in left:
        why = excluded.get(w)
        if not isinstance(why, str) or not why.strip():
            raise DataError('%s is left out of the game with no reason in the extended layer\'s excluded list' % w)
        if why.startswith('a ground formula'):
            ground += 1
    out.update(played=len(played), left_out=len(left), left_out_ground=ground,
               fingerprint_base=fingerprint(p(DATA)),
               fingerprint_extended=fingerprint(p(DATA), BASE_FILES + EXTENDED_FILES))
    register = _yaml(p(REGISTER))['decisions']
    out.update(decisions=len(register), decided=sum(1 for d in register if d.get('status') == 'decided'),
               open=sum(1 for d in register if d.get('status') == 'open'))
    status = (_yaml(p(STATUS)) or {}).get('decisions') or {}
    for s in STATUSES:
        out['status_' + s.replace('-', '_')] = sum(1 for v in status.values() if (v or {}).get('status') == s)
    return out


def _scan(text):
    """The markers of a document: (line number, start, end, key, value, code) for each, and the faults of form."""
    found, faults = [], []
    fenced, ticks = False, 0
    for no, line in enumerate(text.split('\n'), 1):
        if FENCE.match(line):
            fenced = not fenced
            ticks = 0
            continue
        if not line.strip() or BLOCK_START.match(line):
            ticks = 0
        pos, matched = 0, []
        for m in MARKER.finditer(line):
            matched.append(m)
        if fenced:
            if OPEN in line or CLOSE in line:
                faults.append((no, 'a marker in a code block, where the page shows it'))
            continue
        for m in matched:
            key, raw = m.group(1), m.group(2)
            if (ticks + line.count('`', pos, m.start())) % 2:
                faults.append((no, 'the marker of %s is inside a code span, where the page shows it' % key))
            ticks += line.count('`', pos, m.end())
            pos = m.end()
            code = len(raw) >= 2 and raw.startswith('`') and raw.endswith('`')
            found.append((no, m.start(2), m.end(2), key, raw[1:-1] if code else raw, code))
        ticks += line.count('`', pos)
        if line.count(OPEN) != len(matched):
            faults.append((no, 'a marker left open (%s... with no %s after it on the line)' % (OPEN, CLOSE)))
        if line.count(CLOSE) != len(matched):
            faults.append((no, 'a closing %s with no opening marker' % CLOSE))
    return found, faults


def problems(root=ROOT, files=FILES, write=False):
    """Every failure of the marked values against the data, as lines (none when they agree); with write, the
    values are corrected in the files and each correction is listed."""
    try:
        values = counts(root)
    except (DataError, OSError, KeyError, TypeError, yaml.YAMLError, ValueError) as err:
        return ['the counts cannot be made: %s' % err], 0
    out, n = [], 0
    for rel in files:
        path = os.path.join(root, rel)
        try:
            with open(path, encoding='utf-8', newline='') as fh:
                text = fh.read()
        except OSError as err:
            out.append('%s: %s' % (rel, err))
            continue
        found, faults = _scan(text)
        out.extend('%s:%d: %s' % (rel, no, msg) for no, msg in faults)
        if not found and not faults:
            out.append('%s: no marked count (%skey-->N%s); every file of FILES carries its counts' % (rel, OPEN, CLOSE))
        lines = text.split('\n')
        changed = False
        for no, start, end, key, value, code in reversed(found):
            n += 1
            if key not in values:
                out.append('%s:%d: unknown key %r (known: %s)' % (rel, no, key, ', '.join(sorted(values))))
                continue
            want = str(values[key])
            if value == want:
                continue
            if write:
                line = lines[no - 1]
                lines[no - 1] = line[:start] + ('`%s`' % want if code else want) + line[end:]
                changed = True
                out.append('%s:%d: %s %s -> %s' % (rel, no, key, value, want))
            else:
                out.append('%s:%d: %s says %s, the data %s' % (rel, no, key, value or '(nothing)', want))
        if write and changed:
            with open(path, 'w', encoding='utf-8', newline='') as fh:
                fh.write('\n'.join(lines))
    return out, n


def main(argv):
    args = argv[1:]
    write = '--write' in args
    show = '--list' in args
    args = [a for a in args if a not in ('--write', '--list')]
    if len(args) > 1 or (write and show) or any(a.startswith('-') for a in args):
        print(__doc__.split('\n\n')[1].strip(), file=sys.stderr)
        return 2
    root = os.path.abspath(args[0]) if args else ROOT
    if show:
        try:
            values = counts(root)
        except (DataError, OSError, KeyError, TypeError, yaml.YAMLError, ValueError) as err:
            print('the counts cannot be made: %s' % err)
            return 1
        for k in KEYS:
            print('%-22s %-18s %s' % (k, values[k], KEYS[k]))
        return 0
    out, n = problems(root, write=write)
    if write:
        fixed = [line for line in out if ' -> ' in line]
        rest = [line for line in out if ' -> ' not in line]
        if fixed:
            print('\n'.join(fixed))
        if rest:
            print('\n'.join(rest))
            print('doc counts: %d problem(s) --write cannot correct' % len(rest))
            return 1
        print('doc counts: %d marked value(s) in %s, %d corrected' % (n, ', '.join(FILES), len(fixed)))
        return 0
    if out:
        print('\n'.join(out))
        print('doc counts: %d problem(s); `python3 -I tools/check_doc_counts.py --write` puts the computed values in' % len(out))
        return 1
    print('doc counts: %d marked value(s) in %s agree with the data and the register' % (n, ', '.join(FILES)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
