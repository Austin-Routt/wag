"""Inter-annotator agreement for the Kialo batch 2 double annotation.

Usage (the standard library; --case also reads walton.yml, with PyYAML, as
validate.py does, its scheme ids as walton.yml has them, as the Go measure
reads them):

    python3 -I agreement.py annotator-A.json annotator-B.json \
        [--pilot ../kialo-pilot/pilot.json] [--families ../../wag/data/schemes/families.json] \
        [--json agreement.json]

For each field the guidelines keep apart (guidelines.md, section 2), it reports raw
agreement and Cohen's kappa over the items both annotators coded: the
primary scheme, its fit, the role, the polarity, the actual target (claim and
part), whether the claim was re-parented (derived from the target, as the
guidelines say the tooling computes it), and the evidence status; and, since
the identity contract (docs/annotation-records.md §11, D092), the question
answered, the exact target (its claim with the instance it names, read in
the annotator's own file and compared by its scheme and conclusion, and the
formula), the
primary instance's bindings, and every instance. A value that is unresolved,
or a target the annotator's own file does not hold, is left out of its
field and counted ("unresolved"). An item whose target formula or part is
unresolved has no settled relation to its target (D102): its role, its
question and its target's part, instance and formula are unresolved, in the
fields, the role counts and the pilot's role comparison. With --case, an alias of an action is read
as the action first, where an action stands: in the binding of a variable in
an action's place of the instance's scheme (walton.yml,
wag/data/annotation/positions.json) and in an action's place of a formula. A
goal or a consequence spelled like an alias keeps its name. Both formats are
read; WAG's Go measure (annotate.Agree) computes the same figures. Where
both chose the same scheme it also compares the premises (by predicate and
role) and the bindings (by the words of each value). The scheme is also
compared at the level of families
(families.json): two schemes of one family agree there. With --pilot, the
first pilot's 20 items are compared with each annotator on the scheme
(mapped to walton.yml IDs) and the role.
"""

import argparse
import collections
import json
import os
import re
import sys

# The batch's JSON reader, gojson.py beside this file, loaded by its path (case GJ1): not through
# sys.path, which would put this folder before every later import of the process, nor from sys.modules,
# where another folder's copy may be; and without writing bytecode into the checkout.
def _load_gojson():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'wag_gojson', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gojson.py'))
    module = importlib.util.module_from_spec(spec)
    before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = before
    return module


_gojson = _load_gojson()
gojson_items, go_load = _gojson.annotation_items, _gojson.load

REPO = os.path.normpath(os.path.dirname(os.path.abspath(__file__)) + "/../..") + "/"
WALTON = REPO + "docs/scheme-registry/walton-clean/walton.yml"
POSITIONS = REPO + "wag/data/annotation/positions.json"

WAG_TO_WALTON = {
    "AS:practical_reasoning": "practical_reasoning1",
    "AS:practical_reasoning_goal": "practical_reasoning2",
    "AS:consequences": "positive_consequences",
    "AS:negative_consequences": "negative_consequences",
    "AS:values": "positive_value",
    "AS:sign": "sign",
    "AS:expert_opinion": "credible_source",
    "AS:position_to_know": "position_to_know",
    "AS:analogy": "analogy",
    "AS:other": "other",
}


UNRESOLVED = "?"


def is_marker(v, kind):
    """{"unresolved": why} or {"unstated": why} (docs/annotation-records.md §8), its reason blank
    exactly when Go's strings.TrimSpace finds it blank (GO_SPACE, below; case A5)."""
    return isinstance(v, dict) and len(v) == 1 and isinstance(v.get(kind), str) and v[kind].strip(GO_SPACE) != ""


def compact(f):
    """The formula without the whitespace Go's strings.Fields removes (GO_SPACE): Python's \\s also
    holds U+001C-U+001F, which Go keeps, so the two measures read such a formula alike (F4 of the
    external review of exchange 3)."""
    return re.sub("[" + re.escape(GO_SPACE) + "]+", "", f)


