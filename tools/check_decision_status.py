"""The decision status (docs/decision-status.yml) agrees with the register (docs/decisions.yml).

usage: python3 -I tools/check_decision_status.py [REGISTER.yml STATUS.yml]

The register's audit of 21 December 2026 (the third-party review's G3) found "to apply:" markers that were stale, and
decisions applied to the catalogue but not to the game. The status file says, for each decision, where it applies and
whether it is applied there. This check holds the two together:

  - every decision of the register has one entry, and no entry names another;
  - a status is one of STATUSES, and a component one of COMPONENTS with a value of COMPONENT_VALUES;
  - an open decision is open in both, and only an open one;
  - a pending, partial or research entry names its blocker;
  - the register says what is left ("to apply:") exactly when the entry is pending or partial: a marker on an applied
    decision is stale, and a pending decision without one hides what is left;
  - an entry's evidence that names a path of this repository names one that exists.

Exit 0 when all hold; else each failure on a line of its own, and exit 1.
"""
import os
import re
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORMAT = 'wag-decision-status/1'
STATUSES = ('applied', 'partial', 'pending', 'policy', 'no-change', 'research', 'open')
COMPONENTS = ('catalogue', 'game', 'annotation', 'releases', 'process')
COMPONENT_VALUES = ('applied', 'partial', 'pending', 'research', 'n/a')
MARKER = re.compile(r'\bto apply\b', re.I)
REPO_PATH = re.compile(r'^(?:docs|wag|tools|carneades-4|examples|\.github)/')


def problems(register, status, root=ROOT):
    """Every failure of the status against the register, as lines (none when they agree)."""
    out = []
    if not isinstance(status, dict) or status.get('format') != FORMAT or not isinstance(status.get('decisions'), dict):
        return ['the status file is not %s with its decisions' % FORMAT]
    reg = {d['id']: d for d in register['decisions']}
    st = status['decisions']
    for i in sorted(set(reg) - set(st)):
        out.append('%s: in the register, with no status' % i)
    for i in sorted(set(st) - set(reg)):
        out.append('%s: a status for a decision the register does not have' % i)
    for i in sorted(set(reg) & set(st)):
        d, s = reg[i], st[i]
        if not isinstance(s, dict) or s.get('status') not in STATUSES:
            out.append('%s: status %r is not one of %s' % (i, (s or {}).get('status') if isinstance(s, dict) else s, ', '.join(STATUSES)))
            continue
        if not isinstance(s.get('verified'), bool):
            out.append('%s: says nothing of verified (true or false)' % i)
        for c, v in (s.get('components') or {}).items():
            if c not in COMPONENTS or v not in COMPONENT_VALUES:
                out.append('%s: component %s: %s is not one of %s' % (i, c, v, ', '.join(COMPONENT_VALUES)))
        if (d.get('status') == 'open') != (s['status'] == 'open'):
            out.append('%s: the register says %s, the status %s' % (i, d.get('status'), s['status']))
        if s['status'] in ('pending', 'partial', 'research') and not (isinstance(s.get('blocker'), str) and s['blocker'].strip()):
            out.append('%s: %s, with no blocker named' % (i, s['status']))
        marked = bool(MARKER.search(str((d.get('decided') or {}).get('recorded') or '')))
        if marked and s['status'] not in ('pending', 'partial'):
            out.append('%s: the register says "to apply", but the status is %s: a stale marker, or a wrong status' % (i, s['status']))
        if not marked and s['status'] in ('pending', 'partial'):
            out.append('%s: %s, but the register does not say what is left ("to apply:")' % (i, s['status']))
        for ev in s.get('evidence') or []:
            path = str(ev).split(' (')[0].strip()
            if REPO_PATH.match(path) and not os.path.exists(os.path.join(root, path)):
                out.append('%s: its evidence %s does not exist' % (i, path))
    return out


def main(argv):
    reg_path = argv[1] if len(argv) > 2 else os.path.join(ROOT, 'docs', 'decisions.yml')
    st_path = argv[2] if len(argv) > 2 else os.path.join(ROOT, 'docs', 'decision-status.yml')
    with open(reg_path, encoding='utf-8') as fh:
        register = yaml.safe_load(fh)
    with open(st_path, encoding='utf-8') as fh:
        status = yaml.safe_load(fh)
    out = problems(register, status)
    if out:
        print('\n'.join(out))
        print('decision status: %d problem(s)' % len(out))
        return 1
    counts = {}
    for s in status['decisions'].values():
        counts[s['status']] = counts.get(s['status'], 0) + 1
    print('decision status: %d decisions agree with the register (%s)'
          % (len(status['decisions']), ', '.join('%s %d' % (k, counts[k]) for k in STATUSES if k in counts)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
