# walton.yml cleanup: changelog

Input: `walton.yml` from `walton-argumentation-schemes-for-carneades-4-master` (2068 lines, 111 schemes, SHA-256 `1976202ac6bd538526ea75488659ec9880641ec03534d6e098f6f6dd1bcc099c`). Output: `walton.yml` (3053 lines, after a 5-line notice of the modification that the licence asks for, `tools/header.txt`): 110 of the upstream 111 schemes, in the same order, 49 of them changed by the owner's decisions (`ad_baculum`, `alternative_cognitive`, `alternative_normative`, `analogy`, `appeal_to_vanity_ad_populum`, `cause_to_effect`, `correlation_to_cause`, `danger`, `defeasible_modus_ponens`, `division_generic`, `end_and_means_1`, `established_rule`, `evidence_hypothesis_falsification`, `exception_to_rule`, `exceptional`, `fear`, `from_example`, `group_2`, `illustration`, `moral_justification_ad_populum_excuse`, `negative_consequences`, `negative_consequences_prudential`, `negative_value`, `opposition-normative`, `popular_opinion`, `position_to_know`, `positive_consequences`, `practical_analogy_negative`, `practical_analogy_positive`, `practical_goal`, `practical_inference`, `practical_necessary_condition`, `practical_reasoning1`, `practical_reasoning2`, `practical_sufficient_condition`, `pragmatic_alternative`, `regulative_rule`, `rhetorical_oppositions_normative`, `rule_physical_world_1`, `sacrifice`, `sign`, `slippery_slope_base_case`, `slippery_slope_inductive_step`, `sorites_slippery_slope`, `threat`, `two_person_practical`, `verbal_classification`, `waste`, `witness_testimony`); 1 removed by them (`rule`: the first upstream scheme a decision removes, retired for its two forms, D026); and 46 added by them (`a_fortiori`, `bad_outweighs_good`, `better_course`, `better_means`, `bridge_from_agent`, `bridge_from_causal_chain`, `bridge_from_causal_chain_modal`, `bridge_from_continuing`, `bridge_from_exceptional_case`, `bridge_from_popular_opinion`, `bridge_from_possible_good`, `bridge_from_possible_harm`, `cause_to_effect_modal`, `counterexample`, `definition_unfolding`, `end_and_means_bad`, `end_and_means_less_bad`, `established_rule_actor`, `factor_interference`, `finding_out_first`, `full_slippery_slope`, `good_outweighs_bad`, `greater_good`, `harm_reduction`, `incentive_prediction`, `lesser_evil`, `negative_consequences_modal`, `negative_consequences_reasoning`, `parallel_argument_refutation`, `partial_ground`, `positive_consequences_modal`, `pragmatic_evaluation_bad`, `pragmatic_evaluation_bad_modal`, `pragmatic_evaluation_good`, `pragmatic_evaluation_good_modal`, `precaution`, `precedent_slippery_slope`, `predicted_to_possible`, `reductio`, `relevant_difference`, `rule_evaluative`, `rule_prescriptive`, `slight_consequence`, `sunk_costs_precommitment`, `treat_alike`, `whole_into_parts`); 156 in all. See [Changes decided by the owner](#changes-decided-by-the-owner). Every edit below is also in `changes.json` and is produced by `tools/apply_edits.py` from the list in `tools/edits.py`; `check/run.sh` rebuilds everything. Line numbers are those of the original file.

## Gate

`check/main.go` (Go, the Carneades-4 at `carneades-4`, the repository's root), one process per file. Since 2026-11-22 that is the schemes library's engine with WAG's fixes ([`CARNEADES_FORK.md`](../../../CARNEADES_FORK.md)). Check 1 also decodes with yaml.v2 `UnmarshalStrict`, which rejects unknown keys (`assumption:`) and duplicate keys. The engine's own import is now strict too. When it refuses a file, the check reads the file again leniently, as the engine before 2026-11-22 did (a duplicate key keeps its last value, an unknown field is dropped), so that checks 2–4 and the semantic diff still run; the import error stays in the report.

| | original | syntax fixes only | **cleaned** | cleaned + 1 proposal (not applied) |
|---|---|---|---|---|
| 1 YAML / import error | yaml: line 733: mapping values are not allowe | yaml: unmarshal errors: line 56: key "biased/…; read leniently | none | none |
| 1 strict-decode errors | 1 | 3 | 0 | 0 |
| 1 stderr during import | none | yes | none | none |
| 2 validator problems (before / after instantiation) | – | 142 / 155 | 3 / 3 | 0 / 0 |
| 3 schemes failing InstantiateScheme checks | – | 34 of 111 | 0 of 156 | 0 of 156 |
| 4 language problems | – | 93 | 0 | 0 |
| schemes passing checks 2–4 | – | 66 of 111 | 155 of 156 | 156 of 156 |
| **GATE** | **FAIL** | **FAIL** | **FAIL** | **PASS** |

(The validator count before instantiation for the syntax-only file includes one entry for the term-parser errors printed to stderr, and 4 for the reserved names `is` (D084) and `true` (repaired by the cleaning), which the engine's validator has reported since 2026-11-22; the audit's 137 is the same list without these 5.)

**The cleaned file does not pass the whole gate.** Checks 1, 3 and 4 pass for all 156 schemes, and check 2 passes for 155. One fails one validator rule only: every variable must occur in a premise. In `ad_hominem`, a variable occurs only in the conclusion or an exception. Fixing that means adding or changing a premise, which the rules for this cleanup forbid. See [Schemes that cannot pass without a change of meaning](#schemes-that-cannot-pass-without-a-change-of-meaning). D084 renamed the reserved predicate `is/2` to `is_a/2` in `group_2`, `rule_physical_world_1` and the language key, preserving the template and argument order. The engine reported three related reserved-name problems before this migration; they are now gone. The scheme still instantiates correctly (check 3), and WAG's loader does not run the validator. `regulative_rule` failed the same rule until 2026-12-24, when decision D105 (proposal D019-D020-D024-D026) gave its agent a premise of its own, `addressee_of(A,X)`.

WAG's own lint (`wag-cli --lint --data DIR`, with the cleaned file as `schemes/core.yml` and a copy of WAG's NASCQ data) reports **0 errors and 1 warning** for the cleaned file. The warning is `no template for ¬/1`: WAG's convention is a `¬p/n` key per negated predicate, and without one a negation reads "it is not the case that …". WAG's lint no longer loads the syntax-only file, since the engine's import became strict (`check/wag-lint-syntax-only.txt`; before 2026-11-22 it reported 58 language findings). Its NASCQ findings come from WAG's data, which targets `core.yml`, and are not about this file.

`check/semantic-diff.txt` compares what Carneades loads from the syntax-only file and from the cleaned file, after the renames below. The only scheme-level differences are the syntax fixes that restore a dropped formula (`popular_opinion`, `verbal_classification_arbitrariness`), the two formulas that lose the space before their bracket (`from_model`'s `carry_out_act(A,X)` and `abductive_backward`'s `data_account(A1,D)`, D154: Carneades' parser accepts the space, and the dumps give each formula as written), the three variable declarations, the four D081 repairs accepted under delegated authority, and the owner's decisions (below; the added schemes and the removed one, `rule`, are listed, not compared). The six primed-variable schemes are identical apart from the variable names.

## Diff size

| category | recorded edits | original lines touched |
|---|---|---|
| syntax | 14 | 14 |
| typo | 117 | 104 |
| variable | 24 | 22 |
| template | 46 | 44 |
| repair — needs approval | 0 | 0 |
| repair — owner decision | 259 | 221 |
| addition — owner decision | 912 | 87 |
| **total** | **1372** | **422** distinct lines (a line can carry edits of several categories) |

Unified diff against the original (`walton.diff`): 320 lines removed, 1304 added. That is 299 lines changed in place, 21 deleted (the duplicate keys `biased/1` and `good/1`, `posible/1`, `both_properties/3` with its only use (D014), the conclusion that was listed as a premise, `rule`'s twelve lines (D026) and `excuse/0` (D105)), 7 inserted (the templates `cannot_present_sametime/3` and `data_set/2`, and the five lines of `abduction`'s `meta` block, D154); 1171 of the recorded edits are authorized decisions (including the D081 conclusion move, below).

Typo edits by kind: predicate names (incl. 1 key deleted) 48, template words 26, sources 22, titles 16, scheme ids 4, other 1. The `popular_practise` rename also renames the scheme id (counted under predicate names). The titles count includes the 5 lines inserted for `abduction`'s `meta` block (D154): its key, its title, and its source's key and two lines.

## Changes decided by the owner

These change what schemes say, add one, or apply an authorized vocabulary migration. Earlier decisions were made by the owner on the date given. D081 was independently reviewed by an AI reviewer against the supplied book under the owner's delegated decision authority, not by a human annotator; its scoped repairs are described below. `tools/edits.py` records authorized choices as "repair — owner decision" and "addition — owner decision". Those category names do not claim that the owner personally checked every source page.

| scheme | change | decided | why |
|---|---|---|---|
| `negative_consequences_reasoning` (new) | added from `A_reasoning/3_practical-reasoning.yml`, lines 511–524, a second block with the id `negative_consequences`; variables `[A,B]`; conclusion `¬should_be_performed(A)` in place of the block's `not_bring_about(A)`; exception `other_consequences(A)` | 2026-10-22 | It formalizes compendium 33.3, Reasoning from Negative Consequences, which had no scheme: the master keeps only the first block of a duplicated id. The new id avoids the clash. `not_bring_about` is threat's predicate and meets no other consequence scheme, so the arguments could not rebut one another. Its two templates are in our own words, because the category file's repeat the book's premises. |
| `whole_into_parts` (new) | added from `A_reasoning/2_inductive-reasoning.yml`, under its upstream id | 2026-10-22 | It formalizes compendium 10.2, Division of the Whole into its Parts, which `walton.yml` lacked. Its formulas follow the book as printed (three parts stand for the book's n; only the positive reading). Its four templates are in our own words, because the category file's repeat the book. |
| `full_slippery_slope` (new) | added from `A_reasoning/5_casual-reasoning.yml`, under its upstream id; source filled in; `accept_all_steps` and `led_to_step` given the arguments `(C0,C2)` | 2026-10-22 | It formalizes compendium 53, the Full Slippery Slope Argument, which `walton.yml` lacked. The category file's source is empty, so the compendium's reference is used. Its two 0-ary atoms are about the series of cases at hand, and a 0-ary atom is one statement for every instance ("0-ary atoms", below). Its five templates are in our own words. |
| `precedent_slippery_slope` (new) | written for WAG: premises `claimed_exception(C0,R)`, `sets_precedent(C0,C1,R)`, `precedent_chain(C1,Cn,R)`, `intolerable_exception(Cn,R)`; conclusion `¬case_exception(C0)` | 2026-10-22 | It formalizes compendium 50, the Precedent Slippery Slope Argument, which no upstream file formalizes. One formula per printed premise, with the Related Cases Premise split into the first pair and the chain so that the book's CQ1 and CQ2 each have one. The intolerable case is taken to be the end of the series, Cn, as a slippery slope needs; the book prints C0 there and in CQ3 (the compendium, p. 340; the ch. 3 scan, p. 116, is unclear but looks the same), which can also be read as "treating C0 as an exception would be intolerable because of where it leads", a reason the chain premises then carry. A verifier with the book should confirm the reading. The conclusion negates `case_exception`, the premise of the argument for an exceptional case (`exceptional`), so that the slope meets the argument it counters (p. 117). Its templates are our own. |
| `cause_to_effect_modal` (new) | written for WAG: premises `may_occur(E1)`, `causes(E1,E2)`; exception `interference(E1)`; conclusion `may_occur(E2)` | 2026-10-22 | The modal cause to effect of audit N8. Compendium 28 has a weak reading beside the strong one (the cause occurs or might; the effect will or might follow); `cause_to_effect` formalizes only the strong reading and asserts that the cause has occurred, so the causal step of a policy not yet adopted had no scheme. It keeps `cause_to_effect`'s causal premise and exception, so the book's three questions target the same formulas, and uses `may_occur` for both the cause and the effect, so that hypothetical steps chain. The causal premise is not weakened, though the book's weak reading has a weak generalization too; the catalogue records that as open. Its template is our own. Its exception, with `cause_to_effect`'s, was replaced on 2026-11-27 by `interference(E1,E2)` (D040, D071, D097; below). |
| `positive_consequences`, `negative_consequences` | exception `other_consequences(A)` added; the template `other_consequences/1` rewritten | 2026-10-22 | The book's question about other, opposite consequences (33/CQ3) is printed for all of 33.1–33.4; `walton.yml` had its formula only in `negative_consequences_prudential` (33.4). An exception that holds defeats the argument whatever the weights, so the template now says that the opposite consequences outweigh the ones cited (it had said only that some exist, ungrammatically). Replaced on 2026-10-23 by the sided exceptions of D055 (below). |
| `slippery_slope_base_case` | conclusion `negative_consequences(A)` → `¬should_be_performed(A)` | 2026-10-22 | No other scheme uses `negative_consequences(A)`, so a slippery slope never met the consequence and practical reasoning schemes; the book's conclusion (49) is that the first step should not be taken. |
| `slippery_slope_base_case`, `slippery_slope_inductive_step` | source year 1999 → 1992 | 2026-10-22 | The book's compendium cites the same pages (49, pp. 93, 95) as 1992, as do `walton.yml`'s three other citations of the same book, and booksellers' listings date the Vale Press edition 1992. The book's ch. 4 (p. 114) cites p. 93, for gradualism, as "Walton, 1999"; its reference list, not checked, may give that as another work. |
| `negative_value` | conclusion `reason_retaining_goal(V,G)` → `reason_retracting_goal(V,G)` (new template); the `negative_affects/3` template rewritten | 2026-10-22 | Both said the opposite of the book's 19.2: the conclusion was copied from `positive_value`, and the template said a bad value supports commitment to the goal. Both templates are in our own words. |
| `analogy` | variables `[A,C]` → `[P1,P2,C1,C2]`; premises `similar_to(C1,C2)`, `in_case(P1,C1)`, `corresponds(P1,P2)` (new template); conclusion `P2`; exception `difference_against(C1,C2,P2)` (new template) in place of `relevant_differences(C)`; `more_on_point(A,C)` removed | 2026-10-22 | Decision D001 (audit N12; WAG's proposal D001-D028-D029, version 3, after two independent reviews). The book's scheme 7 uses one letter for a claim made relative to each case; with one proposition, the premise asserted the target's claim of the source case, false whenever the two claims differ. The difference exception names the claim and tells against it, so it defeats only the argument it is about. The book's CQ3, a case like the source in which the claim failed, is a counter-analogy that rebuts the conclusion, so it needs no formula. |
| `practical_analogy_positive`, `practical_analogy_negative` | variables `[A1,A2,X]` → `[A1,A2,X1,X2]`; premises `right_to_do(A1,X1)` or `wrong_to_do(A1,X1)`, `similar_to(A1,A2)`, `corresponds(X1,X2)`; conclusion `should_be_performed(X2)` or `¬should_be_performed(X2)` in place of `carry_out_right(A2,X)` and `carry_out_wrong(A2,X)`; exception `difference_against(A1,A2,X2)` or `difference_for(A1,A2,X2)` (new templates); `right_to_do/2` and `wrong_to_do/2` rewritten | 2026-10-22 | Decisions D028 and D029, with D001. The book's 8.1 and 8.2 use one action letter made relative to each situation. The old conclusions met no other scheme; now the two rebut each other and meet the practical schemes about the same action. The book prints no questions for them; the sided exception lets a difference against one side leave the other standing when both argue from one past situation. The templates are in our own words. |
| `positive_consequences`, `negative_consequences`, `negative_consequences_reasoning`, `negative_consequences_prudential` | exception `other_consequences(A)` (or `(X)`) → `bad_outweighs(A,G)`, `good_outweighs(A,G)`, `good_outweighs(A,B)` and `bad_outweighs(X,C)` (new templates); in `negative_consequences_prudential`, assumption `strongly_occur(X)` → `strongly_occur(X,C)` (new template) and conclusion `prudential(X)` → `should_be_performed(X)` | 2026-10-23 | Decisions D055 and D059 (WAG's proposal D055-D059, version 5, after four independent reviews and a final check). The one exception for the book's 33/CQ3 was shared by the arguments for and against an action, so one argument that opposite consequences outweigh defeated every consequence argument about the action, on both sides. Each scheme now has an exception on its own side that names the consequence it cites, and so defeats only the argument it is about. The prudential form's likelihood assumption names the consequence too, and its conclusion meets the practical schemes about X. `other_consequences/1`, `prudential/1` and `strongly_occur/1` are left as orphan templates. The templates are in our own words. |
| `practical_reasoning1`, `practical_reasoning2` | variable P; premise `goal_of_agent(P,G)` (new template); assumptions `possible(A)` → `possible_bring_about(P,A)` and, in `practical_reasoning2`, `possible(G)` → `possible_goal(G)`; exceptions `bring_about_more_effectively`, `realize_more_effectively` and `promote_more_effectively` take the agent P (new templates), `side_effects(A,S1)` → `bad_outweighs(A,G)`, and `incompatible_goal(G)` → `incompatible_goal(P,G)` (new template; added to `practical_reasoning1`) | 2026-11-24 | Decisions D004, D005, D070, D088, D089 and D091 (WAG's proposal D004-D075, version 3, after two independent reviews). The book's practical reasoning is an agent's, but no formula stated the goal or whose it was, so the questions about other goals, possibility and better means could not say whose. The goal's possibility and the agent's are two claims. Any side effect, however small, defeated the argument; the exception is now the claim that the bad consequences outweigh the goal, D055's formula, and a plain side effect is a rebuttal. The templates are in our own words, and the replaced ones are left as orphans. |
| `practical_inference` | variable P; premise `have_goal(G)` → `goal_of_agent(P,G)`; assumption `possible_action(A)` → `possible_bring_about(P,A)`; exceptions `other_goals_conflict(G)` → `incompatible_goal(P,G)`, `more_efficient_alternative_actions(A,G)` → `realize_more_effectively(P,G,A)`, `incompatible_consequences(A,G)` → `bad_outweighs(A,G)` and `incompatible_consequences(P,A,G)` (new template); conclusion `carry_out_action(A)` → `should_be_performed(A)` | 2026-11-24 | Decisions D063 and D091 (the same proposal). Its conclusion met no practical scheme. It takes practical reasoning's goal premise and exceptions, and keeps its own objection, that the action works against its goal, stated of the agent. |
| `practical_necessary_condition`, `practical_sufficient_condition` | variables `[X,A,A2,P]` → `[X,G,P,S]`; the premises state the agent P, the set of means S and the goal G (`goal_of_agent(P,G)`, `alternative_action(P,S,G)` or `alternative_action_sufficient(P,S,G)`, `necessary_action(P,X,S,G)` or `sufficient_action(P,X,S,G)`, `practicality_action(P,X)`, `more_acceptable_bringing(P,G,X)`); assumptions `possible_goal(G)`, `acceptable_action(P,X)`, `possible_bring_about(P,X)`; exceptions `realize_more_effectively(P,G,X)`, in the necessary scheme `goal_achievable_without_any(P,G,S)`, `bad_outweighs(X,G)` and `incompatible_goal(P,G)`; conclusion `bringing_about_action(X)` → `should_be_performed(X)`; new templates | 2026-11-24 | Decisions D030, D090, D004, D063 and D091 (the same proposal). The agent and the other goal A2 were in no premise, so the validator failed both schemes, and `possible_action(A)` was about the goal. The sufficient scheme's alternatives premise repeated the necessary one, where the book's ch. 3 (p. 96) says each means would be enough. Read as a best choice, a strictly better means defeats the recommendation, and the necessary scheme's own objection is that the goal can be reached without any means of the set. The conclusion now meets the practical schemes about X. |
| `bad_outweighs_good`, `good_outweighs_bad` (new) | written for WAG: premises `brings_about(A,H)`, `bad(H)` or `good(H)`, `matters_more(H,G)` (new template); conclusion `bad_outweighs(A,G)` or `good_outweighs(A,G)` | 2026-11-24 | Decisions D064 and D075 (candidate C003; the same proposal). Answer schemes: each concludes a consequence scheme's sided exception (D055) from a consequence of the other sign that matters more, so that the weighing is an argument that can itself be questioned. `bad_outweighs_good` is also practical reasoning's side effect that outweighs the goal (D070). After Walton, The New Dialectic (1998), pp. 159, 170; not in the compendium. |
| `better_means` (new) | written for WAG: premises `goal_of_agent(P,G)`, `possible_bring_about(P,A2)`, `brings_about(A2,G)`, `more_effective_means(P,A2,G,A)` (new template); conclusion `realize_more_effectively(P,G,A)` | 2026-11-24 | Decisions D075 and D089 (the same proposal). The answer scheme for another means that does better, more surely, sooner or at lower cost, for the same agent and goal, which the agent can take. After the book's questions on other means (22.1, 22.4; ch. 3, p. 96); not in the compendium. |
| `positive_consequences`, `negative_consequences`, `negative_consequences_prudential` | exceptions added: `too_slight(A,G)` and `gain_discounted_by_bearer(A,G)` to `positive_consequences`, `too_slight(A,G)` and `harm_discounted_by_bearer(A,G)` to `negative_consequences`, `fails_to_avert(X,C)` to `negative_consequences_prudential` (new templates) | 2026-11-25 | Decisions D065, D069 and D053 (WAG's proposal D008-D074, version 5 as amended, after independent reviews, with the owner's declarations under D053). The consequence schemes had no exception for a consequence too slight to count, or one that counts for less because of who bears it, and the prudential form had none for an action that would not avert the harm. `too_slight` is shared by the arguments for and against the action that cite the same consequence: the owner declared it neutral as to polarity, with its scope (D053). Who bears a consequence is not neutral, so the bearer exceptions are sided, one on each side. `negative_consequences_reasoning` (33.3) is unchanged. The templates are in our own words. |
| `positive_consequences_modal`, `negative_consequences_modal` (new) | written for WAG: premises `may_bring_about(A,G)` (new template) and `good(G)` or `bad(G)`; the exceptions of the categorical scheme of the same side; conclusion `may_be_worth_performing(A,G)` or `may_be_unwise_to_perform(A,G)` (new templates) | 2026-11-25 | Decision D008 (the same proposal). A claim that an action may bring about a consequence could only be coded with `brings_about(A,G)`, which asserts more than the claim does. The modal variants assert the possibility only, and they conclude no recommendation: a bridge carries them to it. After the compendium's 33.1 and 33.2. |
| `bridge_from_possible_good`, `bridge_from_possible_harm` (new) | written for WAG: premises the modal variant's conclusion and `matters_to_decision(A,G)`; exception `worth_finding_out_first(A,G)`; conclusion `should_be_performed(A)` or `¬should_be_performed(A)` (new templates) | 2026-11-25 | Decisions D008 and D053 (the same proposal; the owner declared the exception neutral as to polarity, with its scope, after the review of version 5 as amended). A possibility reaches the recommendation only through an explicit warrant: its arguer supports the premise that the chance matters to the decision, given what G would be, and the bridge has an exception of its own, that it is worth finding out first whether A would bring about G, so that until then the possibility does not count. The exception takes the bridge away, not the decision. The bridge is an entry condition, not a weight. On the pattern of decisions D011 and D063; not in the compendium. |
| `harm_reduction` (new) | written for WAG: premises `happens_anyway(A,E)` and `less_harmful_per_occurrence(A,E)`; exceptions `preventable_otherwise(A,E)` and `no_net_reduction(A,E)`; conclusion `should_be_performed(A)` (new templates) | 2026-11-25 | Decision D072 (the same proposal; candidate C022). That E happens whether or not A is done, and that A makes each occurrence less harmful, had no scheme: it is not the prudential form (33.4), since E happens anyway, nor a weighing of consequences. The form that steers what is coming anyway is not covered. Not in the compendium. |
| `fear`, `danger`, `threat`, `ad_baculum`, `pragmatic_alternative`, `appeal_to_vanity_ad_populum` | conclusions `should_be_performed(X)` (fear, ad_baculum, pragmatic_alternative with A, the appeal to vanity) or `¬should_be_performed(X)` (danger, threat), for `ought_to_bring_about`, `should_not(Y)`, `not_bring_about`, `do_other` and `carry_out_action`; threat's premises `cited_bad_consequences(X,C)` and `position_to_bring_about(C)`, and `assert_bad(X,C)`'s template printing C first (indexed) | 2026-11-26 | Decisions D063, D060 and D062 (WAG's proposal D022-D093, after an independent review). Each recommends an action to the one addressed but concluded a predicate no other scheme concluded or used, so in the engine an appeal to fear for an action never met an argument from negative consequences against it; Walton reads these forms as species of argument from consequences, whose conclusion is a practical ought (Scare Tactics, 2000, pp. 140-143, 173, 191). Threat put the action where the threatened consequence belongs, and danger concluded about the danger, not the action (2008, pp. 333-334). The old conclusion templates are kept as orphans. |
| `practical_goal`, `two_person_practical`, `waste`, `end_and_means_1` | `practical_goal`: goal premise `goal_of_agent(P,G)`, exceptions `realize_more_effectively(P,G,X)`, `incompatible_goal(P,G)`, `bad_outweighs(X,G)`; `two_person_practical`: conclusion `should_do(A,Y)`, assumption `possible_bring_about(A,Y)`, exceptions `realize_more_effectively(A,X,Y)`, `incompatible_goal(A,X)`, `bad_outweighs(Y,X)`; `waste`: assumption `possible_goal(X)`, exception `reassessment_against_continuing(A,X)`; `end_and_means_1`: exception `means_bad_outweighs(X,Y)` | 2026-11-26 | Decisions D023, D033, D063 and D093 (the same proposal). The argument from goal borrows practical reasoning's questions in its formulas (D023); two-person practical reasoning asks four of the book's five questions in them, the fifth keeping no formula, where its exceptions named the advisor for the action and left the means out (D093); waste's second question is the critic's exception (D033) and its assumption a goal's possibility; end and means borrows the consequences' question of the opposite value, in a formula of its own, since a means may be a state (D023). |
| `sunk_costs_precommitment`, `end_and_means_bad`, `end_and_means_less_bad` (new) | the commitment form of sunk costs: premises `choice_at(T2,A)` and `precommitted(P,A,T1,T2)`, conclusion `should_do(P,A)`; the negative and graded readings of 22.6.1: `means_to_end(X,Y)`, `bad(Y)`, so `bad(X)`, with the exception `means_good_outweighs(X,Y)`; and `means_to_end(X,Y)`, `good(Y)`, `bad(X)`, so `less_bad_as_means(X,Y)` (new templates) | 2026-11-26 | Decisions D031 and D022, with D093's borrowed question for the negative reading (the same proposal). As the schemes library has them; 25 and 22.6.1 in the compendium (2008, pp. 135-136, 325-327; Walton 2002, pp. 488-491). |
| `bridge_from_agent`, `bridge_from_continuing` (new) | written for WAG: premises `should_do(P,A)` and `deliberating_agent(P,A)`; and `ought_to_continue(P,G)`, `continues_trying(A,G)` and `deliberating_agent(P,A)`, with the assumption `possible_bring_about(P,A)` and the exceptions `realize_more_effectively(P,G,A)` and `bad_outweighs(A,G)`; conclusion `should_be_performed(A)` (new templates) | 2026-11-26 | Decisions D063 and D093 (the same proposal). A conclusion that names an agent reaches the recommendation only when the decision is that agent's, a premise its arguer supports, for the exception D063's text names (an exception nobody raises would let an agent nobody checked pass); continuing binds to an action that continues the effort, a means for the goal, which practical reasoning's questions test. Not in the compendium. |
| `finding_out_first` (new) | written for WAG: premises `settles_whether(I,A,G)`, `done_in_time(I,A)` and `worth_its_costs(I,A,G)`; conclusion `worth_finding_out_first(A,G)` (new templates) | 2026-11-26 | Decision D095 (3), taken by the owner (WAG's proposal D095, version 2, after an independent review). The answer scheme for the bridges' exception: it concludes the exception from the conditions of the owner's declaration under D053, that an investigation I would settle whether A brings about G, reliably enough, before the decision on A must be taken, at a cost and risk worth bearing, so that the game can tell a made-out answer from a bare claim of knowability. No premise makes the decision wait. After Walton, The New Dialectic (1998), p. 203, and Fundamentals of Critical Argumentation (2006), p. 85; not in the compendium. |
| `cause_to_effect`, `cause_to_effect_modal` | exception `interference(E1)` → `interference(E1,E2)`; the template `interference/1` replaced by `interference/2`; `cause_to_effect`'s source names the book's entry 28 (p. 328) and the reference it prints | 2026-11-27 | Decisions D071 (2026-11-22) and D097 (2026-11-27), and D040 (WAG's proposal D040-D071-D097, version 2, after an independent review). A formula with the cause alone was shared by every causal step from that cause, and in Carneades an exception that holds undercuts every argument that lists it: an answer that blocked one effect blocked the steps to all the others. The exception names the effect it blocks; the template says that another causal factor in the case keeps, or would keep, the cause from bringing about the effect. |
| `division_generic` | premise `all_parts_property(A,P)` → `has_property(A,P)`; conclusion `has_property(A,P)` → `all_parts_property(A,P)`; assumption `all_parts_has(A,P)` → `divisionally_hereditary(A,P)` (new template); the template `has_property/2` loses its "Therefore," | 2026-12-06 | Decision D042 (2026-11-22), applied with D154 (2026-12-06), which the owner decided after the reviews of wave 0 (WAG's proposal D042-D154). `division_generic` was a copy of `composition_generic`, from the parts to the whole, the registry's one tolerated error. Division runs from the whole to its parts (the compendium's 10.1, p. 317; its cited source, Woods and Walton 1982, pp. 206–208): composition's two statements the other way round (p. 208), with an assumption of its own, that the property passes from the whole to each of its parts (its divisional heredity, p. 207), which 10.1's question asks about. `has_property(A,P)` is now a premise as well as a conclusion, so its template no longer opens with a conclusion's "Therefore,". The new template is in our own words. |
| `defeasible_modus_ponens`, `established_rule`, `regulative_rule`, `exceptional`, `precedent_slippery_slope`; `established_rule_actor`, `rule_evaluative`, `rule_prescriptive`, `bridge_from_exceptional_case` (new); `rule` (removed) | defeasible modus ponens: premise `implies(A,B)` → `defeasibly_implies(A,B)`, exception `rule_excepted(A,B)`; the established rule: exceptions `conflicting_or_overriding_rule(R,C)` and `rule_exception_or_excuse(R,C)`; the regulative rule: premise `addressee_of(A,X)`, exception `excuse` → `excuse_or_overriding_duty(A,X)`; the exceptional case: variables `[A,X]` → `[R,X]`, `rule_can_waived(X)` → `waivable_for_exceptions(R)`, `case_exception(A)` → `case_exception(R,X)`, the duplicated assumption `case_exception(A)` → `exception_backed(R,X)`, conclusion `rule_waived(R,X)`, source p. 148 → p. 147; the precedent slope: conclusion `¬case_exception(C0)` → `¬case_exception(R,C0)`; `rule` retired for its evaluative and prescriptive forms; the established rule's actor and action form and the bridge from an exceptional case added; templates: eighteen added, `applicable/1`, `do_obligator/0` and `obligatory/1` reworded, `excuse/0` removed | 2026-12-24 | Decisions D019, D020, D024, D025 and D026 (2026-11-22, under the owner's standing rule) and D104-D108 (registered under it on 2026-11-28), WAG's proposal D019-D020-D024-D026, version 6, applied on change 6 (a)'s branch with the recommended texts of its choices (C1)-(C7), pending the owner's answers to (C1), (C4) and (C6). An exception names what it blocks: the defeasible rule from A to B, the established rule R in its application to C, the regulative rule's agent and act. The book's 55.2 prints an evaluation and a conduct with a slash, so `rule` bound both in its rule premise and its conclusion; each reading is now a scheme of its own. The exceptional case binds its rule and its case, as the book's 56 (p. 344) and its source (Walton 1995, p. 147) tie them, and its assumption is 56's second question as a statement, where the premise was listed again (point (g)). The bridge carries a qualifying case whose waiver takes effect to the established rule's third exception (D108). Templates are our own, or the schemes library's where the decisions adopt its wording. |
| `sign` | exception `more_reliable` → `more_reliable(A,B)`; the template `more_reliable/0` → `more_reliable/2`, in our own words | 2026-12-24 | Decision D002 (2026-11-22; WAG's proposal D186, change 6). The 0-ary exception was one statement for every sign argument, so another explanation shown against one defeated them all; it names the finding and the proposition it would indicate, as the schemes library has it. |
| `position_to_know` | exception `unreliable_in_domain(W,D)` added (new template) | 2026-12-24 | Decision D010 (the same proposal). The book's 1/CQ2 asks whether the source is honest and reliable; only dishonesty had a formula. A sincere source may still be unreliable on the claim, and the exception is scoped to the claim's domain. |
| `popular_opinion`; `bridge_from_popular_opinion` (new) | premise `generally_true(A)` → `generally_accepted(A)`, whose template reads "is generally accepted as true" (`generally_true/1` left as an orphan); the assumption `generally_accepted(A)` removed; the bridge: premise `reason_in_favor(A)`, exception `acceptance_not_evidence(A)` (new template), conclusion `A` | 2026-12-24 | Decisions D012, D013 and D011 (the same proposal). The general acceptance premise was written twice, and the premise's name said "true"; one premise stays, as the compendium prints it (4). The conclusion stays `reason_in_favor(A)`, as the book concludes; the bridge carries it to A where a game needs it, an explicit warrant with an exception of its own, never counted beside the reason it bridges. Not in the compendium. |
| `alternative_cognitive`, `alternative_normative` | `alternative_cognitive`: exception `unconsidered_alternative(A,B)` added; `alternative_normative`: premise `can_be_required(A,B)` → `exclusive_requirement_alternatives(A,B)`, conclusion `not_required(B)` → `¬is_required(B)` (new templates; `can_be_required/2` and `not_required/1` left as orphans) | 2026-12-24 | Decisions D015, D016 and D017 (the same proposal). An alternative the argument did not consider is the critic's to show; the normative scheme's alternatives exclude each other in its premise, the proponent's to show, and its conclusion denies a requirement, which meets only `is_required(B)`: not required is not should not be done. |
| `correlation_to_cause` | assumption `explanatory_theory(E1,E2)` → `more_than_coincidence(E1,E2)` (new template; `explanatory_theory/2` left as an orphan) | 2026-12-24 | Decision D018 (the same proposal; the name from the developer's note from the literature). The book's second question (29/CQ2) asks for any reason to think the correlation more than a coincidence; a theory of how E1 causes E2 is one such reason. The formula is widened, an assumption still, and `links.json` records the migration. |
| `verbal_classification` | exception `doubtful_classification(F,G)` added (new template) | 2026-12-24 | Decision D032 (the same proposal). The book's 14/CQ2 asks whether the classification rests on a definition open to doubt; the scheme had no exception, which made it the deductive form. |
| `witness_testimony` | `in_domain(D,S)` → `in_domain(S,D)`; variable T, the testimony: `asserts(W,S)` → `testifies(W,T)` and `account_contains(T,S)` (new templates); `internally_consistent`, `inconsistent_with_known_facts` and `inconsistent_with_other_witnesses` take T | 2026-12-24 | Decisions D034 and D035 (the same proposal). The domain formula is position_to_know's, so that one game question asks about both; the book's three consistency questions (3/CQ1-CQ3) are about what the witness said, the whole account, not the one statement S. |
| `predicted_to_possible`, `bridge_from_causal_chain`, `bridge_from_causal_chain_modal` (new) | written for WAG: `will_occur(E)`, so `may_occur(E)`; `brings_about(A,E)` or `may_bring_about(A,E)` and `causes(E,G)`, with the exception `interference(E,G)`, so `brings_about(A,G)` or `may_bring_about(A,G)` | 2026-12-24 | Decisions D037 and D038 (the same proposal). Causal steps chained meet only through schemes of their own, in the same context: nothing derives `has_occurred` from `will_occur`, and a causal chain backs a consequence argument's premise only through a bridge that keeps the steps' modality. Not in the compendium. |
| `exception_to_rule` | variable C2, the current case; premise `similar_case(C)` → `similar_to(C,C2)`; exception `relevant_differences(R,C)` → `difference_against(C,C2,S)`, analogy's formula and template; `similar_case/1` and `relevant_differences/2` left as orphans; since 2026-12-25 the exception `inapplicable_rule(R)` → `inapplicable_rule(R,C2)` (new template; `inapplicable_rule/1` left as an orphan) | 2026-12-24, 2026-12-25 | Decision D058 (the same proposal; the form from the developer's note from the literature). The exception put the rule R where a case belongs; it compares the precedent case with the current one, naming both, as D001's two-case analogy does, and tells against the conclusion, as a distinguishing difference does; the similarity premise binds the current case. The other exception named the rule alone, so one argument that the rule does not apply defeated its application to every case: after the D047 review of change 6 (a), round 1 (X4, D186 #3, settled by the developer as X1 and X2 were), it names the current case too, and blocks this application of this rule and no other, as D024 scopes the rule family's exceptions. |
| `opposition-normative` | premises `cannot_present_sametime(A,X,X2)` → `cannot_opposite_evaluation(A,X,X2)` (the upstream's unused template, reworded) and `receives_evaluation(A,X2)` → `receives_evaluation(A,X)`; the cleaning's template `cannot_present_sametime/3` removed | 2026-12-24 | X1 and X1b, settled by the developer from the literature (D166's practice; the same proposal). The normative scheme's major premise is the conditional of 11.2, three places, which borrowed the descriptive conclusion's two-place predicate; its minor premise is that conditional's antecedent, correcting the book's misprint, so that the scheme no longer argues that A receives X2 and so cannot receive it. `opposition-descriptive_1` is unchanged. |
| `illustration` | variables `[X,Y,P1,P2]` → `[Y,P1,P2]`; premise `usually_properties(X,P1,P2)` → `usually_properties(P1,P2)`, `usually_properties/3` left as an orphan; since 2026-12-25 the conclusion `valid_rule(Y)` → `valid_rule(P1,P2)` (new template; `valid_rule/1` left as an orphan) | 2026-12-24, 2026-12-25 | X2, settled by the developer from the literature (D166's practice; the same proposal). The rule an illustration confirms is the generalization over any individual that `from_example` concludes since D014; X was in no other formula. The conclusion named no rule, so two illustrations of one individual by two rules concluded one statement: after the D047 review of change 6 (a), round 1 (X5, D186 #4, settled by the developer as X2 was), it says that the rule is valid, as 6.2's conclusion is about the rule, not the case, so that two illustrations of one rule support one statement; its link is partial now. |
| `precaution`, `greater_good` (new) | domain versions: `negative_consequences_modal` with `catastrophic(G)` and `irreversible(G)` added; `good_outweighs_bad` as candidate C013's sketch, `brings_about(A,B)`, `bad(B)`, `brings_about(A,G)`, `needed_for(B,G)`, `good(G)`, `matters_more(G,B)`, so `good_outweighs(A,B)` (the sketches' templates) | 2026-12-24 | Decision D083 (2026-12-13; the same proposal): candidates C008 and C013. Precaution keeps the modal scheme's exceptions and conclusion, so it reaches the practical conclusion only by `bridge_from_possible_harm`; the greater good is an answer scheme for negative consequences' exception. Not in the compendium. |

## D081 repairs accepted after independent source review

These narrow repairs were accepted under user-delegated decision authority after an independent AI source review of the supplied book: entry 4.6 p. 312, entry 20 p. 322, entry 12.1 p. 318, and entry 51 pp. 340–341. The original binary sorites repair required the additional property scope shown here. This is not human verification or approval of every other interpretation in these records; see `docs/migrations/D081-sorites.md`.

| scheme | line | before | after | why |
|---|---|---|---|---|
| moral_justification_ad_populum_excuse | 495, 497 | `conclusions:` empty; premise `morally_acceptable_action(X,A)` | conclusion `morally_acceptable_action(X,A)` | no conclusion, so Carneades built no argument. The formula's template starts "Therefore, …", and the category file B/4 has it as the conclusion |
| sacrifice | 908 | `great_sacrifice(S,A,X)` | `great_sacrifice(S,A,V)` | X was undeclared (non-ground statement) and V occurred only in the conclusion; the template's third argument is "the value %s" |
| rhetorical_oppositions_normative | 768 | `if_treatment_required(X,A,A',X)` | `if_treatment_required(X,A,A2,X2)` | the 4th argument is "the contrary treatment %s" (X'), not X. Otherwise X' occurs only in the conclusion (validator error). The A'→A2 rename on the same line is a plain variable fix |
| sorites_slippery_slope | 1557, 306 | premise `reapplication_sequence` (0-ary); intermediate binary repair `reapplication_sequence(A2,A)` | `reapplication_sequence(A2,A,P)` with a template naming both endpoints and P | the chain links clear case A2 to A for the same property P. Binding only the endpoints could reuse a chain about a different property |

Three more edits change a declaration without touching a formula. They are recorded as `variable`, but they depart from "leave declared-but-unused variables", so the owner should see them. In `part_in_whole` (`[Y,X,P]`→`[Y,X,A]`, as in the category file A/2) and `verbal_classification_vagueness` (`[A,P]`→`[A,F]`), the unused P was the misnamed variable that the formulas use. Leaving it would keep a validator error and an extra dummy parameter. `verbal_slippery_slope` gets F declared; see the semantic concerns.

## Id map (old → new)

| old id | new id | reason |
|---|---|---|
| `popular_practise` | `popular_practice` | misspelling ('practise' for the noun 'practice'); also the predicate |
| `epistemic_ignorence` | `epistemic_ignorance` | misspelling |
| `treat` | `threat` | misspelling; the title is Argument From Threat |
| `exeptional` | `exceptional` | misspelling |
| `exeption_to_rule` | `exception_to_rule` | misspelling |

No other id changed. The ids WAG's `core.yml` uses (`practical_reasoning1`, `positive_value`, `sign`, `credible_source`, `position_to_know`, `analogy`) are untouched. Hyphenated ids (`opposition-descriptive_1/2/3`, `opposition-normative`) are valid and were left; the category files spell some of them with underscores.

### Predicate renames (old → new, everywhere they occur)

| old | new | lines |
|---|---|---|
| `posible` | `possible` | 1 |
| `all_parts_propert` | `all_parts_property` | 3 |
| `arguement_not_accepted` | `argument_not_accepted` | 2 |
| `beyond_contetion` | `beyond_contention` | 2 |
| `bring_relive` | `bring_relief` | 2 |
| `cannot_recieve_evaluation` | `cannot_receive_evaluation` | 2 |
| `certainity_no_need` | `certainty_no_need` | 2 |
| `character_revelant` | `character_relevant` | 2 |
| `commined_to` | `committed_to` | 1 |
| `commited_opposite` | `committed_opposite` | 2 |
| `easy_to_achive` | `easy_to_achieve` | 2 |
| `evidence_not_commited` | `evidence_not_committed` | 2 |
| `individuals_propoerty` | `individuals_property` | 2 |
| `not_has_propery` | `not_has_property` | 2 |
| `oficcial_rulebook` | `official_rulebook` | 2 |
| `part_propert` | `part_property` | 2 |
| `popular_practise` | `popular_practice` | 3 |
| `property_precion_needed` | `property_precision_needed` | 2 |
| `reasonable_belive` | `reasonable_believe` | 2 |
| `recieves_evaluation` | `receives_evaluation` | 2 |
| `situation_necessiy` | `situation_necessity` | 2 |
| `succesful_account` | `successful_account` | 1 |
| `succesful_diagram` | `successful_diagram` | 2 |
| `vaguness_recejted` | `vagueness_rejected` | 2 |
| `true` | `is_true` | 2 (syntax: `true` is the boolean constant to the term parser) |

## Every edit, grouped by scheme

Format: **line** · category · reason, then the line before and after. An inserted line has an empty "before", a deleted line an empty "after". When a line has several edits, each is listed in the order applied, so one row's "after" is the next row's "before".

### language (templates; "used by" names the schemes that use the predicate)

- **10** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses accept_saying with 0 argument(s) and the template has 0 %s (used by: common_folks_group_ad_populum)
  - before: `  accept_saying: "Therefore, you should accept what I say."`
  - after: `  accept_saying/0: "Therefore, you should accept what I say."`
- **11** [insert after] · repair — owner decision · template for practical reasoning's agent-scoped formulas and the answer schemes (D004, D005, D030, D064, D075, D088-D091), in our own words (used by: practical_necessary_condition, practical_sufficient_condition)
  - before: _(none)_
  - after: `  acceptable_action/2: "For %s, %s is an acceptable thing to do."`
- **13** [insert after] · addition — owner decision · template for full_slippery_slope (53), in our own words (the category file's repeats the book) (used by: full_slippery_slope)
  - before: _(none)_
  - after: `  accept_all_steps/2: "Opinion runs so that whoever comes to accept one case in the series from %s to %s will be carried on to accept the next."`
- **13** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: parallel_argument_refutation)
  - before: _(none)_
  - after: `  acceptable_premises/1: "The premises of %s are plainly acceptable."`
- **13** [insert after] · addition — owner decision · template for proposal D186 (change 6), in our own words; change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92) (used by: bridge_from_popular_opinion)
  - before: _(none)_
  - after: `  acceptance_not_evidence/1: "In this matter, the general acceptance of %s is no evidence that it is true: those who accept it are not placed to know, or the question calls for proof of another kind."`
- **13** [insert after] · repair — owner decision · template for proposal D186 (change 6), in our own words; change 6, proposal D186: D035: the testimony is a variable of its own, T: the witness gave T as testimony (testifies(W,T)), and in T the witness states S as true (account_contains(T,S); its template reworded after the D047 review of change 6 (a), round 1, D186 #2), which together state the book's statement premise, so asserts(W,S) goes from the scheme; the book's three consistency questions (3/CQ1-CQ3), about what the witness said, are about T (the developer's note F10, after Walton, Reed and Macagno 2008, p. 310, and Walton 2008, pp. 56-58); believes(W,S), biased(W) and implausible(S) are unchanged; reworded after the D047 review of change 6 (a), round 1 (2026-12-25), D186 #2: the statement premise is that the witness states S as true, as the book's premise reads (Walton, Reed and Macagno 2008, p. 310), not that the account merely includes S, which an account that quotes S or floats it as a guess would do (used by: witness_testimony)
  - before: _(none)_
  - after: `  account_contains/2: "In the account %s, the witness states that %s is true."`
- **17** · template · template has no %s for arity 1; no scheme uses the predicate, so the arity is set to fit the template instead of inventing an argument (used by: no scheme)
  - before: `  action_fit_quality/1: "Description of action actually fit the quality."`
  - after: `  action_fit_quality/0: "Description of action actually fit the quality."`
- **18** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, the schemes library's (D024, D025, D105) (used by: established_rule_actor)
  - before: _(none)_
  - after: `  action_rule_excuse/4: "Case %s supplies an exception, extenuating circumstance or excuse under rule %s for actor %s's noncompliance with action %s."`
- **19** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, the schemes library's (D024, D025, D105) (used by: regulative_rule)
  - before: _(none)_
  - after: `  addressee_of/2: "%s is subject to the rule concerning %s."`
- **21** [insert after] · addition — owner decision · template for the 33.3 scheme added below, in our own words (the category file's repeats the book) (used by: negative_consequences_reasoning)
  - before: _(none)_
  - after: `  agent_bring_about/2: "Bringing about %s would lead to %s."`
- **23** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: treat_alike)
  - before: _(none)_
  - after: `  alike_for/3: "%s and %s are alike in every respect that matters to the criterion %s."`
- **26** · typo · misspelled predicate (used by: composition_generic, division_generic)
  - before: `  all_parts_propert/2: "All the parts %s have the property %s."`
  - after: `  all_parts_property/2: "All the parts %s have the property %s."`
- **26** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: counterexample)
  - before: _(none)_
  - after: `  all_properties/2: "Everything that has property %s has property %s."`
- **27** · typo · template word 'commined' (used by: commitment1)
  - before: `  also_committed/2: "Generally, when an arguer is committed to %s, it can be inferred that he is also commined to %s."`
  - after: `  also_committed/2: "Generally, when an arguer is committed to %s, it can be inferred that he is also committed to %s."`
- **28** · typo · template word 'commiued' (OCR) (used by: commitment2)
  - before: `  also_committed_questioned/3: "If arguer %s has commiued herself to proposition %s at some point in a dialogue, then it may be inferred that she is also committed to proposition %s, should the question of whether it is true become an issue later in the dialogue."`
  - after: `  also_committed_questioned/3: "If arguer %s has committed herself to proposition %s at some point in a dialogue, then it may be inferred that she is also committed to proposition %s, should the question of whether it is true become an issue later in the dialogue."`
- **29** [insert after] · repair — owner decision · template for practical reasoning's agent-scoped formulas and the answer schemes (D004, D005, D030, D064, D075, D088-D091), in our own words (used by: practical_necessary_condition)
  - before: _(none)_
  - after: `  alternative_action/3: "%s can reasonably hold that at least one of the means %s is needed to bring about %s."`
- **29** [insert after] · repair — owner decision · template for practical reasoning's agent-scoped formulas and the answer schemes (D004, D005, D030, D064, D075, D088-D091), in our own words (used by: practical_sufficient_condition)
  - before: _(none)_
  - after: `  alternative_action_sufficient/3: "%s can reasonably hold that each of the means %s would be enough to bring about %s."`
- **34** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: treat_alike)
  - before: _(none)_
  - after: `  applied_to/2: "The criterion %s is applied to %s."`
- **34** · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); point (b): a template corrected, our own words or the schemes library's (applicable/1 of a rule, not of an argument; the book's slash printed as 'prohibited -obligatory-' in the obligation form); reworded after the D047 review of change 6 (a), round 3 (VERIFY-REVIEW3.md) (RULES #1), settled by the developer under the owner's rule of 2026-12-25 (choices of wording and form are the developer's, decided from the literature, WAG's goals, tests and logic, and a rewording must read more plainly): applicable(R) names the rule alone, and every application of R on a board shares it, so it says that R governs the matter it is applied to; that R reaches the case at hand is has_conclusion(R,C)'s (OC19) (used by: established_rule)
  - before: `  applicable/1: "Argument %s is applicable."
  applied_to/2: "The criterion %s is applied to %s."`
  - after: `  applicable/1: "Rule %s governs the matter it is applied to."
  applied_to/2: "The criterion %s is applied to %s."`
- **38** · typo · misspelled predicate (used by: pragmatic_inconsistency)
  - before: `  arguement_not_accepted/2: "Therefore, %s's argument %s should not be accepted."`
  - after: `  argument_not_accepted/2: "Therefore, %s's argument %s should not be accepted."`
- **40** · typo · template word 'wil l' (used by: threat)
  - before: `  assert_bad/2: "I hereby assert that in fact I wil l see to it that %s occurs if you bring about %s."`
  - after: `  assert_bad/2: "I hereby assert that in fact I will see to it that %s occurs if you bring about %s."`
- **40** · repair — owner decision · D060: the threat names the threatened consequence C where the book does (35). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093) The template, in our own words. (used by: threat)
  - before: `  assert_bad/2: "I hereby assert that in fact I will see to it that %s occurs if you bring about %s."`
  - after: `  assert_bad/2: "I will bring about %[2]s if you go ahead with %[1]s."`
- **42** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses attack_well_supported with 0 argument(s) and the template has 0 %s (used by: ad_hominem)
  - before: `  attack_well_supported: "Allegration made in character attack premise evidence are well supported."`
  - after: `  attack_well_supported/0: "Allegration made in character attack premise evidence are well supported."`
- **42** · typo · template word 'Allegration' (used by: ad_hominem)
  - before: `  attack_well_supported/0: "Allegration made in character attack premise evidence are well supported."`
  - after: `  attack_well_supported/0: "Allegation made in character attack premise evidence are well supported."`
- **43** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses background with 0 argument(s) and the template has 0 %s (used by: common_folk_ad_populum)
  - before: `  background: "The speaker is an ordinary person, that is, share a common background with the audience."`
  - after: `  background/0: "The speaker is an ordinary person, that is, share a common background with the audience."`
- **46** [insert after] · addition — owner decision · template for the 33.3 scheme added below, in our own words (the category file's repeats the book) (used by: negative_consequences_reasoning)
  - before: _(none)_
  - after: `  bad_for_goals/1: "%s would harm the agent's goals."`
- **49** [insert after] · repair — owner decision · template for the consequence schemes' sided exceptions (D055, D059), in our own words (used by: bad_outweighs_good, bridge_from_continuing, negative_consequences_prudential, positive_consequences, positive_consequences_modal, practical_goal, practical_inference, practical_necessary_condition, practical_reasoning1, practical_reasoning2, practical_sufficient_condition, two_person_practical)
  - before: _(none)_
  - after: `  bad_outweighs/2: "The action %s has bad consequences that outweigh %s."`
- **49** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: pragmatic_evaluation_good)
  - before: _(none)_
  - after: `  bad_outweighs_for/2: "What %s leads to that is bad matters more than %s."`
- **49** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: pragmatic_evaluation_good_modal)
  - before: _(none)_
  - after: `  bad_outweighs_prospect/2: "What %s leads to that is bad matters more than the prospect of %s."`
- **50** · template · '%v' is not a %s verb (WAG lint error) (used by: expert_opinion)
  - before: `  based_on_evidence/1: "The assertion %v is based on evidence."`
  - after: `  based_on_evidence/1: "The assertion %s is based on evidence."`
- **50** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: relevant_difference)
  - before: _(none)_
  - after: `  bears_against/2: "The difference %s tells against %s."`
- **51** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses being_credible with 0 argument(s) and the template has 0 %s (used by: common_folk_ad_populum)
  - before: `  being_credible: "Therefore, you ought to take what I say as being more credible or acceptable."`
  - after: `  being_credible/0: "Therefore, you ought to take what I say as being more credible or acceptable."`
- **53** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: better_course, positive_consequences)
  - before: _(none)_
  - after: `  better_alternative/2: "A course that could be taken in place of %s would bring about %s as fully, at less cost or more easily."`
- **54** · typo · misspelled predicate (used by: sorites_slippery_slope)
  - before: `  beyond_contetion/2: "It is clearly beyond contention that %s , has %s."`
  - after: `  beyond_contention/2: "It is clearly beyond contention that %s , has %s."`
- **55** [delete] · syntax · duplicate key biased/1 (also line 56); YAML keeps only the later one, so this line was never used; deleting it leaves the loaded language unchanged (used by: bias, credible_source, witness_testimony)
  - before: `  biased/1: "%s is biased."`
  - after: _(none)_
- **57** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: factor_interference)
  - before: _(none)_
  - after: `  blocks/3: "%s would keep %s from bringing about %s."`
- **58** [delete] · repair — owner decision · template for the rule over any individual (D014), in our own words; both_properties/3 goes with its only use (used by: no scheme)
  - before: `  both_properties/3: "Therefore, generally, if %s has property %s then it also has property %s."`
  - after: _(none)_
- **60** · template · malformed verb '% m' printed '%!m(string=...)ore' (used by: practical_reasoning1, practical_reasoning2)
  - before: `  bring_about_more_effectively/2: "There exists an action that would bring about % more effectively than %s."`
  - after: `  bring_about_more_effectively/2: "There exists an action that would bring about %s more effectively than %s."`
- **60** [insert after] · repair — owner decision · template for practical reasoning's agent-scoped formulas and the answer schemes (D004, D005, D030, D064, D075, D088-D091), in our own words (used by: practical_reasoning1, practical_reasoning2)
  - before: _(none)_
  - after: `  bring_about_more_effectively/3: "There is a way for %s to reach the state %s more effectively than %s."`
- **61** · typo · misspelled predicate ('relive' for 'relief') (used by: distress)
  - before: `  bring_relive/2: "Therefore, %s ought to bring about %s."`
  - after: `  bring_relief/2: "Therefore, %s ought to bring about %s."`
- **63** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: better_course)
  - before: _(none)_
  - after: `  brings_about_as_fully/3: "The action %s would bring about %s at least as fully as the action %s."`
- **66** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: incentive_prediction)
  - before: _(none)_
  - after: `  can_do/2: "%s is in a position to undertake %s."`
- **67** · repair — owner decision · template for proposal D186 (change 6), in our own words (the upstream line reworded, its broken sentence mended); change 6, proposal D186: X1, settled by the developer from the literature (D166's practice, 2026-12-24): opposition-normative's major premise is the conditional of 11.2, cannot_opposite_evaluation(A,X,X2), the upstream's unused predicate (its template reworded), where it borrowed the descriptive conclusion's cannot_present_sametime with three places (Walton, Reed and Macagno 2008, pp. 317-318); opposition-descriptive_1 keeps its two places. WAG's cannot_present_sametime/3, added at the cleaning for the misnamed formula, goes (used by: opposition-normative)
  - before: `  cannot_opposite_evaluation/3: "If %s receives the evaluation %s. It cannot receive the opposite evaluation %s at the same time and in the same respect."`
  - after: `  cannot_opposite_evaluation/3: "If %s is given the evaluation %s, it cannot, in the same respect and at the same time, be given the opposite evaluation %s."`
- **68** [insert after] · template · opposition-normative uses cannot_present_sametime(A,X,X2) with 3 arguments; only /2 had a template (used by: opposition-descriptive_1)
  - before: _(none)_
  - after: `  cannot_present_sametime/3: "%s cannot present %s and %s at the same time and in the same respect."`
- **68** · repair — owner decision · change 6, proposal D186: X1, settled by the developer from the literature (D166's practice, 2026-12-24): opposition-normative's major premise is the conditional of 11.2, cannot_opposite_evaluation(A,X,X2), the upstream's unused predicate (its template reworded), where it borrowed the descriptive conclusion's cannot_present_sametime with three places (Walton, Reed and Macagno 2008, pp. 317-318); opposition-descriptive_1 keeps its two places. WAG's cannot_present_sametime/3, added at the cleaning for the misnamed formula, goes (used by: opposition-descriptive_1)
  - before: `  cannot_present_sametime/2: "%s cannot present %s at the same time and in the same respect."
  cannot_present_sametime/3: "%s cannot present %s and %s at the same time and in the same respect."`
  - after: `  cannot_present_sametime/2: "%s cannot present %s at the same time and in the same respect."`
- **69** · typo · misspelled predicate (used by: opposition-normative)
  - before: `  cannot_recieve_evaluation/2: "%s cannot receive the evaluation %s at the same time and in the same respect."`
  - after: `  cannot_receive_evaluation/2: "%s cannot receive the evaluation %s at the same time and in the same respect."`
- **69** [insert after] · addition — owner decision · template for proposal D188's schemes, in our own words, reworded after the D047 review of change 6 (a), round 1 (2026-12-25), C036-1: the exception is the transfer by likeness that its question asks about, where the template stated the result; each argument named once, as Carneades's validator requires, and worded more plainly under the owner's rule of 2026-12-25 (choices of wording and form are the developer's, decided from the literature, WAG's goals, tests and logic, and a rewording must read more plainly) (used by: partial_ground)
  - before: _(none)_
  - after: `  carries_over/2: "What argument %s concludes beyond %s is relevantly like what its grounds are about, so they support it too."`
- **76** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, in our own words (used by: exceptional, precedent_slippery_slope)
  - before: _(none)_
  - after: `  case_exception/2: "%[2]s is an exception to %[1]s."`
- **77** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, in our own words (used by: bridge_from_exceptional_case)
  - before: _(none)_
  - after: `  case_of/2: "%s is a conclusion about the case %s."`
- **77** [insert after] · addition — owner decision · template of candidate C008's sketch (docs/candidates.yml), our own words; change 6, proposal D186: D083 (used by: precaution)
  - before: _(none)_
  - after: `  catastrophic/1: "%s would be catastrophic."`
- **80** · typo · template word 'arguement' (used by: verbal_classification_vagueness)
  - before: `  certainity_no_need/2: "In arguement %s property %s doesn't need to be certain for the sake of the argument." `
  - after: `  certainity_no_need/2: "In argument %s property %s doesn't need to be certain for the sake of the argument." `
- **80** · typo · misspelled predicate (used by: verbal_classification_vagueness)
  - before: `  certainity_no_need/2: "In argument %s property %s doesn't need to be certain for the sake of the argument." `
  - after: `  certainty_no_need/2: "In argument %s property %s doesn't need to be certain for the sake of the argument." `
- **85** · typo · template word 'depent' (used by: circumstantial_ad_hominem)
  - before: `  character_issue/1: "Character is an issue in dialogue, and more specifically, %s 's argument depent on his/her credibility."`
  - after: `  character_issue/1: "Character is an issue in dialogue, and more specifically, %s 's argument depends on his/her credibility."`
- **87** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses character_revelant with 0 argument(s) and the template has 0 %s (used by: ad_hominem)
  - before: `  character_revelant: "In the type of dialogue in which the arguement was used issue of character revelant."`
  - after: `  character_revelant/0: "In the type of dialogue in which the arguement was used issue of character revelant."`
- **87** · typo · template word 'arguement' (used by: ad_hominem)
  - before: `  character_revelant/0: "In the type of dialogue in which the arguement was used issue of character revelant."`
  - after: `  character_revelant/0: "In the type of dialogue in which the argument was used issue of character revelant."`
- **87** · typo · template word 'revelant' (used by: ad_hominem)
  - before: `  character_revelant/0: "In the type of dialogue in which the argument was used issue of character revelant."`
  - after: `  character_revelant/0: "In the type of dialogue in which the argument was used issue of character relevant."`
- **87** · typo · misspelled predicate (used by: ad_hominem)
  - before: `  character_revelant/0: "In the type of dialogue in which the argument was used issue of character relevant."`
  - after: `  character_relevant/0: "In the type of dialogue in which the argument was used issue of character relevant."`
- **87** [insert after] · addition — owner decision · template for the formulas of proposal D022-D093, in our own words (used by: sunk_costs_precommitment)
  - before: _(none)_
  - after: `  choice_at/2: "%s, there is a choice between %s and not doing so."`
- **88** · template · cited_bad_consequences is used with 1 argument (X); the second %s printed '%!s(MISSING)' (used by: threat)
  - before: `  cited_bad_consequences/1: "If you bring about %s, some cited bad consequences, %s, will follow."`
  - after: `  cited_bad_consequences/1: "If you bring about %s, some cited bad consequences will follow."`
- **88** [insert after] · addition — owner decision · template for precedent_slippery_slope (50), in our own words (used by: precedent_slippery_slope)
  - before: _(none)_
  - after: `  claimed_exception/2: "%s is put forward as an exception to the rule %s."`
- **88** [insert after] · repair — owner decision · template for the formulas of proposal D022-D093, in our own words (used by: threat)
  - before: _(none)_
  - after: `  cited_bad_consequences/2: "If you go ahead with %s, the bad consequence cited, %s, will follow."`
- **91** · typo · misspelled predicate (used by: circumstantial_ad_hominem)
  - before: `  commited_opposite/2: "%s is personally committed to the opposite of %s, as shown by commitments expressed in her/ his personal actions or personal circumstances expressing such commitments."`
  - after: `  committed_opposite/2: "%s is personally committed to the opposite of %s, as shown by commitments expressed in her/ his personal actions or personal circumstances expressing such commitments."`
- **96** [insert after] · addition — owner decision · template for proposal D188's schemes, in our own words, reworded after the D047 review of change 6 (a), round 1 (2026-12-25), C036-2: the conclusion reaches beyond K, where 'claims more than K' presupposed that it contains K, which a ground about an earlier time does not (used by: partial_ground)
  - before: _(none)_
  - after: `  concludes_beyond/2: "The conclusion of argument %s reaches beyond %s."`
- **97** · template · the template has 3 %s and both schemes use conflict_goals(P,A2,A) with 3 arguments (used by: no scheme)
  - before: `  conflict_goals/2: "%s has some other goals %s that conflict with %s." `
  - after: `  conflict_goals/3: "%s has some other goals %s that conflict with %s." `
- **97** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, the schemes library's (D024, D025, D105) (used by: established_rule_actor)
  - before: _(none)_
  - after: `  conflicting_action_rule/4: "In case %s, an established rule conflicts with or overrides rule %s for actor %s and action %s."`
- **97** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, the schemes library's (D024, D025, D105) (used by: established_rule)
  - before: _(none)_
  - after: `  conflicting_or_overriding_rule/2: "Another established rule conflicts with or overrides rule %s in its application to conclusion %s."`
- **98** [insert after] · addition — owner decision · template for the formulas of proposal D022-D093, in our own words (used by: bridge_from_continuing)
  - before: _(none)_
  - after: `  continues_trying/2: "%s would continue the effort to realize %s."`
- **98** [insert after] · addition — owner decision · template for proposal D188's schemes, in our own words (used by: reductio)
  - before: _(none)_
  - after: `  contradictory/1: "%s cannot be so: it contradicts itself or what is granted."`
- **102** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses correctly_report with 0 argument(s) and the template has 0 %s (used by: rule_physical_world_2)
  - before: `  correctly_report: "Oflicial rulelebooks correctly report the rules in force."`
  - after: `  correctly_report/0: "Oflicial rulelebooks correctly report the rules in force."`
- **102** · typo · template words 'Oflicial rulelebooks' (OCR) (used by: rule_physical_world_2)
  - before: `  correctly_report/0: "Oflicial rulelebooks correctly report the rules in force."`
  - after: `  correctly_report/0: "Official rulebooks correctly report the rules in force."`
- **103** [insert after] · repair — owner decision · template for the analogy family's two-case form (D001, D028, D029), in our own words (used by: a_fortiori, analogy, practical_analogy_negative, practical_analogy_positive)
  - before: _(none)_
  - after: `  corresponds/2: "In the other case, the counterpart of %s is %s."`
- **103** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: better_course)
  - before: _(none)_
  - after: `  costs_less/2: "%s costs less, or is easier, than %s."`
- **104** [insert after] · addition — owner decision · template for proposal D188's schemes, in our own words, reworded after the D047 review of change 6 (a), round 1 (2026-12-25), C036-1: 'are about K alone', where 'bear only on K' could be read as having no bearing beyond K, which would deny the exception (used by: partial_ground)
  - before: _(none)_
  - after: `  covers_only/2: "The grounds of argument %s are about %s alone."`
- **110** [insert after] · template · abductive_backward uses data_set(D,A) with 2 arguments; only data_set/1 had a template (used by: abductive_backward, abductive_forward)
  - before: _(none)_
  - after: `  data_set/2: "%s is a set of data or supposed facts in case %s."`
- **110** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: treat_alike)
  - before: _(none)_
  - after: `  decides/2: "The criterion %s should decide the case of %s."`
- **111** [insert after] · addition — owner decision · template for proposal D188's schemes, in our own words (used by: definition_unfolding)
  - before: _(none)_
  - after: `  defined_by/2: "%s is defined by the condition %s."`
- **112** [insert after] · addition — owner decision · template for the formulas of proposal D022-D093, in our own words (used by: bridge_from_agent, bridge_from_continuing)
  - before: _(none)_
  - after: `  deliberating_agent/2: "It falls to %s to decide whether to go ahead with %s."`
- **115** [insert after] · repair — owner decision · template for the analogy family's two-case form (D001, D028, D029), in our own words (used by: a_fortiori, analogy, exception_to_rule, practical_analogy_positive, relevant_difference)
  - before: _(none)_
  - after: `  difference_against/3: "%s and %s differ in a way that tells against %s."`
- **115** [insert after] · repair — owner decision · template for the analogy family's two-case form (D001, D028, D029), in our own words (used by: practical_analogy_negative)
  - before: _(none)_
  - after: `  difference_for/3: "%s and %s differ in a way that tells in favour of %s."`
- **115** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: relevant_difference)
  - before: _(none)_
  - after: `  differs/3: "%s and %s differ in %s."`
- **117** [insert after] · repair — owner decision · template for division's heredity assumption (D042), in our own words (used by: division_generic)
  - before: _(none)_
  - after: `  divisionally_hereditary/2: "If %s as a whole has property %s, each of its parts has it too."`
- **118** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses do_obligator with 0 argument(s) and the template has 0 %s (used by: regulative_rule)
  - before: `  do_obligator: "One must not do what is prohibite -obligator-."`
  - after: `  do_obligator/0: "One must not do what is prohibite -obligator-."`
- **118** · typo · template words 'prohibite -obligator-' (cf. obligatory/1: 'prohibited -obligatory-') (used by: regulative_rule)
  - before: `  do_obligator/0: "One must not do what is prohibite -obligator-."`
  - after: `  do_obligator/0: "One must not do what is prohibited -obligatory-."`
- **118** · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); point (b): a template corrected, our own words or the schemes library's (applicable/1 of a rule, not of an argument; the book's slash printed as 'prohibited -obligatory-' in the obligation form) (used by: regulative_rule)
  - before: `  do_obligator/0: "One must not do what is prohibited -obligatory-."`
  - after: `  do_obligator/0: "What is obligatory must be done, and what is prohibited must not be done."`
- **119** [insert after] · addition — owner decision · template for the answer scheme's premises (D095), in our own words (used by: finding_out_first)
  - before: _(none)_
  - after: `  done_in_time/2: "%s can be done before the decision on action %s must be taken."`
- **119** [insert after] · repair — owner decision · template for proposal D186 (change 6), in our own words; change 6, proposal D186: D032: verbal_classification gets an exception for a doubtful classification, doubtful_classification(F,G), which the book's 14/CQ2 asks about (a classification resting on a definition open to doubt) (used by: verbal_classification)
  - before: _(none)_
  - after: `  doubtful_classification/2: "Classing %s as a kind of %s rests on a definition that is open to doubt here."`
- **121** · typo · template word 'achive' (used by: end_and_means_3)
  - before: `  easy_to_achive/1: "%s is easy to achive."`
  - after: `  easy_to_achive/1: "%s is easy to achieve."`
- **121** · typo · misspelled predicate (used by: end_and_means_3)
  - before: `  easy_to_achive/1: "%s is easy to achieve."`
  - after: `  easy_to_achieve/1: "%s is easy to achieve."`
- **122** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: end_and_means_1)
  - before: _(none)_
  - after: `  end_too_slight/2: "In judging %s, the benefit of serving the end %s is too slight to justify a favourable verdict."`
