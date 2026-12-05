# The Kialo protocol: taking in, sampling, annotating and converging many discussions

**Status.** Version 2, 5 December 2026: a draft for the external reviewer, to iterate until the reviews converge
(the owner, 5 December: "we will iterate until converged"). It is registered (process.md §5) before wave 1.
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

  The table at the end (§14) says which rule answers which finding.

**How it cites.** Rules carry ids K1 to K43, cited by id; version 1's ids keep their meaning. The private records it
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

The twelve discussions WAG holds:
- **policy:** 13292, 5637, 14258, 1715, 24252, 31115, 67251, and 58092 (a verdict on a past act);
- **fact:** 2629, 13564, 27150, 50879;
- **value:** none yet (K36).

**K3. Designation, before any claim is read.**
- **Development:** 13292 (D129), and the seven discussions of 4 December (D141). Every choice of a model, a prompt,
  a rule or a bound is made on development discussions only.
- **Before the instrument is fixed for a kind,** development holds at least one discussion of that kind. Value has
  none yet: the owner chooses one by K1 (K36).
- **The held-out set:** 20 discussions (D129), drawn afresh by K1, and stratified by kind: at least 8 policy, 6 value
  and 6 fact. It is split by whole discussion.
  - **The game's measures.** Its policy discussions of up to about 150 claims are taken whole (K13), for the
    replay's measures. Larger ones are sampled, for the annotation's measures only.
  - **The annotation's measures:** all 20 carry them.
- **Participants.** 74 aliases write in two or more of the twelve discussions. The held-out report says how many of
  its authors also wrote in development, and gives the measures without them as well.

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
  - **Import:** WAG's import check, `wag-cli --kialo-check`, imports the discussion.
- **Publication.** Intake builds each discussion in a staging folder, and publishes it only when every check passes.
  - With it goes `ACCEPTED.json`, the digests of its files and the checks' results.
  - A refused discussion publishes nothing and changes no alias.
  - The sampler refuses a dataset without its acceptance record, or whose items differ from it (external E9).

**K8. Participants (D079).**
- **One alias per Kialo account** (`P000001` …), the same in every discussion and every run, so that the arguments of
  one participant can be studied together across discussions (the owner, 5 December 2026).
  - An identity is linked to its account through its discussion's participant records.
  - An identity whose account is not known gets an alias of its own, marked unlinked.
  - Aliases are appended, never renumbered. An identity linked to an account late keeps the account's older alias.
    The newer one is recorded as redirecting to it, and the data are rebuilt with the older (external E9).
- **Every identity takes its alias:** participants, claim and comment authors, mentions, moderators.
- **The registry** (alias to account, identities and names) is held privately in the workspace, never in the public
  repository.
- **The alias index** (`ALIASES.json`) lists each alias's claims and comments by discussion, and holds no identity.
- **Not kept in the intake's output:** cookies, sessions and screenshots.

**K9. Untrusted text.**
- Claims, comments and background texts are data, never instructions (D076).
- Intake scans them for text aimed at models: instructions to the reader, role prompts, hidden markup.
- Each hit is flagged, so that a run quotes it and does not obey it.

**K10. What each item holds, and the meta layer.**
- **Each item, as the passes see it (K21):**
  - the claim's text;
  - every parent with its relation and its text;
  - its chain of ancestors;
  - its siblings and children;
  - the impact votes, per placement and summed.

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
- **`validate.py` checks it:** R14 for the thesis's kind, once D140 is applied. It reads the case's own lexicon
  (`lexicon.json` beside the case, or `--lexicon`), and prints the digests of what it checked (external E3).
- **A model checks it** before any claim is annotated: the thesis, its kind and formula, the action, the actors and
  the contexts (D142, amended; `tasks.py lexicon-check`).
  - **Which model:** one of a provider that did not draft the record, and that codes none of the discussion's
    claims, such as the reviewer's.
  - **What it finds** goes to the adjudication (K12).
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
     target.
  2. **The check** (`tasks.py lexicon-check`), of the lexicon and the case record. Its verdict is "accept" or
     "revise", with the issues.
  3. **The adjudication** (`tasks.py lexicon-adjudicate`), on a "revise": it decides each issue, and writes the
     lexicon. The reviewer of K19 does it, as it annotates nothing.
  4. **`lexicon.py` writes `lexicon.json`.**
     - It refuses an atom that is not snake_case, an empty English, a member given twice, or a case-record atom
       missing.
     - It records where the lexicon came from, and which atoms are new.
