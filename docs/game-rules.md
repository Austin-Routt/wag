# WAG rules and game modes (as implemented at change 6 (a), 24 December 2026)

This is the rulebook of the code on this branch: change 6 (a)'s integration
(`wt/change6a`, 24 December 2026), whose game includes the two-case analogy
(D001), sign's exception (D002), D103's mark, the rule family and change 6
(b)'s one identity for a proposition (D185). The design reasons and the review
of the sources are in `review-2026-10-13-part2.md`; the departures from the
sources are listed in §12.

## 1. The board

The board is a Carneades-4 argument graph. Every statement is labelled **In**,
**Out** or **Undecided** by Carneades' grounded labelling after every move.

- A statement with an argument for it that is in force, and with no issue, is
  In.
- An **issue** is a statement and its opposing position (`p`, `¬p`). Its
  proof standard decides between them by the weight of the best argument on
  each side.
  - PE: the stronger side wins.
  - CCE: the stronger side must also lead by more than 0.5.
  - BRD: as CCE, and the weaker side must also be below 0.3.
  - A tie, or a standard that is not met, leaves both positions Out.
  - With the presets' weights (0.30 to 0.75), CCE and BRD decide alike: each
    holds exactly when no argument on the other side is in force and the
    best argument for the position weighs more than 0.5 (a lead of more than
    0.5 cannot be had over an argument of 0.30 or more). They differ only with
    a moderator's weights outside that range. The thresholds, 0.5 and 0.3, are
    constants of the engine's code (`alpha` and `beta` in `Standard.greater`,
    `carneades-4/src/engine/caes/caes.go`). Gordon, Prakken and Walton 2007
    define neither standard (they define SE, BA and DV, ms. pp. 16-17), and
    Walton and Gordon 2015 describe CCE and BRD in words, with no values (p.
    523). Their source in the literature, Gordon and Walton 2009, which Walton
    and Gordon 2015 cite, is not in the project's library, so whether the
    code's thresholds are that paper's is not checked. Whether to scale them to
    the presets is an open design question (an independent review of 13
    December 2026), not settled here.
- An argument is **in force** when its premises are In and its undercutter is
  not In. An undercutter that is In defeats its argument whatever the weights:
  Carneades does not weigh undercutters.

**The engine and its literature.** The engine is version 4 of Carneades, the
copy in `carneades-4/` (`CARNEADES_FORK.md`): issues with positions, weighing
functions, and statements labelled In, Out or Undecided. Version 4 is based on
Gordon and Walton's formal model of 2016, CAS2 (Macagno, Walton and Reed
2017, PDF p. 45; its issues and labels, PDF p. 46). That paper is not in the
project's library, so this rulebook cites none of its pages. The earlier
models, Gordon and Walton 2006 and Gordon, Prakken and Walton 2007, which the
library holds, are recursive and defined on acyclic graphs (Walton and Gordon
2015, p. 513); they are cited below for what they support: the types of
premise and who must produce an argument, accepting a statement, and the
revealing of a premise. Their pages here are the manuscript pages of the
copies held, written "ms. p." as for Prakken 2008: the authors' 13-page copy
of the 2006 paper (published in COMMA 2006, pp. 195-207) and the 34-page
preprint of the 2007 paper (published in *Artificial Intelligence* 171, pp.
875-896), whose page numbers differ from the published ones.

**Every premise of a scheme is an assumption.** Gordon, Prakken and Walton
2007 type premises three ways (ms. pp. 7 and 19): an ordinary premise holds
only if the arguments put forward make it acceptable, an assumption holds
until it is questioned, and an exception holds only if it is proved. WAG does
not use their ordinary premise. Every premise of a scheme is presumed by the
move that makes the argument, and holds until it is questioned or argued
against (§2): it is an assumption in their terms. That is the reading of
Walton and Gordon 2015, in which the ordinary premises that fit a scheme are
represented as assumptions, not as exceptions (p. 522; also Walton 2016, p.
153). WAG calls such a premise presumed, and gives it a presumption's weight
(0.01, §2). Gordon, Prakken and Walton avoid the word presumption for it,
since merely questioning a legal presumption does not shift the burden of
proof (2007, ms. p. 3, n. 1); in WAG, questioning a premise does.

Arguments are instances of the schemes in `data/schemes/core.yml`. The NASCQ
(`data/nascq/*.json`, after Pyon & Ri 2022) decides three things:

- which critical questions (CQs) can be asked of an argument made with a scheme
  (ask edges);
- which schemes can back an answer to a CQ (backup edges; thesis-independent
  schemes, expert opinion and position to know, back every CQ);
- which part of the argument each CQ is about: its **locus**, given on the ask
  edge.