def signature(ins):
    """What an instance names: its scheme and its conclusion (as Go's signature)."""
    s = ins.get("scheme") if isinstance(ins.get("scheme"), dict) else {}
    c = ins.get("conclusion") if isinstance(ins.get("conclusion"), dict) else {}
    wid = s.get("walton_id") if isinstance(s.get("walton_id"), str) else ""
    f = c.get("formula") if isinstance(c.get("formula"), str) else ""
    return wid + ":" + compact(f)


def structure(ins):
    """What an instance says, not its id (Go's structure): its scheme and conclusion, its premises,
    each role and formula, sorted, and who made it (by), so that two reconstructions of one claim with
    one scheme and conclusion and different premises differ (F6 of the external review of exchange 3,
    target_instance_v2). A premise whose formula is unresolved leaves it UNRESOLVED. Premises that are
    not a list are none, as Go reads them (case TS8: a text was read as its characters, and a number
    raised)."""
    ps = []
    pms = ins.get("premises")
    for p in (pms if isinstance(pms, list) else []):
        p = p if isinstance(p, dict) else {}
        if is_marker(p.get("formula"), "unresolved"):
            return UNRESOLVED
        role = p.get("role") if isinstance(p.get("role"), str) else ""
        f = p.get("formula") if isinstance(p.get("formula"), str) else ""
        ps.append(role + "=" + compact(f))
    by = ins.get("by") if isinstance(ins.get("by"), str) else ""
    return signature(ins) + "[" + ";".join(sorted(ps)) + "]by=" + by


# Read whole (fullmatch, case SC23): Python's $ also matches before a final newline, where Go's does not.
INSTANCE_ID = re.compile(r"(.+)#([1-9][0-9]*)")


def target_instance(S, claim, ref):
    """The instance a target names, in the annotator's own file S: the one
    with that id (format 2), or the claim's primary (format 1, whose targets
    name none, or name it in words beginning "primary"); None if S does not
    hold it, or the target names another instance in words."""
    t = S.get(claim) if isinstance(claim, str) else None
    if t is None:
        return None
    if ref is None or isinstance(ref, str) and (ref == "" or ref.startswith("primary")):
        return primary_instance(t)
    if not isinstance(ref, str) or not INSTANCE_ID.fullmatch(ref):
        return None
    insts = t.get("instances")
    for ins in (insts if isinstance(insts, list) else []):
        if isinstance(ins, dict) and ins.get("id") == ref:
            return ins
    return None


def exact(item, which, S):
    """target_instance or target_formula, read in S (Go's FieldIn). The
    instance is compared as the targeting decision: the target claim with its
    primary instance, or with which secondary one, so that two targets of
    different claims disagree; only what a field itself leaves open makes it
    unresolved."""
    a = (item.get("target") or {}).get("actual") if isinstance(item.get("target"), dict) else None
    if not isinstance(a, dict) or not a:
        return ""
    ref, f, claim = a.get("instance"), a.get("formula"), a.get("claim")
    if which == "target_formula":
        if is_marker(f, "unresolved"):
            return UNRESOLVED
        if isinstance(f, str) and f:
            return compact(f)
        part = a.get("part") if isinstance(a.get("part"), str) else ""
        if part == "inference":
            return ""
        if part == "conclusion" and not is_marker(ref, "unresolved"):
            ins = target_instance(S, claim, ref)
            c = (ins or {}).get("conclusion") if isinstance((ins or {}).get("conclusion"), dict) else {}
            if isinstance(c.get("formula"), str):
                return compact(c["formula"])
        return UNRESOLVED
    if is_marker(ref, "unresolved"):
        return UNRESOLVED
    ins = target_instance(S, claim, ref)
    if ins is None:
        return UNRESOLVED
    if ref is None or isinstance(ref, str) and (ref == "" or ref.startswith("primary")):
        return claim + " primary"
    if ins.get("primary") is True:
        return claim + " primary"
    if which == "target_instance_v2":
        # A secondary target by its structure, not its signature (F6; cases TS1-TS7).
        st = structure(ins)
        return UNRESOLVED if st == UNRESOLVED else claim + " secondary:" + st
    return claim + " secondary:" + signature(ins)


