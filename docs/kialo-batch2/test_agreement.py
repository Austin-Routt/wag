"""Tests of agreement.py's exact target (docs/annotation-records.md §11), with its structural version (F6).

Run: python3 -I docs/kialo-batch2/test_agreement.py
"""
import importlib.util
import os
import sys
import unittest

sys.dont_write_bytecode = True  # no __pycache__ beside agreement.py: the tree stays clean
HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("agreement", os.path.join(HERE, "agreement.py"))
ag = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ag)


def target(claim, instance, part="conclusion", formula=None):
    return {"target": {"actual": {"claim": claim, "instance": instance, "part": part, "formula": formula}}}


def claim_with(cid, secondary_conclusion):
    """A claim with a primary instance and a secondary one."""
    return {"kialo_claim_id": cid, "instances": [
        {"id": cid + "#1", "primary": True, "scheme": {"walton_id": "rule"}, "conclusion": {"formula": "p(" + cid.replace(".", "_") + ")"}},
        {"id": cid + "#2", "primary": False, "scheme": {"walton_id": "cause_to_effect_modal"}, "conclusion": {"formula": secondary_conclusion}},
    ]}


class ExactTarget(unittest.TestCase):
    def setUp(self):
        # Two claims whose secondary instances name the same scheme and
        # conclusion: only the claim tells their targets apart.
        self.S = {"c.1": claim_with("c.1", "may_occur(x)"), "c.2": claim_with("c.2", "may_occur( x )")}

    def value(self, item):
        return ag.exact(item, "target_instance", self.S)

    def test_primary_targets_of_different_claims_disagree(self):
        a, b = self.value(target("c.1", "c.1#1")), self.value(target("c.2", "c.2#1"))
        self.assertEqual((a, b), ("c.1 primary", "c.2 primary"))

    def test_secondary_targets_of_different_claims_disagree(self):
        a, b = self.value(target("c.1", "c.1#2")), self.value(target("c.2", "c.2#2"))
        self.assertEqual(a, "c.1 secondary:cause_to_effect_modal:may_occur(x)")
        self.assertEqual(b, "c.2 secondary:cause_to_effect_modal:may_occur(x)")

    def test_a_format1_target_is_its_claims_primary(self):
        self.assertEqual(self.value(target("c.1", None)), "c.1 primary")
        self.assertEqual(self.value(target("c.2", "primary instance")), "c.2 primary")

    def test_a_target_the_file_does_not_hold_is_unresolved(self):
        self.assertEqual(self.value(target("c.9", "c.9#1")), ag.UNRESOLVED)
        self.assertEqual(self.value(target("c.1", "c.1#7")), ag.UNRESOLVED)
        self.assertEqual(self.value(target("c.1", {"unresolved": "which instance"})), ag.UNRESOLVED)

    def test_no_target_is_empty(self):
        self.assertEqual(ag.exact({"target": {}}, "target_instance", self.S), "")



def item_at(formula="brings_about(a,g)", part="premise", instance="c.0#1"):
    """A claim backing a premise of c.0's primary instance; its target's fields as given."""
    return {"kialo_claim_id": "c.1",
            "instances": [{"id": "c.1#1", "primary": True,
                           "scheme": {"walton_id": "verbal_classification", "fit": "reconstructed"},
                           "conclusion": {"formula": "instance(o,g)"}}],
            "role": {"kind": "premise_backing", "polarity": "for", "cq": None},
            "target": {"kialo_parent": "c.0", "actual": {"claim": "c.0", "instance": instance,
                                                         "part": part, "formula": formula}}}


PARENT = {"kialo_claim_id": "c.0", "instances": [
    {"id": "c.0#1", "primary": True, "scheme": {"walton_id": "positive_consequences", "fit": "reconstructed"},
     "premises": [{"role": "premise", "formula": "brings_about(a,g)"}], "conclusion": {"formula": "should_be_performed(a)"}}]}
MARK = {"unresolved": "a background condition of the premise"}
RELATION = ("role", "cq", "target_part", "target_instance", "target_formula")


class UnsettledRelation(unittest.TestCase):
    """Cases A1-A3 (d086-first-gold.md §6; D102): an unsettled relation is not scored."""

    def values(self, item):
        S = {"c.0": PARENT, "c.1": item}
        return {name: ag.field_value(name, item, S) for name in ag.FIELDS}

    def test_a1_unresolved_formula_leaves_the_relation_out(self):
        v = self.values(item_at(formula=MARK))
        for name in RELATION:
            self.assertEqual(v[name], ag.UNRESOLVED, name)
        self.assertEqual((v["scheme"], v["fit"], v["polarity"], v["target_claim"]),
                         ("verbal_classification", "reconstructed", "for", "c.0"))

    def test_a2_unresolved_part_leaves_the_relation_out(self):
        v = self.values(item_at(part=MARK))
        for name in RELATION:
            self.assertEqual(v[name], ag.UNRESOLVED, name)
        self.assertEqual(v["target_claim"], "c.0")

    def test_a3_unresolved_instance_alone_leaves_only_the_instance_out(self):
        v = self.values(item_at(instance=MARK))
        self.assertEqual(v["target_instance"], ag.UNRESOLVED)
        self.assertEqual((v["role"], v["target_part"], v["target_formula"]),
                         ("premise_backing", "premise", "brings_about(a,g)"))
        self.assertNotEqual(v["cq"], ag.UNRESOLVED)

    def test_a1_resolved_control_scores_the_relation(self):
        v = self.values(item_at())
        for name in RELATION:
            self.assertNotEqual(v[name], ag.UNRESOLVED, name)

    def test_a1_report_counts_the_unsettled_item(self):
        """The report: the item left out of the relation's fields and counted as unresolved there."""
        import json, subprocess, tempfile
        with tempfile.TemporaryDirectory() as d:
            files = []
            for name, it in (("a.json", item_at(formula=MARK)), ("b.json", item_at())):
                path = os.path.join(d, name)
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump({"items": [PARENT, it]}, fh)
                files.append(path)
            out = os.path.join(d, "report.json")
            r = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "agreement.py"), *files, "--json", out],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            fields = json.load(open(out, encoding="utf-8"))["fields"]
        for name in RELATION:
            self.assertEqual(fields[name]["unresolved"], 1, name)
        self.assertEqual(fields["polarity"].get("unresolved"), 0)
        self.assertEqual(fields["scheme"].get("unresolved"), 0)

