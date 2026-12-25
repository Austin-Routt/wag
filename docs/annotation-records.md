# Annotation records, format 2: the identity contract

Status: decided on 2026-11-24 (D092, under the standing rule of 2026-11-22), from the independent
reviews of 2026-11-24 and the developer's assessment of them (wag-workspace
`verify/r-review-2026-11-24/ASSESSMENT-2.md`: "identity before the first gold draft"). It is stage 2's
identity contract (plan §0): the first gold (D086) is drafted in this format, so that the owner's
verification refers to objects that stay the same.

Format 1 is the batch-2 format of 2026-10-13 (`kialo-batch2/guidelines.md` §4 and §5, until this
contract). Its files stay readable: `annotator-A.json`, `annotator-B.json`, the gold as it was before
this contract (`kialo-batch2/gold-format1.json`, WAG 96c3c5a) and the annotation files of runs made
before. They are checked by the format-1 rules and scored by the same method as before, against
today's gold: a file identical to the format-1 gold scores 0.94 on scheme, 0.88 on instances and 0.96
on target_formula against the gold D039 recoded. Checking an old file against a later `walton.yml`
says nothing about it, so a check of the format-1 gold that
depends on the formulas holds only while `walton.yml` is the one it was made with (WAG 96c3c5a's);
agreement with it does not depend on `walton.yml`.

What format 2 adds, and why:

| What | Why (the reviews of 2026-11-24) |
|---|---|
| An id for every argument instance, which edits do not change | A target must name the inference it challenges, not only the claim; one claim can hold several inferences, and an instance can become secondary |
| Exact targets: claim, instance, part and the formula itself | A claim ID and a part do not say which premise of which inference is attacked |
| The case record: its contexts, its actors, its actions and who performs each, with aliases | Who performs an action comes from a mapping, not from the action's name (D063, D091); an answer must stay in its target's context and agent |
| Four kinds of missing value kept apart | Unknown, absent, not applicable and false must not collapse into one null; a derived value is not stored |
| Revisions: the inputs a file was checked against, and an item's revision for its verification | Stable ids survive edits; revisions say which content was checked or verified |
| Agreement on the exact target, the question, the bindings and all instances | Agreement on eight coarse fields does not measure them |

## 1. The files of a dataset

| File | What | Format |
|---|---|---|
| `items.json` | The claims, with their Kialo context | unchanged |
| `guidelines.md` | What annotators are told; §4 gives the output format | format 2 since 2026-11-24 |
| `lexicon.json` | The shared atoms, each with its English | unchanged |
| `case.json` | The case record (§3): given to annotators with the lexicon | new, `wag-case/1` |
| `gold.json` | The adjudicated annotation | format 2 since 2026-11-24 |
| `dataset.json` | The manifest: names the files, and `format`, the format the guidelines ask for | `format` new |

A dataset's format is its manifest's `format`: `wag-annotation/2`, or `wag-annotation/1` for a dataset
whose own guidelines ask for format 1. A manifest that says nothing means its gold's format, or format
2 (the built-in guidelines') for a dataset without a gold. A gold in another format than the one its
manifest names is refused when the dataset is read. A run records the
format it was made in (`run.json`, `settings.format`); a run made before this contract has none and is
format 1, so its annotations are checked as they were made.

`items.json` is read whole before any rule reads it (since the external review of exchange 3, F5;
cases SC1-SC16 in `docs/d086-first-gold.md` §6): its `items` are a list of objects, each with a
`kialo_claim_id` (a text, not blank, used once) and a `text` (a text); a claim's context,
`kialo_parents`, `ancestors`, `siblings` and `children`, is lists where given and not null; and each
entry of `kialo_parents` is an object with a text `claim_id` and `relation`, which R7 reads. Any
other shape is refused with its claim and field named, by `validate.py` and when Go reads the
dataset. Both read its names as written, the context's (R7 and R19 alike) and the items' (since
2026-11-28, cases SC11-SC14: Go read `items`, `kialo_claim_id` and `text` in any case, and `null`
and `{}` as no items, and its R19 read a context entry's `claim_id` in any case), and both refuse
two spellings of `items`, `discussion`, `kialo_claim_id` or `text` in one object, the spellings Go's
`strings.EqualFold` matches (any case, the Kelvin sign as k and ſ as s; ß is not ss). Both read its
JSON as Go reads it (SC15, SC16): UTF-8, no member given twice in one object, no NaN or Infinity, a
number of any length, a lone surrogate escape read as U+FFFD (so two ids that differ only there are
one id given twice); an id is blank when Go's `strings.TrimSpace` leaves nothing of it (U+00A0 or
U+3000 alone is blank, U+001C is not), and is otherwise used as written (`" 13292.1"` and
`"13292.1"` are two ids); nesting deeper than Go reads, 10,000 levels, is refused by both, and
`validate.py` reads to that depth in any Python, whose own C reader stops short of it (an `items.json`
is five deep); a character outside the strings that is not ASCII, which JSON has none of, is refused
by both on any Python (SC21: Python 3.11 and 3.12's pure-Python reader, which reads past the C one's
depth, read `1٢` as 12), and the text is read once from left to right (SC22). The discussion names its
thesis by `thesis_claim_id`, read as written, a text, two spellings refused, the discussion an object
where given (SC17, SC18); both tools find the thesis by that name, and both refuse a claim whose
`kialo_parents` is `[]` other than the thesis named, and a thesis named that gives a Kialo parent (SC19),
so that the claim `validate.py`'s rules once found by its `[]` is the one named. `validate.py`, which
reads only batches made from Kialo, refuses an `items.json` whose discussion names no thesis (SC20); Go
reads a dataset that names none (one not made from Kialo, as EthiX's, gives no `kialo_parents` either)
with no claim known to be the thesis, so R16's thesis rule is not checked there. Since 2026-11-28 (the
independent check of L and K2): Go read `thesis_claim_id` through a struct, in any case, the last of two
spellings read, and made no check of R16's thesis rule without it. An entry of `ancestors`, `siblings`
or `children` that is not a claim (an object with a text `claim_id`) is skipped and the others kept
(R19, case CT16). `validate.py` also refuses a claim whose `kialo_parents` is absent or null: it reads
only batches made from Kialo, whose every claim gives its parents (the thesis `[]`; until batch M it
found the thesis by that empty list, W2 of the check of M); Go reads such a claim as having no Kialo parent, as a
dataset not made from Kialo has none, and its R7 then reports a claim other than the thesis whose
record names a Kialo parent that `items.json` does not give (SC14). `dataset.json`, which only Go
reads, keeps its lone spellings (`TestALoneSpellingLoads`).

An annotation file (the gold, an annotator's) is read so too (cases AN1 and AN2, since 2026-11-28): Go
reads its `items` and `format` by their names as written (a lone `Items` is no items; a struct read it as
the items), two spellings refused; `validate.py` reads the file it checks, and `agreement.py` and
`to_wag.py` the files they are given, with the JSON reader the three share, `gojson.py` (beside them;
loaded by its path, without writing bytecode into the checkout, GJ1): its JSON as Go reads it, its items
by their name as written (null is none), each an object whose numbers are within float64's range (Go
decodes them as float64s and refuses `1e400` there, not in `items.json`; AN3), with a claim id Go's
`TrimSpace` leaves something of, given once; its format absent, null, `wag-annotation/1` or
`wag-annotation/2` (AN3, AN4); a refusal is one line naming the file, the gold's in `validate.py` too
(N5 of the check of M), and `to_wag.py`'s case record too (AN5b). The scripts are run on Python 3.12 and
3.13, as CI and the gate run them. Their limits, recorded and met by no file of the batch: on Python
3.11, a value nested deeper than about 1,000 levels stops `agreement.py`'s binding figures and
`validate.py`'s R16 message; on any version, a formula nested deeper than about 1,000 parentheses stops
their recursive readers of formulas, and `agreement.py --case` stops on an item nested deeper than about
1,000 levels (Go reads 10,000); and a format-1 record that lacks a field the format-1 rules read stops
`validate.py` with a traceback; `validate.py`'s check of the lexicon's atoms reads a formula as written, so a target
written with a space before its parenthesis is refused there, though R13 and R2 read it without spaces, as Go does (MG10). Format 1 is frozen (the format-1 gold and the pilot annotators' files); a
format-2 record is checked whole first (R16), and a format-2 file that has lost its format is refused in
one line (AN4b) (W2, W3 of the check of O). Ids and digests are read whole: Python's `$` also matches before a final
newline, so an instance id `13292.1#2\n` was one in `validate.py` and `agreement.py`, and a rounds
entry's `agreed_rev` ending in a newline was a digest in `verify_gold.py` (SC23).

The typing of predicate positions (which argument of a predicate is an agent and which an action,
§3) is `wag/data/annotation/positions.json`, until the catalogue types each scheme's variables
(plan §2).

## 2. An annotation file

```json
{"format": "wag-annotation/2", "annotator": "gold", "case": "kialo-13292",
 "inputs": {"items.json": "<sha256>", "lexicon.json": "<sha256>", "case.json": "<sha256>", "walton.yml": "<sha256>", …},
 "status": "development material (D086): no item is verified by a person",
 "items": [ … ]}
```

- `format` is required in format 2. A file without it, or with `wag-annotation/1`, is format 1.
- `case` names the case record the file's actors, actions and contexts refer to (its `id`). A run
  writes it in its annotation files when its dataset has a case record.
- `inputs` pins every input the gold was checked against, by the SHA-256 of their bytes: the
  dataset's `items.json`, `lexicon.json` and `case.json`; `walton.yml`, its `id-migrations.json` and
  `links.json`; `positions.json`; and the game's `schemes.json`, `critical_questions.json` and
  `edges.json`, which give the questions R2 reads. Required in a gold; a run's annotation files
  leave it out, because the run pins its inputs. A change to a pinned file is applied with the gold
  checked again and its pins updated in the same commit: `validate.py --repin` writes them when
  nothing but the pins is wrong.
- `history`, optional: the file's migrations, each with its date, by whom and what changed. A
  change to an item's coding is recorded in the item (`adjudication.recoded`). An entry written by
  the owner's verification (`verify_gold.py`, D086) also holds `verification_verdicts`: each verdict
  it applied or recorded, `{"item": "<claim>", "choice": "gold" | "none" | …, "at": "<the verdict's
  time, RFC 3339, UTC>", "item_rev": "<sha256>" | null}`, null only for a verdict other than *gold*
  given on a gold the script could not place, whose revision is unknown. A later import compares a
  verdict's time with these, so that an older verdict cannot undo a newer one
  ([d086-first-gold.md](d086-first-gold.md) §5).
- `items`: one per claim; a gold has every claim of `items.json`, in its order.

## 3. The case record (`case.json`)

```json
{"format": "wag-case/1", "id": "kialo-13292", "discussion": "13292",
 "thesis": {"claim": "13292.1", "kind": "policy", "action": "tax_meat"},
 "default_context": "present",
 "contexts": [{"id": "present", "text": "…"}],
 "actors": [{"id": "governments", "text": "…"}],
 "actions": [{"id": "tax_meat", "actor": "governments", "aliases": []}],
 "status": "…"}
```

- **Contexts.** The decision situations the discussion argues about. An instance is in its
  `context`, or in the case's `default_context` if it names none. A claim about another situation
  used as evidence (an analogy's source case) is an instance in the present context whose formulas
  name that case; a context of its own is for an argument made about another decision.
- **Actors.** Who can act in the case. Each is an atom of the lexicon.
- **Actions.** The actions the discussion deliberates, each with the one actor who would perform it.
  An action is an atom of the lexicon. `aliases` lists other atoms for the same action; no atom is
  the alias of two actions, both an action and an alias, or an actor's id and an action's or an
  alias (since 2026-11-25: an actor's id names the actor). What others would do in response
  (people switching to other protein) is a consequence, a state, not a declared action.
- **What an alias is for.** A file writes each action by one atom. Aliases let other vocabularies be
  read as the same action: who performs it (R14), whether a better means is another course (R9) and
  whether a cause is an action the case deliberates (R4) read an alias as its action, and so do
  agreement and the choice of claims to review (§11), where an action stands: in the binding of a
  variable in an action's place of the instance's scheme, and in a formula's places that
  `positions.json` types as an action's or, within an instance, that its scheme fills with an action
  variable (`sunk_costs(A,C)`'s A, which `positions.json` leaves untyped), so that a binding and the
  formulas it fills read alike. A goal or a consequence spelled like an alias keeps its name (since
  2026-11-25): read as the action, it would make an annotation that puts the action in a goal's place
  agree with one that names the goal. A reference is exact: a target's
  formula (R13), an answer's conclusion (R8) and a challenge's formula (R10) are written as the
  instance they refer to has them, so an alias there is refused.
- The thesis's action is a declared action; its actor is the agent the case deliberates for. The
  thesis is a claim of the dataset, and every actor, action and alias an atom of its lexicon
  (checked when the dataset is read, and by `validate.py`).
- **The thesis's kind** (since change 3, 2026-12-05; D140 (d)). `thesis.kind` is `policy`, `value` or
  `fact`; a thesis with no kind is a policy, as every case record before change 3 is.
  - `policy`: `{"claim", "kind": "policy", "action"}`. Its formula is `should_be_performed(<action>)`.
  - `value`: `{"claim", "kind": "value", "formula"}`, an evaluative predicate over atoms of the
    lexicon: `good(x)`, `bad(x)`, or a predicate that `contraries` pairs with its contrary.
  - `fact`: `{"claim", "kind": "fact", "formula"}`, a proposition over atoms of the lexicon.

  The thesis's `none` instance concludes that formula (R14). `contraries`, optional, lists pairs of
  predicates, `[["reliable", "unreliable"]]`; `good` and `bad` are contraries whether listed or not.
  Against an evaluation is its contrary or its negation, against a fact or a verdict its negation
  (D138, D140 (d)). Since D163 (the owner, 10 December 2026) the replay plays a discussion of value or fact
  as one of policy, with the thesis's formula as the game's claim; before, it marked their moves not played
  until the persuasion protocol (D087), which stays the research goal.
- **A dataset without a case record** (one made from a Kialo capture, say) is checked by the Go check
  without R14 and R15: there are no declared actors, actions or contexts to check against.
  (`validate.py`, batch 2's checker, needs one.) Its annotators are told
  so: they bind agents and actions to the atoms the claims name, and give no instance a context.

Typed positions (`positions.json`): `possible_bring_about(P,A)` puts an agent in its first place and
an action in its second; `should_be_performed(A)` an action in its only place; and so on for every
predicate of the practical and consequence schemes. The table was derived from `walton.yml` and
checked: no variable of any scheme is both an agent and an action.

## 4. An item

| Field | Required | What; when it is null |
|---|---|---|
| `kialo_claim_id` | yes | The claim |
| `literal` | yes | What the claim says (guidelines §2) |
| `instances` | yes, at least one | §5; exactly one is primary |
| `retired` | no (none) | Ids of the item's own instances removed from it; none is used again |
| `role` | yes | `kind`; `move` (optional: `side_effect`, `alternative_means`); `cq`, null exactly when `kind` is not `cq_answer`; `polarity`, `for` or `against`, null only for the thesis; `confidence` |
| `target` | yes | §6. `kialo_parent` and `kialo_relation` are the claim's first Kialo parent and its relation, as `items.json` has them; they and `actual` are null only for the thesis, which has no Kialo parent. A reply may give the thesis's whole target as `null`, as the guidelines' §4 says ("the thesis's polarity and target"): the run reads it, when it takes the reply, as these three nulls, which every record it writes holds; the reply is kept as it came (R16; the run-through of revision 3.1, F15). Any other claim's `null` target is refused. `other_kialo_parents` is there exactly when the claim has more than one Kialo parent (R7) |
| `evidence` | yes | `status`; `urls`, a list (empty when it cites none) |
| `challenges` | yes | §7 |
| `notes` | yes | `text`; `candidate_pattern`, null when it names none |
| `narrative_form` | no (not coded) | Since change 3 (D133): `story`, `anecdote`, `example` or `none`, the form the claim's own text takes (guidelines §6 item 5). Records before change 3, gold v1's among them, have none |
| `proposed_atoms` | no (none proposed) | Since change 3 (D142, as amended): an object from each atom the record uses that the lexicon lacks to its English; there only when not empty. An atom outside the lexicon that the item does not propose is refused, and so is a proposed atom the lexicon holds or one with no English. The adjudicator aligns them after all passes (`docs/kialo-routes/align.py`) |
| `adjudication` | in a gold | `changed_fields`, `reason`; `recoded`, each later change with its date, by whom and why |
| `verified` | no (not verified) | §9 |

`re_parented` is not recorded: it is derived (the actual target claim is not the Kialo parent), as
the tooling has computed it since 2026-11-24. A format-2 item that records it is refused (R16).
Fields this contract does not name are allowed and not read.

## 5. Instances

| Field | Required | What |
|---|---|---|
| `id` | yes | `<claim>#<n>`: the item's claim ID, `#`, and a positive number (no leading zero) |
| `primary` | yes | `true` for exactly one instance of the item, a lone instance too. An annotator's record lists it first, as `<claim>#1`; a gold keeps the ids its history gave them (R12) |
| `context` | no (the case's default) | A context of the case |
| `scheme` | yes | `walton_id`, `compendium` (null if none), `wag_id` (the core game's scheme, null if it has none; an extended game may still play the scheme: §10, R16), `fit`, `confidence`, `alternatives`; `description` optional |
| `bindings` | yes | Every variable of the scheme, each to an atom; in a fragment, a variable of formulas it does not state is `{"unstated": "<why>"}` |
| `premises` | yes | As in format 1: `role`, `formula`, `en`, `status`; `note` optional; `cite` when `status` is `inferred` (R19), and not needed otherwise |
| `conclusion` | yes | `formula` (null only for `other` when it concludes no formula, for `none` when the claim states no proposition, and for a fragment whose conclusion names a variable it leaves unstated: no formula can be written without it; a `none` instance otherwise concludes the claim's own statement, since 2026-11-29, D111), `en` |
| `comparison` | in `better_means` | `more surely`, `sooner` or `at lower cost` (R9) |
| `by` | no | `"the discussion"` on an instance that is not the claim's own but the argument the discussion needs for the claim (§13, D096); absent, the instance is the claim's |
| `label`, `note` | no | Free text |

**An id is the instance's, whatever happens to its text.** It is given when the instance is made: the
next number after every number the item has used, its retired ones included. An edit of the
instance (its scheme, bindings, formulas, English, fit or confidence) keeps its id; an instance that
is removed goes to the item's `retired`, and its number is not given again. Ids are the annotator's
own: annotator A's `13292.104#1` and the gold's need not be the same instance. A target refers to an
instance of the same file. A target in a claim whose annotation the annotator cannot see (one not
annotated yet, or any earlier one in an independent first pass) names its primary instance
`<claim>#1`, by the rule that an annotator's record numbers its primary instance `#1`; another
instance of it is `{"unresolved": why}`.

**Primary first, and ids that stay** (the D047 review of change 6, round 1, its fault 13 on the
guidelines, 25 December 2026). The two rules meet only where an edit makes another instance of a
record primary: its ids stay, so its primary is no longer `#1`. Primary-first numbering is the rule
of an annotator's new record (R12); a gold's ids follow its history, and R12 exempts it (nine of
the batch-2 gold's items have a primary other than `#1`). No flow of change 6 makes such an edit:
`recode_c6.py` renames and adds formulas in place and gives its readings by instance id, and the
annotation pipeline never edits a record (one call per claim). Nor does anything find an instance
by its number alone: `validate.py` and `to_wag.py` match exact ids within one file, `converge.py`
reads `<claim>#1` as the primary only where the pass's own record is not known, else that record's
`primary` flag, and then requires the instance to hold the target's part and formula (§14), and
the scores compare targets by their structure (the primary, or a secondary instance's scheme and
conclusion).

## 6. Targets

```json
"target": {"kialo_parent": "13292.13", "kialo_relation": "pro",
           "actual": {"claim": "13292.1", "instance": "13292.1#2", "part": "exception",
                      "formula": "realize_more_effectively(governments,environmental_harm_from_meat_reduced,tax_meat)"}}
```

- `claim`: the claim targeted, any claim of the discussion (guidelines §2 item 5).
- `instance`: the id of an instance of that claim, in the same file; any of its instances, the
  secondary ones included.
- `part`: `premise` (a premise or an assumption), `exception`, `conclusion` or `inference`.
- `formula`: exactly a formula of that instance in that part, written as the instance has it: one of
  its premises or assumptions, one of its exceptions, or its conclusion. Null exactly when the part
  is `inference`, which has none.
- When the annotator cannot tell which instance, part or formula is meant, the field is
  `{"unresolved": "<why>"}`. An unresolved target is development material: it is kept, it is not
  scored on the fields it leaves open (§10), and a verified item has none (§9).
- `other_kialo_parents` is there only when the claim has more than one Kialo parent (R7). Each entry
  has the further parent's `claim_id` and `relation` (`pro` or `con`) as `items.json` gives them, and
  may give what the claim does there: its `role`, `cq` and `polarity`, and its target in that parent.
  An entry that names a part (`premise`, `exception`, `conclusion`) names its `instance` and `formula`
  the same way as `actual` does. A release keeps an entry whose exact target cannot be resolved, or
  whose claim is held back, as its `claim_id` and `relation` (with the `role`, `cq` and `polarity`
  it gives), the exact target dropped and listed for review; its record is released on `actual`
  (D162, since 2026-12-09). The guidelines state this where the annotator reads it (§4, since
  2026-11-29, D118).
- **Accepted readings (a gold only; since 2026-11-29, D115).** Where a gold judges a second target as
  reasonable as its own, it lists it in `target.accepted`: a list of targets named as `actual` is
  (`claim`, `instance`, `part`, `formula`), each with `cq`, the question that the reading answers (or
  null), and `why`, the reading in words. The replay plays `actual`; agreement counts a target that
  matches an accepted one as matching `actual`, and then compares the question with that reading's
  (§11). An annotator's file has no `accepted`: an annotator gives one target, or marks it
  unresolved.

## 7. Challenges

Each challenge (guidelines §2 item 7) names the instance it is about, by its `instance` id, and a
formula of that instance: `{"cq": "33.2 CQ1", "wag_cq": "CQ:likelihood", "type": "likelihood",
"instance": "13292.7#1", "formula": "brings_about(tax_meat,food_less_affordable_for_poor)"}`. The instance is
one of the claim's own, or the instance its target names. `cq` is null when the book prints no
question for it (a type of challenge of WAG's own: "no printed CQ"), `wag_cq` when the game has no
such question; `formula` is null when the challenge is about the instance as a whole (its
circumstances, say), and it then names the claim's primary instance unless it says otherwise.

## 8. Missing values: four kinds, kept apart

| Kind | Written as | Where |
|---|---|---|
| Not applicable | `null` | Only where §4–§7 say: `role.cq` when the role is not `cq_answer`; the thesis's `polarity`, `kialo_parent`, `kialo_relation` and `actual`; the formula of an `inference` target, or of a challenge about a whole instance; a challenge's `cq` when the book prints no question for it, and its `wag_cq` when the game has none; `compendium`, `wag_id` and `candidate_pattern` when there are none; the conclusion formula of `other` when it concludes no formula, of `none` when the claim states no proposition (D111), and of a fragment whose conclusion names a variable it leaves unstated (the absence is recorded once, in that variable's `{"unstated"}`) |
| Unknown | `{"unresolved": "<why>"}` | A target's `instance`, `part` or `formula` |
| Absent | `{"unstated": "<why>"}` | A fragment's binding of a variable of formulas it does not state; and `urls: []`, an empty list, when a claim cites nothing |
| False | `false` | Only a real yes or no: `primary` |

A field the format requires is never left out to mean any of these. A derived value (re-parenting) is
not stored.

## 9. Revisions and verification

- An **input's revision** is the SHA-256 of its bytes; a gold pins its inputs (§2).
- A **claim's text revision** is the SHA-256 of its text in `items.json`. The gold pins `items.json`
  as a whole; when the pin changes, the items whose text changed are found by comparing their texts,
  and a verification records the text it was made on.
- An **item's revision**, `item_rev`, is the SHA-256 of the item without its `adjudication` and
  `verified` fields, in canonical JSON (keys sorted, no spaces, UTF-8; `validate.py`'s `item_rev`).
- `verified`, when present, records a person's verification (D045, D086): `{"by": "owner", "date":
  "YYYY-MM-DD", "item_rev": "<sha256>", "text_sha256": "<sha256>"}`. `by` is `owner`, who verifies
  the first gold (D086). It holds only while the item's revision and the claim's text are the ones
  verified: any later change to either makes the verification stale, and the check says so. A
  verified item has no unresolved value. An item made by models and not verified by a person is
  never called verified (D045, D145).
- **Gold v1, the project reference** (D086 as amended, D145). Batch 2's 50 records are project
  reference v1: made by models, adopted by the owner under D086 as amended, every item read whole by
  a model other than its drafter, and one item, 13292.218, verified by the owner (`verified`). It is
  the pilot's development reference, scored against within its scope (the six fields D137 votes on,
  and the records the validators check); it is not an external benchmark.

## 10. The rules

`validate.py` checks a format-2 file with these rules, R12 to R22, R24 and R25 (and R23 when asked; R26 it reports, and refuses when asked), besides R2, R4 and R7–R11 (R1 is format 1's; R3,
R5 and R6 of the adjudication are coding conventions, not checks, and R13 replaces R5's
primary-only targets). The field contract (R16) is checked first: a malformed item is reported once,
never as a traceback, and no other item's rule reads it as a target. The Go check
(`annotate.Collection.CheckIn`, given the annotator's own annotations) reports the problems of the
rules marked Go on each annotator's annotations, in the claim's view and the report's counts (a
reviewer's adjudications are not checked); it refuses nothing (a reply that cannot be read is what a
run refuses). A target whose claim the annotator has not annotated cannot be looked up, and is not
reported, nor is one whose record breaks the field contract (as `validate.py` does not read it).

Since 2026-12-03 the Go check is `validate.py`'s check of an annotator's record: it checks the field
contract first, with `validate.py`'s messages, and reports a malformed record with them alone; and
besides the rules below, R22 among them since revision 3.1, it checks R2 (a role's question and a challenge's), R4,
R7, R8, R9, R10 and R11, that every atom is the lexicon's or proposed in its record (since change 3: "atom X is neither in the lexicon nor proposed"), and that a challenge names a question of the game. On a record
that keeps the contract, some of its messages are worded otherwise. Before, a run's report counted as
valid answers that `validate.py` refuses (the review of 3 December 2026, §5: an atom the lexicon
lacks, a question R2 refuses, a note without its candidate pattern). `TestCheckInAgreesWithValidatePy`
plants defects in the gold, read as an annotator's file, and runs both on each: they refuse the same
claims, with the same messages for the field contract and the rules ported that day, R22's word for word since
revision 3.1, R24's and R25's since round 3 of change 6's D047 review, and R26's since change 6 (a) after that round,
when both are asked for it; on a file checked without asking for it, what `validate.py` reports is what the Go check
asked for would refuse, word for word (`validator_parity_test.go`). What is
`validate.py`'s alone: a gold's own rules (its pins, adjudications and accepted readings' targets,
R17 and R21); an old `walton.yml` id read as its new one (`id-migrations.json`; the Go check says it
is not a scheme of `walton.yml`); and R20's rules that read the whole file, which the Go check reads
once the annotator has annotated every claim of the dataset (a run's report), not while the run is
under way. Each rule reads only its own files: on a dataset without a lexicon the atoms are not
checked, and R10 and R2 still are (the independent review of the same day, finding 7). A fragment that
leaves variables unstated states some of its scheme's formulas, read as a set, as `validate.py`
reads them: one stated twice is no error (finding 5). Two of `validate.py`'s messages cannot be
matched word for word, since Go reads a record's JSON into maps of numbers: it writes a number `1.0`
as `1`, and an object's keys in sorted order, not in the file's (finding 6).

| Rule | It checks | Go |
|---|---|---|
| R12 | Every instance has an id `<claim>#<n>` of its own claim, unique in the item and not retired (a retired id is the item's own); an annotator's record (one with no `adjudication`) lists its primary instance first, as `<claim>#1` | yes |
| R13 | A target, and each `other_kialo_parents` entry that names a part (any part, the inference included), names an instance of its claim, and a formula of that instance in that part; a format-1 target names the primary instance's | yes |
| R14 | An agent position is bound to an actor of the case, an action position to an action or an alias of one, and every action of an instance with an agent is its agent's; and the thesis's primary instance concludes `should_be_performed` of the case's thesis action (the guidelines §4; the Go check since 2026-11-29, D111). Since change 3 (D140 (d)): by the thesis's kind, the case record's formula for a thesis of value or fact (§3), whose atoms are the lexicon's, and a value's predicate `good`, `bad` or one `contraries` declares. Since revision 3.1, each kind's formula (the reviews of revision 3: A E11, B change-3 E2): a value's evaluates no action of the case, nor an alias of one; a fact's is no verdict on an action, so not `should_be_performed`, negated or not, whatever its argument, and it is an atom, or a predicate applied to atoms with no empty argument, negated or not. A negated evaluation is a fact | yes (with a case record); the thesis's kind and formula when it reads the case record, which it then refuses |
| R15 | An instance's context is one of the case's, and a claim's primary instance is in its target instance's context | yes (with a case record) |
| R16 | Every field of §4–§8, each of its type; nulls only where §8 allows them, markers only where it allows them; no `re_parented`; `kialo_parent` and `kialo_relation` as `items.json` has them (the thesis's `null` target of a reply is read as its three nulls, §4); a gold names its case and pins every input it is checked against. Since change 3: `narrative_form`, where given, is one of `story`, `anecdote`, `example` and `none` (never null); `proposed_atoms`, where given, is a non-empty object from snake_case atoms (`\Z`) the lexicon lacks to a non-blank English | yes, since 2026-12-03, but a gold's case and pins (before, in part); an instance's `wag_id` is the core game's scheme for its scheme, or null when the core game has none (an extended game may still play it, §10) |
| R17 | A `verified` item's revision and its claim's text are the ones verified, `by` is the owner, and it has no unresolved value | no |
| R18 | An instance whose fit is `explicit` has every premise-role formula (`role: premise`) explicit; an assumption or exception may be supplied (guidelines §5 item 6; since D086 round 1's draft 2, 2026-11-27). The guidelines also ask that the text state the conclusion (since 2026-12-03, D135): that is the annotator's reading, which no check reads | yes |
| R19 | An inferred premise cites (`cite`) another claim of the discussion, the one that says it: a claim `items.json` lists, of the batch or of a claim's context (its parents, ancestors, siblings and children) (guidelines §2 item 3; since the same draft; the context's claims since the independent review of that draft) | yes, since 2026-11-28 (the output format, guidelines §4, has `cite`; ChatGPT's patch 02 of exchange 2): the citation's type, that it names another claim, and that the dataset lists it; with no dataset, the first two |
| R20 | An instance by the discussion (§13, D096) is not primary; its fit is `reconstructed`; no premise of it is `explicit`, and at least one is `inferred` (cited, R19); it concludes the statement of the claim it is recorded at (that claim's primary conclusion) or its negation, or, for an evaluation, its declared contrary (since change 3, D140 (d)); another item of the batch targets it (its own claim's target does not count). A premise of another instance that cites the claim it is recorded at may not take a formula that only the discussion's instance has: the reconstruction is not a claim, and cannot be cited (since D086 round 1's draft 3, 2026-11-27) | yes, since 2026-12-03 (before: not primary, fit, no explicit premise, the conclusion); the rules that read the whole file once every claim is annotated |
| R21 | In a gold, the English (`en`) of a formula that is one positive predicate over atoms of the lexicon, with a template in `walton.yml`, is that template filled with the atoms' lexicon texts, each in single quotes (guidelines §4: the English uses the `language` templates). A negation, a nested formula and a bare proposition are not checked, nor a file that is not a gold (since 2026-11-28: a template changed after a proposal's application, with the gold's English left as it was, passed every check once re-pinned) | no: the Go check reads no English |
| R22 | An attack concludes against its target (D138, D147; since revision 3.1, the reviews of revision 3: A E11, B change-3 E1). A claim against its target (polarity `against`; not a proposal of another course, an amended action or a backing) at a conclusion or a premise of its target's instance (`actual`) has a primary instance that concludes that formula's negation or, of an evaluation, its contrary, as R20 reads one. A bare assertion (`none`) at a premise concludes its own statement, never the formula it attacks; at a conclusion it concludes the negation, as any attack does. A claim at an exception is R8's, and so is an answer scheme, which R11 places at an exception; a target R13 refuses is reported there, so each defect is reported once | yes, since revision 3.1, with `validate.py`'s messages |
| R23 | An item with an `other` instance names its pattern in `notes.candidate_pattern`, a candidate's id where one fits, else a short name: material for finding new schemes (the guidelines' version 5, §7, R5.5; change 5, D172). It is asked for (`validate.py --named-other`), not checked by default: records made before version 5, the gold among them, were not held to it | no |
| R24 | A conclusion of the rule family is about one case (guidelines §3.2; D024, D058; proposal D186 #3 and X4; since round 3 of change 6's D047 review). `exception_to_rule`'s S is its conclusion for its current case C2, and the established rule's C, which the bridge from an exceptional case ties to its case X by `case_of(C,X)` (OC19), the conclusion about X: across the file, no conclusion is bound for two cases, so an S used again for another current case, or crossed with the one another case's instance binds, is refused at each instance that binds it. No formula of `exception_to_rule` names C2 with S, so what the bindings do not show is not refused: an established rule, which names no case, that concludes a precedent's S, and two cases whose conclusions are crossed with nothing else binding either | yes, with `validate.py`'s messages; a record annotated later is refused when it is checked |
| R25 | Popular opinion's reason has its parent in the record (D011; proposal D186; the guidelines §8 item 6; since the same round). The premise `reason_in_favor(A)` of `bridge_from_popular_opinion`, whatever its status, and a premise or assumption `reason_in_favor(A)` of any other instance that is `supplied`, is the conclusion of a secondary `popular_opinion` instance of the same record, for the same A: `popular_opinion` is the one scheme of `walton.yml` that concludes it, and the bridge is never counted beside the reason it bridges. Which instance the premise's note names is free text, which no rule reads | yes, with `validate.py`'s messages |
| R26 | A backing or an amendment takes no generic step over its own argument (D138; the guidelines §6 item 3 and §8, R6.1; since change 6 (a) after round 3 of its D047 review). A record whose role is `premise_backing` or `action_amendment`, of either polarity, or a `cq_answer` for a premise or an assumption of its target (part `premise`, polarity `for`), has no primary instance that is a generic step, `defeasible_modus_ponens` or `other`, taking as a premise (role `premise`: `defeasible_modus_ponens`'s ground, never its conditional) the conclusion of another instance of the record with a scheme of its own (not `defeasible_modus_ponens`, `other` or `none`): its own argument is its primary instance. Each such record is named once, with both instances. An attack takes its step (D138), and so does a defence at an exception (R8). Records made before the check, the releases among them, were not held to it, so `validate.py` reports it (`REPORTED`) and passes the file; with `--d138-steps` it refuses it | when asked for (`Collection.D138Steps`), with `validate.py`'s message: every finding of the Go check is a problem, so it has none to report |

Rules that change in format 2:
- **R4** (D039): a step whose cause is only proposed or possible is `cause_to_effect_modal`. Format 2
  checks it by the record, not by a premise's status: a `cause_to_effect` whose cause is an action
  the case deliberates (which has not occurred), or the effect a modal step of the same claim says
  only may occur, is refused. Format 1 keeps the rule of the N8 note.
- **R7**: `other_kialo_parents` is there exactly when the claim has more than one Kialo parent, and
  the parents, each with its relation, are `items.json`'s, in any order, each as often as it has it:
  the source's pro or con, not the interpreted polarity (`role.polarity`), which may differ (since
  2026-11-25, after an external review). Each claim id and relation is a string (R16). The Go check
  reads them as `validate.py` does since 2026-11-26 (an independent check found it took a number for
  a claim id and did not check when the list is recorded).
- **R9**: A2 is another action than A as the case maps them, so an alias of A is not another course;
  the goal premise compared is the targeted instance's.
- **R10**: a challenge names an instance, its own or its target's, and a formula of that instance.
- **R2** (since step C5.2, 2026-11-27): a challenge's `wag_cq` is checked as a role's `cq` is. Where the game asks
  questions at its formula (at a premise or an exception, those whose pattern has its predicate; at the
  conclusion, those asked there), it names one of them, and a null is refused. Where the game asks none
  there, it names a question the game asks of the scheme at a formula of the game's own form, one
  `walton.yml`'s scheme lacks (analogy's `relevant_differences`), not one asked at another formula of the
  scheme, at its conclusion or of the whole argument; and none when the game asks the scheme none.
- **R16** (since step C5.2): an instance's `wag_id` is the core game's scheme for its `walton.yml` scheme, as the
  pinned `schemes.json` maps them, or null when the core game has none. The core game's `schemes.json` holds its 17
  schemes, so `wag_id` names one of them or nothing. A null does not mean that the game cannot play the scheme: a
  game made with the extended schemes (`docs/game-rules.md` §9; the replay, `to_wag.py`, asks for them) plays each
  `walton.yml` scheme the core game lacks as `AS:<walton_id>`, but for those the extended layer leaves out, each
  with its reason (`wag/data/nascq/extended/nascq.json`, `excluded`: a ground formula that every instance would
  share, `pop_scheme`'s two conclusions, and `credible_source`, a `core.yml` id kept for games recorded before
  2026-10-13), which neither layer plays. No field records the extended layer's scheme: it is `AS:` and the
  `walton_id`.

## 11. Agreement

Agreement (`agreement.py`; the Go measure, `annotate.Agree`) compares, besides the eight fields of
format 1 (scheme, fit, role, polarity, target claim, target part, re-parenting, evidence):

| Field | Value compared |
|---|---|
| `cq` | The question answered (`role.cq`), or none |
| `target_instance` | Which inference of which claim the claim targets: the target claim with `primary`, or with `secondary:` and that instance's scheme and conclusion, read in the annotator's own file (ids are the annotator's own), so that two targets of different claims disagree even when each is its claim's primary inference (since 2026-11-26; before, the slot alone was compared, and 13292.29's two readings agreed). It measures the targeting decision, not how the target claim itself is coded, which its own fields measure: a different coding of a claim's primary instance does not spread to the claims that target it. A secondary target is named by that instance's scheme and conclusion, so a different coding of it does show in the claims that target it. A format-1 target is its claim's primary instance |
| `target_instance_v2` | `target_instance` with a secondary target named by its structure: its scheme, its conclusion, its premises (each role and formula, sorted, without spaces) and who made it (`by`), so that two reconstructions of one claim with one scheme and conclusion and different premises disagree (since 2026-11-28, F6 of the external review of exchange 3, cases TS1-TS7 in `docs/d086-first-gold.md` §6; `target_instance` keeps its meaning). A primary target is its claim's `primary`, as in `target_instance`. A secondary target with a premise whose formula is unresolved is unresolved |
| `target_formula` | The exact formula targeted; a format-1 conclusion target is its instance's conclusion. It does depend on how the target claim is coded: the formula attacked is that coding's |
| `bindings` | The primary instance's bindings, every variable and its atom |
| `instances` | Every instance's scheme and conclusion: how the claim was divided into inferences. An instance by the discussion (§13) is left out: it is not how the claim itself was divided (since 2026-11-27) |

A target that matches one of a gold's accepted readings (§6, `target.accepted`; since 2026-11-29,
D115) counts as matching the gold's own target in `target_claim`, `target_part`, `target_instance`,
`target_instance_v2` and `target_formula`, and its `cq` is compared with that reading's question.
The other fields are compared as always. Only the gold's accepted readings count: the gold's file
(its `annotator` is `gold`, as `validate.py` and `agreement.py` read it) and the side of WAG's measure
named `gold`, which no annotator may be called. An annotator's item that lists some earns nothing by
them, whatever it carries (an `adjudication` too), and `validate.py` refuses them in a file that is not
a gold (R16). A reading is compared with the gold's own role, so it fits it (R2): a `cq_answer`'s reading
is at a formula a question is about, and names that question; another role's is at a formula no
question is about, and names none (since 2026-11-29, after the review of D115's commit).

A value that is unresolved, or that cannot be read in the annotator's file (a target claim it did not
annotate), is left out of that field's agreement and counted apart (`unresolved`): missing data is
neither agreement nor disagreement. Only what a field itself leaves open makes it unresolved: an
unresolved instance leaves `target_instance` (and `target_instance_v2`) out. An unresolved formula or part leaves the relation
unsettled (D102, since 2026-11-27): the claim's `role`, `cq`, `target_part`, `target_instance`
(and `target_instance_v2`) and `target_formula` are all left out and counted, while its scheme, fit, polarity and target claim are
compared as before (`agreement.py`'s `RELATION_FIELDS`, the Go `FieldIn`). In choosing the claims to
review, an unresolved value differs from any other, so such a claim is reviewed against an annotator
who settled the relation. With a
case record, an alias is read as its action first where an action stands (§3), in agreement and in
the choice of claims to review alike.

A value is compared as the Go measure reads it (added 2026-11-28, before its tests, from N6 of the
independent check of F1, F2 and F4): the scheme's `walton_id` as written, with nothing taken off
(agreement.py took Python's whitespace off it, so `" analogy"` and `analogy` agreed in Python and not
in Go; validate.py refuses such an id, so no gold has one); and a formula's name and arguments trimmed
of Go's whitespace only, U+001C to U+001F kept (`split_formula`, as Go's `splitFormula`; Python's own
trim would take them off). Cases: AG1, one file's `walton_id` `" analogy"` (and `"analogy\u001c"`)
and the other's `analogy` disagree in `scheme`, in agreement.py as in Go; AG2, `split_formula` on
`p( a\u001c , b\u00a0)` gives `p` and `a\u001c`, `b`, as Go's `splitFormula` does. An instance's premises
and a claim's instances are read as Go reads them too (cases TS8-TS10, from the independent check of
F3, F5 and F6): premises or instances that are not a list are none (agreement.py read a text as its
characters, and a number raised); an entry of the instances that is not an object is an instance of
no scheme and no conclusion; and the primary instance is the first object whose `primary` is the
boolean true, else the first object (agreement.py took a later one whose `primary` was `"true"` or
1). `TestTS9ParityWithPythonOnEveryShape` compares the two on every such shape and on every item of
the format-2 gold.

Every field is read alike by the two on any value (case TS11, since 2026-11-28; the parity gap F4 of
the external review of exchange 3 tracked, a target part's letter case, was one of a kind): a plain field
(scheme, fit, role, polarity, target claim, evidence) is its text as written, and any other value, an
absent one and `""` are `none` (Go wrote any value with `fmt.Sprint` and an absent one as `""`;
`agreement.py` wrote `none` for an absent value and for any value Python reads as false, kept a number
as a number, and raised on a role, target, evidence or scheme that is not an object); a target's part is
cut at its first `:` or `(` unless that is its first character, trimmed of Go's whitespace, its case
kept (`agreement.py` lowercased it, matched a prefix and read `argument` as `inference`; no file of the
batch has another part than the four); a binding that is not a text, null or a marker leaves the
bindings unresolved (each wrote a number, `true` or a list its own way). `TestTS11ParityWithPythonOnEveryField`
compares every field on such values and on the gold and the batch's two annotators; `agreement.json`
regenerates byte for byte, and the Go figures equal it. A field's value in a run's view (`compared`) is
`none`, not `""`, for an absent plain field since then. That also changes, on malformed annotations
only, which fields a run lists as differing, and so for some which claims it reviews (`Disagrees`: a
scheme, a role or a target claim given as `3` on one side and `true` on the other no longer differ, and
`3` against `"3"` now differ, in that field; a scheme absent on one side and `"none"` on the other no
longer differ in the scheme, though the claim is still reviewed, its instances differing), and the run
report's scheme counts (an absent or non-text scheme counts under `none`) (N1 of the check of M; its
example corrected after the check of O, N1).

These fields are also the ones a run compares to decide which claims the reviewer reviews (*Review
the disagreements*): a claim whose annotations differ in their exact target or bindings is reviewed,
which it was not before this contract. On batch 2's two model annotations that is 48 claims of 50,
where the eight coarse fields chose 21 (the bindings and the instances above all): more than twice
the reviewer's calls. The reviewer's reply names the fields it decides; `instances` is one of them since this
contract, and `target`, `role` and `premises` cover the target's instance and formula, the question
and the bindings. The reviewer adjudicates each claim in a call of its own, and names a target's
instance as the annotation it follows does, which its adjudication of the target claim may not
follow. Its targets are read in its adjudications: a primary target (`<claim>#1` in every
annotator's numbering) as such, a target at a secondary instance as unresolved, and a target in a
claim it did not review as unresolved too. Since 2026-11-28 `target_instance_v2` is one of these
fields (F6), so a claim whose two annotations name one secondary target by its signature and
differ in its structure, or one of which leaves a premise of it unresolved, is reviewed, and
counted as a disagreement in a run's status, a run recorded before included when it is read again
(N1 of the independent check of F3, F5 and F6).

**Scoring a converged run against a gold** (`converge.py --gold`, `docs/kialo-protocol.md` K26; since revision 3.1,
the reviews of revision 3: A E12, E13, W6) reads three things otherwise than `agreement.py`:
- **A missing key is no value.** A record that omits its primary instance's scheme object, `walton_id` or `fit`, or
  its role's `kind`, `polarity` or `cq`, has no value in that field, where `agreement.py` and the Go measure read an
  absent value as `none`. The field is then not covered, and never right.
- **One target matcher.** The question's reading (D115) and the joint target-and-question measure pair a record's
  target with a gold's reading by one identity: its claim, part, formula and `target_instance_v2`. (`agreement.py`
  pairs an accepted reading by `target_instance`.)
- **Weighted counts.** Each assigned claim weighs one over its inclusion probability (`sample.json`), in the totals
  and in the counts by origin, with the unweighted counts beside them. A `sample.json` whose chosen claims repeat, are
  not in `items.json`, or lack a stratum or an inclusion probability is refused.

## 12. Limits

- **Source spans.** Format 2 does not align premises with spans of the claim's text; `literal` and
  each premise's `status` say what the text states. Spans would be needed for training argument
  mining (the review's interpretation layer) and are left for when that task is taken up.
- **One target per claim.** A claim that answers several arguments at once (OC7) still records one
  target, plus its other Kialo parents.
- **Record checks, not the engine.** The engine does not know actors or contexts: an argument bound
  to the wrong agent is refused by these checks, not by Carneades. The game takes the mapping at step
  C5.
- **Evidence revisions** belong to the evidence records (D076, item E1), not to this format.
- **Agreement on aliases** depends on the case record listing them; an atom used by one annotator for
  an action the case does not list is simply another atom. It also depends on walton.yml typing the
  variables (`positions.json`): an instance of a scheme walton.yml lacks (`other`) has no variable
  known to stand for an action, so its bindings keep their spelling, though its formulas' places that
  `positions.json` types are still read. A formula outside an instance, a target's, is read by
  `positions.json` alone: an alias in a place only the target instance's scheme makes an action's
  (`sunk_costs(A,C)`'s A) keeps its spelling there.
- **The case record, like the lexicon, is drawn from the gold for batch 2**, so it shows annotators
  which atoms the gold treats as actions. That is fine for development material; the pilot's
  (stage 3) must not be drawn from its gold, as its lexicon must not.
- **Open for the first gold's draft (D086)**, which the migration left as coded:
  - four targets that format 1 forced onto a claim's primary instance (13292.12, .141, .182 and
    .198; `adjudication.md`, R5) may name the causal step they answer, now that a target can name a
    secondary instance (13292.12's, 13292.9#1, is a secondary instance itself since proposal
    D008-D074 made the bridge 13292.9's primary, 2026-11-25, but not the causal step);
  - the gold's four fragments (13292.6, .11, .108 and .218) bind every variable of the scheme, where
    guidelines §5 item 6 leaves those of formulas the fragment does not state unstated: annotators
    who follow the guidelines disagree with the gold on their bindings until one of the two changes.

  Round 1 of the first gold's draft (2026-11-27, `d086-first-gold.md` §10) names the causal step for
  all four targets, and applies §5 item 6 to 13292.6, .11 and .218; 13292.108 keeps every variable
  bound, since the thesis has no argument and the fragment carries the environmental argument that
  eleven targets point into: a question for the other reviewer and the owner (decided by D096, §13:
  the argument is the discussion's, at the thesis). Two more targets that
  format 1 moved for the same reason came to light: 13292.202, a mitigation, which the draft puts at
  the conclusion of the argument that cites the harm (13292.127#2), where both annotators put it; and
  13292.208, at 13292.104#1's better-means premise, which both annotators put at 13292.104#2's
  circumstances, the premise its note says it contradicts (round 2 takes it up; since draft 3,
  13292.104#2 is positive consequences and has no circumstances, so round 2 finds where it answers).

## 13. The argument the discussion needs (D096)

Some claims state only part of an argument that no claim states as a whole, and other claims answer
its other parts. In the first gold, 13292.108 says only that meat production and consumption harm the
environment; the thesis has no argument of its own; seven claims answer the environmental argument
for the tax at its conclusion or at premises nobody states. D096 (the owner, 2026-11-27) keeps two
layers apart: what a claim states, and the argument the discussion needs.

**Where it is recorded.** The argument is an instance of the claim whose statement it concludes, or
negates (here
the thesis, `13292.1#2`), marked `"by": "the discussion"`: it is that claim's argument as the
discussion gives it, not something the claim's text says (the claim may be a bare thesis), and not an
argument of the claim that states one of its premises. Its id is an ordinary instance id of that
claim (§5), so targets, agreement and the replay name it as any other instance. It is not primary;
the claim's own primary instance stays what the claim states.

**What it holds.** Its scheme and bindings as for any instance, fit `reconstructed`. A premise that a
claim of the discussion states is `inferred`, citing that claim (R19); the rest are `supplied`, with a
note of where the discussion presupposes them; none is `explicit`, since no claim states the argument.
At least one premise is cited: a reconstruction rests on what the discussion says. Guidelines §5
item 4's limit (one supplied link of three in a claim's own practical reasoning) is for what a claim
states; the discussion's argument is recorded because no claim states it, and its parts are cited
where claims state them.

**The claims around it.** A claim filed for the claim it is recorded at that states one of its
premises is a fragment of it (guidelines §5 item 6: a fragment of its parent's argument), backing that
premise (`premise_backing`), as 13292.11 backs 13292.118's circumstances; so is a fragment of such a
fragment (13292.6, filed for 13292.108, backs 13292.1#2's goal link). A premise that a claim states
is cited to it wherever the claim is filed, and that claim keeps its own place: 13292.1#2's
circumstances cite 13292.108, which backs them. A claim filed under a bare denial that argues for
what the denial denies replies to the denial, not to the premise the denial denies: 13292.14 and
13292.61 rebut 13292.13#1 at its conclusion (guidelines §3, D135; since D123, 13292.1#2's efficacy
premise is supplied). A claim filed elsewhere that states what a denial denies is not such a reply:
13292.218, a sibling of the denial 13292.169, backs 13292.118#1's premise. A claim
that answers another part targets it as any instance (§6). The challenge records that list the questions it is open to are in the record of the
claim it is recorded at (R10). A premise elsewhere may cite the claim that states a part, never the
argument: a reconstruction is not a claim (R20).

**Its checks (R20).** `validate.py`: not primary; fit `reconstructed`; no explicit premise; at
least one inferred; it concludes the statement of the claim it is recorded at, or its negation; another
item of the batch targets it (not its own claim's); and no premise of another instance cites that claim for a formula only
the reconstruction has. The Go check (§10), on an annotator's record, makes the same checks; the last
two read the whole file, and it makes them once every claim of the dataset is annotated.

**Agreement and verification.** The `instances` field leaves it out (§11): it is not how the claim
itself was divided. Targets at it are compared as targets at any secondary instance (by its scheme
and conclusion). It is part of the item's revision (§9), so a verification of the claim it is
recorded at covers it, and a change to it makes that verification stale.

**The replay.** A discussion whose thesis is of value or fact is played as one of policy since D163 (the owner,
10 December 2026; before, every move was reported "not played" until the persuasion protocol gave it a profile,
D087, D140 (d)). A reply, or an instance by the discussion, that concludes the declared contrary of an evaluation
(R20, since change 3) is played as the game's attack on that evaluation: the game meets a statement with its
negation, so the row's conclusion is compared through that reading and says so (`contrary_as_negation`). None is in
gold v1.

`to_wag.py` plays an instance by the discussion as an argument for its conclusion,
with its scheme, by the side that conclusion takes (the thesis's statement: Pro; its negation: Con):
the thesis's before any claim, another claim's right after that claim's own move. Claims that target
it are played at it. A fragment of it is played as before, supporting the premise it backs; since
that premise is on the board only in the argument it backs, a move at that premise of the fragment
(13292.135 and .137 deny what 13292.108 states) is made there. The report lists it apart from the
claims' moves; the claims' counts are unchanged by it.

## 14. A converged record: its target's instance and its status (D144, D145)

**The target's instance** (D144). When several passes are converged into one record per claim
(`docs/kialo-routes/converge.py`), each target is found again in the converged records, parents
before children:
1. a target at a primary instance is the converged record's primary instance;
2. a target at a secondary instance, named by its id in the pass whose record it follows, is the
   converged record's one instance with that instance's structure: its scheme, conclusion, premises
   (each role and formula) and `by` (§11, `target_instance_v2`);
3. failing that, and for a target written `{"unresolved": "not shown"}` or `"not yet annotated"`,
   in any wording (a reason that says either, whatever its case or spacing; since revision 3.1, the
   reviews of revision 3: A E3, B E2), it is the one non-primary instance that holds the target's part
   with the target's formula;
4. if none or several match, and for an instance left unresolved for any other reason, the target
   stays `{"unresolved": "<why>"}` (D102, K27): it is listed for the reviewer in `status.json`'s
   `targets_for_review`, and its record is held from release.

The instance taken must hold the part and formula the target names. Further Kialo placements and
challenges are found the same way. The conclusion alone never identifies an instance: two
instances of one claim can share it (13292.1's two), and one statement can conclude several
arguments with different premises (Walton and Gordon 2015, p. 520).

**The status** (D145). Each field of a converged record has a status of independent parts:
- its origin: `consensus` (the Bayesian vote, K25), `adjudicated` (by the model reviewer),
  `closed` (by the vote of a proxy the owner agreed to, on a claim the reviewer gave to a person:
  D155), `unresolved` (K27) or `not voted`. A relation closed open under D102 is `closed` with no
  value and `"open": "D102"`, kept only where the parent record lacks a formula to target (D155's
  stricter guardrail), and the claim's `proxy_vote` says `"relation": "open (D102)"`;
- the formal checks: `validate.py`'s findings on the record, or none (Go's record checks refuse the same
  records on every tested defect and send a claim to review, K25; `converge.py` does not run them);
- the replay: played, as intended, not Other, once the replay has run;
- a check against a source: none in the pilot, unless a reference covers the field;
- verification by a person: none in the pilot (D143).

Since revision 3.1 (`docs/kialo-protocol.md` K22, K25, K27, K41), `status.json`
(`wag-converged-status/2`) also records:
- `inputs`: the sha256 of each file the run's figures rest on: `items.json`, `case.json` and
  `lexicon.json`; under `annotations`, each pass's file, and `converged.json` and `released.json`,
  which the run writes and the replay reads; under `review`, the reviewer's reviews and its own
  readings; and the alignment and the gold (null where not given);
- for each claim, `review`: its `outcome` (`reviewed`, `not reviewed` or `failed`) and `own_reading`
  (whether the reviewer's own reading of it passes the record checks, read alone), with
  `why_no_own_reading` where a reviewed claim has none, and `needs_human` where the reviewer asked for
  a person;
- `training_units`: for each field, the number of its own training units: the field on a claim not
  disclosed, where a provider voted (K25);
- for each record, `reasons_complete` (K22): `notes.text` is not blank, every alternative scheme has
  its `why_not`, every premise its `status`, and both confidences, the role's and each instance's
  scheme's, are given;
- for the target field, `exact`: the origin of its exact part, its instance and formula, and why. It
  is the field's own origin, except where the field is `consensus` on claim and part: then it is
  `escalated` where the reviewer asked for a person on the target, and `adjudicated` where the record
  taken changes the drafter's instance or formula;
- `reviewer_choice` on a field the reviewer escalated, or decided for another annotator than the
  record taken: the annotator it chose, its value, and `escalated` where it did; and for the claim,
  `parts`: the same for premises, evidence and instances, on which no field votes, with the record
  taken;
- `narrative_coverage`: for each pass, how many of the run's claims its records give a narrative form,
  `none` included (`given`), of how many records and claims;
- `alignment.merges`: each decision that maps proposals to an atom given proposals of distinct
  English, by it or with other decisions, with the atoms, the atom given, the English and its
  `same_meaning`.

Since 8 December 2026, a voted field says which value its `posterior` and `votes` are of. Both are
of the value the combiner scored, the drafter's: each vote accepts or rejects it. Where the field's
final `value` is another, because the record the review took or the reading a proxy's vote chose
gives another value or none, `posterior_of`, right after the `posterior`, names the drafter's value
they are of. The values are compared as the votes compare them: a target by its claim and part,
since its instance and formula have their own origin (`exact`). On 31115.182 the scheme the proxy's
vote closed, `expert_opinion`, stood beside the posterior 0.0033 of the drafter's `other`, which all
three voters had rejected, and read as `expert_opinion`'s. A field without `posterior_of` has the
value its posterior and votes are of.

`converged.json` holds every record, with the drafter's values where a field is unresolved:
the development view, read with `status.json` beside it. `release.json` (`wag-release/1`) holds
only the records whose every voted field is `consensus`, `adjudicated` or `closed`, whose exact
target is settled, whose targets are resolved, whose reviewer asked for no person (or whose claim a
proxy's vote closed, D155), and that pass the checks,
each with its statuses; a run marked diagnostic releases none. The release is closed: a record that
names a record held back (its target, a challenge's instance) is held too, and
then `validate.py` checks `released.json`, the same records as an annotation file, and what it flags
is held, until nothing changes. `release.json` lists each record held back and why (`held_back`),
and `validate.py`'s last check of `released.json` (`formal_release`: its findings by record, and on
the file). A value made by models is called a consensus of models, or adjudicated by a model, never
verified (D045).
