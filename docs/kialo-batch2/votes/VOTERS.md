# Voting on the gold: instructions for every voter (D137, version 2)

## What you are checking

The gold is 50 claims of one Kialo discussion, "Governments should put a tax on meat" (kialo-13292). A Claude model drafted the coding of each claim as an instance of a Walton argumentation scheme. You check six fields of each claim's coding.

**How the votes are used.**
- A Bayesian model (Dawid and Skene's, binary: is the gold's value right?) combines your votes with other voters'. It learns how often each voter is right and gives each field a probability that the gold's value is right.
- A field is verified when all three of these hold:
  - that probability is at least 0.99;
  - a voter from another provider than the drafter's voted on it;
  - no voter made a reservation or abstained on it.
- A field at 0.05 or below is sent back to be redrafted.
- Every other field goes to a person, who also checks a random sample of the verified ones.
- The probabilities rest on the model's assumptions (voters err independently, among others). They are checked against the person's audit; they are not by themselves a measure of correctness.

**What the vote does not check.** The vote checks these six fields only. The premises, bindings, secondary instances and the rest of each record are checked otherwise: by WAG's validator, its replay tests, and the person.

## The fields

| Field | What it is |
|---|---|
| `scheme` | The `walton.yml` id of the claim's primary instance. `none` means no scheme applies; `other` means a real inference that fits no scheme. |
| `fit` | `explicit`, `reconstructed`, `fragment` or `none` (§2 item 2). |
| `role` | What the move does in the discussion (§2 item 4, §3, §5). |
| `polarity` | `for` or `against` its actual target (§5 item 8). |
| `cq` | The critical question the claim answers when its role is `cq_answer`: a book label such as `28 CQ1`, or a game id such as `CQ:likelihood`. It is `""` (written `-`) for every other role. |
| `target` | What the claim actually attacks or supports (§2 item 5): `{claim, instance, part, formula}`. An assumption is targeted as part `premise`. |

- The thesis has no relation (§4): only its scheme and fit are on its ballot.
- A field the gold leaves unresolved (D102) is not on the ballot.
- Some targets come with further readings the gold also accepts (D115). Each reading is a pair of a target and its question: a target and a cq are right if they are the gold's, or the same reading's.

## How to vote

1. **Read the guidelines.** Read `guidelines.md` in full once, before the first claim. Sections 2 to 5 decide most votes.
2. **First passes, blind: every claim on your list before any second pass.**
   - For each claim, run `python3 show.py . CLAIM_ID --blind`. It shows the claim and its context, and nothing of the gold.
   - Decide your own value for every field on the ballot, and write it under `own`. For the target, give the claim, the part and the formula as you would write it, or say in words what the claim attacks or supports.
   - Until every first pass is written, do not run `show.py` without `--blind`, do not use `--claim`, and do not open `gold-values.json` or `draft.json`: all of these show the gold. `ballots.json` and its halves list the claims and their fields, without the gold's values.
3. **Second passes.** For each claim, run `python3 show.py . CLAIM_ID`. It shows:
   - the gold's codings of the claims it may target;
   - the gold's values;
   - the drafter's record;
   - the schemes it names.

   Vote on each field:
   - **accept**: the gold's value is right. The guidelines support it at least as well as any other value.
   - **reservation**: the guidelines allow the gold's value, but you hold another value better supported, or you are unsure. Give the value you would give (`value`) and why (`why`). The field goes to a person.
   - **reject**: the gold's value breaks a rule of the guidelines, or misreads the claim or its context. Give `value` and `why`; `why` names the section or decision, or the claim's words.
   - **abstain**: you cannot judge the field. Give `why`. The field goes to a person.

   Judge each field taking the others as the gold codes them. `fit` is the fit of the gold's scheme; `cq` and `target` are judged with the gold's role; the target's instance and formula belong to the gold's coding of the target claim.

   The drafter's record is not a reason in itself. Its appeals to what earlier annotators did, or to a decision, count only as far as the guidelines and the decision's text support them (`--decision`).
4. **Look things up as you need them:**
   - `--scheme SCHEME_ID`, `--schemes`;
   - `--decision D096`: a decision the guidelines or the gold cite;
   - `--rule-cases`: the constructed worked cases of §3.1;
   - `--claim CLAIM_ID --second-pass`: second passes only;
   - `questions.json`, `families.json`, `case.json`.

## Keep your vote independent

- Use only this package's files. Do not search the web or anywhere else for this discussion's annotation, its gold or the WAG project.
- Do not discuss the claims with another voter until every vote is written.
- Several sessions or sub-agents of one model are one voter. Each votes alone and never reads another's file or notes.
- The guidelines name some claims of this batch by id, some with their coding, because they were revised from it. The ballots mark these claims as `disclosed`, and the model does not learn how well voters judge from them.

## The votes file

Start from `votes-template.json`. If you vote on half of the ballots, keep only that half's items.

- **`voter`**:
  - `name`: unique to you;
  - `model`: the exact model name;
  - `provider`;
  - `drafted`: `false`, since a voter that drafted the gold does not vote on it.
- **`pins`**: copy them as they are.
- **One entry per claim.** Each entry has:
  - `own`: your first-pass value for every field on the ballot;
  - `fields`: `{field: vote}`, where each vote is one of:
    - `{"vote": "accept"}`;
    - `{"vote": "reservation", "value": ..., "why": "..."}`;
    - `{"vote": "reject", "value": ..., "why": "..."}`;
    - `{"vote": "abstain", "why": "..."}`;
  - optionally `note`, text.
- **Value forms.** `scheme`, `fit`, `role`, `polarity` and `cq` are strings (`cq` `""` for no question). `target` is `{"claim", "instance", "part", "formula"}`. In `own`, the target may leave out `instance`, and its `formula` may be words.

Then check the file:
- the whole file: `python3 check_votes.py ballots.json votes-NAME.json`;
- a half: `python3 check_votes.py ballots-1.json half-1.json` (or `ballots-2.json`).

The checker hashes the package's files against their pins, refuses a voter that drafted the gold, requires the first pass, and checks every value's form. Join two halves with `python3 merge_votes.py ballots.json votes-NAME.json half-1.json half-2.json`. A file that fails the check is not counted.
