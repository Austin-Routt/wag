"""DRAFT, not applied: the walton.yml edits of proposal D019-D020-D024-D026, version 6 (the rule family; change 6 (a),
item A1), written as the ops of edits.py.

Nothing imports this file, and no tool reads it: walton.yml, changes.json and the CHANGELOG are made from edits.py
alone (check/run.sh). At the application, after the proposal's independent review (change 6's D047 review) and with
the owner's answers to its choices (C1)-(C7), this list is copied into edits.py as its block RULES_F20, after
CHANGE5_D173, and `OPS += ... + CHANGE5_D173` becomes `OPS += ... + CHANGE5_D173 + RULES_F20`. The ops take the
proposed texts of the choices; another answer changes the ops that its choice names. Line numbers are those of the
ORIGINAL file (2068 lines, SHA-256 1976202ac6bd538526ea75488659ec9880641ec03534d6e098f6f6dd1bcc099c), as in
edits.py; each op applies to the text that line has once every earlier op of edits.py has been applied.

What the ops do (the proposal's effects name the rest: links.json, families.json, positions.json, questions.json,
the catalogue, the extended game, the guidelines, the gold):
  - defeasible_modus_ponens (D020, D019): the rule premise defeasibly_implies(A,B), and the exception rule_excepted(A,B);
  - established_rule (D024): the exceptions conflicting_or_overriding_rule(R,C) and rule_exception_or_excuse(R,C);
  - established_rule_actor (D025), added after established_rule;
  - rule (D026, choice (C2)): its lines deleted; rule_evaluative and rule_prescriptive added in its place;
  - regulative_rule (D105): the premise addressee_of(A,X), and the exception excuse_or_overriding_duty(A,X) in place
    of the 0-ary excuse;
  - exceptional (D104, choice (C1); point (e)): R and X in its formulas, the assumption exception_backed(R,X) in place
    of the duplicate case_exception(A), and its source's page, p. 147;
  - bridge_from_exceptional_case (D108, choice (C5)), added after exceptional;
  - precedent_slippery_slope (point (a)): its conclusion names the rule, not case_exception(R,C0);
  - the templates: eighteen added, three changed (point (b)), excuse/0 removed (point (f)).

Checked on 2026-12-24 (change 6 (a), item A1) in a scratch copy, never in this tree: edits.py's OPS with this list
added, applied to the original rebuilt from walton.diff (its SHA-256 as above), give a walton.yml that loads, whose
nine schemes equal the proposal's (`wag-cli --proposal ... --proposal-walton` with rule deleted) formula for formula,
meta for meta and template for template, with no other line changed.
"""
from edits import ADD, OWN, delete, insert, sub

_F20 = ("the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, "
        "D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28)")
_D019 = _F20 + "; D019: defeasible modus ponens gets an exception for the case at hand, which names the rule's two ends"
_D020 = _F20 + "; D020: its rule premise is defeasibly_implies(A,B), which walton.yml had unused, not the strict implies(A,B)"
_D024 = (_F20 + "; D024: the established rule's exceptions, a conflicting or overriding rule (55.1 CQ2) and an exceptional "
         "case or excuse (55.1 CQ3), each scoped to the rule R and the conclusion C, as the schemes library has them")
_D025 = (_F20 + "; D025: the established rule's actor and action form, beside the generic form, as the schemes library's "
         "established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate")
_D026 = (_F20 + "; D026: argument from rules (55.2) bound an evaluation E and a conduct C in every formula, the book's "
         "slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))")
_D104 = (_F20 + "; D104: the exceptional case names its rule R and its case X (choice (C1): every formula names R, and "
         "every one but the general major premise names X); exception_backed(R,X), 56/CQ2 presumed, replaces the "
         "duplicate case_exception(A)")
_D105 = (_F20 + "; D105: the regulative rule names its addressee, addressee_of(A,X), and scopes its excuse to the agent "
         "and the act, excuse_or_overriding_duty(A,X), as the schemes library has them; the 0-ary excuse goes")
_D108 = (_F20 + "; D108: from the exceptional case to the established rule's exception, a bridge with three premises "
         "(choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)")
_PA = (_F20 + "; point (a), registered under D104: the precedent slope's conclusion names the rule, so that it still "
       "meets the exceptional case's premise case_exception(R,X) for the same rule and case")
_PE = _F20 + "; point (e): the exceptional case's source is Walton 1995, p. 147, where the scheme is; p. 148 holds the argument from precedent"
_PB = (_F20 + "; point (b): a template corrected, our own words or the schemes library's (applicable/1 of a rule, not of "
       "an argument; the book's slash printed as 'prohibited -obligatory-' in the obligation form)")
_PF = _F20 + "; point (f), D105: excuse/0 goes with the 0-ary excuse; it is used by no scheme"
_T = "template for proposal D019-D020-D024-D026's schemes, in our own words"
_TL = "template for proposal D019-D020-D024-D026's schemes, the schemes library's (D024, D025, D105)"
_TC4 = ("template for proposal D019-D020-D024-D026's schemes, in our own words (choice (C4): the schemes library's "
        "repeats eight words of 55.3's rebuttal factor, D043)")