class AfterTheReview(unittest.TestCase):
    """Cases A5-A7 (d086-first-gold.md §6), after the independent review of step 1."""

    def values(self, item):
        S = {"c.0": PARENT, "c.1": item}
        return {name: ag.field_value(name, item, S) for name in ag.FIELDS}

    def test_a5_a_reason_go_does_not_trim_is_a_reason(self):
        # U+001C to U+001F: Python's str.strip removes them, Go's strings.TrimSpace does not.
        v = self.values(item_at(formula={"unresolved": "\x1c\x1d\x1e\x1f"}))
        for name in RELATION:
            self.assertEqual(v[name], ag.UNRESOLVED, name)
        self.assertTrue(ag.is_marker({"unresolved": "\x1f"}, "unresolved"))
        self.assertFalse(ag.is_marker({"unresolved": "\u3000\t\x85"}, "unresolved"))

    def test_a6_a_target_that_is_not_an_object(self):
        for target in ("c.0", ["c.0"], {"actual": "c.0"}, {"actual": ["c.0"]}):
            with self.subTest(target=target):
                it = dict(item_at(), target=target)
                self.assertFalse(ag.relation_unsettled(it))
                self.assertEqual(ag.field_value("role", it, {}), "premise_backing")

    def test_a7_role_counts_and_the_pilot_follow_d102(self):
        import json, subprocess, tempfile
        pilot = {"items": [
            {"kialo_claim_id": "c.0", "scheme": {"id": "walton.yml positive_consequences"}, "role": {"kind": "none"}},
            {"kialo_claim_id": "c.1", "scheme": {"id": "walton.yml verbal_classification"}, "role": {"kind": "premise_attack"}}]}
        with tempfile.TemporaryDirectory() as d:
            files = []
            for name, it in (("a.json", item_at(formula=MARK)), ("b.json", item_at()), ("pilot.json", None)):
                path = os.path.join(d, name)
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(pilot if it is None else {"items": [PARENT, it]}, fh)
                files.append(path)
            out = os.path.join(d, "report.json")
            r = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "agreement.py"), files[0], files[1],
                                "--pilot", files[2], "--json", out], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            report = json.load(open(out, encoding="utf-8"))
        self.assertEqual(report["role_counts"]["A"], {"none": 1, ag.UNRESOLVED: 1})
        self.assertEqual(report["role_counts"]["B"], {"none": 1, "premise_backing": 1})
        # A's c.1 is left out of the pilot's role comparison; B's disagrees with the pilot.
        self.assertEqual(report["pilot"]["A"]["role_agreement"], 1.0)
        self.assertEqual(report["pilot"]["A"]["role_unresolved"], 1)
        self.assertEqual(report["pilot"]["B"]["role_agreement"], 0.5)
        self.assertEqual(report["pilot"]["B"]["role_unresolved"], 0)


class DiscussionInstances(unittest.TestCase):
    """Case RC10 (d086-first-gold.md §6; D096, annotation-records.md §11 and §13)."""

    def test_rc10_instances_leave_the_discussions_out(self):
        disc = {"id": "c.0#2", "primary": False, "by": "the discussion",
                "scheme": {"walton_id": "practical_reasoning2", "fit": "reconstructed"},
                "conclusion": {"formula": "should_be_performed(a)"}}
        with_it = {**PARENT, "instances": PARENT["instances"] + [disc]}
        self.assertEqual(ag.instances(with_it), ag.instances(PARENT))
        # A target at it is compared by its scheme and conclusion, as at a secondary instance.
        S = {"c.0": with_it}
        it = {"target": {"actual": {"claim": "c.0", "instance": "c.0#2", "part": "conclusion",
                                    "formula": "should_be_performed(a)"}}}
        self.assertEqual(ag.exact(it, "target_instance", S), "c.0 secondary:practical_reasoning2:should_be_performed(a)")



# Go's unicode.IsSpace, written out here so that the test does not read the constant it checks
# (F4 of the external review of exchange 3; WAG's check of it, the planted defect 02-c).
GO_SPACES = [0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x20, 0x85, 0xA0, 0x1680, 0x2000, 0x2001, 0x2002, 0x2003,
             0x2004, 0x2005, 0x2006, 0x2007, 0x2008, 0x2009, 0x200A, 0x2028, 0x2029, 0x202F, 0x205F, 0x3000]


def _go_space(name):
    """The GO_SPACE a script assigns, read from its source (the scripts run when imported)."""
    import ast
    with open(os.path.join(HERE, name + ".py"), encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    found = [ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == "GO_SPACE" for t in n.targets)]
    if len(found) != 1:
        raise AssertionError(f"{name}.py assigns GO_SPACE {len(found)} times")
    return found[0]


def goal_instance(iid, goal, primary=False, by=None, order=1, spaced=False, unresolved=False):
    """An instance of t.1 for its goal: practical reasoning concluding should_be_performed(tax), its
    premises in the order given, a formula with spaces if asked, a premise unresolved if asked."""
    ps = [{"role": "premise", "formula": "goal_of_agent( g , " + goal + " )" if spaced else "goal_of_agent(g," + goal + ")"},
          {"role": "premise", "formula": "would_bring_about(tax," + goal + ")"},
          {"role": "exception", "formula": "side_effect(tax)"}]
    if unresolved:
        ps[1]["formula"] = {"unresolved": "which effect"}
    ins = {"id": iid, "primary": primary, "scheme": {"walton_id": "practical_reasoning2"},
           "premises": ps[::order], "conclusion": {"formula": "should_be_performed(tax)"}}
    if by:
        ins["by"] = by
    return ins


