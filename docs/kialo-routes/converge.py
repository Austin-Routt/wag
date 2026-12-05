"""Converge a run's independent passes into one dataset, by models only (docs/kialo-protocol.md, K19-K27, K41; D143,
D144, D145).

    python3 -I converge.py RUN_DIR --drafter NAME --out OUT_DIR [--provider NAME=PROVIDER ...] [--items ITEMS_JSON]
                           [--accept 0.99] [--min-providers 3] [--min-train 50] [--align ALIGN_JSON]
                           [--gold GOLD_JSON] [--diagnostic]

RUN_DIR is a `wag-llm annotate` run with the drafter's and the other providers' passes in annotations/, made by any
route (the API, or the package and Markdown routes through relay.py), and the reviewer's decisions in review/ (on the
claims whose passes differ, or with `--review-all` on all). Its dataset folder (run.json's dataset_dir, else
docs/kialo-batch2) gives items.json, case.json, lexicon.json and guidelines.md, and disclosed.json and sample.json
where it has them.

**Providers (K19).** Each pass and the reviewer go by their real provider: run.json's, or --provider NAME=PROVIDER
where run.json says "command" or "mock" (relay.py's passes) or a provider's compatible API runs under another's name.
Refused (the review of revision 2, A W23, C E4, D E11; A W3):
- a pass, or the reviewer, whose provider is not named;
- a reviewer of a provider that annotated, unless --diagnostic;
- two passes of different providers whose records are identical (canonical JSON) on more than half the claims,
  unless --diagnostic.
A --diagnostic run says why in status.json, its adjudicated fields read "adjudicated (diagnostic: the reviewer's
provider annotated)" where that is why, and its release.json holds nothing.

**An atom alignment (D142, as amended).** With --align, a wag-atom-alignment/1 file (align.py's) rewrites every
pass's atoms, the reviewer's records' too, by its map before any value is read: in each formula and binding, and in
each record's proposed atoms (an atom aligned to the lexicon's is proposed no more; a new one takes the alignment's
English). The report gives each pass's agreement with the drafter where atoms enter (the target's formula and
structural instance, the bindings and the instances), raw and aligned.

**The votes.** For each claim and each of seven fields (scheme, fit, role, polarity, cq and target, read as
ballots.py and agreement.py read them, and the narrative form, the item's narrative_form, D133): each other
provider's value that equals the drafter's (consensus.py's same_value) is an accept, any other value a reject, a
missing or unresolved value no vote. Role and question are unresolved where the target's part or formula is (D102);
the polarity is still read, as agreement.py's RELATION_FIELDS and ballots.py read it (A E3, C E5, D E6). The
drafter's provider does not vote, and the sessions of one provider are one voter, joined by majority (D137).

**The posterior.** consensus.py's Bayesian Dawid-Skene combiner gives each field its posterior of being right. Its
voters' rates and its share of right values are learnt only from the claims not disclosed: those the dataset's
disclosed.json (wag-disclosed/1) does not list, or without one those the guidelines do not name among the run's own
items (A N1). With fewer units that a voter voted on among them than --min-train (50), no field is consensus by its
posterior, since on the priors alone five accepting voters pass 0.99 (verifier D): every voted field goes to the
reviewer, and the report says so (D E3).

**Consensus (K25):** a field whose posterior is at least --accept, that every voting provider accepts, and on which
at least --min-providers providers voted. **Contested:** every other voted field.

**The reviewer's decisions are never spliced** (C E5; D E1, E6; A W5): a record is taken whole, or the drafter's
stays.
- A complete adjudicated record (it has instances) is taken whole.
- Field choices that all name one annotator, and decide each field that is contested or where that annotator's value
  differs from the drafter's, take that annotator's record.
- Otherwise (a partial or mixed review) the drafter's record stays. A decided field whose chosen value is the
  drafter's is adjudicated. A decided field whose chosen value differs, or that chose no pass, is unresolved, with the
  reviewer's choice in status.json. A contested field it did not decide is unresolved.
- Where a record is taken, a field it leaves without a value is unresolved, never "adjudicated" with none; a field
  the drafter left without one that it settles is adjudicated; a field that keeps the value every provider gave stays
  consensus.
- A claim the drafter lacks takes a complete review's record.
- A review that asked for a person, or failed, settles nothing: its contested fields are unresolved (K27).

**Targets (D144).** Once every record is chosen, parents before children, each target of the converged records (its
actual target, each further placement and each challenge's instance) is resolved against its target claim's
converged record:
1. a target at the primary instance, in the pass whose record it follows, is the converged record's primary;
2. one at a secondary instance, the converged record's one instance with that instance's structure (scheme,
   conclusion, premises with role and formula, and by: agreement.py's target_instance_v2);
3. else, or for {"unresolved": "not shown"} and "not yet annotated", the one non-primary instance with the target's
   part and formula (an inference target: the one non-primary instance, where there is one only);
4. else {"unresolved": why}, listed in status.json's targets_for_review, its field unresolved (K27).
The instance chosen must have the named part with that formula. A record follows its own pass; the reviewer's, the
pass its target decision names (ReviewerSystem: "a target's instance is named as in the annotation you follow for
the target"). Each field's value is then read from the final records (D E4).

**What it writes:**
- `OUT_DIR/converged.json`: the development view, a format-2 annotation file, every claim's record, the drafter's
  values where a field is unresolved;
- `OUT_DIR/status.json` (wag-converged-status/2): each field's origin (consensus, adjudicated, unresolved or not
  voted; D145), value, posterior, votes and why; each record's formal (validate.py's findings on it in
  converged.json), replay (null until the replay fills it), source_checked and person_verified (false: D143); the
  targets for review, the training, the disclosed claims, the providers, and each relay pass's replies by source;
- `OUT_DIR/released.json`: release.json's records as a format-2 annotation file, without their statuses, for
  validate.py and the replay (to_wag.py).
- `OUT_DIR/release.json` (wag-release/1): only the records whose every voted field is consensus or adjudicated,
  whose formal is [] and whose targets are resolved, each with its statuses; none in a diagnostic run;
- `OUT_DIR/report.txt`.

**With --gold** (the calibration kit on 13292, K26), the assigned claims are scored: sample.json's chosen claims
where the dataset has one (never its context items), each weighted by one over its inclusion probability, else the
run's items. Every assigned claim and applicable field counts, a missing record and a field not voted included; a
field the gold leaves unresolved is a gap, counted apart. For each field, unweighted and weighted, by disclosure:
coverage (a settled value), correct per assigned field, correct given a value, by origin, and the drafter's value
kept on an unresolved field. A question is scored against the reading its converged target matches (D115). A joint
measure counts the target (claim, part, structural instance, formula) and its question right together, on one
reading. The narrative form is scored only where the gold has one (gold v1 has none).
"""
import collections, copy, hashlib, importlib.util, itertools, json, os, re, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
B2 = os.path.normpath(os.path.join(HERE, '..', 'kialo-batch2'))
FIELDS = ('scheme', 'fit', 'role', 'polarity', 'cq', 'target', 'narrative')
RELATION = ('role', 'polarity', 'cq', 'target')          # the thesis has none (guidelines §4)
# What each of the reviewer's field decisions decides among the voted fields (ReviewerSystem: "role" includes the
# question answered, "target" the target's instance and formula). A model may name the question, or the narrative
# form, on its own.
DECIDES = {'scheme': ('scheme',), 'fit': ('fit',), 'role': ('role', 'cq'), 'cq': ('cq',), 'polarity': ('polarity',),
           'target': ('target',), 'narrative': ('narrative',), 'narrative_form': ('narrative',)}
