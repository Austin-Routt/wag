"""Generate the game's extended schemes: the walton.yml schemes the game's NASCQ does not play, each with its
critical questions, in a layer of their own that the game loads and the annotators' prompt does not.

Usage, from anywhere (Python 3 and PyYAML, as validate.py):

    python3 -I wag/data/nascq/extended/generate.py           # write nascq.json and schemes.yml beside this script
    python3 -I wag/data/nascq/extended/generate.py --check   # exit 1 if the committed files are not what it writes

It reads, in the repository:
  - wag/data/annotation/walton.yml: each scheme's formulas (premises, assumptions, exceptions, conclusion), its title
    and the English templates of its predicates, as the annotators are given them;
  - wag/data/catalogue/schemes/<id>.yml: each scheme's critical questions, the formulas they target, and their
    paraphrases where one is drafted or verified (our own words; the book's text is not in the repository): the
    question's, and a target's own, which the question asked of that target takes in place of the question's;
  - the game's own data (wag/data/nascq/*.json, wag/data/schemes/core.yml): which walton.yml schemes the game already
    plays (left out here), the predicates it already types, and how its schemes type their critical questions.

It writes:
  - schemes.yml, the Carneades side: walton.yml's block of each scheme, its formulas unchanged, and walton.yml's
    template of each predicate core.yml lacks;
  - nascq.json (wag-nascq-extended/1), the game side: one game scheme per walton.yml scheme (AS:<walton id>), one
    critical question per question and formula it targets, and its ask edge with its locus. No backup edge: a
    question of an extended scheme is answered by the thesis-independent schemes or Other, and any statement can be
    argued for or against with any scheme that concludes it.

The critical questions' premise types (Carneades: a premise, an assumption or an exception; Gordon, Prakken and Walton
2007, p. 19: a question whose asker should bear the burden of production is an exception; Walton and Gordon
2015, p. 525: no reasons need be put forward to question an assumption), as the game's own schemes type the same
kind of question:
  - a premise or an assumption of walton.yml: asked at the premise, alone if need be, and the proponent answers (as
    every game scheme asks its premises' and assumptions' questions: CQ:expertise, CQ:possibility);
  - an exception whose predicate the game already types as an exception (bad_outweighs/2, incompatible_goal/2, ...):
    an exception, which the critic raises with an argument (the game's question named in `typing`);
  - an exception whose kind of question the game types as an exception under another predicate, or whose predicate
    mirrors or parallels one it types so (KIND below, each with the game's question it follows): an exception;
    among them another explanation, or a common cause, which the game asks as CQ:other_event of AS:sign, at its
    exception more_reliable(A,B) since change 6 (a) (D002);
  - an exception whose kind of question the game asks alone at the inference (INFERENCE_KIND below): asked at the
    inference, alone if need be, and the proponent answers. There is none since change 6 (a): until then the game
    asked CQ:other_event so, and the two kinds above followed it there;
  - any other exception: walton.yml's own typing kept, an exception, provisionally (`provisional`): the game types
    no question of its kind, so the question is the critic's to raise with an argument, as walton.yml says;
  - a question that targets no formula (one about the inference as a whole): asked at the inference, provisionally
    (the game asked CQ:other_event so until change 6 (a)); it is left out when no paraphrase gives it a text;
  - a question whose bare negative presses another of the entry's questions (PRESSES below): at its target as above,
    but not asked alone (`bare`, the question pressed, which the game's Q1 reads).

A variable's type is what the game's schemes give the places it fills (their premises', assumptions', exceptions'
and conclusions' arguments): the profile's types, agent and action, only where every such place gives it that type
alone (else entity); else the type every such place allows (the types they have in common); where several are left,
or none is common, the first in alphabetical order of those left (of all the places' types, when none is common): a
fixed rule, so the output does not depend on the order of the game's data; a variable the game types nowhere is an
entity, and an answer variable (a variable conclusion) a proposition. The places of SHARED_PLACES, each a predicate
and an argument position, are left out of this: walton.yml's schemes fill them with things of different kinds, a claim
in analogy and an action in the practical analogies (D001: P2 says of C2 what P1 says of C1, and X2 is to A2 what X1
was to A1), so the game's analogy, which types them, says nothing of the practical analogies' variables there; the
difference exceptions' other places, the two cases, are cases in every scheme, and type their variables. So the
practical analogies' X1, the action taken in the source situation, is an entity (a name: the game's type action is an
action of the profile, which P1 and P3 hold to the agent's, and the source action need not be one), and X2, the action
recommended, an action; and the typing is the same in whichever order the schemes come (test_generate.py).

A variable is a proposition too, whatever its places, where it stands for a statement (D181): where it is a whole
premise, assumption or exception (or its negation), an argument of a connective (implies), or fills one of the
places reviewed as taking a statement (STATEMENT_PLACES: "everybody in this group accepts %s", "%s is the case",
"committed to proposition %s"). The game reads a proposition's value written as a formula of its language as that
formula, and any other value as one atom, as it reads every value of another type.

Left out (`excluded`, each with its reason): the schemes the game plays; credible_source, which is a scheme of
core.yml (Wyner's variant, kept for games recorded before 2026-10-13); a scheme with more than one conclusion (the
game makes one main argument a move); a scheme with a ground formula, a premise, an assumption, an exception or a
conclusion with no variable, which every instance of the scheme would share as one statement of the board (so one
argument against a premise such as regulative_rule's warrant do_obligator would undermine every instance of the
scheme; its excuse, 0-ary until change 6, names the agent and the act since D105); and a
scheme whose formulas a decided change still has to correct (PENDING below), until walton.yml has it.
Each extended scheme weighs 0.5, as Other does, until a person verifies it (provisional).
"""