- **123** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, the schemes library's (D024, D025, D105) (used by: established_rule_actor)
  - before: _(none)_
  - after: `  established_action_rule/4: "In case %s, rule %s is established for actor %s and requires action %s as an instance of its action types."`
- **123** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, in our own words, reworded after the D047 review of change 6 (a), round 1 (2026-12-25), as choice 2 has it (RULES #2), settled by the developer under the owner's rule of 2026-12-25 (choices of wording and form are the developer's, decided from the literature, WAG's goals, tests and logic, and a rewording must read more plainly): the warrant is the book's conditional, 55.1's major premise, in its own words and CQ1's (Walton, Reed and Macagno 2008, p. 343: types of actions that include A, which x must carry out unless the case is an exception), where the schemes library's words asserted the duty the argument concludes (D025) (used by: established_rule_actor)
  - before: _(none)_
  - after: `  established_action_warrant/4: "In case %s, if rule %s is established for actor %s and requires types of actions that include %s, then the actor must carry it out unless the case is an exception."`
- **124** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, in our own words (used by: rule_evaluative)
  - before: _(none)_
  - after: `  evaluation_justified/1: "The evaluation %s is justified."`
- **130** · typo · misspelled predicate (used by: inconsistent_commitment)
  - before: `  evidence_not_commited/2: "There are evidence in this particular case shows that %s is not committed to %s." `
  - after: `  evidence_not_committed/2: "There are evidence in this particular case shows that %s is not committed to %s." `
- **130** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, in our own words (used by: exceptional)
  - before: _(none)_
  - after: `  exception_backed/2: "Unless %[2]s is a recognized kind of exception to %[1]s, there is evidence that the rule does not reach that case."`
- **130** [insert after] · repair — owner decision · template for proposal D186 (change 6), in our own words; change 6, proposal D186: D017, D016: exclusiveness is stated in the premise, exclusive_requirement_alternatives(A,B), as the book's either-or premise reads and the schemes library has it, the proponent's to show; the conclusion is the negation of is_required(B), which meets only is_required(B): not required is not should not be done (D016). can_be_required/2 and not_required/1 are kept as orphans (used by: alternative_normative)
  - before: _(none)_
  - after: `  exclusive_requirement_alternatives/2: "%s and %s are alternatives that cannot both be required."`
- **131** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, in our own words (choice (C4): the schemes library's repeats eight words of 55.3's rebuttal factor, D043) (used by: regulative_rule)
  - before: _(none)_
  - after: `  excuse_or_overriding_duty/2: "%s has a good excuse, or a weightier duty, that sets aside the rule on %s."`
- **132** · template · language key without /arity; regulative_rule uses 'excuse' with 0 arguments (excuse/1 is a different predicate, used by plea_for_excuse) (used by: plea_for_excuse)
  - before: `  excuse: "%s has an adequate excuse or an overriding duty."`
  - after: `  excuse/0: "%s has an adequate excuse or an overriding duty."`
- **132** · template · excuse is used with 0 arguments, so the template may not contain %s (used by: plea_for_excuse)
  - before: `  excuse/0: "%s has an adequate excuse or an overriding duty."`
  - after: `  excuse/0: "The agent has an adequate excuse or an overriding duty."`
- **132** [delete] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); point (f), D105: excuse/0 goes with the 0-ary excuse; it is used by no scheme (used by: plea_for_excuse)
  - before: `  excuse/0: "The agent has an adequate excuse or an overriding duty."`
  - after: _(none)_
- **134** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: incentive_prediction)
  - before: _(none)_
  - after: `  expects/3: "%s expects %s to bring about %s."`
- **138** [insert after] · repair — owner decision · template for the consequences' new formulas (D008, D065, D069, D072), in our own words (used by: negative_consequences_prudential)
  - before: _(none)_
  - after: `  fails_to_avert/2: "Doing %s would fail to avert %s."`
- **139** · template · favor is used with 1 argument (A); both %s meant A, the second printed '%!s(MISSING)' (used by: popular_opinion)
  - before: `  favor/1: "If %s is generally accepted as truei that gives a reason in favor of %s."`
  - after: `  favor/1: "If %s is generally accepted as truei that gives a reason in favor of it."`
- **139** · typo · template word 'truei' (used by: popular_opinion)
  - before: `  favor/1: "If %s is generally accepted as truei that gives a reason in favor of it."`
  - after: `  favor/1: "If %s is generally accepted as true that gives a reason in favor of it."`
- **141** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: lesser_evil)
  - before: _(none)_
  - after: `  forced_choice/3: "%s must take one of the courses %s and %s, and can take either."`
- **141** [insert after] · addition — owner decision · template for proposal D188's schemes, in our own words (used by: reductio)
  - before: _(none)_
  - after: `  follows_under/2: "On the supposition that %s, it follows that %s."`
- **142** [insert after] · repair — owner decision · template for the consequences' new formulas (D008, D065, D069, D072), in our own words (used by: positive_consequences, positive_consequences_modal)
  - before: _(none)_
  - after: `  gain_discounted_by_bearer/2: "In deciding on action %s, the gain %s counts for less because of whom it would go to."`
- **143** · repair — owner decision · change 6, proposal D186: D012: the premise that stays takes the reading of the one that goes, "is generally accepted as true" (its old template lacked the verb) (used by: popular_opinion)
  - before: `  generally_accepted/1: "%s generally accepted as true."`
  - after: `  generally_accepted/1: "%s is generally accepted as true."`
- **144** [insert after] · repair — owner decision · template for practical reasoning's agent-scoped formulas and the answer schemes (D004, D005, D030, D064, D075, D088-D091), in our own words (used by: practical_necessary_condition)
  - before: _(none)_
  - after: `  goal_achievable_without_any/3: "%s could reach %s without using any of the means %s."`
- **146** [insert after] · repair — owner decision · template for practical reasoning's agent-scoped formulas and the answer schemes (D004, D005, D030, D064, D075, D088-D091), in our own words (used by: better_means, practical_goal, practical_inference, practical_necessary_condition, practical_reasoning1, practical_reasoning2, practical_sufficient_condition)
  - before: _(none)_
  - after: `  goal_of_agent/2: "One of the goals of %s is %s."`
- **147** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses goal_prestige with 0 argument(s) and the template has 0 %s (used by: snob_appeal_ad_populum)
  - before: `  goal_prestige: "Prestige is an important goal for you."`
  - after: `  goal_prestige/0: "Prestige is an important goal for you."`
- **150** [delete] · syntax · duplicate key good/1, identical to line 149 (used by: end_and_means_1, end_and_means_3, end_and_means_less_bad, good_outweighs_bad, greater_good, positive_consequences, positive_consequences_modal, pragmatic_evaluation_good, pragmatic_evaluation_good_modal)
  - before: `  good/1: "%s is good."`
  - after: _(none)_
- **151** · typo · template word 'represen ts' (OCR) (used by: moral_justification_ad_populum)
  - before: `  good_group/2: "Everybody who is good, or who represen ts a group %s with good qualities, accepts policy %s."`
  - after: `  good_group/2: "Everybody who is good, or who represents a group %s with good qualities, accepts policy %s."`