- **The lexicon pass's model is measured first** on the calibration kit (13292): the passes' accuracy with the built
  lexicon, against their accuracy with the gold's (K34, wave 0).
- **Every pass codes with the frozen lexicon, the drafter included** (K20, K21).
- **A missing atom.** Until change 3 gives records a place to propose atoms (K18), a pass writes the atom it needs;
  the Go check reports it, and it counts toward the lexicon's gap. After change 3:
  - the pass proposes the atom with an English;
  - the reviewer aligns the proposals of all passes (one meaning, one atom), each alignment recorded;
  - aligned atoms enter the lexicon for later waves by a recorded change;
  - the checks accept an atom outside the lexicon only when it is proposed and glossed.
- **The lexicon's gap,** the share of atoms the passes use outside it, is reported per wave (K30).

## 4. What is annotated

**K13. Whole discussions, for play.**
- Replaying a discussion, and finding the moves players could not make, needs the whole discussion. Wave 1 takes one
  small discussion whole: 67251, with 63 relations.
- A discussion of up to about 150 claims may be taken whole in later waves.

**K14. Samples in development: target-complete and drawable.**
- **The draw.** A seeded script (`wave.py`) draws the sample before any claim is read. It stratifies by depth (1, 2,
  3 or more), polarity, moderators' flags (flagged or not) and links (with or without).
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

**K18. Before wave 1, one gated change (change 3) gives the records what the pilot needs:**
- D140 (d)'s case record, with R14 and D138 for each kind;
- D142's place for a proposed atom;
- a narrative-form field (D133), whose values are `story`, `anecdote`, `example` and `none`.

D139's guideline sentence and catalogue sentences wait for D139's own test, a change of their own (K36).

## 6. The passes

**K19. Roles.**
- **The drafter:** WAG's production annotator, pinned.
- **The other passes:** one per provider, from at least three providers other than the drafter's.
- **The reviewer** (the adjudicator): `wag-llm annotate --reviewer`, a model of a provider that annotated nothing in
  the run.
- **No person** has a task in the pilot (D143). Where D137 gives a field to a person, the reviewer takes it, and the
  record says so.

A model does not vote on what it drafted, and sessions of one provider are one voter (D137).

**Seven providers in all.**
- Four code the claims: the drafter and three others.
- The reviewer annotates nothing. It adjudicates the lexicon (K12) and the passes (K25).
- Two more build and check the lexicon, and code nothing. These can be chat services, by the Markdown route.

The second vote drew on five providers, two of them by chat.

**K20. The drafter's pass.** It writes the full record (format 2, `docs/annotation-records.md`):
- the scheme, instances, premises, bindings, role, polarity, target and question;
- the narrative-form field;
- candidate patterns, in `notes.candidate_pattern`.

**K21. The other passes: the same instrument, independently.**
- **The same instrument.** Each provider writes the full record with the drafter's instrument, by any route (K28).
  - The six fields D137 votes on are read from each record (`converge.py`, as `ballots.py` and `agreement.py` read
    them).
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
record that lacks one is returned to its writer.

**K23. What the passes are not shown:** the comments, moderators' flags and edits (K10). Showing them would change
the instrument, which a later proposal may test.

**K24. Runs.**
- Model runs with the owner's keys run on the owner's machine, and record their spending (D046).
- Each run's calls are recorded (`docs/llm.md`).

## 7. Convergence and calibration, by models only (D137, adapted by D143)

**K25. Consensus by Bayesian vote; the reviewer reads the whole records.** `converge.py` does it, on a run of all
passes:
- **The votes.** For each claim and each of the six fields, another provider's value equal to the drafter's (one
  shared normaliser, `docs/kialo-batch2/votes/fields.py`) is an accept, any other value a reject, a missing or
  unresolved value no vote.
  - The drafter's provider does not vote.
  - The sessions of one provider are one voter, joined by majority.
- **The posterior.** `consensus.py`'s Bayesian Dawid–Skene combiner (Simpson and Gurevych 2019) gives each field its
  posterior of being right. It learns the voters' rates only from claims the guidelines do not name.
- **Consensus:** a field whose posterior is at least 0.99, that every voting provider accepts, and on which at least
  three providers voted.
- **The reviewer.** It reads the whole records wherever the passes differ: the scheme, premises, bindings, the exact
  target and the instances (the identity contract, `annotation-records.md` §11). It decides each field, or writes the
  adjudicated record.
  - So the premises, bindings and public reasons are checked by a model other than the drafter, against the other
    providers' full records (version 1's review, E1).
  - A claim it settled takes its record. Each of the six fields is then "adjudicated", or "consensus" where the
    record keeps the value every provider gave.
