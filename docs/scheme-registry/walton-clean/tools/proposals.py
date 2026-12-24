"""PROPOSED repairs, NOT applied to walton.clean.yml.

One scheme cannot pass the Carneades validator without changing what a
premise asserts: a variable occurs in the conclusion or an exception but in
no premise ("variable not used in premises or deletions";
"variable declared but not used").  This is the smallest change I found
that makes it pass.  It is applied only to check/walton.proposals.yml, to
show that the scheme then passes the validator.  It needs the owner's
decision.  Line numbers refer to the ORIGINAL file.

Until 2026-11-24 this file also proposed repairs of practical_necessary_condition
and practical_sufficient_condition (their agent P and other goal A2 were in no
premise).  They were withdrawn then: proposal D004-D075 (decisions D030 and
D090) repairs both schemes otherwise, in edits.py's block PRACTICAL.

Until 2026-12-24 it also proposed a repair of regulative_rule (its agent A was
in no premise: do_obligator(A), and the template lines it rewrites).  It was
withdrawn then: proposal D019-D020-D024-D026 (decision D105) gives the agent a
premise of its own, addressee_of(A,X), and rewords do_obligator/0's template,
in edits.py's block RULES_F20, whose text that repair rewrote.
"""
from edits import insert, REP

PROPOSALS = [
    # ad_hominem: the argument S occurs only in the conclusion and an exception
    insert(1446, "      - advocates(A,S)", REP,
           "PROPOSAL ad_hominem: S (the argument) occurs in no premise; new premise 'A advocates argument S', "
           "which the conclusion 'A's argument S' presupposes"),
    insert(20, '  advocates/2: "%s advocates argument %s."', REP,
           "PROPOSAL ad_hominem: template for the new premise advocates(A,S)"),
]