def question(item):
    """The question answered (role.cq): text, or none."""
    cq = (item.get("role") or {}).get("cq") if isinstance(item.get("role"), dict) else None
    return cq if isinstance(cq, str) else ""


def bindings(item):
    b = primary(item).get("bindings")
    if not isinstance(b, dict):
        return ""
    out = []
    for k in sorted(b):
        v = b[k]
        if is_marker(v, "unstated"):
            out.append(k + "=(unstated)")
        elif is_marker(v, "unresolved"):
            return UNRESOLVED
        elif v is not None and not isinstance(v, str):
            return UNRESOLVED  # each measure wrote a number, true or a list its own way (case TS11)
        else:
            out.append(k + "=" + ("" if v is None else v))
    return ";".join(out)


def instances(item):
    """How the claim was divided into inferences: every instance's scheme and conclusion, but an instance by
    the discussion (D096), which is not the claim's own (annotation-records.md §13). As Go reads them (case
    TS10): instances that are not a list are none, and an entry that is not an object is an instance of no
    scheme and no conclusion."""
    insts = item.get("instances")
    return "|".join(sorted(signature(i if isinstance(i, dict) else {}) for i in (insts if isinstance(insts, list) else [])
                           if not isinstance(i, dict) or i.get("by") != "the discussion"))


# Go's strings.TrimSpace trims what unicode.IsSpace calls space; Python's
# str.strip() also trims U+001C to U+001F, so the agreement's own reading of
# formulas trims Go's set, and reads a formula as the Go measure does.
GO_SPACE = "\t\n\v\f\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"


def split_formula(f):
    """"¬p(a,q(b),c)" as p and its top-level arguments, the name and each
    argument trimmed (Go's splitFormula)."""
    f = f.strip(GO_SPACE)
    if f.startswith("¬"):
        f = f[1:]
    i = f.find("(")
    if i < 0 or not f.endswith(")"):
        return f, []
    args, depth, cur = [], 0, ""
    for ch in f[i + 1:-1]:
        if ch == "," and depth == 0:
            args.append(cur.strip(GO_SPACE))
            cur = ""
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        cur += ch
    if cur.strip(GO_SPACE):
        args.append(cur.strip(GO_SPACE))
    return f[:i].strip(GO_SPACE), args


def typed_vars(scheme, places):
    """A scheme's variables in an agent's or an action's place (Go's typedVars;
    validate.py's typed)."""
    out = {}
    for key in ("premises", "assumptions", "exceptions", "conclusions"):
        for f in scheme.get(key) or []:
            name, args = split_formula(f)
            for kind in ("agent", "action"):
                for i in places[kind].get(f"{name}/{len(args)}", []):
                    if i - 1 < len(args):
                        out.setdefault(args[i - 1], kind)
    return out


def case_canon(case):
    """Each action of the case record and each alias, to its action. An
    action or an alias that is an actor's id, empty, or given twice is refused,
    as Go's parseCase refuses it, so that the two measures never read one
    case two ways (validate.py checks the rest of the record)."""
    actors = {a.get("id") for a in case.get("actors") or [] if isinstance(a, dict)}
    canon = {}
    for a in case.get("actions") or []:
        x = a.get("id")
        if x in actors:
            raise SystemExit(f"case: {x!r} is an actor, so it cannot be an action")
        if not x or x in canon:
            raise SystemExit(f"case: the action {x!r} is empty or given twice")
        canon[x] = x
    for a in case.get("actions") or []:
        for al in a.get("aliases") or []:
            if al in actors:
                raise SystemExit(f"case: {al!r} is an actor, so it cannot be an alias of {a['id']}")
            if not al or al in canon:
                raise SystemExit(f"case: {al!r} is an action or an alias already, so it cannot be an alias of {a['id']}")
            canon[al] = a["id"]
    return canon


