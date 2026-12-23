# The three annotation routes (docs/kialo-protocol.md, K28, K42)

A model can do every step of the pilot by any of three routes. All three give it the same text and read its replies
the same way.

**API.** `wag-llm annotate --models PROFILES --dataset D --independent-first-pass --answer-once --out RUN` calls the
model for each claim (`docs/llm.md`). `wag-llm ask` runs a task file (the lexicon's tasks, the alignment, the scheme
check).

**Package**, for an agent that reads and writes files.
- Make the prompts: `wag-llm prompts --dataset D --out prompts.json` (or a task file).
- Build the kits: `python3 -I kits.py prompts.json OUT`. This makes `OUT/package/` and `OUT/package.zip`: `SYSTEM.md`,
  one file per claim, and a `replies/` folder to fill.
- **A kit is built into a new, empty folder**, through a staging folder, and `OUT` must not hold anything. So no file
  of an earlier kit (an item, a reply) is ever shipped with it.
- **Each manifest pins every file, the system prompt and every claim's prompt** by sha256.

**Markdown**, for a chat service. The same `kits.py` writes `OUT/markdown/`:
- the system prompt in parts sized for a chat window;
- then the claims in parts, each claim's prompt unchanged.

Its README asks for the files to be pasted in order, each as its own message, and not attached: the import takes a
reply from the chat's export only for a claim whose prompt the export's user turns hold, and an attached file may not
be kept there.

## Back from the package or the chat

