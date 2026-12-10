# The scheme registry: one pattern, one name

This directory holds what WAG uses to keep its argumentation schemes accurate and distinct as the set grows. Background: the owner's points 3–5 of 2026-10-13.

| File | What |
|---|---|
| `walton-clean/walton.yml` | The Walton–Carneades collection (MPL-2.0, see `walton-clean/LICENSE`), cleaned so that Carneades 4 loads every scheme: the upstream 111 schemes, and nineteen more. Syntax, typos, variable declarations and English templates are fixed. The cleaning changes no scheme's content; the owner's decisions since 2026-10-22 change thirty-four upstream schemes and add nineteen (CHANGELOG, "Changes decided by the owner"). Three formalize compendium entries that the upstream collection has only in its category files: `negative_consequences_reasoning` (33.3, under an id the master already used), `whole_into_parts` (10.2) and `full_slippery_slope` (53). Two were written for WAG, since no upstream file formalizes them: `precedent_slippery_slope` (50), and `cause_to_effect_modal`, the weak, modal reading of cause to effect (28) that `cause_to_effect` leaves out (audit N8). Three are answer schemes, written for WAG on 2026-11-24 (D064, D075): `bad_outweighs_good`, `good_outweighs_bad` and `better_means`. Five are consequence schemes, written for WAG on 2026-11-25 (D008, D072): `positive_consequences_modal`, `negative_consequences_modal`, `bridge_from_possible_good`, `bridge_from_possible_harm` and `harm_reduction`. Five are schemes of the first family, written on 2026-11-26 (D022, D031, D063): `end_and_means_bad`, `end_and_means_less_bad`, `sunk_costs_precommitment`, `bridge_from_agent` and `bridge_from_continuing`. One is the answer scheme for the bridges' exception, written on 2026-11-26 (D095): `finding_out_first`. The changes: the consequence schemes get an exception for the book's question about opposite consequences, `other_consequences(A)` on 2026-10-22, replaced on 2026-10-23 by an exception on each scheme's own side (D055), when the prudential form also came to conclude `should_be_performed(X)` (D059); analogy and the practical analogies take a two-case form (D001, D028, D029); the slippery slope's base case concludes `¬should_be_performed(A)`; `negative_value` gets its own conclusion and a corrected template; the slippery slope's source year follows the book; practical reasoning states its agent and goal, its side effect is one that outweighs the goal, and the condition schemes and practical inference follow (D004, D005, D030, D063, D070, D088-D091, 2026-11-24); the consequence schemes gain exceptions for how serious a consequence is and on whom it falls, and whether acting averts the harm (D065, D069, 2026-11-25); the recommendations to the one addressed (fear, danger, threat, the disjunctive threat, the argument from alternatives, the appeal to vanity) conclude `should_be_performed` or its negation, threat names the threatened consequence and danger concludes about the action, the argument from goal and two-person practical reasoning take practical reasoning's formulas, waste gets its reassessment, and end and means borrows the question of the opposite value (D022, D023, D033, D060, D062, D063, D093, 2026-11-26); the exception of cause to effect and of its modal form names the effect it blocks, `interference(E1,E2)`, and cause to effect names its source (D040, D071, D097, 2026-11-27). Division runs from the whole to its parts, with a heredity assumption of its own (D042, applied with D154, 2026-12-06). The same change corrects four titles, which reach the annotator's system prompt (D154, 2026-12-09): `verbal_classification_vagueness` had `definition_to_verbal_classification`'s, `rule_mental_world` an empty one, `abduction` no `meta` block (it now has one, citing its book link, 31.1), and the slippery slope's base case and inductive step one title for both. |
| `walton-clean/CHANGELOG.md`, `changes.json`, `walton.diff` | Every edit (736 on 2026-12-09: 201 cleaning edits, and 535 for the owner's decisions), with its reason and category. Four repairs and five renamed IDs need the owner's approval (CHANGELOG, "Repairs that need the owner's approval" and "Id map"); the audit of 2026-10-13 approves them. |
| `walton-clean/id-migrations.json` | The five renamed scheme IDs, old to new, so that a file using an upstream ID still reads (`validate.py` uses it). |
| `walton-clean/walton.proposals.yml`, `proposals-check.txt` | The same file with two further proposals that change a premise (`ad_hominem`, `regulative_rule`; the two practical condition schemes' were withdrawn on 2026-11-24, when proposal D004-D075 repaired them). With them, all 124 schemes pass the Carneades validator. Not applied. |
| `walton-clean/tools/`, `walton-clean/check/` | The cleanup as code: the edits (`tools/edits.py`, `tools/proposals.py`), the checker (`check/main.go`), and `check/run.sh`. Run `sh walton-clean/check/run.sh ORIGINAL` on the upstream `walton.yml` (its SHA-256 is in the CHANGELOG). It rebuilds `walton.yml`, `changes.json`, `walton.proposals.yml`, `walton.diff` and the CHANGELOG, and reruns every check (`clean-check.txt`, `proposals-check.txt`, `check/*.txt`). It reproduces the committed files byte for byte. |
| `nascq-edges.md` | Every answer the game's NASCQ offers to every critical question, played on a sample argument: what each concludes, its English reading, and whether that is what the question's locus and the answer's polarity call for. It is made by `wag-cli --edges`, and a test keeps it current. This is the table to review the scheme–question links against. |
| `links.json` | For each of the 128 entries of the book's compendium (Walton, Reed & Macagno 2008, ch. 9: 60 schemes, 68 subtypes), which `walton.yml` scheme formalizes it and how closely. Also maps each premise, the conclusion and each critical question to its formula. Labels only: the book's text is not reproduced. |
| `../../wag/data/schemes/families.json` | 21 scheme families: generic scheme, specializations, variants, subtypes, counterparts and context-specific forms (134 members). |

## How uniqueness is checked

`wag-cli --registry FILE.yml --families data/schemes/families.json [--strict]` (package `internal/registry`). It reduces each scheme to its **pattern**: its formulas by role (conclusion, premises, assumptions, exceptions), with the variables renamed in a canonical order. Then it compares every pair:

| Relation | Meaning | Reported as |
|---|---|---|
| identical | The same formulas under two names. | Error, unless the family file declares them aliases. |
| roles | The same predicates, some in another role (a premise in one, an assumption in the other). | Warning, unless a family declares the pair. |
| one-formula | The same but for one formula: a variant. | Warning, unless a family declares the pair. |
| extends | One has every formula of the other, and more: a specialization. | Warning, unless a family declares the pair. |
| same-form | The same inference (premises to conclusion, predicates abstracted), with one premise predicate swapped, such as expert opinion and position to know. | Warning, unless a family declares the pair. |
| close | Same conclusion, at least 45% of the formulas shared (`--close`). | Warning, unless a family declares the pair. |

Predicate names carry the meaning. Two schemes with the same shape but different predicates are relatives, not duplicates. A family records how they relate, and the check makes sure no close relative goes undeclared.

**Results, 2026-10-13.**

| File | Result |
|---|---|
| `walton-clean/walton.yml` | 130 schemes, 129 distinct patterns. With the families, every related pair is declared. One error: `division_generic` is a copy of `composition_generic`, while the book's division (10.1) runs from the whole to the parts. That is a defect to fix in the collection; the check reports it. **Since 2026-12-06** (D042, applied with D154, proposal D042-D154): 130 schemes, 130 distinct patterns, no error and no warning; division runs from the whole to its parts. |
| WAG's `core.yml` | 10 Carneades schemes, 10 patterns. Related pairs, all declared in the families: credible source, expert opinion and position to know (same form); value-based and goal-based practical reasoning (close). The game's NASCQ uses 9 of them: `credible_source` stays in `core.yml` so that games played before 2026-10-13 replay, and no NASCQ scheme maps to it. |

## Adding a scheme to the game

1. **Copy the scheme.** Copy it from `walton-clean/walton.yml` into `wag/data/schemes/core.yml`, with English templates for its predicates and their negations (`¬p/n`).
2. **Add its NASCQ entry.** In `wag/data/nascq/schemes.json`, give its variables (type, description, example), sentences, cue words and weight. Give an `answer_variable` if its conclusion is a bare statement variable.
3. **Link its critical questions.** Take them from the compendium entry in `links.json`. Add the questions in `critical_questions.json`, and link them in `edges.json`:
   - an ask edge per question, with its locus (premise, exception, conclusion, argument) and pattern;
   - a backup edge where a scheme can back an answer.
4. **Check it.**
   - `wag-cli --lint` checks the data.
   - `wag-cli --registry data/schemes/core.yml --families data/schemes/families.json` checks that the scheme repeats no pattern and that its family is declared.
   - Add the scheme to its family in `families.json`.
5. **Test it.** Write a game test that plays it: a support, an attack on each question, and an argument for or against a statement it concludes. See `internal/game/statement_test.go` and `audit_test.go`.

Goal-based practical reasoning (`practical_reasoning2`) and negative consequences (`negative_consequences`) were added this way on 2026-10-13.