def canonical(S, case, schemes, places):
    """The annotations with each alias of the case's actions put back to its
    action where an action stands (Go's Case.CanonicalSet): in the binding of
    a variable in an action's place of the instance's scheme, and in an
    action's place of a formula: one positions.json types, or, in an
    instance's formulas, one where its scheme has an action variable, so that
    a binding and the formulas it fills are read alike; nested terms
    included. A goal or a consequence spelled like an alias keeps its name:
    read as the action, it would make two different annotations agree. A
    formula with nothing to put back is left as it is."""
    canon = case_canon(case)
    if not canon:
        return S

    def term(f, extra):
        g = f.strip(GO_SPACE)
        if g.startswith("¬"):
            y, changed = term(g[1:], extra)
            return ("¬" + y, True) if changed else (f, False)
        name, args = split_formula(g)
        if not args:
            return f, False
        key = f"{name}/{len(args)}"
        at = {i - 1 for i in places["action"].get(key, [])} | extra.get(key, set())
        changed = False
        for i, x in enumerate(args):
            if "(" in x:
                y, ch = term(x, extra)
                if ch:
                    args[i], changed = y, True
            elif i in at and canon.get(x, x) != x:
                args[i], changed = canon[x], True
        return (name + "(" + ",".join(args) + ")", True) if changed else (f, False)

    def scheme_of(ins):
        sc = ins.get("scheme")
        wid = sc.get("walton_id") if isinstance(sc, dict) else None
        return schemes.get(wid) if isinstance(wid, str) else None

    def action_places(s):
        """Go's schemeActionPlaces: the places of the scheme's formulas that
        hold one of its action variables, by predicate and arity."""
        acts = {v for v, kind in typed_vars(s, places).items() if kind == "action"}
        out = {}
        for key in ("premises", "assumptions", "exceptions", "conclusions"):
            for f in s.get(key) or []:
                name, args = split_formula(f)
                for i, a in enumerate(args):
                    if a in acts:
                        out.setdefault(f"{name}/{len(args)}", set()).add(i)
        return out

    def walk(v, key, extra):
        if isinstance(v, dict):
            acts = set()
            if "bindings" in v:
                s = scheme_of(v)
                acts = {x for x, kind in typed_vars(s, places).items() if kind == "action"} if s is not None else set()
                extra = action_places(s) if s is not None else {}
            out = {}
            for k, y in v.items():
                if k == "bindings" and isinstance(y, dict):
                    out[k] = {x: (canon.get(b, b) if isinstance(b, str) and x in acts else b) for x, b in y.items()}
                else:
                    out[k] = walk(y, k, extra)
            return out
        if isinstance(v, list):
            return [walk(y, key, extra) for y in v]
        if isinstance(v, str) and key == "formula":
            return term(v, extra)[0]
        return v
    return {k: walk(v, "", {}) for k, v in S.items()}


def kappa(pairs):
    """Cohen's kappa for a list of (a, b) labels; None if undefined."""
    n = len(pairs)
    if n == 0:
        return None
    po = sum(a == b for a, b in pairs) / n
    ca = collections.Counter(a for a, _ in pairs)
    cb = collections.Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb.get(k, 0) for k in ca) / (n * n)
    if pe == 1:
        return None  # chance agreement is 1: kappa is undefined
    return (po - pe) / (1 - pe)


def primary_instance(item):
    """The primary instance as Go's primary reads it (case TS10): the first instance that is an object
    whose primary is true (the boolean, not "true" or 1), else the first that is an object; None if none
    is (before, a later instance whose primary was "true" or 1 was taken, and an entry that is not an
    object, or instances that are a number, raised)."""
    insts = item.get("instances") if isinstance(item, dict) else None
    first = None
    for i in (insts if isinstance(insts, list) else []):
        if not isinstance(i, dict):
            continue
        if first is None:
            first = i
        if i.get("primary") is True:
            return i
    return first