def target_claim(*instances):
    return {"kialo_claim_id": "t.1", "instances": list(instances)}


class StructuralTarget(unittest.TestCase):
    """Cases TS1-TS6 (d086-first-gold.md §6; F6 of the external review of exchange 3):
    target_instance_v2 names a secondary target by its structure; target_instance keeps its
    meaning. TS7, the Go measure on the same fixtures, is TestStructuralTargetMatchesPython."""

    def values(self, S, instance, formula="should_be_performed(tax)", part="conclusion"):
        item = target("t.1", instance, part, formula)
        return ag.field_value("target_instance", item, S), ag.field_value("target_instance_v2", item, S)

    def test_ts1_two_reconstructions_with_one_signature(self):
        S = {"t.1": target_claim(goal_instance("t.1#1", "env", primary=True), goal_instance("t.1#2", "env"),
                                 goal_instance("t.1#3", "health"))}
        v1a, v2a = self.values(S, "t.1#2")
        v1b, v2b = self.values(S, "t.1#3")
        self.assertEqual(v1a, v1b)  # the historical field: one signature
        self.assertEqual(v1a, "t.1 secondary:practical_reasoning2:should_be_performed(tax)")
        self.assertNotEqual(v2a, v2b)
        self.assertEqual(v2a, "t.1 secondary:practical_reasoning2:should_be_performed(tax)"
                              "[exception=side_effect(tax);premise=goal_of_agent(g,env);premise=would_bring_about(tax,env)]by=")

    def test_ts2_the_same_reconstruction_however_written(self):
        A = {"t.1": target_claim(goal_instance("t.1#1", "env", primary=True), goal_instance("t.1#2", "env"))}
        B = {"t.1": target_claim(goal_instance("t.1#1", "env", primary=True), goal_instance("t.1#2", "env", order=-1, spaced=True))}
        self.assertEqual(self.values(A, "t.1#2"), self.values(B, "t.1#2"))

    def test_ts3_a_primary_target_is_its_claims_primary(self):
        A = {"t.1": target_claim(goal_instance("t.1#1", "env", primary=True))}
        B = {"t.1": target_claim(goal_instance("t.1#1", "health", primary=True))}
        self.assertEqual(self.values(A, "t.1#1"), ("t.1 primary", "t.1 primary"))
        self.assertEqual(self.values(B, "t.1#1"), ("t.1 primary", "t.1 primary"))

    def test_ts4_a_premise_unresolved(self):
        S = {"t.1": target_claim(goal_instance("t.1#1", "env", primary=True), goal_instance("t.1#2", "env", unresolved=True))}
        v1, v2 = self.values(S, "t.1#2")
        self.assertEqual(v1, "t.1 secondary:practical_reasoning2:should_be_performed(tax)")
        self.assertEqual(v2, ag.UNRESOLVED)

    def test_ts5_by_the_discussion_or_the_claims_own(self):
        S = {"t.1": target_claim(goal_instance("t.1#1", "env", primary=True), goal_instance("t.1#2", "env"),
                                 goal_instance("t.1#3", "env", by="the discussion"))}
        self.assertEqual(self.values(S, "t.1#2")[0], self.values(S, "t.1#3")[0])
        self.assertNotEqual(self.values(S, "t.1#2")[1], self.values(S, "t.1#3")[1])
        self.assertTrue(self.values(S, "t.1#3")[1].endswith("]by=the discussion"))

    def test_ts6_an_unsettled_relation_leaves_both_out(self):
        S = {"t.1": target_claim(goal_instance("t.1#1", "env", primary=True), goal_instance("t.1#2", "env"))}
        self.assertEqual(self.values(S, "t.1#2", formula={"unresolved": "which formula"}), (ag.UNRESOLVED, ag.UNRESOLVED))
        self.assertIn("target_instance_v2", ag.RELATION_FIELDS)


class MalformedShapes(unittest.TestCase):
    """Cases TS8 and TS10 (d086-first-gold.md §6; the independent check of F3, F5 and F6), read as Go
    reads them; TestTS9ParityWithPythonOnEveryShape compares every value with the Go measure."""

    def test_ts8_premises_that_are_not_a_list_are_none(self):
        for premises in ("ab", {"x": 1, "y": 2}, 5, True):
            with self.subTest(premises=premises):
                ins = goal_instance("t.1#2", "env")
                ins["premises"] = premises
                S = {"t.1": target_claim(goal_instance("t.1#1", "env", primary=True), ins)}
                item = target("t.1", "t.1#2", "conclusion", "should_be_performed(tax)")
                self.assertEqual(ag.field_value("target_instance_v2", item, S),
                                 "t.1 secondary:practical_reasoning2:should_be_performed(tax)[]by=")

    def test_ts10_the_primary_as_go_reads_it(self):
        first = {"id": "t.1#1", "primary": False, "conclusion": {"formula": "first(x)"}}
        for value in ("true", 1):
            with self.subTest(primary=value):
                later = {"id": "t.1#2", "primary": value, "conclusion": {"formula": "second(x)"}}
                claim = target_claim(first, later)
                self.assertIs(ag.primary(claim), first)
                item = target("t.1", None, "conclusion", None)
                self.assertEqual(ag.field_value("target_formula", item, {"t.1": claim}), "first(x)")
        # The boolean true marks the primary wherever it is; the first object stands in only when none is marked.
        marked = dict(first, id="t.1#2", primary=True)
        self.assertIs(ag.primary(target_claim(first, marked)), marked)
        self.assertEqual(ag.primary(target_claim(7, first))["id"], "t.1#1")

    def test_ts10_instances_that_are_not_a_list_or_not_objects(self):
        item = target("t.1", None, "conclusion", "should_be_performed(tax)")
        for insts in (5, "ab", None, []):
            with self.subTest(instances=insts):
                claim = {"kialo_claim_id": "t.1", "instances": insts}
                self.assertEqual(ag.instances(claim), "")
                self.assertEqual(ag.primary(claim), {})
                self.assertEqual(ag.field_value("target_instance", item, {"t.1": claim}), ag.UNRESOLVED)
        # An entry that is not an object is an instance of no scheme and no conclusion, as in Go.
        claim = target_claim(7, goal_instance("t.1#1", "env", primary=True))
        self.assertEqual(ag.instances(claim), ":|practical_reasoning2:should_be_performed(tax)")
        # An empty instance is an instance: the claim's primary.
        self.assertEqual(ag.field_value("target_instance", item, {"t.1": target_claim({})}), "t.1 primary")


