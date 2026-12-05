# The Kialo protocol: taking in, sampling, annotating and verifying many discussions

**Status.** Version 1, 5 December 2026: a draft for its independent review.
- **Asked for by D141 (2)**, decided by the owner on 5 December 2026: "Go with your recommendations for D141."
- **What it builds on:**
  - D140 (d), decided the same day: theses of policy, value and fact enter the gold;
  - D079: aliases for participants, the key held privately;
  - D129: at least 20 held-out discussions;
  - D137: verification by vote.
- **After the review,** it is registered (process.md §5) before wave 1.
- **Amended the same day** for two of the owner's decisions:
  - D142, amended ("Go with your recommendations for D142 and the human reference"): the lexicon comes from a pass
    that codes nothing (K11, K12, K25);
  - D143: no person in the pilot ("I don't want human involvement. I think the project needs to be verified through
    multiple models before human references or annotation are needed."). Consensus is calibrated by models, tools
    and references people have already made (K11, K12, K19, K26, K29).
- **Version 2 is to come.** It answers the protocol's review (the workspace's
  `verify/kialo-protocol-2026-12-05/REVIEW.md`) and the external findings (`verify/chatgpt-findings-2026-12-05/`).

**How it cites.** Rules carry ids K1 to K40, cited by id. The private records it names are in the workspace:
- the intake review and its calibration: `verify/kialo-intake-2026-12-04/`;
- the selection rule: `verify/kialo-request-2026-12-04/REQUEST.md`.

## 0. What it is for

This is stage 3's bounded pilot (plan, stages table): "independent first passes, a lexicon not drawn from the gold,
the moves players could not make recorded, development and held-out discussions kept apart, the size planned from
the gain to detect".

**One annotation pass serves every keystone** the owner named on 5 December: argument mining, converged schemes and
critical questions, the full NASCQ, gameplay, classifiers, reasoning data for models, meta-argumentation and story
schemes. §10 says what each takes from the pilot, and when it is done.

**What the protocol does not change:** a scheme, the guidelines, the catalogue or the game. Those go through
proposals (process.md §5) and the prompt's gate, one change at a time (plan §5; D121).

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
  consequences concludes it ("Therefore Q is good (bad)", Macagno and Walton 2018, *Revue internationale de
  philosophie* 286, p. 401). Formula: `should_be_performed(A)`, for the action the thesis states.
- **Value:** an evaluation of a thing, an event or a state that is not an action: `good(X)`, `bad(X)`, or another
  evaluative predicate in the lexicon.
- **Fact:** a proposition, descriptive or predictive: P.