NO_PROVIDER = ('command', 'mock', '')
NOT_SHOWN = ('not shown', 'not yet annotated')            # guidelines §2: a target instance the pass could not see
SETTLED = ('consensus', 'adjudicated')
DIAGNOSTIC = "adjudicated (diagnostic: the reviewer's provider annotated)"
ATOM = re.compile(r'[a-z][a-z0-9_]*\Z')
FORMULA = re.compile(r'([a-z_][A-Za-z0-9_\-]*)\((.*)\)\Z', re.S)
AGREE = ('target_formula', 'target_instance_v2', 'bindings', 'instances')   # agreement.py's fields that read atoms
OPTIONS = ('--drafter', '--out', '--provider', '--items', '--accept', '--min-providers', '--min-train', '--align', '--gold')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ag = load('agreement_for_converge', os.path.join(B2, 'agreement.py'))
cons = load('consensus_for_converge', os.path.join(B2, 'votes', 'consensus.py'))


def read(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def digest(path):
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def file_name(name):
    return re.sub(r'[^A-Za-z0-9._-]+', '_', name).strip('_')


def prov(p):
    """A provider as it is compared: "OpenAI" and "openai" are one (the review of revision 2, A N2)."""
    return str(p or '').strip().casefold()


def canonical(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def instances(rec):
    insts = (rec or {}).get('instances') if isinstance(rec, dict) else None
    return [x for x in insts or [] if isinstance(x, dict)] if isinstance(insts, list) else []


def value(f, rec, S):
    """A field's value in a record, or None where it is not given or not settled. Role and question are not settled
    where the target's part or formula is unresolved (D102), as agreement.py's RELATION_FIELDS and ballots.py read
    them; the polarity still is (the review of revision 2, A E3, C E5, D E6). The narrative form is the item's
    narrative_form (D133)."""
    if not isinstance(rec, dict):
        return None
    if f == 'narrative':
        v = rec.get('narrative_form')
        return v.strip() if isinstance(v, str) and v.strip() else None
    if f == 'target':
        t = rec.get('target')
        a = t.get('actual') if isinstance(t, dict) else None
        if not isinstance(a, dict) or not a.get('claim') or ag.relation_unsettled(rec):
            return None
        return {x: a.get(x) for x in ('claim', 'instance', 'part', 'formula')}
    v = ag.field_value(f, rec, S)
    return None if v == ag.UNRESOLVED else v


def exact_target(rec, S):
    """A record's exact target (annotation-records.md §11): its claim, part, formula and instance (the primary, or a
    secondary by its structure: target_instance_v2), read in its own file S; None where it has none."""
    if value('target', rec, S) is None:
        return None
    return tuple(ag.field_value(f, rec, S) for f in ('target_claim', 'target_part', 'target_formula', 'target_instance_v2'))


def same_field(f, a, A_, b, B_):
    """Whether two records give one value of a field: by the shared normaliser, but a target by its exact identity,
    since the reviewer's target decision covers its instance and formula; no value and no value are one."""
    if f == 'target':
        return exact_target(a, A_) == exact_target(b, B_)
    va, vb = value(f, a, A_), value(f, b, B_)
    return va is None and vb is None if va is None or vb is None else cons.same_value(f, va, vb)


# --- An atom alignment (§1.5; D142, as amended) ---------------------------------------------------------------------

def read_alignment(path, run, lexicon):
    """A wag-atom-alignment/1 file, refused unless each atom it aligns to is an atom of the lexicon or one of its new
    atoms, each new atom is new and has its English, and it was made for this run."""
    try:
        doc = read(path)
    except (OSError, ValueError) as e:
        raise SystemExit('%s: %s' % (path, getattr(e, 'strerror', None) or e))
    if not isinstance(doc, dict) or doc.get('format') != 'wag-atom-alignment/1':
        raise SystemExit('%s is not an atom alignment (wag-atom-alignment/1)' % path)
    m, new = doc.get('map'), doc.get('new_atoms') if doc.get('new_atoms') is not None else {}
    if not isinstance(m, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in m.items()):
        raise SystemExit('%s: its map is not an object from atom to atom' % path)
    if not isinstance(new, dict) or not all(isinstance(k, str) and isinstance(v, str) and v.strip() for k, v in new.items()):
        raise SystemExit('%s: its new_atoms is not an object from atom to its English' % path)
    for a in sorted(set(m.values()) | set(new)):
        if not ATOM.match(a):
            raise SystemExit('%s: %r is not an atom (^[a-z][a-z0-9_]*\\Z)' % (path, a))
    for a in sorted(set(new) & set(lexicon)):
        raise SystemExit('%s: its new atom %s is in the lexicon already' % (path, a))
    for a in sorted(set(m.values())):
        if a not in lexicon and a not in new:
            raise SystemExit('%s: it aligns atoms to %s, which is neither in the lexicon nor among its new atoms' % (path, a))
    r = doc.get('run')
    if isinstance(r, str) and r:
        same = (os.path.realpath(r) == os.path.realpath(run) if os.path.isdir(r)
                else os.path.basename(os.path.normpath(r)) == os.path.basename(os.path.normpath(run)))
        if not same:
            raise SystemExit('%s was made for the run %s, not %s' % (path, r, run))
    return m, new, doc


def align_formula(f, m):
    """A formula with each atom rewritten by the map: every argument that is not itself a formula, nested terms
    included, or the whole of a formula of no arguments; predicates and negations kept. (formula, atoms rewritten);
    a formula with nothing to rewrite is returned as written."""
    g = f.strip(ag.GO_SPACE)
    neg = ''
    if g.startswith('¬'):
        neg, g = '¬', g[1:].strip(ag.GO_SPACE)
    mm = FORMULA.match(g)
    if not mm:
        return (neg + m[g], 1) if g in m else (f, 0)
    n, args = 0, []
    for a in ag.split_args(mm.group(2)):
        a = a.strip(ag.GO_SPACE)
        y, k = align_formula(a, m) if '(' in a or a.startswith('¬') else ((m[a], 1) if a in m else (a, 0))
        args.append(y)
        n += k
    return (neg + mm.group(1) + '(' + ','.join(args) + ')', n) if n else (f, 0)


def atoms_of(f):
    g = f.strip(ag.GO_SPACE).lstrip('¬').strip(ag.GO_SPACE)
    mm = FORMULA.match(g)
    if not mm:
        return [g]
    out = []
    for a in ag.split_args(mm.group(2)):
        a = a.strip(ag.GO_SPACE)
        out += atoms_of(a) if '(' in a or a.startswith('¬') else [a]
    return out


def align_record(rec, m, new, lexicon):
    """A record with its atoms aligned, and the number of atoms rewritten: in every formula and binding; its proposed
    atoms by their aligned names, an atom of the lexicon proposed no more, a new one with the alignment's English."""
    count = [0]

    def walk(v, key):
        if isinstance(v, dict):
            out = {}
            for k, y in v.items():
                if k == 'bindings' and isinstance(y, dict):
                    out[k] = {x: (m[b] if isinstance(b, str) and b in m else b) for x, b in y.items()}
                    count[0] += sum(1 for b in y.values() if isinstance(b, str) and b in m)
                else:
                    out[k] = y if k == 'proposed_atoms' else walk(y, k)
            return out
        if isinstance(v, list):
            return [walk(y, key) for y in v]
        if isinstance(v, str) and key == 'formula':
            g, k = align_formula(v, m)
            count[0] += k
            return g
        return v
    out = walk(rec, '')
    if count[0] or isinstance(rec.get('proposed_atoms'), dict):
        proposed = {}
        for a, en in (rec.get('proposed_atoms') if isinstance(rec.get('proposed_atoms'), dict) else {}).items():
            b = m.get(a, a)
            if b not in lexicon:
                proposed.setdefault(b, new.get(b, en))
        used = set()

        def uses(v, key):
            if isinstance(v, dict):
                for k, y in v.items():
                    if k == 'bindings' and isinstance(y, dict):
                        used.update(b for b in y.values() if isinstance(b, str))
                    elif k != 'proposed_atoms':
                        uses(y, k)
            elif isinstance(v, list):
                for y in v:
                    uses(y, key)
            elif isinstance(v, str) and key == 'formula':
                used.update(atoms_of(v))
        uses(out, '')
        for a in sorted(used & set(new)):
            proposed.setdefault(a, new[a])
        if proposed:
            out['proposed_atoms'] = proposed
        else:
            out.pop('proposed_atoms', None)
    return out, count[0]


def agreement(A, drafter, order):
    """Each pass's agreement with the drafter where atoms enter: [agree, compared] by field, unresolved left out."""
    D, out = A[drafter], {}
    for n, recs in sorted(A.items()):
        if n == drafter:
            continue
        out[n] = {}
        for f in AGREE:
            k = m = 0
            for c in order:
                if c in recs and c in D:
                    a, b = ag.field_value(f, recs[c], recs), ag.field_value(f, D[c], D)
                    if ag.UNRESOLVED not in (a, b):
                        m += 1
                        k += a == b
            out[n][f] = [k, m]
    return out


# --- The reviewer's decisions (B1) -----------------------------------------------------------------------------------

def decisions(rv):
    """The reviewer's field decisions: {voted field: the annotator its choice names, or None where it chose "none",
    named no annotation, or two decisions of one field differ}, and every name its decisions give (premises, evidence
    and instances included; None for a "none")."""
    letters = rv.get('letters') if isinstance(rv.get('letters'), dict) else {}
    by, names = collections.defaultdict(set), set()
    for k, c in (rv.get('fields') if isinstance(rv.get('fields'), dict) else {}).items():
        c = c if isinstance(c, dict) else {}
        who = c.get('annotator') if isinstance(c.get('annotator'), str) else None
        who = who or letters.get(str(c.get('choice') or '').strip().upper()) or None
        who = who if isinstance(who, str) else None
        names.add(who)
        for f in DECIDES.get(k, ()):
            by[f].add(who)
    return {f: next(iter(w)) if len(w) == 1 else None for f, w in by.items()}, names


def take(voted, rec, who):
    """The statuses of a record taken whole: a field it leaves without a value is unresolved, never adjudicated with
    none; one the drafter left without a value that it settles is adjudicated; one that keeps the value every
    provider gave stays consensus."""
    for f, x in voted.items():
        v = value(f, rec, {})
        if x['origin'] == 'not voted':
            if v is not None:
                x.update(origin='adjudicated', why='%s settles a field the drafter left without a value' % who)
            else:
                x['why'] += '; %s gives none either' % who
        elif v is None:
            x.update(origin='unresolved', why='%s leaves it without a value (K27): never adjudicated with none' % who)
        elif x['origin'] == 'consensus':
            if not cons.same_value(f, v, x['value']):
                x.update(origin='adjudicated', why='%s changes a value every provider gave' % who)
        else:
            x.update(origin='adjudicated', why=who)


def partial(voted, cid, A, drafter, by):
    """A partial or mixed review: the drafter's record stays, and each decided field is adjudicated where the chosen
    value is the drafter's, else unresolved with the choice recorded (no splicing; the review of revision 2, D E1)."""
    d, D = A[drafter].get(cid), A[drafter]
    for f, x in voted.items():
        if f not in by:
            if x['origin'] == 'contested':
                x.update(origin='unresolved', why='the reviewer did not decide it; a partial or mixed review is not '
                                                 "spliced into the drafter's record (K27)")
            continue
        who = by[f]
        r = A.get(who, {}).get(cid) if who else None
        x['reviewer_choice'] = {'annotator': who or 'none', 'value': value(f, r, A.get(who, {})) if r is not None else None}
        if r is None:
            x.update(origin='unresolved', why='the reviewer chose no pass it could name here, and wrote no complete record (K27)')
        elif same_field(f, d, D, r, A[who]):
            if x['origin'] == 'contested':
                x.update(origin='adjudicated', why="the reviewer chose %s, whose value is the drafter's" % who)
        else:
            x.update(origin='unresolved', why="the reviewer chose %s's value, which a partial or mixed review does not "
                                              "splice into the drafter's record (K27): its choice is recorded" % who)


def settle(cid, fs, A, drafter, rv):
    """A claim's record and its fields' statuses after the reviewer's decisions (fs, changed in place). Returns (the
    record or None, its source, the pass its targets follow)."""
    voted = {f: x for f, x in fs.items() if x.get('applicable', True)}
    d = A[drafter].get(cid)

    def unsettled(why):
        for x in voted.values():
            if x['origin'] == 'contested':
                x.update(origin='unresolved', why=why + ' (K27; no person in the pilot, D143)')
        return (d, drafter, drafter) if d is not None else (None, None, None)
    if not rv:
        return unsettled('not reviewed')
    if rv.get('error'):
        return unsettled('the review failed: %s' % rv['error'])
    if rv.get('needs_human'):
        return unsettled('the reviewer asked for a person')
    by, names = decisions(rv)
    adj = rv.get('adjudicated')
    if isinstance(adj, dict) and isinstance(adj.get('instances'), list) and adj['instances']:
        rec = dict(adj, kialo_claim_id=cid)
        take(voted, rec, "the reviewer's record")
        return rec, 'reviewer', by.get('target') if by.get('target') in A else None
    if len(names) == 1 and None not in names:
        who = next(iter(names))
        r = A.get(who, {}).get(cid)
        if r is not None:
            need = [f for f, x in voted.items() if x['origin'] == 'contested' or not same_field(f, d, A[drafter], r, A[who])]
            if all(by.get(f) == who for f in need):
                take(voted, r, "the record of %s, which the reviewer chose in each field it decided" % who)
                return r, who, who
    if d is None:
        for x in voted.values():
            x['why'] += '; the review is partial or mixed, and gives no complete record'
        return None, None, None
    partial(voted, cid, A, drafter, by)
    return d, drafter, drafter


# --- Targets (B3, D144) ----------------------------------------------------------------------------------------------

def formulas(ins, part):
    """An instance's formulas in a target's part, as validate.py's formulas reads them (premise: its premises and
    assumptions; exception; conclusion), or in every part (part None: a challenge's formula)."""
    if part is None:
        return formulas(ins, 'premise') + formulas(ins, 'exception') + formulas(ins, 'conclusion')
    if part == 'conclusion':
        c = ins.get('conclusion') if isinstance(ins.get('conclusion'), dict) else {}
        return [ag.compact(c['formula'])] if isinstance(c.get('formula'), str) and c['formula'] else []
    roles = {'premise': ('premise', 'assumption'), 'exception': ('exception',)}.get(part, ())
    ps = ins.get('premises') if isinstance(ins.get('premises'), list) else []
    return [ag.compact(p['formula']) for p in ps if isinstance(p, dict) and p.get('role') in roles and isinstance(p.get('formula'), str)]


def has(ins, part, formula):
    """Whether an instance has the named part with that formula. An inference has none; an unresolved part or
    formula (D102) names nothing to check."""
    if ag.is_marker(part, 'unresolved') or ag.is_marker(formula, 'unresolved'):
        return True
    if formula is None and part in ('inference', None):
        return True
    return isinstance(formula, str) and ag.compact(formula) in formulas(ins, part)


def by_part(rec, part, formula):
    """D144's third step: the non-primary instances with the target's part and formula; for an inference target (or a
    challenge of a whole instance), every non-primary instance, which matches only if it is the one."""
    non = [i for i in instances(rec) if i.get('primary') is not True]
    if ag.is_marker(part, 'unresolved') or ag.is_marker(formula, 'unresolved'):
        return []
    if formula is None and part in ('inference', None):
        return non
    return [i for i in non if has(i, part, formula)]


def resolve(tc, ref, part, formula, who, conv, source, A):
    """The instance of tc's converged record that a target names (D144): ref, part and formula as the target gives
    them, in the numbering of the pass `who` whose record it follows (None where that is not known). Returns (the
    instance's id, or ref as it was, or None; how it was found; why not, where it was not)."""
    rec = conv.get(tc)
    what = '%s %s' % (part, formula) if part is not None else 'formula %s' % formula
    if rec is None:
        return None, None, 'the converged dataset has no record of %s' % tc
    if ag.is_marker(ref, 'unresolved') and ref['unresolved'].strip() not in NOT_SHOWN:
        return ref, 'kept', None                                  # the pass's own reason stands (K27)
    if not ag.is_marker(ref, 'unresolved') and not isinstance(ref, str):
        return ref, 'kept', None                                  # its shape is validate.py's to say
    chosen, how, step2 = None, None, ''
    if isinstance(ref, str):
        old_rec = A.get(who, {}).get(tc) if who else None
        old = next((i for i in instances(old_rec) if i.get('id') == ref), None)
        if who is not None and source.get(tc) == who:
            chosen, how = next((i for i in instances(rec) if i.get('id') == ref), None), 'kept'
            step2 = '' if chosen else '; %s is no instance of its own pass\'s %s' % (ref, tc)
        elif old is not None and old.get('primary') is True or old_rec is None and ref == tc + '#1':
            chosen, how = ag.primary_instance(rec), 'primary'        # an annotator numbers its primary #1 (§5)
        elif old is not None:
            st = ag.structure(old)
            same = [i for i in instances(rec) if st != ag.UNRESOLVED and ag.structure(i) == st]
            if len(same) == 1:
                chosen, how = same[0], 'structure'
            step2 = '; %d instances of it have the structure of %s in %s\'s numbering' % (len(same), ref, who)
        elif old_rec is not None:
            step2 = "; %s is no instance of %s's %s" % (ref, who, tc)
        else:
            step2 = '; the pass whose numbering %s follows is not known' % ref
        if chosen is not None:
            if has(chosen, part, formula):
                return chosen.get('id'), how, None
            return None, None, "the converged %s's instance %s has no %s" % (tc, chosen.get('id'), what)
    cands = by_part(rec, part, formula)
    if len(cands) == 1:
        return cands[0].get('id'), 'part and formula', None
    return None, None, '%d of the converged %s\'s non-primary instances have its %s%s' % (len(cands), tc, what, step2)


def parents_first(order, conv):
    """The claims with a record, each after the claims its targets name (D144: parents before children); a cycle is
    taken in the items' order."""
    def named(c):
        t = conv[c].get('target') if isinstance(conv[c].get('target'), dict) else {}
        a = t.get('actual') if isinstance(t.get('actual'), dict) else {}
        return {a.get('claim')} | {o.get('claim_id') for o in t.get('other_kialo_parents') or [] if isinstance(o, dict)}
    pending, done, out = [c for c in order if c in conv], set(), []
    deps = {c: (named(c) & set(conv)) - {c} for c in pending}
    while pending:
        ready = [c for c in pending if deps[c] <= done] or pending[:1]
        out += ready
        done.update(ready)
        pending = [c for c in pending if c not in done]
    return out


def resolve_targets(order, conv, source, follow, A):
    """D144 on every converged record, changed in place: (the targets for review, {claim: how each was resolved})."""
    review, moved = [], collections.defaultdict(list)
    for cid in parents_first(order, conv):
        rec, who = conv[cid], follow.get(cid)
        t = rec.get('target') if isinstance(rec.get('target'), dict) else {}
        a = t.get('actual') if isinstance(t.get('actual'), dict) else None
        was_actual = a.get('instance') if a else None
        entries = [('its target', a, 'claim')] if a and a.get('claim') else []
        entries += [('its target in %s' % o.get('claim_id'), o, 'claim_id') for o in t.get('other_kialo_parents') or []
                    if isinstance(o, dict) and o.get('claim_id') and 'part' in o]
        for where, e, key in entries:
            tc, ref = e[key], e.get('instance')
            new, how, why = resolve(tc, ref, e.get('part'), e.get('formula'), who, conv, source, A)
            if why:
                e['instance'] = {'unresolved': 'D144: ' + why}
                review.append({'claim': cid, 'where': where, 'target_claim': tc, 'was': ref, 'why': why})
                moved[cid].append({'where': where, 'was': ref, 'now': None, 'how': 'unresolved'})
            elif how != 'kept':
                e['instance'] = new
                moved[cid].append({'where': where, 'was': ref, 'now': new, 'how': how})
        own = {i.get('id') for i in instances(rec)}
        for k, c in enumerate(rec.get('challenges') if isinstance(rec.get('challenges'), list) else []):
            ref = c.get('instance') if isinstance(c, dict) else None
            if not isinstance(ref, str) or ref in own:
                continue
            where = 'its challenge %d' % (k + 1)
            if a is not None and ref == was_actual:               # its target's instance follows its target
                if isinstance(a.get('instance'), str):
                    c['instance'] = a['instance']
                    if a['instance'] != ref:
                        moved[cid].append({'where': where, 'was': ref, 'now': a['instance'], 'how': 'its target'})
                else:
                    review.append({'claim': cid, 'where': where, 'target_claim': a.get('claim'), 'was': ref,
                                   'why': 'it names the instance its target named, which is unresolved'})
                continue
            new, how, why = resolve(ref.rsplit('#', 1)[0], ref, None, c.get('formula'), who, conv, source, A)
            if why:
                review.append({'claim': cid, 'where': where, 'target_claim': ref.rsplit('#', 1)[0], 'was': ref, 'why': why})
            elif how != 'kept':
                c['instance'] = new
                moved[cid].append({'where': where, 'was': ref, 'now': new, 'how': how})
    return review, moved


# --- The formal check, the sources, the sample -----------------------------------------------------------------------

def formal_check(path, ids, items_doc, ds):
    """validate.py on converged.json, with the dataset's case record and lexicon, and its items narrowed to the claims
    that have a record (status.json says which have none). ({claim: [finding]}, [findings of the file], whether it
    checked the records)."""
    tmp = tempfile.mkdtemp(prefix='converge-formal-')
    try:
        ip = os.path.join(tmp, 'items.json')
        with open(ip, 'w', encoding='utf-8') as fh:
            json.dump(dict(items_doc, items=[it for it in items_doc['items'] if it.get('kialo_claim_id') in ids]), fh, ensure_ascii=False)
        p = subprocess.run([sys.executable, '-I', os.path.join(B2, 'validate.py'), path, '--case', os.path.join(ds, 'case.json'),
                            '--lexicon', os.path.join(ds, 'lexicon.json'), '--items', ip], capture_output=True, text=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    lines = p.stdout.splitlines()
    checked = p.returncode in (0, 1) and any(x.startswith('items ') and '| format ' in x for x in lines)
    errs = next((lines[i + 1:] for i, x in enumerate(lines) if x.startswith('ERRORS (')), [])
    per, rest = collections.defaultdict(list), []
    for e in (x for x in errs if x.strip()):
        cid, sep, msg = e.partition(': ')
        if sep and cid in ids:
            per[cid].append(msg)
        else:
            rest.append(e)
    if not checked and not rest:
        rest = [((p.stderr or p.stdout).strip().splitlines() or ['validate.py did not run'])[-1]]
    return per, rest, checked


def reply_sources(st, claims):
    """§1.1: for each pass that relay.py serves (run.json's command names relay.py, then its replies files), how many
    of its replies to the run's claims came from each source: a kit's replies/ file ("kit-file"), an assistant turn
    of a chat export ("export"), a block of a saved page ("saved-page"). It refuses none."""
    out = {}
    for p in list(st.get('annotators') or []) + [st.get('reviewer')]:
        cmd = p.get('command') if isinstance(p, dict) else None
        k = next((i for i, a in enumerate(cmd) if isinstance(a, str) and os.path.basename(a) == 'relay.py'), None) \
            if isinstance(cmd, list) else None
        if k is None:
            continue
        counts, files = collections.Counter(), []
        for f in cmd[k + 1:]:
            if not isinstance(f, str) or f.startswith('-'):
                continue
            try:
                doc = read(f)
            except (OSError, ValueError) as e:
                files.append({'file': f, 'unread': str(getattr(e, 'strerror', None) or e)})
                continue
            if not isinstance(doc, dict) or doc.get('format') != 'wag-route-replies/2':
                files.append({'file': f, 'unread': 'not a wag-route-replies/2 file'})
                continue
            reps = doc.get('replies') if isinstance(doc.get('replies'), dict) else {}
            mine = [r for c, r in reps.items() if c in claims]
            counts.update((r.get('source') if isinstance(r, dict) and isinstance(r.get('source'), str) and r['source'] else
                           'no source recorded') for r in mine)
            files.append({'file': f, 'route': doc.get('route'), 'kit': doc.get('kit', 'not recorded'), 'replies': len(mine)})
        out[p.get('name')] = {'sources': dict(sorted(counts.items())), 'files': files}
    return out


def read_sample(path):
    """sample.json's scored claims, each weighted by one over its inclusion probability (K14, K30)."""
    doc = read(path)
    chosen = doc.get('chosen') if isinstance(doc, dict) else None
    if not isinstance(chosen, list) or not all(isinstance(c, str) for c in chosen):
        raise SystemExit('%s: no list of the scored claims (chosen)' % path)
    strata = doc.get('stratum_of_chosen') if isinstance(doc.get('stratum_of_chosen'), dict) else {}
    pi = doc.get('inclusion_probability') if isinstance(doc.get('inclusion_probability'), dict) else {}
    weight = {}
    for c in chosen:
        p = pi.get(strata.get(c))
        if isinstance(p, bool) or not isinstance(p, (int, float)) or not 0 < p <= 1:
            raise SystemExit('%s: no inclusion probability for the scored claim %s' % (path, c))
        weight[c] = 1.0 / p
    return list(chosen), weight, "sample.json's scored claims (never its context items), each weighted by one over its inclusion probability"


# --- Scoring against a gold (B8) --------------------------------------------------------------------------------------

def same_reading(R, G, r, conv):
    """D115 and the joint measure: a record's target (claim, part, structural instance, formula) and its question are
    a reading's, each read in its own file."""
    for f in ('target_claim', 'target_part', 'target_instance_v2', 'target_formula'):
        a = ag.field_value(f, R, G)
        if a == ag.UNRESOLVED or a != ag.field_value(f, r, conv):
            return False
    return cons.same_value('cq', ag.field_value('cq', R, G), ag.field_value('cq', r, conv))


def score(G, assigned, weight, status, conv, disclosed, thesis):
    """(the scoring, version 1's calibration table by field, origin and naming)."""
    cells, joint, table = {}, {}, collections.defaultdict(lambda: [0, 0])

    def blank():
        return {'n': 0, 'gaps': 0, 'covered': 0, 'right': 0, 'w': [0.0, 0.0, 0.0],
                'by_origin': collections.defaultdict(lambda: [0, 0]), 'retained': [0, 0]}
    for c in assigned:
        g, r, w = G.get(c), conv.get(c), weight[c]
        splits = ('disclosed' if c in disclosed else 'not disclosed', 'all')
        fs = (status.get(c) or {}).get('fields') or {}
        for f in FIELDS:
            if c in thesis and f in RELATION:
                continue                                         # not applicable: the thesis has no relation
            ref = ag.reading_for(g, G, r, conv) if f == 'cq' and g is not None and r is not None else g
            gv = value(f, ref, G) if ref is not None else None
            xs = [cells.setdefault((f, s), blank()) for s in splits]
            if gv is None:
                for x in xs:
                    x['gaps'] += 1
                continue
            o = 'no record' if r is None else (fs.get(f) or {}).get('origin') or 'not voted'
            v = value(f, r, conv) if r is not None else None
            readings = [{k: a.get(k) for k in ('claim', 'instance', 'part', 'formula')}
                        for a in ((g.get('target') or {}).get('accepted') or [])] if f == 'target' else []
            settled = (o in SETTLED or o == DIAGNOSTIC) and v is not None
            same = v is not None and cons.same_value(f, v, gv, readings)
            for x in xs:
                x['n'] += 1
                x['covered'] += settled
                x['right'] += settled and same
                x['w'][0] += w
                x['w'][1] += w * settled
                x['w'][2] += w * (settled and same)
                x['by_origin'][o][0] += 1
                x['by_origin'][o][1] += settled and same
                if o == 'unresolved' and v is not None:
                    x['retained'][0] += 1
                    x['retained'][1] += same
            k = table[(f, o, 'named' if c in disclosed else 'not named')]
            k[0] += settled and same
            k[1] += 1
        if c in thesis:
            continue
        for s in splits:
            j = joint.setdefault(s, {'n': 0, 'gaps': 0, 'right': 0, 'w': [0.0, 0.0]})
            if g is None or value('target', g, G) is None:
                j['gaps'] += 1
                continue
            ok = r is not None and all((fs.get(f) or {}).get('origin') in SETTLED + (DIAGNOSTIC,) for f in ('target', 'cq')) \
                and any(same_reading(R, G, r, conv) for R in [g] + ag.accepted_readings(g))
            j['n'] += 1
            j['right'] += ok
            j['w'][0] += w
            j['w'][1] += w * ok
    rate = lambda a, b: round(a / b, 4) if b else None

    def done(x):
        n, cov, right = x['w']
        return {'n': x['n'], 'gaps': x['gaps'], 'covered': x['covered'], 'right': x['right'],
                'coverage': rate(x['covered'], x['n']), 'correct': rate(x['right'], x['n']),
                'correct_given_a_value': rate(x['right'], x['covered']),
                'retained_on_unresolved': {'n': x['retained'][0], 'right': x['retained'][1]},
                'by_origin': {o: {'n': v[0], 'right': v[1]} for o, v in sorted(x['by_origin'].items())},
                'weighted': {'n': round(n, 4), 'covered': round(cov, 4), 'right': round(right, 4), 'coverage': rate(cov, n),
                             'correct': rate(right, n), 'correct_given_a_value': rate(right, cov)}}
    out = {'normaliser': cons._fields.NORMALISER,
           'fields': {f: {s: done(cells[(f, s)]) for s in ('not disclosed', 'disclosed', 'all') if (f, s) in cells} for f in FIELDS},
           'joint': {s: {'n': j['n'], 'gaps': j['gaps'], 'right': j['right'], 'correct': rate(j['right'], j['n']),
                         'weighted': {'n': round(j['w'][0], 4), 'right': round(j['w'][1], 4), 'correct': rate(j['w'][1], j['w'][0])}}
                     for s, j in sorted(joint.items(), key=lambda sj: ('not disclosed', 'disclosed', 'all').index(sj[0]))}}
    return out, {'|'.join(k): {'right': v[0], 'n': v[1]} for k, v in sorted(table.items())}


# --- The run ----------------------------------------------------------------------------------------------------------

def arguments(argv):
    if not argv or argv[0].startswith('--'):
        raise SystemExit(__doc__)
    opts, given, flags, i = {}, [], set(), 1
    while i < len(argv):
        a = argv[i]
        if a == '--diagnostic':
            flags.add(a)
            i += 1
            continue
        if a not in OPTIONS or i + 1 >= len(argv):
            raise SystemExit('converge.py: %s is not an option, or has no value\n\n%s' % (a, __doc__))
        if a == '--provider':
            given.append(argv[i + 1])
        else:
            opts[a] = argv[i + 1]
        i += 2
    if '--drafter' not in opts or '--out' not in opts:
        raise SystemExit(__doc__)
    return argv[0], opts, given, flags


def main(argv):
    run, opts, given, flags = arguments(argv)
    drafter, out = opts['--drafter'], opts['--out']
    accept, least = float(opts.get('--accept', '0.99')), int(opts.get('--min-providers', '3'))
    min_train = int(opts.get('--min-train', '50'))
    rj = read(os.path.join(run, 'run.json'))
    st = rj.get('settings', rj)

    # Providers (K19): each pass and the reviewer by their real provider; a reviewer of an annotating provider, and
    # identical passes of two providers, only in a diagnostic run.
    provider = {p['name']: p.get('provider') for p in st.get('annotators') or [] if isinstance(p, dict) and p.get('name')}
    rv = st.get('reviewer') if isinstance(st.get('reviewer'), dict) else {}
    rv_name, rv_provider, overrides = rv.get('name') or None, rv.get('provider'), {}
    for g in given:
        n, sep, p = g.partition('=')
        if not sep or not n or not p.strip():
            raise SystemExit('--provider takes NAME=PROVIDER, not %r' % g)
        if n in provider:
            provider[n] = p
        elif n == rv_name:
            rv_provider = p
        else:
            raise SystemExit('--provider %s: %s is neither an annotator nor the reviewer of the run' % (g, n))
        overrides[n] = p
    if drafter not in provider:
        raise SystemExit('the drafter %s is not an annotator of the run' % drafter)
    unnamed = [n for n, p in provider.items() if prov(p) in NO_PROVIDER]
    if unnamed:
        raise SystemExit('name the real provider of %s with --provider NAME=PROVIDER (relay.py passes run as "command")' % ', '.join(unnamed))
    if rv_name and prov(rv_provider) in NO_PROVIDER:
        raise SystemExit('name the reviewer\'s real provider with --provider %s=PROVIDER: run.json says %r, and K19 asks for '
                         'a provider that annotated nothing (the review of revision 2, A W23)' % (rv_name, rv_provider))
    diagnostic = []
    if rv_name and prov(rv_provider) in {prov(p) for p in provider.values()}:
        why = 'the reviewer %s is of the provider %s, which also annotated: K19 asks for a provider that annotated nothing' % (rv_name, rv_provider)
        if '--diagnostic' not in flags:
            raise SystemExit(why + ' (refused: a --diagnostic run may, and releases nothing)')
        diagnostic.append(why)
    reviewer_annotated = bool(diagnostic)

    # The dataset and the passes, raw.
    ds = st.get('dataset_dir') or B2
    if not os.path.isdir(ds):
        raise SystemExit('the dataset folder %s that run.json names is not here' % ds)
    items_doc = read(opts.get('--items') or os.path.join(ds, 'items.json'))
    items = items_doc['items']
    wanted = set(st.get('items') or [it['kialo_claim_id'] for it in items])
    order = [it['kialo_claim_id'] for it in items if it['kialo_claim_id'] in wanted]
    thesis = {it['kialo_claim_id'] for it in items if not it.get('kialo_parents')}
    A = {}
    for n in provider:
        p = os.path.join(run, 'annotations', file_name(n) + '.json')
        if os.path.exists(p):
            A[n] = {it['kialo_claim_id']: it for it in read(p)['items']}
    if drafter not in A:
        raise SystemExit('no annotations of the drafter %s in %s' % (drafter, run))
    identical = []
    for x, y in itertools.combinations(sorted(A), 2):
        if prov(provider[x]) != prov(provider[y]):
            k = sum(1 for c in order if c in A[x] and c in A[y] and canonical(A[x][c]) == canonical(A[y][c]))
            if 2 * k > len(order):
                identical.append([x, y, k])
    if identical:
        why = '; '.join('%s (%s) and %s (%s) give identical records on %d of %d claims' % (x, provider[x], y, provider[y], k, len(order))
                        for x, y, k in identical)
        if '--diagnostic' not in flags:
            raise SystemExit(why + ': two providers\' passes that are one are not independent votes (the review of revision 2, '
                             'A W3); refused: a --diagnostic run may, and releases nothing')
        diagnostic.append('identical passes: ' + why)
    reviews = {}
    rp = os.path.join(run, 'review', 'model-' + file_name(rv_name) + '.json') if rv_name else None
    if rp and os.path.exists(rp):
        for r in read(rp):
            if isinstance(r, dict) and r.get('item'):
                reviews[r['item']] = r
    # The reviewer writes its own reading of a claim before it reads the passes (change 3; K25). A run whose reviewer
    # did not (made before revision 3, or with wag-llm's --no-own) is refused, unless --diagnostic: then it releases
    # nothing.
    if reviews and not st.get('own_reading'):
        why = 'the reviewer %s reviewed without writing its own reading first (K25, change 3)' % rv_name
        if '--diagnostic' not in argv:
            raise SystemExit(why + ': refused; a --diagnostic run may, and releases nothing')
        diagnostic.append(why)

    # An atom alignment, before any value is read (§1.5).
    alignment = None
    if '--align' in opts:
        try:
            lex = read(os.path.join(ds, 'lexicon.json'))
        except (OSError, ValueError) as e:
            raise SystemExit('--align needs the dataset\'s lexicon.json: %s' % (getattr(e, 'strerror', None) or e))
        amap, new, adoc = read_alignment(opts['--align'], run, lex)
        raw = agreement(A, drafter, order)
        rewritten = {}
        for n in A:
            rewritten[n] = 0
            for c in list(A[n]):
                A[n][c], k = align_record(A[n][c], amap, new, lex)
                rewritten[n] += k
        rewritten['the reviewer'] = 0
        for c, r in list(reviews.items()):
            if isinstance(r.get('adjudicated'), dict):
                adj, k = align_record(r['adjudicated'], amap, new, lex)
                reviews[c] = dict(r, adjudicated=adj)
                rewritten['the reviewer'] += k
        aligned = agreement(A, drafter, order)
        alignment = {'file': os.path.abspath(opts['--align']),
                     'sha256': digest(opts['--align']),
                     'atoms_mapped': len(amap), 'new_atoms': sorted(new), 'decisions': len(adoc.get('decisions') or []),
                     'from': adoc.get('from'), 'rewritten': rewritten,
                     'agreement': {n: {f: {'raw': raw[n][f], 'aligned': aligned[n][f]} for f in AGREE} for n in raw}}

    # The disclosed claims (§1.4): the claims an instrument shows by id or shows an annotation of.
    dpath = os.path.join(ds, 'disclosed.json')
    if os.path.exists(dpath):
        dd = read(dpath)
        if not (isinstance(dd, dict) and dd.get('format') == 'wag-disclosed/1' and isinstance(dd.get('claims'), list)
                and all(isinstance(c, str) for c in dd['claims'])):
            raise SystemExit('%s is not a disclosed.json: {"format": "wag-disclosed/1", "claims": [...], "why": "..."}' % dpath)
        disclosed, dfrom, dwhy = set(dd['claims']) & set(order), dpath, dd.get('why')
    else:
        guide = os.path.join(ds, 'guidelines.md')
        guide = guide if os.path.exists(guide) else os.path.join(B2, 'guidelines.md')
        with open(guide, encoding='utf-8') as fh:
            disclosed = set(re.findall(r'\b\d+\.\d+\b', fh.read())) & set(order)
        dfrom, dwhy = guide, "no disclosed.json: the ids the guidelines name among the run's own items"

    # The votes: each other provider's value against the drafter's, sessions of a provider joined by majority.
    dp = provider[drafter]
    units, raw_votes, dval = [], collections.defaultdict(dict), {}
    for cid in order:
        d = A[drafter].get(cid)
        for f in FIELDS:
            if cid in thesis and f in RELATION:
                continue
            dv = value(f, d, A[drafter])
            if dv is None:
                continue
            u = (cid, f)
            units.append(u)
            dval[u] = dv
            for n, recs in A.items():
                if n != drafter and prov(provider[n]) != prov(dp):
                    v = value(f, recs.get(cid), recs)
                    if v is not None:
                        raw_votes[prov(provider[n])].setdefault(u, []).append(1 if cons.same_value(f, v, dv) else 0)
    votes = {p: {u: int(vs.count(1) > vs.count(0)) for u, vs in byu.items() if vs.count(1) != vs.count(0)}
             for p, byu in raw_votes.items()}
    train = [u for u in units if u[0] not in disclosed]
    voted_train = sum(1 for u in train if any(u in votes[p] for p in votes))
    trained = voted_train >= min_train
    q, _, rho, _ = cons.combine(units, votes, train=train)

    # Each claim's fields, its record after the reviewer's decisions, and the pass its targets follow.
    conv, status, source, follow = {}, {}, {}, {}
    for cid in order:
        d = A[drafter].get(cid)
        fs = {}
        for f in FIELDS:
            u = (cid, f)
            if cid in thesis and f in RELATION:
                fs[f] = {'origin': 'not voted', 'applicable': False, 'why': 'the thesis has no relation (guidelines §4)'}
            elif d is None:
                fs[f] = {'origin': 'not voted', 'why': 'the drafter has no record of it'}
            elif u not in dval:
                fs[f] = {'origin': 'not voted', 'why': 'the drafter leaves it unresolved (D102)' if f in RELATION else
                         'the drafter gives no %s' % ('narrative form' if f == 'narrative' else 'value')}
            else:
                vs = {p: votes[p][u] for p in sorted(votes) if u in votes[p]}
                ok = trained and q[u] >= accept and len(vs) >= least and all(vs.values())
                fs[f] = {'origin': 'consensus' if ok else 'contested', 'value': dval[u], 'posterior': round(q[u], 4),
                         'votes': {p: 'accept' if v else 'reject' for p, v in vs.items()}}
                if ok:
                    fs[f]['why'] = 'K25: posterior %s at least %s, %d providers voted, each accepts%s' % (
                        round(q[u], 4), accept, len(vs), '; on its claim and part' if f == 'target' else '')
                else:
                    fs[f]['why'] = fs[f]['contested'] = (
                        'fewer than --min-train training units: no field is consensus by its posterior' if not trained else
                        'only %d providers voted, fewer than %d' % (len(vs), least) if len(vs) < least else
                        'a provider rejects it' if not all(vs.values()) else 'its posterior is below %s' % accept)
        rec, src, fol = settle(cid, fs, A, drafter, reviews.get(cid))
        for x in fs.values():
            if x['origin'] == 'contested':                         # every path settles it; kept in case one does not
                x.update(origin='unresolved', why='not settled (K27)')
        if rec is None:
            status[cid] = {'record': 'none', 'why': 'the drafter has no record of it, and no review gives a complete one',
                           'fields': fs}
            continue
        conv[cid], source[cid], follow[cid] = copy.deepcopy(rec), src, fol
        status[cid] = {'record': src, 'fields': fs}

    # Targets (D144), then each field's value from the final records (D E4).
    for_review, moved = resolve_targets(order, conv, source, follow, A)
    for t in for_review:
        x = status[t['claim']]['fields']['target']
        if t['where'] == 'its target' and x.get('applicable', True):
            if x['origin'] == 'not voted':
                x['why'] += '; D144: ' + t['why']
            else:
                x.update(origin='unresolved', why='D144: %s; listed for review (K27)' % t['why'])
    for cid, s in status.items():
        r = conv.get(cid)
        if moved.get(cid):
            s['targets'] = moved[cid]
        for f, x in s['fields'].items():
            if reviewer_annotated and x['origin'] == 'adjudicated':
                x['origin'] = DIAGNOSTIC
            if x.get('applicable', True) and x['origin'] != 'not voted':
                x['value'] = value(f, r, conv)
            x['status'] = x['origin']                              # version 1's name of it, for its readers

    # converged.json, and validate.py's findings on each record.
    os.makedirs(out, exist_ok=True)
    base = read(os.path.join(run, 'annotations', file_name(drafter) + '.json'))
    doc = {k: v for k, v in base.items() if k != 'items'}
    doc.update(annotator='converged', items=[conv[c] for c in order if c in conv])
    cpath = os.path.join(out, 'converged.json')
    with open(cpath, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    per, file_findings, checked = formal_check(cpath, set(conv), items_doc, ds)
    for cid, s in status.items():
        s['formal'] = (per.get(cid, []) if checked else ['validate.py did not check the records: ' + '; '.join(file_findings)]) \
            if cid in conv else None
        s.update(replay=None, source_checked=False, person_verified=False)

    # The release view (§1.6): every voted field consensus or adjudicated, no formal finding, its targets resolved.
    held = {}
    for cid in order:
        s = status[cid]
        if cid not in conv:
            continue
        why = ['%s is %s' % (f, x['origin']) for f, x in s['fields'].items()
               if x.get('applicable', True) and x['origin'] != 'not voted' and x['origin'] not in SETTLED]
        why += ['validate.py: %s' % e for e in s['formal']]
        why += ['%s: for review (D144)' % t['where'] for t in for_review if t['claim'] == cid]
        if file_findings:
            why.append('validate.py found errors in the file: ' + '; '.join(file_findings[:3]))
        if diagnostic:
            why.append('a diagnostic run releases nothing')
        if why:
            held[cid] = why
    released = [c for c in order if c in conv and c not in held]
    with open(os.path.join(out, 'release.json'), 'w', encoding='utf-8') as fh:
        json.dump({'format': 'wag-release/1', 'run': os.path.abspath(run), 'drafter': drafter, 'diagnostic': diagnostic,
                   'items': [dict(conv[c], status=status[c]) for c in released], 'held_back': held}, fh, ensure_ascii=False, indent=1)
    # The same records as a format-2 annotation file, with no status beside them, for the tools that read one: the
    # validator and the replay (to_wag.py). Their statuses are release.json's.
    rel = dict(doc, annotator='released', items=[conv[c] for c in released])
    with open(os.path.join(out, 'released.json'), 'w', encoding='utf-8') as fh:
        json.dump(rel, fh, ensure_ascii=False, indent=1)

    sources = reply_sources(st, set(order))
    meta = {'format': 'wag-converged-status/2', 'run': os.path.abspath(run), 'drafter': drafter, 'drafter_provider': dp,
            'voters': sorted(votes), 'accept': accept, 'min_providers': least, 'min_train': min_train,
            'training': {'units': len(train), 'units_voted_on': voted_train, 'of_units': len(units), 'enough': trained,
                         'share_right': round(rho[0] / sum(rho), 4)},
            'reviewer': rv_name, 'reviewer_provider': rv_provider, 'providers': provider, 'provider_overrides': overrides,
            'diagnostic': diagnostic, 'identical_passes': identical,
            'disclosed': {'from': dfrom, 'claims': sorted(disclosed), 'why': dwhy},
            'targets_for_review': for_review, 'formal_checked': checked, 'formal_file': file_findings,
            'released': len(released), 'sources': sources, 'alignment': alignment, 'claims': status}

    # The report, and the calibration against a gold.
    counts = collections.Counter((f, x['origin']) for s in status.values() for f, x in s['fields'].items())
    lines = ['converged %d claims of %d; drafter %s (%s); voting providers: %s' % (len(conv), len(order), drafter, dp, ', '.join(sorted(votes)) or 'none')]
    lines += ['DIAGNOSTIC: %s; nothing is released' % w for w in diagnostic]
    lines.append('the fit learns from %d of %d units, those of the claims not disclosed (%d disclosed, from %s); %d of them have a vote'
                 % (len(train), len(units), len(disclosed), dfrom, voted_train))
    if not trained:
        lines.append('only %d training units have a vote, fewer than --min-train %d: no field is consensus by its posterior, '
                     'and every voted field goes to the reviewer (on the priors alone five accepting voters pass 0.99)' % (voted_train, min_train))
    for f in FIELDS:
        lines.append('  %-9s ' % f + '  '.join('%s %d' % (o, counts[(f, o)]) for o in SETTLED + (DIAGNOSTIC, 'unresolved', 'not voted') if counts[(f, o)]))
    for p in sorted(votes):
        lines.append('  %s agrees with the drafter on %d of %d fields' % (p, sum(votes[p].values()), len(votes[p])))
    for n, s in sources.items():
        lines.append("  %s's replies, by source: %s (%d replies files)" % (n, ', '.join('%s %d' % kv for kv in s['sources'].items()) or 'none read', len(s['files'])))
    if alignment:
        lines.append('aligned by %s: %d atoms mapped, %d rewritten' % (alignment['file'], alignment['atoms_mapped'], sum(alignment['rewritten'].values())))
        for n, row in alignment['agreement'].items():
            lines.append('  %s agrees with the drafter, raw and aligned: %s' % (n, '; '.join(
                '%s %d/%d, %d/%d' % (f, *row[f]['raw'], *row[f]['aligned']) for f in AGREE)))
    lines.append('targets for review (D144): %d' % len(for_review))
    lines += ['  %s, %s: %s' % (t['claim'], t['where'], t['why']) for t in for_review]
    lines.append('validate.py: %d of %d records with findings%s' % (sum(1 for c in conv if status[c]['formal']), len(conv),
                 '' if checked else ' (it did not check the records)'))
    lines += ['  the file: %s' % e for e in file_findings]
    lines.append('release.json: %d of %d records released' % (len(released), len(conv)))
    if opts.get('--gold'):
        G = {it['kialo_claim_id']: it for it in read(opts['--gold'])['items']}
        sp = os.path.join(ds, 'sample.json')
        assigned, weight, how = read_sample(sp) if os.path.exists(sp) else (list(order), dict.fromkeys(order, 1.0), "the run's items, each of weight 1")
        meta['scoring'], meta['calibration'] = score(G, assigned, weight, status, conv, disclosed, thesis)
        meta['scoring']['assigned'] = {'claims': len(assigned), 'from': how}
        lines.append('against the gold: %d assigned claims, %s; normaliser %s' % (len(assigned), how, meta['scoring']['normaliser']))
        lines.append('  %-9s %-13s %4s %5s  %-8s %-8s %-8s | weighted %-8s %-8s %-8s | kept on unresolved' % (
            'field', 'claims', 'n', 'gaps', 'coverage', 'correct', 'given', 'coverage', 'correct', 'given'))
        for f in FIELDS:
            for s, x in meta['scoring']['fields'][f].items():
                w = x['weighted']
                lines.append('  %-9s %-13s %4d %5d  %-8s %-8s %-8s | weighted %-8s %-8s %-8s | %d / %d' % (
                    f, s, x['n'], x['gaps'], x['coverage'], x['correct'], x['correct_given_a_value'], w['coverage'], w['correct'],
                    w['correct_given_a_value'], x['retained_on_unresolved']['right'], x['retained_on_unresolved']['n']))
        for s, j in meta['scoring']['joint'].items():
            lines.append('  joint target and question, %s: %d / %d (weighted %s)' % (s, j['right'], j['n'], j['weighted']['correct']))
        lines.append('against the gold (right / n), by field, status, and whether the claim is disclosed:')
        for k, v in meta['calibration'].items():
            f, o, nm = k.split('|')
            lines.append('  %-9s %-11s %-9s %d / %d' % (f, o, nm, v['right'], v['n']))
    with open(os.path.join(out, 'status.json'), 'w', encoding='utf-8') as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(out, 'report.txt'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