- **152** [insert after] · repair — owner decision · template for the consequence schemes' sided exceptions (D055, D059), in our own words (used by: good_outweighs_bad, greater_good, negative_consequences, negative_consequences_modal, negative_consequences_reasoning, precaution)
  - before: _(none)_
  - after: `  good_outweighs/2: "The action %s has good consequences that outweigh %s."`
- **152** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: pragmatic_evaluation_bad)
  - before: _(none)_
  - after: `  good_outweighs_for/2: "What %s leads to that is good matters more than %s."`
- **152** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: pragmatic_evaluation_bad_modal)
  - before: _(none)_
  - after: `  good_outweighs_prospect/2: "What %s leads to that is good matters more than the prospect of %s."`
- **164** [insert after] · addition — owner decision · template for the consequences' new formulas (D008, D065, D069, D072), in our own words (used by: harm_reduction)
  - before: _(none)_
  - after: `  happens_anyway/2: "Whether or not %s is done, %s will happen."`
- **164** [insert after] · repair — owner decision · template for the consequences' new formulas (D008, D065, D069, D072), in our own words (used by: negative_consequences, negative_consequences_modal, precaution)
  - before: _(none)_
  - after: `  harm_discounted_by_bearer/2: "In deciding on action %s, the harm %s counts for less because of whom it would fall on."`
- **169** · repair — owner decision · D042: has_property(A,P) is division's premise now as well as composition's conclusion, so its template drops the conclusion's 'Therefore,' (a premise whose template opens 'Therefore' reads as a conclusion; see the semantic concerns); the statement is unchanged (proposal D042-D154) (used by: composition_generic, counterexample, division_generic)
  - before: `  has_property/2: "Therefore, %s has property %s."`
  - after: `  has_property/2: "%s has property %s."`
- **184** [insert after] · repair — owner decision · template for proposal D186 (change 6), in our own words; change 6, proposal D186: the D047 review of change 6 (a), round 1 (2026-12-25), X4 (D186 #3), settled by the developer from the literature as X1 and X2 were, and checked in the review's round 2: exception_to_rule's exception inapplicable_rule(R) named the rule alone, so that one argument for it defeated that rule's application to every case; it names the current case, inapplicable_rule(R,C2), so that it blocks this application of this rule and no other, as D024 scopes the rule family's exceptions (57/CQ1 asks whether the rule really applies to this case: Walton, Reed and Macagno 2008, p. 344; Walton 2005, p. 84). inapplicable_rule/1 is kept as an orphan (used by: exception_to_rule)
  - before: _(none)_
  - after: `  inapplicable_rule/2: "Rule %s does not apply to the case %s."`
- **185** [insert after] · repair — owner decision · template for practical reasoning's agent-scoped formulas and the answer schemes (D004, D005, D030, D064, D075, D088-D091), in our own words (used by: practical_inference)
  - before: _(none)_
  - after: `  incompatible_consequences/3: "For %s, %s would have consequences that work against %s."`
- **186** [insert after] · repair — owner decision · template for practical reasoning's agent-scoped formulas and the answer schemes (D004, D005, D030, D064, D075, D088-D091), in our own words (used by: practical_goal, practical_inference, practical_necessary_condition, practical_reasoning1, practical_reasoning2, practical_sufficient_condition, two_person_practical)
  - before: _(none)_
  - after: `  incompatible_goal/2: "Another goal of %s is incompatible with %s."`
- **194** · typo · misspelled predicate (used by: verbal_slippery_slope)
  - before: `  individuals_propoerty/3: "If %s, has %s then, %s has it too."`
  - after: `  individuals_property/3: "If %s, has %s then, %s has it too."`
- **195** · typo · template word 'vinue' (OCR) (used by: inconsistent_commitment)
  - before: `  initial_commitment/2: "%s has claimed or indicated that he is committed to proposition %s. Generally, or by vinue of what he has said in the past."`
  - after: `  initial_commitment/2: "%s has claimed or indicated that he is committed to proposition %s. Generally, or by virtue of what he has said in the past."`
- **195** [insert after] · addition — owner decision · template for full_slippery_slope (53), in our own words (the category file's repeats the book) (used by: full_slippery_slope)
  - before: _(none)_
  - after: `  initial_presumption/1: "At the outset, %s is presumed acceptable."`
- **197** · repair — owner decision · template for the two-place exception (D071, D097), in our own words (used by: bridge_from_causal_chain, bridge_from_causal_chain_modal, cause_to_effect, cause_to_effect_modal, factor_interference)
  - before: `  interference/1: "An event has occurred which interferes with event %s."`
  - after: `  interference/2: "Another causal factor in this case keeps, or would keep, %s from bringing about %s."`
- **199** [insert after] · addition — owner decision · template for precedent_slippery_slope (50), in our own words (used by: precedent_slippery_slope)
  - before: _(none)_
  - after: `  intolerable_exception/2: "Making an exception of %s to the rule %s would be intolerable."`
- **199** [insert after] · addition — owner decision · template of candidate C008's sketch (docs/candidates.yml), our own words; change 6, proposal D186: D083 (used by: precaution)
  - before: _(none)_
  - after: `  irreversible/1: "%s could not be undone."`
- **200** · template · malformed verb '% i' printed '%!i(string=...)s' (used by: no scheme)
  - before: `  is/2: "% is %s."`
  - after: `  is/2: "%s is %s."`
- **200** · repair — owner decision · D084: is/2 is reserved for GoCHR assignment; use is_a/2 for the ordinary two-place predicate, preserving its argument order and English wording. No coextensivity premise or other source reinterpretation is added. (used by: group_2, rule_physical_world_1)
  - before: `  is/2: "%s is %s."`
  - after: `  is_a/2: "%s is %s."`
- **204** [insert after] · addition — owner decision · template for full_slippery_slope (53), in our own words (the category file's repeats the book) (used by: full_slippery_slope)
  - before: _(none)_
  - after: `  leads_to_next/3: "In the chain of cases from %s through %s to %s, every case brings on the following one, through causal, precedent or analogical links."`
- **204** [insert after] · addition — owner decision · template for full_slippery_slope (53), in our own words (the category file's repeats the book) (used by: full_slippery_slope)
  - before: _(none)_
  - after: `  led_to_step/2: "Accepting a case in the series from %s to %s will in fact carry people on to the next one."`
- **204** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: pragmatic_evaluation_bad, pragmatic_evaluation_good)
  - before: _(none)_
  - after: `  leads_to/2: "%s leads to %s."`
- **205** [insert after] · addition — owner decision · template for the consequences' new formulas (D008, D065, D069, D072), in our own words (used by: harm_reduction)
  - before: _(none)_
  - after: `  less_harmful_per_occurrence/2: "Doing %s would make each occurrence of %s less harmful."`
- **205** [insert after] · addition — owner decision · template for the formulas of proposal D022-D093, in our own words (used by: end_and_means_less_bad)
  - before: _(none)_
  - after: `  less_bad_as_means/2: "Being a means to the good end %[2]s would make %[1]s less bad."`
- **205** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: lesser_evil)
  - before: _(none)_
  - after: `  less_bad/2: "%s is less bad than %s."`
- **205** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: incentive_prediction)
  - before: _(none)_
  - after: `  likely_to_do/2: "%s is likely to undertake %s."`
- **206** [insert after] · addition — owner decision · template for the answer schemes (D064, D075, D089), in our own words (used by: bad_outweighs_good, good_outweighs_bad, greater_good)
  - before: _(none)_
  - after: `  matters_more/2: "%s matters more than %s."`
- **206** [insert after] · addition — owner decision · template for the consequences' new formulas (D008, D065, D069, D072), in our own words (used by: bridge_from_possible_good, bridge_from_possible_harm)
  - before: _(none)_
  - after: `  matters_to_decision/2: "The chance that action %s brings about %s is large enough, given what that consequence would be, to bear on whether the action should be performed."`
- **206** [insert after] · addition — owner decision · template for the consequences' new formulas (D008, D065, D069, D072), in our own words (used by: bridge_from_possible_harm, negative_consequences_modal, precaution)
  - before: _(none)_
  - after: `  may_be_unwise_to_perform/2: "Action %s may be unwise to perform because of %s."`
- **206** [insert after] · addition — owner decision · template for the consequences' new formulas (D008, D065, D069, D072), in our own words (used by: bridge_from_possible_good, positive_consequences_modal)
  - before: _(none)_
  - after: `  may_be_worth_performing/2: "Action %s may be worth performing for the sake of %s."`
- **206** [insert after] · addition — owner decision · template for the consequences' new formulas (D008, D065, D069, D072), in our own words (used by: bridge_from_causal_chain_modal, negative_consequences_modal, positive_consequences_modal, precaution)
  - before: _(none)_
  - after: `  may_bring_about/2: "The action %s may bring about %s."`
- **207** [insert after] · addition — owner decision · template for cause_to_effect_modal (audit N8), in our own words (used by: cause_to_effect_modal, predicted_to_possible)
  - before: _(none)_
  - after: `  may_occur/1: "An event %s has happened, or could happen."`
- **207** [insert after] · repair — owner decision · template for the formulas of proposal D022-D093, in our own words (used by: end_and_means_1)
  - before: _(none)_
  - after: `  means_bad_outweighs/2: "As a means to the good end %[2]s, %[1]s would have bad consequences that matter more than that end."`
- **207** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: pragmatic_evaluation_bad_modal, pragmatic_evaluation_good_modal)
  - before: _(none)_
  - after: `  may_lead_to/2: "%s may lead to %s."`
- **208** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses means_end with 1 argument(s) and the template has 1 %s (used by: end_and_means_2)
  - before: `  means_end: "Means %s should be regarded as an end."`
  - after: `  means_end/1: "Means %s should be regarded as an end."`
- **208** [insert after] · addition — owner decision · template for the formulas of proposal D022-D093, in our own words (used by: end_and_means_bad)
  - before: _(none)_
  - after: `  means_good_outweighs/2: "As a means to the bad end %[2]s, %[1]s would have good consequences that matter more than that end."`
- **213** · typo · template word 'Appearence' (used by: no scheme)
  - before: `  misleading/1: "Appearence of the objects looking like it could be classified under %s is misleading for some reasons."`
  - after: `  misleading/1: "Appearance of the objects looking like it could be classified under %s is misleading for some reasons."`
- **216** [insert after] · repair — owner decision · template for practical reasoning's agent-scoped formulas and the answer schemes (D004, D005, D030, D064, D075, D088-D091), in our own words (used by: practical_necessary_condition, practical_sufficient_condition)
  - before: _(none)_
  - after: `  more_acceptable_bringing/3: "%s would rather bring about %s than leave %s undone."`
- **217** [insert after] · addition — owner decision · template for the answer schemes (D064, D075, D089), in our own words (used by: better_means)
  - before: _(none)_
  - after: `  more_effective_means/4: "For %s, %s would realize %s more effectively than %s: more surely, sooner or at lower cost."`
- **218** · typo · template word 'effecient' (used by: no scheme)
  - before: `  more_efficient_alternative_actions/2: " More effecient actions bringing about %s and that would also brin about %s."`
  - after: `  more_efficient_alternative_actions/2: " More efficient actions bringing about %s and that would also brin about %s."`
- **218** · typo · template word 'brin' (used by: no scheme)
  - before: `  more_efficient_alternative_actions/2: " More efficient actions bringing about %s and that would also brin about %s."`
  - after: `  more_efficient_alternative_actions/2: " More efficient actions bringing about %s and that would also bring about %s."`
- **219** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses more_important_ends with 0 argument(s) and the template has 0 %s (used by: end_and_means_2)
  - before: `  more_important_ends: "Ends are more important than the means used to achieve them."`
  - after: `  more_important_ends/0: "Ends are more important than the means used to achieve them."`
- **221** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses more_reliable with 0 argument(s) and the template has 0 %s (used by: sign)
  - before: `  more_reliable: "There are more reliable account for the sign."`
  - after: `  more_reliable/0: "There are more reliable account for the sign."`
- **221** · repair — owner decision · template for proposal D186 (change 6), in our own words; change 6, proposal D186: D002 (2026-11-22, the owner's standing rule): sign's exception names the finding and the proposition it would indicate, more_reliable(A,B), as the schemes library has it, so that another explanation shown against one sign argument does not defeat another; the 0-ary atom was one statement for every sign argument (audit REPORT §3.2). The alternative event is the answer's witness. The template, keyed /0, becomes /2, as D097 replaced interference/1 (used by: sign)
  - before: `  more_reliable/0: "There are more reliable account for the sign."`
  - after: `  more_reliable/2: "The finding %s is more reliably accounted for by something other than %s."`
- **221** [insert after] · repair — owner decision · template for proposal D186 (change 6), in our own words; change 6, proposal D186: D018: the target of correlation's second question (29/CQ2, any reason to think the correlation is more than a coincidence) is widened from explanatory_theory(E1,E2), a theory of how E1 causes E2, which is one such reason, to more_than_coincidence(E1,E2), a predicate of its own, an assumption still (the developer's note F7, after Walton, Reed and Macagno 2008, p. 329, and Walton 1995, p. 142); links.json records the migration. explanatory_theory/2 is kept as an orphan (used by: correlation_to_cause)
  - before: _(none)_
  - after: `  more_than_coincidence/2: "The correlation between %s and %s is more than a coincidence."`
- **227** [insert after] · repair — owner decision · template for practical reasoning's agent-scoped formulas and the answer schemes (D004, D005, D030, D064, D075, D088-D091), in our own words (used by: practical_necessary_condition)
  - before: _(none)_
  - after: `  necessary_action/4: "%s chose %s, among the means %s, as an acceptable or the best means needed for %s."`
- **227** [insert after] · addition — owner decision · template of candidate C013's sketch (docs/candidates.yml), our own words; change 6, proposal D186: D083 (used by: greater_good)
  - before: _(none)_
  - after: `  needed_for/2: "%s is needed for %s."`
- **229** · repair — owner decision · the template said that a bad value supports commitment to the goal, the opposite of the book's 19.2; rewritten in our own words (used by: negative_value)
  - before: `  negative_affects/3: "The fact that value %s is negative affects the interpretation and therefore the evaluation of goal %s of agent %s, if value is bad, it supports commitment to goal."`
  - after: `  negative_affects/3: "That value %s is negative bears on how goal %s of agent %s is judged: a bad value counts against commitment to the goal."`
- **230** [insert after] · addition — owner decision · template for the consequences' new formulas (D008, D065, D069, D072), in our own words (used by: harm_reduction)
  - before: _(none)_
  - after: `  no_net_reduction/2: "Doing %s would not lower the harm that %s does overall."`
- **230** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: slight_consequence)
  - before: _(none)_
  - after: `  negligible_for_decision/2: "Under the criteria for deciding on action %s, the outcome %s, at so small an extent, does not count."`
- **230** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: negative_consequences)
  - before: _(none)_
  - after: `  net_benefit/1: "All told, the benefits of the action %s outweigh its costs."`
- **230** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: positive_consequences)
  - before: _(none)_
  - after: `  net_cost/1: "All told, the costs of the action %s outweigh its benefits."`
- **230** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: lesser_evil)
  - before: _(none)_
  - after: `  no_better_all_told/2: "All told, %s would be no better than %s."`
- **231** · typo · template word 'thte' (used by: negative_normal_expectations)
  - before: `  normal_true/1: "If thte situation were normal, %s would he true."`
  - after: `  normal_true/1: "If the situation were normal, %s would he true."`
- **231** · typo · template word 'he' for 'be' (OCR) (used by: negative_normal_expectations)
  - before: `  normal_true/1: "If the situation were normal, %s would he true."`
  - after: `  normal_true/1: "If the situation were normal, %s would be true."`
- **231** [insert after] · addition — owner decision · template for full_slippery_slope (53), in our own words (the category file's repeats the book) (used by: full_slippery_slope)
  - before: _(none)_
  - after: `  not_acceptable_step/1: "%s cannot be accepted after all, whatever the initial presumption."`
- **239** · typo · misspelled predicate (used by: verbal_slippery_slope)
  - before: `  not_has_propery/2: "Therefore, you can't truly say that %s, has %s"`
  - after: `  not_has_property/2: "Therefore, you can't truly say that %s, has %s"`
- **242** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses not_necessarily_true with 0 argument(s) and the template has 0 %s (used by: rule_physical_world_1)
  - before: `  not_necessarily_true: "First premise not necessary true." `
  - after: `  not_necessarily_true/0: "First premise not necessary true." `
- **243** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses not_normal with 0 argument(s) and the template has 0 %s (used by: negative_normal_expectations)
  - before: `  not_normal: "Therefore, the situation is not normal."`
  - after: `  not_normal/0: "Therefore, the situation is not normal."`
- **245** · template · malformed verb '%i' printed '%!i(string=...)s' (used by: no scheme)
  - before: `  not_required/1: "%is not required."`
  - after: `  not_required/1: "%s is not required."`
- **248** · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); point (b): a template corrected, our own words or the schemes library's (applicable/1 of a rule, not of an argument; the book's slash printed as 'prohibited -obligatory-' in the obligation form) (used by: regulative_rule)
  - before: `  obligatory/1: "%s is prohibited -obligatory-."`
  - after: `  obligatory/1: "%s is obligatory."`
- **250** · repair — owner decision · D062: danger concludes about the action, not the danger (37). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093) The template, in our own words. (used by: danger)
  - before: `  occur/2: "If the respondent bring about %s then %s will occur."`
  - after: `  occur/2: "If the respondent goes ahead with %s, then %s will occur."`
- **251** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses oficcial_rulebook with 3 argument(s) and the template has 3 %s (used by: rule_physical_world_2)
  - before: `  oficcial_rulebook: "In the official rulebook for %s -a rule governed institution, such as a game- it is stated that %s counts as %s."`
  - after: `  oficcial_rulebook/3: "In the official rulebook for %s -a rule governed institution, such as a game- it is stated that %s counts as %s."`
- **251** · typo · misspelled predicate (used by: rule_physical_world_2)
  - before: `  oficcial_rulebook/3: "In the official rulebook for %s -a rule governed institution, such as a game- it is stated that %s counts as %s."`
  - after: `  official_rulebook/3: "In the official rulebook for %s -a rule governed institution, such as a game- it is stated that %s counts as %s."`
- **251** [insert after] · addition — owner decision · template for proposal D188's schemes, in our own words (used by: reductio)
  - before: _(none)_
  - after: `  only_supposition/2: "Getting from %s to %s rests on no other open supposition, only on what is granted."`
- **252** · repair — owner decision · D093: found in drafting step C4 and in the review of its first version: practical reasoning's formulas for the goal and the questions, the goal's possibility, and the templates of the changed schemes. Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093) The template, in our own words. (used by: fear)
  - before: `  only_way_prevent/2: "But the only way for you to prevent %s is bring about %s."`
  - after: `  only_way_prevent/2: "The only way for you to prevent %s is %s."`
- **255** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses other_consequences with 1 argument(s) and the template has 1 %s (used by: no scheme)
  - before: `  other_consequences: "There are some good or bad consequences of doing %s should be taken into account."`
  - after: `  other_consequences/1: "There are some good or bad consequences of doing %s should be taken into account."`
- **255** · repair — owner decision · the exception now carries the book's 33/CQ3 in the three consequence schemes (below), and an exception that holds defeats the argument whatever the weights; so it must say that the opposite consequences outweigh the cited ones, not only that some exist. The old template was also ungrammatical. In our own words (used by: no scheme)
  - before: `  other_consequences/1: "There are some good or bad consequences of doing %s should be taken into account."`
  - after: `  other_consequences/1: "Doing %s also has consequences of the opposite kind that outweigh the ones cited."`
- **256** · template · the predicate has 2 arguments (A,C); 'A %s' was the variable name plus a stray %s ('A is true') (used by: negative_practical)
  - before: `  other_consequences_presumption/2: "If I act on the presum ption that %s is not true, and A %s true, consequences %s will follow."`
  - after: `  other_consequences_presumption/2: "If I act on the presum ption that %s is not true, and it is true, consequences %s will follow."`
- **256** · typo · template word 'presum ption' (OCR) (used by: negative_practical)
  - before: `  other_consequences_presumption/2: "If I act on the presum ption that %s is not true, and it is true, consequences %s will follow."`
  - after: `  other_consequences_presumption/2: "If I act on the presumption that %s is not true, and it is true, consequences %s will follow."`
- **260** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses ought_to_continue with 2 argument(s) and the template has 2 %s (used by: bridge_from_continuing, waste)
  - before: `  ought_to_continue: "Therefore, %s ought to continue trying to realize %s."`
  - after: `  ought_to_continue/2: "Therefore, %s ought to continue trying to realize %s."`
- **260** · repair — owner decision · D093: found in drafting step C4 and in the review of its first version: practical reasoning's formulas for the goal and the questions, the goal's possibility, and the templates of the changed schemes. Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093) The template, in our own words. (used by: bridge_from_continuing, waste)
  - before: `  ought_to_continue/2: "Therefore, %s ought to continue trying to realize %s."`
  - after: `  ought_to_continue/2: "%s ought to continue trying to realize %s."`
- **261** [insert after] · addition — owner decision · template for whole_into_parts (10.2), in our own words (the category file's repeats the book) (used by: whole_into_parts)
  - before: _(none)_
  - after: `  part_is/2: "The part %s has %s."`
- **262** · typo · misspelled predicate (used by: part_in_whole)
  - before: `  part_propert/2: "%s is %s." `
  - after: `  part_property/2: "%s is %s." `
- **262** [insert after] · addition — owner decision · template for whole_into_parts (10.2), in our own words (the category file's repeats the book) (used by: whole_into_parts)
  - before: _(none)_
  - after: `  part_whole/5: "%s can have %s only if at least one of %s, %s and %s has it."`
- **277** · template · popular_practise is used with 1 argument (A); both %s meant A, the second printed '%!s(MISSING)' (used by: popular_practice)
  - before: `  popular_practise/1: "%s is a popular practice among those who are familiar with what is acceptable or not in regard to %s."`
  - after: `  popular_practise/1: "%s is a popular practice among those who are familiar with what is acceptable or not in regard to it."`
- **277** · typo · misspelled predicate and scheme id ('practise' for the noun 'practice') (used by: popular_practice)
  - before: `  popular_practise/1: "%s is a popular practice among those who are familiar with what is acceptable or not in regard to it."`
  - after: `  popular_practice/1: "%s is a popular practice among those who are familiar with what is acceptable or not in regard to it."`
- **277** [insert after] · repair — owner decision · template for the formulas of proposal D022-D093, in our own words (used by: threat)
  - before: _(none)_
  - after: `  position_to_bring_about/1: "I am in a position to bring about %s."`
- **278** [delete] · typo · 'posible' is a misspelling of 'possible'; renamed in its only use (line 1105), which then uses the existing template possible/1 (line 284); a second possible/1 key would be a duplicate (used by: no scheme)
  - before: `  posible/1: "%s is possible."`
  - after: _(none)_
- **281** · template · the template has 2 %s and the scheme uses position_to_know_group(G,A) (used by: position_to_know_ad_populum)
  - before: `  position_to_know_group/1: "Group %s is in a special position to know that %s is true."`
  - after: `  position_to_know_group/2: "Group %s is in a special position to know that %s is true."`
- **290** [insert after] · addition — owner decision · template for precedent_slippery_slope (50), in our own words (used by: precedent_slippery_slope)
  - before: _(none)_
  - after: `  precedent_chain/3: "From %s to %s runs a chain of cases, each so like the next that an exception for one commits us to an exception for the next under the rule %s."`
- **290** [insert after] · repair — owner decision · template for practical reasoning's agent-scoped formulas and the answer schemes (D004, D005, D030, D064, D075, D088-D091), in our own words (used by: practical_necessary_condition, practical_sufficient_condition)
  - before: _(none)_
  - after: `  practicality_action/2: "As far as %s can tell, nothing that cannot be changed stands in the way of bringing about %s."`
- **290** [insert after] · addition — owner decision · template for the formulas of proposal D022-D093, in our own words (used by: sunk_costs_precommitment)
  - before: _(none)_
  - after: `  precommitted/4: "What %[1]s did or undertook %[3]s is a commitment, binding %[4]s, to %[2]s."`
- **290** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: factor_interference)
  - before: _(none)_
  - after: `  present_factor/2: "%s is present, or would come with %s, in this case."`
- **295** [insert after] · addition — owner decision · template for the consequences' new formulas (D008, D065, D069, D072), in our own words (used by: harm_reduction)
  - before: _(none)_
  - after: `  preventable_otherwise/2: "A course open to whoever would do %s could prevent %s."`
- **295** · repair — owner decision · D093: found in drafting step C4 and in the review of its first version: practical reasoning's formulas for the goal and the questions, the goal's possibility, and the templates of the changed schemes. Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093) The template, in our own words. (used by: fear)
  - before: `  prevent/1: "Therefore, you ought to prevent %s if possible."
  preventable_otherwise/2: "A course open to whoever would do %s could prevent %s."`
  - after: `  prevent/1: "You ought to prevent %s if you can."
  preventable_otherwise/2: "A course open to whoever would do %s could prevent %s."`
- **296** [insert after] · repair — owner decision · template for practical reasoning's agent-scoped formulas and the answer schemes (D004, D005, D030, D064, D075, D088-D091), in our own words (used by: practical_reasoning1)
  - before: _(none)_
  - after: `  promote_more_effectively/3: "There is a way for %s to promote the value %s more effectively than %s."`
- **297** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses proper_sequence with 0 argument(s) and the template has 0 %s (used by: gradualism)
  - before: `  proper_sequence: "Sequence of proposition is dealt with in the appropriate order."`
  - after: `  proper_sequence/0: "Sequence of proposition is dealt with in the appropriate order."`
- **299** · typo · misspelled predicate (used by: verbal_classification_vagueness)
  - before: `  property_precion_needed/1: "%s occurs in a context of dialogue that requires a certain level of precision that is appropriate for that context."`
  - after: `  property_precision_needed/1: "%s occurs in a context of dialogue that requires a certain level of precision that is appropriate for that context."`
- **302** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses prudential with 1 argument(s) and the template has 1 %s (used by: no scheme)
  - before: `  prudential: "Therefore, you ought to reconsider other things being equal and you ought prudentially to do %s."`
  - after: `  prudential/1: "Therefore, you ought to reconsider other things being equal and you ought prudentially to do %s."`
- **304** [insert after] · repair — owner decision · template for practical reasoning's agent-scoped formulas and the answer schemes (D004, D005, D030, D064, D075, D088-D091), in our own words (used by: better_means, bridge_from_continuing, practical_goal, practical_inference, practical_necessary_condition, practical_reasoning1, practical_reasoning2, practical_sufficient_condition, two_person_practical)
  - before: _(none)_
  - after: `  realize_more_effectively/3: "There is a way for %s to realize the goal %s more effectively than %s."`
- **306** · repair — owner decision · D081, decided under the owner's standing rule of 2026-11-22 on ChatGPT's stage review, with the book's page images checked independently (proposal D081-D084): Walton, Reed and Macagno (2008), printed pp. 340-341, entry 51: template for the property-scoped reapplication_sequence(A2,A,P) (line 1557) (used by: sorites_slippery_slope)
  - before: `  reapplication_sequence: "A sequence of modus ponens subarguments, a premise set linking premises and conclusions from the clear area through the grey area."`
  - after: `  reapplication_sequence/3: "A sequence of modus ponens subarguments, a premise set linking premises and conclusions from the clear area through the grey area."`
- **306** · repair — owner decision · D081, decided under the owner's standing rule of 2026-11-22 on ChatGPT's stage review, with the book's page images checked independently (proposal D081-D084): Walton, Reed and Macagno (2008), printed pp. 340-341, entry 51: the template names both ends of the chain and its property, in our own words (used by: sorites_slippery_slope)
  - before: `  reapplication_sequence/3: "A sequence of modus ponens subarguments, a premise set linking premises and conclusions from the clear area through the grey area."`
  - after: `  reapplication_sequence/3: "A chain of modus ponens steps leads from %s, in the clear area, through the grey area to %s, each step concerning %s."`
- **308** [insert after] · repair — owner decision · template for negative_value's new conclusion, in our own words (used by: negative_value)
  - before: _(none)_
  - after: `  reason_retracting_goal/2: "%s is a reason to give up commitment to goal %s."`
- **309** · typo · misspelled predicate (used by: memory)
  - before: `  reasonable_belive/1: "It is reasonable to believe %s."`
  - after: `  reasonable_believe/1: "It is reasonable to believe %s."`
- **310** [insert after] · repair — owner decision · template for the formulas of proposal D022-D093, in our own words (used by: waste)
  - before: _(none)_
  - after: `  reassessment_against_continuing/2: "Leaving aside past losses that cannot be recovered, a reassessment of the costs and benefits from now on goes against %s continuing to try to realize %s."`
- **312** · typo · template word 'recieves' (used by: opposition-normative)
  - before: `  recieves_evaluation/2: "%s recieves the evaluation %s." `
  - after: `  recieves_evaluation/2: "%s receives the evaluation %s." `
- **312** · typo · misspelled predicate (used by: opposition-normative)
  - before: `  recieves_evaluation/2: "%s receives the evaluation %s." `
  - after: `  receives_evaluation/2: "%s receives the evaluation %s." `
- **313** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses reference_class with 0 argument(s) and the template has 0 %s (used by: retroductive)
  - before: `  reference_class: "Reference class of other agents who also might have brought about this event and also have same character is sufficient."`
  - after: `  reference_class/0: "Reference class of other agents who also might have brought about this event and also have same character is sufficient."`
- **318** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: parallel_argument_refutation)
  - before: _(none)_
  - after: `  relevant_disanalogy/2: "%s and %s differ in a respect that bears on whether their premises support their conclusions."`
- **321** · repair — owner decision · the template nearly repeated the book's premise and had a stray comma; rewritten in our own words for the two-case form (D028, D029) (used by: practical_analogy_positive)
  - before: `  right_to_do/2: "The right thing to do in %s, was to carry out action %s."`
  - after: `  right_to_do/2: "In %s, %s was the right course."`
- **323** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses rule_changed with 0 argument(s) and the template has 0 %s (used by: rule_physical_world_2)
  - before: `  rule_changed: "The rule has changed since the publication of the rulebook." `
  - after: `  rule_changed/0: "The rule has changed since the publication of the rulebook." `
- **323** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, in our own words (used by: rule_prescriptive)
  - before: _(none)_
  - after: `  rule_conduct/2: "When %s is the case, the conduct %s is required."`
- **323** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, in our own words (used by: rule_evaluative)
  - before: _(none)_
  - after: `  rule_evaluation/2: "When %s is the case, the evaluation %s is justified."`
- **323** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, in our own words (used by: defeasible_modus_ponens)
  - before: _(none)_
  - after: `  rule_excepted/2: "The defeasible rule from %s to %s has an exception in this case."`
- **323** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, the schemes library's (D024, D025, D105) (used by: bridge_from_exceptional_case, established_rule)
  - before: _(none)_
  - after: `  rule_exception_or_excuse/2: "An exceptional case or an adequate excuse defeats rule %s in its application to conclusion %s."`
- **325** · typo · template word 'o f' (OCR) (used by: plea_for_excuse)
  - before: `  rule_require/3: "Normally, rule %s requires or forbids a type o f action or inaction %s, which carries with it a sanction - penalty- %s."`
  - after: `  rule_require/3: "Normally, rule %s requires or forbids a type of action or inaction %s, which carries with it a sanction - penalty- %s."`
- **326** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, in our own words (used by: bridge_from_exceptional_case, exceptional)
  - before: _(none)_
  - after: `  rule_waived/2: "%s can be waived for %s."`
- **328** · template · sacrifice_value is used with 2 arguments (A,V); the value V was printed as '%!(EXTRA ...)' (used by: sacrifice)
  - before: `  sacrifice_value/2: "%s has a great value."`
  - after: `  sacrifice_value/2: "%s has a great value %s."`
- **328** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: parallel_argument_refutation)
  - before: _(none)_
  - after: `  same_form/2: "%s argues from its premises to its conclusion by the same warrant as %s."`
- **329** · template · the template has 3 %s and the scheme uses same_meaning(L,W,D) (used by: rule_mental_world)
  - before: `  same_meaning/2: "Speakers of %s believe that %s means the same as %s."`
  - after: `  same_meaning/3: "Speakers of %s believe that %s means the same as %s."`
- **332** [insert after] · addition — owner decision · template for precedent_slippery_slope (50), in our own words (used by: precedent_slippery_slope)
  - before: _(none)_
  - after: `  sets_precedent/3: "Making an exception of %s would commit us to making one of %s as well, since like cases must be treated alike under the rule %s."`
- **332** [insert after] · addition — owner decision · template for the answer scheme's premises (D095), in our own words (used by: finding_out_first)
  - before: _(none)_
  - after: `  settles_whether/3: "%s would settle, reliably enough for the decision, whether action %s brings about %s."`
- **337** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses should_not with 1 argument(s) and the template has 1 %s (used by: no scheme)
  - before: `  should_not: "Therefore you should not bring about %s."`
  - after: `  should_not/1: "Therefore you should not bring about %s."`
- **344** · typo · template word 'caryying' (used by: two_person_practical)
  - before: `  situation_necessiy/4: "As %s sets the situation, %s is a necessary or sufficient condition for caryying out %s, and tells %s this."`
  - after: `  situation_necessiy/4: "As %s sets the situation, %s is a necessary or sufficient condition for carrying out %s, and tells %s this."`
- **344** · typo · misspelled predicate (used by: two_person_practical)
  - before: `  situation_necessiy/4: "As %s sets the situation, %s is a necessary or sufficient condition for carrying out %s, and tells %s this."`
  - after: `  situation_necessity/4: "As %s sets the situation, %s is a necessary or sufficient condition for carrying out %s, and tells %s this."`
- **344** · repair — owner decision · D093: found in drafting step C4 and in the review of its first version: practical reasoning's formulas for the goal and the questions, the goal's possibility, and the templates of the changed schemes. Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093) The template, in our own words. (used by: two_person_practical)
  - before: `  situation_necessity/4: "As %s sets the situation, %s is a necessary or sufficient condition for carrying out %s, and tells %s this."`
  - after: `  situation_necessity/4: "In the view of %s, %s would be a necessary or sufficient condition for realizing %s, a view reported to %s."`
- **344** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: slight_consequence)
  - before: _(none)_
  - after: `  slight/2: "What the action %s would bring about of %s is small."`
- **346** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses speakers_correct with 0 argument(s) and the template has 0 %s (used by: rule_mental_world)
  - before: `  speakers_correct: "Speakers of a language are generally correct about word definitions in that language."`
  - after: `  speakers_correct/0: "Speakers of a language are generally correct about word definitions in that language."`
- **350** · template · special_proposition is used with 2 arguments (A,K); the first was written as the letter A (used by: epistemic_ignorance)
  - before: `  special_proposition/2: "A is a special type of proposition such that if it were true, it would normally or usually be expected to be in %s."`
  - after: `  special_proposition/2: "%s is a special type of proposition such that if it were true, it would normally or usually be expected to be in %s."`
- **353** · repair — owner decision · D093: found in drafting step C4 and in the review of its first version: practical reasoning's formulas for the goal and the questions, the goal's possibility, and the templates of the changed schemes. Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093) The template, in our own words. (used by: waste)
  - before: `  stop_realize_wasted/2: "If %s stops trying to realize %s now, all previous efforts will be wasted."`
  - after: `  stop_realize_wasted/2: "If %s stopped trying to realize %s now, all the previous efforts would be wasted."`
- **354** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses strong_advocate with 3 argument(s) and the template has 3 %s (used by: pragmatic_inconsistency)
  - before: `  strong_advocate: "%s advocate %s in a stron way indicating her personal commitment to %s."`
  - after: `  strong_advocate/3: "%s advocate %s in a stron way indicating her personal commitment to %s."`
- **354** · typo · template word 'stron' (used by: pragmatic_inconsistency)
  - before: `  strong_advocate/3: "%s advocate %s in a stron way indicating her personal commitment to %s."`
  - after: `  strong_advocate/3: "%s advocate %s in a strong way indicating her personal commitment to %s."`
- **355** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: a_fortiori)
  - before: _(none)_
  - after: `  stronger_case/3: "%s is a stronger case than %s for %s."`
- **355** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: incentive_prediction)
  - before: _(none)_
  - after: `  stronger_counter_incentive/3: "%s has a reason not to undertake %s that outweighs %s."`
- **357** · template · language key without /arity; negative_consequences_prudential uses strongly_occur(X) with 1 argument (used by: negative_consequences_prudential)
  - before: `  strongly_occur: "If you don't do %s consequences %s may strongly appear."`
  - after: `  strongly_occur/1: "If you don't do %s consequences %s may strongly appear."`
- **357** · template · strongly_occur is used with 1 argument (X); the template had a second %s (used by: negative_consequences_prudential)
  - before: `  strongly_occur/1: "If you don't do %s consequences %s may strongly appear."`
  - after: `  strongly_occur/1: "If you don't do %s consequences may strongly appear."`
- **357** [insert after] · repair — owner decision · template for the consequence schemes' sided exceptions (D055, D059), in our own words (used by: negative_consequences_prudential)
  - before: _(none)_
  - after: `  strongly_occur/2: "If %s is not done, %s is likely to follow."`
- **358** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: better_course)
  - before: _(none)_
  - after: `  substitute_for/2: "%s could be taken in place of %s, by the same agent, in this decision."`
- **359** · typo · misspelled predicate (used by: no scheme)
  - before: `  succesful_account/2: "%s , is the account that explains %s most successfully."`
  - after: `  successful_account/2: "%s , is the account that explains %s most successfully."`
- **360** · typo · misspelled predicate (used by: abductive_forward)
  - before: `  succesful_diagram/1: "The most plausible -strongest- argument is represented by %s."`
  - after: `  successful_diagram/1: "The most plausible -strongest- argument is represented by %s."`
- **361** · typo · template word 'availablle' (used by: abductive_backward)
  - before: `  sufficient_account/2: "%s itself as an explanation of %s apart from other alternative explanations availablle so far, is sufficient."`
  - after: `  sufficient_account/2: "%s itself as an explanation of %s apart from other alternative explanations available so far, is sufficient."`
- **362** [insert after] · repair — owner decision · template for practical reasoning's agent-scoped formulas and the answer schemes (D004, D005, D030, D064, D075, D088-D091), in our own words (used by: practical_sufficient_condition)
  - before: _(none)_
  - after: `  sufficient_action/4: "%s chose %s, among the means %s, as an acceptable or the best means that would be enough for %s."`
- **364** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses sufficient_evidence with 0 argument(s) and the template has 0 %s (used by: negative_practical)
  - before: `  sufficient_evidence: "search for the evidence progress is sufficient."`
  - after: `  sufficient_evidence/0: "search for the evidence progress is sufficient."`
