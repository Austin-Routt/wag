"""D167 (the owner, 13 December 2026): a released record's Other step that only restates a group as the case's value word
is dropped, and the classification it carried concludes the value word itself.

usage: python3 -I migrate_d167.py RELEASED.json CASE.json --out OUT.json [--report REPORT.json]

A record of a discussion whose thesis is of value (D140 (d)) argues for it, or against it, from a classification: the
claim puts Wikipedia in the group of sources it can trace (verbal classification, which concludes instance(O,G)), and the
record reaches the thesis, reliable(wikipedia), through a primary instance coded Other, whose one premise is that
classification's conclusion, instance(wikipedia,reliable), and whose conclusion is reliable(wikipedia) (M8: the step to the
target where no scheme concludes it, guidelines.md §6). The two say the same thing: "a has property G" is argument from
verbal classification's own conclusion (Walton 2006, p. 137); the catalogue writes classes in place of properties. Since
D167 the game reads instance(x,G) as G(x) of a value word G (good and bad, and each predicate the case's contraries
declare), and through a contrary of G as its opposite (D138; game.Profile.ValueReadings), and validate.py and the Go check
accept the conclusion so written (value_word_reading). So the Other step is notation, and its Other hides the claim's own
scheme from the game (S9 refused it at the Other step's free-text premise), from the measures and from scoring.

A step is migrated when, all of these:
  - it is the record's primary instance, coded other;
  - its premises are one, a premise, instance(o,g), and it concludes g(o), g a value word of the case;
  - exactly one other instance of the record concludes instance(o,g), with a named scheme (not other, not none).
That instance takes the step's place: it is the primary, numbered as the step was (#1), and concludes the step's
conclusion (its formula and its words); its own number is recorded in the item's retired list, and every reference to
it, in any record (a challenge's instance, a target's instance, an other parent's instance), names the step's number.
A reference to its old conclusion also names the new, equivalent value formula. Nothing else changes:
the claim, its words, its role, polarity and target, its evidence and notes, and every other instance and record. A
reference to the step's premise, or to its inference, which no longer exists, is reported (dangling) and stops the run.

The run checks itself before it writes (the same claims in the same order; nothing changed but the migrated records and
the references; no reference to a retired number; a second run migrates nothing) and refuses, with one line, if any check
fails. The report pins both inputs and the output by sha256, and lists each migration. validate.py, run on the output
with the case (--case), is the record contract's check.
"""
import argparse
import copy
import hashlib
import json
import re
import sys

INSTANCE = re.compile(r'instance\(([^(),]+),([^(),]+)\)')


def nows(s):
    return re.sub(r'\s+', '', s) if isinstance(s, str) else s


def value_words(case):
    """good and bad, and each predicate the case's contraries declare (D138, D140 (d); validate.py's CONTRARY)."""
    words = {'good', 'bad'}
    for pair in (case or {}).get('contraries') or []:
        if not (isinstance(pair, list) and len(pair) == 2 and all(isinstance(x, str) and x for x in pair) and pair[0] != pair[1]):
            raise SystemExit('the case record\'s contraries are not pairs of two different predicates: %r' % (pair,))
        words.update(pair)
    return words


def notational(rec, words):
    """(step, carrier, o, g) when rec's primary is an Other step that only restates instance(o,g) as g(o), else None."""
    ins = [i for i in rec.get('instances') or [] if i.get('by') != 'the discussion']
    step = next((i for i in ins if i.get('primary') is True), None)
    if not step or (step.get('scheme') or {}).get('walton_id') != 'other':
        return None
    prem = step.get('premises') or []
    if len(prem) != 1 or prem[0].get('role') != 'premise':
        return None
    m = INSTANCE.fullmatch(nows(prem[0].get('formula')) or '')
    if not m:
        return None
    o, g = m.groups()
    if g not in words or nows((step.get('conclusion') or {}).get('formula')) != '%s(%s)' % (g, o):
        return None
    carriers = [i for i in ins if i is not step and nows((i.get('conclusion') or {}).get('formula')) == nows(prem[0]['formula'])]
    if len(carriers) != 1 or (carriers[0].get('scheme') or {}).get('walton_id') in (None, 'other', 'none'):
        return None
    return step, carriers[0], o, g


