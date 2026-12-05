# The three annotation routes (docs/kialo-protocol.md, K28)

A model can annotate a dataset by any of three routes. All three give it the same text and read its replies the
same way.

**API.** `wag-llm annotate --models PROFILES --dataset D --independent-first-pass --answer-once --out RUN` calls the
model for each claim (`docs/llm.md`).

**Package**, for an agent that reads and writes files.
- Make the prompts: `wag-llm prompts --dataset D --out prompts.json`.
- Build the kits: `python3 -I kits.py prompts.json OUT`. This makes `OUT/package/` and `OUT/package.zip`: `SYSTEM.md`,
  one file per claim, and a `replies/` folder to fill.

**Markdown**, for a chat service. The same `kits.py` writes `OUT/markdown/`:
- the system prompt in parts sized for a chat window;
- then the claims in parts, each claim's prompt unchanged.

**Back from the package or the chat.**
1. Read the replies into one file: `python3 -I import_replies.py prompts.json replies.json --name N --model M --provider P
   SOURCES...`. A source is a package's `replies/` folder or a saved chat.
2. Replay them: run `wag-llm annotate` with the profile below. `relay.py` serves each stored reply as the model's
   answer:

   ```
   [{"name": "N", "provider": "command", "model": "M", "command": ["python3", "-I", "relay.py", "replies.json"]}]
   ```

   So the replies of every route go through the same parser and checks, and end in the same run folder.

**Scoring against a gold** (the calibration kit on 13292):

```
python3 -I ../kialo-batch2/agreement.py RUN/annotations/N.json ../kialo-batch2/gold.json
```

**Tests.** `python3 -I test_routes.py` checks that:
- both kits carry the API's prompts unchanged;
- the importer and the relay work as stated;
- end to end, gold v1's own records, sent through the Markdown route and replayed, agree with the gold on every
  field.

**How the routes differ.**
- In a chat, the system prompt arrives as user messages, several claims share a message, and the model sees its
  earlier answers.
- The API's independent first pass withholds earlier answers.

The calibration kit measures what this costs.
