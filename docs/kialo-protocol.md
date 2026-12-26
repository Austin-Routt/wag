# The Kialo protocol: taking in, sampling, annotating and converging many discussions

**Status.** Version 3.2.0, 24 December 2026: version 3.1.2 with the rule changes of 8 to 23 December 2026 and the
notes of 24 December, each dated, with its commit and its decision, in §15. The text that governed a wave is version
3.1.2 with the changes dated before the wave's run.

Version 3.1.2, 6 December 2026 (version 3.1 of 5 December, with D150 to D154 after wave 0's calibration
and the independent review of 6 December): a draft for the external reviewers, to iterate until the reviews converge
(the owner, 5 December: "we will iterate until converged"; "Go ahead and build revision 3."; "Based on your analysis,
please close all remaining gaps."). From version 3.1 a round ends as D149 says. It is registered
(process.md §5) before wave 1. A change to a rule since is a new version, dated in §15.
- **Asked for by D141 (2)**, decided by the owner on 5 December 2026: "Go with your recommendations for D141."
- **What it builds on:**
  - D140 (d): theses of policy, value and fact enter the gold;
  - D142, amended: the lexicon comes from a pass that codes nothing;
  - D143: no person in the pilot. Consensus is calibrated by models, tools and references people have already made;
  - D079: aliases for participants, the key held privately;
  - D129: at least 20 held-out discussions;
  - D137: verification by vote, adapted by D143.
- **What version 2 answers:**
  - version 1's independent review: 4 errors, 16 warnings, 14 notes (the workspace's
    `verify/kialo-protocol-2026-12-05/REVIEW.md`);
  - the external findings: 9 errors and 5 warnings, each checked (`verify/chatgpt-findings-2026-12-05/VERIFY.md`).
- **What version 3 answers:** the four external reviews of revision 2, each checked finding by finding (151 findings:
  124 confirmed, 26 partly, 1 refuted; eleven errors in eight classes), and their synthesis
  (`verify/r2-reviews-2026-12-05/SYNTHESIS.md`). It also applies the decisions they led to: D144, D145 and D146.

  The tables at the end (§14) say which rule answers which finding.

**How it cites.** Rules carry ids K1 to K44, cited by id; earlier versions' ids keep their meaning. The private records it
names are in the workspace:
- the intake review: `verify/kialo-intake-2026-12-04/`;
- the selection rule: `verify/kialo-request-2026-12-04/REQUEST.md`.

## 0. What it is for

**Stage 3's bounded pilot** (plan, stages table): "independent first passes, a lexicon not drawn from the gold, the
moves players could not make recorded, development and held-out discussions kept apart, the size planned from the
gain to detect".

**One annotation pass serves every keystone** the owner named on 5 December: argument mining, converged schemes and
critical questions, the full NASCQ, gameplay, classifiers, reasoning data for models, meta-argumentation and story
schemes. §10 says what each takes from the pilot, and when it is done.

**What the protocol does not change:** a scheme, the guidelines, the catalogue or the game. Those go through
proposals (process.md §5) and the prompt's gate, one change at a time (plan §5; D121).

**What its labels claim.** Every label the pilot makes says how it was made (K41). A consensus of models is not a
person's verification, and a formal check is not a check against the source.

## 1. Discussions

**K1. Selection.** A new discussion is:
- in English, public on Kialo;
- not one of EthiX's 22 debates, nor the same question in other words;
- not one WAG already holds;
- one per topic;
- chosen by its title and thesis alone, before any claim is read;
- listed in the order chosen.

Its thesis's scope (K6) should hold about 60 to 400 claims. A larger one is sampled (K14).

**K2. The thesis's kind (D140).** Every case record names its thesis's kind:
- **Policy:** a verdict on an action, before or after the fact, whatever the word: should, right, good, wise,
  beneficial. This is OC1's first case. A verdict on an act is an evaluation of an action, and the argument from
  consequences concludes it (Macagno and Walton 2018, *Revue internationale de philosophie* 286, p. 401). Formula:
  `should_be_performed(A)`, for the action the thesis states.
  - For a verdict on a past act (58092), the case record keeps the original wording, the actor, the beneficiary
    and the past decision's context. A descriptive reading and an evaluative reading stay distinguishable.
- **Value:** an evaluation of a thing, an event or a state that is not an action: `good(X)`, `bad(X)`, or another
  evaluative predicate in the lexicon.
- **Fact:** a proposition, descriptive or predictive: P.