- **365** [insert after] · addition — owner decision · template for proposal D188's schemes, in our own words (used by: reductio)
  - before: _(none)_
  - after: `  supposed/1: "Suppose, for the argument, that %s."`
- **366** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses synonymous with 0 argument(s) and the template has 0 %s (used by: rule_physical_world_1)
  - before: `  synonymous: "Whenever expressions are referentially coextensive, they are synonymous."`
  - after: `  synonymous/0: "Whenever expressions are referentially coextensive, they are synonymous."`
- **367** · repair — owner decision · D093: found in drafting step C4 and in the review of its first version: practical reasoning's formulas for the goal and the questions, the goal's possibility, and the templates of the changed schemes. Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093) The template, in our own words. (used by: two_person_practical)
  - before: `  tells_intend/3: "%s intends to realize %s, and tells %s this."`
  - after: `  tells_intend/3: "%s, intending to realize %s, told %s so."`
- **367** [insert after] · repair — owner decision · template for proposal D186 (change 6), in our own words; change 6, proposal D186: D035: the testimony is a variable of its own, T: the witness gave T as testimony (testifies(W,T)), and in T the witness states S as true (account_contains(T,S); its template reworded after the D047 review of change 6 (a), round 1, D186 #2), which together state the book's statement premise, so asserts(W,S) goes from the scheme; the book's three consistency questions (3/CQ1-CQ3), about what the witness said, are about T (the developer's note F10, after Walton, Reed and Macagno 2008, p. 310, and Walton 2008, pp. 56-58); believes(W,S), biased(W) and implausible(S) are unchanged (used by: witness_testimony)
  - before: _(none)_
  - after: `  testifies/2: "%s gave %s as testimony."`
- **368** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: lesser_evil)
  - before: _(none)_
  - after: `  third_option/3: "%s has a course open other than %s and %s, so that neither need be taken."`
- **370** [insert after] · repair — owner decision · template for the consequences' new formulas (D008, D065, D069, D072), in our own words (used by: negative_consequences, negative_consequences_modal, positive_consequences, positive_consequences_modal, precaution, slight_consequence)
  - before: _(none)_
  - after: `  too_slight/2: "In deciding on action %s, %s is too slight a consequence to count."`
- **372** · syntax · 'true' is the boolean constant to the Carneades term parser, so 'true/1' is not a predicate symbol (validator); predicate renamed is_true, same template (used by: pop_scheme)
  - before: `  true/1: "%s is true." `
  - after: `  is_true/1: "%s is true." `
- **378** · typo · template word 'generalzation' (used by: from_example)
  - before: `  typical_example/1: "Example %s is an typical example of the kinds of cases the generalzation covers."`
  - after: `  typical_example/1: "Example %s is an typical example of the kinds of cases the generalization covers."`
- **378** · typo · template article 'an typical' (the review of proposal D014-D054, N5) (used by: from_example)
  - before: `  typical_example/1: "Example %s is an typical example of the kinds of cases the generalization covers."`
  - after: `  typical_example/1: "Example %s is a typical example of the kinds of cases the generalization covers."`
- **378** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: parallel_argument_refutation)
  - before: _(none)_
  - after: `  unacceptable_conclusion/1: "The conclusion of %s is plainly unacceptable."`
- **378** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: parallel_argument_refutation, partial_ground)
  - before: _(none)_
  - after: `  undercut/1: "%s does not support its conclusion."`
- **378** [insert after] · repair — owner decision · template for proposal D186 (change 6), in our own words; change 6, proposal D186: D015: alternative_cognitive gets an exception for an alternative not considered, the critic's to show (the book prints no questions for 13); reworded after the D047 review of change 6 (a), round 1 (2026-12-25), D186 #7: the alternative not considered is a further answer to the same question, which weakens the elimination, not any other possibility; worded more plainly under the owner's rule of 2026-12-25 (choices of wording and form are the developer's, decided from the literature, WAG's goals, tests and logic, and a rewording must read more plainly) (used by: alternative_cognitive)
  - before: _(none)_
  - after: `  unconsidered_alternative/2: "Besides %s and %s there is another answer to the same question that was not considered, so ruling out the first does not establish the second."`
- **380** [insert after] · repair — owner decision · template for proposal D186 (change 6), in our own words; change 6, proposal D186: D010: position_to_know gets an exception for a source who is sincere but not reliable on the claim, scoped to the claim's domain, beside dishonest(W): the book's question 1/CQ2 asks whether the source is honest and reliable (used by: position_to_know)
  - before: _(none)_
  - after: `  unreliable_in_domain/2: "%s is not a reliable source on %s, however sincere."`
- **381** [insert after] · repair — owner decision · template for the rule over any individual (D014), in our own words; both_properties/3 goes with its only use (used by: from_example, illustration)
  - before: _(none)_
  - after: `  usually_properties/2: "Usually, whatever has property %s also has property %s."`
- **381** [insert after] · addition — owner decision · template for proposal D188's schemes, in our own words, bound to the thing after the D047 review of change 6 (a), round 1 (2026-12-25): X6, settled by the developer under the owner's rule of 2026-12-25 (choices of wording and form are the developer's, decided from the literature, WAG's goals, tests and logic, and a rewording must read more plainly), and checked in the review's round 2: used_in_sense(G,D) named neither the thing nor the argument, so a challenge of one use of the term counted against every argument that used it in that sense; a word's sense is fixed occurrence by occurrence (an equivocation is a word meant one way in one occurrence and another way in another: Walton 1996, Fallacies Arising from Ambiguity, pp. 5-6), so used_in_sense(O,G,D) speaks of calling O a G (used by: definition_unfolding)
  - before: _(none)_
  - after: `  used_in_sense/3: "Where %s is said to be an instance of class %s, the class is meant as the definition %s defines it."`
- **385** · typo · misspelled predicate (used by: verbal_classification_vagueness)
  - before: `  vaguness_recejted/1: " Therefore, %s ought to be rejected as deficient."`
  - after: `  vagueness_rejected/1: " Therefore, %s ought to be rejected as deficient."`
- **387** [insert after] · repair — owner decision · template for proposal D186 (change 6), in our own words; change 6, proposal D186: the D047 review of change 6 (a), round 1 (2026-12-25), X5 (D186 #4), settled by the developer from the literature as X2 was, and checked in the review's round 2: illustration concluded valid_rule(Y), which names no rule, so that two illustrations of one individual by two rules concluded one statement; it concludes valid_rule(P1,P2), that the rule usually_properties(P1,P2) is valid, as 6.2's conclusion is about the rule, not the case (Walton, Reed and Macagno 2008, p. 315), so that two rules conclude two statements and two illustrations of one rule support one; the link to 6.2 is partial, its conclusion restated (links.json). valid_rule/1 is kept as an orphan (used by: illustration)
  - before: _(none)_
  - after: `  valid_rule/2: "The rule that whatever has property %s usually has property %s is valid."`
- **388** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, in our own words, reworded after the D047 review of change 6 (a), round 1 (2026-12-25), as choice 3 has it (RULES #3), settled by the developer under the owner's rule of 2026-12-25 (choices of wording and form are the developer's, decided from the literature, WAG's goals, tests and logic, and a rewording must read more plainly): any case, as 56's major premise is general over its case (Walton, Reed and Macagno 2008, p. 344: if the case of x is an exception, the rule can be waived in the case of x), choice (C1)'s decided wording (used by: exceptional)
  - before: _(none)_
  - after: `  waivable_for_exceptions/1: "%s can be waived for any case that is an exception to it."`
- **388** [insert after] · addition — owner decision · template for proposal D019-D020-D024-D026's schemes, in our own words (used by: bridge_from_exceptional_case)
  - before: _(none)_
  - after: `  waiver_takes_effect/2: "The waiver of %s for %s takes effect, since the rule's own terms except the case or the waiver has been granted."`
- **389** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: incentive_prediction)
  - before: _(none)_
  - after: `  wants/2: "%s wants %s."`
- **390** · template · language key without /arity is never used by Carneades (it looks up name/arity); every scheme uses waste_bad_thing with 2 argument(s) and the template has 2 %s (used by: waste)
  - before: `  waste_bad_thing: "If all %s 's previous attempts to realize %s are wasted, that would be a bad thing."`
  - after: `  waste_bad_thing/2: "If all %s 's previous attempts to realize %s are wasted, that would be a bad thing."`
- **390** [insert after] · addition — owner decision · template for whole_into_parts (10.2), in our own words (the category file's repeats the book) (used by: whole_into_parts)
  - before: _(none)_
  - after: `  whole_is/2: "The whole %s has %s."`
- **390** [insert after] · addition — owner decision · template for whole_into_parts (10.2), in our own words (the category file's repeats the book) (used by: whole_into_parts)
  - before: _(none)_
  - after: `  whole_of/4: "%s is made up of the parts %s, %s and %s."`
- **390** · repair — owner decision · D093: found in drafting step C4 and in the review of its first version: practical reasoning's formulas for the goal and the questions, the goal's possibility, and the templates of the changed schemes. Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093) The template, in our own words. (used by: waste)
  - before: `  waste_bad_thing/2: "If all %s 's previous attempts to realize %s are wasted, that would be a bad thing."
  whole_is/2: "The whole %s has %s."
  whole_of/4: "%s is made up of the parts %s, %s and %s."`
  - after: `  waste_bad_thing/2: "If all the previous efforts of %s to realize %s were wasted, that would be a bad thing."
  whole_is/2: "The whole %s has %s."
  whole_of/4: "%s is made up of the parts %s, %s and %s."`
- **390** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: pragmatic_evaluation_bad_modal, pragmatic_evaluation_good_modal)
  - before: _(none)_
  - after: `  weighs_in_judging/2: "In judging %s, the prospect of %s is likely or serious enough to count."`
- **392** [insert after] · addition — owner decision · template for the consequences' new formulas (D008, D065, D069, D072), in our own words (used by: bridge_from_possible_good, bridge_from_possible_harm, finding_out_first)
  - before: _(none)_
  - after: `  worth_finding_out_first/2: "It is worth finding out first whether action %s would bring about %s, and until then that possibility should not count in deciding on the action: it can be found out in time, reliably enough to settle the question, at a cost and risk worth bearing."`
- **393** [insert after] · addition — owner decision · template for the answer scheme's premises (D095), in our own words (used by: finding_out_first)
  - before: _(none)_
  - after: `  worth_its_costs/3: "The costs and risks of %s are worth bearing to know whether action %s brings about %s before that possibility counts in the decision."`
- **402** · repair — owner decision · the template nearly repeated the book's premise and had a stray comma; rewritten in our own words for the two-case form (D028, D029) (used by: practical_analogy_negative)
  - before: `  wrong_to_do/2: "The wrong thing to do in %s, was to carry out action %s."`
  - after: `  wrong_to_do/2: "In %s, %s was the wrong course."`
- **402** [insert after] · addition — owner decision · template for proposal D173's schemes, in our own words (used by: treat_alike)
  - before: _(none)_
  - after: `  wrongly_spared/2: "%s should not have been spared the criterion %s."`

### alternative_cognitive

- **64** · repair — owner decision · template reworded after the D047 review of change 6 (a), round 3 (VERIFY-REVIEW3.md), settled by the developer under the owner's rule of 2026-12-25 (choices of wording and form are the developer's, decided from the literature, WAG's goals, tests and logic, and a rewording must read more plainly): D186 #7: the book's premise (13.1) in its words, with the argument's taking A and B as the live answers, which tells an elimination from a mere list
  - before: `  can_be_case/2: "Either %s or %s can be the case."`
  - after: `  can_be_case/2: "Either %s or %s can be the case, and the argument takes these two as the live answers."`
- **788** · typo · source: 'rmd' (OCR for 'und')
  - before: `              Manfred Kienpointner, Alltagslogik, Struktur rmd Funktion von Argumentationmustern. `
  - after: `              Manfred Kienpointner, Alltagslogik, Struktur und Funktion von Argumentationmustern. `
- **796** [insert after] · repair — owner decision · change 6, proposal D186: D015: alternative_cognitive gets an exception for an alternative not considered, the critic's to show (the book prints no questions for 13)
  - before: _(none)_
  - after: `    exceptions:`
- **796** [insert after] · repair — owner decision · change 6, proposal D186: D015: alternative_cognitive gets an exception for an alternative not considered, the critic's to show (the book prints no questions for 13)
  - before: _(none)_
  - after: `      - unconsidered_alternative(A,B)`

### witness_testimony

- **188** · repair — owner decision · template reworded after the D047 review of change 6 (a), round 3 (VERIFY-REVIEW3.md), settled by the developer under the owner's rule of 2026-12-25 (choices of wording and form are the developer's, decided from the literature, WAG's goals, tests and logic, and a rewording must read more plainly): D186 #12: the limit its question gives the exception, a source other than the witness (Walton, Reed and Macagno 2008, p. 310)
  - before: `  inconsistent_with_known_facts/1: "%s is inconsistent with the known facts."`
  - after: `  inconsistent_with_known_facts/1: "%s is inconsistent with what is known in the case from sources other than the witness."`
- **190** · repair — owner decision · template reworded after the D047 review of change 6 (a), round 3 (VERIFY-REVIEW3.md), settled by the developer under the owner's rule of 2026-12-25 (choices of wording and form are the developer's, decided from the literature, WAG's goals, tests and logic, and a rewording must read more plainly): D186 #12: the limit its question gives the exception, witnesses who did not confer with the witness (Walton, Reed and Macagno 2008, p. 310)
  - before: `  inconsistent_with_other_witnesses/1: "%s is inconsistent with what other witnesses assert."`
  - after: `  inconsistent_with_other_witnesses/1: "%s is inconsistent with what witnesses who did not confer with the witness assert."`
- **2054** · repair — owner decision · change 6, proposal D186: D035: the testimony is a variable of its own, T: the witness gave T as testimony (testifies(W,T)), and in T the witness states S as true (account_contains(T,S); its template reworded after the D047 review of change 6 (a), round 1, D186 #2), which together state the book's statement premise, so asserts(W,S) goes from the scheme; the book's three consistency questions (3/CQ1-CQ3), about what the witness said, are about T (the developer's note F10, after Walton, Reed and Macagno 2008, p. 310, and Walton 2008, pp. 56-58); believes(W,S), biased(W) and implausible(S) are unchanged
  - before: `    variables: [W,D,S]`
  - after: `    variables: [W,D,S,T]`
- **2058** · repair — owner decision · change 6, proposal D186: D034: in_domain(S,D) in witness_testimony too, the order position_to_know and every other scheme use, so that one game question asks about both
  - before: `      - in_domain(D,S)`
  - after: `      - in_domain(S,D)`
- **2060** · repair — owner decision · change 6, proposal D186: D035: the testimony is a variable of its own, T: the witness gave T as testimony (testifies(W,T)), and in T the witness states S as true (account_contains(T,S); its template reworded after the D047 review of change 6 (a), round 1, D186 #2), which together state the book's statement premise, so asserts(W,S) goes from the scheme; the book's three consistency questions (3/CQ1-CQ3), about what the witness said, are about T (the developer's note F10, after Walton, Reed and Macagno 2008, p. 310, and Walton 2008, pp. 56-58); believes(W,S), biased(W) and implausible(S) are unchanged
  - before: `      - asserts(W,S)`
  - after: `      - testifies(W,T)`
- **2060** [insert after] · repair — owner decision · change 6, proposal D186: D035: the testimony is a variable of its own, T: the witness gave T as testimony (testifies(W,T)), and in T the witness states S as true (account_contains(T,S); its template reworded after the D047 review of change 6 (a), round 1, D186 #2), which together state the book's statement premise, so asserts(W,S) goes from the scheme; the book's three consistency questions (3/CQ1-CQ3), about what the witness said, are about T (the developer's note F10, after Walton, Reed and Macagno 2008, p. 310, and Walton 2008, pp. 56-58); believes(W,S), biased(W) and implausible(S) are unchanged
  - before: _(none)_
  - after: `      - account_contains(T,S)`
- **2062** · repair — owner decision · change 6, proposal D186: D035: the testimony is a variable of its own, T: the witness gave T as testimony (testifies(W,T)), and in T the witness states S as true (account_contains(T,S); its template reworded after the D047 review of change 6 (a), round 1, D186 #2), which together state the book's statement premise, so asserts(W,S) goes from the scheme; the book's three consistency questions (3/CQ1-CQ3), about what the witness said, are about T (the developer's note F10, after Walton, Reed and Macagno 2008, p. 310, and Walton 2008, pp. 56-58); believes(W,S), biased(W) and implausible(S) are unchanged
  - before: `      - internally_consistent(S)`
  - after: `      - internally_consistent(T)`
- **2064** · repair — owner decision · change 6, proposal D186: D035: the testimony is a variable of its own, T: the witness gave T as testimony (testifies(W,T)), and in T the witness states S as true (account_contains(T,S); its template reworded after the D047 review of change 6 (a), round 1, D186 #2), which together state the book's statement premise, so asserts(W,S) goes from the scheme; the book's three consistency questions (3/CQ1-CQ3), about what the witness said, are about T (the developer's note F10, after Walton, Reed and Macagno 2008, p. 310, and Walton 2008, pp. 56-58); believes(W,S), biased(W) and implausible(S) are unchanged
  - before: `      - inconsistent_with_known_facts(S)`
  - after: `      - inconsistent_with_known_facts(T)`
- **2065** · repair — owner decision · change 6, proposal D186: D035: the testimony is a variable of its own, T: the witness gave T as testimony (testifies(W,T)), and in T the witness states S as true (account_contains(T,S); its template reworded after the D047 review of change 6 (a), round 1, D186 #2), which together state the book's statement premise, so asserts(W,S) goes from the scheme; the book's three consistency questions (3/CQ1-CQ3), about what the witness said, are about T (the developer's note F10, after Walton, Reed and Macagno 2008, p. 310, and Walton 2008, pp. 56-58); believes(W,S), biased(W) and implausible(S) are unchanged
  - before: `      - inconsistent_with_other_witnesses(S)`
  - after: `      - inconsistent_with_other_witnesses(T)`

### popular_opinion

- **410** · typo · source: 'lnformal' (OCR l for I)
  - before: `              Douglas Walton, lnformal Logic. New York: Cambridge University Press, 1989, p. 89.`
  - after: `              Douglas Walton, Informal Logic. New York: Cambridge University Press, 1989, p. 89.`
- **416** · repair — owner decision · change 6, proposal D186: D012, D013: one general-acceptance premise stays, generally_accepted(A), named so that it reads as accepted, not as true; it is a premise, as the compendium prints it (4), not an assumption. The duplicate premise generally_true(A) and the assumption go; generally_true/1 is kept as an orphan
  - before: `      - generally_true(A)`
  - after: `      - generally_accepted(A)`
- **418** · syntax · misspelled key: yaml.v2 silently ignores 'assumption:', so generally_accepted(A) was dropped
  - before: `    assumption:`
  - after: `    assumptions:`
- **418** [delete] · repair — owner decision · change 6, proposal D186: D012, D013: one general-acceptance premise stays, generally_accepted(A), named so that it reads as accepted, not as true; it is a premise, as the compendium prints it (4), not an assumption. The duplicate premise generally_true(A) and the assumption go; generally_true/1 is kept as an orphan
  - before: `    assumptions:`
  - after: _(none)_
- **419** [delete] · repair — owner decision · change 6, proposal D186: D012, D013: one general-acceptance premise stays, generally_accepted(A), named so that it reads as accepted, not as true; it is a premise, as the compendium prints it (4), not an assumption. The duplicate premise generally_true(A) and the assumption go; generally_true/1 is kept as an orphan
  - before: `      - generally_accepted(A)`
  - after: _(none)_

### pop_scheme

- **431** · syntax · predicate 'true' renamed is_true (see line 372); the statement is unchanged
  - before: `      - true(A)`
  - after: `      - is_true(A)`

### moral_justification_ad_populum_excuse

- **495** [insert after] · repair — owner decision · D081, decided under the owner's standing rule of 2026-11-22 on ChatGPT's stage review, with the book's page images checked independently (proposal D081-D084): Walton, Reed and Macagno (2008), printed p. 312, entry 4.6: empty conclusions: Carneades built no argument; the 'Therefore, ...' formula listed as the first premise is the conclusion (as in the category file B/4)
  - before: _(none)_
  - after: `      - morally_acceptable_action(X,A)`
- **497** [delete] · repair — owner decision · D081, decided under the owner's standing rule of 2026-11-22 on ChatGPT's stage review, with the book's page images checked independently (proposal D081-D084): Walton, Reed and Macagno (2008), printed p. 312, entry 4.6: moved to conclusions (line 495); it was the scheme's conclusion listed as a premise
  - before: `      -  morally_acceptable_action(X,A)`
  - after: _(none)_

### appeal_to_vanity_ad_populum

- **525** · repair — owner decision · D063: a recommendation to the one addressed concludes should_be_performed(A) or its negation, the claim the consequence and practical-reasoning schemes conclude, so that it meets them. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: `      - carry_out_action(X)`
  - after: `      - should_be_performed(X)`

### popular_practise → popular_practice

- **569** · typo · misspelled predicate and scheme id ('practise' for the noun 'practice')
  - before: `  - id: popular_practise`
  - after: `  - id: popular_practice`
- **571** · typo · title: 'Practise' (the noun is 'practice')
  - before: `      title: Argument From Popular Practise`
  - after: `      title: Argument From Popular Practice`
- **579** · typo · misspelled predicate and scheme id ('practise' for the noun 'practice')
  - before: `      - popular_practise(A)`
  - after: `      - popular_practice(A)`

### from_example

- **588** · repair — owner decision · D014: from_example cites the book's entry 6.1 (p. 314) and the reference it prints for it, where it cited the reference the book prints for 6.2-6.4 (proposal D014-D054)
  - before: `              Ch. Perelman and L. Olbrechts-Tyteca, The New Rhetoric: A Treatise on Argumentation.`
  - after: `              Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes.
              Cambridge University Press, p. 314 (scheme 6.1), citing Douglas Walton, A Pragmatic Theory of`
- **589** · repair — owner decision · D014: from_example cites the book's entry 6.1 (p. 314) and the reference it prints for it, where it cited the reference the book prints for 6.2-6.4 (proposal D014-D054)
  - before: `              Notre Dame, Ind.: University of Notre Dame Press, 1969, pp. 357-368.`
  - after: `              Fallacy. Tuscaloosa and London: University of Alabama Press, 1995, p. 135.`
- **592** · repair — owner decision · D014: from_example reasons from a particular case to a rule, as the book's entry 6.1 (p. 314) and its cited source (Walton 1995, p. 135) print it: the case has_properties(A,P1,P2) is the premise and the rule usually_properties(P1,P2), without the individual, the conclusion, where walton.yml had them the other way round. Decided under the owner's standing rule of 2026-11-22 (proposal D014-D054)
  - before: `      - has_properties(A,P1,P2)`
  - after: `      - usually_properties(P1,P2)`
- **594** · repair — owner decision · D014: from_example reasons from a particular case to a rule, as the book's entry 6.1 (p. 314) and its cited source (Walton 1995, p. 135) print it: the case has_properties(A,P1,P2) is the premise and the rule usually_properties(P1,P2), without the individual, the conclusion, where walton.yml had them the other way round. Decided under the owner's standing rule of 2026-11-22 (proposal D014-D054)
  - before: `      - both_properties(A,P1,P2)`
  - after: `      - has_properties(A,P1,P2)`

### illustration

- **606** · repair — owner decision · change 6, proposal D186: X2, settled by the developer from the literature (D166's practice, 2026-12-24): illustration's rule is usually_properties(P1,P2), the generalization over any individual that 6.2's first premise states and from_example concludes since D014 (Walton, Reed and Macagno 2008, pp. 314-315; Walton 1995, pp. 134-135); X, in no other formula, goes. usually_properties/3 is kept as an orphan
  - before: `    variables: [X,Y,P1,P2]`
  - after: `    variables: [Y,P1,P2]`
- **608** · repair — owner decision · change 6, proposal D186: the D047 review of change 6 (a), round 1 (2026-12-25), X5 (D186 #4), settled by the developer from the literature as X2 was, and checked in the review's round 2: illustration concluded valid_rule(Y), which names no rule, so that two illustrations of one individual by two rules concluded one statement; it concludes valid_rule(P1,P2), that the rule usually_properties(P1,P2) is valid, as 6.2's conclusion is about the rule, not the case (Walton, Reed and Macagno 2008, p. 315), so that two rules conclude two statements and two illustrations of one rule support one; the link to 6.2 is partial, its conclusion restated (links.json). valid_rule/1 is kept as an orphan
  - before: `      - valid_rule(Y)`
  - after: `      - valid_rule(P1,P2)`
- **610** · repair — owner decision · change 6, proposal D186: X2, settled by the developer from the literature (D166's practice, 2026-12-24): illustration's rule is usually_properties(P1,P2), the generalization over any individual that 6.2's first premise states and from_example concludes since D014 (Walton, Reed and Macagno 2008, pp. 314-315; Walton 1995, pp. 134-135); X, in no other formula, goes. usually_properties/3 is kept as an orphan
  - before: `      - usually_properties(X,P1,P2)`
  - after: `      - usually_properties(P1,P2)`

### from_model

- **624** · syntax · D154: a space before '(': Carneades' term parser accepts it, but WAG's readers do not (validate.py's parse and Go's predicateCall, internal/annotate): they read the formula as one atom, which an annotator who copies the template as written names, an atom no lexicon has (the reviews' P3). Decided by the owner on 2026-12-06 (proposal D042-D154)
  - before: `      - carry_out_act (A,X)`
  - after: `      - carry_out_act(A,X)`

### practical_analogy_positive

- **645** · typo · source: 'lnformal' (OCR l for I)
  - before: `              Douglas Walton, lnformal Logic New York: Cambridge University Press, 1989. p.257.`
  - after: `              Douglas Walton, Informal Logic New York: Cambridge University Press, 1989. p.257.`
- **646** · repair — owner decision · D028, D029: the book's practical analogies use one action letter made relative to each situation; now an action in each situation (X1, X2) joined by corresponds(X1,X2), and the conclusion that the target action should (not) be performed, so that the two rebut each other and meet the practical schemes (carry_out_right and carry_out_wrong met nothing). The book prints no questions for them; they get a difference exception, sided: against the action in the positive, in its favour in the negative. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: `    variables: [A1,A2,X]`
  - after: `    variables: [A1,A2,X1,X2]`
- **648** · repair — owner decision · D028, D029: the book's practical analogies use one action letter made relative to each situation; now an action in each situation (X1, X2) joined by corresponds(X1,X2), and the conclusion that the target action should (not) be performed, so that the two rebut each other and meet the practical schemes (carry_out_right and carry_out_wrong met nothing). The book prints no questions for them; they get a difference exception, sided: against the action in the positive, in its favour in the negative. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: `      - carry_out_right(A2,X)`
  - after: `      - should_be_performed(X2)`
- **650** · repair — owner decision · D028, D029: the book's practical analogies use one action letter made relative to each situation; now an action in each situation (X1, X2) joined by corresponds(X1,X2), and the conclusion that the target action should (not) be performed, so that the two rebut each other and meet the practical schemes (carry_out_right and carry_out_wrong met nothing). The book prints no questions for them; they get a difference exception, sided: against the action in the positive, in its favour in the negative. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: `      - right_to_do(A1,X)`
  - after: `      - right_to_do(A1,X1)`
- **651** [insert after] · repair — owner decision · D028, D029: the book's practical analogies use one action letter made relative to each situation; now an action in each situation (X1, X2) joined by corresponds(X1,X2), and the conclusion that the target action should (not) be performed, so that the two rebut each other and meet the practical schemes (carry_out_right and carry_out_wrong met nothing). The book prints no questions for them; they get a difference exception, sided: against the action in the positive, in its favour in the negative. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: _(none)_
  - after: `      - corresponds(X1,X2)`
- **651** [insert after] · repair — owner decision · D028, D029: the book's practical analogies use one action letter made relative to each situation; now an action in each situation (X1, X2) joined by corresponds(X1,X2), and the conclusion that the target action should (not) be performed, so that the two rebut each other and meet the practical schemes (carry_out_right and carry_out_wrong met nothing). The book prints no questions for them; they get a difference exception, sided: against the action in the positive, in its favour in the negative. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: _(none)_
  - after: `    exceptions:`
- **651** [insert after] · repair — owner decision · D028, D029: the book's practical analogies use one action letter made relative to each situation; now an action in each situation (X1, X2) joined by corresponds(X1,X2), and the conclusion that the target action should (not) be performed, so that the two rebut each other and meet the practical schemes (carry_out_right and carry_out_wrong met nothing). The book prints no questions for them; they get a difference exception, sided: against the action in the positive, in its favour in the negative. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: _(none)_
  - after: `      - difference_against(A1,A2,X2)`

### practical_analogy_negative

- **657** · typo · source: 'lnformal' (OCR l for I)
  - before: `              Douglas Walton, lnformal Logic New York: Cambridge University Press, 1989. p.257.`
  - after: `              Douglas Walton, Informal Logic New York: Cambridge University Press, 1989. p.257.`
- **658** · repair — owner decision · D028, D029: the book's practical analogies use one action letter made relative to each situation; now an action in each situation (X1, X2) joined by corresponds(X1,X2), and the conclusion that the target action should (not) be performed, so that the two rebut each other and meet the practical schemes (carry_out_right and carry_out_wrong met nothing). The book prints no questions for them; they get a difference exception, sided: against the action in the positive, in its favour in the negative. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: `    variables: [A1,A2,X]`
  - after: `    variables: [A1,A2,X1,X2]`
- **660** · repair — owner decision · D028, D029: the book's practical analogies use one action letter made relative to each situation; now an action in each situation (X1, X2) joined by corresponds(X1,X2), and the conclusion that the target action should (not) be performed, so that the two rebut each other and meet the practical schemes (carry_out_right and carry_out_wrong met nothing). The book prints no questions for them; they get a difference exception, sided: against the action in the positive, in its favour in the negative. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: `      - carry_out_wrong(A2,X)`
  - after: `      - ¬should_be_performed(X2)`
- **662** · repair — owner decision · D028, D029: the book's practical analogies use one action letter made relative to each situation; now an action in each situation (X1, X2) joined by corresponds(X1,X2), and the conclusion that the target action should (not) be performed, so that the two rebut each other and meet the practical schemes (carry_out_right and carry_out_wrong met nothing). The book prints no questions for them; they get a difference exception, sided: against the action in the positive, in its favour in the negative. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: `      - wrong_to_do(A1,X)`
  - after: `      - wrong_to_do(A1,X1)`
- **663** [insert after] · repair — owner decision · D028, D029: the book's practical analogies use one action letter made relative to each situation; now an action in each situation (X1, X2) joined by corresponds(X1,X2), and the conclusion that the target action should (not) be performed, so that the two rebut each other and meet the practical schemes (carry_out_right and carry_out_wrong met nothing). The book prints no questions for them; they get a difference exception, sided: against the action in the positive, in its favour in the negative. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: _(none)_
  - after: `      - corresponds(X1,X2)`
- **663** [insert after] · repair — owner decision · D028, D029: the book's practical analogies use one action letter made relative to each situation; now an action in each situation (X1, X2) joined by corresponds(X1,X2), and the conclusion that the target action should (not) be performed, so that the two rebut each other and meet the practical schemes (carry_out_right and carry_out_wrong met nothing). The book prints no questions for them; they get a difference exception, sided: against the action in the positive, in its favour in the negative. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: _(none)_
  - after: `    exceptions:`
- **663** [insert after] · repair — owner decision · D028, D029: the book's practical analogies use one action letter made relative to each situation; now an action in each situation (X1, X2) joined by corresponds(X1,X2), and the conclusion that the target action should (not) be performed, so that the two rebut each other and meet the practical schemes (carry_out_right and carry_out_wrong met nothing). The book prints no questions for them; they get a difference exception, sided: against the action in the positive, in its favour in the negative. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: _(none)_
  - after: `      - difference_for(A1,A2,X2)`

### composition_generic

- **669** · typo · source: 'Iogic' (OCR I for l)
  - before: `              Douglas Walton, Informal Iogic, New York: Cambridge University Press, 1989, p.130.`
  - after: `              Douglas Walton, Informal Logic, New York: Cambridge University Press, 1989, p.130.`
- **674** · typo · misspelled predicate
  - before: `      - all_parts_propert(A,P)`
  - after: `      - all_parts_property(A,P)`

### part_in_whole

- **684** · variable · A is used in 3 formulas but undeclared (non-ground statements); P is declared but used nowhere (validator: 'declared but not used'); the category file A_reasoning/2 declares [Y,X,A]
  - before: `    variables: [Y,X,P]`
  - after: `    variables: [Y,X,A]`
- **686** · typo · misspelled predicate
  - before: `      - part_propert(Y,A)`
  - after: `      - part_property(Y,A)`
- **691** · syntax · no space after '-': YAML reads the exceptions value as a string, not a list
  - before: `      -smaller_part_property(Y,A,X)`
  - after: `      - smaller_part_property(Y,A,X)`

### division_generic

- **700** · repair — owner decision · D042: division runs from the whole to its parts, as the book's entry 10.1 (p. 317) and its cited source, Woods and Walton's Argument: The Logic of the Fallacies (1982, pp. 206-208), give it: the premise has_property(A,P), that the whole has the property, and the conclusion all_parts_property(A,P), that all its parts have it, composition's two statements the other way round (p. 208), where walton.yml had composition_generic's formulas. Decided under the owner's standing rule of 2026-11-22; applied by D154 (proposal D042-D154)
  - before: `      - has_property(A,P)`
  - after: `      - all_parts_property(A,P)`
- **702** · typo · misspelled predicate
  - before: `      - all_parts_propert(A,P)`
  - after: `      - all_parts_property(A,P)`
- **702** · repair — owner decision · D042: division runs from the whole to its parts, as the book's entry 10.1 (p. 317) and its cited source, Woods and Walton's Argument: The Logic of the Fallacies (1982, pp. 206-208), give it: the premise has_property(A,P), that the whole has the property, and the conclusion all_parts_property(A,P), that all its parts have it, composition's two statements the other way round (p. 208), where walton.yml had composition_generic's formulas. Decided under the owner's standing rule of 2026-11-22; applied by D154 (proposal D042-D154)
  - before: `      - all_parts_property(A,P)`
  - after: `      - has_property(A,P)`
- **704** · repair — owner decision · D042: division's own assumption, that the property passes from the whole to each of its parts (its divisional heredity; Woods and Walton 1982, p. 207), which the book's 10.1 CQ1 asks about, where it had composition's all_parts_has(A,P), which restates composition's premise. Decided under the owner's standing rule of 2026-11-22; applied by D154 (proposal D042-D154)
  - before: `     - all_parts_has(A,P)`
  - after: `     - divisionally_hereditary(A,P)`

### whole_into_parts

- **705** [insert after] · addition — owner decision · compendium 10.2, Division of the Whole into its Parts, formalized only in the category file A_reasoning/2_inductive-reasoning.yml; brought in by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `  - id: whole_into_parts`
- **705** [insert after] · addition — owner decision · compendium 10.2, Division of the Whole into its Parts, formalized only in the category file A_reasoning/2_inductive-reasoning.yml; brought in by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `    meta:`
- **705** [insert after] · addition — owner decision · compendium 10.2, Division of the Whole into its Parts, formalized only in the category file A_reasoning/2_inductive-reasoning.yml; brought in by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `      title: Argument From Division - Division of the Whole into its Parts`
- **705** [insert after] · addition — owner decision · compendium 10.2, Division of the Whole into its Parts, formalized only in the category file A_reasoning/2_inductive-reasoning.yml; brought in by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `      source: >`
- **705** [insert after] · addition — owner decision · compendium 10.2, Division of the Whole into its Parts, formalized only in the category file A_reasoning/2_inductive-reasoning.yml; brought in by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `              Ch. Perelman and L. Olbrechts-Tyteca, The New Rhetoric: A Treatise on Argumentation.`
- **705** [insert after] · addition — owner decision · compendium 10.2, Division of the Whole into its Parts, formalized only in the category file A_reasoning/2_inductive-reasoning.yml; brought in by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `              Notre Dame, Ind.: University of Notre Dame Press, 1969, pp. 231-233,234-241.`
- **705** [insert after] · addition — owner decision · compendium 10.2, Division of the Whole into its Parts, formalized only in the category file A_reasoning/2_inductive-reasoning.yml; brought in by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `    variables: [X,X1,X2,X3,A]`
- **705** [insert after] · addition — owner decision · compendium 10.2, Division of the Whole into its Parts, formalized only in the category file A_reasoning/2_inductive-reasoning.yml; brought in by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `    conclusions:`
- **705** [insert after] · addition — owner decision · compendium 10.2, Division of the Whole into its Parts, formalized only in the category file A_reasoning/2_inductive-reasoning.yml; brought in by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `      - whole_is(X,A)`
- **705** [insert after] · addition — owner decision · compendium 10.2, Division of the Whole into its Parts, formalized only in the category file A_reasoning/2_inductive-reasoning.yml; brought in by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `    premises:`
- **705** [insert after] · addition — owner decision · compendium 10.2, Division of the Whole into its Parts, formalized only in the category file A_reasoning/2_inductive-reasoning.yml; brought in by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `      - whole_of(X,X1,X2,X3)`
- **705** [insert after] · addition — owner decision · compendium 10.2, Division of the Whole into its Parts, formalized only in the category file A_reasoning/2_inductive-reasoning.yml; brought in by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `      - part_whole(X,A,X1,X2,X3)`
- **705** [insert after] · addition — owner decision · compendium 10.2, Division of the Whole into its Parts, formalized only in the category file A_reasoning/2_inductive-reasoning.yml; brought in by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `      - part_is(X1,A)`
- **705** [insert after] · addition — owner decision · compendium 10.2, Division of the Whole into its Parts, formalized only in the category file A_reasoning/2_inductive-reasoning.yml; brought in by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `     `

### opposition-descriptive_1

- **712** · variable · primed variable P' does not parse (' starts a quoted atom); renamed P2 within the scheme
  - before: `    variables: [P,P',A]`
  - after: `    variables: [P,P2,A]`
- **714** · variable · primed variable P' does not parse (' starts a quoted atom); renamed P2 within the scheme
  - before: `      - cannot_present_sametime(A,P')`
  - after: `      - cannot_present_sametime(A,P2)`
- **716** · variable · primed variable P' does not parse (' starts a quoted atom); renamed P2 within the scheme
  - before: `      - presents_predicate(A,P,P')`
  - after: `      - presents_predicate(A,P,P2)`

### opposition-descriptive_2

- **725** · variable · primed variable P' does not parse (' starts a quoted atom); renamed P2 within the scheme
  - before: `    variables: [P,P',A]`
  - after: `    variables: [P,P2,A]`
- **727** · variable · primed variable P' does not parse (' starts a quoted atom); renamed P2 within the scheme
  - before: `      - must_present_sametime(A,P')`
  - after: `      - must_present_sametime(A,P2)`
- **729** · variable · primed variable P' does not parse (' starts a quoted atom); renamed P2 within the scheme
  - before: `      - not_presents_predicate(A,P,P')`
  - after: `      - not_presents_predicate(A,P,P2)`

### opposition-descriptive_3

- **732** · syntax · no space after 'id:': YAML reads a plain string and the next line fails (the file's load error 'line 733: mapping values are not allowed')
  - before: `  - id:opposition-descriptive_3`
  - after: `  - id: opposition-descriptive_3`
- **734** · typo · title of opposition-descriptive_3 repeated 'Scheme 2' (same as opposition-descriptive_2)
  - before: `      title: Argument From Opposition - Descriptive Scheme 2`
  - after: `      title: Argument From Opposition - Descriptive Scheme 3`
- **738** · variable · primed variable P' does not parse (' starts a quoted atom); renamed P2 within the scheme
  - before: `    variables: [P,P',A]`
  - after: `    variables: [P,P2,A]`
- **740** · variable · primed variable P' does not parse (' starts a quoted atom); renamed P2 within the scheme
  - before: `      - must_present_sametime(A,P')`
  - after: `      - must_present_sametime(A,P2)`
- **742** · variable · primed variable P' does not parse (' starts a quoted atom); renamed P2 within the scheme
  - before: `      - must_present_complementary_contrary(A,P,P')`
  - after: `      - must_present_complementary_contrary(A,P,P2)`

### opposition-normative

- **751** · variable · primed variable X' does not parse (' starts a quoted atom); renamed X2 within the scheme
  - before: `    variables: [A,X,X']`
  - after: `    variables: [A,X,X2]`
- **753** · variable · primed variable X' does not parse (' starts a quoted atom); renamed X2 within the scheme
  - before: `      - cannot_recieve_evaluation(A,X')`
  - after: `      - cannot_recieve_evaluation(A,X2)`
- **753** · typo · misspelled predicate
  - before: `      - cannot_recieve_evaluation(A,X2)`
  - after: `      - cannot_receive_evaluation(A,X2)`
- **755** · variable · primed variable X' does not parse (' starts a quoted atom); renamed X2 within the scheme
  - before: `      - cannot_present_sametime(A,X,X')`
  - after: `      - cannot_present_sametime(A,X,X2)`