def references(rec):
    """Every place in rec that names an instance: (container, key, kind)."""
    out = []
    for c in rec.get('challenges') or []:
        if isinstance(c, dict) and 'instance' in c:
            out.append((c, 'instance', 'challenge'))
    t = rec.get('target') or {}
    a = t.get('actual') if isinstance(t, dict) else None
    if isinstance(a, dict) and 'instance' in a:
        out.append((a, 'instance', 'target'))
    for o in (t.get('other_kialo_parents') or []) if isinstance(t, dict) else []:
        if isinstance(o, dict) and 'instance' in o:
            out.append((o, 'instance', 'other parent'))
    return out


def migrate(doc, words):
    """The migrated document, and what was done: (doc, migrations, remapped, dangling)."""
    out = copy.deepcopy(doc)
    retired, conclusions, steps, migrations = {}, {}, {}, []
    for rec in out.get('items') or []:
        found = notational(rec, words)
        if not found:
            continue
        step, carrier, o, g = found
        new = copy.deepcopy(carrier)
        new['id'], new['primary'] = step['id'], True
        new['conclusion'] = copy.deepcopy(step['conclusion'])
        insts = rec['instances']
        at = insts.index(step)
        rest = [i for i in insts if i is not step and i is not carrier]
        rest.insert(min(at, len(rest)), new)
        rec['instances'] = rest
        rec['retired'] = list(rec.get('retired') or []) + [carrier['id']]
        retired[carrier['id']] = step['id']
        conclusions[carrier['id']] = (nows(carrier['conclusion']['formula']), step['conclusion']['formula'],
                                      {nows(p.get('formula')) for p in carrier.get('premises') or []})
        steps[step['id']] = (nows(step['premises'][0]['formula']), rec['kialo_claim_id'])
        migrations.append({'claim': rec['kialo_claim_id'], 'step': step['id'], 'step_premise': step['premises'][0]['formula'],
                           'conclusion': step['conclusion'].get('formula'), 'carrier': carrier['id'],
                           'scheme': carrier['scheme'].get('walton_id'), 'value_word': g})
    remapped, dangling = 0, []
    for rec in out.get('items') or []:
        for obj, key, kind in references(rec):
            iid = obj.get(key)
            if iid in retired:
                obj[key] = retired[iid]
                remapped += 1
                old, new, kept_premises = conclusions[iid]
                # R13 matches the target formula against the new instance, not
                # just its id. A conclusion target still naming instance(o,g)
                # would dangle after the carrier now concludes g(o).
                if nows(obj.get('formula')) == old and (obj.get('part') == 'conclusion' or
                        kind == 'challenge' and old not in kept_premises):
                    obj['formula'] = new
            elif iid in steps:
                part = obj.get('part')
                formula = nows(obj.get('formula'))
                if part == 'inference' or (formula is not None and formula == steps[iid][0]):
                    dangling.append({'claim': rec['kialo_claim_id'], 'kind': kind, 'instance': iid, 'part': part,
                                     'formula': obj.get('formula')})
    return out, migrations, remapped, dangling


def strip_refs(rec):
    """rec without the instances and the instance references, for the check that nothing else changed."""
    r = copy.deepcopy(rec)
    r.pop('instances', None)
    r.pop('retired', None)
    for obj, key, _ in references(r):
        obj.pop(key, None)
        obj.pop('formula', None)
    return r


