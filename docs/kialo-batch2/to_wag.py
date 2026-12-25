"""Play annotated Kialo claims as a WAG game, through a running wag-server.

Usage (standard library only):

    python3 -I to_wag.py ANNOTATIONS.json items.json http://127.0.0.1:8080 \
        [--report report.json] [--export game.json] [--case case.json] [--allow-missing] \
        [--status status.json]

The game is titled after the items file's discussion (its id and title, or its
id alone). Its claim is the thesis, as the formula the thesis's record gives
its conclusion (e.g. should_be_performed(tax_meat)): a file with no record of
the thesis, or one with no conclusion formula, is refused. Then each annotated
claim, parents first, is played as the move its annotation describes, by Pro or
Con. Parents first: each claim after the claim its target names, whatever the
items' order; the next is the first claim, in the items' order, whose target is
played or is no claim of the items, and a cycle is taken in the items' order
(parents_first, below; R3.1). The moves:

  - an argument for or against a statement (independent pro/con, rebuttal,
    premise backing or attack, side effect): a move about that statement, with
    the annotated scheme if the game has it, else with Other;
  - an answer to one of the game's critical questions about an argument that
    was played: that answer, with Other when the annotation codes it so;
  - a claim whose target is the inference of an argument that was played
    (OC18): an answer to that argument's question there, with Other when
    the annotation codes it so or the game lacks its scheme; or, for an
    undercutter, an undercut of that argument (with Other when the game
    lacks its scheme). An undercutter that names no question, of an argument
    whose question refuses Other (a bridge's: whether the consequence is
    worth finding out first), attacks something else, and says so (P6's
    "ground": "other", which D099 (4) keeps; `executed.ground`): before (11
    December), P6 refused it and it was not played. No other role is played
    there;
  - every other instance of a claim, after its primary (play_stages): the
    stages of a serial argument, each concluding what another uses as a
    premise (Walton 1996, p. 89; Walton 2006, p. 146; Walton and Gordon 2015,
    p. 517). A stage whose conclusion is a premise of the primary, or of an
    earlier stage, is played for that premise, where its argument put it on
    the board (free text where it was played with Other: board_id,
    free_keys); any other stage is an argument of its own, concluding its
    own conclusion. Each is played with its scheme where the game has it,
    else, or where the game refuses it, with Other: at a premise that is
    free text, which no scheme concludes (S9), with Other there, as the
    main path plays a claim at such a premise, not as an argument of its
    own, which would back nothing on the board. Each stage's record
    (`secondary`) is labelled as the main path labels its move, and the
    summary counts them (`secondary_played`, `secondary_integration`). A
    claim at a stage is played at the stage's argument: a stage put forward
    is a substitution instance of its scheme, partial where its record
    leaves a premise unstated, and its critical questions can then be posed
    (Walton, Reed and Macagno 2008, pp. 385-386 and 389). Before (11
    December), a stage was played only for a premise of a primary played
    with its own scheme, and only with its own scheme: a claim at any other
    stage was a cascade (the playability report, section 3.5);
  - a claim with no scheme (coded none: a bare assertion, D147): its own
    statement asserted at its target, for or against it, with the game's
    assert move (D164's counter-assertion; docs/game-rules.md §10;
    play_assert, below), but a bare denial coded as the answer to a question
    the game asks alone at the premise it denies, which is played as that
    challenge, as D147 says of a bare assertion that opposes a premise (the
    record names the question, so the challenge asks it); where the game
    does not ask that question alone there, the assertion is played, with
    the question changed. A repeated challenge, one the game refuses because
    the question was asked there already (Q2), gives a reason, its own
    statement: it is another argument for the point the first one made, the
    negation of the premise it doubts, with Other, its statement as its
    premise (the playability report, section 3.8; Walton and Gordon 2015,
    p. 525), question_changed, its refusal kept (`repeated_challenge`).
    D147's challenge now holds for these alone: before D164 every bare
    denial of a premise was played as a challenge, and the other bare
    assertions not at all;
  - a claim that states a condition its target's argument presupposes, its
    target's formula open under D102 (d102_open, converge.py's shape): its
    own statement revealed as an assumption of that argument (the game's
    reveal move, docs/game-rules.md §11; play_reveal, below), then, with a
    scheme, argued for; before D164 such a claim was not played (D102, D155:
    an open target was skipped);
  - a claim coded sign whose target is practical (should_be_performed, or its
    negation): sign concludes that something holds, not that an action is
    desirable (Pyon and Ri 2022, p. 801), so it is played as a subargument
    for the premise of fact of its target's argument that its conclusion is,
    as intended (`subargument`); with no such premise, as an argument of its
    own, which does not bear on its target (failed). Before (11 December),
    the game refused it at its target (S9), and it was played with Other
    there;
  - a clarification: not played (a fragment is played at the premise it
    backs: below).

A move the game rejects is retried with Other, and the report says why. When
the same side moves twice, the other passes.

The side that makes a claim's move is composed along its target chain to the
thesis (D073; compose_sides): Pro holds the thesis, a claim for its target
moves for the side whose argument that is, and a claim against it for the
other side. Each row says which (`side`), and the summary counts them
(`sides`). A claim with no record (held back) has the side its placements in
the discussion imply; a record with further Kialo parents moves at its actual
target, its other placements listed with the side each implies; both are
flagged (`side_flags`: `held`, `multi_parent`, `placements_disagree`), and so
is a record whose target is no claim of the discussion (`placed`: its own
placement's side). A
claim whose chain is a cycle, or meets what no side follows from, has no side
and is not played ("no: no side: ..."). Until 23 December 2026, the side was
the claim's stance on its immediate target, so a reply to Con's argument was
moved by Con: the owners and scores were not what the annotations mean (found
by the fourth independent review of proposal D055-D059). The game's export
(--export) can
be loaded in the browser ("Load an exported game") to look at the annotated
discussion.

A move with Other binds the record's premise formulas as its premises (P1 ...
P6; the claim's literal text where the record has none). Other's premises are
free text, which the game keys by a hash of its words (text_...,
carneades/free.go), unless the text already is a statement's id. So a move at
a premise of a claim played with Other names the id the game gave that premise,
read from the argument the claim's move made (before, it named the formula, and
the game refused it: "S7: statement ... is not on the board"; cases T32-T36),
the replay compares such a statement as the formula it stands for, and the row
names the free-text statements its move named or made, with their formulas
(`executed.formula_of`).

Each claim's entry in the report keeps what the annotation intended
(`intended`: scheme, role, target, question) apart from what was played
(`executed`), and says how they relate (`integration`):

  - as_intended: played with its scheme, in the role the annotation gives,
    its argument concluding the annotation's own conclusion (or, for a bare
    assertion, as the assertion of its own statement at its target; for an
    inference target, as an undercutter of its argument);
  - conclusion_changed: played as intended in scheme and role, but its
    argument concludes another formula than the annotation's conclusion: the
    game took the move with another proposition (cases T6, T10, T13, T16). The
    row gives both formulas (`conclusion_change`). A scheme the game marks
    thesis-independent (expert opinion, position to know: any claim can be
    reduced to the form of its conclusion, Pyon and Ri 2022, p. 801) has its
    answer variable bound to the formula its move concludes, its target's
    whole formula, as the engine binds it (carneades/answers.go): the row is
    compared with that formula, and gives the record's own binding beside it
    (`conclusion_bound`). Before (11 December), the replay sent the record's
    binding, the engine bound the target's formula all the same, and the row
    was conclusion_changed (13292.224, 31115.182);
  - question_changed: a bare assertion coded as the answer to a question
    (role.cq), played as the assertion the game took: the game's assertion
    answers no question, so the row gives the annotated question and none
    executed (`question_change`). A bare denial coded as the answer to a
    question the game asks alone at that premise is played as that challenge,
    as intended; where the game does not ask that question alone there, it
    is the assertion, question_changed, the challenge's refusal kept
    (`fallback_after`); where the game refuses the challenge as a repeated
    one (Q2), its reason is an argument against the premise it doubts,
    question_changed too;
  - coverage_gap: its scheme is not one the game has, so it was played with
    Other: the game lacks the scheme, the annotation is not at fault. Where
    its move's conclusion is compared and is not the instance's, the row names
    both (`conclusion_change`), as a conclusion_changed row does, and is no
    success (D109, as choice (C6) of proposal D019-D020-D024-D026 reads it;
    case T38). Where it is not compared (its formula is no statement of the
    board), the row names both all the same: the instance's formula in
    `intended.conclusion`, the statement the move concluded in
    `executed.conclusion`, and `conclusion_preserved` null (case T39);
  - a fragment (fit "fragment": the claim states a premise of its target's
    argument, and its scheme is the target's, not its own) is played as its
    own support of that premise, with Other: a partial instance of its
    target's scheme, backing one premise (Walton 2006, pp. 23 and 169; Walton,
    Reed and Macagno 2008, pp. 385-386). That is the record's own move, so
    it is as intended; the row says it is a fragment (`fragment: true`), and
    the summary counts them (`fragments`). Before, such a row was labelled
    `fragment`, apart from as_intended;
  - failed: the game has its scheme, but rejected the intended move, and the
    claim was played with Other or not at all: a failed test of the scheme,
    of its questions or of the annotation, even when the Other move is legal;
    or a claim played in its role whose annotated conclusion, or its
    argument's, is missing: there is nothing to compare (cases T7, T8, T12);
    or a claim coded Other that lost its named question's route;
  - duplicate: a bare assertion another claim already made (the same side,
    statement, target and polarity: the game refuses it, A3); or an argument
    another claim already made, the same scheme, conclusion and premises
    (the game refuses it, G1): the claim is that argument, not made again
    with Other, and the claims at it are played there (`duplicate_of`; a
    stage likewise, labelled duplicate in its record); its stages are played
    for that argument's premises where the board has them, free text where
    it was made with Other (dup_keys; before 13 December, S7 refused them);
  - cascade: its target was itself not played as intended, so the premise
    or statement it is about is not on the board: played with Other, or, for
    a claim at its conclusion, labelled conclusion_changed, the move then
    made about the target's annotated conclusion and refused (case T22); or
    its target is a secondary instance of its claim (format 2 names it) that
    could not be played (its claim was not played, or every route of the
    stage was refused). A row labelled conclusion_changed is never
    a cascade: its move is the first the replay tries, so nothing was
    refused before it (case T24). Or it was played as a new argument because
    its target, a claim other than the thesis, is not on the board (its record
    held back, or the claim not played as an argument): the row names that
    claim (`played_without_target`). Such a move is as intended only when the
    statement it was about is the game's claim or its negation, which is on
    the board anyway, and it concludes the one or the other; or when it is an
    amendment or another course, an argument of its own (R3.1, V4-1; cases
    O4-O7, H3). A bare assertion is a cascade on the same terms: its target
    claim not played, or its target statement not on the board (S7) where
    its target was played with Other or concludes another formula than its
    annotation (T22: the assertion is then made at the annotated one);
  - revealed: a claim whose target's formula is open under D102, played by
    the reveal of its own statement in its target's argument and, with a
    scheme, its argument for it with that scheme, concluding its own
    conclusion (play_reveal): its target's premise is the replay's reading,
    not the annotation's, so the row is labelled apart from as_intended
    (the summary's `revealed` counts every row with a revealed statement);
  - not_played: an unresolved target, or a malformed one (a target instance,
    part or formula that is neither text, null nor {"unresolved": why}, which
    validate.py refuses); a clarification, a claim with no scheme and no
    target, or no side; or a claim whose scheme the game lacks, whose move with
    Other the game refused.

Each row whose move made an argument also says whether that argument
concludes the annotation's own conclusion (`conclusion_preserved`: true or
false, null when either formula is missing), whatever its label: a coverage
gap or a fragment played with Other at its target may conclude the target, not
the claim (case T17). The formulas are compared without Go's whitespace and
with not(...) as ¬ (T9, T21). Not compared: a challenge, which makes no
argument; a move at an inference, an undercutter or an answer through a
question whose locus is the argument, which concludes undercut(<its target>)
(T19); and a new Other argument, which concludes the statement the game makes
from the claim's English (null, T20), unless the claim is coded with a scheme
the game lacks and its instance's formula is a statement on the board when it
is played: the move then binds C to that formula, which the game takes as that
statement, and its conclusion is compared (D109, choice (C6); cases T37-T39). A
free-text statement a move with Other made of a record's formula is compared as
that formula (T32).

Each played primary argument also has an `annotation_preservation` receipt:
the source claim, annotated bindings and premise provenance beside the actual
bindings, premise and exception formulas and conclusion, as the argument's
move made it: a premise a later claim revealed in it (play_reveal) is not the
annotation's, and is left out. This reports structural
changes even when the conclusion survives (for example, Other's premises: free
text, text_..., not the recorded formulas, or the literal claim). Missing
comparison data is unknown, but an argument with no exceptions is sent without
the field, so that is none; and one known difference makes the whole receipt
unequal. The bindings of an argument played with the game's Other (its premises
as P1 ... P6, and a new argument's conclusion's words as C) are not compared,
and are counted apart. The receipt
does not certify source entailment, change the old integration labels, or assess
whether a recorded transformation is justified. Secondary and discussion
instances remain in their existing sections and are outside these new counts.

The report pins the files it was made from (annotation_sha256, items_sha256,
case_sha256: the sha256 of each file's bytes). It lists every claim of the
items file, other than the thesis, that has no record (`missing`, with its
count). A replay with a missing claim writes its report and export, then exits
with status 1, unless --allow-missing is given. A record of a claim the items
file does not hold is listed (`not_in_items`) and always exits 1: it would
otherwise be ignored unseen.

With --status, the status.json of the converge.py run whose converged.json or
released.json is replayed, each row gets its record's statuses (`status`: the
claim's entry in the status, as written), and the report pins the file
(`status_sha256`). The status is refused, before any game is made, unless it
is of the replay's files, each by the sha256 its run recorded for it by name:
its inputs' items.json and case.json are the items file's and the case
record's; the annotation file is the converged.json or released.json its run
wrote (its inputs' annotations), or a migration of one that a migration report
beside the status records (migration-report.json, whose sha256 the report pins
as `migration_sha256`), or a recode of change 6 of either that a recode report
beside the file records (<stem>.report.json, pinned as `recode_sha256`); and it
has a status for every record (R3.1; the
reviews of revision 3: A W5; cases S1-S8). Until 23 December 2026 the digests
were looked for under any name, and the file replayed was compared with the
file beside the status, so a released.json changed in place was joined to the
statuses of other records (the third party's review of the test design, F10).
A move at a premise names it in its row (`executed.premise`), as a challenge's
row does (F08: before, a critical question's answer at a premise named only
its argument).

A discussion whose thesis is of value or of fact (the case record's thesis
kind, D140 (d)) is played as one of policy is, since the owner's decision of
10 December 2026 (D163, amending D140 (d)): the game's claim is the thesis's
formula, and its profile the case record's, with the default agent
(game.ProfileFromCase). Before, no game was made of it (`no_profile`). A reply
against a statement that concludes a contrary of it, as validate.py's R20
reads the case record's contraries (D138: good and bad, and each declared
pair), is played as the game's attack on the statement, which concludes the
statement's negation: the row's conclusion is compared through that reading,
and says so (`contrary_as_negation`), and so are the moves at it. The report
names a thesis kind other than policy (`kind`), and counts the rows played so
(`contrary_as_negation`).
"""

import argparse
from collections import Counter
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request

# The batch's JSON reader, gojson.py beside this file, loaded by its path (case GJ1): not through
# sys.path, which would put this folder before every later import of the process, nor from sys.modules,
# where another folder's copy may be; and without writing bytecode into the checkout.
def _load_gojson():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'wag_gojson', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gojson.py'))
    module = importlib.util.module_from_spec(spec)
    before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = before
    return module


_gojson = _load_gojson()
annotation_items, go_load = _gojson.annotation_items, _gojson.load

