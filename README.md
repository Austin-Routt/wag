# WAG: the Waltonian Argumentation Game

WAG is a turn-based argumentation game, and a research workbench around it.

- **The game.** Players put forward arguments built from Walton's argumentation schemes. They argue for or against any statement on the board (rebutting a conclusion, undermining a premise, undercutting an inference), and ask and answer the schemes' critical questions, for as many moves as the rules and the game's limits allow.
- **What decides the moves.** The game's rules ([`docs/game-rules.md`](docs/game-rules.md)) decide which moves are legal. A network of schemes and critical questions (the NASCQ, after Pyon & Ri 2022) gives each scheme its questions and the schemes that can answer them; an argument needs no question to be made. Carneades 4 labels every statement In, Out or Undecided after each move.
- **Who plays.** A seat can be a person, a rule bot, or a language model.
- **The research aims.**
  1. **Schemes.** Ground the game's schemes in real debate: annotate Kialo discussions as scheme instances, with models and people, and grow the scheme network from what the data shows.
  2. **Dialogue types** (added 2026-10-15). Play a game in any of Walton's dialogue types: persuasion, inquiry, deliberation, information-seeking, negotiation, and the quarrel (last). Find every type, and the shifts between them, in real discourse. The reference is [`docs/dialogue-types.md`](docs/dialogue-types.md).

  **The first aim comes first.** The focus is schemes, critical questions and a gold standard made from Kialo. Dialogue types follow once that gold exists ([plan §8](docs/plan.md#8-track-d-dialogue-types)).

**Status on 2026-12-26** (after change 6 (a)'s merge; the counts of schemes, questions and decisions are computed from this tree, and `tools/check_doc_counts.py` holds them to it in the gate and CI; those of the releases come from their recorded data, in the private workspace). New here? Start with [§0](#0-start-here).
- **Change 6.** Part (b), the engine, is merged: D103's rule, an attack on an inference by a scheme that concludes its undercutter (D184), and one identity for a proposition (D185). Part (a), the catalogue, the guidelines and the game's questions, is merged (2026-12-26; D186, D187, D188): the register's decided catalogue fixes, D083's two domain versions and two arity faults (proposal D186); the rule family (proposal D019-D020-D024-D026, with the owner's answers of 24 December to its choices (C1), (C4) and (C6)); three new schemes (proposal D188: `partial_ground`, and D176's `definition_unfolding` and `reductio`; its fourth, `track_record`, rejected in round 1 of the D047 review, is a candidate again); the game's analogy in D001's two-case form with D057's backup edges, sign's exception asked by CQ:other_event (D002) and D103's mark; and the guidelines' version 6. Its outside review (the D047 package, in three rounds) and its API gate (D121) came first: the gate refused it twice, and kept it on its third run; the owner accepted it.
- **The game** plays <!--count:played-->141<!--/count--> of the catalogue's <!--count:schemes-->156<!--/count--> schemes: <!--count:core_schemes-->17<!--/count--> in every game (<!--count:core_questions-->34<!--/count--> critical questions) and <!--count:extended_schemes-->124<!--/count--> more in the extended layer (<!--count:extended_questions-->171<!--/count--> questions). That count includes the extended layer, which the game's new-game form calls "not yet verified": its schemes and questions are generated from `walton.yml` and the catalogue, off unless a game asks for them, and each weighs 0.5 until a person verifies it ([`docs/game-rules.md`](docs/game-rules.md) §9); the replays ask for it. The other <!--count:left_out-->15<!--/count--> wait: <!--count:left_out_ground-->13<!--/count--> for ground formulas, `pop_scheme` for its two conclusions, and `credible_source`, which `core.yml` lists but no player can choose; change 7 is to make every scheme playable. `witness_testimony` plays, since D034 is applied. Prompt revision 4 is current ([`docs/protocol.md`](docs/protocol.md)).
- **The data:** seven Kialo discussions are released (13292, 14258, 31115, 34335, 24252, 58092, 50879: 485 claims), coded by several language models and reviewed by a model; none is final. Release v2 recodes their 307 released Other steps (the census settled 293 of them, D174): its kit is built and rehearsed, and it waits for the writer's replies. D073 was applied on 2026-12-23: the replay composes the side that moves along the target chain to the thesis (194 of the releases' 478 rows changed side, none its label).
- **The held-out test's design is approved** (D180, 2026-12-23: draft 3, with the full panel). It is registered after a comparable development run on the finished instrument.
- **Who made each value:** no record is verified by a person. The owner chose a census of models first (D143, D171).
- **The decision register:** <!--count:decisions-->188<!--/count--> decisions, <!--count:decided-->183<!--/count--> decided, <!--count:open-->5<!--/count--> open ([`docs/decisions.md`](docs/decisions.md)). On this branch [`docs/decision-status.yml`](docs/decision-status.yml) says <!--count:status_applied-->125<!--/count--> applied, <!--count:status_partial-->5<!--/count--> in part, <!--count:status_pending-->6<!--/count--> pending, <!--count:status_policy-->37<!--/count--> rules of process, <!--count:status_no_change-->6<!--/count--> kept as they were, <!--count:status_research-->4<!--/count--> research, and the open ones; `tools/check_decision_status.py` holds it to the register.
- **The book's text** may stay in the public repository: the owner settled this on 2026-12-24 (D043, as superseded; issue 6 below).
- **Where it is going:** the milestones of [plan §0](docs/plan.md#0-from-2026-11-22-the-order-of-work): release v2, which follows change 6 (a) by the same recode script as the releases; change 7, every scheme playable; the comparable development run and the held-out test (D180); the plan's last two discussions (1715, 34152).

**Status on 2026-12-21** (as it was then; after the third-party review of that day and the register's audit; the numbers are recomputed from the recorded data, in the private workspace, and from this tree).
- **The game** plays 128 of the catalogue's 144 schemes: 17 in every game (34 critical questions) and 111 more in an extended game (147 questions). The other 16 wait: 13 for ground formulas, `pop_scheme` for its two conclusions, `witness_testimony` for D034, and `credible_source`, which `core.yml` lists but no player can choose. Prompt revision 4 is current: an explanation says who decided a statement, a concession or a moderator ([`docs/protocol.md`](docs/protocol.md)).
- **The data:** seven Kialo discussions are released (13292, 14258, 31115, 34335, 24252, 58092, 50879: 485 claims), coded by several language models and reviewed by a model. Change 5 (accepted on 2026-12-21) added exceptions to three schemes, which the releases lacked; they were added as copies beside the releases (103 exceptions in 64 claims, D174), and every release passes the record contract (`validate.py`), a check the gate now runs where the workspace is at hand. None is final: release v2, the census's recoding of 293 settled steps, is next.
- **Who made each value:** no record is verified by a person. The owner chose a census of models first (D143, D171).
- **The decision register:** 179 decisions, 174 decided, 5 open ([`docs/decisions.md`](docs/decisions.md)). Where each one applies, and whether it is applied there, is in [`docs/decision-status.yml`](docs/decision-status.yml), which `tools/check_decision_status.py` holds to the register in the gate and CI: 83 applied, 9 in part, 36 pending (most wait for change 6, the catalogue's rule family and the engine's analogy and sign), 37 rules of process, 5 kept as they were, 4 research, and the open ones. On 2026-12-22 the owner kept two derivation rules of proof, unfolding a definition and reductio (candidates C028, C029), out of the catalogue until they are seen in a second source (D175); D176 takes them up then. The same day the owner chose a small deductive family, with arguments by rule for the steps that apply a theorem or a definition, where supported and appropriate (D177): its members are designed and wait for a test with an instrument that does not suggest their names. The owner then had the test built, with a fresh ChatGPT session voting beside Claude, Qwen and DeepSeek (D178): it was registered, built and rehearsed, and its answers are in: nine of the thirteen members pass as registered, two of them weakly, and go to the candidates process after the rule family. C028 and C029 had their second source in it, and the owner let both enter as far as the data supports it: it does, unfolding a definition strongly and reductio adequately, and both enter with change 6 (a) (D176). The owner then amended the design's P7 (D179): WAG does no mathematics itself, but a checked proof counts as evidence and can weigh more than an unchecked argument, through a scheme for a checked result (candidate C035), a mathematics context preset, and later a proof standard for every mathematical statement. The audit found one decided fix never applied: the replay still takes a move's side from the claim's stance on its immediate target (D073), which changes owners and scores, not labels.
- **Where it is going:** a test design with held-out discussions, for the owner's approval; release v2 with each step's context; change 6 in two parts; the last two discussions of the plan (1715, 34152).

**Status on 2026-12-14** (as it was then; the numbers are those of 13 December, recomputed from the recorded data, in the private workspace, by three independent reviews of that day and checked again; nothing has been released since).
- **The game** plays 114 of the catalogue's 130 schemes: 17 in every game (34 critical questions), and 97 more in an extended game (136 questions); the server's meta lists 115 schemes and 173 questions because Other, a player's own scheme (3 questions), is always open. Moves are checked by the NASCQ (rules S0 to S9, Q1) and Carneades labels the board. A debate's claim should be written as a formula (`should_be_performed(tax_meat)`) if the recommendation schemes are to reach it; a sentence is reached only by the schemes that conclude any statement (prompt revision 3 says so).
- **The data:** four Kialo discussions, coded by several language models, reviewed by a model and released at the "declared deviation" tier: 31115 (59 of 59 claims), 14258 (74 of 77), 13292 (50 of 50) and 34335 (61 of 63): 244 of 249 records. Replayed in the game, 208 of their 240 moves play as intended (86.7%, 95% interval 81.8% to 90.4%); the moves that carry a named scheme are 41.7% of them (14258: 15%), and 86% of those play as intended.
- **Who made each value:** no record is verified by a person. Consensus of three or more providers made 62% of 13292's fields (211 of 343), 30% of 14258's wave-2 part (45 of 151), 41% of 31115's (169 of 409) and none of 34335's (one voting provider: 430 of its 434 fields are one reviewer's choices among the coders'). A stand-in vote or the developer closed 45% of 14258's wave-2 fields and 44% of 31115's.
- **The decision register:** 171 decisions, 166 decided, 5 open ([`docs/decisions.md`](docs/decisions.md)).
- **Stage 2 has begun** (14 December): 24252 and 58092 are coded blind by three providers (ChatGPT, Claude Sonnet and Qwen), and 50879's word list is checked. The owner chose a census of models over a person's sample to validate the releases: at least three voting models per discussion, read with their dependence disclosed, and no model reviewing its own votes (D143 reaffirmed, D171). The Luisto story's screening is reconciled with a second edition by the same kind of census.
- **Where it is going:** the rest of stage 2b (50879) and stage 2c (1715, 34152), the catalogue's candidates from the data (D047, D165), a persuasion protocol with commitments (D087, D126), evidence (E1's step 2), and the AS2 and meta-argument trials of plan stage 4.

**Status on 2026-10-15** (as it was then).
- **Working prototype:** the game, the browser dashboard, the model players, and a first annotation pipeline. They are tested and run on Windows.
- **Weak link:** the scheme knowledge they share. The book, the Carneades collection and the game's data are not yet one verified catalogue. **Its skeleton exists since 2026-10-22:**
  - 130 entries generated from the sources, with a checker ([`wag/data/catalogue/`](wag/data/catalogue/README.md));
  - the 33 tier-1 entries drafted by model agents and checked by three independent ones (2026-10-22, [review part 12](docs/review-2026-10-22-part12.md));
  - nothing verified yet: only a person verifies.
- **Annotation so far:** every annotation was made by a language model; no person has checked it.
- **Dialogue types:** a reference is written. The game plays only persuasion so far.

The next step is therefore not more code. It is to align and verify that catalogue, then annotate against it ([the plan](docs/plan.md)).

**Since 2026-11-22** the order of work is [plan §0](docs/plan.md#0-from-2026-11-22-the-order-of-work): data-driven development with model and human players, family by family, from entries models have checked (marked provisional until a person verifies them). That day WAG moved to the schemes library's engine ([`CARNEADES_FORK.md`](CARNEADES_FORK.md)), and 63 of the register's 66 open decisions were taken under the owner's standing rule ([`process.md`](docs/process.md) §5).

**Contents**
0. [Start here](#0-start-here)
1. [How the pieces fit](#1-how-the-pieces-fit)
2. [Where things stand](#2-where-things-stand)
3. [Current issues](#3-current-issues)
4. [Where it is going](#4-where-it-is-going)
5. [Running it](#5-running-it)
6. [Every document](#6-every-document)
7. [Repository layout](#7-repository-layout)
8. [Sources and licences](#8-sources-and-licences)

## 0. Start here

**Read in this order.**
1. The status above, and the milestones in [plan §0](docs/plan.md#0-from-2026-11-22-the-order-of-work): what is done and what comes next.
2. [`docs/game-rules.md`](docs/game-rules.md): the game as implemented.
3. [`docs/kialo-batch2/guidelines.md`](docs/kialo-batch2/guidelines.md) and [`docs/kialo-protocol.md`](docs/kialo-protocol.md): how a Kialo claim is coded as scheme instances, and how many discussions are annotated and converged by models.
4. [`docs/process.md`](docs/process.md) and [`docs/decisions.md`](docs/decisions.md): how decisions are taken, recorded and applied.
5. [Running it](#5-running-it), and the gate that checks the tree.

**Words used here.**
- **The gate.** Two checks go by this name. *The gate* is `tools/check-all.sh`: every check of CI run at once on a working tree, each step PASS or FAIL ([Running it](#5-running-it)). *A change's gate*, or its API gate (D121): the annotators' prompt with the change is run once by the API on the calibration claims, and read by the rule the change's registration states before the run; by D121's rule the change is refused if, in any field, its losses on the claims both calibration runs coded right exceed the larger of one and that field's noise floor.
- **The census.** Validation by a census of models, in place of a person's sample (D143, D171): each discussion of stage 2 is coded by at least three voting models of different providers, read with their dependence disclosed; no value is called verified by a person (D045, D145). *Change 5's census* (D174) coded the 307 released Other steps again under change 5's rules: a step two counted voters coded alike is settled (293 of the 307).
- **Change N.** A numbered change of the annotators' instrument (the parts of their system prompt: the guidelines, `walton.yml`, the question map, the families and the game's NASCQ files) or of the engine. Each is registered before it is built, and its proposals are reviewed by a named model (the D047 package); a change of the prompt is kept only if its API gate keeps it, and the released records follow it by a recode script. Changes 1 to 5 are made; change 6 has two parts, (b) the engine, merged, and (a) the catalogue, the guidelines and the game's questions, built and waiting; change 7 is planned.
- **Release v2.** The second release of the seven development discussions (D174): each of their 307 released Other steps takes the census's code where it settled one, or stays open, through a kit that shows each step in its context (its words, its chain to the thesis, the thesis). One model writes, `validate.py` checks, a second model reviews, and the owner accepts.
- **Stand-in.** Made-up input in the place of one that does not exist yet, to rehearse a step: release v2's kit was rehearsed on stand-in replies, and the *stand-in release v2* they make is replayed on every game change since, to show that no label moves (D181 to D185). In the status of 14 December, a *stand-in vote* is a proxy's: a model the owner agreed to, whose vote closes a claim the reviewer gave to a person (D155).
- **The D047 package.** What a model the owner names answers in the owner's place (D047, as amended on 2026-12-12): each open candidate with its entry, the catalogue and the decisions already taken; the developer checks the answers against the registry before they are recorded. A change's package also holds its proposals, and the answer is their independent review: change 6 (a)'s is the outside review it waits for.
- **Waves.** The rounds in which Kialo discussions are annotated, each with one frozen instrument ([`docs/kialo-protocol.md`](docs/kialo-protocol.md) §11, K34): wave 0, the calibration on 13292 (and 67251 end to end); wave 1, 31115 and 14258; wave 2, 34335, 24252, 58092 and 50879 so far (stage 2b), with 1715 and 34152 left (stage 2c). A change of the instrument comes between waves.
- **Rule ids.** A letter, or two, and a number name a rule, and the letter says where it is:
  - S0 to S9, the NASCQ's checks of a move (S1 the scheme exists, S2 each variable has a value that names something, S7 the target is on the board, S9 the scheme can conclude what the move needs; S4 is no move check), and Q1 and Q2, the question protocol (a question about an exception or a conclusion is not asked alone; a question is asked once): [`docs/game-rules.md`](docs/game-rules.md) §2;
  - P1 to P6, the game profile's rules (the declared actors and actions; P5 leaves sign's warrant to a practical conclusion out, D103): §2;
  - A0 to A5, W1 to W4 and C1 to C4, the assert, why and concede moves (§10), and H1 to H3, revealing a hidden premise (§11);
  - R1 to R23, `validate.py`'s checks of an annotation record, the record contract ([`docs/annotation-records.md`](docs/annotation-records.md)); the guidelines' R5.1 to R5.5 and R6.1 and R6.2 are coding rules of their versions 5 and 6;
  - K1 to K44, the Kialo protocol's rules;
  - OC1 to OC19, the guidelines' rules for claims about consequences (§3.1) and about rules and their exceptions (§3.2), each with worked cases in [`rule-cases.yml`](docs/kialo-batch2/rule-cases.yml);
  - M1 to M9, the milestone decisions of 2026-12-03, kept in the private workspace; the guidelines and the register cite M8: where a claim's own argument stops a step short of its target, the step that reaches the target is the primary instance, and the claim's own argument a secondary one (D138).

  Test cases are named the same way in their own files (T, V, D, H and M in the replay's tests, A in item F's cases): such an id means what the file that cites it says.

## 1. How the pieces fit

```
  the book: Walton, Reed & Macagno (2008)        walton.yml: the Carneades collection
  what a scheme says, its critical questions     the formulas, scheme by scheme
                       \                          /
                        links.json: the book ↔ walton.yml   (drafted, not verified)
                                    |
                     THE CATALOGUE (planned: one verified entry per scheme,
                                    |          plus schemes derived from data)
                  +-----------------+------------------+
                  |                                    |
     the game's NASCQ (core + extended)    annotation guidelines and prompts
                  |                                    |
     WAG games: people, bots, models        Kialo claims → model annotators → reviewer model
     Carneades labels every statement          → your verdicts → gold → new schemes
```

## 2. Where things stand

| Part | State | What works | What is missing | Read |
|---|---|---|---|---|
| Game engine | Working; tested | Moves validated by the NASCQ (rules S0–S9, Q1); Carneades labelling; nine modes; rule bots; batch runs | <!--count:left_out-->15<!--/count--> of the <!--count:schemes-->156<!--/count--> schemes are not playable yet; <!--count:played-->141<!--/count--> are (<!--count:core_schemes-->17<!--/count--> since step C5.2, 2026-11-27, and <!--count:extended_schemes-->124<!--/count--> more in the extended layer, generated and not yet verified, [`docs/game-rules.md`](docs/game-rules.md) §9) | [`wag/README.md`](wag/README.md), [`docs/game-rules.md`](docs/game-rules.md) |
| Browser dashboard (`wag-server`) | Prototype, used on Windows | **Play:** dialogue and board views. **Models:** type a key, find a model, add it as a player. **Annotate:** runs, model review, your verdicts. Everything is saved in a data folder (`~/WAG`). | A catalogue browser; causes for verdicts | [`docs/prototype.md`](docs/prototype.md), [`docs/llm.md`](docs/llm.md) |
| Model players and traces | Working: tested with scripted models, and in one real Gemini run | **Providers:** Gemini, Claude, OpenAI-compatible (including local servers), an external command, a mock, a replay. **Traces:** every request, answer, token count and decision. | Measured play quality | [`docs/llm.md`](docs/llm.md), [`docs/protocol.md`](docs/protocol.md) |
| Text protocol | Working | Any chatbot can play by copy and paste (protocol 2) | | [`docs/protocol.md`](docs/protocol.md) |
| Evidence records | First slice in the game (E1) | Retained byte identity, selectors, source/target bindings, assessments, dependence records and two-party consent for consideration; in an inquiry of two players, a record set captured before play, offers, consents and withdrawals as moves, citations of admitted bindings, model prompts that quote the records as data, replay and resume ([`docs/e1-evidence.md`](docs/e1-evidence.md)) | Capture by WAG; assessments in play; moves about a source; the other game profiles (Track D); factual and inferential validation | [`docs/evidence-records.md`](docs/evidence-records.md), [`docs/evidence-implementation-plan.md`](docs/evidence-implementation-plan.md) |
| Kialo import | Working | A captured discussion becomes a game (one statement per claim, keyed by claim ID), or an annotation dataset; `wag-cli --kialo-check` imports a whole folder | | [`wag/README.md`](wag/README.md), [part 8 §2](docs/review-2026-10-15-part8.md#2-claims-merged-by-their-text) |
| Scheme sources | Aligned in a skeleton | `walton.yml` cleaned so that Carneades loads all <!--count:schemes-->156<!--/count--> schemes (the upstream 111, 110 of them since 2026-12-24, when `rule` was retired for its two forms by decision D026, the first upstream scheme a decision removes; the formalizations of compendium 33.3, 10.2 and 53, which the upstream collection has only in its category files; one written for 50, which it lacks; and the modal form of 28, cause to effect; all added by the owner on 2026-10-22; the first three answer schemes, added on 2026-11-24, decisions D064 and D075; five consequence schemes, added on 2026-11-25, decisions D008 and D072: the modal variants of 33.1 and 33.2, their two bridges, and the argument from what happens anyway; and five schemes of the first family, added on 2026-11-26, decisions D022, D031 and D063: the negative and graded readings of ends and means, the commitment form of sunk costs, and two bridges from conclusions that name an agent; and the answer scheme for the bridges' exception, added on 2026-11-26, decision D095; change 5's fourteen, added on 2026-12-16, proposal D173; and the rule family's four, added on 2026-12-24, proposal D019-D020-D024-D026: the two forms of argument from rules, `rule_evaluative` and `rule_prescriptive`, the established rule's actor form and the bridge from an exceptional case; and nine more of change 6 (a) the same day: proposal D186's six, `predicted_to_possible`, the two causal-chain bridges, the bridge from popular opinion, and D083's `precaution` and `greater_good`, and proposal D188's three, `partial_ground`, `definition_unfolding` and `reductio`, its fourth, `track_record`, removed on 2026-12-25 when round 1 of the D047 review rejected it); the book linked to it; families and pattern signatures | | [`docs/scheme-registry/README.md`](docs/scheme-registry/README.md), [`docs/walton-audit/REPORT.md`](docs/walton-audit/REPORT.md) |
| Scheme catalogue | Tier 1 drafted and checked (phase 1, step 2) | **Entries:** <!--count:entries-->156<!--/count-->, one per scheme, generated from the book links, `walton.yml`, the families and the NASCQ. **The game's data** (its NASCQ files and `core.yml`) is generated from the catalogue since 2026-11-26 (step C5.1, [`docs/c5-game.md`](docs/c5-game.md)), with the same values; the games played with the data of 15 October to 26 November 2026 replay with `--data wag/data/frozen/e7141ec8dea379bc`, and those played until step C5.2's switch (2026-11-27), when the game took the first family's schemes and questions, with `--data wag/data/frozen/afd3335a23f12f41`. **Questions** (on 2026-11-27): 257, with their formulas (212 from the book, 33 that only `walton.yml` implies, 2 derived, 10 the game's own; 55 with a game part). **Discrepancies:** <!--count:discrepancies-->211<!--/count-->, <!--count:discrepancies_tier1-->137<!--/count--> of them in tier 1's entries (the items of the entries' `discrepancies` lists). **Tier 1:** <!--count:tier1-->34<!--/count--> entries drafted and checked by models (33 until argument from rules was split in two, D026). **Statuses** on every work item. **Commands:** `wag-cli --catalogue-gen` and `--catalogue-check` (formulas, coverage, statuses, and a copy check against the book). | Verification by a person; tier 2's <!--count:tier2-->122<!--/count--> entries; the owner's decisions on the scheme changes tier 1 proposes | [`wag/data/catalogue/README.md`](wag/data/catalogue/README.md), [`DRAFTING.md`](wag/data/catalogue/DRAFTING.md), [`index.md`](wag/data/catalogue/index.md), [`docs/catalogue-alignment.md`](docs/catalogue-alignment.md) |
| Annotation | Seven discussions released; each passes the record contract (2026-12-21) | 485 released claims; earlier, the four of 2026-12-13 had 244 of 249 records from several model coders and a model reviewer, convergence with a status for every field (K41), replay through the game, validators in Python and Go | A person's verification of any record (none yet: the owner chose a census of models first, D143 and D171); a reference made independently of the models; the plan's last two discussions (1715, 34152); release v2 | [`docs/kialo-batch2/README.md`](docs/kialo-batch2/README.md) |
| Evaluation | Basic | Validation; per-field agreement and Cohen's kappa; a report per run; re-scoring from recorded calls | Acceptable answers, causes of disagreement, development and test sets, a probe set | [`docs/plan.md`](docs/plan.md) §5 |
| Dialogue types | Reference written; protocol expansion planned | `debate` and `solo` provide bounded persuasion-oriented argument play; `inquiry` has two players examine a claim together (the inquiry's cooperative relation, not its proof rules); the points modes have no assigned literature type | Commitment-aware persuasion; additional types; shifts; identification in data | [`docs/dialogue-types.md`](docs/dialogue-types.md), [plan §8](docs/plan.md#8-track-d-dialogue-types) |
| Carneades 4 | Working | A fork with validator and evaluation fixes, shared with the Kialo project | | [`CARNEADES_FORK.md`](CARNEADES_FORK.md) |

## 3. Current issues

In order of importance. Each issue links to the document that explains it. **This list is of 2026-10-15 and has not been revised since:** where it disagrees with the status of 2026-12-21 above or with [`docs/plan.md`](docs/plan.md) §0, those decide.

1. **The scheme knowledge is split, and the annotating model sees only part of it.**
   - The model gets all 130 formulas. It gets critical questions only where Carneades encodes them as assumptions or exceptions (70 schemes), plus the game's 34 questions for its 17 schemes. It gets no descriptions, no examples, and no contrasts between close schemes.
   - It is asked to cite the book's critical questions, which it never sees. In the first run it made one up.
   - See [part 7 §3](docs/review-2026-10-15-part7.md#3-the-questions).
   - **Since 2026-10-22,** the catalogue's skeleton aligns the sources scheme by scheme, and its 33 tier-1 entries are drafted and checked by models (paraphrased questions, descriptions, contrasts, examples, discrepancies). Nothing is verified by a person yet ([plan §2](docs/plan.md#2-phase-1-the-aligned-catalogue)).
   - **The game needs what no source gives.** The sources define each scheme on its own: only 10 of `walton.yml`'s 388 premise-side formulas are the conclusion of some specific other scheme. Which scheme answers which question, and most of the NASCQ's fields (kinds of claim, weights, cues, what each answer does), are WAG's own design, so far kept in no catalogue field. The plan now gives them one ([plan §6](docs/plan.md#6-phase-5-the-game-takes-the-catalogue), [part 13](docs/review-2026-10-22-part13.md)).
2. **The guidelines allow two answers in places, contradict each other once, and code four different things as "none".** "None" covers the thesis, bare premises, reasons that fit no scheme, and non-arguments. Most disagreements in the first Gemini run trace to this, not to the model. See [part 7 §2](docs/review-2026-10-15-part7.md#2-the-14-annotations-against-the-gold).
3. **The gold is one model's reading.**
   - Both batch-2 annotators and the adjudicator were runs of the same language model, and no person has reviewed them.
   - The data is 50 claims from one policy debate, using 13 of the 111 schemes.
   - See [part 7 §3](docs/review-2026-10-15-part7.md#is-the-annotation-data-enough).
4. **Models copy formulas by hand.** They add spaces and drop exceptions. The model should choose the scheme and its bindings, and the code should write the formulas. See [plan §3](docs/plan.md#3-phase-2-annotation-version-4).
5. **Cost.**
   - Each annotation call sends about 290,000 characters, one claim per call: the 13292 instrument's system prompt and the claim (about 81,000 tokens in Claude's count, [`docs/llm.md`](docs/llm.md); about 41,000 tokens on 2026-10-15).
   - Gemini 2.5 Flash's free tier allows 20 requests a day, so 50 claims take three days for one annotator.
   - See [`docs/llm.md`](docs/llm.md#the-free-tier-privacy-and-limits).
6. **Books in this public repository.**
   - **`docs/The New Dialectic.pdf`, the whole of Walton's 1998 book, was deleted on 2026-10-15,** but it is still in the history (commit f891090), which the owner decided on 2026-11-22 to keep as it is (D078). See [part 9 §5](docs/review-2026-10-15-part9.md#5-the-book-in-the-repository) and [part 10](docs/review-2026-10-15-part10.md).
   - `docs/book-catalogue/` transcribes the scheme book's schemes and critical questions as printed.
   - **`walton.yml`'s English templates repeat the book.** 173 of its 393 templates share eight or more words in a row with the compendium (measured 2026-10-22). The catalogue does not copy them ([`wag/data/catalogue/README.md`](wag/data/catalogue/README.md)).
   - The book's text stays in the current tree: the owner settled this on 2026-12-24 (D043, as superseded). The licences do not cover it ([`LICENSING.md`](LICENSING.md)).
7. **Current claim-centred play does not yet implement a complete dialogue protocol.**
   - WAG has no participant commitment stores or public claim-retraction moves; each future protocol needs explicit roles, move effects, duties, stages and outcomes. The current pass/concession rule is a game outcome.
   - The points modes match no dialogue type.
   - The second aim needs a protocol for each type and an annotation scheme for types and shifts. That is Track D, after the scheme catalogue.
   - See [`docs/dialogue-types.md`](docs/dialogue-types.md) §9 and [part 9](docs/review-2026-10-15-part9.md).
8. **Smaller known gaps.**
   - The book's cause to effect is modal; `walton.yml`'s was not (audit N8). On 2026-10-22 the owner added the modal form as `cause_to_effect_modal` ([CHANGELOG](docs/scheme-registry/walton-clean/CHANGELOG.md#changes-decided-by-the-owner)). Since 2026-11-24 the batch-2 gold codes its 11 hypothetical causal steps with it (D039); the version before, with `cause_to_effect` and the N8 note, is kept as `docs/kialo-batch2/gold-format1.json`.
   - Every book scheme now has a `walton.yml` scheme, and 1 `walton.yml` scheme (`defeasible_modus_ponens`) is not in the book. Three book schemes had none until 2026-10-22, when the owner brought in 10.2 and 53 from the upstream category files and had one written for 50, the precedent slippery slope; earlier versions said 6, from an older list.
   - Compendium 33.3 (reasoning from negative consequences) had no `walton.yml` scheme. The upstream collection formalizes it in a category file, under an id it already used; the owner brought it in as `negative_consequences_reasoning` on 2026-10-22 ([CHANGELOG](docs/scheme-registry/walton-clean/CHANGELOG.md#changes-decided-by-the-owner)).
   - On the same day the owner corrected five upstream schemes that drafting tier 1 found wrong (the same CHANGELOG section):
     - two conclusions that met no other scheme now conclude `¬should_be_performed(A)`;
     - negative value's conclusion and template, which said the opposite of the book, are corrected;
     - the consequence schemes have the exception for the book's question about opposite consequences (since 2026-10-23, an exception on each scheme's own side, D055; and the prudential form concludes `should_be_performed(X)`, D059);
     - the slippery slope's source year is corrected.
   - 16 compendium entries are linked to `walton.yml` only partly (21 of the 115 links are partial, 2026-10-23).
   - See [part 6](docs/review-2026-10-15-part6.md) and [the registry](docs/scheme-registry/README.md).

**Fixed on 2026-10-15** (part 7 §1, part 8 §2, part 9 §4):
- the context presets "Policy deliberation" and "Scientific inquiry" are renamed "Policy question" and "Scientific question": the game plays neither a deliberation nor an inquiry;
- the Kialo import kept apart claims with the same words: it had merged them into one statement, and refused the game when the merge closed a loop;
- the Annotate page no longer jumps to the top while a run works;
- the review works with one annotator;
- a used-up daily quota stops a run with a plain message, instead of retrying;
- the report is written when a pass ends;
- Gemini's default spacing is 13 s;
- the checkers ignore spaces in formulas.

## 4. Where it is going

**The goal** (the owner, 2026-10-22): WAG is to become a complete dialogue system, starting with argumentation-based dialogue, in which every argumentation scheme and critical question is playable in some context. The literature gives the first playable set; Kialo and other data, and play by people and models, refine and complete it.

The detail, with the effort and the "done when" of each phase, is in [`docs/plan.md`](docs/plan.md). How the work is done (statuses, agents, feedback from play, the decision register, the private workspace, the checks) is in [`docs/process.md`](docs/process.md).

| Phase | Goal | The work | Who |
|---|---|---|---|
| 1. Catalogue | One verified entry per scheme, aligned across the book, `walton.yml` and the NASCQ | **Generate** a skeleton from the existing sources (done 2026-10-22). **Draft:** paraphrased critical questions with their loci, descriptions, contrasts, examples. Tier 1 drafted and checked by models (done 2026-10-22). **Verify:** the 33 tier-1 schemes first, then the rest as the data needs them ([the alignment plan](docs/catalogue-alignment.md)). | A model drafts; a person verifies with the book (about 20–30 minutes a scheme) |
| 2. Annotation version 4 | Annotations that follow the catalogue | **Guidelines** as one decision procedure, with "none" split and the thesis given its conclusion form. **"Other"** with a structured proposal. **Prompts:** first candidates from an index, then the full entries. Formulas written by code; constrained JSON. | Code and guidelines; measured against version 3 |
| 3. Data | A gold people stand behind, beyond one debate | **Review** batch 2 in the dashboard. **Re-code** it under version 4. **Add** four to nine discussions of other kinds, and a probe set per scheme. | People, helped by model annotators |
| 4. Evaluation, alongside | Know what each change does | Acceptable answers; a cause for every disagreement; development and test sets; one change at a time; re-scoring from recorded calls; several models | Code, then routine |
| 5. The game takes the catalogue | Every scheme playable in some context | **Game fields** in the catalogue (derived by rule, judged with examples, calibrated by data and play). **The NASCQ and `core.yml` generated** from it. **Links across schemes** by rules. **Feedback from play,** tied to catalogue items. Derived schemes join the same way. | Code, then people and models playing |
| Track D. Dialogue types, after phase 3 | Play every type; find every type in data | **D0:** the reference (done). **D1:** the type in exports and guidelines, and a type catalogue. **D2:** persuasion with commitments, then deliberation, inquiry, information-seeking, negotiation, shifts; detecting quarrels; a playable quarrel last. **D3:** identification by dimensions and type, with agreement measured. **D4:** corpora per type. | Code, then people with model annotators |

**The next actions** are now the stages of [plan §0](docs/plan.md#0-from-2026-11-22-the-order-of-work) (2026-11-22): stage 2, the first slice (practical reasoning and the consequences), then a bounded Kialo and API pilot. The list below, of 2026-10-22, is kept for its history.

**The next actions of 2026-10-22** ([the alignment plan §4](docs/catalogue-alignment.md#4-order)):
1. **Protect and organize the work:** a generated status report, and the agents' briefs and tools in WAG. The private workspace, CI and the decision register are in place since 2026-10-22.
2. **The owner decides the open decisions** in the register, [`docs/decisions.md`](docs/decisions.md), by priority (confirmed on 2026-10-22). Decided so far: CI (D052); the analogy family in two-case form (D001, D028, D029), made on 2026-10-22 after two independent reviews of its proposal; declared polarity pairs (D053), whose check is still to build. New candidates go to the candidates registry, [`docs/candidates.yml`](docs/candidates.yml), grouped by family and pattern; its view is [`docs/candidates.md`](docs/candidates.md).
3. **The game's fields** for the 9 game schemes, and the generator that reproduces today's NASCQ from the catalogue.
4. **The verification protocol,** then a person verifies the <!--count:tier1-->34<!--/count--> tier-1 entries (about 10–15 hours), while the version 4 guidelines are drafted.

## 5. Running it

**On Windows, without installing anything.**
1. Run `wag-server.exe` (built with the command below, or a copy you were given).
2. It opens the dashboard at `http://127.0.0.1:8080`.
3. To use a model:
   1. In **Models**, choose a service and paste your key.
   2. Find a model, test it, and add it as a player.
   3. Play it in **Play**, or annotate with it in **Annotate**.

Everything is saved in `C:\Users\you\WAG`. See [`docs/llm.md`](docs/llm.md) and [`docs/prototype.md`](docs/prototype.md).

**From source** (Go 1.24 or later):

```sh
cd wag
go run ./cmd/wag-server            # the dashboard; --store DIR for another data folder
go run ./cmd/wag-cli               # a game in the terminal
go run ./cmd/wag-llm --help        # headless model games and annotation runs
go run ./cmd/wag-cli --kialo-check DIR   # import every captured Kialo discussion in DIR; report problems
go run ./cmd/wag-cli --catalogue-gen     # (re)generate the scheme catalogue's skeleton, keeping what was written, and the game's files from it
go run ./cmd/wag-cli --catalogue-check   # check the catalogue (--book FILE for the copy check against the book)
go run ./cmd/wag-cli --catalogue-show ID # a walton.yml scheme's formulas with their English readings
go run ./cmd/wag-cli --questions        # the annotator's map of each scheme's questions to formulas (wag/data/annotation/questions.json, D112)
go test ./...                      # all tests
GOOS=windows GOARCH=amd64 go build ./cmd/wag-server   # the Windows executable
```

**Checking annotation files:**

```sh
python3 -I docs/kialo-batch2/validate.py FILE.json
python3 -I docs/kialo-batch2/agreement.py A.json B.json
```

`FILE.json` is any annotation file, such as a run's `annotations/NAME.json`.

**The gate: every check at once** (Go, and Python 3 with PyYAML):

```sh
bash tools/check-all.sh UPSTREAM_WALTON_YML [LOGDIR]   # from the repository's root
```

It runs every step of CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) on the working tree, prints PASS or FAIL for each, keeps each step's log in `LOGDIR`, and exits 0 only if every step passes; a change is merged only when it does. `UPSTREAM_WALTON_YML` is the schemes library's `walton.yml` that the cleaning was written for (its SHA-256 is in the script; CI fetches it). Among the steps: the decision status held to the register (`tools/check_decision_status.py`), and the counts this README and the rulebook's §9 state held to the data (`tools/check_doc_counts.py`: `--list` prints every count it computes, `--write` puts them in the marked places). [`docs/process.md`](docs/process.md) §7 lists the checks.

## 6. Every document

**Start here**

| Document | What it is |
|---|---|
| This README | Where the project stands, its issues, its direction |
| [`docs/plan.md`](docs/plan.md) | The plan: the catalogue, annotation version 4, data, evaluation; the owner's open decisions |
| [`docs/annotation-records.md`](docs/annotation-records.md) | **The annotation records' identity contract** (format 2, D092): instance ids, exact targets, the case record of actors, actions and contexts, missing values kept apart, revisions and verification, and what agreement compares |
| [`docs/catalogue-alignment.md`](docs/catalogue-alignment.md) | The plan for complete coverage and alignment of the scheme catalogue: what is left, in which order, and when it is done |
| [`docs/proposals/`](docs/proposals/) | **Proposals for scheme changes:** the schemes as they would be, and examples rendered in English, for the owner to read before `walton.yml` changes ([`docs/process.md`](docs/process.md) §5). The first: [D001, D028 and D029](docs/proposals/D001-D028-D029.md), the analogy family in two-case form (applied 2026-10-22). The second: [D055 and D059](docs/proposals/D055-D059.md), sided opposite-consequences exceptions for the consequence family (applied 2026-10-23, after four independent reviews and a final check; its annotation rule is now [the guidelines' §3.1](docs/kialo-batch2/guidelines.md)) |
| [`docs/decisions.md`](docs/decisions.md) | **Every open decision,** with its priority, what it holds up and who decides it; generated from the register, [`docs/decisions.yml`](docs/decisions.yml) |
| [`docs/decision-status.yml`](docs/decision-status.yml) | **Where each decision applies, and whether it is applied there** (the catalogue, the game, annotation, the releases, the process), with its evidence and, where something is left, its blocker; `tools/check_decision_status.py` holds it to the register ([`process.md`](docs/process.md) §5) |
| [`docs/candidates.md`](docs/candidates.md) | **Candidates:** schemes, questions, exceptions and links WAG may need, generated from the registry [`candidates.yml`](docs/candidates.yml) ([`process.md`](docs/process.md) §8). Each has its verified sightings, the items it comes closest to, a checked sketch and rendered examples, and its relation to the schemes WAG has (new, variant, specialization, composition, addition or rule), checked against the sketch's computed distance from `walton.yml`. They are grouped by family and pattern so that similar ones are compared and decided together (D056, D063-D069, D072, D074) |
| [`docs/process.md`](docs/process.md) | How the work is done: one source of truth per fact, statuses, independent agents, feedback from play, the decision register, the private workspace, the checks |
| [`docs/review-2026-10-22-part13.md`](docs/review-2026-10-22-part13.md) | The owner's review of the goal: what the sources do not define, what the plan lacked, and the decisions of 2026-10-22 |
| [`docs/review-2026-10-22-part12.md`](docs/review-2026-10-22-part12.md) | Tier 1 of the catalogue drafted and independently checked; the owner's changes to `walton.yml`; the decisions left open |
| [`docs/review-2026-10-15-part7.md`](docs/review-2026-10-15-part7.md) | The first real model annotation run, reviewed; why "none"; what the model is given; whether the data is enough |
| [`docs/dialogue-types.md`](docs/dialogue-types.md) | **The reference on dialogue types:** what each type is, how types mix and shift, which arguments are proper in which type, how to recognise them, and what WAG needs to play and find them |
| [`docs/review-2026-10-15-part11.md`](docs/review-2026-10-15-part11.md) | An outside analysis of the grid and its empty cells, reviewed; dimensions (aim, situation, third party) recorded with the type; later types placed |
| [`docs/review-2026-10-15-part10.md`](docs/review-2026-10-15-part10.md) | A second check of the dialogue-type documents; whether there is a definitive grid of the types; advocacy and action-producing dialogue; the quarrel last; the book PDF deleted |
| [`docs/review-2026-10-15-part9.md`](docs/review-2026-10-15-part9.md) | *The New Dialectic* read in full: part 8 corrected; whether every type can be played and found; Track D; the book PDF |
| [`docs/review-2026-10-15-part8.md`](docs/review-2026-10-15-part8.md) | Walton's dialogue types from Aberdein's survey (corrected by part 9); Walton and Macagno's classification; the Kialo claim-merge bug, fixed |

**The game**

| Document | What it is |
|---|---|
| [`wag/README.md`](wag/README.md) | The Go module: its packages, commands and tests |
| [`docs/game-rules.md`](docs/game-rules.md) | The rulebook, as implemented: the board, moves, modes, scoring |
| [`docs/prototype.md`](docs/prototype.md) | Running and checking the browser prototype, step by step |
| [`docs/protocol.md`](docs/protocol.md), [`docs/protocol/`](docs/protocol/) | The text protocol by which a model or a person at a chat window plays; its JSON schemas and samples |
| [`docs/c5-game.md`](docs/c5-game.md) | Step C5: the game's data generated from the catalogue (C5.1), the game takes the first family (C5.2), and the owner's answers to its questions (C5.3) |
| [`docs/c5-item-f.md`](docs/c5-item-f.md) | Item F: for each question and answer route of the game's data, the outcome a move must have, written before its test (A1 to A11) |
| [`docs/g-journal.md`](docs/g-journal.md) | G: a model's paid reply kept before it is used, and a game resumed from its folder without asking the model again |
| [`docs/peer-to-peer.md`](docs/peer-to-peer.md) | True peer-to-peer play: a note for later, not scheduled |

**Evidence**

| Document | What it is |
|---|---|
| [`docs/evidence-records.md`](docs/evidence-records.md) | Evidence as records (D076, D077): the design, and its first offline checks |
| [`docs/evidence-theory-review.md`](docs/evidence-theory-review.md) | The literature review of evidence theory behind that design (2026-11-22) |
| [`docs/evidence-contract.md`](docs/evidence-contract.md) | The offline record contract `wag-evidence` checks (`wag-evidence/0.1` and `0.2`) |
| [`docs/evidence-implementation-plan.md`](docs/evidence-implementation-plan.md) | How evidence enters the game, step by step, and how each step is evaluated |
| [`docs/e1-evidence.md`](docs/e1-evidence.md) | E1, the plan's step 1: evidence records in the game, in an inquiry of two players |

**Language models**

| Document | What it is |
|---|---|
| [`docs/llm.md`](docs/llm.md) | The dashboard, providers, profiles, keys, limits, traces, annotation runs and their files |

**Schemes**

| Document | What it is |
|---|---|
| [`wag/data/catalogue/README.md`](wag/data/catalogue/README.md), [`DRAFTING.md`](wag/data/catalogue/DRAFTING.md), [`index.md`](wag/data/catalogue/index.md) | **The scheme catalogue:** one entry per scheme, its format and statuses, its checks, what the skeleton found; how to draft and verify an entry; the index of all entries |
| [`docs/scheme-registry/README.md`](docs/scheme-registry/README.md) | The cleaned `walton.yml`, the book links (`links.json`), families, pattern signatures |
| [`docs/scheme-registry/nascq-edges.md`](docs/scheme-registry/nascq-edges.md) | Every critical question of the game, and every answer it allows |
| [`docs/walton-audit/REPORT.md`](docs/walton-audit/REPORT.md) | The audit of the Carneades Walton collection |
| [`docs/book-catalogue/catalogue.md`](docs/book-catalogue/catalogue.md) | The book's pp. 1–138 catalogued (contains book text: see issue 6) |
| [`docs/first-family.md`](docs/first-family.md) | The first family, practical reasoning and the consequences: what the slice holds, what each scheme still needs, and which proposal closes it |
| [`docs/migrations/`](docs/migrations/) | Two migrations of `walton.yml` with their checks: D081's source dispositions and property-scoped sorites, and D084's `is_a/2` in place of the engine's reserved `is` |

**Kialo annotation**

| Document | What it is |
|---|---|
| [`docs/kialo-pilot/pilot.md`](docs/kialo-pilot/pilot.md) | The first pilot: 20 claims |
| [`docs/kialo-batch2/README.md`](docs/kialo-batch2/README.md) | Batch 2: 50 claims, two annotators, agreement, gold, the game made from it |
| [`docs/kialo-batch2/guidelines.md`](docs/kialo-batch2/guidelines.md), [`adjudication.md`](docs/kialo-batch2/adjudication.md) | The guidelines, version 6 on this branch (version 2's text, with versions 3 to 6 in its §5 to §8), and how each disagreement of batch 2 was decided |
| [`docs/d086-first-gold.md`](docs/d086-first-gold.md) | The first gold (D086): its plan, its rounds of review and their checks |
| [`docs/kialo-protocol.md`](docs/kialo-protocol.md) | **The Kialo protocol,** registered: taking in, sampling, annotating and converging many discussions by models (rules K1 to K44), its measures and the held-out test, the waves; with a dated list of its changes |
| [`docs/kialo-routes/`](docs/kialo-routes/README.md) | The protocol's code: the three annotation routes (API, package, Markdown), the lexicon and its alignment, convergence (`converge.py`), the scheme check (`ask_check.py`), the migrations of released records, each with its tests |

**Carneades**

| Document | What it is |
|---|---|
| [`CARNEADES_FORK.md`](CARNEADES_FORK.md) | The fork in `carneades-4/`: its commits, and how to update it |

**Reviews, in order** (each answers one round of the owner's questions and records the decisions):

| Document | What it covers |
|---|---|
| [`review-2026-10-13.md`](docs/review-2026-10-13.md) | Code review of the game; bugs fixed |
| [`part 2`](docs/review-2026-10-13-part2.md) | The game designs, the CLI reviews, Pyon & Ri's NASCQ |
| [`part 3`](docs/review-2026-10-13-part3.md) | The game restated, the browser prototype, Kialo, the Walton collection |
| [`part 4`](docs/review-2026-10-13-part4.md) | A test game, readability, model players, weights, contexts, the Kialo plan |
| [`part 5`](docs/review-2026-10-13-part5.md) | Six points: statements, protocol 2, the registry, the compendium, an audit of the pilot |
| [`part 6`](docs/review-2026-10-15-part6.md) | A third-party audit reviewed, the model layer, the evidence for the schemes |
| [`part 7`](docs/review-2026-10-15-part7.md) | The first real annotation run |
| [`part 8`](docs/review-2026-10-15-part8.md) | Dialogue types (Aberdein 2020); Kialo claims keyed by ID |
| [`part 9`](docs/review-2026-10-15-part9.md) | *The New Dialectic* (Walton 1998); dialogue types as a second aim |
| [`part 10`](docs/review-2026-10-15-part10.md) | A second check; the grid, advocacy and action; the quarrel last; the book PDF deleted |
| [`part 11`](docs/review-2026-10-15-part11.md) | The grid's dimensions and empty cells; candidate and later types |
| [`stages 0 and 1`](docs/review-2026-11-22-stages.md) | ChatGPT's review of stages 0 and 1 (2026-11-22): what was adopted, refined or left open |

## 7. Repository layout

| Path | What |
|---|---|
| `wag/` | The Go module |
| `wag/cmd/` | `wag-server` (the dashboard), `wag-cli` (terminal games, lint, tournaments), `wag-llm` (headless model games and annotation), `wag-evidence` (offline evidence records) |
| `wag/internal/` | `game`, `nascq`, `carneades`, `registry`, `catalogue`, `kialo`, `llm`, `annotate`, `evidence`, `server` (with the web page) |
| `wag/data/` | The game's data (`nascq/`, `schemes/`) and the built-in annotation dataset (`annotation/`), embedded in the binaries; the scheme catalogue (`catalogue/`) |
| `docs/` | Everything above; `kialo-batch2/` also holds its data and Python checkers |
| `carneades-4/` | The Carneades 4 fork ([`CARNEADES_FORK.md`](CARNEADES_FORK.md)) |
| `tools/` | **The gate,** `check-all.sh`: every check of CI on a working tree ([Running it](#5-running-it)). The checks it runs beside the Go and Python suites: `check_decision_status.py`, the decision status held to the register, and `check_doc_counts.py`, the counts of this README and the rulebook's §9 held to the data, each with its test; `check-registry.sh` with `check-registry-result.py` and `test_registry_gate.py`, the registry check, which tolerates no error; `engine-tests.sh`, the vendored engine's own tests; `check_d081_migration.py` and `check_d084_migration.py`. Also: `review-bundle.sh` and `review-offline.sh`, a bundle that runs the gate with no network; `sync_carneades_fork.sh` and `carneades-patches/`, the engine fork's update and WAG's patches to it; `decisions-2026-11-22/`, the script that applied the decisions of 22 November |
| `.claude/` | The session-start hook for cloud sessions: fetches the Go modules and restores the owner's private workspace, `wag-workspace`, next to WAG ([`docs/process.md`](docs/process.md) §6) |

## 8. Sources and licences

- **Carneades 4 and GoCHR,** as the schemes library vendors them, with WAG's patches: MPL-2.0 (`carneades-4/LICENSE`, `GoCHR/LICENSE`; [`CARNEADES_FORK.md`](CARNEADES_FORK.md)).
- **The Walton collection for Carneades 4** (`walton.yml`, from `github.com/basakkurtuldu/walton-argumentation-schemes-for-carneades-4`): MPL-2.0 (`docs/scheme-registry/walton-clean/LICENSE`).
- **Walton, Reed & Macagno, *Argumentation Schemes* (Cambridge UP, 2008):** not included. The repository cites it by scheme and question labels and pages, except `docs/book-catalogue/` (issue 6).
- **Walton, *The New Dialectic* (University of Toronto Press, 1998):** cited by page in [`docs/dialogue-types.md`](docs/dialogue-types.md), in paraphrase. Its PDF was deleted from the repository on 2026-10-15; it remains in the history (issue 6).
- **Aberdein, *Dialogue Types, Argumentation Schemes, and Mathematical Practice* (arXiv:2011.13845, 2020):** cited; not included.
- **Kialo discussions:** public; the datasets keep their claim ids. The claims belong to their authors, under Kialo's terms.
- **WAG's own work,** since 2026-11-22 (D044, D080): code under MPL-2.0 ([`LICENSE`](LICENSE)), documents and annotations under CC BY 4.0 ([`LICENSES/CC-BY-4.0.txt`](LICENSES/CC-BY-4.0.txt)). Files that contain the Walton collection's material stay MPL-2.0. [`LICENSING.md`](LICENSING.md) lists which files carry which licence.