import argparse
import hashlib
import json
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
WALTON = 'wag/data/annotation/walton.yml'
CORE = 'wag/data/schemes/core.yml'
BASE = ('wag/data/nascq/schemes.json', 'wag/data/nascq/critical_questions.json', 'wag/data/nascq/edges.json')
CATALOGUE = 'wag/data/catalogue/schemes'
FORMAT = 'wag-nascq-extended/1'
WEIGHT = 0.5

# Kinds of question: an exception whose predicate the game does not type, matched by hand to the game's question of
# the same kind, which the game types as an exception, or to the question whose predicate it mirrors or parallels (the
# generator's judgements; docs/game-rules.md §9).
KIND = {
    'interference/2': ('CQ:intervening_actions', 'AS:practical_reasoning_goal',
                       'a factor between the step and its outcome that keeps the one from bringing about the other in '
                       'this case, which the critic shows'),
    'means_bad_outweighs/2': ('CQ:bad_outweighs', 'AS:consequences',
                              'bad consequences that matter more than the good the argument cites'),
    'means_good_outweighs/2': ('CQ:good_outweighs', 'AS:negative_consequences',
                               'good consequences that matter more than the harm the argument cites, the mirror of '
                               'means_bad_outweighs'),
    'great_side_effects/2': ('CQ:bad_outweighs', 'AS:consequences',
                             'side effects bad enough to outweigh the good the argument cites'),
    'greater_side_effects/1': ('CQ:bad_outweighs', 'AS:consequences',
                               'side effects bad enough to outweigh the good the argument cites'),
    'future_losses_outweigh/1': ('CQ:bad_outweighs', 'AS:consequences',
                                 'losses to come that outweigh what continuing would gain'),
    'difference_against/3': ('CQ:difference', 'AS:analogy',
                             'a difference between the two cases that tells against carrying the conclusion over'),
    'difference_for/3': ('CQ:difference', 'AS:analogy',
                         'a difference between the two cases that tells against carrying the conclusion over, the '
                         'mirror of difference_against'),
    # Another explanation of what the argument explains, which the game asks as CQ:other_event of AS:sign: at the
    # inference until change 6 (a) (INFERENCE_KIND), at its exception more_reliable(A,B) since (D002).
    'more_coherent_explanation/2': ('CQ:other_event', 'AS:sign', 'a more coherent explanation of the same findings'),
    'causes_both/2': ('CQ:other_event', 'AS:sign', 'a cause of both events, which explains the correlation otherwise'),
    'goal_achievable_without_any/3': ('CQ:other_means', 'AS:practical_reasoning',
                                      'another way to the goal, which the critic shows'),
    'preventable_otherwise/2': ('CQ:other_means', 'AS:practical_reasoning',
                                'another way to the same end (the harm prevented otherwise), which the critic shows'),
    'biased/1': ('CQ:trustworthiness', 'AS:expert_opinion',
                 'the source\'s bias, a matter of its reliability as a source, as the trustworthiness and honesty '
                 'questions are (CQ:trustworthiness, CQ:honesty)'),
    'inconsistent_with_other_witnesses/1': ('CQ:consistency', 'AS:expert_opinion',
                                            'what other sources say against the statement'),
}

# Kinds of question the game asks alone at the inference, each with the game's question it follows: an exception of
# that kind is asked at the inference, as that question is. None since change 6 (a): the game asked CQ:other_event of
# AS:sign so until then, and its two kinds (another explanation, a common cause) are KIND's now, at its exception.
INFERENCE_KIND = {}

