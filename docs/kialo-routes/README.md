# The three annotation routes (docs/kialo-protocol.md, K28)

A model can annotate a dataset by any of three routes. All three give it the same text and read its replies the
same way.

**API.** `wag-llm annotate --models PROFILES --dataset D --independent-first-pass --answer-once --out RUN` calls the
model for each claim (`docs/llm.md`).

**Package**, for an agent that reads and writes files.
- Make the prompts: `wag-llm prompts --dataset D --out prompts.json`.
- Build the kits: `python3 -I kits.py prompts.json OUT`. This makes `OUT/package/` and `OUT/package.zip`: `SYSTEM.md`,
  one file per claim, and a `replies/` folder to fill.
- **A kit is built into a new, empty folder**, through a staging folder, and `OUT` must not hold anything. So no file
  of an earlier kit (an item, a reply) is ever shipped with it.
- **Each manifest pins every file and every claim's prompt** by sha256 (`prompt_sha256`).

**Markdown**, for a chat service. The same `kits.py` writes `OUT/markdown/`:
- the system prompt in parts sized for a chat window;
- then the claims in parts, each claim's prompt unchanged.

**Back from the package or the chat.**
1. **Read the replies into one file:**

   ```
   python3 -I import_replies.py prompts.json replies.json --name N --model M --provider P --route package|markdown [--pass PASS] SOURCES...
   ```

   **A source** is one of:
   - a package's `replies/` folder;
   - a chat service's export (JSON), of which only the assistant's turns are read;
   - a saved page of the chat.

   **A reply is taken only when:**
   - it is one JSON object with a `kialo_claim_id` and an `instances` list;
   - no member is given twice (Go refuses those, and Python's reader would hide them);
   - it is not a block of the outgoing kit (a claim's item, the worked example).

   **A claim answered twice:**
   - the same way, keeps one reply;
   - differently, is refused as ambiguous.

   **Each reply is kept as its raw text,** with its sha256. It is bound to the dataset, the system prompt's sha256 and
   its claim's prompt's sha256. It is "imported", not yet validated.
2. Replay them: run `wag-llm annotate` with the profile below. `relay.py` serves each stored reply as the model's
   answer:

   ```
   [{"name": "N", "provider": "command", "model": "M", "command": ["python3", "-I", "relay.py", "replies.json"]}]
   ```

   So the replies of every route go through the same parser and checks, and end in the same run folder.

   The relay refuses a request whose system prompt or claim prompt differs from the ones the reply answered. A
   changed instrument or claim is never answered with an old reply.

## Converging a discussion with models only (K11 to K27; D142, amended; D143)

No person has a task in the pilot (D143). Each step runs by any route: the API, a package, or Markdown parts.

1. **The lexicon** (K12). Three tasks, each by a model of a different provider, none of which codes the discussion's
   claims:

   ```
   wag-llm prompts --dataset D --out prompts.json
   python3 -I tasks.py lexicon D prompts.json --out lexicon-task.json
   wag-llm ask --model SPEC --prompts lexicon-task.json --out ask-lexicon       # the API route; or kits.py and import_replies.py
   python3 -I lexicon.py ask-lexicon/replies/NAME.json D --out D/lexicon.json
   python3 -I tasks.py lexicon-check D prompts.json --lexicon D/lexicon.json --out check-task.json
   ```

   - **The check** runs by another model, then `tasks.py lexicon-adjudicate … --check CHECK.json` if its verdict is
     "revise".
   - `lexicon.py` writes the adjudicated lexicon. It refuses one that drops a case-record atom or misspells an atom.
   - **The lexicon is then frozen,** and the prompts made again: `wag-llm prompts` reads `lexicon.json`.
2. **The passes.** The drafter, and at least three other providers, annotate every claim independently, in one run:

   ```
   wag-llm annotate --models profiles.json --reviewer R --dataset D --independent-first-pass --answer-once --out RUN
   ```

   - **Package and Markdown passes** enter the run as relay profiles (above), with their replies imported first.
   - **The reviewer** is a model of a provider that annotated nothing. It reads the whole records wherever the passes
     differ (scheme, premises, bindings, target, instances), and decides each field or writes the adjudicated
     record.
   - **A reviewer by a package or a chat:**
     1. Create the run with the reviewer as a relay profile, and `--no-review`.
     2. Export its prompts: `wag-llm prompts --review RUN --out review-prompts.json`. These are the very requests
        the API's reviewer would get.
     3. Build the kits, have the reviewer answer, and read the replies back with `import_replies.py`.
     4. Continue the run without `--no-review`: the relay serves each review.
3. **Convergence:**

   ```
   python3 -I converge.py RUN --drafter NAME --provider RELAY_NAME=PROVIDER … --out CONVERGED
   ```

   - It gives each of the six voted fields its status: consensus, adjudicated by the model, unresolved, or not
     voted.
   - It writes the converged records, the status of every field, and a report.
4. **Calibration** (K26). The same steps on the calibration kit (13292), with `converge.py … --gold
   ../kialo-batch2/gold.json`, measure each status's error against the gold, field by field, before a bound is
   registered.

**Scoring against a gold** (the calibration kit on 13292):

```
python3 -I ../kialo-batch2/agreement.py RUN/annotations/N.json ../kialo-batch2/gold.json
```

**Tests.** `python3 -I test_routes.py` checks that:
- both kits carry the API's prompts unchanged, and pin each prompt by its digest;
- a kit is not built over an old one (the external findings' E2);
- the outgoing kit read back as a chat gives no reply (E1);
- the importer refuses duplicates, ambiguous answers and replies without `instances`, and reads an export's
  assistant turns only;
- the relay serves a reply only for the prompts it answered;
- the lexicon pass's task, kit, replies and `lexicon.py` work, and a lexicon that drops a case-record atom or
  misspells an atom is refused;
- `converge.py` gives consensus, adjudication and unresolved fields as stated, and renumbers a target whose record
  came from another pass;
- a review made from the exported review prompts, by the package route, is the run's review, and `converge.py`
  takes its record;
- end to end, gold v1's own records, sent through the Markdown route and replayed, agree with the gold on every
  field.

**How the routes differ.**
- In a chat, the system prompt arrives as user messages, several claims share a message, and the model sees its
  earlier answers.
- The API's independent first pass withholds earlier answers.

The calibration kit measures what this costs.