# The game's scheme for each walton.yml scheme it plays (its Carneades id), read
# from the server's data (/api/meta) when the game is made, so that a replay on
# other data (wag-server --data on a frozen folder) plays that data's schemes.
# credible_source, which the game does not play, is played as expert opinion.
WALTON_TO_WAG = {}
# The game's thesis-independent schemes (`/api/meta`), each with its answer variable: game id -> variable. Any claim
# can be the conclusion of such a scheme (Pyon and Ri 2022, p. 801), so the replay binds that variable to the formula
# its move concludes, its target's whole formula (bind_thesis_independent, in main).
THESIS_INDEPENDENT = {}
# The game's statement variables (D181, `/api/meta`): game id -> the variables its data types "proposition", and its
# answer variable; Other has none (its premises are free text). The replay sends a formula bound to one as the formula
# (binding_values), which the game reads as the statement it names; every other value as the player would type it.
STATEMENT_VARIABLES = {}
# Each game scheme's premise and assumption templates (`/api/meta`'s "carneades"): game id -> (premises, assumptions),
# the order of the premises of an argument made with it (template_keys).
TEMPLATES = {}


def game_schemes(meta):
    out = {"credible_source": "AS:expert_opinion"}
    for s in (meta or {}).get("schemes") or []:
        if s.get("carneades_id") and not s.get("optional"):
            out[s["carneades_id"]] = s["id"]
    return out


def extended_request(meta):
    """The new game's request for the extended schemes (docs/game-rules.md §9): the walton.yml schemes the game's own
    data does not play, which a game plays when made with "extended" and the server has them (/api/meta's
    "extended"), each its walton.yml id's game scheme (game_schemes). A server without them (wag-server --data on a
    folder of data from before them) is asked for none, and plays those schemes with Other, as before."""
    return {"extended": True} if isinstance(meta, dict) and meta.get("extended") is True else {}


# How a better means does better, as the gold records it and as the game
# takes it (D089).
COMPARISON = {"more surely": "surely", "sooner": "sooner", "at lower cost": "cheaper"}
FOR_ROLES = {"independent_pro", "premise_backing"}
AGAINST_ROLES = {"independent_con", "rebuttal", "premise_attack", "side_effect", "undercutter", "alternative_means"}


def call(base, path, body=None):
    req = urllib.request.Request(base + path, method="POST" if body is not None else "GET",
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        return {"result": {"error": f"HTTP {e.code}: {e.read().decode(errors='replace').strip()}"}}
    try:
        return json.loads(data)
    except ValueError:
        return data.decode()


def sha256_file(path):
    """The sha256 of a file's bytes, which the report pins (E8 of the external findings of 2026-12-05)."""
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


SHA256 = re.compile(r"[0-9a-f]{64}\Z")


def digests(value):
    """Every sha256 a status's inputs hold, however they are kept: by file name, by path or nested."""
    if isinstance(value, str):
        return {value} if SHA256.match(value) else set()
    values = value.values() if isinstance(value, dict) else value if isinstance(value, list) else ()
    return set().union(*(digests(v) for v in values))


# A migration of a converge.py run's released.json whose report the status join reads (migrate_c5_exceptions.py's).
MIGRATIONS = ("wag-migration-c5-exceptions/1", "wag-migration-d167/1")
# A recode of change 6 (recode_c6.py's copy mode) of a run's file, or of a migration of one: its report lies beside
# the file replayed (<stem>.report.json) and records its input and its output (REGISTER-C6, merge item 2; the system
# review of 24 December 2026, PLAY-2: change 6's release list paired 5 of the 7 recoded copies with statuses the join
# then refused).
RECODES = ("wag-recode-c6/1",)


def _report(path):
    """A migration's or recode's report, or None when there is none or it is not JSON."""
    try:
        return go_load(path) if os.path.isfile(path) else None
    except (OSError, ValueError):
        return None


def read_status(path, annotations, items, case_path, records):
    """The statuses of a converge.py run, its status.json's claims by claim id, for the replay's join (--status;
    R3.1, the reviews of revision 3: A W5), and the migration report the join went through, if any. Refused with one
    line unless the status is of the replay's files, each by the sha256 its run recorded for it by name (converge.py's
    inputs):
      - its inputs' items.json and case.json are the replay's items file and case record;
      - the file replayed is the converged.json or the released.json its run wrote (its inputs' annotations), or a
        migration of one: a migration report beside the status (migration-report.json, as migrate_c5_exceptions.py
        writes it) whose input is the run's file and whose output is the file replayed (a pass of the run, or a file
        changed since, is not: its records are not those); or a recode of change 6 of either, which a recode report
        beside the file replayed (<stem>.report.json, as recode_c6.py's copy mode writes it) records by both ends;
      - it has a status for every record replayed.
    Before (until 23 December 2026; the third party's review of the test design, F10), the items' and case's digests
    were looked for among all the inputs, under any name, and the file replayed was compared with the file now beside
    the status, so a released.json changed in place after its run was joined to the statuses of other records."""
    try:
        st = go_load(path)
    except (OSError, ValueError) as e:
        sys.exit(f"{path}: {e}")
    claims = st.get("claims") if isinstance(st, dict) else None
    if not isinstance(claims, dict):
        sys.exit(f"{path}: not a converge.py status (wag-converged-status): it has no claims")
    inputs = st.get("inputs")
    if not isinstance(inputs, dict) or not digests(inputs):
        sys.exit(f"{path}: it pins no inputs, the sha256 of the files its run read, so it cannot be joined to a replay")
    for key, name, file in (("items.json", "items file", items), ("case.json", "case record", case_path)):
        pinned = inputs.get(key)
        if not (isinstance(pinned, str) and SHA256.match(pinned)):
            sys.exit(f"{path}: its inputs name no {name} ({key}), the sha256 of the one its run read, so it cannot be "
                     "joined to a replay")
        if pinned != sha256_file(file):
            sys.exit(f"{path}: not a status of {file}: the {name} its run read ({key}) has another sha256")
    written = inputs.get("annotations") if isinstance(inputs.get("annotations"), dict) else {}
    wrote = {written.get(n) for n in ("converged.json", "released.json")
             if isinstance(written.get(n), str) and SHA256.match(written.get(n))}
    mine, migration = sha256_file(annotations), None
    if mine not in wrote:
        # A migration's report beside the status, or beside the file replayed (D167's migration wrote its output and
        # report in a folder of their own: the system review of 24 December 2026, DATA-9).
        folders = [os.path.dirname(os.path.abspath(path)), os.path.dirname(os.path.abspath(annotations))]
        migrations = {}
        for folder in dict.fromkeys(folders):
            report = os.path.join(folder, "migration-report.json")
            rep = _report(report)
            if (isinstance(rep, dict) and rep.get("format") in MIGRATIONS
                    and isinstance(rep.get("released_sha256"), str) and rep["released_sha256"] in wrote
                    and isinstance(rep.get("out_sha256"), str) and SHA256.match(rep["out_sha256"])):
                migrations.setdefault(rep["out_sha256"], report)
        if mine in migrations:
            migration = [migrations[mine]]
        else:
            # A recode of change 6, of the run's file or of a migration's output (whose report links it to the run's
            # file): its own report, beside the file replayed, names both ends.
            recode = os.path.splitext(os.path.abspath(annotations))[0] + ".report.json"
            rec = _report(recode)
            if not (isinstance(rec, dict) and rec.get("format") in RECODES and rec.get("mode") == "copy"
                    and rec.get("out_sha256") == mine and rec.get("in_sha256") in set(wrote) | set(migrations)):
                sys.exit(f"{path}: {annotations} is neither the converged.json nor the released.json its run wrote "
                         "(their sha256 are its inputs' annotations), nor a migration of one that a migration report "
                         "beside it records, nor a recode of either that a recode report beside the file records, so "
                         "its statuses describe other records")
            migration = ([migrations[rec["in_sha256"]]] if rec["in_sha256"] not in wrote else []) + [recode]
    lacking = sorted(c for c in records if not isinstance(claims.get(c), dict) or not claims[c])
    if lacking:
        sys.exit(f"{path}: it has no status for {', '.join(lacking)}, which {annotations} holds")
    return claims, migration


def primary(item):
    for i in item.get("instances") or []:
        if i.get("primary"):
            return i
    inst = item.get("instances") or []
    return inst[0] if inst else {}


def atom(text):
    t = re.sub(r"[^0-9a-z]+", "_", str(text).lower()).strip("_")
    return ("x_" + t) if t[:1].isdigit() else (t or "x_empty")


def words(value):
    """A binding as the player would type it: atoms back to words."""
    return str(value).replace("_", " ").strip()


# D181's refusal of a value the game's language cannot read and the board does not have (statementValues' S2).
WORDS_REFUSAL = re.compile(r'S2: the value of (\w+), "((?:[^"\\]|\\.)*)", is a formula with \S+, which neither the '
                           r"game's language nor a statement of the board has")


def words_refusal(error):
    """The variable and the value of a D181 refusal of a value outside the game's language (WORDS_REFUSAL), or None."""
    m = WORDS_REFUSAL.search(error or "")
    if not m:
        return None
    return m.group(1), m.group(2).replace('\\"', '"').replace("\\\\", "\\")


def premise_words(instance, value):
    """The words of the instance's premise whose formula is value (its English), or None: what a move sends instead of
    a formula the game's language cannot read (release v2's REGISTER.md §9, D182), as the game holds an Other step's
    premises."""
    want = compact(value)
    for q in (instance or {}).get("premises") or []:
        if isinstance(q, dict) and isinstance(q.get("formula"), str) and compact(q["formula"]) == want:
            words = (q.get("en") or "").strip()
            return words or None
    return None


def binding_values(bindings, scheme):
    """A move's variable bindings for the game scheme `scheme`: the value of one of its statement variables (D181,
    STATEMENT_VARIABLES) written as a formula (a bracket or ¬) as that formula, compact, which the game reads as the
    statement it names (generic support's ground ¬p is the statement ¬p, implies(p,q) the conditional); every other
    value as the player would type it (words). Before (D181), every value was sent as words, and the game made an
    atom of a formula's letters ("¬p" became p, its opposite). An atom is sent as before: the game makes the same atom
    of its words."""
    stmt = STATEMENT_VARIABLES.get(scheme) or set()
    return {k: (compact(v) if k in stmt and isinstance(v, str) and ("(" in v or "¬" in v) else words(v))
            for k, v in (bindings or {}).items()}


def polarity_of(item, kialo_relation):
    """Whether a claim argues for or against its target, its stance on its immediate target: the annotated polarity,
    else its role's, else the Kialo relation (pro, con); None where none says. Not the side that moves, which is
    composed along the target chain (compose_sides, D073): before, the side was this stance, so a reply to Con's
    argument was moved by Con."""
    role = (item.get("role") or {})
    pol = role.get("polarity")
    kind = role.get("kind")
    if pol in ("for", "against"):
        return pol
    if kind in FOR_ROLES:
        return "for"
    if kind in AGAINST_ROLES:
        return "against"
    if kialo_relation in ("pro", "con"):
        return "for" if kialo_relation == "pro" else "against"
    return None


# The characters Go's strings.TrimSpace removes (Python's str.strip also removes U+001C-U+001F):
# a marker's reason is blank exactly when Go finds it blank (case A5), as in agreement.py.
GO_SPACE = "\t\n\v\f\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"


def compact(formula):
    """A formula without the whitespace Go's strings.Fields removes (GO_SPACE), as the replay sends it as a
    statement's id (case T25: before, only U+0020 was taken out, and the game, which looks a statement up as
    written, refused an id with a tab) and compares it (T21)."""
    return re.sub("[" + re.escape(GO_SPACE) + "]+", "", formula or "")


OTHER_MAX_PREMISES = 6   # the game's Other scheme has P1 ... P6 (wag/internal/nascq/other.go)


def other_premises(inst, literal, exclude=()):
    """An Other move's premises: the record's premises and assumptions, each as its compact formula, in their order (at
    most the game's six), so that they are on the board for a move at one of them (free_keys); the claim's words where
    the record has none. A premise that is the move's own target or conclusion, or its negation (a fragment states the
    premise it backs), is left out: the game refuses an argument whose premise is its conclusion. Before (14258's
    replay, 9 December), every Other move bound the claim's words alone, so no premise of a claim played with Other was
    on the board."""
    skip = {norm(x) for x in exclude if x}
    skip |= {x[1:] if x.startswith("¬") else "¬" + x for x in skip}
    out, seen = [], set()
    for q in (inst or {}).get("premises") or []:
        f = compact((q or {}).get("formula")) if isinstance((q or {}).get("formula"), str) else ""
        if f and (q.get("role") or "premise") in ("premise", "assumption") and norm(f) not in seen | skip:
            out.append(f)
            seen.add(norm(f))
    return {"P%d" % (i + 1): f for i, f in enumerate(out[:OTHER_MAX_PREMISES])} or {"P1": literal}


def free_keys(inst, act, argument):
    """The ids the game gave the record's premise formulas a move made with its Other bound (other_premises), by
    formula: {formula: id}. Other's premises are free text, and the game keys free text by a hash of its words (text_
    and 16 hex digits: FreeStatementID, wag/internal/carneades/free.go) unless the text already is the id of a
    statement of the board, which it then reuses: a premise bound as its formula is on the board as text_..., not as
    that formula. The ids are read from the argument the move made, whose premises are the move's P1 ... P6 in their
    order (addFreeArgument). Empty for a move with another scheme, or an argument that does not show its premises.
    Before (S7, 14258's replay, 9 December), a move at such a premise named its formula, which is no statement of the
    board, and the game refused it: "S7: statement ... is not on the board"."""
    if not isinstance(act, dict) or act.get("scheme_id") != "AS:other" or not isinstance(argument, dict):
        return {}
    bindings = act.get("variable_bindings") or {}
    bound = [bindings["P%d" % i] for i in range(1, OTHER_MAX_PREMISES + 1)
             if isinstance(bindings.get("P%d" % i), str) and bindings["P%d" % i].strip(GO_SPACE)]
    ids = argument.get("premises")
    if not isinstance(ids, list) or len(ids) != len(bound):
        return {}
    recorded = {compact(q.get("formula")) for q in (inst or {}).get("premises") or []
                if isinstance(q, dict) and isinstance(q.get("formula"), str)}
    return {norm(f): i for f, i in zip(bound, ids) if f in recorded and isinstance(i, str)}


def head(formula):
    """A formula's predicate and arity, its negation's own (¬p is p's, in either spelling: not(p) is ¬p, norm), ("p",
    0) for an atom; None for a variable alone (a template such as generic support's A) or what reads as no formula."""
    f = norm(formula).lstrip("¬")
    m = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)(?:\((.*)\))?", f, re.S)
    if not m or m.group(1)[:1].isupper():
        return None
    if m.group(2) is None:
        return (m.group(1), 0)
    depth, n = 0, 1
    for ch in m.group(2):
        depth += (ch == "(") - (ch == ")")
        n += ch == "," and depth == 0
    return (m.group(1), n)


def template_keys(inst, act, argument):
    """The ids the game gave the record's premise formulas a move made with one of its schemes (not Other) put on the
    board, by template position (D181): {formula: id}, only where the id is not the formula. An argument's premises are
    its scheme's premises and assumptions, in their order (TEMPLATES: the assumptions are among them where the move
    answered, not where it made an argument of its own); the record's premises and assumptions are the same scheme's,
    in its order. A position is mapped where its template is a variable alone (generic support's A) or the record's
    formula and the game's id have one predicate and arity; nothing where the numbers differ. The game writes a
    statement it builds as its engine does (an answer's negation inside a formula as not(...): implies(a,not(b))),
    the record as its writer did (implies(a,¬b)): a move at that premise names the game's id (board_id). Before
    (D181), it named the record's formula, which the game refused (S7) where the two were written differently."""
    if not isinstance(act, dict) or act.get("scheme_id") in (None, "AS:other") or not isinstance(argument, dict):
        return {}
    ids = argument.get("premises")
    prem, assum = TEMPLATES.get(act["scheme_id"]) or ([], [])
    recorded = [compact(q.get("formula")) for q in (inst or {}).get("premises") or []
                if isinstance(q, dict) and isinstance(q.get("formula"), str) and (q.get("role") or "premise") in ("premise", "assumption")]
    if not isinstance(ids, list) or len(ids) != len(recorded):
        return {}
    if len(ids) == len(prem) + len(assum):
        template = list(prem) + list(assum)
    elif len(ids) == len(prem):
        template = list(prem)
    else:
        return {}
    out = {}
    for t, f, i in zip(template, recorded, ids):
        if isinstance(i, str) and f and f != compact(i) and (head(t) is None or head(f) == head(i)):
            out[norm(f)] = i
    return out


