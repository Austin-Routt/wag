# Verifying the gold by vote (D137)

D137 amends D045 for the gold: independent models vote on each field of the drafted gold, and a Bayesian model of how often each voter is right combines their votes. A person decides what the votes leave uncertain, and audits a sample of what they accept.

## The steps

1. **Ballots.** `python3 -I ballots.py WAG_REPO OUT` writes `ballots.json` and `draft.json`.
   - A ballot holds, for each gold item, the values of six fields, as `agreement.py` reads them: scheme, fit, role, polarity, cq and target.
   - `draft.json` is the gold without its adjudication history.
2. **Package.** `python3 -I package.py WAG_REPO votes OUT` copies, into OUT and `OUT.zip`, everything a voter reads and nothing more:
   - the ballots, with halves for voters who work in two sessions;
   - the gold's records;
   - the files the annotators had (`guidelines.md` §1);
   - the viewer (`show.py`), the checker (`check_votes.py`, `merge_votes.py`) and the instructions (`VOTERS.md`; `README-REVIEWER.md` for the reviewer from another provider).

   Its pins name each data file by sha256.
3. **Votes.** Each voter follows `VOTERS.md`:
   - a blind first pass on every claim, before any second pass;
   - then a vote on each field: accept, reject (with the value it would give and why) or abstain.

   A model does not vote on what it drafted. Sub-agents of one model are one voter.
4. **Combining.** `python3 -I consensus.py BALLOTS VOTES_DIR OUT [--audits AUDITS]` gives each field its posterior of being right, and decides it:
   - verified by consensus at 0.99 or above;
   - redrafted at 0.05 or below;
   - otherwise a person decides.

   The model is a binary Bayesian Dawid–Skene model: Simpson and Gurevych 2019, the IBCC of their framework, inferred by variational Bayes. Fields a person has verified or audited are clamped. The model assumes voters err independently, which models that share training do not. So D137 asks for a voter from another provider, and the person's audits check the cut-offs.
5. **Audit.** The person decides every field the model leaves to a person, plus all the fields of a random sample of accepted items. The audits go back in with `--audits`.

## Version 2 (4 December 2026)

Three independent reviews of version 1's package found:
- the reply examples coded claims of the batch;
- the blind pass printed the gold's codings of the claims a claim may target (19 of the 50 ballot claims, one before its own ballot);
- the thesis's polarity `none` contradicted §5 item 8;
- 13292.141's accepted reading paired a target with a question that the `cq` field could not accept;
- the checker passed a changed package file, a drafter, a missing first pass and an integer scheme.

Version 2 fixes each of these:
- The blind pass shows nothing of the gold, and the examples are made up.
- The thesis votes on its scheme and fit only.
- A reading's target and cq go together.
- The checker hashes the package against its pins, refuses a drafter, requires the first pass, and checks every value's form.

It also adds:
- the reservation vote;
- the decisions the guidelines and the gold cite (`decisions-cited.json`);
- the constructed worked cases of §3.1 (`rule-cases-constructed.json`);
- the combiner itself, in the package.

The 22 claims the guidelines name are marked disclosed, and the combiner learns the voters' rates without them. Since revision 3 of the Kialo package it learns the share of right values without them too, and an empty training set leaves the priors (the review of revision 2, D E3). Rerun on the second vote, the fix changes none of its 293 decisions (the workspace's `verify/r2-reviews-2026-12-05/checks/e3_second_vote.py`).

## Version 3 (4 December 2026, after the second vote)

Ten sessions of models from five providers voted on draft 4: Anthropic, OpenAI, DeepSeek, Meta and Alibaba.

**What the vote showed:**
- Once the gold was shown, every voter accepted it nearly everywhere: where its own blind value had differed, in 90 to 100% of those fields.
- The model then held fields right even against rejects.
- The blind first passes carried the independent signal. On 21 fields, most providers' blind codings differed from the gold.

**What `consensus.py` does since:**
- it sends to a person every field with a reject, a reservation or an abstention;
- it sends to a person every field most providers' blind codings contest (`contested_blind`);
- it holds reservations without fitting them;
- it joins voters by provider with `--join provider`;
- it counts only files that pass the checker, partial ones included;
- it requires `--drafter-provider`.

**What `check_votes.py` refuses since:** a missing `voter.drafted`, and a wrong pin outside the core.

**What else is new:**
- `votes_from_md.py` takes partial replies, and records a voter under the owner's label, keeping its own report beside.
- `audit_sheet.py` writes the owner's audit sheet.

## Voters who can read only Markdown

`python3 -I markdown.py PACKAGE OUT [--max-kb N]` writes the package as three files, made from the same files and with the same texts as `show.py`:
- **Part 1** (`WAG-gold-vote-part-1.md`): how the vote works, the reply's form, the guidelines verbatim, and every claim in order with its context. Nothing of the gold is in it.
- **The reference** (`WAG-gold-vote-reference.md`): the predicates and the schemes, the families, the case, the lexicon, the game's questions, the cited decisions and the constructed worked cases.
- **Part 2** (`WAG-gold-vote-part-2.md`): what a vote means, the reply's form, and for each claim the gold's codings of the claims it may target, its values and the drafter's record.

With `--max-kb`, each part is cut at its headings into numbered files of at most N KB, for a reader that cannot hold a whole part.

The owner sends Part 2 only after the voter's reply to Part 1. The first pass is then blind by construction; with the zip, it rests on the voter's word.

`python3 -I votes_from_md.py BALLOTS REPLY_1 REPLY_2 OUT` turns the two plain-text replies into a votes file. It writes the file only if it passes `check_votes.py`. A vote made this way counts as one made with the zip: same ballots, same texts, same package id.

## The shared normaliser (5 December 2026)

`fields.py` says when a value of the six fields is the gold's (`NORMALISER = 'wag-six-fields/1'`):
- a target by its claim, without its instance (`13292.7#1` is `13292.7`), and its part;
- None, `""`, `-` and `none` are no question;
- any other value by its text, stripped;
- a value equal to one of the gold's accepted readings (D115) counts as the gold's.

These are the rules `consensus.py` has compared blind first passes by since version 3. It now takes them from `fields.py`, which it loads by its path, as the batch's scripts load `gojson.py`. The package carries `fields.py` beside it. The vote calibration loads the same file. Its first version had normalised targets its own way, and scored a voter's `13292.7#1` targets as wrong (the external findings' E5).

## Tests

`test_consensus.py` runs in CI. Among its tests, it builds the real package and its two Markdown parts from this repository, and checks that Part 1 shows none of the drafter's reasons.
