"""Converge a run's independent passes into one dataset, by models only (docs/kialo-protocol.md, K19-K27, K41; D143,
D144, D145).

    python3 -I converge.py RUN_DIR --drafter NAME --out OUT_DIR [--provider NAME=PROVIDER ...] [--items ITEMS_JSON]
                           [--accept 0.99] [--min-providers 3] [--min-train 50] [--align ALIGN_JSON]
                           [--gold GOLD_JSON] [--review-all] [--diagnostic] [--require-frozen-lexicon]
                           [--deviations DEVIATIONS_JSON] [--proxy-votes VOTES_JSON ...] [--base-release DIR] [--interim]
                           [--session-parents SESSIONS_JSON]

RUN_DIR is a `wag-llm annotate` run with the drafter's and the other providers' passes in annotations/, made by any
route (the API, or the package and Markdown routes through relay.py), and the reviewer's own readings and decisions in
review/ (on the claims whose passes differ, or with `--review-all` on all). Its dataset folder (run.json's
dataset_dir, else docs/kialo-batch2) gives items.json, case.json, lexicon.json and guidelines.md, and disclosed.json
and sample.json where it has them.

**Providers (K19).** Each pass and the reviewer go by their real provider: run.json's, or --provider NAME=PROVIDER
where run.json says "command" or "mock" (relay.py's passes) or a provider's compatible API runs under another's name.
Refused (the review of revision 2, A W23, C E4, D E11; A W3):
- a pass, or the reviewer, whose provider is not named;
- a reviewer of a provider that annotated, unless --diagnostic;
- two passes of different providers whose records are identical on more than half the claims, unless --diagnostic.
  They are compared without their free text (every notes, why_not, en, label, note, english and description member,
  and the English of each proposed atom), so a copy whose reasons were reworded is a copy (the reviews of revision 3:
  B conv W1; verifier V1: a pass copied with one character added to each note passed as another provider's).
A --diagnostic run says why in status.json, its adjudicated fields read "adjudicated (diagnostic: the reviewer's
provider annotated)" where that is why, and its release.json holds nothing: always, whether or not the run finds
anything diagnostic (K19; A E2, B E3 and conv E4; V1: a run marked --diagnostic released 41 records).

**The reviewer's own reading (change 3; R3.1 §1.2).** The reviewer writes its own reading of each claim it reviews
before it sees the passes (K25). Each claim it reviewed (a review that did not fail) must have one in
review/own-NAME.json, as wag-llm writes it: the claim's record, with a non-empty instances list, that passes the
record checks read alone, as Go reads it before it takes it (run.go, ownProblem): the reviewer reads each claim with no
annotation of another, so its target is looked up in no other reading, and no rule of the whole file is read.
validate.py reads the file, and a reading it finds something in is read again alone; a finding that only says its
target has no reading there is left out. A review of a claim without one is refused, unless --diagnostic: run.json's
own_reading flag is no longer enough (A E2, E4; B E3, native 1 and 2; verifier V2: a run with the flag and no reading
released 37, and an empty reading was taken). Read together, readings made alone may disagree (the integration of
R3.1: a target formula its reading of the target does not hold refused wave 0's run, which Go would not ask again).

**Wave 0's run profile (K34).** With --review-all, a run is refused, unless --diagnostic, when any of its claims lacks
a review and the reviewer's own reading before it, or when fewer than three providers besides the drafter's annotated
(K19; A E2: with no reviewer the fixture released 41; B W1). The owner may declare a smaller panel for named datasets
in --deviations (a deviation with "rule": "K34" and "panel": {"min": N, "datasets": [...]}; wave 2's deviation 7: three
coders, the reviewer's own reading among them).

**An atom alignment (D142, as amended).** With --align, a wag-atom-alignment/1 file (align.py's) rewrites every
pass's atoms, and the records the reviewer wrote whole (its reviews' "adjudicated"), by its map before any value is
read: in each formula and binding, and in each record's proposed atoms (an atom aligned to the lexicon's is proposed
no more; a new one takes the alignment's English). The reviewer's own readings are only checked (below): they are
neither rewritten nor taken into a record. The report gives each pass's agreement with the drafter where atoms enter
(the target's formula and structural instance, the bindings and the instances), raw and aligned. The alignment lists
the proposals it aligned ("proposals": pass, claim, atom and English, R3.1 §1.1): converge.py collects them again
from the passes and the reviewer's records it reads, with tasks.py's own collector (the reviewer's under the name
review:NAME), and refuses an alignment made from other proposals, naming the added, removed and changed ones (A E7;
B routes E4; V2: a claim answered after the alignment, or a pass imported after it, kept its spelling unaligned, or
took another meaning's atom; the independent review of 6 December, E3: the reviewer's records were rewritten by a map
made without their proposals, a reviewer's "bank", the side of a river, becoming the lender a pass had proposed). A
run whose passes or reviewer's records propose an atom is refused without --align: align first. An empty alignment
("map": {}, "proposals": []) is a success. The report lists each decision that maps proposals with distinct English
to one atom, with its same_meaning reason (W5; A E7, B routes E5).

**The word match by pass** (the owner, 16 December). The map is keyed by spelling. An alignment may also give each
pass a map of its own ("by_pass": {pass: {atom: atom}}, align.py's, for the decisions that name their passes): a
pass's records, and the reviewer's (by its name among the proposals, review:NAME), are rewritten by the map and by
their own pass's, so that one spelling two passes gave two meanings is aligned apart (50879's soul_definition_of_human:
a definition in Claude's records, a statement in Qwen's and the review's). It is refused unless each atom it aligns by
pass is one that pass proposed, in no map entry, aligned in every pass that proposed it, to an atom of the lexicon or
a new one. A file without it is read as before.

**A deferred atom** (W6, W7 of the same review). Proposals of one spelling that mean different things within one pass
cannot be aligned apart, and a merge's same_meaning may be any text ("They share an English word." was taken for the
two senses of "bank"). The alignment may defer such an atom instead ("deferred": [{"atom", "why"}],
optional: a file without it is read as before). It is refused unless each is one of its proposals, with a reason,
neither aligned nor aligned to. No map rewrites a deferred atom, and a converged record that reads one, in a formula
(its target's, a further placement's, an instance's premise or conclusion, a challenge's) or in a binding, is never
released with a merged meaning: status.json says where it reads it (the claim's "deferred"), its target is unresolved
where the target's formula reads it ("the atom X is deferred by the alignment: its senses differ"), and the record is
held, and with it every record that names it. status.json's alignment and the report list each deferred atom with its
English, its reason and the records that read it.

**The votes.** For each claim and each of seven fields (scheme, fit, role, polarity, cq and target, read as
ballots.py and agreement.py read them, and the narrative form, the item's narrative_form, D133): each other
provider's value that equals the drafter's (consensus.py's same_value) is an accept, any other value a reject, a
missing or unresolved value no vote. Role and question are unresolved where the target's part or formula is (D102);
the polarity is still read, as agreement.py's RELATION_FIELDS and ballots.py read it (A E3, C E5, D E6). A key the
record omits is no value: its primary instance's scheme object, walton_id or fit, its role's kind, polarity or cq. It
is no vote, never "adjudicated" with none, and not covered in the scoring (the reviews of revision 3: A E12; V1: a
record without them was read as an explicit "none" and no question, and counted covered and right). The drafter's
provider does not vote, and the sessions of one provider are one voter, joined by majority (D137).

**Frozen vocabularies.** A lexicon.provenance.json beside the dataset is checked against
the case and vocabulary bytes. Diagnostic ancestry or overlapping roles require a
diagnostic run. Use --require-frozen-lexicon for a dataset built with lexicon.py.
Legacy adopted datasets can run without a freezer receipt and record that limitation.
With --review-all, the finalizer uses the alignment task's same completion check.

**A declared deviation (D150).** K12 has the lexicon built and checked by providers that code nothing. A run whose
owner declared, before it, a lexicon role that also codes or reviews (wave 0's deviation 1: five providers, not
seven) gives the declaration with --deviations FILE (wag-declared-deviations/1): each deviation names its rule, its
text, when and by whom it was declared, and the exact overlaps it allows, each a lexicon role (builder, checker or
adjudicator), its provider and the overlap (codes or reviews; or not_reviewer, an adjudicator of another provider than
the review's, as when the owner gave the review to another provider after the lexicon was frozen: stage 2b's word
lists, adjudicated by Claude before D171 made Gemini the reviewer, 16 December). A deviation may name the datasets it
is for ("datasets"); without them it is for every dataset. An overlap the receipt finds and a declaration allows is
then not refused: the release says so (`tier`: "declared deviation", `deviations` with the file's sha256 and the
overlaps applied), and status.json and the report say it too. Nothing else can be declared away: a diagnostic
lexicon, a changed hash and roles the freezer itself refuses stay refused. A release with no deviation applied is
`tier` "formal"; a --diagnostic run's is "diagnostic", and it releases nothing.

**A claim with no review, declared (K34; D166, the owner, 16 December).** --review-all refuses a run any of whose
claims has no review with the reviewer's own reading before it. A deviation may name such claims ("unreviewed":
[{"claim", "why"}], with "datasets"), as when the reviewer's own reading of one is refused and no review was asked
(24252.41). Each must then be closed by the developer's vote (D166, a file declared as the developer's), which names
the pass whose record it takes ("pass": the name), no review having lettered the readings; the claim's record is that
pass's, every field it does not keep as every provider gave it "closed", and status.json, release.json and the report
name it apart. A named claim with no such vote is still refused, and a vote on a claim with no review that no
declaration names is refused.

**D155's rule for reviews (--open-by-review, from change 4).** The register deferred D155's rule for a reading whose
relation is open under D102 "for the next gated change" where the review, not a proxy, takes the reading. With
--open-by-review (wave 2 on), a review that takes such a reading closes its role, question and target open ("open":
"D102", the status's review "relation": "open (D102)"), under the same stricter guardrail as a vote: open only where
D144 resolves the target and the parent record lacks a formula to target; else unresolved, and the claim held (K27).
Without the flag (waves 0 and 1) a review leaves such fields as before. On the runs of waves 0 and 1 it changes no
claim: 13292.8's parent has premises, so it stays held; 14258.1421's parent has none, so it stays released.

**Votes from more than one file (D155; D166, the owner, 13 December).** --proxy-votes may be given more than once,
each file with its own declaration; a claim voted in two files is refused. A declaration whose proxy has
"kind": "developer" is the developer's, settling from the literature what the proxy abstains on, at the owner's
word (D166): it is not held to the proxy's rule of no other role in the run (the developer may be of the reviewer's
provider), and it is named apart in status.json, release.json and the report. An interim convergence (D161) takes
the votes too, so that a parent a vote closed is settled for its children's review.

**A proxy vote (D155).** A claim the review gave to a person (K27) has no one to close it in the pilot (D143). With
--proxy-votes FILE (wag-proxy-votes/1) a proxy closes it: one model, of a provider with no other role in the run (not
a pass's, the reviewer's, nor the lexicon builder's, checker's or adjudicator's), whose votes the owner, a person,
agreed to before they count. The agreement is a declared deviation in --deviations whose `proxy` names the proxy's
provider and the votes file's sha256; votes without it are refused. Each vote names a claim the review gave to a
person, the reading it chooses (A to D, a pass by the review's letters, or E, the review's own record) and a reason.
The reading chosen is taken whole, no record being spliced (K27); every field it does not keep as every provider gave
it is "closed", a settled origin, and the claim is no longer held for the review's request. The formal checks, the
targets' check (D144) and the release's closure still apply, and the release is "declared deviation", with the proxy,
its votes' sha256 and whether it voted blind in release.json, status.json and the report. A closed record is a
consensus of models closed by a vote a person agreed to, never verified (D045, D145). A field the reading chosen
leaves without a value stays unresolved (K27), with one exception (D155, amended 7 December): a reading that leaves
its relation open under D102 closes the claim with that relation open. Its role, question and target are closed with
no value and "open": "D102"; the record is released, the replay skips its target, and scoring leaves its relation
out, as D102 does for 13292.8 and K41 for a drafter's record. D102's shape only (d102_open): a premise_backing with
no question whose target names a claim, an instance and a premise, the premise's formula {"unresolved": why} for a
reason of its own. A why that says the pass could not see the parent ("not shown", "not yet annotated") is a lookup
the alignment never made, not D102; it, and an unresolved part or instance, stay unresolved. The owner's stricter
guardrail (7 December): the relation stays open only where the parent record lacks a formula to target, so no
instance of the target claim's converged record has a premise (or assumption) formula, and where D144 resolves the
target's instance (open_refused); otherwise the reading leaves its relation unresolved (K27).

**The posterior.** consensus.py's Bayesian Dawid-Skene combiner gives each field its posterior of being right. Its
voters' rates and its share of right values are learnt only from the claims not disclosed: those the dataset's
disclosed.json (wag-disclosed/1) does not list, or without one those the guidelines do not name among the run's own
items (A N1). With fewer units that a voter voted on among them than --min-train (50), no field is consensus by its
posterior, since on the priors alone five accepting voters pass 0.99 (verifier D): every voted field goes to the
reviewer, and the report says so (D E3). Nor is a field with no training unit of its own (a unit of the field that a
voter voted on): its voters' rates for it are the priors alone, and the share of right values other fields' (A W6:
140 units, none of the scheme's, let 22 schemes pass; B W1 and conv W2: the narrative form at 0.9995 with none of its
own). It goes to the reviewer, the report says why, and status.json gives each field's count (training_units).

**Consensus (K25):** a field whose posterior is at least --accept, that every voting provider accepts, and on which
at least --min-providers providers voted. **Contested:** every other voted field.

**The reviewer's decisions are never spliced** (C E5; D E1, E6; A W5): a record is taken whole, or the drafter's
stays.
- A complete adjudicated record (it has instances) is taken whole.
- Field choices that all name one annotator, and decide each field that is contested or where that annotator's value
  differs from the drafter's, take that annotator's record.
- Otherwise (a partial or mixed review) the drafter's record stays. A decided field whose chosen value is the
  drafter's is adjudicated. A decided field whose chosen value differs, or that chose no pass, is unresolved, with the
  reviewer's choice in status.json. A contested field it did not decide is unresolved.
- Where a record is taken, a field it leaves without a value is unresolved, never "adjudicated" with none; a field
  the drafter left without one that it settles is adjudicated; a field that keeps the value every provider gave stays
  consensus.
- A claim the drafter lacks takes a complete review's record.
- A review that asked for a person, or failed, settles nothing: its contested fields are unresolved (K27).
- What the review decided is kept beside what was taken (B E2, conv E3; A W5). Where the reviewer asked for a person
  on a field it decided (escalated it), or chose for it another annotator than the record taken, the field's status
  has that choice (reviewer_choice), and the claim's status keeps the same for premises, evidence and instances, which
  no field votes on (parts). The target's exact part (its instance and formula) has its own status (exact): the
  field's origin, unless the field is consensus on claim and part and the reviewer escalated the target
  ("escalated"), or the record taken changes the drafter's instance or formula ("adjudicated"). A record whose exact
  target is escalated is held (B: on 13292.7, three voters on #2, the drafter on #1 and the reviewer asking for a
  person left a consensus at 0.9999).

**Targets (D144).** Once every record is chosen, parents before children, each target of the converged records (its
actual target, each further placement and each challenge's instance) is resolved against its target claim's
converged record:
1. a target at the primary instance, in the pass whose record it follows, is the converged record's primary;
2. one at a secondary instance, the converged record's one instance with that instance's structure (scheme,
   conclusion, premises with role and formula, and by: agreement.py's target_instance_v2);
3. else, or for an instance the pass could not see, {"unresolved": why} whose why says "not shown" or "not yet
   annotated" in any wording, the one non-primary instance with the target's part and formula (an inference target:
   the one non-primary instance, where there is one only). A real pass wrote all 18 of its markers in its own words,
   "Secondary instance not shown in this independent package prompt." (A E3; B E2, conv E2; V1);
4. else, and for an instance unresolved for any other reason, {"unresolved": why}, listed in status.json's
   targets_for_review, its field unresolved and its record held (K27). The third step is not run on another reason:
   B's "two readings remain plausible" on 13292.7 would take #2, where the reference has #1 (V1).
   A further placement (an other_kialo_parents entry: the claim's second Kialo parent) unresolved for any reason does
   not hold its record (D162, the owner, 9 December): its exact target (part, instance, formula) is dropped, its
   claim_id and relation, and the role, question and polarity it gives, are kept, and status.json's
   second_links_for_review lists what was dropped and why. On 14258, 28 of the 40 claims a best consistent vote
   left held were held only for such links, their arguments and main links sound.
The instance chosen must have the named part with that formula. A record follows its own pass; the reviewer's, the
pass its target decision names (ReviewerSystem: "a target's instance is named as in the annotation you follow for
the target"). Each field's value is then read from the final records (D E4).

**The review in the tree's order (D161, the owner, 8 December).** A run made with `wag-llm annotate --parents` shows its
reviewer each claim's Kialo parents, from a parents file (parents.py build), and each review records what it was
shown (review/model-NAME.json's parents_shown): each parent's record by the sha256 of its canonical JSON (canonical:
sorted members, the separators ',' and ':', no ASCII escapes, UTF-8; record_digest), or "held". A reviewed claim
whose review shows a parent whose converged record in this convergence is now another (the record converged.json
holds, before the release's closure, as parents.py writes it; a base release's record), or a parent shown "held" that
is now settled (released but for the release's closure, settled_by), is held with the reason "D161: reviewed against
a parent record that has since changed; review again". status.json lists each under review_again, with the parents
that changed, and the report counts them; the run, given the parents file of the new records, reviews them again. A
claim whose review records no parents_shown is unaffected, and a run with none writes as before.

**The review in one session (D161 as amended, the owner, 13 December: the last round of a stage).** A package may
hold every claim left to review, in the tree's order, and tell its reviewer that the review it wrote of a parent
earlier in the same package is that parent's record; a parent held for a vote may be shown by its review's own
reading. With --session-parents FILE (wag-session-parents/1: {"format", "sessions": [{"claims": [the package's
claims, in its order], "shown": [parents shown by their review's reading]}]}), a child of such a session whose
parent was reviewed before it in the session, or is in its "shown", is not held to be reviewed again for that
parent, unless the parent is closed by a vote for a reading other than the review's own (E). A claim is in one
session at most. A session may also list "checked": [{"claim", "parent", "why"}], children the developer checked
against a parent's settled record after the round (D166), which stand as if shown it. Without the option, D161 holds as
above.

**Between the levels of the review (--interim; D161, 11 December).** The next level's parents file shows each parent's
converged record, so the run is converged after each level. The atoms the passes proposed are aligned once they are all
in, before the first level's review (tasks.py atoms-align from the passes: the alignment records the review's file as
null); the review's records then propose atoms of their own, which that alignment does not have, and the convergence
refused it. With --interim the alignment may lack the proposals of the review's records alone, made after it: they are
left as written, each with its English, and listed in status.json's and release.json's "interim" with the claims they
hold; a record whose such atom is a spelling the alignment so far, or the lexicon, gives another English is held ("one
meaning, one atom", W5): a run whose lexicon.json cannot be read is refused, as --align refuses it. Any other difference
from the proposals the alignment was made from is refused, as without it. The final alignment, made from the complete
run after the last level, aligns them all, and the final convergence takes --review-all and no --interim (the two are
refused together, as are --interim and --proxy-votes). A parent's record that the final alignment rewrites is a record
that changed: its children are reviewed again (above). An interim convergence is no release: --base-release refuses one,
and its report says so.

**A run against an earlier release (--base-release DIR).** DIR holds an earlier convergence of the same dataset, its
released.json and release.json (14258's wave-1 release, 55 of 77). Its released records are fixed: they are targets
for D144 and records of the assembled discussion that validate.py checks, and they are never voted on, reviewed,
released again or rewritten. The run's own claims are those its passes coded (run.json's items: `wag-llm annotate
--only`, the claims the release held back), and the run is refused if any of them is released there; so is a release
converged from a run of another dataset, where that run's folder is here, and one whose run.json there cannot be read.
--review-all's checks, the incomplete-passes check and the scoring apply to the run's own claims alone. status.json,
release.json and the report name the base release (its folder and the sha256 of its two files) and how many targets
resolved into it, and released.json holds the run's records only.

**What it writes:**
- `OUT_DIR/converged.json`: the development view, a format-2 annotation file, every claim's record, the drafter's
  values where a field is unresolved;
- `OUT_DIR/status.json` (wag-converged-status/2): each field's origin (consensus, adjudicated, closed, unresolved or
  not voted; D145), value, posterior, votes and why; each record's formal (validate.py's findings on it in
  converged.json), replay (null until the replay fills it), source_checked and person_verified (false: D143); the
  targets for review, the training, the disclosed claims, the providers, and each relay pass's replies by source.
  The posterior and the votes are of the value the combiner scored, the drafter's. Where a field's final value is
  another (the review's record, a proxy vote's reading, or no value), posterior_of, beside the posterior, names the
  value they are of, compared as the votes compare it (a target by its claim and part): 31115.182's scheme, closed
  as expert_opinion by a proxy's vote, stood beside the posterior 0.0033 of the drafter's other, which all three
  voters had rejected, and read as expert_opinion's.
  Since R3.1 (§1.3; V1's list for wave 0's record):
  - inputs: the sha256 of items.json, case.json and lexicon.json, of each annotation file (each pass's, and
    converged.json and released.json, which the replay reads), of each review file, of the alignment and of --gold;
  - each claim's review: its outcome (reviewed, not reviewed, failed) and whether it has the reviewer's own reading;
  - training_units: each field's own training units;
  - each record's reasons_complete (K22; A E10, the review of revision 2's C E13): notes.text is not blank, every
    alternative has a why_not, every premise a status, and both confidences (the role's and each instance's
    scheme's) are given. release.json carries it, and a reasoning-data export takes only the records where it is
    true; it holds nothing from release;
- `OUT_DIR/released.json`: release.json's records as a format-2 annotation file, without their statuses, for
  validate.py and the replay (to_wag.py).
- `OUT_DIR/release.json` (wag-release/1): only the records whose every voted field is consensus or adjudicated,
  whose formal is [], whose targets are resolved and that read no deferred atom, each with its statuses; none in a
  diagnostic run. The release is closed (A E1; B E1, conv E1; V1: the fixture released 41 records, and validate.py
  found 13 errors among them): a record that names a record held back (its target, a challenge) is held too, until
  none does; then validate.py checks released.json itself, and what it flags is held, again until nothing changes. A
  further placement whose claim is held back does not hold its record (D162): the release keeps it as a Kialo fact,
  its exact target dropped, and release.json's second_links lists each such placement, and each D144 dropped, with
  why;
- `OUT_DIR/report.txt`, which lists each record held and why, each pass's narrative-form coverage (change 3) and the
  alignment's merges and deferred atoms.

**With --gold** (the calibration kit on 13292, K26), the assigned claims are scored: sample.json's chosen claims
where the dataset has one (never its context items), each weighted by one over its inclusion probability, else the
run's items. sample.json is refused when its chosen claims repeat, are not in items.json, or lack a stratum or an
inclusion probability (A W6: a duplicated claim was counted twice). Every assigned claim and applicable field counts, a
missing record and a field not voted included; a field the gold leaves unresolved is a gap, counted apart. For each
field, unweighted and weighted, by disclosure: coverage (a settled value), correct per assigned field, correct given a
value, by origin (weighted as the totals are, beside the unweighted counts; also calibration_weighted beside the
calibration table: A W6), and the drafter's value kept on an unresolved field. A question is scored against the
reading its converged target matches (D115), by the joint measure's structural identity (target_instance_v2): one
matcher for both (A E13: with the secondary's attribution changed, the question alone scored 1/1 and the joint 0/1).
A joint measure counts the target (claim, part, structural instance, formula) and its question right together, on one
reading, its exact part settled. The narrative form is scored only where the gold has one (gold v1 has none).
"""
import collections, copy, hashlib, importlib.util, itertools, json, os, re, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
B2 = os.path.normpath(os.path.join(HERE, '..', 'kialo-batch2'))
FIELDS = ('scheme', 'fit', 'role', 'polarity', 'cq', 'target', 'narrative')
RELATION = ('role', 'polarity', 'cq', 'target')          # the thesis has none (guidelines §4)
# What each of the reviewer's field decisions decides among the voted fields (ReviewerSystem: "role" includes the
# question answered, "target" the target's instance and formula). A model may name the question, or the narrative
# form, on its own.
DECIDES = {'scheme': ('scheme',), 'fit': ('fit',), 'role': ('role', 'cq'), 'cq': ('cq',), 'polarity': ('polarity',),
           'target': ('target',), 'narrative': ('narrative',), 'narrative_form': ('narrative',)}