def move_keys(inst, act, argument):
    """The ids the game gave the record's premise formulas a move put on the board: an Other move's (free_keys), or a
    scheme's, by template position (template_keys)."""
    return free_keys(inst, act, argument) or template_keys(inst, act, argument)


# The tokens norm reads a formula by: a negation written as a term, not(X), and a bracket that only groups a term
# ((X): one after no name), neither after a letter, a digit or _ (cannot(p) and knot(p) are predicates of their own);
# any other bracket, a term's or a list's; and a comma, which makes not(a,b) a predicate of two arguments and no
# negation.
NORM_TOKEN = re.compile(r"(?P<neg>(?<!\w)not\()|(?P<group>(?<!\w)\()|(?P<open>[(\[])|(?P<close>[)\]])|(?P<comma>,)")


def norm(formula):
    """A formula as the replay compares it: as the engine keys it (docs/game-rules.md §1, "One proposition, one
    statement"; terms.NormalizeNegation), in the replay's own writing. Without the whitespace Go's strings.Fields
    removes (GO_SPACE; case T21: a tab, U+00A0 or U+3000 is no difference, as validate.py and agreement.py compare
    formulas); not(...) written as ¬, also inside a formula (an answer can place it in a premise:
    implies(a,not(p(x)))); a bracket that only groups a term left out (¬(p) is ¬p); and double negations cancelled, in
    either spelling and mixed: ¬¬p, not(not(p)), ¬not(p) and not(¬p) are p, and s(not(¬x)) is s(x). Two formulas the
    engine keys alike are alike under norm, and two it keys apart differ (test_to_wag_norm.py, on a table of the
    engine's own keys). norm writes a negation inside a formula ¬, where the board writes not(...): a move names the
    board's literal id (template_keys, board_id), and the replay compares the two through norm.

    A formula's negation is negated first, then normalized: norm("¬" + f), or negation(norm(f)); not "¬" + norm(f),
    which is ¬¬p for the negation of ¬p, which the board keys p. Before (the code review of 24 December 2026,
    CODE-3), norm cancelled no double negation, and the replay read ¬¬p and not(not(p)) as other formulas than p,
    which the board keys p."""
    f = compact(formula)
    if "(" not in f and "¬¬" not in f:
        return f
    stack, chars = [], list(f)
    for token in NORM_TOKEN.finditer(f):
        kind, at = token.lastgroup, token.start()
        if kind in ("neg", "group", "open"):
            stack.append((kind if kind != "open" else None, at))
        elif kind == "comma":
            if stack:
                stack[-1] = (None, stack[-1][1])
        elif stack:
            opened, start = stack.pop()
            if opened == "neg" and at > start + 4:          # not(X): ¬X
                chars[start:start + 4] = ["¬", "", "", ""]
                chars[at] = ""
            elif opened == "group" and at > start + 1:      # (X): X
                chars[start] = chars[at] = ""
    # Each run of negations is one negation or none: ¬ is a prefix of a term, so ¬¬X is the negation of ¬X.
    return re.sub("¬+", lambda m: "¬" if len(m[0]) % 2 else "", "".join(chars))


def negation(x):
    """A formula's negation, or a statement's opposite on the board, as the game takes it: ¬x, and x for ¬x."""
    return x[1:] if x.startswith("¬") else "¬" + x


# A predicate a case record's contraries pair, written as an atom (validate.py's ATOM_RE).
ATOM = re.compile(r"[a-z][a-z0-9_]*")


def read_contraries(case, case_path):
    """Each evaluative predicate's contraries, as validate.py's R20 and R22 read them (D138, D140 (d)): good and bad,
    contraries whether declared or not, and each pair the case record declares (`contraries`), both ways. Contraries that
    are not a list of pairs of two different predicates are refused in one line, as validate.py and the Go check refuse
    them."""
    contrary = {"good": {"bad"}, "bad": {"good"}}
    pairs = case.get("contraries", []) if isinstance(case, dict) else []
    if not (isinstance(pairs, list) and all(isinstance(pq, list) and len(pq) == 2 and pq[0] != pq[1]
                                            and all(isinstance(x, str) and ATOM.fullmatch(x) for x in pq) for pq in pairs)):
        sys.exit(f'{case_path}: its contraries are not a list of pairs of two different predicates, as [["good", "bad"]] '
                 '(D140)')
    for x, y in pairs:
        contrary.setdefault(x, set()).add(y)
        contrary.setdefault(y, set()).add(x)
    return contrary


def contraries_of(stmt, contrary):
    """A statement's contraries, as validate.py's contraries_of reads them for R20 and R22: of an evaluation, a formula
    of an evaluative predicate that is not negated, the same formula with each of its predicate's contraries (contrary,
    read_contraries) in its place, in order; none of any other formula, a fact's. stmt is compact."""
    m = re.match(r"([a-z_][A-Za-z0-9_\-]*)\((.+)\)\Z", stmt or "")
    if not m:  # negated, an atom, or no formula
        return []
    return [q + stmt[len(m.group(1)):] for q in sorted(contrary.get(m.group(1), ()))]


def discussion_direction(stmt, conc, contrary):
    """How an instance by the discussion (D096) argues the statement of the claim it is recorded at, stmt, from its
    conclusion, conc (both as norm gives them): (the move's type, its target, whether it argues against the statement).
    It argues its own conclusion (RC16): the statement, supported by the claim's side; its negation, by the other side,
    as an attack on the statement, or, when the statement is itself a negation, as support for what it negates; a
    contrary of the statement, as R20 reads one (D138, D140 (d)), as the attack on it, whose argument concludes its
    negation. Any other conclusion is not played (R20): (None, None, None). play_discussion plays the instance so, and
    compose_sides reads who owns it so."""
    if conc == stmt:
        return "support", stmt, False
    if conc == "¬" + stmt:
        return "attack", stmt, True
    if stmt.startswith("¬") and conc == stmt[1:]:
        return "support", conc, True
    if conc in contraries_of(stmt, contrary):
        return "attack", stmt, True
    return None, None, None


OTHER_SIDE = {"pro": "con", "con": "pro"}


def compose_sides(ann, items, thesis_id, contrary):
    """The side that makes each claim's move, composed along its target chain to the thesis (D073, the owner's decision
    of 22 November 2026: "the moving side is composed along the target chain to the thesis; ambiguous, multi-parent and
    cyclic cases are flagged, not guessed"). Before, the side was the claim's stance on its immediate target, so a
    reply to Con's argument was moved by Con and a backing of it by Pro, and an amendment's side was its Kialo
    relation, which is also to its parent and not to the thesis.

    Pro holds the thesis. A claim argues for or against its target (polarity_of), an argument of the side that put it
    forward: its move is that side's when it argues for it, the other side's when it argues against it. The target
    claim's own instances (its primary and its stages, which play_stages plays by the claim's side) are its side's; an
    instance by the discussion (D096) is its side's when it argues the claim's statement and the other side's when it
    argues against it (discussion_direction, as play_discussion plays it); a target instance left unresolved is its
    claim's side's only where all its instances are. An amendment or another course is composed so too: its polarity is
    the stance the discussion gives it (the guidelines, §5).

    What the chain does not settle is flagged, never guessed:
      - held: a claim with no record (its record held back, K43) has the side its placements in the discussion imply,
        each its parent's side composed with its Kialo relation, when they all imply the same one. Every side whose
        chain passes through such a claim names it (`held`). Kialo's relation agrees with the annotated polarity in
        all 452 records of the seven releases of 21 December 2026 whose target is their first Kialo parent.
      - placed: a record whose target is no claim of the discussion, or that names none, has its own placements'
        side, as a held claim has; it, and every side composed through it, names it (`placed`).
      - multi_parent: a record with further Kialo parents (R7, D118) moves at its actual target, by the side that
        target implies; each further placement is listed with the side it implies (its record's polarity and
        instance there, else its Kialo relation, `from: kialo`), and those that imply the other side are named
        (`placements_disagree`). They are not played (the replay plays a claim at its actual target).
      - no side, and so no move (`why`): the chain is a cycle; it reaches a claim with no record (or a record with no
        target in the discussion) whose placements imply different sides, or that has none; or it meets a record with no polarity, a target instance that is not one
        of its claim's, an unresolved instance whose claim's instances are not all one side's, or an instance by the
        discussion whose conclusion is neither the statement, its negation nor a contrary (R20).

    items: the items file's claims. Returns {claim id: {"side": "pro", "con" or None, "why": why there is none,
    "flags": {...}}} for every record and every claim of the items; the thesis is Pro's."""
    placements = {it["kialo_claim_id"]: [(str(p.get("claim_id") or ""), p.get("relation"))
                                         for p in it.get("kialo_parents") or [] if isinstance(p, dict)]
                  for it in items if isinstance(it, dict) and it.get("kialo_claim_id")}
    memo = {}

    def none(why, below=None):
        """No side, and why: below, the side-less claim the chain reaches, whose reason is given, not each link's."""
        if below is None:
            return {"side": None, "why": why, "flags": {}}
        return {"side": None, "why": f"{why} ({below.get('root', below['why'])})", "root": below.get("root", below["why"]),
                "flags": {k: v for k, v in below["flags"].items() if k == "cycle"}}

    def owner(tc, ti, s):
        """The side whose argument the instance ti of the claim tc is, tc's side being s, and why none is."""
        rec = ann.get(tc)
        if rec is None:  # held: its instances are unknown; its own argument, as its placements imply (flagged held)
            return s, None
        insts = [x for x in rec.get("instances") or [] if isinstance(x, dict)]
        if isinstance(ti, str):
            cands = [x for x in insts if x.get("id") == ti]
            if not cands:
                return None, f"its target instance {ti} is not one of {tc}'s"
        elif ti is None:
            cands = [primary(rec)]  # format 1: its claim's primary instance
        else:
            cands = insts or [{}]  # unresolved: any of its claim's instances
        stmt = norm((primary(rec).get("conclusion") or {}).get("formula"))
        sides = set()
        for x in cands:
            if x.get("by") != "the discussion":
                sides.add(s)
                continue
            against = discussion_direction(stmt, norm((x.get("conclusion") or {}).get("formula")), contrary)[2]
            if against is None:
                if isinstance(ti, str):
                    return None, (f"its target {ti}, an instance by the discussion, concludes neither {tc}'s statement, "
                                  "its negation nor a contrary (R20)")
                sides.update(("pro", "con"))
            else:
                sides.add(OTHER_SIDE[s] if against else s)
        if len(sides) != 1:
            return None, f"its target instance in {tc} is unresolved, and {tc}'s instances are not all one side's"
        return sides.pop(), None

    def from_placements(cid, path, what):
        """A side from cid's placements in the discussion, each its parent's side composed with its Kialo relation,
        when they all imply the same one; what says why it is read so (held, placed)."""
        ps = placements.get(cid)
        if not ps:
            return none(f"{cid} {what}, and has no placement in the discussion")
        implied, inherited = set(), {"held": set(), "placed": set()}
        for p, rel in ps:
            if rel not in ("pro", "con"):
                return none(f"{cid} {what}, and its placement under {p} is neither pro nor con")
            up = side(p, path)
            if up["side"] is None:
                return none(f"{cid} {what}, and {p}, where it is placed, has no side", up)
            implied.add(up["side"] if rel == "pro" else OTHER_SIDE[up["side"]])
            for k in inherited:
                inherited[k].update(up["flags"].get(k) or ())
        if len(implied) != 1:
            return none(f"{cid} {what}, and its placements in the discussion imply different sides")
        return {"side": implied.pop(), "why": None, "flags": {k: sorted(v) for k, v in inherited.items() if v}}

    def side(cid, path):
        if cid == thesis_id:
            return {"side": "pro", "why": None, "flags": {}}
        if cid in memo:
            return memo[cid]
        if cid in path:
            cycle = list(path[path.index(cid):]) + [cid]
            return {"side": None, "why": "its target chain is a cycle: " + " → ".join(cycle), "flags": {"cycle": cycle}}
        path = path + (cid,)
        rec = ann.get(cid)
        if rec is None:
            # Held back (K43): its placements' side; every side composed through it names it.
            res = from_placements(cid, path, "has no record")
            if res["side"] is not None:
                res["flags"]["held"] = sorted(set(res["flags"].get("held") or ()) | {cid})
        else:
            t = ((rec.get("target") or {}).get("actual")) or {}
            tc, ti = str(t.get("claim") or ""), t.get("instance")
            pol = polarity_of(rec, ((placements.get(cid) or [(None, None)])[0])[1])
            if pol is None:
                res = none("its record gives no polarity, and no role or Kialo relation implies one")
            elif not tc or (tc != thesis_id and tc not in ann and tc not in placements):
                # No target in the discussion: its own placements' side, flagged.
                res = from_placements(cid, path, f"names {'no target' if not tc else 'a target, ' + tc + ', that is no claim of the discussion'}")
                if res["side"] is not None:
                    res["flags"]["placed"] = sorted(set(res["flags"].get("placed") or ()) | {cid})
            else:
                up = side(tc, path)
                if up["side"] is None:
                    res = none(f"its target {tc} has no side", up)
                else:
                    own, why = owner(tc, ti, up["side"])
                    flags = {k: up["flags"][k] for k in ("held", "placed") if up["flags"].get(k)}
                    res = ({"side": own if pol == "for" else OTHER_SIDE[own], "why": None, "flags": flags} if own else
                           none(why))
        memo[cid] = res
        return res

    for cid in list(ann) + list(placements):
        side(cid, ())
    # Further placements, once every side is known (a further parent may be the claim's own descendant).
    for cid, rec in ann.items():
        if cid == thesis_id or memo[cid]["side"] is None:
            continue
        entries = {str(o.get("claim_id") or ""): o for o in ((rec.get("target") or {}).get("other_kialo_parents") or [])
                   if isinstance(o, dict)}
        further = [p for p, _ in (placements.get(cid) or [])[1:]]
        further += [p for p in entries if p not in further]
        if not further:
            continue
        listed = []
        for p in further:
            up, o = side(p, ()), entries.get(p)
            implied = None
            if up["side"] is not None and o is not None:
                # A further placement names its role by kind, and its polarity there (guidelines, R7).
                pol = polarity_of({"role": {"polarity": o.get("polarity"), "kind": o.get("role")}}, o.get("relation"))
                own = owner(p, o.get("instance"), up["side"])[0]
                implied = None if own is None or pol is None else own if pol == "for" else OTHER_SIDE[own]
            elif up["side"] is not None:
                rel = dict(placements.get(cid) or []).get(p)
                implied = up["side"] if rel == "pro" else OTHER_SIDE[up["side"]] if rel == "con" else None
            listed.append({"claim": p, "implies": implied, **({} if o is not None else {"from": "kialo"})})
        memo[cid]["flags"]["multi_parent"] = listed
        other = [x["claim"] for x in listed if x["implies"] not in (None, memo[cid]["side"])]
        if other:
            memo[cid]["flags"]["placements_disagree"] = other
    return memo


def game_title(disc):
    """The game's title, from the items file's discussion: its id and title, or its id alone (E8: every game
    was titled Kialo 13292)."""
    did, title = disc.get("id"), disc.get("title")
    did = did.strip(GO_SPACE) if isinstance(did, str) else ""
    title = title.strip(GO_SPACE) if isinstance(title, str) else ""
    name = f"Kialo {did}, annotated" if did else "Kialo discussion, annotated"
    return f"{name}: {title}" if title else name