class CompactParity(unittest.TestCase):
    """compact() removes what Go's strings.Fields removes, and keeps U+001C-U+001F, as Go does."""

    def test_go_spaces_are_removed(self):
        for cp in GO_SPACES:
            with self.subTest(codepoint=hex(cp)):
                self.assertEqual(ag.compact("p(a" + chr(cp) + "b)"), "p(ab)")

    def test_what_go_keeps_is_kept(self):
        for cp in (0x1C, 0x1D, 0x1E, 0x1F, 0x200B, 0xFEFF):
            with self.subTest(codepoint=hex(cp)):
                f = "p(a" + chr(cp) + "b)"
                self.assertEqual(ag.compact(f), f)
                self.assertNotEqual(ag.compact(f), ag.compact("p(ab)"))

    def test_the_three_copies_are_gos_set(self):
        want = "".join(chr(cp) for cp in GO_SPACES)
        # GS1: the shared reader's copy too (gojson.GO_SPACE), the fourth.
        for name in ("agreement", "validate", "to_wag", "gojson"):
            with self.subTest(module=name):
                self.assertEqual(sorted(_go_space(name)), sorted(want))



class GoReading(unittest.TestCase):
    """AG1 and AG2 (docs/annotation-records.md §11; N6 of the independent check of F1, F2 and F4): a
    value is compared as the Go measure reads it."""

    def test_the_scheme_as_written(self):
        # AG1: Go's FieldIn reads walton_id as written; agreement.py took Python's whitespace off it.
        item = lambda wid: {"instances": [{"primary": True, "scheme": {"walton_id": wid}}]}
        for wid in (" analogy", "analogy ", "analogy\u001c", "\u001canalogy"):
            with self.subTest(walton_id=repr(wid)):
                self.assertEqual(ag.field_value("scheme", item(wid), {}), wid)
                self.assertNotEqual(ag.field_value("scheme", item(wid), {}), ag.field_value("scheme", item("analogy"), {}))
        self.assertEqual(ag.field_value("scheme", item("analogy"), {}), "analogy")

    def test_split_formula_trims_gos_spaces_only(self):
        # AG2: Go's splitFormula trims with strings.TrimSpace; U+001C to U+001F are kept.
        self.assertEqual(ag.split_formula("p( a\u001c , b\u00a0)"), ("p", ["a\u001c", "b"]))
        for cp in (0x1C, 0x1D, 0x1E, 0x1F):
            with self.subTest(codepoint=hex(cp)):
                self.assertEqual(ag.split_formula("p(a" + chr(cp) + ",b)"), ("p", ["a" + chr(cp), "b"]))
                self.assertEqual(ag.split_formula("q" + chr(cp) + "(a)"), ("q" + chr(cp), ["a"]))
                # At the formula's ends too (the check's T4: Python's strip there took them off).
                self.assertEqual(ag.split_formula(chr(cp) + "p(a)"), (chr(cp) + "p", ["a"]))
                self.assertEqual(ag.split_formula("p(a)" + chr(cp)), ("p(a)" + chr(cp), []))
        for cp in GO_SPACES:
            with self.subTest(codepoint=hex(cp)):
                self.assertEqual(ag.split_formula(chr(cp) + "p(" + chr(cp) + "a" + chr(cp) + ")" + chr(cp)), ("p", ["a"]))