def primary(item):
    p = primary_instance(item)
    return p if p is not None else {}


def get(m, k):
    """m[k] where m is an object, else None, as Go's FieldIn reads a field (case TS11: before, a role,
    target, evidence or scheme that is not an object raised)."""
    return m.get(k) if isinstance(m, dict) else None


def plain(v):
    """A plain field as both measures read it (case TS11): its text as written; any other value, an absent
    one, and "" are none (before, agreement.py kept a number as a number and wrote none for any value
    Python reads as false, and Go wrote any value with fmt.Sprint and an absent one as "")."""
    return v if isinstance(v, str) and v != "" else "none"


def scheme_id(item):
    """The primary instance's walton_id as written, as Go's FieldIn reads it (AG1, docs/annotation-records.md
    §11: Python's strip took off what Go keeps)."""
    return plain(get(get(primary(item), "scheme"), "walton_id"))


def fit(item):
    return plain(get(get(primary(item), "scheme"), "fit"))


def part_kind(part):
    """A target's part as both measures read it (case TS11): cut at its first ':' or '(' unless that is its
    first character, trimmed of Go's whitespace, its case kept; none if it is not a text or nothing is
    left. Before, agreement.py lowercased it, matched a prefix and read "argument" as "inference"."""
    if not isinstance(part, str):
        return "none"
    cuts = [j for j in (part.find(":"), part.find("(")) if j >= 0]
    if cuts and min(cuts) > 0:
        part = part[:min(cuts)]
    return part.strip(GO_SPACE) or "none"


def target(item):
    a = get(item.get("target"), "actual")
    return plain(get(a, "claim")), part_kind(get(a, "part"))  # {"unresolved": why} is no part: target_part says so


def round3(x):
    """x to three decimals as WAG's Go measure rounds it (round3): half away
    from zero, on the same floating-point steps, so that the two agree on a
    tie such as 27/48."""
    return int(x * 1000 + (-0.5 if x < 0 else 0.5)) / 1000


def text(v):
    """A claim ID as WAG's Go measure reads it: text, or else none."""
    return v if isinstance(v, str) else ""


def re_parented(item):
    """Whether the claim is re-parented: its actual target claim is not its
    Kialo parent (guidelines §5, item 1). Derived, as the guidelines say the
    tooling computes it: the item's own re_parented is not read. WAG's Go
    measure (annotate.FieldOf) derives it alike."""
    t = item.get("target")
    a = t.get("actual") if isinstance(t, dict) else None
    if not isinstance(a, dict) or not a:
        return False
    return text(a.get("claim")) != text(t.get("kialo_parent"))


def premises_of(item):
    """The primary's premises as the figures where the scheme agrees read them (case TS12): premises that
    are not a list are none, and a premise that is not an object is left out (before, either stopped the
    run with a traceback)."""
    ps = primary(item).get("premises")
    return [p for p in ps if isinstance(p, dict)] if isinstance(ps, list) else []


def bindings_of(item):
    """The primary's bindings for those figures: an object, else none (case TS12)."""
    b = primary(item).get("bindings")
    return b if isinstance(b, dict) else {}


def text_or(v, default):
    return v if isinstance(v, str) else default


def predicates(item):
    out = collections.Counter()
    for p in premises_of(item):
        f = text_or(p.get("formula"), "") or ""
        role = text_or(p.get("role"), "") or "premise"
        m = re.match(r"\s*(¬?)\s*([a-z_][A-Za-z0-9_]*)\s*\((.*)\)\s*$", f)
        if m:
            arity = len(split_args(m.group(3)))
            out[(role, m.group(1) + m.group(2) + "/" + str(arity))] += 1
        else:
            out[(role, f.strip())] += 1
    return out


def split_args(s):
    args, depth, cur = [], 0, ""
    for ch in s:
        if ch == "," and depth == 0:
            args.append(cur)
            cur = ""
            continue
        depth += ch == "("
        depth -= ch == ")"
        cur += ch
    if cur.strip():
        args.append(cur)
    return args