def annotation_preservation(instance, source, annotation, argument, action):
    """A receipt of what the adapter kept, separate from legality/integration.

    This compares recorded formulas and bindings, not their truth or semantic
    equivalence. In particular, an answer-variable scheme can change asserts(S)
    when its answer is fixed by the target. Other can preserve the conclusion
    while its premises are free text: the annotated formulas as the game keys
    text (text_...), which it does not read as formulas, or the claim's literal
    text. Neither change is visible from conclusion_preserved alone.
    """
    expected = [p for p in instance.get("premises") or []
                if p.get("role") in ("premise", "assumption")]
    exceptions = [p for p in instance.get("premises") or [] if p.get("role") == "exception"]
    actual_premises = argument.get("premises")
    # The server leaves `exceptions` out when an argument has none (ArgState's omitempty), so a missing field is an
    # empty list, not an unknown; `premises` is always sent (the review of 3 December 2026, finding 1).
    actual_exceptions = argument.get("exceptions", [])

    def compare(records, actual):
        formulas = [p.get("formula") for p in records]
        # Missing server fields or unresolved formulas are unknown, never equality.
        if not isinstance(actual, list) or any(not isinstance(f, str) for f in formulas + actual):
            return {"equal": None, "missing": None, "added": None}
        old, new = Counter(norm(f) for f in formulas), Counter(norm(f) for f in actual)
        return {"equal": old == new, "missing": sorted((old - new).elements()),
                "added": sorted((new - old).elements())}

    expected_bindings = instance.get("bindings") or {}
    actual_bindings = action.get("variable_bindings") if isinstance(action, dict) else None
    # The game's Other plays free text as its premises (P1 ... P6: the record's premise formulas, or the claim's
    # text) and as a new argument's conclusion (C), whatever the annotated instance binds (an Other instance binds
    # nothing), so its bindings are not compared (finding 2): counted apart, not as changed.
    bindings_compared = argument.get("scheme") != "AS:other"
    # The converter sends atoms with underscores displayed as spaces (words).
    # Keep both raw maps. Ignore only that presentation difference when flagging.
    binding_changes = None
    if bindings_compared and isinstance(actual_bindings, dict):
        def binding_key(v):
            return norm(v.replace(" ", "_")) if isinstance(v, str) else v
        binding_changes = {k: {"annotated": expected_bindings.get(k), "executed": actual_bindings.get(k)}
                           for k in sorted(set(expected_bindings) | set(actual_bindings))
                           if binding_key(expected_bindings.get(k)) != binding_key(actual_bindings.get(k))}
    old_c = (instance.get("conclusion") or {}).get("formula")
    new_c = argument.get("conclusion")
    conclusion_equal = (norm(old_c) == norm(new_c)) if isinstance(old_c, str) and isinstance(new_c, str) else None
    premises = compare(expected, actual_premises)
    exceptions_check = compare(exceptions, actual_exceptions)
    return {
        "scope": "recorded binding and formula identity; not source entailment or truth",
        "instance": instance.get("id"),
        "source_claim": {"id": annotation.get("kialo_claim_id"), "text": source.get("text"),
                         "literal": annotation.get("literal"), "evidence": annotation.get("evidence")},
        "annotated": {"bindings": expected_bindings, "conclusion": instance.get("conclusion"),
                      "premises": expected, "exceptions": exceptions},
        "executed": {"argument": argument.get("id"), "scheme": argument.get("scheme"),
                     "bindings": actual_bindings, "conclusion": new_c,
                     "premises": actual_premises, "exceptions": actual_exceptions},
        "bindings_compared": bindings_compared,
        "binding_changes": binding_changes,
        "conclusion_equal": conclusion_equal,
        "premises": premises,
        "exceptions": exceptions_check,
        "all_recorded_formulas_equal": all_equal(conclusion_equal, premises["equal"], exceptions_check["equal"]),
    }


def all_equal(*checks):
    """Whether every check holds, in three values: False when one is False, however many are unknown; None when
    none is False and one is unknown; True when all hold (finding 2: one known difference is a difference)."""
    if any(c is False for c in checks):
        return False
    return None if any(c is None for c in checks) else True


def parents_first(order, ann):
    """The items in the order they are played: each claim after the claim its target names, whatever the items' order
    (R3.1; the reviews of revision 3: A E8, and revision 2's C E10; the verifier V4's patch). The next claim is the
    first one, in the items' order, whose target is played or is no claim of the items, so an order that is already
    parents first is kept as it is, and a claim waits only for its own target; a cycle is taken in the items' order,
    as converge.py's parents_first takes one. Before, a claim whose target came later was put off once, by its
    position, so a claim that answered a claim put off was played before it, with no target: a visible cascade
    (13292.233, with 13292.121 moved before its target), or a new argument counted as intended (13292.224, with
    13292.218 moved before its target). converge.py's parents_first takes every claim that is ready at once, a
    level at a time; this one takes one claim at a time, so a claim is played as near its place in the items as its
    target allows."""
    def target(it):  # as the replay reads it below
        return str((((ann[it["kialo_claim_id"]].get("target") or {}).get("actual")) or {}).get("claim") or "")
    ids = {it["kialo_claim_id"] for it in order}
    pending, played, out = list(order), set(), []
    while pending:
        nxt = next((it for it in pending if target(it) not in ids or target(it) in played
                    or target(it) == it["kialo_claim_id"]), pending[0])
        out.append(nxt)
        played.add(nxt["kialo_claim_id"])
        pending.remove(nxt)
    return out


# A target instance's reason that says the pass could not see it (converge.py's NOT_SHOWN): a lookup the alignment never
# made, not D102.
NOT_SHOWN = ("not shown", "not yet annotated")


def d102_open(rec):
    """Whether a record leaves its relation open under D102, as converge.py's d102_open reads it: a premise_backing with
    no question whose target names a claim, an instance and a premise, and leaves the premise's formula unresolved,
    {"unresolved": why}, for a reason of its own, not one that says the pass could not see the parent ("not shown", "not
    yet annotated"). Such a claim states a condition its target's argument presupposes (D102), which the replay reveals
    in that argument (play_reveal; docs/game-rules.md §11)."""
    role = rec.get("role") if isinstance(rec.get("role"), dict) else {}
    t = rec.get("target") if isinstance(rec.get("target"), dict) else {}
    a = t.get("actual") if isinstance(t.get("actual"), dict) else {}
    named = all(isinstance(a.get(k), str) and a[k].strip(GO_SPACE) for k in ("claim", "instance"))
    f = a.get("formula")
    why = f.get("unresolved") if isinstance(f, dict) and set(f) == {"unresolved"} else None
    return (role.get("kind") == "premise_backing" and role.get("cq") is None and a.get("part") == "premise" and named
            and isinstance(why, str) and why.strip(GO_SPACE) != ""
            and not any(x in " ".join(why.split()).casefold() for x in NOT_SHOWN))


def intended_of(cid, a, rel):
    """A claim's row as the replay begins it: its claim, scheme and role, and what its annotation intended
    (`intended`: scheme, the game's scheme, fit, role, question, polarity, target and conclusion), apart from what
    is played."""
    inst = primary(a)
    scheme = (inst.get("scheme") or {})
    wid = scheme.get("walton_id") or "none"
    pol = polarity_of(a, rel)
    entry = {"claim": cid, "scheme": wid, "role": (a.get("role") or {}).get("kind")}
    tgt0 = ((a.get("target") or {}).get("actual") or {})
    # Format 2 (docs/annotation-records.md) names the target's instance;
    # format 1's target is its claim's primary instance.
    tinst = tgt0.get("instance")
    entry["intended"] = {"walton_id": wid, "wag_id": WALTON_TO_WAG.get(wid), "fit": scheme.get("fit"),
                         "role": (a.get("role") or {}).get("kind"), "cq": (a.get("role") or {}).get("cq"),
                         "polarity": pol, "target_claim": tgt0.get("claim"),
                         "target_instance": tinst if isinstance(tinst, str) else ("unresolved" if tinst else None),
                         "target_part": tgt0.get("part"), "target_formula": tgt0.get("formula"),
                         "conclusion": (inst.get("conclusion") or {}).get("formula")}
    return entry


# The ways a claim is played with Other (`played`): its own new argument, an answer through a question, a move at an
# inference, or a move about a statement or premise.
OTHER_PLAYS = ("other", "other-new", "cq-other", "inference-other")


def with_statuses(report, statuses):
    """With --status, each row gets its record's statuses from the converge.py run (`status`, its status.json entry
    as written), beside what was played (R3.1; A W5; R1: "with each record's statuses beside its move")."""
    if statuses is not None:
        for e in report:
            e["status"] = statuses[e["claim"]]


def summarize(report, discussion, missing, not_in_items, pins, game, title, claim, claim_label, data_sha256,
              kind="policy"):
    """The report's summary, the rows (`moves`) last: what was played, counted by how, and what was not. It names the
    thesis's kind where it is value or fact (`kind`; D140 (d)), so that the counts of discussions of different kinds are
    told apart: a report that names none is of policy, as a case record that names none is, and the reports of policy
    discussions are as before. It counts the rows whose conclusion was compared through a contrary read as the negation
    (`contrary_as_negation`), where there are any."""
    # A coverage-gap or fallback argument can change its conclusion without
    # receiving the narrower conclusion_changed integration classification.
    receipts = [row["annotation_preservation"] for row in report if "annotation_preservation" in row]
    conclusion_counts = Counter(receipt.get("conclusion_equal") for receipt in receipts)
    contrary_rows = sum(1 for e in report if "contrary_as_negation" in e)
    return {"game": game, "title": title, "claim": claim, "claim_label": claim_label,
            **({"kind": kind} if kind != "policy" else {}),
            "played": sum(1 for e in report if not str(e.get("played", "")).startswith("no")),
            "with_their_scheme": sum(1 for e in report if e.get("played") in ("cq", "statement", "new", "inference")),
            "as_challenges": sum(1 for e in report if e.get("played") == "challenge"),
            "as_assertions": sum(1 for e in report if e.get("played") == "assert"),
            "revealed": sum(1 for e in report if "revealed" in (e.get("executed") or {})),
            "with_other": sum(1 for e in report if e.get("played") in OTHER_PLAYS),
            # Beside "as intended": a claim coded Other and played with Other to its own conclusion is as intended,
            # but no scheme of the game was tested by it (K43; the review of revision 2, C E10 and D on K33's bar)
            "as_intended_not_other": sum(1 for e in report if e.get("integration") == "as_intended"
                                         and e.get("played") not in OTHER_PLAYS),
            "secondary_played": sum(1 for e in report for x in e.get("secondary") or [] if x.get("played")),
            "secondary_integration": dict(sorted(Counter(x.get("integration") for e in report
                                                         for x in e.get("secondary") or []).items())),
            "not_played": sum(1 for e in report if str(e.get("played", "")).startswith("no")),
            # Who made each claim's move, composed along its target chain (D073), and the rows whose side is flagged.
            "sides": {**{k: sum(1 for e in report if e.get("side") == v) for k, v in (("pro", "pro"), ("con", "con"),
                                                                                 ("none", None))},
                      **{f: sum(1 for e in report if f in (e.get("side_flags") or {}))
                         for f in ("held", "placed", "multi_parent", "placements_disagree", "cycle")}},
            **({"contrary_as_negation": contrary_rows} if contrary_rows else {}),
            "missing": {"count": len(missing), "claims": missing},
            **({"not_in_items": {"count": len(not_in_items), "claims": not_in_items}} if not_in_items else {}),
            "fragments": sum(1 for e in report if e.get("fragment")),
            "integration": {k: sum(1 for e in report if e.get("integration") == k)
                            for k in ("as_intended", "conclusion_changed", "question_changed", "coverage_gap", "failed",
                                      "duplicate", "cascade", "not_played", "revealed")},
            "data_sha256": data_sha256,
            **pins,
            "annotation_preservation": {
                "scope": "primary played arguments only; identity is not source truth",
                "receipts": len(receipts),
                "conclusion_formulas": {"equal": conclusion_counts[True], "different": conclusion_counts[False],
                                        "uncomparable": conclusion_counts[None]},
                "all_recorded_formulas_equal": sum(e.get("annotation_preservation", {}).get("all_recorded_formulas_equal") is True for e in report),
                "changed_bindings": sum(bool(e.get("annotation_preservation", {}).get("binding_changes")) for e in report),
                "bindings_not_compared": sum(e.get("annotation_preservation", {}).get("bindings_compared") is False
                                             for e in report),
                "changed_premises": sum(e.get("annotation_preservation", {}).get("premises", {}).get("equal") is False for e in report)},
            "discussion": discussion,
            "moves": report}