A thesis put as a question is restated as the claim its pros support ("Should humans try to …" becomes "Humans should
try to …"). The case record keeps both.

The twelve discussions WAG holds:
- **policy:** 13292, 5637, 14258, 1715, 24252, 31115, 67251, and 58092 (a verdict on a past act);
- **fact:** 2629, 13564, 27150, 50879;
- **value:** none yet.

**K3. Designation, before any claim is read.**
- 13292 is development material, never test data (D129).
- The seven discussions of 4 December are development material (D141).
- **The held-out set:** 20 discussions (D129), drawn afresh by K1 and stratified by kind: at least 8 policy, 6 value
  and 6 fact.
  - The policy discussions also carry the game's measures, from their replays (K13, K30).
  - All 20 carry the annotation's measures.

**K4. The seal.** A held-out harvest arrives as a zip of its own. The developer records its sha256, and the
discussions' ids, titles, theses and order of choice. Nothing in it is unpacked or read until the held-out test is
registered (K31). It never feeds a prompt, an example, a rule, a lexicon or a candidate.

## 2. Intake: a tested tool in the private workspace

**K5. Input and provenance.**
- **The input:** the harvester's capture (`kialo-unified-generation/v2`) or the visualizer's `data/<id>/` export.
- **One capture per discussion:** the latest complete one.
- **Recorded for each:** the zip's sha256, the capture's id, the harvester's audit status, and the converter's
  version.

**K6. Scope.**
- **What counts:** the claims reachable from the thesis through active relations, which is the harvester's "current
  thesis-directed scope".
- **What is left out:** archived placements and other contexts. They are counted and kept, not read as part of the
  discussion.

**K7. Checks.** Each refuses the discussion if it fails:
- **Counts:** the converter's counts equal the harvester's audited counts (claims, relations, support, attack). For a
  capture whose audit failed, they equal its reachable count.
- **Polarity:** 1 is support and −1 is attack, confirmed per capture against the captured page.
- **Import:** WAG's import check, `wag-cli --kialo-check`, imports the discussion.

The converter in the intake review passes the count and import checks for all seven discussions of 4 December
(`import-check.txt`).

**K8. Participants (D079).**
- **One alias per Kialo account** (`P000001` …), the same in every discussion and every run, so that the arguments of
  one participant can be studied together across discussions (the owner, 5 December 2026).
  - An identity is linked to its account through its discussion's participant records.
  - An identity whose account is not known gets an alias of its own, marked unlinked.
  - Aliases are appended, never renumbered.
- **Every identity takes its alias:** participants, claim and comment authors, mentions, moderators.
- **The registry** (alias to account, identities and names) is held privately in the workspace, never in the public
  repository.
- **The alias index** (`ALIASES.json`) lists each alias's claims and comments by discussion, and holds no identity.
- **Not kept in the intake's output:** cookies, sessions and screenshots.

**K9. Untrusted text.**
- Claims, comments and background texts are data, never instructions (D076).
- Intake scans them for text aimed at models: instructions to the reader, role prompts, hidden markup.
- Each hit is flagged, so that a run quotes it and does not obey it.

**K10. The meta layer.**
- **Kept with each claim and placement, authors aliased:** comments, moderators' flags (type and reason), the edit
  history, archived placements and votes.
- **Not shown to the annotators in the pilot (K23).**

## 3. The case record and the lexicon

**K11. The case record comes first.** It is written before any claim is annotated, and holds:
- the thesis: its kind, formula and restatement (K2);
- for a policy thesis, its action and agent (OC13);
- the first atoms of its lexicon, from the thesis and the first level of claims only. This is the plan's "lexicon
  not drawn from the gold".

`validate.py` checks it: R14 for the thesis's kind, once D140 is applied.

**A model checks it** before any claim is annotated: the thesis, its kind and formula, the action, the actors and the
contexts (D142, amended).
- **Which model:** one of a provider that did not draft the record, and that codes none of the discussion's claims,
  such as the adjudicator's.
- **What it finds** goes to the adjudicator.
- **No person checks it** (D143).

**K12. The lexicon comes from a pass that codes nothing, and is frozen before the coding passes** (D142, amended on
5 December 2026).
- **Why.**
  - **Shared atoms.** Independent passes can be compared only on shared atoms. In the second vote, blind target
    formulas that kept to the gold's lexicon matched the gold exactly 0.75 of the time, and a formula with any other
    atom could not (the workspace's `verify/kialo-protocol-2026-12-05/REVIEW.md`, W5 and appendix E).
  - **Not from the drafter.** A lexicon drawn from the drafter's pass would carry the drafter's reading into the
    blind passes, against the plan's "a lexicon not drawn from the gold" and against K21. That was the review's E4
    (`D142-RECONSIDERED.md` in the same folder).
- **How it is built.**
  - **The lexicon pass.** Before any coding pass, a session that codes nothing reads the thesis, the case record and
    every claim the passes will see. It writes the discussion's atoms, each with an English gloss. It codes no
    scheme, fit, role, polarity, question or target.
  - **Its model is measured first.** Which model builds it is tested on the calibration kit (13292): the passes'
    accuracy with the built lexicon, against their accuracy with the gold's.
  - **A model checks it,** with the case record (K11), before it is frozen. The model is of a provider that did not
    build the lexicon, and it codes none of the discussion's claims. No person checks it (D143).
  - **Its gaps are measured.** The rate of atoms the passes then propose is reported as the lexicon's gap.
- **Every pass codes with it, the drafter included** (K20, K21).
- **A missing atom** is proposed, with a gloss, in the record of the pass that needs it.
  - After all passes, the adjudicator aligns the proposed atoms: one meaning, one atom. Each alignment is recorded.
  - Aligned atoms enter the lexicon for later waves, by a recorded change.
- **The lexicon is enforced.**
  - The pass checker refuses an atom that is neither in the frozen lexicon nor proposed with a gloss.
  - `validate.py` and the Go check accept an atom outside the lexicon only when it is marked as proposed and
    glossed.

## 4. What is annotated

**K13. Whole discussions, for play.**
- Replaying a discussion, and finding the moves players could not make, needs the whole discussion. Wave 1 takes one
  small discussion whole: 67251, with 63 relations.
- A discussion of up to about 150 claims may be taken whole in later waves.

**K14. Samples, for the census and the classifiers.**
- In a development discussion, a seeded script draws the sample before any claim is read. It stratifies by depth (1,
  2, 3 or more), polarity, moderators' flags (flagged or not) and links (with or without).
- Each sampled claim comes with its chain of parents to the thesis.
- 40 claims per discussion in waves 1 and 2.

**K15. Samples, held out.** A fixed number per discussion, drawn by the same script with a registered seed when the
test is registered (K31).

## 5. The instrument

**K16. One frozen instrument per wave.** The prompt, the guidelines, the catalogue, `walton.yml`, the lexicon rules,
and each model with its settings are pinned by sha256 in the wave's manifest.

**K17. One change at a time between waves,** through a proposal and the prompt's gate (plan §5; D121).

**K18. Before wave 1, one gated change (change 3) gives the records what the pilot needs:**
- D140 (d)'s case record, with R14 and D138 for each kind;
- the new-atom rule (D142);
- a narrative-form field (D133), whose values are `story`, `anecdote`, `example` and `none`.

D139's guideline sentence and catalogue sentences wait for D139's own test, a change of their own (K36).

## 6. The passes

**K19. Roles.**
- **The drafter:** WAG's production annotator, pinned.
- **The blind passes:** one per provider, from at least three providers other than the drafter's.
- **The adjudicator:** a model from a provider that drafted nothing in the item and passed on none of it.
- **No person** has a task in the pilot (D143). Where D137 gives a field to a person, the adjudicator takes it, and
  the record says so.

A model does not pass on what it drafted, and sessions of one provider are joined as one voter (D137).

**K20. The drafter's pass.** It writes the full record (format 2, `docs/annotation-records.md`):
- the scheme, instances, premises, bindings, role, polarity, target and question;
- the narrative-form field;
- candidate patterns, in `notes.candidate_pattern`.

**K21. The blind passes.**
- **What each pass sees:** the claim, its chain of parents, the thesis, the case record and the frozen lexicon.
  Nothing of the drafter's record or of another pass.
- **What it codes:** the six fields D137 votes on (scheme, fit, role, polarity, cq, target), plus the narrative
  form.
- **No second pass.** In the second vote, voters shown the gold accepted it, where their own blind value had
  differed, in 90 to 100% of those fields. The blind first passes carried the independent signal
  (`docs/kialo-batch2/votes/README.md`, version 3).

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

## 7. Consensus and verification (D137 adapted)

**K25. Consensus by Bayesian vote, on the blind codings.**
- Each blind coding that equals the drafter's value counts as an accept, and any other value as a reject.
- `consensus.py` (D137, version 3: Simpson and Gurevych's Bayesian Dawid–Skene, providers joined) gives each field
  its posterior of being right.
- **A field is decided by consensus** when all of these hold:
  - its posterior is at least 0.99;
  - every blind coding agrees;
  - the providers number at least three.
- **Every other field goes to the adjudicator:** a reject, a field the providers' blind codings contest, and an
  abstention.
- The adjudicator reads the claim, its context, the drafter's record and every blind coding with its reasons. It
  chooses or writes the value, with its reason.
- **Targets are compared after the atoms are aligned** (K12): a target formula counts as equal when its aligned form
  is. Raw and aligned agreement are both kept and reported (D142, amended).

**K26. The posterior is not taken at its word.**
- **The evidence.** In the second vote's blind passes, three to five providers' majorities matched gold v1 as
  follows (`VOTE-CALIBRATION.md`):
  - scheme: 0.67 to 0.68;
  - role: 0.76 to 0.80;
  - cq: 0.81 to 0.84;
  - target (claim and part): 0.78 to 0.85.

  Where five agreed by a strict majority on a scheme, they were wrong about one time in five. The models' errors are
  shared, and the model assumes they are not.
  - **These figures are to be replaced.** They mix panels of five and four providers, and score targets without
    the project's own normaliser: the external findings' E5, checked in the workspace's
    `verify/chatgpt-findings-2026-12-05/VERIFY.md`.
  - **The conclusion stands.** With coverage held fixed, a plurality of three or five gains 1 to 7 points over one
    voter, and most of the error remains.
- **So consensus is calibrated before it is trusted, by models and tools, with no person** (D143).
  - **Against references people have already made,** with no new human work:
    - gold v1 on 13292 (D086, D137): each model's error and the consensus's, field by field, by every route, with the
      shared normaliser, on the 28 claims the guidelines do not name;
    - EthiX's human labels, for scheme recognition (the workspace's `verify/ethix-2026-11-27/`);
    - QT-Schemes, once its licence is confirmed.
  - **By other methods, not only more voters.**
    - More voters of one kind add little (above). Debate among models does no better than sampling one model several
      times, at an equal number of responses (Huang et al. 2024, PDF p. 2).
    - What helps is feedback from outside the model: other models, external tools and sources of knowledge (the same
      page).
    - So each wave also gets:
      - a scheme check by the ASK's discriminating questions (Visser et al. 2021), put by a model that neither drafted
        nor voted on the item;
      - the engine's checks: `validate.py`, the Go check and the replay;
      - the whole-record check, by a model other than the drafter (D141 (2)).
  - **Bounds before use.**
    - Each field's calibrated error must pass its bound, registered before wave 1 (K31).
    - A field that fails goes to the adjudicator wholesale, or stays unresolved (K27).
- **What the records are.**
  - Each is a consensus of models, and is labelled so.
  - None is called verified by a person (D045).
  - A human reference or a person's audit comes later, if the owner decides it is needed (D143).

**K27. What cannot be resolved stays unresolved,** with its reason, and is not guessed (D102).

## 8. The three routes: API, package, Markdown

**K28. Every pass and every vote can run by any of three routes.**
- **The same input** in all three: the same ballots, the same instrument and the same case record, pinned by sha256.
- **The same reply form**, the same checker (`check_votes.py`) and the same combiner (`consensus.py`).
- **Each voter's record names its route** (`via`), with its provider, model and session.

| Route | For | Tools now, and what is to build |
|---|---|---|
| **API** | volume: the drafter, and blind passes from Anthropic, OpenAI, Google and DeepSeek | `wag-llm annotate` already runs models from these four providers over a dataset (`cmd/wag-llm`). To build: a run mode for blind passes on a ballot |
| **Package** (zip) | an agent that reads files (a coding agent with tools), or the owner's own scripts | The vote's `package.py`, `show.py --blind` and `check_votes.py`, used in the second vote (`via: zip`). To build: generalised from batch 2 to any discussion, with the case record and frozen lexicon |
| **Markdown** | chat services without an API or tools (the second vote's Meta and Alibaba sessions) | The vote's `markdown.py` (parts sized for a chat window, the guidelines verbatim, every claim with its context) and `votes_from_md.py` (partial replies accepted). To build: the same generalisation |

**K29. Speed comes from running the routes in parallel, not from more voters.**
- Three providers are enough to find the contested fields. Past three, only the target gains (`VOTE-CALIBRATION.md`).
- The time that converges a dataset goes to:
  - the adjudicator's contested fields;
  - the calibration (K26);
  - instrument fixes where errors cluster (K17).

## 9. Measures and the held-out test

**K30. Each wave reports**, with intervals clustered by discussion:
- **agreement** per field, before and after adjudication;
- **the census by thesis kind:** schemes, critical questions, roles;
- **candidates**, with their sightings (process.md §8);
- **from the whole discussions' replays:** the moves players could not make;
- **narrative forms** (D133);
- **the meta layer's counts;**
- **the audit's error rates** (K26).

**K31. The held-out test.**
- **Registered before any held-out claim is read,** as EthiX's was. The registration states:
  - what is run and what is read;
  - each field's error bound;
  - each outcome's consequence.
- **Run once.** Its scripts are tested on stand-in data before the run.
- **What it reads:** the held-out samples (K15), with the frozen instrument of the last development wave.

**K32. D129's engine-assisted pass.** If it is tried, D129 judges it:
- first a headroom gate on 60 to 100 development items, each coded independently by two people;
- then the held-out discussions.

## 10. The keystones: what each takes from the pilot, and when it is done

**K33.** The numbers each row names are registered with the held-out test (K31), not chosen after it.

| Keystone | What the pilot gives it | Done when |
|---|---|---|
| Argument mining | Every discussion's claims, relations and votes (intake); verified targets and roles on the samples | The held-out test reports target and role agreement with their intervals, and the audit's error rates are within their bounds |
| Schemes and critical questions, converged | The census by thesis kind; candidates and their sightings; the share coded `other` | On the held-out discussions: no candidate reaches intake (process.md §8) that development had not; the `other` share stays within the last development wave's interval; agreement on scheme and question meets its bound. Finalised when every scheme the census uses has a catalogue entry a person has verified (D045) |
| The full NASCQ | Replays of the whole policy discussions; the moves players could not make | Every scheme family above a registered share of the census has a game profile or a registered reason why not; every move players could not make is playable or registered |
| Gameplay | The whole discussions (K13) | Every whole policy discussion replays without asking a model again (stage 2's criterion). Value and fact discussions play once the persuasion protocol (D087) gives them a profile |
| Scheme and question classifiers | Verified labels, with agreement | Trained on development items only, evaluated once on the held-out samples, and better than registered baselines, as the EthiX measurement was read |
| Reasoning data for models | Verified records with complete public reasons (K22) | A registered number of verified development records, the held-out kept apart for evaluation |
| Meta-argumentation | The meta layer of every discussion (K10) | Its own scheme, proposed after the pilot (plan, stage 4) |
| Story schemes | The narrative-form field (K18, D133) | After the pilot, the count ranks the story family among the others (D133) |

## 11. Waves

**K34. The order.**
- **Wave 0, before any pass:**
  - this protocol reviewed and registered;
  - change 3 (K18);
  - the intake tool built and tested (K5–K10);
  - the three routes generalised (K28);
  - case records and frozen lexicons for wave 1's discussions (K11, K12).
- **Wave 1:** 67251 whole, and 40 claims each of 31115 and 14258. With 13292's 50 gold items, that is about 190
  development items, more than D129's headroom gate needs.
- **Wave 2:** 40 claims each of 24252, 1715, 58092 and 50879.
- **The held-out harvest:** 20 discussions, by K1 and K3, sealed on arrival (K4). The test is registered (K31) after
  the last development wave.

**K35. The budget.**
- The owner sets each run's limits (D046).
- At the production annotator's rate in D121 (about $13 for two runs on 50 claims), one pass over a wave of about 150
  claims costs about $20. A wave's four API passes cost about $80 before adjudication.
- The package and Markdown routes cost the owner's time instead of money.

**K36. D139's test** needs a discussion whose thesis is of value about a thing. None of the twelve has one, so the
owner chooses one by K1, as development material. Its guideline and catalogue sentences are a change of their own,
after the test (K17).

## 12. Data

**K37. The alias registry.**
- **It is kept apart from the intake's output,** in a private file that only the owner and the developer read.
- **It is used only:**
  - to keep each account's alias the same across discussions and captures;
  - to honour a request to remove someone's contributions.
- **Profile analysis works on aliases only,** from the alias index and each discussion's meta layer: an alias's
  claims, their schemes and roles, its comments. It never uses the registry.
- **The registry is never:**
  - joined to the annotations;
  - used to identify or contact anyone;
  - put in a dataset, a model's training data, a report or the public repository.

**K38. The public repository** holds no claim text, no comment, no alias key and no participant data. Kialo's
content keeps its own terms (D044, D080). Research use follows D079.

**K39. Datasets made from the pilot** carry aliases only, with their provenance (K5) and their audited error rates
(K26).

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
  - the baselines.
