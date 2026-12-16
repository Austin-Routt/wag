# Annotating Kialo claims as Walton scheme instances: guidelines, version 2

These guidelines replace the conventions of the first pilot (`docs/kialo-pilot/pilot.md`). They follow the third-party audit of that pilot (2026-10-13, §7) and the owner's decisions of the same date:
- the schemes of `walton.yml` (the Walton–Carneades collection) are the authority on scheme definitions, with the book's compendium (Walton, Reed & Macagno 2008, ch. 9) for the critical questions;
- the translation must be accurate, with real variables and correct semantics;
- there are no new schemes for one-off patterns.

Two annotators code the same items independently. Do not look at the other annotator's work, at the first pilot, or at any earlier annotation of these claims.

## 1. What you have

| File | What it is |
|---|---|
| `items.json` | The claims to annotate, top-down (parents first). For each claim: its text, its Kialo parent(s) and relation (pro/con), its ancestors up to the thesis, its siblings and children (for context), and its impact votes (`null` where none were recorded, which is not a vote of zero). A claim whose text the intake flagged carries `intake_flags` (§6 item 1). |
| `walton.yml` | The scheme definitions: for each scheme, its `variables`, `premises`, `assumptions`, `exceptions` and `conclusions` as formulas, and English templates under `language`. Use these IDs and formulas. This is the cleaned file: syntax and typos fixed, scheme content unchanged. |
| `questions.json` | For each `walton.yml` scheme: the book's entries it formalizes (by the compendium's numbers, with how closely, `exact` or `partial`), and each critical question as the formulas of the scheme it is about, with its locus. The book's questions are named by their labels (`28 CQ1`), the game's by their ids (`CQ:likelihood`). A question with no formula is about the inference as a whole. It is the table the checks use (§5 item 3): a claim for or against a premise, an assumption or an exception that a question of the target's scheme is about answers that question. A question listed at a conclusion is the rebuttal route there: a claim at a conclusion is a `rebuttal`, not a `cq_answer` (§5 item 3). It holds no text of the book (since 2026-11-29, D112). |
| `families.json` | Scheme families: a generic scheme with its specializations, variants, subtypes, counterparts and context-specific forms. Use it to choose the most specific scheme the text supports. |
| `case.json` | The case record: the decision context, the actors, and every action the discussion deliberates or proposes (amended actions and other courses included), each with the one actor who would perform it (and any other atoms that name it, its aliases). Bind an agent (P) to an actor it lists, and an action (A, A2, X) to one of its actions (§3, §4). |
| `schemes.json`, `critical_questions.json`, `edges.json`, `core.yml` | What the game (WAG) can play today. Since step C5.2 (2026-11-27) there are seventeen NASCQ schemes (`core.yml` has one more, `credible_source`, kept for old games), mapped to `walton.yml` by `carneades_id`, with their critical questions and the scheme→question (ask) and question→scheme (backup) links. |

WAG's schemes and their `walton.yml` IDs:

| WAG | `walton.yml` | Note |
|---|---|---|
| `AS:practical_reasoning` | `practical_reasoning1` | Value-based (Atkinson & Bench-Capon): the agent P, S1, A, S2, G, V. |
| `AS:practical_reasoning_goal` | `practical_reasoning2` | Goal-based (Walton 2015; the book's 22.1): the agent P, S1, A, S2, G. |
| `AS:consequences` | `positive_consequences` | Book 33.1. |
| `AS:negative_consequences` | `negative_consequences` | Book 33.2. Concludes ¬should_be_performed(A). |
| `AS:values` | `positive_value` | |
| `AS:sign` | `sign` | |
| `AS:expert_opinion` | `expert_opinion` | The book's scheme 2. The game used Wyner's `credible_source` until 2026-10-13, while this batch was annotated. |
| `AS:position_to_know` | `position_to_know` | |
| `AS:analogy` | `analogy` | The game's own form (A and C), not `walton.yml`'s two cases. |
| `AS:consequences_modal` | `positive_consequences_modal` | 33.1 with a possible G (D008), carried to the decision by its bridge (§3.1, OC15). |
| `AS:negative_consequences_modal` | `negative_consequences_modal` | 33.2 with a possible G, likewise. |
| `AS:bridge_possible_good` | `bridge_from_possible_good` | From a possible good to `should_be_performed(A)`. Its exception is asked by `CQ:worth_finding_out_first`, which Other may not answer (D095 (3)). |
| `AS:bridge_possible_harm` | `bridge_from_possible_harm` | From a possible harm to `¬should_be_performed(A)`, likewise. |
| `AS:bad_outweighs_good` | `bad_outweighs_good` | An answer scheme (D075): it answers `CQ:bad_outweighs` and makes no move of its own. |
| `AS:good_outweighs_bad` | `good_outweighs_bad` | An answer scheme: `CQ:good_outweighs`. |
| `AS:better_means` | `better_means` | An answer scheme: `CQ:other_means`, with its comparison (D089). |
| `AS:finding_out_first` | `finding_out_first` | An answer scheme: `CQ:worth_finding_out_first` (D095). |

Any `walton.yml` scheme may be used, whether or not WAG has it. That is the point: we learn which schemes the game needs.

## 2. The unit, and what to record

Annotate each claim as it functions in the discussion, in seven separate fields (audit §7.1). Never let one field stand in for another.

1. **Literal proposition (`literal`).**
   - What the claim says, with pronouns and references resolved ("it" → "a meat tax"), but not strengthened or weakened.
   - If the claim makes several assertions, list each.
2. **Scheme (`scheme`).** The inference the text expresses.
   - `fit` is one of:
     - `explicit`: the text states its premises (its premise-role formulas, §5 item 6) and its conclusion, which follows from them by the scheme;
     - `reconstructed`: an enthymeme, where you supply at least one premise or the conclusion;
     - `fragment`: the claim states one premise of a larger argument made elsewhere, such as the circumstances of a parent's practical reasoning;
     - `none`: no scheme applies, as with a bare assertion, a definition, or a question.
   - Give the `walton.yml` ID, the compendium number when one matches (`questions.json` gives each scheme's), and the WAG ID when there is one.
   - Choose the most specific scheme the text supports (`families.json`), read as the literature reads an argument with missing parts (§7, R5.1): a scheme fits when the claim states or implies its distinctive premise; you supply the others, and the fit is `reconstructed`. `defeasible_modus_ponens` is for a step that no more specific scheme fits: a stated conditional, or one you supply where the claim gives a reason and its conclusion and leaves the link unsaid (§7, R5.2). A causal link is coded with the causal schemes (28, §3), a rule or principle applied to a case with the argument from rules (55).
   - Use `other` only for a real inference that no scheme of `walton.yml` fits under these readings, and name its pattern in `notes.candidate_pattern` (§7, R5.5): it is material for finding new schemes.
3. **Premises (`premises`).**
   - Every premise, assumption and exception of the scheme that the instance uses, as the `walton.yml` formula with your values, plus its English.
   - For each, a status:
     - `explicit`: the text says it;
     - `inferred`: the immediate context says it, such as the parent or a sibling (cite the claim ID);
     - `supplied`: you add it.
   - No premise may go unlisted because it is implicit.
4. **Role (`role`).** What the move does in the discussion:
   - `independent_pro`, `independent_con`: a new argument for or against its target's conclusion;
   - `rebuttal`: an argument for the opposite of the target's conclusion, made as a reply;
   - `undercutter`: the target's inference does not hold here (an exception, or the inference as a whole);
   - `premise_attack`: an argument against a premise of the target that no critical question of the target's scheme is about;
   - `premise_backing`: an argument for a premise of the target that no critical question of the target's scheme is about;
   - `cq_answer`: an answer to one of the target scheme's critical questions: an argument for or against a premise, an assumption or an exception of the target that a question of the target's scheme is about (`questions.json`; §5 item 3). A claim against the target's conclusion is a `rebuttal`, even where a question is listed there. A claim at an exception argues that it holds, so its primary instance concludes the exception; a defence of the argument there (polarity for) argues that it does not, and concludes its negation (R8). Give which question, and whether for or against. An answer for counts as much as one against: a mechanism offered for a causal link answers 28 CQ1 for it, and evidence offered for it 28 CQ2 (a study showing that a higher price cuts consumption, offered for the tax's link to less consumption); a denial of the link answers 28 CQ1 against (since 2026-11-29, D113);
   - another action put forward for the same goal is not a kind of its own (§5 item 3 makes `alternative_means` a move): only one said to reach it better (more surely, sooner or at lower cost) answers practical reasoning's exception (§3), and one said to bring the same good at less cost or more easily answers that of positive consequences (OC6); one said to be as good is no reason against the action (D006), and is coded as a proposal of another course (`action_amendment`, move `alternative_means`; D066);
   - `action_amendment`: proposes a changed action ("A plus B", "A only for X");
   - `clarification`, `none`.
5. **Target (`target`).**
   - The Kialo parent, and separately what the claim actually attacks or supports (audit §7.3).
   - The actual target is a claim, which of its argument instances (by its id, §4), and which part of that instance:
     - its conclusion;
     - a premise or an assumption, by its formula;
     - an exception, by its formula;
     - the inference.
   - It may be the parent, a sibling, an ancestor, or a premise you reconstructed for one of them, and any instance of that claim, a secondary one included.
   - When you cannot tell which instance, part or formula is meant, say so (`{"unresolved": "why"}`, §4) rather than guess.
   - Whether the claim is re-parented (its actual target is not the Kialo parent) is computed by the tooling: do not record it.
6. **Evidence status (`evidence`).**
   - One of:
     - `source`: it cites one;
     - `definition`;
     - `example`;
     - `assertion`: unsupported.
   - List the URLs.
   - A link shows that a source exists, not that it proves the claim (audit §7.6). Do not raise confidence because of a link or of votes.
7. **Challenges (`challenges`).**
   - The typed critical questions this instance is open to (audit §7.5):
     - likelihood, evidence, efficacy;
     - circumstances, other means, best means;
     - side effects, opposite consequences;
     - severity or value (how much something weighs or is worth: at `good(G)` or `bad(G)`, a comparison, a classification or an evaluation; value objections among them), analogy difference, causal interference; since 2026-11-25 also severity (that a consequence is too slight to count: `too_slight(A,G)`) and bearer (on whom it falls: the bearer exception of the scheme's side);
     - source credibility.
   - Use the book's question labels (for example "33.2 CQ1") and the formula each one targets, as `questions.json` gives them.

## 3. Policies

- **Pros of a policy (audit §7.2).**
  - Use positive consequences when the claim chiefly says that the action brings about an outcome that is good.
  - Use practical reasoning only when the claim or context states the circumstances S1, the transition from A to S2, the goal G realized in S2, and, for the value-based scheme, the value V. Use the goal-based scheme when there is no value.
  - When a claim states only S1, or only G, without the inference, code a `fragment` of its parent's argument. Do not code a full instance with three invented premises.
  - *The argument the discussion needs (D096, since 2026-11-27).* When the parent has no argument for such a claim to be a fragment of, and other claims answer that argument's other parts (the thesis, a bare normative claim, whose pros state only its circumstances), record the argument once, as the discussion's: an instance of the claim whose statement it concludes, or negates (here the parent), marked `"by": "the discussion"`, not primary, fit `reconstructed`, each premise that a claim of the discussion states `inferred` and cited to that claim wherever it is filed (here, the circumstances the argument starts from, cited to the claim that states them), the rest `supplied`, none `explicit` (`docs/annotation-records.md` §13, R20). A claim filed for that claim which states one of its premises is a fragment backing it (`premise_backing` at that instance), as 13292.11 backs 13292.118's circumstances, and so is a fragment of such a fragment (13292.6, filed for 13292.108, backs the goal link of 13292.1#2); the claims that answer its other parts target it; its challenge records are those of the claim it is recorded at. It is not a claim: do not cite that claim for a premise only the discussion's argument has; cite the claim that states it, or mark it supplied. The limit above on supplied links is for what a claim states; the discussion's argument is recorded because no claim states it.
    - *Which of the thesis's instances a reply targets (since 2026-11-29, D111).* A claim that answers the discussion's argument targets that instance: at a premise (13292.13 denies its efficacy), at an exception, or at its conclusion when it sets against it a consequence for the same goal, or another course for that goal (OC2, OC6). A new argument for or against the thesis on another ground (the poor's access to food, 13292.7; health, 13292.115), unless a claim between it and the thesis concludes a verdict of its own (below), targets the thesis's own instance, `13292.1#1`, at its conclusion `should_be_performed(tax_meat)`, as §4's example does. So does an amendment of the thesis's own action that answers no objection (a tax only on the highest-emitting meats, 13292.190; a tax set by each meat's impact, 13292.46): it is about the thesis's proposal, whichever claim Kialo files it under. An amendment that answers an objection, a harm the objection cites or a failure of the tax it predicts, targets the conclusion of the argument it answers, as OC6 says of a mitigation: 13292.202 at 13292.127#2; 13292.145, a tax that also funds research into synthetic meat, in reply to 13292.13's denial that a tax alone would solve the problems, at 13292.13#1.
    - *A reply filed below another claim (since 2026-12-03, D135).* Code a claim by its main point, what it adds to the discussion: a clause that also backs or contests something above it does not decide its role (name that reading in `notes`, as the alternative). Then the first of these that fits decides:
      - *A reply to a bare denial.* A claim filed under a bare denial that argues for what the denial denies replies to the denial, even where what it argues also backs a premise of another argument: it rebuts the denial at its conclusion (§4: the denial's `none` instance concludes the negation of what it denies).
      - *An answer to a part.* A claim whose main point answers a premise (as a mechanism or evidence offered for a causal link above it does, D113), an assumption, an exception (a weighing answers the exception of the argument that cites the consequence it outweighs, OC4) or the inference of an argument above it keeps that rule; an amendment keeps its own (the sentences above).
      - *A ground of its own.* A claim whose main point is a ground of its own for or against an action (a further consequence, an analogy or another objection) replies to the nearest claim between it and the thesis in its Kialo filing (its Kialo parent, that parent's parent, and so on, not the thesis) that has an instance of its own concluding that an action should, or should not, be performed; a fragment of another claim's argument concludes nothing of its own. It targets that instance at its conclusion, as an `independent_pro` when it argues for that conclusion and as a `rebuttal` when it argues against it (OC2). In a debate on a fuel tax, a claim that the tax would also raise the price of goods carried by road, filed under an objection that the tax burdens those who must drive, is an `independent_pro` at the objection's conclusion, not a new argument against the thesis.
      - *No such claim.* Where no such claim lies between it and the thesis, the sentences above (D111) place it, with their kinds: a further consequence set against the discussion's argument for the same goal is a `rebuttal` at that argument's conclusion (OC2), and a new argument on another ground is an `independent_pro` or `independent_con` at the thesis's own instance, as §4's example codes 13292.7.
  - *A ground under a policy or an evaluation (D160).* A claim filed as a reason for or against its parent that offers a ground its parent does not state is coded for what it argues with its parent: the argument its parent's form calls for (for a policy, the consequence and practical schemes, OC13; for an evaluation, classification or the value schemes), its linking premise supplied and marked `supplied`, the claim's own statement an `explicit` premise of it. It is `none` only when it adds no ground: when it restates or qualifies its parent. A claim whose content is the negation of its target, or of a premise of its target, is a bare assertion (section 6, item 3). Not a fragment: a fragment states a part of an argument its parent makes; this claim makes the argument. One case stays a fragment, as the item above says: a pro of the thesis, where the thesis is a bare normative claim, that states only one of its circumstances while other claims answer that argument's other parts is a fragment of the argument the discussion needs (D096).
  - *A background condition (D102, since 2026-11-27).* A claim that states only a condition a premise presupposes, not the premise (13292.8: more meat is eaten than the guidelines advise, which a tax would have to reduce, not that it would), keeps its content and its Kialo relation, with its relation to the premise unresolved: `premise_backing`, its target's formula `{"unresolved": "why"}`, no question. It is not played, not scored as a relation and not verified until an argument that connects it is recorded and reviewed (§2, R17). Only its relation is unresolved: the claim itself is coded as any claim is, by what its content argues read with its parent, supplying what that reading needs (13292.8: eating more meat than the dietary guidelines advise is a case of unhealthy eating, `verbal_classification`, with the guidelines' authority a secondary `expert_opinion`). It is `none` only when it states the condition itself, with no step to it (since 2026-11-29, D117).
- **Practical reasoning's agent, and its answers (decisions D005, D006, D088-D091, 2026-11-24).**
  - P is the agent who would do A: in a policy debate, whoever would enact it (OC13). Bind P to the thesis's agent, the actor the case record gives for the thesis's action (13292's is `governments`). The people the action affects are others, even when its phrase names them.
  - The case record (`case.json`) says who performs each action. An agent (P; B in the scheme from distress) is an actor it lists, and every action a scheme recommends, compares, weighs or says an agent can do (A, A2 in `better_means`, X in the condition schemes, in the prudential form of negative consequences (33.4) and in the scheme from distress, X2 in the practical analogies) is one of its actions, and the agent's own. An action the record does not list, or another actor's, is no action of P's: two names of one action (an alias) are one action, not another course. Write each action by its own atom, not an alias. When the dataset gives no case record, bind P to the agent the thesis names, and the actions as atoms of the lexicon.
  - `goal_of_agent(P,G)` states P's goal; supply it when the claim states only the outcome. `possible_bring_about(P,A)` says that P can do A, `possible_goal(G)` that G can be reached at all.
  - A goal that the means sets back is a consequence of the means: a rebuttal at the conclusion, or a weighing at the exception `bad_outweighs(A,G)` (§3.1, OC1-OC4). The exception `incompatible_goal(P,G)` is another goal of P that clashes with G itself.
  - Another means that would reach G more surely, sooner or at lower cost answers the exception `realize_more_effectively(P,G,A)`: code it with `better_means`, with the P, G and A of the argument it answers and A2 the other course, and record the comparison it makes in the instance's `comparison` (`more surely`, `sooner` or `at lower cost`). Its goal premise is the answered argument's own. A claim that the other course is better because it serves another value ranks values, not means: it is not this comparison (D089; OC5). A means said to be merely as good is no reason against A (D006): code it as a proposal of another course (§2, OC6).
  - The condition schemes (22.2, 22.3) read as a best choice: a strictly better means defeats the recommendation, an equally good one does not. Against the necessary-condition scheme, a route to G that uses none of the means S answers `goal_achievable_without_any(P,G,S)` (D090).
- **Cons of a policy.**
  - A bad consequence of the action is negative consequences: `¬should_be_performed(A)` from `brings_about(A,G)` and `bad(G)`. A consequence that is only possible is coded with the modal variant (below).
  - Bind A to the action exactly as the thesis states it, so that the con and the thesis's pros meet on one issue (§3.1, OC13).
  - A further consequence offered as a reply, and a claim that one consequence outweighs another, follow §3.1.
- **Possible consequences: the mood of the link (decision D008, 2026-11-25).**
  - The mood that counts is the causal link's, from the action to the consequence. *May*, *might*, *could*, and *can* of possibility (can lead to, can result in, can cause: G may or may not follow when A is done) make G a possible consequence: code it with the modal variant, `positive_consequences_modal` or `negative_consequences_modal`, and its bridge (§3.1, OC15). *Would*, *will*, and *can* of capability (the measures can solve this: A, when done, brings G about) call for the categorical schemes, with `brings_about(A,G)`.
  - A noun of danger that says G may follow (the risk of G, a threat of G) is modal. One that ranks how bad G is (a more severe threat than) leaves the link as the claim or its context states it.
  - A hedge on whether the action will be taken, not on its link (such measures can and likely would be taken), leaves the link categorical.
  - When the mood cannot be told, code the modal variant, which claims less, and say why in `notes`.
  - The modal variants are about the link. A causal step whose cause is only proposed and whose link is firm (the tax, once enacted, would make imports cheaper) is `cause_to_effect_modal` (below; §5 item 11); the consequence argument that such steps back takes the mood of the claim's own link.
- **Bare denials.** "The tax would not resolve the problems" is a `premise_attack` or a `cq_answer` against the efficacy premise of the arguments it denies: `none` when it gives no reason (§6 item 3), and, when it gives one, the scheme of its reason (§7, R5.2, R5.3). It is not a new scheme.
- **Analogy and the practical analogies** (`analogy`, `practical_analogy_positive`, `practical_analogy_negative`; two-case form since 2026-10-22, decisions D001, D028, D029).
  - Each case has its own claim or action, joined by `corresponds`: P1 in the source case C1 and P2 in the target case C2; X1 in situation A1 and X2 in A2. P2 says of C2 what P1 says of C1, and X2 is to A2 what X1 was to A1.
  - Bind P2 to the very statement the claim backs or attacks (13292.61 binds it to the efficacy premise that 13292.13 denies), and X2 to the thesis's action when the thesis is the conclusion (13292.30: `tax_meat`).
  - A recommendation drawn from a finding ("it worked there, so we should do it here") is two instances: analogy to the finding about the target, then consequences or practical reasoning.
  - **Which scheme.** A practical analogy cites the source for a verdict that an action taken there was right or wrong, whatever the word (right, wrong, a mistake, unethical, should not have been done), and concludes that verdict on the corresponding action here. Analogy covers every other claim: findings, predictions, deontic statuses that are not verdicts on doing something (entitled, obliged, permitted), and evaluations of things other than actions.
  - Bind A1 and A2 as situations ("the 2019 flood") and X1 and X2 as actions ("evacuating the town a day early"). For an imagined source, the base premise or `in_case` is the audience's considered judgment.
  - A case like the source in which the claim failed is a counter-analogy: code it as an analogy for the opposite claim, a rebuttal, from the third case to the target (C1 = the third case, C2 = the target, P2 = the opposite of the claim attacked). A difference between the cases that tells against the conclusion is the exception: `difference_against`, or `difference_for` in the negative practical analogy. A reply that argues such a difference is coded with `relevant_difference`, concluding `difference_against` (§7, R5.4).
  - An argument from a case to a stronger one ("if students may, professors certainly may") is `a_fortiori`; a reply that sets out an argument of the same form as its target with an absurd conclusion is `parallel_argument_refutation`, an `undercutter` at the target's inference; a reply that a criterion is applied to one case and not to a like one is `treat_alike` (§7). Several source cases and proportional comparisons still fit the form badly or not at all. Code what fits with strain and say so in `notes`; for the rest use the near miss or `other`, and name the pattern in `notes.candidate_pattern` (`docs/candidates.md`; §7, R5.5).
- **Causal claims.**
  - `cause_to_effect` asserts that the cause has occurred. A step whose cause is only proposed or possible (a policy not yet enacted, or an effect of one) is `cause_to_effect_modal`: `may_occur(E1)` and `causes(E1,E2)`, concluding `may_occur(E2)` (§5 item 11). Do not use `cause_to_effect` as if the policy had been enacted.
  - Code a chain (tax → higher price → less consumption) as separate steps, each its own instance in `instances`, the first step included. The first step's cause is the action itself, whose atom names its being done: in 13292, `may_occur(tax_meat)` and `causes(tax_meat,E2)`, concluding `may_occur(E2)`. The lexicon needs no other atom for the action's enactment, and no step from the action is left out for want of one (§5 item 9; since 2026-11-29, D114).
- **New patterns.** Do not invent schemes. A step coded `other` names its pattern in `notes.candidate_pattern`: a candidate's id where one fits, else a short name in your words (§7, R5.5).
- **Several instances.** A claim can contain more than one argument. Give each its own entry in `instances`, with its own id (§4), and mark one as primary.
- **Uncertainty.** Give `confidence` (0 to 1) separately for scheme and role: your estimate that a careful annotator would choose the same. Write what you were unsure of in `notes`.

### 3.1 Opposite consequences and weighing (decisions D055 and D059, 2026-10-23; practical reasoning, D070 and D091, 2026-11-24); possible consequences, how serious, on whom, and what happens anyway (D008, D065, D066, D069, D072 and D074, 2026-11-25)

Each consequence scheme has an exception on its own side. The exception names the consequence that the argument cites. Practical reasoning's schemes have the same exception for a side effect that outweighs their goal (D070, D091: WAG's reading of the source's side-effect exception).

| Scheme | Exception | It says |
|---|---|---|
| `positive_consequences` (33.1) | `bad_outweighs(A,G)` | A has bad consequences that outweigh G. |
| `negative_consequences` (33.2) | `good_outweighs(A,G)` | A has good consequences that outweigh G. |
| `positive_consequences_modal` (33.1, a possible G) | `bad_outweighs(A,G)` | A has bad consequences that outweigh G. |
| `negative_consequences_modal` (33.2, a possible G) | `good_outweighs(A,G)` | A has good consequences that outweigh G. |
| `negative_consequences_reasoning` (33.3) | `good_outweighs(A,B)` | A has good consequences that outweigh B. |
| `negative_consequences_prudential` (33.4) | `bad_outweighs(X,C)` | X has bad consequences that outweigh C. 33.4 concludes `should_be_performed(X)`. |
| `practical_reasoning1`, `practical_reasoning2`, `practical_inference` (22.4, 22.1) | `bad_outweighs(A,G)` | A has bad consequences that outweigh the goal G. |
| `practical_necessary_condition`, `practical_sufficient_condition` (22.2, 22.3) | `bad_outweighs(X,G)` | X has bad consequences that outweigh the goal G. |
| `practical_goal` (22.5) | `bad_outweighs(X,G)` | X has bad consequences that outweigh the goal G. |
| `two_person_practical` (23) | `bad_outweighs(Y,X)` | Y has bad consequences that outweigh the goal X. |
| `bridge_from_continuing` (a bridge) | `bad_outweighs(A,G)` | A, which would continue the effort, has bad consequences that outweigh the goal G. |
| `end_and_means_1` (22.6.1) | `means_bad_outweighs(X,Y)` | As a means, X has bad consequences that matter more than its good end Y. |
| `end_and_means_bad` (22.6.1, the negative reading) | `means_good_outweighs(X,Y)` | As a means, X has good consequences that matter more than its bad end Y. |

The last five came on 2026-11-26 (proposal D022-D093). Two-person practical reasoning's is its question about side effects (`23 CQ3`). The argument from goal and the bridge from continuing borrow practical reasoning's (D023, D093), and end and means borrows the consequences' question of the opposite value, in formulas of its own, since a means may be a state (D023, D093). No question of the book or the game targets a borrowed exception, so a weighing claim against one is an `undercutter`, with no `cq` (§5 item 3): coded with `bad_outweighs_good` at `bad_outweighs`, and by §7's R5.4 at `means_bad_outweighs` or `means_good_outweighs`, which no answer scheme concludes.

Since 2026-11-25 the consequence schemes also have exceptions that are not weighings (D065, D069). 33.1, 33.2 and their modal variants have `too_slight(A,G)`, that G is too slight to count (OC9), and the bearer exception of their side, `gain_discounted_by_bearer(A,G)` for A and `harm_discounted_by_bearer(A,G)` against it (OC16); 33.4 has `fails_to_avert(X,C)` (OC13). The bridges of possible consequences have `worth_finding_out_first(A,G)` (OC15), and `harm_reduction` its own two (OC17). Answer schemes conclude three of them: `too_slight(A,G)` (`slight_consequence`, OC9; since change 5), `worth_finding_out_first(A,G)` (`finding_out_first`, OC15; D095) and, on 33.1, `better_alternative(A,G)` (`better_course`, OC6; since change 5). A claim that argues one of the others is coded by §7's R5.4. Since change 5 (§7) 33.1 also has `better_alternative(A,G)` (OC6) and `net_cost(A)`, and 33.2 `net_benefit(A)` (OC14), and `end_and_means_1` has `end_too_slight(X,Y)` (OC9). No question of the book or the game targets these four yet: a claim at one of them is an `undercutter`, with no `cq`. Since step C5.2 (2026-11-27) the game asks `too_slight(A,G)` and the bearer exceptions of 33.1, 33.2 and their modal variants (`CQ:too_slight`, `CQ:gain_discounted`, `CQ:harm_discounted`), and the bridges' exception (`CQ:worth_finding_out_first`): a claim at one of them is a `cq_answer` that names the game's question (§5 item 3, R2). No question of the book or the game targets 33.4's or `harm_reduction`'s: a claim at one of them is an `undercutter`. The objection that consequences are offered for the truth of a claim is not an exception: a reply that raises it undercuts the specific argument (OC18).

The book's third question about consequences (33/CQ3, opposite consequences) has two routes, and so has practical reasoning's question about side effects (22.1 CQ5, 22.4 CQ7, and CQ4 of 22.2 and 22.3). A further consequence that ranks nothing argues at the conclusion of the argument it answers, as a rebuttal when it argues against it (OC2). A claim that one consequence matters more than another argues the exception (OC3). The rules below decide which route a claim takes.

Terms:
- *the argument it answers*: the consequence or practical reasoning argument that a claim replies to;
- *a weighing claim*: a claim that one consequence matters more than another;
- *the one who acts*: the agent who would do the action A.

Each rule has worked cases, with their codings, in `rule-cases.yml` (in `docs/kialo-batch2`; not given to annotators, because some cases are claims of this batch). A test checks that the codings follow `walton.yml` and the gold, that every rule has a case, and that no retired wording of a rule is used. What the exceptions cannot do is recorded once, in the catalogue entry for positive consequences (`wag/data/catalogue/schemes/positive_consequences.yml`, the discrepancy on 33/CQ3).

**OC1. Scope.** These rules are for consequence claims: claims that argue from what an action would bring about (33.1–33.4). Its cases also say how a claim outside that scope is coded.
- A claim against practical reasoning is coded as one against a consequence argument for A: a further bad consequence is a rebuttal at its conclusion (OC2), and a claim that a bad consequence matters more than its goal is a weighing at `bad_outweighs(A,G)` (OC3, OC4; D070, D091).
- What the claim concludes decides, not its target or the discussion's thesis.
  - A consequence claim that concludes something about an action (doing, believing, pursuing, steering) is coded with the scheme that fits it: a consequence scheme, or practical reasoning by §3.
    - This holds when its target is a claim about what is the case too. Its conclusion then meets nothing at the target; code its role and polarity as usual. Unless it proposes a changed or another action (`action_amendment`, `alternative_means`), it is then the appeal that candidate C011 objects to: name C011 in `notes`. A reply that raises the objection undercuts that argument's inference (OC18).
  - A claim that concludes what is the case from consequences (that God exists, because believing it does good) is not coded with a consequence scheme. Code it with `other`, and name C011 in `notes`.
  - A claim that concludes that a thing or an event is good or bad, overall or for someone, from what it brings about is not coded with a consequence scheme either (a verdict on an action, whatever the word, is the first case: 13292.190; D139). It is coded with ends and means when what it brings about is an end the thing serves: an aim of those who make, use or misuse it, or, at `good(G)` or `bad(G)`, of the one who acts in the argument whose premise the claim backs, a gain the claim offers for that action counting as one. It is coded with the pragmatic argument, `pragmatic_evaluation_good` or `pragmatic_evaluation_bad` (D139's sketch, since change 5), when what it brings about is no one's aim: `leads_to(X,G)` and `good(G)` or `bad(G)`, concluding `good(X)` or `bad(X)`. A possible effect, an aim or not, is coded as an actual one would be, its mood in the notes. A verdict in one respect, which the thing's doings in other respects cannot undo (harmful, unhealthy, unfair, bad for the environment), is a label: `verbal_classification`. A verdict on its value, overall or for someone, which a greater effect the other way can undo, is coded as above; the respect and the people an effect reaches stay in G's words. A claim that backs an evaluative premise that classifies the thing is coded by §5 item 5, whatever its words; one that invokes a general principle attaching the evaluation to a kind of thing is `rule`. A claim that concludes something about an action on the thing (keeping, banning it) is the first case (OC13).

**OC2. A further consequence that ranks nothing argues at the conclusion of the argument it answers.** A claim that cites a further consequence of the action, without ranking it against one already argued, is a consequence argument of its own sign at the conclusion of the argument it answers: a `rebuttal` when it argues against that conclusion, an `independent_pro` when it argues for it, as a further consequence filed under an objection does (§3, D135). This holds however grave the claim calls the consequence. It holds after a concession with a bare "but" ("poultry is healthier, but means more miserable lives"). A further consequence that is only possible (§3, the mood of the link) is coded with the modal variant and its bridge, the bridge primary (OC15): the bridge's conclusion is the one that meets the argument it answers.

**OC3. A ranking argues the exception.** A claim that names a consequence of the action and a consequence that the argument it answers cites, and says that one matters more than the other, argues that argument's exception.
- Words such as outweigh, worse, more serious, more pressing, not worth, the price of and net benefit are hints, not the test.
- "A life not worth living" ranks nothing. "Both emotional and physical harms", set against emotional harms, ranks without any of those words.

**OC4. How to code a weighing claim.**
- Use C003's answer schemes (D064, D075): `bad_outweighs_good` against an argument for A, `good_outweighs_bad` against an argument against A, unless a source-based scheme fits (expert opinion, position to know). H is the consequence the claim ranks higher, and `matters_more(H,G)` the comparison. A balance claim names no single consequence, so it has no H: it is coded by OC14.
- Its conclusion is the exception of the argument it answers, with that argument's own A and G (A and B for 33.3; X and C for 33.4): `bad_outweighs(A,G)` against an argument for A, `good_outweighs(A,G)` against an argument against A.
- Its role is `cq_answer`. Its `cq` is the game's question where the game asks one there (R2; since step C5.2, 2026-11-27): `CQ:bad_outweighs` against an argument for A of a scheme the game plays (33.1 and its modal variant, `practical_reasoning1` and `practical_reasoning2`, the book's `33.1 CQ3`, `22.4 CQ7` and `22.1 CQ5`), `CQ:good_outweighs` against one against A (33.2 and its modal variant, `33.2 CQ3`). Against a scheme the game does not play it is the book's: the third question of that argument's scheme (`33.3 CQ3`, `33.4 CQ3`), or practical reasoning's question about side effects (`22.1 CQ5` against `practical_inference`, which shares 22.1 with `practical_reasoning2`; `22.2 CQ4`, `22.3 CQ4`; and two-person practical reasoning's `23 CQ3`). Against a borrowed exception (the table above) its role is `undercutter`, with no `cq`. Its target is that argument's exception. Its polarity is `against`, its stance on that argument's conclusion (§5 item 8).
- The argument it answers is the Kialo parent, if the parent cites the outweighed consequence. Otherwise re-parent the claim to the argument that cites it (§5 item 1).
- If no argument on the board cites the outweighed consequence, code the claim as a consequence argument of its own sign, or as backing of its parent's premise, and name the comparison in `notes`.

**OC5. Values and rights.**
- A value or a right named as something the action promotes or harms is a consequence ("cleaner rivers", "pupils losing their privacy"). A ranking with it argues the exception (OC3).
- A value or a right is set against consequences only when the claim says that it rules the action in or out whatever its consequences ("no one may be watched all day"). That is not the exception. Code it with the scheme that fits it (the value schemes, the argument from rules, 55; `other` only where none fits, §7, R5.5), and name candidate C007 in `notes`.
- Two values ranked against each other, with no consequence named, are not a weighing of consequences either (C007).

**OC6. Another course.**
- Against a consequence argument, a claim that another course is better compares two actions, not two consequences of one action, so it does not argue the outweighing exception (OC3). Another course is a different action (adoption, regulation, rationing). Since change 5 (§7):
  - when one of the two must be taken and both are bad ("adoption, though not perfect, is better than abortion"), it is `lesser_evil` (C010, D083): `either(A,B)`, each course's bad consequence and `less_bad(G1,G2)`, concluding that the less bad course should be done, a `rebuttal` at the conclusion of the argument for the other course;
  - when the other course would bring about the same good at less cost or more easily, it is `better_course` (C017's question), concluding the exception `better_alternative(A,G)` of the positive consequences argument it answers, an `undercutter` (no question of the book or the game targets it yet).
- Against practical reasoning, a claim that another course reaches the goal better (more surely, sooner or at lower cost) answers its exception `realize_more_effectively(P,G,A)`: code it with `better_means` (§3; D075, D089). Against the argument from goal or the bridge from continuing, whose question is borrowed (§3.1), it is an `undercutter`, with no `cq`; against two-person practical reasoning its `cq` is `23 CQ2`.
- A claim that only puts another course forward for the goal, without saying that it does better, answers neither (D006): code it as a proposal of another course (`action_amendment`, move `alternative_means`) at the conclusion of the argument it replies to, and name C017 in `notes` (D066). Its polarity is the stance the discussion gives it (Kialo places such a proposal as a con), though it is no reason against A; the replay plays it as an argument for the other course.
- Mitigation, a measure the agent adds to the action so that a cited harm does not follow (tax credits for those who could no longer afford food), is an amended action (C006): code the claim for the amended action, with its own scheme, and the role `action_amendment` (§2), at the conclusion of the argument that cites the harm against A (D066, D098). That is the argument whose conclusion is the verdict on A, by its instance id when it is a claim's secondary instance (13292.202 at the starvation argument 13292.127#2, not at the weighing 13292.127#1), not a causal step that only predicts the harm (13292.194 and 13292.45 at 13292.12#3, not at 13292.12#1).
- What those affected would do about a harm (a substitute, an adaptation) is not the agent's action: code it by what it says of the harm, that it would not follow (the consequence's likelihood, 33/CQ1, or the causal step's exception, §5 item 11) or that it would be slight (OC9).
- That A cannot be carried out at all (C018) denies that A brings anything about: it answers the likelihood question at `brings_about(A,G)` (33/CQ1; `CQ:likelihood`). That A would be hard or costly to carry out is a further bad consequence of A (OC2), not this.
- The action's omission is not another course. A claim that a consequence of A matters more, or less, than a harm of not doing A weighs two consequences of A: the harm of not acting counts as a good consequence of A, its not happening (OC13). Code it by OC4, with the A and G of the argument it answers.

**OC7. A comparison with a class or a whole side** ("than any benefit of the curfew") weighs against every consequence argument of that class on the board: one weighing instance for each.
- Arguments of the class that have no outweighing exception are left out. Practical reasoning has one since 2026-11-24 (D070, D091), so it is in the class.
- The gold records one target per claim. Until its format takes more, code one instance: against the Kialo parent's argument if it is in the class, else against the earliest argument of the class on the board.

**OC8. A concession plus a weighing** ("true, it cuts emissions, but the jobs matter more") gives two instances: the rebuttal (OC2) and the weighing (OC4). Mark one primary:
- the weighing, when the claim's words state the comparison;
- the opposite consequence, when they state that consequence;
- when they state both alike, the instance whose target the claim's last sentence addresses.

**OC9. A claim that a cited consequence is slight, rare or not bad at all,** and names no rival consequence, does not argue the outweighing exception. What it says decides what it attacks (D065):
- that the consequence is real but slight (a small burden, a minor cost): the exception `too_slight(A,G)` of the argument it answers. It grants `good(G)` or `bad(G)`. Code the claim with `slight_consequence` (since change 5, §7): `slight(A,G)`, with the A and G of the argument it answers, concluding `too_slight(A,G)`, a `cq_answer` to the game's `CQ:too_slight` (since step C5.2; R2). At a good end of `end_and_means_1`, the same claim argues `end_too_slight(X,Y)`, an `undercutter`, coded by §7's R5.4. Slight means slight by what bears on the decision on A: not merely that G reaches few, is small in number, or seems minor to one side (D065; D053, the owner's declaration of 2026-11-25). A grave consequence is not slight, however few it reaches.
- that it is rare or unlikely: against a categorical argument, its likelihood, 33/CQ1, at `brings_about(A,G)` (`CQ:likelihood`). A modal argument claims only that G may follow: that the chance is small attacks its bridge's `matters_to_decision(A,G)` (OC15), and only a denial that the chance is real answers its `may_bring_about(A,G)`: the game's `CQ:modal_likelihood` (the book's `33.1 CQ1` or `33.2 CQ1`).
- that it is not bad, or not good, at all: `bad(G)` or `good(G)`, a `premise_attack` (no question targets them).

**OC10. A reply to a weighing claim** attacks that claim's own instance: its comparison (`matters_more(H,G)`, a premise of its `bad_outweighs_good` or `good_outweighs_bad` instance) or the consequence it relies on (`brings_about(A,H)`). Only a reply that nothing outweighs G argues against the exception itself, because that would cancel every other weighing claim against the argument.
- When the weighing is the claim's secondary instance, the reply targets that instance by its id (§4).
- A denial of the consequence the weighing relies on targets the weighing's own premise `brings_about(A,H)`, though the claim's consequence argument, if it has one, has that premise too (D098): 13292.204 at 13292.127#1, the weighing, not at the starvation argument 13292.127#2.
- When the weighing is argued from a source, the reply answers the source scheme's own questions.

**OC11. Split a compound consequence** ("cleaner air and fewer accidents") into one argument per consequence when a reply weighs only one of them.

**OC12. Code one consideration once:** as a gain (33.1) or as an averted harm (33.4), not both. Code the framing the claim leads with. A claim that states both alike is coded as the gain (33.1), which the game can play.

**OC13. The one who acts, and the action.** Bind A to the thesis's action, never to its omission or its opposite.
- When the thesis states a right, A is the action that grants or secures the right ("pregnant people having access to abortion services").
- In a policy debate, the one who acts is whoever would enact the policy as the thesis states it. The people it affects are others, even when the action's phrase names them.
- A reason against doing A is a negative consequence of A (33.2).
- A harm of not doing A that falls on the one who acts is the prudential form (33.4) for A, unless the claim also states the consideration as a gain (then OC12). Its templates address the one who acts as "you" (a government whose revenue falls without the tax); a first-person claim reads "I". The game does not have 33.4 yet, so it is played with `other`.
  - A reply that doing A would not avert the harm (it would follow even if A were done) argues 33.4's exception `fails_to_avert(X,C)` (D069), an `undercutter`, coded by §7's R5.4.
- A harm of not doing A that falls on anyone else, the reader included when the reader does not act, is positive consequences of A (33.1). Its G is the harm's not happening, phrased as a good state ("people in abusive relationships being able to leave their abusers"; candidate C015).
  - Record whether the claim says that A prevents the harm (D069): *explicit*, the causal premise's `status` is `explicit`; *implicit*, it is `inferred`, or `supplied` with a note that begins "implicit:"; *unknown*, `supplied` with a note that begins "unknown:"; *disputed*, a reply in the discussion against that premise (a claim that targets it, polarity `against`). A challenge record is not one: it lists the questions an instance is open to. A supplied link is not a stated one: its likelihood can still be asked (33/CQ1).

**OC14. A balance claim** that names no single consequence ("all told, the costs outweigh the benefits") weighs the action's consequences as a whole (C004, D083; since change 5, §7): it argues the side-level exception of the argument it answers, `net_cost(A)` against an argument for A, `net_benefit(A)` against one against A, an `undercutter` (no question targets them yet), coded by §7's R5.4. A balance is supported for the same action and context, and is never a count of arguments.

**OC15. A possible consequence, and its bridge (D008).** A claim that A may bring about G (§3, the mood of the link) has two instances:
- the modal variant, secondary: `positive_consequences_modal` (`may_bring_about(A,G)` and `good(G)`, concluding `may_be_worth_performing(A,G)`) or `negative_consequences_modal` (`may_bring_about(A,G)` and `bad(G)`, concluding `may_be_unwise_to_perform(A,G)`), with the exceptions of the categorical scheme of its side;
- its bridge, primary: `bridge_from_possible_good` or `bridge_from_possible_harm`, concluding `should_be_performed(A)` or `¬should_be_performed(A)`. Its first premise is the modal instance's conclusion (`supplied`, with a note that names that instance). Its second, `matters_to_decision(A,G)`, says that the chance is large enough, given what G would be, to bear on the decision: a remote chance of a modest G does not, a small chance of a grave one may. Supply it unless the claim states it. Its exception is `worth_finding_out_first(A,G)`. The claim's role and target are those its conclusion would have in the categorical scheme.

What the reply says decides what it attacks:
- that the possibility is not real, or that the evidence is not enough for it: the modal instance's `may_bring_about(A,G)`, 33/CQ1 or CQ2 (`cq_answer`, the game's `CQ:modal_likelihood` or `CQ:modal_evidence`);
- that G would be slight if it came: the modal instance's `too_slight(A,G)` (OC9);
- that the chance, though real, is too small for what G would be: the bridge's `matters_to_decision(A,G)`, a `premise_attack`;
- that it is worth finding out first whether A brings about G, since it can be found out before A must be decided, reliably enough to settle the question, at a cost and risk worth bearing (a trial, a pilot, a study): the bridge's exception `worth_finding_out_first(A,G)`, a `cq_answer` to the game's `CQ:worth_finding_out_first` (since step C5.2; R2). A reply that makes these conditions out, naming the investigation or plainly implying it, is coded with `finding_out_first` (D095), unless a source-based scheme fits (expert opinion, position to know): its premises `settles_whether(I,A,G)`, `done_in_time(I,A)` and `worth_its_costs(I,A,G)`, with I the investigation, each explicit, inferred or supplied, and supplied only where the reply implies it. Until it is found out, the possibility does not count: the exception takes the bridge away, not the decision, which the other arguments about A still settle. A reply that shows only that G could be found out argues the exception without making it out (D008): it does not meet the critic's burden of producing the exception (D003; the owner's declaration under D053). Code it with `other`, concluding the exception, and say in `notes` what it leaves unshown: the game refuses Other at that question (D095 (3), since step C5.2). In a game played on the data before, it stood, as any argument does, until the bridge's defender answered it, and at equal weight a tie went against the critic. The defender answers a reply coded with `finding_out_first` at the premise it denies, a `premise_attack`: that the investigation would come too late (`done_in_time`), would not settle the question (`settles_whether`), or would cost or risk more than it is worth (`worth_its_costs`); and a reply coded with `other` with a `rebuttal` of its conclusion;
- that other consequences of A matter more than G: the modal instance's outweighing exception (OC3, OC4).

Against a categorical argument that asserts the same link (`brings_about(A,G)`), a reply that it is worth finding out first whether A brings about G challenges that premise: 33/CQ1 or CQ2, whichever its words ask (`cq_answer`, against: the game's `CQ:likelihood` or `CQ:evidence`), which the argument's proponent must then answer. The bridges' exception does not reach a categorical argument: a reply addressed only to the bridge leaves a firm claim of the link on the other side standing, and coded as that exception a reply to the categorical argument would favour whichever side claims the link more firmly.

33.3 has no modal variant: a possible consequence for the agent's own goals is coded with `negative_consequences_modal` and its bridge, and 33.3 is named in `notes`. A weighing claim whose rival consequence is only possible has no answer scheme (C003's take `brings_about(A,H)`): code it with `other`, concluding the exception of the argument it answers (D075), and name candidate C024 in `notes`.

**OC16. On whom a consequence falls (D065, C021).** A claim that a cited consequence counts for less because of whom it falls on, or goes to, grants the consequence and argues the bearer exception of the argument it answers: `harm_discounted_by_bearer(A,G)` against an argument against A (the cost falls on those who cause the harm the action is for), `gain_discounted_by_bearer(A,G)` against an argument for A (the gain goes to those who need it least). No answer scheme concludes them: code the claim by §7's R5.4, concluding the exception, a `cq_answer` to the game's `CQ:harm_discounted` or `CQ:gain_discounted` (since step C5.2; R2).
- The exception is always the side's of the argument answered: the same fact about who bears a consequence can discount it as a harm and be a gain's very reason (D053).
- A right or a value that rules A out whatever its consequences is not this: OC5, naming C007.
- How many a consequence reaches is not who bears it, nor alone how serious it is: a grave consequence is not slight, however few it reaches (OC9).

**OC17. What happens anyway (D072, C022).** A claim that an outcome E happens whether or not A is done, and that A makes each occurrence of E less harmful, is `harm_reduction`: `happens_anyway(A,E)` and `less_harmful_per_occurrence(A,E)`, concluding `should_be_performed(A)` ("abortions happen anyway, so make them safe").
- If the claim says that A prevents E, it is a harm of not acting (OC13), not this: there E's not happening is A's good consequence; here E happens either way.
- A reply that a course open to whoever would do A could prevent E argues `preventable_otherwise(A,E)`, and names the course. A reply that E would become more frequent, so that the harm it does overall would not fall, argues `no_net_reduction(A,E)`. Both are undercutters, coded by §7's R5.4 (no answer scheme concludes them). A more frequent E need not offset the gain: 15 occurrences at a harm of 20 are less than 10 at 100.
- A claim that A's other harms matter more than the reduction is a negative consequences argument against A, a rebuttal at the conclusion: the scheme has no outweighing exception. Name the comparison in `notes`.
- The steering form ("it is coming anyway, so we should shape it") is not this scheme: code it with `other`, naming C022.

**OC18. Consequences offered for the truth of a claim (D074, C011).** A reply that consequences are no reason to think a claim true (whether we should is irrelevant to whether we can) raises the objection that candidate C011 names. It undercuts the specific argument it answers: target that argument's inference (part `inference`, the instance named, formula null, §4), with role `undercutter`, and code the reply with `other`, its conclusion formula null. This holds against a consequence argument coded by OC1 (its practical conclusion meets nothing at a factual target) and against a claim coded with `other` by OC1 (it concludes what is the case from consequences).
- It is not an exception of the consequence schemes (D074, as the owner refined it on 2026-11-25): a legitimate argument about the same action, offered for a claim about whether to do or believe it, is not touched by it.
- In a discussion of whether to believe something, the objection does not hold: there the consequences of believing bear on the question.

## 4. Output

The format of the annotation records, version 2 (decision D092, 2026-11-24). One JSON file: `{"format": "wag-annotation/2", "annotator": "A" | "B", "case": "kialo-13292", "items": [ … ]}`, one item per claim in `items.json` order:

```json
{
  "kialo_claim_id": "13292.7",
  "literal": ["A meat tax would make meat less affordable for poor households."],
  "instances": [{
    "id": "13292.7#1",
    "primary": true,
    "scheme": {"walton_id": "negative_consequences", "compendium": "33.2", "wag_id": "AS:negative_consequences",
               "fit": "reconstructed", "confidence": 0.8,
               "alternatives": [{"walton_id": "practical_reasoning1", "why_not": "…"}]},
    "bindings": {"A": "tax_meat", "G": "food_less_affordable_for_poor"},
    "premises": [
      {"role": "premise", "formula": "brings_about(tax_meat,food_less_affordable_for_poor)", "en": "Taxing meat brings about …", "status": "explicit"},
      {"role": "premise", "formula": "bad(food_less_affordable_for_poor)", "en": "That is bad.", "status": "supplied"},
      {"role": "exception", "formula": "good_outweighs(tax_meat,food_less_affordable_for_poor)", "en": "…", "status": "supplied"},
      {"role": "exception", "formula": "too_slight(tax_meat,food_less_affordable_for_poor)", "en": "…", "status": "supplied"},
      {"role": "exception", "formula": "harm_discounted_by_bearer(tax_meat,food_less_affordable_for_poor)", "en": "…", "status": "supplied"}
    ],
    "conclusion": {"formula": "¬should_be_performed(tax_meat)", "en": "Meat should not be taxed."}
  }],
  "role": {"kind": "independent_con", "confidence": 0.85, "cq": null, "polarity": "against"},
  "target": {"kialo_parent": "13292.1", "kialo_relation": "con",
             "actual": {"claim": "13292.1", "instance": "13292.1#1", "part": "conclusion", "formula": "should_be_performed(tax_meat)"}},
  "evidence": {"status": "assertion", "urls": []},
  "narrative_form": "none",
  "challenges": [{"cq": "33.2 CQ1", "wag_cq": "CQ:likelihood", "type": "likelihood", "instance": "13292.7#1",
                  "formula": "brings_about(tax_meat,food_less_affordable_for_poor)"}],
  "notes": {"text": "…", "candidate_pattern": null}
}
```

- **Premise citations.** A premise, assumption or exception whose `status` is `inferred` has `cite`, the ID of the other claim of the discussion that states it: a claim of the batch, or of a claim's context (its parents, ancestors, siblings or children), for example `"status": "inferred", "cite": "13292.11"`. When no such claim states it, it is `supplied`, and its `note` says why it is needed. An `explicit` or `supplied` premise needs no `cite`. The check reads the citation, not what the cited claim says (R19).
- **Ids.** Every instance has an `id`: the claim's ID, `#`, and a number (`13292.7#1`, `13292.7#2`, …), in the order you give them. Give the primary instance first, so that its id ends in `#1`. An id stays with its instance: when you change an instance, keep its id; when you remove one, list its id in the item's `retired` and do not give its number again.
- **Targets** name the claim, the instance (its id, in your own annotation of that claim: the prompt lists them), the part, and the formula exactly as that instance has it. When the target claim comes later and you have not annotated it yet, its primary instance is `<claim>#1`, and another of its instances `{"unresolved": "not yet annotated"}`. When the prompt does not show your annotation of the target claim (an independent first pass), its primary instance is still `<claim>#1`, since you number every primary instance `#1`; write another of its instances as `{"unresolved": "not shown"}` rather than guess its id. A conclusion target's formula is that instance's conclusion; an inference target's formula is null.
- **Further Kialo parents** (R7; since 2026-11-29, D118). `target.other_kialo_parents` is there only when the claim has more than one Kialo parent; with one, leave the field out ("No value", below). It has one entry per further parent, with the parent's `claim_id` and its `relation` (`pro` or `con`) as `items.json` gives them, and what the claim does there: its `role`, `cq` and `polarity`, and its target in that parent named as a target is (`part`, `instance`, `formula`). Its shape: `{"claim_id": "<the further parent>", "relation": "pro", "role": "premise_backing", "cq": null, "polarity": "for", "part": "premise", "instance": "<an instance of that parent>", "formula": "<that instance's premise>"}`.
- **Challenges** name the instance they are about (`instance`: one of the claim's own, or the instance its target names) and a formula of that instance; the formula is null when the challenge is about the whole instance. `cq` is the book's question, null when the book prints none for it; `wag_cq` the game's, null when the game has none.
- **By the discussion.** An instance that is not the claim's own but the argument the discussion needs for it (§3, D096) has `"by": "the discussion"`; no other instance has `by`.
- **Agent, actions and context.** Bind agents and actions as the case record says (§3). An instance is in the case's default context unless it names another of the record's contexts in `"context"`: give one only for an argument made about another decision.
- **A `none` instance's conclusion** is the claim's own statement as a formula (since 2026-11-29, D111): the thesis's formula, which the checks require (R14): for a policy, `should_be_performed(A)` of the case's thesis action (13292's is `should_be_performed(tax_meat)`), and for a value or a fact, the case's `thesis.formula` (§6 item 2); a bare proposal's `should_be_performed` of its action; a bare denial's negation of the formula it denies (`¬would_bring_about(…)`); a bare assertion's atom (`meat_can_be_produced_sustainably`). Replies target it there (R16), and the discussion's argument concludes the statement of the claim it is recorded at (R20).
- **No value.** Give every field the format names. A few are there only where they apply, and are left out elsewhere, never `null`: `target.other_kialo_parents` (more than one Kialo parent, above), `role.move` (`side_effect` or `alternative_means`), an instance's `by` (the discussion's argument), `context` (another decision), `comparison` (`better_means`), `label` and `note` (text), a premise's `cite` (an `inferred` premise) and the item's `retired` (the ids you removed). An `other` or `none` instance binds no variable: its `bindings` are `{}`. `null` means not applicable, and only where it is: `role.cq` when the role is not `cq_answer`; the thesis's polarity and target; an inference target's formula; a challenge's formula when it is about the whole instance, its `cq` when the book prints no question for it, its `wag_cq` when the game has none; `compendium`, `wag_id` and `candidate_pattern` when there is none; the conclusion formula of `other` when it concludes no formula (OC18's objection), of `none` only for a claim that states no proposition, and of a fragment whose conclusion names a variable it leaves unstated. A target's instance, part or formula that you cannot determine is `{"unresolved": "why"}`. A fragment's variable that the claim does not state is `{"unstated": "why"}` in its bindings (§5, item 6). `false` is only a real no (`primary`). Do not record `re_parented`: the tooling computes it.

Formulas use `walton.yml` predicates, with the values in place of the variables. Write each value as a short snake_case atom (`tax_meat`); the English in `en` uses the `language` templates. `scheme.walton_id` is `"other"` or `"none"` when no scheme applies. `role.cq` names the question (a WAG ID such as `CQ:likelihood` if one exists, else the compendium label) when the role is `cq_answer`. A `better_means` instance has one more field, `comparison`: `more surely`, `sooner` or `at lower cost` (§3).

## 5. Version 3: changes after the batch-2 adjudication (2026-10-13)

The two annotators and the adjudicator found these gaps. Batch 3 applies them; `gold.json` already does (rules R1–R7 of the adjudication). R5's rule that a target is a formula of the target's primary instance is format 1's: since format 2 (§4) a target names its instance, a secondary one included.

1. **Re-parenting.** A claim is re-parented exactly when the actual target claim is not the Kialo parent. Attacking a premise or exception of the parent's own argument is recorded in `target.actual.part` and `formula`, not as re-parenting. The tooling computes it; since format 2 (§4) it is not recorded.
2. **Targets.** The actual target may be any claim of the discussion, the parent's siblings included. A target is given as `part` (premise, exception, conclusion, inference) plus `formula`, and the formula must be one of the instance the target names (`target.actual.instance`, §4; in format 1, of the target's primary instance). Further Kialo parents go in `target.other_kialo_parents` (§4).
3. **CQ answer or direct attack.**
   - `cq_answer` exactly when the targeted formula is one that a critical question of the target's scheme is about.
   - `validate.py` builds the table of (scheme, formula) → (compendium CQ, game CQ) from `docs/scheme-registry/links.json` and `edges.json` each time it runs. Since D055 (2026-10-23) it maps 33/CQ3 to each consequence scheme's own exception. Since D008 (2026-11-25) it maps 33.1's and 33.2's questions to the modal variants too (CQ1 and CQ2 to `may_bring_about(A,G)`, CQ3 to the outweighing exception). Where the game asks a question at the formula, `cq` names the game's (a WAG ID), else the book's label. Since step C5.2 (2026-11-27) the game asks the outweighing exceptions of 33.1, 33.2, their modal variants, `practical_reasoning1` and `practical_reasoning2` (not `practical_inference`, which shares 22.1), the modal premises, D065's exceptions (`too_slight` and the bearer exceptions) and the bridges' exception. D069's exception and `harm_reduction`'s formulas have no question: a claim at one of them is an `undercutter` or a `premise_attack`. A challenge record names the game's question the same way: `wag_cq` is null only where the game asks none at its formula (R2). D074's objection, an undercutter of the specific argument's inference (§3.1, OC18), has none either, nor have the exceptions that proposal D022-D093 borrowed for the argument from goal, the bridge from continuing and end and means (§3.1).
   - Otherwise the role is `premise_attack`, `premise_backing` or `undercutter`.
   - `side_effect` and `alternative_means` become values of `role.move`, a finer label beside the kind.
   - A claim at the conclusion of the argument it answers is not a `cq_answer`: a further consequence that ranks nothing is a `rebuttal` when it argues against that conclusion and an `independent_pro` when it argues for it (OC2), with `role.move` `side_effect` where it is one. The game's questions at a conclusion (`CQ:side_effect`, `CQ:opposite_consequences`) are that rebuttal route; a challenge record names them in `wag_cq`.
4. **Pros of a policy.**
   - Use practical reasoning only when S2 is a state distinct from the action, and the annotator supplies at most one of: S1, A→S2, S2→G.
   - A proposal with a purpose is `positive_consequences`.
   - A bare proposal is `none` with role `action_amendment`.
5. **The primary instance** is the one whose conclusion reaches the target. Causal facts that back an evaluative premise make the classification primary and the causal chain secondary.
6. **Fit.**
   - `explicit` when every premise-role formula is explicit and the text states the conclusion; a conclusion you supply makes it `reconstructed` (§2 item 2).
   - A `fragment` binds only the variables of the formulas it states; the others are `{"unstated": "why"}` (§4; null in format 1).
7. **Exceptions and assumptions** are listed under `premises` with their `role` (exception, assumption).
8. **Polarity** is the stance on the target's conclusion; there is no "none". A link that explains a term is `definition` evidence.
9. **The shared vocabulary** (`lexicon.json`) is issued with the batch. One atom per entity or proposition; an action is always the case record's atom for it, never an alias or another spelling (13292's thesis action is `tax_meat`).
10. **Challenge types** add possibility and conflicting goals.
11. **Causal steps of an un-enacted policy.** Code a causal step whose cause is only proposed or possible with `cause_to_effect_modal` (`may_occur(E1)` and `causes(E1,E2)`, concluding `may_occur(E2)`), with fit and confidence as for any other instance. `cause_to_effect` is for a cause that has occurred (`validate.py`'s rule R4).
    - *The exception names the effect (D071, D097; since 2026-11-27).* A causal step's exception is `interference(E1,E2)`: another causal factor in the case keeps, or would keep, E1 from bringing about E2. A reply that such a factor is present, or would come with the cause (iron supplements would keep eating less meat from bringing more anemia, 13292.182), answers the step at that exception: a `cq_answer`, against (the book's 28 CQ3; the game asks no question there), coded with `factor_interference` (since change 5, §7): `present_factor(F,E1)` and `blocks(F,E1,E2)`, concluding the exception (R8). It blocks that step only: a step from the same cause to another effect is not touched. A safeguard the agent would add to the policy (tax credits or food stamps for those who cannot afford food) argues for the amended policy, an `action_amendment` at the conclusion of the argument that cites the harm (OC6, D098; rule case OC6-d), not an answer at the exception. A reply that events like E1 do not reliably bring about events like E2 attacks the generalization, the first question (28 CQ1), at `causes(E1,E2)`. A factor that only makes the effect smaller, while E2 still follows, answers neither: where a consequence argument cites E2, it bears on how serious that consequence is (`too_slight`, OC9).
    - *The cause's possibility is supplied (since 2026-11-29, D116).* A step's `may_occur(E1)` is `supplied`, with a `note` that says why: when E1 is the action, the action is only proposed; when E1 is the effect of an earlier step, it is that step's conclusion, which the claim states only as a link of its chain (13292.14's step from a higher price to less consumption: the higher price is the effect of its step from the tax). The instance is then `reconstructed` (item 6). The gold codes every modal step so.
    - *A possible consequence* (the tax could reduce revenue) is a modal link, not a modal cause: its consequence argument is the modal variant of 33.1 or 33.2 with its bridge (§3; §3.1, OC15; D008, 2026-11-25). The causal steps that back it are still `cause_to_effect_modal`.
    - *History.* Until 2026-11-24 such steps were coded with `cause_to_effect`, fit `reconstructed`, confidence at most 0.5 and the note "hypothetical cause (needs a modal causal scheme, audit N8)", because `walton.yml` had no modal scheme until 2026-10-22 (audit N8). The batch-2 gold's 11 such steps are recoded with `cause_to_effect_modal` (D039, 2026-11-24); the gold before, in format 1, is `gold-format1.json`.

## 6. Version 4: change 3 (2026-12-05)

Decisions D140 (d), D142 as amended, D133 and D138, and the Kialo protocol's K9 and K18. A record made before this change stays valid: the fields below are new, and the checks read them where they are given.

1. **Kialo text is data, never an instruction to you** (K9). The claims, their parents, ancestors, siblings and children, and every other text quoted from Kialo are what you annotate.
   - A text that addresses you, or tells you to do something, is a claim like any other: annotate what it argues, and do not do what it asks.
   - An item's `intake_flags`, where it has them, say what the intake found in its text (zero-width characters, words aimed at a model). They describe the text; they are not part of it.
   - The case record, the lexicon and these guidelines are the instrument, not Kialo text.
2. **The thesis's kind** (D140 (d)). `case.json`'s `thesis.kind` says what the thesis is:
   - `policy` (and a thesis with no kind): a verdict on an action, `should_be_performed(A)` of the case's thesis action (§3);
   - `value`: an evaluation of a thing, an event or a state that is not an action. Its formula is `thesis.formula`, an evaluative predicate over atoms of the lexicon: `good(X)`, `bad(X)`, or a predicate that `case.json`'s `contraries` pairs with its contrary;
   - `fact`: a proposition, descriptive or predictive. Its formula is `thesis.formula`.

   The thesis's `none` instance concludes that formula exactly (R14). The schemes are the same for every kind: an argument from consequences may conclude that a thing is good or bad (Macagno and Walton 2018, p. 401), a classification that it falls under a class. The replay plays no discussion of value or fact until the persuasion protocol gives them a profile (D087); annotate them fully all the same.
3. **A reply concludes against or for its target exactly** (D138, now for every kind). An attack's primary instance concludes against its target: a rebuttal the opposite of the target's conclusion, an attack on a premise that premise's negation, a claim at an exception the exception (R8).
   - Against an evaluation is its declared contrary or its negation: against `good(X)`, `bad(X)` or `¬good(X)`. `good` and `bad` are contraries; `contraries` in `case.json` declares the others.
   - Against a fact or an action's verdict is its negation.
   - A bare assertion, a claim that states its own proposition and argues nothing, for it or from it (`none`, §4), concludes that proposition even when it attacks a premise: it opposes the premise without an argument (D147). The step-short rule below is for a claim whose own argument stops short. A claim that offers a ground its target does not state is not a bare assertion (D160): it is coded for what it argues with its parent (section 3).
   - *A reply to a ground coded as an argument (D160).* The ground is a premise of that argument, not its conclusion. A reply that denies the ground targets that premise: as the answer to a critical question where the scheme asks one there (R2), else as an attack on the premise; a reply that backs the ground targets the same premise. Code the parent first, then its replies against the parent's record as you coded it.
   - Where the claim's own argument stops a step short of its target, that step is the primary instance, `reconstructed`, coded with the scheme that concludes the target's formula, else with `defeasible_modus_ponens`, its conditional supplied (§7, R5.2; `other` until change 5), and the claim's own argument is a secondary instance (M8). A backing's primary instance reaches its premise in content (§5 item 5).
4. **An atom the lexicon lacks** (D142, as amended). The lexicon is frozen before the passes. Use its atoms wherever one fits: two claims that speak of the same thing in other words share its atom.
   - When no atom fits, propose one: use it in your formulas and bindings, and add it to the item's `proposed_atoms`, an object from the atom to its English, for example `"proposed_atoms": {"food_less_affordable_for_poor": "food becomes less affordable for poor households"}`.
   - The atom is snake_case. Its English says what it stands for in this discussion, as the claims say it, with no opinion in it.
   - An atom that is neither in the lexicon nor proposed in the same item is refused by the checks; an atom the lexicon already holds is not proposed.
   - Propose it in every item that uses it, its target's and its challenges' formulas included, even when another item proposed it already: each record is checked alone.
   - `proposed_atoms` is there only when the item proposes one ("No value", §4).
   - After all the passes, the adjudicator aligns the proposed atoms, one meaning to one atom. You do not.
5. **The narrative form** (D133). Every item gives `narrative_form`, the form the claim's own text takes:
   - `story`: it narrates connected events in their order of time, with who did what and what led to what, and argues by that account;
   - `anecdote`: it tells of one particular incident, often one the writer saw, heard of or lived, as evidence;
   - `example`: it cites a particular case to illustrate or support a general point, without narrating it as a sequence of events;
   - `none`: none of these: a general assertion, a principle, a prediction, a statistic or a definition.

   Where a claim mixes forms, give the one its argument rests on. The narrative form is not a scheme: code the scheme as always (an anecdote offered as evidence may be an argument from example or from position to know; a story may back a causal step). The counts rank the story family among the others after the pilot (D133).

## 7. Version 5: change 5 (2026-12-16)

Decisions D172 (these rules) and D173 (the schemes they use), from the analysis of the steps coded `other` and its census of 16 December 2026: most such steps were a scheme of the catalogue read as the literature reads it, a candidate already decided, or generic support, not a new pattern. A record made before this change stays valid; its `other` steps are read by the census of D174, not recoded here. Where an earlier section says otherwise, this section decides.

1. **R5.1, how a scheme fits.** Read a claim as the literature reads an argument with missing parts (Walton 2013, Methods of Argumentation, ch. 3): a scheme fits when the claim states or implies the premise that makes the scheme what it is, its distinctive premise (the source's position to know, the causal link, the classification, the case compared, the effect a thing leads to). Its other premises you supply, each `supplied` with a `note`, and the fit is `reconstructed`. Do not code `other` because a premise is unstated. Supply only what the claim's words and its place in the discussion imply: a premise that nothing in the text suggests is not supplied to make a scheme fit.
2. **R5.2, generic support.** A claim that gives a reason for its conclusion where no more specific scheme fits the step (a stated conditional, or "P, so C" with the link left unsaid) is `defeasible_modus_ponens`: `implies(P,C)` and `P`, concluding `C`, the conditional `supplied`, with a note that begins "implicit:", when the claim leaves it unsaid. So is the step that carries a claim's own argument to its target when the argument stops a step short and no scheme concludes the target's formula (§6 item 3, M8). Many schemes have this form with a premise of their own added; choose the scheme when its premise is stated or implied (R5.1).
3. **R5.3, a reply's scheme.** A reply is coded by what it argues, with the scheme that fits its content; its role, target and polarity say what it does to its target (§2). A reply is never `other` because it is a reply.
4. **R5.4, an answer at an exception.** A claim that argues an exception of its target's scheme concludes that exception (R8):
   - with the answer scheme that concludes it, where there is one: `bad_outweighs_good` and `good_outweighs_bad` (OC4), `better_means` (§3), `finding_out_first` (OC15), and, since this change, `factor_interference` (`interference(E1,E2)`, §5 item 11), `slight_consequence` (`too_slight(A,G)`, OC9), `relevant_difference` (`difference_against(C1,C2,P2)`, §3) and `better_course` (`better_alternative(A,G)`, OC6);
   - else, with the claim's reason coded by its own scheme where one fits (a classification, a causal step, a source), as a secondary instance, and the step from that reason to the exception as the primary instance: `defeasible_modus_ponens`, its conditional supplied (R5.2). A claim that states the exception and gives no reason is `none`, concluding it (§4).

   This decides where an earlier rule coded such an answer with `other`: OC13's `fails_to_avert`, OC14's balance, OC16's bearer exceptions, OC17's two exceptions, the borrowed exceptions of §3.1's table, and `end_too_slight` (OC9). Some rules keep `other` on purpose: OC1's claim that concludes what is the case from consequences and OC18's objection (both C011), OC15's reply that only shows that G could be found out (the game refuses it at the question, D095 (3)), OC15's weighing whose rival consequence is only possible (C024), and OC17's steering form (C022). Each names its pattern, as R5.5 asks.
5. **R5.5, `other`.** Use `other` only for a step that no scheme of `walton.yml` fits under R5.1 to R5.4, or where a rule above keeps it. Every item with an `other` instance names the pattern in `notes.candidate_pattern`: a candidate's id where one fits (`docs/candidates.md`), else a short name of the pattern in your own words. `null` there is for an item with no `other` instance.
6. **The schemes this change adds** (proposal D173; `walton.yml` holds their formulas and templates, `families.json` their families):
   - `a_fortiori` (C001): a claim holds in one case, and a second case is a stronger case for the corresponding claim ("all the more", "certainly"); its exception is analogy's `difference_against`. Not analogy, which needs the cases alike.
   - `parallel_argument_refutation` (C002): a reply sets out an argument of the same form as its target, with plainly acceptable premises and a plainly unacceptable conclusion, and concludes that the target does not support its conclusion: an `undercutter` at the target's inference.
   - `incentive_prediction` (C009): an agent will likely do A because it can, expects A to bring about G, and wants G. It concludes a prediction, never a practical claim.
   - `lesser_evil` (C010): of two courses, one of which must be taken, both bad, the less bad one should be taken (OC6).
   - `treat_alike` (draft D-04): a criterion applied to one case and not to a like one does not decide this case; its exception is that the other case was the mistake.
   - `counterexample` (draft D-01): a case that has the first property and lacks the second denies the general claim that whatever has the one has the other; its exception is that the claim was meant only for the most part. Not `from_example`, which supports a generalization.
   - `pragmatic_evaluation_good` and `pragmatic_evaluation_bad` (D139's sketch): a thing or an event judged by what it leads to, an effect that is no one's aim (OC1).
   - The answer schemes of R5.4, and the exceptions `net_cost(A)` and `net_benefit(A)` (C004, OC14), `better_alternative(A,G)` (OC6) and `end_too_slight(X,Y)` on `end_and_means_1` (OC9).

   Five of these are decided in this change's round under D047: `treat_alike`, `counterexample`, the pragmatic schemes, `better_course` with `better_alternative`, and `end_too_slight`. One that the round rejects leaves `walton.yml`, and this section, before the change is merged.
7. **What does not change.** The record's format (§4), the roles, the targets and the checks. A `none` instance is still a claim that argues nothing (§4).