- **755** · repair — owner decision · change 6, proposal D186: X1, settled by the developer from the literature (D166's practice, 2026-12-24): opposition-normative's major premise is the conditional of 11.2, cannot_opposite_evaluation(A,X,X2), the upstream's unused predicate (its template reworded), where it borrowed the descriptive conclusion's cannot_present_sametime with three places (Walton, Reed and Macagno 2008, pp. 317-318); opposition-descriptive_1 keeps its two places. WAG's cannot_present_sametime/3, added at the cleaning for the misnamed formula, goes
  - before: `      - cannot_present_sametime(A,X,X2)`
  - after: `      - cannot_opposite_evaluation(A,X,X2)`
- **756** · variable · primed variable X' does not parse (' starts a quoted atom); renamed X2 within the scheme
  - before: `      - recieves_evaluation(A,X')`
  - after: `      - recieves_evaluation(A,X2)`
- **756** · typo · misspelled predicate
  - before: `      - recieves_evaluation(A,X2)`
  - after: `      - receives_evaluation(A,X2)`
- **756** · repair — owner decision · change 6, proposal D186: X1b, settled with X1: opposition-normative's minor premise is receives_evaluation(A,X), the antecedent of its major premise, which corrects the book's misprint (W' for W) that the upstream file copied; as written the scheme argued that A receives X2, so it cannot receive X2
  - before: `      - receives_evaluation(A,X2)`
  - after: `      - receives_evaluation(A,X)`

### rhetorical_oppositions_normative

- **764** · variable · primed variable X' does not parse (' starts a quoted atom); renamed X2 within the scheme
  - before: `    variables: [X,X',A,A']`
  - after: `    variables: [X,X2,A,A']`
- **764** · variable · primed variable A' does not parse (' starts a quoted atom); renamed A2 within the scheme
  - before: `    variables: [X,X2,A,A']`
  - after: `    variables: [X,X2,A,A2]`
- **766** · variable · primed variable X' does not parse (' starts a quoted atom); renamed X2 within the scheme
  - before: `      - contrary_treatment_required(X',A')`
  - after: `      - contrary_treatment_required(X2,A')`
- **766** · variable · primed variable A' does not parse (' starts a quoted atom); renamed A2 within the scheme
  - before: `      - contrary_treatment_required(X2,A')`
  - after: `      - contrary_treatment_required(X2,A2)`
- **768** · variable · primed variable A' does not parse (' starts a quoted atom); renamed A2 within the scheme
  - before: `      - if_treatment_required(X,A,A',X)`
  - after: `      - if_treatment_required(X,A,A2,X)`
- **768** · repair — owner decision · D081, decided under the owner's standing rule of 2026-11-22 on ChatGPT's stage review, with the book's page images checked independently (proposal D081-D084): Walton, Reed and Macagno (2008), printed p. 318, entry 12.1: the 4th argument repeats X where the template says 'the contrary treatment %s', i.e. X2; otherwise X2 occurs only in the conclusion (validator error). Preserve WAG's treatment-first variable roles.
  - before: `      - if_treatment_required(X,A,A2,X)`
  - after: `      - if_treatment_required(X,A,A2,X2)`

### rhetorical_oppositions_descriptive

- **777** · variable · primed variable R' does not parse (' starts a quoted atom); renamed R2 within the scheme
  - before: `    variables: [A,B,R,R']`
  - after: `    variables: [A,B,R,R2]`
- **779** · variable · primed variable R' does not parse (' starts a quoted atom); renamed R2 within the scheme
  - before: `      - converse_relation(B,R',A)`
  - after: `      - converse_relation(B,R2,A)`
- **781** · variable · primed variable R' does not parse (' starts a quoted atom); renamed R2 within the scheme
  - before: `      - relation_converse_relation(A,R,B,R')`
  - after: `      - relation_converse_relation(A,R,B,R2)`

### alternative_normative

- **802** · typo · source: 'rmd' (OCR for 'und')
  - before: `              Manfred Kienpointner, Alltagslogik, Struktur rmd Funktion von Argumentationmustern. `
  - after: `              Manfred Kienpointner, Alltagslogik, Struktur und Funktion von Argumentationmustern. `
- **806** · repair — owner decision · change 6, proposal D186: D017, D016: exclusiveness is stated in the premise, exclusive_requirement_alternatives(A,B), as the book's either-or premise reads and the schemes library has it, the proponent's to show; the conclusion is the negation of is_required(B), which meets only is_required(B): not required is not should not be done (D016). can_be_required/2 and not_required/1 are kept as orphans
  - before: `      - not_required(B)`
  - after: `      - ¬is_required(B)`
- **808** · repair — owner decision · change 6, proposal D186: D017, D016: exclusiveness is stated in the premise, exclusive_requirement_alternatives(A,B), as the book's either-or premise reads and the schemes library has it, the proponent's to show; the conclusion is the negation of is_required(B), which meets only is_required(B): not required is not should not be done (D016). can_be_required/2 and not_required/1 are kept as orphans
  - before: `      - can_be_required(A,B)`
  - after: `      - exclusive_requirement_alternatives(A,B)`

### verbal_classification_vagueness

- **813** · typo · title of definition_to_verbal_classification (the compendium's 15) on the scheme of 16, the argument from vagueness of a verbal classification, as its source (Walton 1996, pp. 102-103) and its sibling verbal_classification_arbitrariness (17, 'Argument From Arbitrariness of a Verbal Classification') name it; corrected by D154's change (change 4), between wave 1 and wave 2, since a title reaches the annotator's system prompt and every menu of schemes (the workspace's CATALOGUE-ERRATA.md, sections 10 and 11)
  - before: `      title: Argument From Definition to Verbal Classification `
  - after: `      title: Argument From Vagueness of a Verbal Classification`
- **815** · typo · source: 'Schmes'
  - before: `                Douglas Walton, Argumentation Schmes for Presumptive Reasoning. `
  - after: `                Douglas Walton, Argumentation Schemes for Presumptive Reasoning. `
- **817** · variable · F is used in all 4 property formulas but undeclared (non-ground statements); P is declared but used nowhere (validator: 'declared but not used'); P is the misnamed F
  - before: `    variables: [A,P]`
  - after: `    variables: [A,F]`
- **819** · typo · misspelled predicate
  - before: `      -  vaguness_recejted(A)`
  - after: `      -  vagueness_rejected(A)`
- **822** · typo · misspelled predicate
  - before: `      - property_precion_needed(F)`
  - after: `      - property_precision_needed(F)`
- **825** · typo · misspelled predicate
  - before: `      - certainity_no_need(A,F)`
  - after: `      - certainty_no_need(A,F)`

### verbal_classification_arbitrariness

- **831** · typo · source: 'Schmes'
  - before: `               Douglas Walton, Argumentation Schmes for Presumptive Reasoning. `
  - after: `               Douglas Walton, Argumentation Schemes for Presumptive Reasoning. `
- **838** · syntax · unbalanced '((': the term does not parse and InstantiateScheme silently dropped this premise
  - before: `      - needed_nonarbitrary((A,F)`
  - after: `      - needed_nonarbitrary(A,F)`

### positive_value

- **869** · syntax · unquoted title containing ': ' is a YAML error (trailing space dropped)
  - before: `      title: Argument From Values - Variant 1: Positive Value `
  - after: `      title: "Argument From Values - Variant 1: Positive Value"`
- **872** · typo · source: a soft hyphen (U+00AD) in place of the page range's dash
  - before: `               Journal of Logic and Computation 13 (2003), pp.429­448. `
  - after: `               Journal of Logic and Computation 13 (2003), pp. 429-448. `
- **874** · typo · source: 'lnformal' (OCR l for I)
  - before: `               between Parties without a Consensus about Values." lnformal Logic 22 (2003a), pp. 231 -245. `
  - after: `               between Parties without a Consensus about Values." Informal Logic 22 (2003a), pp. 231 -245. `

### negative_value

- **884** · syntax · unquoted title containing ': ' is a YAML error
  - before: `      title: Argument From Values - Variant 2: Negative Value`
  - after: `      title: "Argument From Values - Variant 2: Negative Value"`
- **887** · typo · source: a soft hyphen (U+00AD) in place of the page range's dash
  - before: `               Journal of Logic and Computation 13 (2003), pp.429­448. `
  - after: `               Journal of Logic and Computation 13 (2003), pp. 429-448. `
- **889** · typo · source: 'lnformal' (OCR l for I)
  - before: `               between Parties without a Consensus about Values." lnformal Logic 22 (2003a), pp. 231 -245. `
  - after: `               between Parties without a Consensus about Values." Informal Logic 22 (2003a), pp. 231 -245. `
- **892** · repair — owner decision · the conclusion was copied from positive_value and says the opposite of the book's 19.2 (the negative value is a reason to retract commitment to the goal)
  - before: `      - reason_retaining_goal(V,G)`
  - after: `      - reason_retracting_goal(V,G)`

### sacrifice

- **901** · typo · source: 'Trtalise' (OCR)
  - before: `               Ch. Perelman and L. Olbrechts-Tyteca, The New Rhetoric: A Trtalise on Argumentation. `
  - after: `               Ch. Perelman and L. Olbrechts-Tyteca, The New Rhetoric: A Treatise on Argumentation. `
- **908** · repair — owner decision · D081, decided under the owner's standing rule of 2026-11-22 on ChatGPT's stage review, with the book's page images checked independently (proposal D081-D084): Walton, Reed and Macagno (2008), printed p. 322, entry 20: undeclared X made the premise non-ground, and the value V occurred only in the conclusion; the template's third argument is 'the value %s', i.e. V
  - before: `      - great_sacrifice(S,A,X)`
  - after: `      - great_sacrifice(S,A,V)`

### group_2

- **933** · repair — owner decision · D084: is/2 is reserved for GoCHR assignment; use is_a/2 for the ordinary two-place predicate, preserving its argument order and English wording. No coextensivity premise or other source reinterpretation is added.
  - before: `      - is(M,Q)`
  - after: `      - is_a(M,Q)`

### practical_inference

- **949** · repair — owner decision · D063: practical inference concluded carry_out_action(A), which no practical scheme meets; now should_be_performed(A); D091: it takes practical reasoning's goal premise, possibility and exceptions, and keeps its own objection that the action works against its goal, scoped to the agent. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `    variables: [A,G]`
  - after: `    variables: [A,G,P]`
- **951** · repair — owner decision · D063: practical inference concluded carry_out_action(A), which no practical scheme meets; now should_be_performed(A); D091: it takes practical reasoning's goal premise, possibility and exceptions, and keeps its own objection that the action works against its goal, scoped to the agent. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - carry_out_action(A)`
  - after: `      - should_be_performed(A)`
- **953** · repair — owner decision · D063: practical inference concluded carry_out_action(A), which no practical scheme meets; now should_be_performed(A); D091: it takes practical reasoning's goal premise, possibility and exceptions, and keeps its own objection that the action works against its goal, scoped to the agent. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - have_goal(G)`
  - after: `      - goal_of_agent(P,G)`
- **956** · repair — owner decision · D063: practical inference concluded carry_out_action(A), which no practical scheme meets; now should_be_performed(A); D091: it takes practical reasoning's goal premise, possibility and exceptions, and keeps its own objection that the action works against its goal, scoped to the agent. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - other_goals_conflict(G)`
  - after: `      - incompatible_goal(P,G)`
- **957** · repair — owner decision · D063: practical inference concluded carry_out_action(A), which no practical scheme meets; now should_be_performed(A); D091: it takes practical reasoning's goal premise, possibility and exceptions, and keeps its own objection that the action works against its goal, scoped to the agent. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - more_efficient_alternative_actions(A,G)`
  - after: `      - realize_more_effectively(P,G,A)`
- **958** · repair — owner decision · D063: practical inference concluded carry_out_action(A), which no practical scheme meets; now should_be_performed(A); D091: it takes practical reasoning's goal premise, possibility and exceptions, and keeps its own objection that the action works against its goal, scoped to the agent. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - incompatible_consequences(A,G)`
  - after: `      - bad_outweighs(A,G)`
- **958** [insert after] · repair — owner decision · D063: practical inference concluded carry_out_action(A), which no practical scheme meets; now should_be_performed(A); D091: it takes practical reasoning's goal premise, possibility and exceptions, and keeps its own objection that the action works against its goal, scoped to the agent. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - incompatible_consequences(P,A,G)`
- **960** · repair — owner decision · D063: practical inference concluded carry_out_action(A), which no practical scheme meets; now should_be_performed(A); D091: it takes practical reasoning's goal premise, possibility and exceptions, and keeps its own objection that the action works against its goal, scoped to the agent. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `     - possible_action(A)`
  - after: `     - possible_bring_about(P,A)`

### practical_necessary_condition

- **973** · repair — owner decision · D030, D090: the condition schemes' agent P and other goal A2 were in no premise, and possible_action(A) was about the goal; now, as the schemes library repairs them, the agent in each premise, the set of means S apart from the chosen means X, G for the goal, possible_goal(G) and possible_bring_about(P,X); the best-choice reading, a strictly better means defeating the recommendation, realize_more_effectively(P,G,X), and the objection that the goal can be reached without any means of the set, goal_achievable_without_any(P,G,S); D091: the side effect is bad_outweighs(X,G); D004: the conflicting goal incompatible_goal(P,G); D063: they conclude should_be_performed(X), which meets the practical schemes. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `    variables: [X,A,A2,P]`
  - after: `    variables: [X,G,P,S]`
- **975** · repair — owner decision · D030, D090: the condition schemes' agent P and other goal A2 were in no premise, and possible_action(A) was about the goal; now, as the schemes library repairs them, the agent in each premise, the set of means S apart from the chosen means X, G for the goal, possible_goal(G) and possible_bring_about(P,X); the best-choice reading, a strictly better means defeating the recommendation, realize_more_effectively(P,G,X), and the objection that the goal can be reached without any means of the set, goal_achievable_without_any(P,G,S); D091: the side effect is bad_outweighs(X,G); D004: the conflicting goal incompatible_goal(P,G); D063: they conclude should_be_performed(X), which meets the practical schemes. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - bringing_about_action(X)`
  - after: `      - should_be_performed(X)`
- **977** · repair — owner decision · D030, D090: the condition schemes' agent P and other goal A2 were in no premise, and possible_action(A) was about the goal; now, as the schemes library repairs them, the agent in each premise, the set of means S apart from the chosen means X, G for the goal, possible_goal(G) and possible_bring_about(P,X); the best-choice reading, a strictly better means defeating the recommendation, realize_more_effectively(P,G,X), and the objection that the goal can be reached without any means of the set, goal_achievable_without_any(P,G,S); D091: the side effect is bad_outweighs(X,G); D004: the conflicting goal incompatible_goal(P,G); D063: they conclude should_be_performed(X), which meets the practical schemes. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - goal_is_action(A)`
  - after: `      - goal_of_agent(P,G)`
- **978** · repair — owner decision · D030, D090: the condition schemes' agent P and other goal A2 were in no premise, and possible_action(A) was about the goal; now, as the schemes library repairs them, the agent in each premise, the set of means S apart from the chosen means X, G for the goal, possible_goal(G) and possible_bring_about(P,X); the best-choice reading, a strictly better means defeating the recommendation, realize_more_effectively(P,G,X), and the objection that the goal can be reached without any means of the set, goal_achievable_without_any(P,G,S); D091: the side effect is bad_outweighs(X,G); D004: the conflicting goal incompatible_goal(P,G); D063: they conclude should_be_performed(X), which meets the practical schemes. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - alternative_action(X,A)`
  - after: `      - alternative_action(P,S,G)`
- **979** · repair — owner decision · D030, D090: the condition schemes' agent P and other goal A2 were in no premise, and possible_action(A) was about the goal; now, as the schemes library repairs them, the agent in each premise, the set of means S apart from the chosen means X, G for the goal, possible_goal(G) and possible_bring_about(P,X); the best-choice reading, a strictly better means defeating the recommendation, realize_more_effectively(P,G,X), and the objection that the goal can be reached without any means of the set, goal_achievable_without_any(P,G,S); D091: the side effect is bad_outweighs(X,G); D004: the conflicting goal incompatible_goal(P,G); D063: they conclude should_be_performed(X), which meets the practical schemes. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - necessary_action(X,A)`
  - after: `      - necessary_action(P,X,S,G)`
- **980** · repair — owner decision · D030, D090: the condition schemes' agent P and other goal A2 were in no premise, and possible_action(A) was about the goal; now, as the schemes library repairs them, the agent in each premise, the set of means S apart from the chosen means X, G for the goal, possible_goal(G) and possible_bring_about(P,X); the best-choice reading, a strictly better means defeating the recommendation, realize_more_effectively(P,G,X), and the objection that the goal can be reached without any means of the set, goal_achievable_without_any(P,G,S); D091: the side effect is bad_outweighs(X,G); D004: the conflicting goal incompatible_goal(P,G); D063: they conclude should_be_performed(X), which meets the practical schemes. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - practicality_action(X)`
  - after: `      - practicality_action(P,X)`
- **981** · repair — owner decision · D030, D090: the condition schemes' agent P and other goal A2 were in no premise, and possible_action(A) was about the goal; now, as the schemes library repairs them, the agent in each premise, the set of means S apart from the chosen means X, G for the goal, possible_goal(G) and possible_bring_about(P,X); the best-choice reading, a strictly better means defeating the recommendation, realize_more_effectively(P,G,X), and the objection that the goal can be reached without any means of the set, goal_achievable_without_any(P,G,S); D091: the side effect is bad_outweighs(X,G); D004: the conflicting goal incompatible_goal(P,G); D063: they conclude should_be_performed(X), which meets the practical schemes. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - more_acceptable_bringing(A,X)`
  - after: `      - more_acceptable_bringing(P,G,X)`
- **983** · repair — owner decision · D030, D090: the condition schemes' agent P and other goal A2 were in no premise, and possible_action(A) was about the goal; now, as the schemes library repairs them, the agent in each premise, the set of means S apart from the chosen means X, G for the goal, possible_goal(G) and possible_bring_about(P,X); the best-choice reading, a strictly better means defeating the recommendation, realize_more_effectively(P,G,X), and the objection that the goal can be reached without any means of the set, goal_achievable_without_any(P,G,S); D091: the side effect is bad_outweighs(X,G); D004: the conflicting goal incompatible_goal(P,G); D063: they conclude should_be_performed(X), which meets the practical schemes. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - alternative_means(A,X)`
  - after: `      - realize_more_effectively(P,G,X)`
- **983** [insert after] · repair — owner decision · D030, D090: the condition schemes' agent P and other goal A2 were in no premise, and possible_action(A) was about the goal; now, as the schemes library repairs them, the agent in each premise, the set of means S apart from the chosen means X, G for the goal, possible_goal(G) and possible_bring_about(P,X); the best-choice reading, a strictly better means defeating the recommendation, realize_more_effectively(P,G,X), and the objection that the goal can be reached without any means of the set, goal_achievable_without_any(P,G,S); D091: the side effect is bad_outweighs(X,G); D004: the conflicting goal incompatible_goal(P,G); D063: they conclude should_be_performed(X), which meets the practical schemes. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - goal_achievable_without_any(P,G,S)`
- **984** · repair — owner decision · D030, D090: the condition schemes' agent P and other goal A2 were in no premise, and possible_action(A) was about the goal; now, as the schemes library repairs them, the agent in each premise, the set of means S apart from the chosen means X, G for the goal, possible_goal(G) and possible_bring_about(P,X); the best-choice reading, a strictly better means defeating the recommendation, realize_more_effectively(P,G,X), and the objection that the goal can be reached without any means of the set, goal_achievable_without_any(P,G,S); D091: the side effect is bad_outweighs(X,G); D004: the conflicting goal incompatible_goal(P,G); D063: they conclude should_be_performed(X), which meets the practical schemes. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - side_effect_action(P,X)`
  - after: `      - bad_outweighs(X,G)`
- **985** · repair — owner decision · D030, D090: the condition schemes' agent P and other goal A2 were in no premise, and possible_action(A) was about the goal; now, as the schemes library repairs them, the agent in each premise, the set of means S apart from the chosen means X, G for the goal, possible_goal(G) and possible_bring_about(P,X); the best-choice reading, a strictly better means defeating the recommendation, realize_more_effectively(P,G,X), and the objection that the goal can be reached without any means of the set, goal_achievable_without_any(P,G,S); D091: the side effect is bad_outweighs(X,G); D004: the conflicting goal incompatible_goal(P,G); D063: they conclude should_be_performed(X), which meets the practical schemes. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - conflict_goals(P,A2,A)`
  - after: `      - incompatible_goal(P,G)`
- **987** · repair — owner decision · D030, D090: the condition schemes' agent P and other goal A2 were in no premise, and possible_action(A) was about the goal; now, as the schemes library repairs them, the agent in each premise, the set of means S apart from the chosen means X, G for the goal, possible_goal(G) and possible_bring_about(P,X); the best-choice reading, a strictly better means defeating the recommendation, realize_more_effectively(P,G,X), and the objection that the goal can be reached without any means of the set, goal_achievable_without_any(P,G,S); D091: the side effect is bad_outweighs(X,G); D004: the conflicting goal incompatible_goal(P,G); D063: they conclude should_be_performed(X), which meets the practical schemes. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `     - possible_action(A)`
  - after: `     - possible_goal(G)`
- **988** · repair — owner decision · D030, D090: the condition schemes' agent P and other goal A2 were in no premise, and possible_action(A) was about the goal; now, as the schemes library repairs them, the agent in each premise, the set of means S apart from the chosen means X, G for the goal, possible_goal(G) and possible_bring_about(P,X); the best-choice reading, a strictly better means defeating the recommendation, realize_more_effectively(P,G,X), and the objection that the goal can be reached without any means of the set, goal_achievable_without_any(P,G,S); D091: the side effect is bad_outweighs(X,G); D004: the conflicting goal incompatible_goal(P,G); D063: they conclude should_be_performed(X), which meets the practical schemes. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `     - acceptable_action(X)`
  - after: `     - acceptable_action(P,X)`
- **989** · repair — owner decision · D030, D090: the condition schemes' agent P and other goal A2 were in no premise, and possible_action(A) was about the goal; now, as the schemes library repairs them, the agent in each premise, the set of means S apart from the chosen means X, G for the goal, possible_goal(G) and possible_bring_about(P,X); the best-choice reading, a strictly better means defeating the recommendation, realize_more_effectively(P,G,X), and the objection that the goal can be reached without any means of the set, goal_achievable_without_any(P,G,S); D091: the side effect is bad_outweighs(X,G); D004: the conflicting goal incompatible_goal(P,G); D063: they conclude should_be_performed(X), which meets the practical schemes. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `     - possible_agent(X,P)`
  - after: `     - possible_bring_about(P,X)`

### practical_sufficient_condition

- **1001** · repair — owner decision · D030, D090 for 22.3, the necessary-condition schema's twin: the same repair; its alternatives premise was the necessary-condition one, where the book's ch. 3 (p. 96) says each means would be enough, and it has no mere-alternative exception, which its own premise granted. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `    variables: [X,A,A2,P]`
  - after: `    variables: [X,G,P,S]`
- **1003** · repair — owner decision · D030, D090 for 22.3, the necessary-condition schema's twin: the same repair; its alternatives premise was the necessary-condition one, where the book's ch. 3 (p. 96) says each means would be enough, and it has no mere-alternative exception, which its own premise granted. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - bringing_about_action(X)`
  - after: `      - should_be_performed(X)`
- **1005** · repair — owner decision · D030, D090 for 22.3, the necessary-condition schema's twin: the same repair; its alternatives premise was the necessary-condition one, where the book's ch. 3 (p. 96) says each means would be enough, and it has no mere-alternative exception, which its own premise granted. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - goal_is_action(A)`
  - after: `      - goal_of_agent(P,G)`
- **1006** · repair — owner decision · D030, D090 for 22.3, the necessary-condition schema's twin: the same repair; its alternatives premise was the necessary-condition one, where the book's ch. 3 (p. 96) says each means would be enough, and it has no mere-alternative exception, which its own premise granted. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - alternative_action(X,A)`
  - after: `      - alternative_action_sufficient(P,S,G)`
- **1007** · repair — owner decision · D030, D090 for 22.3, the necessary-condition schema's twin: the same repair; its alternatives premise was the necessary-condition one, where the book's ch. 3 (p. 96) says each means would be enough, and it has no mere-alternative exception, which its own premise granted. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - sufficient_action(X,A)`
  - after: `      - sufficient_action(P,X,S,G)`
- **1008** · repair — owner decision · D030, D090 for 22.3, the necessary-condition schema's twin: the same repair; its alternatives premise was the necessary-condition one, where the book's ch. 3 (p. 96) says each means would be enough, and it has no mere-alternative exception, which its own premise granted. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - practicality_action(X)`
  - after: `      - practicality_action(P,X)`
- **1009** · repair — owner decision · D030, D090 for 22.3, the necessary-condition schema's twin: the same repair; its alternatives premise was the necessary-condition one, where the book's ch. 3 (p. 96) says each means would be enough, and it has no mere-alternative exception, which its own premise granted. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - more_acceptable_bringing(A,X)`
  - after: `      - more_acceptable_bringing(P,G,X)`
- **1011** · repair — owner decision · D030, D090 for 22.3, the necessary-condition schema's twin: the same repair; its alternatives premise was the necessary-condition one, where the book's ch. 3 (p. 96) says each means would be enough, and it has no mere-alternative exception, which its own premise granted. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - alternative_means(A,X)`
  - after: `      - realize_more_effectively(P,G,X)`
- **1012** · repair — owner decision · D030, D090 for 22.3, the necessary-condition schema's twin: the same repair; its alternatives premise was the necessary-condition one, where the book's ch. 3 (p. 96) says each means would be enough, and it has no mere-alternative exception, which its own premise granted. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - side_effect_action(P,X)`
  - after: `      - bad_outweighs(X,G)`
- **1013** · repair — owner decision · D030, D090 for 22.3, the necessary-condition schema's twin: the same repair; its alternatives premise was the necessary-condition one, where the book's ch. 3 (p. 96) says each means would be enough, and it has no mere-alternative exception, which its own premise granted. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - conflict_goals(P,A2,A)`
  - after: `      - incompatible_goal(P,G)`
- **1015** · repair — owner decision · D030, D090 for 22.3, the necessary-condition schema's twin: the same repair; its alternatives premise was the necessary-condition one, where the book's ch. 3 (p. 96) says each means would be enough, and it has no mere-alternative exception, which its own premise granted. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `     - possible_action(A)`
  - after: `     - possible_goal(G)`
- **1016** · repair — owner decision · D030, D090 for 22.3, the necessary-condition schema's twin: the same repair; its alternatives premise was the necessary-condition one, where the book's ch. 3 (p. 96) says each means would be enough, and it has no mere-alternative exception, which its own premise granted. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `     - acceptable_action(X)`
  - after: `     - acceptable_action(P,X)`
- **1017** · repair — owner decision · D030, D090 for 22.3, the necessary-condition schema's twin: the same repair; its alternatives premise was the necessary-condition one, where the book's ch. 3 (p. 96) says each means would be enough, and it has no mere-alternative exception, which its own premise granted. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `     - possible_agent(X,P)`
  - after: `     - possible_bring_about(P,X)`

### practical_goal

- **1024** · typo · source: 'lntelligence' (OCR l for I)
  - before: `              Artificial lntelligence and Law 11 (2003), p. 169.`
  - after: `              Artificial Intelligence and Law 11 (2003), p. 169.`
- **1031** · repair — owner decision · D093: found in drafting step C4 and in the review of its first version: practical reasoning's formulas for the goal and the questions, the goal's possibility, and the templates of the changed schemes. Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: `      - person_goal(P,G)`
  - after: `      - goal_of_agent(P,G)`
- **1031** [insert after] · repair — owner decision · D023: a question borrowed from a related scheme, its source recorded in the proposal. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `    exceptions:`
- **1031** [insert after] · repair — owner decision · D023: a question borrowed from a related scheme, its source recorded in the proposal. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `      - realize_more_effectively(P,G,X)`
- **1031** [insert after] · repair — owner decision · D023: a question borrowed from a related scheme, its source recorded in the proposal. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `      - incompatible_goal(P,G)`
- **1031** [insert after] · repair — owner decision · D023: a question borrowed from a related scheme, its source recorded in the proposal. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `      - bad_outweighs(X,G)`

### end_and_means_1

- **1037** · typo · source: 'Trtatise' (OCR)
  - before: `              Chaim Perelman and Lucie Olbrechts-Tyteca, The New Rhetoric: A Trtatise on Argumentation `
  - after: `              Chaim Perelman and Lucie Olbrechts-Tyteca, The New Rhetoric: A Treatise on Argumentation `
- **1044** [insert after] · repair — owner decision · D023: a question borrowed from a related scheme, its source recorded in the proposal. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `    exceptions:`
- **1044** [insert after] · repair — owner decision · D023: a question borrowed from a related scheme, its source recorded in the proposal. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `      - means_bad_outweighs(X,Y)`
- **1044** [insert after] · repair — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - end_too_slight(X,Y)`

### end_and_means_bad

- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `  - id: end_and_means_bad`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `    meta:`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      title: Ends and Means - a Bad End Condemns Its Means`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      source: >`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `        Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes. Cambridge`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `        University Press, ch. 9, entry 22.6.1 (its negative reading), p. 325. Chaim Perelman and Lucie`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `        Olbrechts-Tyteca, The New Rhetoric: A Treatise on Argumentation, Notre Dame, Ind.: University of`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `        Notre Dame Press, 1969, pp. 273-278. As the schemes library has it (decision D022), with the`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `        question of the opposite value that end and means 1 borrows (D093).`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `    variables: [X,Y]`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `    conclusions:`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      - bad(X)`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `    premises:`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      - means_to_end(X,Y)`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      - bad(Y)`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `    exceptions:`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      - means_good_outweighs(X,Y)`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the question of the opposite value, as end and means 1 does (D093(g)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: _(none)_

### end_and_means_less_bad

- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, one reading of 22.6.1. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `  - id: end_and_means_less_bad`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, one reading of 22.6.1. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `    meta:`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, one reading of 22.6.1. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `      title: Ends and Means - a Good End Makes a Bad Means Less Bad`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, one reading of 22.6.1. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `      source: >`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, one reading of 22.6.1. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `        Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes. Cambridge`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, one reading of 22.6.1. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `        University Press, ch. 9, entry 22.6.1 (its graded reading), p. 325. Chaim Perelman and Lucie`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, one reading of 22.6.1. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `        Olbrechts-Tyteca, The New Rhetoric: A Treatise on Argumentation, Notre Dame, Ind.: University of`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, one reading of 22.6.1. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `        Notre Dame Press, 1969, pp. 273-278. As the schemes library has it (decision D022).`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, one reading of 22.6.1. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `    variables: [X,Y]`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, one reading of 22.6.1. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `    conclusions:`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, one reading of 22.6.1. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `      - less_bad_as_means(X,Y)`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, one reading of 22.6.1. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `    premises:`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, one reading of 22.6.1. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `      - means_to_end(X,Y)`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, one reading of 22.6.1. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `      - good(Y)`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, one reading of 22.6.1. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `      - bad(X)`
- **1045** [insert after] · addition — owner decision · D022: a variant of end and means 1, one reading of 22.6.1. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: _(none)_

### end_and_means_2

- **1050** · typo · source: 'Trtatise' (OCR)
  - before: `              Chaim Perelman and Lucie Olbrechts-Tyteca, The New Rhetoric: A Trtatise on Argumentation `
  - after: `              Chaim Perelman and Lucie Olbrechts-Tyteca, The New Rhetoric: A Treatise on Argumentation `

### end_and_means_3

- **1063** · typo · source: 'Trtatise' (OCR)
  - before: `              Chaim Perelman and Lucie Olbrechts-Tyteca, The New Rhetoric: A Trtatise on Argumentation `
  - after: `              Chaim Perelman and Lucie Olbrechts-Tyteca, The New Rhetoric: A Treatise on Argumentation `
- **1070** · typo · misspelled predicate
  - before: `      - easy_to_achive(X)`
  - after: `      - easy_to_achieve(X)`

### two_person_practical

- **1080** · repair — owner decision · D063: a recommendation to the one addressed concludes should_be_performed(A) or its negation, the claim the consequence and practical-reasoning schemes conclude, so that it meets them. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: `      - should_carry_out(A,Y)`
  - after: `      - should_do(A,Y)`
- **1083** · typo · misspelled predicate
  - before: `      - situation_necessiy(B,Y,X,A)`
  - after: `      - situation_necessity(B,Y,X,A)`
- **1085** · repair — owner decision · D093: found in drafting step C4 and in the review of its first version: practical reasoning's formulas for the goal and the questions, the goal's possibility, and the templates of the changed schemes. Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: `      - alternative_means(A,X)`
  - after: `      - realize_more_effectively(A,X,Y)`
- **1086** · repair — owner decision · D093: found in drafting step C4 and in the review of its first version: practical reasoning's formulas for the goal and the questions, the goal's possibility, and the templates of the changed schemes. Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: `      - goals_higher_priority(A,X)`
  - after: `      - incompatible_goal(A,X)`
- **1087** · repair — owner decision · D093: found in drafting step C4 and in the review of its first version: practical reasoning's formulas for the goal and the questions, the goal's possibility, and the templates of the changed schemes. Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: `      - side_effect_other_act(B,A)`
  - after: `      - bad_outweighs(Y,X)`
- **1089** · repair — owner decision · D093: found in drafting step C4 and in the review of its first version: practical reasoning's formulas for the goal and the questions, the goal's possibility, and the templates of the changed schemes. Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: `     - possible_action(Y)`
  - after: `     - possible_bring_about(A,Y)`

### waste

- **1105** · typo · misspelled predicate 'posible'
  - before: `     - posible(X)`
  - after: `     - possible(X)`
- **1105** · repair — owner decision · D093: found in drafting step C4 and in the review of its first version: practical reasoning's formulas for the goal and the questions, the goal's possibility, and the templates of the changed schemes. Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: `     - possible(X)`
  - after: `     - possible_goal(X)`
- **1105** [insert after] · repair — owner decision · D033: the reassessment from now on (24, CQ2), an exception, the critic's. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `    exceptions:`
- **1105** [insert after] · repair — owner decision · D033: the reassessment from now on (24, CQ2), an exception, the critic's. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `      - reassessment_against_continuing(A,X)`

### bridge_from_agent

- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `  - id: bridge_from_agent`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `    meta:`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      title: From What an Agent Should Do to the Action (bridge)`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      source: >`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `        WAG's bridge (decision D063, refined 2026-11-22; D093): an explicit warrant, with a premise its`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `        arguer supports, from a conclusion that names an agent, should_do(P,A), to the recommendation`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `        should_be_performed(A), when it falls to P to decide whether to go ahead with A. Not in the`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `        compendium.`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `    variables: [P,A]`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `    conclusions:`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      - should_be_performed(A)`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `    premises:`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      - should_do(P,A)`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      - deliberating_agent(P,A)`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: _(none)_

### bridge_from_continuing

- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `  - id: bridge_from_continuing`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `    meta:`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      title: From Continuing to Try to the Action (bridge)`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      source: >`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `        WAG's bridge (decision D063, refined 2026-11-22: continuing an activity binds to the continuing`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `        action, not only to its goal; D093): from waste's conclusion, that an agent ought to continue trying`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `        to realize a goal, to the recommendation of an action that continues the effort, when the decision`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `        is the agent's, with practical reasoning's questions for the means it chooses. Not in the`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `        compendium.`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `    variables: [P,G,A]`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `    conclusions:`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      - should_be_performed(A)`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `    premises:`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      - ought_to_continue(P,G)`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      - continues_trying(A,G)`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      - deliberating_agent(P,A)`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `    assumptions:`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      - possible_bring_about(P,A)`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `    exceptions:`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      - realize_more_effectively(P,G,A)`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: `      - bad_outweighs(A,G)`
- **1106** [insert after] · addition — owner decision · D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093); D093: Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (proposal D022-D093)
  - before: _(none)_
  - after: _(none)_

### negative_normal_expectations

- **1111** · typo · source: 'lgnorance' (OCR l for I)
  - before: `             Douglas Walton, Arguments from lgnorance. University Park: `
  - after: `             Douglas Walton, Arguments from Ignorance. University Park: `

### negative_practical

- **1127** · typo · source: 'lgnorance' (OCR l for I)
  - before: `             Douglas Walton, Arguments from lgnorance. University Park: `
  - after: `             Douglas Walton, Arguments from Ignorance. University Park: `

### epistemic_ignorence → epistemic_ignorance

- **1143** · typo · scheme id 'ignorence'
  - before: `  - id: epistemic_ignorence`
  - after: `  - id: epistemic_ignorance`
- **1145** · typo · title 'Ignorence'
  - before: `      title: Epistemic Argument From Ignorence`
  - after: `      title: Epistemic Argument From Ignorance`
- **1148** · typo · source: 'Quaerterly'
  - before: `              American Philosophical Quaerterly 29 (1992), p. 386.`
  - after: `              American Philosophical Quarterly 29 (1992), p. 386.`

### sign

- **1171** · repair — owner decision · change 6, proposal D186: D002 (2026-11-22, the owner's standing rule): sign's exception names the finding and the proposition it would indicate, more_reliable(A,B), as the schemes library has it, so that another explanation shown against one sign argument does not defeat another; the 0-ary atom was one statement for every sign argument (audit REPORT §3.2). The alternative event is the answer's witness. The template, keyed /0, becomes /2, as D097 replaced interference/1
  - before: `      - more_reliable`
  - after: `      - more_reliable(A,B)`

### abductive_backward

- **1187** · syntax · D154: a space before '(': Carneades' term parser accepts it, but WAG's readers do not (validate.py's parse and Go's predicateCall, internal/annotate): they read the formula as one atom, which an annotator who copies the template as written names, an atom no lexicon has (the reviews' P3). Decided by the owner on 2026-12-06 (proposal D042-D154)
  - before: `      - data_account (A1,D)`
  - after: `      - data_account(A1,D)`

### abductive_forward

- **1203** · typo · misspelled predicate
  - before: `      - succesful_diagram(C1)`
  - after: `      - successful_diagram(C1)`

### evidence_hypothesis_falsification

- **1273** · repair — owner decision · D054: falsification concludes the negation of the hypothesis, as the book's entry 32.2 (pp. 331-332) concludes, where it concluded the negated event its own premise reports; its assumption reads sufficient_correlation(H,A), as verification's does. Decided under the owner's standing rule of 2026-11-22 (proposal D014-D054)
  - before: `      - ¬A`
  - after: `      - ¬H`
- **1278** · repair — owner decision · D054: falsification concludes the negation of the hypothesis, as the book's entry 32.2 (pp. 331-332) concludes, where it concluded the negated event its own premise reports; its assumption reads sufficient_correlation(H,A), as verification's does. Decided under the owner's standing rule of 2026-11-22 (proposal D014-D054)
  - before: `     - sufficient_correlation(A,H)   `
  - after: `     - sufficient_correlation(H,A)   `

### negative_consequences_prudential

- **1289** · repair — owner decision · D055, D059: the prudential form's likelihood assumption named only the action, so two warnings about one action shared it; its conclusion prudential(X) met no other scheme. Now strongly_occur(X,C), the sided exception bad_outweighs(X,C), and the conclusion should_be_performed(X), which meets the practical schemes about X. Owner decision of 2026-10-23 (proposal D055-D059, version 5)
  - before: `      - prudential(X)`
  - after: `      - should_be_performed(X)`
- **1294** · repair — owner decision · D055, D059: the prudential form's likelihood assumption named only the action, so two warnings about one action shared it; its conclusion prudential(X) met no other scheme. Now strongly_occur(X,C), the sided exception bad_outweighs(X,C), and the conclusion should_be_performed(X), which meets the practical schemes about X. Owner decision of 2026-10-23 (proposal D055-D059, version 5)
  - before: `      - other_consequences(X)`
  - after: `      - bad_outweighs(X,C)`
- **1294** [insert after] · repair — owner decision · D069: the prudential form (33.4) gains fails_to_avert(X,C), the critic's to support. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - fails_to_avert(X,C)`
- **1296** · repair — owner decision · D055, D059: the prudential form's likelihood assumption named only the action, so two warnings about one action shared it; its conclusion prudential(X) met no other scheme. Now strongly_occur(X,C), the sided exception bad_outweighs(X,C), and the conclusion should_be_performed(X), which meets the practical schemes about X. Owner decision of 2026-10-23 (proposal D055-D059, version 5)
  - before: `     -  strongly_occur(X)`
  - after: `     -  strongly_occur(X,C)`

### pragmatic_alternative

- **1305** · repair — owner decision · D063: a recommendation to the one addressed concludes should_be_performed(A) or its negation, the claim the consequence and practical-reasoning schemes conclude, so that it meets them. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: `      - do_other(A) `
  - after: `      - should_be_performed(A) `

### treat → threat

- **1310** · typo · scheme id 'treat' for 'threat' (title: Argument From Threat)
  - before: `  - id: treat`
  - after: `  - id: threat`
- **1312** · typo · title 'Treat' for 'Threat'
  - before: `      title: Argument From Treat `
  - after: `      title: Argument From Threat `

### threat

- **1318** · repair — owner decision · D063: a recommendation to the one addressed concludes should_be_performed(A) or its negation, the claim the consequence and practical-reasoning schemes conclude, so that it meets them. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: `      - not_bring_about(X)`
  - after: `      - ¬should_be_performed(X)`
- **1320** · repair — owner decision · D060: the threat names the threatened consequence C where the book does (35). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: `      - cited_bad_consequences(X)`
  - after: `      - cited_bad_consequences(X,C)`
- **1321** · repair — owner decision · D060: the threat names the threatened consequence C where the book does (35). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: `      - position_to_know(X)`
  - after: `      - position_to_bring_about(C)`

### ad_baculum

- **1326** · typo · title 'Treat' for 'Threat'
  - before: `      title: Argument From Disjunctive Ad Baculum Treat`
  - after: `      title: Argument From Disjunctive Ad Baculum Threat`
- **1331** · repair — owner decision · D063: a recommendation to the one addressed concludes should_be_performed(A) or its negation, the claim the consequence and practical-reasoning schemes conclude, so that it meets them. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: `      - do_other(X)`
  - after: `      - should_be_performed(X)`

### fear

- **1343** · repair — owner decision · D063: a recommendation to the one addressed concludes should_be_performed(A) or its negation, the claim the consequence and practical-reasoning schemes conclude, so that it meets them. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: `      - ought_to_bring_about(X)`
  - after: `      - should_be_performed(X)`

### danger

- **1357** · repair — owner decision · D062: danger concludes about the action, not the danger (37). Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: `      - should_not(Y)`
  - after: `      - ¬should_be_performed(X)`

### distress

- **1388** · typo · misspelled predicate ('relive' for 'relief')
  - before: `      - bring_relive(B,X)`
  - after: `      - bring_relief(B,X)`

### commitment1

- **1408** · typo · misspelled predicate in commitment1's conclusion; committed_to/2 (line 96) is its template, and the category file B/2 has committed_to(A,Y)
  - before: `      - commined_to(A,Y)`
  - after: `      - committed_to(A,Y)`

### ad_hominem

- **1451** · typo · misspelled predicate
  - before: `     - character_revelant`
  - after: `     - character_relevant`

### pragmatic_inconsistency

- **1461** · typo · misspelled predicate
  - before: `      - arguement_not_accepted(A,S)`
  - after: `      - argument_not_accepted(A,S)`

### inconsistent_commitment

- **1482** · typo · misspelled predicate
  - before: `      - evidence_not_commited(A,S)`
  - after: `      - evidence_not_committed(A,S)`

### circumstantial_ad_hominem

- **1497** · typo · misspelled predicate
  - before: `      - commited_opposite(A,S)`
  - after: `      - committed_opposite(A,S)`

### sorites_slippery_slope

- **1550** · typo · source: 'lnformal' (OCR l for I)
  - before: `             Douglas Walton, "The Argument of the Beard." lnformal Logic 18 (1996), p. 151.`
  - after: `             Douglas Walton, "The Argument of the Beard." Informal Logic 18 (1996), p. 151.`
- **1555** · typo · misspelled predicate
  - before: `      - beyond_contetion(A2,P)`
  - after: `      - beyond_contention(A2,P)`
- **1557** · repair — owner decision · D081, decided under the owner's standing rule of 2026-11-22 on ChatGPT's stage review, with the book's page images checked independently (proposal D081-D084): Walton, Reed and Macagno (2008), printed pp. 340-341, entry 51: the chain links clear case A2 to A for the same property P. The former binary repair bound A but could reuse chain evidence concerning a different property.
  - before: `      - reapplication_sequence`
  - after: `      - reapplication_sequence(A2,A,P)`

### verbal_slippery_slope

- **1565** · variable · F is used in individuals_propoerty(A1,F,A2) but undeclared (non-ground statement); declared
  - before: `    variables: [A1,A2,A,P]`
  - after: `    variables: [A1,A2,A,P,F]`
- **1567** · typo · misspelled predicate
  - before: `      - not_has_propery(A1,P)`
  - after: `      - not_has_property(A1,P)`
- **1570** · typo · misspelled predicate
  - before: `      - individuals_propoerty(A1,F,A2)`
  - after: `      - individuals_property(A1,F,A2)`

### full_slippery_slope

- **1573** [insert after] · addition — owner decision · compendium 53, the Full Slippery Slope Argument, formalized only in the category file A_reasoning/5_casual-reasoning.yml; brought in by the owner's decision of 2026-10-22, with the compendium's reference as its source and arguments (C0,C2) for its two 0-ary atoms, which are about the series at hand
  - before: _(none)_
  - after: `  - id: full_slippery_slope`
- **1573** [insert after] · addition — owner decision · compendium 53, the Full Slippery Slope Argument, formalized only in the category file A_reasoning/5_casual-reasoning.yml; brought in by the owner's decision of 2026-10-22, with the compendium's reference as its source and arguments (C0,C2) for its two 0-ary atoms, which are about the series at hand
  - before: _(none)_
  - after: `    meta:`
- **1573** [insert after] · addition — owner decision · compendium 53, the Full Slippery Slope Argument, formalized only in the category file A_reasoning/5_casual-reasoning.yml; brought in by the owner's decision of 2026-10-22, with the compendium's reference as its source and arguments (C0,C2) for its two 0-ary atoms, which are about the series at hand
  - before: _(none)_
  - after: `      title: Full Slippery Slope Argument`
- **1573** [insert after] · addition — owner decision · compendium 53, the Full Slippery Slope Argument, formalized only in the category file A_reasoning/5_casual-reasoning.yml; brought in by the owner's decision of 2026-10-22, with the compendium's reference as its source and arguments (C0,C2) for its two 0-ary atoms, which are about the series at hand
  - before: _(none)_
  - after: `      source: >`
- **1573** [insert after] · addition — owner decision · compendium 53, the Full Slippery Slope Argument, formalized only in the category file A_reasoning/5_casual-reasoning.yml; brought in by the owner's decision of 2026-10-22, with the compendium's reference as its source and arguments (C0,C2) for its two 0-ary atoms, which are about the series at hand
  - before: _(none)_
  - after: `             Douglas Walton, Slippery Slope Arguments. Newport News, Va.: Vale Press, 1992, pp. 200, 203.`
- **1573** [insert after] · addition — owner decision · compendium 53, the Full Slippery Slope Argument, formalized only in the category file A_reasoning/5_casual-reasoning.yml; brought in by the owner's decision of 2026-10-22, with the compendium's reference as its source and arguments (C0,C2) for its two 0-ary atoms, which are about the series at hand
  - before: _(none)_
  - after: `    variables: [C0,C1,C2]`
- **1573** [insert after] · addition — owner decision · compendium 53, the Full Slippery Slope Argument, formalized only in the category file A_reasoning/5_casual-reasoning.yml; brought in by the owner's decision of 2026-10-22, with the compendium's reference as its source and arguments (C0,C2) for its two 0-ary atoms, which are about the series at hand
  - before: _(none)_
  - after: `    conclusions:`
- **1573** [insert after] · addition — owner decision · compendium 53, the Full Slippery Slope Argument, formalized only in the category file A_reasoning/5_casual-reasoning.yml; brought in by the owner's decision of 2026-10-22, with the compendium's reference as its source and arguments (C0,C2) for its two 0-ary atoms, which are about the series at hand
  - before: _(none)_
  - after: `      - not_acceptable_step(C0)`
- **1573** [insert after] · addition — owner decision · compendium 53, the Full Slippery Slope Argument, formalized only in the category file A_reasoning/5_casual-reasoning.yml; brought in by the owner's decision of 2026-10-22, with the compendium's reference as its source and arguments (C0,C2) for its two 0-ary atoms, which are about the series at hand
  - before: _(none)_
  - after: `    premises:`
- **1573** [insert after] · addition — owner decision · compendium 53, the Full Slippery Slope Argument, formalized only in the category file A_reasoning/5_casual-reasoning.yml; brought in by the owner's decision of 2026-10-22, with the compendium's reference as its source and arguments (C0,C2) for its two 0-ary atoms, which are about the series at hand
  - before: _(none)_
  - after: `      - initial_presumption(C0)`
- **1573** [insert after] · addition — owner decision · compendium 53, the Full Slippery Slope Argument, formalized only in the category file A_reasoning/5_casual-reasoning.yml; brought in by the owner's decision of 2026-10-22, with the compendium's reference as its source and arguments (C0,C2) for its two 0-ary atoms, which are about the series at hand
  - before: _(none)_
  - after: `      - leads_to_next(C0,C1,C2)`
- **1573** [insert after] · addition — owner decision · compendium 53, the Full Slippery Slope Argument, formalized only in the category file A_reasoning/5_casual-reasoning.yml; brought in by the owner's decision of 2026-10-22, with the compendium's reference as its source and arguments (C0,C2) for its two 0-ary atoms, which are about the series at hand
  - before: _(none)_
  - after: `      - accept_all_steps(C0,C2)`
- **1573** [insert after] · addition — owner decision · compendium 53, the Full Slippery Slope Argument, formalized only in the category file A_reasoning/5_casual-reasoning.yml; brought in by the owner's decision of 2026-10-22, with the compendium's reference as its source and arguments (C0,C2) for its two 0-ary atoms, which are about the series at hand
  - before: _(none)_
  - after: `    assumptions:`
- **1573** [insert after] · addition — owner decision · compendium 53, the Full Slippery Slope Argument, formalized only in the category file A_reasoning/5_casual-reasoning.yml; brought in by the owner's decision of 2026-10-22, with the compendium's reference as its source and arguments (C0,C2) for its two 0-ary atoms, which are about the series at hand
  - before: _(none)_
  - after: `      - led_to_step(C0,C2)`
- **1573** [insert after] · addition — owner decision · compendium 53, the Full Slippery Slope Argument, formalized only in the category file A_reasoning/5_casual-reasoning.yml; brought in by the owner's decision of 2026-10-22, with the compendium's reference as its source and arguments (C0,C2) for its two 0-ary atoms, which are about the series at hand
  - before: _(none)_
  - after: _(none)_

### precedent_slippery_slope

- **1573** [insert after] · addition — owner decision · compendium 50, the Precedent Slippery Slope Argument, formalized nowhere upstream; written for WAG by the owner's decision of 2026-10-22, one formula per printed premise (the Related Cases Premise split into the first pair and the chain), the end case Cn as the intolerable one (the book prints C0; see the comment above), and the conclusion ¬case_exception(C0), which meets the argument for an exceptional case it counters (p. 117)
  - before: _(none)_
  - after: `  - id: precedent_slippery_slope`
- **1573** [insert after] · addition — owner decision · compendium 50, the Precedent Slippery Slope Argument, formalized nowhere upstream; written for WAG by the owner's decision of 2026-10-22, one formula per printed premise (the Related Cases Premise split into the first pair and the chain), the end case Cn as the intolerable one (the book prints C0; see the comment above), and the conclusion ¬case_exception(C0), which meets the argument for an exceptional case it counters (p. 117)
  - before: _(none)_
  - after: `    meta:`
- **1573** [insert after] · addition — owner decision · compendium 50, the Precedent Slippery Slope Argument, formalized nowhere upstream; written for WAG by the owner's decision of 2026-10-22, one formula per printed premise (the Related Cases Premise split into the first pair and the chain), the end case Cn as the intolerable one (the book prints C0; see the comment above), and the conclusion ¬case_exception(C0), which meets the argument for an exceptional case it counters (p. 117)
  - before: _(none)_
  - after: `      title: Precedent Slippery Slope Argument`
- **1573** [insert after] · addition — owner decision · compendium 50, the Precedent Slippery Slope Argument, formalized nowhere upstream; written for WAG by the owner's decision of 2026-10-22, one formula per printed premise (the Related Cases Premise split into the first pair and the chain), the end case Cn as the intolerable one (the book prints C0; see the comment above), and the conclusion ¬case_exception(C0), which meets the argument for an exceptional case it counters (p. 117)
  - before: _(none)_
  - after: `      source: >`
- **1573** [insert after] · addition — owner decision · compendium 50, the Precedent Slippery Slope Argument, formalized nowhere upstream; written for WAG by the owner's decision of 2026-10-22, one formula per printed premise (the Related Cases Premise split into the first pair and the chain), the end case Cn as the intolerable one (the book prints C0; see the comment above), and the conclusion ¬case_exception(C0), which meets the argument for an exceptional case it counters (p. 117)
  - before: _(none)_
  - after: `             Douglas Walton, A Pragmatic Theory of Fallacy. Tuscaloosa and London: University of Alabama Press,`
- **1573** [insert after] · addition — owner decision · compendium 50, the Precedent Slippery Slope Argument, formalized nowhere upstream; written for WAG by the owner's decision of 2026-10-22, one formula per printed premise (the Related Cases Premise split into the first pair and the chain), the end case Cn as the intolerable one (the book prints C0; see the comment above), and the conclusion ¬case_exception(C0), which meets the argument for an exceptional case it counters (p. 117)
  - before: _(none)_
  - after: `             1995, p. 159. Douglas Walton, Slippery Slope Arguments. Newport News, Va.: Vale Press, 1992, pp. 93, 95.`
- **1573** [insert after] · addition — owner decision · compendium 50, the Precedent Slippery Slope Argument, formalized nowhere upstream; written for WAG by the owner's decision of 2026-10-22, one formula per printed premise (the Related Cases Premise split into the first pair and the chain), the end case Cn as the intolerable one (the book prints C0; see the comment above), and the conclusion ¬case_exception(C0), which meets the argument for an exceptional case it counters (p. 117)
  - before: _(none)_
  - after: `    variables: [C0,C1,Cn,R]`
- **1573** [insert after] · addition — owner decision · compendium 50, the Precedent Slippery Slope Argument, formalized nowhere upstream; written for WAG by the owner's decision of 2026-10-22, one formula per printed premise (the Related Cases Premise split into the first pair and the chain), the end case Cn as the intolerable one (the book prints C0; see the comment above), and the conclusion ¬case_exception(C0), which meets the argument for an exceptional case it counters (p. 117)
  - before: _(none)_
  - after: `    conclusions:`
- **1573** [insert after] · addition — owner decision · compendium 50, the Precedent Slippery Slope Argument, formalized nowhere upstream; written for WAG by the owner's decision of 2026-10-22, one formula per printed premise (the Related Cases Premise split into the first pair and the chain), the end case Cn as the intolerable one (the book prints C0; see the comment above), and the conclusion ¬case_exception(C0), which meets the argument for an exceptional case it counters (p. 117)
  - before: _(none)_
  - after: `      - ¬case_exception(C0)`
- **1573** [insert after] · addition — owner decision · compendium 50, the Precedent Slippery Slope Argument, formalized nowhere upstream; written for WAG by the owner's decision of 2026-10-22, one formula per printed premise (the Related Cases Premise split into the first pair and the chain), the end case Cn as the intolerable one (the book prints C0; see the comment above), and the conclusion ¬case_exception(C0), which meets the argument for an exceptional case it counters (p. 117)
  - before: _(none)_
  - after: `    premises:`
- **1573** [insert after] · addition — owner decision · compendium 50, the Precedent Slippery Slope Argument, formalized nowhere upstream; written for WAG by the owner's decision of 2026-10-22, one formula per printed premise (the Related Cases Premise split into the first pair and the chain), the end case Cn as the intolerable one (the book prints C0; see the comment above), and the conclusion ¬case_exception(C0), which meets the argument for an exceptional case it counters (p. 117)
  - before: _(none)_
  - after: `      - claimed_exception(C0,R)`
- **1573** [insert after] · addition — owner decision · compendium 50, the Precedent Slippery Slope Argument, formalized nowhere upstream; written for WAG by the owner's decision of 2026-10-22, one formula per printed premise (the Related Cases Premise split into the first pair and the chain), the end case Cn as the intolerable one (the book prints C0; see the comment above), and the conclusion ¬case_exception(C0), which meets the argument for an exceptional case it counters (p. 117)
  - before: _(none)_
  - after: `      - sets_precedent(C0,C1,R)`
- **1573** [insert after] · addition — owner decision · compendium 50, the Precedent Slippery Slope Argument, formalized nowhere upstream; written for WAG by the owner's decision of 2026-10-22, one formula per printed premise (the Related Cases Premise split into the first pair and the chain), the end case Cn as the intolerable one (the book prints C0; see the comment above), and the conclusion ¬case_exception(C0), which meets the argument for an exceptional case it counters (p. 117)
  - before: _(none)_
  - after: `      - precedent_chain(C1,Cn,R)`
- **1573** [insert after] · addition — owner decision · compendium 50, the Precedent Slippery Slope Argument, formalized nowhere upstream; written for WAG by the owner's decision of 2026-10-22, one formula per printed premise (the Related Cases Premise split into the first pair and the chain), the end case Cn as the intolerable one (the book prints C0; see the comment above), and the conclusion ¬case_exception(C0), which meets the argument for an exceptional case it counters (p. 117)
  - before: _(none)_
  - after: `      - intolerable_exception(Cn,R)`
- **1573** [insert after] · addition — owner decision · compendium 50, the Precedent Slippery Slope Argument, formalized nowhere upstream; written for WAG by the owner's decision of 2026-10-22, one formula per printed premise (the Related Cases Premise split into the first pair and the chain), the end case Cn as the intolerable one (the book prints C0; see the comment above), and the conclusion ¬case_exception(C0), which meets the argument for an exceptional case it counters (p. 117)
  - before: _(none)_
  - after: _(none)_
- **1573** · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); point (a), registered under D104: the precedent slope's conclusion names the rule, so that it still meets the exceptional case's premise case_exception(R,X) for the same rule and case
  - before: `
  - id: full_slippery_slope
    meta:
      title: Full Slippery Slope Argument
      source: >
             Douglas Walton, Slippery Slope Arguments. Newport News, Va.: Vale Press, 1992, pp. 200, 203.
    variables: [C0,C1,C2]
    conclusions:
      - not_acceptable_step(C0)
    premises:
      - initial_presumption(C0)
      - leads_to_next(C0,C1,C2)
      - accept_all_steps(C0,C2)
    assumptions:
      - led_to_step(C0,C2)

  - id: precedent_slippery_slope
    meta:
      title: Precedent Slippery Slope Argument
      source: >
             Douglas Walton, A Pragmatic Theory of Fallacy. Tuscaloosa and London: University of Alabama Press,
             1995, p. 159. Douglas Walton, Slippery Slope Arguments. Newport News, Va.: Vale Press, 1992, pp. 93, 95.
    variables: [C0,C1,Cn,R]
    conclusions:
      - ¬case_exception(C0)
    premises:
      - claimed_exception(C0,R)
      - sets_precedent(C0,C1,R)
      - precedent_chain(C1,Cn,R)
      - intolerable_exception(Cn,R)
`
  - after: `
  - id: full_slippery_slope
    meta:
      title: Full Slippery Slope Argument
      source: >
             Douglas Walton, Slippery Slope Arguments. Newport News, Va.: Vale Press, 1992, pp. 200, 203.
    variables: [C0,C1,C2]
    conclusions:
      - not_acceptable_step(C0)
    premises:
      - initial_presumption(C0)
      - leads_to_next(C0,C1,C2)
      - accept_all_steps(C0,C2)
    assumptions:
      - led_to_step(C0,C2)

  - id: precedent_slippery_slope
    meta:
      title: Precedent Slippery Slope Argument
      source: >
             Douglas Walton, A Pragmatic Theory of Fallacy. Tuscaloosa and London: University of Alabama Press,
             1995, p. 159. Douglas Walton, Slippery Slope Arguments. Newport News, Va.: Vale Press, 1992, pp. 93, 95.
    variables: [C0,C1,Cn,R]
    conclusions:
      - ¬case_exception(R,C0)
    premises:
      - claimed_exception(C0,R)
      - sets_precedent(C0,C1,R)
      - precedent_chain(C1,Cn,R)
      - intolerable_exception(Cn,R)
`

### rule_physical_world_1

- **1576** · typo · title 'Worl'
  - before: `      title: Argument For Constitutive Rule Claims - Physical Worl Premise Version 1 `
  - after: `      title: Argument For Constitutive Rule Claims - Physical World Premise Version 1 `
- **1584** · repair — owner decision · D084: is/2 is reserved for GoCHR assignment; use is_a/2 for the ordinary two-place predicate, preserving its argument order and English wording. No coextensivity premise or other source reinterpretation is added.
  - before: `      - is(W,D)`
  - after: `      - is_a(W,D)`
- **1587** · syntax · no space after '-': YAML reads a string where a list is expected
  - before: `      -not_necessarily_true`
  - after: `      - not_necessarily_true`

### rule_physical_world_2

- **1591** · typo · title 'Worl'
  - before: `      title: Argument For Constitutive Rule Claims - Physical Worl Premise Version 2`
  - after: `      title: Argument For Constitutive Rule Claims - Physical World Premise Version 2`
- **1599** · typo · misspelled predicate
  - before: `      - oficcial_rulebook(I,D,W)`
  - after: `      - official_rulebook(I,D,W)`
- **1602** · syntax · no space after '-': YAML reads a string where a list is expected
  - before: `      -rule_changed`
  - after: `      - rule_changed`

### rule_mental_world

- **1606** · typo · title empty: the scheme is the compendium's 54.3, the Mental World Premise of 54, the Argument For Constitutive-Rule Claims (its source: Grennan 1997, p. 196), named as its siblings rule_physical_world_1 and rule_physical_world_2 name 54.1 and 54.2; corrected by D154's change (change 4), between wave 1 and wave 2, since a title reaches the annotator's system prompt and every menu of schemes (the workspace's CATALOGUE-ERRATA.md, sections 10 and 11)
  - before: `      title: `
  - after: `      title: Argument For Constitutive Rule Claims - Mental World Premise`
- **1608** · typo · source: 'Wayrw' (OCR; cf. line 1635 'Wayne Grennan')
  - before: `             Wayrw Grennan, Informal Logic, Montreal: McGill-Queen's University Press, 1997, p. 196.`
  - after: `             Wayne Grennan, Informal Logic, Montreal: McGill-Queen's University Press, 1997, p. 196.`

### rule_evaluative

- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `  - id: rule_evaluative`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `    meta:`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `      title: Argument From Rules - Evaluative Form`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `      source: >`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `        Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes. Cambridge University`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `        Press, ch. 9, entry 55.2 (its evaluative reading), p. 343. Peter Jan Schellens and Menno De Jong,`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `        "Argumentation Schemes in Persuasive Brochures." Argumentation 18, 2004, p. 311. Decision D026.`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `    variables: [A,E]`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `    conclusions:`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `      - evaluation_justified(E)`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `    premises:`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `      - rule_evaluation(A,E)`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `      - case(A)`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: _(none)_

### rule_prescriptive

- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `  - id: rule_prescriptive`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `    meta:`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `      title: Argument From Rules - Prescriptive Form`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `      source: >`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `        Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes. Cambridge University`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `        Press, ch. 9, entry 55.2 (its prescriptive reading), p. 343. Peter Jan Schellens and Menno De Jong,`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `        "Argumentation Schemes in Persuasive Brochures." Argumentation 18, 2004, p. 311. Decision D026.`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `    variables: [A,C]`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `    conclusions:`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `      - is_required(C)`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `    premises:`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `      - rule_conduct(A,C)`
- **1617** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: _(none)_
  - after: `      - case(A)`

### rule

- **1618** [delete] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: `  - id: rule`
  - after: _(none)_
- **1619** [delete] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: `    meta:`
  - after: _(none)_
- **1620** [delete] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: `      title: Argument From Rules - From Rules`
  - after: _(none)_
- **1621** [delete] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: `      source: >`
  - after: _(none)_
- **1622** [delete] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: `             Peter Jan Schellens and Menno De Jong, "Argumentation Schemes in Persuasive  Brochures.`
  - after: _(none)_
- **1623** [delete] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: `             "Argumentation 18, 2004, p. 311.`
  - after: _(none)_
- **1624** [delete] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: `    variables: [E,A,C] `
  - after: _(none)_
- **1625** [delete] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: `    conclusions:`
  - after: _(none)_
- **1626** [delete] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: `      - evaluation_justified(E,C)`
  - after: _(none)_
- **1627** [delete] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: `    premises:`
  - after: _(none)_
- **1628** [delete] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: `      - evaluation(A,E,C)`
  - after: _(none)_
- **1629** [delete] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))
  - before: `      - case(A)`
  - after: _(none)_

### regulative_rule

- **1641** [insert after] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D105: the regulative rule names its addressee, addressee_of(A,X), and scopes its excuse to the agent and the act, excuse_or_overriding_duty(A,X), as the schemes library has them; the 0-ary excuse goes
  - before: _(none)_
  - after: `      - addressee_of(A,X)`
- **1643** · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D105: the regulative rule names its addressee, addressee_of(A,X), and scopes its excuse to the agent and the act, excuse_or_overriding_duty(A,X), as the schemes library has them; the 0-ary excuse goes
  - before: `      - excuse`
  - after: `      - excuse_or_overriding_duty(A,X)`

### exeptional → exceptional

- **1645** · typo · scheme id 'exeptional'
  - before: `  - id: exeptional`
  - after: `  - id: exceptional`

### exceptional

- **1650** · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); point (e): the exceptional case's source is Walton 1995, p. 147, where the scheme is; p. 148 holds the argument from precedent
  - before: `             Tuscaloosa and London: University of Alabama Press, 1995, p. 148.`
  - after: `             Tuscaloosa and London: University of Alabama Press, 1995, p. 147.`
- **1651** · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D104: the exceptional case names its rule R and its case X (choice (C1): every formula names R, and every one but the general major premise names X); exception_backed(R,X), 56/CQ2 presumed, replaces the duplicate case_exception(A)
  - before: `    variables: [A,X]`
  - after: `    variables: [R,X]`
- **1653** · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D104: the exceptional case names its rule R and its case X (choice (C1): every formula names R, and every one but the general major premise names X); exception_backed(R,X), 56/CQ2 presumed, replaces the duplicate case_exception(A)
  - before: `      - rule_waived(A)`
  - after: `      - rule_waived(R,X)`
- **1655** · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D104: the exceptional case names its rule R and its case X (choice (C1): every formula names R, and every one but the general major premise names X); exception_backed(R,X), 56/CQ2 presumed, replaces the duplicate case_exception(A)
  - before: `      - rule_can_waived(X)`
  - after: `      - waivable_for_exceptions(R)`
- **1656** · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D104: the exceptional case names its rule R and its case X (choice (C1): every formula names R, and every one but the general major premise names X); exception_backed(R,X), 56/CQ2 presumed, replaces the duplicate case_exception(A)
  - before: `      - case_exception(A)`
  - after: `      - case_exception(R,X)`
- **1658** · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D104: the exceptional case names its rule R and its case X (choice (C1): every formula names R, and every one but the general major premise names X); exception_backed(R,X), 56/CQ2 presumed, replaces the duplicate case_exception(A)
  - before: `      - case_exception(A)`
  - after: `      - exception_backed(R,X)`

### bridge_from_exceptional_case

- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `  - id: bridge_from_exceptional_case`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `    meta:`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `      title: From an Exceptional Case to the Established Rule's Exception (bridge)`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `      source: >`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `        WAG's bridge (decisions D108 and D024): when an established rule R can be waived for a case X (the argument`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `        for an exceptional case, compendium entry 56, p. 344), the waiver takes effect (the rule's own terms except`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `        the case, or the waiver has been granted) and C is the conclusion about X, an exceptional case defeats R in`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `        its application to C, the exception rule_exception_or_excuse(R,C) that the argument from an established`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `        rule takes for its third question (55.1, p. 343). Walton (A Pragmatic Theory of Fallacy, 1995, p. 147)`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `        presents the exceptional case as the critic's reply to that question, and so does the book itself (pp.`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `        71-72), where the scheme for it follows the established rule's third question. Not in the compendium.`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `    variables: [R,X,C]`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `    conclusions:`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `      - rule_exception_or_excuse(R,C)`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `    premises:`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `      - rule_waived(R,X)`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `      - waiver_takes_effect(R,X)`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: `      - case_of(C,X)`
- **1659** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D108: from the exceptional case to the established rule's exception, a bridge with three premises (choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)
  - before: _(none)_
  - after: _(none)_

### memory

- **1699** · typo · misspelled predicate
  - before: `      - reasonable_belive(M)`
  - after: `      - reasonable_believe(M)`

### abduction

- **1703** [insert after] · typo · title missing: abduction, upstream Carneades' abduction (an observation S, a theory T that explains S and contains the hypothesis H; a more coherent explanation of S its exception), had no meta block, so a reader saw its id alone, and it shares its one book link, the compendium's 31.1 (p. 329, partial), with abductive_backward ('Abductive Argumentation Scheme - Backward Argumentation Scheme'). Its title is the name of entry 31, the family both belong to, 'Abductive Argumentation Scheme', with a marker of our own, '(Carneades' form)': the scheme is upstream Carneades' formalization, the example it comes from (carneades-4/examples/AGs/YAML/abduction.yml, 'Abduction Argumentation Scheme'), where abductive_backward follows the book's 31.1; its source cites 31.1's page, as that example cites the book; corrected by D154's change (change 4), between wave 1 and wave 2, since a title reaches the annotator's system prompt and every menu of schemes (the workspace's CATALOGUE-ERRATA.md, sections 10 and 11)
  - before: _(none)_
  - after: `    meta:`
- **1703** [insert after] · typo · title missing: abduction, upstream Carneades' abduction (an observation S, a theory T that explains S and contains the hypothesis H; a more coherent explanation of S its exception), had no meta block, so a reader saw its id alone, and it shares its one book link, the compendium's 31.1 (p. 329, partial), with abductive_backward ('Abductive Argumentation Scheme - Backward Argumentation Scheme'). Its title is the name of entry 31, the family both belong to, 'Abductive Argumentation Scheme', with a marker of our own, '(Carneades' form)': the scheme is upstream Carneades' formalization, the example it comes from (carneades-4/examples/AGs/YAML/abduction.yml, 'Abduction Argumentation Scheme'), where abductive_backward follows the book's 31.1; its source cites 31.1's page, as that example cites the book; corrected by D154's change (change 4), between wave 1 and wave 2, since a title reaches the annotator's system prompt and every menu of schemes (the workspace's CATALOGUE-ERRATA.md, sections 10 and 11)
  - before: _(none)_
  - after: `      title: Abductive Argumentation Scheme (Carneades' form)`
- **1703** [insert after] · typo · title missing: abduction, upstream Carneades' abduction (an observation S, a theory T that explains S and contains the hypothesis H; a more coherent explanation of S its exception), had no meta block, so a reader saw its id alone, and it shares its one book link, the compendium's 31.1 (p. 329, partial), with abductive_backward ('Abductive Argumentation Scheme - Backward Argumentation Scheme'). Its title is the name of entry 31, the family both belong to, 'Abductive Argumentation Scheme', with a marker of our own, '(Carneades' form)': the scheme is upstream Carneades' formalization, the example it comes from (carneades-4/examples/AGs/YAML/abduction.yml, 'Abduction Argumentation Scheme'), where abductive_backward follows the book's 31.1; its source cites 31.1's page, as that example cites the book; corrected by D154's change (change 4), between wave 1 and wave 2, since a title reaches the annotator's system prompt and every menu of schemes (the workspace's CATALOGUE-ERRATA.md, sections 10 and 11)
  - before: _(none)_
  - after: `      source: >`
- **1703** [insert after] · typo · title missing: abduction, upstream Carneades' abduction (an observation S, a theory T that explains S and contains the hypothesis H; a more coherent explanation of S its exception), had no meta block, so a reader saw its id alone, and it shares its one book link, the compendium's 31.1 (p. 329, partial), with abductive_backward ('Abductive Argumentation Scheme - Backward Argumentation Scheme'). Its title is the name of entry 31, the family both belong to, 'Abductive Argumentation Scheme', with a marker of our own, '(Carneades' form)': the scheme is upstream Carneades' formalization, the example it comes from (carneades-4/examples/AGs/YAML/abduction.yml, 'Abduction Argumentation Scheme'), where abductive_backward follows the book's 31.1; its source cites 31.1's page, as that example cites the book; corrected by D154's change (change 4), between wave 1 and wave 2, since a title reaches the annotator's system prompt and every menu of schemes (the workspace's CATALOGUE-ERRATA.md, sections 10 and 11)
  - before: _(none)_
  - after: `              Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008).`
- **1703** [insert after] · typo · title missing: abduction, upstream Carneades' abduction (an observation S, a theory T that explains S and contains the hypothesis H; a more coherent explanation of S its exception), had no meta block, so a reader saw its id alone, and it shares its one book link, the compendium's 31.1 (p. 329, partial), with abductive_backward ('Abductive Argumentation Scheme - Backward Argumentation Scheme'). Its title is the name of entry 31, the family both belong to, 'Abductive Argumentation Scheme', with a marker of our own, '(Carneades' form)': the scheme is upstream Carneades' formalization, the example it comes from (carneades-4/examples/AGs/YAML/abduction.yml, 'Abduction Argumentation Scheme'), where abductive_backward follows the book's 31.1; its source cites 31.1's page, as that example cites the book; corrected by D154's change (change 4), between wave 1 and wave 2, since a title reaches the annotator's system prompt and every menu of schemes (the workspace's CATALOGUE-ERRATA.md, sections 10 and 11)
  - before: _(none)_
  - after: `              Argumentation Schemes. Cambridge University Press, p. 329.`

### analogy

- **1719** · repair — owner decision · D001 (audit N12): the single proposition A made the premise assert the target's claim of the source case, false whenever the two claims differ; now a claim in each case (P1, P2) joined by corresponds(P1,P2), similarity between the two cases, and a difference exception that tells against the claim carried over and names it. The book's CQ3, a case like the source in which the claim failed, is a counter-analogy that rebuts, so more_on_point goes. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: `    variables: [A,C]`
  - after: `    variables: [P1,P2,C1,C2]`
- **1720** · repair — owner decision · D001 (audit N12): the single proposition A made the premise assert the target's claim of the source case, false whenever the two claims differ; now a claim in each case (P1, P2) joined by corresponds(P1,P2), similarity between the two cases, and a difference exception that tells against the claim carried over and names it. The book's CQ3, a case like the source in which the claim failed, is a counter-analogy that rebuts, so more_on_point goes. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: `    conclusions: [A]`
  - after: `    conclusions: [P2]`
- **1722** · repair — owner decision · D001 (audit N12): the single proposition A made the premise assert the target's claim of the source case, false whenever the two claims differ; now a claim in each case (P1, P2) joined by corresponds(P1,P2), similarity between the two cases, and a difference exception that tells against the claim carried over and names it. The book's CQ3, a case like the source in which the claim failed, is a counter-analogy that rebuts, so more_on_point goes. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: `      - similar_case(C)`
  - after: `      - similar_to(C1,C2)`
- **1723** · repair — owner decision · D001 (audit N12): the single proposition A made the premise assert the target's claim of the source case, false whenever the two claims differ; now a claim in each case (P1, P2) joined by corresponds(P1,P2), similarity between the two cases, and a difference exception that tells against the claim carried over and names it. The book's CQ3, a case like the source in which the claim failed, is a counter-analogy that rebuts, so more_on_point goes. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: `      - in_case(A,C)`
  - after: `      - in_case(P1,C1)`
- **1723** [insert after] · repair — owner decision · D001 (audit N12): the single proposition A made the premise assert the target's claim of the source case, false whenever the two claims differ; now a claim in each case (P1, P2) joined by corresponds(P1,P2), similarity between the two cases, and a difference exception that tells against the claim carried over and names it. The book's CQ3, a case like the source in which the claim failed, is a counter-analogy that rebuts, so more_on_point goes. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: _(none)_
  - after: `      - corresponds(P1,P2)`
- **1725** · repair — owner decision · D001 (audit N12): the single proposition A made the premise assert the target's claim of the source case, false whenever the two claims differ; now a claim in each case (P1, P2) joined by corresponds(P1,P2), similarity between the two cases, and a difference exception that tells against the claim carried over and names it. The book's CQ3, a case like the source in which the claim failed, is a counter-analogy that rebuts, so more_on_point goes. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: `      - relevant_differences(C)`
  - after: `      - difference_against(C1,C2,P2)`
- **1726** [delete] · repair — owner decision · D001 (audit N12): the single proposition A made the premise assert the target's claim of the source case, false whenever the two claims differ; now a claim in each case (P1, P2) joined by corresponds(P1,P2), similarity between the two cases, and a difference exception that tells against the claim carried over and names it. The book's CQ3, a case like the source in which the claim failed, is a counter-analogy that rebuts, so more_on_point goes. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)
  - before: `      - more_on_point(A,C)`
  - after: _(none)_

