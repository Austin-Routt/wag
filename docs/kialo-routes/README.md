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

## Back from the package or the chat

1. **Read the replies into one file:**

   ```
   python3 -I import_replies.py prompts.json replies.json --name N --model M --provider P --route package|markdown [--pass PASS] [--kit KIT | --no-kit] SOURCES...
   ```

   **A source** is one of, and each reply records which as its `source`:
   - a package's `replies/` folder (`kit-file`);
   - a chat service's export (JSON), of which only the assistant's turns are read (`export`). An object quoted
     inside a user's turn is not taken;
   - a saved page of the chat (`saved-page`). A page cannot show who wrote a block, so its replies say so, and
     `converge.py` reports, for each provider, how many replies came from each source.

   **A reply is bound to the kit it answered** (the review of revision 2: A E1, C E1, D E9):
   - a kit's `replies/` folder names its own kit; any other source takes `--kit KIT`, the folder `kits.py` built;
   - the kit's system prompt and each claim's prompt must be `prompts.json`'s. Otherwise the reply answered other
     prompts: it is refused, and listed in `answered_other_prompts`;
   - a reply with no kit is refused, unless `--no-kit`, which the replies file records as `"kit": null`.

   **A reply is taken only when:**
   - it is one JSON object with a `kialo_claim_id` and an `instances` list (or the task's reply key);
   - no member is given twice (Go refuses those, and Python's reader would hide them);
   - it is not a block of the outgoing kit (a claim's item, the worked example).

   **A claim answered twice:** the same way, keeps one reply; differently, is refused as ambiguous.

   **Each reply is kept as its raw text,** with its sha256, its claim's prompt's sha256 and its source. It is
   "imported", not yet validated.
2. **Replay them:** run `wag-llm annotate` with the profile below. `relay.py` serves each stored reply as the model's
   answer:

   ```
   [{"name": "N", "provider": "command", "model": "M", "command": ["python3", "-I", "relay.py", "replies.json", "MORE.json"]}]
   ```

   - **It serves each request from the replies file of its system prompt,** so one profile serves a reviewer's own
     reading (the annotators' system prompt) and its review (the reviewer's).
   - **It refuses:**
     - a request whose system prompt or claim prompt differs from the ones the reply answered;
     - a stored reply whose text no longer has its sha256;
     - two files that answer a claim differently;
     - a replies file imported before revision 3 (no `kit` member).
   - **Then `wag-llm` checks that the reply is the claim's:** its parser refuses an annotation of another claim.

   So the replies of every route go through the same parser and checks, and end in the same run folder.

## Converging a discussion with models only (K11 to K27, K44; D142, amended; D143, D144, D145)

No person has a task in the pilot (D143). Each step runs by any route.

1. **The case record and the lexicon** (K11, K12). Three tasks, each by a model of a different provider, none of
   which codes the discussion's claims. The folder `D` holds the case record and a lexicon of the case record's atoms
   only, the seed: `tasks.py lexicon` refuses one that holds more, and prompts made from another folder.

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
     The adjudication may give the whole case record corrected: `lexicon.py` checks it (its thesis's claim and kind
     unchanged, its actors and actions atoms of the new lexicon) and writes `case.json` beside the lexicon.
   - **Every step is bound by digest** to one discussion (K42). Each task records the sha256 of the folder's case
     record, items and lexicon, and of the prompts it was made from. `lexicon.py` takes only a reply to the task's own
     prompt, whose text still has its digest, on a folder whose files are still the task's, and only after the check:
     the pass's reply after an "accept", the adjudication's after a "revise".
   - **It refuses** an atom that is not snake_case (`\Z`), an empty English, an English with text aimed at a model
     (K9), a member given twice, or a case-record atom missing. A reply in a code fence, as the API route stores one,
     is read.
   - **Then the lexicon is frozen,** and the prompts made again: `wag-llm prompts` reads `lexicon.json` and
     `case.json`.
2. **The passes.** The drafter and at least three other providers annotate every claim independently, in one run:

   ```
   wag-llm annotate --models profiles.json --reviewer R --dataset D --independent-first-pass --answer-once --out RUN
   ```

   Package and Markdown passes enter the run as relay profiles (above), with their replies imported first. A pass
   that needs an atom the lexicon lacks proposes it, with its English, in its record (`proposed_atoms`).
3. **The alignment of proposed atoms** (D142, as amended), by the reviewer:

   ```
   python3 -I tasks.py atoms-align RUN D prompts.json --out align-task.json
   (run align-task.json by the reviewer: ALIGN_REPLIES.json)
   python3 -I align.py ALIGN_REPLIES.json align-task.json --out ALIGN.json
   ```

   `align.py` refuses an alignment that leaves a proposed atom out, aligns one twice, names an atom no pass proposed,
   aligns in two steps, or gives a new atom no English.
4. **The review** (K25). The reviewer is a model of a provider that annotated nothing. It first writes its own reading
   of each claim it reviews, with the annotators' instrument, and only then reads the passes' whole records and
   decides each field or writes the adjudicated record. In wave 0 it reviews every claim (`--review-all`).
   - **By the API:** `wag-llm annotate … --reviewer R` does both steps.
   - **By a package or a chat:**
     1. Create the run with the reviewer as a relay profile, and `--no-review`.
     2. Have the reviewer answer the first-pass kit of the claims it will review, and import its replies (its own
        reading, OWN.json).
     3. Export the review prompts: `wag-llm prompts --review RUN --own OWN.json --out review-prompts.json`. These
        are the very requests the API's reviewer would get, its own reading in each.
     4. Build the kits, have the reviewer answer, and import the replies (REVIEW.json).
     5. Continue the run without `--no-review`, with the reviewer's profile serving both files:
        `relay.py OWN.json REVIEW.json`.
5. **Convergence:**

   ```
   python3 -I converge.py RUN --drafter NAME --provider RELAY_NAME=PROVIDER … [--align ALIGN.json] --out CONVERGED
   ```

   - **The vote** (K25): each field the drafter coded, voted by the other providers, joined by provider; the posterior
     learnt from the claims the dataset does not disclose (`disclosed.json`), with at least `--min-train` (50)
     training fields.
   - **The reviewer's decisions:** a complete record is taken whole; one annotator's record when its choices decide
     every field; otherwise nothing is spliced, and a choice that would change the drafter's value stays unresolved,
     recorded.
   - **Targets** are found in the converged records by the inference's structure (D144); a target no single instance
     matches is listed in `targets_for_review`.
   - **It refuses** a reviewer of an annotating provider, or of an unnamed one, and two providers whose passes are
     identical, outside `--diagnostic`.
   - **It writes:**
     - `converged.json`, every record (the development view);
     - `status.json`, each field's status in its parts (D145): its origin, the formal checks (`validate.py` on
       `converged.json`), the replay, a source check and a person's verification;
     - `release.json`, only the records whose every voted field is consensus or adjudicated and that pass the checks;
     - `report.txt`, with agreement raw and aligned, and each provider's replies by source.
6. **Calibration** (K26). The same steps on the calibration kit (13292), with `converge.py … --gold
   ../kialo-batch2/gold.json`. It scores the assigned claims only, weighted by their inclusion probability, and gives
   coverage, correctness per assigned field and given a value, D115's pairing and the joint target-and-question
   measure.
7. **The scheme check** (K26), by a model that neither drafted nor voted:

   ```
   python3 -I ask_check.py task D prompts.json --out check-task.json
   (run check-task.json by any route: CHECK_REPLIES.json)
   python3 -I ask_check.py score check-task.json CHECK_REPLIES.json CONVERGED/converged.json [--gold GOLD.json] --out SCHEME-CHECK.json
   ```

   The model walks WAG's key (`scheme-key.yml`) and names the scheme it reaches; a claim whose converged scheme is not
   in the family reached goes to the reviewer.

**Scoring one pass against a gold** (the calibration kit on 13292):

```
python3 -I ../kialo-batch2/agreement.py RUN/annotations/N.json ../kialo-batch2/gold.json
```

## Tests

- **`test_routes.py`** checks that:
  - both kits carry the API's prompts unchanged, and pin each prompt by its digest; a kit is not built over an old
    one;
  - a reply is bound to the kit it answered: replies of a kit are refused for prompts made again, and a reply with no
    kit is refused unless the file says so;
  - each reply records its source, and an object quoted in a user's turn is not taken;
  - the importer refuses duplicates, ambiguous answers and replies without `instances`;
  - the relay serves a reply only for the prompts it answered, refuses a reply edited after import, and serves a
    reviewer's own reading and its review from one profile;
  - the lexicon chain is bound to one discussion: a task for another discussion's prompts, a reply to another task,
    a folder changed after its task, an atom with a trailing newline and a gloss aimed at a model are refused, and a
    lexicon is frozen only after its check;
  - a fenced reply of the API route is read; the lexicon pass starts from the case record's atoms only; the
    adjudication may correct the case record;
  - the alignment aligns every proposed atom once, to an atom with its English;
  - end to end, gold v1's own records, sent through the Markdown route and replayed, agree with the gold on every
    field.
- **`test_converge.py`** checks each rule of step 5 and 6 on gold v1's records and on the reviews' own cases.
- **`test_ask_check.py`** checks that the key reaches every scheme of `walton.yml`, and that a reply's path and
  scheme are checked and scored.

## How the routes differ

- In a chat, the system prompt arrives as user messages, several claims share a message, and the model sees its
  earlier answers.
- The API's independent first pass withholds earlier answers.

Each reply records its route and source, and the calibration kit measures what the route costs.