def words(v):
    return set(re.findall(r"[a-z0-9]+", str(v).lower())) - {"the", "a", "an", "of", "to", "in", "and", "is", "be", "would"}


def jaccard(a, b):
    if not a and not b:
        return 1.0
    inter = sum((a & b).values()) if isinstance(a, collections.Counter) else len(a & b)
    union = sum((a | b).values()) if isinstance(a, collections.Counter) else len(a | b)
    return inter / union if union else 1.0


def family_of(families):
    fam = collections.defaultdict(set)
    for f in families.get("families", []):
        for m in f.get("members", []):
            if m.get("scheme"):
                fam[m["scheme"]].add(f["id"])
    return fam


# The fields compared, each a function of an item (target_instance, target_instance_v2 and
# target_formula also of the annotator's own items, S, in which a target's instance is read).
FIELDS = {
    "scheme": scheme_id,
    "fit": fit,
    "role": lambda i: plain(get(i.get("role"), "kind")),
    "polarity": lambda i: plain(get(i.get("role"), "polarity")),
    "target_claim": lambda i: target(i)[0],
    "target_part": lambda i: UNRESOLVED if is_marker(get(get(i.get("target"), "actual"), "part"), "unresolved") else target(i)[1],
    "re_parented": re_parented,
    "evidence": lambda i: plain(get(i.get("evidence"), "status")),
    "cq": lambda i: question(i),
    "target_instance": lambda i, S: exact(i, "target_instance", S),
    "target_instance_v2": lambda i, S: exact(i, "target_instance_v2", S),
    "target_formula": lambda i, S: exact(i, "target_formula", S),
    "bindings": bindings,
    "instances": instances,
}

# D102: an item whose target formula or part is unresolved has no settled relation to its target, so
# its role, its question and its target's part, instance and formula are not compared: each is
# unresolved, left out and counted. Its scheme, fit, polarity and target claim are compared as before.
# An unresolved instance alone (a target claim not yet annotated) leaves only target_instance (and its
# structural version, target_instance_v2) out.
RELATION_FIELDS = ("role", "cq", "target_part", "target_instance", "target_instance_v2", "target_formula")


def relation_unsettled(item):
    """Whether the item's target leaves its relation unresolved (D102): its formula or its part is a
    marker {"unresolved": why}. A target that is not an object settles nothing (case A6), as in Go."""
    target = item.get("target")
    actual = target.get("actual") if isinstance(target, dict) else None
    return isinstance(actual, dict) and (is_marker(actual.get("formula"), "unresolved")
                                         or is_marker(actual.get("part"), "unresolved"))


def field_value(name, item, S):
    """The item's value for a field, UNRESOLVED where it is not compared."""
    if name in RELATION_FIELDS and relation_unsettled(item):
        return UNRESOLVED
    fn = FIELDS[name]
    return fn(item, S) if name in ("target_instance", "target_instance_v2", "target_formula") else fn(item)


# D115 (since 2026-11-29): a gold may list readings it accepts beside its own target
# (target.accepted; docs/annotation-records.md §6, §11). A target that matches a reading on its claim,
# part, instance and formula counts as matching the gold's own target, and its question is compared
# with that reading's.
READING_FIELDS = ("target_claim", "target_part", "target_instance", "target_formula")


def accepted_readings(item):
    """An item's accepted readings, each as the item with that reading for its target and the reading's
    question for its own (D115); an item without them has none. reading_for reads them on the gold's side
    only: an annotator gives one target, and cannot earn agreement by listing more, whatever its item carries
    (a model's reply may carry any key, an adjudication too)."""
    t = item.get("target")
    acc = t.get("accepted") if isinstance(t, dict) else None
    out = []
    for r in acc if isinstance(acc, list) else []:
        if not isinstance(r, dict):
            continue
        v = dict(item)
        v["target"] = {k: x for k, x in t.items() if k != "accepted"}
        v["target"]["actual"] = {k: r.get(k) for k in ("claim", "instance", "part", "formula")}
        if isinstance(item.get("role"), dict):
            v["role"] = dict(item["role"], cq=r.get("cq"))
        out.append(v)
    return out