# Questions whose bare negative presses another question of the same entry, (scheme id, question id): the question
# pressed. A reply that only denies what the first asks, with no reason, does not answer it at its target, but asks the
# other: the game does not ask the first alone (its Q1 refuses it, naming the other; `bare` in nascq.json), and an answer
# to it is argued, with a reason. 56 CQ1 asks whether X is an exception of a kind already recognized under R, at
# case_exception(R,X); a reply that X is of no recognized kind does not show that it is no exception, since the book asks
# 56 CQ2 of just such a case (p. 344): it presses CQ2, at exception_backed(R,X), whose evidence the claimant then owes,
# and case_exception(R,X), X's qualification, stands (the catalogue's 56/CQ1 and 56/CQ2; the rule proposal's example 22;
# the D047 review of change 6 (a), round 3, RULES 3). A reply that X is no exception at all, with a reason, answers CQ1 at
# case_exception(R,X).
PRESSES = {('exceptional', '56/CQ1'): '56/CQ2'}

# The places whose fillers differ in kind across walton.yml's schemes, each a predicate and an argument position, left
# out of a variable's type (the module's docstring): corresponds/2's two places and the difference exceptions' third
# take a claim in analogy (and a fortiori) and an action in the practical analogies (D001), so the game's analogy, which
# types them since change 6 (a), types neither kind there. The difference exceptions' first two places are the two cases
# (or situations) in every scheme, as analogy types them: left out with the predicates until the D047 review of change
# 6 (a), round 3 (GAME #5), which left a fortiori's C2 and relevant_difference's C1 and C2 entities.
SHARED_PLACES = {('corresponds/2', 0), ('corresponds/2', 1), ('difference_against/3', 2), ('difference_for/3', 2)}

# Decided changes to a scheme's formulas that walton.yml does not have yet: the scheme is left out while it keeps the
# formula the decision corrects (formula, reason). None since change 6 (proposal D186, 2026-12-24) applied D034:
# witness_testimony, left out while it kept the reversed in_domain(D,S), has in_domain(S,D), as position_to_know has it.
PENDING = {}

IDENT = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
# The connectives whose arguments are statements (D181).
CONNECTIVES = {'implies/2'}
# The places of the extended schemes' predicates that take a statement (D181), reviewed on 23 December 2026 by the
# English of the language's templates and the schemes that fill them, and for the templates change 6 adds on 24
# December 2026 (proposal D186; generally_true/1 went with its only use): (predicate/arity, argument position), each with
# the words that show it. Left out on review, though their English could take a statement: should_accept/1 ("you
# should accept %s"), whose filler in moral_justification_ad_populum is a policy ("accepts policy %s");
# to_think_acceptable/1 ("%s is acceptable"), whose filler in popular_practice is a practice ("%s is a popular
# practice"); descriptions_opposite/2, place 1 ("committed to the opposite of %s"), whose filler in
# pragmatic_inconsistency is the argument ("advocates argument %s"); diagram_set/3, place 2 ("a respective
# conclusion %s"), which stands for each diagram's conclusion, not one statement.
# Added with proposal D188 (change 6 (a), 2026-12-24): reductio's places, each a statement by its template's English: the
# supposition and what follows from it (supposed, follows_under, only_supposition) and the impossibility (contradictory).
STATEMENT_PLACES = {
    ('acceptance_not_evidence/1', 0),      # that %s is generally accepted is no evidence that it is true (D186)
    ('account_contains/2', 1),             # the account %s includes the statement %s (D186)
    ('admired_people/2', 1),               # admired people ... accepts %s
    ('advocates_conclusion/3', 2),         # which has proposition %s as its conclusion
    ('also_committed_questioned/3', 1),    # committed herself to proposition %s
    ('also_committed_questioned/3', 2),    # also committed to proposition %s
    ('arguer_not_taken_both/2', 1),        # in arriving at conclusion %s
    ('believe_it/1', 0),                   # recalling %s is a prima facie reason to believe it
    ('can_be_case/2', 0),                  # either %s or %s can be the case
    ('can_be_case/2', 1),
    ('case/1', 0),                         # %s is the case
    ('commitment_arises/2', 1),            # may be said to be committed to proposition %s
    ('commitment_contrary_evidence/2', 1), # might not be committed to %s
    ('commitment_support_evidence/2', 1),  # the claim that %s is committed to %s
    ('committed/2', 1),                    # committed to proposition %s
    ('contradictory/1', 0),                # %s cannot be so: it contradicts itself or what is granted (D188)
    ('deliberate/2', 1),                   # whether to accept proposition %s
    ('dialog_committed/2', 1),             # committed herself to proposition %s
    ('doubting_general/1', 0),             # reasons for doubting %s is generally true
    ('event_false/1', 0),                  # %s has been observed to be false
    ('event_true/1', 0),                   # %s has been observed to be true
    ('evidence_not_committed/2', 1),       # not committed to %s
    ('favor/1', 0),                        # if %s is generally accepted as true ...
    ('follows_under/2', 0),                # on the supposition that %s, it follows that %s (D188)
    ('follows_under/2', 1),
    ('generally_accepted/1', 0),           # %s is generally accepted as true
    ('group_accepted/2', 1),               # everybody in this group accepts %s (and %s is true, plausibly true)
    ('group_does/3', 2),                   # accepts proposition %s as a policy
    ('has_conclusion/2', 1),               # rule %s has conclusion %s
    ('hypothesis_event/2', 0),             # if hypothesis %s is true
    ('hypothesis_event/2', 1),             # then proposition reporting event %s will be observed to be true
    ('initial_commitment/2', 1),           # committed to proposition %s
    ('known/1', 0),                        # %s is known to be true
    ('not_taken_both/2', 1),               # in arriving at conclusion %s
    ('only_supposition/2', 0),             # getting from %s to %s rests on no other open supposition (D188)
    ('only_supposition/2', 1),
    ('opposed_commitment/2', 1),           # not really committed to %s
    ('opposite_action/3', 2),              # personally committed to %s
    ('out_group_not_accept/2', 0),         # if you do not accept %s (the group accepts %s, above)
    ('plausible_conclusion/1', 0),         # %s is the most plausible conclusion
    ('plausible_false/2', 1),              # it is plausible to presume that %s is false
    ('plausible_hypothesis/1', 0),         # %s is the most plausible hypothesis
    ('plausibly_case/1', 0),               # %s is plausibly the case
    ('plausibly_not_case/1', 0),           # %s is plausibly not the case
    ('plausibly_true/1', 0),               # %s is plausibly true
    ('position_to_know_group/2', 1),       # in a special position to know that %s is true
    ('reason_in_favor/1', 0),              # a reason in favor of %s
    ('reasonable_believe/1', 0),           # it is reasonable to believe %s
    ('reasonable_case/1', 0),              # reasonable to believe that %s is the case
    ('special_proposition/2', 0),          # %s is a special type of proposition
    ('supposed/1', 0),                     # suppose, for the argument, that %s (D188)
    ('therefore_true/1', 0),               # therefore %s is true
    ('unconsidered_alternative/2', 0),     # something other than %s and %s, not considered, could be the case (D186)
    ('unconsidered_alternative/2', 1),
    ('would_be_known/1', 0),               # %s would be known if it were true
}


