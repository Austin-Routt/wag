# Dialogue types: a reference for WAG

This document is one place that says:
- what Walton's dialogue types are, and how they differ;
- how they combine and shift;
- how to recognise them in real text;
- what they mean for WAG's game and its annotation.

It is written from two sources, both read in full:

- **ND:** Douglas Walton, *The New Dialectic: Conversational Contexts of Argument* (University of Toronto Press, 1998). This is the primary source. Page numbers below are its pages.
- **A20:** Andrew Aberdein, *Dialogue Types, Argumentation Schemes, and Mathematical Practice: Douglas Walton and Mathematics* (arXiv:2011.13845, 2020). It is a survey. Its Table 1 reproduces Walton & Krabbe 1995 and its Table 2 Walton 1997; its Table 3 is Aberdein's own, adapted from his 2007 paper.

**How it is written:**
- **Paraphrase only.** No sentence of either source is reproduced. The PDF of ND is not part of WAG: it was deleted from the repository on 2026-10-15 ([part 9 §5](review-2026-10-15-part9.md#5-the-book-in-the-repository)), and readers need their own copy.
- **Sources cited at second hand are marked.** Works cited through ND or A20 are marked "via ND" or "via A20": the mark says where a statement here was taken from when this reference was written, before we had read the work. The main one is Walton & Krabbe's *Commitment in Dialogue* (1995). The project's library now holds it: §10 records a targeted check of some of its pages (2026-11-23), and the rulebook cites it directly ([`game-rules.md`](game-rules.md) §10-§12, pp. 137, 182 and 186). A statement here marked "via ND" has not been checked against its own pages, except where §10 says.
- **Disagreements are flagged.** Where the two sources differ, or WAG adds something of its own, the text says so.

Written on 2026-10-15. Targeted source and current-code corrections on 2026-11-23 are identified in §10; they do not replace the pending human page-reference check or change Track D's order. §9.1 was read against the game of change 6 (a) on 2026-12-24: the assert, why, concede and reveal moves (D164), and the scheme counts. Why: [part 9](review-2026-10-15-part9.md). The work it leads to: [plan §8, Track D](plan.md#8-track-d-dialogue-types).

**Contents**
1. [The idea](#1-the-idea)
2. [The classification](#2-the-classification)
3. [Concepts every type shares](#3-concepts-every-type-shares)
4. [The six types at a glance](#4-the-six-types-at-a-glance)
5. [Each type](#5-each-type)
6. [Shifts, embeddings and mixed discourse](#6-shifts-embeddings-and-mixed-discourse)
7. [Arguments whose standing depends on the type](#7-arguments-whose-standing-depends-on-the-type)
8. [Recognising the type in real text](#8-recognising-the-type-in-real-text)
9. [What this means for WAG](#9-what-this-means-for-wag)
10. [Further reading](#10-further-reading)

## 1. The idea

- **A dialogue is a normative framework.** Two parties take turns towards a collective goal. They exchange arguments, questions, answers or offers. Each party also has an individual goal, and both have obligations set by those goals (ND p. 30).
- **An argument is judged by how it is used.** The same argument can be reasonable in one type of dialogue and fallacious in another. A move is relevant when two things hold (ND p. 30, ch. 10):
  - it is a fitting kind of move at that stage;
  - it contributes to the dialogue's goal.
- **A fallacy, in this sense, is a misused technique.** It is not a bad form of inference. It is a technique of argument misused against the goal of the dialogue it occurs in, usually as a deceptive tactic. A lesser error, with no such tactic behind it, is a *blunder* (ND pp. 257–61, 273).
- **The types are normative models.** They are ideals that real talk is measured against, not boxes that real conversations fall into cleanly. Real talk mixes the types and shifts between them (ND chs. 8–9).

**For WAG, a dialogue type is therefore two things:**
- **A rulebook:** which moves are allowed, who must prove what, and what counts as success. This is what playing a type needs.
- **A lens for reading real discourse:** what the people were supposed to be doing, and whether a move served it. This is what finding the types in data needs.

## 2. The classification

### 2.1 Six main types (ND p. 31)

ND p. 31 lists the six main types with a few subtypes. The table adds the subtypes that the chapters discuss.

| # | Type | Subtypes in ND |
|---|---|---|
| 1 | **Persuasion** | critical discussion (pp. 31, 46–9); permissive and rigorous persuasion dialogue (pp. 53–7); peirastic and exetastic (probing and examining) dialogue (pp. 145–7) |
| 2 | **Information-seeking** | interview (p. 130); searching a database (p. 132); advice-solicitation and, within it, expert consultation (pp. 31–2, 143); pedagogical dialogue (pp. 235–7) |
| 3 | **Negotiation** | after Walton & McKersie 1965: distributive, integrative, attitudinal structuring and intra-organizational bargaining (p. 103) |
| 4 | **Inquiry** | scientific inquiry (Aristotle's demonstration); public inquiry, such as an inquiry into an air disaster (pp. 31–3, 81–5, 91–4) |
| 5 | **Eristic** | the quarrel, which is natural, staged or a group quarrel; sophistical (eristic) dialogue (pp. 194–6) |
| 6 | **Deliberation** | the town hall meeting; public and political deliberation (pp. 169–73) |

### 2.2 Why six: the grid

The grid is Walton & Krabbe 1995 p. 80, via A20 Table 1. It sorts dialogues by two factors:
- the *initial situation*: what the dialogue starts from;
- the *main goal*: what it aims at.

| Main goal ↓ \ Initial situation → | Conflict | Open problem | An unsatisfactory spread of information |
|---|---|---|---|
| A stable agreement or resolution | persuasion | inquiry | information-seeking |
| A practical settlement: a decision to act or not | negotiation | deliberation | — |
| A provisional accommodation | eristic | — | — |

Six cells are filled and three are empty. The grid is not in ND. Of the sources here, it is the one that derives the six from principles rather than listing them (§2.6). A20 explains the empty cells:
- With an open problem, nobody has prior commitments to air, so an accommodation makes no sense.
- When one party simply lacks information, only a stable agreement makes sense.

### 2.3 The descriptive table (Walton 1997, via A20 Table 2)

The grid derives the types. This table describes them. It is Walton's table from a 1997 paper, as A20 reproduces it, in our words. ND p. 31 points to comparable accounts in Walton 1989 and 1990, and A20 to Walton & Krabbe 1995 p. 66; we have not seen those.

| Type | Initial situation | Each party's goal | Collective goal | Benefit |
|---|---|---|---|---|
| Persuasion | A difference of opinion | Persuade the other | Resolve the difference | Understanding the positions |
| Inquiry | Ignorance | Contribute findings | Prove or disprove a conjecture | Knowledge |
| Deliberation | Contemplating future consequences | Promote one's own goals | Act on a thoughtful basis | Working out one's priorities |
| Negotiation | A conflict of interest | Maximise one's gains | A settlement without undue inequity | Harmony |
| Information-seeking | One party lacks information | Obtain information | Transfer knowledge | Help in a goal-directed activity |
| Quarrel (eristic) | A personal conflict | Hit out at and humiliate the opponent | Reveal the deeper conflict | Venting emotions |
| Debate | Adversarial | Persuade a third party | Air the strongest arguments on both sides | Spreading information |
| Pedagogical | One party's ignorance | Teaching and learning | Transfer knowledge | The table's entry is unclear |

ND's own descriptions (§4 below) differ in places. For example, ND starts deliberation from a practical problem, a need to act, rather than from contemplating consequences (p. 151).

**A third matrix: Aberdein's own (A20 Table 3).** It describes six dialogue types as they occur in mathematics, adapted from Aberdein's 2007 paper. It drops eristic, splits information-seeking into a pedagogical and an "oracular" form, and gives each side's goal separately. In our words:

| Type | Initial situation | Main goal | Proponent's goal | Respondent's goal |
|---|---|---|---|---|
| Inquiry | Open-mindedness | Prove or disprove a conjecture | Contribute to the main goal | Obtain knowledge |
| Persuasion | A difference of opinion | Resolve it, with rigour | Persuade the respondent | Persuade the proponent |
| Pedagogical information-seeking | The respondent lacks information | Transfer knowledge | Spread knowledge of results and methods | Obtain knowledge |
| Oracular information-seeking | The proponent lacks information | Transfer knowledge | Obtain information | Inscrutable: the answerer is a black box |
| Deliberation | Open-mindedness | Reach a provisional conclusion | Contribute to the main goal | Obtain warranted belief |
| Negotiation | A difference of opinion | Exchange resources for a provisional conclusion | Contribute to the main goal | Maximise the value of the exchange |

It is a matrix for one field, built for a different question: what counts as a proof. It does not replace the grid.

### 2.4 Other labels, and how ND treats them

Several other names for kinds of dialogue appear in ND and in Walton's other lists. None is a seventh main type in ND.

| Label | What it names | In ND | ND |
|---|---|---|---|
| **Debate** | Persuading a third party by airing the strongest arguments on both sides (Walton 1997) | **Mixed discourse:** persuasion and eristic (after Woods & Walton 1982 and Walton 1989a), and usually negotiation too | p. 223 |
| **Pedagogical** | Teaching and learning (Walton 1997) | **A subtype of information-seeking.** It conveys a body of knowledge, not just information, and examines the teacher's claims along the way. Aristotle's *didactic* arguments belong here. | pp. 235–7 |
| **Action-producing** and **action-directed** | A dialogue meant to get something done | **Used in passing, not defined.** "Action-producing" is one of the five models mixed in Question Period, after Walton 1992: its second stated aim is to press for action. "Action-directed" describes deliberation. In the bicycle-path case, the action-directed exchange about the road is then called a deliberation. Question Period's stated aims suggest information-seeking, an action-directed kind of deliberation, or both. | pp. 199–200, 223 |
| **Advocacy** and **advocacy dialogue** | Arguing one side as strongly as possible, often for an interest | **Left open.** ND calls a sales pitch "some kind of advocacy dialogue", then finds it mixed, and asks what advocacy argumentation exactly is. It says bias and advocacy remain to be investigated. WAG's reading (§2.5): a stance found inside types, not a type. | pp. 121–5, 209, 215–7, 227–32 |
| **Commercial advertisement** | An offer to sell | **Closest to one phase of a negotiation:** an offer | pp. 122–5 |
| **Advocacy advertisement** | An advertisement for a point of view on an issue | **An argument in a persuasion dialogue** | pp. 124–5 |
| **Sales talk** | Buying a car from a salesman | **Mixed, with shifts:** information-seeking, then persuasion, then negotiation. The buyers may be deliberating. | pp. 227–32 |
| **Legal trial** | | **Mixed:** it resembles persuasion before a judge or jury, under its own rules, with expert testimony and impeachment of witnesses; plea bargaining is a shift to negotiation | pp. 232–5 |
| **Question Period** | Questions to the government in the Canadian House of Commons | **Mixed:** five models | pp. 219–26 |
| **Oracular information-seeking** | The answerer is a black box | Not in ND. A variant of information-seeking (A20 Table 3). | — |

Aristotle's five kinds of argument, mapped onto the six types (ND pp. 237–43):

| Aristotle's kind | ND's type |
|---|---|
| demonstrative | inquiry |
| didactic | pedagogical information-seeking |
| examination | persuasion embedded in expert consultation |
| contentious | eristic |
| dialectical | a subspecies of persuasion |

### 2.5 Advocacy and action: what each main type is for

Advocacy and action are two separate questions that cut across the types:
- **Advocacy:** does each side argue for its own side?
- **Action:** is what the dialogue produces a commitment to *do* something?

| Type | Advocacy | What a commitment is | Does it produce action? |
|---|---|---|---|
| **Persuasion** | **Yes, built in.** Each side argues its own thesis as strongly as the rules allow. Neither must bring evidence for the other side (pp. 122, 231–2). This normal bias becomes a bad one only if pushed so far that it kills the openness and balance the dialogue needs (p. 122). | Accepting a proposition as true or plausible: an opinion (pp. 38–9, 108) | **No, not directly.** Its product is acceptance of the thesis. But the thesis can be practical, such as "buying this car would be a good idea": a persuasion dialogue can be about whether a course of action is advisable (p. 229). A parliamentary debate on a bill is supposed to be persuasion, or deliberation insofar as a decision to act is involved (p. 224). Kialo's policy debates argue about action without deciding it, so they are persuasion of this kind. |
| **Negotiation** | **Yes, for interests.** Negotiation is interest-based, where persuasion is oriented to the truth of the matter (p. 121). | A readiness to do something. Offers, promises and threats express it; an offer is a pledge (pp. 108, 125). | **Yes.** A deal is an agreement about what each side will do or give. |
| **Deliberation** | **Partly.** Each party argues for its proposal, but the goal is shared (pp. 151–3). Where the basic goals conflict, it becomes a hybrid with persuasion (ch. 6 note 1). | Towards a course of action, as in negotiation (p. 108) | **Yes.** A decision on what to do, held tentatively (pp. 162–3). |
| **Inquiry** | **No.** Each step builds only on what is established, and one-sided presentation is out of place (pp. 70, 232). | Established propositions, retracted only as a very serious step (p. 70) | **No.** Its product is knowledge. |
| **Information-seeking** | **Not from the answerer.** A biased source is a defect: the salesman is a biased expert (p. 228). An expert consultant owes completeness that a salesman does not (p. 231). | A direct answer commits the answerer to the question's presuppositions (p. 140) | **Indirectly.** It serves the questioner's task or decision (pp. 32, 126). |
| **Eristic** | **Extreme:** winning at any cost (p. 33) | — | **No.** Its product is the release of emotion. |

**In short.** These two conclusions are WAG's reading of ND, not ND's own statements. ND names "action-producing dialogue" among the five models of Question Period (p. 223), and speaks of "advocacy dialogue" while leaving its nature open (pp. 215–7).
- **"Action-producing" is a goal, not a type.** In the grid it is the middle row, a practical settlement: negotiation, where the parties trade, and deliberation, where they decide together.
- **"Advocacy" is a stance, not a type.** It is proper in persuasion and negotiation, and out of place in inquiry, information-seeking and expert consultation.
- **ND separates two kinds of advocacy.** Advocacy of a point of view is normal in persuasion. Advocacy for a hidden interest is covert negotiation, which is what the bias ad hominem alleges (pp. 121–2).

### 2.6 Is there a definitive matrix, and is the list closed?

- **ND has no table of the types.** It has the list on p. 31 and a description of each type in chs. 1–7. Its five figures show other things: two on inquiry (a Kripke tree; circular reasoning excluded), a profile of dialogue, the eristic subtypes, and a shift point.
- **The two tables in circulation come from Walton's other works, through A20:**
  - **The grid** (§2.2, Walton & Krabbe 1995): it *derives* the six from two factors. It is the closest thing to a definitive matrix of the main types.
  - **The descriptive table** (§2.3, Walton 1997): it *describes* each type. The lists vary between publications: the 1995 grid and the 1998 book have six main types, and the 1997 table has eight. This is not a change of mind. Walton had classed debate as mixed persuasion and eristic in 1982 and 1989 (ND p. 223), and still listed it as a type in 1997.
  - **A20 adds a third matrix of its own,** for mathematics (§2.3).
- **Later lists vary again.** For example, later work adds a "discovery" dialogue, after McBurney and Parsons. §2.7 places these later types, and the proposals for the grid's empty cells.
- **WAG's working definition is therefore:**
  - the six main types of ND p. 31, placed by the grid;
  - described from ND (§4–5);
  - with the other labels treated as in §2.4, as subtypes, stances, goals or mixtures.
- **Is the list closed?**
  - **ND** handles everything beyond the six as a subtype or a mixture (ch. 9). It offers its list to orient the reader, and says neither that the six are exhaustive nor that they are not.
  - **A20** says the list is not meant to be exhaustive, and that types may be subdivided or combined, citing ND p. 31. The subtypes are on that page; combining is ND chs. 8–9; "not exhaustive" is A20's own reading.
  - **For WAG:**
    - **Initial implementation scope:** the six selected main types. This was WAG's design choice, not a claim that the literature is exhaustive. Recognition in the literature, inclusion in a plan and executable support are separate statuses; see discovery and adjudication below.
    - **Subtypes:** an open list.
    - **Mixtures:** "mixed" is recorded as several typed segments, not as a seventh type.

### 2.7 The grid's dimensions, the empty cells, and later types

Proposals to fill the grid's three empty cells are only as good as their reading of its two dimensions. One such analysis is reviewed in [part 11](review-2026-10-15-part11.md).

**What the dimensions measure.**
- **The rows are three kinds of change, not three degrees of one goal.**
  - **A stable agreement** changes what the parties *accept as true*. In persuasion a commitment is an opinion (p. 108).
  - **A practical settlement** changes what they will *do*. In negotiation and deliberation, commitment is to a course of action (p. 108).
  - **A provisional accommodation** changes how they *stand toward each other*. A quarrel ends with the relationship strengthened or broken (p. 186).
  - **The same grouping elsewhere.** Cohen, Salas and Riedel (2002) group the six types the same way, as belief-, action- and affect-oriented. This is confirmed from search summaries of their report; we could not open the report itself.
- **The columns are three states of knowledge and opposition:**
  - **Conflict:** the parties hold opposed commitments.
  - **Open problem:** no one holds prior commitments; the not-knowing is shared, and symmetric.
  - **An unsatisfactory spread of information:** one side knows what the other does not; asymmetric.

  A20 explains the empty cells on this reading.
- **One label is loose.** Information-seeking does not aim at *agreement* between the parties; it aims to transfer information (p. 126; A20 Table 2). Its "stable resolution" is the questioner's lack being remedied.
- **The grid classifies by the dialogue's collective goal.** Under that definition its empty cells are principled: a goal that only one party pursues does not make a dialogue type.
- **The grid omits other dimensions that also separate the types:**
  - whether the roles are symmetric;
  - whether the parties cooperate;
  - whether retraction is allowed, and who must prove what (§4);
  - whether a third party is the audience or the judge: a debate, a trial, Kialo's readers, WAG's moderator.
- **The dimensions narrow the type; they do not decide it.** A conflict about what to do is a negotiation when it is over interests. It is a hybrid of persuasion and deliberation when it is over basic goals or values (ch. 6 note 1).

**Candidates for the empty cells.**

| Cell: aim × situation | Candidate | Source and status | In WAG |
|---|---|---|---|
| Action × asymmetric | **Advice-solicitation**, including expert consultation: seeking advice in order to act | **ND's own subtype of information-seeking** (pp. 31–2). The grid leaves the cell empty because the decision belongs to the advice-seeker, not to the dialogue. It is information-seeking that serves the seeker's deliberation, and ND says deliberation is often joined to information-seeking (pp. 163–4). Read by aim, the cell is filled. | Part of D2d. Annotate as information-seeking, subtype advice-solicitation, aim: action. |
| Relationship × open problem | **Team forming, mutual identification, bonding** | Attributed to Cohen, Salas and Riedel (2002) by the analysis in part 11; we could not confirm the labels. Under the grid's definitions the cell is incoherent: with no prior commitments, there is nothing to accommodate (A20). Read by aim, it is talk whose aim is the relationship itself, among people who are not in conflict. It is often not argumentation. | No game. Annotated by its dimensions; a candidate type if it recurs. |
| Relationship × asymmetric | **Exhortation, seduction, conversion** | Same attribution, also unconfirmed. These overlap what ND treats as persuasion or negotiation carried by emotional appeals: advertisements and infomercials (pp. 122–5, 206–14). Conversion changes belief, which is persuasion's aim. | No game. Annotated by its dimensions. |
| — | "Relationship management under information asymmetry" | The analysis's own label; not published | Not adopted |

**Types described beyond ND's initial six.** Targeted passages on discovery and adjudication were checked on 2026-11-23 (§10). Recognition in those sources does not mean WAG implements their protocols.

| Type | What it is | Source | In ND's terms | In WAG |
|---|---|---|---|---|
| **Discovery** | Finding a hypothesis or question not fixed at the outset | McBurney & Parsons 2001; Walton 2010 | ND discusses discovery as an inquiry stage (pp. 97–9); the later works specify a distinct dialogue model | Literature-described; not playable. Annotation can retain a sourced discovery hypothesis without silently relabelling it inquiry. |
| **Examination** | Questioning someone to test what they know, often an expert | Walton 2006; Dunne, Doutre & Bench-Capon 2005 | Peirastic and exetastic dialogue: persuasion embedded in expert consultation (pp. 145–8) | The expert-opinion critical questions, in D2d |
| **Adjudication** | A neutral third party rules on competing claims | Prakken 2008 | Close to the trial (pp. 232–5); Gordon's Pleadings Game (p. 277) | Literature-described; not playable as Prakken's protocol. The moderator can approve moves, set weights and decide statements; it lacks the model's argument/decision phases, burden rulings and reasoned decision procedure. |

**What WAG does with this.**
- **The six main types remain the initial implementation scope.** They are planned types, not six already playable protocols. Discovery and adjudication have literature-described status; this adds no executor or schedule change.
- **Annotation records the dimensions as well as the type** (§9.3):
  - the aim: belief, action or relationship;
  - the situation: conflict, open problem, or asymmetric information;
  - any third party: none, audience or adjudicator.

  Separate judgements are easier to agree on, and to measure, than one label. A dialogue in an empty cell is recorded as it is, not forced into a type. A shift shows as a change of aim or situation.
- **A newly proposed type needs evidence, as a new scheme does.** Suppose dialogues recur in one empty cell, or in one pattern no recognized type covers: at least three dialogues from at least two sources. A person then reviews them as a candidate type. This threshold is the Track D policy, not D047's separate threshold for schemes, questions and links; literature-described types need not be rediscovered to have their source status recorded.
- **Example: a Kialo discussion.**
  - **Aim:** belief. Readers are asked to accept a practical thesis, and nothing is decided.
  - **Situation:** conflict.
  - **Third party:** an audience.
  - **Type:** persuasion about action (p. 229).

  Recorded this way, the confusion with deliberation that parts 8–10 corrected cannot arise.

## 3. Concepts every type shares

| Concept | What it is | ND |
|---|---|---|
| **Initial situation** | What every dialogue starts from (p. 248). ND gives it type by type: a conflict of opinions (p. 63), a set of goods both sides want (p. 101), information one party lacks (p. 126), a need to act (p. 151), unspoken grievances (p. 184). "An open problem", for inquiry, is the grid's term (§2.2). | pp. 63, 101, 126, 151, 184, 248 |
| **Issue** | What the dialogue is about. In persuasion, a pair of opposed propositions. | p. 38 |
| **Collective and individual goals** | What the dialogue as a whole aims at, and what each party aims at. The two can differ: in a persuasion dialogue each party wants to convince the other, while the dialogue as a whole tests the strength of the arguments on both sides. | pp. 30, 37–8; A20 Table 2 |
| **Obligations** | Duties that follow from the goals. When a dialogue aims at proof, the chief obligation is the burden of proof. | pp. 30–1 |
| **Burden of proof** | A weight of presumption, set (ideally) at the opening so that the dialogue can end in reasonable time. Globally, each party must prove its thesis. Locally, whoever asserts must back the assertion when challenged. | pp. 30–1, 250–1 |
| **Commitment store** | Each party's set of propositions, after Hamblin. Speech acts add to it and take from it; asserting adds. | pp. 31, 40 |
| **Assertions and concessions** | Assertions carry a duty to defend them if asked. Concessions are accepted for the sake of argument, a weaker commitment. | pp. 54–5 (Walton & Krabbe 1995, via ND) |
| **Light side and dark side** | Commitments on record, and commitments a party holds without having stated them, possibly without knowing it. Enthymemes rest on the dark side, and a good persuasion dialogue brings it to light. | pp. 51–5, 57–62 |
| **Retraction** | Taking a commitment back. Fairly free in persuasion, with limits. In inquiry the aim is to minimise it, ideally to eliminate it; retraction there is a very serious step. | pp. 45–6, 70 |
| **Stages** | Every type has four stages: opening, confrontation, argumentation, closing (p. 257). The critical discussion lists them as confrontation, opening, argumentation, conclusion (p. 47). Some types also have stages of their own: inquiry (p. 33), deliberation (pp. 161–3), the quarrel (pp. 183–6). | pp. 33, 47, 161–3, 183–6, 257 |
| **Dialectical relevance** | A move is relevant if it serves the dialogue's goal at its stage. *Globally*, it helps settle the dialogue's issue; *locally*, it fits the move next to it, as an answer fits its question (pp. 34–5). In persuasion, *probative* relevance: usable to prove the thesis or cast doubt on it (p. 64). *Topical* relevance, being about the same subject, is a different, semantic notion: a move can be topically relevant and still dialectically irrelevant (pp. 64, 252–3). | pp. 34–5, 63–6, 252–5 |
| **Profile of dialogue** | A short, normative sequence of moves and replies. A real exchange is judged against it, for example a loaded question and the replies open to it. | pp. 64, 96, 138–42 |
| **Evidential priority** | The premises must be more secure than the conclusion they support. Required in inquiry. | pp. 77–8, 246–7, 250 |
| **Dialectical shift** | A change from one type to another during a conversation, licit or illicit | ch. 8 |
| **Speech event** | The rules an institution adds to a type: a trial, Question Period, a sales meeting | p. 225 |
| **Fallacy and blunder** | A fallacy is a technique misused to block the dialogue's goal, usually as a tactic. A blunder is an error without that tactical character. | pp. 257–61, 273 |

## 4. The six types at a glance

**What each type starts from and aims at.** The first four columns are from ND's own descriptions (ch. 1 §9 and chs. 2–7). The benefit column is Walton 1997's (A20 Table 2): the benefits a dialogue of that type can bring.

| Type | Initial situation | Collective goal | Each party's goal | Side benefit |
|---|---|---|---|---|
| **Persuasion** | A conflict of opinions | Test the strength of the arguments on both sides (p. 37). Only the critical discussion must also resolve the conflict (p. 48). | Persuade the other | Both understand the positions better (the maieutic function) |
| **Inquiry** | A proposition not yet proven or disproven | Prove or disprove a proposition, or show that it cannot be settled yet | Contribute findings | Knowledge |
| **Negotiation** | A conflict of interests over goods or services | A deal both can accept | Get as much as possible of what one values | Harmony |
| **Information-seeking** | One party lacks information the other has | Transfer the information | Obtain it (questioner); give it (answerer) | Help with the questioner's task |
| **Deliberation** | A practical problem: a need to act | Agree on a course of action | Promote one's goals; find the prudent course | Clearer priorities |
| **Eristic (quarrel)** | Unspoken grievances; a personal conflict | Bring the deeper conflict into the open | Hit out at the other, and humiliate them if possible | Emotions released (catharsis) |

**How each type runs.**

| Type | Roles | Attitude | Commitments and retraction | What each side owes | How it closes | Typical schemes |
|---|---|---|---|---|---|---|
| **Persuasion** | Proponent and respondent. Symmetric in a dispute. | Adversarial, within rules; open to being convinced | Allowed, with limits | Both sides must prove in a *dispute*. Only the proponent must prove when the other merely doubts. | One side gives up its thesis or its doubt. Or it ends unresolved, which still has maieutic value. | Any; the premises come from the other's commitments |
| **Inquiry** | Fellow investigators | Cooperative | Minimised, ideally none: build only on what is established | A high standard of proof; evidential priority | Proven, disproven, or shown not provable now; the results are published | Evidence and testing; abduction while discovering; expert testimony; cause and effect |
| **Negotiation** | Bargainers, often with a mediator | Self-interested, within limits | Concessions are bargaining chips; commitments are pledges | A duty to respond: an unanswered attack counts as conceded, an ignored offer as rejected (Donohue) | A deal, or a deadlock | Practical reasoning about interests; offers, concessions, promises, threats |
| **Information-seeking** | Questioner and answerer: asymmetric | Cooperative: the answerer is presumed willing | A direct answer commits the answerer to the question's presuppositions | The answerer gives honest, helpful answers. The questioner asks clear questions and persists. | The information is obtained, or is shown to be unavailable | Position to know, expert opinion, witness testimony |
| **Deliberation** | Co-deliberators: symmetric | Cooperative, with shared goals | Allowed: closing is tentative, and deliberation reopens when the facts change | Caution (tutiorism) where harm is possible | A course of action is chosen, often under time pressure | Practical reasoning, consequences, values, the dilemma, slippery slope |
| **Eristic** | Antagonists | Closed: neither side will admit defeat | Hardly arises | Few, but some: the parties must take turns (pp. 181, 196) | The parties make up and the relationship is strengthened, or it breaks apart (p. 186) | Ad hominem, above all "you too" (tu quoque); straw man |

## 5. Each type

### 5.1 Persuasion (ND ch. 2, pp. 37–68)

- **The issue.** A conflict of opinions between a proponent and a respondent. It comes in two forms (p. 38):
  - **A dispute:** each side holds a thesis, one the opposite of the other, and each must prove its own.
  - **The simpler case:** one side holds a thesis, and the other only doubts it. Only the proponent bears a burden.
- **Four minimal rules** for an argument to count (p. 43), in our words:
  1. Its premises are propositions the respondent is committed to.
  2. Each step is correct by an argumentation scheme.
  3. The chain ends in the proponent's thesis.
  4. Only arguments meeting rules 1–3 count towards the proponent's goal.
- **Retraction.** It is fairly free, but not unlimited (pp. 45–6). Example of a limit: a respondent who sees where a line of argument leads may not simply drop the conclusion while keeping the premises that imply it.
- **The critical discussion** (after van Eemeren & Grootendorst; pp. 46–9):
  - It has ten rules and four stages: confrontation, opening, argumentation, conclusion.
  - It succeeds when the conflict is resolved: one party withdraws its standpoint, or the other withdraws its doubt.
  - The four minimal rules above correspond to five of its ten rules (its rules 1, 3, 4, 7 and 9); the other five are additions.
  - **The fundamental difference is resolution** (p. 48). A critical discussion succeeds only if the conflict is resolved: a party that has failed to defend its thesis by the closing stage must give it up. A persuasion dialogue in general can succeed through its maieutic function alone.
- **Permissive and rigorous persuasion dialogue** (Walton & Krabbe 1995, via ND pp. 53–7):

  | | Permissive (PPD) | Rigorous (RPD) |
  |---|---|---|
  | Moves | A lot of latitude in what parties assert, concede, retract or ask | Tightly regulated |
  | Commitments | Assertions, concessions and dark-side commitments | Light side only |
  | What matters most | How positions evolve | Win or lose |

  An RPD can be embedded in a PPD, to settle a point sharply and then return.
- **The maieutic function** (pp. 57–9). A persuasion dialogue can be worthwhile even when unresolved, because it brings dark-side commitments to light: each side comes to understand its own position and the other's.
- **Enthymemes** (pp. 60–3). An unstated premise is attributed by the arguer's commitments, dark side included, not by whatever premise would make the argument valid; ND rejects that gap-filling (p. 61). After Walton & Krabbe 1995, the attribution becomes conditional: it holds if the arguer would accept the premise when pressed to state their commitments exactly, as in a rigorous dialogue embedded in a permissive one (p. 62).
- **Relevance** (pp. 63–6):
  - *Probative* relevance: a proposition is relevant only if it can serve to prove the other proposition, or to cast doubt on it, by the schemes proper to the type (p. 64).
  - *Premissary* relevance (Blair, via ND).
  - Seven factors, listed on pp. 65–6, decide whether a move is relevant.
- **Circular reasoning** is sometimes fallacious here, but more tolerable than in inquiry (p. 76).

### 5.2 Inquiry (ND ch. 3, pp. 69–99)

- **The goal** (p. 70): prove that a proposition is true or false, or show that the evidence cannot yet settle it.
- **Cumulative** (pp. 70–5):
  - **Retraction minimised, ideally eliminated:** what is established is meant to stay established. Retraction still happens, but it is a very serious step (pp. 70, 84). This is a key contrast with persuasion.
  - **Premises firmly established** before anything is built on them.
  - **No circular reasoning.** ND models the inquiry as a Kripke tree of growing knowledge.
- **Three stages** (p. 33):
  1. collect the data;
  2. analyse it and draw what can be proved;
  3. present the results to a wider audience.

  The order in which results are found is not the order in which they are presented. Aristotle's demonstration may correspond most closely to the presentation (p. 33).
- **Relevance depends on the stage** (pp. 97–8):
  - **Discovery:** guessing and abduction are proper while hypotheses are formed.
  - **Argumentation:** only established premises count.
- **Subtypes** (pp. 76–94):
  - scientific inquiry;
  - public inquiry, which relies on expert testimony (for example an air disaster);
  - everyday, common-sense inquiry.
- **Argument and explanation** are different moves (pp. 85–7).

### 5.3 Negotiation (ND ch. 4, pp. 100–25)

- **The situation and the method** (pp. 100–2):
  - **Situation:** goods, services or other things both parties want, with different priorities.
  - **Method:** bargaining. Each side trades away what matters less to it for what matters more, and both expect to give something up.
  - **Principled negotiation** (Fisher & Ury, via ND) aims at a "wise" agreement. ND finds that standard too high, because it brings in goals from outside negotiation (p. 102).
- **Four subtypes** (Walton & McKersie 1965, via ND p. 103):

  | Subtype | What it is |
  |---|---|
  | Distributive | A zero-sum split |
  | Integrative | The interests can be partly combined |
  | Attitudinal structuring | About the relationship: trust, respect |
  | Intra-organizational | Members of one side align before facing the other |

  Pure distributive bargaining is an idealisation: most real cases are partly integrative (p. 103).
- **Commitment** (pp. 106–9):
  - A party's real *interests* resemble dark-side commitments; its stated *positions* resemble light-side ones (p. 107).
  - Concessions are traded as bargaining chips.
- **Donohue's rules for distributive bargaining** (via ND p. 109) are turn-taking rules and commitment rules at once:
  - An attack left unanswered may be taken as conceded.
  - An offer that is ignored may be taken as rejected.
- **Threats** (pp. 113–6):
  - **In negotiation:** they are part of normal bargaining, the indirect ones especially.
  - **In persuasion:** the same threat is an *ad baculum* fallacy, because it closes off the free exchange the dialogue needs (pp. 262–3).
- **Shifts from negotiation** (pp. 116–21):
  - **The cement case** (from Fisher & Ury). Bargaining over how deep a foundation must be turns to asking for objective standards. This is a shift to information-seeking that serves the negotiation.
  - **Deadlock** (pp. 119–21) has three ways out in ND:
    - a shift, such as the cement case's, though at times no shift is needed or wanted;
    - Fisher & Ury's neutral third party who decides, which may not satisfy either side's real commitments;
    - ND's own preference: each side looks inward, refines its commitments and priorities, and compromises.
- **Bias.** The *bias* form of ad hominem accuses the other party of covertly negotiating for its own interests while claiming to discuss: an alleged illicit shift (pp. 121–2).
- **Advertising** (pp. 122–5). A commercial advertisement is like one phase of a negotiation, an offer; an advocacy advertisement is an argument in persuasion. ND leaves the classification an open question (§2.4).

### 5.4 Information-seeking (ND ch. 5, pp. 126–50)

- **The situation** (pp. 126–7). One party has, or seems to have, information the other wants.
  - The roles are **asymmetric**: one asks, the other answers.
  - There are two presumptions: the answerer is willing to answer, and the questioner wants the information enough to persist.
- **Subtypes:**
  - the interview (p. 130);
  - searching a database (p. 132);
  - asking someone in a position to know (p. 134);
  - expert consultation (p. 143);
  - teaching (pp. 235–7);
  - oracular (A20).
- **Questions** (pp. 136–42):
  - **Kinds of question** are classified on pp. 136–9.
  - **Presupposition, in ND's pragmatic sense:** a proposition the respondent becomes committed to by giving *any* direct answer (p. 140).
  - **Direct and indirect answers:** a direct answer gives exactly what was asked; an indirect answer gives part of it.
  - **The fallacy of many questions:** every direct answer concedes something damaging, so the respondent's proper reply is to challenge the question itself. Whether it is a fallacy depends on the context: if the respondent has already conceded the presupposition, the same question is legitimate (pp. 138–40, 264, 273).
- **Expert consultation** (pp. 143–5):
  - **The expert's duty:** the best advice, in clear language, with its limits admitted (p. 32).
  - **The seeker's duty:** clear, specific questions.
  - **What makes an expert:** five marks, after P. E. Johnson 1983 (via ND p. 143).
- **Peirastic and exetastic arguments** (pp. 145–7). Probing and examining an expert's opinion is a short persuasion dialogue inside the consultation, as in cross-examination.

### 5.5 Deliberation (ND ch. 6, pp. 151–77)

- **The situation** (pp. 151–2). A practical problem: the need to act, or to decide not to.
  - **Its question** is "how": how can we do this, how should we proceed.
  - **The basic case:** two parties reasoning together, in symmetric roles.
  - **Alone:** one person deliberating plays both sides, with a devil's advocate (p. 152).
  - **The typical setting:** a town hall meeting. Citizens propose solutions, split into factions behind them, and aim to agree on one they will carry out together (p. 151).
  - **Choosing between two:** in many cases two courses of action conflict and one must be chosen (p. 151).
- **Practical reasoning** (pp. 153–7). The full inference has five premises:
  1. a goal;
  2. the alternative means to it: at least one of them necessary, or each of them sufficient (two schemas);
  3. the one selected;
  4. that nothing prevents it;
  5. that the goal is worth its side effects.

  A short form (goal, necessary means, so do it) faces a set of critical questions. Arguments from consequences (pp. 157–60) and the dilemma (pp. 160–1) are the other characteristic moves.
- **Stages** (pp. 161–3):
  - **Opening:** the parties agree to deliberate on the problem.
  - **Argumentation:** each side argues for its recommendation and questions the other's. In the simplest case this reduces to one side for and one side against a proposed course of action (p. 162 and its note 4, "at least in the simplest type of case").
  - **Closing:** usually set by time and practical limits, and tentative. Deliberation can reopen when the situation changes.
- **Burden of proof.** ND contrasts two kinds of caution (p. 163):
  - **Science** waits for proof before accepting a result.
  - **Deliberation** errs on the side of safety where harm is possible, even unproven (*tutiorism*).
- **Eleven dynamic aspects** of practical reasoning (pp. 164–6). Examples:
  - setting goals, which in the simplest case stay fixed;
  - feedback;
  - plasticity, the flexibility to switch means and retract commitments when a line of action runs into trouble;
  - goals that may be modified as deliberation proceeds;
  - criticism.
- **Public deliberation** (pp. 169–73). The town hall meeting, and Yankelovich's stages of public judgment (via ND p. 171).
- **Mixed with persuasion** (ch. 6 note 1). Deliberation where the parties' *basic goals conflict* is a hybrid of persuasion and deliberation.
- **Shifts into deliberation:**
  - **Information-seeking is often joined to deliberation.** The means premise rests on facts, so deliberation often calls for it (pp. 163–4).
  - **Ad consequentiam.** Arguing that a thesis is false because accepting it would have bad consequences is a shift from a dispute about truth into deliberation, and illicit there (p. 176).

### 5.6 Eristic (ND ch. 7, pp. 178–97)

- **The quarrel is the paradigm** (pp. 33–4, 178–86).
  - **How it starts:** it grows from grievances that politeness kept unspoken (p. 184). A trivial incident sets it off, and it erupts rather than being agreed on (pp. 183–5).
  - **Each party's aim:** to hit out at the other.
  - **What it can do for both:** release emotion (catharsis), and sometimes strengthen the relationship afterwards.
- **A closed attitude** (pp. 186–7). Neither side will admit defeat or change its view whatever the evidence.
- **No characteristic profile** (p. 193). A quarrel skips from topic to topic. Its only recurrent pattern is alternating personal attacks.
- **Subtypes** (pp. 194–6, Figure 7.1):

  | Subtype | What it is |
  |---|---|
  | Natural quarrel | Spontaneous |
  | Staged quarrel | A calculated tactic by one side |
  | Group quarrel | Several people; partly staged, partly natural |
  | Sophistical dialogue | Cleverness displayed to onlookers, to make the opponent look inept |

- **Five identifying characteristics** (p. 196), in our words:
  1. personal attack that blames the other for past acts with bad consequences (repeated or sudden ad hominem);
  2. a closed attitude that refuses defeat;
  3. straw man;
  4. irrelevance that jumps between topics, though short exchanges still connect;
  5. in some subtypes, duplicity: a quarrel pretending to be something else.
- **Why it matters.** A quarrel is of little interest as a model of good reasoning. Its importance is as the place that illicit shifts lead to: sliding from another type into a quarrel is one of the clearest signs that a fallacy has occurred (pp. 34, 184).

## 6. Shifts, embeddings and mixed discourse

### 6.1 Kinds of shift (ND ch. 8)

| Distinction | One side | The other side | ND |
|---|---|---|---|
| **What changes** | *External:* the type changes | *Internal:* the type stays. A shift of issue is one kind of internal shift; Walton & Krabbe 1995 classify several. | p. 200 |
| **How it is marked** | *A clean break:* one dialogue closes, another opens | *Sandwiched:* a short dialogue of another type, then back | pp. 198–9 |
| **How fast** | *Sharp* (déplacement) | *Gradual* (glissement) | p. 201 |
| **How the two relate** | *Functionally joined* (embedded): the second helps the first | *Interruption:* unrelated, a pause in the first. Or, worst, *displacement:* the second takes over and blocks the first's goals. | pp. 200–1, 215–6 |
| **Overlap** | | *Mixed:* two types over the same stretch | p. 201 |

### 6.2 Licit or illicit

A shift is judged afterwards, by the first dialogue's goals and standards (pp. 201, 216). The questions to ask:
1. What was the original type, and what is the new one? Where in the profile of dialogue did the shift happen? A gradual shift is a stretch, not a point (p. 215).
2. Does the new dialogue support the original goals, or at least let them move forward? Or does it block them? (p. 201)
3. Did both parties agree to the shift, or was it unilateral, even forced? (pp. 201, 216)
4. Was it announced properly, or concealed? A shift that one party conceals, as a tactic against the other, is the illicit kind that fallacies are made of (p. 216). For example, an infomercial looks like a talk show or a news item while it sells (pp. 206–12). The judgment looks back to the type the parties were supposed to be in, as the opening format or their agreement shows (pp. 205, 214–5). In many cases the shift is far less visible than in an infomercial, and short excerpts lack the context to judge it (pp. 216–7).

**Two rules of thumb from ND:**
- **Relevance can carry across a shift that is functionally joined, not across an interruption** (pp. 200–1):
  - In the cement case, the facts found matter to the bargaining.
  - In the bicycle-path case, the choice of road has nothing to do with the argument about houses.
- **A shift into a quarrel is always a danger, and often illicit** (p. 202).

### 6.3 Examples from ND

| From → to | Case | Verdict | ND |
|---|---|---|---|
| Persuasion → deliberation | Two cyclists argue about houses against condominiums, stop to choose a road, then resume | Licit; an interruption | pp. 199–200 |
| Negotiation → information-seeking | The cement case: haggling over the depth of a foundation turns to objective safety standards | Licit; functionally joined | pp. 116–8 |
| Negotiation → critical discussion | Divorce mediation: bargaining over custody turns to who can best look after the child | Licit; mediators encourage it | p. 202 |
| Negotiation → quarrel | A 1989 airline strike: the dispute turns into attacks on the chief executive's character | Illicit | p. 202 |
| Mediation → quarrel | Custody disputes sliding into mutual blame (Jacobs & Jackson, via ND) | Illicit; gradual | p. 201 |
| Information-seeking → persuasion | An interviewer provokes the interviewee; an expert's opinion is probed (peirastic) | Licit; probing an expert is not only licit but highly constructive | pp. 132, 145–8, 199, 204 |
| Critical discussion → deliberation | Questioning a historical thesis is discouraged because it would comfort the enemy (ad consequentiam) | Illicit | pp. 176–7 |
| Discussion → negotiation, alleged | The bias ad hominem: "they are only arguing for their own interests" | The charge is that the shift is illicit | pp. 121–2 |
| Information or entertainment → sales | Infomercials, magazine-style catalogues, sponsored school videos | Illicit when concealed | pp. 206–14 |
| Trial → negotiation | Plea bargaining, an alternative to the trial | No verdict in ND; agreed by both sides, so licit by the test of §6.2 | pp. 234–5 |

### 6.4 Mixed discourse (ND ch. 9)

- **Question Period** in the Canadian House of Commons mixes five models: information-seeking, action-producing, eristic, critical discussion and negotiation (p. 223). What it is supposed to be (asking for information, pressing for action) differs from what it mostly is (adversarial, often quarrelsome).
- **Political debate** is persuasion mixed with eristic, and usually with negotiation, with deliberation and information-seeking embedded in it (pp. 206, 223–4). A debate on a bill is supposed to be persuasion, or deliberation insofar as a decision to act is involved (p. 224). An argument in it can only be judged conditionally (pp. 224–5):
  - fallacious *if* the exchange is taken as a critical discussion;
  - the speaker may answer that the debate is partly eristic, partisan by design.
- **The speech event** adds an institution's own rules to the mixture (p. 225).
- **Sales talk** moves through phases (pp. 227–32): questions about the products, the seller's questions about the buyer's needs, then negotiation on price.
- **A legal trial** (pp. 232–5) resembles persuasion: the prosecution must prove guilt, and the defence need only raise doubt. But it has its own rules of evidence and procedure, and no exact one-to-one match with persuasion (p. 234). Within it:
  - expert testimony, a subjoined expert consultation;
  - impeachment, which discredits a witness: a legitimate ad hominem, within limits (pp. 233–4);
  - an appeal to pity, proper at sentencing but not before guilt is decided (p. 234).

  Plea bargaining is an alternative to the trial: a shift to negotiation (pp. 234–5).
- **Teaching** (pp. 235–7) is information-seeking with examining subdialogues.

## 7. Arguments whose standing depends on the type

This is ND's pragmatic view of fallacy in practice. The scheme ids are those of `walton.yml` ([`scheme-registry`](scheme-registry/README.md)). This table is the source the catalogue's "proper in" field will be drafted from ([plan §2](plan.md#2-phase-1-the-aligned-catalogue)).

| Argument | Proper in | Suspect or fallacious in | Why | ND | `walton.yml` |
|---|---|---|---|---|---|
| Threat; appeal to force (ad baculum) | Negotiation, indirect threats especially | Persuasion, critical discussion | It closes off the free exchange those types need | pp. 23, 113–6, 262–3 | `threat`, `ad_baculum` |
| Appeal to fear or danger | Our extrapolation, not ND's statement: deliberation, where caution about possible harm is a principle even when the danger is uncertain (tutiorism, p. 163) | Critical discussion: threatening, or appealing to force or to fear, breaks its rules (pp. 262–3) | ND leaves open whether such appeals are a kind of ad baculum | pp. 163, 262–3 | `fear`, `danger` |
| Ad hominem: abusive or ethotic | The impeachment of a witness at trial; a critical discussion, where it can be reasonable; the quarrel, whose goal it suits | Scientific inquiry, where facts can be established; a critical discussion that it turns into a quarrel | Relevance turns on the type, and on whether credibility is at issue | pp. 193, 196, 233, 261–2, 266, 270 | `ad_hominem`, `ethotic1`, `ethotic2` |
| Circumstantial ad hominem; inconsistent commitment | Persuasion; also negotiation, where arguing from the other's commitments is central and generally not fallacious (p. 121) | When the alleged commitment is not really in the arguer's commitment set (p. 247) | It depends on a commitment store | pp. 121, 247, 266–7 | `circumstantial_ad_hominem`, `inconsistent_commitment`, `pragmatic_inconsistency` |
| Bias ad hominem | Any type, when the other party really is negotiating covertly | Persuasion, when the charge is unfounded | It alleges a hidden shift to negotiation | pp. 121–2 | `bias`, `bias_ad_hominem` |
| Expert opinion (ad verecundiam) | Expert consultation; public inquiries, which rely on expert testimony; as evidence in persuasion and deliberation | Where objective evidence is available and required, as in scientific inquiry; when used to stop critical questions | Presumptive: fit where knowledge is lacking and a position must be taken | pp. 32–3, 143–7, 265–8 | `expert_opinion` |
| Argument from ignorance | Deliberation, where one must act without full knowledge; persuasion on political and moral issues, where facts do not settle the dispute; under a set burden of proof | Inquiry, where the lack of disproof is not proof | Presumptive, and tied to the burden of proof | pp. 267, 270 | `ignorance`, `epistemic_ignorance` |
| Argument from consequences | Deliberation | A dispute about whether something is true (ad consequentiam) | It answers "what should we do?", not "is it so?" | pp. 157–60, 176 | `positive_consequences`, `negative_consequences` |
| Circular reasoning | Sometimes tolerable in persuasion | Always excluded in inquiry | Inquiry is cumulative and needs evidential priority | pp. 74–6, 258 | — |
| Loaded or many questions | When the presupposition is already the respondent's commitment, as in cross-examining someone who has admitted it (p. 264) | Information-seeking and persuasion, when a direct answer traps the respondent | Presuppositions become commitments | pp. 140–2, 221, 264 | — |
| Popular opinion; pity (ad populum, ad misericordiam) | Not wrong in principle. Appealing to popular opinion is normal in democratic politics (p. 22). Pity can justify an appeal for donations to medical research (p. 22), and is proper at a trial's sentencing stage (p. 234). `walton.yml` has a deliberation variant of popular opinion (`deliberation_ad_populum`). | Where emotion disguises the lack of good premises; pity before guilt is decided | Emotional appeals, judged by the type and the stage | pp. 21–2, 123, 234, 248, 283 (ch. 9 n. 9) | `popular_opinion` and its variants, `help`, `distress` |
| Straw man | — | Everywhere a fair account of the other's position matters; characteristic of quarrels | It misrepresents the other's commitments | pp. 27, 193, 196, 272 | — |
| Leaving out evidence for the other side ("suppressed evidence") | Persuasion and advocacy, such as a sales pitch: neither side must argue the other's case | Expert consultation clearly owes completeness (p. 231); inquiry and information-seeking may (p. 232) | The duty to present all the evidence depends on the type | pp. 230–2 | — |

## 8. Recognising the type in real text

### 8.1 Walton's questions (ND pp. 249–50)

Step II of ND's four-step method of evaluation is the identification procedure. In our words:
1. What type of dialogue is it? Persuasion, quarrel, inquiry, negotiation, information-seeking, deliberation, or a mixture?
2. What are its goals, and how do they decide what is relevant?
3. What is the issue, the global conclusion at stake?
4. Has the dialogue shifted? Is each shift licit?
5. Must the premises be more secure than the conclusion (evidential priority)?
6. What are each party's commitments, and how have they changed?

The other steps of the method are:
- **Step I:** identify the argument itself: conclusion, premises, missing premises, ambiguity, presuppositions.
- **Step III:** the burden of proof.
- **Step IV:** twelve kinds of criticism to evaluate, from attacks on the person to questionable causal arguments (pp. 249–51).

### 8.2 What decides relevance in a given case (ND pp. 254–5)

ND names six factors. Annotation should record each, because they are the evidence for the type and for any fallacy charge:

| Factor | What to record |
|---|---|
| 1. The type of dialogue | The type, and subtype if known |
| 2. The stage | Opening, confrontation, argumentation, closing, or the type's own stages |
| 3. The goal | The collective goal and the issue |
| 4. The type of argument | The scheme and its critical questions: what WAG already annotates |
| 5. What came before | The commitments made so far, and earlier moves |
| 6. The institutional setting | The speech event: Kialo, a parliament, a court, a sale |

### 8.3 Cues

These cues are our drafts, made from ND's descriptions. They are hypotheses to test against annotated data, not rules.

| Type | Cues in the text |
|---|---|
| **Persuasion** | A thesis, and its denial or doubt. "Because" and "but". Appeals to what the other side has granted. Concessions ("granted, but…"). |
| **Inquiry** | A question to settle together. Data, methods, sources. Hypotheses tested. Reluctance to build on unverified premises. A write-up of results. |
| **Negotiation** | Offers and counter-offers. Conditionals of exchange ("if you…, we will…"). Prices, terms, interests. Promises and threats. Deadlines. "Deal". |
| **Information-seeking** | One side asks and the other answers. Unequal knowledge. Follow-up questions. Answers judged by accuracy, not by who wins. |
| **Deliberation** | "What should we do?", "How can we…?". Proposals. Goals, means, costs and side effects. A shared stake in the outcome. A decision that is deferred or revisited. |
| **Eristic** | Blame for past acts; "you too". No concession at all. Straw men. Jumping between topics. Insults and heat. A show of argument that masks a quarrel (ND's five characteristics, p. 196). |

### 8.4 Cautions

- **The supposed type and the enacted type can differ.** The setting or the participants' agreement fixes what they are *supposed* to be doing. What they actually *do* can be something else: Question Period is supposed to seek information and press for action, and is largely eristic (p. 223). Record both.
- **Mixtures are normal.** Allow more than one type per segment.
- **Shifts are judged afterwards,** against the type the parties were supposed to be in (pp. 205, 214–5). In many cases the shift is hard to see, and short excerpts lack the context to judge it (pp. 216–7).
- **Cues are evidence, not definitions.** One insult does not make a quarrel; one offer does not make a negotiation.
- **No coding manual or agreement figures.** ND gives neither, so reliability is ours to measure.

## 9. What this means for WAG

### 9.1 WAG today, against ND

| ND | WAG today |
|---|---|
| **The dialogue type** | Implicit. `debate` and `solo` provide bounded persuasion-oriented argument play; `inquiry` has two players examine a claim together; a named mode alone does not establish a complete dialogue protocol. The points modes have no assigned literature type. |
| **The modes** | **`debate`** has an asymmetric burden resembling one-sided persuasion: pro bears the burden, and con may merely doubt (p. 38). There is no explicit *dispute* protocol in which both must prove a thesis. **The points modes** have no assigned type. **`solo`** can explore a practical or factual claim, but that topic does not supply deliberation's joint decision procedure or inquiry's proof and revision rules. **`inquiry`** (since E1.0, 2026-11-27: [`e1-evidence.md`](e1-evidence.md)) has inquiry's relation, two fellow investigators with no side and no winner, and its result, the claim proven, disproven or not settled (In, Out or Undecided); not its rules: the game's standard of proof applies, and evidential priority is not checked. |
| **Commitment stores** | None as stores. Every premise of a move is presumed, with a small fixed weight (`PresumptionWeight`, 0.01 by default); the scheme's weight goes to the argument. Since D164 (decided 2026-12-10, built 2026-12-11) the game records who asserted, revealed or conceded each statement (`GameState.Assertions`), which the why and concede moves read; but no player has a store of commitments that moves add to and take from, and a concession accepts its statement for every player, not only for the one who concedes ([`game-rules.md`](game-rules.md) §12). Rule 1 of §5.1 (premises the respondent accepts) is not enforced. |
| **Assertions and concessions; the dark side** | Since D164 (game-rules.md §10 and §11), after Walton & Krabbe 1995 (pp. 137 and 186) and Prakken 2008. **Assert** states a statement with no scheme, presumed by its asserter, for or against a target or on its own; unchallenged, it holds. **Why** challenges another player's assertion: the statement then holds only by an argument for it, which its asserter owes; a challenge is doubt, not a counter-claim. **Concede** accepts another player's assertion. **Reveal** adds a premise that an argument presupposes, as an assumption of it, presumed by whoever reveals it; revealed by a critic, the argument's owner need not defend it, as the holder of a dark-side commitment need not (Walton & Krabbe 1995, pp. 182 and 186). The API, the text protocol (prompt revision 3) and the Kialo replay play these moves; the rule bots and the browser's composer do not offer them. |
| **Retraction** | None by a player: there is no retract move, so a why stays open until an argument answers it or its asker concedes (game-rules.md §10: in Prakken's game a why is also met by retracting what it questions). In `debate`, a losing side that passes concedes (`ConcedeOnPass`). The adapter's `RetractAssumptionsSince` is internal bookkeeping, not a move. |
| **Burden and standard of proof** | On pro in `debate`. Each preset sets a proof standard: preponderance, clear and convincing, beyond reasonable doubt. |
| **Stages** | None. No opening (agreeing the issue and rules), no confrontation, no closing beyond the end conditions. |
| **Schemes and critical questions** | A bounded set is playable through NASCQ: 17 schemes in every game, and 124 more in a game made with the extended schemes, whose questions are generated and not yet verified ([`game-rules.md`](game-rules.md) §9). WAG's formula layer, `walton.yml`, has 156 schemes (counted at change 6 (a), 2026-12-25, when `track_record` went); 15 of them no game plays. The distinction between formula coverage, catalogue status and executable answers is in [the plan](plan.md). This is ND's relevance factor 4. |
| **Shifts and embeddings** | None in the game. In annotation, Kialo roles mark some: `clarification` (information-seeking), `action_amendment` and `alternative_means` (deliberation). |
| **Speech event** | The legal preset adds moderator approval, weights and hard statement decisions. These powers do not by themselves implement an adjudication protocol or establish the caller's authority. |
| **Context presets** | Domain weights and standards, not types. "Policy deliberation" and "Scientific inquiry" were named after types the game does not play. In this round they became "Policy question" and "Scientific question", with descriptions that say so. |
| **Lineage** | Carneades, by Gordon and Walton, continues the computational dialectics that ND ends with (Gordon's Pleadings Game, pp. 277–8). |

### 9.2 Can WAG play every type, and find every type in data?

**These are research and implementation goals.** A complete protocol and reliable recognition have not been established for every type. Each row is detailed, with provisional effort and "done when", in [plan §8](plan.md#8-track-d-dialogue-types).

| Type | Playing it needs | Finding it in data needs | Fit to the current engine |
|---|---|---|---|
| **Persuasion** | Commitment stores, retraction rules, rule 1, a *dispute* variant; then permissive and rigorous variants and the maieutic outcome | Kialo has it in quantity | High: what WAG already plays |
| **Deliberation** | A practical problem and shared goals at the opening; symmetric roles; one proposal (the simplest case), then several; a tentative joint decision; caution where harm is possible | Kialo's practical theses carry deliberation's arguments, but they are persuasion about action (p. 229), not a deliberation; meeting and town-hall transcripts are the real source | High: Carneades issues can have several positions |
| **Inquiry** | The planned first profile is strict cumulative inquiry: one team, established premises, no retraction within that profile, stages and an explicit proven/disproven/open outcome. Revised-premise inquiry needs a separately specified revision policy; ND itself allows serious retractions (§5.2). | Review and replication threads and inquiry reports are candidates; their fit remains to be checked. | Argument evaluation is reusable; shared proof, evidence and revision obligations still need implementation and tests. |
| **Information-seeking** | Asymmetric roles. An answerer seat that holds the knowledge: a person, a document, a model, a database. Questions with presuppositions, direct and indirect answers, challenges to a question. | Question-answer corpora and interviews; the Kialo `clarification` role | Medium: the question move exists, the answerer seat does not |
| **Negotiation** | A new core beside the argument graph: issues with options, private interests, offers, acceptance, deadlock. Arguments about offers (practical reasoning, promises, threats) use the schemes. | Bargaining corpora; mediation transcripts | Low: a new subsystem |
| **Eristic** | **Last of all** (the owner's decision, 2026-10-15). First, a detection exercise: mark where a dialogue slides into a quarrel, and which move did it. Then a playable quarrel, under safeguards (plan §8, D2h): scenario cards with fictional grievances; moves for blame, counter-blame and reconciliation; ending when the grievance is aired or the quarrel is broken off; model seats by default. | Corpora of conversations that derail into personal attack; Question Period transcripts | Medium. The quarrel needs few rules but careful limits. |
| **Shifts and embeddings** | A stack can implement serial nesting. Specify the child's purpose, local commitments, authorized result transfer and contribution to the parent's goal. Agreement to shift is not sufficient for functional embedding; broader composition may need more than a stack. | Segment and shift annotation, including uncertainty | Depends on the supported profiles and composition rules. |

### 9.3 The model to build on (proposed)

**In the game: a protocol layer above the argument engine.** A dialogue type is a protocol:
- the roles;
- the moves allowed, called locutions: assert, concede, retract, challenge, question, answer, argue, propose, offer, accept, reject, promise, threaten, close;
- what each move does to the commitment stores;
- the response duties;
- the stages;
- the end conditions and outcome.

The existing engine is the argument layer for the types that argue. Persuasion is the first protocol written this way. Embedding is a stack of protocols.

**In annotation: four records, keyed like the rest of the data.**

```yaml
dialogue:            # one per discussion or transcript
  setting: kialo     # the speech event: kialo, parliament, court, sale, interview, meeting, chat…
  aim: belief                      # belief, action, relationship: what the dialogue seeks to change (§2.7)
  situation: conflict              # conflict, open_problem (shared), asymmetric_information
  third_party: audience            # none, audience, adjudicator
  type_supposed: persuasion        # what the setting or the parties set up
  type_enacted: [persuasion]       # what happens; more than one if mixed
  subtype: null
  parties:                         # optional (§2.5)
    - role: pro
      advocates: position          # position (a point of view), interest (a stake in the outcome), none
  issue: "Governments should tax meat."
  thesis_kind: practical           # practical, factual, evaluative, classificatory
  initial_situation: conflict_of_opinions
  evidence: "…"                    # why: cues, quoted ids
segment:             # a stretch of turns, or a Kialo subtree
  id: s3
  span: ["13292.40", "13292.55"]
  type: information_seeking
  aim: belief                      # a segment can differ from its dialogue
  situation: asymmetric_information
  relation: embedded               # embedded (functionally joined), interruption, displacement, overlap
shift:               # an event between segments
  from: persuasion
  to: eristic
  at: 13292.41
  kind: external                   # or internal: the same type, e.g. a shift of issue
  pace: gradual                    # or sharp
  agreed: false
  announced: false
  effect: blocks                   # supports, blocks, neutral: judged by the first dialogue's goals
  verdict: illicit                 # licit, illicit, unclear
  with_argument: ad_hominem        # the scheme or move that carried it, if any
move:                # optional, per turn
  locution: offer                  # assert, concede, retract, question, answer, offer, threat, …
  commits: ["…"]                   # what it adds to or removes from a store
```

**A dialogue-type catalogue beside the scheme catalogue.** It has one entry per type and subtype, with:
- the initial situation, goals, roles and rules;
- the commitment and retraction policy, the burden and the stages;
- the outcome;
- the cues;
- the typical schemes, and the moves that are improper in the type;
- the typical shifts;
- examples;
- page references.

Each field is drafted, then verified, like the scheme catalogue.

Two links tie the catalogues together:
- **"Proper in"**, on each scheme entry: the types where the scheme is a legitimate move.
- **The questions of §8.1 and §6.2.** They are to dialogue types what critical questions are to schemes.

### 9.4 Open questions for the owner

1. **The quarrel** (D049): an experimental profile, model seats by default on fictional scenarios, people only by choice, a moderator and plan §8's content limits; synthetic transcripts are labelled. It remains the last playable type.
2. **Negotiation's outcome** (D048): report the profile-specific outcome vector; the implementation still needs the selected profile's concrete measures. The current decisions are in [the register](decisions.yml).
3. **Dark-side commitments for model players:** give each seat a hidden position at the opening, so that the maieutic function can be measured?
4. **Corpora beyond Kialo:** which ones, under which licences ([plan §8](plan.md#8-track-d-dialogue-types), D4).
5. **The dimensions** (§2.7). Recording aim, situation and third party with the type is recommended, and is in the plan's step 0 and D3. It costs three fields per discussion, the same for every Kialo discussion.
6. **The order** (decided 2026-10-15). Schemes, critical questions and the Kialo gold come first. Track D follows the gold, with the quarrel last ([plan §8](plan.md#8-track-d-dialogue-types)).

## 10. Further reading

The original 2026-10-15 reference had not reviewed these directly. Read the relevant protocols before implementing them. A targeted 2026-11-23 source check examined the supplied editions below; this does not attest that every page or every reference in the original document has been human-verified:

- Walton & Krabbe, *Commitment in Dialogue* (1995), printed pp. 23–25, 66–67 and 79–82 (supplied PDF pp. 37–39, 80–81 and 93–96): public commitments and a provisional, non-exhaustive taxonomy.
- McBurney & Parsons, *Chance Discovery Using Dialectical Argumentation* (2001), supplied PDF pp. 3–6, and Walton, *Types of Dialogue and Burdens of Proof* (2010), supplied manuscript pp. 1, 5–7: discovery as a distinct later model; inquiry profiles and burdens.
- Prakken, *A Formal Model of Adjudication Dialogues* (2008), supplied PDF pp. 2–7 (manuscript pp. 1–6): third-party role, argument and decision phases, and burdens. The PDF contains a cover page; these are not asserted to be the journal's page numbers.
- Hitchcock, McBurney & Parsons, *A Framework for Deliberation Dialogues* (2001), pp. 6–9, 15–16: proposals, assertions and acceptance have different effects. This is the supplied earlier framework, not an independent check of the 2007 publication below.
- Walton, *Dialog Theory for Critical Argumentation* (2007), printed pp. 242–245 (supplied PDF pp. 260–263): agreement to shift does not alone establish functional embedding.

The decisions and order in [plan §8](plan.md#8-track-d-dialogue-types) remain authoritative. The source observations above add no new capture gate under D079, separate fallacy subsystem or completed runtime tests.

| Work | What it is for |
|---|---|
| D. Walton & E. Krabbe, *Commitment in Dialogue* (SUNY Press, 1995) | **Essential before coding commitments and shifts.** The grid, the permissive and rigorous persuasion dialogues, the commitment rules and the kinds of shift. |
| H. Prakken, "Formal systems for persuasion dialogue", *Knowledge Engineering Review* 21 (2006) | A survey of persuasion protocols |
| P. McBurney, D. Hitchcock & S. Parsons, "The eightfold way of deliberation dialogue", *International Journal of Intelligent Systems* 22 (2007) | A deliberation protocol with several options |
| E. Black & A. Hunter, "An inquiry dialogue system", *Autonomous Agents and Multi-Agent Systems* 19 (2009) | An inquiry protocol |
| S. Parsons, M. Wooldridge & L. Amgoud, "Properties and complexity of some formal inter-agent dialogues", *Journal of Logic and Computation* 13 (2003) | Information-seeking, inquiry and persuasion protocols |
| I. Rahwan et al., "Argumentation-based negotiation", *Knowledge Engineering Review* 18 (2003) | A survey of negotiation with arguments |
| C. Reed, "Dialogue frames in agent communication" (ICMAS 1998) | Embedding and shifts between dialogues |
| T. Gordon, *The Pleadings Game* (Kluwer, 1995) | Cited by ND; the forerunner of Carneades |
| D. Walton & F. Macagno, "A classification system for argumentation schemes", *Argument & Computation* (2015) | The scheme tree already adopted in the plan (part 8 §1.7) |
| Inference Anchoring Theory (Budzynska, Reed and colleagues) and the AIFdb corpora | Annotating dialogue moves together with argument structure, with public corpora of debates |
| M. S. Cohen, E. Salas & S. L. Riedel, *Critical Thinking: Challenges, Possibilities, and Purpose*, Technical Report 02-1 (Cognitive Technologies, 2002) | The six types grouped by aim (belief, action, affect), and a 3 × 3 alternative to the grid (§2.7). Not read: the host was out of reach from this environment. |
| P. McBurney & S. Parsons, "Chance discovery using dialectical argumentation" (2001); D. Walton, *Methods of Argumentation* (Cambridge UP, 2013) | Discovery dialogue, and Walton's later list of types |
| D. Walton, "Examination dialogue: an argumentation framework for critically questioning an expert opinion", *Journal of Pragmatics* 38 (2006); P. Dunne, S. Doutre & T. Bench-Capon, "Discovering inconsistency through examination dialogues" (IJCAI 2005) | Examination dialogue |
| H. Prakken, "A formal model of adjudication dialogues", *Artificial Intelligence and Law* 16 (2008) | Adjudication: a neutral third party rules; WAG's moderator |
| D. Walton, "Types of dialogue and burdens of proof" (COMMA 2010) | The burden of proof in each type |