# The reviewer's decisions on the parts of a record that no field votes on (ReviewerSystem's premises, evidence and
# instances): kept in status.json beside the record taken (B conv E3).
PARTS = ('premises', 'evidence', 'instances')
NO_PROVIDER = ('command', 'mock', '')
NOT_SHOWN = ('not shown', 'not yet annotated')            # guidelines §2: a target instance the pass could not see
SETTLED = ('consensus', 'adjudicated', 'closed')              # closed: by a proxy vote (D155)
DIAGNOSTIC = "adjudicated (diagnostic: the reviewer's provider annotated)"
DEFERRED = 'the atom %s is deferred by the alignment: its senses differ'     # W6, W7: why a record that reads it is held
ATOM = re.compile(r'[a-z][a-z0-9_]*\Z')
FORMULA = re.compile(r'([a-z_][A-Za-z0-9_\-]*)\((.*)\)\Z', re.S)
AGREE = ('target_formula', 'target_instance_v2', 'bindings', 'instances')   # agreement.py's fields that read atoms
OPTIONS = ('--drafter', '--out', '--provider', '--items', '--accept', '--min-providers', '--min-train', '--align', '--gold',
           '--deviations', '--proxy-votes', '--base-release', '--session-parents')
FLAGS = ('--diagnostic', '--review-all', '--require-frozen-lexicon', '--open-by-review', '--interim')
INTERIM_CLASH = ('interim (D161): the review proposes %s (%r), which the alignment so far gives another meaning (%s): held until '
                 'the final alignment')
# A record's free text (docs/annotation-records.md §4-§7: notes, why_not, en, label and note; a scheme's description;
# english, a proposal's): what two passes of one coding differ in when one is the other's with its reasons reworded.
FREE_TEXT = ('notes', 'why_not', 'en', 'label', 'note', 'english', 'description')
# One target matcher (A E13): a question's reading and the joint measure pair a record's target with a gold's reading
# on these, the instance by its structure.
MATCH = ('target_claim', 'target_part', 'target_instance_v2', 'target_formula')
INSTANCE_ID = re.compile(r'(.+)#([1-9][0-9]*)\Z')
# validate.py's findings on a record that only say another claim has no record in the file (an own reading's target
# claim, which the reviewer did not read) and R20's whole-file rules, which need every claim's record.
ABSENT_TARGET = re.compile(r'target claim (\S+) (?:not in gold|absent)\Z')
ABSENT_INSTANCE = re.compile(r'R13 .* names the instance (\S+), which is not an instance of (\S+)\Z')
ABSENT_CHALLENGE = re.compile(r"R10 the challenge .* names the instance '(\S+)', neither one of its own nor its target's\Z")
WHOLE_FILE = re.compile(r"R20 \S+ is by the discussion, but no item targets it|R20 .* cites \S+, but only the discussion's "
                        r"instance of \S+ has it")
NO_THESIS = re.compile(r"case\.json: R14 the thesis .* is not a claim of the file\Z")   # a file of some claims only
# The release's closure holds a record for what it names (CLOSURE_HELD), then for validate.py's findings on released.json
# (RELEASED_CHECK): a record held only so is settled, the record converge.py would release before the closure (D161).
CLOSURE_HELD = ' is held back: a release holds what its records name'
RELEASED_CHECK = 'validate.py on released.json: '
REVIEW_AGAIN = 'D161: reviewed against a parent record that has since changed; review again'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


lexicon_tools = load('lexicon_for_converge', os.path.join(HERE, 'lexicon.py'))
ag = load('agreement_for_converge', os.path.join(B2, 'agreement.py'))
cons = load('consensus_for_converge', os.path.join(B2, 'votes', 'consensus.py'))