def read(rel):
    with open(os.path.join(REPO, rel), 'rb') as fh:
        return fh.read()


def sha(b):
    return hashlib.sha256(b).hexdigest()


# --- formulas -------------------------------------------------------------------------------------------------------

def split_args(s):
    out, depth, cur = [], 0, ''
    for ch in s:
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1
        if ch == ',' and depth == 0:
            out.append(cur.strip())
            cur = ''
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def parse(f):
    """A formula as a tree: ('neg', t), ('var', V), ('atom', a) or ('cmp', functor, [args])."""
    f = f.strip()
    if f.startswith('¬'):
        return ('neg', parse(f[1:]))
    m = re.fullmatch(r'([A-Za-z_][A-Za-z0-9_]*)\s*\((.*)\)', f, re.S)
    if m:
        return ('cmp', m.group(1), [parse(a) for a in split_args(m.group(2))])
    if re.fullmatch(r'[A-Z_][A-Za-z0-9_]*', f):
        return ('var', f)
    return ('atom', f)


def key(t):
    """predicate/arity of a formula (its negation's own)."""
    if t[0] == 'neg':
        return key(t[1])
    return '%s/%d' % (t[1], len(t[2])) if t[0] == 'cmp' else '%s/0' % t[1]


def preds(t, out):
    if t[0] == 'neg':
        preds(t[1], out)
    elif t[0] == 'cmp':
        out.add(key(t))
        for a in t[2]:
            if a[0] in ('cmp', 'neg'):
                preds(a, out)
    elif t[0] == 'atom':
        out.add(key(t))
    return out


def variables(t, out):
    if t[0] == 'neg':
        variables(t[1], out)
    elif t[0] == 'var':
        out.append(t[1]) if t[1] not in out else None
    elif t[0] == 'cmp':
        for a in t[2]:
            variables(a, out)
    return out


def go_sprintf(tmpl, args):
    """Go's fmt for %s, %[n]s and %%, as the board fills a template."""
    out, i, n = [], 0, 0
    while i < len(tmpl):
        if tmpl[i] == '%':
            if tmpl.startswith('%%', i):
                out.append('%')
                i += 2
                continue
            m = re.match(r'%\[(\d+)\]s', tmpl[i:])
            if m:
                k = int(m.group(1)) - 1
                out.append(args[k] if 0 <= k < len(args) else '%!s(MISSING)')
                n = k + 1
                i += len(m.group(0))
                continue
            if tmpl.startswith('%s', i):
                out.append(args[n] if n < len(args) else '%!s(MISSING)')
                n += 1
                i += 2
                continue
        out.append(tmpl[i])
        i += 1
    return ''.join(out)