def check(before, after, migrations, words):
    """The run's own checks: a list of problems, empty when it holds."""
    problems = []
    ids_b = [r.get('kialo_claim_id') for r in before.get('items') or []]
    ids_a = [r.get('kialo_claim_id') for r in after.get('items') or []]
    if ids_b != ids_a:
        problems.append('the claims or their order changed')
    if {k: v for k, v in before.items() if k != 'items'} != {k: v for k, v in after.items() if k != 'items'}:
        problems.append('the file\'s other fields changed')
    migrated = {m['claim']: m for m in migrations}
    retired = {m['carrier'] for m in migrations}
    remapping = {m['carrier']: m for m in migrations}
    for b, a in zip(before.get('items') or [], after.get('items') or []):
        if strip_refs(b) != strip_refs(a):
            problems.append('%s: changed beyond its instances and references' % b.get('kialo_claim_id'))
        if b.get('kialo_claim_id') not in migrated and b.get('instances') != a.get('instances'):
            problems.append('%s: its instances changed, but it is not migrated' % b.get('kialo_claim_id'))
        expected_retired = list(b.get('retired') or [])
        if b.get('kialo_claim_id') in migrated:
            expected_retired.append(migrated[b['kialo_claim_id']]['carrier'])
        if (a.get('retired') or []) != expected_retired:
            problems.append('%s: its retired ids do not preserve the removed instance' % b.get('kialo_claim_id'))
        old_refs, new_refs = references(b), references(a)
        if len(old_refs) != len(new_refs):
            problems.append('%s: its references changed in number' % b.get('kialo_claim_id'))
        for (old, key, kind), (new, new_key, new_kind) in zip(old_refs, new_refs):
            m = remapping.get(old.get(key))
            wanted_id = m['step'] if m else old.get(key)
            wanted_formula = old.get('formula')
            if m:
                carrier_rec = next(r for r in before['items'] if r['kialo_claim_id'] == m['claim'])
                carrier = next(i for i in carrier_rec['instances'] if i['id'] == m['carrier'])
                kept = {nows(p.get('formula')) for p in carrier.get('premises') or []}
                if nows(wanted_formula) == nows(m['step_premise']) and (old.get('part') == 'conclusion' or
                        kind == 'challenge' and nows(wanted_formula) not in kept):
                    wanted_formula = m['conclusion']
            if key != new_key or kind != new_kind or new.get(new_key) != wanted_id or new.get('formula') != wanted_formula:
                problems.append('%s: a %s changed beyond the equivalent instance/conclusion remapping' % (b.get('kialo_claim_id'), kind))
        for obj, key, kind in references(a):
            if obj.get(key) in retired:
                problems.append('%s: a %s still names %s, a retired number' % (a.get('kialo_claim_id'), kind, obj.get(key)))
    for m in migrations:
        rb = next(r for r in before['items'] if r['kialo_claim_id'] == m['claim'])
        ra = next(r for r in after['items'] if r['kialo_claim_id'] == m['claim'])
        carrier = next(i for i in rb['instances'] if i['id'] == m['carrier'])
        new = next(i for i in ra['instances'] if i['id'] == m['step'])
        if not new.get('primary') or new.get('scheme') != carrier.get('scheme') or new.get('premises') != carrier.get('premises') \
                or new.get('bindings') != carrier.get('bindings') or nows(new['conclusion'].get('formula')) != nows(m['conclusion']):
            problems.append('%s: its new primary is not its classification concluding %s' % (m['claim'], m['conclusion']))
        if len(ra['instances']) != len(rb['instances']) - 1 or sum(1 for i in ra['instances'] if i.get('primary') is True) != 1:
            problems.append('%s: not one instance fewer with one primary' % m['claim'])
    again, more, _, _ = migrate(after, words)
    if more:
        problems.append('a second run migrates %d more' % len(more))
    return problems


def sha256_file(path):
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('released')
    ap.add_argument('case')
    ap.add_argument('--out', required=True)
    ap.add_argument('--report')
    args = ap.parse_args(argv)
    with open(args.released, encoding='utf-8') as fh:
        doc = json.load(fh)
    with open(args.case, encoding='utf-8') as fh:
        case = json.load(fh)
    words = value_words(case)
    out, migrations, remapped, dangling = migrate(doc, words)
    if dangling:
        raise SystemExit('%s: %d reference(s) to a dropped step\'s premise or inference, which no longer exists: %s'
                         % (args.released, len(dangling), json.dumps(dangling, ensure_ascii=False)))
    problems = check(doc, out, migrations, words)
    if problems:
        raise SystemExit('%s: the migration does not check: %s' % (args.released, '; '.join(problems)))
    with open(args.out, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    report = {'format': 'wag-migration-d167/1', 'released': args.released, 'released_sha256': sha256_file(args.released),
              'case': args.case, 'case_sha256': sha256_file(args.case), 'out': args.out, 'out_sha256': sha256_file(args.out),
              'value_words': sorted(words), 'migrated': migrations, 'references_renumbered': remapped}
    if args.report:
        with open(args.report, 'w', encoding='utf-8') as fh:
            json.dump(report, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
    print('%s: %d record(s) migrated (%s), %d reference(s) renumbered; %s' % (
        args.released, len(migrations), ', '.join(m['claim'] for m in migrations) or 'none', remapped, args.out))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
