"""Audit replay denominators and the complete execution of a record's own argument.

    python3 -I fidelity.py REPLAY.json [--records ANNOTATIONS.json] [--out REPORT.json]

The historical `as_intended` grade tests an individual move's scheme, role and
conclusion. It also accepts a secondary instance played as an independent new
argument. That is not evidence that the secondary backs the primary. This report
keeps that grade unchanged and measures the stricter questions separately.

With --records, the replay must pin the exact annotation file's SHA-256. Every
expected secondary is counted, including those never attempted. A chain is
connected only if its secondary conclusions reach the primary through explicit
premise/assumption formula matches in the record, in any instance order. No
English similarity, modal weakening or undeclared logical bridge is invented.
This is a diagnostic of recorded structure, not an assessment of source truth,
quality of the argument, or whether a standalone instance should be linked.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys


def unique_members(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError('duplicate JSON member %r' % key)
        out[key] = value
    return out


def read(path):
    raw = Path(path).read_bytes()
    return json.loads(raw, object_pairs_hook=unique_members), hashlib.sha256(raw).hexdigest()


def indexed(values, key, name):
    if not isinstance(values, list):
        raise ValueError('%s is not a list' % name)
    out = {}
    for value in values:
        ident = value.get(key) if isinstance(value, dict) else None
        if not isinstance(ident, str) or not ident:
            raise ValueError('%s has no %s' % (name, key))
        if ident in out:
            raise ValueError('%s repeats %s' % (name, ident))
        out[ident] = value
    return out


def formula(value):
    """Ignore formatting whitespace, preserving quoted values and token boundaries.

    GoCHR's term parser accepts quoted and raw strings. Removing whitespace
    inside them would invent equality between says("a b") and says("ab").
    This is a lexical normalization, not a formula parser or logical rewrite.
    """
    if value is None or isinstance(value, dict) and set(value) in ({'unresolved'}, {'unstated'}):
        return None
    if not isinstance(value, str):
        raise ValueError('formula is not text, null or an unresolved/unstated marker')
    out, quote, escaped, stack, pending_space = [], None, False, [], False
    pairs = {')': '(', ']': '[', '}': '{'}
    for char in value.strip():
        if quote:
            out.append(char)
            if quote != '`' and escaped:
                escaped = False
            elif quote != '`' and char == '\\':
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char.isspace():
            pending_space = True
            continue
        # Preserve a boundary between identifiers; "a b" is not "ab".
        if pending_space and out and (out[-1].isalnum() or out[-1] == '_') and (char.isalnum() or char == '_'):
            out.append(' ')
        pending_space = False
        if char in ('"', "'", '`'):
            quote = char
        elif char in '([{':
            stack.append(char)
        elif char in ')]}':
            if not stack or stack.pop() != pairs[char]:
                raise ValueError('formula has unmatched delimiters')
        out.append(char)
    if quote:
        raise ValueError('formula has an unterminated quoted value')
    if stack:
        raise ValueError('formula has unmatched delimiters')
    return ''.join(out) or None


def fraction(numerator, denominator):
    return {'numerator': numerator, 'denominator': denominator,
            'rate': numerator / denominator if denominator else None}


def chain(record):
    """Declared formula links, not guessed equivalence: reachability to primary."""
    insts = record.get('instances')
    if not isinstance(insts, list) or any(not isinstance(i, dict) for i in insts):
        raise ValueError('%s instances are not a list of objects' % record['kialo_claim_id'])
    own = [i for i in insts if i.get('by') != 'the discussion']
    by_id = indexed(own, 'id', 'instances of ' + record['kialo_claim_id'])
    primaries = [i['id'] for i in own if i.get('primary') is True]
    if len(primaries) != 1:
        raise ValueError('%s needs exactly one primary instance' % record['kialo_claim_id'])
    for i in own:
        if not isinstance(i.get('premises'), list) or any(not isinstance(p, dict) for p in i['premises']):
            raise ValueError('%s premises are not a list of objects' % i['id'])
        if not isinstance(i.get('conclusion'), dict):
            raise ValueError('%s conclusion is not an object' % i['id'])
    primary = primaries[0]
    premises = {i['id']: {formula(p.get('formula')) for p in i.get('premises') or []
                          if p.get('role') in ('premise', 'assumption') and formula(p.get('formula'))}
                for i in own}
    edges = {i['id']: [j for j in by_id if j != i['id'] and
                      formula((i.get('conclusion') or {}).get('formula')) in premises[j]] for i in own}
    connected = {primary}
    while True:
        more = {iid for iid, targets in edges.items() if any(t in connected for t in targets)} - connected
        if not more:
            break
        connected.update(more)
    secondary = [i['id'] for i in own if i['id'] != primary]
    return {'primary': primary, 'secondary': secondary, 'links': edges,
            'without_path_to_primary': [iid for iid in secondary if iid not in connected]}


def audit(replay, records=None, records_sha256=None):
    if not isinstance(replay, dict):
        raise ValueError('replay is not an object')
    rows = indexed(replay.get('moves'), 'claim', 'replay moves')
    primary_counts = Counter(r.get('integration') for r in rows.values())
    secondaries = []
    for row in rows.values():
        secondary = row.get('secondary')
        observed = indexed([] if secondary is None else secondary, 'instance', 'secondary rows of ' + row['claim'])
        secondaries.extend(observed.values())
    secondary_counts = Counter(s.get('integration') for s in secondaries)
    for name, actual in [('integration', primary_counts), ('secondary_integration', secondary_counts)]:
        stated = replay.get(name)
        if stated is not None:
            if not isinstance(stated, dict):
                raise ValueError('replay %s is not an object' % name)
            if {k: v for k, v in stated.items() if v} != dict(actual):
                raise ValueError('replay %s totals disagree with its rows' % name)
    out = {
        'format': 'wag-replay-fidelity/1',
        'scope': 'recorded execution and formula connectivity; not source entailment, truth or human verification',
        'primary_moves_as_intended': fraction(primary_counts['as_intended'], len(rows)),
        'secondary_rows_as_intended': fraction(secondary_counts['as_intended'], len(secondaries)),
        'all_observed_moves_as_intended': fraction(primary_counts['as_intended'] + secondary_counts['as_intended'],
                                                  len(rows) + len(secondaries)),
        'primary_counts': dict(primary_counts), 'secondary_counts': dict(secondary_counts),
        'complete_record_execution': None, 'connected_complete_record_execution': None,
        'annotation_identity_verified': False,
        'notes': ['Primary and secondary denominators are different.',
                  'The historical integration grades are preserved.',
                  'Missing records and omitted secondary moves cannot be assessed from attempted rows alone.'],
    }
    if records is None:
        if records_sha256 is not None:
            raise ValueError('annotation records are not an object')
        return out
    if not isinstance(records, dict):
        raise ValueError('annotation records are not an object')
    if not records_sha256 or replay.get('annotation_sha256') != records_sha256:
        raise ValueError('replay annotation_sha256 does not match the exact --records file')
    recs = indexed(records.get('items'), 'kialo_claim_id', 'annotation records')
    unexpected = sorted(set(rows) - set(recs))
    if unexpected:
        raise ValueError('replay has claims absent from --records: ' + ', '.join(unexpected))
    out['annotation_identity_verified'] = True
    out['annotation_sha256'] = records_sha256
    details = []
    expected_secondary = executed_secondary = linked_secondary = complete = connected_complete = 0
    for cid, rec in recs.items():
        c = chain(rec)
        if rec.get('target') is not None and not isinstance(rec['target'], dict):
            raise ValueError('%s target is not an object or null' % cid)
        # The thesis is setup rather than a primary move. Discussion instances
        # are separately reported by to_wag.py; they are not this claim's own.
        primary_instance = next(i for i in rec['instances'] if i['id'] == c['primary'])
        thesis = (not (rec.get('target') or {}).get('actual') and
                  formula((primary_instance.get('conclusion') or {}).get('formula')) == formula(replay.get('claim')))
        if thesis and cid not in rows:
            continue
        row = rows.get(cid)
        observed = indexed((row or {}).get('secondary') or [], 'instance', 'secondary rows of ' + cid)
        extra = sorted(set(observed) - set(c['secondary']))
        if extra:
            raise ValueError('%s replay names secondary instances absent from its record: %s' % (cid, ', '.join(extra)))
        missing = [iid for iid in c['secondary'] if iid not in observed]
        failed = [iid for iid in c['secondary'] if iid in observed and
                  not (observed[iid].get('played') is True and observed[iid].get('integration') == 'as_intended')]
        ok = bool(row and row.get('integration') == 'as_intended' and not missing and not failed)
        connected_ok = ok and not c['without_path_to_primary']
        complete += ok
        connected_complete += connected_ok
        expected_secondary += len(c['secondary'])
        executed_secondary += len(c['secondary']) - len(missing) - len(failed)
        linked_secondary += len(c['secondary']) - len(c['without_path_to_primary'])
        details.append({'claim': cid, 'primary_row_present': row is not None, 'expected_secondary': c['secondary'],
                        'missing_secondary_rows': missing, 'secondary_not_as_intended': failed,
                        'without_path_to_primary': c['without_path_to_primary'],
                        'complete_execution': ok, 'connected_complete_execution': connected_ok})
    out.update(expected_secondary_as_intended=fraction(executed_secondary, expected_secondary),
               secondary_with_formula_path_to_primary=fraction(linked_secondary, expected_secondary),
               complete_record_execution=fraction(complete, len(details)),
               connected_complete_record_execution=fraction(connected_complete, len(details)), records=details)
    out['notes'].append('A missing formula path is a review flag: independent arguments may be deliberate. '
                        'No rule equating an event, its occurrence and a property of an object is assumed.')
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('replay')
    ap.add_argument('--records')
    ap.add_argument('--out')
    args = ap.parse_args(argv)
    try:
        replay, replay_hash = read(args.replay)
        records, record_hash = read(args.records) if args.records else (None, None)
        result = audit(replay, records, record_hash)
        result['replay_sha256'] = replay_hash
        text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
        if args.out:
            Path(args.out).write_text(text, encoding='utf-8')
        else:
            print(text, end='')
    except (OSError, ValueError, TypeError) as e:
        ap.exit(2, 'fidelity: %s\n' % e)
    return 0


if __name__ == '__main__':
    sys.exit(main())
