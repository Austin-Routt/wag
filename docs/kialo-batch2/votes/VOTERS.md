# Voting on the gold: instructions for every voter

## What you are checking

The gold is 50 claims of one Kialo discussion, "Governments should put a tax on meat" (kialo-13292), each coded as an instance of a Walton argumentation scheme by one drafter (Claude Code, a Claude model). You check the drafter's coding. For each claim the ballot shows six fields of the coding, and you vote on each of them.

Your votes are combined with other voters' by a Bayesian model (Dawid and Skene's, as Simpson and Gurevych 2019 infer it). The model learns from the votes how often each voter is right. A person then audits a sample of the fields and every field the model is unsure of. The gold becomes the reference the WAG game is measured against, so the costliest error is to accept a wrong value.

## The fields

The fields are those of `guidelines.md` §2, as its later sections refine them.

| Field | What it is |
|---|---|
| `scheme` | The `walton.yml` id of the claim's primary instance. `none` means no scheme applies; `other` means a real inference that fits no scheme. |
| `fit` | `explicit`, `reconstructed`, `fragment` or `none` (§2 item 2). |
| `role` | What the move does in the discussion (§2 item 4, §3, §5), for example `premise_attack`, `cq_answer`, `rebuttal`, `action_amendment` or `none`. |
| `polarity` | `for` or `against` its actual target, or `none`. |
| `cq` | The critical question the claim answers when its role is `cq_answer`. It is a book label such as `28 CQ1` or a game id such as `CQ:likelihood`, as `questions.json` names them. It is `""` (no question) for every other role. |
| `target` | What the claim actually attacks or supports (§2 item 5): `{claim, instance, part, formula}`. These are the target claim's id, the instance of that claim's coding as the gold codes it (`show.py` prints it), the part (`conclusion`, `premise`, `exception` or `inference`) and the formula. |

A field the gold leaves unresolved (decision D102) is not on the ballot. Some targets list further readings the gold also accepts (decision D115). For such a target, accept if the gold's value or any one of those readings is right.

## What a vote means

- **accept.** The gold's value is one the guidelines allow for this claim in its context: a careful annotator who follows the guidelines could give it, and no rule of the guidelines rules it out. It need not be the value you would have chosen. Where the guidelines leave two readings open, accept either.
- **reject.** The gold's value breaks a rule of the guidelines, or misreads the claim or its context, or the guidelines clearly call for another value. An example of the last is the rule to choose the most specific scheme the text supports (§2 item 2).
  - Give `value`, the value you would give, in the field's form. For `cq`, `""` means no question.
  - Give `why`, one or two sentences that name the rule (the guidelines' section or decision number) or the words of the claim.
- **abstain.** You cannot judge the field. Say `why`. Use it rarely: an abstention teaches the model nothing.

Judge each field on its own, taking the other fields as the gold codes them:
- `fit` is the fit of the gold's scheme;
- `cq` and `target` are judged with the gold's role;
- the target's instance and formula refer to the gold's coding of the target claim.

So a field can be right when another is wrong.

## How to vote

1. **Read the guidelines.** Read `guidelines.md` in full once, before the first claim. Sections 2 to 5 decide most votes.
2. **First passes, blind: every claim on your list before any second pass.** For each claim, run `python3 show.py . CLAIM_ID --blind`.
   - Read the claim, its context and the codings of the claims it may target.
   - Decide your own value for every field on the ballot, and write it down before going on. Either put it under `own` in your votes file, or write it as one line of a first-pass file (JSON lines, one claim a line) that you copy into `own` later.
   - Do all the first passes first because a second pass shows the drafter's notes on a claim, which can say how other claims are coded.
3. **Second passes.** For each claim, run `python3 show.py . CLAIM_ID`.
   - Compare the gold's values with yours, and read the drafter's record and the definitions of the schemes it names.
   - The output is long for a claim with many instances. Read what bears on the fields; you may filter it with `grep`.
   - Vote on each field. Where your value and the gold's differ, decide whether the gold's is also allowed (accept) or not (reject).
   - You may change your mind about your own value, but leave `own` as you wrote it: it records your first pass.
4. **Look things up as you need them:**
   - `python3 show.py . --scheme SCHEME_ID`: a scheme in English, with its critical questions;
   - `python3 show.py . --claim CLAIM_ID`: another claim's coding, such as a sibling's;
   - `python3 show.py . --schemes`: the list of schemes;
   - `questions.json`: which question is about which formula (§5 item 3). It decides between `cq_answer` and `premise_attack` or `premise_backing`;
   - `families.json`: the most specific scheme;
   - `case.json`: the actors and the actions.

## Keep your vote independent

- Use only this package's files. Do not search the web or anywhere else for this discussion's annotation, its gold, or the WAG project. Do not open any file outside the package: no other voter's votes, and no earlier annotation or adjudication.
- Do not discuss the claims with another voter until every vote is written.
- If you are one of several sub-agents of one model, you vote alone: never read another sub-agent's file or notes.

## The votes file

Start from `votes-template.json`. If you vote on half of the ballots, keep only that half's items (`ballots-1.json` or `ballots-2.json`).

- **`voter`**:
  - `name`: unique to you, for example `gpt-A`;
  - `model`: the exact model name;
  - `provider`: for example `openai`;
  - `drafted`: `false`.
- **`pins`**: copy them as they are. They name the package you voted on.
- **One entry per claim.** Each entry has:
  - `own`: `{field: your first-pass value}`;
  - `fields`: `{field: vote}`, where each vote is one of:
    - `{"vote": "accept"}`;
    - `{"vote": "reject", "value": ..., "why": "..."}`;
    - `{"vote": "abstain", "why": "..."}`.
- **Value forms.** `scheme`, `fit`, `role`, `polarity` and `cq` are strings. `target` is `{"claim": ..., "instance": ..., "part": ..., "formula": ...}`.

Then check the file:
- the whole file: `python3 check_votes.py ballots.json votes-NAME.json`;
- a half: `python3 check_votes.py ballots-1.json half-1.json` (or `ballots-2.json` and `half-2.json`).

Join two halves with `python3 merge_votes.py ballots.json votes-NAME.json half-1.json half-2.json`. A file that fails the check is not counted.