def read(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def digest(path):
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def file_name(name):
    return re.sub(r'[^A-Za-z0-9._-]+', '_', name).strip('_')


def prov(p):
    """A provider as it is compared: "OpenAI" and "openai" are one (the review of revision 2, A N2)."""
    return str(p or '').strip().casefold()


def canonical(x):
    """A value's canonical JSON, defined once for Python and Go (wag/internal/annotate, CanonicalJSON): sorted members,
    the separators ',' and ':', no ASCII escapes; its UTF-8 is what a record's digest is of (record_digest)."""
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def record_digest(rec):
    """The sha256 of a record's canonical JSON, in UTF-8: what a review made in the tree's order records of each parent
    record it was shown (D161: review/model-NAME.json's parents_shown, wag-llm's RecordDigest)."""
    return hashlib.sha256(canonical(rec).encode('utf-8')).hexdigest()


def settled_by(reasons):
    """Whether a record release.json holds back for REASONS (its held_back) is held only by the release's closure: for a
    record it names that is held back, or for validate.py's findings on released.json. Such a record is settled, the
    record converge.py would release before the closure (D161); parents.py shows it to its children's review."""
    return bool(reasons) and all(isinstance(r, str) and (r.endswith(CLOSURE_HELD) or r.startswith(RELEASED_CHECK))
                                 for r in reasons)


def instances(rec):
    insts = (rec or {}).get('instances') if isinstance(rec, dict) else None
    return [x for x in insts or [] if isinstance(x, dict)] if isinstance(insts, list) else []


def value(f, rec, S):
    """A field's value in a record, or None where it is not given or not settled. Role and question are not settled
    where the target's part or formula is unresolved (D102), as agreement.py's RELATION_FIELDS and ballots.py read
    them; the polarity still is (the review of revision 2, A E3, C E5, D E6). The narrative form is the item's
    narrative_form (D133). A key the record omits is no value (the reviews of revision 3: A E12; verifier V1): its
    primary instance's scheme object, walton_id or fit, or its role's kind, polarity or cq. agreement.py reads an
    absent one as "none" or no question, which would vote, be adjudicated, and score as covered and right."""
    if not isinstance(rec, dict):
        return None
    if f == 'narrative':
        v = rec.get('narrative_form')
        return v.strip() if isinstance(v, str) and v.strip() else None
    if f == 'target':
        t = rec.get('target')
        a = t.get('actual') if isinstance(t, dict) else None
        if not isinstance(a, dict) or not a.get('claim') or ag.relation_unsettled(rec):
            return None
        return {x: a.get(x) for x in ('claim', 'instance', 'part', 'formula')}
    if f in ('scheme', 'fit'):
        s = (ag.primary_instance(rec) or {}).get('scheme')
        if not isinstance(s, dict) or not isinstance(s.get('walton_id' if f == 'scheme' else 'fit'), str):
            return None
    elif f in ('role', 'polarity', 'cq'):
        r = rec.get('role')
        if not isinstance(r, dict) or {'role': 'kind', 'polarity': 'polarity', 'cq': 'cq'}[f] not in r:
            return None
    v = ag.field_value(f, rec, S)
    return None if v == ag.UNRESOLVED else v


def exact_target(rec, S):
    """A record's exact target (annotation-records.md §11): its claim, part, formula and instance (the primary, or a
    secondary by its structure: target_instance_v2), read in its own file S; None where it has none."""
    if value('target', rec, S) is None:
        return None
    return tuple(ag.field_value(f, rec, S) for f in ('target_claim', 'target_part', 'target_formula', 'target_instance_v2'))


def same_field(f, a, A_, b, B_):
    """Whether two records give one value of a field: by the shared normaliser, but a target by its exact identity,
    since the reviewer's target decision covers its instance and formula; no value and no value are one."""
    if f == 'target':
        return exact_target(a, A_) == exact_target(b, B_)
    va, vb = value(f, a, A_), value(f, b, B_)
    return va is None and vb is None if va is None or vb is None else cons.same_value(f, va, vb)


def structured(x):
    """A record without its free text (FREE_TEXT, and each proposed atom's English: its atoms are kept), as the
    identical-pass guard compares two providers' records (the reviews of revision 3: B conv W1; verifier V1)."""
    if isinstance(x, dict):
        return {k: sorted(v) if k == 'proposed_atoms' and isinstance(v, dict) else structured(v)
                for k, v in x.items() if k not in FREE_TEXT}
    if isinstance(x, list):
        return [structured(v) for v in x]
    return x


def not_shown(why):
    """Whether an unresolved instance's reason says the pass could not see it: "not shown" or "not yet annotated", in
    any wording, case or spacing (guidelines §2; the reviews of revision 3: A E3, B E2; verifier V1)."""
    w = ' '.join(why.split()).casefold() if isinstance(why, str) else ''
    return any(x in w for x in NOT_SHOWN)


def reasons_complete(rec):
    """K22: the record's public reasons are complete. notes.text is not blank; every alternative scheme has a why_not;
    every premise has a status; both confidences, the role's and each instance's scheme's, are given (the reviews of
    revision 3: A E10; the review of revision 2, C E13: records with a blank reason and an alternative without its
    why_not passed every check). A reasoning-data export takes only records where it holds."""
    text = lambda v: isinstance(v, str) and v.strip() != ''
    number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    notes, role, insts = rec.get('notes'), rec.get('role'), instances(rec)
    if not (isinstance(notes, dict) and text(notes.get('text'))) or not (isinstance(role, dict) and number(role.get('confidence'))):
        return False
    if not insts:
        return False
    for i in insts:
        s, ps = i.get('scheme'), i.get('premises')
        if not isinstance(s, dict) or not number(s.get('confidence')):
            return False
        alts = s.get('alternatives')
        if alts is not None and not isinstance(alts, list):
            return False
        if not all(isinstance(a, dict) and text(a.get('why_not')) for a in alts or []):
            return False
        if not all(isinstance(p, dict) and text(p.get('status')) for p in (ps if isinstance(ps, list) else [])):
            return False
    return True


# --- An atom alignment (§1.5; D142, as amended) ---------------------------------------------------------------------

def proposals(run, names=None):
    """Every atom RUN's records propose, collected by tasks.py's proposals, as the alignment task collects them (each
    record's proposed_atoms, change 3): the passes NAMES's (run.json's annotators, by default), and every record the
    run's reviewer wrote whole in its reviews (a review's "adjudicated"), which --align rewrites as it rewrites the
    passes', under the name review:NAME (the independent review of 6 December, E3): [{"pass", "claim", "atom",
    "english"}]. A pass with no file in annotations/ proposes nothing."""
    rj = read(os.path.join(run, 'run.json'))
    st = rj.get('settings', rj) if isinstance(rj, dict) else {}
    if names is None:
        names = [p['name'] for p in st.get('annotators') or [] if isinstance(p, dict) and p.get('name')]
    proposed, _ = lexicon_tools.tasks.proposals(run, names, lexicon_tools.tasks.reviewer_of(st))
    return [{'pass': u['pass'], 'claim': u['claim'], 'atom': a, 'english': u['english']} for a, us in proposed.items() for u in us]


def proposal_changes(made, now):
    """How the proposals an alignment was made from (made) differ from the passes' (now), each named by its pass,
    claim and atom: (added, removed, changed), three lists, all empty where they are the same, whatever their order."""
    def keyed(ps):
        out = collections.defaultdict(list)
        for p in ps:
            out[(p.get('pass'), p.get('claim'), p.get('atom'))].append(p.get('english'))
        return {canonical(k): (k, sorted(v, key=canonical)) for k, v in out.items()}
    a, b = keyed(made), keyed(now)
    show = lambda k, en: '%s\'s %s %s (%s)' % (k[0], k[1], k[2], '; '.join(repr(e) for e in en))
    added = [show(*b[k]) for k in sorted(set(b) - set(a))]
    removed = [show(*a[k]) for k in sorted(set(a) - set(b))]
    changed = ['%s\'s %s %s (%s, now %s)' % (*a[k][0], '; '.join(repr(e) for e in a[k][1]), '; '.join(repr(e) for e in b[k][1]))
               for k in sorted(set(a) & set(b)) if canonical(a[k][1]) != canonical(b[k][1])]
    return added, removed, changed


def read_alignment(path, run, lexicon, proposed=None):
    """A wag-atom-alignment/1 file, refused unless each atom it aligns to is an atom of the lexicon or one of its new
    atoms, each new atom is new and has its English, it was made for this run, and the proposals it lists (R3.1 §1.1:
    each with its pass, claim, atom and English) are the passes' proposals now (proposed; by default, the run's), the
    reviews of revision 3: A E7, B routes E4; verifier V2: a pass that gains a record or a proposal after the
    alignment, or a pass imported after it, left a spelling unaligned, or gave it another meaning's atom."""
    proposed = proposals(run) if proposed is None else proposed
    try:
        doc = read(path)
    except (OSError, ValueError) as e:
        raise SystemExit('%s: %s' % (path, getattr(e, 'strerror', None) or e))
    if not isinstance(doc, dict) or doc.get('format') != 'wag-atom-alignment/1':
        raise SystemExit('%s is not an atom alignment (wag-atom-alignment/1)' % path)
    m, new = doc.get('map'), doc.get('new_atoms') if doc.get('new_atoms') is not None else {}
    if not isinstance(m, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in m.items()):
        raise SystemExit('%s: its map is not an object from atom to atom' % path)
    if not isinstance(new, dict) or not all(isinstance(k, str) and isinstance(v, str) and v.strip() for k, v in new.items()):
        raise SystemExit('%s: its new_atoms is not an object from atom to its English' % path)
    for a in sorted(set(m.values()) | set(new)):
        if not ATOM.match(a):
            raise SystemExit('%s: %r is not an atom (^[a-z][a-z0-9_]*\\Z)' % (path, a))
    for a in sorted(set(new) & set(lexicon)):
        raise SystemExit('%s: its new atom %s is in the lexicon already' % (path, a))
    for a in sorted(set(m.values())):
        if a not in lexicon and a not in new:
            raise SystemExit('%s: it aligns atoms to %s, which is neither in the lexicon nor among its new atoms' % (path, a))
    r = doc.get('run')
    if isinstance(r, str) and r:
        same = (os.path.realpath(r) == os.path.realpath(run) if os.path.isdir(r)
                else os.path.basename(os.path.normpath(r)) == os.path.basename(os.path.normpath(run)))
        if not same:
            raise SystemExit('%s was made for the run %s, not %s' % (path, r, run))
    made = doc.get('proposals')
    if not isinstance(made, list) or not all(isinstance(p, dict) and {'pass', 'claim', 'atom', 'english'} <= set(p) for p in made):
        raise SystemExit('%s lists no proposals it aligned ("proposals": [{"pass", "claim", "atom", "english"}], R3.1 '
                         '§1.1), so what it was made from cannot be checked: align the passes again (tasks.py atoms-align, '
                         'then align.py)' % path)
    added, removed, changed = proposal_changes(made, proposed)
    if added or removed or changed:
        said = [('added', added), ('removed', removed), ('changed', changed)]
        raise SystemExit('the alignment was made from other proposals: %s. The passes, or the reviewer\'s records, changed '
                         'after %s was made: make the task again, and align them anew (tasks.py atoms-align, then align.py)'
                         % ('; '.join('%s %s' % (w, ', '.join(xs[:10]) + (' and %d more' % (len(xs) - 10) if len(xs) > 10 else ''))
                                      for w, xs in said if xs), path))
    # The word match by pass (the owner, 16 December), where it gives one: each pass's own map of the atoms its decisions
    # align by pass, each an atom that pass proposed, to an atom of the lexicon or a new one; none also in the map.
    by_pass = doc.get('by_pass') if doc.get('by_pass') is not None else {}
    if not isinstance(by_pass, dict) or not all(isinstance(pm, dict) and all(isinstance(k, str) and isinstance(v, str)
                                                                             for k, v in pm.items()) for pm in by_pass.values()):
        raise SystemExit('%s: its by_pass is not an object from pass to a map from atom to atom' % path)
    for pn, pm in sorted(by_pass.items()):
        theirs = {p['atom'] for p in made if p['pass'] == pn}
        for a, b in sorted(pm.items()):
            if a not in theirs:
                raise SystemExit('%s: its by_pass aligns %s in %s, which proposes no such atom' % (path, a, pn))
            if a in m:
                raise SystemExit('%s: it aligns %s by pass and in its map: an atom is aligned in every pass, or by pass' % (path, a))
            if not ATOM.match(b):
                raise SystemExit('%s: %r is not an atom (^[a-z][a-z0-9_]*\\Z)' % (path, b))
            if b not in lexicon and b not in new:
                raise SystemExit('%s: it aligns %s in %s to %s, which is neither in the lexicon nor among its new atoms' % (path, a, pn, b))
    split = {a for pm in by_pass.values() for a in pm}
    for a in sorted(split):
        left = sorted({p['pass'] for p in made if p['atom'] == a} - {pn for pn, pm in by_pass.items() if a in pm})
        if left:
            raise SystemExit('%s: it aligns %s by pass, and not in %s, which proposes it' % (path, a, ', '.join(left)))
    # The atoms it deferred (W6, W7 of the independent review of 6 December), where it gives any: each a proposed atom,
    # with its reason, that it neither aligns nor aligns others to.
    deferred = doc.get('deferred') if doc.get('deferred') is not None else []
    if not isinstance(deferred, list) or not all(isinstance(d, dict) and isinstance(d.get('atom'), str) and isinstance(d.get('why'), str)
                                                 for d in deferred):
        raise SystemExit('%s: its deferred is not a list of {"atom": ..., "why": ...}' % path)
    for k, d in enumerate(deferred):
        a = d['atom']
        if not d['why'].strip():
            raise SystemExit('%s: its deferral of %s gives no reason ("why")' % (path, a))
        if a not in {p['atom'] for p in made}:
            raise SystemExit('%s: it defers %s, which none of the proposals it aligned proposes' % (path, a))
        if any(x['atom'] == a for x in deferred[:k]):
            raise SystemExit('%s: it defers %s twice' % (path, a))
        if a in m or a in m.values() or a in new or a in split or any(a in pm.values() for pm in by_pass.values()):
            raise SystemExit('%s: it defers %s, which its map also aligns, or aligns atoms to: an atom is aligned or deferred, '
                             'not both' % (path, a))
    return m, new, doc


def merges(doc, proposed):
    """W5: each decision of the alignment that maps proposals to an atom given proposals of distinct English, by that
    decision or with others, with its same_meaning reason (align.py asks each such decision for one, reading the
    proposals by the atom they are given, R3.1's integration; the reviews of revision 3: A E7, B routes E5: one
    spelling for two meanings is equivocation, Walton 1996, p. 41)."""
    ds = [d for d in doc.get('decisions') or [] if isinstance(d, dict) and isinstance(d.get('atoms'), list)]
    letters = (doc.get('passes') if isinstance(doc.get('passes'), dict) else None) or {}
    by_pass = doc.get('by_pass') if isinstance(doc.get('by_pass'), dict) else {}

    def names(d):
        # The passes a decision that names its passes is for, by name (None for a decision without passes): the task's
        # letters, or, where ALIGN.json keeps none, the passes its by_pass gives the decision's atoms to its "to" (the
        # word match by pass, 16 December).
        if not isinstance(d.get('passes'), list):
            return None
        if letters:
            return sorted({letters.get(x, x) for x in d['passes'] if isinstance(x, str)})
        return sorted(pn for pn, pm in by_pass.items() if any(pm.get(a) == d.get('to') for a in d['atoms'] if isinstance(a, str)))

    def covered(d):
        # A decision that names its passes gives its atom only their proposals.
        atoms, ns = {a for a in d['atoms'] if isinstance(a, str)}, names(d)
        return {(p['pass'], p['atom']) for p in proposed if p['atom'] in atoms and (ns is None or p['pass'] in ns)}
    given = collections.defaultdict(set)                 # the atom a decision gives -> every (pass, atom) given it
    for d in ds:
        given[canonical(d.get('to'))] |= covered(d)
    out = []
    for d in ds:
        keys = given[canonical(d.get('to'))]
        english = {canonical(p['english']): p['english'] for p in proposed if (p['pass'], p['atom']) in keys}
        if len(english) > 1:
            out.append(dict({'atoms': sorted(a for a in d['atoms'] if isinstance(a, str)), 'to': d.get('to'),
                             'english': [english[k] for k in sorted(english)], 'same_meaning': d.get('same_meaning')},
                            **({'passes': names(d)} if names(d) is not None else {})))
    return out


def align_formula(f, m):
    """A formula with each atom rewritten by the map: every argument that is not itself a formula, nested terms
    included, or the whole of a formula of no arguments; predicates and negations kept. (formula, atoms rewritten);
    a formula with nothing to rewrite is returned as written."""
    g = f.strip(ag.GO_SPACE)
    neg = ''
    if g.startswith('¬'):
        neg, g = '¬', g[1:].strip(ag.GO_SPACE)
    mm = FORMULA.match(g)
    if not mm:
        return (neg + m[g], 1) if g in m else (f, 0)
    n, args = 0, []
    for a in ag.split_args(mm.group(2)):
        a = a.strip(ag.GO_SPACE)
        y, k = align_formula(a, m) if '(' in a or a.startswith('¬') else ((m[a], 1) if a in m else (a, 0))
        args.append(y)
        n += k
    return (neg + mm.group(1) + '(' + ','.join(args) + ')', n) if n else (f, 0)


def deferred_reads(rec, deferred):
    """Where a record reads an atom the alignment deferred (W6, W7 of the independent review of 6 December): {atom:
    [where, ...]}, each place a formula or a binding that names it, found as align_record finds the atoms it rewrites
    (every formula's atoms, nested terms included, and every binding; a record's proposed atoms are not read), and
    written as its path in the record, such as target.actual.formula or instances[0].bindings.G."""
    out = collections.defaultdict(list)

    def walk(v, where, key):
        if isinstance(v, dict):
            for k, y in v.items():
                if k == 'bindings' and isinstance(y, dict):
                    for x, b in y.items():
                        if isinstance(b, str) and b in deferred:
                            out[b].append('%s.bindings.%s' % (where, x) if where else 'bindings.' + x)
                elif k != 'proposed_atoms':
                    walk(y, '%s.%s' % (where, k) if where else k, k)
        elif isinstance(v, list):
            for i, y in enumerate(v):
                walk(y, '%s[%d]' % (where, i), key)
        elif isinstance(v, str) and key == 'formula':
            for a in sorted(set(atoms_of(v)) & set(deferred)):
                out[a].append(where)
    walk(rec, '', '')
    return dict(out)


def atoms_of(f):
    g = f.strip(ag.GO_SPACE).lstrip('¬').strip(ag.GO_SPACE)
    mm = FORMULA.match(g)
    if not mm:
        return [g]
    out = []
    for a in ag.split_args(mm.group(2)):
        a = a.strip(ag.GO_SPACE)
        out += atoms_of(a) if '(' in a or a.startswith('¬') else [a]
    return out


def align_record(rec, m, new, lexicon):
    """A record with its atoms aligned, and the number of atoms rewritten: in every formula and binding; its proposed
    atoms by their aligned names, an atom of the lexicon proposed no more, a new one with the alignment's English."""
    count = [0]

    def walk(v, key):
        if isinstance(v, dict):
            out = {}
            for k, y in v.items():
                if k == 'bindings' and isinstance(y, dict):
                    out[k] = {x: (m[b] if isinstance(b, str) and b in m else b) for x, b in y.items()}
                    count[0] += sum(1 for b in y.values() if isinstance(b, str) and b in m)
                else:
                    out[k] = y if k == 'proposed_atoms' else walk(y, k)
            return out
        if isinstance(v, list):
            return [walk(y, key) for y in v]
        if isinstance(v, str) and key == 'formula':
            g, k = align_formula(v, m)
            count[0] += k
            return g
        return v
    out = walk(rec, '')
    if count[0] or isinstance(rec.get('proposed_atoms'), dict):
        proposed = {}
        for a, en in (rec.get('proposed_atoms') if isinstance(rec.get('proposed_atoms'), dict) else {}).items():
            b = m.get(a, a)
            if b not in lexicon:
                proposed.setdefault(b, new.get(b, en))
        used = set()

        def uses(v, key):
            if isinstance(v, dict):
                for k, y in v.items():
                    if k == 'bindings' and isinstance(y, dict):
                        used.update(b for b in y.values() if isinstance(b, str))
                    elif k != 'proposed_atoms':
                        uses(y, k)
            elif isinstance(v, list):
                for y in v:
                    uses(y, key)
            elif isinstance(v, str) and key == 'formula':
                used.update(atoms_of(v))
        uses(out, '')
        for a in sorted(used & set(new)):
            proposed.setdefault(a, new[a])
        if proposed:
            out['proposed_atoms'] = proposed
        else:
            out.pop('proposed_atoms', None)
    return out, count[0]


def agreement(A, drafter, order):
    """Each pass's agreement with the drafter where atoms enter: [agree, compared] by field, unresolved left out."""
    D, out = A[drafter], {}
    for n, recs in sorted(A.items()):
        if n == drafter:
            continue
        out[n] = {}
        for f in AGREE:
            k = m = 0
            for c in order:
                if c in recs and c in D:
                    a, b = ag.field_value(f, recs[c], recs), ag.field_value(f, D[c], D)
                    if ag.UNRESOLVED not in (a, b):
                        m += 1
                        k += a == b
            out[n][f] = [k, m]
    return out


# --- The reviewer's decisions (B1) -----------------------------------------------------------------------------------

def decisions(rv):
    """The reviewer's field decisions: {voted field: the annotator its choice names, or None where it chose "none",
    named no annotation, or two decisions of one field differ}, and every name its decisions give (premises, evidence
    and instances included; None for a "none")."""
    letters = rv.get('letters') if isinstance(rv.get('letters'), dict) else {}
    by, names = collections.defaultdict(set), set()
    for k, c in (rv.get('fields') if isinstance(rv.get('fields'), dict) else {}).items():
        c = c if isinstance(c, dict) else {}
        who = c.get('annotator') if isinstance(c.get('annotator'), str) else None
        who = who or letters.get(str(c.get('choice') or '').strip().upper()) or None
        who = who if isinstance(who, str) else None
        names.add(who)
        for f in DECIDES.get(k, ()):
            by[f].add(who)
    return {f: next(iter(w)) if len(w) == 1 else None for f, w in by.items()}, names


def take(voted, rec, who):
    """The statuses of a record taken whole: a field it leaves without a value is unresolved, never adjudicated with
    none; one the drafter left without a value that it settles is adjudicated; one that keeps the value every
    provider gave stays consensus."""
    for f, x in voted.items():
        v = value(f, rec, {})
        if x['origin'] == 'not voted':
            if v is not None:
                x.update(origin='adjudicated', why='%s settles a field the drafter left without a value' % who)
            else:
                x['why'] += '; %s gives none either' % who
        elif v is None:
            x.update(origin='unresolved', why='%s leaves it without a value (K27): never adjudicated with none' % who)
        elif x['origin'] == 'consensus':
            if not cons.same_value(f, v, x['value']):
                x.update(origin='adjudicated', why='%s changes a value every provider gave' % who)
        else:
            x.update(origin='adjudicated', why=who)


def partial(voted, cid, A, drafter, by):
    """A partial or mixed review: the drafter's record stays, and each decided field is adjudicated where the chosen
    value is the drafter's, else unresolved with the choice recorded (no splicing; the review of revision 2, D E1)."""
    d, D = A[drafter].get(cid), A[drafter]
    for f, x in voted.items():
        if f not in by:
            if x['origin'] == 'contested':
                x.update(origin='unresolved', why='the reviewer did not decide it; a partial or mixed review is not '
                                                 "spliced into the drafter's record (K27)")
            continue
        who = by[f]
        r = A.get(who, {}).get(cid) if who else None
        x['reviewer_choice'] = {'annotator': who or 'none', 'value': value(f, r, A.get(who, {})) if r is not None else None}
        if r is None:
            x.update(origin='unresolved', why='the reviewer chose no pass it could name here, and wrote no complete record (K27)')
        elif same_field(f, d, D, r, A[who]):
            if x['origin'] == 'contested':
                x.update(origin='adjudicated', why="the reviewer chose %s, whose value is the drafter's" % who)
        else:
            x.update(origin='unresolved', why="the reviewer chose %s's value, which a partial or mixed review does not "
                                              "splice into the drafter's record (K27): its choice is recorded" % who)


OPEN_FIELDS = ('role', 'cq', 'target')       # the fields a relation left open under D102 leaves without a value
OPEN_D102 = 'its relation stays open under D102: not played, not scored as a relation (D155, amended 7 December)'
OPEN_REVIEW = ('the review takes a record whose relation is open under D102, so its relation stays open: not played, not '
               'scored as a relation (D155\'s rule for reviews, from change 4: --open-by-review)')


def d102_open(rec):
    """Whether a record leaves its relation open under D102, as D155's amendment reads it: a premise_backing with no
    question whose target names a claim, an instance and a premise, and leaves the premise's formula unresolved for a
    reason of its own. A reason that says the pass could not see the parent's annotation ("not shown", "not yet
    annotated") is a lookup the alignment never made, not D102; an unresolved part or instance is not D102 either."""
    if not isinstance(rec, dict):
        return False
    role = rec.get('role') if isinstance(rec.get('role'), dict) else {}
    t = rec.get('target') if isinstance(rec.get('target'), dict) else {}
    a = t.get('actual') if isinstance(t.get('actual'), dict) else {}
    named = all(isinstance(a.get(k), str) and a[k].strip() for k in ('claim', 'instance'))
    f = a.get('formula')
    return (role.get('kind') == 'premise_backing' and role.get('cq') is None and a.get('part') == 'premise' and named
            and ag.is_marker(f, 'unresolved') and not not_shown(f['unresolved']))


def open_refused(cid, conv, failed):
    """Why a relation that a proxy's vote closed open under D102 is not kept open, or None where it is. That happens
    when D144 did not resolve its target (FAILED: the claims whose target it lists for review), or when the parent's
    converged record has a premise formula the claim could back. The owner's stricter guardrail (7 December) keeps
    the relation open only "where the parent record lacks a formula to target"."""
    if cid in failed:
        return "D144 does not resolve the target of the relation the reading leaves open, so it stays unresolved (K27)"
    a = ((conv.get(cid) or {}).get('target') or {}).get('actual') or {}
    parent = conv.get(a.get('claim'))
    if parent is None:
        return 'the converged dataset has no record of %s, the claim its open relation backs (K27)' % a.get('claim')
    named = sorted({f for i in instances(parent) for f in formulas(i, 'premise')})
    if named:
        return ('D155 (amended 7 December, the stricter guardrail): a relation stays open only where the parent record '
                'lacks a formula to target, and the converged %s has %d premise formula%s it could back (%s), so the '
                'reading leaves its relation unresolved (K27)' % (a['claim'], len(named), '' if len(named) == 1 else 's',
                                                                  ', '.join(named[:3]) + (', ...' if len(named) > 3 else '')))
    return None


def closed_by_vote(voted, cid, A, rv, vote):
    """D155: a claim the review gave to a person, closed by the proxy's vote. The reading it chose (A to D, a pass by the
    review's letters; E, the review's own record) is taken whole; each field it does not keep as every provider gave
    it is closed, and one it leaves without a value stays unresolved (K27), but where the reading leaves its relation
    open under D102 (d102_open): then its role, question and target are closed open, with no value (D155, amended 7
    December). Returns as settle does."""
    why = 'closed by the proxy vote for %s (D155): %s' % (vote['choice'], vote['reason'].strip())
    if vote.get('pass') and (not rv or rv.get('error')):
        # K34, D166: a declared claim with no review, closed by the developer's vote for one pass's record.
        why = 'closed by the developer\'s vote for %s\'s record, the claim having no review (declared; K34, D166): %s' % (
            vote['pass'], vote['reason'].strip())
        src = vote['pass']
        rec, fol = A[src][cid], src
    elif vote['choice'] == 'E':
        rec, src = dict(rv['adjudicated'], kialo_claim_id=cid), 'reviewer'
        by, _ = decisions(rv)
        fol = by.get('target') if by.get('target') in A else None
    else:
        src = rv['letters'][vote['choice']]
        rec, fol = A[src][cid], src
    opened = d102_open(rec)
    for f, x in voted.items():
        v = value(f, rec, {})
        if v is None:
            if x['origin'] == 'not voted':
                continue
            if opened and f in OPEN_FIELDS:
                x.update(origin='closed', open='D102', why=why + '; ' + OPEN_D102)
            else:
                x.update(origin='unresolved', why='the reading the proxy chose leaves it without a value (K27)')
        elif x['origin'] == 'consensus' and cons.same_value(f, v, x['value']):
            continue
        else:
            x.update(origin='closed', why=why)
    return rec, src, fol


def settle(cid, fs, A, drafter, rv, vote=None):
    """A claim's record and its fields' statuses after the reviewer's decisions (fs, changed in place); a claim the
    review gave to a person and a proxy voted on is closed by the vote (D155). Returns (the record or None, its source,
    the pass its targets follow)."""
    voted = {f: x for f, x in fs.items() if x.get('applicable', True)}
    d = A[drafter].get(cid)
    if vote is not None and vote.get('pass') and (not rv or rv.get('error')):
        return closed_by_vote(voted, cid, A, rv, vote)          # K34, D166: a declared claim with no review

    def unsettled(why):
        for x in voted.values():
            if x['origin'] == 'contested':
                x.update(origin='unresolved', why=why + ' (K27; no person in the pilot, D143)')
        return (d, drafter, drafter) if d is not None else (None, None, None)
    if not rv:
        return unsettled('not reviewed')
    if rv.get('error'):
        return unsettled('the review failed: %s' % rv['error'])
    if rv.get('needs_human'):
        if vote is not None:
            return closed_by_vote(voted, cid, A, rv, vote)
        return unsettled('the reviewer asked for a person')
    by, names = decisions(rv)
    adj = rv.get('adjudicated')
    if isinstance(adj, dict) and isinstance(adj.get('instances'), list) and adj['instances']:
        rec = dict(adj, kialo_claim_id=cid)
        take(voted, rec, "the reviewer's record")
        return rec, 'reviewer', by.get('target') if by.get('target') in A else None
    if len(names) == 1 and None not in names:
        who = next(iter(names))
        r = A.get(who, {}).get(cid)
        if r is not None:
            need = [f for f, x in voted.items() if x['origin'] == 'contested' or not same_field(f, d, A[drafter], r, A[who])]
            if all(by.get(f) == who for f in need):
                take(voted, r, "the record of %s, which the reviewer chose in each field it decided" % who)
                return r, who, who
    if d is None:
        for x in voted.values():
            x['why'] += '; the review is partial or mixed, and gives no complete record'
        return None, None, None
    partial(voted, cid, A, drafter, by)
    return d, drafter, drafter


def kept(fs, rv, src, A, cid):
    """What the review decided, kept beside what was taken (the reviews of revision 3: B E2, conv E3; A W5: a mixed
    review's choices of premises and evidence left no trace). Where the reviewer asked for a person on a field it
    decided (escalated it), or chose for it another annotator than the record taken (src; "none", its own record, is
    the reviewer's), the field's status gets reviewer_choice, escalated where it was (fs, changed in place). Returns
    the same for the parts no field votes on: {premises, evidence or instances: {reviewer_choice, record}}."""
    if not rv or rv.get('error'):
        return {}
    escalated = bool(rv.get('needs_human'))
    by, _ = decisions(rv)
    letters = rv.get('letters') if isinstance(rv.get('letters'), dict) else {}

    def differs(who):
        return escalated or (who != src if who is not None else src != 'reviewer')
    for f, who in by.items():
        x = fs.get(f)
        if x is None or not x.get('applicable', True) or not differs(who):
            continue
        if 'reviewer_choice' not in x:
            r = A.get(who, {}).get(cid) if who else None
            x['reviewer_choice'] = {'annotator': who or 'none', 'value': value(f, r, A.get(who, {})) if r is not None else None}
        if escalated:
            x['reviewer_choice']['escalated'] = True
    parts = {}
    for k in PARTS:
        c = (rv.get('fields') or {}).get(k) if isinstance(rv.get('fields'), dict) else None
        if not isinstance(c, dict):
            continue
        who = c.get('annotator') if isinstance(c.get('annotator'), str) else None
        who = who or letters.get(str(c.get('choice') or '').strip().upper()) or None
        who = who if isinstance(who, str) else None
        if differs(who):
            parts[k] = {'reviewer_choice': dict({'annotator': who or 'none'}, **({'escalated': True} if escalated else {})),
                        'record': src or 'none'}
    return parts


def posterior_of(f, x, scored):
    """A voted field's status (x, changed in place) once its final value is read: where that value is not the one the
    combiner scored (scored, the drafter's, which each vote accepts or rejects), posterior_of, put right after the
    posterior, names the value the posterior and the votes are of. Compared as the votes compare them (consensus.py's
    normaliser: a target by its claim and part, its instance and formula having their own origin, exact); a field left
    without a value is never the value scored. 31115.182's scheme, closed as expert_opinion by a proxy's vote, stood
    beside the posterior 0.0033 of the drafter's other, which all three voters had rejected."""
    v = x.get('value')
    if 'posterior' not in x or v is not None and cons.same_value(f, v, scored):
        return
    items = list(x.items())
    x.clear()
    for k, y in items:
        x[k] = y
        if k == 'posterior':
            x['posterior_of'] = scored


# --- Targets (B3, D144) ----------------------------------------------------------------------------------------------

def formulas(ins, part):
    """An instance's formulas in a target's part, as validate.py's formulas reads them (premise: its premises and
    assumptions; exception; conclusion), or in every part (part None: a challenge's formula)."""
    if part is None:
        return formulas(ins, 'premise') + formulas(ins, 'exception') + formulas(ins, 'conclusion')
    if part == 'conclusion':
        c = ins.get('conclusion') if isinstance(ins.get('conclusion'), dict) else {}
        return [ag.compact(c['formula'])] if isinstance(c.get('formula'), str) and c['formula'] else []
    roles = {'premise': ('premise', 'assumption'), 'exception': ('exception',)}.get(part, ())
    ps = ins.get('premises') if isinstance(ins.get('premises'), list) else []
    return [ag.compact(p['formula']) for p in ps if isinstance(p, dict) and p.get('role') in roles and isinstance(p.get('formula'), str)]


def has(ins, part, formula):
    """Whether an instance has the named part with that formula. An inference has none; an unresolved part or
    formula (D102) names nothing to check."""
    if ag.is_marker(part, 'unresolved') or ag.is_marker(formula, 'unresolved'):
        return True
    if formula is None and part in ('inference', None):
        return True
    return isinstance(formula, str) and ag.compact(formula) in formulas(ins, part)


def by_part(rec, part, formula):
    """D144's third step: the non-primary instances with the target's part and formula; for an inference target (or a
    challenge of a whole instance), every non-primary instance, which matches only if it is the one."""
    non = [i for i in instances(rec) if i.get('primary') is not True]
    if ag.is_marker(part, 'unresolved') or ag.is_marker(formula, 'unresolved'):
        return []
    if formula is None and part in ('inference', None):
        return non
    return [i for i in non if has(i, part, formula)]


def resolve(tc, ref, part, formula, who, conv, source, A):
    """The instance of tc's converged record that a target names (D144): ref, part and formula as the target gives
    them, in the numbering of the pass `who` whose record it follows (None where that is not known). Returns (the
    instance's id, or ref as it was, or None; how it was found; why not, where it was not)."""
    rec = conv.get(tc)
    what = '%s %s' % (part, formula) if part is not None else 'formula %s' % formula
    if rec is None:
        return None, None, 'the converged dataset has no record of %s' % tc
    # An instance the pass could not see goes to the third step, whatever its words; one unresolved for another reason
    # is listed for review (K27, K44), never kept under a consensus on claim and part (the reviews of revision 3: A E3,
    # B E2, conv E2; verifier V1: a real pass wrote all 18 of its markers in its own words).
    if ag.is_marker(ref, 'unresolved') and not not_shown(ref['unresolved']):
        return None, None, 'the pass left its instance unresolved: %s' % ref['unresolved'].strip()
    if not ag.is_marker(ref, 'unresolved') and not isinstance(ref, str):
        return ref, 'kept', None                                  # its shape is validate.py's to say
    chosen, how, step2 = None, None, ''
    if isinstance(ref, str):
        old_rec = A.get(who, {}).get(tc) if who else None
        old = next((i for i in instances(old_rec) if i.get('id') == ref), None)
        if who is not None and source.get(tc) == who:
            chosen, how = next((i for i in instances(rec) if i.get('id') == ref), None), 'kept'
            step2 = '' if chosen else '; %s is no instance of its own pass\'s %s' % (ref, tc)
        elif old is not None and old.get('primary') is True or old_rec is None and ref == tc + '#1':
            chosen, how = ag.primary_instance(rec), 'primary'        # an annotator numbers its primary #1 (§5)
        elif old is not None:
            st = ag.structure(old)
            same = [i for i in instances(rec) if st != ag.UNRESOLVED and ag.structure(i) == st]
            if len(same) == 1:
                chosen, how = same[0], 'structure'
            step2 = '; %d instances of it have the structure of %s in %s\'s numbering' % (len(same), ref, who)
        elif old_rec is not None:
            step2 = "; %s is no instance of %s's %s" % (ref, who, tc)
        else:
            step2 = '; the pass whose numbering %s follows is not known' % ref
        if chosen is not None:
            if has(chosen, part, formula):
                return chosen.get('id'), how, None
            return None, None, "the converged %s's instance %s has no %s" % (tc, chosen.get('id'), what)
    cands = by_part(rec, part, formula)
    if len(cands) == 1:
        return cands[0].get('id'), 'part and formula', None
    own = '; the pass wrote {"unresolved": %r}' % ref['unresolved'] if ag.is_marker(ref, 'unresolved') else ''
    return None, None, '%d of the converged %s\'s non-primary instances have its %s%s%s' % (len(cands), tc, what, step2, own)


def parents_first(order, conv):
    """The claims with a record, each after the claims its targets name (D144: parents before children); a cycle is
    taken in the items' order."""
    def named(c):
        t = conv[c].get('target') if isinstance(conv[c].get('target'), dict) else {}
        a = t.get('actual') if isinstance(t.get('actual'), dict) else {}
        return {a.get('claim')} | {o.get('claim_id') for o in t.get('other_kialo_parents') or [] if isinstance(o, dict)}
    pending, done, out = [c for c in order if c in conv], set(), []
    deps = {c: (named(c) & set(conv)) - {c} for c in pending}
    while pending:
        ready = [c for c in pending if deps[c] <= done] or pending[:1]
        out += ready
        done.update(ready)
        pending = [c for c in pending if c not in done]
    return out


EXACT = ('part', 'instance', 'formula')    # a further placement's exact target (docs/annotation-records.md §6)


def resolve_targets(order, conv, source, follow, A, fixed=None):
    """D144 on every converged record, changed in place: (the targets for review, {claim: how each was resolved},
    the further placements kept as Kialo facts). A further placement D144 cannot resolve does not hold its record
    (D162, the owner, 9 December): its exact target is dropped, its claim_id and relation (and the role, question
    and polarity it gives) kept, and what was dropped is listed with why. FIXED, an earlier release's records
    (--base-release), are targets too, and are never resolved or changed themselves."""
    review, moved, second = [], collections.defaultdict(list), []
    look = {**fixed, **conv} if fixed else conv
    for cid in parents_first(order, conv):
        rec, who = conv[cid], follow.get(cid)
        t = rec.get('target') if isinstance(rec.get('target'), dict) else {}
        a = t.get('actual') if isinstance(t.get('actual'), dict) else None
        was_actual = a.get('instance') if a else None
        entries = [('its target', a, 'claim')] if a and a.get('claim') else []
        entries += [('its target in %s' % o.get('claim_id'), o, 'claim_id') for o in t.get('other_kialo_parents') or []
                    if isinstance(o, dict) and o.get('claim_id') and 'part' in o]
        for where, e, key in entries:
            tc, ref = e[key], e.get('instance')
            new, how, why = resolve(tc, ref, e.get('part'), e.get('formula'), who, look, source, A)
            if why and key == 'claim_id':                                    # a further placement (D162)
                dropped = {k: e.pop(k) for k in EXACT if k in e}
                second.append({'claim': cid, 'where': where, 'target_claim': tc, 'dropped': dropped, 'why': 'D144: ' + why})
                moved[cid].append({'where': where, 'was': ref, 'now': None, 'how': 'kept as a Kialo fact (D162)'})
                continue
            if why:
                e['instance'] = {'unresolved': 'D144: ' + why}
                review.append({'claim': cid, 'where': where, 'target_claim': tc, 'was': ref, 'why': why})
                moved[cid].append({'where': where, 'was': ref, 'now': None, 'how': 'unresolved'})
            elif how != 'kept':
                e['instance'] = new
                moved[cid].append({'where': where, 'was': ref, 'now': new, 'how': how})
        own = {i.get('id') for i in instances(rec)}
        for k, c in enumerate(rec.get('challenges') if isinstance(rec.get('challenges'), list) else []):
            ref = c.get('instance') if isinstance(c, dict) else None
            if not isinstance(ref, str) or ref in own:
                continue
            where = 'its challenge %d' % (k + 1)
            if a is not None and ref == was_actual:               # its target's instance follows its target
                if isinstance(a.get('instance'), str):
                    c['instance'] = a['instance']
                    if a['instance'] != ref:
                        moved[cid].append({'where': where, 'was': ref, 'now': a['instance'], 'how': 'its target'})
                else:
                    review.append({'claim': cid, 'where': where, 'target_claim': a.get('claim'), 'was': ref,
                                   'why': 'it names the instance its target named, which is unresolved'})
                continue
            new, how, why = resolve(ref.rsplit('#', 1)[0], ref, None, c.get('formula'), who, look, source, A)
            if why:
                review.append({'claim': cid, 'where': where, 'target_claim': ref.rsplit('#', 1)[0], 'was': ref, 'why': why})
            elif how != 'kept':
                c['instance'] = new
                moved[cid].append({'where': where, 'was': ref, 'now': new, 'how': how})
    return review, moved, second


def further(rec):
    """A record's further placements (other_kialo_parents entries)."""
    t = rec.get('target') if isinstance(rec.get('target'), dict) else {}
    return [o for o in t.get('other_kialo_parents') or [] if isinstance(o, dict)]


def release_view(rec, held):
    """The record as the release gives it (D162): a further placement whose claim is held back keeps its claim_id and
    relation (and the role, question and polarity it gives), its exact target dropped. Any other record is unchanged."""
    if not any(o.get('claim_id') in held and any(k in o for k in EXACT) for o in further(rec)):
        return rec
    rec = copy.deepcopy(rec)
    for o in further(rec):
        if o.get('claim_id') in held:
            for k in EXACT:
                o.pop(k, None)
    return rec


# --- The formal check, the sources, the sample -----------------------------------------------------------------------

def formal_check(path, ids, items_doc, ds, fixed=None):
    """validate.py on converged.json, with the dataset's case record and lexicon, and its items narrowed to the claims
    that have a record (status.json says which have none). ({claim: [finding]}, [findings of the file], whether it
    checked the records). FIXED, an earlier release's records (--base-release), are checked with the file's, as the
    discussion assembled: a finding on one of them is the file's."""
    tmp = tempfile.mkdtemp(prefix='converge-formal-')
    try:
        if fixed:
            doc = read(path)
            mine = {r.get('kialo_claim_id'): r for r in doc.get('items') or [] if isinstance(r, dict)}
            both = [mine.get(it.get('kialo_claim_id')) or fixed.get(it.get('kialo_claim_id')) for it in items_doc['items']]
            assembled = os.path.join(tmp, 'assembled.json')      # in items.json's order, as validate.py reads a file
            with open(assembled, 'w', encoding='utf-8') as fh:
                json.dump(dict(doc, items=[r for r in both if r is not None]), fh, ensure_ascii=False)
            path, ids_ = assembled, set(ids) | set(fixed)
        else:
            ids_ = ids
        ip = os.path.join(tmp, 'items.json')
        with open(ip, 'w', encoding='utf-8') as fh:
            json.dump(dict(items_doc, items=[it for it in items_doc['items'] if it.get('kialo_claim_id') in ids_]), fh, ensure_ascii=False)
        p = subprocess.run([sys.executable, '-I', os.path.join(B2, 'validate.py'), path, '--case', os.path.join(ds, 'case.json'),
                            '--lexicon', os.path.join(ds, 'lexicon.json'), '--items', ip], capture_output=True, text=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    lines = p.stdout.splitlines()
    checked = p.returncode in (0, 1) and any(x.startswith('items ') and '| format ' in x for x in lines)
    errs = next((lines[i + 1:] for i, x in enumerate(lines) if x.startswith('ERRORS (')), [])
    per, rest = collections.defaultdict(list), []
    for e in (x for x in errs if x.strip()):
        cid, sep, msg = e.partition(': ')
        if sep and cid in ids:
            per[cid].append(msg)
        else:
            rest.append(e)
    if not checked and not rest:
        rest = [((p.stderr or p.stdout).strip().splitlines() or ['validate.py did not run'])[-1]]
    return per, rest, checked


def claim_of(ref):
    """The claim an instance id names (<claim>#<n>), or None."""
    m = INSTANCE_ID.fullmatch(ref) if isinstance(ref, str) else None
    return m.group(1) if m else None


def own_finding(msg, rec, held, whole):
    """Whether validate.py's finding on a reading in the reviewer's own file is the reading's own: not one that only
    says another claim has no reading in the file, nor, unless the file has every claim, a rule of the whole file.
    held: the claims the file has; whole: whether it has every claim of the run. own_readings reads a reading with
    such a finding again alone (alone_findings), as Go reads it (run.go, ownProblem)."""
    m = ABSENT_TARGET.match(msg)
    if m:
        return m.group(1) in held
    m = ABSENT_INSTANCE.match(msg)
    if m:
        return claim_of(m.group(1)) != m.group(2) or m.group(2) in held
    m = ABSENT_CHALLENGE.match(msg)
    if m:
        t = rec.get('target') if isinstance(rec.get('target'), dict) else {}
        a = t.get('actual') if isinstance(t.get('actual'), dict) else {}
        return m.group(1) != a.get('instance') or claim_of(m.group(1)) in held
    if WHOLE_FILE.match(msg):
        return whole
    return True


def alone_findings(doc, rec, items_doc, ds):
    """validate.py's findings on a reading of the reviewer's own file (doc) read alone, as Go's record checks read it
    before Go takes it (run.go, ownProblem: CheckIn with no other annotation): its target is looked up in no other
    reading, and no rule of the whole file is read. A finding that only says its target has no reading is left out
    (own_finding), and so is the file's thesis not being among its claims."""
    cid = rec['kialo_claim_id']
    tmp = tempfile.mkdtemp(prefix='converge-own-')
    try:
        p = os.path.join(tmp, 'own.json')
        with open(p, 'w', encoding='utf-8') as fh:
            json.dump(dict(doc, items=[rec]), fh, ensure_ascii=False)
        per, rest, checked = formal_check(p, {cid}, items_doc, ds)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if not checked:
        return rest or ['validate.py did not check the reading alone']
    return [m for m in per.get(cid, []) if own_finding(m, rec, {cid}, False)] + [e for e in rest if not NO_THESIS.match(e)]


def own_readings(path, order, items_doc, ds):
    """R3.1 §1.2: for each claim of the run, None where review/own-NAME.json (path) has the reviewer's own reading of
    it, else why not. A reading is the claim's record with a non-empty instances list that passes the record checks
    read alone, as Go reads it (run.go, ownProblem): validate.py on the file, a finding that only says another claim
    has no reading there left out (own_finding), and a reading with a finding of its own read again alone
    (alone_findings), since the reviewer reads each claim with no annotation of another, and readings made alone may
    disagree with each other (R3.1's integration). A finding of the file's (another case's file, say) fails every
    reading, but that its thesis is not among the claims of a file that holds only some. The reviews of revision 3:
    A E2, E4; B E3 and native 1 (an empty reading was accepted); verifier V2."""
    name = 'review/' + os.path.basename(path)
    if not os.path.exists(path):
        return dict.fromkeys(order, 'there is no %s' % name)
    try:
        doc = read(path)
    except (OSError, ValueError) as e:
        return dict.fromkeys(order, '%s cannot be read: %s' % (name, getattr(e, 'strerror', None) or e))
    recs = {}
    for r in (doc.get('items') if isinstance(doc, dict) else None) or []:
        if isinstance(r, dict) and isinstance(r.get('kialo_claim_id'), str):
            recs.setdefault(r['kialo_claim_id'], r)
    full = [c for c in order if isinstance((recs.get(c) or {}).get('instances'), list) and recs[c]['instances']]
    per, rest, checked = formal_check(path, set(recs), items_doc, ds) if full else ({}, [], True)
    whole = set(order) <= set(recs)
    # A run on some claims of a discussion (`wag-llm annotate --only`; --base-release) may not hold its thesis: the file
    # of its readings never does, and that is not a reading's finding.
    has_thesis = any(not it.get('kialo_parents') and it.get('kialo_claim_id') in set(order) for it in items_doc['items'])
    rest = [e for e in rest if whole and has_thesis or not NO_THESIS.match(e)]
    out = {}
    for c in order:
        r = recs.get(c)
        if r is None:
            out[c] = '%s has no reading of it' % name
        elif c not in full:
            out[c] = 'its reading in %s has no instances (an empty reading)' % name
        elif not checked or rest:
            out[c] = '%s %s: %s' % ('the record checks refuse' if checked else 'validate.py did not check', name, '; '.join(rest[:2]))
        else:
            fs = [m for m in per.get(c, []) if own_finding(m, r, set(recs), whole)]
            fs = alone_findings(doc, r, items_doc, ds) if fs else fs
            out[c] = 'its reading in %s fails the record checks: %s' % (name, '; '.join(fs[:3])) if fs else None
    return out


def reply_sources(st, claims):
    """§1.1: for each pass that relay.py serves (run.json's command names relay.py, then its replies files), how many
    of its replies to the run's claims came from each source: a kit's replies/ file ("kit-file"), an assistant turn
    of a chat export ("export"), a block of a saved page ("saved-page"). It refuses none."""
    out = {}
    for p in list(st.get('annotators') or []) + [st.get('reviewer')]:
        cmd = p.get('command') if isinstance(p, dict) else None
        k = next((i for i, a in enumerate(cmd) if isinstance(a, str) and os.path.basename(a) == 'relay.py'), None) \
            if isinstance(cmd, list) else None
        if k is None:
            continue
        counts, files = collections.Counter(), []
        for f in cmd[k + 1:]:
            if not isinstance(f, str) or f.startswith('-'):
                continue
            try:
                doc = read(f)
            except (OSError, ValueError) as e:
                files.append({'file': f, 'unread': str(getattr(e, 'strerror', None) or e)})
                continue
            if not isinstance(doc, dict) or doc.get('format') != 'wag-route-replies/2':
                files.append({'file': f, 'unread': 'not a wag-route-replies/2 file'})
                continue
            reps = doc.get('replies') if isinstance(doc.get('replies'), dict) else {}
            mine = [r for c, r in reps.items() if c in claims]
            counts.update((r.get('source') if isinstance(r, dict) and isinstance(r.get('source'), str) and r['source'] else
                           'no source recorded') for r in mine)
            files.append({'file': f, 'route': doc.get('route'), 'kit': doc.get('kit', 'not recorded'), 'replies': len(mine)})
        out[p.get('name')] = {'sources': dict(sorted(counts.items())), 'files': files}
    return out


def read_sample(path, items=None):
    """sample.json's scored claims, each weighted by one over its inclusion probability (K14, K30). Refused when a
    chosen claim repeats, is not one of items (items.json's claims, when given), or has no stratum or no inclusion
    probability (the reviews of revision 3: A W6: a sample with a claim chosen twice was read, and the claim counted
    twice)."""
    doc = read(path)
    chosen = doc.get('chosen') if isinstance(doc, dict) else None
    if not isinstance(chosen, list) or not all(isinstance(c, str) for c in chosen):
        raise SystemExit('%s: no list of the scored claims (chosen)' % path)
    twice = sorted(c for c, k in collections.Counter(chosen).items() if k > 1)
    if twice:
        raise SystemExit('%s: its chosen claims repeat (%s): each scored claim is chosen once' % (path, ', '.join(twice)))
    if items is not None and any(c not in items for c in chosen):
        raise SystemExit('%s: its chosen claims %s are not in items.json' % (path, ', '.join(c for c in chosen if c not in items)))
    strata = doc.get('stratum_of_chosen') if isinstance(doc.get('stratum_of_chosen'), dict) else {}
    pi = doc.get('inclusion_probability') if isinstance(doc.get('inclusion_probability'), dict) else {}
    weight = {}
    for c in chosen:
        if c not in strata:
            raise SystemExit('%s: no stratum for the scored claim %s (stratum_of_chosen)' % (path, c))
        s = strata[c]
        p = pi.get(s) if isinstance(s, str) else None
        if isinstance(p, bool) or not isinstance(p, (int, float)) or not 0 < p <= 1:
            raise SystemExit('%s: no inclusion probability for the scored claim %s (its stratum %r)' % (path, c, s))
        weight[c] = 1.0 / p
    return list(chosen), weight, "sample.json's scored claims (never its context items), each weighted by one over its inclusion probability"


# --- Scoring against a gold (B8) --------------------------------------------------------------------------------------

def same_target(R, G, r, conv):
    """Whether a record's target is a gold reading's: claim, part, structural instance and formula (MATCH), each read
    in its own file. The one matcher of the question's reading and the joint measure (A E13)."""
    for f in MATCH:
        a = ag.field_value(f, R, G)
        if a == ag.UNRESOLVED or a != ag.field_value(f, r, conv):
            return False
    return True


def reading_for(g, G, r, conv):
    """D115: the gold's accepted reading whose target the record's is (same_target), else the gold's own. agreement.py's
    reading_for pairs the instance by its older signature (scheme and conclusion), so the question alone could take a
    reading the joint measure refuses: 1/1 and 0/1 on 13292.141 with its secondary's attribution changed (the reviews
    of revision 3: A E13)."""
    return next((v for v in ag.accepted_readings(g) if same_target(v, G, r, conv)), g)


def same_reading(R, G, r, conv):
    """D115 and the joint measure: a record's target (claim, part, structural instance, formula) and its question are
    a reading's, each read in its own file."""
    return same_target(R, G, r, conv) and cons.same_value('cq', ag.field_value('cq', R, G), ag.field_value('cq', r, conv))


def joint_reference_readings(g, G):
    """Judgeable readings for the exact-target/CQ score. A gap in the main reading can have a complete alternative."""
    if g is None:
        return []
    target = g.get('target')
    if not isinstance(target, dict):
        return []
    # accepted_readings projects the optional dictionary values with .get(). Preserve the distinction between
    # an omitted CQ and a reference explicitly giving null before projecting the D115 alternatives.
    entries = target.get('accepted')
    alternatives = [a for a in entries if isinstance(a, dict) and 'cq' in a] if isinstance(entries, list) else []
    views = ag.accepted_readings(dict(g, target=dict(target, accepted=alternatives)))
    return [view for view in [g] + views if value('target', view, G) is not None
            and value('cq', view, G) is not None and same_target(view, G, view, G)]


def score(G, assigned, weight, status, conv, disclosed, thesis):
    """(the scoring, version 1's calibration table by field, origin and naming, that table weighted)."""
    cells, joint = {}, {}
    table = collections.defaultdict(lambda: [0, 0, 0.0, 0.0])       # right, n, and both weighted

    def blank():
        return {'n': 0, 'gaps': 0, 'covered': 0, 'right': 0, 'w': [0.0, 0.0, 0.0],
                'by_origin': collections.defaultdict(lambda: [0, 0, 0.0, 0.0]), 'retained': [0, 0]}
    for c in assigned:
        g, r, w = G.get(c), conv.get(c), weight[c]
        splits = ('disclosed' if c in disclosed else 'not disclosed', 'all')
        fs = (status.get(c) or {}).get('fields') or {}
        for f in FIELDS:
            if c in thesis and f in RELATION:
                continue                                         # not applicable: the thesis has no relation
            ref = reading_for(g, G, r, conv) if f == 'cq' and g is not None and r is not None else g
            gv = value(f, ref, G) if ref is not None else None
            xs = [cells.setdefault((f, s), blank()) for s in splits]
            if gv is None:
                for x in xs:
                    x['gaps'] += 1
                continue
            o = 'no record' if r is None else (fs.get(f) or {}).get('origin') or 'not voted'
            v = value(f, r, conv) if r is not None else None
            readings = [{k: a.get(k) for k in ('claim', 'instance', 'part', 'formula')}
                        for a in ((g.get('target') or {}).get('accepted') or [])] if f == 'target' else []
            settled = (o in SETTLED or o == DIAGNOSTIC) and v is not None
            same = v is not None and cons.same_value(f, v, gv, readings)
            for x in xs:
                x['n'] += 1
                x['covered'] += settled
                x['right'] += settled and same
                x['w'][0] += w
                x['w'][1] += w * settled
                x['w'][2] += w * (settled and same)
                b = x['by_origin'][o]
                b[0] += 1
                b[1] += settled and same
                b[2] += w
                b[3] += w * (settled and same)
                if o == 'unresolved' and v is not None:
                    x['retained'][0] += 1
                    x['retained'][1] += same
            k = table[(f, o, 'named' if c in disclosed else 'not named')]
            k[0] += settled and same
            k[1] += 1
            k[2] += w * (settled and same)
            k[3] += w
        if c in thesis:
            continue
        readings = joint_reference_readings(g, G)
        for s in splits:
            j = joint.setdefault(s, {'n': 0, 'gaps': 0, 'right': 0, 'w': [0.0, 0.0]})
            if not readings:
                j['gaps'] += 1
                continue
            exact = ((fs.get('target') or {}).get('exact') or {}).get('origin', (fs.get('target') or {}).get('origin'))
            ok = r is not None and all((fs.get(f) or {}).get('origin') in SETTLED + (DIAGNOSTIC,) for f in ('target', 'cq')) \
                and exact in SETTLED + (DIAGNOSTIC,) and value('cq', r, conv) is not None \
                and any(same_reading(R, G, r, conv) for R in readings)
            j['n'] += 1
            j['right'] += ok
            j['w'][0] += w
            j['w'][1] += w * ok
    rate = lambda a, b: round(a / b, 4) if b else None

    def done(x):
        n, cov, right = x['w']
        return {'n': x['n'], 'gaps': x['gaps'], 'covered': x['covered'], 'right': x['right'],
                'coverage': rate(x['covered'], x['n']), 'correct': rate(x['right'], x['n']),
                'correct_given_a_value': rate(x['right'], x['covered']),
                'retained_on_unresolved': {'n': x['retained'][0], 'right': x['retained'][1]},
                'by_origin': {o: {'n': v[0], 'right': v[1], 'weighted': {'n': round(v[2], 4), 'right': round(v[3], 4)}}
                              for o, v in sorted(x['by_origin'].items())},
                'weighted': {'n': round(n, 4), 'covered': round(cov, 4), 'right': round(right, 4), 'coverage': rate(cov, n),
                             'correct': rate(right, n), 'correct_given_a_value': rate(right, cov)}}
    out = {'normaliser': cons._fields.NORMALISER,
           'fields': {f: {s: done(cells[(f, s)]) for s in ('not disclosed', 'disclosed', 'all') if (f, s) in cells} for f in FIELDS},
           'joint': {s: {'n': j['n'], 'gaps': j['gaps'], 'right': j['right'], 'correct': rate(j['right'], j['n']),
                         'weighted': {'n': round(j['w'][0], 4), 'right': round(j['w'][1], 4), 'correct': rate(j['w'][1], j['w'][0])}}
                     for s, j in sorted(joint.items(), key=lambda sj: ('not disclosed', 'disclosed', 'all').index(sj[0]))}}
    return (out, {'|'.join(k): {'right': v[0], 'n': v[1]} for k, v in sorted(table.items())},
            {'|'.join(k): {'right': round(v[2], 4), 'n': round(v[3], 4)} for k, v in sorted(table.items())})


# --- The run ----------------------------------------------------------------------------------------------------------

def arguments(argv):
    if not argv or argv[0].startswith('--'):
        raise SystemExit(__doc__)
    opts, given, flags, i = {}, [], set(), 1
    while i < len(argv):
        a = argv[i]
        if a in FLAGS:
            flags.add(a)
            i += 1
            continue
        if a not in OPTIONS or i + 1 >= len(argv):
            raise SystemExit('converge.py: %s is not an option, or has no value\n\n%s' % (a, __doc__))
        if a == '--provider':
            given.append(argv[i + 1])
        elif a == '--proxy-votes':                     # D166: a proxy's votes, and the developer's, one file each
            opts.setdefault(a, []).append(argv[i + 1])
        else:
            opts[a] = argv[i + 1]
        i += 2
    if '--drafter' not in opts or '--out' not in opts:
        raise SystemExit(__doc__)
    return argv[0], opts, given, flags


def frozen_lexicon_receipt(ds, provider, reviewer, required):
    """Check the installed freezer receipt. An adopted legacy vocabulary may lack one."""
    path = os.path.join(ds, 'lexicon.provenance.json')
    if not os.path.isfile(path):
        if required:
            raise SystemExit('--require-frozen-lexicon requires lexicon.provenance.json in the dataset folder')
        return {'status': 'no freezer receipt supplied'}, [], []
    doc = read(path)
    if not isinstance(doc, dict) or doc.get('format') != 'wag-lexicon-provenance/1':
        raise SystemExit('unrecognized lexicon.provenance.json')
    case = doc.get('case')
    if not isinstance(case, dict) or case.get('sha256') != digest(os.path.join(ds, 'case.json')):
        raise SystemExit('frozen case hash differs from lexicon.provenance.json')
    if doc.get('lexicon_sha256') != digest(os.path.join(ds, 'lexicon.json')):
        raise SystemExit('frozen vocabulary hash differs from lexicon.provenance.json')
    task = doc.get('task')
    bindings = task.get('inputs') if isinstance(task, dict) else None
    if not isinstance(bindings, dict) or bindings.get('items.json') != digest(os.path.join(ds, 'items.json')):
        raise SystemExit('frozen item collection hash differs from lexicon.provenance.json')
    reasons = doc.get('diagnostic')
    if not isinstance(reasons, list) or not all(isinstance(x, str) and x.strip() for x in reasons):
        raise SystemExit('invalid diagnostic field in lexicon.provenance.json')
    problems = ['diagnostic lexicon: ' + x for x in reasons]
    roles = {}
    for key, role in [('built_by', 'builder'), ('checked_by', 'checker'), ('from', 'final_author')]:
        rec = doc.get(key)
        if not isinstance(rec, dict):
            raise SystemExit('missing ' + key + ' in lexicon.provenance.json')
        roles[role] = rec.get('annotator')
    verdict = doc['checked_by'].get('verdict')
    task = doc['from'].get('pass')
    if (verdict, task) not in [('accept', 'lexicon'), ('revise', 'lexicon-adjudicate')]:
        raise SystemExit('inconsistent freezer verdict and producing pass in lexicon.provenance.json')
    author = roles.pop('final_author')
    if verdict == 'revise':
        roles['adjudicator'] = author
    elif lexicon_tools.provider_of(author) != lexicon_tools.provider_of(roles['builder']):
        raise SystemExit('accepted lexicon has conflicting builder and final author')
    problems.extend(lexicon_tools.provider_errors(list(roles.items())))
    named = {role: lexicon_tools.provider_of(who) for role, who in roles.items()}
    coders = {prov(p) for p in provider.values()}
    overlaps = []      # the lexicon roles that also code or review this run: the only problems a declaration can allow

    def overlap(role, kind, message):
        problems.append(message)
        overlaps.append({'role': role, 'provider': named[role], 'overlap': kind, 'problem': message})
    for role in ('builder', 'checker'):
        if named[role] in coders:
            overlap(role, 'codes', 'lexicon ' + role + ' also codes this dataset (' + named[role] + ')')
        if reviewer and named[role] == prov(reviewer):
            overlap(role, 'reviews', 'lexicon ' + role + ' is also the review provider (' + named[role] + ')')
    if 'adjudicator' in named:
        if named['adjudicator'] in coders:
            overlap('adjudicator', 'codes', 'lexicon adjudicator also codes this dataset (' + named['adjudicator'] + ')')
        if reviewer and named['adjudicator'] != prov(reviewer):
            overlap('adjudicator', 'not_reviewer', 'lexicon adjudicator differs from the designated review provider ('
                    + named['adjudicator'] + ', the review ' + prov(reviewer) + ')')
    return {'status': 'checked', 'sha256': digest(path), 'roles': named}, problems, overlaps


DEVIATION_KEYS = ('id', 'rule', 'text', 'declared', 'by')
OVERLAP_ROLES, OVERLAP_KINDS = ('builder', 'checker', 'adjudicator'), ('codes', 'reviews', 'not_reviewer')


def read_deviations(path):
    """A wag-declared-deviations/1 file (D150): {"format", "deviations": [{"id", "rule", "text", "declared", "by",
    "allows": [{"role", "provider", "overlap"}]}]}, refused unless every member is given. None without --deviations."""
    if path is None:
        return None
    try:
        doc = read(path)
    except (OSError, ValueError) as e:
        raise SystemExit('--deviations %s: %s' % (path, getattr(e, 'strerror', None) or e))
    devs = doc.get('deviations') if isinstance(doc, dict) else None
    if not isinstance(doc, dict) or doc.get('format') != 'wag-declared-deviations/1' or not isinstance(devs, list) or not devs:
        raise SystemExit('--deviations %s is not a list of declared deviations (wag-declared-deviations/1)' % path)
    for i, d in enumerate(devs, 1):
        if not isinstance(d, dict) or any(not isinstance(d.get(k), str) or not d[k].strip() for k in DEVIATION_KEYS):
            raise SystemExit('--deviations %s: deviation %d lacks one of %s' % (path, i, ', '.join(DEVIATION_KEYS)))
        if 'proxy' in d:                                       # D155: the owner agrees to a proxy and its votes
            px = d['proxy']
            if not isinstance(px, dict) or any(not isinstance(px.get(k), str) or not px[k].strip() for k in ('provider', 'votes_sha256')) \
                    or not re.fullmatch(r'[0-9a-f]{64}', px['votes_sha256']):
                raise SystemExit('--deviations %s: deviation %s declares a proxy (D155): it names the proxy\'s provider and '
                                 'the sha256 of the votes the owner agreed to (votes_sha256)' % (path, d['id']))
            if px.get('kind', 'proxy') not in ('proxy', 'developer'):
                raise SystemExit('--deviations %s: deviation %s declares a proxy of kind %r: a proxy (D155) or the developer '
                                 '(D166)' % (path, d['id'], px.get('kind')))
            # A proxy declaration needs no list of allowed overlaps, but its datasets, unreviewed claims and panel
            # are checked as any declaration's are (the third-party review of 21 December 2026).
            d.setdefault('allows', [])
        if 'datasets' in d and (not isinstance(d['datasets'], list) or not d['datasets']
                                or any(not isinstance(x, str) or not x.strip() for x in d['datasets'])):
            raise SystemExit('--deviations %s: deviation %s names its datasets as a list of their ids' % (path, d['id']))
        if 'unreviewed' in d:                                  # K34, D166: claims with no review, closed by the developer
            un = d['unreviewed']
            if not isinstance(un, list) or not un or any(
                    not isinstance(u, dict) or any(not isinstance(u.get(k), str) or not u[k].strip() for k in ('claim', 'why'))
                    for u in un) or 'datasets' not in d:
                raise SystemExit('--deviations %s: deviation %s names claims with no review as a list of {"claim", "why"}, '
                                 'with the datasets they are of' % (path, d['id']))
            d.setdefault('allows', [])
        if 'panel' in d:                                       # K34: the owner narrows the panel for named datasets
            pn = d['panel']
            if d.get('rule') != 'K34' or not isinstance(pn, dict) or isinstance(pn.get('min'), bool) \
                    or not isinstance(pn.get('min'), int) or not 1 <= pn['min'] <= 3 \
                    or not isinstance(pn.get('datasets'), list) or not pn['datasets'] \
                    or any(not isinstance(x, str) or not x.strip() for x in pn['datasets']):
                raise SystemExit('--deviations %s: deviation %s narrows K34\'s panel as {"min": 1 to 3, "datasets": [their '
                                 'ids]}, under rule K34' % (path, d['id']))
            d.setdefault('allows', [])
        allows = d.get('allows')
        if not isinstance(allows, list) or (not allows and not {'proxy', 'unreviewed', 'panel'} & set(d)) or any(
                not isinstance(a, dict) or a.get('role') not in OVERLAP_ROLES or a.get('overlap') not in OVERLAP_KINDS
                or not isinstance(a.get('provider'), str) or not a['provider'].strip() for a in allows):
            raise SystemExit('--deviations %s: deviation %s must list the overlaps it allows, each a role (%s), its '
                             'provider and the overlap (%s)' % (path, d['id'], ', '.join(OVERLAP_ROLES), ', '.join(OVERLAP_KINDS)))
    return {'file': os.path.abspath(path), 'sha256': digest(path), 'deviations': devs}


def for_dataset(d, dataset):
    """Whether the declared deviation d is for DATASET: every dataset when it names none."""
    return 'datasets' not in d or (dataset is not None and str(dataset) in d['datasets'])


def unreviewed_declared(declared, dataset):
    """{claim: (the deviation's id, why)} of the claims with no review that a declaration for DATASET names (K34, D166)."""
    out = {}
    for d in (declared or {}).get('deviations') or []:
        if for_dataset(d, dataset):
            for u in d.get('unreviewed') or []:
                out[u['claim']] = (d['id'], u['why'].strip())
    return out


def allowed_by(declared, o, dataset=None):
    """The id of the declared deviation that allows the overlap o (for DATASET), or None."""
    for d in (declared or {}).get('deviations') or []:
        if not for_dataset(d, dataset):
            continue
        for a in d['allows']:
            if (a['role'], prov(a['provider']), a['overlap']) == (o['role'], o['provider'], o['overlap']):
                return d['id']
    return None


def read_base_release(path, items, dataset):
    """--base-release DIR: an earlier convergence of the same dataset, its released.json and release.json, whose released
    records are fixed for this run (a run on some claims of a discussion, against an earlier release). Refused unless
    the two files are one release's (each released record is release.json's, without its status), it is not a
    diagnostic one, each record is a claim of ITEMS (items.json's) given once, and the run release.json names, where
    that run's folder is here, is of the dataset DATASET: its run.json says so, and one that cannot be read, or is no
    run's settings, is refused. Returns the release's folder, the sha256 of its two files and its records by claim."""
    def refuse(why):
        raise SystemExit('--base-release %s: %s' % (path, why))
    try:
        released, release = read(os.path.join(path, 'released.json')), read(os.path.join(path, 'release.json'))
    except (OSError, ValueError) as e:
        refuse('%s (the folder of an earlier convergence, with its released.json and release.json)' % (getattr(e, 'strerror', None) or e))
    if not isinstance(release, dict) or release.get('format') != 'wag-release/1' or not isinstance(release.get('items'), list):
        refuse('its release.json is not a release (wag-release/1)')
    if release.get('diagnostic') or release.get('tier') == 'diagnostic':
        refuse('it is a diagnostic convergence, which releases nothing')
    if release.get('interim'):
        refuse('it is an interim convergence, made between the levels of a review (D161): it is no release')
    recs = released.get('items') if isinstance(released, dict) else None
    if not isinstance(recs, list) or not all(isinstance(r, dict) and isinstance(r.get('kialo_claim_id'), str) for r in recs):
        refuse('its released.json is not an annotation file of records')
    ids = [r['kialo_claim_id'] for r in recs]
    twice = sorted(c for c, k in collections.Counter(ids).items() if k > 1)
    if twice:
        refuse('its released.json gives %s twice' % ', '.join(twice))
    view = [{k: v for k, v in r.items() if k != 'status'} for r in release['items'] if isinstance(r, dict)]
    if canonical(view) != canonical(recs):
        refuse('its released.json is not its release.json\'s records: they are not one release')
    other = [c for c in ids if c not in items]
    if other:
        refuse('%s %s not claims of this dataset\'s items.json' % (', '.join(other[:5]), 'is' if len(other) == 1 else 'are'))
    rj = os.path.join(release['run'], 'run.json') if isinstance(release.get('run'), str) and release['run'] else None
    if dataset is not None and rj:
        # A run folder that is not here (a release copied from another machine) says nothing, as before. One that is
        # here says which dataset the release was converged from, and a run.json there that cannot be read is refused:
        # before (the code review of 24 December 2026, CODE-10), it was read as a run of no dataset, and a release
        # converged from another dataset's run was taken.
        try:
            made = read(rj)
        except (FileNotFoundError, NotADirectoryError):
            made = None
        except (OSError, ValueError) as e:
            refuse('its run\'s run.json %s cannot be read (%s): it says which dataset the release was converged from'
                   % (rj, getattr(e, 'strerror', None) or e))
        if made is not None:
            st = made.get('settings', made) if isinstance(made, dict) else None
            if not isinstance(st, dict):
                refuse('its run\'s run.json %s is not a run\'s settings: it says which dataset the release was converged '
                       'from' % rj)
            if st.get('dataset') is not None and str(st.get('dataset')) != str(dataset):
                refuse('it was converged from a run of the dataset %s, not this run\'s %s' % (st.get('dataset'), dataset))
    return {'dir': os.path.abspath(path), 'released.json': digest(os.path.join(path, 'released.json')),
            'release.json': digest(os.path.join(path, 'release.json')), 'records': {r['kialo_claim_id']: r for r in recs}}


PROXY_FORMAT = 'wag-proxy-votes/1'


def read_proxy_votes(path, declared, dataset):
    """A wag-proxy-votes/1 file (D155): {"format", "dataset", "proxy": {"provider", "model"}, "agreed_by", "blind",
    "votes": [{"claim", "choice": A to E, "reason"}]}, taken only with the owner's declaration of the proxy in
    --deviations naming its provider and this file's sha256. None without --proxy-votes."""
    if path is None:
        return None
    try:
        doc = read(path)
    except (OSError, ValueError) as e:
        raise SystemExit('--proxy-votes %s: %s' % (path, getattr(e, 'strerror', None) or e))
    if not isinstance(doc, dict) or doc.get('format') != PROXY_FORMAT or not isinstance(doc.get('votes'), list) or not doc['votes']:
        raise SystemExit('--proxy-votes %s is not a list of proxy votes (%s)' % (path, PROXY_FORMAT))
    px = doc.get('proxy') if isinstance(doc.get('proxy'), dict) else {}
    if any(not isinstance(px.get(k), str) or not px[k].strip() for k in ('provider', 'model')):
        raise SystemExit('--proxy-votes %s: its proxy names no provider and model' % path)
    if dataset is not None and str(doc.get('dataset')) != str(dataset):
        raise SystemExit('--proxy-votes %s votes on dataset %s, not the run\'s %s' % (path, doc.get('dataset'), dataset))
    sha = digest(path)
    # A declaration agrees to these votes for the datasets it names, or for every dataset when it names none.
    decl = [d for d in (declared or {}).get('deviations') or [] if isinstance(d.get('proxy'), dict)
            and for_dataset(d, dataset)
            and d['proxy']['votes_sha256'] == sha and prov(d['proxy']['provider']) == prov(px['provider'])]
    if not decl:
        raise SystemExit('--proxy-votes %s: no declaration in --deviations agrees to this proxy (%s) and these votes (sha256 %s) '
                         'for dataset %s: the owner agrees to the proxy and its votes before they count (D155)'
                         % (path, px['provider'], sha[:12], dataset))
    votes = {}
    for i, v in enumerate(doc['votes'], 1):
        choice = str(v.get('choice', '')).strip().upper() if isinstance(v, dict) else ''
        if not isinstance(v, dict) or not isinstance(v.get('claim'), str) or choice not in ('A', 'B', 'C', 'D', 'E') \
                or not isinstance(v.get('reason'), str) or not v['reason'].strip():
            raise SystemExit('--proxy-votes %s: vote %d needs a claim, a choice from A to E and a reason' % (path, i))
        if v['claim'] in votes:
            raise SystemExit('--proxy-votes %s: %s is voted twice' % (path, v['claim']))
        votes[v['claim']] = dict(v, choice=choice)
    return {'file': os.path.abspath(path), 'sha256': sha, 'proxy': {'provider': px['provider'], 'model': px['model']},
            'agreed_by': doc.get('agreed_by'), 'blind': doc.get('blind') is True, 'deviation': decl[0]['id'], 'votes': votes,
            'kind': decl[0]['proxy'].get('kind', 'proxy')}


def read_proxies(paths, declared, dataset):
    """Every --proxy-votes file (D155; D166: the developer's too), each with its declaration; a claim voted in two files
    is refused. The first file's keys stand for all at the top, as with one file; 'sources' lists each, and each vote
    names its own ('_src'). None without --proxy-votes."""
    if not paths:
        return None
    srcs = [read_proxy_votes(p, declared, dataset) for p in paths]
    votes = {}
    for s in srcs:
        for c, v in s['votes'].items():
            if c in votes:
                raise SystemExit('--proxy-votes: %s is voted in two files (%s and %s)' % (c, votes[c]['_src']['file'], s['file']))
            votes[c] = dict(v, _src=s)
    return dict({k: srcs[0][k] for k in ('file', 'sha256', 'proxy', 'agreed_by', 'blind', 'deviation', 'kind')},
                votes=votes, sources=srcs)


SESSION_FORMAT = 'wag-session-parents/1'


def read_session_parents(path):
    """--session-parents (D161 as amended): {child: (the claims reviewed before it in its session, the parents its
    session shows by their review's reading)}. None without the option."""
    if path is None:
        return None
    try:
        doc = read(path)
    except (OSError, ValueError) as e:
        raise SystemExit('--session-parents %s: %s' % (path, getattr(e, 'strerror', None) or e))
    ss = doc.get('sessions') if isinstance(doc, dict) else None
    if not isinstance(doc, dict) or doc.get('format') != SESSION_FORMAT or not isinstance(ss, list) or not ss or any(
            not isinstance(s, dict) or not isinstance(s.get('claims'), list) or not s['claims']
            or not isinstance(s.get('shown', []), list)
            or any(not isinstance(c, str) for c in s['claims'] + s.get('shown', [])) for s in ss):
        raise SystemExit('--session-parents %s is not a list of review sessions (%s: each its claims in order, and the '
                         'parents it shows by their review\'s reading)' % (path, SESSION_FORMAT))
    out = {}
    for s in ss:
        for i, c in enumerate(s['claims']):
            if c in out:
                raise SystemExit('--session-parents %s: %s is in two sessions, or twice in one' % (path, c))
            out[c] = (set(s['claims'][:i]), set(s.get('shown', [])))
    # D166: a child the developer checked against a parent's settled record, after the round (its target on that parent
    # is a part the record has, or is left unresolved, which D162 drops), with the reason; it stands as a session child.
    for s in ss:
        for k in s.get('checked') or []:
            if not (isinstance(k, dict) and isinstance(k.get('claim'), str) and isinstance(k.get('parent'), str)
                    and isinstance(k.get('why'), str) and k['why'].strip()):
                raise SystemExit('--session-parents %s: a checked child names its claim, its parent and why' % path)
            before, shown = out.setdefault(k['claim'], (set(), set()))
            shown.add(k['parent'])
    return out


def main(argv):
    run, opts, given, flags = arguments(argv)
    drafter, out = opts['--drafter'], opts['--out']
    interim = '--interim' in flags
    if interim and '--review-all' in flags:
        raise SystemExit('--interim converges a run between the levels of its review (D161), so that the next level\'s parents '
                         'file shows its parents\' settled records. It is not the final convergence, which takes --review-all '
                         'and an alignment of every proposal (a proxy\'s votes it takes, D161 as amended)')
    accept, least = float(opts.get('--accept', '0.99')), int(opts.get('--min-providers', '3'))
    min_train = int(opts.get('--min-train', '50'))
    rj = read(os.path.join(run, 'run.json'))
    st = rj.get('settings', rj)

    # Providers (K19): each pass and the reviewer by their real provider; a reviewer of an annotating provider, and
    # identical passes of two providers, only in a diagnostic run.
    provider = {p['name']: p.get('provider') for p in st.get('annotators') or [] if isinstance(p, dict) and p.get('name')}
    rv = st.get('reviewer') if isinstance(st.get('reviewer'), dict) else {}
    rv_name, rv_provider, overrides = rv.get('name') or None, rv.get('provider'), {}
    for g in given:
        n, sep, p = g.partition('=')
        if not sep or not n or not p.strip():
            raise SystemExit('--provider takes NAME=PROVIDER, not %r' % g)
        if n in provider:
            provider[n] = p
        elif n == rv_name:
            rv_provider = p
        else:
            raise SystemExit('--provider %s: %s is neither an annotator nor the reviewer of the run' % (g, n))
        overrides[n] = p
    if drafter not in provider:
        raise SystemExit('the drafter %s is not an annotator of the run' % drafter)
    unnamed = [n for n, p in provider.items() if prov(p) in NO_PROVIDER]
    if unnamed:
        raise SystemExit('name the real provider of %s with --provider NAME=PROVIDER (relay.py passes run as "command")' % ', '.join(unnamed))
    if rv_name and prov(rv_provider) in NO_PROVIDER:
        raise SystemExit('name the reviewer\'s real provider with --provider %s=PROVIDER: run.json says %r, and K19 asks for '
                         'a provider that annotated nothing (the review of revision 2, A W23)' % (rv_name, rv_provider))
    diagnostic = []
    if rv_name and prov(rv_provider) in {prov(p) for p in provider.values()}:
        why = 'the reviewer %s is of the provider %s, which also annotated: K19 asks for a provider that annotated nothing' % (rv_name, rv_provider)
        if '--diagnostic' not in flags:
            raise SystemExit(why + ' (refused: a --diagnostic run may, and releases nothing)')
        diagnostic.append(why)
    reviewer_annotated = bool(diagnostic)

    # The dataset and the passes, raw.
    ds = st.get('dataset_dir') or B2
    if not os.path.isdir(ds):
        raise SystemExit('the dataset folder %s that run.json names is not here' % ds)
    items_path = opts.get('--items') or os.path.join(ds, 'items.json')
    items_doc = read(items_path)
    items = items_doc['items']
    ids = [it['kialo_claim_id'] for it in items]
    # The run's claims (run.json's items, `wag-llm annotate --only`), every claim of the items file where it names none.
    # Before (the third party's review of the test design, 23 December 2026, F09), an assignment of none was read as
    # every claim, and a claim the items file does not hold was dropped unseen; nor was a claim twice in the items file,
    # or in a pass, said (a pass's second record of a claim took the first one's place).
    twice = sorted(c for c, k in collections.Counter(ids).items() if k > 1)
    if twice:
        raise SystemExit('%s gives %s twice: a claim is one item' % (items_path, ', '.join(twice[:10])))
    assigned = st.get('items')
    if assigned is None:
        wanted = set(ids)
    else:
        if not isinstance(assigned, list) or not all(isinstance(c, str) for c in assigned):
            raise SystemExit("run.json's items are not a list of claim ids")
        if not assigned:
            raise SystemExit("run.json assigns no claims (items: []): a run of none converges nothing; leave its items "
                             "out to assign every claim of %s" % items_path)
        twice = sorted(c for c, k in collections.Counter(assigned).items() if k > 1)
        if twice:
            raise SystemExit("run.json assigns %s twice" % ', '.join(twice[:10]))
        unknown = [c for c in assigned if c not in set(ids)]
        if unknown:
            raise SystemExit("run.json assigns %s, which %s does not hold" % (
                ', '.join(unknown[:10]) + (' and %d more' % (len(unknown) - 10) if len(unknown) > 10 else ''), items_path))
        wanted = set(assigned)
    order = [it['kialo_claim_id'] for it in items if it['kialo_claim_id'] in wanted]
    thesis = {it['kialo_claim_id'] for it in items if not it.get('kialo_parents')}
    # A run on some claims of a discussion, against an earlier release of it (--base-release): the release's records are
    # fixed (targets, and records of the assembled discussion), and the run's own claims, those its passes coded
    # (run.json's items: `wag-llm annotate --only`), are none of them.
    base_rel = read_base_release(opts['--base-release'], {it['kialo_claim_id'] for it in items}, st.get('dataset')) \
        if '--base-release' in opts else None
    fixed = base_rel['records'] if base_rel else None
    if base_rel:
        again = [c for c in order if c in fixed]
        if again:
            raise SystemExit('--base-release %s releases %s, %s of this run: a run against an earlier release codes only claims that '
                             'release does not release; its records are fixed, never coded, voted on, reviewed or released again'
                             % (base_rel['dir'], ', '.join(again[:10]) + (' and %d more' % (len(again) - 10) if len(again) > 10 else ''),
                                'a claim' if len(again) == 1 else 'claims'))
    A = {}
    for n in provider:
        p = os.path.join(run, 'annotations', file_name(n) + '.json')
        if os.path.exists(p):
            recs = read(p)['items']
            twice = sorted(c for c, k in collections.Counter(it['kialo_claim_id'] for it in recs).items() if k > 1)
            if twice:
                raise SystemExit('%s gives %s twice: a pass has one record of a claim (F09)' % (p, ', '.join(twice[:10])))
            A[n] = {it['kialo_claim_id']: it for it in recs}
    if drafter not in A:
        raise SystemExit('no annotations of the drafter %s in %s' % (drafter, run))

    def refused(why):
        """A run that may only be a diagnostic one: refused, or, with --diagnostic, said in status.json."""
        if '--diagnostic' not in flags:
            raise SystemExit(why + ': refused; a --diagnostic run may, and releases nothing')
        diagnostic.append(why)
    lexicon_receipt, lexicon_problems, overlaps = frozen_lexicon_receipt(
        ds, provider, rv_provider, '--require-frozen-lexicon' in flags)
    declared = read_deviations(opts.get('--deviations'))
    applied = [dict(o, deviation=allowed_by(declared, o, st.get('dataset'))) for o in overlaps
               if allowed_by(declared, o, st.get('dataset'))]
    for problem in lexicon_problems:
        if problem not in {o['problem'] for o in applied}:
            refused(problem)
    deviations = dict(declared, applied=applied) if declared else None
    # Two providers' passes that are one, but for their free text (FREE_TEXT): a copy with its notes reworded is a copy
    # (the reviews of revision 3: B conv W1; verifier V1).
    identical = []
    for x, y in itertools.combinations(sorted(A), 2):
        if prov(provider[x]) != prov(provider[y]):
            k = sum(1 for c in order if c in A[x] and c in A[y] and canonical(structured(A[x][c])) == canonical(structured(A[y][c])))
            if 2 * k > len(order):
                identical.append([x, y, k])
    if identical:
        why = '; '.join('%s (%s) and %s (%s) give identical records, but for their free text, on %d of %d claims'
                        % (x, provider[x], y, provider[y], k, len(order)) for x, y, k in identical)
        if '--diagnostic' not in flags:
            raise SystemExit(why + ': two providers\' passes that are one are not independent votes (the review of revision 2, '
                             'A W3); refused: a --diagnostic run may, and releases nothing')
        diagnostic.append('identical passes: ' + why)
    # The reviews, read as the alignment task reads them (tasks.py): --align rewrites the records they write whole, whose
    # proposals the task collected beside the passes' (the independent review of 6 December, E3).
    rp = lexicon_tools.tasks.review_file(run, rv_name) if rv_name else None
    reviews = lexicon_tools.tasks.reviews(run, rv_name)
    # The reviewer writes its own reading of a claim before it reads the passes (change 3; K25). A run whose reviewer
    # did not (made before revision 3, or with wag-llm's --no-own) is refused, unless --diagnostic: then it releases
    # nothing. Nor is the flag enough (R3.1 §1.2): each claim reviewed must have its reading in review/own-NAME.json.
    if reviews and not st.get('own_reading'):
        refused('the reviewer %s reviewed without writing its own reading first (K25, change 3)' % rv_name)
    op = os.path.join(run, 'review', 'own-' + file_name(rv_name) + '.json') if rv_name else None
    reviewed = [c for c in order if c in reviews and not reviews[c].get('error')]
    own = own_readings(op, order, items_doc, ds) if op else dict.fromkeys(order, 'the run has no reviewer')
    # A proxy vote (D155): the owner's declared proxy closes the claims the review gave to a person. Its provider has no
    # other role in the run, and each vote names such a claim and one of its readings.
    proxy = read_proxies(opts.get('--proxy-votes'), declared, st.get('dataset'))
    sessions = read_session_parents(opts.get('--session-parents'))   # D161 as amended (13 December)
    for src_ in (proxy or {}).get('sources') or []:
        if src_['kind'] == 'developer':                # D166: the developer, declared apart, at the owner's word
            continue
        p_ = prov(src_['proxy']['provider'])
        roles_ = sorted(set(['%s (%s)' % (n, x) for n, x in provider.items() if prov(x) == p_]
                            + (['the reviewer %s (%s)' % (rv_name, rv_provider)] if rv_name and prov(rv_provider) == p_ else [])
                            + ['the lexicon %s (%s)' % (r, x) for r, x in (lexicon_receipt.get('roles') or {}).items()
                               if isinstance(x, str) and prov(x) == p_]))
        if roles_:
            raise SystemExit('--proxy-votes: the proxy\'s provider %s has a role in the run (%s): a proxy is of a provider '
                             'with no other role (D155)' % (src_['proxy']['provider'], ', '.join(roles_)))
    excused = unreviewed_declared(declared, st.get('dataset'))      # K34, D166: claims with no review, declared
    if proxy:
        for c, v in proxy['votes'].items():
            r = reviews.get(c)
            if c not in order:
                raise SystemExit('--proxy-votes: %s is not a claim of the run' % c)
            if (not r or r.get('error')) and c in excused:
                # K34, D166 (the owner, 16 December): the developer's vote closes a declared claim that has no review,
                # naming the pass whose record it takes, as no review lettered the readings.
                if v['_src']['kind'] != 'developer':
                    raise SystemExit('--proxy-votes: %s has no review: only the developer\'s vote (D166) closes such a claim, '
                                     'declared (%s)' % (c, excused[c][0]))
                if not isinstance(v.get('pass'), str) or v['pass'] not in A or c not in A[v['pass']]:
                    raise SystemExit('--proxy-votes: %s has no review, so its vote names the pass whose record it takes '
                                     '("pass"), and %r is no pass with a record of it' % (c, v.get('pass')))
                continue
            if not r or r.get('error') or not r.get('needs_human'):
                raise SystemExit('--proxy-votes: the review did not give %s to a person, so it is not voted (D155)' % c)
            letters = r.get('letters') if isinstance(r.get('letters'), dict) else {}
            if v['choice'] == 'E':
                adj = r.get('adjudicated')
                if not (isinstance(adj, dict) and isinstance(adj.get('instances'), list) and adj['instances']):
                    raise SystemExit('--proxy-votes: %s votes E, but the review wrote no complete record of it' % c)
            elif letters.get(v['choice']) not in A or c not in A[letters[v['choice']]]:
                raise SystemExit('--proxy-votes: %s votes %s, which names no reading of it' % (c, v['choice']))
    lacking = [c for c in reviewed if own[c]]
    if lacking:
        refused('the reviewer %s reviewed %d claims without its own reading of them, written before the review (K25, change 3; '
                'R3.1 §1.2): %s' % (rv_name, len(lacking), '; '.join('%s: %s' % (c, own[c]) for c in lacking[:5])
                                     + ('; and %d more' % (len(lacking) - 5) if len(lacking) > 5 else '')))

    # Wave 0's run profile (K34): every claim reviewed, read first, by a panel of three providers besides the drafter's.
    dp = provider[drafter]
    if '--review-all' in flags:
        unreviewed = [c for c in order if (c not in reviewed or own[c]) and not (
            c in excused and (proxy or {}).get('votes', {}).get(c, {}).get('pass'))]
        if unreviewed:
            refused('--review-all: %d of the run\'s %d claims have no review with the reviewer\'s own reading before it (K34, '
                    'K25: wave 0 reviews every claim): %s' % (len(unreviewed), len(order), ', '.join(unreviewed[:10])
                                                              + (' and %d more' % (len(unreviewed) - 10) if len(unreviewed) > 10 else '')))
        incomplete = lexicon_tools.tasks.incomplete(run, st, list(provider), sorted(wanted))
        if incomplete:
            refused('--review-all: incomplete coding passes: ' + '; '.join(incomplete))
        panel = sorted({prov(provider[n]) for n in A if prov(provider[n]) != prov(dp)})
        # The owner may make the panel smaller for named datasets, as a declared deviation ("rule": "K34", "panel": {"min",
        # "datasets"}; wave 2's deviation 7, 12 December: three coders, the reviewer's own reading among them).
        least_panel = 3
        for d in (declared or {}).get('deviations') or []:
            pn = d.get('panel') if d.get('rule') == 'K34' else None
            if isinstance(pn, dict) and str(st.get('dataset')) in [str(x) for x in pn.get('datasets') or []]:
                least_panel = min(least_panel, int(pn.get('min', 3)))
        if len(panel) < least_panel:
            refused('--review-all: %d providers besides the drafter\'s annotated (%s), fewer than the %s of wave 0\'s panel '
                    '(K19, K34)%s' % (len(panel), ', '.join(panel) or 'none', 'three' if least_panel == 3 else least_panel,
                                      '' if least_panel == 3 else ', as the owner declared for this dataset'))

    # The proposals of new atoms the passes made, and the reviewer's records, as the alignment task collects them (R3.1
    # §1.1; the independent review of 6 December, E3: a record the reviewer wrote whole is rewritten by the alignment too).
    proposed = proposals(run)
    # --interim (D161): between the levels of the review, the alignment is the one made after the passes (or after an
    # earlier level), and the atoms the review's records proposed since are not aligned yet. They are left as written,
    # each with its English, until the final alignment, made from the complete run, aligns them with the rest; a record
    # whose such atom is a spelling the alignment so far, or the lexicon, gives another meaning is held. Any other
    # difference from the proposals the alignment was made from is refused, as without --interim.
    late = []
    if interim and rv_name:
        label = lexicon_tools.tasks.review_pass(rv_name)
        made_keys = set()
        if '--align' in opts:
            try:
                made_keys = {(p.get('pass'), p.get('claim'), p.get('atom')) for p in read(opts['--align']).get('proposals') or []
                             if isinstance(p, dict)}
            except (OSError, ValueError, AttributeError):
                made_keys = set()                       # read_alignment says what is wrong with the file
        late = [p for p in proposed if p['pass'] == label and (p['pass'], p['claim'], p['atom']) not in made_keys]
    aligned_now = [p for p in proposed if p not in late]
    if aligned_now and '--align' not in opts:
        label = lexicon_tools.tasks.review_pass(rv_name) if rv_name else None
        who = ' and '.join(w for w, y in (('the passes', any(p['pass'] != label for p in aligned_now)),
                                          ('the review', any(p['pass'] == label for p in aligned_now))) if y)
        raise SystemExit('%s %s %d new atoms (%s): align them first (tasks.py atoms-align, then align.py; D142, as '
                         'amended), and give the alignment with --align' % (who, 'proposes' if who == 'the review' else 'propose',
                                                                             len(aligned_now), ', '.join(sorted({str(p['atom']) for p in aligned_now}))))
    if '--diagnostic' in flags and not diagnostic:
        diagnostic.append('the run is marked --diagnostic, and its records never enter a release (K19)')

    # An atom alignment, before any value is read (§1.5).
    alignment, deferred = None, {}
    if '--align' in opts:
        try:
            lex = read(os.path.join(ds, 'lexicon.json'))
        except (OSError, ValueError) as e:
            raise SystemExit('--align needs the dataset\'s lexicon.json: %s' % (getattr(e, 'strerror', None) or e))
        amap, new, adoc = read_alignment(opts['--align'], run, lex, aligned_now)
        # The word match by pass (16 December): a pass's own map of the atoms aligned by pass, beside the map; the
        # reviewer's records by the map of its name among the proposals (review:NAME).
        by_pass = adoc.get('by_pass') or {}
        rv_pass = lexicon_tools.tasks.review_pass(rv_name) if rv_name else None
        raw = agreement(A, drafter, order)
        rewritten = {}
        for n in A:
            rewritten[n] = 0
            nmap = dict(amap, **by_pass.get(n, {}))
            for c in list(A[n]):
                A[n][c], k = align_record(A[n][c], nmap, new, lex)
                rewritten[n] += k
        rewritten['the reviewer'] = 0
        rmap = dict(amap, **by_pass.get(rv_pass, {})) if rv_pass else amap
        for c, r in list(reviews.items()):
            if isinstance(r.get('adjudicated'), dict):
                adj, k = align_record(r['adjudicated'], rmap, new, lex)
                reviews[c] = dict(r, adjudicated=adj)
                rewritten['the reviewer'] += k
        aligned = agreement(A, drafter, order)
        # The atoms it deferred, their proposals' senses differing (W6, W7): no map rewrites them, and each record that
        # reads one is held below, with the claims it holds.
        deferred = {d['atom']: d['why'].strip() for d in adoc.get('deferred') or []}
        alignment = {'file': os.path.abspath(opts['--align']),
                     'sha256': digest(opts['--align']),
                     'atoms_mapped': len(amap), 'new_atoms': sorted(new), 'decisions': len(adoc.get('decisions') or []),
                     'by_pass': {pn: sorted(pm) for pn, pm in sorted(by_pass.items())},
                     'from': adoc.get('from'), 'inputs': adoc.get('inputs'), 'proposals': len(proposed), 'rewritten': rewritten,
                     'merges': merges(adoc, proposed),
                     'deferred': [{'atom': a, 'why': w, 'english': sorted({canonical(p['english']): p['english'] for p in proposed
                                                                            if p['atom'] == a}.values(), key=canonical),
                                   'records': []} for a, w in deferred.items()],
                     'agreement': {n: {f: {'raw': raw[n][f], 'aligned': aligned[n][f]} for f in AGREE} for n in raw}}
    else:
        amap, new, lex = {}, {}, None
    # --interim: the review's proposals made after the alignment, left as written; a record whose proposal is a spelling
    # the alignment so far or the lexicon gives another English is held (one spelling, one meaning: W5, W6).
    interim_held = collections.defaultdict(list)
    if interim:
        # Each of the review's later proposals is held against the lexicon: --interim needs it, as --align does (which
        # read it above, and refuses one it cannot read). Before (the code review of 24 December 2026, CODE-10), a
        # lexicon that could not be read was read as none, and no proposal was held against it.
        if lex is None:
            lpath = os.path.join(ds, 'lexicon.json')
            try:
                lex = read(lpath)
            except (OSError, ValueError) as e:
                raise SystemExit('--interim needs the dataset\'s lexicon.json, to hold the review\'s later proposals against '
                                 'it: %s: %s' % (lpath, getattr(e, 'strerror', None) or e))
        if not isinstance(lex, dict):
            raise SystemExit('--interim needs the dataset\'s lexicon.json, to hold the review\'s later proposals against it: '
                             'it is not a lexicon ({"atom": "English", ...})')
        for p in late:
            a, en = p['atom'], p['english']
            given_ = [('the lexicon', lex[a])] if a in lex else []
            given_ += [('the alignment\'s new atoms', new[a])] if a in new else []
            given_ += [('%s\'s proposal' % q['pass'], q['english']) for q in aligned_now if q['atom'] == a and a in amap]
            other = sorted({'%s: %r' % (w, e) for w, e in given_ if canonical(e) != canonical(en)})
            if other:
                interim_held[p['claim']].append(INTERIM_CLASH % (a, en, '; '.join(other)))

    # The disclosed claims (§1.4): the claims an instrument shows by id or shows an annotation of.
    dpath = os.path.join(ds, 'disclosed.json')
    if os.path.exists(dpath):
        dd = read(dpath)
        if not (isinstance(dd, dict) and dd.get('format') == 'wag-disclosed/1' and isinstance(dd.get('claims'), list)
                and all(isinstance(c, str) for c in dd['claims'])):
            raise SystemExit('%s is not a disclosed.json: {"format": "wag-disclosed/1", "claims": [...], "why": "..."}' % dpath)
        disclosed, dfrom, dwhy = set(dd['claims']) & set(order), dpath, dd.get('why')
    else:
        guide = os.path.join(ds, 'guidelines.md')
        guide = guide if os.path.exists(guide) else os.path.join(B2, 'guidelines.md')
        with open(guide, encoding='utf-8') as fh:
            disclosed = set(re.findall(r'\b\d+\.\d+\b', fh.read())) & set(order)
        dfrom, dwhy = guide, "no disclosed.json: the ids the guidelines name among the run's own items"

    # The votes: each other provider's value against the drafter's, sessions of a provider joined by majority.
    units, raw_votes, dval = [], collections.defaultdict(dict), {}
    for cid in order:
        d = A[drafter].get(cid)
        for f in FIELDS:
            if cid in thesis and f in RELATION:
                continue
            dv = value(f, d, A[drafter])
            if dv is None:
                continue
            u = (cid, f)
            units.append(u)
            dval[u] = dv
            for n, recs in A.items():
                if n != drafter and prov(provider[n]) != prov(dp):
                    v = value(f, recs.get(cid), recs)
                    if v is not None:
                        raw_votes[prov(provider[n])].setdefault(u, []).append(1 if cons.same_value(f, v, dv) else 0)
    votes = {p: {u: int(vs.count(1) > vs.count(0)) for u, vs in byu.items() if vs.count(1) != vs.count(0)}
             for p, byu in raw_votes.items()}
    train = [u for u in units if u[0] not in disclosed]
    voted_train = sum(1 for u in train if any(u in votes[p] for p in votes))
    trained = voted_train >= min_train
    # Each field's own training units (A W6; B W1, conv W2): its voters' rates are learnt from these alone.
    own_train = {f: sum(1 for u in train if u[1] == f and any(u in votes[p] for p in votes)) for f in FIELDS}
    q, _, rho, _ = cons.combine(units, votes, train=train)

    # Each claim's fields, its record after the reviewer's decisions, and the pass its targets follow.
    conv, status, source, follow = {}, {}, {}, {}
    for cid in order:
        d = A[drafter].get(cid)
        fs = {}
        for f in FIELDS:
            u = (cid, f)
            if cid in thesis and f in RELATION:
                fs[f] = {'origin': 'not voted', 'applicable': False, 'why': 'the thesis has no relation (guidelines §4)'}
            elif d is None:
                fs[f] = {'origin': 'not voted', 'why': 'the drafter has no record of it'}
            elif u not in dval:
                fs[f] = {'origin': 'not voted', 'why': 'the drafter leaves it unresolved (D102)' if f in RELATION else
                         'the drafter gives no %s' % ('narrative form' if f == 'narrative' else 'value')}
            else:
                vs = {p: votes[p][u] for p in sorted(votes) if u in votes[p]}
                ok = trained and own_train[f] > 0 and q[u] >= accept and len(vs) >= least and all(vs.values())
                fs[f] = {'origin': 'consensus' if ok else 'contested', 'value': dval[u], 'posterior': round(q[u], 4),
                         'votes': {p: 'accept' if v else 'reject' for p, v in vs.items()}}
                if ok:
                    fs[f]['why'] = 'K25: posterior %s at least %s, %d providers voted, each accepts%s' % (
                        round(q[u], 4), accept, len(vs), '; on its claim and part' if f == 'target' else '')
                else:
                    fs[f]['why'] = fs[f]['contested'] = (
                        'fewer than --min-train training units: no field is consensus by its posterior' if not trained else
                        'the field has no training unit of its own: its voters\' rates for it are the priors alone, so it '
                        'goes to the reviewer (A W6; B W1)' if not own_train[f] else
                        'only %d providers voted, fewer than %d' % (len(vs), least) if len(vs) < least else
                        'a provider rejects it' if not all(vs.values()) else 'its posterior is below %s' % accept)
        rv_c = reviews.get(cid)
        vote = (proxy or {}).get('votes', {}).get(cid)
        rec, src, fol = settle(cid, fs, A, drafter, rv_c, vote)
        opened_by_review = False
        if ('--open-by-review' in flags and vote is None and rv_c and not rv_c.get('error') and not rv_c.get('needs_human')
                and rec is not None and d102_open(rec)):
            # D155's rule for a reading whose relation is open under D102, applied to the review from change 4 (the register
            # deferred it "for the next gated change"): the review's record leaves the relation open, so role, question and
            # target are closed open where the record gives no value; the owner's guardrail below then keeps it open only where
            # D144 resolves the target and the parent record lacks a formula to target (K27).
            for f in OPEN_FIELDS:
                x = fs.get(f)
                if x is not None and x.get('applicable', True) and value(f, rec, {}) is None:
                    x.update(origin='not voted' if x['origin'] == 'not voted' else 'adjudicated', open='D102',
                             why=x.get('why', '') + '; ' + OPEN_REVIEW if x.get('why') else OPEN_REVIEW)
                    opened_by_review = True
        for x in fs.values():
            if x['origin'] == 'contested':                         # every path settles it; kept in case one does not
                x.update(origin='unresolved', why='not settled (K27)')
        review = {'outcome': 'not reviewed' if rv_c is None else 'failed' if rv_c.get('error') else 'reviewed',
                  'own_reading': own[cid] is None}
        if review['outcome'] == 'reviewed' and own[cid]:
            review['why_no_own_reading'] = own[cid]
        if review['outcome'] == 'reviewed' and rv_c.get('needs_human'):
            review['needs_human'] = True
        if opened_by_review:
            review['relation'] = 'open (D102)'                     # D155's rule for reviews (--open-by-review)
        parts = kept(fs, rv_c, src, A, cid)
        if rec is None:
            status[cid] = {'record': 'none', 'why': 'the drafter has no record of it, and no review gives a complete one',
                           'fields': fs, 'review': review}
            continue
        conv[cid], source[cid], follow[cid] = copy.deepcopy(rec), src, fol
        status[cid] = {'record': src, 'fields': fs, 'review': review}
        if vote is not None:
            vs_ = vote['_src']
            status[cid]['proxy_vote'] = dict({'choice': vote['choice'], 'record': src, 'reason': vote['reason'].strip(),
                                              'proxy': vs_['proxy'], 'deviation': vs_['deviation'], 'blind': vs_['blind']},
                                             **({'kind': 'developer'} if vs_['kind'] == 'developer' else {}))
            if vote.get('pass') and cid in excused and (rv_c is None or rv_c.get('error')):
                status[cid]['proxy_vote']['pass'] = vote['pass']                     # K34, D166
                review['declared'] = 'no review, declared by %s (K34): %s; closed by the developer\'s vote (D166)' % excused[cid]
            if any(x.get('open') == 'D102' for x in fs.values()):
                status[cid]['proxy_vote']['relation'] = 'open (D102)'    # D155, amended 7 December
        if parts:
            status[cid]['parts'] = parts

    # Targets (D144), then each field's value from the final records (D E4).
    for_review, moved, second_links = resolve_targets(order, conv, source, follow, A, fixed)
    if base_rel:
        # The targets of the run's records that name a record of the base release and that D144 resolved there.
        unresolved = {(t['claim'], t['where']) for t in for_review} | {(x['claim'], x['where']) for x in second_links}
        into = 0
        for cid in order:
            if cid not in conv:
                continue
            t = conv[cid].get('target') if isinstance(conv[cid].get('target'), dict) else {}
            a = t.get('actual') if isinstance(t.get('actual'), dict) else {}
            named_ = [('its target', a.get('claim'))] + [('its target in %s' % o.get('claim_id'), o.get('claim_id')) for o in further(conv[cid])]
            named_ += [('its challenge %d' % (k + 1), claim_of(x.get('instance'))) for k, x in enumerate(conv[cid].get('challenges') or [])
                       if isinstance(x, dict)]
            into += sum(1 for w, n in named_ if n in fixed and (cid, w) not in unresolved)
        base_rel['targets_resolved_into_it'] = into
    for t in for_review:
        x = status[t['claim']]['fields']['target']
        if t['where'] == 'its target' and x.get('applicable', True):
            if x['origin'] == 'not voted':
                x['why'] += '; D144: ' + t['why']
            else:
                x.pop('open', None)                          # a target D144 cannot resolve is not open under D102
                x.update(origin='unresolved', why='D144: %s; listed for review (K27)' % t['why'])
    # D155's open relation, the owner's stricter guardrail (7 December): kept open only where D144 resolves the target
    # and the parent record lacks a formula to target; else each field the reading leaves without a value is
    # unresolved (K27), and the claim is held.
    failed = {t['claim'] for t in for_review if t['where'] == 'its target'}
    for cid, s in status.items():
        fs_ = s.get('fields') or {}
        if not any(x.get('open') == 'D102' for x in fs_.values()):
            continue
        why = open_refused(cid, {**fixed, **conv} if fixed else conv, failed)
        if why:
            for f in OPEN_FIELDS:
                x = fs_.get(f) or {}
                if x.pop('open', None) == 'D102':
                    x.update(origin='unresolved', why=why)
            (s.get('proxy_vote') or {}).pop('relation', None)
            (s.get('review') or {}).pop('relation', None)
    # The atoms the alignment deferred (W6, W7 of the independent review of 6 December): a spelling whose proposals mean
    # different things is aligned to no atom, and a record that reads one would be released with one meaning standing for
    # the other. Each such record keeps it as written, says where it reads it (status.json's "deferred") and is held;
    # its target is unresolved where the target's formula reads one. A field no atom enters (scheme, fit, role,
    # polarity, question, narrative form) keeps its origin.
    for cid in order:
        reads = deferred_reads(conv[cid], deferred) if deferred and cid in conv else {}
        if not reads:
            continue
        status[cid]['deferred'] = [{'atom': a, 'where': reads[a], 'why': DEFERRED % a} for a in sorted(reads)]
        for d in alignment['deferred']:
            if d['atom'] in reads:
                d['records'].append(cid)
        hit = '; '.join(DEFERRED % a for a in sorted(reads) if 'target.actual.formula' in reads[a])
        x = status[cid]['fields']['target']
        if hit and x.get('applicable', True):
            if x['origin'] in ('not voted', 'unresolved'):
                x['why'] += '; ' + hit
            else:
                x.update(origin='unresolved', why=hit)
    for cid, s in status.items():
        r = conv.get(cid)
        if moved.get(cid):
            s['targets'] = moved[cid]
        for f, x in s['fields'].items():
            if reviewer_annotated and x['origin'] == 'adjudicated':
                x['origin'] = DIAGNOSTIC
            if x.get('applicable', True) and x['origin'] != 'not voted':
                x['value'] = value(f, r, conv)
                posterior_of(f, x, dval.get((cid, f)))             # the value the posterior and votes are of
            x['status'] = x['origin']                              # version 1's name of it, for its readers
        # The target's exact part (its instance and formula): the field is voted on its claim and part (K25), so a
        # consensus there says nothing of an instance the reviewer escalated or changed (B E2, conv E3).
        x = s['fields']['target']
        if x.get('applicable', True):
            o, why = x['origin'], 'as its claim and part (K25: the target is voted on them)'
            d = A[drafter].get(cid)
            if s.get('proxy_vote') and o in SETTLED:
                o, why = 'closed', 'as the reading the proxy chose (D155)' + (', its formula open under D102'
                                                                              if x.get('open') == 'D102' else '')
            elif o == 'consensus' and (x.get('reviewer_choice') or {}).get('escalated'):
                o, why = 'escalated', 'the reviewer asked for a person on the target, choosing %s: no person in the pilot ' \
                                      '(K27, D143)' % x['reviewer_choice']['annotator']
            elif o == 'consensus' and r is not None and d is not None and s['record'] != drafter \
                    and exact_target(r, conv) != exact_target(d, A[drafter]):
                o, why = 'adjudicated', 'the record taken (%s) changes the drafter\'s instance or formula of a target every ' \
                                        'provider gave on its claim and part' % s['record']
            x['exact'] = {'origin': o, 'why': why}

    # converged.json, and validate.py's findings on each record.
    os.makedirs(out, exist_ok=True)
    base = read(os.path.join(run, 'annotations', file_name(drafter) + '.json'))
    doc = {k: v for k, v in base.items() if k != 'items'}
    doc.update(annotator='converged', items=[conv[c] for c in order if c in conv])
    cpath = os.path.join(out, 'converged.json')
    with open(cpath, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    per, file_findings, checked = formal_check(cpath, set(conv), items_doc, ds, fixed)
    for cid, s in status.items():
        s['formal'] = (per.get(cid, []) if checked else ['validate.py did not check the records: ' + '; '.join(file_findings)]) \
            if cid in conv else None
        s.update(replay=None, source_checked=False, person_verified=False)
        s['reasons_complete'] = reasons_complete(conv[cid]) if cid in conv else None      # K22: it holds nothing

    # The release view (§1.6): every voted field consensus or adjudicated, no formal finding, its targets resolved.
    held = {}
    for cid in order:
        s = status[cid]
        if cid not in conv:
            continue
        why = ['%s is %s' % (f, x['origin']) for f, x in s['fields'].items()
               if x.get('applicable', True) and x['origin'] != 'not voted' and x['origin'] not in SETTLED]
        x = s['fields']['target']
        if x.get('applicable', True) and x['origin'] in SETTLED and x['exact']['origin'] not in SETTLED:
            why.append('target: its exact part (instance and formula) is %s' % x['exact']['origin'])
        why += ['%s (%s)' % (d['why'], ', '.join(d['where'])) for d in s.get('deferred') or []]
        why += ['validate.py: %s' % e for e in s['formal']]
        why += ['%s: for review (D144)' % t['where'] for t in for_review if t['claim'] == cid]
        if s['review'].get('needs_human') and not s.get('proxy_vote'):   # K27, unless a proxy vote closed it (D155)
            why.append('the reviewer asked for a person (K27; no person in the pilot, D143)')
        if file_findings:
            why.append('validate.py found errors in the file: ' + '; '.join(file_findings[:3]))
        if diagnostic:
            why.append('a diagnostic run releases nothing')
        why += interim_held.get(cid, [])
        if why:
            held[cid] = why

    # The review in the tree's order (D161): a claim reviewed shown its parents' records (its review's parents_shown,
    # each parent's record digest or "held") is held to be reviewed again when a parent's record is now another, or a
    # parent shown not settled is settled now: released but for the release's closure. A base release's records are
    # settled. Parents before children, so that a parent held to be reviewed again is not settled for its children. A
    # run whose reviews show no parents writes as before.
    shows_parents = any(isinstance(r.get('parents_shown'), dict) for r in reviews.values() if isinstance(r, dict))
    review_again = []
    if shows_parents:
        look = {**fixed, **conv} if fixed else conv
        for cid in parents_first(order, conv):
            rv_c = reviews.get(cid)
            shown = rv_c.get('parents_shown') if isinstance(rv_c, dict) and not rv_c.get('error') else None
            if not isinstance(shown, dict):
                continue
            changed = []
            for p, was in sorted(shown.items()):
                now = record_digest(look[p]) if p in look else None
                settled = p in (fixed or {}) or p in conv and p not in held
                if sessions and cid in sessions and (p in sessions[cid][0] or p in sessions[cid][1]):
                    # D161 as amended: reviewed in the session after its parent's review, or shown the review's reading of
                    # it; only a vote for another reading of the parent than the review's changes what the review knew.
                    pv = (status.get(p) or {}).get('proxy_vote') or {}
                    if settled and pv and pv.get('choice') != 'E':
                        changed.append({'parent': p, 'shown': was, 'now': now if now is not None else 'no record',
                                        'settled': settled, 'session': 'closed by a vote for %s, not the review\'s reading'
                                        % pv.get('choice')})
                    continue
                if was == 'held' and settled or was != 'held' and was != now:
                    changed.append({'parent': p, 'shown': was, 'now': now if now is not None else 'no record',
                                    'settled': settled})
            if changed:
                held.setdefault(cid, []).append(REVIEW_AGAIN)
                review_again.append({'claim': cid, 'parents': changed})

    # The release is closed (the reviews of revision 3: A E1; B E1, conv E1; verifier V1). A record that names a record
    # held back, as its target or a challenge's instance, is held too, until none does. A further placement whose claim
    # is held back does not hold it (D162): the release keeps it as a Kialo fact, its exact target dropped. Then
    # validate.py checks released.json itself, as the replay will read it, and what it flags is held, again until
    # nothing changes; a finding of the file's, or a file it could not check, holds every record. Each round holds at
    # least one record more, or ends.
    def named(c):
        t = conv[c].get('target') if isinstance(conv[c].get('target'), dict) else {}
        a = t.get('actual') if isinstance(t.get('actual'), dict) else {}
        out_ = [('its target', a.get('claim'))]
        out_ += [('a challenge\'s instance', claim_of(x.get('instance'))) for x in conv[c].get('challenges') or [] if isinstance(x, dict)]
        return [(w, n) for w, n in out_ if n in conv and n != c]
    release_formal = None
    # The release's tier (D150): diagnostic, released under a declared deviation, or formal.
    closed_ = sorted(c for c, x in status.items() if x.get('proxy_vote'))
    tier = 'diagnostic' if '--diagnostic' in flags else 'declared deviation' if applied or closed_ else 'formal'
    opened_ = [c for c in closed_ if status[c]['proxy_vote'].get('relation')]
    proxy_votes = dict({k: proxy[k] for k in ('file', 'sha256', 'proxy', 'agreed_by', 'blind', 'deviation')},
                       closed=closed_, relation_open=opened_) if proxy else None
    if proxy and (len(proxy['sources']) > 1 or proxy['kind'] == 'developer'):      # D166: each file, and what it closed
        proxy_votes['sources'] = [dict({k: s_[k] for k in ('file', 'sha256', 'proxy', 'agreed_by', 'blind', 'deviation', 'kind')},
                                       closed=[c for c in closed_ if proxy['votes'][c]['_src'] is s_]) for s_ in proxy['sources']]
    while True:
        changed = True
        while changed:
            changed = False
            for cid in order:
                if cid in conv and cid not in held:
                    gone = sorted({'%s %s' % (w, n) for w, n in named(cid) if n in held})
                    if gone:
                        held[cid] = [g + CLOSURE_HELD for g in gone]
                        changed = True
        released = [c for c in order if c in conv and c not in held]
        view = {c: release_view(conv[c], held) for c in released}
        # The same records as release.json's, as a format-2 annotation file with no status beside them, for the tools
        # that read one: the validator and the replay (to_wag.py). Their statuses are release.json's.
        rel = dict(doc, annotator='released', items=[view[c] for c in released])
        with open(os.path.join(out, 'released.json'), 'w', encoding='utf-8') as fh:
            json.dump(rel, fh, ensure_ascii=False, indent=1)
        if not released:
            break
        rper, rfile, rchecked = formal_check(os.path.join(out, 'released.json'), set(released), items_doc, ds, fixed)
        release_formal = {'checked': rchecked, 'file': rfile, 'records': {c: rper[c] for c in sorted(rper)}}
        flagged = [c for c in released if rper.get(c)] if rchecked and not rfile else released
        if not flagged:
            break
        for c in flagged:
            held[c] = [RELEASED_CHECK + e for e in (rper.get(c) or rfile or ['it did not check the file'])]
    second_held = [{'claim': c, 'where': 'its target in %s' % o.get('claim_id'), 'target_claim': o.get('claim_id'),
                    'dropped': {k: o[k] for k in EXACT if k in o}, 'why': 'its claim %s is held back' % o.get('claim_id')}
                   for c in released for o in further(conv[c]) if o.get('claim_id') in held and any(k in o for k in EXACT)]
    second_rel = [x for x in second_links if x['claim'] in set(released)] + second_held
    # --interim (D161): the convergence says so, and lists the review's proposals it left as written, and the records it
    # held for them; it is no release (read_base_release refuses it). A convergence without it writes as before.
    interim_doc = {'interim': {'why': 'a convergence between the levels of the review (D161): no release',
                               'unaligned_review_proposals': late,
                               'held': sorted(interim_held)}} if interim else {}
    # K34, D166: the claims with no review that a declaration names, each closed by the developer's vote (or not).
    unreviewed_rel = [{'claim': c, 'deviation': excused[c][0], 'why': excused[c][1],
                       'closed_by_pass': (status.get(c, {}).get('proxy_vote') or {}).get('pass')}
                      for c in order if c in excused]
    # The base release, named by its folder and the sha256 of its two files (a run without one writes as before).
    based = {'base_release': dict({k: base_rel[k] for k in ('dir', 'released.json', 'release.json')}, records=len(base_rel['records']),
                                  targets_resolved_into_it=base_rel['targets_resolved_into_it'])} if base_rel else {}
    with open(os.path.join(out, 'release.json'), 'w', encoding='utf-8') as fh:
        json.dump({'format': 'wag-release/1', 'run': os.path.abspath(run), 'drafter': drafter, 'diagnostic': diagnostic,
                   'tier': tier, 'deviations': deviations, 'proxy_votes': proxy_votes,
                   **({'unreviewed_declared': unreviewed_rel} if unreviewed_rel else {}),
                   'formal_release': release_formal, 'lexicon_receipt': lexicon_receipt,
                   'items': [dict(view[c], status=status[c]) for c in released], 'held_back': held,
                   **({'second_links': second_rel} if second_rel else {}), **based, **interim_doc}, fh, ensure_ascii=False, indent=1)

    sources = reply_sources(st, set(order))
    # Each pass's narrative-form coverage (change 3; D133): the run's claims whose record gives a form, "none" included.
    narrative = {n: {'given': sum(1 for c in order if value('narrative', A[n].get(c), A[n]) is not None),
                     'records': sum(1 for c in order if A[n].get(c) is not None), 'claims': len(order)} for n in A}
    # The sha256 of every file the run's figures rest on (R3.1 §1.3), so that a reader can tie them to their inputs: the
    # dataset's, each annotation file (each pass's, and the two this run writes, which the replay reads), each review
    # file, the alignment and the gold.
    sha = lambda p: digest(p) if p and os.path.isfile(p) else None
    annotations = {os.path.basename(p): sha(p) for p in (os.path.join(run, 'annotations', file_name(n) + '.json') for n in A)}
    annotations.update({'converged.json': sha(cpath), 'released.json': sha(os.path.join(out, 'released.json'))})
    inputs = {'items.json': sha(items_path), 'case.json': sha(os.path.join(ds, 'case.json')),
              'lexicon.json': sha(os.path.join(ds, 'lexicon.json')), 'annotations': annotations,
              'review': {os.path.basename(p): sha(p) for p in (rp, op) if p and os.path.isfile(p)},
              'alignment': sha(opts.get('--align')), 'gold': sha(opts.get('--gold'))}
    meta = {'format': 'wag-converged-status/2', 'run': os.path.abspath(run), 'drafter': drafter, 'drafter_provider': dp,
            'inputs': inputs, 'lexicon_receipt': lexicon_receipt, 'tier': tier, 'deviations': deviations, 'proxy_votes': proxy_votes, 'voters': sorted(votes), 'accept': accept, 'min_providers': least, 'min_train': min_train,
            'training': {'units': len(train), 'units_voted_on': voted_train, 'of_units': len(units), 'enough': trained,
                         'share_right': round(rho[0] / sum(rho), 4)},
            'training_units': own_train,
            'reviewer': rv_name, 'reviewer_provider': rv_provider, 'providers': provider, 'provider_overrides': overrides,
            'diagnostic': diagnostic, 'identical_passes': identical, 'review_all': '--review-all' in flags,
            'disclosed': {'from': dfrom, 'claims': sorted(disclosed), 'why': dwhy},
            'targets_for_review': for_review, 'formal_checked': checked, 'formal_file': file_findings,
            'released': len(released), 'formal_release': release_formal, 'narrative_coverage': narrative,
            'sources': sources, 'alignment': alignment, 'claims': status}
    if second_links or second_held:                    # D162: a run without such a placement writes as before
        meta['second_links_for_review'] = second_links + second_held
    if shows_parents:                                  # D161: a run whose reviews show no parents writes as before
        meta['review_again'] = review_again
    meta.update(based)
    meta.update(interim_doc)

    # The report, and the calibration against a gold.
    counts = collections.Counter((f, x['origin']) for s in status.values() for f, x in s['fields'].items())
    lines = ['converged %d claims of %d; drafter %s (%s); voting providers: %s' % (len(conv), len(order), drafter, dp, ', '.join(sorted(votes)) or 'none')]
    lines += ['DIAGNOSTIC: %s; nothing is released' % w for w in diagnostic]
    if interim:
        lines.append('INTERIM (D161): a convergence between the levels of the review, for the next level\'s parents file; no '
                     'release. %d proposals of the review made after the alignment are left as written%s; %d records held for '
                     'one whose spelling has another meaning' % (len(late), (' (%s)' % ', '.join(sorted({p['atom'] for p in late})))
                                                                 if late else '', len(interim_held)))
    lines += ['DECLARED DEVIATION %s: %s; released under it (tier "declared deviation", --deviations sha256 %s)'
              % (o['deviation'], o['problem'], deviations['sha256'][:12]) for o in applied]
    for s_ in (proxy or {}).get('sources') or []:
        mine_ = [c for c in closed_ if proxy['votes'][c]['_src'] is s_]
        if s_['kind'] == 'developer':
            lines.append('DEVELOPER VOTE %s (D166): %d claims the review gave to a person, which the proxy left, closed by %s, at '
                         'the word of %s; not blind; votes sha256 %s' % (s_['deviation'], len(mine_), s_['proxy']['model'],
                                                                         s_['agreed_by'] or 'the owner', s_['sha256'][:12]))
            continue
        lines.append('PROXY VOTE %s (D155): %d claims the review gave to a person closed by the vote of %s (%s), agreed to by '
                     '%s%s; votes sha256 %s' % (s_['deviation'], len(mine_), s_['proxy']['provider'], s_['proxy']['model'],
                                               s_['agreed_by'] or 'the owner', '' if s_['blind'] else
                                               '; not blind: the proxy read the readings before voting',
                                               s_['sha256'][:12]))
    for u in unreviewed_rel:
        lines.append('UNREVIEWED, DECLARED %s (K34, D166): %s has no review (%s); %s' % (
            u['deviation'], u['claim'], u['why'], 'closed by the developer\'s vote for %s\'s record' % u['closed_by_pass']
            if u['closed_by_pass'] else 'not closed by a vote'))
    if proxy and opened_:
        lines.append('  of them, %d with the relation open under D102, as the reading chosen leaves it (not played, not '
                     'scored as a relation): %s' % (len(opened_), ', '.join(opened_)))
    lines.append('the fit learns from %d of %d units, those of the claims not disclosed (%d disclosed, from %s); %d of them have a vote'
                 % (len(train), len(units), len(disclosed), dfrom, voted_train))
    if not trained:
        lines.append('only %d training units have a vote, fewer than --min-train %d: no field is consensus by its posterior, '
                     'and every voted field goes to the reviewer (on the priors alone five accepting voters pass 0.99)' % (voted_train, min_train))
    lines.append('  training units of each field\'s own: %s' % ', '.join('%s %d' % (f, own_train[f]) for f in FIELDS))
    lines += ['  %s has no training unit of its own: none of its %d voted units is consensus by its posterior, and each goes '
              'to the reviewer (A W6; B W1)' % (f, sum(1 for u in units if u[1] == f)) for f in FIELDS
              if not own_train[f] and any(u[1] == f for u in units)]
    for f in FIELDS:
        lines.append('  %-9s ' % f + '  '.join('%s %d' % (o, counts[(f, o)]) for o in SETTLED + (DIAGNOSTIC, 'unresolved', 'not voted') if counts[(f, o)]))
    for p in sorted(votes):
        lines.append('  %s agrees with the drafter on %d of %d fields' % (p, sum(votes[p].values()), len(votes[p])))
    lines.append('narrative form given (change 3), by pass: ' + ', '.join('%s %d of %d records' % (n, x['given'], x['records'])
                                                                         for n, x in narrative.items()))
    for n, s in sources.items():
        lines.append("  %s's replies, by source: %s (%d replies files)" % (n, ', '.join('%s %d' % kv for kv in s['sources'].items()) or 'none read', len(s['files'])))
    if alignment:
        lines.append('aligned by %s: %d atoms mapped, %d rewritten, from %d proposals' % (
            alignment['file'], alignment['atoms_mapped'], sum(alignment['rewritten'].values()), alignment['proposals']))
        for n, row in alignment['agreement'].items():
            lines.append('  %s agrees with the drafter, raw and aligned: %s' % (n, '; '.join(
                '%s %d/%d, %d/%d' % (f, *row[f]['raw'], *row[f]['aligned']) for f in AGREE)))
        lines.append('  decisions that map proposals with distinct English to one atom (W5): %d' % len(alignment['merges']))
        lines += ['    %s%s -> %s: %s; same meaning: %s' % (
            ', '.join(m_['atoms']), ' (in %s)' % ', '.join(m_['passes']) if m_.get('passes') else '', m_['to'],
            ' | '.join(repr(e) for e in m_['english']), m_['same_meaning'] if m_['same_meaning'] else 'no reason given')
                  for m_ in alignment['merges']]
        if alignment['deferred']:                             # W6, W7: a file without "deferred" reports as before
            lines.append('  atoms the alignment deferred, their senses differing (W6, W7): %d; each record that reads one is held'
                         % len(alignment['deferred']))
            lines += ['    %s: %s; why: %s; read by %s' % (d['atom'], ' | '.join(repr(e) for e in d['english']), d['why'],
                                                         ', '.join(d['records']) or 'no converged record')
                      for d in alignment['deferred']]
    if base_rel:
        lines.append('base release %s (released.json sha256 %s, release.json sha256 %s): %d records, fixed; %d targets of the run\'s '
                     'records resolved into it (D144)' % (base_rel['dir'], base_rel['released.json'][:12], base_rel['release.json'][:12],
                                                          len(base_rel['records']), base_rel['targets_resolved_into_it']))
    lines.append('targets for review (D144): %d' % len(for_review))
    lines += ['  %s, %s: %s' % (t['claim'], t['where'], t['why']) for t in for_review]
    if shows_parents:
        lines.append('reviewed against a parent record that has since changed, to review again (D161): %d' % len(review_again))
        lines += ['  %s: %s' % (x['claim'], '; '.join('%s shown %s, now %s' % (p['parent'], p['shown'][:12], p['now'][:12])
                                                   for p in x['parents'])) for x in review_again]
    if second_links or second_held:
        lines.append('further placements kept as Kialo facts, their exact targets for review (D162): %d'
                     % len(second_links + second_held))
        lines += ['  %s, %s: %s' % (t['claim'], t['where'], t['why']) for t in second_links + second_held]
    lines.append('validate.py: %d of %d records with findings%s' % (sum(1 for c in conv if status[c]['formal']), len(conv),
                 '' if checked else ' (it did not check the records)'))
    lines += ['  the file: %s' % e for e in file_findings]
    lines.append('release.json: %d of %d records released%s' % (len(released), len(conv), '; validate.py passes released.json'
                                                                if released else ''))
    lines += ['  held %s: %s' % (c, '; '.join(held[c])) for c in order if c in held]
    if opts.get('--gold'):
        G = {it['kialo_claim_id']: it for it in read(opts['--gold'])['items']}
        sp = os.path.join(ds, 'sample.json')
        assigned, weight, how = read_sample(sp, {it['kialo_claim_id'] for it in items}) if os.path.exists(sp) \
            else (list(order), dict.fromkeys(order, 1.0), "the run's items, each of weight 1")
        if base_rel:                       # a run against an earlier release is scored on its own claims
            assigned = [c for c in assigned if c in set(order)]
            how += "; of them, the run's own claims (--base-release)"
        meta['scoring'], meta['calibration'], meta['calibration_weighted'] = score(G, assigned, weight, status, conv, disclosed, thesis)
        meta['scoring']['assigned'] = {'claims': len(assigned), 'from': how}
        lines.append('against the gold: %d assigned claims, %s; normaliser %s' % (len(assigned), how, meta['scoring']['normaliser']))
        lines.append('  %-9s %-13s %4s %5s  %-8s %-8s %-8s | weighted %-8s %-8s %-8s | kept on unresolved' % (
            'field', 'claims', 'n', 'gaps', 'coverage', 'correct', 'given', 'coverage', 'correct', 'given'))
        for f in FIELDS:
            for s, x in meta['scoring']['fields'][f].items():
                w = x['weighted']
                lines.append('  %-9s %-13s %4d %5d  %-8s %-8s %-8s | weighted %-8s %-8s %-8s | %d / %d' % (
                    f, s, x['n'], x['gaps'], x['coverage'], x['correct'], x['correct_given_a_value'], w['coverage'], w['correct'],
                    w['correct_given_a_value'], x['retained_on_unresolved']['right'], x['retained_on_unresolved']['n']))
        for s, j in meta['scoring']['joint'].items():
            lines.append('  joint target and question, %s: %d / %d (weighted %s)' % (s, j['right'], j['n'], j['weighted']['correct']))
        lines.append('against the gold (right / n), by field, status, and whether the claim is disclosed (weighted beside it):')
        for k, v in meta['calibration'].items():
            f, o, nm = k.split('|')
            w = meta['calibration_weighted'][k]
            lines.append('  %-9s %-11s %-9s %d / %d (weighted %s / %s)' % (f, o, nm, v['right'], v['n'], w['right'], w['n']))
    with open(os.path.join(out, 'status.json'), 'w', encoding='utf-8') as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(out, 'report.txt'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
