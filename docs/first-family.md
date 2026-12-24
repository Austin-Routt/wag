# The first family: practical reasoning and the consequences

*Version 4, 2026-12-24, read against the game of change 6 (a): its data (`wag/data/nascq/`, `core.yml`, the extended layer) and `families.json`. It adds the twelve schemes the family gained in changes 5 and 6, says what the game plays of each, and gives the game's questions and copies of the formulas as they are now. Version 3, 2026-11-25, after C3 (proposal D008-D074) was applied; version 2 on 2026-11-24, after C2 (proposal D004-D075); version 1 the same day. The inventory of stage 2's slice (plan §0): what it includes, what it leaves out and why, what each scheme still needs, and which proposal closes it. Item C of the critical review's execution sheet asks for this inventory; each proposal that lands updates it (those of changes 5 and 6 did not, and this version catches up with both).*

## The slice

The first family is two of the scheme families (`wag/data/schemes/families.json`): **F10, practical reasoning**, and **F15, consequences, alternatives, threat and fear**. Together they have 51 schemes in `walton.yml`, 22 in F10 and 29 in F15. Version 3 listed 39 of them: three answer schemes C2 added, five schemes C3 added (the modal variants of 33.1 and 33.2, their two bridges, and the argument from what happens anyway), five C4 added (the negative and graded readings of ends and means, the commitment form of sunk costs, and two bridges from conclusions that name an agent), and the answer scheme for the bridges' exception that D095 added (`finding_out_first`). Twelve came since:

- change 5 (proposal D173, 2026-12-16): `incentive_prediction` (F10, candidate C009, D068), `lesser_evil` (C010, D083), the answer schemes `slight_consequence` (C005's question, D065) and `better_course` (C017's question), and the four pragmatic evaluations, `pragmatic_evaluation_good` and `pragmatic_evaluation_bad` and their modal forms (D139's sketch);
- change 6 (proposal D186, 2026-12-24): D083's domain versions `greater_good` (C013) and `precaution` (C008), and the two bridges from a causal chain, `bridge_from_causal_chain` and its modal form (D038), which F13 holds too.

**What the game plays.** Every game plays twelve of the 51 since step C5.2 (2026-11-27, [c5-game.md](c5-game.md)): practical reasoning's two forms, the consequences and their modal variants, the two bridges, and the four answer schemes. A game made with the extended schemes ([game-rules.md](game-rules.md) §9) plays 37 more, each as `AS:<walton id>`, with questions generated from `walton.yml` and the catalogue, weighed 0.5 and not yet verified by a person. No game plays the other two, `end_and_means_2` and `negative_practical`: each has a ground formula that every instance would share (`more_important_ends`, `sufficient_evidence`; the extended layer's `excluded`).

| Family | Scheme | Compendium | In the game |
|---|---|---|---|
| F10 | practical_inference | 22.1 | extended |
| F10 | practical_necessary_condition | 22.2 | extended |
| F10 | practical_sufficient_condition | 22.3 | extended |
| F10 | practical_reasoning1 | 22.4 | `AS:practical_reasoning` |
| F10 | practical_reasoning2 | 22.1 | `AS:practical_reasoning_goal` |
| F10 | practical_goal | 22.5 | extended |
| F10 | end_and_means_1 | 22.6.1 | extended |
| F10 | end_and_means_2 | 22.6.2 | none (a ground formula every instance would share) |
| F10 | end_and_means_3 | 22.6.3 | extended |
| F10 | two_person_practical | 23 | extended |
| F10 | practical_analogy_positive | 8.1 | extended |
| F10 | practical_analogy_negative | 8.2 | extended |
| F10 | negative_practical | 26.2 | none (a ground formula every instance would share) |
| F10 | waste | 24 | extended |
| F10 | sunk_costs | 25 | extended |
| F10 | better_means | — | `AS:better_means` |
| F10 | end_and_means_bad | 22.6.1 (in part) | extended |
| F10 | end_and_means_less_bad | 22.6.1 (in part) | extended |
| F10 | sunk_costs_precommitment | 25 | extended |
| F10 | bridge_from_agent | — | extended |
| F10 | bridge_from_continuing | — | extended |
| F10 | incentive_prediction | — | extended |
| F15 | positive_consequences | 33.1 | `AS:consequences` |
| F15 | negative_consequences | 33.2 | `AS:negative_consequences` |
| F15 | negative_consequences_reasoning | 33.3 | extended |
| F15 | negative_consequences_prudential | 33.4 | extended |
| F15 | pragmatic_alternative | 34 | extended |
| F15 | threat | 35 | extended |
| F15 | ad_baculum | 35.1 | extended |
| F15 | fear | 36 | extended |
| F15 | danger | 37 | extended |
| F15 | slippery_slope_base_case | 49 | extended |
| F15 | bad_outweighs_good | — | `AS:bad_outweighs_good` |
| F15 | good_outweighs_bad | — | `AS:good_outweighs_bad` |
| F15 | greater_good | — | extended |
| F15 | positive_consequences_modal | 33.1 (in part) | `AS:consequences_modal` |
| F15 | negative_consequences_modal | 33.2 (in part) | `AS:negative_consequences_modal` |
| F15 | precaution | — | extended |
| F15 | bridge_from_possible_good | — | `AS:bridge_possible_good` |
| F15 | bridge_from_possible_harm | — | `AS:bridge_possible_harm` |
| F15 | harm_reduction | — | extended |
| F15 | finding_out_first | — | `AS:finding_out_first` |
| F15 | lesser_evil | — | extended |
| F15 | slight_consequence | — | extended |
| F15 | better_course | — | extended |
| F15 | pragmatic_evaluation_good | — | extended |
| F15 | pragmatic_evaluation_bad | — | extended |
| F15 | pragmatic_evaluation_good_modal | — | extended |
| F15 | pragmatic_evaluation_bad_modal | — | extended |
| F15 | bridge_from_causal_chain | — | extended |
| F15 | bridge_from_causal_chain_modal | — | extended |

