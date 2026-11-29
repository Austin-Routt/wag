"""The passages in which an annotator flags its own doubt: a rule in tension with the text, a gap in the
guidelines, or two readings it weighed (D122, since 2026-11-29; recommendation R6 of the pilot's phase 1).

    python3 -I flags.py RUN_DIR [RUN_DIR ...] [--json OUT]

It reads a WAG annotation run's folder (docs/llm.md, "Annotation"): each annotator's notes
(annotations/NAME.json) and the reasoning summaries its calls returned (calls.jsonl, the response's
`thinking`, which Claude returns with thinking_display "summarized"). For each annotator it lists the
claims whose notes or reasoning use one of the phrases below, with the passage around each, and how many
matches there were. It reports and judges nothing: a claim it lists is one to read first when the run's
annotations are checked against the gold, and one to bring to the gold's review rounds where the doubt is
about the gold's own reading (docs/d086-first-gold.md §4). Phase 1's two runs gave 26 matches in 18 claims
and 21 in 17 (wag-workspace verify/ethix-2026-11-27/pilot/results-phase1-2026-11-29/analysis/flags.txt);
among them were the thesis's conclusion (G1) and 13292.141's second reading (G5), each found by both runs.

Overlapping passages of one text are given once, with every phrase they hold. A line of calls.jsonl that
cannot be read is counted and skipped, as the run's report counts it. The exit status is 0 if every folder
could be read (whether or not anything was found), 2 if not.
"""
import argparse
import json
import os
import re
import sys

# The phrases of phase 1's analysis, unchanged, so that a later run's count compares with its count.
PATTERN = re.compile(r"strict reading|the rule (calls|says|requires|allows)|contradict|conflicts? with|tension|"
                     r"inconsisten|ambiguous|unclear|uncertain|with strain|could (also|instead) be read|could instead|"
                     r"either reading|not covered|the guidelines (do not|don't) say|no event atom|has no conclusion formula",
                     re.I)
BEFORE, AFTER = 160, 180  # characters of context around a match, as in phase 1


def natural(cid):
    """Claim ids in numeric order: 13292.2 before 13292.10."""
    return [(0, int(t), '') if t.isdigit() else (1, 0, t) for t in re.findall(r'\d+|\D+', cid)]


def passages(text):
    """The matches of PATTERN in text, each with its context; overlapping contexts merged into one passage.
    Returns [(passage, [phrase, ...])]."""
    spans = []
    for m in PATTERN.finditer(text):
        s, e = max(0, m.start() - BEFORE), min(len(text), m.end() + AFTER)
        if spans and s <= spans[-1][1]:
            spans[-1][1] = max(spans[-1][1], e)
            spans[-1][2].append(m.group(0))
        else:
            spans.append([s, e, [m.group(0)]])
    return [(' '.join(text[s:e].split()), phrases) for s, e, phrases in spans]


def note_text(notes):
    """An item's notes: format 2's {"text": ...} or format 1's string."""
    if isinstance(notes, dict):
        notes = notes.get('text')
    return notes if isinstance(notes, str) else ''


class Unreadable(Exception):
    pass


def read_run(run):
    """{annotator: {"notes": {claim: text}, "reasoning": {claim: [text, ...]}}}, and the unreadable call lines."""
    adir = os.path.join(run, 'annotations')
    if not os.path.isdir(adir):
        raise Unreadable(f'{run}: no annotations/ folder: not an annotation run')
    names = sorted(f[:-5] for f in os.listdir(adir) if f.endswith('.json'))
    if not names:
        raise Unreadable(f'{adir}: no annotator file')
    out = {}
    for name in names:
        path = os.path.join(adir, name + '.json')
        try:
            with open(path, encoding='utf-8') as fh:
                doc = json.load(fh)
        except (OSError, ValueError) as e:
            raise Unreadable(f'{path}: {e}')
        items = doc.get('items') if isinstance(doc, dict) else None
        if not isinstance(items, list):
            raise Unreadable(f'{path}: no items list')
        notes = {}
        for it in items:
            if isinstance(it, dict) and isinstance(it.get('kialo_claim_id'), str):
                notes[it['kialo_claim_id']] = note_text(it.get('notes'))
        out[name] = {'notes': notes, 'reasoning': {}}
    bad = 0
    calls = os.path.join(run, 'calls.jsonl')
    if os.path.exists(calls):
        with open(calls, encoding='utf-8', errors='replace') as fh:
            for line in fh:
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    bad += 1
                    continue
                if not isinstance(row, dict) or row.get('role') != 'annotator' or row.get('name') not in out:
                    continue
                call = row.get('call')
                resp = call.get('response') if isinstance(call, dict) else None
                thinking = resp.get('thinking') if isinstance(resp, dict) else None
                if isinstance(thinking, str) and isinstance(row.get('item'), str):
                    out[row['name']]['reasoning'].setdefault(row['item'], []).append(thinking)
    return out, bad


def flags(run):
    """The report of one run: its unreadable call lines, and for each annotator what it flagged."""
    annotators, bad = read_run(run)
    report = []
    for name, got in annotators.items():
        found = []
        for cid, text in got['notes'].items():
            for p, phrases in passages(text):
                found.append({'claim': cid, 'source': 'notes', 'phrases': phrases, 'passage': p})
        for cid, texts in got['reasoning'].items():
            for k, text in enumerate(texts, 1):
                source = 'reasoning' if len(texts) == 1 else f'reasoning, call {k} of {len(texts)}'
                for p, phrases in passages(text):
                    found.append({'claim': cid, 'source': source, 'phrases': phrases, 'passage': p})
        found.sort(key=lambda f: (natural(f['claim']), f['source'] != 'notes', f['source']))
        claims = sorted({f['claim'] for f in found}, key=natural)
        report.append({'annotator': name, 'matches': sum(len(f['phrases']) for f in found), 'claims': claims,
                       'passages': found})
    return {'run': run, 'unreadable_call_lines': bad, 'annotators': report}


def plural(n, word):
    return f'{n} {word}' + ('' if n == 1 else ('es' if word.endswith('ch') else 's'))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('runs', nargs='+', metavar='RUN_DIR')
    ap.add_argument('--json', metavar='OUT', help='also write the report as JSON')
    args = ap.parse_args(argv)
    runs, failed = [], False
    for run in args.runs:
        try:
            runs.append(flags(run))
        except Unreadable as e:
            print(f'error: {e}', file=sys.stderr)
            failed = True
    for r in runs:
        bad = r['unreadable_call_lines']
        print(f'== {r["run"]}' + (f' ({plural(bad, "line")} of calls.jsonl could not be read)' if bad else ''))
        for a in r['annotators']:
            print(f'-- annotator {a["annotator"]}: {plural(a["matches"], "match")} in {plural(len(a["claims"]), "claim")}: '
                  f'{", ".join(a["claims"]) or "none"}')
            for f in a['passages']:
                print(f'  [{f["claim"]}, {f["source"]}: {"; ".join(f["phrases"])}] ...{f["passage"]}...')
        print()
    if args.json:
        with open(args.json, 'w', encoding='utf-8') as fh:
            json.dump({'format': 'wag-annotator-flags/1', 'pattern': PATTERN.pattern, 'runs': runs},
                      fh, indent=1, ensure_ascii=False)
            fh.write('\n')
    return 2 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