1. **Read the replies into one file:**

   ```
   python3 -I import_replies.py prompts.json replies.json --name N --model M --provider P --route package|markdown [--pass PASS] [--kit KIT | --no-kit] SOURCES...
   ```

   **A source** is one of, and each reply records which as its `source`:
   - a package's `replies/` folder (`kit-file`);
   - a chat service's export (JSON), of which only the assistant's turns are read (`export`). An object quoted
     inside a user's turn is not taken. A reply is taken only for a claim whose prompt the export's user turns hold,
     line ends and trailing spaces aside: they show that the chat was asked it. Any other is refused, and listed in
     `answered_other_prompts`;
   - a saved page of the chat (`saved-page`). A page cannot show who wrote a block, so its replies say so, and
     `converge.py` reports, for each provider, how many replies came from each source.

   **A reply is bound to the kit it answered** (the review of revision 2: A E1, C E1, D E9):
   - a kit's `replies/` folder names its own kit; any other source takes `--kit KIT`, the folder `kits.py` built;
   - the kit must be as `kits.py` issued it: a file its `MANIFEST.json` pins that changed, or is missing, refuses the
     import. The `replies/` folder, which the annotator fills, is not checked;
   - the kit's system prompt and each claim's prompt must be `prompts.json`'s. Otherwise the reply answered other
     prompts: it is refused, and listed in `answered_other_prompts`;
   - the kit's dataset and task must be `prompts.json`'s, each kit's when one import reads several (the independent
     review of 6 December, E2). The task is as `kits.py` names it: a first pass, a reviewer's own reading and a review
     are the `annotation` task (a review is told from a first pass by its system prompt), and a task file's is the one
     it names (`lexicon`, `lexicon-check`, `lexicon-adjudicate`, `atoms-align`, `scheme-check`). A kit of another
     dataset or task refuses the import, which says what the kit says and what `prompts.json` says;
   - a reply with no kit is refused, unless `--no-kit`, which the replies file records as `"kit": null`;
   - each reply records who bound it to its kit (`bound_by`): `kit` for a kit's own `replies/` folder, `operator` for
     any other source.

   **A reply is taken only when:**
   - it is one JSON object with a `kialo_claim_id` and an `instances` list (or the task's reply key);
   - no member is given twice (Go refuses those, and Python's reader would hide them);
   - it is not a block of the outgoing kit (a claim's item, the worked example).

   **A claim answered twice:** the same way, keeps one reply; differently, is refused as ambiguous.

   **Each reply is kept as its raw text,** with its sha256, its claim's prompt's sha256 and its source. It is
   "imported", not yet validated. The tools that read a stored reply later (`lexicon.py`, `tasks.py`, `align.py`)
   read it as the importer does: the object of its ```json blocks, else the whole text. A reply whose blocks hold two
   different objects answered twice, and is refused on every route.
2. **Replay them:** run `wag-llm annotate` with the profile below. `relay.py` serves each stored reply as the model's
   answer:

   ```
   [{"name": "N", "provider": "command", "model": "M", "command": ["python3", "-I", "relay.py", "replies.json", "MORE.json"]}]
   ```

   - **It serves each request from the replies file of its system prompt,** so one profile serves a reviewer's own
     reading (the annotators' system prompt) and its review (the reviewer's).
   - **A reviewer's relay** takes `--reviewer R` before its files (`relay.py --reviewer R OWN.json REVIEW.json`). It
     then refuses every request unless every replies file holds R's replies, as `import_replies.py --name R`
     recorded them, so that no other annotator's replies are served as the reviewer's own reading.
   - **It refuses:**
     - a request whose system prompt or claim prompt differs from the ones the reply answered;
     - a stored reply whose text no longer has its sha256;
     - two files that answer a claim differently;
     - a replies file imported before revision 3 (no `kit` member).
   - **Then `wag-llm` checks that the reply is the claim's:** its parser refuses an annotation of another claim.

   So the replies of every route go through the same parser and checks, and end in the same run folder.

## Converging a discussion with models only (K11 to K27, K44; D142, amended; D143, D144, D145, D148)

No person has a task in the pilot (D143). Each step runs by any route. The steps go in K34's order: the case record
and the lexicon; the passes; the reviewer's own reading and its review; the alignment; convergence.

1. **The case record and the lexicon** (K11, K12). Three tasks, each by a model of a different provider, none of
   which codes the discussion's claims. The folder `D` holds the case record and a lexicon of the case record's atoms
   only, the seed: `tasks.py lexicon` refuses one that holds more, and prompts made from another folder. The case
   record's atoms are its actors, its actions with their actors and aliases, the thesis's action, and for a thesis of
   value or fact the atoms of its formula, which Go needs in the lexicon. The three tasks take as resources only the
   seed folder's `walton.yml`, `lexicon.json` and `case.json`, beside the game's files `wag-llm prompts` adds: a
   folder or prompts that carry another, such as a reference lexicon, are refused.

   ```
   wag-llm prompts --dataset D --out prompts.json
   python3 -I tasks.py lexicon D prompts.json --out lexicon-task.json
   (run lexicon-task.json by any route: LEXICON_REPLIES.json)
   python3 -I tasks.py lexicon-check D prompts.json --lexicon LEXICON_REPLIES.json --out check-task.json
   (run check-task.json by another provider: CHECK.json)
   ```

   - **On "accept":**
     `python3 -I lexicon.py LEXICON_REPLIES.json D --task lexicon-task.json --checked-by CHECK.json --out D/lexicon.json`
   - **On "revise":**
     `python3 -I tasks.py lexicon-adjudicate D prompts.json --lexicon LEXICON_REPLIES.json --check CHECK.json --out adjudicate-task.json`,
     run by the reviewer (ADJUDICATION.json), then
     `python3 -I lexicon.py ADJUDICATION.json D --task adjudicate-task.json --checked-by CHECK.json --built-by LEXICON_REPLIES.json --out D/lexicon.json`.
     The adjudication decides every issue the check listed, "take" or "keep", naming its atom or its field of the
     case record; an issue it decides nothing of refuses the lexicon. It may give the whole case record corrected:
     `lexicon.py` checks it (its thesis's claim and kind unchanged, its actors and actions atoms of the new lexicon)
     and runs `validate.py`'s case checks (R14, R15) on it and the lexicon before anything is written, then writes
     `case.json` beside the lexicon.
   - **"Accept" means no issue:** a check that says "accept" and lists issues is refused, as its prompt says.
   - **Distinct, declared providers.** The builder, the checker and the adjudicator are each of a declared provider:
     their replies file's `annotator.provider`, which `import_replies.py --provider` or the `wag-llm ask` profile
     gives (`command` and `mock` are none). No two of them may be of one provider. A missing or repeated provider is
     refused, unless `lexicon.py … --diagnostic`: the lexicon is then frozen, and its provenance says why it is a
     diagnostic one. The builder of an adjudicated lexicon is the replies file the adjudication's task read, or
     `--built-by`.
   - **Every step is bound by digest** to one discussion (K42). Each task records the sha256 of the folder's case
     record, items and lexicon, and of the prompts it was made from. `lexicon.py` takes only a reply to the task's own
     prompt, whose text still has its digest, on a folder whose files are still the task's, and only after the check:
     the pass's reply after an "accept", the adjudication's after a "revise".
   - **Each reply answered its task's system prompt,** by digest, at every join: the reply TASK.json's, the check the
     check task's, and `--built-by` the lexicon task's, both made again from the annotators' system prompt the task
     carries; `tasks.py` compares them too when it reads the lexicon and the check. The lexicon task's own prompt
     carries no guideline text, so after an instrument change the chain is made again.
   - **It refuses** an atom that is not snake_case (`\Z`), an empty English, an English with text aimed at a model
     (K9), a member given twice, or a case-record atom missing. A reply in a code fence, as the API route stores one,
     is read; a reply that holds two different JSON objects is refused.
   - **It writes the case record, the lexicon and their provenance together,** or none of them: a write that fails
     puts back the files it replaced, so the folder keeps what it had, the seed with `--out D/lexicon.json`.
   - **Then the lexicon is frozen,** and the prompts made again: `wag-llm prompts` reads `lexicon.json` and
     `case.json`.
2. **The passes.** The drafter and at least three other providers annotate every claim independently, in one run:

   ```
   wag-llm annotate --models profiles.json --reviewer R --dataset D --independent-first-pass --answer-once --out RUN
   ```

   Package and Markdown passes enter the run as relay profiles (above), with their replies imported first. A pass
   that needs an atom the lexicon lacks proposes it, with its English, in its record (`proposed_atoms`).
3. **The review** (K25). The reviewer is a model of a provider that annotated nothing. It first writes its own reading
   of each claim it reviews, with the annotators' instrument, and only then reads the passes' whole records and
   decides each field or writes the adjudicated record. In wave 0 it reviews every claim (`--review-all`).
   - **By the API:** `wag-llm annotate … --reviewer R` does both steps.
   - **By a package or a chat:**
     1. Create the run with `--no-review`, and the reviewer as a relay profile that already names every file it will
        serve: `relay.py --reviewer R OWN.json REVIEW.json`. They need not exist yet: the relay reads them when it is
        asked, at step 5. The run refuses a profile changed after it was made, a relay's files included.
     2. Have the reviewer answer the first-pass kit of the claims it will review, and import its replies under its
        name: `import_replies.py … --name R` (its own reading, OWN.json).
     3. Export the review prompts: `wag-llm prompts --review RUN --own OWN.json --out review-prompts.json`. These
        are the very requests the API's reviewer would get, its own reading in each. OWN.json must hold R's replies
        (its annotator's name), and a reading the run would refuse is not exported: its claim is left out, and listed
        with why in the file's `left_out` and on stderr; the others are exported. An OWN.json that is not R's, not
        the run's dataset or not the annotators' system prompt refuses the export, as does one that would leave out
        every claim.
        - **A claim left out is asked again,** as the API route asks again when the run is continued: set its reply
          aside (move it out of the kit's `replies/`: two different replies to one claim are refused as ambiguous),
          build a kit of the claims left out with their prompts unchanged (`kits.py prompts.json KIT2 --claims
          ID,ID`), have R answer them, import both kits' replies in one import (`import_replies.py prompts.json
          OWN.json --name R … KIT/package/replies KIT2/package/replies`: each reply is bound to its own kit and
          records it), and export again. Only the reviewer's own reading is asked again: a pass answers once.
          A chat's saved pages (or exports) join the same way, each after its own kit: `… --kit KIT PAGE.md --kit KIT2
          PAGE2.md`, or `… --kit KIT PAGE.md --kit KIT2/package KIT2/package/replies`. With `--kit` given more than once,
          each binds the sources after it; given once, it binds them all, as before. On a saved page, the reply set
          aside is the page's block for that claim, removed on a logged copy.
     4. Build the kits, have the reviewer answer, and import the replies (REVIEW.json). A review split into several
        kits is read in one import, each reply bound to its own kit.
     5. Continue the run without `--no-review`, with the same profiles: the reviewer's relay now serves both files.
   - **The own reading is checked as the reviewer wrote it,** alone, with no annotation of another claim: an empty
     reading, or one Go's record checks refuse, is a failed reading. Its claim gets a failed review and is not
     reviewed (K27), and the next review asks for its reading again. A reading lost from `review/own-R.json` is
     recovered from the run's `calls.jsonl`.
4. **The alignment of proposed atoms** (D142, as amended), by the reviewer, after the review:

   ```
   python3 -I tasks.py atoms-align RUN D prompts.json --out align-task.json
   (run align-task.json by the reviewer: ALIGN_REPLIES.json)
   python3 -I align.py ALIGN_REPLIES.json align-task.json --out ALIGN.json
   ```

   - **Only from a complete run.** `tasks.py atoms-align` refuses a run in which a pass has no file yet, or lacks a
     record of a claim of the run that a continued run would ask again: any it lacks, unless the run is made with
     `--answer-once` and the pass's model replied to it (`calls.jsonl`). An alignment made earlier would miss the
     atoms the review's continued run adds.
   - **The review's records too.** The task collects the atoms proposed by every record the reviewer wrote whole in
     its reviews (a review's `adjudicated`, in `review/model-R.json`), beside the passes': `converge.py --align`
     rewrites those records by the map, as it rewrites the passes'. Their proposals go by the name `review:R`, the
     reviewer's own name in `wag-llm`'s progress, with the claim their review names, and the prompt shows them under
     a letter of their own, after the passes'. A pass named `review:R` is refused. The reviewer's own readings are not
     collected: `converge.py` checks that they are there, and neither rewrites them nor takes them into a record. The
     task records the sha256 of the reviewer's file. So the task is made after the review: one made before misses
     the review's proposals, and `converge.py` refuses an alignment that missed any. Before (the independent review of
     6 December, E3), a reviewer's `bank`, the land beside a river, was rewritten as the financial institution a pass
     had proposed, its proposal dropped, and a reviewer's atom no pass proposed was left unaligned.
   - **No proposal, no task.** When no pass proposes an atom, nor any record of the review, it writes no task, says
     so and exits 0, and `converge.py` runs without `--align`.
   - **`align.py` refuses** an alignment that leaves a proposed atom out (neither aligned nor deferred), aligns one
     twice, names an atom no pass proposed, aligns in two steps, or gives a new atom no English. It refuses a reply to
     another system prompt than the task's, passes or reviews changed since the task was made, and a pass named
     `task`, the name `ALIGN.json`'s `inputs` give the task's digest.
   - **A merge of different English says why.** Where the proposals aligned to one atom, by one decision or several,
     gave different English, each decision that aligns them gives `same_meaning`: why they mean one thing in this
     discussion. Without it, the alignment is refused: two meanings under one spelling cannot be aligned until their
     records are corrected, and are deferred.
   - **One spelling meaning different things in different passes is aligned by pass** (the owner, 16 December). The
     map is keyed by spelling, so such proposals could not be aligned apart, and `same_meaning` may say anything:
     "They share an English word." was taken for the two senses of `bank` (the same review, W6 and W7). A decision
     may name its passes, `"passes"`, by the letters the task shows them by: it then aligns its atoms in those passes
     only. Each meaning has a decision of its own, and every pass that proposed the atom is in exactly one of them.
     `align.py` refuses a letter that is no pass of the task, a pass that did not propose the atom, an atom aligned
     by pass that is also in a decision without passes, or in two decisions for one pass, or left out in a pass that
     proposed it. An atom given as a decision's `to` keeps its own spelling where it is proposed: a decision aligns it
     to itself, in every pass or in some. 50879's `soul_definition_of_human` was the first: a definition in one
     pass, a statement about the Bible in two.
   - **A spelling whose proposals mean different things within one pass is deferred.** Those cannot be aligned
     apart even by pass. The reply defers the atom instead, in `deferred`, with `why`, how its meanings differ: it
     is in no decision and in no map. `align.py` refuses a deferral with no reason, of an atom no record proposes, of
     one twice, and of one that a decision aligns or aligns others to.
   - **`ALIGN.json`** records the decisions as given, `same_meaning` and `passes` included; `by_pass`, each pass's
     own map of the atoms aligned by pass, and `passes`, the task's letters, where a decision names its passes;
     `deferred`, where the reply defers an atom; `proposals`, every proposal it aligned or deferred (its pass, claim,
     atom and English, sorted); and `inputs`, the sha256 of each pass's file by the pass's name, of the reviewer's
     file as `review:R` (null before the review), and of the task as `task`. A file without `deferred` or `by_pass`
     is read as before.
5. **Convergence:**

   ```
   python3 -I converge.py RUN --drafter NAME --provider RELAY_NAME=PROVIDER … [--align ALIGN.json] [--review-all]
                          [--require-frozen-lexicon] [--deviations DEVIATIONS.json] [--proxy-votes VOTES.json]
                          [--base-release DIR] [--diagnostic] --out CONVERGED
   ```

   - **The vote** (K25): each field the drafter coded, voted by the other providers, joined by provider; the posterior
     learnt from the claims the dataset does not disclose (`disclosed.json`), with at least `--min-train` (50)
     training fields. A key the record omits is no value: a primary instance's scheme object, `walton_id` or `fit`,
     or a role's `kind`, `polarity` or `cq`. A field with no training unit of its own is never consensus: it goes to
     the reviewer, and the report says why.
   - **The reviewer's decisions:** a complete record is taken whole; one annotator's record when its choices decide
     every field; otherwise nothing is spliced, and a choice that would change the drafter's value stays unresolved,
     recorded. What the review decided is kept beside what was taken: a field the reviewer escalated, or chose from
     another annotator than the record taken, keeps that choice (`reviewer_choice`), and so do premises, evidence and
     instances (`parts`). The target's exact part, its instance and formula, has its own origin (`exact`): escalated
     where the reviewer asked for a person on a target that is consensus on claim and part.
   - **The reviewer's own reading:** each claim the reviewer reviewed has one in `review/own-R.json`, with a non-empty
     instances list, that passes the record checks read alone, as Go reads it. `validate.py` runs on the file once,
     and a reading with a finding is read again alone; a finding that only says its target has no reading there is
     left out.
   - **Targets** are found in the converged records by the inference's structure (D144). An instance a pass could not
     see, written unresolved as "not shown" or "not yet annotated" in any wording, goes through D144's third step. A
     target no single instance matches, and an instance a pass left unresolved for any other reason, is listed in
     `targets_for_review`, and its record is held. A further placement (a claim's second Kialo parent) is the
     exception (D162): one D144 cannot resolve keeps its `claim_id` and `relation`, its exact target is dropped and
     listed in `second_links_for_review`, and its record is not held for it.
   - **The alignment** rewrites the passes' atoms, and the records the reviewer wrote whole, by its map before any
     value is read, and an atom aligned by pass by that pass's own map (the reviewer's is `review:R`'s). The
     rewrite is one lookup per atom, so nothing is aligned twice. A deferred atom is in no map: a record that reads
     one, in a formula or a binding, keeps it as written and is held, and `status.json` says where it reads it (the
     claim's `deferred`). Its target is unresolved where the target's formula reads one, "the atom X is deferred by
     the alignment: its senses differ", so that no record is released with one meaning standing for another.
   - **It refuses** a pass, or a reviewer, whose provider is not named; a run whose passes, or the reviewer's
     records, propose an atom, without `--align` ("align them first"); and an alignment that lists no proposals, or
     was made from other proposals than the passes and the reviewer's records hold now, naming the added, removed and
     changed ones, or whose `deferred` is not one of its proposals with a reason, neither aligned nor aligned to, or
     whose `by_pass` aligns an atom in a pass that did not propose it, aligns one both by pass and in its map, aligns
     one to an atom with no English, or leaves out a pass that proposed it.
     Outside `--diagnostic`, it also refuses:
     - a reviewer of an annotating provider;
     - two providers whose passes are identical, but for their free text, on more than half the claims;
     - reviews by a reviewer that did not read first, and a review of a claim without the reviewer's own reading:
       the run's `own_reading` flag is not enough;
     - with `--review-all`, wave 0's run profile unmet: a claim with no review and its own reading before it, a coding
       pass with a claim's record missing (the alignment task's own completeness check), or fewer than three providers
       besides the drafter's (K34), unless the owner declared fewer for the dataset (a deviation with `"rule": "K34"`
       and `"panel": {"min": 1 to 3, "datasets"}`, which may allow no overlap: wave 2's deviation 7, three coders from
       34335 on; deviation 11, stage 2's three voters, D171);
     - a lexicon whose receipt (`lexicon.provenance.json` beside the dataset) does not match the dataset's case,
       items and lexicon, says it was frozen with `--diagnostic`, or has a builder or checker that also codes or reviews
       the run, or an adjudicator other than the reviewer (K12; `--require-frozen-lexicon` refuses a dataset with no
       receipt).
   - **`--deviations`** (D150) gives the owner's declaration of a lexicon role that also codes or reviews, declared
     before the run (`wag-declared-deviations/1`: each deviation's rule, text, date, author and the exact overlaps it
     allows). Those overlaps are then not refused: `release.json` and `status.json` say `tier` "declared deviation",
     with the declaration's sha256 and each overlap applied, and the report says so. An adjudicator of another
     provider than the review's is an overlap too (`not_reviewer`): stage 2b's word lists were adjudicated by Claude
     before the owner gave the review to Gemini (D171), the owner declaring it on 16 December. A deviation may name its
     `datasets`; without them it is for every dataset. Nothing else can be declared away. A release with none applied
     is `tier` "formal".
   - **`--proxy-votes`** (D155) closes the claims the review gave to a person (K27) by the votes of a proxy the owner
     agreed to: one model of a provider with no other role in the run. The declaration in `--deviations` names the
     proxy's provider and the votes file's sha256 (`wag-proxy-votes/1`: the proxy, whether it voted blind, and each
     vote's claim, its choice and its reason). A choice is a pass, by the review's letters A to D, or the review's own
     record, E, taken whole; its fields are closed. A vote on a claim the review did not give to a person, a choice
     that names no reading, a proxy of a provider with a role, or votes no declaration agrees to are refused. The
     formal checks, D144 and the release's closure still apply, and the release is "declared deviation". A reading
     whose relation is left open under D102 is closed with that relation open: its role, question and target are
     closed with no value, the replay skips its target, and scoring leaves its relation out (D155, amended 7 December).
     This holds only for D102's shape, a premise_backing with no question whose target names a claim, an instance and
     a premise, the formula left open for a reason of its own. It holds only where the parent record lacks a formula to
     target (the target claim's converged record has no premise or assumption) and D144 resolves the target's
     instance: the owner's stricter guardrail. A formula "not shown" to the pass, or an unresolved part or instance,
     stays unresolved.
   - **`--open-by-review`** (from change 4, wave 2 on) applies the same rule, under the same guardrail, where the review
     takes a reading whose relation is open under D102: the register deferred it for reviews "for the next gated
     change". It changes no claim of waves 0 and 1 (13292.8 stays held; 14258.1421 stays released).
   - **`--diagnostic`** lets those runs through, says why in `status.json`, and releases nothing, whatever it finds.
   - **It writes:**
     - `converged.json`, every record (the development view);
     - `status.json`, each field's status in its parts (D145): its origin, the formal checks (`validate.py` on
       `converged.json`), the replay, a source check and a person's verification; the target's `exact`, and
       `reviewer_choice` and `parts`; where a field's value is not the drafter's, the value its posterior and votes
       are of (`posterior_of`); each claim's `review` (its outcome, whether it has the reviewer's own reading,
       and why not, and whether the reviewer asked for a person) and `reasons_complete` (K22). For the run: `inputs`,
       the sha256 of each file it read, and of `converged.json` and `released.json`; each field's `training_units`;
       each pass's `narrative_coverage`; and the alignment's `merges`, each with its `same_meaning` (and its
       `passes`, by name, where it was made by pass), its `by_pass`, the atoms each pass aligned by pass, and its
       `deferred` atoms, each with its English, its reason and the records that read it;
     - `release.json`, only the records whose every voted field is consensus or adjudicated, whose exact target is
       settled, whose targets are resolved, whose reviewer asked for no person, that read no deferred atom, and that
       pass the checks, each with its statuses. The release is closed: a record that names a record held back, as its
       target or a challenge's instance, is held too, and then `validate.py` checks `released.json` and what it flags
       is held, until nothing changes. A further placement whose claim is held back does not hold its record (D162):
       the release keeps it as a Kialo fact, its exact target dropped. It lists each record held and why
       (`held_back`), each further placement so kept (`second_links`), and the last check of `released.json`
       (`formal_release`);
     - `released.json`, the released records as a format-2 annotation file, for `validate.py` and the replay
       (`to_wag.py --status`);
     - `report.txt`, with agreement raw and aligned, each provider's replies by source, each field's own training
       units, each pass's narrative-form coverage, the alignment's merges (a merge made by pass names its passes)
       and deferred atoms with their reasons, and each record held and why.
6. **Calibration** (K26). The same steps on the calibration kit (13292), with `converge.py … --gold
   ../kialo-batch2/gold.json`. It scores the assigned claims only: `sample.json`'s chosen claims, never its context
   items, each weighted by one over its inclusion probability, else the run's items. A `sample.json` whose chosen
   claims repeat, are not in `items.json`, or lack a stratum or an inclusion probability is refused. It gives
   coverage, correctness per assigned field and given a value, and the counts by origin, each weighted beside the
   unweighted; D115's pairing; and the joint target-and-question measure, its exact part settled. A key the record
   omits is no value, so it is not covered. The question's reading and the joint measure pair a target with a reading
   by one matcher: claim, part, formula and the instance by its structure (`target_instance_v2`).
7. **The scheme check** (K26), by a model that neither drafted nor voted. It is advisory (D148): it routes nothing and
   sets no bound.

   ```
   python3 -I ask_check.py task D prompts.json --out check-task.json
   (run check-task.json by any route: CHECK_REPLIES.json)
   python3 -I ask_check.py score check-task.json CHECK_REPLIES.json CONVERGED/converged.json [--gold GOLD.json] --out SCHEME-CHECK.json
   ```

   The model walks WAG's key (`scheme-key.yml`, version 2) and names the scheme it reaches. The key states its unit,
   which the task gives the model: the record's primary inference, the step that reaches the claim's target; for a
   fragment, the larger argument it states a premise of; a bare assertion, denial or proposal has none. A secondary
   inference is walked only when the task names it, and `task` names none. `task` refuses a key that states no unit,
   and `score` a key other than the task's. `score` prints, and writes, "advisory (D148): routes nothing and sets no
   bound", and the agreement with the records, and with the gold, by family and exactly, reported apart, of every
   claim assigned: a claim with no reply or an invalid one stays in the denominator.

**Scoring one pass against a gold** (the calibration kit on 13292):

```
python3 -I ../kialo-batch2/agreement.py RUN/annotations/N.json ../kialo-batch2/gold.json
```

## The review in the tree's order (D161)

From wave 2, a claim is reviewed after its Kialo parents, shown their settled records (the owner, 8 December). The
first passes are unchanged: they stay independent.

1. **Make the run with `--parents FILE`** (with `--no-review` on the package and Markdown routes). The run then shows
   its reviewer each claim's parents, for its life, and the reviewer's system prompt says what those blocks are. A run
   made without it sends the prompts it sent before. Where the reviewer reads every claim (D152; wave 2), give
   `--review-all` to the run and to every `wag-llm prompts --review` export: without it the export leaves out a claim
   the passes agree on (wave 2's rehearsal, 11 December: 13292.115).
2. **List the levels:** `python3 -I parents.py levels D/items.json`. Each line is one level, by depth, its claims
   comma-separated in Kialo's order (`--json` gives the depths too).
3. **Align the passes' proposals once they are all in,** before the first level's review (D161, 11 December): every
   convergence needs an alignment of the atoms its records propose, and a level's parents file is built from a
   convergence. `tasks.py atoms-align RUN D PROMPTS.json`, run by the reviewer, and `align.py` (below), give the first
   alignment; the task records the review's file as null. It can be asked with the first level's review: neither needs
   the other.
4. **For each level, from the thesis down:**
   - build its parents file from the last convergence:
     `python3 -I parents.py build CONVERGED ITEMS.json --claims LEVEL --out PARENTS.json` (`-` for no convergence yet,
     as for the thesis). A parent released, or held by the release's closure alone, gives its converged record; a
     parent held for a reason of its own gives the reasons; any other is held;
   - review the level: `wag-llm annotate … --parents PARENTS.json --only LEVEL`, or on a chat,
     `wag-llm prompts --review RUN --own OWN.json --parents PARENTS.json --only LEVEL`, its kit, the replies, and the
     run continued with the same `--parents` and `--only`. Each prompt shows, after the claim, the record of its main
     link and of each second link, or why that parent is not settled;
   - converge the run with the first alignment and `--interim` (no `--review-all` until the last level). The atoms
     the review's records proposed after the alignment are left as written until the final alignment; a record whose
     such atom is a spelling the alignment or the lexicon gives another English is held; the convergence says it is
     interim, and is no release (`converge.py`, "Between the levels of the review").
5. **After the last level,** align again from the complete run (the final alignment: the passes' proposals and the
   review's), and converge with it and `--review-all`, without `--interim`. A parent whose record the final alignment
   rewrote has a record that changed: its children are held to be reviewed again (step 7).
6. **Each review records what it was shown:** `parents_shown` in review/model-R.json and calls.jsonl, each parent's
   record digest or "held". The digest is the sha256 of the record's canonical JSON: sorted members, the separators
   "," and ":", no ASCII escapes, in UTF-8 (converge.py's `canonical`, Go's `CanonicalJSON`).
7. **A claim to review again:** `converge.py` holds a claim whose parent's converged record is now another, or whose
   parent shown "held" is settled now: "D161: reviewed against a parent record that has since changed; review again".
   status.json lists it under `review_again`, and the report counts it. Build the parents file of those claims, and
   review them again: the run asks again a claim reviewed against other records than the file shows.

- The run refuses a review with no parents file, and one whose file does not name every Kialo parent of a claim it
  would review.
- `--only` takes `ID,ID,…` or `@FILE`, a file of ids separated by commas or white space, such as a saved level line.
- `kits.py PROMPTS OUT --tree ITEMS.json` puts the kit's claims depth first from the thesis, each parent before its
  children, siblings in items.json's order, so that a chat holds a parent before its children. `--claims` keeps that
  order, and the manifests record it. The tree is the claims' main links: a claim with a second parent may come before
  that parent. `--all-parents` (with `--tree`) puts each claim after every parent it has among the items too, moving a
  claim held back by a later parent, with the claims below it, to just after that parent; the rest keep the tree's
  order. A review package in one session needs it (below): stage 2b's round 3c found 8 second links in three
  discussions that the tree's order put after their claim, where the note told the reviewer the parent was reviewed
  earlier, and converge.py would have held each claim to be reviewed again.

**The last round of a stage, in one session (D161 as amended, the owner, 13 December).** Level by level, a stage took a
round per level, and a round more wherever the review asked for a person. Its last round instead sends every claim left,
one package per discussion, in the tree's order, each claim after all its parents (`kits.py --tree --all-parents`;
round 3c of stage 2b on: packages before it used `--tree` alone), with a note (`kits.py --note NOTE.md`, in the
package's README) that the review the reviewer wrote of a parent earlier in the package stands for that parent's record;
a parent held for a proxy's vote in the same round may be shown by its review's own reading (the parents file the round
builds). `converge.py --session-parents SESSIONS.json` (wag-session-parents/1: each package's claims in order, and the
parents it shows by their review's reading) then keeps such a child from being held to be reviewed again, unless a vote
closes the parent with a reading other than the review's (E). The proxy's votes are taken between the levels too
(`--interim --proxy-votes`), and what the proxy abstains on, and what the round leaves held for a person, the developer
settles from the literature at the owner's word, in a votes file of its own, declared apart (`"kind": "developer"`,
D166), with every quote and step in the workspace. Each `--proxy-votes` file is given with its own flag. A child the
sessions could not order after a parent of its own (a claim with more than one parent goes in the tree's order under its
main one) the developer checks against that parent's settled record after the round, with the reason, in the sessions
file's `"checked"` (D166): it is not held to be reviewed again for that parent. A claim that has no review at all (its
reviewer's own reading refused, so it was never asked: 24252.41) refuses `--review-all` (K34), unless a deviation for
its dataset names it (`"unreviewed": [{"claim", "why"}]`, with `"datasets"`) and the developer's vote closes it, naming
the pass whose record it takes (`"pass"`), as no review lettered the readings (the owner, 16 December). The release
lists it under `unreviewed_declared`, and the report says so.

## After convergence: a case's value words (D167), change 5's exceptions (D174) and a claim's own scheme (D168)

```
python3 -I migrate_d167.py RELEASED.json CASE.json --out OUT.json --report REPORT.json
python3 -I migrate_c5_exceptions.py RELEASED.json --lexicon LEXICON.json --out OUT.json --report REPORT.json
python3 -I own_scheme.py RECORDS.json [--gold GOLD.json] [--replay REPLAY.json] [--out OUT.json]
```

- `migrate_d167.py` migrates a released record whose primary is an Other step that only restates a group as a value word
  (instance(o,g) to g(o), g good, bad, or a predicate the case pairs as contraries), with one named instance concluding
  its premise: that instance takes the step's place and number and concludes the step's conclusion; its own number is
  retired and every reference to it renumbered. It checks itself (the same claims, nothing else changed, no reference
  to a retired number, a second run migrates nothing) and refuses a reference to the dropped step's premise or
  inference. validate.py, the Go check and the game read the value word so (D167). The guidelines are unchanged: each
  release is migrated after convergence. Stage 1: 15 records of 34335 (none of 13292 or 14258).
- `migrate_c5_exceptions.py` adds to a released instance the exceptions walton.yml gives its scheme that it lacks:
  change 5's net_benefit, net_cost, better_alternative and end_too_slight (D173), which D174 gives the releases. Each
  is the scheme's formula with the instance's bindings, in the records' own form (its English walton.yml's template
  filled from the lexicon and the record's proposed atoms; status supplied; a note that the migration added it).
  Nothing else changes, and an instance that differs from walton.yml in another way stops the run. It checks itself
  (the same claims, the old premises kept in order, nothing else changed, a second run adds nothing) and keeps the
  file's formatting. On 2026-12-21: 103 exceptions on 66 instances of 64 claims of five releases, the same records
  as the third-party review's delta of that day, made independently (its note aside); every label and count of the
  replays the same. The workspace keeps each copy beside its release, and its `kialo/check_releases.py` is the
  gate's release check (`tools/check-all.sh`, with `WAG_RELEASE_CHECK`).
- `own_scheme.py` reports each record's own scheme, its first named instance, beside its first step: their counts, the
  agreement with a gold read both ways (K26's first step, unchanged, and the own scheme), and, with a replay, whether
  each own scheme was played with its game scheme as intended (D168).

## A run on some claims, against an earlier release

14258 was released at 55 of 77 claims in wave 1. Its 22 held claims are coded again in wave 2, and their parents are
records of that release.

- `wag-llm annotate --only IDS --dataset D …` makes a run of those claims alone. The dataset folder stays as it is, so
  the frozen lexicon's receipt still holds. `converge.py` takes run.json's items as the run's claims, and every claim of
  the items file only where run.json names none. Since 23 December 2026 (the third party's review of the test design,
  F09) it refuses an assignment of none (`items: []`, which it read as every claim), a claim assigned twice or that the
  items file does not hold (dropped unseen before), a claim twice in the items file, and a pass with two records of
  one claim (the second took the first one's place); `test_converge.py`, `Assignment`.
- `parents.py build … --base-release WAVE1` gives a parent the release released its record there.
- `converge.py RUN … --base-release WAVE1` reads the earlier convergence's released.json and release.json. Its records
  are fixed: they are D144's targets and records of the assembled discussion, which validate.py checks. They are never
  voted on, reviewed, released again or rewritten, and a run claim they release is refused.
- The run's own claims are those its passes coded. `--review-all`'s checks, the incomplete-passes check and the scoring
  apply to them alone.
- status.json, release.json and the report name the base release, by its folder and the sha256 of its two files, and
  say how many targets resolved into it. released.json holds the run's records only: read it with the base release's.

## Tests

- **`test_routes.py`** (90 tests) checks that:
  - both kits carry the API's prompts unchanged, and pin each prompt by its digest; a kit is not built over an old
    one; the Markdown kit's README asks for the files pasted, not attached; each kit's READMEs say its task (an
    annotation, a review or a task of tasks.py) and what a reply holds;
  - a task's system prompt hands over to its reference, the annotators' system prompt, under a heading that says it
    is reference only; the check and the adjudication name the lexicon they decide, the prompt's;
  - a reply is bound to the kit it answered: replies of a kit are refused for prompts made again, a kit whose issued
    files changed is refused, and a reply with no kit is refused unless the file says so; each reply says who bound
    it, and which kit; a kit of another dataset or task than the prompts' is refused, alone or with others, while
    kits of the prompts, one or several, and `--no-kit` import as before;
  - a claim asked again in a kit of its own (`kits.py --claims`) carries its prompt unchanged, and its reply joins
    the first kit's in one import, each bound to its kit; a kit of another system prompt, dataset or task is refused,
    and a claim answered in both kits differently is ambiguous;
  - a chat's saved pages of two such kits join the same way, `--kit` given before each kit's pages: with `--kit`
    given more than once, each binds the sources after it, and a source with no kit before it is refused;
    given once, `--kit` binds every source, as before;
  - each reply records its source; an object quoted in a user's turn is not taken, and an export's reply is taken
    only for a prompt its user turns hold;
  - the importer refuses duplicates, ambiguous answers and replies without `instances`; a reply that answers twice
    differently is refused on every route;
  - the relay serves a reply only for the prompts it answered, refuses a reply edited after import, serves a
    reviewer's own reading and its review from one profile, and with `--reviewer` serves only the reviewer's replies;
  - the lexicon chain is bound to one discussion: a task for another discussion's prompts, a reply to another task,
    a folder changed after its task, an atom with a trailing newline and a gloss aimed at a model are refused, and a
    lexicon is frozen only after its check;
  - each join of the chain compares the system prompt; an "accept" that lists issues, providers that are not
    declared and distinct, and an adjudication that leaves an issue undecided are refused; a corrected case record is
    checked before anything is written, and the case record, the lexicon and the provenance are written together;
  - a fenced reply of the API route is read; the lexicon pass starts from the case record's atoms only, a value or
    fact thesis's formula's atoms among them, and its tasks take only the seed folder's resources; the adjudication
    may correct the case record;
  - the alignment aligns every proposed atom once, to an atom with its English; its task is made only from a complete
    run, and none when no pass proposes an atom; it records the proposals it aligned; a merge of different English
    says why; a pass named `task` and a reply to another system prompt are refused;
  - the alignment's task collects the proposals of the reviewer's records beside the passes', not its own readings',
    and pins the reviewer's file; a pass named as the review's records is refused; a spelling whose senses differ is
    deferred, with its reason, and a deferral without one, or of an atom no record proposes or a decision aligns, is
    refused; one spelling with two meanings in two passes is aligned apart by pass, and a split that does not cover
    each pass that proposed it exactly once is refused;
  - end to end, gold v1's own records, sent through the Markdown route and replayed, agree with the gold on every
    field;
  - a kit in the tree's order (`--tree`) holds each parent before its children, `--claims` keeps that order, and the
    default order is unchanged; with `--all-parents`, a claim follows a later second parent with the claims below it,
    an order that already has every parent first is unchanged, and the flag goes with `--tree` only; `parents.py`
    gives the levels by depth, and builds a level's parents file from a
    convergence and a base release, refusing a convergence of another items.json or base release.
- **`test_converge.py`** (127 tests) checks each rule of steps 5 and 6 on gold v1's records and on the reviews' own
  cases, D161's review again (a parent record changed, or a parent shown "held" settled now) and a run against a base
  release.
- **`test_ask_check.py`** (17 tests) checks that the key, version 2, states its unit and reaches every scheme of
  `walton.yml`, and that the regression items reach the reference's scheme by the path their record implies; that a
  reply's path and scheme are checked and scored; and that the score is advisory, with family and exact agreement
  apart and every claim assigned in the denominator.
- **`../kialo-batch2/test_validate.py`** (208 tests) checks the record checks that `converge.py` and `lexicon.py` run
  (`validate.py`), R14 by kind and R22 among them.

## How the routes differ

- In a chat, the system prompt arrives as user messages, several claims share a message, and the model sees its
  earlier answers.
- The API's independent first pass withholds earlier answers.

Each reply records its route and source, and the calibration kit measures what the route costs.

## Auditing replay fidelity

After replaying a release, run:

```
python3 -I fidelity.py REPLAY.json --records RELEASED.json --out FIDELITY.json
```

The command verifies the replay's annotation SHA-256, checks summary counts against
the actual rows, and reports both primary moves and all expected secondary instances.
The latter denominator includes instances the replay never attempted. It also reports
complete records and a stricter diagnostic requiring every secondary conclusion to
reach the primary through explicit premise or assumption formulas, regardless of
instance order. A separate argument can execute with its own scheme and conclusion
without supporting another instance: the historical `as_intended` grade alone does
not establish a connected serial argument. A missing formula path is a review flag,
not a license to invent a logical bridge or to change the annotation automatically.

`own_scheme.py --replay` runs the same audit and refuses a replay made from different
annotation bytes. Its original D168 measure, the first named instance in record order,
is unchanged. Neither report measures truth, faithful interpretation of source text,
or independent human verification. The workspace's `sample_estimates.py` (not part of
this repository) reads the game scheme the same way since 13 December 2026: the id the
replay mapped a claim's primary to, else the record's own `wag_id`.