### cause_to_effect

- **1740** [insert after] · repair — owner decision · D040: cause_to_effect cites the book's entry 28 (p. 328) and the reference it prints, as cause_to_effect_modal cites the reference. Decided under the owner's standing rule of 2026-11-22 (proposal D040-D071-D097)
  - before: _(none)_
  - after: `      source: >`
- **1740** [insert after] · repair — owner decision · D040: cause_to_effect cites the book's entry 28 (p. 328) and the reference it prints, as cause_to_effect_modal cites the reference. Decided under the owner's standing rule of 2026-11-22 (proposal D040-D071-D097)
  - before: _(none)_
  - after: `              Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes.`
- **1740** [insert after] · repair — owner decision · D040: cause_to_effect cites the book's entry 28 (p. 328) and the reference it prints, as cause_to_effect_modal cites the reference. Decided under the owner's standing rule of 2026-11-22 (proposal D040-D071-D097)
  - before: _(none)_
  - after: `              Cambridge University Press, p. 328 (scheme 28), citing Douglas Walton, A Pragmatic Theory of`
- **1740** [insert after] · repair — owner decision · D040: cause_to_effect cites the book's entry 28 (p. 328) and the reference it prints, as cause_to_effect_modal cites the reference. Decided under the owner's standing rule of 2026-11-22 (proposal D040-D071-D097)
  - before: _(none)_
  - after: `              Fallacy. Tuscaloosa and London: University of Alabama Press, 1995, pp. 140-141.`
- **1748** · repair — owner decision · D071, D097: the exception named only the cause, so an answer that something blocks one effect of a cause undercut every causal step from that cause (the engine test of proposal D055-D059's second review, 2026-11-22; the first gold's G2, 2026-11-27); now interference(E1,E2), as the book's 28/CQ3 is about the effect in the case at hand. Decided under the owner's standing rule of 2026-11-22 and by the owner on 2026-11-27 (proposal D040-D071-D097)
  - before: `      - interference(E1)`
  - after: `      - interference(E1,E2)`

### cause_to_effect_modal

- **1749** [insert after] · addition — owner decision · audit N8: compendium 28's weak reading (the cause occurs or might occur; the effect might occur), which cause_to_effect does not formalize; written for WAG by the owner's decision of 2026-10-22, with cause_to_effect's causal premise and exception, and may_occur for the cause and the effect, so that hypothetical steps chain
  - before: _(none)_
  - after: `  - id: cause_to_effect_modal`
- **1749** [insert after] · addition — owner decision · audit N8: compendium 28's weak reading (the cause occurs or might occur; the effect might occur), which cause_to_effect does not formalize; written for WAG by the owner's decision of 2026-10-22, with cause_to_effect's causal premise and exception, and may_occur for the cause and the effect, so that hypothetical steps chain
  - before: _(none)_
  - after: `    meta:`
- **1749** [insert after] · addition — owner decision · audit N8: compendium 28's weak reading (the cause occurs or might occur; the effect might occur), which cause_to_effect does not formalize; written for WAG by the owner's decision of 2026-10-22, with cause_to_effect's causal premise and exception, and may_occur for the cause and the effect, so that hypothetical steps chain
  - before: _(none)_
  - after: `      title: Argument from Cause to Effect - Modal Form`
- **1749** [insert after] · addition — owner decision · audit N8: compendium 28's weak reading (the cause occurs or might occur; the effect might occur), which cause_to_effect does not formalize; written for WAG by the owner's decision of 2026-10-22, with cause_to_effect's causal premise and exception, and may_occur for the cause and the effect, so that hypothetical steps chain
  - before: _(none)_
  - after: `      source: >`
- **1749** [insert after] · addition — owner decision · audit N8: compendium 28's weak reading (the cause occurs or might occur; the effect might occur), which cause_to_effect does not formalize; written for WAG by the owner's decision of 2026-10-22, with cause_to_effect's causal premise and exception, and may_occur for the cause and the effect, so that hypothetical steps chain
  - before: _(none)_
  - after: `             Douglas Walton, A Pragmatic Theory of Fallacy. Tuscaloosa and London: University of Alabama Press,`
- **1749** [insert after] · addition — owner decision · audit N8: compendium 28's weak reading (the cause occurs or might occur; the effect might occur), which cause_to_effect does not formalize; written for WAG by the owner's decision of 2026-10-22, with cause_to_effect's causal premise and exception, and may_occur for the cause and the effect, so that hypothetical steps chain
  - before: _(none)_
  - after: `             1995, pp. 140-141.`
- **1749** [insert after] · addition — owner decision · audit N8: compendium 28's weak reading (the cause occurs or might occur; the effect might occur), which cause_to_effect does not formalize; written for WAG by the owner's decision of 2026-10-22, with cause_to_effect's causal premise and exception, and may_occur for the cause and the effect, so that hypothetical steps chain
  - before: _(none)_
  - after: `    variables: [E1,E2]`
- **1749** [insert after] · addition — owner decision · audit N8: compendium 28's weak reading (the cause occurs or might occur; the effect might occur), which cause_to_effect does not formalize; written for WAG by the owner's decision of 2026-10-22, with cause_to_effect's causal premise and exception, and may_occur for the cause and the effect, so that hypothetical steps chain
  - before: _(none)_
  - after: `    conclusions:`
- **1749** [insert after] · addition — owner decision · audit N8: compendium 28's weak reading (the cause occurs or might occur; the effect might occur), which cause_to_effect does not formalize; written for WAG by the owner's decision of 2026-10-22, with cause_to_effect's causal premise and exception, and may_occur for the cause and the effect, so that hypothetical steps chain
  - before: _(none)_
  - after: `      - may_occur(E2)`
- **1749** [insert after] · addition — owner decision · audit N8: compendium 28's weak reading (the cause occurs or might occur; the effect might occur), which cause_to_effect does not formalize; written for WAG by the owner's decision of 2026-10-22, with cause_to_effect's causal premise and exception, and may_occur for the cause and the effect, so that hypothetical steps chain
  - before: _(none)_
  - after: `    premises:`
- **1749** [insert after] · addition — owner decision · audit N8: compendium 28's weak reading (the cause occurs or might occur; the effect might occur), which cause_to_effect does not formalize; written for WAG by the owner's decision of 2026-10-22, with cause_to_effect's causal premise and exception, and may_occur for the cause and the effect, so that hypothetical steps chain
  - before: _(none)_
  - after: `      - may_occur(E1)`
- **1749** [insert after] · addition — owner decision · audit N8: compendium 28's weak reading (the cause occurs or might occur; the effect might occur), which cause_to_effect does not formalize; written for WAG by the owner's decision of 2026-10-22, with cause_to_effect's causal premise and exception, and may_occur for the cause and the effect, so that hypothetical steps chain
  - before: _(none)_
  - after: `      - causes(E1,E2)`
- **1749** [insert after] · addition — owner decision · audit N8: compendium 28's weak reading (the cause occurs or might occur; the effect might occur), which cause_to_effect does not formalize; written for WAG by the owner's decision of 2026-10-22, with cause_to_effect's causal premise and exception, and may_occur for the cause and the effect, so that hypothetical steps chain
  - before: _(none)_
  - after: `    exceptions:`
- **1749** [insert after] · addition — owner decision · audit N8: compendium 28's weak reading (the cause occurs or might occur; the effect might occur), which cause_to_effect does not formalize; written for WAG by the owner's decision of 2026-10-22, with cause_to_effect's causal premise and exception, and may_occur for the cause and the effect, so that hypothetical steps chain
  - before: _(none)_
  - after: `      - interference(E1)`
- **1749** [insert after] · addition — owner decision · audit N8: compendium 28's weak reading (the cause occurs or might occur; the effect might occur), which cause_to_effect does not formalize; written for WAG by the owner's decision of 2026-10-22, with cause_to_effect's causal premise and exception, and may_occur for the cause and the effect, so that hypothetical steps chain
  - before: _(none)_
  - after: _(none)_
- **1749** · repair — owner decision · D071, D097: the exception named only the cause, so an answer that something blocks one effect of a cause undercut every causal step from that cause (the engine test of proposal D055-D059's second review, 2026-11-22; the first gold's G2, 2026-11-27); now interference(E1,E2), as the book's 28/CQ3 is about the effect in the case at hand. Decided under the owner's standing rule of 2026-11-22 and by the owner on 2026-11-27 (proposal D040-D071-D097)
  - before: `
  - id: cause_to_effect_modal
    meta:
      title: Argument from Cause to Effect - Modal Form
      source: >
             Douglas Walton, A Pragmatic Theory of Fallacy. Tuscaloosa and London: University of Alabama Press,
             1995, pp. 140-141.
    variables: [E1,E2]
    conclusions:
      - may_occur(E2)
    premises:
      - may_occur(E1)
      - causes(E1,E2)
    exceptions:
      - interference(E1)
`
  - after: `
  - id: cause_to_effect_modal
    meta:
      title: Argument from Cause to Effect - Modal Form
      source: >
             Douglas Walton, A Pragmatic Theory of Fallacy. Tuscaloosa and London: University of Alabama Press,
             1995, pp. 140-141.
    variables: [E1,E2]
    conclusions:
      - may_occur(E2)
    premises:
      - may_occur(E1)
      - causes(E1,E2)
    exceptions:
      - interference(E1,E2)
`

### correlation_to_cause

- **1762** · repair — owner decision · change 6, proposal D186: D018: the target of correlation's second question (29/CQ2, any reason to think the correlation is more than a coincidence) is widened from explanatory_theory(E1,E2), a theory of how E1 causes E2, which is one such reason, to more_than_coincidence(E1,E2), a predicate of its own, an assumption still (the developer's note F7, after Walton, Reed and Macagno 2008, p. 329, and Walton 1995, p. 142); links.json records the migration. explanatory_theory/2 is kept as an orphan
  - before: `      - explanatory_theory(E1,E2)`
  - after: `      - more_than_coincidence(E1,E2)`

### defeasible_modus_ponens

- **1803** · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D020: its rule premise is defeasibly_implies(A,B), which walton.yml had unused, not the strict implies(A,B)
  - before: `      - implies(A,B)`
  - after: `      - defeasibly_implies(A,B)`
- **1805** [insert after] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D019: defeasible modus ponens gets an exception for the case at hand, which names the rule's two ends
  - before: _(none)_
  - after: `    exceptions:`
- **1805** [insert after] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D019: defeasible modus ponens gets an exception for the case at hand, which names the rule's two ends
  - before: _(none)_
  - after: `      - rule_excepted(A,B)`

### established_rule

- **1819** [insert after] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D024: the established rule's exceptions, a conflicting or overriding rule (55.1 CQ2) and an exceptional case or excuse (55.1 CQ3), each scoped to the rule R and the conclusion C, as the schemes library has them
  - before: _(none)_
  - after: `    exceptions:`
- **1819** [insert after] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D024: the established rule's exceptions, a conflicting or overriding rule (55.1 CQ2) and an exceptional case or excuse (55.1 CQ3), each scoped to the rule R and the conclusion C, as the schemes library has them
  - before: _(none)_
  - after: `      - conflicting_or_overriding_rule(R,C)`
- **1819** [insert after] · repair — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D024: the established rule's exceptions, a conflicting or overriding rule (55.1 CQ2) and an exceptional case or excuse (55.1 CQ3), each scoped to the rule R and the conclusion C, as the schemes library has them
  - before: _(none)_
  - after: `      - rule_exception_or_excuse(R,C)`

### established_rule_actor

- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: `  - id: established_rule_actor`
- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: `    meta:`
- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: `      title: Argument from an Established Rule - Actor and Action Form`
- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: `      source: >`
- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: `        Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes. Cambridge University`
- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: `        Press, ch. 9, entry 55.1, p. 343. As the schemes library has it (decision D025): the case, the rule, the`
- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: `        agent and the action type the entry names.`
- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: `    variables: [C,R,P,A]`
- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: `    conclusions:`
- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: `      - must_do(P,A)`
- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: `    premises:`
- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: `      - established_action_rule(C,R,P,A)`
- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: `      - established_action_warrant(C,R,P,A)`
- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: `    exceptions:`
- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: `      - conflicting_action_rule(C,R,P,A)`
- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: `      - action_rule_excuse(C,R,P,A)`
- **1820** [insert after] · addition — owner decision · the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28); D025: the established rule's actor and action form, beside the generic form, as the schemes library's established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate
  - before: _(none)_
  - after: _(none)_

### negative_consequences

- **1896** [insert after] · addition — owner decision · the book's 33/CQ3 (other, opposite consequences) applies to 33.1-33.4; walton.yml had its formula, the exception other_consequences, only in negative_consequences_prudential
  - before: _(none)_
  - after: `    exceptions:`
- **1896** [insert after] · addition — owner decision · the book's 33/CQ3 (other, opposite consequences) applies to 33.1-33.4; walton.yml had its formula, the exception other_consequences, only in negative_consequences_prudential
  - before: _(none)_
  - after: `      - other_consequences(A)`
- **1896** · repair — owner decision · D055: the exception other_consequences(A), shared by the arguments for and against A, let one argument that opposite consequences outweigh defeat every consequence argument about A on both sides; now an exception on the scheme's own side that names the consequence it cites, so that it defeats only the argument it is about. Owner decision of 2026-10-23 (proposal D055-D059, version 5)
  - before: `      - bad(G)
    exceptions:
      - other_consequences(A)`
  - after: `      - bad(G)
    exceptions:
      - good_outweighs(A,G)`
- **1896** [insert after] · repair — owner decision · D065: the consequence schemes gain too_slight(A,G) (how serious), neutral as to polarity (D053, declared by the owner), and the bearer exception of their side (on whom), a sided flip. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - too_slight(A,G)`
- **1896** [insert after] · repair — owner decision · D065: the consequence schemes gain too_slight(A,G) (how serious), neutral as to polarity (D053, declared by the owner), and the bearer exception of their side (on whom), a sided flip. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - harm_discounted_by_bearer(A,G)`
- **1896** [insert after] · repair — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - net_benefit(A)`

### negative_consequences_reasoning

- **1897** [insert after] · addition — owner decision · compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the master; added under a new id by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `  - id: negative_consequences_reasoning`
- **1897** [insert after] · addition — owner decision · compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the master; added under a new id by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `    meta:`
- **1897** [insert after] · addition — owner decision · compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the master; added under a new id by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `      title: Argument From Consequences - Reasoning From Negative Consequences`
- **1897** [insert after] · addition — owner decision · compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the master; added under a new id by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `      source: >`
- **1897** [insert after] · addition — owner decision · compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the master; added under a new id by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `             Douglas Walton, A Pragmatic Theory of Fallacy.`
- **1897** [insert after] · addition — owner decision · compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the master; added under a new id by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `             Tuscaloosa and London: University of Alabama Press, 1995. pp. 155-156.`
- **1897** [insert after] · addition — owner decision · compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the master; added under a new id by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `             Douglas Walton, Scare Tactics. Dordrecht: Kluwer, 2000, p. 123.`
- **1897** [insert after] · addition — owner decision · compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the master; added under a new id by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `    variables: [A,B]`
- **1897** [insert after] · addition — owner decision · compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the master; added under a new id by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `    conclusions:`
- **1897** [insert after] · addition — owner decision · compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the master; added under a new id by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `      - ¬should_be_performed(A)`
- **1897** [insert after] · addition — owner decision · compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the master; added under a new id by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `    premises:`
- **1897** [insert after] · addition — owner decision · compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the master; added under a new id by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `      - agent_bring_about(A,B)`
- **1897** [insert after] · addition — owner decision · compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the master; added under a new id by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `      - bad_for_goals(B)`
- **1897** [insert after] · addition — owner decision · compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the master; added under a new id by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `    exceptions:`
- **1897** [insert after] · addition — owner decision · compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the master; added under a new id by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `      - other_consequences(A)`
- **1897** [insert after] · addition — owner decision · compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the master; added under a new id by the owner's decision of 2026-10-22
  - before: _(none)_
  - after: `      `
- **1897** · repair — owner decision · D055: the exception other_consequences(A), shared by the arguments for and against A, let one argument that opposite consequences outweigh defeat every consequence argument about A on both sides; now an exception on the scheme's own side that names the consequence it cites, so that it defeats only the argument it is about. Owner decision of 2026-10-23 (proposal D055-D059, version 5)
  - before: `      
  - id: negative_consequences_reasoning
    meta:
      title: Argument From Consequences - Reasoning From Negative Consequences
      source: >
             Douglas Walton, A Pragmatic Theory of Fallacy.
             Tuscaloosa and London: University of Alabama Press, 1995. pp. 155-156.
             Douglas Walton, Scare Tactics. Dordrecht: Kluwer, 2000, p. 123.
    variables: [A,B]
    conclusions:
      - ¬should_be_performed(A)
    premises:
      - agent_bring_about(A,B)
      - bad_for_goals(B)
    exceptions:
      - other_consequences(A)
      `
  - after: `      
  - id: negative_consequences_reasoning
    meta:
      title: Argument From Consequences - Reasoning From Negative Consequences
      source: >
             Douglas Walton, A Pragmatic Theory of Fallacy.
             Tuscaloosa and London: University of Alabama Press, 1995. pp. 155-156.
             Douglas Walton, Scare Tactics. Dordrecht: Kluwer, 2000, p. 123.
    variables: [A,B]
    conclusions:
      - ¬should_be_performed(A)
    premises:
      - agent_bring_about(A,B)
      - bad_for_goals(B)
    exceptions:
      - good_outweighs(A,B)
      `

### position_to_know

- **1911** [insert after] · repair — owner decision · change 6, proposal D186: D010: position_to_know gets an exception for a source who is sincere but not reliable on the claim, scoped to the claim's domain, beside dishonest(W): the book's question 1/CQ2 asks whether the source is honest and reliable
  - before: _(none)_
  - after: `      - unreliable_in_domain(W,D)`

### positive_consequences

- **1925** [insert after] · addition — owner decision · the book's 33/CQ3 (other, opposite consequences) applies to 33.1-33.4; walton.yml had its formula, the exception other_consequences, only in negative_consequences_prudential
  - before: _(none)_
  - after: `    exceptions:`
- **1925** [insert after] · addition — owner decision · the book's 33/CQ3 (other, opposite consequences) applies to 33.1-33.4; walton.yml had its formula, the exception other_consequences, only in negative_consequences_prudential
  - before: _(none)_
  - after: `      - other_consequences(A)`
- **1925** · repair — owner decision · D055: the exception other_consequences(A), shared by the arguments for and against A, let one argument that opposite consequences outweigh defeat every consequence argument about A on both sides; now an exception on the scheme's own side that names the consequence it cites, so that it defeats only the argument it is about. Owner decision of 2026-10-23 (proposal D055-D059, version 5)
  - before: `      - good(G)
    exceptions:
      - other_consequences(A)`
  - after: `      - good(G)
    exceptions:
      - bad_outweighs(A,G)`
- **1925** [insert after] · repair — owner decision · D065: the consequence schemes gain too_slight(A,G) (how serious), neutral as to polarity (D053, declared by the owner), and the bearer exception of their side (on whom), a sided flip. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - too_slight(A,G)`
- **1925** [insert after] · repair — owner decision · D065: the consequence schemes gain too_slight(A,G) (how serious), neutral as to polarity (D053, declared by the owner), and the bearer exception of their side (on whom), a sided flip. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - gain_discounted_by_bearer(A,G)`
- **1925** [insert after] · repair — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - better_alternative(A,G)`
- **1925** [insert after] · repair — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - net_cost(A)`

### bad_outweighs_good

- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `  - id: bad_outweighs_good`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `    meta:`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      title: Weighing a Bad Consequence against a Good One`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      source: >`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `        WAG's answer scheme (decisions D064 and D075; candidate C003, docs/candidates.md),`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `        after Walton's comparative weighing of good and bad consequences: Douglas Walton,`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `        The New Dialectic: Conversational Contexts of Argument. University of Toronto Press,`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `        1998, pp. 159, 170. Not in the compendium.`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `    variables: [A,H,G]`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `    conclusions:`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - bad_outweighs(A,G)`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `    premises:`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - brings_about(A,H)`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - bad(H)`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - matters_more(H,G)`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: _(none)_

### good_outweighs_bad

- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `  - id: good_outweighs_bad`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `    meta:`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      title: Weighing a Good Consequence against a Bad One`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      source: >`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `        WAG's answer scheme (decisions D064 and D075; candidate C003, docs/candidates.md),`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `        after Walton's comparative weighing of good and bad consequences: Douglas Walton,`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `        The New Dialectic: Conversational Contexts of Argument. University of Toronto Press,`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `        1998, pp. 159, 170. Not in the compendium.`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `    variables: [A,H,G]`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `    conclusions:`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - good_outweighs(A,G)`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `    premises:`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - brings_about(A,H)`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - good(H)`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - matters_more(H,G)`
- **1926** [insert after] · addition — owner decision · D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that outweighs. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: _(none)_

### positive_consequences_modal

- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `  - id: positive_consequences_modal`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    meta:`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      title: Argument from Possible Positive Consequences`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      source: >`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `        WAG's modal variant of the argument from positive consequences (decision D008), after Douglas`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `        Walton, A Pragmatic Theory of Fallacy, The University of Alabama Press, Tuscaloosa and London, 1995,`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `        pp. 155-156, and the questions on consequences in Walton, Reed and Macagno, Argumentation Schemes,`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `        2008, pp. 332-333, which allow that a consequence will, may or must occur.`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    variables: [A,G]`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    conclusions:`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - may_be_worth_performing(A,G)`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    premises:`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - may_bring_about(A,G)`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - good(G)`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    exceptions:`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - bad_outweighs(A,G)`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - too_slight(A,G)`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - gain_discounted_by_bearer(A,G)`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: _(none)_

### negative_consequences_modal

- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `  - id: negative_consequences_modal`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    meta:`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      title: Argument from Possible Negative Consequences`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      source: >`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `        WAG's modal variant of the argument from negative consequences (decision D008), after Douglas`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `        Walton, A Pragmatic Theory of Fallacy, The University of Alabama Press, Tuscaloosa and London, 1995,`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `        pp. 155-156, and the questions on consequences in Walton, Reed and Macagno, Argumentation Schemes,`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `        2008, pp. 332-333, which allow that a consequence will, may or must occur.`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    variables: [A,G]`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    conclusions:`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - may_be_unwise_to_perform(A,G)`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    premises:`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - may_bring_about(A,G)`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - bad(G)`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    exceptions:`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - good_outweighs(A,G)`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - too_slight(A,G)`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - harm_discounted_by_bearer(A,G)`
- **1926** [insert after] · addition — owner decision · D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps the modality in its premise and its conclusion, which names the consequence, and meets the thesis only through its bridge. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: _(none)_

### bridge_from_possible_good

- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `  - id: bridge_from_possible_good`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    meta:`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      title: From a Possible Good Consequence to the Action (bridge)`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      source: >`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `        WAG's bridge (decision D008, refined 2026-11-25), on the pattern of decisions D011 and D063: an`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `        explicit warrant, with a premise its arguer supports and an exception of its own, from the modal`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `        conclusion of positive_consequences_modal to the recommendation. Not in the compendium.`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    variables: [A,G]`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    conclusions:`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - should_be_performed(A)`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    premises:`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - may_be_worth_performing(A,G)`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - matters_to_decision(A,G)`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    exceptions:`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - worth_finding_out_first(A,G)`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: _(none)_

### bridge_from_possible_harm

- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `  - id: bridge_from_possible_harm`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    meta:`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      title: From a Possible Bad Consequence to Not Acting (bridge)`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      source: >`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `        WAG's bridge (decision D008, refined 2026-11-25), on the pattern of decisions D011 and D063: an`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `        explicit warrant, with a premise its arguer supports and an exception of its own, from the modal`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `        conclusion of negative_consequences_modal to the rejection. Not in the compendium.`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    variables: [A,G]`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    conclusions:`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - ¬should_be_performed(A)`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    premises:`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - may_be_unwise_to_perform(A,G)`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - matters_to_decision(A,G)`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    exceptions:`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - worth_finding_out_first(A,G)`
- **1926** [insert after] · addition — owner decision · D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth finding out first), both naming A and G; an entry condition, not a weight. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: _(none)_

### harm_reduction

- **1926** [insert after] · addition — owner decision · D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm overall would not fall. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `  - id: harm_reduction`
- **1926** [insert after] · addition — owner decision · D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm overall would not fall. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    meta:`
- **1926** [insert after] · addition — owner decision · D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm overall would not fall. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      title: Argument from What Happens Anyway (harm reduction)`
- **1926** [insert after] · addition — owner decision · D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm overall would not fall. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      source: >`
- **1926** [insert after] · addition — owner decision · D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm overall would not fall. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `        WAG's scheme (decision D072, refined 2026-11-25; candidate C022), not in the compendium: an outcome`
- **1926** [insert after] · addition — owner decision · D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm overall would not fall. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `        that happens whether or not the action is done, made less harmful each time by the action.`
- **1926** [insert after] · addition — owner decision · D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm overall would not fall. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    variables: [A,E]`
- **1926** [insert after] · addition — owner decision · D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm overall would not fall. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    conclusions:`
- **1926** [insert after] · addition — owner decision · D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm overall would not fall. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - should_be_performed(A)`
- **1926** [insert after] · addition — owner decision · D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm overall would not fall. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    premises:`
- **1926** [insert after] · addition — owner decision · D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm overall would not fall. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - happens_anyway(A,E)`
- **1926** [insert after] · addition — owner decision · D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm overall would not fall. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - less_harmful_per_occurrence(A,E)`
- **1926** [insert after] · addition — owner decision · D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm overall would not fall. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `    exceptions:`
- **1926** [insert after] · addition — owner decision · D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm overall would not fall. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - preventable_otherwise(A,E)`
- **1926** [insert after] · addition — owner decision · D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm overall would not fall. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: `      - no_net_reduction(A,E)`
- **1926** [insert after] · addition — owner decision · D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm overall would not fall. Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (proposal D008-D074, version 5)
  - before: _(none)_
  - after: _(none)_

### finding_out_first

- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `  - id: finding_out_first`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `    meta:`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `      title: Argument for Finding Out First`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `      source: >`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `        WAG's answer scheme (decision D095 (3), 2026-11-26), on the owner's declaration under D053`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `        (2026-11-25) of the bridges' exception worth_finding_out_first(A,G): it concludes the exception`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `        from the conditions the declaration names. Not in the compendium. After Douglas Walton, The New`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `        Dialectic: Conversational Contexts of Argument, University of Toronto Press, Toronto, 1998, p. 203`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `        (a shift to information-seeking within a critical discussion), and Douglas Walton, Fundamentals of`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `        Critical Argumentation, Cambridge University Press, Cambridge, 2006, p. 85 (delaying a decision to`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `        collect information).`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `    variables: [A,G,I]`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `    conclusions:`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `      - worth_finding_out_first(A,G)`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `    premises:`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `      - settles_whether(I,A,G)`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `      - done_in_time(I,A)`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: `      - worth_its_costs(I,A,G)`
- **1926** [insert after] · addition — owner decision · D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)
  - before: _(none)_
  - after: _(none)_

### practical_reasoning1

- **1935** · repair — owner decision · D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the exceptions that another action would do better name the agent; D070, D091: the side-effect exception side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `    variables: [A,S1,S2,G,V]`
  - after: `    variables: [A,S1,S2,G,V,P]`
- **1938** [insert after] · repair — owner decision · D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the exceptions that another action would do better name the agent; D070, D091: the side-effect exception side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - goal_of_agent(P,G)`
- **1946** · repair — owner decision · D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the exceptions that another action would do better name the agent; D070, D091: the side-effect exception side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - possible(A)`
  - after: `      - possible_bring_about(P,A)`
- **1948** · repair — owner decision · D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the exceptions that another action would do better name the agent; D070, D091: the side-effect exception side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - bring_about_more_effectively(S2,A)`
  - after: `      - bring_about_more_effectively(P,S2,A)`
- **1949** · repair — owner decision · D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the exceptions that another action would do better name the agent; D070, D091: the side-effect exception side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - realize_more_effectively(G,A)`
  - after: `      - realize_more_effectively(P,G,A)`
- **1950** · repair — owner decision · D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the exceptions that another action would do better name the agent; D070, D091: the side-effect exception side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - promote_more_effectively(V,A)`
  - after: `      - promote_more_effectively(P,V,A)`
- **1951** · repair — owner decision · D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the exceptions that another action would do better name the agent; D070, D091: the side-effect exception side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - side_effects(A,S1)`
  - after: `      - bad_outweighs(A,G)`
- **1951** [insert after] · repair — owner decision · D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the exceptions that another action would do better name the agent; D070, D091: the side-effect exception side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - incompatible_goal(P,G)`

### practical_reasoning2

- **1959** · repair — owner decision · D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the exceptions that another action would do better name the agent; D070, D091: the side-effect exception side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `    variables: [A,S1,S2,G]`
  - after: `    variables: [A,S1,S2,G,P]`
- **1962** [insert after] · repair — owner decision · D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the exceptions that another action would do better name the agent; D070, D091: the side-effect exception side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - goal_of_agent(P,G)`
- **1967** · repair — owner decision · D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the exceptions that another action would do better name the agent; D070, D091: the side-effect exception side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - possible(A)`
  - after: `      - possible_bring_about(P,A)`
- **1968** · repair — owner decision · D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the exceptions that another action would do better name the agent; D070, D091: the side-effect exception side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - possible(G)`
  - after: `      - possible_goal(G)`
- **1970** · repair — owner decision · D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the exceptions that another action would do better name the agent; D070, D091: the side-effect exception side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - bring_about_more_effectively(S2,A)`
  - after: `      - bring_about_more_effectively(P,S2,A)`
- **1971** · repair — owner decision · D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the exceptions that another action would do better name the agent; D070, D091: the side-effect exception side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - realize_more_effectively(G,A)`
  - after: `      - realize_more_effectively(P,G,A)`
- **1973** · repair — owner decision · D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the exceptions that another action would do better name the agent; D070, D091: the side-effect exception side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - side_effects(A,S1)`
  - after: `      - bad_outweighs(A,G)`
- **1974** · repair — owner decision · D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the exceptions that another action would do better name the agent; D070, D091: the side-effect exception side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: `      - incompatible_goal(G)`
  - after: `      - incompatible_goal(P,G)`

### better_means

- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `  - id: better_means`
- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `    meta:`
- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      title: Argument from a Better Means`
- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      source: >`
- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `        WAG's answer scheme (decisions D075 and D089), the sketch better_means of WAG's review of`
- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `        2026-10-15 (part 6, §4), repaired; after the book's questions on other means and efficiency`
- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `        (Walton, Reed and Macagno, Argumentation Schemes, 2008: 22.1 and 22.4, and ch. 3, p. 96).`
- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `        Not in the compendium.`
- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `    variables: [A,A2,G,P]`
- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `    conclusions:`
- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - realize_more_effectively(P,G,A)`
- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `    premises:`
- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - goal_of_agent(P,G)`
- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - possible_bring_about(P,A2)`
- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - brings_about(A2,G)`
- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: `      - more_effective_means(P,A2,G,A)`
- **1975** [insert after] · addition — owner decision · D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), the agent bound by the answered argument's goal premise and able to take the other means. Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (proposal D004-D075, version 3)
  - before: _(none)_
  - after: _(none)_

### exeption_to_rule → exception_to_rule

- **1976** · typo · scheme id 'exeption'
  - before: `  - id: exeption_to_rule`
  - after: `  - id: exception_to_rule`

### exception_to_rule

- **1983** · repair — owner decision · change 6, proposal D186: D058: the exception compares the precedent case C with the current one, C2, naming both, as D001's two-case analogy does, with analogy's directional formula difference_against(C,C2,S), where relevant_differences(R,C) put the rule R where a case belongs; the similarity premise names both cases, similar_to(C,C2), analogy's predicate, so that C2 is bound in a premise (the developer's note F14, after Walton 1995, p. 148, and 2005, pp. 84, 144). similar_case/1 and relevant_differences/2 are kept as orphans
  - before: `    variables: [S,C,R]`
  - after: `    variables: [S,C,C2,R]`
- **1986** · repair — owner decision · change 6, proposal D186: D058: the exception compares the precedent case C with the current one, C2, naming both, as D001's two-case analogy does, with analogy's directional formula difference_against(C,C2,S), where relevant_differences(R,C) put the rule R where a case belongs; the similarity premise names both cases, similar_to(C,C2), analogy's predicate, so that C2 is bound in a premise (the developer's note F14, after Walton 1995, p. 148, and 2005, pp. 84, 144). similar_case/1 and relevant_differences/2 are kept as orphans
  - before: `      - similar_case(C)`
  - after: `      - similar_to(C,C2)`
- **1990** · repair — owner decision · change 6, proposal D186: D058: the exception compares the precedent case C with the current one, C2, naming both, as D001's two-case analogy does, with analogy's directional formula difference_against(C,C2,S), where relevant_differences(R,C) put the rule R where a case belongs; the similarity premise names both cases, similar_to(C,C2), analogy's predicate, so that C2 is bound in a premise (the developer's note F14, after Walton 1995, p. 148, and 2005, pp. 84, 144). similar_case/1 and relevant_differences/2 are kept as orphans
  - before: `      - relevant_differences(R,C)`
  - after: `      - difference_against(C,C2,S)`