| Locus | Example | Negative answer (an **attack**) | Positive answer (a **defence**) |
|---|---|---|---|
| premise P | possibility: `possible_bring_about(P,A)` | argues ¬P: undermines | argues P: backs the premise |
| exception E | other means: `realize_more_effectively(P,G,A)` | argues E: undercuts, through the scheme's exception argument | argues ¬E: E becomes an issue, decided by weight; a tie leaves E Out, so the argument stands |
| conclusion C | side effects (a further bad consequence, D095 (1)) | argues ¬C: rebuts | argues C: supports |
| argument | the inference as a whole (an extended scheme's question that targets no formula; sign's other event until change 6 (a), which asks it at sign's exception, below) | argues `undercut(a)`: undercuts | argues ¬`undercut(a)`: the undercutter becomes an issue |

**One proposition, one statement** (change 6 (b), B2). A statement is named
by the key the engine gives its formula. A negation is written `¬X` or, as
a term, `not(X)`, and the two are one negation; double negations cancel in
either spelling and mixed (`¬¬p`, `not(not(p))` and `¬not(p)` are `p`). A
statement's leading negation is its sign: `¬p` is the opposing position of
`p`, and a formula that is wholly `not(p)` is `¬p`. A negation inside a
statement is keyed `not(X)`, as the engine writes a statement that is the
value of a variable: `asserts(w,¬p)` and `asserts(w,not(p))` are the one
statement `asserts(w,not(p))`. A move may name a statement in either
spelling (`target_stmt_id`, `target_premise_id`, a value for a statement
variable, Other's free text, the statement of an evidence offer), and so may
a moderator's decision, a model's prediction of a label and a request for a
statement's moves: the board reads each so. Until 24 December
2026 the two spellings were two statements, so that two identical moves could
end with opposite labels. A value typed for a statement variable still writes
a negation `¬` (D181), unless it names a statement of the board.

**Any statement can be argued for or against.** A premise, a conclusion,
an exception someone raised, and the claim are all statements. A move about
a statement (`target_stmt_id`) argues for it, or for its opposite, as one
argues for or against the claim. Walton, Reed and Macagno name three ways,
and only three, to attack a defeasible argument: "by an attack on a premise,
by a counterargument with an opposite conclusion, or by an argument attacking
the inference rule" (2008, p. 32).

**The scheme must fit the statement (S9).** The scheme of such a move, of
a direct attack or defence of an argument's part, and of an answer to a
critical question, must be able to conclude the statement, or its opposite:

- Other, and the schemes whose conclusion is a statement variable (expert
  opinion, position to know, sign, analogy), conclude any statement. The
  variable is bound to it. Sign concludes a predicate of its variable,
  `true_in_situation(B)`: about a statement of that form, such as
  `true_in_situation(large_fortress)`, B is bound by unification, as below
  (B = large fortress), so the argument has the premises it has without a
  target, and the player may not give another B (since 2026-12-08; B was
  the whole statement before). About a statement of any other form, B is
  that statement.
- Any other scheme fits a statement its conclusion unifies with, and the
  statement fixes the variables of its conclusion:
  - practical reasoning or positive consequences can argue for
    `should_be_performed(carbon_tax)` with A = carbon tax, and the player
    may not give another A;
  - negative consequences, which concludes `¬should_be_performed(A)`, can
    argue against it;
  - neither can conclude `possible(carbon_tax)`.

  The same holds for an answer to a critical question whose backing scheme
  concludes the answer's form: its premises must be about the same action.

**Challenge** (`GameConfig.AnyPremise`, on in every mode). A scheme's own
critical questions often point at its exceptions and its conclusion;
practical reasoning's five touch only one premise (possibility). With this
option, any premise that none of the scheme's own questions is about can be
challenged ("Why should we accept that “P”?", `CQ:premise_acceptable`).

- A challenge is a question: it shifts the burden of proof (below), and any
  argument for the premise answers it.
- To argue against the premise instead, argue against the statement.

**Arguments that answer a question.** The answering argument concludes the
answer, so its scheme must be able to conclude it (S9).
- A scheme with an answer variable has the answer in its premises: the
  expert asserts the answer itself.
- A scheme without one backs only the answers its conclusion can be. Positive
  consequences can answer "would doing A also have good consequences, to
  weigh against G?" (asked of a negative-consequences argument) against it,
  with "A should be done", about the same A. It cannot answer it in its
  favour.
- A free-text **bridge** on a backup edge (`"bridge": "why"`) no longer lets
  a scheme back answers of another form (D075, since 2026-11-22): a note
  cannot supply the inference from the scheme's conclusion to the answer.
  Lint refuses a bridge, and an answer of another form needs a typed answer
  scheme whose premises establish it. The shipped data has never declared a
  bridge; the audit of 2026-10-13 (§4) showed why: until then an edge stood
  for the link silently. Value arguments backing "are there other goals that
  should come first?" and "is V really a positive value?" concluded answers
  their premises do not support; those edges are gone.
- A saved game in which a bridge let a move through (possible only on custom
  data) cannot be replayed: loading it stops at that move and says so. Other
  data (`--data`) does not help; a build from before 2026-11-22 replays it.
- `wag-cli --lint` reports a backup edge whose scheme can conclude none of its
  question's answers. `wag-cli --edges` plays every answer the NASCQ offers to
  every question and prints what each concludes:
  `docs/scheme-registry/nascq-edges.md`.

**The literal answer.** Each question says which literal answer counts
against the argument (`answer_en` in `critical_questions.json`). "Would doing A
have bad side effects?" is answered "yes" by an attack. "Is A possible?" is
answered "no" by one. The browser's buttons and the prompt say which.

The answering argument is a full instance of the backup scheme: it has its own
premises and exceptions, and its own critical questions. Each answer
therefore protects the part above it until someone knocks it out, at any
depth. `TestDefenceInDepth` plays such a chain four levels deep.

A scheme whose conclusion is a proposition variable declares that variable
as `answer_variable`:

- S of expert opinion and of position to know;
- P2 of analogy;
- B of sign.

Analogy is not thesis-independent since 2026-10-15: its formula had one
proposition for the source case and the target (`in_case(A,C)` ⇒ `A`), so
as the answer to any question it would say the answer held in another case.
It still argues for or against a statement. Since change 6 (a) (24 December
2026) the game plays `walton.yml`'s two-case form (decision D001): a claim
in each case, `similar_to(C1,C2)`, `in_case(P1,C1)` and
`corresponds(P1,P2)`, unless `difference_against(C1,C2,P2)`, so `P2`; its
questions are CQ:difference at the exception, CQ:truth at
`in_case(P1,C1)`, and CQ:other_case at the conclusion, which a
counter-analogy answers: an analogy from another case for the opposite of
`P2`, a rebuttal that Carneades weighs. The counter-analogy argues from its
own case to the target: the game binds its `C2` to the target's `C2`, as it
binds `P2` to the answer, and refuses a `C2` that names another case (S9),
and so for every analogy made at an analogy's conclusion, a defence at
CQ:other_case or a direct rebuttal or defence (since the D047 review of
change 6 (a), round 3; item F, A10.3b). A move about a statement names no
analogy, and binds nothing. Its reach as an answer is decision
D057: explicit backup edges, to every question the game asks at a premise
(it asks none at an assumption locus: CQ:correlation, at sign's assumption
strong_correlation(A,B), is asked at the premise locus, and analogy backs it)
or an exception but the bridges' CQ:worth_finding_out_first, which refuses
Other and bounds analogy out with it (D099 (4)), and to CQ:other_case at the
conclusion. It backs neither rebuttal question at a conclusion
(CQ:side_effect, CQ:opposite_consequences: the conclusion locus is the
counter-analogy's); its edges to a question of another semantic type are
marked across: D057. Before, the game kept its old form, `A` and `C`, with no
backup edge. Declared contraries, such as `right_to_do` and `wrong_to_do`,
are not enforced: both can be accepted at once (decision D053).

The game binds this variable to the answer, so the premises are about the
answer (`asserts(W, not(possible(A)))`) and the player does not fill it in.
The other schemes conclude something more specific, such as
`should_be_performed(A)`, and back only answers of that form (above).

## 2. Moves

On your turn you make one move. A rule-validation refusal costs 5 points,
and you move again. Adapter and graph-cycle refusals cost nothing and also
leave the turn with you. Every such refusal is recorded in the history
(graph-stage refusals carry `AuditOnly`), in a moderated game too, which tries
a move before it holds it for the moderator. The complete
history has an `AuditDigest`; the older `MoveDigest` remains its deliberately
partial compatibility projection and excludes these newly captured entries.

**Refused again and again.** A person tries again as often as they like, in
the browser or at the terminal, and so does a seat whose chatbot replies a
person pastes in. A computer player does not:

- in `wag-server` (and `wag-llm play`, which plays through it), a rule bot
  whose move is refused five times in one turn passes (`maxAgentTries`), and a
  model played through its provider's API gives at most four replies for one
  move, each refusal sent back to it with the reason, and then passes
  (`maxModelAttempts`);
- in `wag-cli`, a seat that is not the terminal's person (a rule bot, or a
  program on `--p1 json`) passes after five refused moves in one turn, and in
  a tournament (`--games`) the game's runner passes for a player after six,
  the first try and five more (`RunnerConfig.MaxRetriesPerTurn`).

Such a pass is a pass like any other: in a debate, a side that passes while
the verdict is against it concedes (§5).

| Move | JSON | What it does |
|---|---|---|
| Argue | `{"type":"support","scheme_id":…,"variable_bindings":{…}}` | A new argument. Its premises are presumed: they hold until attacked or questioned. |
| Attack | `{"type":"attack","answers_cq_id":…,"target_arg_id":…,"scheme_id":…,…}` | A negative answer to a CQ about the target, backed by a scheme (see the table). Without a CQ, it is a direct rebuttal, undercutter or undermining (`attack_type`), with a scheme that fits (S9). |
| Defend | `{"type":"support","answers_cq_id":…,"target_arg_id":…,"scheme_id":…,…}` | A positive answer to a CQ about the target. Without a CQ, it directly backs a premise (`target_premise_id`) or the conclusion. |
| For / against a statement | `{"type":"support" or "attack","target_stmt_id":…,"scheme_id":…,…}` | An argument for the statement, or for its opposite, with a scheme that can conclude it (S9). An argument for a challenged premise answers the challenge. |
| Question | `{"type":"question","answers_cq_id":…,"target_arg_id":…}` | Asks the CQ without arguing, or challenges a premise (`CQ:premise_acceptable`). See below. |
| Assert | `{"type":"assert","statement":…,"target_stmt_id":… or "target_arg_id":…,"polarity":"for" or "against"}` | A bare assertion, with no scheme: the statement holds until questioned, for or against its target. See §10. |
| Why | `{"type":"why","target_stmt_id":…}` | Challenges a statement another player asserted: it then holds only by an argument for it, which its asserter owes. See §10. |
| Concede | `{"type":"concede","target_stmt_id":…}` | Accepts a statement another player asserted: it holds whatever is argued. See §10. |
| Reveal | `{"type":"reveal","target_arg_id":…,"statement":…}` | Adds a premise an argument presupposes, as an assumption of it, which can then be questioned, backed or attacked. See §11. |
| Pass | `{"type":"abstain"}` | Passes the turn. |
| Resign | `{"type":"resign"}` | Concedes the game. With three or more players on points, the others play on. |

**Validity checks.** NASCQ checks S0 to S3, S5 to S9 and Q1 (`nascq.Validate`). There
is no S4 among a move's checks: S4, the comparison of semantic types, could never fail
after S5, so the types are checked on the data instead (`wag-cli --lint`). S2 refuses a
variable left out or bound to a value that names nothing, with no letter or digit (blank,
punctuation alone, invisible characters, a number not written in digits such as "½"), and in a game
with a profile P1 refuses such an action first, as the profile's check refuses an actor, an action
or an alias that names nothing (since step C5.2's item F: an answer whose H or I names nothing would
make its exception out without saying what outweighs or what would settle it). Other's premises and
conclusion are free text, and S2 refuses one that names nothing likewise; its premises after the
first may be left blank. The terminal asks again for such a value, and a terminal seat whose input
has ended resigns.

**Statement variables (D181, 23 December 2026).** A variable that stands for a statement — generic
support's A and B ("if A, then B; A; so B"), the statement an expert asserts, popular opinion's A in
"A is generally accepted as true" — takes the statement its value names. The scheme data declares
them: a variable typed `proposition` (the extended data types it so where it is a whole formula, an
argument of `implies`, or fills a place reviewed as taking a statement, `STATEMENT_PLACES` in
`wag/data/nascq/extended/generate.py`), and a scheme's answer variable; Other has none (its premises
are free text). A value written as a formula is read with the engine's own formula reader, so that it
is keyed as the board keys its statements: `¬ p`, `¬(p)` and `¬p` are the statement ¬p, and
`implies(p,q)` the conditional. Before, every value was made an atom of its letters: `implies(p,q)`
became the atom implies_p_q, a statement no move had made, and `¬p` became p, its opposite. A value
in words is still the atom the game makes of them, as for every other variable. S2 refuses a value
with a formula's signs (a bracket or ¬) that reads as no formula, a formula with a variable, a
negation written `not(...)` (the game writes ¬), and a formula with a predicate that neither the
game's language nor a statement of the board has; nothing is flattened. On a move with a target the
answer variable is bound to the answer, and a value given for it is not read, as before.
Since D182 (the same evening, a developer review's repairs) S2 also refuses a stray closing bracket, a
list element that is no statement, and a value that names an undercutter not on the board; S9 refuses
a value given for a variable the target fixes if it names another statement (¬p where the target fixes
p). A formula's atoms are written as a value in words is (`¬pA` is ¬pa, the opposite of `pA`), and a
statement already on the board is taken as it is. A premise whose opposite is on the board is weighed
against it as one issue under PE, as a conclusion and its opposite are: two equal presumptions tie and
are both Out, and an argument outweighs the presumption of its opposite. A player's argument for an
undercutter already on the board is the player's main argument, with its owner. A game recorded with one of these before 2026-11-27 replays with a build of
2026-11-26 or earlier (with the scheme data it was played with), and the loader says so. The game
then adds three rules:

- G1: a move may not restate an argument already in the graph; repeating
  one of its premises does not make it a new argument;
- Q2: a question that has already been raised about an argument may not be
  asked again;
- the graph must stay acyclic.

**Questions shift the burden of proof.** A question about a premise, or about
the inference, adds a premise-less argument for the negative answer, owned
by the asker. It has the weight of a presumption (0.01).

- On a premise, it ties the premise's presumption, so the premise is Out until
  the proponent backs it.
- On the inference, it puts the argument out of force until the proponent
  answers.

The argument is how the engine represents doubt; it is not a claim of the
asker's, and asking commits the asker to no opposite view (§12). This is how
Carneades treats asking about an assumption (Gordon, Prakken and Walton 2007,
ms. pp. 3 and 19). A question about an exception or a conclusion is refused
(Q1): whoever raises an exception or a counterclaim must prove it, so it is
raised with an argument (an attack).

**The question protocol** (D003, D075). Who must answer an asked question is
a rule of the dialogue, not a change of who proves an exception:

- **Who asks what.** Any player may ask, about any argument on the board, a
  question its scheme asks at a premise or of the inference, and, where any
  premise may be challenged, `CQ:premise_acceptable` of any premise. A
  question about an exception or the conclusion is not asked alone (Q1): an
  exception is the critic's to support (D003), and a counterclaim is argued.
  The same question about the same argument and premise is asked once (Q2).
  A scheme's question at a premise is about the premise it designates (its
  pattern, with the argument's bindings): a move that names another premise
  for it is refused (S8). A question whose bare negative presses another of
  its scheme's questions is not asked alone either (Q1, naming the other;
  since the D047 review of change 6 (a), round 3, RULES 3): in the extended
  game, 56 CQ1 of `exceptional`, whether X is an exception of a kind already
  recognized under R, at `case_exception(R,X)`, presses 56 CQ2, the evidence
  that `exception_backed(R,X)` presumes for a case of no recognized kind. A
  reply that only denies the recognition asks CQ2, alone, and X's
  qualification stands; one that X is no exception at all, with a reason,
  answers CQ1 with an argument. Before, a bare "no" to CQ1 tied
  `case_exception(R,X)`, so that the claimant owed its qualification and CQ2
  stayed unasked.
- **While it is pending.** The question is an argument for the negative
  answer, with no premise, owned by the asker, at the presumption's weight.
  On a premise it ties that premise's presumption, so the premise is out; on
  the inference it puts the argument out of force. Nothing else changes: the
  argument's other premises, its exceptions and the other arguments stand.
- **Who answers, and how.** The proponent of the argument asked about (its
  owner) must answer, and any player's answer closes the question: a defence
  that names the question (its argument, its question and, for a question
  about a premise, that premise: two challenges of one argument's premises
  are two questions), or any argument for the premise asked about, whatever
  the move names: one that names nothing, or an attack on the premise's
  negation, which concludes the premise (D134). An argument for something
  else answers nothing, nor does one for the premise's negation, which
  attacks it. The answer outweighs the question's presumption, so the
  premise or the inference holds again until it is attacked; the answer can
  itself be questioned and attacked.
- **When it is closed.** A question is closed when it is answered. With
  `AnswerWithin` set (the `cq` mode sets 1), an owner who lets that many of
  their own turns pass without answering loses the game; otherwise open
  questions are shown, not enforced.
- **What may answer.** A scheme on the question's backup edges, a
  thesis-independent scheme (they back every question), or Other, unless the
  question refuses Other (D095 (3)): then only its typed answers may, and a
  well-made Other is refused too (S5), whether it answers the question or
  argues the exception as a move about the statement (or against its
  negation). The schemes that back such a question bound every route to its
  exception (D099 (4)): its answer scheme and the source-based schemes argue
  for the exception, as an answer or by a move about it; sign and analogy,
  which conclude any statement, are refused there as Other is (S5), and the
  board does not offer them. Arguing against the exception is not bounded,
  and an undercutter of the question's argument is kept: it concludes neither
  the exception nor anything it presumes. The bound holds by the exception's
  form, before and without a bridge (since 2026-11-28; F1 of the external
  review of exchange 3): a statement that matches the exception pattern of a
  question that refuses Other is bounded whether or not a bridge on the board
  has it as its exception, in any game whose data has the question, with or
  without a profile, and also where no bridge in the game could take it
  (another actor's action). So in an inquiry whose claim is the exception,
  only expert opinion and position to know argue for the claim before any
  bridge. Until then the bound held only at a bridge on the board, so sign
  could make the statement In first and the bridge, made later, stood
  defeated. S5's refusal says when it bounds by the form alone ("no bridge on
  the board has it as its exception yet"). A game that recorded such a move
  replays with a build of commit 6916369 or earlier (with the scheme data it
  was played with), and the loader says so; one played on data without the
  question replays on this build with `--data` on that data, which bounds
  nothing by the form; the loader's message for a game played on other data
  gives both remedies, each with its condition, the condition read per
  exception (the question about the exception refusing Other). The loader's
  other remedies for a game played on other data, its refusal as other data
  and its message for a move that fails there for another reason, say the same
  condition beside `--data`; a record whose export names no data is said to be
  so, not to be other data; and the remedy for a claim in the engine's
  undercutter namespace names 6916369 for a game that also argues such a
  move (since 2026-11-28, the independent check of L and K2, A9.13f-A9.13j). A model player's trace with such a move
  does not replay on this build either: `wag-llm replay TRACE.jsonl` reports where the
  replay differs from the trace, from the refused move on. S5 reads a
  statement as the engine keys it (since 2026-11-28; the independent check of
  F1, F2 and F4): the engine reads a formula with the negation identity
  (`¬ p`, `¬(p)` and `¬p` are one statement, `¬¬p` is `p`), and WAG names
  every statement so, a claim too, so `¬¬worth_finding_out_first(...)` is the
  exception. A variable in a statement (a game with no profile can hold the
  claim's) is a constant of its own, so the bridge about `should_be_performed(X)`
  has its exception `worth_finding_out_first(X,demand_falls)` bounded too.
  An answer scheme (one that concludes
  the formula of the question it answers, D094 (g)) is offered only as an
  answer, on its backup edges, never as a move of its own (S1). Since step
  C5.3's switch, negative consequences backs CQ:side_effect (D099 (1)), as
  positive consequences backs CQ:opposite_consequences: a further bad
  consequence answers the side-effect question of positive consequences and
  practical reasoning, a rebuttal at the conclusion; asked no question, it is
  a direct rebuttal, as before.

This formalizes the game's behaviour since October 2026, but for the two
rules step C5.2 adds (an answer scheme only as an answer, a question that
refuses Other), which no reference game reaches, so no golden game moves.
Step C5.3's rules (P5 below, and the bound on the exception) also change what
the board and the computer players are offered, so 24 of the 33 golden games
on the shipped data were made again, each first changed where its menu lost
two offers (docs/c5-game.md, C5.3). At step C5.3's switch the new backup edge
added one offer to some menus, and 23 of the 33 were made again, each first
changed where its menu gained that offer, every earlier move the same.

**The profile** (D094 (b); D089, D091, D092, D063). A game made since
step C5.2 has a profile, a discussion imported from Kialo included: the
agent who decides, the actors, the actions argued about (each with its one
actor and its aliases), and the situation the alternatives are compared in.
It comes from a case record (`--case`, the new-game form, `"case"` in
`POST /api/games`), or the agent and the situation are given when the game
is created; otherwise it is the default, an agent called `decider`, in the
present situation. The board shows it under *Who decides*. A claim that
recommends an action is written with the action's id (an alias in it reads
as the action). Its rules come before and after NASCQ's (S0 to S3 and S5 to S9):

- **P1.** A variable of type action is bound to a declared action, by its
  id or an alias, names compared as atoms, as the board makes statements
  of them (`tax meat`, `Tax-Meat` and `tax_meat` are one action; actors
  too); an alias is read as its action. A move that first argues about an
  action declares it, with its actor:
  `"declare": [{"id": "ban_meat", "actor": "governments", "aliases": []}]`.
  A move declares only actions it binds, so a question declares none. The
  declaration is recorded with the move and joins the profile only if the
  move is accepted. A declaration without an actor, with an actor the
  profile does not know, or of a name already declared as another actor's
  is refused; one of a name already declared as the same actor's declares
  nothing new but the aliases it adds. The board and the terminal ask whose
  a new action is, the agent's unless the player chooses another actor. The
  values a move's target fixes are checked too; the scheme and values a
  question carries are not its own (S0 sets them aside). An action is no
  statement, and a statement no action (since the D047 review of change 6
  (a), round 3, GAME #5): a variable that stands for a statement (D181),
  whose value the mover gives, takes no declared action (analogy's
  `P2 = subsidy_plants`, expert opinion's `S = tax_meat`; a claim about the
  action, `should_be_performed(subsidy_plants)`, is one), and a move does not
  declare an action whose name is a statement of the board, as the board
  keys a value in words, so that a claim argued there does not become an
  action that a recommendation names. So analogy's correspondence pairs two
  claims and the practical analogies' two actions.
- **P2.** A variable of type agent (practical reasoning's P, `better_means`'
  P) is the agent: the game binds it, the board shows it as fixed, and a
  move that binds it to anyone else is refused.
- **P3.** The actions argued are the agent's (their actor, aliases
  included): a recommendation names no agent but the one addressed (D063),
  so a P that does not perform A is refused, and so is any other scheme's
  move about another actor's action.
- **P4.** A `better_means` answer's alternative A2 is another of the agent's
  actions, not A and not one of A's aliases; the move records how it is
  better (`"comparison": "surely"`, `"sooner"` or `"cheaper"`; D089) and is
  refused without it. Its P, G and A are the answered exception's (S9), so
  its goal premise is the answered argument's.

- **S9 at an inference (D184).** A move against an argument's inference
  made with a scheme that has no answer variable is accepted when the
  scheme's conclusion unifies with the argument's undercutter,
  `undercut(<argument>)`: refutation by parallel argument, which concludes
  `undercut(A)`, attacks the inference of the argument it names, A fixed to
  it. Any other such scheme is refused there, as before.

- **P5.** An answer the data offers but WAG's first profile leaves out
  until its warrant is reviewed is refused, and the board and the computer
  players are not offered it: sign's answer to CQ:side_effect of practical
  reasoning (`AS:practical_reasoning`, `AS:practical_reasoning_goal`), of
  either polarity (D099 (3)). A game with no profile plays it. Sign's
  answer to positive consequences' side-effect question, which D009 kept,
  is refused too since change 6 (a), by D103's rule (below).

  Since D103, P5 goes by the claim inferred and its warrant, not by the
  route: where the game's data marks a scheme's warrant to a practical
  conclusion unreviewed (its record's `practical_warrant`), a move made
  with it that concludes `should_be_performed(A)` or its negation is
  refused by every route (an answer to a side-effect question of practical
  reasoning or of positive consequences, a direct rebuttal, or a move
  about the statement, either polarity), and neither the board nor the
  computer players offer it, among the moves about arguments or about
  statements. The scheme still supports a descriptive premise; a
  consequence or practical argument then brings its own premises. Change
  6 (b) gave the game the rule, and change 6 (a) marks sign's warrant in
  the shipped data (`practical_warrant: unreviewed` on sign's record, a
  line of the annotator's prompt, so measured by that change's gate): in
  the first profile sign concludes what should be done by no route. A game
  with no profile plays these moves, and data recorded before the mark
  (`data/frozen`, `8768b69a348c00dc` and older) has none, so its games
  replay as they were played.

  **D103's limit: a recommendation written as a sentence.** P5 reads the
  formula a move concludes, `should_be_performed(A)` or its negation. A
  debate's claim written as an English sentence ("The city should build bike
  lanes.") is a statement of free text to the game, whatever it recommends.
  No scheme that concludes `should_be_performed(A)` fits it (S9), so
  practical reasoning, the consequence schemes and the bridges cannot argue
  for it or against it; only Other and the schemes whose conclusion is a
  statement variable can (in the core game: expert opinion, position to
  know, sign and analogy). And P5 does not see that it recommends an action,
  so sign may argue for it or against it, and can make it In: D103's rule
  does not reach a sentence. To argue a recommendation with the practical
  schemes, and under D103's rule, write it as a formula,
  `should_be_performed(build_bike_lanes)`; the new-game form says so, and
  offers the formula, when a sentence claim reads as a recommendation.

- **P6.** An undercutter of an argument whose question refuses Other (a
  bridge, whose question asks whether the consequence is worth finding out
  first), made by a move that answers no question (a direct undercutter, or
  an argument for the argument's undercut statement, or a premise that is
  that statement, presumed by the move: D182), declares its ground:
  `"ground": "other"`, for an attack on something other than whether the
  consequence could be found out first (D099 (4)). That is the question's,
  answered with the schemes that back it, so a move that declares no ground,
  or `"ground": "knowability"`, is refused and pointed to the question. The
  game reads formulas, not the free text, so the declaration is recorded
  with the move, and whether the ground is truly another is the review's
  (D053). An undercutter of any other argument declares nothing. The replay
  (`to_wag.py`) declares `"ground": "other"` for an undercutter whose record
  names no question: its record does not code it as the question's answer.

P1 (the declarations) and P2 are checked before NASCQ's rules, P1 (the
values), P3, P4 and P5 after them, and P6 once the move is placed (it reads
what the move's arguments conclude, by whatever route); a preview checks a
move as a turn does.
The situation is shown and recorded, not checked move by move (D089).
Computer players argue about the agent's actions, and declare the new ones
they name.

A game made before step C5.2 has no profile and plays without these rules.
Its export, a reference game's and a Kialo import's included, loads and
replays as it was played. A trace a model player recorded before then is
replayed through a new game (`wag-llm replay TRACE.jsonl`), which has a profile, so it
replays with the build it was recorded with, and with the data it was
played with (`--data` and the frozen files, wag/data/frozen).

## 3. Scoring

| Model | Points |
|---|---|
| `move` (the SRD's snapshot) | Once, when the move is made: for each argument put forward, 10 × weight if its conclusion is In right after the move, 2 × weight if Undecided, plus 15 when an undercutter turns its target's conclusion Out. |
| `live` (the SRD's delta) | Recomputed from the labels after every move. For each statement you argued for: 10 (In) or 2 (Undecided) × the weight of your best argument for it that is in force. Plus the undercut bonus for each argument your undercutters currently defeat. Plus your flat points (penalties and proleptic bonuses). |

The undercut bonus is 15 in classic and 0 in the live presets. Live scoring
already counts a defeat, because the defeated argument loses its points, so
the bonus would count it twice. With the bonus, greedy self-play in the target
mode ended in two rounds, always won by the second seat (see the part 2
review, section 6).

In both models, three kinds of move earn nothing:

- an attack on your own argument (it is legal: belief revision, self-play);
- an attack on an argument already out of force;
- a question.

An optional proleptic bonus (`ScoringConfig.ProlepticBonus`, SRD §16.4)
rewards a defence of your own argument against a question nobody has raised
yet.

Under live scoring, a defeated argument loses its points, and a second
argument for a statement you already argued for adds nothing unless it is
stronger.

## 4. Objectives

- **points**: the highest score wins (a draw if tied); a player who forfeits
  loses.
- **claim** (a debate):
  - The central claim is `GameConfig.Claim`, or the conclusion of the first
    argument of the first seat.
  - It is at issue from the start, under `ClaimStandard`.
  - The claim is named as the engine keys it (`¬ p` is `¬p`, `¬¬p` is `p`;
    since 2026-11-28, the independent check of F1, F2 and F4: a claim written
    otherwise stopped the server).
  - A claim given when the game is made may not be, nor have as its opposite,
    a statement of the form the engine gives an argument's undercutter,
    `undercut(<id>)` read as the engine reads it (the server and wag-cli
    refuse it, and the game makes no such claim; since 2026-11-28, F2 of the
    external review of exchange 3). The engine writes that statement when it
    makes argument `<id>`, so such a claim would be about an argument not yet
    made, and a later argument would take it over. Every `undercut/1` is
    refused, whatever its argument: the engine keys `undercut(¬¬a11)` and
    `undercut((a11))` as `undercut(a11)`, and `¬¬undercut(a11)` as
    `undercut(a11)` too. The claim a game without one takes from its first
    argument is not checked: that argument exists, so its undercutter is
    about an argument already made. A game recorded with such a claim loads
    with a build of commit f38d189 or earlier (with the scheme data it was
    played with), and the loader says so; wag-llm starts its games through
    the server's request, so a trace with such a claim is refused (HTTP 400)
    without that note.
  - Even seats are pro and bear the burden of proof; odd seats are con.
  - Pro wins if the claim is In when the game ends, and con wins otherwise.
  - With one player it is solo belief revision: the result is the verdict,
    and there is no winner.
  - Points are still scored, by the mode's scoring model (§3), and a refused
    move still costs its penalty, but they do not decide a claim game. The
    claim's label decides which side wins a debate, unless a player forfeits
    (§5); points only name, of a side with two or more players, the one with
    the most points as the winner (none, if two of them tie). A solo game's or an inquiry's result is the
    claim's label alone. The board marks the points so ("points do not
    decide"), and its end panel says what decided.

## 5. When the game ends

The game ends at the first of these conditions that is met.

| Condition | Setting | Result |
|---|---|---|
| A player resigns | always | they lose |
| A question about your argument goes unanswered for N of your turns | `AnswerWithin` | you lose |
| A move comes later than the move clock allows | `MoveTimeLimit` with `MoveTimeoutLoses` | you lose (without it, the turn passes) |
| A side passes while the verdict is against it | `ConcedeOnPass` (claim) | it concedes: pro retracts a claim it cannot carry; con concedes one it cannot shake |
| A score reaches the target | `TargetScore` | by the objective |
| The game clock runs out | `TimeLimit` | by the objective (truncated) |
| The round limit is reached | `MaxTurns` | by the objective (truncated) |
| Every player passes N rounds running | `AbstentionThreshold` | by the objective |

The game clock is read when a move is made, and before a model seat is asked
for one: once the time is up the game ends, and the move is not played (nor a
move held for the moderator, whose approval then ends the game without it).
A game resumed from the data folder counts the time played before it stopped,
not the time it was stopped (`docs/g-journal.md`).

SRD §17.3's "proof standard satisfied" condition is deliberately left out. It
ends the game as soon as the claim meets its standard, which is usually right
after the opening argument. In this implementation the verdict decides the
winner when the game ends, and the concession rule ends the game when the
losing side has nothing more to say.

## 6. Modes (`wag-cli --mode`, `game.ModeConfig`)

| Mode | Objective | Scoring | Ends |
|---|---|---|---|
| classic | points | move | 20 rounds, or two all-pass rounds |
| infinite | points | live | a resignation, or two all-pass rounds |
| target | points | live | a score of 50 |
| timed | points | live | a 10-minute game clock |
| speed | points | live | 20 rounds; a move later than 60 s passes the turn |
| cq | points | live | 30 rounds; a question left unanswered on your next turn loses |
| debate | claim | live | 20 rounds, or a concession |
| solo | claim, one player | live | the player passes |
| inquiry | claim, two players together: no sides, no winner | live | 20 rounds, a round in which both pass, or a resignation |

Every setting can also be changed on its own:

- `--scoring`, `--target`, `--time`, `--move-time` and `--timeout-loses`;
- `--answer-within`, `--objective`, `--claim`, `--standard` and `--concede`;
- `--undercut-bonus` and `--proleptic-bonus`.

In tournaments (`--games`), `--alternate` swaps the seats every other game.

**Self-play** is two seats played by the same kind of agent
(`--p1 greedy --p2 greedy`). **Solo** is one seat arguing both sides.
**Inquiry** is two players examining a claim together, as the first evidence
slice's players do (D076; `docs/e1-evidence.md`): neither has a side or wins,
and the result is the verdict.

**Dialogue type.** In Walton's terms every mode but `inquiry` is a persuasion
dialogue, or none:
- `debate` is the one-sided form: pro must prove the claim, and con need only
  doubt it.
- `cq` adds a strict duty to answer.
- `solo` is one person deliberating with a devil's advocate on a practical
  claim, or a one-person inquiry on a factual one.
- `inquiry` takes the inquiry's relation and its result, not its rules: two
  fellow investigators, with no side, find the claim proven, disproven or
  not settled (In, Out or Undecided; `dialogue-types.md` §5.2), under the
  game's standard of proof; the inquiry's high standard of proof and
  evidential priority are not imposed.
- The points modes match no type.

The context presets are domains (weights and standards), not types. Other
types are planned: [`dialogue-types.md`](dialogue-types.md) §9,
[`plan.md`](plan.md) §8.

## 7. Agents and programs

- The rule bots fill a move's parts with the words already used on the board
  for that kind of part, or with neutral placeholders ("an expert", "the
  subject at hand"); sources are always placeholders. They test the rules;
  they do not understand the topic.
- `RandomAgent` plays a random legal move, and always answers the questions it
  owes in cq play.
- `GreedyAgent` tries up to 40 sampled templates, every answer it owes, and
  passing, each through `SimulateThen`. It plays the one that leaves it best
  placed (`game.Value`), choosing at random (seeded) between equally good
  moves:
  - a won game is worth 10⁶, a lost one −10⁶;
  - otherwise its lead in score;
  - plus 100 while the verdict favours its side.
- `HumanAgent` is the CLI wizard: Argue; For or against a statement (no
  question named); Attack, Defend and Question through a critical question;
  Pass and Resign.
- Language models play through the text protocol (`docs/protocol.md`): a
  prompt in English, a free-text reply ending in one JSON move. In the browser
  a seat can be a language model (copy and paste) or Claude (the API).
- `JSONAgent` (`--p1 json`) exchanges one `game.View` line for one action line.
  The View includes:
  - the mode, objective, claim, verdict and side;
  - the open questions;
  - every legal action, with its locus and answer variable;
  - the outcome, once the game is over.

## 8. Evidence in an inquiry (E1)

An inquiry may be played with a **record set** ([`e1-evidence.md`](e1-evidence.md)): sources,
artifacts, representations, claims and dependencies captured before play, a `wag-evidence/0.2`
bundle without the records the game writes ([`evidence-contract.md`](evidence-contract.md)).
`wag-server` reads the record set `NAME` from its data folder's `evidence/NAME/records.json`, with
its payloads under `evidence/NAME/`; a request names it (`"evidence": "NAME"`). Only an inquiry of
two seats, each a person or a model (a person relaying a chatbot counts as a model), not
moderated, takes one: a rule bot cannot consent (D076). The game checks the record set in full when
it is created or loaded, writes the context and its actors (`game:context`, profile
`wag-inquiry/1`, policy `two-party-consideration/1`, the players `game:player:<id>`, the game
`game:wag`), and records the record set's name and SHA-256 in the trace's start and the export.
The board shows the sources, claims, dependencies and bindings as text.

**Acts.** Three moves act on evidence. Each takes the turn and is a move, not a pass; one that
breaks a rule is refused with the usual penalty and leaves no record.

- An **offer** (`evidence_offer`) binds a claim of the record set to a statement of an argument
  that a support or attack move made: a premise, an assumption (one of its scheme's assumptions;
  an Other argument has none), an exception, its conclusion, or its inference (whose statement is
  `undercut(A)`, whether or not the argument has been undercut yet), with a role (`support`,
  `oppose`, `context` or `definition`), an interpretation and a warrant. The game writes the target (`game:t<i>`, by
  `game:wag`, with the argument's revision, `wag-argument-revision/1`) and the binding (`game:b<i>`,
  by the player), `<i>` being the act's place in the history. The offer is its player's consent.
  An offer identical to one made is refused; any other change makes another binding, with its own
  revision.
- A **consent** (`evidence_consent`) names a binding and its exact revision, in full or by its
  first 12 digits; a consent for another revision is stale.
- A **withdrawal** (`evidence_withdraw`) takes back one's own standing consent.

A binding is **admitted for consideration** while both players' consents to its revision stand.
Admission sets no label, weight or assumption: it is not a finding of fact (D076). An act's records
are dated at the act, and never before the records already made (a clock set back, or a game
resumed on another computer, refuses no act). In a game with a record set, a move other than an
act that carries an act's parts (`offer`, `binding_id`, `revision`) is refused; a game without a
record set ignores those fields, and an act's type there is an unknown move, as before E1.

**Citing a binding.** A support or attack move may cite admitted bindings (`evidence_refs`),
besides its citation strings, which keep their meaning. Each must agree with what the move's
argument concludes:

| The move's argument concludes | A cited binding must be |
|---|---|
| S (an argument for S; an answer at an exception S) | `support`, its target's proposition S |
| the opposite of S (a rebuttal, an undermining of premise S, a defence at exception S, an attack on S) | `oppose`, its target's proposition S |
| `undercut(A)` (a direct undercutter of A) | `oppose`, at A's inference |
| the opposite of `undercut(A)` (a defence of A's inference) | `support`, at A's inference |

Context and definition bindings ground no move; a question, a pass, a resignation or an act cites
none. *Require sources* is met by a citation string or by a cited binding that agrees.

**Withdrawal** ends the admission. A move that cited the binding stays, in force as before; the
board shows its reference withdrawn, and an argument each of whose cited bindings was withdrawn,
citing no string, as no longer grounded by admitted evidence. The mark changes no label.

**Load and resume.** The record set is read again from the evidence folder: its SHA-256 must be
the game's, its payloads must check, and the server's pins must be the game's; each act is replayed
with the time it was made and must make or name the revisions recorded. A game with a record set
is not opened read-only.

## 9. The extended schemes

The game's own schemes are the <!--count:core_schemes-->17<!--/count--> of its NASCQ (`data/nascq/*.json`, `data/schemes/core.yml`), generated from
the catalogue. The annotation's collection, `walton.yml`, has <!--count:schemes-->156<!--/count-->. A game made with `"extended": true` (the
new-game form's *Also the extended schemes*; `to_wag.py` asks for it whenever `/api/meta` says the server has
them) also plays <!--count:extended_schemes-->124<!--/count--> others, with <!--count:extended_questions-->171<!--/count--> questions: each `walton.yml` scheme the game lacks, but `credible_source` (a scheme of
`core.yml` already, Wyner's form, kept for old games), `pop_scheme` (two conclusions: a move makes one
argument) and the <!--count:left_out_ground-->13<!--/count--> schemes with a ground formula, each in `excluded` with its reason. A
ground formula, a premise, assumption, exception or conclusion with no variable, would be one statement of the
board that every instance of its scheme shares: one argument for `regulative_rule`'s exception `excuse` would
undercut every instance of `regulative_rule` (the review of 11 December, finding 4). `witness_testimony` was
left out until `walton.yml` had D034's `in_domain(S,D)`, as `position_to_know` has it, in place of the reversed
`in_domain(D,S)`; it plays since change 6 (a) made that correction (the generator's `PENDING` is empty). A game made without them plays exactly
what it played before.

- **Where they are.** `wag/data/nascq/extended/`: `schemes.yml` (the Carneades side: each scheme's block as
  `walton.yml` has it, its formulas unchanged, and `walton.yml`'s template of each predicate `core.yml` lacks)
  and `nascq.json` (the game side: one game scheme `AS:<walton id>` each, its critical questions and their ask
  edges). `generate.py` writes both from `walton.yml`, the schemes' catalogue entries and the game's own data
  (`python3 -I wag/data/nascq/extended/generate.py`; `--check` exits 1 if they are not current), and the file
  records the sha256 of each source, which a test compares. The annotators' prompt embeds none of it.
- **What they add, and do not change.** The game's engine loads them after its own data (`Data.Load`): a scheme,
  question or Carneades id the base data has is refused, and so is a backup edge, a thesis-independent scheme or
  an ask edge of a base scheme, so no base question takes a new answer and no base scheme a new question. A
  template `core.yml` has stays `core.yml`'s.
- **Their critical questions.** One question per question of the scheme's catalogue entry (the book's, and the
  `walton/<predicate>` ones `walton.yml`'s assumptions and exceptions imply) and per formula it targets, with
  the entry's paraphrase where one is drafted or verified, else a question made from the formula's reading. A
  question with several targets is asked once at each, and a target may have its own paraphrase, which its question
  takes (since the D047 review of change 6 (a), round 3: 55.1 CQ1 at `applicable(R)`, which names the rule alone
  and which every application of it shares, asks whether the rule governs the matter at all, not whether it
  reaches this case, so that a "no" there denies what the shared statement says). A
  question that targets no formula and has no paraphrase has no text, and is left out (`excluded`). Each has a
  Carneades premise type (`typed_as`) and why (`typing`): when the respondent, who asks the critical question,
  bears the burden of production, the question is an exception (Gordon, Prakken and Walton 2007, ms. p. 19), and an
  assumption is questioned with no reason given, unlike an exception (Walton and Gordon 2015, p. 525). They are
  typed as the game's schemes type the same kind of question:
  - a premise or an assumption of `walton.yml`: asked at the premise, alone if need be, and the proponent
    answers, as every game scheme asks its premises' and assumptions' questions (`CQ:expertise`,
    `CQ:possibility`);
  - an exception whose predicate the game asks as an exception (`bad_outweighs`, `incompatible_goal`,
    `realize_more_effectively`, ...): an exception, raised by the critic with an argument;
  - an exception of a kind the game asks as an exception under another predicate, or whose predicate mirrors or
    parallels one it asks so (the generator's `KIND`, judgements made by hand): `interference` (cause to effect)
    as `CQ:intervening_actions`; `means_bad_outweighs`, `great_side_effects`, `greater_side_effects` and
    `future_losses_outweigh` as `CQ:bad_outweighs`; `means_good_outweighs` as `CQ:good_outweighs`;
    `difference_against` and `difference_for` as `CQ:difference`; `goal_achievable_without_any` and
    `preventable_otherwise` as `CQ:other_means`; `biased` as the trustworthiness and honesty questions
    (`CQ:trustworthiness`); `inconsistent_with_other_witnesses` as `CQ:consistency`; and, since change 6 (a),
    `more_coherent_explanation` (abduction) and `causes_both` (correlation to cause), another explanation of what
    the argument explains, as `CQ:other_event`, which the game asks at sign's exception `more_reliable(A,B)`
    (D002);
  - an exception of a kind the game asks alone at the inference (`INFERENCE_KIND`): asked alone at the inference,
    which it puts out of force until the proponent answers. None since change 6 (a): until then the game asked
    `CQ:other_event` of sign so, and `more_coherent_explanation` and `causes_both` followed it there;
  - any other exception: `walton.yml`'s own typing kept, an exception, **provisionally** (`provisional`, listed
    in the file's `provisional`): the game has no question of its kind, so it is the critic's to raise with an
    argument, as `walton.yml` says;
  - a question whose bare negative presses another of the entry's questions (the generator's `PRESSES`, since the
    D047 review of change 6 (a), round 3: 56 CQ1 presses 56 CQ2): at its target as above, but not asked alone
    (`bare`, which the game's Q1 reads);
  - a question about the inference as a whole: asked alone at the inference, provisionally (as the game asked
    `CQ:other_event` until change 6 (a)).
  On 11 December (the review's finding 10): 136 questions, 43 at premises, 39 at assumptions, 47 exceptions (20 by
  predicate, 11 by kind, 16 kept provisionally), 7 asked alone at the inference (2 by kind, 5 about the inference as
  a whole, provisionally): 21 provisional typings, 38 before (when an exception of no known kind was typed as an
  assumption at the inference).
- **No backup edges.** A question of an extended scheme is answered by the thesis-independent schemes or Other;
  and any statement can be argued for or against with any scheme that concludes it (S9).
- **A causal link's strength (D036).** `causes(E,G)` is a tendency, strong or weak, and whether it is strong enough
  depends on the conclusion drawn from it. The causal bridges' strength question is a derived question, which the
  game does not ask (D007). A player who grants the link but disputes that it is strong enough for the outright
  conclusion, alleging no interference, undercuts the outright bridge's inference (`partial_ground`, its grounds
  about some cases alone, or Other), which defeats that argument alone: a `bridge_from_causal_chain_modal` on the
  same link, which shares `causes(E,G)` and `interference(E,G)`, keeps its force. Undermining `causes(E,G)`, or
  arguing `interference(E,G)`, defeats both (since the D047 review of change 6 (a), round 3, D186 1;
  `internal/game/causal_strength_test.go`, D186's example 45). Cause to effect's own strength question, 28 CQ1,
  which the extended game asks at the link, as `links.json` maps it, is asked of a premise that a modal
  cause-to-effect argument on the same link shares, and while it is pending it puts both out of force; the test
  records it.
- **Weights and types.** Each weighs 0.5, as Other does, until a person verifies it (provisional). A variable's
  type is what the game's schemes give the places it fills: the profile's types only where every such place gives
  it that type alone (`should_be_performed`'s argument is an action, P1, P3; `goal_of_agent`'s first an agent, P2;
  else entity); else the type every such place allows, the first in alphabetical order where several are left, or,
  none being common, the first of all their types, a fixed rule so that the output does not depend on the order of
  the game's data (so practical inference's `G`, a goal at four places and a goal or an event at one, is a goal);
  entity where the game types none of its places; a scheme whose conclusion is a variable (`established_rule`'s
  `C`) has it as its answer variable. The places of `corresponds/2`, and the third of `difference_against/3` and
  of `difference_for/3`, are left out of this (the generator's `SHARED_PLACES`, since change 6 (a); by place since
  the D047 review of change 6 (a), round 3, which made a fortiori's `C2` and relevant difference's `C1` and `C2`
  cases, as the difference exceptions' first two places are in every scheme): they take a claim in analogy and a
  fortiori and an action in the practical analogies (D001), so the game's analogy, which types them, leaves the
  practical analogies' `X1`, the action taken in the source situation, an entity, and `X2`, the action the
  conclusion recommends, an action. The type action is the profile's (P1, P3): an action of the agent the
  recommendation addresses, which the source action need not be (it is often another actor's, in another
  situation), so `X1` is a name, given in words, an action of the profile or not. The typing is the same in
  whichever order the schemes come (`test_generate.py`), and on it the game takes the intended pairs, claims in
  analogy's and a fortiori's correspondence and actions in the practical analogies', and refuses a claim where an
  action is typed (P1: no declared action, nor a statement of the board declared one) and an action where a claim
  is typed (P1), whichever is on the board first (`internal/game/analogy_pairs_test.go`).
- **Identity.** A game's data fingerprint (`data_sha256`) is that of the data it reads: an extended game's covers
  the two files (today <!--count:fingerprint_extended-->`499291cc11b2fb0f`<!--/count-->), a game without them keeps the base data's (today <!--count:fingerprint_base-->`851a66cac9d94c63`<!--/count-->), so every game, export and trace
  recorded before loads as before. A server on data without them (a frozen folder has no `nascq/extended/`)
  refuses to load an extended game, saying so. A game with a record set takes no extended schemes: its pins do
  not cover them.

**A case's value words (D167, 13 December 2026).** In a game made from a case record, S9 reads a statement of a value
word G (good, bad, or a predicate the case record pairs as contraries, D138) as the group it names: an argument whose
scheme concludes instance(O,G), as argument from verbal classification does, concludes G(O) for it, and, through a
contrary H of G, its opposite ¬G(O) as instance(O,H). Argument from verbal classification concludes "a has property G"
(Walton 2006, p. 137); the catalogue writes classes in place of properties. The statement is tried as it is first; the
reading only when it does not fit (`game.Profile.ValueReadings`, `graphBridge.Fits`). A game made from no case record, or
of a word that is no value word, fits as before. `internal/server/value_words_test.go` plays it.

## 10. Assertions: assert, why and concede

A Kialo reply often states its own proposition, for or against its target, with no argument (a bare assertion,
coded `none`; D147). The game plays it with three moves that need no scheme, after the dialogue games of the
literature: an assertion must be defended once it is challenged, and unchallenged it counts as conceded; a
challenge is doubt, not a counter-claim (Walton and Krabbe 1995, pp. 137 and 186); a claim is attacked by why and
surrendered by concede, a why is attacked by an argument whose conclusion is what it questions, and a move without
replies is in (Prakken 2008, ms. p. 7); a statement is stated, questioned, accepted or rejected, and an assumption
holds until it is questioned where an ordinary premise needs support (Gordon, Prakken and Walton 2007, ms. pp. 15-16
and 19). One departure: in Prakken's game a why is also surrendered by retracting what it questions, and WAG has no
retract move, so a why stays open until an argument answers it or its asker concedes.

- **Assert** (`{"type":"assert","statement":S,…}`). The statement S is a ground formula, keyed as the engine keys
  it, or free text, keyed as Other's. It is on the board as an assumption-like statement: the asserter presumes it
  (a presumption, as a move's premise is presumed), so it holds until it is questioned, or outweighed by an argument
  against it.
  - With a target, it is for or against it (`polarity`), by the assertion's argument from S, which has no scheme and
    weighs as a presumption: a bare assertion is the weakest reason. Against a statement T, the argument concludes
    T's opposing position, as an attack does: S conflicts with T. For T, it concludes T.
  - Asserting T itself (for T), or T's opposite (against T), adds no argument: the statement is a position of T's
    issue, presumed by the asserter.
  - Against an argument's inference (`target_arg_id`), the argument concludes the argument's undercutter, weighed as
    a presumption, as a question at the inference is: the argument is out of force until it is answered or the
    assertion is questioned. For it, the argument concludes the undercutter's opposing position and weighs nothing:
    an inference holds unless it is questioned or undercut, and a bare assertion answers no question, so an
    assertion for an inference changes no label; it records the asserter's commitment, whose statement can be
    questioned.
  - With no target, it is a claim of its own, with no polarity.
  - An assertion answers no question (Prakken 2008, ms. p. 7: a why is attacked by an argument whose conclusion is
    what it questions):
    it closes no why, no challenge of a premise and no question at an inference. For a challenged premise, its
    argument ties as the challenge does, so the premise stays Out; for an inference, it weighs nothing; and a player
    who owes the answer to a why does not assert the statement asked about, nor a reason for it (A4).
  - Rules: A0, no scheme, bindings, question, premise, attack type, declaration, comparison, ground or citation, and
    not in a moderated game or one with a record set (their rules for these moves are not written yet); A1, a
    statement, and a polarity exactly when there is a target, which is on the board (S7); A2, not the engine's
    `undercut(...)`, not against itself or for its own opposite; A3, not the same assertion (side, statement,
    target, polarity) twice; A4, not S, nor a reason for S (for S, or against its opposite), by a player who owes
    the answer to a why of S; A5, not an exception of an argument on the board, nor a reason for one (for it, or
    against its opposite): the critic argues for an exception, bearing the burden of production (Gordon, Prakken
    and Walton 2007, ms. p. 19), as Q1 asks of an exception's question. An assertion against an exception is taken.
  - The assertion's argument earns nothing. No critical question applies to it (S3): it has no scheme. It is
    attacked or defended directly as any argument is (its inference undercut, its conclusion rebutted, its premise
    undermined), and its statement is questioned with why.
- **Why** (`{"type":"why","target_stmt_id":S}`). S must be a statement another player asserted or revealed (W1, an
  assert or a reveal move), not conceded (W3), with a bare reason of another player's not questioned yet (W2). Its
  bare reasons are its asserters' and revealers' presumptions of it and the assertions' arguments that conclude it.
  The why is a question argument, owned by the asker, for the undercutter that S's bare reasons not yet questioned
  share, the asker's own presumption of S included: a why also withdraws the asker's own presumption. They are out
  of force, so S holds only by an argument for it, and an argument for it decides, as any argument does. A
  presumption of S that a move's premise made is not questioned, and a bare reason already undercut by an attack is
  left as the attack left it. The why is an open question owed by the player whose bare reason it questioned first
  (`AnswerWithin`), answered by any argument that concludes S, and by no assertion (A4). A player who asserts S
  after it, or a reason for it, puts a new presumption on the board, which holds until a why questions it in turn,
  the new asserter owing the answer (W2 refuses a why only when every other player's bare reason for S is
  questioned): with three or more players, a statement asserted again is questioned again.
- **Concede** (`{"type":"concede","target_stmt_id":S}`). S must be a statement another player asserted (C2), not
  conceded yet (C3), and not rejected (C4: its opposite was accepted, conceded; accepting a statement rejects its
  complement, Gordon, Prakken and Walton 2007, ms. p. 16, so a second concession would withdraw the first). S is
  accepted (a stipulated assumption, as a moderator's acceptance): it holds whatever is argued, for every player, not
  only for the conceder; with three or more players, one player's concession binds the others too (§12). A why the
  conceder asked of S is closed (`answered_by` "conceded").

Labels (`internal/game/acts_test.go`, `assert_review_test.go`): unchallenged, an asserted statement is In; asked why
and not argued for, Out, a bare reason for it included; asked why and argued for, as the argument makes it (In while
it is in force, Out when its own premise is undermined). A counter-assertion against a premise ties the premise's
presumption, so the premise is Out, as a challenge leaves it, until it is backed or the counter-assertion is
questioned.

The rule bots and the browser's manual composer do not offer these moves. The API, the replay (`to_wag.py`),
the text protocol's prompt revision 3, and a saved game's replay play them; the board shows them (an assertion's argument reads as `assertion`; a why is on
its statement's question list; a questioned assertion's presumption is no longer listed).

**The replay.** A claim coded `none` is played as the assertion of its own statement, the conclusion its record
states (D147), at its target, for or against it as its polarity says (at an exception, against the argument is for
the exception, which A5 refuses; at an inference, against it is against the argument's inference): D164's
counter-assertion. A bare denial coded as the answer to a question the game asks alone at the premise it denies is
played as that challenge, as intended, as D147 plays a bare assertion that opposes a premise (its clause now holds for
these alone); where the game does not ask that question alone there, the assertion is played, `question_changed`, the
refusal kept; where it refuses the challenge as a repeated one (Q2: the question was asked there already), the claim
gives a reason, its own statement, and is played as another argument for the point the first one made, the negation of
the premise it doubts, with Other (Walton and Gordon 2015, p. 525; Prakken 2008, ms. p. 7: an argument is not repeated
against the same argument), `question_changed`. An assertion's row is `assert`, as intended, or `question_changed`
where its record names a question (the game's assertion answers none), `duplicate` where the game refuses the same
assertion twice (A3), and a cascade where its target is not on the board, as for any move: its claim not played, or
its statement refused (S7) where its target was played with Other or concludes another formula than its annotation
(T22, the assertion then made at the annotated one). A clarification is not played. Before D164, a bare denial of a
premise was played as a challenge, doubt where the claim states a counter-claim, and every other bare assertion was
not played.

## 11. Revealing a premise

An argument as a player puts it may leave out a condition its inference presupposes, which a later move states:
hidden premises can be revealed incrementally, and the protocol regulates when (Gordon and Walton 2006, ms. pp. 5 and
8). Carneades models such conditions as premises that can be assumed until they are questioned (Gordon, Prakken and
Walton 2007, ms. p. 7), and critics need only question an assumption, which must then be proved (Walton and Gordon
2015, p. 522).

- **Reveal** (`{"type":"reveal","target_arg_id":A,"statement":S}`). S, read as an assertion's statement (a ground
  formula, or free text), becomes a premise of argument A: an assumption of it. The player who reveals it presumes
  it and carries its burden, whoever owns A (the coordinator's decision for D164, 11 December 2026):
  - revealed by A's owner, it is an assumption the owner must prove once it is questioned (Gordon, Prakken and
    Walton 2007, ms. p. 19; Walton and Gordon 2015, p. 522);
  - revealed by a critic, it holds on the critic's own presumption, and the critic attacks it only by an argument,
    bearing the burden of production, as for an exception: a question whose respondent bears the burden of
    production is an exception (Gordon, Prakken and Walton 2007, ms. p. 19). A's owner is never obliged to defend a
    statement it did not make: dark-side commitments cannot be challenged directly, and their holder is not
    directly obliged to defend them (Walton and Krabbe 1995, pp. 182 and 186).

  A is in force only while S holds. A reveal makes no argument and changes nothing on the board but A's premises:
  S must hold once revealed, and every other statement keeps its label, so a reveal earns and costs nothing, in
  live scoring too.
- It can then be questioned by a player who is neither its revealer nor A's owner: with why, or, where A has a
  scheme, with the premise's challenge (`CQ:premise_acceptable`); in an assertion's argument, which takes no
  question, with why only. Either way its revealer, who presumes it, owes the answer (`AnswerWithin`; the open
  question's owner), and any argument for S answers. A's owner does not question a premise another player revealed
  in A: it did not make it, and its revealer presumes it only so that A stays in force, so the owner backs it or
  leaves it, and the revealer argues against it to undo it (W4 for why, H3 for the premise's challenge). With two
  players, a premise a critic revealed is therefore never questioned, only argued against, the critic bearing the
  burden of production as for an exception (Gordon, Prakken and Walton 2007, ms. p. 19). It is backed (any argument for S) and attacked (any argument against S) as any
  premise.
- Rules: H1, an argument (`target_arg_id`) and a statement, nothing else (A0's other parts too, and not in a
  moderated game or one with a record set); S7, the argument is on the board; H2, an argument a move made (not a
  question's, a presumption or an exception argument), and S none of these, which would put A out of force for
  good: its conclusion or its conclusion's opposite; a premise or an exception it has, or the opposite of one (a
  statement and its complement may be assumed at the same time only as premises of different arguments, Gordon,
  Prakken and Walton 2007, ms. p. 19, n. 11, and an exception's opposite, presumed, would make the critic's exception
  the owner's to disprove); a statement that is rejected, its opposite accepted (a concession: accepting
  a statement rejects its complement, Gordon, Prakken and Walton 2007, ms. p. 16); nor the engine's `undercut(...)`.
  Nor may S fail to hold once revealed (its opposite holds, or it is questioned or argued against), nor the reveal
  change another statement's label: H2 refuses that too. W1 refuses the revealer's own why of S, and H3 its
  question of S as a premise of A; W4 and H3 refuse the same of A's owner, where another player revealed S. A reveal that would make the graph cyclic is refused, and leaves A as it was (a
  checkpoint restores an argument's premises, scheme and weight).
- An argument made with a scheme takes the revealed premise as an assumption of its own copy of its scheme, a
  ground one, so the engine's check of an instance against its scheme holds.

**The replay.** A claim whose target's formula is open under D102, in the shape converge.py's `d102_open` reads (a
premise backing with no question whose target names a claim, an instance and a premise, its formula
`{"unresolved": why}` for a reason of its own), states a condition its target's argument presupposes. Its own
statement, the conclusion its record states, is revealed as an assumption of that argument; then a claim with a
scheme argues for it (with its scheme, else Other), and a bare assertion is the statement revealed. Its row keeps
the open formula (`unresolved_target`) and gives the statement revealed and its argument (`executed.revealed`); the
summary counts them (`revealed`). Its row is labelled `revealed`, not as intended, where the reveal was taken (and its
argument, if any, with its scheme, concluding its own conclusion): its target's premise is the replay's reading, not
the annotation's. The claim's side reveals it, so presumes it. The receipt (`annotation_preservation`) of the argument
it is revealed in is of that argument as its own move made it, without the revealed premise. A claim at its statement
is played there. Before D164, such a claim was not played (D102; an open target was skipped, D155), nor were the
claims that answer it.

## 12. Departures from the sources

The game departs from the literature it cites in the ways below. Each says how this code works; none is a decision of
the register unless it names one.

- **A value weighs nothing of its own.** Value-based practical reasoning (`AS:practical_reasoning`, walton.yml's
  `practical_reasoning1`, after Atkinson and Bench-Capon's AS2) has a value V. V changes no label except as the
  statements that name it are questioned or argued: the premise that the goal promotes V, the assumption that V is
  legitimate, and the exception that the agent could promote V more effectively. The game has no value orderings, by
  which an audience ranks values and so the arguments that promote them, as Atkinson and Bench-Capon's evaluation
  has (2007, PDF p. 19). An argument weighs its scheme's weight in the game's context, the same whatever value it
  promotes: the weights are fixed per scheme by the context presets (`wag/data/contexts.json`, drafts with no source
  in the literature, as its note says), or by the game's own weights, set before play; a moderator may set a move's
  weight. Bench-Capon's value-based frameworks (2003) are not in the project's library.
- **The scheme families are an unreviewed draft.** `wag/data/schemes/families.json`, which the annotation guidelines
  use to choose the most specific scheme and agreement uses to compare schemes by family, was drafted on 2026-10-13
  from the order of the book's compendium and `walton.yml`'s category files, and has not been reviewed. Its groups are
  neither the book's classification (Walton, Reed and Macagno 2008, p. 349) nor Walton and Macagno's (2015, p. 240):
  it puts sign with the causal schemes (F13, "Causal reasoning and sign"), where the book classes sign under abductive
  reasoning and Walton and Macagno under the arguments that discover entities. A review of the families against both
  classifications is planned for change 7. The game's moves do not read the families.
- **A concession binds every player.** Concede (§10) makes the statement accepted, as a moderator's acceptance does
  (`internal/game/acts.go`, `concede`): it holds whatever is argued, for every player. In Walton and Krabbe's
  dialogues a concession is the conceder's own, weak commitment, not to object to the statement (1995, p. 186); in
  Gordon, Prakken and Walton's model accepting is a decision about the statement (2007, ms. p. 19), which WAG follows.
  With two players the two readings coincide. With three or more, one player's concession binds the others, who did
  not concede.
- **A question is stored as a weak argument for its negative answer.** In the graph a question (§2), a challenge of a
  premise and a why (§10) are each an argument with no premise, owned by the asker, at a presumption's weight (0.01):
  for the premise's opposite, for the inference's undercutter, or for the undercutter of the bare reasons a why
  questions. That is how the engine represents doubt: it ties a premise's presumption, or puts an inference out of
  force, until an argument answers it. It is not a claim of the asker's. Asking commits the asker to no opposite view
  (Walton and Krabbe 1995, p. 137), and questioning a statement makes an issue of it (Gordon, Prakken and Walton
  2007, ms. p. 16). The board's state (`/api/games/{id}`) lists such an argument among the arguments, with the
  asker as its owner and the role and scheme `question`: read it as the question, not as the asker's argument.
- **Every premise of a scheme is an assumption.** Gordon, Prakken and Walton's ordinary premise, which holds only if
  the arguments put forward make it acceptable, is not used: every premise of a scheme holds until it is questioned
  or argued against, as Walton and Gordon 2015 represent a scheme's premises (p. 522), and WAG calls it presumed, a
  word Gordon, Prakken and Walton avoid for it (§1).
- **Recorded elsewhere:** a debate is the one-sided form of persuasion, with no dispute in which both sides must prove
  (§6); there is no retract move (§10) and no commitment store (`dialogue-types.md` §9.1); WAG forbids cycles,
  which Carneades 4 evaluates (§2, the graph must stay acyclic); analogy is not thesis-independent (§1); the
  side-effect question is a rebuttal at the conclusion, with a separate exception for harm that outweighs (D070,
  D091, D095 (1)); the scheme weights have no source (above).