def reading(t, lang, nested=False):
    """How a formula reads, its variables as {V}: the predicate's template, a nested statement in double quotes."""
    if t[0] == 'var':
        return '{%s}' % t[1]
    if t[0] == 'atom':
        tmpl = lang.get(key(t))
        s = tmpl if tmpl is not None else t[1].replace('_', ' ')
    elif t[0] == 'neg':
        inner = t[1]
        tmpl = lang.get('¬' + key(inner)) if inner[0] in ('cmp', 'atom') else None
        if tmpl is not None and inner[0] == 'cmp':
            s = go_sprintf(tmpl, [reading(a, lang, True) for a in inner[2]])
        else:
            s = 'It is not the case that ' + reading(inner, lang, True).rstrip('.')
    else:
        tmpl = lang.get(key(t))
        args = [reading(a, lang, True) for a in t[2]]
        s = go_sprintf(tmpl, args) if tmpl is not None else '%s(%s)' % (t[1], ', '.join(args))
    s = ' '.join(s.split())
    return '"%s"' % s.rstrip('.') if nested and t[0] in ('cmp', 'neg') else s


def brace(text, names):
    """A formula or a paraphrase with the scheme's variables in braces (the catalogue's rebrace)."""
    return IDENT.sub(lambda m: '{%s}' % m.group(0) if m.group(0) in names else m.group(0), text)


def compact(f):
    return re.sub(r'\s+', '', f)


# --- the game's typing ----------------------------------------------------------------------------------------------

def base_typing(core, schemes, edges):
    """What the game already types: each predicate's role among the game schemes' formulas, the game question that
    asks it as an exception, the types its schemes give each predicate's places, and the game's Carneades ids."""
    roles, places, exc_question = {}, {}, {}
    cores = {s['id']: s for s in core['argument_schemes']}
    by_cid = {v['carneades_id']: k for k, v in schemes.items()}
    for gid, g in schemes.items():
        c = cores.get(g['carneades_id'])
        if c is None:
            continue
        vt = {k: v.get('type', '') for k, v in (g.get('variables') or {}).items()}
        for role in ('premises', 'assumptions', 'exceptions', 'conclusions'):
            for f in c.get(role) or []:
                t = parse(f)
                roles.setdefault(key(t), set()).add(role)
                body = t[1] if t[0] == 'neg' else t
                if body[0] == 'cmp':
                    for i, a in enumerate(body[2]):
                        if a[0] == 'var' and vt.get(a[1]):
                            places.setdefault((key(body), i), set()).add(vt[a[1]])
    for e in edges['ask_edges']:
        if e.get('locus') == 'exception' and e.get('pattern'):
            k = key(parse(e['pattern'].replace('{', '').replace('}', '')))
            exc_question.setdefault(k, (e['cq'], e['scheme']))
    return roles, places, exc_question, set(by_cid)


def stands_for_statement(v, formulas):
    """Whether v stands for a statement in the formulas (D181): a whole formula (or its negation), an argument (or a
    negated argument) of a connective, or the filler of a reviewed statement place."""
    var = ('var', v)
    for t in formulas:
        body = t[1] if t[0] == 'neg' else t
        if body == var:
            return True
        if body[0] != 'cmp':
            continue
        for i, a in enumerate(body[2]):
            if (a[1] if a[0] == 'neg' else a) == var and (key(body) in CONNECTIVES or (key(body), i) in STATEMENT_PLACES):
                return True
    return False


def var_type(v, formulas, places, conclusion_var):
    """A variable's type (the module's docstring): the profile's types (agent, action) only where every place of the
    game's that it fills gives it that type alone; else the type every such place allows, the first in alphabetical
    order where several are left, or, none being common, the first of all their types; entity where the game types
    none of its places; an answer variable, and a variable that stands for a statement (D181), is a proposition."""
    if v == conclusion_var or stands_for_statement(v, formulas):
        return 'proposition'
    seen = []
    for t in formulas:
        body = t[1] if t[0] == 'neg' else t
        if body[0] != 'cmp':
            continue
        for i, a in enumerate(body[2]):
            if a == ('var', v) and (key(body), i) not in SHARED_PLACES:
                seen.append(places.get((key(body), i)))
    known = [s for s in seen if s]
    if not known:
        return 'entity'
    union = set().union(*known)
    for special in ('agent', 'action'):
        if special in union:
            return special if all(s == {special} for s in known) and len(union) == 1 else 'entity'
    common = set.intersection(*known)
    return sorted(common or union)[0]


# --- generation -----------------------------------------------------------------------------------------------------

def drafted(item):
    st = str((item or {}).get('status') or '')
    return st.startswith('drafted') or st.startswith('verified')


def target_text(q, t, names):
    """The text of the question asked of one target of a catalogue question: the target's own paraphrase, its
    variables braced, where the entry gives it one and the question is drafted or verified (the catalogue's check
    holds a target's paraphrase to a drafted or verified question with several targets that the game does not ask);
    else '', and the question's paraphrase is used. A question with several targets is asked once per target, and
    a target's paraphrase fits its formula where the question's does not: 55.1 CQ1's applicable(R) names the rule
    alone, which every application of it shares, so its question asks whether the rule governs the matter at all,
    not whether it reaches this case (the D047 review of change 6 (a), round 3, RULES 1)."""
    if t is None or not drafted(q) or not t.get('paraphrase'):
        return ''
    return brace(' '.join(str(t['paraphrase']).split()), names)