class EveryFieldEveryShape(unittest.TestCase):
    """Case TS11 (docs/d086-first-gold.md §6): every field read as Go's FieldIn reads it, on any shape, with
    no exception (the parity itself is TestTS11ParityWithPythonOnEveryField, in Go); SC23: an instance id is
    read whole; AN1, AN2: the files read as Go reads them."""

    def test_plain_fields_are_texts_else_none(self):
        for v, want in ((None, "none"), ("", "none"), ("none", "none"), ("x", "x"), (" x ", " x "), (3, "none"),
                        (0, "none"), (1.5, "none"), (True, "none"), (False, "none"), ([], "none"), (["x"], "none"),
                        ({}, "none"), ({"a": 1}, "none")):
            with self.subTest(v=v):
                item = {"role": {"kind": v, "polarity": v}, "evidence": {"status": v},
                        "target": {"actual": {"claim": v, "part": "premise"}},
                        "instances": [{"primary": True, "scheme": {"walton_id": v, "fit": v}}]}
                for f in ("scheme", "fit", "role", "polarity", "target_claim", "evidence"):
                    self.assertEqual(ag.field_value(f, item, {}), want, f)

    def test_containers_that_are_not_objects(self):
        for v in (None, "x", 3, ["x"], True):
            with self.subTest(v=v):
                item = {"role": v, "evidence": v, "target": v, "instances": [{"primary": True, "scheme": v, "bindings": v}]}
                values = {f: ag.field_value(f, item, {}) for f in ag.FIELDS}
                for f in ("scheme", "fit", "role", "polarity", "target_claim", "target_part", "evidence"):
                    self.assertEqual(values[f], "none", f)
                self.assertEqual(values["cq"], "")
                self.assertEqual(values["bindings"], "")
                item = {"target": {"actual": v}}
                self.assertEqual(ag.field_value("target_claim", item, {}), "none")

    def test_a_part_cut_trimmed_its_case_kept(self):
        for part, want in (("premise", "premise"), ("Premise", "Premise"), (" premise", "premise"), ("premise\u3000", "premise"),
                           ("premise: f(x)", "premise"), ("premise(x)", "premise"), ("premises", "premises"),
                           ("argument", "argument"), (":premise", ":premise"), ("(x)", "(x)"), ("", "none"),
                           ("\u3000", "none"), (" : f", "none")):
            with self.subTest(part=part):
                self.assertEqual(ag.part_kind(part), want)
        self.assertEqual(ag.part_kind(None), "none")
        self.assertEqual(ag.part_kind(3), "none")

    def test_a_binding_that_is_not_a_text_leaves_the_bindings_unresolved(self):
        for v in (3, 1.5, True, ["x"], {"a": 1}, {"unresolved": ""}):
            with self.subTest(v=v):
                item = {"instances": [{"primary": True, "bindings": {"A": "tax", "B": v}}]}
                self.assertEqual(ag.bindings(item), ag.UNRESOLVED)
        item = {"instances": [{"primary": True, "bindings": {"A": "tax", "B": None, "C": "", "D": "none"}}]}
        self.assertEqual(ag.bindings(item), "A=tax;B=;C=;D=none")

    def test_the_first_instance_marked_primary(self):
        item = {"instances": [{"primary": False, "scheme": {"walton_id": "a"}}, {"primary": True, "scheme": {"walton_id": "b"}},
                              {"primary": True, "scheme": {"walton_id": "c"}}]}
        self.assertEqual(ag.scheme_id(item), "b")

    def test_a_target_formula_compacted(self):
        S = {"c.1": claim_with("c.1", "may_occur(x)")}
        a = ag.exact({"target": {"actual": {"claim": "c.1", "instance": "c.1#1", "part": "conclusion", "formula": " p( a , b ) "}}}, "target_formula", S)
        self.assertEqual(a, "p(a,b)")

    def test_sc23_an_instance_id_ending_in_a_newline(self):
        S = {"c.1": claim_with("c.1", "may_occur(x)")}
        S["c.1"]["instances"][1]["id"] = "c.1#2\n"
        self.assertIsNone(ag.target_instance(S, "c.1", "c.1#2\n"))
        self.assertIsNotNone(ag.target_instance(S, "c.1", "c.1#1"))

    def run_agreement(self, a_bytes):
        import subprocess, tempfile
        with tempfile.TemporaryDirectory() as d:
            pa, pb = os.path.join(d, "a.json"), os.path.join(d, "b.json")
            with open(pa, "wb") as fh:
                fh.write(a_bytes)
            with open(pb, "wb") as fh:
                fh.write(b'{"items": [{"kialo_claim_id": "1.1"}]}')
            return subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "agreement.py"), pa, pb],
                                  capture_output=True, text=True)

    def test_an1_an2_files_read_as_go_reads_them(self):
        for raw, why in ((b'{"items": [{"kialo_claim_id": "1.1"}], "items": []}', "gives the member 'items' twice in one object"),
                         (b'{"items": [{"kialo_claim_id": "1.1", "x": NaN}]}', "is not JSON (NaN is not a JSON value)"),
                         (b'{"Items": [{"kialo_claim_id": "1.1"}]}', "requires an items array"),
                         (b'{"items": [], "Items": []}', "member 'Items' is another spelling of 'items'"),
                         (b'{"items": [{"kialo_claim_id": "1.1"}], "x": 1\xc2\xa0}', "is not JSON (U+00A0 outside a string)"),
                         (b'{"items": [{"kialo_claim_id": "1.1", "x": ' + b'[' * 10001 + b']' * 10001 + b'}]}',
                          "is nested deeper than Go reads, 10,000 levels"),
                         (b'{"items": [{"kialo_claim_id": " "}]}', "item 1 needs a nonempty textual kialo_claim_id")):
            with self.subTest(why=why):
                r = self.run_agreement(raw)
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertNotIn("Traceback", r.stderr)
                self.assertEqual(r.stderr.strip().splitlines()[-1].split(": ", 1)[1], why)
        # A lone surrogate is read as U+FFFD and written out, not raised on.
        r = self.run_agreement(b'{"items": [{"kialo_claim_id": "1.1", "role": {"kind": "a\\ud800"}}]}')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr)