def finish(args, summary, exp, missing, not_in_items, order):
    """Writes the report and the export (none when no game was made), prints the summary, and exits 1 for a record of a
    claim the items file does not hold, or a claim with no record unless --allow-missing."""
    # Closed before a missing claim's exit, below.
    if args.report:
        with open(args.report, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=1, ensure_ascii=False)
    if args.export and exp is not None:
        with open(args.export, "w", encoding="utf-8") as fh:
            json.dump(exp, fh, ensure_ascii=False)
    print(json.dumps({k: v for k, v in summary.items() if k != "moves"}, indent=1))
    if not_in_items:
        shown = ", ".join(not_in_items[:5]) + (f" and {len(not_in_items) - 5} more" if len(not_in_items) > 5 else "")
        sys.exit(f"{args.annotations}: records for {shown}, which {args.items} does not hold: listed as not_in_items "
                 f"in the report, and not played")
    if missing and not args.allow_missing:
        shown = ", ".join(missing[:5]) + (f" and {len(missing) - 5} more" if len(missing) > 5 else "")
        sys.exit(f"{args.annotations}: no record for {shown} ({len(missing)} of the {len(missing) + len(order)} claims "
                 f"of {args.items} other than the thesis): listed as missing in the report; --allow-missing accepts that")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("annotations")
    ap.add_argument("items")
    ap.add_argument("base")
    ap.add_argument("--report")
    ap.add_argument("--export")
    ap.add_argument("--case", help="the case record (wag-case/1) whose profile the game has: its agent, actors and "
                    "actions (D094 (b)); default: case.json beside the items file")
    ap.add_argument("--allow-missing", action="store_true",
                    help="exit 0 although a claim of the items file other than the thesis has no record (the report "
                         "lists such claims as missing either way)")
    ap.add_argument("--status", help="the status.json of the converge.py run whose converged.json or released.json is "
                    "replayed: each move's row gets its record's statuses (`status`), and the report pins the file; "
                    "refused unless the status is of the replay's files")
    args = ap.parse_args()
    # The files read as Go reads them (case AN2): one line, no traceback, where Go refuses one.
    try:
        ann = annotation_items(go_load(args.annotations))
    except (OSError, ValueError) as e:
        sys.exit(f"{args.annotations}: {e}")
    try:
        items = go_load(args.items)
    except (OSError, ValueError) as e:
        sys.exit(f"{args.items}: {e}")
    base = args.base.rstrip("/")
    disc = items.get("discussion") if isinstance(items, dict) else None
    thesis_id = disc.get("thesis_claim_id") if isinstance(disc, dict) else None
    if not isinstance(thesis_id, str):
        sys.exit(f"{args.items}: its discussion names no thesis (thesis_claim_id)")
    # The game's profile is the case's (D094 (b)): its agent, and the actions
    # the discussion deliberates, each with its actor and aliases.
    case_path = args.case or os.path.join(os.path.dirname(os.path.abspath(args.items)), "case.json")
    # Read by the shared reader, as the other files given are, before the game is made (case AN5b): a
    # refusal is one line naming the file.
    try:
        case = go_load(case_path)
    except (OSError, ValueError) as e:
        sys.exit(f"{case_path}: {e}")
    # The thesis's kind (D140 (d)): a case record that names none is of policy. A thesis of value or fact is played as
    # one of policy is, since the owner's decision of 10 December 2026 (before, not until the persuasion protocol,
    # D087): the game's profile is the case record's, with the default agent (game.ProfileFromCase).
    case_thesis = case.get("thesis") if isinstance(case, dict) else None
    thesis_kind = case_thesis.get("kind", "policy") if isinstance(case_thesis, dict) else "policy"
    if thesis_kind not in ("policy", "value", "fact"):
        sys.exit(f"{case_path}: its thesis's kind is {thesis_kind!r}, not policy, value or fact (D140)")
    # Each evaluative predicate's contraries, as validate.py's R20 reads them: a reply that concludes a contrary of the
    # statement it is against is played as the attack on that statement (D138, D140 (d); below).
    contrary = read_contraries(case, case_path)
    # The game's claim is the thesis's conclusion, from the thesis's own record (E8 of the external findings of
    # 2026-12-05: a file with no such record was played as batch 2's thesis, the meat tax).
    th = ann.get(thesis_id)
    if th is None:
        sys.exit(f"{args.annotations}: the thesis {thesis_id} has no record")
    conc = primary(th).get("conclusion")
    formula = conc.get("formula") if isinstance(conc, dict) else None
    claim = compact(formula) if isinstance(formula, str) else ""
    if not claim:
        sys.exit(f"{args.annotations}: the thesis {thesis_id} has no conclusion formula")
    # The files the report is made from, pinned by their bytes (E8).
    pins = {"annotation_sha256": sha256_file(args.annotations), "items_sha256": sha256_file(args.items),
            "case_sha256": sha256_file(case_path)}
    # The replay's join to the statuses (R3.1; A W5): read and checked before any game is made.
    statuses, migration = (read_status(args.status, args.annotations, args.items, case_path, set(ann)) if args.status
                           else (None, None))
    if statuses is not None:
        pins["status_sha256"] = sha256_file(args.status)
    for step in migration or ():
        # The file replayed is this migration's or recode's output, or the input of the recode that follows it.
        key = "recode_sha256" if step.endswith(".report.json") else "migration_sha256"
        pins[key] = sha256_file(step)
    title = game_title(disc)
    # A claim with no record is listed as missing and counted, not dropped from the order unseen (E8).
    missing = [it["kialo_claim_id"] for it in items["items"]
               if it["kialo_claim_id"] != thesis_id and it["kialo_claim_id"] not in ann]
    # A record of a claim the items file does not hold is not played either: listed and refused, never ignored
    # unseen (the external findings' E8: "require the expected assignments").
    in_items = {it["kialo_claim_id"] for it in items["items"]}
    not_in_items = sorted(c for c in ann if c not in in_items)
    order = [it for it in items["items"] if it["kialo_claim_id"] != thesis_id and it["kialo_claim_id"] in ann]
    meta = call(base, "/api/meta")
    st = call(base, "/api/games", {"title": title, "mode": "debate", "allow_other": True,
                                   "seats": [{"name": "Pro", "kind": "human"}, {"name": "Con", "kind": "human"}],
                                   "claim": claim, "concede_on_pass": False, "max_rounds": 0, "case": case,
                                   **extended_request(meta)})
    if not isinstance(st, dict) or not isinstance(st.get("id"), str):
        # One line where the server makes no game: one built before discussions of value and fact were played refuses
        # their case record, whose thesis names no action.
        why = (st.get("result") or {}).get("error") if isinstance(st, dict) else None
        sys.exit(f"{base}: the game was not made: {why or st}")
    gid = st["id"]
    WALTON_TO_WAG.update(game_schemes(meta))
    THESIS_INDEPENDENT.clear()
    THESIS_INDEPENDENT.update({x["id"]: x["answer_variable"] for x in (meta or {}).get("schemes") or []
                               if isinstance(x, dict) and x.get("thesis_independent") and x.get("answer_variable")})
    STATEMENT_VARIABLES.clear()
    TEMPLATES.clear()
    for x in (meta or {}).get("schemes") or []:
        if not isinstance(x, dict) or not isinstance(x.get("id"), str):
            continue
        if not x.get("free"):
            vs = {v for v, spec in (x.get("variables") or {}).items() if isinstance(spec, dict) and spec.get("type") == "proposition"}
            if x.get("answer_variable"):
                vs.add(x["answer_variable"])
            STATEMENT_VARIABLES[x["id"]] = vs
        c = x.get("carneades") or {}
        TEMPLATES[x["id"]] = (list(c.get("premises") or []), list(c.get("assumptions") or []))
    played = {}  # claim id -> {"arg": aN, "conclusion": stmt id}
    played_inst = {}  # instance id -> the same: each claim's primary instance, and each of its stages played (play_stages)
    report = []
    discussion = []  # D096: the instances by the discussion, played apart from the claims' moves
    backs = {}  # a claim played as a fragment -> {"formula": the premise it backs, "trec": the argument that has it}
    formula_of = {}  # a free-text statement an Other move made of a record's formula (free_keys) -> that formula
    arg_keys = {}  # an argument an Other move made -> its free-text premises by formula (free_keys), for a duplicate of it

    def dup_keys(inst, arg):
        """The free-text premises of a duplicate (G1: the same scheme, conclusion and premises as the argument arg on
        the board): the ids arg's own Other move got for them, by formula, those the duplicate's record has. The game
        keys free text by its words, so the same premise is the same statement of the board, whatever order a move
        binds them in. Before (34335's stage-1 replay, 13 December), a duplicate kept none: its stages named their
        premise's formula, which is no statement of the board, and the game refused them (S7)."""
        recorded = {norm(q.get("formula")) for q in (inst or {}).get("premises") or []
                    if isinstance(q, dict) and isinstance(q.get("formula"), str)}
        return {f: i for f, i in (arg_keys.get(arg) or {}).items() if f in recorded}

    def formula_view(sid):
        """A statement id of the board as the formula the replay put it there for: a free-text statement an Other move
        made of a record's formula (free_keys) as that formula, its negation as the formula's; any other id as it
        is. The replay compares formulas through it."""
        if not isinstance(sid, str):
            return sid
        neg = sid.startswith("¬")
        f = formula_of.get(sid[1:] if neg else sid)
        if f is None:
            return sid
        return (f[1:] if f.startswith("¬") else "¬" + f) if neg else f

    def board_id(formula, rec):
        """The id a formula has on the board where the move of a played claim (rec) put it there under another name: a
        premise its Other move bound as free text (free_keys); or the statement its argument concludes, or that
        statement's negation, where that statement is free text or stands for a formula its record names otherwise
        (rec's "formula": a contrary played as the negation, contrary_as_negation), and where it is the formula itself
        with a nested negation the game wrote as not(...) (D183: a discussion step on a reply, concluding the reply's
        statement); else the formula itself, compact (T25)."""
        f = compact(formula)
        key = ((rec or {}).get("keys") or {}).get(norm(f))
        if key:
            return key
        c = (rec or {}).get("conclusion")
        v = (rec or {}).get("formula") or (formula_view(c) if isinstance(c, str) else None)
        if isinstance(c, str):
            v, n = norm(v), norm(f)
            if n == v:
                return c
            if n == "¬" + v or v == "¬" + n:
                return negation(c)
        return f

    def formula_of_ids(*ids):
        """The formula each free-text statement among ids is for (formula_view), for a row: {id: formula}."""
        out = {}
        for x in ids:
            k = x[1:] if isinstance(x, str) and x.startswith("¬") else x
            if isinstance(k, str) and k in formula_of:
                out[k] = formula_of[k]
        return dict(sorted(out.items()))

    bound = {}  # the claim being played: its route -> {"variable", "annotated", "bound"}, a thesis-independent binding

    def bind_thesis_independent(wag, bindings, landing, how):
        """The bindings of a move made with a thesis-independent scheme (expert opinion, position to know: the game marks
        them so, with their answer variable), its answer variable bound to the formula the move concludes, its target's
        whole formula (Pyon and Ri 2022, p. 801: any claim can be reduced to the form of such a scheme's conclusion;
        the playability report, section 3.7). Before (11 December), the replay sent the record's own binding, and the
        game, which binds that variable to the statement a move is about, took it out: the row was conclusion_changed,
        the expert's narrower statement beside the target's. Other bindings are left as they are."""
        var = THESIS_INDEPENDENT.get(wag)
        if not var or not landing:
            return bindings
        bound[how] = {"variable": var, "annotated": bindings.get(var), "bound": formula_view(landing)}
        return dict(bindings, **{var: landing})

    def state():
        return call(base, f"/api/games/{gid}")

    def move(side, action, why):
        s = state()
        me = "Pro" if side == "pro" else "Con"
        if s["active"] != me:
            call(base, f"/api/games/{gid}/move", {"action": {"type": "abstain"}, "why": "keeps the Kialo order"})
        return call(base, f"/api/games/{gid}/move", {"action": action, "why": why})

    def play_stages(cid, a, inst, side):
        """Every instance of a claim besides its primary and the discussion's, after the primary, in the record's order:
        the other stages of a serial argument, whose conclusion functions as another's premise (Walton 1996, p. 89;
        Walton 2006, p. 146; Walton and Gordon 2015, p. 517), so that a reply to one has a target: its critical
        questions can be posed once it is put forward, a substitution instance of its scheme, partial or whole (Walton,
        Reed and Macagno 2008, pp. 385-386 and 389). A stage whose conclusion is a premise of the primary, or of a stage
        played before it, is played for that premise, where its argument put it on the board (board_id: free text where
        it was played with Other, free_keys); any other stage is an argument of its own, concluding its own conclusion.
        Each is played with its scheme where the game has it, else, or where the game refuses it, with Other (the
        record's premises, as the main path binds them), and labelled as the main path labels such a move: as intended
        with its scheme, concluding its own conclusion (conclusion_changed when it concludes another formula);
        coverage_gap with Other where the game lacks the scheme, failed where it has it; as intended with Other where
        Other is the stage's own scheme. Before (11 December), a stage was played only for a premise of a primary played
        with its own scheme, and only with its own scheme: a reply to any other was a cascade. What each did."""
        out = []
        literal = " ".join(a.get("literal") or [])[:300]
        owners = [(inst, played.get(cid))]
        for sec in a.get("instances") or []:
            if sec is inst or sec.get("primary") or sec.get("by") == "the discussion":
                continue
            sw = (sec.get("scheme") or {}).get("walton_id") or "none"
            sconc = compact((sec.get("conclusion") or {}).get("formula") or "")
            wag2 = WALTON_TO_WAG.get(sw)
            bindings = binding_values(sec.get("bindings"), wag2)
            text = (sec.get("conclusion") or {}).get("en") or sconc or literal
            # Where it goes: a premise of the primary, or of a stage played before it, as the board has it.
            target = None
            for owner, orec in owners:
                prem = {norm(q.get("formula")) for q in owner.get("premises") or []
                        if q.get("role") in ("premise", "assumption") and isinstance(q.get("formula"), str)}
                if sconc and orec and norm(sconc) in prem:
                    target = board_id(sconc, orec)
                    break
            acts = []
            if target:
                if wag2:
                    # At the premise it carries, with its scheme; where the game refuses that (a premise its primary's
                    # Other move put on the board as free text, which no scheme concludes: S9), with Other there, as
                    # the main path plays a claim at such a premise, and labelled as it labels that fallback. Not as an
                    # argument of its own: its conclusion would be another statement than the premise, and it would
                    # back nothing on the board (as V4-1 found of a new argument counted as intended).
                    acts.append(("statement", {"type": "support", "target_stmt_id": target, "scheme_id": wag2,
                                               "variable_bindings": bindings, "text": text}))
                acts.append(("other", {"type": "support", "target_stmt_id": target, "scheme_id": "AS:other", "text": text,
                                       "variable_bindings": dict(other_premises(sec, literal, (target, sconc)))}))
            else:
                if wag2:
                    acts.append(("new", {"type": "support", "scheme_id": wag2, "variable_bindings": bindings, "text": text}))
                acts.append(("other-new", {"type": "support", "scheme_id": "AS:other", "text": text,
                                           "variable_bindings": dict(other_premises(sec, literal, (sconc,)), C=sconc or text)}))
            rec = {"instance": sec.get("id"), "scheme": sw, "wag_id": wag2, "premise": target}
            errors = []
            for how, act in acts:
                why = f"Kialo {cid}: its instance {sec.get('id')}, {sw}" + (", for the premise it carries" if target else ", a stage of its own")
                res = move(side, act, why).get("result") or {}
                fixed = re.findall(r"leave (\w+) out", res.get("error") or "")
                if not res.get("accepted") and fixed:
                    act = dict(act, variable_bindings={k: v for k, v in act["variable_bindings"].items() if k not in fixed})
                    res = move(side, act, why).get("result") or {}
                refused = words_refusal(res.get("error")) if not res.get("accepted") and how in ("statement", "new") else None
                words = premise_words(sec, refused[1]) if refused and refused[0] in act["variable_bindings"] else None
                if words:
                    # A value the stage carries from its record (a bridge's ground: a premise an Other step held as
                    # words) that the game's language cannot read: sent once more as the words of the premise that
                    # states it, as the game's message asks (release v2's REGISTER.md §9, D182), and reported so.
                    act = dict(act, variable_bindings=dict(act["variable_bindings"], **{refused[0]: words}))
                    res = move(side, act, why).get("result") or {}
                    if res.get("accepted"):
                        rec["with_words"] = {"variable": refused[0], "value": refused[1], "words": words}
                g1 = re.match(r"G1: this argument is already in the graph as (\S+)", res.get("error") or "")
                if not res.get("accepted") and g1:
                    # The same argument (scheme, conclusion, premises) is on the board already, another claim's: the
                    # stage is that argument, a duplicate, and a reply to it is played there.
                    errors.append(f"{how}: {res.get('error')}")
                    st = state()
                    at = {"arg": g1.group(1), "conclusion": ((st.get("arguments") or {}).get(g1.group(1)) or {}).get("conclusion")}
                    keys = dup_keys(sec, g1.group(1))
                    if keys:
                        at["keys"] = keys
                    played_inst[sec.get("id")] = at
                    owners.append((sec, at))
                    rec.update(played=False, how="duplicate", arg=g1.group(1), integration="duplicate", error="; ".join(errors))
                    break
                if not res.get("accepted"):
                    errors.append(f"{how}: {res.get('error')}")
                    continue
                arg = (res.get("arg_ids") or [None])[0]
                st = state()
                concl = st["arguments"][arg]["conclusion"] if arg in st["arguments"] else None
                at = {"arg": arg, "conclusion": concl}
                keys = move_keys(sec, act, st["arguments"].get(arg))
                if keys:
                    at["keys"] = arg_keys[arg] = keys
                    if how in ("other", "other-new"):
                        formula_of.update((k, f) for f, k in keys.items() if norm(k) != f)
                if how in ("other", "other-new"):
                    at["other"] = True
                if how == "other-new" and sconc and isinstance(concl, str) and norm(concl) != norm(sconc):
                    # Its conclusion, free text on the board, stands for the stage's formula: a reply at it is made there.
                    at["formula"] = sconc
                    formula_of.setdefault(concl, sconc)
                played_inst[sec.get("id")] = at
                owners.append((sec, at))
                done = norm(formula_view(concl)) if concl else None
                preserved = (done == norm(sconc)) if done and sconc else None
                if how in ("statement", "new"):
                    label = "as_intended" if preserved else "conclusion_changed" if preserved is False else "failed"
                elif sw == "other":
                    label = "as_intended" if preserved is not False else "conclusion_changed"
                else:
                    label = "coverage_gap" if not wag2 else "failed"
                rec.update(played=True, how=how, arg=arg, conclusion=concl, conclusion_preserved=preserved, integration=label)
                if errors:
                    rec["fallback_after"] = errors
                break
            else:
                rec.update(played=False, integration="failed" if wag2 else "not_played", error="; ".join(errors))
            out.append(rec)
        return out

    def play_discussion(owner, a, side):
        """D096 (annotation-records.md §13): an instance by the discussion is the argument the
        discussion needs for the claim it is recorded at. It is played as an argument for its
        conclusion, that claim's statement (its primary instance's conclusion) or its negation, with
        its scheme, by the claim's side, or the other side when it argues against the statement. The
        game must have its scheme: it is not played with Other, which would leave its premises off the
        board. It is recorded as a played instance, so that claims at it are played there."""
        stmt = norm((primary(a).get("conclusion") or {}).get("formula"))
        for ins in a.get("instances") or []:
            if ins.get("by") != "the discussion":
                continue
            sw = (ins.get("scheme") or {}).get("walton_id")
            wag2 = WALTON_TO_WAG.get(sw)
            conc = norm((ins.get("conclusion") or {}).get("formula"))
            rec = {"claim": owner, "instance": ins.get("id"), "scheme": sw, "wag_id": wag2, "conclusion": conc}
            # The move argues the instance's own conclusion (RC16; discussion_direction, which compose_sides reads
            # too): the claim's statement, its negation, what a negated statement negates, or a contrary of it.
            kind, target, against = discussion_direction(stmt, conc, contrary)
            if not wag2:
                rec.update(played=False, error=f"the game has no scheme for {sw}")
            elif not stmt:
                rec.update(played=False, error=f"{owner} has no statement for it to argue")
            elif kind is None:
                nor = " nor its contrary (%s)" % " or ".join(contraries_of(stmt, contrary)) if contraries_of(stmt, contrary) else ""
                rec.update(played=False, error=f"it concludes {conc or 'nothing'}, neither {owner}'s statement ({stmt}) "
                                               f"nor its negation{nor} (R20)")
            else:
                who = side if not against else ("con" if side == "pro" else "pro")
                target = board_id(target, played.get(owner))  # the claim's statement as its move put it on the board
                act = {"type": kind, "target_stmt_id": target, "scheme_id": wag2,
                       "variable_bindings": binding_values(ins.get("bindings"), wag2),
                       "text": (ins.get("conclusion") or {}).get("en") or conc}
                why = f"Kialo {owner}: the discussion's instance {ins.get('id')}, {sw} (D096)"
                r = move(who, act, why)
                res = r.get("result") or {}
                fixed = re.findall(r"leave (\w+) out", res.get("error") or "")
                if not res.get("accepted") and fixed:
                    act = dict(act, variable_bindings={k: v for k, v in act["variable_bindings"].items() if k not in fixed})
                    r = move(who, act, why)
                    res = r.get("result") or {}
                if res.get("accepted"):
                    arg = (res.get("arg_ids") or [None])[0]
                    st = state()
                    concl = st["arguments"][arg]["conclusion"] if arg in st["arguments"] else None
                    played_inst[ins.get("id")] = {"arg": arg, "conclusion": concl}
                    keys = move_keys(ins, act, st["arguments"].get(arg))
                    if keys:
                        played_inst[ins.get("id")]["keys"] = arg_keys[arg] = keys
                    rec.update(played=True, arg=arg, side=who, target_stmt=target)
                    # A contrary played as the negation, or a statement that stands for one (its claim's move played a
                    # contrary so): the instance's conclusion is on the board as another formula, by which claims at it
                    # are played there (board_id) and compared (contrary_as_negation).
                    landing = target if kind == "support" else negation(target)
                    if (conc in contraries_of(stmt, contrary) or "formula" in (played.get(owner) or {})) and \
                            concl == landing and norm(formula_view(concl)) != conc:
                        played_inst[ins.get("id")]["formula"] = conc
                        rec["contrary_as_negation"] = {"annotated": conc, "as": norm(formula_view(concl))}
                else:
                    rec.update(played=False, error=res.get("error"))
            discussion.append(rec)

    def played_with_other(claim_id):
        """Whether the claim was played with Other where its annotation
        meant a scheme: its premises are on the board as free text, if at
        all (free_keys), and its exceptions are not."""
        for e in report:
            if e["claim"] == claim_id:
                return e.get("played") in ("other", "other-new", "inference-other") and not e.get("fragment")
        return False

    def conclusion_changed(claim_id):
        """The claim's row if its argument concludes another formula than its
        annotated one (case T22): its annotated conclusion is not that
        argument's, so a claim at its conclusion is about a statement the
        argument does not put on the board."""
        for e in report:
            if e["claim"] == claim_id:
                return e if e.get("integration") == "conclusion_changed" else None
        return None

    def play_assert(cid, a, entry, side, pol, tgt0, trec, secondary_target=False, tried=None):
        """A claim coded none, a bare assertion (D147): it states its own proposition, the conclusion its record states,
        for or against its target, with no argument. It is played as the game's assertion (docs/game-rules.md §10): that
        statement, which holds until it is questioned, for or against the target as the record's polarity says; against
        a target, it conflicts with it (the assertion's argument concludes its opposite). At a premise or a conclusion
        the target is that statement on the board; at an exception the polarity is the stance on the argument, so an
        assertion against the argument is for the exception; at an inference it is for or against the argument's
        inference. A target that is not on the board is a cascade, as the main path labels one: its claim not played;
        or its statement refused (S7) where its target was played with Other, or concludes another formula than its
        annotation, the assertion then made at the annotated one (T22). A record with no statement of its own is not
        played. Taken, the row is as intended, unless the record names a question (a bare assertion coded as the
        answer to it): the game's assertion answers no question, so the row is question_changed, with the question
        annotated and none executed, and the challenge tried before it, if any (`tried`), kept as refused
        (`fallback_after`). A clarification is not played: it is no
        reason for or against its target. Its row's `executed` gives the statement asserted, the target and the
        polarity, and the assertion's argument (`arg`, none for an assertion of the target itself or of its opposite,
        which joins the target's issue); the claim's statement, as the game keyed it, is its conclusion on the board,
        for the claims that answer it. No receipt (annotation_preservation): an assertion is no argument of a scheme."""
        kind = (a.get("role") or {}).get("kind")
        own = compact((primary(a).get("conclusion") or {}).get("formula") or "")
        tclaim, tpart = str(tgt0.get("claim") or ""), str(tgt0.get("part") or "conclusion")
        if kind == "clarification":
            entry.update(played="no: a clarification is no reason for or against its target", executed=None,
                         integration="not_played")
            return entry
        if not own:
            entry.update(played="no: a bare assertion with no statement of its own (its conclusion's formula)",
                         executed=None, integration="not_played")
            return entry
        act = {"type": "assert", "statement": own, "text": " ".join(a.get("literal") or [])[:300] or own}
        changed_target = False
        if tpart == "inference":
            if not trec or not trec.get("arg"):
                entry.update(played=f"no: its inference target {tgt0.get('instance') or tclaim} is not on the board",
                             executed=None, integration="cascade")
                return entry
            act.update(target_arg_id=trec["arg"], polarity=pol)
        elif tclaim == thesis_id and not secondary_target and tpart.startswith("conclusion"):
            act.update(target_stmt_id=claim, polarity=pol)
        elif trec:
            if tpart.startswith("conclusion"):
                sid = trec["conclusion"]
                changed = None if secondary_target else conclusion_changed(tclaim)
                if changed:
                    # T22: the assertion is about its target's annotated conclusion, not the formula its argument
                    # concludes; where the game refuses it (S7), a cascade (below), as on the main path.
                    sid, changed_target = changed["conclusion_change"]["annotated"], True
            else:
                f = tgt0.get("formula") or (tpart.split(":", 1)[1].strip() if ":" in tpart else "")
                sid = board_id(compact(f), trec) if compact(f) else None
            if not sid:
                entry.update(played=f"no: its target's {tpart} names no statement", executed=None, integration="failed")
                return entry
            at_exception = tpart.startswith("exception")
            act.update(target_stmt_id=sid, polarity=(("against" if pol == "for" else "for") if at_exception else pol))
        elif tclaim:
            entry.update(played=f"no: its target ({tclaim}, {tpart}) is not on the board", executed=None,
                         integration="cascade")
            return entry
        r = move(side, act, f"Kialo {cid}: a bare assertion (D147, D164)")
        res = r.get("result") or {}
        if tried:
            entry["fallback_after"] = [tried]
        if not res.get("accepted"):
            # The same assertion already made (A3: the same side, statement, target and polarity) is a duplicate; a
            # target statement not on the board (S7) where the target was played with Other, or concludes another
            # formula than its annotation (T22), a cascade, as on the main path; any other refusal, a failure.
            err = str(res.get("error"))
            label = "duplicate" if err.startswith("A3") else "failed"
            stage_with_other = secondary_target and (played_inst.get(tgt0.get("instance")) or {}).get("other")
            if label == "failed" and ("S7" in err or "S8" in err) and (played_with_other(tclaim) or changed_target or stage_with_other):
                label = "cascade"
            entry.update(played="no: assert: " + err, executed=None, integration=label)
            return entry
        arg = (res.get("arg_ids") or [None])[0]
        s = state()
        premises = ((s.get("arguments") or {}).get(arg) or {}).get("premises") if arg else None
        stmt = premises[0] if isinstance(premises, list) and premises else own  # the statement as the game keyed it
        played[cid] = {"arg": arg, "conclusion": stmt}
        played_inst[primary(a).get("id") or cid] = played[cid]
        entry["played"] = "assert"
        entry["executed"] = {"how": "assert", "statement": stmt, "polarity": act.get("polarity"),
                             "target_stmt": act.get("target_stmt_id"), "target_arg": act.get("target_arg_id"), "arg": arg,
                             "conclusion": stmt}
        keyed = formula_of_ids(act.get("target_stmt_id"))  # a target the game keyed as free text, with its formula
        if keyed:
            entry["executed"]["formula_of"] = keyed
        entry["conclusion_preserved"] = norm(stmt) == norm(own)
        named = (a.get("role") or {}).get("cq")
        if kind == "cq_answer" and named:
            entry["integration"] = "question_changed"
            entry["question_change"] = {"annotated": named, "executed": None}
        else:
            entry["integration"] = "as_intended"
        return entry

    def play_reveal(cid, a, entry, side, tgt0):
        """A claim whose target's formula is open under D102 (d102_open): it states a condition its target's argument
        presupposes, a hidden premise, which can be revealed incrementally, as the protocol allows (Gordon and Walton
        2006, pp. 5 and 8). Its own statement, the conclusion its record states, is revealed as an assumption of the
        target's argument (docs/game-rules.md §11), presumed by the side that reveals it, the claim's, until it is
        questioned; then the claim's move is made at it: a bare assertion (none) is the statement revealed; a claim
        with a scheme argues for it, with its scheme where the game has it, else with Other, as a premise backing is.
        The row keeps the open formula (`unresolved_target`) and gives the statement revealed and the argument it is
        in (`executed.revealed`); `revealed` where the reveal was taken (and the claim's argument, if any, with its
        scheme, concluding its own conclusion), the target's premise being the replay's reading, not the
        annotation's; else as a move about a statement is labelled. A target whose argument is not on the board is a
        cascade. Before D164, such a claim was not played (D102)."""
        entry["unresolved_target"] = {"formula": tgt0["formula"]["unresolved"]}
        tclaim, tinst = str(tgt0.get("claim")), tgt0.get("instance")
        trec = played.get(tclaim) if tinst == primary(ann.get(tclaim, {})).get("id") else played_inst.get(tinst)
        inst = primary(a)
        own = compact((inst.get("conclusion") or {}).get("formula") or "")
        wid = ((inst.get("scheme") or {}).get("walton_id")) or "none"
        literal = " ".join(a.get("literal") or [])[:300] or own
        if side is None:
            entry.update(played="no: no side: " + sides[cid]["why"], executed=None, integration="not_played")
            return entry
        if not trec or not trec.get("arg"):
            entry.update(played=f"no: its target's argument ({tinst}) is not on the board", executed=None,
                         integration="cascade")
            return entry
        if not own:
            entry.update(played="no: it states no statement of its own (its conclusion's formula) to reveal",
                         executed=None, integration="not_played")
            return entry
        res = move(side, {"type": "reveal", "target_arg_id": trec["arg"], "statement": own, "text": literal},
                   f"Kialo {cid}: a condition {tclaim}'s argument presupposes, revealed (D102)").get("result") or {}
        if not res.get("accepted"):
            entry.update(played="no: reveal: " + str(res.get("error")), executed=None, integration="failed")
            return entry
        premises = ((state().get("arguments") or {}).get(trec["arg"]) or {}).get("premises")
        stmt = premises[-1] if isinstance(premises, list) and premises else own  # as the game keyed it
        revealed = {"statement": stmt, "arg": trec["arg"]}
        if wid == "none":
            played[cid] = {"arg": None, "conclusion": stmt}
            played_inst[inst.get("id") or cid] = played[cid]
            entry["played"] = "reveal"
            entry["executed"] = {"how": "reveal", "statement": stmt, "target_arg": trec["arg"], "revealed": revealed,
                                 "conclusion": stmt}
            entry["integration"] = "revealed"
            entry["conclusion_preserved"] = norm(stmt) == norm(own)
            return entry
        wag = WALTON_TO_WAG.get(wid)
        acts = [("statement", {"type": "support", "target_stmt_id": stmt, "scheme_id": wag, "text": literal,
                               "variable_bindings": binding_values(inst.get("bindings"), wag)})] if wag else []
        acts.append(("other", {"type": "support", "target_stmt_id": stmt, "scheme_id": "AS:other", "text": literal,
                               "variable_bindings": dict(other_premises(inst, literal, (stmt, own)))}))
        errors = []
        for how, act in acts:
            why = f"Kialo {cid}: {entry['role']}, {wid}, for the condition it revealed"
            res = move(side, act, why).get("result") or {}
            fixed = re.findall(r"leave (\w+) out", res.get("error") or "")
            if not res.get("accepted") and fixed:  # the statement fixes them: as the browser, leave them out
                act = dict(act, variable_bindings={k: v for k, v in act["variable_bindings"].items() if k not in fixed})
                res = move(side, act, why).get("result") or {}
            if not res.get("accepted"):
                errors.append(f"{how}: {res.get('error')}")
                continue
            arg = (res.get("arg_ids") or [None])[0]
            s = state()
            concl = s["arguments"][arg]["conclusion"] if arg in s["arguments"] else None
            played[cid] = {"arg": arg, "conclusion": concl}
            keys = move_keys(inst, act, s["arguments"].get(arg))
            if keys:
                played[cid]["keys"] = keys
                if act.get("scheme_id") == "AS:other":
                    formula_of.update((k, f) for f, k in keys.items() if norm(k) != f)
            played_inst[inst.get("id") or cid] = played[cid]
            entry["played"], entry["arg"] = how, arg
            entry["executed"] = {"how": how, "scheme_id": act["scheme_id"], "target_stmt": stmt, "type": "support",
                                 "arg": arg, "conclusion": concl, "revealed": revealed}
            stages = play_stages(cid, a, inst, side)  # its other instances, the chain's stages (section 3.5)
            if stages:
                entry["secondary"] = stages
            preserved = norm(formula_view(concl)) == norm(own) if concl else None
            entry["conclusion_preserved"] = preserved
            entry["integration"] = ("coverage_gap" if not wag else "failed") if how == "other" else \
                "revealed" if preserved else "conclusion_changed" if preserved is False else "failed"
            if entry["integration"] == "conclusion_changed":
                entry["conclusion_change"] = {"annotated": norm(own), "executed": norm(formula_view(concl))}
            if errors:
                entry["fallback_after"] = errors
            return entry
        # Revealed, but its argument for the statement refused: the statement is on the board, presumed.
        played[cid] = {"arg": None, "conclusion": stmt}
        entry["played"] = "reveal"
        entry["executed"] = {"how": "reveal", "statement": stmt, "target_arg": trec["arg"], "revealed": revealed,
                             "conclusion": stmt}
        entry["integration"], entry["fallback_after"] = "failed", errors
        return entry

    # The side that makes each claim's move, composed along its target chain to the thesis, before any is played
    # (D073; compose_sides): it depends on the records, not on what the game takes.
    sides = compose_sides(ann, items["items"], thesis_id, contrary)
    # The thesis's instances by the discussion go first: claims answer them (D096).
    play_discussion(thesis_id, th, "pro")
    for it in parents_first(order, ann):
        cid = it["kialo_claim_id"]
        a = ann.get(cid)
        inst = primary(a)
        scheme = (inst.get("scheme") or {})
        wid = scheme.get("walton_id") or "none"
        rel = (it.get("kialo_parents") or [{}])[0].get("relation")
        pol = polarity_of(a, rel)  # its stance on its target
        side = sides[cid]["side"]  # the side that moves, composed along the target chain (D073)
        entry = intended_of(cid, a, rel)
        entry["side"] = side
        if sides[cid]["flags"]:
            entry["side_flags"] = sides[cid]["flags"]
        tgt0 = ((a.get("target") or {}).get("actual") or {})
        tinst = tgt0.get("instance")
        # Format 2 keeps unresolved targets as development material. They
        # authorize no executable target: do not normalize a marker as a
        # string, fall back to the parent's primary instance, or create a
        # different new argument. Preserve the annotation in the report.
        unresolved, malformed = {}, []
        for field in ("instance", "part", "formula"):
            value = tgt0.get(field)
            if value is None or isinstance(value, str):
                continue
            if (isinstance(value, dict) and set(value) == {"unresolved"}
                    and isinstance(value["unresolved"], str) and value["unresolved"].strip(GO_SPACE)):
                unresolved[field] = value["unresolved"]
            else:
                malformed.append(field)
        if malformed:
            # A value the format does not allow (validate.py refuses it, R16):
            # no move is made from it, and the replay goes on (case U7).
            entry["played"] = "no: malformed target: " + ", ".join(malformed)
            entry["executed"], entry["integration"] = None, "not_played"
            entry["malformed_target"] = malformed
            report.append(entry)
            continue
        if set(unresolved) == {"formula"} and d102_open(a):
            # A condition its target's argument presupposes (D102): revealed there (play_reveal).
            report.append(play_reveal(cid, a, entry, side, tgt0))
            continue
        if unresolved:
            entry["played"] = "no: unresolved target: " + ", ".join(unresolved)
            entry["executed"], entry["integration"] = None, "not_played"
            entry["unresolved_target"] = unresolved
            report.append(entry)
            continue
        tprimary = primary(ann.get(str(tgt0.get("claim")), {})).get("id")
        secondary_target = isinstance(tinst, str) and tprimary and tinst != tprimary
        if secondary_target and tinst not in played_inst:
            # A secondary instance is on the board once its claim's stages are
            # played (play_stages); one that could not be played (its claim not
            # played, or every route of the stage refused) is no target.
            entry["played"] = f"no: its target, the instance {tinst}, is a secondary instance of {tgt0.get('claim')}, which is not played"
            entry["executed"], entry["integration"] = None, "cascade"
            report.append(entry)
            continue
        # The target instance on the board: its argument and its conclusion.
        trec = played_inst.get(tinst) if secondary_target else played.get(str(tgt0.get("claim") or ""))
        # A claim played as a fragment supports the premise it backs: on the
        # board that formula is a premise of the argument it backs, and the
        # conclusion of the fragment's own Other argument. A move at that
        # premise of the fragment is made at the argument it backs (RC14); one
        # at another premise of the fragment, at the fragment's own argument,
        # where its Other move put that premise as free text (RC15, free_keys).
        back = backs.get(str(tgt0.get("claim") or ""))
        if back and str(tgt0.get("part", "")).startswith("premise") and norm(tgt0.get("formula")) == back["formula"]:
            trec = back["trec"]
        if side is None:
            entry["played"] = "no: no side: " + sides[cid]["why"]
            entry["executed"], entry["integration"] = None, "not_played"
            report.append(entry)
            continue
        if wid == "none":
            # A bare denial coded as the answer to a question the game asks alone at the premise it denies: that
            # challenge, as D147 has a bare assertion that opposes a premise played (audit P5), asking the question the
            # record names (T29). Not asked alone there, the claim is the assertion of its own statement, the question
            # changed (play_assert); refused as a repeated challenge (Q2), it is an argument against the premise it
            # doubts, its statement its reason (section 3.8), else the assertion. Every other bare assertion is the
            # assertion of its own statement at its target (D164's counter-assertion; docs/game-rules.md §10).
            named = (a.get("role") or {}).get("cq")
            tried = None
            if ((a.get("role") or {}).get("kind") == "cq_answer" and pol == "against" and named and trec and trec.get("arg")
                    and str(tgt0.get("part", "")).startswith("premise") and tgt0.get("formula")):
                # The premise as its argument has it (board_id: free text, where it was played with Other).
                arg, f = trec["arg"], board_id(tgt0.get("formula"), trec)
                asked = [o["cq"] for o in call(base, f"/api/games/{gid}/moves?target={arg}") or []
                         if isinstance(o, dict) and o.get("locus") == "premise" and isinstance(o.get("stmt"), str)
                         and norm(o["stmt"]) == norm(f) and o.get("question")]
                if named in asked:
                    res = move(side, {"type": "question", "target_arg_id": arg, "answers_cq_id": named, "target_premise_id": f},
                               f"Kialo {cid}: a bare denial, played as the challenge its record names (D147)").get("result") or {}
                    if res.get("accepted"):
                        entry["played"] = "challenge"
                        entry["executed"] = {"how": "challenge", "cq": named, "target_arg": arg, "premise": f,
                                             "accepted": True, "error": None}
                        keyed = formula_of_ids(f)  # the premise's formula, where the game keyed it as free text
                        if keyed:
                            entry["executed"]["formula_of"] = keyed
                        entry["integration"] = "as_intended"
                        report.append(entry)
                        continue
                    tried = "challenge: " + str(res.get("error"))
                    reason = compact((inst.get("conclusion") or {}).get("formula") or "")
                    if str(res.get("error") or "").startswith("Q2") and reason:
                        # A repeated challenge (the question asked there already, Q2) that gives a reason, its own
                        # statement: another argument for the point the first one made, the negation of the premise it
                        # doubts (Walton and Gordon 2015, p. 525; Prakken 2008, ms. p. 7: an argument is not repeated
                        # against the same argument), with Other, the reason its premise (the playability report,
                        # section 3.8). The record names a question the move does not ask: question_changed. Refused, the
                        # claim is the assertion of its statement, as before.
                        act = {"type": "attack", "target_stmt_id": f, "scheme_id": "AS:other", "variable_bindings": {"P1": reason},
                               "text": " ".join(a.get("literal") or [])[:300] or reason}
                        res2 = move(side, act, f"Kialo {cid}: a repeated challenge with a reason, an argument against "
                                               f"the premise it doubts").get("result") or {}
                        if res2.get("accepted"):
                            arg2 = (res2.get("arg_ids") or [None])[0]
                            got = ((state().get("arguments") or {}).get(arg2) or {})
                            premise_id = (got.get("premises") or [reason])[0]
                            played[cid] = {"arg": arg2, "conclusion": premise_id}  # its statement: the argument's premise
                            played_inst[inst.get("id") or cid] = played[cid]
                            if norm(premise_id) != norm(reason):
                                formula_of.setdefault(premise_id, reason)
                            entry["played"], entry["arg"] = "other", arg2
                            entry["executed"] = {"how": "other", "scheme_id": "AS:other", "type": "attack", "target_stmt": f,
                                                 "arg": arg2, "conclusion": got.get("conclusion"), "statement": premise_id}
                            keyed = formula_of_ids(f, premise_id)
                            if keyed:
                                entry["executed"]["formula_of"] = keyed
                            entry["integration"] = "question_changed"
                            entry["question_change"] = {"annotated": named, "executed": None}
                            entry["repeated_challenge"] = {"cq": named, "refused": str(res.get("error"))}
                            entry["fallback_after"] = [tried]
                            entry["conclusion_preserved"] = norm(formula_view(premise_id)) == norm(reason)
                            report.append(entry)
                            continue
                        tried += "; other: " + str(res2.get("error"))
                else:
                    tried = f"challenge: the game does not ask {named} alone at {f}"
            report.append(play_assert(cid, a, entry, side, pol, tgt0, trec, secondary_target=bool(secondary_target), tried=tried))
            continue
        tgt = ((a.get("target") or {}).get("actual") or {})
        tclaim, tpart = str(tgt.get("claim") or ""), str(tgt.get("part") or "conclusion")
        bound.clear()
        # The statement the move is about: as the replay compares it (stmt, a formula), and its id on the board (sid:
        # where its target's move put it there as free text, the id the game gave it, free_keys; else the formula).
        # Where its target's move played a contrary as the negation, stmt is the formula the target's record concludes,
        # and sid the statement the game has for it (contrary_as_negation, below).
        stmt, sid, changed_target = None, None, False
        if tclaim == thesis_id and not secondary_target and tpart.startswith("conclusion"):
            stmt = claim
        elif trec:
            if tpart.startswith("conclusion"):
                sid = trec["conclusion"]
                stmt = trec.get("formula") or formula_view(sid)
                changed = None if secondary_target else conclusion_changed(tclaim)
                if changed:
                    # T22: the move is about the target's annotated conclusion, not the formula its
                    # argument concludes; where the game refuses it (S7), a cascade (below).
                    stmt, sid, changed_target = changed["conclusion_change"]["annotated"], None, True
            elif tpart.startswith("premise") or tpart.startswith("exception"):
                f = tgt.get("formula") or (tpart.split(":", 1)[1].strip() if ":" in tpart else "")
                stmt = compact(f) or None
                sid = board_id(stmt, trec) if stmt else None
        sid = sid or stmt
        literal = " ".join(a.get("literal") or [it["text"]])[:300]
        wag = WALTON_TO_WAG.get(wid)
        bindings = binding_values(inst.get("bindings"), wag)
        cq = (a.get("role") or {}).get("cq")
        conc = norm((inst.get("conclusion") or {}).get("formula"))
        conc_en = (inst.get("conclusion") or {}).get("en") or literal
        # A reply against a statement whose record concludes a contrary of it (D138, D140 (d): against accurate(x), the
        # record concludes inaccurate(x)), as validate.py's R20 and R22 read the contraries, is played as the game's
        # attack on that statement: the game has no contraries, and its attack concludes the statement's negation.
        contrary_reply = bool(stmt and conc and pol == "against" and tpart.startswith(("conclusion", "premise"))
                              and (a.get("role") or {}).get("kind") not in ("action_amendment", "alternative_means", "premise_backing")
                              and conc in contraries_of(norm(stmt), contrary))
        # An instance whose conclusion is neither the target nor its opposite
        # (an amended action, an alternative) is an argument of its own.
        # The statement is compared as norm reads it: the board writes a negation inside it not(...) (change 6 (b),
        # B2), the record ¬; its negation is negated, then normalized (norm).
        if stmt and conc and not contrary_reply and conc not in (norm(stmt), norm("¬" + stmt)) and (a.get("role") or {}).get("kind") in (
                "action_amendment", "alternative_means", "independent_pro", "independent_con", "none", "clarification"):
            stmt = None
        # The record's formulas as the board has them, where it has them otherwise (contrary_as_negation): the statement
        # the move is about and its negation, where its target's move played a contrary as the negation; and a contrary
        # of that statement this record concludes, as the statement's negation. The replay compares the move's
        # conclusion through it; a move that lands there leaves its own conclusion on the board under that other name.
        read_as = {}
        if stmt and (trec or {}).get("formula") and norm(formula_view(sid)) != norm(stmt):
            on_board = norm(formula_view(sid))
            read_as = {norm(stmt): on_board, negation(norm(stmt)): negation(on_board)}
        if stmt and contrary_reply:
            read_as[conc] = read_as.get(negation(norm(stmt)), negation(norm(formula_view(sid))))
        actions = []
        # Polarity is the stance on the target's conclusion. At an exception
        # it flips: a move against the argument argues that the exception
        # holds, and a move for it argues that it does not.
        at_exception = tpart.startswith("exception")
        kind = ("attack" if pol == "for" else "support") if at_exception else ("support" if pol == "for" else "attack")
        # A fragment that states a premise of its target's argument carries the
        # target's scheme, not one of its own: it supports the premise.
        fragment = scheme.get("fit") == "fragment" and stmt and tpart.startswith("premise")
        if fragment:
            wag = None
            # The premise it backs is on the board in the argument it backs, whether or not the
            # fragment's own move is accepted (RC20): a move at it is made there (RC14).
            backs[cid] = {"formula": norm(stmt), "trec": trec}
        # A move with Other binds the record's premises (other_premises), but not the statement it is about.
        own = other_premises(inst, literal, (stmt, tgt.get("formula") if isinstance(tgt.get("formula"), str) else None, conc))
        if (a.get("role") or {}).get("kind") == "cq_answer" and wag and cq and str(cq).startswith("CQ:") and trec:
            act = {"type": "attack" if pol == "against" else "support", "target_arg_id": trec["arg"],
                   "answers_cq_id": cq, "scheme_id": wag, "variable_bindings": bindings, "text": literal}
            if tpart.startswith("premise"):
                f = tgt.get("formula") or (tpart.split(":", 1)[1] if ":" in tpart else "")
                if f:
                    act["target_premise_id"] = board_id(f, trec)
                    # A positive answer concludes the premise, a negative one its negation.
                    act["variable_bindings"] = bind_thesis_independent(
                        wag, bindings, act["target_premise_id"] if act["type"] == "support" else negation(act["target_premise_id"]), "cq")
            elif tpart.startswith("exception") and sid:
                # An answer against the argument concludes its exception, one for it the exception's negation.
                act["variable_bindings"] = bind_thesis_independent(wag, bindings, sid if act["type"] == "attack" else negation(sid), "cq")
            actions.append(("cq", act))
        elif (a.get("role") or {}).get("kind") == "cq_answer" and wid == "other" and cq and str(cq).startswith("CQ:") and trec:
            # An answer coded with Other is played through its question too,
            # with Other: the game refuses it where the question refuses Other.
            act = {"type": "attack" if pol == "against" else "support", "target_arg_id": trec["arg"],
                   "answers_cq_id": cq, "scheme_id": "AS:other", "variable_bindings": dict(own), "text": literal}
            if tpart.startswith("premise"):
                f = tgt.get("formula") or (tpart.split(":", 1)[1] if ":" in tpart else "")
                if f:
                    act["target_premise_id"] = board_id(f, trec)
            actions.append(("cq-other", act))
        if tpart == "inference":
            # An inference is an argument, not an independent statement.
            # Format 2 deliberately leaves its formula null (OC18): the
            # engine constructs undercut(target_arg) for this exact instance.
            if not trec or not trec.get("arg"):
                entry["played"] = f"no: its inference target {tinst or tclaim} is not on the board"
                entry["executed"], entry["integration"] = None, "cascade"
                report.append(entry)
                continue
            role = (a.get("role") or {}).get("kind")
            if role == "cq_answer":
                # An argument-locus CQ is still an inference target. Keep the
                # CQ route assembled above, including answers to sign's
                # CQ:other_event; its backing/Other policy belongs to the game.
                # If unavailable or refused, do not silently replace the CQ
                # answer by an unrelated new statement or generic undercut.
                game_cq = bool(cq) and str(cq).startswith("CQ:")
                if not actions and not wag and game_cq:
                    # The game lacks the claim's scheme: answer the same question
                    # with Other, as a rejected move is retried with Other.
                    actions.append(("cq-other", {"type": "attack" if pol == "against" else "support",
                                                 "target_arg_id": trec["arg"], "answers_cq_id": cq,
                                                 "scheme_id": "AS:other", "variable_bindings": dict(own),
                                                 "text": literal}))
                if not actions:
                    # No question of the game to answer: the game lacks it, so the
                    # annotation is not at fault (a coverage gap); with the scheme
                    # and the question there, a failed route.
                    entry["played"] = "no: its inference CQ answer has no playable question route"
                    entry["executed"] = None
                    entry["integration"] = "coverage_gap" if not (wag and game_cq) else "failed"
                    report.append(entry)
                    continue
            elif pol == "against" and role == "undercutter":
                actions = []
                if wag:
                    actions.append(("inference", {"type": "attack", "attack_type": "undercutter",
                        "target_arg_id": trec["arg"], "scheme_id": wag,
                        "variable_bindings": bindings, "text": literal}))
                actions.append(("inference-other", {"type": "attack", "attack_type": "undercutter",
                    "target_arg_id": trec["arg"], "scheme_id": "AS:other",
                    "variable_bindings": dict(own), "text": literal}))
            else:
                entry["played"] = "no: an inference target requires a CQ answer or an undercutter against that argument"
                entry["executed"], entry["integration"] = None, "failed"
                report.append(entry)
                continue
        # A sign concludes that something holds, not that an action should be taken (Pyon and Ri 2022, p. 801): at a
        # practical target it is played as a subargument for a premise of fact of its target's argument, the premise its
        # own conclusion is, a chain (as a claim's stages are played, play_stages); with no such premise, as an
        # argument of its own (the playability report, section 3.7).
        subargument = None
        if tpart != "inference" and stmt and wag and wid == "sign" and \
                norm(formula_view(sid)).lstrip("¬").startswith("should_be_performed("):
            tinst_rec = next((i for i in (ann.get(tclaim) or {}).get("instances") or []
                              if i.get("id") == (tinst if isinstance(tinst, str) else primary(ann.get(tclaim) or {}).get("id"))), {})
            facts = {norm(q.get("formula")) for q in tinst_rec.get("premises") or []
                     if q.get("role") in ("premise", "assumption") and isinstance(q.get("formula"), str)}
            subargument = {"premise": board_id(conc, trec) if trec and conc in facts else None}
            if subargument["premise"]:
                actions.append(("statement", {"type": "support", "target_stmt_id": subargument["premise"], "scheme_id": wag,
                                              "variable_bindings": bindings, "text": literal}))
            else:
                actions.append(("new", {"type": "support", "scheme_id": wag, "variable_bindings": bindings, "text": literal}))
        elif tpart != "inference" and stmt and wag:
            actions.append(("statement", {"type": kind, "target_stmt_id": sid, "scheme_id": wag,
                                          "variable_bindings": bind_thesis_independent(wag, bindings, sid if kind == "support" else negation(sid),
                                                                                       "statement"),
                                          "text": literal}))
        if tpart != "inference" and stmt:
            actions.append(("other", {"type": kind, "target_stmt_id": sid, "scheme_id": "AS:other",
                                      "variable_bindings": dict(own), "text": literal}))
        # D109, as choice (C6) reads it (proposal D019-D020-D024-D026, change 6): a claim coded with a scheme the
        # game lacks (one the extended game leaves out), played as a new Other argument, concludes the instance's own
        # formula where that formula is a statement on the board when the claim is played (the game takes a text that
        # is a statement's id as that statement, carneades/free.go), and its conclusion is then compared; else it
        # concludes the claim's English, as before, uncompared (T20). The statement is looked up as norm reads it: a
        # negation inside it the board keys not(...) (change 6 (b), B2), the record ¬; the move names the board's key.
        new_other_formula = None
        if tpart != "inference" and not stmt:
            if wag:
                actions.append(("new", {"type": "support", "scheme_id": wag, "variable_bindings": bindings, "text": literal}))
            c_text = conc_en
            if not wag and not fragment and wid not in ("other", "none") and conc:
                f = compact(conc)
                board = state().get("statements") or {}
                key = f if f in board else next((k for k in board if isinstance(k, str) and norm(k) == norm(f)), None)
                if key is not None:
                    c_text = new_other_formula = key
            actions.append(("other-new", {"type": "support", "scheme_id": "AS:other", "text": literal,
                                          "variable_bindings": dict(own, C=c_text)}))
        comparison = COMPARISON.get(inst.get("comparison"))
        for how, act in actions:
            if comparison and wag and act.get("scheme_id") == wag:
                act["comparison"] = comparison
        errors = []
        duplicate_of = None
        for how, act in actions:
            r = move(side, act, f"Kialo {cid}: {entry['role']}, {wid}")
            res = r.get("result") or {}
            fixed = re.findall(r"leave (\w+) out", res.get("error") or "")
            if not res.get("accepted") and fixed:  # the statement fixes them: as the browser, leave them out
                act = dict(act, variable_bindings={k: v for k, v in act["variable_bindings"].items() if k not in fixed})
                r = move(side, act, f"Kialo {cid}: {entry['role']}, {wid}")
                res = r.get("result") or {}
            if not res.get("accepted") and str(res.get("error") or "").startswith("P6:") and \
                    act.get("attack_type") == "undercutter" and not act.get("answers_cq_id") and not cq:
                # An undercutter of an argument whose question refuses Other (a bridge's: whether the consequence is
                # worth finding out first), made by a claim that names no question: it attacks something else, and says
                # so (P6's ground "other"), as D099 (4) keeps such an undercutter; the question's own answer is argued
                # with the schemes that back it (the playability report, section 3.8).
                errors.append(f"{how}: {res.get('error')}")
                act = dict(act, ground="other")
                r = move(side, act, f"Kialo {cid}: {entry['role']}, {wid}, an undercutter on another ground")
                res = r.get("result") or {}
            g1 = re.match(r"G1: this argument is already in the graph as (\S+)", res.get("error") or "")
            if not res.get("accepted") and g1:
                # The same argument (scheme, conclusion, premises) is on the board already, another claim's: this claim
                # is that argument, a duplicate, and its replies are played there; it is not made again with Other.
                errors.append(f"{how}: {res.get('error')}")
                duplicate_of = g1.group(1)
                s = state()
                played[cid] = {"arg": duplicate_of, "conclusion": ((s.get("arguments") or {}).get(duplicate_of) or {}).get("conclusion")}
                keys = dup_keys(inst, duplicate_of)
                if keys:
                    played[cid]["keys"] = keys
                played_inst[inst.get("id") or cid] = played[cid]
                entry["played"], entry["executed"], entry["duplicate_of"] = "no: " + "; ".join(errors), None, duplicate_of
                break
            if res.get("accepted"):
                arg = (res.get("arg_ids") or [None])[0]
                s = state()
                concl = s["arguments"][arg]["conclusion"] if arg in s["arguments"] else None
                played[cid] = {"arg": arg, "conclusion": concl}
                # The premises a move with Other bound, as the game keyed them, for the moves at them (S7).
                keys = move_keys(inst, act, s["arguments"].get(arg))
                if keys:
                    played[cid]["keys"] = arg_keys[arg] = keys
                    if act.get("scheme_id") == "AS:other":
                        formula_of.update((k, f) for f, k in keys.items() if norm(k) != f)
                played_inst[inst.get("id") or cid] = played[cid]
                entry["played"] = how
                entry["arg"] = arg
                entry["executed"] = {"how": how, "scheme_id": act.get("scheme_id"), "cq": act.get("answers_cq_id"),
                                     "target_arg": act.get("target_arg_id"), "target_stmt": act.get("target_stmt_id"),
                                     "type": act.get("type"), "arg": arg, "conclusion": concl}
                if act.get("target_premise_id"):
                    # The premise the move named, as the board has it, as a challenge's row gives it (the third
                    # party's review of the test design, F08: before, a row at a premise named its argument only).
                    entry["executed"]["premise"] = act["target_premise_id"]
                if act.get("attack_type"):
                    entry["executed"]["attack_type"] = act["attack_type"]
                if act.get("ground"):
                    entry["executed"]["ground"] = act["ground"]
                # The free-text statements the move named or made, by the formula each is for (free_keys).
                keyed = formula_of_ids(act.get("target_stmt_id"), act.get("target_premise_id"), concl, *keys.values())
                if keyed:
                    entry["executed"]["formula_of"] = keyed
                break
            errors.append(f"{how}: {res.get('error')}")
        else:
            entry["played"] = "no: " + ("; ".join(errors) if errors else f"its target ({tclaim}, {tpart}) is not on the board")
            entry["executed"] = None
        if errors and entry.get("played") in ("statement", "other", "new", "cq", "other-new", "cq-other", "inference", "inference-other"):
            entry["fallback_after"] = errors
        how = entry.get("played")
        if cid in played and (duplicate_of or how in ("cq", "statement", "new", "inference", "other", "other-new", "cq-other",
                                                       "inference-other")):
            # Every other instance of the claim, after its primary (the playability report, section 3.5): a chain's
            # stages, so that a reply to one has a target.
            stages = play_stages(cid, a, inst, side)
            if stages:
                entry["secondary"] = stages
        if cid in played:
            play_discussion(cid, a, side)
        if duplicate_of:
            entry["integration"] = "duplicate"
        elif fragment and how == "other":
            # A fragment at the premise it backs: the record's own move, a partial instance of its target's scheme
            # (the playability report, section 3.4), as intended; the row says it is a fragment.
            entry["integration"], entry["fragment"] = "as_intended", True
        elif how in ("cq", "statement", "new", "inference"):
            # Played with its scheme; as intended if in the intended role:
            # a CQ answer as a CQ answer, anything else as a move about a
            # statement or a new argument.
            intended_cq = entry["intended"]["role"] == "cq_answer" and str(cq or "").startswith("CQ:")
            entry["integration"] = "as_intended" if intended_cq == (how == "cq") else "failed"
            # A new argument made because the claim's target (not the thesis) is not on the board is a cascade
            # (R3.1; the verifier V4 of the reviews of revision 3, V4-1: 13292.224, whose target's record a release
            # held back, backed nothing and was counted as intended). Two exceptions, as intended as before: the
            # statement it was about is the game's claim or its negation, which is on the board anyway, and it
            # concludes the one or the other (Walton and Gordon 2015, p. 520: the same statement can be the
            # conclusion of more than one argument); or it is an amendment or another course, an argument of its own.
            if how == "new" and tclaim and tclaim != thesis_id and not trec:
                # The claim's negation is negated, then normalized: that of ¬p is p, as the board keys it, not ¬¬p
                # (the code review of 24 December 2026, CODE-3).
                game = (norm(claim), norm("¬" + claim))
                lands = norm(tgt.get("formula")) in game and norm(entry["executed"].get("conclusion")) in game
                if not lands and (a.get("role") or {}).get("kind") not in ("action_amendment", "alternative_means"):
                    entry["integration"] = "cascade"
                    entry["played_without_target"] = tclaim
        elif how == "inference-other":
            entry["integration"] = "as_intended" if wid == "other" else "coverage_gap" if not wag else "failed"
        elif how == "cq-other":
            # Coded with Other, answering its question: its scheme and role. An
            # answer the game could not take with the claim's own scheme, played
            # with Other through the same question, is a coverage gap.
            entry["integration"] = "as_intended" if wid == "other" else "coverage_gap" if not wag else "failed"
        elif how == "other" and wid == "other":
            # Other was the annotation's own scheme, not a substitute for a
            # missing named scheme. A direct statement route still fails to
            # preserve an explicitly named game-CQ answer if that route failed.
            # Its conclusion is compared below, as every route's is.
            intended_cq = entry["intended"]["role"] == "cq_answer" and str(cq or "").startswith("CQ:")
            entry["integration"] = "failed" if intended_cq else "as_intended"
        elif how in ("other", "other-new"):
            entry["integration"] = "coverage_gap" if not wag else "failed"
        else:
            entry["integration"] = "failed" if wag else "not_played"
        # The annotation's own conclusion, kept or changed (F3 of the external
        # review of exchange 3; cases T6, T7, T8, T10-T17). A move the game took
        # in the intended scheme and role can still conclude another formula:
        # the engine binds an answer variable to the statement answered
        # (carneades/answers.go), and a statement can fix a conclusion
        # variable (the retry above leaves it out). An undercutter of an
        # inference (OC18) concludes undercut(its argument) by design, and a
        # challenge makes no argument: neither is compared. A free-text statement
        # an Other move made of a record's formula is compared as that formula
        # (formula_view): a move at a premise of a claim played with Other
        # concludes it, or its negation.
        if how == "other-new" and not new_other_formula:
            # A new Other argument concludes the statement the game makes from
            # the claim's English (its C), not a formula: not compared (T20).
            entry["conclusion_preserved"] = None
        elif how in ("cq", "statement", "new", "other", "cq-other", "other-new") and tpart != "inference":
            # (A new Other argument of a claim whose scheme the game lacks, at its formula on the board: D109.)
            expected = norm(entry["intended"].get("conclusion"))
            if bound.get(how) and (entry.get("executed") or {}).get("scheme_id") in THESIS_INDEPENDENT:
                # The answer variable bound to the target's whole formula: the move is compared with that formula, and
                # the row gives the record's own binding beside it.
                entry["conclusion_bound"] = bound[how]
                expected = norm(bound[how]["bound"])
            actual = norm(formula_view((entry.get("executed") or {}).get("conclusion")))
            # The annotated conclusion as the board has it (read_as, above): a contrary of the statement the move is
            # about, which the game's attack concludes as that statement's negation, or a formula that stands for such
            # a statement. It is kept, and the row says so (contrary_as_negation); the claim's statement is then on the
            # board under that other name, for the moves at it (board_id) and their comparison.
            seen = read_as.get(expected, expected) if expected else expected
            entry["conclusion_preserved"] = (seen == actual) if expected and actual else None
            if expected and actual and seen == actual != expected:
                entry["contrary_as_negation"] = {"annotated": expected, "as": actual}
                played[cid]["formula"] = expected
            if entry.get("fragment") and not expected:
                pass  # a fragment states no conclusion of its own: its move concludes the premise it backs
            elif entry["integration"] == "as_intended" and not (expected and actual):
                entry["integration"] = "failed"  # nothing to compare (T7, T8, T12)
            elif entry["integration"] == "as_intended" and seen != actual:
                entry["integration"] = "conclusion_changed"
                entry["conclusion_change"] = {"annotated": expected, "executed": actual}
            elif entry["integration"] == "coverage_gap" and expected and actual and seen != actual:
                # A coverage gap that concludes another formula than its instance names both (D109, choice (C6)), as a
                # conclusion_changed row does; it counts as no success.
                entry["conclusion_change"] = {"annotated": expected, "executed": actual}
        if subargument is not None and how in ("statement", "new"):
            # A sign at a practical target, played as a subargument: as intended (its own argument, compared as any) where
            # it was played for the premise of fact its conclusion is; an argument of its own, with no such premise, does
            # not bear on its target, so the record's move is not what was played (failed).
            entry["subargument"] = dict(subargument, how=how)
            if how == "new" and entry["integration"] in ("as_intended", "conclusion_changed"):
                entry["integration"] = "failed"
        if entry["integration"] in ("failed", "not_played") and \
                (played_with_other(tclaim) or changed_target or secondary_target and (played_inst.get(tinst) or {}).get("other")) and \
                any("S8" in x or "S7" in x for x in errors):
            entry["integration"] = "cascade"
        report.append(entry)

    # An instance by the discussion at a claim that was not played is not on the board either.
    done = {d["instance"] for d in discussion}
    for cid, a in ann.items():
        for ins in a.get("instances") or []:
            if ins.get("by") == "the discussion" and ins.get("id") not in done:
                discussion.append({"claim": cid, "instance": ins.get("id"),
                                   "scheme": (ins.get("scheme") or {}).get("walton_id"), "played": False,
                                   "error": f"its claim {cid} is not on the board"})
    s = state()
    # The exported history retains the bindings actually used, after AnswerVariable
    # and fixed conclusion variables have been applied. Keep the annotation beside
    # them. This receipt does not change moves, old integration labels or scoring.
    exp = call(base, f"/api/games/{gid}/export")
    actual_actions = {arg: m.get("Action") for m in exp.get("history") or []
                      for arg in m.get("ArgIDs") or []}
    source_items = {it["kialo_claim_id"]: it for it in items["items"]}
    # A premise a later claim revealed in an argument (play_reveal) is the replay's reading, not the annotation's: each
    # receipt is of the argument as its own move made it.
    revealed_in = {}
    for entry in report:
        rv = (entry.get("executed") or {}).get("revealed")
        if isinstance(rv, dict) and rv.get("arg"):
            revealed_in.setdefault(rv["arg"], set()).add(rv.get("statement"))
    for entry in report:
        arg = s.get("arguments", {}).get(entry.get("arg"))
        if arg is not None and isinstance(arg.get("premises"), list) and entry.get("arg") in revealed_in:
            arg = dict(arg, premises=[x for x in arg["premises"] if x not in revealed_in[entry["arg"]]])
        if arg is not None:
            annotation = ann[entry["claim"]]
            entry["annotation_preservation"] = annotation_preservation(
                primary(annotation), source_items[entry["claim"]], annotation,
                arg, actual_actions.get(entry["arg"]))
    with_statuses(report, statuses)
    # The claim's label, under the key the game gives the thesis's formula: a negation inside it, which the record may
    # write ¬, the game keys not(...), as its engine writes it (change 6 (b), B2), and norm compares the two alike. Any
    # other difference from the formula (an alias the game reads as its action) is looked up as written, as before.
    board_claim = s.get("claim")
    claim_key = board_claim if isinstance(board_claim, str) and norm(board_claim) == norm(claim) else claim
    summary = summarize(report, discussion, missing, not_in_items, pins, gid, title, claim,
                        s["statements"].get(claim_key, {}).get("label"), exp.get("data_sha256"), kind=thesis_kind)
    finish(args, summary, exp, missing, not_in_items, order)


if __name__ == "__main__":
    sys.exit(main())