RULES_F20 = [
    # ---- the templates: eighteen added, in alphabetical order, three changed, one removed --------------------------
    insert(18, '  action_rule_excuse/4: "Case %s supplies an exception, extenuating circumstance or excuse under rule %s for actor %s\'s noncompliance with action %s."', ADD, _TL),
    insert(19, '  addressee_of/2: "%s is subject to the rule concerning %s."', ADD, _TL),
    sub(34, '"Argument %s is applicable."', '"Rule %s applies to the case at hand."', OWN, _PB),
    insert(76, '  case_exception/2: "%[2]s is an exception to %[1]s."', ADD, _T),
    insert(77, '  case_of/2: "%s is a conclusion about the case %s."', ADD, _T),
    insert(97, '  conflicting_action_rule/4: "In case %s, an established rule conflicts with or overrides rule %s for actor %s and action %s."', ADD, _TL),
    insert(97, '  conflicting_or_overriding_rule/2: "Another established rule conflicts with or overrides rule %s in its application to conclusion %s."', ADD, _TL),
    sub(118, '"One must not do what is prohibited -obligatory-."',
        '"What is obligatory must be done, and what is prohibited must not be done."', OWN, _PB),
    insert(123, '  established_action_rule/4: "In case %s, rule %s is established for actor %s and requires action %s as an instance of its action types."', ADD, _TL),
    insert(123, '  established_action_warrant/4: "In case %s, established rule %s obliges actor %s to perform included action %s unless a relevant exception applies."', ADD, _TL),
    insert(124, '  evaluation_justified/1: "The evaluation %s is justified."', ADD, _T),
    insert(130, '  exception_backed/2: "Unless %[2]s is a recognized kind of exception to %[1]s, there is evidence that the rule does not reach that case."', ADD, _T),
    insert(131, '  excuse_or_overriding_duty/2: "%s has a good excuse, or a weightier duty, that sets aside the rule on %s."', ADD, _TC4),
    delete(132, '  excuse/0: "The agent has an adequate excuse or an overriding duty."', OWN, _PF),
    sub(248, '"%s is prohibited -obligatory-."', '"%s is obligatory."', OWN, _PB),
    insert(323, '  rule_conduct/2: "When %s is the case, the conduct %s is required."', ADD, _T),
    insert(323, '  rule_evaluation/2: "When %s is the case, the evaluation %s is justified."', ADD, _T),
    insert(323, '  rule_excepted/2: "The defeasible rule from %s to %s has an exception in this case."', ADD, _T),
    insert(323, '  rule_exception_or_excuse/2: "An exceptional case or an adequate excuse defeats rule %s in its application to conclusion %s."', ADD, _TL),
    insert(326, '  rule_waived/2: "%s can be waived for %s."', ADD, _T),
    insert(388, '  waivable_for_exceptions/1: "%s can be waived for a case that is an exception to it."', ADD, _T),
    insert(388, '  waiver_takes_effect/2: "The waiver of %s for %s takes effect, since the rule\'s own terms except the case or the waiver has been granted."', ADD, _T),

    # ---- precedent_slippery_slope (inserted after line 1573 by ADDITIONS): point (a) ---------------------------------
    sub(1573, "¬case_exception(C0)", "¬case_exception(R,C0)", OWN, _PA, scheme="precedent_slippery_slope"),

    # ---- rule (lines 1618-1629): retired (D026, choice (C2)); line 1630, the blank line after it, stays ---------------
] + [delete(n, before, OWN, _D026, scheme="rule") for n, before in [
    (1618, "  - id: rule"),
    (1619, "    meta:"),
    (1620, "      title: Argument From Rules - From Rules"),
    (1621, "      source: >"),
    (1622, '             Peter Jan Schellens and Menno De Jong, "Argumentation Schemes in Persuasive  Brochures.'),
    (1623, '             "Argumentation 18, 2004, p. 311.'),
    (1624, "    variables: [E,A,C] "),
    (1625, "    conclusions:"),
    (1626, "      - evaluation_justified(E,C)"),
    (1627, "    premises:"),
    (1628, "      - evaluation(A,E,C)"),
    (1629, "      - case(A)"),
]] + [insert(1617, text, ADD, _D026, scheme="rule_evaluative") for text in [
    "  - id: rule_evaluative",
    "    meta:",
    "      title: Argument From Rules - Evaluative Form",
    "      source: >",
    "        Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes. Cambridge University",
    "        Press, ch. 9, entry 55.2 (its evaluative reading), p. 343. Peter Jan Schellens and Menno De Jong,",
    '        "Argumentation Schemes in Persuasive Brochures." Argumentation 18, 2004, p. 311. Decision D026.',
    "    variables: [A,E]",
    "    conclusions:",
    "      - evaluation_justified(E)",
    "    premises:",
    "      - rule_evaluation(A,E)",
    "      - case(A)",
    "",
]] + [insert(1617, text, ADD, _D026, scheme="rule_prescriptive") for text in [
    "  - id: rule_prescriptive",
    "    meta:",
    "      title: Argument From Rules - Prescriptive Form",
    "      source: >",
    "        Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes. Cambridge University",
    "        Press, ch. 9, entry 55.2 (its prescriptive reading), p. 343. Peter Jan Schellens and Menno De Jong,",
    '        "Argumentation Schemes in Persuasive Brochures." Argumentation 18, 2004, p. 311. Decision D026.',
    "    variables: [A,C]",
    "    conclusions:",
    "      - is_required(C)",
    "    premises:",
    "      - rule_conduct(A,C)",
    "      - case(A)",
]] + [
    # ---- regulative_rule (lines 1631-1643): D105 ---------------------------------------------------------------------
    insert(1641, "      - addressee_of(A,X)", OWN, _D105, scheme="regulative_rule"),
    sub(1643, "- excuse", "- excuse_or_overriding_duty(A,X)", OWN, _D105, scheme="regulative_rule"),

    # ---- exceptional (lines 1645-1658): D104, point (e) --------------------------------------------------------------
    sub(1650, "p. 148", "p. 147", OWN, _PE, scheme="exceptional"),
    sub(1651, "[A,X]", "[R,X]", OWN, _D104, scheme="exceptional"),
    sub(1653, "rule_waived(A)", "rule_waived(R,X)", OWN, _D104, scheme="exceptional"),
    sub(1655, "rule_can_waived(X)", "waivable_for_exceptions(R)", OWN, _D104, scheme="exceptional"),
    sub(1656, "case_exception(A)", "case_exception(R,X)", OWN, _D104, scheme="exceptional"),
    sub(1658, "case_exception(A)", "exception_backed(R,X)", OWN, _D104, scheme="exceptional"),
] + [insert(1659, text, ADD, _D108, scheme="bridge_from_exceptional_case") for text in [
    "  - id: bridge_from_exceptional_case",
    "    meta:",
    "      title: From an Exceptional Case to the Established Rule's Exception (bridge)",
    "      source: >",
    "        WAG's bridge (decisions D108 and D024): when an established rule R can be waived for a case X (the argument",
    "        for an exceptional case, compendium entry 56, p. 344), the waiver takes effect (the rule's own terms except",
    "        the case, or the waiver has been granted) and C is the conclusion about X, an exceptional case defeats R in",
    "        its application to C, the exception rule_exception_or_excuse(R,C) that the argument from an established",
    "        rule takes for its third question (55.1, p. 343). Walton (A Pragmatic Theory of Fallacy, 1995, p. 147)",
    "        presents the exceptional case as the critic's reply to that question, and so does the book itself (pp.",
    "        71-72), where the scheme for it follows the established rule's third question. Not in the compendium.",
    "    variables: [R,X,C]",
    "    conclusions:",
    "      - rule_exception_or_excuse(R,C)",
    "    premises:",
    "      - rule_waived(R,X)",
    "      - waiver_takes_effect(R,X)",
    "      - case_of(C,X)",
    "",
]] + [
    # ---- defeasible_modus_ponens (lines 1798-1805): D020, D019 -------------------------------------------------------
    sub(1803, "implies(A,B)", "defeasibly_implies(A,B)", OWN, _D020, scheme="defeasible_modus_ponens"),
    insert(1805, "    exceptions:", OWN, _D019, scheme="defeasible_modus_ponens"),
    insert(1805, "      - rule_excepted(A,B)", OWN, _D019, scheme="defeasible_modus_ponens"),

    # ---- established_rule (lines 1807-1819): D024 --------------------------------------------------------------------
    insert(1819, "    exceptions:", OWN, _D024, scheme="established_rule"),
    insert(1819, "      - conflicting_or_overriding_rule(R,C)", OWN, _D024, scheme="established_rule"),
    insert(1819, "      - rule_exception_or_excuse(R,C)", OWN, _D024, scheme="established_rule"),
] + [insert(1820, text, ADD, _D025, scheme="established_rule_actor") for text in [
    "  - id: established_rule_actor",
    "    meta:",
    "      title: Argument from an Established Rule - Actor and Action Form",
    "      source: >",
    "        Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes. Cambridge University",
    "        Press, ch. 9, entry 55.1, p. 343. As the schemes library has it (decision D025): the case, the rule, the",
    "        agent and the action type the entry names.",
    "    variables: [C,R,P,A]",
    "    conclusions:",
    "      - must_do(P,A)",
    "    premises:",
    "      - established_action_rule(C,R,P,A)",
    "      - established_action_warrant(C,R,P,A)",
    "    exceptions:",
    "      - conflicting_action_rule(C,R,P,A)",
    "      - action_rule_excuse(C,R,P,A)",
    "",
]]