def generate():
    walton_b, core_b = read(WALTON), read(CORE)
    base_b = [read(p) for p in BASE]
    walton, core = yaml.safe_load(walton_b), yaml.safe_load(core_b)
    schemes, cqs, edges = (json.loads(b) for b in base_b)
    roles, places, exc_question, played = base_typing(core, schemes, edges)
    core_ids = {s['id'] for s in core['argument_schemes']}
    core_lang = core.get('language') or {}
    wlang = walton.get('language') or {}
    lang = dict(wlang)
    lang.update(core_lang)  # the board reads core.yml's template where it has one

    out_schemes, out_cqs, out_edges, out_yaml, excluded = {}, {}, [], [], {}
    used_preds, cat_digest = set(), hashlib.sha256()
    for s in walton['argument_schemes']:
        wid = s['id']
        if wid in played:
            continue
        if wid in core_ids:
            excluded[wid] = 'a scheme of core.yml with that id (Wyner\'s variant, kept for games recorded before 2026-10-13)'
            continue
        concl = s.get('conclusions') or []
        if len(concl) != 1:
            excluded[wid] = 'it has %d conclusions: the game makes one main argument a move' % len(concl)
            continue
        ground = [compact(f) for r in ('premises', 'assumptions', 'exceptions', 'conclusions') for f in s.get(r) or []
                  if not variables(parse(f), [])]
        if ground:
            excluded[wid] = 'a ground formula every instance would share: %s' % ', '.join(ground)
            continue
        pending = PENDING.get(wid)
        if pending and pending[0] in [compact(f) for r in ('premises', 'assumptions', 'exceptions', 'conclusions')
                                      for f in s.get(r) or []]:
            excluded[wid] = pending[1]
            continue
        cat_path = os.path.join(CATALOGUE, wid + '.yml')
        cat_b = read(cat_path)
        cat_digest.update(cat_path.encode() + b'\0' + cat_b + b'\0')
        entry = yaml.safe_load(cat_b)
        names = list(s.get('variables') or [])
        title = ' '.join(str((s.get('meta') or {}).get('title') or entry.get('name') or wid).split())
        prem, assum, exc = (list(s.get(r) or []) for r in ('premises', 'assumptions', 'exceptions'))
        ct = parse(concl[0])
        formulas = [parse(f) for f in prem + assum + exc + concl]
        for t in formulas:
            preds(t, used_preds)
        cvar = ct[1] if ct[0] == 'var' else ''
        gid = 'AS:' + wid
        body = ct[1] if ct[0] == 'neg' else ct
        sem = 'action' if body[0] == 'cmp' and body[1] == 'should_be_performed' else 'truth' if cvar else 'property'
        node = {
            'carneades_id': wid, 'name': title, 'semantic_type': sem, 'thesis_independent': False,
            'base_weight': WEIGHT,
            'variables': {v: {'type': var_type(v, formulas, places, cvar),
                              'description': '%s in %s' % (v, '; '.join(compact(f) for f in prem + assum + exc + concl
                                                                         if v in variables(parse(f), [])))}
                          for v in names},
            'premise_templates_en': [reading(parse(f), lang) for f in prem + assum],
            'conclusion_template_en': reading(ct, lang),
            'description_en': (' '.join(str(entry['summary']['text']).split()) if drafted(entry.get('summary'))
                               else 'Generated from walton.yml\'s %s (%s); not verified.' % (wid, title)),
        }
        if cvar:
            node['answer_variable'] = cvar
        out_schemes[gid] = node
        block = {'id': wid, 'meta': {k: ' '.join(str(v).split()) for k, v in (s.get('meta') or {}).items()},
                 'variables': names}
        for r, fs in (('conclusions', concl), ('premises', prem), ('assumptions', assum), ('exceptions', exc)):
            if fs:
                block[r] = [compact(f) for f in fs]
        out_yaml.append(block)

        role_of = {}
        for r, fs in (('premise', prem), ('assumption', assum), ('exception', exc)):
            for f in fs:
                role_of.setdefault(compact(f), r)
        cids_of = {}  # each question's ids in the layer, by the catalogue's id (PRESSES)
        for q in entry.get('critical_questions') or []:
            qid = str(q.get('id') or '')
            if qid.startswith('derived/') or q.get('game'):
                continue
            text = brace(' '.join(str(q.get('paraphrase')).split()), names) if drafted(q) and q.get('paraphrase') else ''
            targets = [t for t in q.get('targets') or [] if compact(t.get('formula') or '') in role_of]
            if q.get('targets') and len(targets) != len(q['targets']):
                excluded['%s %s' % (wid, qid)] = 'a target that is not a formula of the scheme'
                continue
            if not q.get('targets'):
                if not text:
                    excluded['%s %s' % (wid, qid)] = 'a question about the inference with no paraphrase: it has no text'
                    continue
                targets = [None]
            question_text = text
            for n, t in enumerate(targets):
                cid = 'CQ:%s:%s%s' % (wid, re.sub(r'[/\s]+', '.', qid), '' if len(targets) == 1 else '.' + 'abcdefgh'[n])
                cq = {'name': '%s: %s' % (title, qid.replace('/', ' ')), 'semantic_type': sem, 'book': qid}
                edge = {'cq': cid, 'scheme': gid}
                # A target's own paraphrase, where the entry gives one, is its question's text in place of the
                # question's (target_text): the D047 review of change 6 (a), round 3, RULES 1.
                text = target_text(q, t, names) or question_text
                if t is None:
                    cq.update(question_template_en=text, typed_as='assumption',
                              typing='a question about the inference as a whole, asked alone at the inference, as the '
                                     'game asked CQ:other_event until change 6 (a); the proponent answers',
                              provisional='typed as an assumption by default: the game has no question of this kind')
                    cq['caes_mapping'] = {'positive_answer_type': 'support', 'negative_answer_type': 'undercutter',
                                          'target': 'argument'}
                    edge['locus'] = 'argument'
                else:
                    f = compact(t['formula'])
                    r = role_of[f]
                    tt = parse(f)
                    k = key(tt)
                    rd = reading(tt, lang).rstrip('.')
                    # A connective that joins the template's sentence to the scheme's earlier premise ("But, if you do
                    # not do ..."), which the question does not continue (the system review of 24 December 2026, CAT-3).
                    rd = re.sub(r'^(?:But|And|So|Yet),?\s+', '', rd)
                    if len(rd) > 1 and rd[0].isupper() and rd[1].islower():
                        rd = rd[0].lower() + rd[1:]  # a sentence of walton.yml's, read inside the question
                    if r in ('premise', 'assumption'):
                        cq.update(question_template_en=text or 'Does it hold that %s?' % rd, typed_as=r,
                                  typing='walton.yml\'s %s, asked at the premise as every game scheme asks its '
                                         'premises\' and assumptions\' questions (CQ:expertise, CQ:possibility); the '
                                         'proponent answers' % r)
                        if not text:
                            cq['answer_en'] = {'against': 'no', 'for': 'yes'}
                        cq['caes_mapping'] = {'positive_answer_type': 'support', 'negative_answer_type': 'undermining',
                                              'target': 'premise'}
                        edge.update(locus='premise', pattern=brace(f, names))
                    elif k in exc_question and 'exceptions' in roles.get(k, ()):
                        gq, gs = exc_question[k]
                        cq.update(question_template_en=text or 'Does it hold here that %s, against the argument?' % rd,
                                  typed_as='exception',
                                  typing='an exception, as the game asks %s of %s about the same predicate; the critic '
                                         'raises it with an argument' % (gq, gs))
                        cq['caes_mapping'] = {'positive_answer_type': 'support', 'negative_answer_type': 'undercutter',
                                              'target': 'argument'}
                        edge.update(locus='exception', pattern=brace(f, names))
                    elif k in KIND:
                        gq, gs, what = KIND[k]
                        cq.update(question_template_en=text or 'Does it hold here that %s, against the argument?' % rd,
                                  typed_as='exception',
                                  typing='an exception, as the game asks %s of %s about the same kind of question (%s); '
                                         'the critic raises it with an argument' % (gq, gs, what))
                        cq['caes_mapping'] = {'positive_answer_type': 'support', 'negative_answer_type': 'undercutter',
                                              'target': 'argument'}
                        edge.update(locus='exception', pattern=brace(f, names))
                    elif k in INFERENCE_KIND:
                        gq, gs, what = INFERENCE_KIND[k]
                        cq.update(question_template_en=text or 'Does it hold here that %s, against the argument?' % rd,
                                  typed_as='assumption',
                                  typing='walton.yml\'s exception %s, asked alone at the inference, as the game asks %s '
                                         'of %s about the same kind of question (%s): it puts the argument out of '
                                         'force until the proponent answers; the exception stays in the scheme, for a '
                                         'critic who argues it' % (brace(f, names), gq, gs, what))
                        if not text:
                            cq['answer_en'] = {'against': 'yes', 'for': 'no'}
                        cq['caes_mapping'] = {'positive_answer_type': 'support', 'negative_answer_type': 'undercutter',
                                              'target': 'argument'}
                        edge['locus'] = 'argument'
                    else:
                        cq.update(question_template_en=text or 'Does it hold here that %s, against the argument?' % rd,
                                  typed_as='exception',
                                  typing='walton.yml\'s exception %s, kept: the critic raises it with an argument; no '
                                         'game question is of its kind' % brace(f, names),
                                  provisional='walton.yml\'s typing, an exception, kept by default: the game has no '
                                              'question of this kind')
                        cq['caes_mapping'] = {'positive_answer_type': 'support', 'negative_answer_type': 'undercutter',
                                              'target': 'argument'}
                        edge.update(locus='exception', pattern=brace(f, names))
                out_cqs[cid] = cq
                out_edges.append(edge)
                cids_of.setdefault(qid, []).append(cid)
        for (pw, pq), pressed in sorted(PRESSES.items()):
            if pw != wid:
                continue
            src, dst = cids_of.get(pq) or [], cids_of.get(pressed) or []
            if len(src) != 1 or len(dst) != 1:
                sys.exit('PRESSES: %s %s presses %s, but the layer asks them as %s and %s' % (wid, pq, pressed, src, dst))
            q = out_cqs[src[0]]
            q['typing'] = ('walton.yml\'s %s, at the premise, but not asked alone: a reply that only denies what it asks '
                           'presses %s, which the proponent answers, and an answer to this one is argued, with a reason '
                           '(PRESSES)' % (q['typed_as'], dst[0]))
            q['bare'] = dst[0]

    # The connectives (D181) stay in the language whether or not a scheme uses them: a statement's value may be a
    # conditional, implies(p,q) (wag/internal/carneades/statement_value.go), which defeasible modus ponens's rule
    # premise wrote until change 6 (D020: defeasibly_implies(A,B) since).
    used_lang = {k: wlang[k] for k in sorted(used_preds | CONNECTIVES) if k not in core_lang and k in wlang}
    sources = {p: sha(b) for p, b in [(WALTON, walton_b), (CORE, core_b)] + list(zip(BASE, base_b))}
    sources[CATALOGUE + '/<the extended schemes\' entries>'] = cat_digest.hexdigest()
    provisional = sorted(k for k, v in out_cqs.items() if v.get('provisional'))
    nascq = {
        'format': FORMAT,
        'note': ('Generated by wag/data/nascq/extended/generate.py; do not edit. The walton.yml schemes the game does '
                 'not play, as game schemes (AS:<walton id>) a game plays when made with "extended": true, with '
                 'their critical questions typed as the game types the same kind of question (docs/game-rules.md '
                 '§9). Not in the annotators\' prompt. Provisional until a person verifies them: every weight (0.5, '
                 'as Other\'s), and each question whose `provisional` says why.'),
        'sources': sources,
        'excluded': dict(sorted(excluded.items())),
        'provisional': provisional,
        'schemes': out_schemes,
        'critical_questions': out_cqs,
        'ask_edges': out_edges,
    }
    nascq_text = json.dumps(nascq, ensure_ascii=False, indent=1, sort_keys=False) + '\n'
    lines = ['# Generated by wag/data/nascq/extended/generate.py from %s; do not edit.' % WALTON,
             '# The Carneades side of the game\'s extended schemes (nascq.json beside it): walton.yml\'s blocks, their',
             '# formulas unchanged, and walton.yml\'s templates of the predicates core.yml lacks.',
             'language:']
    for k, v in used_lang.items():
        lines.append('  %s: %s' % (k, json.dumps(' '.join(str(v).split()), ensure_ascii=False)))
    lines.append('argument_schemes:')
    for b in out_yaml:
        lines.append('  - id: %s' % b['id'])
        if b['meta']:
            lines.append('    meta:')
            for k, v in b['meta'].items():
                lines.append('      %s: %s' % (k, json.dumps(v, ensure_ascii=False)))
        lines.append('    variables: [%s]' % ', '.join(b['variables']))
        for r in ('conclusions', 'premises', 'assumptions', 'exceptions'):
            if r in b:
                lines.append('    %s:' % r)
                lines.extend('    - %s' % json.dumps(f, ensure_ascii=False) for f in b[r])
    return nascq_text, '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--check', action='store_true', help='exit 1 if the committed files differ from what it writes')
    args = ap.parse_args()
    nascq_text, yaml_text = generate()
    files = {os.path.join(HERE, 'nascq.json'): nascq_text, os.path.join(HERE, 'schemes.yml'): yaml_text}
    if args.check:
        stale = [p for p, t in files.items()
                 if not os.path.isfile(p) or open(p, encoding='utf-8').read() != t]
        if stale:
            sys.exit('not current: %s; run python3 -I wag/data/nascq/extended/generate.py' % ', '.join(stale))
        print('the extended schemes are current')
        return
    for p, t in files.items():
        with open(p, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(t)
    n = json.loads(nascq_text)
    print('%d schemes, %d critical questions (%d provisional), %d left out' % (
        len(n['schemes']), len(n['critical_questions']), len(n['provisional']), len(n['excluded'])))


if __name__ == '__main__':
    main()