def reading_for(item, S, other, T, gold=True):
    """The item as compared with other: when it is the gold's (gold, the file whose annotator is "gold", as
    validate.py reads it; the Go measure's side named gold), the first accepted reading that other's target
    matches on every target field (read in each one's own file); else the item itself."""
    if not gold:
        return item
    for v in accepted_readings(item):
        if all(field_value(f, v, S) == field_value(f, other, T) != UNRESOLVED for f in READING_FIELDS):
            return v
    return item


def read(path):
    """A JSON file read as Go reads it (case AN2): refused with one line, no traceback, where Go refuses it."""
    try:
        return go_load(path)
    except (OSError, ValueError) as e:
        sys.exit(f"{path}: {e}")


def is_gold(path):
    """Whether the annotation file is the gold's: its annotator is "gold" (validate.py's IS_GOLD)."""
    doc = read(path)
    return isinstance(doc, dict) and doc.get("annotator") == "gold"


def annotation_items(path):
    """An annotation file's items by claim, read as Go reads one (gojson.annotation_items; cases AN1, AN2)."""
    try:
        return gojson_items(read(path))
    except ValueError as e:
        sys.exit(f"{path}: {e}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--pilot")
    ap.add_argument("--families")
    ap.add_argument("--json")
    ap.add_argument("--assigned", help="items.json: all assigned claims, including missing replies")
    ap.add_argument("--case", help="case.json: read the aliases of its actions as the actions, where an action stands")
    args = ap.parse_args()
    A, B = annotation_items(args.a), annotation_items(args.b)
    if args.case:
        import yaml
        case = read(args.case)
        schemes = {s["id"]: s for s in yaml.safe_load(open(WALTON, encoding="utf-8"))["argument_schemes"]}
        places = json.load(open(POSITIONS, encoding="utf-8"))
        A, B = canonical(A, case, schemes, places), canonical(B, case, schemes, places)
    if args.assigned:  # an items.json, read as Go reads it, its items by their name as written
        doc = read(args.assigned)
        its = doc.get("items") if isinstance(doc, dict) else None
        if not isinstance(its, list) or not all(isinstance(i, dict) and isinstance(i.get("kialo_claim_id"), str) for i in its):
            sys.exit(f"{args.assigned}: its items are not a list of claims")
        assigned = [i["kialo_claim_id"] for i in its]
    else:
        assigned = list(dict.fromkeys([*A, *B]))
    if len(set(assigned)) != len(assigned):
        ap.error("assignment list contains duplicate claim IDs")
    ids = [k for k in assigned if k in A and k in B]
    fam = family_of(read(args.families)) if args.families else {}

    fields = FIELDS
    value = field_value
    report = {"items": len(ids), "fields": {}, "disagreements": collections.defaultdict(list)}
    report["coverage"] = {"assigned":len(assigned), "basis":"provided_assignment" if args.assigned else "observed_union", "annotated_A":sum(k in A for k in assigned), "annotated_B":sum(k in B for k in assigned), "both":len(ids), "neither":sum(k not in A and k not in B for k in assigned)}
    # An accepted reading of the gold (D115) is compared in its place where the other side matches it; an
    # annotator's own readings never are.
    gold_a, gold_b = is_gold(args.a), is_gold(args.b)
    EA = {k: reading_for(A[k], A, B[k], B, gold_a) for k in ids}
    EB = {k: reading_for(B[k], B, A[k], A, gold_b) for k in ids}
    for name in fields:
        every = [(value(name, EA[k], A), value(name, EB[k], B)) for k in ids]
        # An unresolved value is neither agreement nor disagreement: left out,
        # and counted (docs/annotation-records.md §11).
        keep = [(k, a, b) for k, (a, b) in zip(ids, every) if UNRESOLVED not in (a, b)]
        pairs = [(a, b) for _, a, b in keep]
        report["fields"][name] = {"agreement": round3(sum(a == b for a, b in pairs) / len(pairs)) if pairs else None,
                                  "kappa": None if kappa(pairs) is None else round3(kappa(pairs)),
                                  "unresolved": len(every) - len(keep)}
        report["fields"][name]["all_assigned_agreement"] = sum(a == b for a,b in pairs)/len(assigned) if assigned else None
        for k, a, b in keep:
            if a != b:
                report["disagreements"][name].append({"claim": k, "A": a, "B": b})

    # The scheme at the level of families.
    same_fam = 0
    for k in ids:
        a, b = scheme_id(A[k]), scheme_id(B[k])
        if a == b or (fam.get(a, set()) & fam.get(b, set())):
            same_fam += 1
    report["fields"]["scheme_family"] = {"agreement": round3(same_fam / len(ids)) if ids else None}

    # Premises and bindings where the scheme agrees.
    prem, bind, sup = [], [], []
    for k in ids:
        if scheme_id(A[k]) != scheme_id(B[k]) or scheme_id(A[k]) in ("none", "other"):
            continue
        prem.append(jaccard(predicates(A[k]), predicates(B[k])))
        ba, bb = bindings_of(A[k]), bindings_of(B[k])
        for v in set(ba) & set(bb):
            bind.append(jaccard(words(ba[v]), words(bb[v])))
        sup.append((sum(p.get("status") == "supplied" for p in premises_of(A[k])),
                    sum(p.get("status") == "supplied" for p in premises_of(B[k]))))
    report["same_scheme"] = {
        "items": len(prem),
        "premise_jaccard_mean": round3(sum(prem) / len(prem)) if prem else None,
        "binding_word_jaccard_mean": round3(sum(bind) / len(bind)) if bind else None,
        "supplied_premises_A_B": [sum(a for a, _ in sup), sum(b for _, b in sup)],
    }
    report["scheme_counts"] = {"A": collections.Counter(scheme_id(A[k]) for k in ids),
                               "B": collections.Counter(scheme_id(B[k]) for k in ids)}
    # The role as the agreement reads it: an unsettled relation's role is unresolved (D102, case A7).
    report["role_counts"] = {"A": collections.Counter(value("role", A[k], A) for k in ids),
                             "B": collections.Counter(value("role", B[k], B) for k in ids)}

    if args.pilot:
        P = annotation_items(args.pilot)
        pid = [k for k in ids if k in P]

        def pilot_scheme(i):
            s = i["scheme"]["id"]
            for wag, w in WAG_TO_WALTON.items():
                if s.startswith(wag):
                    return w
            m = re.match(r"walton\.yml (\w+)", s)
            if m:
                return m.group(1)
            return "new" if s.startswith("NEW") else "none"

        role_map = {"new_pro": "independent_pro"}
        out = {}
        for who, X in (("A", A), ("B", B)):
            sp = [(pilot_scheme(P[k]), scheme_id(X[k])) for k in pid]
            every = [(role_map.get(P[k]["role"]["kind"], P[k]["role"]["kind"]), value("role", X[k], X)) for k in pid]
            # An unsettled relation's role is left out and counted (D102, case A7).
            rp = [(a, b) for a, b in every if b != UNRESOLVED]
            out[who] = {"scheme_agreement": round3(sum(a == b for a, b in sp) / len(sp)) if sp else None,
                        "scheme_kappa": None if kappa(sp) is None else round3(kappa(sp)),
                        "role_agreement": round3(sum(a == b for a, b in rp) / len(rp)) if rp else None,
                        "role_unresolved": len(every) - len(rp)}
        out["items"] = len(pid)
        report["pilot"] = out

    text = json.dumps(report, indent=1, ensure_ascii=False, default=dict)
    if args.json:
        with open(args.json, "w") as f:
            f.write(text)
    print(text)


if __name__ == "__main__":
    sys.exit(main())