class WholeRunAndReader(unittest.TestCase):
    """Cases TS12, AN3-AN5 and GJ1 (d086-first-gold.md §6; the independent check of batch M)."""

    DEFAULT = object()   # bindings or premises as the other file gives them; None is a null (TS12b)

    @classmethod
    def item(cls, scheme="sign", bindings=DEFAULT, premises=DEFAULT, **fields):
        prim = {"id": "1.1#1", "primary": True, "scheme": {"walton_id": scheme, "fit": "explicit"},
                "bindings": {"S": "smoke"} if bindings is cls.DEFAULT else bindings,
                "premises": [{"role": "premise", "formula": "sign_of(smoke,fire)", "status": "explicit"}] if premises is cls.DEFAULT else premises,
                "conclusion": {"formula": "fire"}}
        it = {"kialo_claim_id": "1.1", "instances": [prim], "role": {"kind": "rebuttal", "polarity": "against"},
              "target": {"actual": {"claim": "1.0", "instance": "1.0#1", "part": "conclusion", "formula": "x"}}}
        it.update(fields)
        return it

    def run_files(self, a, b, *extra):
        import subprocess, tempfile, json as _json
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for name, doc in (("a.json", a), ("b.json", b)):
                path = os.path.join(d, name)
                with open(path, "wb") as fh:
                    fh.write(doc if isinstance(doc, bytes) else _json.dumps(doc).encode("utf-8"))
                paths.append(path)
            r = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "agreement.py"), *paths, *extra,
                                "--json", os.path.join(d, "out.json")], capture_output=True, text=True)
            # The report, read before the folder goes (TS12b).
            out = os.path.join(d, "out.json")
            self.last_report = _json.load(open(out, encoding="utf-8")) if os.path.exists(out) else None
            return r, d

    def test_ts12_the_whole_run_on_every_shape(self):
        # E1 of the check of M: the figures where the scheme agrees read the primary's bindings and
        # premises; a shape TS11 reads stopped the run with a traceback there.
        odd = [None, "text", 3, 1.5, True, [1, 2], ["S"], {"x": 1}]
        shapes = []
        for v in odd:
            shapes.append(dict(bindings=v))
        for v in ({"S": 3}, {"S": ["a"]}, {"S": {"a": 1}}, {"S": None}):
            shapes.append(dict(bindings=v))
        for v in (None, "text", 3, {"formula": "p(x)"}):
            shapes.append(dict(premises=v))
        for v in ("text", 3, ["p(x)"], None):
            shapes.append(dict(premises=[v]))
        for key in ("formula", "role", "status"):
            for v in (3, ["p(x)"], {"x": 1}, None, True):
                shapes.append(dict(premises=[{"role": "premise", "formula": "p(x)", "status": "supplied", key: v}]))
        # TS11's shapes of the other fields, through the whole run too.
        for key in ("role", "target", "evidence", "instances"):
            for v in (None, "text", 3, [1], {"x": 1}):
                shapes.append({key: v})
        for v in (None, "text", 3, [1]):
            shapes.append(dict(scheme=v))
        for n, shape in enumerate(shapes):
            for side in ("A", "B"):
                with self.subTest(n=n, shape=repr(shape)[:80], side=side):
                    kw = dict(shape)
                    if "scheme" in kw:
                        odd_item = self.item()
                        odd_item["instances"][0]["scheme"] = kw["scheme"]
                    else:
                        odd_item = self.item(**kw)
                    doc_odd, doc_ok = {"items": [odd_item]}, {"items": [self.item()]}
                    a, b = (doc_odd, doc_ok) if side == "A" else (doc_ok, doc_odd)
                    r, _ = self.run_files(a, b)
                    self.assertNotIn("Traceback", r.stderr, r.stderr)
                    self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_ts12b_the_figures_on_every_shape(self):
        # TS12b (the check of batch O, W1): the figures where the scheme agrees, as TS12 states them, against
        # an item whose binding is "smoke" and whose one premise is sign_of(smoke,fire), explicit.
        same = "sign_of(smoke,fire)"
        cases = []   # (the odd item's fields, premise figure, binding figure, the odd side's supplied count)
        for v in (None, "text", 3, 1.5, True, [1, 2], ["S"], {"x": 1}):            # bindings not an object, or no S
            cases.append((dict(bindings=v), 1.0, None, 0))
        for v in (3, ["a"], {"a": 1}, None):                                         # a value read as its text
            cases.append((dict(bindings={"S": v}), 1.0, 0.0, 0))
        for v in ("Smoke", ["smoke"]):
            cases.append((dict(bindings={"S": v}), 1.0, 1.0, 0))
        for v in (None, "text", 3, {"role": "premise", "formula": same, "status": "explicit"}):   # not a list: none
            cases.append((dict(premises=v), 0.0, 1.0, 0))
        for v in ("text", 3, [same], None):                                          # a premise not an object: left out
            cases.append((dict(premises=[v]), 0.0, 1.0, 0))
        for v in (3, [same], {"x": 1}, None, True):                                  # a formula not a text: ""
            cases.append((dict(premises=[{"role": "premise", "formula": v, "status": "supplied"}]), 0.0, 1.0, 1))
        for v in (3, ["premise"], {"x": 1}, None, True):                             # a role not a text: premise
            cases.append((dict(premises=[{"role": v, "formula": same, "status": "supplied"}]), 1.0, 1.0, 1))
        for v in (3, ["supplied"], {"supplied": 1}, None, True):                    # a status not a text: not supplied
            cases.append((dict(premises=[{"role": "premise", "formula": same, "status": v}]), 1.0, 1.0, 0))
        for kw, prem, bind, sup in cases:
            for side in ("A", "B"):
                with self.subTest(shape=repr(kw)[:80], side=side):
                    doc_odd, doc_ok = {"items": [self.item(**kw)]}, {"items": [self.item()]}
                    a, b = (doc_odd, doc_ok) if side == "A" else (doc_ok, doc_odd)
                    r, _ = self.run_files(a, b)
                    self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                    got = self.last_report["same_scheme"]
                    self.assertEqual(got, {"items": 1, "premise_jaccard_mean": prem, "binding_word_jaccard_mean": bind,
                                           "supplied_premises_A_B": [sup, 0] if side == "A" else [0, sup]})
        # A formula that is not a text is "", not its text: 3 against the formula "3" is 0 (RG2 of the check of O).
        odd = self.item(premises=[{"role": "premise", "formula": 3, "status": "explicit"}])
        ok = self.item(premises=[{"role": "premise", "formula": "3", "status": "explicit"}])
        for side in ("A", "B"):
            with self.subTest(formula=3, against="3", side=side):
                a, b = ({"items": [odd]}, {"items": [ok]}) if side == "A" else ({"items": [ok]}, {"items": [odd]})
                r, _ = self.run_files(a, b)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertEqual(self.last_report["same_scheme"]["premise_jaccard_mean"], 0.0)

    def test_an3_numbers_beyond_float64_and_formats(self):
        ok = {"items": [self.item()]}
        refused = "item 1 holds a number beyond float64's range, which Go refuses there"
        for raw in (b"1e400", b"-1e400", b"1.7976931348623159e308", b"1" + b"0" * 309):
            for where in (b'{"x": %s}', b'{"x": [%s]}', b'{"x": {"y": %s}}'):
                with self.subTest(number=raw[:20], where=where):
                    doc = b'{"items": [{"kialo_claim_id": "1.1", "notes": ' + (where % raw) + b'}]}'
                    r, d = self.run_files(doc, ok)
                    self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                    self.assertNotIn("Traceback", r.stderr)
                    self.assertEqual(r.stderr.strip().splitlines()[-1], f"{os.path.join(d, 'a.json')}: {refused}")
        largest_int = str(int(1.7976931348623157e308)).encode()
        for raw in (b"1.7976931348623158e308", b"1e-400", largest_int):
            with self.subTest(read=raw[:20]):
                r, _ = self.run_files(b'{"items": [{"kialo_claim_id": "1.1", "notes": {"x": ' + raw + b'}}]}', ok)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        # AN3b: Go's limit for an integer is the halfway point above the largest float64 (rounded up, out of
        # range); one below it, and the largest float64 as an integer plus one, are read. A second item too.
        limit = 2 ** 1024 - 2 ** 970
        for raw, read in ((str(limit).encode(), False), (str(limit - 1).encode(), True),
                          (str(int(1.7976931348623157e308) + 1).encode(), True)):
            with self.subTest(limit=raw[-12:], read=read):
                r, d = self.run_files(b'{"items": [{"kialo_claim_id": "1.1", "notes": {"x": ' + raw + b'}}]}', ok)
                self.assertEqual(r.returncode, 0 if read else 1, r.stdout + r.stderr)
                if not read:
                    self.assertEqual(r.stderr.strip().splitlines()[-1], f"{os.path.join(d, 'a.json')}: {refused}")
        r, d = self.run_files(b'{"items": [{"kialo_claim_id": "1.1"}, {"kialo_claim_id": "1.2", "x": 1e400}]}', ok)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertEqual(r.stderr.strip().splitlines()[-1],
                         f"{os.path.join(d, 'a.json')}: item 2 holds a number beyond float64's range, which Go refuses there")
        # Outside the items Go reads a number raw: read.
        r, _ = self.run_files(b'{"x": 1e400, "items": [{"kialo_claim_id": "1.1"}]}', ok)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for fmt, shown in ((b'""', "''"), (b"2", "2"), (b'"wag-annotation/3"', "'wag-annotation/3'"),
                           (b'" wag-annotation/1"', "' wag-annotation/1'"), (b'"WAG-annotation/1"', "'WAG-annotation/1'"),
                           (b'"wag-annotation/2 "', "'wag-annotation/2 '")):                    # AN3b: no near miss
            with self.subTest(format=fmt):
                r, d = self.run_files(b'{"format": ' + fmt + b', "items": [{"kialo_claim_id": "1.1"}]}', ok)
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertEqual(r.stderr.strip().splitlines()[-1],
                                 f"{os.path.join(d, 'a.json')}: its format {shown} is not wag-annotation/1 or wag-annotation/2")

    def test_an4_null_items_a_claim_twice_an_odd_id_a_null_format(self):
        ok = {"items": [self.item()]}
        r, _ = self.run_files(b'{"items": null}', ok)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r, d = self.run_files(b'{"items": [{"kialo_claim_id": "1.1"}, {"kialo_claim_id": "1.1"}]}', ok)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertEqual(r.stderr.strip().splitlines()[-1], f"{os.path.join(d, 'a.json')}: two items are 1.1")
        r, _ = self.run_files(b'{"items": [{"kialo_claim_id": "\\u001c"}]}', ok)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r, _ = self.run_files(b'{"format": null, "items": [{"kialo_claim_id": "1.1"}]}', ok)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_an5_the_other_files_given_read_by_the_shared_reader(self):
        import tempfile
        ok = {"items": [self.item()]}
        bad = {"twice": (b'{"a": 1, "a": 2}', "gives the member 'a' twice in one object"),
               "nan": (b'{"a": NaN}', "is not JSON (NaN is not a JSON value)"),
               "deep": (b'{"a": ' + b"[" * 10001 + b"]" * 10001 + b"}", "is nested deeper than Go reads, 10,000 levels")}
        for flag in ("--assigned", "--case", "--families", "--pilot"):                         # --pilot: AN5b
            for name, (raw, why) in bad.items():
                with self.subTest(flag=flag, file=name):
                    with tempfile.TemporaryDirectory() as d:
                        path = os.path.join(d, "given.json")
                        with open(path, "wb") as fh:
                            fh.write(raw)
                        r, _ = self.run_files(ok, ok, flag, path)
                        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                        self.assertNotIn("Traceback", r.stderr)
                        self.assertEqual(r.stderr.strip().splitlines()[-1], f"{path}: {why}")

    def test_gj1_the_reader_loaded_by_its_path(self):
        # N6 of the check of M: each copy of agreement.py uses the gojson.py beside it; sys.path and
        # sys.modules keep no trace of the load.
        import shutil, tempfile
        folders = []
        for k in range(2):
            d = tempfile.mkdtemp()
            self.addCleanup(shutil.rmtree, d, True)     # N4 of the check of O: no folder left behind
            for name in ("agreement.py", "gojson.py"):
                shutil.copy(os.path.join(HERE, name), d)
            with open(os.path.join(d, "gojson.py"), "a", encoding="utf-8") as fh:
                fh.write(f"\nWHICH = {k}\n")
            folders.append(d)
        sentinel = type(sys)("gojson")
        sys.modules["gojson"] = sentinel
        path = list(sys.path)
        try:
            for k, d in enumerate(folders):
                spec = importlib.util.spec_from_file_location(f"agreement_copy_{k}", os.path.join(d, "agreement.py"))
                m = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(m)
                self.assertEqual(m.go_load.__globals__["WHICH"], k)
                self.assertEqual(os.path.dirname(m.go_load.__globals__["__file__"]), d)
                self.assertEqual(sys.path, path)
                self.assertIs(sys.modules["gojson"], sentinel)
                self.assertNotIn("wag_gojson", sys.modules)
        finally:
            sys.modules.pop("gojson", None)
        # Run as CI runs the scripts (-I without -B): no bytecode beside them.
        import subprocess
        d = folders[0]
        r = subprocess.run([sys.executable, "-I", os.path.join(d, "agreement.py"), "--help"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(os.path.join(d, "__pycache__")), os.listdir(d))


class AcceptedReadings(unittest.TestCase):
    """D115 (2026-11-29): a gold's accepted reading of a target counts as its target where the other
    side chose it, on the target fields, and its question is compared with that reading's."""

    FIELDS = ("target_claim", "target_part", "target_instance", "target_instance_v2", "target_formula", "cq")

    def report(self, change):
        import copy, json, subprocess, tempfile
        with open(os.path.join(HERE, "gold.json"), encoding="utf-8") as fh:
            gold = json.load(fh)
        other = copy.deepcopy(gold)
        other["annotator"] = "model-x"
        it = next(i for i in other["items"] if i["kialo_claim_id"] == "13292.141")
        it["target"].pop("accepted", None)
        change(it)
        with tempfile.TemporaryDirectory() as d:
            files = []
            for name, doc in (("gold.json", gold), ("other.json", other)):
                path = os.path.join(d, name)
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(doc, fh, ensure_ascii=False)
                files.append(path)
            out = os.path.join(d, "report.json")
            r = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "agreement.py"), *files, "--json", out],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(out, encoding="utf-8") as fh:
                rep = json.load(fh)
        return {f: [x for x in rep["disagreements"].get(f, []) if x["claim"] == "13292.141"] for f in self.FIELDS}

    @staticmethod
    def at_reading(cq):
        def change(it):
            it["target"]["actual"] = {"claim": "13292.2", "instance": "13292.2#1", "part": "premise",
                                      "formula": "instance(meat_production,significant_ghg_source)"}
            it["role"]["cq"] = cq
        return change

    def test_an_annotators_own_readings_do_not_count(self):
        # Only the gold's file (annotator "gold") has accepted readings that count. An annotator's item that
        # lists its own earns nothing at a third place, with an adjudication or without (the review of D115's
        # commit, W1: a model's reply may carry any key); the same item in the gold's file counts.
        import copy, json, subprocess, tempfile
        with open(os.path.join(HERE, "gold.json"), encoding="utf-8") as fh:
            gold = json.load(fh)
        g141 = next(i for i in gold["items"] if i["kialo_claim_id"] == "13292.141")
        g141["target"].pop("accepted")
        own = dict(g141["target"]["actual"])

        def disagree(annotator, adjudication, swap=False):
            other = copy.deepcopy(gold)
            other["annotator"] = annotator
            it = next(i for i in other["items"] if i["kialo_claim_id"] == "13292.141")
            if not adjudication:
                it.pop("adjudication")
            it["target"]["actual"].update(instance="13292.2#3", formula="causes(significant_ghg_emissions,climate_change_driven)")
            it["target"]["accepted"] = [dict(own, cq=it["role"]["cq"], why="the gold's own target")]
            base = copy.deepcopy(gold)
            if swap:  # the item with the readings is the gold's; the other file is an annotator's
                base["annotator"] = "model-y"
            with tempfile.TemporaryDirectory() as d:
                files = []
                for name, doc in (("a.json", base), ("b.json", other)):
                    path = os.path.join(d, name)
                    with open(path, "w", encoding="utf-8") as fh:
                        json.dump(doc, fh, ensure_ascii=False)
                    files.append(path)
                out = os.path.join(d, "report.json")
                r = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "agreement.py"), *files, "--json", out],
                                   capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                with open(out, encoding="utf-8") as fh:
                    rep = json.load(fh)
            return [x["claim"] for x in rep["disagreements"].get("target_formula", []) if x["claim"] == "13292.141"]

        self.assertEqual(disagree("model-x", adjudication=False), ["13292.141"])
        self.assertEqual(disagree("model-x", adjudication=True), ["13292.141"])
        self.assertEqual(disagree("gold", adjudication=True, swap=True), [])

    def test_at_the_accepted_reading_with_its_question(self):
        for f, d in self.report(self.at_reading("14 CQ1")).items():
            self.assertEqual(d, [], f)

    def test_at_the_accepted_reading_with_another_question(self):
        rep = self.report(self.at_reading("28 CQ1"))
        for f in ("target_claim", "target_part", "target_instance", "target_formula"):
            self.assertEqual(rep[f], [], f)
        self.assertEqual(len(rep["cq"]), 1)

    def test_at_the_golds_own_target(self):
        for f, d in self.report(lambda it: None).items():
            self.assertEqual(d, [], f)

    def test_at_a_third_place(self):
        def change(it):
            it["target"]["actual"] = {"claim": "13292.2", "instance": "13292.2#3", "part": "premise",
                                      "formula": "causes(significant_ghg_emissions,climate_change_driven)"}
        rep = self.report(change)
        self.assertEqual(len(rep["target_formula"]), 1)
        self.assertEqual(len(rep["target_instance"]), 1)


if __name__ == "__main__":
    unittest.main()