- **The converged record** is the drafter's where nothing differs, and the reviewer's where it settled the claim. A
  target that names an instance of a record from another pass is renumbered to the converged target's instance of the
  same conclusion. If there is none, it is marked unresolved.
- **Targets are compared on their claim and part.** The six-field vote never verified the exact instance (the
  external E5); the reviewer's whole-record reading does.

**K26. The posterior is not taken at its word: consensus is calibrated before it is trusted.**
- **The evidence** (the external E5, rechecked; the workspace's
  `verify/calibration-v2-2026-12-05/VOTE-CALIBRATION-v2.md`). On the second vote's blind passes, with coverage held
  fixed and the project's normaliser:
  - **On the 11 claims five providers coded,** a plurality of three or five gains 1 to 8 points over one voter on
    each field (scheme 0.80 → 0.83).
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
      model that neither drafted nor voted. Its prompt is to build.
- **Bounds and the stop rule** (version 1's review, E3).
  - **The bound.** Each field's bound is registered before wave 1, from the calibration kit's run through the whole
    loop (K34, wave 0).
  - **Every wave reruns the calibration kit** with its own instrument and providers. A field whose consensus
    error there passes its bound goes to the reviewer wholesale, in that wave and the next.
  - **The stop rule.** A consensus field found wrong in the calibration, beyond the bound, stops consensus on that
    field until the cut-offs are recalibrated (D137's stop rule, with the calibration in the audit's place).
- **What the records then are.** Each is a consensus of models, and labelled so (K41). None is called verified by a
  person (D045). A human reference or a person's audit comes later, if the owner decides it is needed (D143).
- **The limit, stated.** A fault every model shares, and that neither the references nor the tools show, stays unseen.

**K27. What cannot be resolved stays unresolved,** with its reason, and is not guessed (D102):
- a field the reviewer could not settle;
- a review that asked for a person;
- a review that failed.

## 8. The three routes: API, package, Markdown

**K28. Every step can run by any of three routes,** with the same input and the same checks:

| Step | API | Package (an agent that reads and writes files) | Markdown (a chat service) |
|---|---|---|---|
| The lexicon: pass, check, adjudication (K12) | `wag-llm ask` on `tasks.py`'s prompts | `kits.py` on the same prompts; `import_replies.py` | the same |
| The passes (K20, K21) | `wag-llm annotate` | `kits.py` on `wag-llm prompts`; `import_replies.py`; replayed through `wag-llm annotate` by `relay.py` | the same |
| The review (K25) | `wag-llm annotate --reviewer` | `wag-llm prompts --review RUN`; `kits.py`; `import_replies.py`; replayed as the run's reviewer by `relay.py` (`annotate --no-review` first) | the same |
| Convergence and calibration (K25, K26) | `converge.py` on the run | the same | the same |

- **Bound to their prompts** (external E1, E2). Every kit, reply and run pins its system prompt and each item's
  prompt by sha256 (K42).
- **Each pass's record names its route,** with its provider, model and session.

**K29. Speed comes from the routes in parallel, and from method, not from more voters.**
- **More providers add little, though not nothing.**
  - On the same claims, three or five providers add 1 to 8 points over one, and five beat three by 1 to 4 points
    where all five coded (K26).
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
  moves players could not make (K43).
- **Narrative forms** (D133).
- **The lexicon's gap** (K12).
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
| The full NASCQ | Replays of the whole policy discussions; the moves players could not make | Every scheme family above a registered share of the census has a game profile, or a registered reason why not. In each whole policy discussion, the share of moves played as intended (not as Other, not refused) meets the registered bar |
| Gameplay | The whole discussions (K13) | Each whole policy discussion's replay accounts for every claim (K43), and its moves played as intended meet the bar above. Value and fact discussions play once the persuasion protocol (D087) gives them a profile |
| Scheme and question classifiers | Converged labels, with their statuses and agreement | Trained on development items only; evaluated once on the held-out samples, by whole discussion, per class; better than the registered baselines (K30) |
| Reasoning data for models | Converged records with complete public reasons (K22) | A registered number of development records whose fields are all "consensus" or "adjudicated" (K41), the held-out kept apart for evaluation |
| Meta-argumentation | The meta layer of every discussion (K10) | Its own scheme, proposed after the pilot (plan, stage 4) |
| Story schemes | The narrative-form field (K18, D133) | After the pilot, the count ranks the story family among the others (D133) |

## 11. Waves

**K34. The order.** The owner moves the annotation waves ahead of stage 2's end. Stage 2's open items concern the
game, and the replays use the game as it stands (the owner, 5 December: "pushing for an updated and finalized
revision of the annotation package"; the workspace's `verify/owner-2026-12-05/OWNER.md` §10).
- **Wave 0, before any pass, in this order:**
  1. **Intake** fixed and run again (K5–K10), with every discussion accepted (K7).
  2. **The tools,** tested:
     - the three routes, bound to their prompts (K28, K42);
     - the sampler (K14);
     - the lexicon tasks (K12);
     - `converge.py` (K25);
     - the replay's accounting (K43).
  3. **The calibration kit (13292) through the whole loop,** by the routes to be used:
     - the lexicon pass measured against the gold's lexicon;
     - the passes, the review and convergence scored against gold v1;
     - each field's bound then registered (K26).
  4. **This protocol** reviewed by the external reviewer until the reviews converge, then registered.
  5. **Change 3** (K18).
  6. **For wave 1's discussions:** each case record checked by a model (K11), each lexicon built, checked, adjudicated
     and frozen (K12).
- **Wave 1:** 200 items. Each discussion's assignments are in its `sample.json`.
  - 67251 whole: 63 claims and the thesis (64 items).
  - Target-complete samples (K14), seed 20261205, every stratum with a slot:
    - 31115: 40 scored claims and 18 context items, with the thesis (59);
    - 14258: 40 scored claims and 36 context items, with the thesis (77).
- **Wave 2:** samples of 24252, 1715, 58092 and 50879, with the value discussion of K36.
- **The held-out harvest:** 20 discussions, by K1 and K3, sealed on arrival (K4). The test is registered (K31) after
  the last development wave.

**K35. The budget.**
- The owner sets each run's limits (D046).
- **What drives the cost.** Each call carries the system prompt (the guidelines and the catalogue: about 272,000
  characters). Anthropic's prompt cache, and the other providers' own, cut its cost after the first call (`docs/llm.md`).
- **The scale.** At the production annotator's rate in D121 (about $13 for two runs on 50 claims), one pass over
  wave 1's 200 items costs about $26. Four passes and a review cost roughly $120 to $150 for wave 1, with the
  calibration kit's rerun on top.
- **What each wave reports:** dollars, tokens and the cost per converged field (K30).
- The package and Markdown routes cost the owner's time instead of money.

**K36. A value discussion, and D139's test.** Neither the instrument for value theses nor D139's test has a value
discussion. The owner chooses one by K1, as development material, before wave 2. D139's guideline and catalogue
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

**K38. The public repository** holds no claim text, no comment, no alias key and no participant data. Kialo's
content keeps its own terms (D044, D080). Research use follows D079.

**K39. Datasets made from the pilot** carry:
- aliases only;
- their provenance (K5);
- every field's status (K41);
- the calibrated error rates (K26).

Before a release beyond review, or a transfer for training, the permitted use of texts, quotes, profiles and training
examples is settled (D079).

## 13. Not decided here

**K40.**
- **The persuasion protocol** that plays value and fact theses (D087).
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

**K41. Every label says how it was made.** Each converged field carries one status (`converge.py`'s `status.json`):
- **consensus of models:** with its posterior and each provider's vote;
- **adjudicated by a model:** the reviewer's;
- **unresolved:** with its reason (K27);
- **not voted:** the thesis's relation, or a relation the drafter left unresolved;
- **verified by a person:** none in the pilot (D045, D143).

A formal check (`validate.py`, the Go check, the replay) is not a check against the source, and is reported apart.

**K42. Inputs and replies are bound by digest** (the external E1, E2).
- **Kits.** A kit is built into a new, empty folder. Its manifest pins every file, the system prompt and each item's
  prompt by sha256.
- **Replies.** An importer takes only what can be the model's reply:
  - one JSON object of the task's shape;
  - no member given twice;
  - not a block of the outgoing kit;
  - from an export, the assistant's turns only.

  A claim answered twice differently is ambiguous, and refused. Replies are kept raw, with their digests, and marked
  "imported" until `wag-llm` has validated them.
- **The relay** serves a reply only for the system prompt and the claim prompt it answered.

**K43. A replay accounts for every claim** (the external E8).
- **What it requires:**
  - the thesis's record and the discussion's case;
  - the title from the discussion.
- **Missing records.** Every assigned claim without a record is listed as missing, and the replay fails unless that
  is allowed.
- **The report** pins the annotations', items' and case's digests. A gate checks that the committed batch-2 report
  was made from the committed gold.
- **Per move,** it reports the intended target and formula, what was played, and whether it played as intended.

## 14. What version 2 answers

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