**The engine's diagnostics.** The engine's own diagnostics (its automatic-inference profile) report a variable that no premise binds. The two condition schemes had the slice's only ones, as the critical review of 2026-11-23 found, and C2 removed them on 2026-11-24. Read again on 2026-12-24, none of the 51 has one: every variable of their conclusions, assumptions and exceptions is in a premise. Outside the slice, `regulative_rule`'s went with the rule family (proposal D019-D020-D024-D026, which names the agent in its premise `addressee_of(A,X)`, D105), and `ad_hominem`'s S remains.

**The decisions.** Version 3 listed, for the game's copies of its four schemes, D003, D004, D005, D006, D007, D009, D065, D070, D088, D089, D091 and D095. All are applied in the game (D006 was decided as no change): the register lists each so, and its audit of 2026-12-21 checked each in the code but D009 (`docs/decision-status.yml`). The schemes added since come with their proposals' decisions, D173 and D186. What the extended layer's 37 still need is not a decision: a person's verification of their questions, the questions' types and the weights (game-rules.md §9).

Decisions that apply to the slice as a whole: D063 (practical conclusions meet `should_be_performed`, with bridges for conclusions that name an agent), D064 (C003, an answer scheme from a consequence of the other sign that matters more: applied by C2), D065 (C005 and C021, how serious and on whom: applied by C3), D066 (the action itself: mitigation, another action, feasibility: coding rules, C3), D067 (rights and values stay apart: no change), D069 (harms of not acting: applied by C3), D070 (a side effect that outweighs), D072 (C022, what happens anyway: applied by C3), D074 (C011, the appeal to consequences as an objection: an undercutter of the argument it answers, by C3), D075 (answer schemes). D008 (modal consequences: applied by C3) and D009 (the game's question texts) concern the consequence schemes; D007 (the wording) and D009 the game's data.

## The first profile

What the bounded pilot (stage 3) can play and measure, once stage 2 is done.

- **Included:** the twelve schemes every game plays: `practical_reasoning1`, `practical_reasoning2`, `positive_consequences`, `negative_consequences`; the answer schemes D075 names for them, in `walton.yml` since C2: `bad_outweighs_good` (C003's consequence of the other sign, D064, which is also the side effect that outweighs, D070), `good_outweighs_bad` and `better_means`; the modal variants of the two consequence schemes with their bridges, in `walton.yml` since C3 (D008); and `finding_out_first`, the answer scheme for the bridges' exception (D095). All twelve joined the game at step C5.2.
- **Left out, and said so:** the other 39 schemes of the two families. Their decided changes are applied all the same, so that the family's formulas are closed. An extended game plays 37 of them, with generated questions no person has verified, and no game plays the other two; a pilot that reports on the first profile reports nothing about them. Taking one into the first profile is the next slice's step (plan §6, order 2).
- **Outside the slice, still in the game:** expert opinion, position to know, sign, analogy, values and Other. They stay playable; their results are not the first family's, and a report keeps them apart. Since change 6 (a), analogy plays its two-case form (D001) and backs questions of the slice (below), and sign's warrant to a practical conclusion is marked unreviewed, so that in the first profile sign concludes what should be done by no route (D103; game-rules.md §2, P5).

## The questions of the included schemes, today

| Scheme | Question | Locus | Pattern |
|---|---|---|---|
| AS:practical_reasoning | CQ:other_goals | exception | `incompatible_goal(P,G)` |
| AS:practical_reasoning | CQ:other_means | exception | `realize_more_effectively(P,G,A)` |
| AS:practical_reasoning | CQ:bad_outweighs | exception | `bad_outweighs(A,G)` |
| AS:practical_reasoning | CQ:side_effect | conclusion | — |
| AS:practical_reasoning | CQ:possibility | premise | `possible_bring_about(P,A)` |
| AS:practical_reasoning | CQ:best_means | exception | `bring_about_more_effectively(P,S2,A)` |
| AS:practical_reasoning_goal | CQ:conflicting_goals | exception | `incompatible_goal(P,G)` |
| AS:practical_reasoning_goal | CQ:other_means | exception | `realize_more_effectively(P,G,A)` |
| AS:practical_reasoning_goal | CQ:best_means | exception | `bring_about_more_effectively(P,S2,A)` |
| AS:practical_reasoning_goal | CQ:possibility | premise | `possible_bring_about(P,A)` |
| AS:practical_reasoning_goal | CQ:goal_possible | premise | `possible_goal(G)` |
| AS:practical_reasoning_goal | CQ:intervening_actions | exception | `intervening_actions(A,G)` |
| AS:practical_reasoning_goal | CQ:bad_outweighs | exception | `bad_outweighs(A,G)` |
| AS:practical_reasoning_goal | CQ:side_effect | conclusion | — |
| AS:consequences | CQ:likelihood | premise | `brings_about(A,G)` |
| AS:consequences | CQ:evidence | premise | `brings_about(A,G)` |
| AS:consequences | CQ:bad_outweighs | exception | `bad_outweighs(A,G)` |
| AS:consequences | CQ:too_slight | exception | `too_slight(A,G)` |
| AS:consequences | CQ:gain_discounted | exception | `gain_discounted_by_bearer(A,G)` |
| AS:consequences | CQ:side_effect | conclusion | — |
| AS:negative_consequences | CQ:likelihood | premise | `brings_about(A,G)` |
| AS:negative_consequences | CQ:evidence | premise | `brings_about(A,G)` |
| AS:negative_consequences | CQ:good_outweighs | exception | `good_outweighs(A,G)` |
| AS:negative_consequences | CQ:too_slight | exception | `too_slight(A,G)` |
| AS:negative_consequences | CQ:harm_discounted | exception | `harm_discounted_by_bearer(A,G)` |
| AS:negative_consequences | CQ:opposite_consequences | conclusion | — |
| AS:consequences_modal | CQ:modal_likelihood | premise | `may_bring_about(A,G)` |
| AS:consequences_modal | CQ:modal_evidence | premise | `may_bring_about(A,G)` |
| AS:consequences_modal | CQ:bad_outweighs | exception | `bad_outweighs(A,G)` |
| AS:consequences_modal | CQ:too_slight | exception | `too_slight(A,G)` |
| AS:consequences_modal | CQ:gain_discounted | exception | `gain_discounted_by_bearer(A,G)` |
| AS:negative_consequences_modal | CQ:modal_likelihood | premise | `may_bring_about(A,G)` |
| AS:negative_consequences_modal | CQ:modal_evidence | premise | `may_bring_about(A,G)` |
| AS:negative_consequences_modal | CQ:good_outweighs | exception | `good_outweighs(A,G)` |
| AS:negative_consequences_modal | CQ:too_slight | exception | `too_slight(A,G)` |
| AS:negative_consequences_modal | CQ:harm_discounted | exception | `harm_discounted_by_bearer(A,G)` |
| AS:bridge_possible_good | CQ:worth_finding_out_first | exception | `worth_finding_out_first(A,G)` |
| AS:bridge_possible_harm | CQ:worth_finding_out_first | exception | `worth_finding_out_first(A,G)` |

The four answer schemes ask no question of their own; their premises, as every premise no question of its scheme is about, can be challenged (`CQ:premise_acceptable`, on in every mode). Version 3's table had the side-effect question at practical reasoning's exception `side_effects(A,S1)`: D070 made that exception a harm that outweighs, `bad_outweighs(A,G)`, asked by CQ:bad_outweighs, and D095 (1) left CQ:side_effect the rebuttal route at the conclusion. CQ:evidence, at the inference in version 3, is asked at the premise `brings_about(A,G)`.

The backup edges into these questions: each answer scheme's, at the exception it concludes (`bad_outweighs_good` at CQ:bad_outweighs, `good_outweighs_bad` at CQ:good_outweighs, `better_means` at CQ:other_means, `finding_out_first` at CQ:worth_finding_out_first, which refuses Other, D095 (3)); positive consequences at CQ:opposite_consequences, and negative consequences at CQ:side_effect (D099 (1)), the rebuttals at a conclusion; sign at CQ:side_effect (D009; refused in a game with a profile, P5: D099 (3), and since change 6 (a) D103), CQ:possibility and CQ:goal_possible; and, since change 6 (a), analogy at every one of these questions but the two rebuttals and CQ:worth_finding_out_first (D057).

The decisions made this table so, and C5 applied them all: D004 gave `practical_reasoning1` the conflicting-goal exception, so CQ:other_goals asks it instead of the conclusion; D070 and D095 (1), above; D088 and D089 scope the possibility and better-means questions to the agent; D065 gave the consequence schemes `too_slight(A,G)` and the bearer exception of each side, with questions; D074's objection, that a consequence argument is offered for a claim's truth, is Other's relevance question with the direct undercutter of that inference, and no consequence scheme asks it (D095 (2)). Each question of the included schemes has the CQ answer contract's cases (item F, [c5-item-f.md](c5-item-f.md)): a legitimate answer accepted, an irrelevant, circular or mismatched one refused, and the other challenges and independent support surviving.

## The game's copies and the canonical formulas

They no longer differ. Since step C5.2 the game's data is generated from the catalogue, which takes `walton.yml`'s formulas for the slice: the game's `core.yml` holds the twelve schemes with `walton.yml`'s variables, premises, assumptions, exceptions and conclusions, formula for formula (compared on 2026-12-24). The catalogue's game-differs records for them are gone with the differences.

Four exceptions of those formulas have no question in the game: `practical_reasoning1`'s `promote_more_effectively(P,V,A)`, `positive_consequences`'s `better_alternative(A,G)` and `net_cost(A)`, and `negative_consequences`'s `net_benefit(A)`, the last three added by change 5 (proposal D173). The extended layer adds no question to a scheme of the core game (game-rules.md §9), so no game asks them yet.

## The proposals that close the slice

| Step | Decisions | Schemes |
|---|---|---|
| C2, practical reasoning: **done 2026-11-24** ([proposal D004-D075](proposals/D004-D075.md)) | D004, D005, D030 (with D063 for the two condition schemes and practical inference), D064 and D070, D075's first answer schemes, and the owner's D088-D091; D003 and D006 change nothing in `walton.yml` and are recorded so | practical_reasoning1, practical_reasoning2, practical_necessary_condition, practical_sufficient_condition, practical_inference, and the new answer schemes |
| C3, consequences: **done 2026-11-25** ([proposal D008-D074](proposals/D008-D074.md)) | D008, D065, D066, D069, D072, D074 (D064 was applied with C2); D067 changes nothing; D053's declarations, by the owner | positive_consequences, negative_consequences, negative_consequences_prudential, and the new schemes positive_consequences_modal, negative_consequences_modal, bridge_from_possible_good, bridge_from_possible_harm and harm_reduction |
| C4, the rest: **done 2026-11-26** ([proposal D022-D093](proposals/D022-D093.md)) | D063's conclusions and bridges, D022, D023, D031, D033, with D060, D062 and D093 | fear, danger, threat, ad_baculum, pragmatic_alternative, practical_goal, two_person_practical, waste, sunk_costs, end_and_means_1 |
| C5, the game ([plan](c5-game.md)): **done** (C5.1 2026-11-26, C5.2 2026-11-27, C5.3 2026-11-28) | D007, D009, D075's backup edges; game questions for C3's exceptions (too_slight, the bearer pair, worth_finding_out_first) and the weighing questions (D095 (1)); D074 through Other's relevance question (D095 (2)); the answer scheme for worth_finding_out_first in the game (in `walton.yml` since 2026-11-26, proposal D095), and Other refused there (D053, D095 (3), item F); C5.3, the owner's answers to C5's questions (D099) | the four game schemes and their answer schemes; the modal variants and their bridges (D008) |
| Change 5's catalogue ([proposal D173](proposals/D173.md)): **applied 2026-12-16** | D065's slight consequence (C005), D068 (C009), D083 (C004's exceptions `net_cost` and `net_benefit`, C010), C017's question and its answer, D139's sketch | incentive_prediction, lesser_evil, slight_consequence, better_course, the four pragmatic evaluations; exceptions added to positive and negative consequences |
| Change 6's catalogue ([proposal D186](proposals/D186.md)): **applied 2026-12-24**, in change 6 (a) | D083's domain versions (C008, C013), D038's bridges | greater_good, precaution, bridge_from_causal_chain and its modal form |

Each proposal goes the way of process.md §5: the proposal file and its view, `wag-cli --proposal`, the cleaning's gate and the registry with it applied, independent review until it is clean, then `edits.py`, the catalogue and the register. The decisions are taken (most under the owner's standing rule of 2026-11-22); a departure from a decision's text goes to the owner as a choice of its own.
