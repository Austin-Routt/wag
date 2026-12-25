"""Write CHANGELOG.md from changes.json, the check reports and the notes below.

usage: python3 -I make_changelog.py OUTDIR
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proposals import PROPOSALS  # noqa: E402

ID_MAP = [
    ("popular_practise", "popular_practice", "misspelling ('practise' for the noun 'practice'); also the predicate"),
    ("epistemic_ignorence", "epistemic_ignorance", "misspelling"),
    ("treat", "threat", "misspelling; the title is Argument From Threat"),
    ("exeptional", "exceptional", "misspelling"),
    ("exeption_to_rule", "exception_to_rule", "misspelling"),
]
from edits import ID_MAP as _IDS  # noqa: E402

NEW_ID = dict(_IDS)
assert NEW_ID == {o: n for o, n, _ in ID_MAP}, "id map out of sync with edits.py"
CATS = ["syntax", "typo", "variable", "template", "repair — needs approval", "repair — owner decision",
        "addition — owner decision"]
OWNER = ("repair — owner decision", "addition — owner decision")


def term_preds(f):
    """name/arity of every compound or atom in a formula (outer ¬ and builtins skipped)."""
    out = []
    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\(|\)|,|¬|'[^']*'|\S", f)
    pos = 0  # recursive descent over the tokens

    def parse():
        nonlocal pos
        if pos < len(tokens) and tokens[pos] == "¬":
            pos += 1
            return parse()
        tok = tokens[pos]
        pos += 1
        if pos < len(tokens) and tokens[pos] == "(":
            pos += 1
            nargs = 0
            while True:
                parse()
                nargs += 1
                if tokens[pos] == ",":
                    pos += 1
                    continue
                pos += 1  # ')'
                break
            out.append(f"{tok}/{nargs}")
        elif re.match(r"[a-z]", tok):
            out.append(f"{tok}/0")
    try:
        parse()
    except (IndexError, KeyError):
        pass
    return out


def main(outdir):
    rows = json.load(open(os.path.join(outdir, "changes.json"), encoding="utf-8"))
    dump = json.load(open(os.path.join(outdir, "tools", "dump-clean.json"), encoding="utf-8"))
    reports = {}
    for k in ["original", "syntax-only", "clean", "proposals"]:
        p = os.path.join(outdir, "check", k + ".json")
        if os.path.exists(p):
            reports[k] = json.load(open(p, encoding="utf-8"))

    # predicate -> schemes using it (clean file); used specs
    users = collections.defaultdict(set)
    used_specs = set()
    for s in dump["schemes"]:
        for fld in ["premises", "assumptions", "exceptions", "conclusions"]:
            for f in s[fld] or []:
                for spec in term_preds(f):
                    users[spec.split("/")[0]].add(s["id"])
                    used_specs.add(spec)
    orphans = sorted(k for k in dump["language"] if k not in used_specs)

    L = []
    w = L.append
    w("# walton.yml cleanup: changelog")
    w("")
    nschemes = len(dump["schemes"])
    added = sorted({r["scheme"] for r in rows if r["category"].startswith("addition") and r["change"] == "insert after"
                    and r["scheme"] not in ("language",) and r["after"].lstrip().startswith("- id:")})
    # A scheme a decision removes (since 2026-12-24: rule, D026) has its "- id:" line deleted by an owner's op.
    removed = sorted({r["scheme_after"] for r in rows if r["category"] in OWNER and r["change"] == "delete"
                      and r["before"].strip() == "- id: " + r["scheme"]})
    changed = sorted({r["scheme_after"] for r in rows if r["category"] in OWNER and r["scheme"] != "language"}
                     - set(added) - set(removed))
    cleanp = os.path.join(outdir, "check", "walton.clean.yml")
    nlines = len(open(cleanp, encoding="utf-8").read().split("\n")) if os.path.exists(cleanp) else "?"
    w("Input: `walton.yml` from `walton-argumentation-schemes-for-carneades-4-master` (2068 lines, 111 schemes, "
      "SHA-256 `1976202ac6bd538526ea75488659ec9880641ec03534d6e098f6f6dd1bcc099c`). Output: `walton.yml` "
      f"({nlines} lines, after a 5-line notice of the modification that the licence asks for, `tools/header.txt`): "
      f"{111 - len(removed)} of the upstream 111 schemes, in the same order, {len(changed)} of them changed by the owner's "
      f"decisions ({', '.join('`' + c + '`' for c in changed)}); {len(removed)} removed by them "
      f"({', '.join('`' + r + '`' for r in removed)}: the first upstream scheme a decision removes, retired for its two "
      "forms, D026); and "
      f"{len(added)} added by them ({', '.join('`' + a + '`' for a in added)}); {nschemes} in all. "
      "See [Changes decided by the owner](#changes-decided-by-the-owner). "
      "Every edit below is also in `changes.json` and is produced by "
      "`tools/apply_edits.py` from the list in `tools/edits.py`; `check/run.sh` rebuilds everything. Line numbers are "
      "those of the original file.")
    w("")

    # ---- gate ---------------------------------------------------------------
    w("## Gate")
    w("")
    w("`check/main.go` (Go, the Carneades-4 at `carneades-4`, the repository's root), one process per file. Since "
      "2026-11-22 that is the schemes library's engine with WAG's fixes ([`CARNEADES_FORK.md`](../../../CARNEADES_FORK.md)). "
      "Check 1 also decodes with yaml.v2 `UnmarshalStrict`, which rejects unknown keys (`assumption:`) and duplicate keys. "
      "The engine's own import is now strict too. When it refuses a file, the check reads the file again leniently, as "
      "the engine before 2026-11-22 did (a duplicate key keeps its last value, an unknown field is dropped), so that "
      "checks 2–4 and the semantic diff still run; the import error stays in the report.")
    w("")
    w("| | original | syntax fixes only | **cleaned** | cleaned + 1 proposal (not applied) |")
    w("|---|---|---|---|---|")

    def import_cell(r):
        e = r.get("yaml_error") or r.get("import_error")
        if not e:
            return "none"
        return " ".join(e.split())[:45] + ("…; read leniently" if r.get("lenient_import") else "")

    def cell(r, f):
        return f(r) if r else "–"
    R = [reports.get(k) for k in ["original", "syntax-only", "clean", "proposals"]]
    lines = [
        ("1 YAML / import error", import_cell),
        ("1 strict-decode errors", lambda r: str(len(r["strict_errors"]))),
        ("1 stderr during import", lambda r: "yes" if r["import_stderr"] else "none"),
        ("2 validator problems (before / after instantiation)", lambda r: f"{len(r['validator_before_instantiation'])} / {len(r['validator_after_instantiation'])}" if r["schemes"] else "–"),
        ("3 schemes failing InstantiateScheme checks", lambda r: f"{sum(1 for s in r['scheme_results'] or [] if not s['pass'])} of {r['schemes']}" if r["schemes"] else "–"),
        ("4 language problems", lambda r: str(len(r["language_problems"])) if r["schemes"] else "–"),
        ("schemes passing checks 2–4", lambda r: f"{r['schemes'] - len(r.get('scheme_failures') or {})} of {r['schemes']}" if r["schemes"] else "–"),
        ("**GATE**", lambda r: "**PASS**" if r["pass"] else "**FAIL**"),
    ]
    for name, f in lines:
        w("| " + name + " | " + " | ".join(cell(r, f) for r in R) + " |")
    w("")
    syn = reports.get("syntax-only") or {}
    nres = sum(1 for x in syn.get("validator_before_instantiation") or [] if "a reserved name" in x)
    w("(The validator count before instantiation for the syntax-only file includes one entry for the term-parser errors "
      f"printed to stderr, and {nres} for the reserved names `is` (D084) and `true` (repaired by the cleaning), which the "
      f"engine's validator has reported since 2026-11-22; the audit's 137 is the same list without these {nres + 1}.)")
    w("")
    clean = reports.get("clean")
    if clean and not clean["pass"]:
        nfail = len(clean.get("scheme_failures") or {})
        if sorted(clean.get("scheme_failures") or {}) != ["ad_hominem"]:
            raise SystemExit("make_changelog.py: the schemes that fail the validator are not the one this text names: "
                             + ", ".join(sorted(clean.get("scheme_failures") or {})))
        w(f"**The cleaned file does not pass the whole gate.** Checks 1, 3 and 4 pass for all {nschemes} schemes, and check 2 "
          f"passes for {nschemes - nfail}. One fails one validator rule only: every variable must occur in a premise. In "
          "`ad_hominem`, a variable "
          "occurs only in the conclusion or an exception. Fixing that means adding or changing a premise, "
          "which the rules for this cleanup forbid. See [Schemes that cannot pass without a change of meaning]"
          "(#schemes-that-cannot-pass-without-a-change-of-meaning). D084 renamed the reserved predicate `is/2` to `is_a/2` "
          "in `group_2`, `rule_physical_world_1` and the language key, preserving the template and argument order. "
          "The engine reported three related reserved-name problems before this migration; they are now gone. "
          "The scheme still instantiates correctly (check 3), and WAG's loader does not "
          "run the validator. `regulative_rule` failed the same rule until 2026-12-24, when decision D105 (proposal "
          "D019-D020-D024-D026) gave its agent a premise of its own, `addressee_of(A,X)`.")
        w("")
    w("WAG's own lint (`wag-cli --lint --data DIR`, with the cleaned file as `schemes/core.yml` and a copy of WAG's NASCQ data) "
      "reports **0 errors and 1 warning** for the cleaned file. The warning is `no template for ¬/1`: WAG's convention is a "
      "`¬p/n` key per negated predicate, and without one a negation reads \"it is not the case that …\". "
      "WAG's lint no longer loads the syntax-only file, since the engine's import became strict (`check/wag-lint-syntax-only.txt`; "
      "before 2026-11-22 it reported 58 language findings). Its NASCQ findings come from "
      "WAG's data, which targets `core.yml`, and are not about this file.")
    w("")
    w("`check/semantic-diff.txt` compares what Carneades loads from the syntax-only file and from the cleaned file, "
      "after the renames below. The only scheme-level differences are the syntax fixes that restore a dropped formula "
      "(`popular_opinion`, `verbal_classification_arbitrariness`), the two formulas that lose the space before their "
      "bracket (`from_model`'s `carry_out_act(A,X)` and `abductive_backward`'s `data_account(A1,D)`, D154: Carneades' "
      "parser accepts the space, and the dumps give each formula as written), the three variable declarations, the four "
      "D081 repairs accepted under delegated authority, and the owner's decisions (below; the added schemes and the "
      "removed one, `rule`, are listed, not compared). The six "
      "primed-variable schemes are identical apart from the variable names.")
    w("")

    # ---- diff size ----------------------------------------------------------
    w("## Diff size")
    w("")
    by_cat_rows = collections.Counter(r["category"] for r in rows)
    by_cat_lines = {c: len({r["line"] for r in rows if r["category"] == c}) for c in CATS}
    all_lines = {r["line"] for r in rows}
    diffp = os.path.join(outdir, "walton.diff")
    minus = plus = 0
    if os.path.exists(diffp):
        for l in open(diffp, encoding="utf-8"):
            if l.startswith("-") and not l.startswith("---"):
                minus += 1
            elif l.startswith("+") and not l.startswith("+++"):
                plus += 1
    w("| category | recorded edits | original lines touched |")
    w("|---|---|---|")
    for c in CATS:
        w(f"| {c} | {by_cat_rows.get(c, 0)} | {by_cat_lines[c]} |")
    w(f"| **total** | **{len(rows)}** | **{len(all_lines)}** distinct lines (a line can carry edits of several categories) |")
    w("")
    ndel = sum(1 for r in rows if r["change"] == "delete")
    nins = sum(1 for r in rows if r["change"] == "insert after" and r["category"] not in OWNER)
    nadd = sum(1 for r in rows if r["category"] in OWNER)
    w(f"Unified diff against the original (`walton.diff`): {minus} lines removed, {plus} added. That is "
      f"{minus - ndel} lines changed in place, {ndel} deleted (the duplicate keys `biased/1` and `good/1`, `posible/1`, "
      f"`both_properties/3` with its only use (D014), the conclusion that was listed as a premise, `rule`'s twelve lines "
      f"(D026) and `excuse/0` (D105)), {nins} inserted (the templates `cannot_present_sametime/3` "
      f"and `data_set/2`, and the five lines of `abduction`'s `meta` block, D154); {nadd} of the recorded edits are authorized decisions "
      "(including the D081 conclusion move, below).")
    w("")
    kinds = collections.Counter()
    for r in rows:
        if r["category"] != "typo":
            continue
        why = r["reason"]
        k = ("template words" if why.startswith("template word") else
             "predicate names (incl. 1 key deleted)" if why.startswith(("misspelled predicate", "'posible'")) else
             "scheme ids" if why.startswith("scheme id") else
             "titles" if why.startswith("title") else
             "sources" if why.startswith("source") else "other")
        kinds[k] += 1
    meta_lines = sum(1 for r in rows if r["category"] == "typo" and r["change"] == "insert after"
                     and r["reason"].startswith("title"))
    w("Typo edits by kind: " + ", ".join(f"{k} {v}" for k, v in kinds.most_common()) + ". "
      "The `popular_practise` rename also renames the scheme id (counted under predicate names). "
      f"The titles count includes the {meta_lines} lines inserted for `abduction`'s `meta` block (D154): its key, its "
      "title, and its source's key and two lines.")
    w("")

    # ---- the owner's decisions --------------------------------------------------
    w("## Changes decided by the owner")
    w("")
    w("These change what schemes say, add one, or apply an authorized vocabulary migration. Earlier decisions were "
      "made by the owner on the date given. D081 was independently reviewed by an AI reviewer against the supplied book "
      "under the owner's delegated decision authority, not by a human annotator; its scoped repairs are described below. "
      "`tools/edits.py` records authorized choices as \"repair — owner decision\" and \"addition — owner decision\". "
      "Those category names do not claim that the owner personally checked every source page.")
    w("")
    w("| scheme | change | decided | why |")
    w("|---|---|---|---|")
    w("| `negative_consequences_reasoning` (new) | added from `A_reasoning/3_practical-reasoning.yml`, lines 511–524, a "
      "second block with the id `negative_consequences`; variables `[A,B]`; conclusion `¬should_be_performed(A)` in place "
      "of the block's `not_bring_about(A)`; exception `other_consequences(A)` | 2026-10-22 | It formalizes compendium "
      "33.3, Reasoning from Negative Consequences, which had no scheme: the master keeps only the first block of a "
      "duplicated id. The new id avoids the clash. `not_bring_about` is threat's predicate and meets no other consequence "
      "scheme, so the arguments could not rebut one another. Its two templates are in our own words, because the "
      "category file's repeat the book's premises. |")
    w("| `whole_into_parts` (new) | added from `A_reasoning/2_inductive-reasoning.yml`, under its upstream id | 2026-10-22 | "
      "It formalizes compendium 10.2, Division of the Whole into its Parts, which `walton.yml` lacked. Its formulas follow "
      "the book as printed (three parts stand for the book's n; only the positive reading). Its four templates are in "
      "our own words, because the category file's repeat the book. |")
    w("| `full_slippery_slope` (new) | added from `A_reasoning/5_casual-reasoning.yml`, under its upstream id; source filled "
      "in; `accept_all_steps` and `led_to_step` given the arguments `(C0,C2)` | 2026-10-22 | It formalizes compendium 53, "
      "the Full Slippery Slope Argument, which `walton.yml` lacked. The category file's source is empty, so the "
      "compendium's reference is used. Its two 0-ary atoms are about the series of cases at hand, and a 0-ary atom is "
      "one statement for every instance (\"0-ary atoms\", below). Its five templates are in our own words. |")
    w("| `precedent_slippery_slope` (new) | written for WAG: premises `claimed_exception(C0,R)`, `sets_precedent(C0,C1,R)`, "
      "`precedent_chain(C1,Cn,R)`, `intolerable_exception(Cn,R)`; conclusion `¬case_exception(C0)` | 2026-10-22 | It "
      "formalizes compendium 50, the Precedent Slippery Slope Argument, which no upstream file formalizes. One formula per "
      "printed premise, with the Related Cases Premise split into the first pair and the chain so that the book's CQ1 and "
      "CQ2 each have one. The intolerable case is taken to be the end of the series, Cn, as a slippery slope needs; the "
      "book prints C0 there and in CQ3 (the compendium, p. 340; the ch. 3 scan, p. 116, is unclear but looks the same), "
      "which can also be read as \"treating C0 as an exception would be intolerable because of where it leads\", a "
      "reason the chain premises then carry. A verifier with the book should confirm the reading. The conclusion negates `case_exception`, the premise of the "
      "argument for an exceptional case (`exceptional`), so that the slope meets the argument it counters (p. 117). Its "
      "templates are our own. |")
    w("| `cause_to_effect_modal` (new) | written for WAG: premises `may_occur(E1)`, `causes(E1,E2)`; exception "
      "`interference(E1)`; conclusion `may_occur(E2)` | 2026-10-22 | The modal cause to effect of audit N8. Compendium 28 "
      "has a weak reading beside the strong one (the cause occurs or might; the effect will or might follow); "
      "`cause_to_effect` formalizes only the strong reading and asserts that the cause has occurred, so the causal step of a policy not yet adopted had no scheme. It "
      "keeps `cause_to_effect`'s causal premise and exception, so the book's three questions target the same formulas, and "
      "uses `may_occur` for both the cause and the effect, so that hypothetical steps chain. The causal premise is not "
      "weakened, though the book's weak reading has a weak generalization too; the catalogue records that as open. Its "
      "template is our own. Its exception, with `cause_to_effect`'s, was replaced on 2026-11-27 by "
      "`interference(E1,E2)` (D040, D071, D097; below). |")
    w("| `positive_consequences`, `negative_consequences` | exception `other_consequences(A)` added; the template "
      "`other_consequences/1` rewritten | 2026-10-22 | The book's question about other, opposite consequences (33/CQ3) is "
      "printed for all of 33.1–33.4; `walton.yml` had its formula only in `negative_consequences_prudential` (33.4). An "
      "exception that holds defeats the argument whatever the weights, so the template now says that the opposite "
      "consequences outweigh the ones cited (it had said only that some exist, ungrammatically). Replaced on 2026-10-23 "
      "by the sided exceptions of D055 (below). |")
    w("| `slippery_slope_base_case` | conclusion `negative_consequences(A)` → `¬should_be_performed(A)` | 2026-10-22 | "
      "No other scheme uses `negative_consequences(A)`, so a slippery slope never met the consequence and practical "
      "reasoning schemes; the book's conclusion (49) is that the first step should not be taken. |")
    w("| `slippery_slope_base_case`, `slippery_slope_inductive_step` | source year 1999 → 1992 | 2026-10-22 | The "
      "book's compendium cites the same pages (49, pp. 93, 95) as 1992, as do `walton.yml`'s three other citations of the "
      "same book, and booksellers' listings date the Vale Press edition 1992. The book's ch. 4 (p. 114) cites p. 93, for "
      "gradualism, as \"Walton, 1999\"; its reference list, not checked, may give that as another work. |")
    w("| `negative_value` | conclusion `reason_retaining_goal(V,G)` → `reason_retracting_goal(V,G)` (new template); the "
      "`negative_affects/3` template rewritten | 2026-10-22 | Both said the opposite of the book's 19.2: the conclusion "
      "was copied from `positive_value`, and the template said a bad value supports commitment to the goal. Both "
      "templates are in our own words. |")
    w("| `analogy` | variables `[A,C]` → `[P1,P2,C1,C2]`; premises `similar_to(C1,C2)`, `in_case(P1,C1)`, "
      "`corresponds(P1,P2)` (new template); conclusion `P2`; exception `difference_against(C1,C2,P2)` (new template) in "
      "place of `relevant_differences(C)`; `more_on_point(A,C)` removed | 2026-10-22 | Decision D001 (audit N12; WAG's "
      "proposal D001-D028-D029, version 3, after two independent reviews). The book's scheme 7 uses one letter for a claim "
      "made relative to each case; with one proposition, the premise asserted the target's claim of the source case, false "
      "whenever the two claims differ. The difference exception names the claim and tells against it, so it defeats only "
      "the argument it is about. The book's CQ3, a case like the source in which the claim failed, is a counter-analogy "
      "that rebuts the conclusion, so it needs no formula. |")
    w("| `practical_analogy_positive`, `practical_analogy_negative` | variables `[A1,A2,X]` → `[A1,A2,X1,X2]`; premises "
      "`right_to_do(A1,X1)` or `wrong_to_do(A1,X1)`, `similar_to(A1,A2)`, `corresponds(X1,X2)`; conclusion "
      "`should_be_performed(X2)` or `¬should_be_performed(X2)` in place of `carry_out_right(A2,X)` and "
      "`carry_out_wrong(A2,X)`; exception `difference_against(A1,A2,X2)` or `difference_for(A1,A2,X2)` (new templates); "
      "`right_to_do/2` and `wrong_to_do/2` rewritten | 2026-10-22 | Decisions D028 and D029, with D001. The book's 8.1 and "
      "8.2 use one action letter made relative to each situation. The old conclusions met no other scheme; now the two "
      "rebut each other and meet the practical schemes about the same action. The book prints no questions for them; the "
      "sided exception lets a difference against one side leave the other standing when both argue from one past "
      "situation. The templates are in our own words. |")
    w("| `positive_consequences`, `negative_consequences`, `negative_consequences_reasoning`, "
      "`negative_consequences_prudential` | exception `other_consequences(A)` (or `(X)`) → `bad_outweighs(A,G)`, "
      "`good_outweighs(A,G)`, `good_outweighs(A,B)` and `bad_outweighs(X,C)` (new templates); in "
      "`negative_consequences_prudential`, assumption `strongly_occur(X)` → `strongly_occur(X,C)` (new template) and "
      "conclusion `prudential(X)` → `should_be_performed(X)` | 2026-10-23 | Decisions D055 and D059 (WAG's proposal "
      "D055-D059, version 5, after four independent reviews and a final check). The one exception for the book's "
      "33/CQ3 was shared by the arguments for and against an action, so one argument that opposite consequences "
      "outweigh defeated every consequence argument about the action, on both sides. Each scheme now has an exception "
      "on its own side that names the consequence it cites, and so defeats only the argument it is about. The "
      "prudential form's likelihood assumption names the consequence too, and its conclusion meets the practical "
      "schemes about X. `other_consequences/1`, `prudential/1` and `strongly_occur/1` are left as orphan templates. "
      "The templates are in our own words. |")
    w("| `practical_reasoning1`, `practical_reasoning2` | variable P; premise `goal_of_agent(P,G)` (new template); "
      "assumptions `possible(A)` → `possible_bring_about(P,A)` and, in `practical_reasoning2`, `possible(G)` → "
      "`possible_goal(G)`; exceptions `bring_about_more_effectively`, `realize_more_effectively` and "
      "`promote_more_effectively` take the agent P (new templates), `side_effects(A,S1)` → `bad_outweighs(A,G)`, and "
      "`incompatible_goal(G)` → `incompatible_goal(P,G)` (new template; added to `practical_reasoning1`) | 2026-11-24 | "
      "Decisions D004, D005, D070, D088, D089 and D091 (WAG's proposal D004-D075, version 3, after two independent "
      "reviews). The book's practical reasoning is an agent's, but no formula stated the goal or whose it was, so the "
      "questions about other goals, possibility and better means could not say whose. The goal's possibility and the "
      "agent's are two claims. Any side effect, however small, defeated the argument; the exception is now the claim "
      "that the bad consequences outweigh the goal, D055's formula, and a plain side effect is a rebuttal. The "
      "templates are in our own words, and the replaced ones are left as orphans. |")
    w("| `practical_inference` | variable P; premise `have_goal(G)` → `goal_of_agent(P,G)`; assumption "
      "`possible_action(A)` → `possible_bring_about(P,A)`; exceptions `other_goals_conflict(G)` → "
      "`incompatible_goal(P,G)`, `more_efficient_alternative_actions(A,G)` → `realize_more_effectively(P,G,A)`, "
      "`incompatible_consequences(A,G)` → `bad_outweighs(A,G)` and `incompatible_consequences(P,A,G)` (new template); "
      "conclusion `carry_out_action(A)` → `should_be_performed(A)` | 2026-11-24 | Decisions D063 and D091 (the same "
      "proposal). Its conclusion met no practical scheme. It takes practical reasoning's goal premise and exceptions, "
      "and keeps its own objection, that the action works against its goal, stated of the agent. |")
    w("| `practical_necessary_condition`, `practical_sufficient_condition` | variables `[X,A,A2,P]` → `[X,G,P,S]`; "
      "the premises state the agent P, the set of means S and the goal G (`goal_of_agent(P,G)`, "
      "`alternative_action(P,S,G)` or `alternative_action_sufficient(P,S,G)`, `necessary_action(P,X,S,G)` or "
      "`sufficient_action(P,X,S,G)`, `practicality_action(P,X)`, `more_acceptable_bringing(P,G,X)`); assumptions "
      "`possible_goal(G)`, `acceptable_action(P,X)`, `possible_bring_about(P,X)`; exceptions "
      "`realize_more_effectively(P,G,X)`, in the necessary scheme `goal_achievable_without_any(P,G,S)`, "
      "`bad_outweighs(X,G)` and `incompatible_goal(P,G)`; conclusion `bringing_about_action(X)` → "
      "`should_be_performed(X)`; new templates | 2026-11-24 | Decisions D030, D090, D004, D063 and D091 (the same "
      "proposal). The agent and the other goal A2 were in no premise, so the validator failed both schemes, and "
      "`possible_action(A)` was about the goal. The sufficient scheme's alternatives premise repeated the necessary "
      "one, where the book's ch. 3 (p. 96) says each means would be enough. Read as a best choice, a strictly better "
      "means defeats the recommendation, and the necessary scheme's own objection is that the goal can be reached "
      "without any means of the set. The conclusion now meets the practical schemes about X. |")
    w("| `bad_outweighs_good`, `good_outweighs_bad` (new) | written for WAG: premises `brings_about(A,H)`, `bad(H)` "
      "or `good(H)`, `matters_more(H,G)` (new template); conclusion `bad_outweighs(A,G)` or `good_outweighs(A,G)` | "
      "2026-11-24 | Decisions D064 and D075 (candidate C003; the same proposal). Answer schemes: each concludes a "
      "consequence scheme's sided exception (D055) from a consequence of the other sign that matters more, so that "
      "the weighing is an argument that can itself be questioned. `bad_outweighs_good` is also practical reasoning's "
      "side effect that outweighs the goal (D070). After Walton, The New Dialectic (1998), pp. 159, 170; not in the "
      "compendium. |")
    w("| `better_means` (new) | written for WAG: premises `goal_of_agent(P,G)`, `possible_bring_about(P,A2)`, "
      "`brings_about(A2,G)`, `more_effective_means(P,A2,G,A)` (new template); conclusion "
      "`realize_more_effectively(P,G,A)` | 2026-11-24 | Decisions D075 and D089 (the same proposal). The answer scheme for "
      "another means that does better, more surely, sooner or at lower cost, for the same agent and goal, which the "
      "agent can take. After the book's questions on other means (22.1, 22.4; ch. 3, p. 96); not in the compendium. |")
    w("| `positive_consequences`, `negative_consequences`, `negative_consequences_prudential` | exceptions added: "
      "`too_slight(A,G)` and `gain_discounted_by_bearer(A,G)` to `positive_consequences`, `too_slight(A,G)` and "
      "`harm_discounted_by_bearer(A,G)` to `negative_consequences`, `fails_to_avert(X,C)` to "
      "`negative_consequences_prudential` (new templates) | 2026-11-25 | Decisions D065, D069 and D053 (WAG's "
      "proposal D008-D074, version 5 as amended, after independent reviews, with the owner's declarations under "
      "D053). The consequence schemes had no exception for a consequence too slight to count, or one that counts "
      "for less because of who bears it, and the prudential form had none for an action that would not avert the "
      "harm. `too_slight` is shared by the arguments for and against the action that cite the same consequence: the "
      "owner declared it neutral as to polarity, with its scope (D053). Who bears a consequence is not neutral, so "
      "the bearer exceptions are sided, one on each side. `negative_consequences_reasoning` (33.3) is unchanged. "
      "The templates are in our own words. |")
    w("| `positive_consequences_modal`, `negative_consequences_modal` (new) | written for WAG: premises "
      "`may_bring_about(A,G)` (new template) and `good(G)` or `bad(G)`; the exceptions of the categorical scheme of "
      "the same side; conclusion `may_be_worth_performing(A,G)` or `may_be_unwise_to_perform(A,G)` (new templates) "
      "| 2026-11-25 | Decision D008 (the same proposal). A claim that an action may bring about a consequence could "
      "only be coded with `brings_about(A,G)`, which asserts more than the claim does. The modal variants assert "
      "the possibility only, and they conclude no recommendation: a bridge carries them to it. After the "
      "compendium's 33.1 and 33.2. |")
    w("| `bridge_from_possible_good`, `bridge_from_possible_harm` (new) | written for WAG: premises the modal "
      "variant's conclusion and `matters_to_decision(A,G)`; exception `worth_finding_out_first(A,G)`; conclusion "
      "`should_be_performed(A)` or `¬should_be_performed(A)` (new templates) | 2026-11-25 | Decisions D008 and D053 "
      "(the same proposal; the owner declared the exception neutral as to polarity, with its scope, after the "
      "review of version 5 as amended). A possibility reaches the recommendation only through an explicit warrant: "
      "its arguer supports the premise that the chance matters to the decision, given what G would be, and the "
      "bridge has an exception of its own, that it is worth finding out first whether A would bring about G, so "
      "that until then the possibility does not count. The exception takes the bridge away, not the decision. The "
      "bridge is an entry condition, not a weight. On the pattern of decisions D011 and D063; not in the "
      "compendium. |")
    w("| `harm_reduction` (new) | written for WAG: premises `happens_anyway(A,E)` and "
      "`less_harmful_per_occurrence(A,E)`; exceptions `preventable_otherwise(A,E)` and `no_net_reduction(A,E)`; "
      "conclusion `should_be_performed(A)` (new templates) | 2026-11-25 | Decision D072 (the same proposal; "
      "candidate C022). That E happens whether or not A is done, and that A makes each occurrence less harmful, had "
      "no scheme: it is not the prudential form (33.4), since E happens anyway, nor a weighing of consequences. The "
      "form that steers what is coming anyway is not covered. Not in the compendium. |")
    w("| `fear`, `danger`, `threat`, `ad_baculum`, `pragmatic_alternative`, `appeal_to_vanity_ad_populum` | "
      "conclusions `should_be_performed(X)` (fear, ad_baculum, pragmatic_alternative with A, the appeal to vanity) "
      "or `¬should_be_performed(X)` (danger, threat), for `ought_to_bring_about`, `should_not(Y)`, "
      "`not_bring_about`, `do_other` and `carry_out_action`; threat's premises `cited_bad_consequences(X,C)` and "
      "`position_to_bring_about(C)`, and `assert_bad(X,C)`'s template printing C first (indexed) | 2026-11-26 | "
      "Decisions D063, D060 and D062 (WAG's proposal D022-D093, after an independent review). Each recommends an "
      "action to the one addressed but concluded a predicate no other scheme concluded or used, so in the engine an "
      "appeal to fear for an action never met an argument from negative consequences against it; Walton reads these "
      "forms as species of argument from consequences, whose conclusion is a practical ought (Scare Tactics, 2000, "
      "pp. 140-143, 173, 191). Threat put the action where the threatened consequence belongs, and danger concluded "
      "about the danger, not the action (2008, pp. 333-334). The old conclusion templates are kept as orphans. |")
    w("| `practical_goal`, `two_person_practical`, `waste`, `end_and_means_1` | `practical_goal`: goal premise "
      "`goal_of_agent(P,G)`, exceptions `realize_more_effectively(P,G,X)`, `incompatible_goal(P,G)`, "
      "`bad_outweighs(X,G)`; `two_person_practical`: conclusion `should_do(A,Y)`, assumption "
      "`possible_bring_about(A,Y)`, exceptions `realize_more_effectively(A,X,Y)`, `incompatible_goal(A,X)`, "
      "`bad_outweighs(Y,X)`; `waste`: assumption `possible_goal(X)`, exception "
      "`reassessment_against_continuing(A,X)`; `end_and_means_1`: exception `means_bad_outweighs(X,Y)` | 2026-11-26 "
      "| Decisions D023, D033, D063 and D093 (the same proposal). The argument from goal borrows practical "
      "reasoning's questions in its formulas (D023); two-person practical reasoning asks four of the book's five "
      "questions in them, the fifth keeping no formula, where its exceptions named the advisor for the action and "
      "left the means out (D093); waste's second question is the critic's exception (D033) and its assumption a "
      "goal's possibility; end and means borrows the consequences' question of the opposite value, in a formula of "
      "its own, since a means may be a state (D023). |")
    w("| `sunk_costs_precommitment`, `end_and_means_bad`, `end_and_means_less_bad` (new) | the commitment form of "
      "sunk costs: premises `choice_at(T2,A)` and `precommitted(P,A,T1,T2)`, conclusion `should_do(P,A)`; the "
      "negative and graded readings of 22.6.1: `means_to_end(X,Y)`, `bad(Y)`, so `bad(X)`, with the exception "
      "`means_good_outweighs(X,Y)`; and `means_to_end(X,Y)`, `good(Y)`, `bad(X)`, so `less_bad_as_means(X,Y)` (new "
      "templates) | 2026-11-26 | Decisions D031 and D022, with D093's borrowed question for the negative reading "
      "(the same proposal). As the schemes library has them; 25 and 22.6.1 in the compendium (2008, pp. 135-136, "
      "325-327; Walton 2002, pp. 488-491). |")
    w("| `bridge_from_agent`, `bridge_from_continuing` (new) | written for WAG: premises `should_do(P,A)` and "
      "`deliberating_agent(P,A)`; and `ought_to_continue(P,G)`, `continues_trying(A,G)` and "
      "`deliberating_agent(P,A)`, with the assumption `possible_bring_about(P,A)` and the exceptions "
      "`realize_more_effectively(P,G,A)` and `bad_outweighs(A,G)`; conclusion `should_be_performed(A)` (new "
      "templates) | 2026-11-26 | Decisions D063 and D093 (the same proposal). A conclusion that names an agent "
      "reaches the recommendation only when the decision is that agent's, a premise its arguer supports, for the "
      "exception D063's text names (an exception nobody raises would let an agent nobody checked pass); continuing "
      "binds to an action that continues the effort, a means for the goal, which practical reasoning's questions "
      "test. Not in the compendium. |")
    w("| `finding_out_first` (new) | written for WAG: premises `settles_whether(I,A,G)`, `done_in_time(I,A)` and "
      "`worth_its_costs(I,A,G)`; conclusion `worth_finding_out_first(A,G)` (new templates) | 2026-11-26 | Decision "
      "D095 (3), taken by the owner (WAG's proposal D095, version 2, after an independent review). The answer "
      "scheme for the bridges' exception: it concludes the exception from the conditions of the owner's "
      "declaration under D053, that an investigation I would settle whether A brings about G, reliably enough, "
      "before the decision on A must be taken, at a cost and risk worth bearing, so that the game can tell a "
      "made-out answer from a bare claim of knowability. No premise makes the decision wait. After Walton, The "
      "New Dialectic (1998), p. 203, and Fundamentals of Critical Argumentation (2006), p. 85; not in the "
      "compendium. |")
    w("| `cause_to_effect`, `cause_to_effect_modal` | exception `interference(E1)` → `interference(E1,E2)`; the "
      "template `interference/1` replaced by `interference/2`; `cause_to_effect`'s source names the book's entry 28 "
      "(p. 328) and the reference it prints | 2026-11-27 | Decisions D071 (2026-11-22) and D097 (2026-11-27), "
      "and D040 (WAG's proposal D040-D071-D097, version 2, after an independent review). A formula with the cause "
      "alone was shared by every causal step from that cause, and in Carneades an exception that holds undercuts "
      "every argument that lists it: an answer that blocked one effect blocked the steps to all the others. The "
      "exception names the effect it blocks; the template says that another causal factor in the case keeps, or "
      "would keep, the cause from bringing about the effect. |")
    w("| `division_generic` | premise `all_parts_property(A,P)` → `has_property(A,P)`; conclusion `has_property(A,P)` → "
      "`all_parts_property(A,P)`; assumption `all_parts_has(A,P)` → `divisionally_hereditary(A,P)` (new template); the "
      "template `has_property/2` loses its \"Therefore,\" | 2026-12-06 | Decision D042 (2026-11-22), applied with D154 "
      "(2026-12-06), which the owner decided after the reviews of wave 0 (WAG's proposal D042-D154). `division_generic` was "
      "a copy of `composition_generic`, from the parts to the whole, the registry's one tolerated error. Division runs "
      "from the whole to its parts (the compendium's 10.1, p. 317; its cited source, Woods and Walton 1982, pp. 206–208): "
      "composition's two statements the other way round (p. 208), with an assumption of its own, that the property passes "
      "from the whole to each of its parts (its divisional heredity, p. 207), which 10.1's question asks about. "
      "`has_property(A,P)` is now a premise as well as a conclusion, so its template no longer opens with a conclusion's "
      "\"Therefore,\". The new template is in our own words. |")
    w("| `defeasible_modus_ponens`, `established_rule`, `regulative_rule`, `exceptional`, `precedent_slippery_slope`; "
      "`established_rule_actor`, `rule_evaluative`, `rule_prescriptive`, `bridge_from_exceptional_case` (new); `rule` "
      "(removed) | defeasible modus ponens: premise `implies(A,B)` → `defeasibly_implies(A,B)`, exception "
      "`rule_excepted(A,B)`; the established rule: exceptions `conflicting_or_overriding_rule(R,C)` and "
      "`rule_exception_or_excuse(R,C)`; the regulative rule: premise `addressee_of(A,X)`, exception `excuse` → "
      "`excuse_or_overriding_duty(A,X)`; the exceptional case: variables `[A,X]` → `[R,X]`, `rule_can_waived(X)` → "
      "`waivable_for_exceptions(R)`, `case_exception(A)` → `case_exception(R,X)`, the duplicated assumption "
      "`case_exception(A)` → `exception_backed(R,X)`, conclusion `rule_waived(R,X)`, source p. 148 → p. 147; the "
      "precedent slope: conclusion `¬case_exception(C0)` → `¬case_exception(R,C0)`; `rule` retired for its evaluative "
      "and prescriptive forms; the established rule's actor and action form and the bridge from an exceptional case "
      "added; templates: eighteen added, `applicable/1`, `do_obligator/0` and `obligatory/1` reworded, `excuse/0` "
      "removed | 2026-12-24 | Decisions D019, D020, D024, D025 and D026 (2026-11-22, under the owner's standing rule) "
      "and D104-D108 (registered under it on 2026-11-28), WAG's proposal D019-D020-D024-D026, version 6, applied on "
      "change 6 (a)'s branch with the recommended texts of its choices (C1)-(C7), pending the owner's answers to (C1), "
      "(C4) and (C6). An exception names what it blocks: the defeasible rule from A to B, the established rule R in its "
      "application to C, the regulative rule's agent and act. The book's 55.2 prints an evaluation and a conduct with "
      "a slash, so `rule` bound both in its rule premise and its conclusion; each reading is now a scheme of its own. The exceptional case "
      "binds its rule and its case, as the book's 56 (p. 344) and its source (Walton 1995, p. 147) tie them, and its "
      "assumption is 56's second question as a statement, where the premise was listed again (point (g)). The bridge "
      "carries a qualifying case whose waiver takes effect to the established rule's third exception (D108). "
      "Templates are our own, or the schemes library's where the decisions adopt its wording. |")
    w("| `sign` | exception `more_reliable` → `more_reliable(A,B)`; the template `more_reliable/0` → `more_reliable/2`, "
      "in our own words | 2026-12-24 | Decision D002 (2026-11-22; WAG's proposal D186, change 6). The 0-ary exception "
      "was one statement for every sign argument, so another explanation shown against one defeated them all; it names "
      "the finding and the proposition it would indicate, as the schemes library has it. |")
    w("| `position_to_know` | exception `unreliable_in_domain(W,D)` added (new template) | 2026-12-24 | Decision D010 (the "
      "same proposal). The book's 1/CQ2 asks whether the source is honest and reliable; only dishonesty had a formula. "
      "A sincere source may still be unreliable on the claim, and the exception is scoped to the claim's domain. |")
    w("| `popular_opinion`; `bridge_from_popular_opinion` (new) | premise `generally_true(A)` → `generally_accepted(A)`, "
      "whose template reads \"is generally accepted as true\" (`generally_true/1` left as an orphan); the assumption `generally_accepted(A)` removed; the bridge: "
      "premise `reason_in_favor(A)`, exception `acceptance_not_evidence(A)` (new template), conclusion `A` | 2026-12-24 | "
      "Decisions D012, D013 and D011 (the same proposal). The general acceptance premise was written twice, and the "
      "premise's name said \"true\"; one premise stays, as the compendium prints it (4). The conclusion stays "
      "`reason_in_favor(A)`, as the book concludes; the bridge carries it to A where a game needs it, an explicit "
      "warrant with an exception of its own, never counted beside the reason it bridges. Not in the compendium. |")
    w("| `alternative_cognitive`, `alternative_normative` | `alternative_cognitive`: exception "
      "`unconsidered_alternative(A,B)` added; `alternative_normative`: premise `can_be_required(A,B)` → "
      "`exclusive_requirement_alternatives(A,B)`, conclusion `not_required(B)` → `¬is_required(B)` (new templates; `can_be_required/2` and `not_required/1` left as orphans) | "
      "2026-12-24 | Decisions D015, D016 and D017 (the same proposal). An alternative the argument did not consider is "
      "the critic's to show; the normative scheme's alternatives exclude each other in its premise, the proponent's to "
      "show, and its conclusion denies a requirement, which meets only `is_required(B)`: not required is not should "
      "not be done. |")
    w("| `correlation_to_cause` | assumption `explanatory_theory(E1,E2)` → `more_than_coincidence(E1,E2)` (new template; "
      "`explanatory_theory/2` left as an orphan) | 2026-12-24 | Decision D018 (the same proposal; the name from the "
      "developer's note from the literature). The book's second question (29/CQ2) asks for any reason to think the "
      "correlation more than a coincidence; a theory of how E1 causes E2 is one such reason. The formula is widened, an "
      "assumption still, and `links.json` records the migration. |")
    w("| `verbal_classification` | exception `doubtful_classification(F,G)` added (new template) | 2026-12-24 | "
      "Decision D032 (the same proposal). The book's 14/CQ2 asks whether the classification rests on a definition "
      "open to doubt; the scheme had no exception, which made it the deductive form. |")
    w("| `witness_testimony` | `in_domain(D,S)` → `in_domain(S,D)`; variable T, the testimony: `asserts(W,S)` → "
      "`testifies(W,T)` and `account_contains(T,S)` (new templates); `internally_consistent`, "
      "`inconsistent_with_known_facts` and `inconsistent_with_other_witnesses` take T | 2026-12-24 | Decisions D034 "
      "and D035 (the same proposal). The domain formula is position_to_know's, so that one game question asks about "
      "both; the book's three consistency questions (3/CQ1-CQ3) are about what the witness said, the whole account, "
      "not the one statement S. |")
    w("| `predicted_to_possible`, `bridge_from_causal_chain`, `bridge_from_causal_chain_modal` (new) | written for WAG: "
      "`will_occur(E)`, so `may_occur(E)`; `brings_about(A,E)` or `may_bring_about(A,E)` and `causes(E,G)`, with the "
      "exception `interference(E,G)`, so `brings_about(A,G)` or `may_bring_about(A,G)` | 2026-12-24 | Decisions D037 "
      "and D038 (the same proposal). Causal steps chained meet only through schemes of their own, in the same "
      "context: nothing derives `has_occurred` from `will_occur`, and a causal chain backs a consequence argument's "
      "premise only through a bridge that keeps the steps' modality. Not in the compendium. |")
    w("| `exception_to_rule` | variable C2, the current case; premise `similar_case(C)` → `similar_to(C,C2)`; exception "
      "`relevant_differences(R,C)` → `difference_against(C,C2,S)`, analogy's formula and template; `similar_case/1` and "
      "`relevant_differences/2` left as orphans; since 2026-12-25 the exception `inapplicable_rule(R)` → "
      "`inapplicable_rule(R,C2)` (new template; `inapplicable_rule/1` left as an orphan) | 2026-12-24, 2026-12-25 | "
      "Decision D058 (the same proposal; the form from the developer's note from the literature). The exception put the "
      "rule R where a case belongs; it compares the precedent case with the current one, naming both, as D001's two-case "
      "analogy does, and tells against the conclusion, as a distinguishing difference does; the similarity premise binds "
      "the current case. The other exception named the rule alone, so one argument that the rule does not apply defeated "
      "its application to every case: after the D047 review of change 6 (a), round 1 (X4, D186 #3, settled by the developer "
      "as X1 and X2 were), it names the current case too, and blocks this application of this rule and no other, as D024 "
      "scopes the rule family's exceptions. |")
    w("| `opposition-normative` | premises `cannot_present_sametime(A,X,X2)` → `cannot_opposite_evaluation(A,X,X2)` "
      "(the upstream's unused template, reworded) and `receives_evaluation(A,X2)` → `receives_evaluation(A,X)`; the "
      "cleaning's template `cannot_present_sametime/3` removed | 2026-12-24 | X1 and X1b, settled by the developer from "
      "the literature (D166's practice; the same proposal). The normative scheme's major premise is the conditional of "
      "11.2, three places, which borrowed the descriptive conclusion's two-place predicate; its minor premise is that "
      "conditional's antecedent, correcting the book's misprint, so that the scheme no longer argues that A receives "
      "X2 and so cannot receive it. `opposition-descriptive_1` is unchanged. |")
    w("| `illustration` | variables `[X,Y,P1,P2]` → `[Y,P1,P2]`; premise `usually_properties(X,P1,P2)` → "
      "`usually_properties(P1,P2)`, `usually_properties/3` left as an orphan; since 2026-12-25 the conclusion "
      "`valid_rule(Y)` → `valid_rule(P1,P2)` (new template; `valid_rule/1` left as an orphan) | 2026-12-24, "
      "2026-12-25 | X2, settled by the developer from the literature (D166's practice; the same proposal). The rule an "
      "illustration confirms is the generalization over any individual that `from_example` concludes since D014; X was "
      "in no other formula. The conclusion named no rule, so two illustrations of one individual by two rules concluded "
      "one statement: after the D047 review of change 6 (a), round 1 (X5, D186 #4, settled by the developer as X2 was), it "
      "says that the rule is valid, as 6.2's conclusion is about the rule, not the case, so that two illustrations of one "
      "rule support one statement; its link is partial now. |")
    w("| `precaution`, `greater_good` (new) | domain versions: `negative_consequences_modal` with `catastrophic(G)` and "
      "`irreversible(G)` added; `good_outweighs_bad` as candidate C013's sketch, `brings_about(A,B)`, `bad(B)`, "
      "`brings_about(A,G)`, `needed_for(B,G)`, `good(G)`, `matters_more(G,B)`, so `good_outweighs(A,B)` (the "
      "sketches' templates) | 2026-12-24 | Decision D083 (2026-12-13; the same proposal): candidates C008 and C013. "
      "Precaution keeps the modal scheme's exceptions and conclusion, so it reaches the practical conclusion only by "
      "`bridge_from_possible_harm`; the greater good is an answer scheme for negative consequences' exception. Not in "
      "the compendium. |")
    w("")

    # ---- repairs list -------------------------------------------------------
    w("## D081 repairs accepted after independent source review")
    w("")
    w("These narrow repairs were accepted under user-delegated decision authority after an independent AI source "
      "review of the supplied book: entry 4.6 p. 312, entry 20 p. 322, entry 12.1 p. 318, and entry 51 pp. 340–341. "
      "The original binary sorites repair required the additional property scope shown here. This is not human "
      "verification or approval of every other interpretation in these records; see `docs/migrations/D081-sorites.md`.")
    w("")
    w("| scheme | line | before | after | why |")
    w("|---|---|---|---|---|")
    rep = [
        ("moral_justification_ad_populum_excuse", "495, 497", "`conclusions:` empty; premise `morally_acceptable_action(X,A)`",
         "conclusion `morally_acceptable_action(X,A)`",
         "no conclusion, so Carneades built no argument. The formula's template starts \"Therefore, …\", and the category file B/4 has it as the conclusion"),
        ("sacrifice", "908", "`great_sacrifice(S,A,X)`", "`great_sacrifice(S,A,V)`",
         "X was undeclared (non-ground statement) and V occurred only in the conclusion; the template's third argument is \"the value %s\""),
        ("rhetorical_oppositions_normative", "768", "`if_treatment_required(X,A,A',X)`", "`if_treatment_required(X,A,A2,X2)`",
         "the 4th argument is \"the contrary treatment %s\" (X'), not X. Otherwise X' occurs only in the conclusion (validator error). The A'→A2 rename on the same line is a plain variable fix"),
        ("sorites_slippery_slope", "1557, 306", "premise `reapplication_sequence` (0-ary); intermediate binary repair `reapplication_sequence(A2,A)`", "`reapplication_sequence(A2,A,P)` with a template naming both endpoints and P",
         "the chain links clear case A2 to A for the same property P. Binding only the endpoints could reuse a chain about a different property"),
    ]
    for r in rep:
        w("| " + " | ".join(r) + " |")
    w("")
    w("Three more edits change a declaration without touching a formula. They are recorded as `variable`, but they depart from "
      "\"leave declared-but-unused variables\", so the owner should see them. In `part_in_whole` (`[Y,X,P]`→`[Y,X,A]`, as in "
      "the category file A/2) and `verbal_classification_vagueness` (`[A,P]`→`[A,F]`), the unused P was the misnamed "
      "variable that the formulas use. Leaving it would keep a validator error and an extra dummy parameter. "
      "`verbal_slippery_slope` gets F declared; see the semantic concerns.")
    w("")

    # ---- id map -------------------------------------------------------------
    w("## Id map (old → new)")
    w("")
    w("| old id | new id | reason |")
    w("|---|---|---|")
    for o, n, why in ID_MAP:
        w(f"| `{o}` | `{n}` | {why} |")
    w("")
    w("No other id changed. The ids WAG's `core.yml` uses (`practical_reasoning1`, `positive_value`, `sign`, `credible_source`, "
      "`position_to_know`, `analogy`) are untouched. Hyphenated ids (`opposition-descriptive_1/2/3`, `opposition-normative`) "
      "are valid and were left; the category files spell some of them with underscores.")
    w("")
    w("### Predicate renames (old → new, everywhere they occur)")
    w("")
    preds = []
    seen = set()
    from edits import OPS
    for op in OPS:
        if op["op"] == "rename" and op["old"] not in seen:
            seen.add(op["old"])
            preds.append((op["old"], op["new"], len(op["lines"])))
    w("| old | new | lines |")
    w("|---|---|---|")
    for o, n, k in preds:
        w(f"| `{o}` | `{n}` | {k} |")
    w("| `true` | `is_true` | 2 (syntax: `true` is the boolean constant to the term parser) |")
    w("")

    # ---- edits by scheme ----------------------------------------------------
    w("## Every edit, grouped by scheme")
    w("")
    w("Format: **line** · category · reason, then the line before and after. An inserted line has an empty \"before\", "
      "a deleted line an empty \"after\". When a line has several edits, each is listed in the order applied, so one "
      "row's \"after\" is the next row's \"before\".")
    w("")
    groups = collections.OrderedDict()
    for r in sorted(rows, key=lambda r: (0 if r["scheme"] == "language" else 1, r["line"])):
        groups.setdefault(r["scheme"], []).append(r)

    def code(s):
        if s == "":
            return "_(none)_"
        s = s.replace("`", "'")
        return "`" + s + "`"

    for g, rs in groups.items():
        title = g
        if g == "language":
            title = "language (templates; \"used by\" names the schemes that use the predicate)"
        elif g in NEW_ID:
            title = f"{g} → {NEW_ID[g]}"
        w(f"### {title}")
        w("")
        for r in rs:
            extra = ""
            if g == "language":
                m = re.match(r"\s*([^:\s/]+)(/\d+)?:", r["after"] or r["before"])
                if m:
                    from edits import OPS as _OPS
                    rn = {op["old"]: op["new"] for op in _OPS if op["op"] == "rename"}
                    rn["true"] = "is_true"
                    u = sorted(users.get(rn.get(m.group(1), m.group(1)), []))
                    extra = f" (used by: {', '.join(u) if u else 'no scheme'})"
            kind = "" if r["change"] == "edit" else f" [{r['change']}]"
            w(f"- **{r['line']}**{kind} · {r['category']} · {r['reason']}{extra}")
            w(f"  - before: {code(r['before'])}")
            w(f"  - after: {code(r['after'])}")
        w("")

    # ---- cannot pass ----------------------------------------------------------
    w("## Schemes that cannot pass without a change of meaning")
    w("")
    w("It instantiates correctly (every premise, assumption and exception, a conclusion, all ground), and its "
      "templates pass. It fails only the validator rule that each variable must occur in a premise. The rule exists "
      "because Carneades applies schemes by matching premises. `InstantiateScheme` with explicit parameters, which WAG "
      "uses, does not need it.")
    w("")
    w("| scheme | variable(s) in no premise | where they occur | proposal (in `tools/proposals.py`, not applied) |")
    w("|---|---|---|---|")
    w("| `ad_hominem` | S (the argument) | conclusion `bad_not_accepted(A,S)`, exception `stronger_than_character(S)` | add premise `advocates(A,S)` (\"%s advocates argument %s.\"), which the conclusion \"A's argument S\" presupposes. Walton's scheme has the argument only in the conclusion, so this adds a premise |")
    w("")
    prop = reports.get("proposals") or {}
    left = prop.get("validator_before_instantiation") or []
    other = [x for x in left if "a reserved name" not in x]
    w(f"With these {len(PROPOSALS)} edits (`walton.proposals.yml`), the scheme passes the validator "
      f"(`proposals-check.txt`). " + (f"The validator's other {len(left)} problems are the reserved name `is` (D084, not yet applied)."
                                     if left and not other else
                                     "The validator reports 0 problems." if not left else
                                     f"It still reports {len(other)} other problem(s)."))
    w("")
    w("`practical_necessary_condition` and `practical_sufficient_condition` failed the same rule until 2026-11-24: "
      "their agent P and other goal A2 were in no premise. Proposal D004-D075 (decisions D030 and D090) states the agent "
      "in each premise and replaces A2's exception with `incompatible_goal(P,G)`, so both pass; the repairs this file "
      "proposed for them were withdrawn then. `regulative_rule` failed it until 2026-12-24 (its agent A was in the "
      "conclusion alone): decision D105 (proposal D019-D020-D024-D026) states that the rule addresses the agent, "
      "`addressee_of(A,X)`, and scopes its excuse to the agent and the act, `excuse_or_overriding_duty(A,X)`, so it "
      "passes; the repair this file proposed for it, `do_obligator(A)`, was withdrawn then.")
    w("")

    # ---- semantic concerns ----------------------------------------------------
    w("## Semantic concerns (left unchanged: these load and instantiate)")
    w("")
    for c in CONCERNS:
        w("- " + c)
    w("")
    w("### 0-ary atoms")
    w("")
    w(f"These {len(ZERO_ARY)} atoms stay 0-ary; only their language keys got `/0`. A 0-ary atom is one statement for every instance of "
      "its scheme, so answering it once answers it for all. That is right for a general principle and wrong for anything "
      "about the instance. I gave arguments only to `reapplication_sequence`, because the gate needed it. The others "
      "change which statement the scheme asserts and are left to the owner. Sign's `more_reliable` was a nineteenth, "
      "until decision D002 gave it the finding and the proposition it would indicate, `more_reliable(A,B)` (change 6, "
      "proposal D186).")
    w("")
    w("| atom | scheme, role | what it is about | suggestion |")
    w("|---|---|---|---|")
    for a in ZERO_ARY:
        w("| " + " | ".join(a) + " |")
    w("")

    # ---- variables ------------------------------------------------------------
    w("## Unused variables")
    w("")
    w("- **Original, declared but used in no formula:** `part_in_whole` P and `verbal_classification_vagueness` P. "
      "Each was the misnamed form of a variable the formulas use but nobody declared (A and F respectively), so the declaration was "
      "corrected (lines 684, 817), not left. "
      "The primed variables P', X', A', R' (6 schemes) were declared, but the parser cannot read them; they were renamed P2, X2, A2, R2.")
    unused = (clean or {}).get("declared_but_unused_variables") or []
    w(f"- **Cleaned file, declared but used in no formula:** {len(unused)}.")
    w("- **Cleaned file, used but in no premise** (the validator counts these as unused): `ad_hominem` S. See above. "
      "(`regulative_rule` A until 2026-12-24, when D105 gave it the premise `addressee_of(A,X)`.)")
    w("- **Undeclared variables in the original:** A in `part_in_whole`, F in `verbal_classification_vagueness`, X in "
      "`sacrifice` (repaired to V), F in `verbal_slippery_slope` (declared). The cleaned file has none.")
    w("")

    # ---- not changed ----------------------------------------------------------
    w("## Left alone on purpose")
    w("")
    for c in LEFT:
        w("- " + c)
    w(f"- Orphan templates (no scheme uses them; {len(orphans)}): " + ", ".join(f"`{o}`" for o in orphans) + ".")
    w("")
    with open(os.path.join(outdir, "CHANGELOG.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("CHANGELOG.md written:", len(L), "lines")


CONCERNS = [
    "`pop_scheme`: two conclusions, `is_true(A)` and `should_accept(A)`. Carneades builds two arguments that share the "
    "premises and the undercutter. The book's conclusion is a disjunction (\"A is true, or you should accept A\"). The owner should decide "
    "whether to split the scheme or keep one conclusion.",
    "`common_folk_ad_populum`: premise and conclusion look swapped. The premise `being_credible` reads \"Therefore, you ought "
    "to take what I say as … more credible\" and the conclusion `background` reads \"The speaker is an ordinary person…\". "
    "The scheme has no variables, so every instance is the same argument.",
    "`common_folks_group_ad_populum`: the conclusion `accept_saying` is 0-ary, so every instance concludes the same statement.",
    "`fear` (`prevent(Y)`) and `bias_ad_hominem` (`morally_bad(A)`): a premise has a "
    "\"Therefore, …\" template, so premise and conclusion may be swapped. (`from_example`'s, `both_properties`, was: D014 "
    "repaired it on 2026-12-04, proposal D014-D054.)",
    "`division_generic` was a verbatim copy of `composition_generic` (parts → whole), where division goes from the whole "
    "to its parts (the category file A/2 has a `whole_into_parts` scheme): D042 repaired it on 2026-12-06, applied with "
    "D154 (proposal D042-D154). `composition_generic` is unchanged: its assumption `all_parts_has(A,P)` restates its "
    "premise rather than the heredity its question (9.1's CQ1) asks about.",
    "`opposition-normative`: the premise `receives_evaluation(A,X2)` and the conclusion `cannot_receive_evaluation(A,X2)` were "
    "about the same evaluation X2, the premise presumably about X; the 3-place premise used `cannot_present_sametime`, while the "
    "unused template `cannot_opposite_evaluation/3` looked like the intended predicate. The cleaning added a "
    "`cannot_present_sametime/3` template and did not change the formula. Change 6 (proposal D186, X1 and X1b) repaired both: "
    "`cannot_opposite_evaluation(A,X,X2)`, its template reworded, and `receives_evaluation(A,X)`; the /3 template went.",
    "The other opposition schemes (`opposition-descriptive_1/2/3`, `rhetorical_oppositions_descriptive`; book p. 317–318) "
    "have the content errors the audit lists (REPORT.md 3.5). I renamed their primed variables and changed nothing else; "
    "they were not checked against the book.",
    "`evidence_hypothesis_falsification` concluded `¬A`, which restated its premise `event_false(A)`, and assumed "
    "`sufficient_correlation(A,H)`, where verification has `sufficient_correlation(H,A)`: D054 repaired both on 2026-12-04 "
    "(proposal D014-D054).",
    "`witness_testimony`: `in_domain(D,S)` reversed the order every other scheme uses (`in_domain(S,D)`), inherited from "
    "upstream Carneades: D034 repaired it in change 6 (proposal D186), with D035's variable for the testimony.",
    "`bias`: the conditional premise `not_taken_both(X,C)` is about X, not the biased arguer A, so X is otherwise unconstrained.",
    "`two_person_practical`: the exceptions `alternative_means(A,X)` and `side_effect_other_act(B,A)` do not fit the order "
    "of their templates' arguments (\"alternative means of realizing %s other than %s\"; \"Carrying out %s … %s other goals\").",
    "`verbal_slippery_slope`: I declared F, the property in `individuals_property(A1,F,A2)`. Every other formula uses P for "
    "the property, so F is probably P. As written, the conditional is not linked to P.",
    "`threat` (was `treat`): the premise `position_to_know(X)` (\"I am in position to bring about %s\") shares its name with the "
    "position-to-know predicate `position_to_know/2`. Other predicates used with two arities: `data_set/1`–`/2`, "
    "`group_member/1`–`/2`, `cannot_present_sametime/2`–`/3`, `relevant_differences/1`–`/2` until the analogy decision of 2026-10-22 left `relevant_differences/1` unused, and "
    "`evaluation_justified/1`–`/2`, `rule_waived/1`–`/2` and `case_exception/1`–`/2` since 2026-12-24 (proposal D019-D020-D024-D026 "
    "left the old forms unused, as orphans), and `inapplicable_rule/1`–`/2` and `valid_rule/1`–`/2` since 2026-12-25 (the "
    "D047 review of change 6 (a), round 1, left the old forms unused, as orphans). They are different statements and easy "
    "to confuse. (`excuse/0`–`/1` was one until "
    "2026-12-24, when D105 removed `excuse/0`.)",
    "`abductive_backward`: `data_set(D,A)` has 2 arguments, but `abductive_forward` has `data_set(D)`. I added a `data_set/2` "
    "template (\"%s is a set of data or supposed facts in case %s.\"); the role of A there is a guess.",
    "`exception_to_rule` (was `exeption_to_rule`): the content is upstream Carneades `precedent` with a new id and title. "
    "The README says Walton renamed the scheme, but the formulas were not changed. Check against the book (AS57). Its "
    "exception `relevant_differences(R,C)` put the rule where a case belongs: D058 repaired it in change 6 (proposal "
    "D186), the exception `difference_against(C,C2,S)` naming the precedent and the current case; its other exception "
    "names the current case too since 2026-12-25, `inapplicable_rule(R,C2)` (X4: the D047 review of change 6 (a), D186 #3).",
    "Templates I fitted to the formula as used, where the original template suggests the formula may have lost an argument: "
    "`strongly_occur(X)` (template had the consequences C too; since D055, on 2026-10-23, the formula is "
    "`strongly_occur(X,C)`), `cited_bad_consequences(X)` (the consequences; C occurs in "
    "`assert_bad(X,C)`). (`excuse` in `regulative_rule`, whose template had the agent, went on 2026-12-24 with `excuse/0`: "
    "D105 gave the scheme `excuse_or_overriding_duty(A,X)`.)",
    "`biased/1` had two templates. The loaded one, \"Arguer %s is biased.\", is kept so loading is unchanged. It is also used "
    "for witnesses and sources (`credible_source`, `witness_testimony`), where upstream's deleted \"%s is biased.\" fits better.",
    "`waste` now uses `possible(X)`, whose existing template reads \"Action %s is possible.\", though X is a goal. "
    "`practical_reasoning2`'s `possible(G)` had the same mismatch until 2026-11-24, when it became "
    "`possible_goal(G)` (D088); the deleted `posible/1` read \"%s is possible.\".",
    "Titles: `verbal_classification_vagueness` had the title of `definition_to_verbal_classification`, `rule_mental_world` "
    "an empty title, `slippery_slope_base_case` and `slippery_slope_inductive_step` one title for both, and `abduction` no "
    "`meta`. The same change as D042's repaired them on 2026-12-09 (D154's change 4; typo edits, above): a title reaches "
    "the annotator's system prompt and every menu of schemes. Two titles are their compendium entries' names: "
    "`verbal_classification_vagueness` is \"Argument From Vagueness of a Verbal Classification\" (16), and "
    "`rule_mental_world` \"Argument For Constitutive Rule Claims - Mental World Premise\" (54.3 under 54, in its "
    "siblings' form). Three add a marker of our own to an entry's name: `abduction` is \"Abductive Argumentation "
    "Scheme (Carneades' form)\" (31's name; on 2026-12-09 it was our own \"Generic Abduction\", revised on 2026-12-10), "
    "with a source citing 31.1's page (p. 329), which it shares with `abductive_backward`, and the slippery slope's "
    "two halves are \"Slippery Slope Argument - Base Case\" and \"Slippery Slope Argument - Inductive Step\" (49's "
    "name).",
]

ZERO_ARY = [
    ("`goal_prestige`", "snob_appeal_ad_populum, premise", "the respondent (\"you\"), who has no variable", "leave, or add a respondent variable"),
    ("`background`", "common_folk_ad_populum, conclusion", "the speaker; the scheme has no variables", "see concerns (swapped)"),
    ("`being_credible`", "common_folk_ad_populum, premise", "the speaker; no variables", "see concerns (swapped)"),
    ("`accept_saying`", "common_folks_group_ad_populum, conclusion", "\"what I say\"; no variable", "a variable for what is said"),
    ("`more_important_ends`", "end_and_means_2, premise", "general principle", "fine as 0-ary"),
    ("`not_normal`", "negative_normal_expectations, conclusion", "\"the situation\"; no variable", "e.g. `not_normal(A)`"),
    ("`sufficient_evidence`", "negative_practical, assumption", "the search for evidence about A", "e.g. `sufficient_evidence(A)`"),
    ("`reference_class`", "retroductive, assumption", "\"this event\"; no event variable", "leave"),
    ("`attack_well_supported`", "ad_hominem, assumption", "the character attack on A", "`attack_well_supported(A)`"),
    ("`character_relevant`", "ad_hominem, assumption", "\"the argument\" = S", "`character_relevant(S)`"),
    ("`proper_sequence`", "gradualism, assumption", "the sequence P1…P4", "e.g. `proper_sequence(P1,P4)`"),
    ("`synonymous`", "rule_physical_world_1, premise", "general principle", "fine as 0-ary"),
    ("`not_necessarily_true`", "rule_physical_world_1, exception", "\"First premise\" = `is(W,D)`", "`not_necessarily_true(W,D)`"),
    ("`correctly_report`", "rule_physical_world_2, premise", "general principle", "fine as 0-ary"),
    ("`rule_changed`", "rule_physical_world_2, exception", "the rule of `official_rulebook(I,D,W)`", "e.g. `rule_changed(I,D,W)`"),
    ("`speakers_correct`", "rule_mental_world, premise", "general principle", "fine as 0-ary"),
    ("`do_obligator`", "regulative_rule, premise", "general norm (\"What is obligatory must be done…\", reworded on 2026-12-24)", "fine as 0-ary: the warrant every regulative-rule argument shares (D105 kept it; the agent is in `addressee_of(A,X)`)"),
]

LEFT = [
    "Grammar and wording in templates (e.g. \"you will a member\", \"There are evidence\", \"If %s than %s\", \"an typical\"). "
    "Only misspelled words and OCR splits were fixed.",
    "`common_folk_ad_populum` id, `do_obligator` name: not misspellings.",
    "Titles beginning \"Argumentation From …\" (`sacrifice`, `regulative_rule`), empty sources (`retroductive`, `cause_to_effect`, "
    "`defeasible_modus_ponens`, `verbal_classification`), and stray spaces in sources.",
    "The double space in `-  vagueness_rejected(A)`: the parser accepts it. (A space before `(` in `carry_out_act (A,X)` "
    "and `data_account (A1,D)`, which the parser accepts too, was left until D154 removed it on 2026-12-06: WAG's readers "
    "took each formula for one atom.)",
    "The stray \" s\" in the `data_account/2` template, and the soft hyphen in \"pp.429­448\".",
    "`langugage:` occurs only in the category file `B_source-based-arguments/1_…yml`, not in `walton.yml`.",
    "Negated formulas have no `¬p/n` WAG templates (WAG lint warning, see Gate).",
]

if __name__ == "__main__":
    main(sys.argv[1])