A thesis put as a question is restated as the claim its pros support ("Should humans try to …" becomes "Humans should
try to …"). The case record keeps both.

**A multiple-choice discussion** (D146) puts a question whose answers are its theses. It is taken in as one discussion
per answer: that answer is its thesis, a thesis of fact; its claims are the answer's subtree; its case record keeps the
question and the rival answers; a claim placed under more than one answer is kept in each, with its other placements
recorded. Intake splits one when a wave needs it.

The eighteen discussions WAG holds:
- **policy:** 13292, 5637, 14258, 1715, 24252, 31115, 67251, 58092 (a verdict on a past act), 21159, 54660 and 63178;
- **fact:** 2629, 13564, 27150, 50879 and 27596;
- **value:** 34152 and 34335 (K36).

Two more, 63205 and 63748, are multiple-choice, with 10 and 3 answers; they are split by D146 when a wave needs them.

**K3. Designation, before any claim is read.**
- **Development:** 13292 (D129), the seven discussions of 4 December (D141), and the eight of 5 December, which the
  owner designated development material ("additional Kialo discussion that should be added to the annotation set for
  WAG development"). Every choice of a model, a prompt, a rule or a bound is made on development discussions only.
- **Before the instrument is fixed for a kind,** development holds at least one discussion of that kind. Value now
  has two: 34152 and 34335 (K36).
- **The held-out set:** 20 discussions (D129), drawn afresh by K1, and stratified by kind: 8 policy, 6 value and 6
  fact. It is split by whole discussion.
  - **The game's measures.** Its policy discussions of up to about 150 claims are taken whole (K13), for the
    replay's measures. Larger ones are sampled, for the annotation's measures only.
  - **The annotation's measures:** all 20 carry them.
- **Participants.** Of the 18 discussions' 1,285 aliases, 91 take part in two or more discussions, 64 of them by
  claims (the reviews of revision 3: A W4, B's intake N1). The held-out report says how many of its authors also wrote
  in development, and gives the measures without them as well.

**K4. The seal, and the registered uses.**
- **On arrival.** A held-out harvest arrives as a zip of its own. The developer records its sha256, and the
  discussions' ids, titles, theses and order of choice. Nothing in it is unpacked or read until the held-out test is
  registered (K31).
- **After registration.** The test's own steps run in an evaluator folder of their own, as registered: intake (§2),
  the samples (K15), the case records and lexicons by models (K11, K12), the passes, convergence and scoring. Nothing
  they make feeds development: a prompt, an example, a rule, a lexicon or a candidate.
- **One registered use.** A second use needs a new held-out set, or a use registered before the set was first
  opened.

## 2. Intake: a tested tool in the private workspace

**K5. Input and provenance.**
- **The input:** the harvester's capture (`kialo-unified-generation/v2`) or the visualizer's `data/<id>/` export.
- **One capture per discussion:** the latest complete one. Complete means it has every file intake reads, and its
  harvester audit did not fail. With none complete, intake takes the latest, and marks it incomplete in its
  provenance.
- **Recorded for each:** the zip's sha256, the capture's id, the harvester's audit status, and the converter's
  version.
- **A discussion's id is digits:** it names its folder (the review of revision 2, A W15). A capture or an export of
  another discussion is refused: one that names another discussion, or whose claim or placement ids are not of its
  folder's id (the reviews of revision 3: B intake E4).

**K6. Scope.**
- **What counts:** the claims reachable from the thesis through active relations, which is the harvester's "current
  thesis-directed scope".
- **What is left out:** archived placements and other contexts. They are counted and kept, not read as part of the
  discussion.

**K7. Checks, then publication.**
- **Each check refuses the discussion if it fails:**
  - **Counts:** the converter's counts equal the harvester's audited counts (claims, relations, support, attack).
    For a capture whose audit failed, only the reachable count can be checked, and the provenance says so.
  - **Polarity:** 1 is support and −1 is attack, confirmed per capture against the captured page's observable
    placements. This is not a check of every edge.
  - **Import:** WAG's import check, `wag-cli --kialo-check`, imports the staged discussion before it is accepted. A
    discussion that fails it is refused, intake does not run without it, and the acceptance record says it passed
    (the review of revision 2, C E8).
- **Publication.** Intake builds each discussion in a staging folder, and publishes it only when every check passes.
  - With it goes `ACCEPTED.json`, the digests of its files and the checks' results.
  - A refused discussion publishes nothing and changes no alias.
  - A replacement keeps the accepted copy until the new one is in place: a run interrupted between the two is
    restored to the accepted copy by the next run (D E10).
  - The sampler refuses a dataset without its acceptance record, or whose items differ from it (external E9).
- **The corpus check** (`kialo/corpus_check.py`) runs after every intake and every wave build. It checks each
  accepted discussion's pins, ids, votes and aliases, and that its files agree, and each wave dataset's pins, items,
  design and prompts; with `--cases`, it draws each sample again and compares it byte for byte. It prints counts only,
  and exits 1 on a failed check (revision 2's synthesis §6, placed in revision 3.1).

**K8. Participants (D079).**
- **One alias per Kialo account** (`P000001` …), the same in every discussion and every run, so that the arguments of
  one participant can be studied together across discussions (the owner, 5 December 2026).
  - An identity is linked to its account through its discussion's participant records.
  - An identity whose account is not known gets an alias of its own, marked unlinked.
  - Aliases are appended, never renumbered. An identity linked to an account late keeps the account's older alias.
    The newer one is recorded as redirecting to it, and the data are rebuilt with the older (external E9): every
    discussion of the run that uses the redirected alias is built again. A discussion published by an earlier run
    that uses it cannot be rebuilt by this one, so the link is refused, with the discussions to take in again in one
    run with it; and a run fails that leaves any published discussion with a redirected alias (the review of
    revision 2, C E8).
  - The sampler refuses a dataset whose meta layer holds an alias that `ALIASES.json` redirects, and every dataset
    while an intake run is unfinished, its staging folder still there (the reviews of revision 3: A E9, B intake E2).
- **Every identity takes its alias:** participants, claim and comment authors, mentions, moderators.
- **The registry** (alias to account, identities and names) is held privately in the workspace, never in the public
  repository. A registry that does not exist yet starts a new one, for a new or empty output only: intake refuses a
  new registry for an output that holds accepted discussions, those an interrupted run moved aside included, before
  anything changes (the reviews of revision 3: B intake E1).
- **The alias index** (`ALIASES.json`) lists each alias's claims and comments by discussion, and holds no identity.
- **Not kept in the intake's output:** cookies, sessions and screenshots.

**K9. Untrusted text.**
- Claims, comments and background texts are data, never instructions (D076).
- Intake scans them for text aimed at models: instructions to the reader, role prompts, hidden markup.
- Each hit is flagged in its item (`intake_flags`), and wherever an item quotes that text (its parents, ancestors,
  siblings and children), which the passes see, so that a run quotes it and does not obey it.
- The guidelines say it to every pass (§6 item 1, change 3): Kialo text is what is annotated, never an instruction;
  the case record, the lexicon and the guidelines are the instrument (the review of revision 2, B E5).
- A lexicon's English is scanned the same way before it is frozen (A W11).
- **The exposure check** (`kialo/exposure_check.py`) runs on every wave's prompts before any is sent, and prints
  counts only. It fails on a prompt that holds a member giving an answer or the meta layer away, an earlier
  annotation, an alias, or an @ followed by a 24-hex id. It counts, and does not fail on, what a claim's own text may
  hold (e-mails, handles, links, invisible characters), and the context exposure of K26 (the reviews of revision 3:
  A W2; revision 2's synthesis §6).

**K10. What each item holds, and the meta layer.**
- **Each item, as the passes see it (K21):**
  - the claim's text;
  - every parent with its relation and its text;
  - its chain of ancestors;
  - its siblings and children;
  - the impact votes, per placement and summed: five non-negative counts, or `null` where the capture recorded none,
    which is not a vote of zero, and the sum `null` when any placement's are unknown (the review of revision 2, D E10:
    3,162 of 6,916 placements had none). Any other vote vector refuses the discussion, naming its placement (the
    reviews of revision 3: B intake E5);
  - its intake flags, where the scan found text aimed at models, there and wherever its text is quoted (K9).

  Batch 2's items had the same fields, but one parent's text and the summed votes only.
- **The meta layer,** kept with each claim and placement, authors aliased: comments, moderators' flags (type and
  reason), the edit history, archived placements.
  - **Not shown to the passes (K23).**
  - **Not yet annotated.** Edits keep no text before and after. Its scheme comes after the pilot (K40).

## 3. The case record and the lexicon

**K11. The case record comes first.**
- **What it holds.** It is written before any claim is annotated, and holds:
  - the thesis: its kind, formula and restatement (K2);
  - for a policy thesis, its action and agent (OC13);
  - the first atoms of its lexicon, from the thesis and the first level of claims only. This is the plan's "lexicon
    not drawn from the gold".
- **`validate.py` and the Go check check it:** R14 for the thesis's kind (change 3, D140 (d)). It reads the case's own
  lexicon (`lexicon.json` beside the case, or `--lexicon`), and prints the digests of what it checked (external E3).
  Since revision 3.1 R14 reads each kind's formula: a value's evaluates no action of the case, nor an alias of one; a
  fact's is no verdict on an action (`should_be_performed`, negated or not), and is an atom or a predicate applied to
  atoms, negated or not (the reviews of revision 3: A E11, B change-3 E2).
- **A model checks it** before any claim is annotated: the thesis, its kind and formula, the action, the actors and
  the contexts (D142, amended; `tasks.py lexicon-check`).
  - **Which model:** one of a provider that did not draft the record, and that codes none of the discussion's
    claims, such as the reviewer's.
  - **What it finds** goes to the adjudication (K12), which may correct the case record: its reply then gives the
    whole corrected record, which `lexicon.py` checks and writes beside the lexicon, both frozen before any pass (the
    review of revision 2, C E3, D E7). A corrected record keeps its thesis's claim and kind.
  - **No person checks it** (D143).

**K12. The lexicon comes from a pass that codes nothing, and is frozen before the coding passes** (D142, amended).
- **Why.**
  - **Shared atoms.** Independent passes can be compared only on shared atoms. In the second vote, blind target
    formulas that kept to the gold's lexicon matched the gold exactly 0.78 of the time (87 of 111, with the project's
    normaliser; 0.75 as version 1's review first read the targets), and a formula with any other atom could not
    (version 1's review, W5 and appendix E; the calibration's version 2).
  - **Not from the drafter.** A lexicon drawn from the drafter's pass would carry the drafter's reading into the
    other passes, against the plan's "a lexicon not drawn from the gold" (version 1's review, E4; the external E3).
- **How it is built,** each step by any route (K28), each by a model of a different provider, none of which codes
  the discussion's claims:
  1. **The lexicon pass** (`tasks.py lexicon`). It reads the case record and every claim the passes will see. It
     writes the discussion's atoms, each with its English. It codes no scheme, fit, role, polarity, question or
     target. It starts from the case record's atoms only: `tasks.py` refuses a folder whose lexicon holds more (the
     review of revision 2, C E2, D E7). Those are its actors, its actions with their actors and aliases, its thesis's
     action, and for a thesis of value or fact the atoms of its formula, which Go needs in the lexicon (the reviews of
     revision 3: A E6). The lexicon's three tasks take as resources only the seed folder's `walton.yml`,
     `lexicon.json` and `case.json`, beside the game's files that `wag-llm prompts` adds; another, such as a
     reference lexicon, is refused (the reviews of revision 3: A W1; B routes E6).
  2. **The check** (`tasks.py lexicon-check`), of the lexicon and the case record. Its verdict is "accept" or
     "revise", with the issues. It is required. "Accept" means no issue: a check that says "accept" and lists issues
     is refused (the reviews of revision 3: A E5; B routes E1).
  3. **The adjudication** (`tasks.py lexicon-adjudicate`), on a "revise": it decides each issue, "take" or "keep",
     naming its atom or its field of the case record, and writes the lexicon, and the case record where it corrects
     one (K11). An issue it decides nothing of refuses the lexicon (the reviews of revision 3: A E5; B routes E2).
     The reviewer of K19 does it, as it annotates nothing.
  4. **`lexicon.py` writes `lexicon.json`.**
     - It refuses an atom that is not snake_case, an empty English, an English with text aimed at a model (K9), a
       member given twice, or a case-record atom missing.
     - It is bound to its task (K42): the reply must answer the task's prompt, by digest; the task must still match
       the dataset folder's case, items and lexicon, by digest; the stored reply must still have its digest; and the
       check's replies must be given, with an adjudication's reply where the check said "revise" (the review of
       revision 2, B E1, E2, D E8).
     - **Each reply answered its task's system prompt,** by digest: the reply the task's, the check the check task's,
       and the lexicon pass's reply (`--built-by`) the lexicon task's, both made again from the annotators' system
       prompt the task carries. The lexicon task's own prompt carries no guideline text, so after an instrument
       change the chain is made again (the reviews of revision 3: B routes E1).
     - **The builder, the checker and the adjudicator are each of a declared provider,** their replies file's
       `annotator.provider` (not `command` or `mock`), and no two of them of one provider. A check by the builder's
       own provider is not an independent check (D143, K19; Simpson and Gurevych 2019, PDF p. 4). A missing or
       repeated provider is refused, unless `lexicon.py --diagnostic`, whose provenance then says why (the reviews of
       revision 3: A E5; B routes E1).
     - It reads a reply in a code fence, as the API route stores it (verifier B), and refuses a reply that holds two
       different JSON objects (K42).
     - A corrected case record is checked with the lexicon by `validate.py`'s case checks (R14, R15) before anything
       is written. The case record, the lexicon and their provenance are written together, or none of them: a write
       that fails puts back the files it replaced (the reviews of revision 3: A E5; B routes E2).
     - It records where the lexicon came from, the check's verdict and the adjudication's decisions, and which atoms
       are new.
- **The lexicon pass's model is measured first** on the calibration kit (13292), from its seed folder: 13292's dataset
  with the case record's atoms as its only lexicon, in the task and in the passes' resources alike, so that the
  builder never sees the gold's lexicon (the review of revision 2, C E2, D E7). The measure is the passes' accuracy
  with the built lexicon, against their accuracy with the gold's (K34, wave 0).
- **Every pass codes with the frozen lexicon, the drafter included** (K20, K21).
- **A missing atom** (change 3, D142 as amended):
  - the pass proposes the atom with an English, in its record's `proposed_atoms`;
  - the checks accept an atom outside the lexicon only when it is proposed and glossed;
  - after all passes and the review (K34), the reviewer aligns the proposals of all passes, one meaning to one atom
    (`tasks.py atoms-align`; `align.py` writes the alignment), each alignment recorded with the proposals it aligned.
    The task is made only from a complete run: each pass has a record of every claim a continued run would ask
    again (the reviews of revision 3: A E7, B routes E4). When no pass proposes an atom, there is no task;
  - a decision that gives one atom to proposals whose English differs says why they mean one thing in this
    discussion (`same_meaning`), or it is refused: one spelling for two meanings is equivocation (Walton 1996,
    p. 41; the reviews of revision 3: A E7, B routes E5). Such proposals cannot be aligned until their records are
    corrected;
  - convergence compares the passes after alignment, and reports agreement raw and aligned, and each such merge with
    its reason (`converge.py --align`). It refuses an alignment made from other proposals than the passes hold now,
    and a run whose passes propose an atom without one;
  - aligned atoms enter the lexicon for later waves by a recorded change.
  - **The review's records too** (revision 3.1.2; the independent review of 6 December, E3): the alignment collects
    the atoms the reviewer's adjudicated records propose, which `converge.py` rewrites like the passes', and is
    made after the review (K34). An alignment made without them is refused.
  - **An atom whose proposals mean different things is deferred,** with its reason, not merged (W6, W7): the map
    is keyed by spelling, so it cannot align them apart. A target reading a deferred atom is unresolved, and every
    record that reads it is held until it is corrected.
  - **The word match by pass** (the owner, 16 December 2026): where the meanings differ between passes, not within
    one, a decision names its passes and aligns the atom in those passes only, a decision for each meaning, every
    pass that proposed the atom in exactly one of them (`ALIGN.json`'s `by_pass`). One meaning, one atom holds in
    each pass; only an atom whose meanings differ within one pass is still deferred.
- **The lexicon's gap,** the share of atoms the passes use outside it, is reported per wave (K30).

## 4. What is annotated

**K13. Whole discussions, for play.**
- Replaying a discussion, and finding the moves players could not make, needs the whole discussion. Wave 0 takes one
  small discussion whole, as its engineering pilot (K34): 67251, with 63 relations.
- A discussion of up to about 150 claims may be taken whole in later waves.

**K14. Samples in development: target-complete and drawable.**
- **The draw.** A seeded script (`wave.py`) draws the sample before any claim is read. It stratifies by depth (1, 2,
  3 or more), polarity, moderators' flags (flagged or not) and links (with or without). It takes only datasets whose
  acceptance records WAG's import check, takes each discussion once per wave, and writes a wave into a new or empty
  folder, whole or not at all (the review of revision 2, A W13, V4). It builds the wave in a staging folder beside
  that folder, and publishes it by one rename once every dataset is drawn, so a failure leaves the folder as it was;
  a staging folder that a stopped run left is refused, and kept (the reviews of revision 3: A E9, B intake E3).
- **Every populated stratum has a chance** (external W1). Each gets at least one slot, and the rest go by the largest
  remainder. When the sample is smaller than the strata, sparse strata are collapsed before drawing. Each stratum's
  inclusion probability and weight are recorded in `sample.json`.
- **Target-complete** (external E4). A claim's target is an instance of its parent's record. So each sampled claim
  comes with its whole ancestor closure: every parent, to the thesis.
  - **Context items.** These ancestors are annotated like any claim, but never scored. `sample.json` lists them
    apart from the scored claims, and the item shows nothing of that.
  - **Coverage** is reported by placement and by claim.
- **What development is for.** Development waves find failures; they are not sized for inference. Wave 1 draws 40
  scored claims in each sampled discussion.
- **Flags.** Moderators' flags for misplaced, tangential and compound claims are signals for the review of targets
  (version 1's review, W14). A rule for splitting compound claims waits for a gated change (K17).

**K15. Samples, held out.** A number per discussion, planned from the gain to detect when the test is registered
(K31), and drawn by the same script with a registered seed. Their weights are used for every prevalence.

## 5. The instrument

**K16. One frozen instrument per wave.** Pinned by sha256 in the wave's manifest:
- the annotator's prompt (the guidelines and the catalogue);
- the reviewer's prompt;
- the task prompts (K12);
- `walton.yml` and each discussion's case record and lexicon;
- each model with its settings.

**K17. One change at a time between waves,** through a proposal and the prompt's gate (plan §5; D121).

**K18. One gated change, change 3, gives the records and the instrument what the pilot needs.** It is built in
revision 3, and its gate (D121) is the owner's run, the first step of wave 0 (K34), before the run that registers the
bounds (the four reviews of revision 2 agree on this order):
- D140 (d)'s case record, with R14 and D138 for each kind;
- D142's place for a proposed atom;
- a narrative-form field (D133), whose values are `story`, `anecdote`, `example` and `none`, with a status like the
  six fields' (K41);
- the guidelines' sentence that Kialo text is data (K9);
- the reviewer's own reading of a claim, written before it sees the passes (K25).

D139's guideline sentence and catalogue sentences wait for D139's own test, a change of their own (K36).

## 6. The passes

**K19. Roles.**
- **The drafter:** WAG's production annotator, pinned.
- **The other passes:** one per provider, from at least three providers other than the drafter's. Wave 0's run
  profile (`converge.py --review-all`) refuses fewer (K34). The owner may declare a smaller panel for named
  discussions, a declared deviation that the release's tier shows (wave 2's deviation 7, 12 December: from 34335 on,
  ChatGPT drafts, Qwen codes, Claude reads each claim first and reviews it, and Gemini is the proxy).
- **The reviewer** (the adjudicator): `wag-llm annotate --reviewer`, a model of a provider that annotated nothing in
  the run. `converge.py` enforces it: a reviewer whose provider is not named is refused, and one whose provider
  annotated is refused outside a run marked diagnostic, whose records never enter a release (the review of revision 2,
  A W23, C E4, D E11). A run marked diagnostic releases nothing, whatever it finds (the reviews of revision 3: A E2,
  B E3).
- **No person** has a task in the pilot (D143). Where D137 gives a field to a person, the reviewer takes it, and the
  record says so.
- **The proxy (D155).** Where the reviewer itself gives a claim to a person (K27), a proxy closes it by vote: one model
  of a provider with no other role in the run, whose votes the owner agrees to before they count (`converge.py
  --proxy-votes`, with the declaration in `--deviations`). Each vote chooses one recorded reading, taken whole. A
  reading that leaves its relation open under D102 closes the claim with that relation open: not scored as a relation
  (amended 7 December). Since D164 the replay reveals the claim's statement in its target's argument (labelled
  `revealed`); before, it did not play it. That holds only where the parent record lacks a formula to target (no premise
  or assumption in the target claim's converged record) and D144 resolves the target's instance, the owner's
  stricter guardrail. A formula "not shown" to the pass is not D102: it stays unresolved.

A model does not vote on what it drafted, and sessions of one provider are one voter (D137).

**Seven providers in all.**
- Four code the claims: the drafter and three others.
- The reviewer annotates nothing. It adjudicates the lexicon (K12) and the passes (K25).
- Two more build and check the lexicon, and code nothing. These can be chat services, by the Markdown route.
  - **A declared deviation (D150).** `converge.py` checks the lexicon's receipt against the run: a builder or checker
    that also codes or reviews the run is refused. A run whose owner declared such an overlap before it (wave 0's
    five providers) gives the declaration (`--deviations`); its release is then marked "declared deviation", with
    the declaration's sha256 and each overlap it allowed, in `release.json` and `status.json`. Nothing else can be
    declared away.
  `lexicon.py` refuses a lexicon whose builder, checker or adjudicator has no declared provider, or shares one with
  another of them (K12).

The second vote drew on five providers, two of them by chat.

**K20. The drafter's pass.** It writes the full record (format 2, `docs/annotation-records.md`):
- the scheme, instances, premises, bindings, role, polarity, target and question;
- the narrative-form field;
- candidate patterns, in `notes.candidate_pattern`.

**K21. The other passes: the same instrument, independently.**
- **The same instrument.** Each provider writes the full record with the drafter's instrument, by any route (K28).
  - The six fields D137 votes on are read from each record (`converge.py`, as `ballots.py` and `agreement.py` read
    them), and since change 3 a seventh, the narrative form (D133), which no reference scores yet. Polarity is read
    where only the relation is unsettled (D102; the review of revision 2, A E3).
  - Version 1's blind passes coded the six fields alone. Version 2 runs one instrument, so every route has the same
    input and the same checks, and the whole records can be compared (K25).
- **What each pass sees:** the item (K10), the thesis, the case record and the frozen lexicon. Nothing of another
  pass. This is graph-assisted interpretation: the instrument's task (K30 names its baselines).
- **No second pass.** In the second vote, voters shown the gold accepted it, where their own blind value had
  differed, in 90 to 100% of those fields (`docs/kialo-batch2/votes/README.md`, version 3).

**K22. Public reasons, complete in every record.** For reasoning data:
- the why (`notes.text`);
- each alternative scheme with its `why_not`;
- each premise's status (explicit, inferred, supplied);
- a confidence;
- what was unsure.

They are the seeds the format already holds (the workspace's `verify/meta-argumentation-2026-11-28/ANSWER.md`). A
record may lack one. They are checked as `reasons_complete`, which `converge.py` writes for each record in
`status.json`, and which `release.json` carries: `notes.text` is not blank, every alternative scheme has its
`why_not`, every premise its status, and both confidences, the role's and each instance's scheme's, are given. It holds
no record from release. A reasoning-data export takes only the records where it is true; no such export exists in code
yet (the reviews of revision 3: A E10; revision 2's C E13).

**K23. What the passes are not shown:** the comments, moderators' flags and edits (K10). Showing them would change
the instrument, which a later proposal may test.

**K24. Runs.**
- Model runs with the owner's keys run on the owner's machine, and record their spending (D046).
- Each run's calls are recorded (`docs/llm.md`).

## 7. Convergence and calibration, by models only (D137, adapted by D143)

**K25. Consensus by Bayesian vote; the reviewer reads the whole records.** `converge.py` does it, on a run of all
passes:
- **The votes.** For each claim and each of the six fields, and the narrative form (K21), another provider's value
  equal to the drafter's (one shared normaliser, `docs/kialo-batch2/votes/fields.py`) is an accept, any other value a
  reject, a missing or unresolved value no vote.
  - A key the record omits is no value: its primary instance's scheme object, `walton_id` or `fit`, or its role's
    `kind`, `polarity` or `cq` (the reviews of revision 3: A E12).
  - The drafter's provider does not vote.
  - The sessions of one provider are one voter, joined by majority.
- **The posterior.** `consensus.py`'s Bayesian Dawid–Skene combiner (Simpson and Gurevych 2019) gives each field its
  posterior of being right. It learns the voters' rates, and the share of right values, only from claims the
  instrument does not disclose (the dataset's `disclosed.json`: the claims the guidelines name or code). With no such
  claim it learns nothing, and the priors stand (the review of revision 2, D E3; A N1).
- **Consensus:** a field whose posterior is at least 0.99, that every voting provider accepts, and on which at least
  three providers voted, in a run with at least 50 training fields. With fewer, the priors alone could pass 0.99, so
  no field is consensus and every field goes to the reviewer (verifier D). Nor is a field with no training unit of
  its own, a claim not disclosed on which a provider voted that field: its voters' rates for it would be the priors
  alone. It goes to the reviewer, and `status.json` gives each field's count (`training_units`; the reviews of
  revision 3: A W6; B W1).
- **Polarity is voted where only the relation is unsettled,** as D102, `ballots.py` and `agreement.py` read it (A E3,
  C E5, D E6).
- **Passes that are the same pass are refused:** two providers whose records are identical on more than half the
  claims, outside a diagnostic run (A W3). The records are compared without their free text (every `notes`,
  `why_not`, `en`, `label`, `note`, `english` and `description` member, and each proposed atom's English), so a copy
  whose reasons were reworded is a copy (the reviews of revision 3: B conv W1; verifier V1).
- **The reviewer.** It reads the whole records of the claims it is sent, and decides each field, or writes the
  adjudicated record.
  - **What sends a claim to it** (the review of revision 2, D E2): a difference in the fields Go compares (the
    scheme, fit, role, polarity, question, the target's claim, part, instance and formula, the bindings, the
    instances and the evidence); a difference in an instance's premises, each read with its role, formula, status and
    citation; a difference in the narrative form, where in a run of format 2 a pass that gives none differs from one
    that gives a form, `none` included (the reviews of revision 3: B's native control 3); or a finding of Go's record
    checks on any pass. Since revision 3.1 those checks hold R22, D138 for ordinary attacks: an attack at a conclusion
    or a premise of its target concludes that formula's negation or, of an evaluation, its contrary, and a bare
    assertion at a premise concludes its own statement (D147; `annotation-records.md` §10; the reviews of revision 3:
    A E11, B change-3 E1). `validate.py` checks the same, in parity. Public reasons in free text are not compared,
    since every pair would differ; the reviewer reads them in the records it is sent.
  - **In wave 0, every claim is sent** (`--review-all`): errors every pass shares are not sent by any difference
    (the review of revision 2: B E7, C E7, D E2). `converge.py --review-all` then refuses, outside `--diagnostic`, a
    run in which a claim has no review with the reviewer's own reading before it, or in which fewer than three
    providers besides the drafter's annotated (K19, K34; the reviews of revision 3: A E2, B W1).
  - **In wave 1 too** (D152): the reviewer runs by the API at no cost in the owner's time, and wave 1 measures
    what review adds on discussions the instrument was not built on. **From wave 2,** the claims routed to review
    and a random share of the agreed claims, drawn by a registered seed; the share is set from wave 1's measure and
    registered before wave 2.
    - **Wave 1's measure** (`report.json`'s disagreements): the passes differed on 58 of 31115's 59 items and 76
      of 14258's 77. The one item of each with no difference was its thesis, which the case fixes and the reviewer
      did not read. So every claim besides the theses was routed, and no agreed claim was left to sample.
    - **Registered for wave 2** (9 December): every claim is reviewed, a share of 100%, so `--review-all` as in
      waves 0 and 1, with no seed. With four passes this costs nothing more than routing does. The registration is
      the workspace's `kialo/wave2/WAVE2-PLAN.md`, section 3.3.
  - **It reads first, then compares** (change 3). The reviewer writes its own reading of the claim, with the
    annotators' instrument, before it sees the passes, and its review shows it that reading beside theirs. Its own
    reading never votes. A run whose reviewer did not read first (`wag-llm annotate --no-own`, or a run made before
    revision 3) is a diagnostic: `converge.py` refuses its reviews without `--diagnostic`, and releases nothing from
    it. Models revise poorly without feedback from outside themselves (Huang et al. 2024, p. 1),
    and voters shown the gold in the second vote accepted it on 1,458 of 1,476 second-pass fields (B, rechecked).
  - **Its own reading is checked** (the reviews of revision 3: A E4; B E3, native controls 1 and 2; verifier V2). A
    reading is the claim's record, with a non-empty instances list, that Go's record checks pass when it is read
    alone, as the reviewer wrote it. Go takes no other: an empty reading, or one the checks refuse, is a failed
    reading, the claim is not reviewed, and the next review asks for its reading again. A reading lost from its file
    is recovered from the run's call log. By a package or a chat, the reading is the reviewer's own: `wag-llm prompts
    --review --own` takes only replies imported under the reviewer's name, and only readings the run would take, and
    the reviewer's relay serves only its replies (`relay.py --reviewer`, K28). A claim whose reading it cannot take is
    left out and listed, and is asked again in a kit of its own (`kits.py --claims`), its reply imported with the
    first kit's (revision 3.1.1; the run-through of revision 3.1, F16 and F17). `converge.py` reads each reviewed
    claim's reading in `review/own-NAME.json` as Go does: `validate.py` runs on the file once, and a reading with a
    finding is read again alone. A review of a claim without such a reading is refused, outside `--diagnostic`: the
    run's `own_reading` flag is not enough.
  - **How its decision is applied** (C E5, D E1, D E6). A complete adjudicated record is taken whole. Field choices
    that all name one annotator, and decide every contested field, take that annotator's record. Otherwise nothing
    is spliced from two records: the drafter's record stays; a decided field whose choice keeps the drafter's value is
    "adjudicated"; one whose choice would change it stays "unresolved", with the reviewer's choice recorded. A field
    with no value in the record taken is "unresolved", never "adjudicated".
  - **What it decided is kept** beside what was taken (the reviews of revision 3: B E2, conv E3; A W5). Where the
    reviewer asked for a person on a field it decided, or chose for it another annotator than the record taken, the
    field's status records that choice (`reviewer_choice`), and the claim's status does the same for premises,
    evidence and instances, on which no field votes (`parts`).
- **The converged record** is the drafter's where nothing differs, and the reviewer's where it settled the claim. Its
  targets are then found again in the converged records, by the inference's structure (K44, D144).
- **Targets are compared on their claim and part.** The six-field vote never verified the exact instance (the
  external E5); the reviewer's whole-record reading does. So the target's exact part, its instance and formula, has an
  origin of its own (`exact`): the field's, except where the field is consensus on claim and part. Then it is
  "escalated" where the reviewer asked for a person on the target, and "adjudicated" where the record taken changes
  the drafter's instance or formula. A record whose exact target is escalated is held (K27; the reviews of revision
  3: B E2).

**K26. The posterior is not taken at its word: consensus is calibrated before it is trusted.**
- **The evidence** (the external E5, rechecked; the workspace's
  `verify/calibration-v2-2026-12-05/VOTE-CALIBRATION-v2.md`). On the second vote's blind passes, with coverage held
  fixed and the project's normaliser:
  - **On the 11 claims five providers coded,** a plurality of three or five gains 1 to 8 points over one voter on
    scheme, role, polarity, the question and the target, and half a point on fit (scheme 0.80 → 0.83).
  - **On the 17 four coded,** three gain 2 to 7 points on scheme, role and target (scheme 0.62 → 0.64), and nothing on
    the critical question (0.79 → 0.78).
  - **No gain is clear of noise.** With 11 or 17 claims, each interval spans 0.35 to 0.45.
  - **The models share their errors.** If five providers erred independently at one voter's rate, their plurality
    would be right on at least 0.94 of the schemes. It is right on 0.83.
- **Version 1's figures,** corrected:
  - its "0.71 → 0.68" came from item difficulty and the mixing of panels, not from the panel's size;
  - its "wrong about one time in five" mixed one time in twenty (five providers, 11 claims) with one time in three
    (three providers, 17 claims).
- **So consensus is calibrated, by models and tools, with no person** (D143):
  - **Against references people have already made:**
    - gold v1 on 13292: each status's error, field by field, on the 28 claims the guidelines do not name
      (`converge.py --gold`);
    - EthiX's human labels, for scheme recognition (the workspace's `verify/ethix-2026-11-27/`);
    - QT-Schemes, once its licence is confirmed.
  - **By other methods, not only more voters.** Debate among models does no better than sampling one model several
    times, at an equal number of responses. What helps is feedback from outside the model: other models, external
    tools and sources of knowledge (Huang et al. 2024, PDF p. 2). So each wave also has:
    - the reviewer's reading of whole records (K25);
    - the engine's checks: `validate.py`, the Go check and the replay (K43);
    - before an instrument change, a scheme check by the ASK's discriminating questions (Visser et al. 2021), by a
      model that neither drafted nor voted (`docs/kialo-routes/ask_check.py`, revision 3). Its questions are WAG's
      own wording of the key's distinctions, for WAG's schemes; the ASK's steps used as a model's own reasoning
      steps did not improve scheme classification (Bezou-Vrakatseli et al. 2025, p. 13670), so it serves as an
      independent check, not as the annotators' instrument. **It is advisory (D148):** it routes nothing and sets no
      bound, and reports exact agreement beside family agreement, every claim assigned in the denominator, one with
      no reply or an invalid reply included. On project reference v1 itself, its first version flagged 35 of 50
      claims, 27 of them for distinctions it did not ask as the guidelines draw them: the unit (the step that reaches
      the target), who bears a harm (OC13), and a course compared with the action (D089) (the reviews of revision 3:
      A's key study, B E9; verifier V3). Its version 2 states its unit, the record's primary inference, the step that
      reaches the claim's target, asks the other two, and adds a route for a thing judged good or bad by the end it
      serves. Wave 0 measures it.
  - **Note of 24 December 2026** (the system review of that day, METH-7 and METH-9; no rule changes). Two
    statements above say more than their sources:
    - Huang et al. 2024, PDF p. 2 names other models only as one kind of feedback from outside the model. In the
      paper's own test, critique and debate among models did no better than majority voting at an equal number of
      responses (pp. 2 and 7), and it warns that wrong feedback misleads models easily (p. 9). It gives no evidence
      that other models' feedback calibrates a consensus.
    - Gold v1 on 13292, the first of the references "people have already made" above, was made by models: it is
      project reference v1 (D145), which the owner verified on one item (13292.218). A calibration against it, and
      the bounds below, measure the consensus's disagreement with a model-made reference on one development
      discussion.

    D143 carries the same note.
- **Bounds and the stop rule** (version 1's review, E3).
  - **The bound.** Each field's bound is registered before wave 1, from the calibration kit's run through the whole
    loop (K34, wave 0).
  - **The bounds as registered** (6 December 2026, from 13292's run through the whole loop; the workspace's
    `kialo/wave0-run/BOUNDS-K26.md`). The consensus error on the 28 claims the guidelines do not name, and its
    exact one-sided 95% upper bound, from one discussion: scheme 1 of 19 (bound 0.226), fit 0 of 19 (0.146), role
    2 of 18 (0.310), polarity 0 of 26 (0.109), question 0 of 18 (0.153), target 1 of 15 (0.279).
  - **Wave 1 does not rerun the calibration kit** (D152): every field of wave 1 goes to the reviewer, the rerun's
    only consequence, and wave 1 runs the instrument and providers wave 0 calibrated. Wave 2 reruns it.
  - **Every wave reruns the calibration kit** with its own instrument and providers. A field whose consensus
    error there exceeds its registered bound goes to the reviewer wholesale, in that wave and the next (the review
    of revision 2, B E11: "passes its bound" read both ways).
  - **What a bound can say.** With no error in 28 independent claims, the one-sided 95% upper bound on the error is
    10.1%; with seven, 34.8%; a bound of 1% needs 299 claims with no error (the review of revision 2, D). Claims of
    one discussion are not independent, so the calibration's bounds are loose. A rerun of the calibration kit scores
    the same 28 claims again: it measures run-to-run variation, and adds no independent claim (the reviews of
    revision 3: A W3, B's outcomes E1). Every bound is registered with its size and the number of independent
    discussions behind it: one, for now.
  - **How the calibration is scored** (the review of revision 2: C E6, E9; D E5, E6). Only the assigned claims are
    scored, never the context items, each weighted by one over its inclusion probability (K14; the reviews of
    revision 3, B E10), with the unweighted figure beside it. Every assigned claim and applicable field is in the
    denominator. Coverage, correctness per assigned field and correctness given a value are reported apart. A question
    is scored against the reading its converged target matches (D115), and the target and its question are also
    scored jointly, on one reading, its exact part settled. Since revision 3.1 (the reviews of revision 3: A W6, E12,
    E13): the counts by origin are weighted as the totals are; a `sample.json` whose chosen claims repeat, are not
    among the items, or lack a stratum or an inclusion probability is refused; a key the record omits is no value, so
    it is not covered; and the question and the joint measure pair a target with a reading by one identity: claim,
    part, formula and the instance by its structure (`target_instance_v2`).
  - **What the calibration's claims can show** (the reviews of revision 3: A W2). All 28 claims the guidelines do
    not name have a named claim in their context, 18 as their immediate parent. They measure continuity within one
    discussion, not generalization; the graph-copy baselines (K30) are reported beside them. The exposure check counts
    these figures on every wave's prompts (K9).
  - **The stop rule.** A consensus field found wrong in the calibration, beyond the bound, stops consensus on that
    field until the cut-offs are recalibrated (D137's stop rule, with the calibration in the audit's place).
- **What the records then are.** Each is a consensus of models, and labelled so (K41). None is called verified by a
  person (D045). A human reference or a person's audit comes later, if the owner decides it is needed (D143).
- **The limit, stated.** A fault every model shares, and that neither the references nor the tools show, stays unseen.

**K27. What cannot be resolved stays unresolved,** with its reason, and is not guessed (D102):
- a field the reviewer could not settle;
- a review that asked for a person: it settles no contested field, and its record is held from release, even where
  it escalated no field (no person in the pilot, D143), unless a proxy vote the owner agreed to closes it (D155);
- a review that failed;
- a field a partial or mixed review decided against the drafter's value: no record is spliced from two passes, so the
  reviewer's choice is recorded beside the field, and the field stays unresolved (the review of revision 2, D E1);
- a target's exact part that the reviewer escalated (K25): its record is held;
- a target that no single instance of the converged record matches (K44, D144), and an instance a pass left
  unresolved for another reason than that it could not see it: it is listed for the reviewer in `status.json`'s
  `targets_for_review`, and its record is held (the reviews of revision 3: A E3, B E2).

## 8. The three routes: API, package, Markdown

**K28. Every step can run by any of three routes,** with the same input and the same checks:

| Step | API | Package (an agent that reads and writes files) | Markdown (a chat service) |
|---|---|---|---|
| The lexicon: pass, check, adjudication (K12) | `wag-llm ask` on `tasks.py`'s prompts | `kits.py` on the same prompts; `import_replies.py` | the same |
| The passes (K20, K21) | `wag-llm annotate` | `kits.py` on `wag-llm prompts`; `import_replies.py`; replayed through `wag-llm annotate` by `relay.py` | the same |
| The review (K25): the reviewer's own reading, then its review | `wag-llm annotate --reviewer` | the reviewer's first-pass kit, its replies imported under its name (`import_replies.py --name R`); then `wag-llm prompts --review RUN --own OWN.json`; `kits.py`; `import_replies.py`; replayed as the run's reviewer by `relay.py --reviewer R`, a profile that names its own reading and its review when the run is made (`annotate --no-review` first; F18) | the same |
| The alignment of proposed atoms (K12), from the complete run | `wag-llm ask` on `tasks.py atoms-align`'s prompts; `align.py` | `kits.py`; `import_replies.py`; `align.py` | the same |
| Convergence and calibration (K25, K26) | `converge.py` on the run | the same | the same |
| The scheme check (K26) | `wag-llm ask` on `ask_check.py task`'s prompts; `ask_check.py score` | `kits.py`; `import_replies.py`; `ask_check.py score` | the same |

- **Bound to their prompts** (external E1, E2). Every kit, reply and run pins its system prompt and each item's
  prompt by sha256 (K42).
- **In a chat,** each file of the Markdown kit is pasted as its own message, not attached: the import takes a reply
  from the chat's export only for a prompt the export's user turns hold (K42), and an attached file may not be kept
  there.
- **Each pass's record names its route,** with its provider, model and session.

**K29. Speed comes from the routes in parallel, and from method, not from more voters.**
- **More providers add little, though not nothing.**
  - On the same claims, three or five providers add 1 to 8 points over one, and five beat three by 1 to 4 points
    where all five coded, on every field but fit, where they gain nothing (K26).
  - The protocol asks for at least three providers besides the drafter (K19). More add a little accuracy, at a
    provider's cost each.
- **The time that converges a dataset goes to:**
  - the reviewer's reading;
  - the calibration (K26);
  - instrument fixes where errors cluster (K17).

## 9. Measures and the held-out test

**K30. Each wave reports,** with intervals clustered by discussion, and the number of clusters stated:
- **For each field and status** (K41): the counts; the error against the calibration kit's gold; and agreement
  between providers, before and after review.
- **Baselines** (the external E6), on the same claims, with each result:
  - a constant "no question";
  - the first edge's sign for polarity;
  - the first parent for the target claim;
  - the commonest scheme.
- **Critical questions:** reported apart for a named question and for none. On the second vote's claims, a constant
  blank scores 0.75.
- **The census by thesis kind:** schemes, critical questions, roles, with weights for samples (K14).
- **Candidates,** with their sightings (process.md §8).
- **From the whole discussions' replays:** the moves played as intended, played as Other, and not played, and the
  moves players could not make (K43). "As intended and not Other" is reported beside "as intended": on gold v1 they
  are 22 and 27 of 49 (the review of revision 2, C E10, D).
- **The calibration's measures** (K26): coverage, correctness per assigned field and given a value, and the joint
  target-and-question measure.
- **The scheme check** (K26), advisory (D148): its agreement with the converged records, and on the calibration kit
  with the reference, by family and exactly, of every claim assigned.
- **The reviewer's effect,** from its own reading, the passes and its decision: how often it corrected a wrong value,
  harmed a right one, or took the passes' value against its own reading (the review of revision 2, B).
- **Where the replies came from:** for each provider, its replies from kit files, from chat exports and from saved
  pages (the review of revision 2, B E4).
- **Narrative forms** (D133), with their statuses, and each pass's coverage: how many of its records give a form,
  `none` included (the reviews of revision 3: A E11, B W2).
- **The lexicon's gap** (K12), and the alignment's merges of proposals whose English differs, each with its reason
  (`same_meaning`).
- **The meta layer's counts.**
- **Costs:** dollars and tokens from the providers' usage records, prompt lengths, and the cost per converged field.

**K31. The held-out test.**
- **Registered before any held-out claim is read,** as EthiX's was. The registration states:
  - every use of the set (K4);
  - what is run and what is read, by whole discussion;
  - each field's error bound, and the sizes, planned from the gain to detect;
  - the baselines;
  - each outcome's consequence.
- **Run once.** Its scripts are tested on stand-in data before the run.
- **What it reads:** the held-out samples and whole discussions (K15, K3), with the frozen instrument of the last
  development wave.
- **Its reference, named for each field** (the reviews of revision 3: B's outcomes W1). An accuracy needs a
  reference made independently of the models scored: EthiX's human labels for scheme recognition, or a human
  reference if the owner decides one is needed (D143). A field with no registered reference is reported as
  agreement among models, never as accuracy.
- **Its design** (D180, approved by the owner on 23 December 2026, with the full panel): the workspace's
  `verify/evaluation-design-2026-12-21/TEST-DESIGN.md`, draft 3. It is registered, with its floors and its panel
  manifest, after a comparable development run on the finished instrument (its §2). Its strict game measure counts a
  move with generic support as one with Other (its §13, the owner's yes of the same day).

**K32. D129's engine-assisted pass.** If one is tried, D129 judges it: first a headroom gate on 60 to 100
development items, each coded independently by two people; then the held-out discussions. It needs people, so it
waits for the owner's decision (D143).

## 10. The keystones: what each takes from the pilot, and when it is done

**K33.** The bars each row names are registered with the held-out test (K31), not chosen after it. A row is done when
its bar is met on the held-out test. A "finalised" catalogue entry or game profile needs its own tests too.

| Keystone | What the pilot gives it | Done when |
|---|---|---|
| Argument mining | Every discussion's claims, relations and votes (intake); converged targets and roles on the samples | Target (claim and part) and role, converged by K25, are right against the held-out reference at or above the registered bar, and above the graph-copy baselines (K30) by a registered margin |
| Schemes and critical questions, converged | The census by thesis kind; candidates and their sightings; the share coded `other` | New candidates on the held-out samples are counted, against the last development wave's rate; the `other` share stays within its interval; scheme and named-question accuracy meet their bars. Finalised when every scheme the census uses has a catalogue entry a person has verified (D045) |
| The full NASCQ | Replays of the whole policy discussions; the moves players could not make | D082's two parts. Within the versioned set, every question can be asked and every answer has a tested contract (target, binding, effect, refusal, replay). Beyond it, the measured shares: the answers found in coded data and in play that can be played as meant, and the answers that should be refused that the game refuses. Every scheme family above a registered share of the census has a game profile, or a registered reason why not. In each whole policy discussion, the share of moves played as intended (not as Other, not refused) meets the registered bar (the reviews of revision 3: B's outcomes E3) |
| Gameplay | The whole discussions (K13) | The registration (K31) names the whole policy discussions it replays, at least two; with none, the row cannot be met. Each one's replay accounts for every claim (K43), and its moves played as intended meet the bar above. Value and fact discussions are played too, in the debate game, since D163 (the owner, 10 December); the persuasion protocol (D087) stays the research goal. Claims about real players need play with people, which the pilot does not have (D143) |
| Argumentation research | A versioned codebook; every record's provenance and statuses (K41); the disagreements and accepted readings, kept; the weighted samples (K14) | A research question registered before the held-out test (K31), answered on the held-out discussions with each record's status and D143's limit stated, and robust to the alternative readings and to leaving out the unresolved records (the owner's keystone, version 1's review N2; the review of revision 2, A W7) |
| Scheme and question classifiers | Converged labels, with their statuses and agreement | Trained on development items only; evaluated once on the held-out samples, by whole discussion, per class; better than the registered baselines (K30) |
| Reasoning data for models | Converged records with complete public reasons (K22) | A registered number of development records whose fields are all "consensus" or "adjudicated" (K41), the held-out kept apart for evaluation |
| Meta-argumentation | Every judgment's recorded procedure (votes, rules, the review, proxies) and K22's reasons | WAG's own judgments carry public, challengeable reasons (D158): the stage-4 trial does better than K22's notes at matched cost |
| Platform discourse | The meta layer of every discussion (K10) | Its own study, proposed after the pilot (plan, stage 4) |
| Story schemes | The narrative-form field (K18, D133) | After the pilot, the count ranks the story family among the others (D133) |

## 11. Waves

**K34. The order.** The owner moves the annotation waves ahead of stage 2's end. Stage 2's open items concern the
game, and the replays use the game as it stands (the owner, 5 December: "pushing for an updated and finalized
revision of the annotation package"; the workspace's `verify/owner-2026-12-05/OWNER.md` §10).
- **Before wave 0, in revision 3** (the four reviews of revision 2 agree on the order: the tools and change 3 before
  the run that registers the bounds, which would inherit any defect):
  1. **Intake** fixed and run again (K5–K10), with every discussion accepted (K7).
  2. **The tools,** fixed and tested, each fix with a test that failed before it: the three routes bound to their
     kits (K28, K42), the sampler (K14), the lexicon tasks (K12), `converge.py` (K25, K44), the replay's accounting
     (K43).
  3. **Change 3** built (K18), and the ASK check (K26).
  4. **This protocol** reviewed until the reviews converge: a round whose verified findings hold no new error. From
     revision 3.1 on, that round is focused (D149): the reviewers rerun their own controls on the revision and review
     its diff, and every row of its closure register has a test that failed before its fix. A finding outside the diff
     is registered with the use it blocks, and stops wave 0 only if it blocks change 3's gate, the calibration or
     67251's run.
- **Wave 0, in this order:**
  1. **Change 3's gate** (D121): the owner's run, on the calibration kit.
  2. **The lexicon calibration** (K12): the lexicon pass, check and adjudication from 13292's seed folder; the passes'
     accuracy with the built lexicon against the gold's.
  3. **The calibration kit (13292) through the whole loop,** by the routes to be used, every claim reviewed
     (`--review-all`), in this order: the passes; the reviewer's own reading and its review; the alignment of
     proposed atoms, from the complete run; and convergence, which checks wave 0's run profile (`converge.py
     --review-all`, K25). An alignment made before the review would miss what the review's continued run adds (the
     reviews of revision 3: A E7, B routes E4). It is scored against gold v1 (K26), with the ASK check.
  4. **67251 whole, end to end:** its case record checked, its lexicon built, checked, adjudicated and frozen; then
     the same loop, in the same order; then the replay of `converged.json`, each move with its record's statuses
     (K43). It is the engineering pilot: it finds failures, and measures no accuracy, since nothing on it is a
     reference (the reviews of revision 2: B's micro-pilot, D's first end-to-end replay).
  5. **Each field's bound registered** (K26), with its size.
  6. **For wave 1's samples** (31115, 14258): each case record checked by a model (K11), each lexicon built,
     checked, adjudicated and frozen (K12).
- **Since 6 December** (D153, D154): wave 1 starts while 67251's loop and the seed folder's passes finish, by the
  Markdown route for the four coders and the API for the reviewer; a fault they find is fixed before wave 1
  converges. Between wave 1 and wave 2, one change through the gate (change 4) corrects the catalogue and carries
  D160's text: `division_generic`'s formulas, which were `composition_generic`'s (D042); the two templates with a
  space before their bracket (`from_model`'s `carry_out_act (A,X)` and `abductive_backward`'s `data_account (A1,D)`);
  four titles (`verbal_classification_vagueness`'s, `rule_mental_world`'s, `abduction`'s, and the one title that
  `slippery_slope_base_case` and `slippery_slope_inductive_step` shared); and D160's text in the guidelines, sections 3
  and 6 item 3 (D160, as the owner amended it on 10 December).
- **Since 16 December** (D172, D173, D174): after wave 2's stage 2b, one change through the gate (change 5) moves out
  of Other the steps a scheme fits: the guidelines' version 5 (§7: a scheme fits when the claim states or implies its
  distinctive premise, the others supplied, as the literature reads an argument with missing parts; a reason that no
  more specific scheme fits is `defeasible_modus_ponens`; a reply is coded by what it argues; an answer at an
  exception; Other only where nothing fits, its pattern named), fourteen schemes and four exceptions (proposal D173,
  version 2, after the named model's review of version 1),
  and the validators' new answer schemes and R23. Its gate is D121's API run on the calibration claims, with the
  losses in the steps the change means to move out of Other counted apart, and a census of the 307 released Other
  steps under the change (D174), whose pilot steps are its purpose test; Meta, or DeepSeek in its place, counts in
  Claude's place where Claude reviewed the released records (D171, as the owner amended it on 16 December). If the
  gate keeps it, stage 2c and the later waves code with it, and the census's settled codes are applied to the
  released records as their release v2.
- **Wave 1:** the target-complete samples of 31115 and 14258 (K14), seed 20261205, every stratum with a slot:
  - 31115: 40 scored claims and 18 context items, with the thesis (59 items);
  - 14258: 40 scored claims and 36 context items, with the thesis (77 items).

  67251's run in wave 0 (64 items) joins wave 1's report when the instrument has not changed since.
- **Wave 2:** samples of 24252, 1715, 58092 and 50879, and the value discussions of K36 whole: 34152 and 34335.
- **Later waves:** 21159, 27596, 54660 and 63178; 63205 and 63748 split by D146.
- **The held-out harvest:** 20 discussions, by K1 and K3, sealed on arrival (K4). The test is registered (K31) after
  the last development wave.

**K35. The budget.**
- The owner sets each run's limits (D046).
- **What drives the cost.** Each call carries the system prompt (the guidelines and the catalogue: about 272,000
  characters). Anthropic's prompt cache, and the other providers' own, cut its cost after the first call (`docs/llm.md`).
- **The scale.** At the production annotator's rate in D121 (about $13 for two runs on 50 claims), one pass over
  wave 1's 136 new items (31115's 59 and 14258's 77) costs about $18. Four passes and a review cost roughly $80 to
  $100 for wave 1, with the calibration kit's rerun on top; 67251's 64 items are wave 0's (the reviews of revision 3:
  B's outcomes W2).
- **Revision 3 adds:** the reviewer's own reading, about one pass's cost over the claims it reviews; in wave 0 every
  claim is reviewed, so wave 0's calibration costs about six passes over its 50 claims (about $40) and 67251's about
  six passes over its 64 items; the scheme check, one short call per claim; the alignment, one call per discussion.
- **What each wave reports:** dollars, tokens and the cost per converged field (K30).
- The package and Markdown routes cost the owner's time instead of money.

**K36. A value discussion, and D139's test.** The owner's discussions of 5 December brought two value discussions,
designated development material: 34152 (100 claims, a passed harvester audit), K36's value discussion for wave 2, and
34335 (63 claims), which joins it whole. Both serve D139's test. D139's guideline and catalogue
sentences are a change of their own, after its test (K17).

## 12. Data

**K37. The alias registry.**
- **It is kept apart from the intake's output,** in a private file that only the owner and the developer read.
- **It is used only:**
  - to keep each account's alias the same across discussions and captures;
  - to honour a request to remove someone's contributions.
- **Profile analysis works on aliases only,** from the alias index and each discussion's meta layer: an alias's
  claims, their schemes and roles, its comments. It never uses the registry.
  - Aliases are pseudonyms with limited linkage: unlinked identities and mentions in text limit them.
  - Crowd votes, flags and the engine's rulings do not measure a person's reasoning.
- **The registry is never:**
  - joined to the annotations;
  - used to identify or contact anyone;
  - put in a dataset, a model's training data, a report or the public repository.
- **Aliases do not hide the author of a public, searchable text.** So no one using the data looks an author up, and a
  dataset released beyond review says so (version 1's review, W15).

**K38. The public repository** holds no alias key and no participant data. Its only Kialo text is batch 2's: the 50
claim texts of 13292, in `docs/kialo-batch2/items.json` and its copy for the built-in dataset, with their parents' and
neighbours' texts as the items give them. The pilot's other discussions, and every comment, stay in the private
workspace. Kialo's content keeps its own terms (D044, D080), and its presence in a repository grants no further use.
Research use follows D079 (the review of revision 2: B E16, C E14, D W3, A W7: version 2 said "no claim text").

**K39. Datasets made from the pilot** carry:
- aliases only;
- their provenance (K5);
- every field's status (K41);
- the calibrated error rates (K26).

Before a release beyond review, or a transfer for training, the permitted use of texts, quotes, profiles and training
examples is settled (D079).

## 13. Not decided here

**K40.**
- **The persuasion protocol** (D087): it stays the research goal for value and fact theses, which the debate game
  plays since D163.
- **D139's application,** and the candidate's own proposal.
- **After the pilot** (D124, D133, plan stage 4):
  - the meta layer's scheme;
  - the story track.
- **The held-out test's numbers,** registered with it (K31):
  - each field's error bound;
  - the samples' size per discussion;
  - the baselines' margins.
- **A person's reference or audit,** if the owner decides one is needed (D143).

## Rules added in version 2

**K41. Every label says how it was made** (D145). Each converged field carries a status of independent parts
(`converge.py`'s `status.json`):
- **its origin:**
  - consensus of models, with its posterior and each provider's vote;
  - adjudicated by a model, the reviewer's;
  - unresolved, with its reason (K27);
  - not voted: the thesis's relation, or a relation the drafter left unresolved;
- **the formal checks:** `validate.py`'s findings on the record, or none. Go's record checks refuse the same records
  on every tested defect (`validator_parity_test.go`, `change3_test.go`) and send a claim to review (K25);
  `converge.py` does not run them;
- **the replay:** played, as intended, not Other, once the replay has run;
- **a check against a source:** none in the pilot, unless a reference covers the field;
- **verified by a person:** none in the pilot (D045, D143).

The narrative form (D133) has the same status as the six fields. The target's exact part has an origin of its own
(`exact`), and a field keeps the reviewer's choice where the reviewer escalated it or chose another annotator than the
record taken (`reviewer_choice`; K25). A field's posterior and votes are of the drafter's value: where its value is
another, the review's or a proxy vote's, or none, the status names the value they are of (`posterior_of`). Each
claim's status also says how it was reviewed (`review`): its outcome (reviewed, not reviewed or failed), whether it
has the reviewer's own reading, and why not, and whether the reviewer asked for a person; and whether the record's
public reasons are complete (`reasons_complete`, K22). `status.json` records the sha256 of every file its figures rest
on (`inputs`), and each field's own training units (`training_units`, K25).

A formal check is not a check against the source, and is reported apart. `converged.json` is the development view:
every record, with the drafter's values where a field is unresolved, read with `status.json`. `release.json` holds only
the records whose every voted field is consensus or adjudicated, whose exact target is settled, whose targets are
resolved, whose reviewer asked for no person (K27) and that pass the checks, each with its statuses; a run marked
diagnostic releases none (K19). The release is closed (the reviews of revision 3: A E1; B E1, conv E1): a record that
names a record held back, as its target or a challenge's instance, is held too, until none does (a further placement
whose claim is held back, or whose exact target D144 cannot resolve, does not hold its record: it keeps its claim and
relation, its exact target dropped and listed for review, D162);
then `validate.py` checks `released.json`, the same records as an annotation file, and what it flags is held, again
until nothing changes. `release.json` lists each record held back with why (`held_back`), and `validate.py`'s last
check of `released.json` (`formal_release`). A field "not voted" (the thesis's relation, a relation the record leaves
unresolved under D102, a narrative form not given) does not keep a record out: its status says so, and a consumer
that needs the field reads it there. Nor does a relation a proxy's vote closes open under D102 where the parent has
no premise to back (D155): it is "closed" with no value and marked open. A dataset beyond development is made from `release.json` (the review of revision
2, D E11). A value made by models is called a consensus of models, or adjudicated by a model, never gold or verified;
gold v1 is project reference v1 (D145).

**K42. Inputs and replies are bound by digest** (the external E1, E2; the reviews of revision 2: A E1, B E1–E4, C E1,
D E9).
- **Kits.** A kit is built into a new, empty folder. Its manifest pins every file, the system prompt and each item's
  prompt by sha256.
- **A reply is bound to the kit it answered.** The importer reads the kit's manifest, the one around a `replies/`
  folder or the one `--kit` names, and refuses a reply whose kit's prompt or system differs from the prompts it is
  imported against: a reply made for older prompts is never bound to newer ones.
  - The kit must be as `kits.py` issued it: a file its manifest pins that changed, or is missing, refuses the import.
    Its `replies/` folder, which the annotator fills, is not checked (the reviews of revision 3: A E4).
  - Each reply records who bound it to its kit (`bound_by`): "kit" for a kit's own `replies/` folder, "operator" for
    any other source, which `--kit` or `--no-kit` binds (the reviews of revision 3: A E4; B routes W1).
- **Each reply records its source:** a kit's file, a chat export's assistant turn, or a saved page. A saved page cannot
  show who wrote a block, so the label goes with the reply to convergence, which reports it (K30).
- **Replies.** An importer takes only what can be the model's reply:
  - one JSON object of the task's shape;
  - no member given twice;
  - not a block of the outgoing kit;
  - from an export, the assistant's turns only, and only for a prompt the export's user turns hold (line ends and
    trailing spaces aside): any other is refused, and listed with the replies that answered other prompts (the
    reviews of revision 3: A E4; B routes W1).

  A claim answered twice differently is ambiguous, and refused. Replies are kept raw, with their digests, and marked
  "imported" until `wag-llm` has validated them. The tools that read a stored reply later (`lexicon.py`, `tasks.py`,
  `align.py`) read it as the importer does, and refuse one whose JSON blocks hold two different objects, on every
  route (the reviews of revision 3: B routes E3).
- **The relay** serves a reply only for the system prompt and the claim prompt it answered, and only while the stored
  reply still has its digest. It can serve several replies files, each for its own system prompt, so that one profile
  serves a reviewer's own reading and its review. Given `--reviewer NAME`, it refuses every request unless each
  replies file holds NAME's replies (the reviews of revision 3: A E4; verifier V2). `wag-llm` then checks that the
  reply is the claim's: its parser refuses an annotation of another claim (verifier A).
- **The lexicon route** binds the same way: a task records the digests of its dataset's case, items and lexicon, and
  `lexicon.py` takes only a reply to that task's prompt, on a dataset whose files still match (K12). At every join of
  the lexicon chain and the alignment, a reply must have answered its task's system prompt, by digest (the reviews
  of revision 3: B routes E1).

**K43. A replay accounts for every claim** (the external E8).
- **What it requires:**
  - the thesis's record and the discussion's case;
  - the title from the discussion.
- **Missing records.** Every assigned claim without a record is listed as missing, and the replay fails unless that
  is allowed.
- **The report** pins the annotations', items' and case's digests. A gate checks that the committed batch-2 report
  was made from the committed gold.
- **Per move,** it reports the intended target and formula, what was played, and whether it played as intended.
- **Parents first** (the reviews of revision 3: A E8; revision 2's C E10). Each claim is played after the claim its
  target names, whatever the items' order: the next is the first claim, in the items' order, whose target is played
  or is no claim of the items, and a cycle is taken in the items' order.
- **A move whose target is absent** (its record held back, or the claim not played as an argument) is played as a
  new argument, and labelled a cascade that names the missing claim (`played_without_target`). It is as intended
  only when the statement it was about is the game's claim or its negation, and it concludes one of the two, or when
  it is an amendment or another course (verifier V4).
- **The side that moves** (D073; applied 23 December 2026). It is composed along the claim's target chain to the
  thesis, which Pro holds: a claim for its target moves for the side whose argument that is, and a claim against it
  for the other side. A claim's own instances are its side's, and an instance by the discussion is its side's or the
  other's as it argues for or against the claim's statement. Each row says which side moved (`side`), and the
  summary counts them (`sides`). What the chain does not settle is flagged, not guessed (`side_flags`):
  - a held claim, which has no record, has the side its placements in the discussion imply, when they agree
    (`held`). Kialo's relation agrees with the annotated polarity in all 452 records of the seven releases of
    21 December 2026 whose target is their first Kialo parent. So a cascade (above) at a held claim is played by
    the side that claim's placement implies;
  - a record whose target is no claim of the discussion, or that names none, has its own placement's side
    (`placed`);
  - a record with further Kialo parents moves at its actual target; each further placement is listed with the side
    it implies (`multi_parent`), and one that implies the other side is named (`placements_disagree`);
  - a claim whose chain is a cycle, or meets what no side follows from, has no side and is not played.

  Until then the side was the claim's stance on its immediate target, so a reply to Con's argument was moved by
  Con: the labels did not change, but the owners and scores did (`docs/kialo-batch2/test_to_wag_sides.py`, D1-D13;
  `test_to_wag_handler.py`, H5).
- **The statuses beside the moves** (the reviews of revision 3: A W5). `to_wag.py --status STATUS.json` gives each
  row its record's statuses, and the report pins the status's sha256. The status must be of the replay's files, each
  by the sha256 its run recorded for it by name: its inputs' `items.json` and `case.json` are the replay's items file
  and case record; the file replayed is the `converged.json` or `released.json` its run wrote (its inputs'
  `annotations`), or a migration of one that a migration report beside the status records (its sha256 pinned as
  `migration_sha256`); and it has a status for every record. Otherwise it is refused, before any game is made. Until
  23 December 2026 the digests were looked for under any name, and the file replayed was compared with the file beside
  the status, so a `released.json` changed in place was joined (the third party's review of the test design, F10).
- **Through WAG's own handler.** A test replays the gold through the server's HTTP handler, with no port
  (`docs/kialo-batch2/test_to_wag_handler.py`; revision 2's synthesis §6): the committed report comes out byte for
  byte; a claim moved before its target changes nothing; and with each claim that another targets dropped in turn,
  a move left with no target is labelled as above.

## Rules added in version 3

**K44. A converged record's targets are found by the inference's structure** (D144). After the records are chosen
(K25), each target is found again in the converged records, parents before children:
1. a target at a primary instance is the converged record's primary;
2. a target at a secondary instance, named by its id in the pass whose record it follows, is the converged record's
   one instance with that instance's structure: its scheme, conclusion, premises (each role and formula) and `by`
   (`annotation-records.md` §11, `target_instance_v2`);
3. failing that, and for an instance the pass could not see, which it left unresolved as "not shown" or "not yet
   annotated" in any wording, it is the one non-primary instance that holds the target's part with the target's
   formula;
4. if none or several match, and for an instance a pass left unresolved for any other reason, the target stays
   unresolved, with its reason: it is listed for the reviewer, and its record is held (K27). The third step is not
   run on another reason: "two readings remain plausible" on 13292.7 would take #2, where the reference has #1.

The instance taken must hold the part and formula the target names. Further placements and challenges are found the
same way. The statuses are then derived from the final records, and `validate.py` runs on them (K41). The conclusion
alone never identifies an instance: two instances of 13292.1 share one, and one statement can conclude several
arguments with different premises (Walton and Gordon 2015, p. 520). It answers the reviews of revision 2: A E4, C E12
and its verifier's finding that "not shown" targets were never settled (17 of gold v1's 49 targets are secondary),
and D E4 (4 of 50 targets broke on the real run); and the reviews of revision 3: A E3, B E2 and verifier V1 (a real
pass wrote all 18 of its markers in its own words).

## 14. What versions 2 and 3 answer

**Version 1's review** (`verify/kialo-protocol-2026-12-05/REVIEW.md`):

| Finding | Answered by |
|---|---|
| E1 the whole-record check missing | K25: the reviewer reads the whole records of at least four providers wherever they differ |
| E2 a model takes D137's person fields | D143 (the owner): no person in the pilot; K19, K41 say so in every record |
| E3 no audit bound in waves 1–2; D137's stop rule gone | K26: bounds registered from wave 0's calibration; the calibration rerun each wave; the stop rule kept |
| E4 the frozen lexicon drawn from the drafter | D142, amended; K12 |
| W1 the vote's tools built for gold v1 | K21, K25: one instrument; `converge.py` on any run |
| W2, W3 a 10% audit cannot calibrate; "three providers are enough" | K26, K29, with the corrected calibration |
| W4 a blind target equal to the drafter's | K25: claim and part, one normaliser; the exact target by the reviewer |
| W5 the lexicon evidence | K12: the lexicon enforced and its gap reported |
| W6 the seal blocks the test | K4: registered steps in an evaluator folder |
| W7 held-out policy discussions sampled | K3: those up to about 150 claims taken whole |
| W8 a pass judged on a set already read | K4: one registered use |
| W9 the value kind only in the held-out test | K3, K36: a value discussion in development first |
| W10 circular definitions of done | K33, rewritten as bars against references and baselines |
| W11 no size from the gain to detect | K14, K15, K31 |
| W12 few clusters, no weights | K14 (weights), K30 (clusters stated) |
| W13 K34's order | K34, rewritten, with stage 2's place stated |
| W14 the intake lessons | K14 (flags as signals; compound claims wait for a gated change) |
| W15 searchable texts | K37 |
| W16 aliases across discussions | K8, K37 (as decided by the owner) |

**The external findings** (`verify/chatgpt-findings-2026-12-05/`):

| Finding | Answered by |
|---|---|
| E1 a saved chat supplies its own answers | K42; `import_replies.py` |
| E2 stale kits; a relay blind to prompts | K42; `kits.py`, `relay.py` |
| E3 the validator's lexicon | K11 (`validate.py --lexicon`); K12 |
| E4 targets outside the sample; several parents | K10, K14 |
| E5 the vote's panels and normaliser | K25, K26; `fields.py`; `VOTE-CALIBRATION-v2.md` |
| E6 baselines; votes shown though K10 said not | K10, K21, K30 |
| E7 the protocol incomplete | K25, K26, K34 |
| E8 the replay's accounting | K43 |
| E9 refused intakes; split aliases | K5, K7, K8 |
| W1 strata with no chance | K14 |
| W2 the split | K3, K4, K31 |
| W3 the meta layer | K10, K40 |
| W4 costs and denominators | K30, K35 |
| W5 audits sized to their claims | K26, K31 |

**The four reviews of revision 2** (`verify/r2-reviews-2026-12-05/`, each checked by its own verifier; the synthesis's
§3 numbers the defect classes):

| Defect class, with the reviews' findings | Answered by |
|---|---|
| 1. A reply bound to whatever prompts are given at import; the relay serves a reply without its digest (A E1, W2; B E3, E4; C E1; D E9) | K42; `import_replies.py`, `relay.py` |
| 2. The lexicon route mixes discussions; the check optional (A N7, W12; B E1, E2; C E3; D E8) | K12, K42; `tasks.py`, `lexicon.py` |
| 3. The lexicon calibration shows the builder the gold's lexicon (C E2; D E7) | K12: the seed folder; `tasks.py` refuses more than the case's atoms |
| 4. A case record cannot be corrected (C E3; D E7, E8) | K11, K12: the adjudication's corrected case record |
| 5. A review misapplied: a field choice promotes a whole record; statuses wrong (A W5; C E5; D E1, E6) | K25, K41 |
| 6. Polarity dropped under D102 (A E3; C E5; D E6) | K25 |
| 7. Targets renumbered by the conclusion alone (A E4; C E12; D E4) | K44, D144 |
| 8. "Not shown" targets never settled (verifier C) | K44, D144 |
| 9. K19's reviewer rule only a warning (A W23; C E4; D E11) | K19 |
| 10. Shared errors and record differences never reach the reviewer (B E7, V1; C E7; D E2) | K25: what sends a claim; every claim in wave 0; the reviewer reads first |
| 11. The vote learns from disclosed claims (A N3; D E3) | K25: training on undisclosed claims only, a minimum of 50 |
| 12. Scoring: context items scored, denominators, D115's pairing, Other counted as intended (A W4; B E18; C E6, E9–E11; D E5, E6) | K26, K30, K43 |
| 13. The converged file read without its statuses (C S9; D E11) | K41: `release.json` |
| 14. What a label means (A W6, W21; B S1, E17; C E5; D) | K41, D145 |
| 15. K38's "no claim text" (A W7; B E16; C E14; D W3) | K38 |
| 16. Intake: a failed import accepted, an interrupted replacement, late links across runs, unknown votes as zeros (A W9, W13–W15, N11; B E15; C E8, W2; D E10) | K7, K8, K10 |
| 17. No untrusted-text boundary in the prompts; glosses unscanned (A W11, N10; B E5) | K9; the guidelines §6 item 1 |
| 18. One task view (B E13; C W4; D W1) | Kept as the graph-assisted task (K21, K30); the text-only and online views come before any classifier or training use |
| 19. Change 3 after the registration run (A; B E12; C; D W3) | K18, K34 |
| 20. The bounds' wording and arithmetic (A W22; B E11; C W3; D) | K26, K29 |
| Multiple-choice discussions (the owner's data of 5 December) | K2, D146 |
| The value discussion (version 1's review, W9) | K3, K36 |

**The two reviews of revision 3** (`verify/r3-reviews-2026-12-05/`, checked by four verifiers, one per theme across
both reviews; the synthesis's §3 numbers the rows):

| Row, with the reviews' findings | Answered by |
|---|---|
| G1. §6 item 3 against §4 and project reference v1 on a bare assertion (verifier V3) | D147; the guidelines' §6 item 3 (track A, checked twice) |
| G2. Rules of 13292 alone in every prompt (B change-3 W1; track A's check) | The guidelines' §3, §4 and §5 item 9 (tracks A and A2) |
| W1. An unresolved target in a pass's own words kept, not queued (A E3; B E2; revision 2's class 8) | K27, K44 |
| W2. A record missing a required key scored as covered and right (A E12) | K25, K26 |
| W3. A stale alignment used silently (A E7; B routes E4) | K12; K34's order |
| W4. The lexicon chain's joins (A E5; B routes E1, E3) | K12, K42 |
| W5. Two meanings under one spelling (A E7; B routes E5) | K12, K30 |
| W6. The reviewer's own reading unchecked (A E4; B E3, native) | K25, K28, K42 |
| W7. D138 unchecked for ordinary attacks (A E11; B change-3 E1) | K25's formal checks; D147 |
| W8. The scheme key unfit to route (A's key study; B E9) | K26, K30, D148 |
| W9. A diagnostic run that releases (A E2; B E3) | K19, K41 |
| R1. A release not closed under its targets (A E1; B E1) | K41, K43 |
| R2. A move with no target counted "as intended" (verifier V4) | K43 |
| R3. The replay's dependence on item order (A E8; revision 2's C E10) | K43 |
| The seed rule against value and fact theses (A E6); the freezer's robustness (A E5; B routes E2) | K12 |
| Intake and wave publication (A E9; B E7, E8) | K5, K7, K8, K10, K14 |
| K22's reasons unenforced (A E10; revision 2's C E13) | K22: `reasons_complete` |
| R14 by kind: a policy labelled fact, a malformed fact, a value thesis about an action (A E11; B change-3 E2) | K11 |
| The import binding: an edited kit, a reply bound by its operator, an export that does not show the prompt (A E4; B routes W1) | K42 |
| The lexicon tasks' resources (A W1; B routes E6) | K12 |
| Wave 0's run profile (A E2; B W1) | K19, K25, K34 |
| A pass copied with its free text reworded (B conv W1; verifier V1) | K25 |
| A field with no training unit of its own (A W6; B W1, conv W2) | K25 |
| What the review decided, lost: the exact target, premises and evidence (B E2, conv E3; A W5) | K25, K41 |
| Two target matchers in the scoring (A E13); unweighted counts by origin, an unchecked `sample.json` (A W6) | K26 |
| A narrative form left out: not routed, its coverage not reported (A E11; B W2, native control 3) | K25, K30 |
| The replay's join to the statuses (A W5) | K43 |
| The integrity and exposure audits, and the replay through WAG's own handler (revision 2's synthesis §6; A W2) | K7, K9, K26, K43 |
| The protocol's own text (B E10; A W3; B's outcomes E1–E3, W1, W2) | K3, K13, K26, K31, K33, K35 |
| The end of the review rounds | K34 step 4; D149 |

## 15. Changes after version 3.1.2

Version 3.1.2 (6 December 2026) is the registered text. Each later change to a rule is listed here, with its date,
its commit and the decision it follows, so that the text in force on any day can be read off; the rule's own text
above says what it is now. Version 3.2.0 (24 December 2026) gathers them.

| Date | Commit | Rule | What changed | Decision |
|---|---|---|---|---|
| 2026-12-08 | `5902776` | K33 | Meta-argumentation is done when WAG's own judgments carry public, challengeable reasons, and the stage-4 trial does better than K22's notes at matched cost; a discussion's own meta layer becomes a row of its own, platform discourse | D158 |
| 2026-12-08 | `74db4d9` | K41 | A field whose value is not the drafter's names the value its posterior and votes are of (`posterior_of`) | D157 |
| 2026-12-09 | `fa63b2b` | K41 | A further placement whose claim is held back, or whose exact target D144 cannot resolve, no longer holds its record: it keeps its claim and relation, its exact target dropped and listed for review | D162 |
| 2026-12-09 | `7ed0c18` | K25 | Wave 2's share of agreed claims sent to review, set from wave 1's measure: every claim is reviewed | D152 |
| 2026-12-10 | `05aaf39` | K34 | Change 4, between wave 1 and wave 2, named: division's formulas, the two templates with a space before their bracket, four titles, and D160's text in the guidelines | D042, D154, D160 |
| 2026-12-11 | `ac40ffb` | K33, K40 | Discussions of value and of fact are played in the debate game; the persuasion protocol stays the research goal | D163 |
| 2026-12-11 | `7f02e8f` | K19 (the proxy) | A vote for a reading that leaves its relation open under D102: the replay reveals the claim's statement in its target's argument (`revealed`), where it did not play it | D164, with D155 and D102 |
| 2026-12-13 | `1936716` | K19 | The owner may declare a smaller panel for named discussions, a declared deviation that the release's tier shows (wave 2's deviation 7, from 34335 on) | D150's declared deviations; the owner, 12 December |
| 2026-12-16 | `3d9f9f9` | K12 | The alignment may name its passes: an atom whose meanings differ between passes is aligned in each pass apart, and only one whose meanings differ within one pass is deferred | D142, as the owner amended its record on 16 December |
| 2026-12-16 | `9359be0` | K34 | Change 5, after wave 2's stage 2b: the guidelines' version 5, its catalogue, the validators, its API gate, and the census of the 307 released Other steps, Meta or DeepSeek counting in Claude's place where Claude reviewed | D172, D173, D174; D171 as amended |
| 2026-12-16 | `3670859` | K34 | Change 5's catalogue is proposal D173's version 2: fourteen schemes and four exceptions, after the named model's review | D173 |
| 2026-12-23 | `0d3e5da` | K43 | The side that moves is composed along the claim's target chain to the thesis; what the chain does not settle is flagged, not guessed | D073 |
| 2026-12-23 | `de1e10b` | K43 | The replay joins a status only to the files its run recorded, each by its sha256 and name, or to a migration a report beside the status records | none: a fault the third party's review of the test design found (its F10), fixed with tests |
| 2026-12-23 | `ac80d77` | K31 | The held-out test's design, draft 3, approved with the full panel; registered after a comparable development run on the finished instrument | D180 |
| 2026-12-23 | `1fda419` | K31 | The held-out test's strict game measure counts a move with generic support as one with Other | D180 (the design's §13) |
| 2026-12-24 | this version | K26 | Notes of correction on two of K26's statements (Huang et al. 2024; project reference v1); no rule changes | the system review of 24 December (METH-7, METH-9) |