- **1991** · repair — owner decision · change 6, proposal D186: the D047 review of change 6 (a), round 1 (2026-12-25), X4 (D186 #3), settled by the developer from the literature as X1 and X2 were, and checked in the review's round 2: exception_to_rule's exception inapplicable_rule(R) named the rule alone, so that one argument for it defeated that rule's application to every case; it names the current case, inapplicable_rule(R,C2), so that it blocks this application of this rule and no other, as D024 scopes the rule family's exceptions (57/CQ1 asks whether the rule really applies to this case: Walton, Reed and Macagno 2008, p. 344; Walton 2005, p. 84). inapplicable_rule/1 is kept as an orphan
  - before: `      - inapplicable_rule(R)`
  - after: `      - inapplicable_rule(R,C2)`

### slippery_slope_base_case

- **1995** · typo · title shared: slippery_slope_base_case and slippery_slope_inductive_step, the two halves of upstream Carneades' recursive encoding of the slippery slope argument (the compendium's 49, which cites the same pages of Walton 1992), were both 'Slippery Slope Argument', so a reader could not tell them apart; each keeps that title and names its half: the base case, from an action that would realize an event with horrible costs to not performing it; corrected by D154's change (change 4), between wave 1 and wave 2, since a title reaches the annotator's system prompt and every menu of schemes (the workspace's CATALOGUE-ERRATA.md, sections 10 and 11)
  - before: `      title: Slippery Slope Argument`
  - after: `      title: Slippery Slope Argument - Base Case`
- **1997** · repair — owner decision · the book's compendium cites these pages (49, pp. 93, 95) as 1992, as do walton.yml's three other citations of the same book, and booksellers' listings date the Vale Press edition 1992; the book's ch. 4 (p. 114) cites p. 93 for gradualism as 'Walton, 1999', which the book's reference list (not checked) may give as another work
  - before: `        Douglas Walton, Slippery Slope Arguments, Vale Press, Newport News, 1999, pp. 93, 95.`
  - after: `        Douglas Walton, Slippery Slope Arguments, Vale Press, Newport News, 1992, pp. 93, 95.`
- **2000** · repair — owner decision · the conclusion is used by no other scheme, so a slippery slope never meets the consequence and practical reasoning schemes' should_be_performed(A); the book's conclusion (49) is that A should not be brought about
  - before: `      - negative_consequences(A)`
  - after: `      - ¬should_be_performed(A)`

### slippery_slope_inductive_step

- **2007** · typo · title shared: slippery_slope_base_case and slippery_slope_inductive_step, the two halves of upstream Carneades' recursive encoding of the slippery slope argument (the compendium's 49, which cites the same pages of Walton 1992), were both 'Slippery Slope Argument', so a reader could not tell them apart; each keeps that title and names its half: the inductive step, which carries horrible costs back along a causal link; corrected by D154's change (change 4), between wave 1 and wave 2, since a title reaches the annotator's system prompt and every menu of schemes (the workspace's CATALOGUE-ERRATA.md, sections 10 and 11)
  - before: `      title: Slippery Slope Argument`
  - after: `      title: Slippery Slope Argument - Inductive Step`
- **2009** · repair — owner decision · the book's compendium cites these pages (49, pp. 93, 95) as 1992, as do walton.yml's three other citations of the same book, and booksellers' listings date the Vale Press edition 1992; the book's ch. 4 (p. 114) cites p. 93 for gradualism as 'Walton, 1999', which the book's reference list (not checked) may give as another work
  - before: `        Douglas Walton, Slippery Slope Arguments, Vale Press, Newport News, 1999, pp. 93, 95.`
  - after: `        Douglas Walton, Slippery Slope Arguments, Vale Press, Newport News, 1992, pp. 93, 95.`

### sunk_costs_precommitment

- **2033** [insert after] · addition — owner decision · D031: the commitment form of sunk costs (25), a scheme of its own. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `  - id: sunk_costs_precommitment`
- **2033** [insert after] · addition — owner decision · D031: the commitment form of sunk costs (25), a scheme of its own. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `    meta:`
- **2033** [insert after] · addition — owner decision · D031: the commitment form of sunk costs (25), a scheme of its own. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `      title: Argument from Sunk Costs (the commitment form)`
- **2033** [insert after] · addition — owner decision · D031: the commitment form of sunk costs (25), a scheme of its own. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `      source: >`
- **2033** [insert after] · addition — owner decision · D031: the commitment form of sunk costs (25), a scheme of its own. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `        Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes. Cambridge`
- **2033** [insert after] · addition — owner decision · D031: the commitment form of sunk costs (25), a scheme of its own. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `        University Press, pp. 135-136, and ch. 9, entry 25, pp. 326-327. Douglas Walton, 'The Sunk Costs`
- **2033** [insert after] · addition — owner decision · D031: the commitment form of sunk costs (25), a scheme of its own. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `        Fallacy or Argument from Waste', Argumentation 16 (2002), pp. 488-489. As the schemes library has it`
- **2033** [insert after] · addition — owner decision · D031: the commitment form of sunk costs (25), a scheme of its own. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `        (decision D031).`
- **2033** [insert after] · addition — owner decision · D031: the commitment form of sunk costs (25), a scheme of its own. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `    variables: [P,A,T1,T2]`
- **2033** [insert after] · addition — owner decision · D031: the commitment form of sunk costs (25), a scheme of its own. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `    conclusions:`
- **2033** [insert after] · addition — owner decision · D031: the commitment form of sunk costs (25), a scheme of its own. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `      - should_do(P,A)`
- **2033** [insert after] · addition — owner decision · D031: the commitment form of sunk costs (25), a scheme of its own. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `    premises:`
- **2033** [insert after] · addition — owner decision · D031: the commitment form of sunk costs (25), a scheme of its own. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `      - choice_at(T2,A)`
- **2033** [insert after] · addition — owner decision · D031: the commitment form of sunk costs (25), a scheme of its own. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: `      - precommitted(P,A,T1,T2)`
- **2033** [insert after] · addition — owner decision · D031: the commitment form of sunk costs (25), a scheme of its own. Decided under the owner's standing rule of 2026-11-22 (proposal D022-D093)
  - before: _(none)_
  - after: _(none)_

### verbal_classification

- **2042** [insert after] · repair — owner decision · change 6, proposal D186: D032: verbal_classification gets an exception for a doubtful classification, doubtful_classification(F,G), which the book's 14/CQ2 asks about (a classification resting on a definition open to doubt)
  - before: _(none)_
  - after: `    exceptions:`
- **2042** [insert after] · repair — owner decision · change 6, proposal D186: D032: verbal_classification gets an exception for a doubtful classification, doubtful_classification(F,G), which the book's 14/CQ2 asks about (a classification resting on a definition open to doubt)
  - before: _(none)_
  - after: `      - doubtful_classification(F,G)`

### a_fortiori

- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: a_fortiori`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: Argument a fortiori`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        WAG's scheme from candidate C001 (decision D056, 2026-11-22; applied by change 5, proposal D173). The`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        argument a fortiori, which the book's analogy (7) fits badly (the guidelines' analogy section); it`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        shares analogy's exception difference_against. A reply that denies the ranking, in the respect the`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        argument relies on (which the cases' bindings carry), challenges its premise stronger_case(C2,C1,P2);`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        one that grants the ranking and names another respect that tells against the claim argues the`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        exception. Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [P1,P2,C1,C2]`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - P2`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - in_case(P1,C1)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - stronger_case(C2,C1,P2)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - corresponds(P1,P2)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    exceptions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - difference_against(C1,C2,P2)`

### parallel_argument_refutation

- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: parallel_argument_refutation`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: Refutation by parallel argument`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        WAG's scheme from candidate C002 (decision D056, 2026-11-22; applied by change 5, proposal D173).`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        Refutation by a parallel argument that reasons by the same warrant, with plainly acceptable premises`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        and a plainly unacceptable conclusion (Walton 1995, A Pragmatic Theory of Fallacy, PDF p. 90:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        refutation by counterexample, after Massey 1975). Its exception, since the review of D173's first`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        version, is a relevant disanalogy in either direction: a difference between the two arguments that`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        bears on whether their premises support their conclusions. Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [A,B]`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - undercut(A)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - same_form(B,A)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - acceptable_premises(B)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - unacceptable_conclusion(B)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    exceptions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - relevant_disanalogy(A,B)`

### incentive_prediction

- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: incentive_prediction`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: Prediction from an agent's incentives`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        WAG's scheme from candidate C009 (decision D068, 2026-11-22; applied by change 5, proposal D173). A`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        prediction of what an agent will do from what the agent expects an action to bring and wants; its`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        exception is a reason not to do the action that outweighs the incentive cited. Not in the compendium,`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        the book's pp. 1-138 or ND (the registry's search of 2026-10-23).`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [P,A,G]`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - likely_to_do(P,A)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - can_do(P,A)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - expects(P,A,G)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - wants(P,G)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    exceptions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - stronger_counter_incentive(P,A,G)`

### lesser_evil

- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: lesser_evil`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: The lesser evil`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        WAG's scheme from candidate C010 (decision D083, 2026-12-13; applied by change 5, proposal D173). A`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        supported forced choice between feasible courses for one decision maker (D083): P must take one of A`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        and B and can take either, both bring about something bad, and A's is the less bad, so A should be`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        taken. Its exceptions are a third course open to P, so that neither need be taken (the sketch's weak`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        point), and a balance that the compared harms leave out, by which A would be no better than B all told`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        (as C004's balance is an exception, D083). It concludes that A should be taken: a rebuttal of an`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        argument against A, while against an argument for B it backs the step to B's not being taken (the`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        guidelines' OC6). An omission keeps D069's coding unless the claim asserts the forced choice (D083).`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [P,A,B,G1,G2]`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - should_be_performed(A)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - forced_choice(P,A,B)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - brings_about(A,G1)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - brings_about(B,G2)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - bad(G1)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - bad(G2)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - less_bad(G1,G2)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    exceptions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - third_option(P,A,B)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - no_better_all_told(A,B)`

### factor_interference

- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: factor_interference`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: Argument from an Interfering Factor`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        WAG's answer scheme for cause to effect's exception interference(E1,E2) (proposal D173, change 5), on`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        D095's model: it concludes the exception from a factor present in the case and its blocking the`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        effect, the book's 28/CQ3 made out (D071, D097). Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [E1,E2,F]`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - interference(E1,E2)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - present_factor(F,E1)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - blocks(F,E1,E2)`

### slight_consequence

- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: slight_consequence`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: Argument from a Slight Consequence`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        WAG's answer scheme for the consequence schemes' exception too_slight(A,G) (proposal D173, change 5),`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        on D095's model: candidate C005's question (how serious is the cited consequence?; decision D065,`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        2026-11-22) made out. D065 sets no threshold of reach (one grave consequence can decide), so the`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        scheme has two premises: what A would bring about of G is small, and, under the criteria for deciding`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        on A, the outcome at so small an extent does not count. Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [A,G]`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - too_slight(A,G)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - slight(A,G)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - negligible_for_decision(A,G)`

### relevant_difference

- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: relevant_difference`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: Argument from a Relevant Difference`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        WAG's answer scheme for analogy's exception difference_against(C1,C2,P2) (proposal D173, change 5), on`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        D095's model: the book's 7/CQ1 (a difference between the cases that tells against the claim) made out.`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [C1,C2,P2,D]`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - difference_against(C1,C2,P2)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - differs(C1,C2,D)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - bears_against(D,P2)`

### better_course

- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: better_course`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: Argument from a Better Course`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        WAG's answer scheme for the exception better_alternative(A,G) that proposal D173 (change 5) adds to`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        positive consequences, candidate C017's question: another course, which could be taken in A's place in`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        the same decision, would bring about the same good at least as fully, at less cost or more easily.`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        D066 (2026-11-22) coded such a course, said to be better, as Other naming C017 against a consequence`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        argument; this amends it, to be decided under D047 in change 5's round. A reply that only proposes`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        another course, or amends A, keeps its route under D066. Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [A,B,G]`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - better_alternative(A,G)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - substitute_for(B,A)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - brings_about_as_fully(B,G,A)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - costs_less(B,A)`

### treat_alike

- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: treat_alike`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: Argument from Treating Like Cases Alike`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        WAG's scheme from draft D-04 (the Other analysis, 16 December 2026: three verified sightings in three`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        discussions; to be decided under D047 in change 5's round). Perelman and Olbrechts-Tyteca's argument`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        from the rule of justice, that beings in the same category should be treated alike (as Walton and`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        Macagno 2015, A classification system for argumentation schemes, PDF p. 4, reports it). It concludes`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        that the criterion should not decide this case; its exception is the draft's second question, that the`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        other case was the mistake. Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [R,C1,C2]`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - ¬decides(R,C1)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - applied_to(R,C1)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - ¬applied_to(R,C2)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - alike_for(C1,C2,R)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    exceptions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - wrongly_spared(C2,R)`

### counterexample

- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: counterexample`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: Argument from a Counterexample`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        WAG's scheme from draft D-01 (the Other analysis, 16 December 2026; to be decided under D047 in change`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        5's round). A general claim, that whatever has the first property has the second, denied by a case`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        that has the first and lacks the second; in mathematics the move Lakatos describes (Aberdein 2020,`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        arXiv 2011.13845, p. 5). It answers a universal claim: a claim meant to hold only for the most part is`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        not refuted by one case, which the attack's target settles (the guidelines' R22), not an exception.`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [A,P1,P2]`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - ¬all_properties(P1,P2)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - has_property(A,P1)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - ¬has_property(A,P2)`

### pragmatic_evaluation_good

- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: pragmatic_evaluation_good`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: The Pragmatic Argument (positive, evaluative)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        The pragmatic argument in its evaluative form, which judges a thing or an event by what it leads to`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        (Chaim Perelman and Lucie Olbrechts-Tyteca, The New Rhetoric, 1969, p. 266, as Douglas Walton, The`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        Place of Emotion in Argument, 1992, p. 167, quotes it). D139's sketch (decision D139, version 2c,`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        2026-12-14), applied by change 5 (proposal D173) for an effect the thing is said to lead to, and to be`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        decided under D047 in change 5's round. For things and events: a verdict on an act is a consequence`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        argument (OC1). Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [X,G]`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - good(X)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - leads_to(X,G)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - good(G)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    exceptions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - bad_outweighs_for(X,G)`

### pragmatic_evaluation_bad

- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: pragmatic_evaluation_bad`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: The Pragmatic Argument (negative, evaluative)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        The pragmatic argument in its evaluative form, its negative reading (as pragmatic_evaluation_good;`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        D139's sketch, applied by change 5, proposal D173). Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [X,G]`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - bad(X)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - leads_to(X,G)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - bad(G)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    exceptions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - good_outweighs_for(X,G)`

### pragmatic_evaluation_good_modal

- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: pragmatic_evaluation_good_modal`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: The Pragmatic Argument from a Possible Effect (positive, evaluative)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        The pragmatic argument in its evaluative form (as pragmatic_evaluation_good), from an effect the thing`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        or event may lead to. D139 left the mood of the link to its application; WAG keeps the mood of a`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        consequence (D008), so a possible effect has a scheme of its own, whose premise`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        weighs_in_judging(X,G), that the prospect is likely or serious enough to count in judging X, is its`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        arguer's to support. D008's modal consequence schemes reach a practical conclusion through a bridge,`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        since a decision can wait until the possibility is found out; an evaluation decides nothing, so the`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        condition is a premise here. Its exception weighs what X leads to against the prospect of G, not`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        against G, since a good can outweigh a remote prospect and not the effect itself; that the prospect`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        does not count at all is a challenge to weighs_in_judging. Proposal D173 (change 5), after the reviews`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        of its first and second versions; to be decided under D047 in change 5's round. Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [X,G]`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - good(X)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - may_lead_to(X,G)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - good(G)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - weighs_in_judging(X,G)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    exceptions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - bad_outweighs_prospect(X,G)`

### pragmatic_evaluation_bad_modal

- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: pragmatic_evaluation_bad_modal`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: The Pragmatic Argument from a Possible Effect (negative, evaluative)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        The pragmatic argument in its evaluative form, from an effect the thing or event may lead to, its`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        negative reading (as pragmatic_evaluation_good_modal), whose exception weighs what X leads to that is`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        good against the prospect of G. Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [X,G]`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - bad(X)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - may_lead_to(X,G)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - bad(G)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - weighs_in_judging(X,G)`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    exceptions:`
- **2068** [insert after] · addition — owner decision · change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): a scheme or exception the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - good_outweighs_prospect(X,G)`

### bridge_from_popular_opinion

- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)
  - before: _(none)_
  - after: `  - id: bridge_from_popular_opinion`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)
  - before: _(none)_
  - after: `      title: From General Acceptance to the Claim (bridge)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)
  - before: _(none)_
  - after: `        WAG's bridge (decision D011, with D075; applied by change 6, proposal D186), after Walton 1999, pp.`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)
  - before: _(none)_
  - after: `        166-167, 224, 236, and Walton 2006, pp. 91-92: an explicit warrant from popular_opinion's conclusion to`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)
  - before: _(none)_
  - after: `        the claim, with an exception of its own, never counted as evidence beside the reason it bridges. Not in`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)
  - before: _(none)_
  - after: `        the compendium.`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)
  - before: _(none)_
  - after: `    variables: [A]`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)
  - before: _(none)_
  - after: `      - A`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)
  - before: _(none)_
  - after: `      - reason_in_favor(A)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)
  - before: _(none)_
  - after: `    exceptions:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own (D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)
  - before: _(none)_
  - after: `      - acceptance_not_evidence(A)`

### predicted_to_possible

- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D037: will_occur(E) supports may_occur(E) only through a scheme of its own, in the same context, so that a step from an actual cause meets a modal step when the two are chained; nothing derives has_occurred from will_occur
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D037: will_occur(E) supports may_occur(E) only through a scheme of its own, in the same context, so that a step from an actual cause meets a modal step when the two are chained; nothing derives has_occurred from will_occur
  - before: _(none)_
  - after: `  - id: predicted_to_possible`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D037: will_occur(E) supports may_occur(E) only through a scheme of its own, in the same context, so that a step from an actual cause meets a modal step when the two are chained; nothing derives has_occurred from will_occur
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D037: will_occur(E) supports may_occur(E) only through a scheme of its own, in the same context, so that a step from an actual cause meets a modal step when the two are chained; nothing derives has_occurred from will_occur
  - before: _(none)_
  - after: `      title: From a Predicted Event to a Possible One`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D037: will_occur(E) supports may_occur(E) only through a scheme of its own, in the same context, so that a step from an actual cause meets a modal step when the two are chained; nothing derives has_occurred from will_occur
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D037: will_occur(E) supports may_occur(E) only through a scheme of its own, in the same context, so that a step from an actual cause meets a modal step when the two are chained; nothing derives has_occurred from will_occur
  - before: _(none)_
  - after: `        WAG's scheme (decision D037, 2026-11-22; applied by change 6, proposal D186): an event that will occur`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D037: will_occur(E) supports may_occur(E) only through a scheme of its own, in the same context, so that a step from an actual cause meets a modal step when the two are chained; nothing derives has_occurred from will_occur
  - before: _(none)_
  - after: `        may occur, in the same context, so that a causal step from an actual cause (cause_to_effect, which`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D037: will_occur(E) supports may_occur(E) only through a scheme of its own, in the same context, so that a step from an actual cause meets a modal step when the two are chained; nothing derives has_occurred from will_occur
  - before: _(none)_
  - after: `        concludes will_occur) meets a modal step (cause_to_effect_modal, from may_occur) when the two are`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D037: will_occur(E) supports may_occur(E) only through a scheme of its own, in the same context, so that a step from an actual cause meets a modal step when the two are chained; nothing derives has_occurred from will_occur
  - before: _(none)_
  - after: `        chained (D037, D038). Nothing derives has_occurred from will_occur (D037). Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D037: will_occur(E) supports may_occur(E) only through a scheme of its own, in the same context, so that a step from an actual cause meets a modal step when the two are chained; nothing derives has_occurred from will_occur
  - before: _(none)_
  - after: `    variables: [E]`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D037: will_occur(E) supports may_occur(E) only through a scheme of its own, in the same context, so that a step from an actual cause meets a modal step when the two are chained; nothing derives has_occurred from will_occur
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D037: will_occur(E) supports may_occur(E) only through a scheme of its own, in the same context, so that a step from an actual cause meets a modal step when the two are chained; nothing derives has_occurred from will_occur
  - before: _(none)_
  - after: `      - may_occur(E)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D037: will_occur(E) supports may_occur(E) only through a scheme of its own, in the same context, so that a step from an actual cause meets a modal step when the two are chained; nothing derives has_occurred from will_occur
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D037: will_occur(E) supports may_occur(E) only through a scheme of its own, in the same context, so that a step from an actual cause meets a modal step when the two are chained; nothing derives has_occurred from will_occur
  - before: _(none)_
  - after: `      - will_occur(E)`

### bridge_from_causal_chain

- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `  - id: bridge_from_causal_chain`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `      title: From a Causal Chain to a Consequence (bridge)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `        WAG's bridges (decision D038, under D075; applied by change 6, proposal D186), after 28 (Walton, Reed and`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `        Macagno 2008, p. 328; Walton 1995, pp. 140-142): an action that brings about E, and E's causing G, back`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `        the consequence schemes' premise that the action brings about G, one causal link at a time, with cause to`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `        effect's exception interference(E,G). Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `    variables: [A,E,G]`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `      - brings_about(A,G)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `      - brings_about(A,E)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `      - causes(E,G)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `    exceptions:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `      - interference(E,G)`

### bridge_from_causal_chain_modal

- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `  - id: bridge_from_causal_chain_modal`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `      title: From a Possible Causal Chain to a Possible Consequence (bridge)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `        WAG's bridges (decision D038, under D075; applied by change 6, proposal D186), after 28 (Walton, Reed and`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `        Macagno 2008, p. 328; Walton 1995, pp. 140-142): the modal form of bridge_from_causal_chain, from an`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `        action that may bring about E, and E's causing G, to may_bring_about(A,G), the premise of the modal`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `        consequence schemes (D008). Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `    variables: [A,E,G]`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `      - may_bring_about(A,G)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `      - may_bring_about(A,E)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `      - causes(E,G)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `    exceptions:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)
  - before: _(none)_
  - after: `      - interference(E,G)`

### precaution

- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `  - id: precaution`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `      title: Precaution against a Catastrophic, Irreversible Harm`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `        WAG's domain version of negative_consequences_modal (candidate C008, decision D083, 2026-12-13; applied`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `        by change 6, proposal D186): the harm the action may bring about would be catastrophic and could not be`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `        undone, each a premise its arguer supports. It keeps the modal scheme's premises, exceptions and`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `        conclusion, so it reaches the practical conclusion only by bridge_from_possible_harm, whose premise asks`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `        whether the chance matters to the decision given what the harm would be: a merely conceivable harm is`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `        no veto. Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `    variables: [A,G]`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `      - may_be_unwise_to_perform(A,G)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `      - may_bring_about(A,G)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `      - bad(G)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `      - catastrophic(G)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `      - irreversible(G)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `    exceptions:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `      - good_outweighs(A,G)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `      - too_slight(A,G)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept
  - before: _(none)_
  - after: `      - harm_discounted_by_bearer(A,G)`

### greater_good

- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `  - id: greater_good`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `      title: The Greater Good`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `        WAG's domain version of good_outweighs_bad (candidate C013, decision D083, 2026-12-13; applied by change`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `        6, proposal D186): an answer scheme (D075) that concludes negative consequences' exception`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `        good_outweighs(A,B) from a good G that the action A brings about, that matters more than the harm B,`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `        and that cannot be had without B. D083 added brings_about(A,G) to the candidate's sketch: A's bringing`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `        about what G needs does not give G. After the side-effects premise of practical reasoning (Walton 1998,`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `        The New Dialectic, p. 155). Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `    variables: [A,B,G]`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `      - good_outweighs(A,B)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `      - brings_about(A,B)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `      - bad(B)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `      - brings_about(A,G)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `      - needed_for(B,G)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `      - good(G)`
- **2068** [insert after] · addition — owner decision · change 6, proposal D186: D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme for negative consequences' exception good_outweighs(A,B)
  - before: _(none)_
  - after: `      - matters_more(G,B)`

### partial_ground

- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: partial_ground`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: Argument from a Ground That Falls Short of Its Conclusion`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        WAG's scheme from draft D-02 (the Other analysis, 16 December 2026; the census of 18 December 2026: four`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        sightings in four discussions; proposal D188, decided under D047 in change 6 (a)'s review, 2026-12-25). An`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        undercutter: the grounds of an argument are about K alone (some of the cases, an earlier time, a condition),`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        and its conclusion reaches beyond K, so the argument as stated does not support its conclusion; that what it`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        concludes beyond K is relevantly like K, so that its grounds support that too, is its exception, the original`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        arguer's to show. The traditional secundum quid, and the converse accident of argument from example (Woods and`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        Walton 1982, pp. 64-66; Walton 1992, pp. 73-75). Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [A,K]`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - undercut(A)`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - covers_only(A,K)`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - concludes_beyond(A,K)`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    exceptions:`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - carries_over(A,K)`

### definition_unfolding

- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: definition_unfolding`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: Unfolding a Definition`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        WAG's scheme from candidate C028 (decision D176, 2026-12-22; proposal D188, change 6 (a)). From a thing's`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        being of a defined kind to its meeting the definition's condition: the converse of`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        definition_to_verbal_classification, and a rule of proof writing (Velleman 2019, p. 105; Cummings 2020, p.`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        37). Among the arguments by rule, a strict child of established_rule (D177): no exception; that the term is`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        meant in the definition's sense where the thing is called by it is an assumption (X6). Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [O,G,D]`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - satisfies_definition(O,D)`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - instance(O,G)`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - defined_by(G,D)`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    assumptions:`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - used_in_sense(O,G,D)`

### reductio

- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: _(none)_
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `  - id: reductio`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    meta:`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      title: Reductio ad Absurdum`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      source: >`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        WAG's scheme from candidate C029 (decision D176, 2026-12-22; proposal D188, change 6 (a)). A supposition is`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        refuted by an impossibility derived from it with what is granted; listed under deductive reasoning by Walton,`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        Reed and Macagno (2008, p. 349) and Walton (2013, p. 110). Strict (D177): no exception; that the derivation`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `        used no other open supposition is an assumption. Not in the compendium.`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    variables: [S,C]`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    conclusions:`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - ¬S`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    premises:`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - supposed(S)`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - follows_under(S,C)`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - contradictory(C)`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `    assumptions:`
- **2068** [insert after] · addition — owner decision · change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): a scheme the coders needed, so that a step is coded with it and not with Other
  - before: _(none)_
  - after: `      - only_supposition(S,C)`

## Schemes that cannot pass without a change of meaning

It instantiates correctly (every premise, assumption and exception, a conclusion, all ground), and its templates pass. It fails only the validator rule that each variable must occur in a premise. The rule exists because Carneades applies schemes by matching premises. `InstantiateScheme` with explicit parameters, which WAG uses, does not need it.

| scheme | variable(s) in no premise | where they occur | proposal (in `tools/proposals.py`, not applied) |
|---|---|---|---|
| `ad_hominem` | S (the argument) | conclusion `bad_not_accepted(A,S)`, exception `stronger_than_character(S)` | add premise `advocates(A,S)` ("%s advocates argument %s."), which the conclusion "A's argument S" presupposes. Walton's scheme has the argument only in the conclusion, so this adds a premise |

With these 2 edits (`walton.proposals.yml`), the scheme passes the validator (`proposals-check.txt`). The validator reports 0 problems.

`practical_necessary_condition` and `practical_sufficient_condition` failed the same rule until 2026-11-24: their agent P and other goal A2 were in no premise. Proposal D004-D075 (decisions D030 and D090) states the agent in each premise and replaces A2's exception with `incompatible_goal(P,G)`, so both pass; the repairs this file proposed for them were withdrawn then. `regulative_rule` failed it until 2026-12-24 (its agent A was in the conclusion alone): decision D105 (proposal D019-D020-D024-D026) states that the rule addresses the agent, `addressee_of(A,X)`, and scopes its excuse to the agent and the act, `excuse_or_overriding_duty(A,X)`, so it passes; the repair this file proposed for it, `do_obligator(A)`, was withdrawn then.

## Semantic concerns (left unchanged: these load and instantiate)

- `pop_scheme`: two conclusions, `is_true(A)` and `should_accept(A)`. Carneades builds two arguments that share the premises and the undercutter. The book's conclusion is a disjunction ("A is true, or you should accept A"). The owner should decide whether to split the scheme or keep one conclusion.
- `common_folk_ad_populum`: premise and conclusion look swapped. The premise `being_credible` reads "Therefore, you ought to take what I say as … more credible" and the conclusion `background` reads "The speaker is an ordinary person…". The scheme has no variables, so every instance is the same argument.
- `common_folks_group_ad_populum`: the conclusion `accept_saying` is 0-ary, so every instance concludes the same statement.
- `fear` (`prevent(Y)`) and `bias_ad_hominem` (`morally_bad(A)`): a premise has a "Therefore, …" template, so premise and conclusion may be swapped. (`from_example`'s, `both_properties`, was: D014 repaired it on 2026-12-04, proposal D014-D054.)
- `division_generic` was a verbatim copy of `composition_generic` (parts → whole), where division goes from the whole to its parts (the category file A/2 has a `whole_into_parts` scheme): D042 repaired it on 2026-12-06, applied with D154 (proposal D042-D154). `composition_generic` is unchanged: its assumption `all_parts_has(A,P)` restates its premise rather than the heredity its question (9.1's CQ1) asks about.
- `opposition-normative`: the premise `receives_evaluation(A,X2)` and the conclusion `cannot_receive_evaluation(A,X2)` were about the same evaluation X2, the premise presumably about X; the 3-place premise used `cannot_present_sametime`, while the unused template `cannot_opposite_evaluation/3` looked like the intended predicate. The cleaning added a `cannot_present_sametime/3` template and did not change the formula. Change 6 (proposal D186, X1 and X1b) repaired both: `cannot_opposite_evaluation(A,X,X2)`, its template reworded, and `receives_evaluation(A,X)`; the /3 template went.
- The other opposition schemes (`opposition-descriptive_1/2/3`, `rhetorical_oppositions_descriptive`; book p. 317–318) have the content errors the audit lists (REPORT.md 3.5). I renamed their primed variables and changed nothing else; they were not checked against the book.
- `evidence_hypothesis_falsification` concluded `¬A`, which restated its premise `event_false(A)`, and assumed `sufficient_correlation(A,H)`, where verification has `sufficient_correlation(H,A)`: D054 repaired both on 2026-12-04 (proposal D014-D054).
- `witness_testimony`: `in_domain(D,S)` reversed the order every other scheme uses (`in_domain(S,D)`), inherited from upstream Carneades: D034 repaired it in change 6 (proposal D186), with D035's variable for the testimony.
- `bias`: the conditional premise `not_taken_both(X,C)` is about X, not the biased arguer A, so X is otherwise unconstrained.
- `two_person_practical`: the exceptions `alternative_means(A,X)` and `side_effect_other_act(B,A)` do not fit the order of their templates' arguments ("alternative means of realizing %s other than %s"; "Carrying out %s … %s other goals").
- `verbal_slippery_slope`: I declared F, the property in `individuals_property(A1,F,A2)`. Every other formula uses P for the property, so F is probably P. As written, the conditional is not linked to P.
- `threat` (was `treat`): the premise `position_to_know(X)` ("I am in position to bring about %s") shares its name with the position-to-know predicate `position_to_know/2`. Other predicates used with two arities: `data_set/1`–`/2`, `group_member/1`–`/2`, `cannot_present_sametime/2`–`/3`, `relevant_differences/1`–`/2` until the analogy decision of 2026-10-22 left `relevant_differences/1` unused, and `evaluation_justified/1`–`/2`, `rule_waived/1`–`/2` and `case_exception/1`–`/2` since 2026-12-24 (proposal D019-D020-D024-D026 left the old forms unused, as orphans), and `inapplicable_rule/1`–`/2` and `valid_rule/1`–`/2` since 2026-12-25 (the D047 review of change 6 (a), round 1, left the old forms unused, as orphans). They are different statements and easy to confuse. (`excuse/0`–`/1` was one until 2026-12-24, when D105 removed `excuse/0`.)
- `abductive_backward`: `data_set(D,A)` has 2 arguments, but `abductive_forward` has `data_set(D)`. I added a `data_set/2` template ("%s is a set of data or supposed facts in case %s."); the role of A there is a guess.
- `exception_to_rule` (was `exeption_to_rule`): the content is upstream Carneades `precedent` with a new id and title. The README says Walton renamed the scheme, but the formulas were not changed. Check against the book (AS57). Its exception `relevant_differences(R,C)` put the rule where a case belongs: D058 repaired it in change 6 (proposal D186), the exception `difference_against(C,C2,S)` naming the precedent and the current case; its other exception names the current case too since 2026-12-25, `inapplicable_rule(R,C2)` (X4: the D047 review of change 6 (a), D186 #3).
- Templates I fitted to the formula as used, where the original template suggests the formula may have lost an argument: `strongly_occur(X)` (template had the consequences C too; since D055, on 2026-10-23, the formula is `strongly_occur(X,C)`), `cited_bad_consequences(X)` (the consequences; C occurs in `assert_bad(X,C)`). (`excuse` in `regulative_rule`, whose template had the agent, went on 2026-12-24 with `excuse/0`: D105 gave the scheme `excuse_or_overriding_duty(A,X)`.)
- `biased/1` had two templates. The loaded one, "Arguer %s is biased.", is kept so loading is unchanged. It is also used for witnesses and sources (`credible_source`, `witness_testimony`), where upstream's deleted "%s is biased." fits better.
- `waste` now uses `possible(X)`, whose existing template reads "Action %s is possible.", though X is a goal. `practical_reasoning2`'s `possible(G)` had the same mismatch until 2026-11-24, when it became `possible_goal(G)` (D088); the deleted `posible/1` read "%s is possible.".
- Titles: `verbal_classification_vagueness` had the title of `definition_to_verbal_classification`, `rule_mental_world` an empty title, `slippery_slope_base_case` and `slippery_slope_inductive_step` one title for both, and `abduction` no `meta`. The same change as D042's repaired them on 2026-12-09 (D154's change 4; typo edits, above): a title reaches the annotator's system prompt and every menu of schemes. Two titles are their compendium entries' names: `verbal_classification_vagueness` is "Argument From Vagueness of a Verbal Classification" (16), and `rule_mental_world` "Argument For Constitutive Rule Claims - Mental World Premise" (54.3 under 54, in its siblings' form). Three add a marker of our own to an entry's name: `abduction` is "Abductive Argumentation Scheme (Carneades' form)" (31's name; on 2026-12-09 it was our own "Generic Abduction", revised on 2026-12-10), with a source citing 31.1's page (p. 329), which it shares with `abductive_backward`, and the slippery slope's two halves are "Slippery Slope Argument - Base Case" and "Slippery Slope Argument - Inductive Step" (49's name).

### 0-ary atoms

These 17 atoms stay 0-ary; only their language keys got `/0`. A 0-ary atom is one statement for every instance of its scheme, so answering it once answers it for all. That is right for a general principle and wrong for anything about the instance. I gave arguments only to `reapplication_sequence`, because the gate needed it. The others change which statement the scheme asserts and are left to the owner. Sign's `more_reliable` was a nineteenth, until decision D002 gave it the finding and the proposition it would indicate, `more_reliable(A,B)` (change 6, proposal D186).

| atom | scheme, role | what it is about | suggestion |
|---|---|---|---|
| `goal_prestige` | snob_appeal_ad_populum, premise | the respondent ("you"), who has no variable | leave, or add a respondent variable |
| `background` | common_folk_ad_populum, conclusion | the speaker; the scheme has no variables | see concerns (swapped) |
| `being_credible` | common_folk_ad_populum, premise | the speaker; no variables | see concerns (swapped) |
| `accept_saying` | common_folks_group_ad_populum, conclusion | "what I say"; no variable | a variable for what is said |
| `more_important_ends` | end_and_means_2, premise | general principle | fine as 0-ary |
| `not_normal` | negative_normal_expectations, conclusion | "the situation"; no variable | e.g. `not_normal(A)` |
| `sufficient_evidence` | negative_practical, assumption | the search for evidence about A | e.g. `sufficient_evidence(A)` |
| `reference_class` | retroductive, assumption | "this event"; no event variable | leave |
| `attack_well_supported` | ad_hominem, assumption | the character attack on A | `attack_well_supported(A)` |
| `character_relevant` | ad_hominem, assumption | "the argument" = S | `character_relevant(S)` |
| `proper_sequence` | gradualism, assumption | the sequence P1…P4 | e.g. `proper_sequence(P1,P4)` |
| `synonymous` | rule_physical_world_1, premise | general principle | fine as 0-ary |
| `not_necessarily_true` | rule_physical_world_1, exception | "First premise" = `is(W,D)` | `not_necessarily_true(W,D)` |
| `correctly_report` | rule_physical_world_2, premise | general principle | fine as 0-ary |
| `rule_changed` | rule_physical_world_2, exception | the rule of `official_rulebook(I,D,W)` | e.g. `rule_changed(I,D,W)` |
| `speakers_correct` | rule_mental_world, premise | general principle | fine as 0-ary |
| `do_obligator` | regulative_rule, premise | general norm ("What is obligatory must be done…", reworded on 2026-12-24) | fine as 0-ary: the warrant every regulative-rule argument shares (D105 kept it; the agent is in `addressee_of(A,X)`) |

## Unused variables

- **Original, declared but used in no formula:** `part_in_whole` P and `verbal_classification_vagueness` P. Each was the misnamed form of a variable the formulas use but nobody declared (A and F respectively), so the declaration was corrected (lines 684, 817), not left. The primed variables P', X', A', R' (6 schemes) were declared, but the parser cannot read them; they were renamed P2, X2, A2, R2.
- **Cleaned file, declared but used in no formula:** 0.
- **Cleaned file, used but in no premise** (the validator counts these as unused): `ad_hominem` S. See above. (`regulative_rule` A until 2026-12-24, when D105 gave it the premise `addressee_of(A,X)`.)
- **Undeclared variables in the original:** A in `part_in_whole`, F in `verbal_classification_vagueness`, X in `sacrifice` (repaired to V), F in `verbal_slippery_slope` (declared). The cleaned file has none.

## Left alone on purpose

- Grammar and wording in templates (e.g. "you will a member", "There are evidence", "If %s than %s", "an typical"). Only misspelled words and OCR splits were fixed.
- `common_folk_ad_populum` id, `do_obligator` name: not misspellings.
- Titles beginning "Argumentation From …" (`sacrifice`, `regulative_rule`), empty sources (`retroductive`, `cause_to_effect`, `defeasible_modus_ponens`, `verbal_classification`), and stray spaces in sources.
- The double space in `-  vagueness_rejected(A)`: the parser accepts it. (A space before `(` in `carry_out_act (A,X)` and `data_account (A1,D)`, which the parser accepts too, was left until D154 removed it on 2026-12-06: WAG's readers took each formula for one atom.)
- The stray " s" in the `data_account/2` template, and the soft hyphen in "pp.429­448".
- `langugage:` occurs only in the category file `B_source-based-arguments/1_…yml`, not in `walton.yml`.
- Negated formulas have no `¬p/n` WAG templates (WAG lint warning, see Gate).
- Orphan templates (no scheme uses them; 68): `acceptable_action/1`, `action_fit_quality/0`, `alternative_action/2`, `alternative_means/2`, `another_category/2`, `bribed/1`, `bring_about_more_effectively/2`, `bringing_about_action/1`, `can_be_required/2`, `carry_out_action/1`, `carry_out_right/2`, `carry_out_wrong/2`, `case_exception/1`, `cited_bad_consequences/1`, `classified_under/1`, `conflict_goals/3`, `do_other/1`, `evaluation/3`, `evaluation_justified/2`, `explanatory_theory/2`, `generally_true/1`, `goal_is_action/1`, `goals_higher_priority/2`, `have_goal/1`, `implies/2`, `inapplicable_rule/1`, `incompatible_consequences/2`, `incompatible_goal/1`, `misleading/1`, `more_acceptable_bringing/2`, `more_efficient_alternative_actions/2`, `more_on_point/2`, `necessary_action/2`, `negative_consequences/1`, `not_bring_about/1`, `not_required/1`, `other_consequences/1`, `other_goals_conflict/1`, `ought_to_bring_about/1`, `person_goal/2`, `position_to_know/1`, `positive_consequences/1`, `possible/1`, `possible_action/1`, `possible_agent/2`, `practicality_action/1`, `promote_more_effectively/2`, `prudential/1`, `realize_more_effectively/2`, `relevant_differences/1`, `relevant_differences/2`, `rule_can_waived/1`, `rule_waived/1`, `should_carry_out/2`, `should_not/1`, `side_effect_action/2`, `side_effect_other_act/2`, `side_effects/2`, `similar_case/1`, `strongly_occur/1`, `successful_account/2`, `sufficient_action/2`, `true_false/2`, `trustworthy/1`, `usually_properties/3`, `valid_rule/1`, `would_achieve/2`, `would_demote_value/2`.

