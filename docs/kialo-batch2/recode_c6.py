"""Change 6's recode: a record of change 5's catalogue mapped to change 6's (REGISTER-C6 §4), driven by one table.

usage:
    python3 -I recode_c6.py --gold [--readings gold] [--report REPORT.json]
    python3 -I recode_c6.py IN.json --out OUT.json --lexicon LEXICON.json [--report REPORT.json] [--readings R]

The table (MAPPING) has one section per proposal of change 6. Each section maps the instances of the schemes its
proposal changes: for each scheme, its formulas as change 5 left them (`before`), the premises it renames, the
premises it adds and the conclusion it changes, as the proposal's effects give them; a scheme whose new form a
mapping cannot reach (one retired for two forms, or one whose formulas gain a variable no formula bound) says why a
reading is needed instead. The rule family's section (proposal D019-D020-D024-D026, version 6) is filled, and so is
D186's (the catalogue fixes: the mappings recode_d186.py made, which this script replaces, and the other schemes D186
changes); D188's (the candidates, which add schemes and recode nothing) is empty and marked so. The game's section
(GAME, change 6 (a)'s item A5) changes no formula: the game asks its analogy in D001's two-case form, so a challenge
or a role that names the book's question where the game now asks one names the game's (wag_cq, or the role's cq).

An instance of a scheme of the table is recoded when its premises are the scheme's `before` formulas with its
bindings (a fragment's, those it states): its premises renamed in place, keeping their status and note, its added
premises appended in walton.yml's order (status supplied, with a note that says the recode added them, not a coder),
its conclusion changed, and the English of each changed or added formula walton.yml's template filled from the
lexicon and the record's own proposed atoms (a formula that nests another, or a negation, rendered by the templates
of its parts, as the game describes a statement); a fragment gets its renames and nothing added, as change 5's
migration left fragments. An instance already in walton.yml's present form is left as it is; one that is in neither
stops the run: that is not this recode's to repair. Wherever else a changed formula occurs (the claim's other
instances, as a premise or nested in one; the claim's challenges at the instance; any claim's target at it), it
becomes the new one, and the report lists each such change.

A recode the table cannot make as a mapping is not made: the instance is left as it is and the report lists it as
needing a reading (`needs_a_reading`), with whether the record stays refused until it is read. The script does not
guess. A mapping that may change what a record coded under the old form meant (opposition-normative's minor premise,
renamed from receives_evaluation(A,X2) to receives_evaluation(A,X): D186 #13, the D047 review of change 6 (a), round 1)
is made, and its entry in the report's `mapped` says what to check (`check`; `counts.to_check`). A reading is given, by a person, in a readings file (--readings READINGS.json, format
wag-recode-c6-readings/1: by instance id, the form read, the instance's bindings, which must be the record's, and
who read it and why), or, for the batch-2 gold, by the proposal itself (its section's gold readings; --readings gold
applies them to a copy of that gold).

Gold mode (--gold, with the proposals' readings, --readings gold, the default): the batch-2 gold in place, as
recode_c5.py recoded it, every section at once. It refuses a gold other than the one it was written for (its sha256).
Each changed item's adjudication records the recode, and the gold's history says what changed, in one entry.
d086-rounds.json: an item whose coding the recode changes (13292.46 and 13292.29, whose rule instances are read as
rule_prescriptive) goes back to review, at its next draft, not reviewed, its agreement not carried; an item whose
coding is unchanged but for a renamed alternative (13292.190), or whose formulas are mapped or whose scheme's new
exception is supplied (D186: 13292.104, 13292.2, 13292.4 and 13292.8), keeps its agreement, carried to its new
revision with an exchange that says why. Then validate.py --repin renews the gold's pins, and the gold is copied to
the annotation engine's copy (wag/data/annotation/kialo-13292-batch2/).

Copy mode (IN --out OUT): any record in the gold's or a release's format, written to OUT, the input untouched; no
adjudication or history is added (the report is the record). It checks itself before it writes, as
migrate_c5_exceptions.py does: the same claims in the same order; every change undone, the output is the input; a
second run changes nothing. The output keeps the input's formatting (indent 1, its key order, its final newline), and
an input written otherwise is refused. The report pins the inputs and the output by sha256 and lists every change,
every carried formula and every reading needed. validate.py, run on the output with the debate's case, items and
lexicon, is the record contract's check.
"""
import argparse
import collections
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

import yaml

DOC = os.path.dirname(os.path.abspath(__file__)) + '/'
REPO = os.path.normpath(DOC + '../..') + '/'
WALTON_PATH = REPO + 'docs/scheme-registry/walton-clean/walton.yml'
RETIRED_PATH = REPO + 'wag/data/annotation/retired.json'
GOLD, LEX, ROUNDS = DOC + 'gold.json', DOC + 'lexicon.json', DOC + 'd086-rounds.json'
COPY = REPO + 'wag/data/annotation/kialo-13292-batch2/'
FORMAT = 'wag-recode-c6/1'
READINGS_FORMAT = 'wag-recode-c6-readings/1'
WHEN = '2026-12-24'
BY = 'change 6 (recode_c6.py): proposals D019-D020-D024-D026 (version 6) and D186, and the game\'s item A5'
ROLES = (('premise', 'premises'), ('assumption', 'assumptions'), ('exception', 'exceptions'))

# ---------------------------------------------------------------------------------------------------------------
# The mapping table: one section per proposal of change 6.
# ---------------------------------------------------------------------------------------------------------------
RULE_FAMILY = {
    'proposal': 'D019-D020-D024-D026, version 6',
    'note': ("The rule family (F20): defeasible modus ponens's rule premise and its exception (D020, D019), the "
             "established rule's exceptions (D024), the regulative rule's agent (D105), the precedent slope's rule "
             "(point (a)), the exceptional case's rule and case (D104), and argument from rules split in two (D026)."),
    'added_note': ("The scheme's {role}, listed as walton.yml gives it since change 6 ({decisions}; proposal "
                   "D019-D020-D024-D026), supplied: added by recode_c6.py, not by a coder; the claim does not "
                   "assert it{unless}."),
    'schemes': {
        'defeasible_modus_ponens': {
            'decisions': 'D020, D019',
            'before': {'variables': ['A', 'B'], 'premises': ['implies(A,B)', 'A'], 'conclusions': ['B']},
            'rename': [('premise', 'implies(A,B)', 'defeasibly_implies(A,B)')],
            'add': [('exception', 'rule_excepted(A,B)')],
        },
        'established_rule': {
            'decisions': 'D024',
            'before': {'variables': ['C', 'R'], 'premises': ['has_conclusion(R,C)', 'applicable(R)'],
                       'assumptions': ['valid(R)'], 'conclusions': ['C']},
            'add': [('exception', 'conflicting_or_overriding_rule(R,C)'), ('exception', 'rule_exception_or_excuse(R,C)')],
        },
        'regulative_rule': {
            'decisions': 'D105',
            'before': {'variables': ['A', 'X'], 'premises': ['obligatory(X)', 'do_obligator'], 'exceptions': ['excuse'],
                       'conclusions': ['must_do(A,X)']},
            'rename': [('exception', 'excuse', 'excuse_or_overriding_duty(A,X)')],
            # The agent's being subject to the rule: supplied here, though a claim may state it (a reading may say so).
            'add': [('premise', 'addressee_of(A,X)')],
        },
        'precedent_slippery_slope': {
            'decisions': "point (a), D104",
            'before': {'variables': ['C0', 'C1', 'Cn', 'R'],
                       'premises': ['claimed_exception(C0,R)', 'sets_precedent(C0,C1,R)', 'precedent_chain(C1,Cn,R)',
                                    'intolerable_exception(Cn,R)'],
                       'conclusions': ['¬case_exception(C0)']},
            'conclusion': ('¬case_exception(C0)', '¬case_exception(R,C0)'),
        },
        'exceptional': {
            'decisions': 'D104',
            'reading': ("its formulas bound two cases, A and X, and no rule; D104 binds the rule R and the case X, so "
                        "which rule is waived, and which of the two was the case, is a reading of the claim"),
        },
        'rule': {
            'decisions': 'D026',
            'before': {'variables': ['E', 'A', 'C'], 'premises': ['evaluation(A,E,C)', 'case(A)'],
                       'conclusions': ['evaluation_justified(E,C)']},
            'reading': ("rule bound an evaluation E and a conduct C in every formula, so every instance binds both: "
                        "whether the claim's point is a conduct required (rule_prescriptive) or an evaluation "
                        "justified (rule_evaluative) is a reading of the claim"),
            'forms': {
                'rule_prescriptive': {'variables': ['A', 'C'],
                                      'rename': [('premise', 'evaluation(A,E,C)', 'rule_conduct(A,C)')],
                                      'conclusion': ('evaluation_justified(E,C)', 'is_required(C)')},
                'rule_evaluative': {'variables': ['A', 'E'],
                                    'rename': [('premise', 'evaluation(A,E,C)', 'rule_evaluation(A,E)')],
                                    'conclusion': ('evaluation_justified(E,C)', 'evaluation_justified(E)')},
            },
        },
    },
    # The proposal's own readings of the batch-2 gold ("The gold"): both rule instances conclude a required conduct,
    # what each says is justified being the rule's content, read as the conduct. Each is pinned by its bindings.
    'gold_readings': {
        '13292.46#1': {'claim': '13292.46', 'form': 'rule_prescriptive',
                       'bindings': {'E': 'beef_warrants_higher_tax', 'A': 'beef_impact_far_greater',
                                    'C': 'tax_beef_more_than_wild_game'},
                       'by': 'proposal D019-D020-D024-D026, version 6 ("The gold")',
                       'why': 'it concludes a required conduct: a higher tax on beef than on wild game'},
        '13292.29#1': {'claim': '13292.29', 'form': 'rule_prescriptive',
                       'bindings': {'E': 'individual_liberty_over_meat_eating', 'A': 'meat_eating_is_personal_choice',
                                    'C': 'state_stays_out_of_meat_eating'},
                       'by': 'proposal D019-D020-D024-D026, version 6 ("The gold")',
                       'why': 'it concludes a required conduct: the state keeping out of meat eating'},
    },
    # The gold's alternatives that name rule, read as the form each means (the proposal: each is a conduct).
    'gold_alternatives': {'13292.190#1': 'rule_prescriptive', '13292.29#2': 'rule_prescriptive'},
}

# D186, the catalogue fixes (change 6; docs/proposals/D186.yml, "Effects"): recode_d186.py's two mappings, of the
# schemes the batch-2 gold uses (alternative_normative, verbal_classification), and the other schemes D186 changes,
# mapped where a mapping reaches the new form and read where a new variable must be bound.
D186_ADDED = ("exception: presumed not to hold unless shown. Since 2026-12-24 (proposal D186, change 6; decision "
              "{decisions}): {why}")
D186 = {
    'proposal': 'D186',
    'note': ("The catalogue fixes (proposal D186): alternative_normative's formulas (D017, D016) and "
             "verbal_classification's exception (D032), as recode_d186.py mapped them; sign's exception with its "
             "arguments (D002), the new exceptions of position_to_know (D010) and alternative_cognitive (D015), "
             "popular_opinion's one acceptance premise (D012, D013), correlation_to_cause's assumption (D018), "
             "opposition-normative's two premises (X1, X1b) and illustration's rule (X2); witness_testimony's testimony "
             "and exception_to_rule's current case are new variables, a reading (D035, D058)."),
    'added_note': D186_ADDED,
    'schemes': {
        'alternative_normative': {
            'decisions': 'D017, D016',
            'before': {'variables': ['A', 'B'], 'premises': ['can_be_required(A,B)', 'is_required(A)'],
                       'conclusions': ['not_required(B)']},
            'rename': [('premise', 'can_be_required(A,B)', 'exclusive_requirement_alternatives(A,B)')],
            'conclusion': ('not_required(B)', '¬is_required(B)'),
            # a negation has no template in walton.yml: its English reads as not_required/1's did (recode_d186.py)
            'keep_english': ['conclusion'],
        },
        'verbal_classification': {
            'decisions': 'D032',
            'before': {'variables': ['O', 'F', 'G'], 'premises': ['instance(O,F)', 'subclass(F,G)'],
                       'conclusions': ['instance(O,G)']},
            'add': [('exception', 'doubtful_classification(F,G)')],
            # recode_d186.py's note, word for word
            'added_note': ("exception: presumed not to hold unless shown. Since 2026-12-24 (proposal D186, change 6; "
                           "decision D032): a classification resting on a definition open to doubt is an exception, the "
                           "critic's to support."),
        },
        'sign': {
            'decisions': 'D002',
            'before': {'variables': ['A', 'B'], 'premises': ['finding_true(A)', 'indicated_true(B,A)'],
                       'assumptions': ['strong_correlation(A,B)'], 'exceptions': ['more_reliable'],
                       'conclusions': ['true_in_situation(B)']},
            # the 0-ary exception, one statement for every sign argument, names the instance's finding and event
            'rename': [('exception', 'more_reliable', 'more_reliable(A,B)')],
        },
        'position_to_know': {
            'decisions': 'D010',
            'before': {'variables': ['W', 'D', 'S'], 'premises': ['position_to_know(W,D)', 'asserts(W,S)', 'in_domain(S,D)'],
                       'exceptions': ['dishonest(W)'], 'conclusions': ['S']},
            'add': [('exception', 'unreliable_in_domain(W,D)')],
            'why': "a source sincere but not reliable on the claim's domain is an exception, the critic's to support.",
        },
        'popular_opinion': {
            'decisions': 'D012, D013',
            'before': {'variables': ['A'], 'premises': ['generally_true(A)', 'favor(A)'],
                       'assumptions': ['generally_accepted(A)'], 'exceptions': ['doubting_general(A)'],
                       'conclusions': ['reason_in_favor(A)']},
            # one acceptance premise, read as accepted: the premise keeps its status, and the assumption that wrote it
            # again goes
            'rename': [('premise', 'generally_true(A)', 'generally_accepted(A)')],
            'remove': [('assumption', 'generally_accepted(A)')],
        },
        'alternative_cognitive': {
            'decisions': 'D015',
            'before': {'variables': ['A', 'B'], 'premises': ['can_be_case(A,B)', 'plausibly_not_case(A)'],
                       'conclusions': ['plausibly_case(B)']},
            'add': [('exception', 'unconsidered_alternative(A,B)')],
            'why': "an alternative the argument did not consider is an exception, the critic's to support.",
        },
        'correlation_to_cause': {
            'decisions': 'D018',
            'before': {'variables': ['E1', 'E2'], 'premises': ['correlated(E1,E2)'],
                       'assumptions': ['explanatory_theory(E1,E2)'], 'exceptions': ['causes_both(E1,E2)'],
                       'conclusions': ['causes(E1,E2)']},
            'rename': [('assumption', 'explanatory_theory(E1,E2)', 'more_than_coincidence(E1,E2)')],
        },
        'opposition-normative': {
            'decisions': 'X1, X1b',
            'before': {'variables': ['A', 'X', 'X2'], 'premises': ['cannot_present_sametime(A,X,X2)', 'receives_evaluation(A,X2)'],
                       'conclusions': ['cannot_receive_evaluation(A,X2)']},
            'rename': [('premise', 'cannot_present_sametime(A,X,X2)', 'cannot_opposite_evaluation(A,X,X2)'),
                       ('premise', 'receives_evaluation(A,X2)', 'receives_evaluation(A,X)')],
            # D186 #13 (the D047 review of change 6 (a), round 1): the minor premise's rename is mechanical, and a record
            # coded under the old form, which argued that A receives X2 and so cannot receive it, said something else
            # there; the mapping stays, and the report flags the instance
            'check': ("the minor premise receives_evaluation(A,X2) became receives_evaluation(A,X) by a mechanical "
                      "rename (X1b): check which evaluation the record means A to receive, since under the old form it "
                      "argued that A receives X2"),
        },
        'illustration': {
            'decisions': 'X2; X5 (D186 #4, the D047 review of change 6 (a), round 1)',
            'before': {'variables': ['X', 'Y', 'P1', 'P2'], 'premises': ['usually_properties(X,P1,P2)', 'same_properties(Y,P1,P2)'],
                       'conclusions': ['valid_rule(Y)']},
            'rename': [('premise', 'usually_properties(X,P1,P2)', 'usually_properties(P1,P2)')],
            'variables': ['Y', 'P1', 'P2'],  # X, in no other formula, goes
            # the conclusion names the rule (X5, D186 #4): P1 and P2 are bound in the premises, so still a mapping
            'conclusion': ('valid_rule(Y)', 'valid_rule(P1,P2)'),
            # but what the conclusion asserts changes, so the report flags the instance (the D047 review's round 2, D186 NF2)
            'check': ("the conclusion valid_rule(Y), that the rule held for Y, became valid_rule(P1,P2), that the rule is "
                      "valid (X5): check that the record meant the rule's validity, and what its replies attack"),
        },
        'witness_testimony': {
            'decisions': 'D034, D035',
            'reading': ("its testimony T is a variable no formula bound (D035: testifies(W,T) and account_contains(T,S) in "
                        "place of asserts(W,S)), so which account the witness gave is a reading of the claim"),
        },
        'exception_to_rule': {
            'decisions': 'D058',
            'reading': ("its current case C2 is a variable no formula bound (D058: similar_to(C,C2) and "
                        "difference_against(C,C2,S); since the D047 review of change 6 (a), round 1, X4 (D186 #3), also "
                        "inapplicable_rule(R,C2)), so which case the claim is about, beside the precedent, is a "
                        "reading of the claim"),
        },
    },
}

# The game's section (change 6 (a), item A5; D001, D057, D002): no formula changes. The game asks its analogy in
# D001's two-case form, so it asks the book's 7/CQ1 at the exception difference_against(C1,C2,P2), as CQ:difference,
# and 7/CQ3 at the conclusion, as CQ:other_case; and it asks sign's CQ:other_event at sign's exception
# more_reliable(A,B), the book's 30/CQ2, where it asked it of the whole argument (the exception had no arguments
# before D186, whose section names them). A challenge that names the book's question there and no game question gets
# the game's (wag_cq); a cq_answer role, or another parent's, whose cq is the book's question at that exception names
# the game's (validate.py's R2 reads the role's cq as the game's question where the game asks one).
GAME = {
    'proposal': "change 6 (a), item A5 (the game's analogy and sign; D001, D057, D002)",
    'schemes': {},
    'questions': {
        'analogy': [
            {'cq': '7 CQ1', 'locus': 'exception', 'predicate': 'difference_against', 'wag_cq': 'CQ:difference'},
            {'cq': '7 CQ3', 'locus': 'conclusion', 'wag_cq': 'CQ:other_case'},
        ],
        'sign': [
            {'cq': '30 CQ2', 'locus': 'exception', 'predicate': 'more_reliable', 'wag_cq': 'CQ:other_event'},
        ],
    },
}

MAPPING = collections.OrderedDict([
    ('D019-D020-D024-D026', RULE_FAMILY),
    ('D186', D186),
    # D188, the candidates: new schemes only, so no record is recoded. EMPTY, and meant to stay so.
    ('D188', {'proposal': 'D188 (candidates; no recode)', 'schemes': {}}),
    ('GAME', GAME),
])

# ---------------------------------------------------------------------------------------------------------------
# Formulas and their English, as validate.py reads and renders them.
# ---------------------------------------------------------------------------------------------------------------
GO_SPACE = '\t\n\v\f\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000'
VAR = re.compile(r'\b[A-Z][A-Za-z0-9_]*\b')


def nows(f):
    return re.sub('[' + re.escape(GO_SPACE) + ']+', '', f or '') if isinstance(f, str) else f


def subst(f, b):
    return VAR.sub(lambda m: b[m.group(0)] if isinstance(b.get(m.group(0)), str) else m.group(0), f)


def variables(f):
    return set(VAR.findall(f))


def go_render(tmpl, args):
    """validate.py's go_render: the template filled as Go's language.Render fills it, or None where it refuses."""
    out, used, nxt, i, n = [], set(), 0, 0, len(args)
    while i < len(tmpl):
        if tmpl[i] != '%':
            out.append(tmpl[i])
            i += 1
            continue
        i += 1
        if i >= len(tmpl):
            return None
        if tmpl[i] == '%':
            out.append('%')
            i += 1
            continue
        index = nxt
        if tmpl[i] == '[':
            i += 1
            begin = i
            while i < len(tmpl) and '0' <= tmpl[i] <= '9':
                i += 1
            if begin == i or i >= len(tmpl) or tmpl[i] != ']':
                return None
            k = int(tmpl[begin:i])
            if k < 1 or k > n:
                return None
            index = k - 1
            i += 1
        if i >= len(tmpl) or tmpl[i] != 's' or not 0 <= index < n:
            return None
        used.add(index)
        out.append(args[index])
        nxt = index + 1
        i += 1
    return ''.join(out) if len(used) == n else None


def parse(f):
    """A formula as a tree: ('neg', t), ('cmp', name, [args]) or ('atom', name); None if it is not one."""
    pos = [0]

    def term():
        if f.startswith('¬', pos[0]):
            pos[0] += 1
            t = term()
            return None if t is None else ('neg', t)
        m = re.compile(r'[A-Za-z_][A-Za-z0-9_]*').match(f, pos[0])
        if not m:
            return None
        pos[0] = m.end()
        if pos[0] < len(f) and f[pos[0]] == '(':
            pos[0] += 1
            args = []
            while True:
                a = term()
                if a is None:
                    return None
                args.append(a)
                if pos[0] < len(f) and f[pos[0]] == ',':
                    pos[0] += 1
                    continue
                if pos[0] < len(f) and f[pos[0]] == ')':
                    pos[0] += 1
                    return ('cmp', m.group(0), args)
                return None
        return ('atom', m.group(0))

    t = term()
    return t if t is not None and pos[0] == len(f) else None


class English:
    """walton.yml's English for a formula: R21's (the template filled with the words, each in single quotes) for one
    predicate over known atoms, else the templates of its parts, nested statements in double quotes."""

    def __init__(self, lang, words):
        self.lang, self.words, self.fallback = lang, words, []

    def __call__(self, f):
        f = nows(f)
        m = re.fullmatch(r'([a-z_][a-z0-9_]*)\(([^()]*)\)', f)
        if m:
            atoms = m.group(2).split(',')
            tmpl = self.lang.get('%s/%d' % (m.group(1), len(atoms)))
            if isinstance(tmpl, str) and all(a in self.words for a in atoms):
                out = go_render(tmpl, ["'" + self.words[a] + "'" for a in atoms])
                if out is not None:
                    return out
        t = parse(f)
        if t is None:
            self.fallback.append(f)
            return f
        s = self.say(t, 0).strip()
        s = s[:1].upper() + s[1:] if s[:1].isalpha() else s
        return s if s.endswith(('.', '?', '!')) else s + '.'

    def word(self, a):
        if a in self.words:
            return self.words[a]
        self.fallback.append(a)
        return a.replace('_', ' ')

    def say(self, t, depth):
        if t[0] == 'neg':
            return 'it is not the case that ' + lower_first(self.say(t[1], depth))
        if t[0] == 'atom':
            return "'" + self.word(t[1]) + "'"
        name, args = t[1], t[2]
        vals = [("'" + self.word(a[1]) + "'") if a[0] == 'atom' else '"' + self.say(a, depth + 1) + '"' for a in args]
        tmpl = self.lang.get('%s/%d' % (name, len(args)))
        out = go_render(tmpl, vals) if isinstance(tmpl, str) else None
        if out is None:
            self.fallback.append(name + '/%d' % len(args))
            return name + '(' + ', '.join(vals) + ')'
        out = out.rstrip('.')
        return lower_first(out) if depth > 0 and not tmpl.startswith('%') else out


def lower_first(s):
    return s[:1].lower() + s[1:] if len(s) > 1 and s[:1].isupper() and s[1:2].islower() else s


def replace_in(formula, old, new):
    """formula with each occurrence of the compact formula old, whole or nested, made new (None: none)."""
    g = nows(formula)
    pat = r'(?<![A-Za-z0-9_])' + re.escape(old) + (r'(?![A-Za-z0-9_(])' if re.fullmatch(r'[A-Za-z_]\w*', old) else '')
    h = re.sub(pat, lambda m: new, g)
    return h if h != g else None


def sha(path):
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def item_rev(it):
    """validate.py's item revision: the item without its adjudication and verification, canonical."""
    x = {k: v for k, v in it.items() if k not in ('adjudication', 'verified')}
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()


# ---------------------------------------------------------------------------------------------------------------
# The recode.
# ---------------------------------------------------------------------------------------------------------------
def schemes_of_table():
    """Every scheme the table maps, with its section (a scheme in two sections is refused)."""
    out = {}
    for key, sec in MAPPING.items():
        for sid, m in sec['schemes'].items():
            if sid in out:
                raise SystemExit('the table maps %s in two sections (%s, %s)' % (sid, out[sid][0], key))
            out[sid] = (key, sec, m)
    return out


def shape(formulas, b, role_keys=ROLES):
    """The (role, compact formula) multiset of a scheme's formulas with bindings b, those whose variables b binds."""
    return collections.Counter((role, nows(subst(f, b))) for role, key in role_keys for f in formulas.get(key) or []
                               if all(isinstance(b.get(v), str) for v in variables(f)))


def premises_of(ins):
    return collections.Counter((p.get('role'), nows(p.get('formula'))) for p in ins.get('premises') or [])


class Recode:
    def __init__(self, walton, lex, readings, alternatives):
        self.walton = walton
        self.W = {s['id']: s for s in walton['argument_schemes']}
        self.lang = walton.get('language') or {}
        self.lex = lex
        self.readings = readings
        self.alternatives = alternatives
        self.table = schemes_of_table()
        self.edits = []      # (path, kind, before, after): every change, for the self-check and the report
        self.mapped = []
        self.carried = []
        self.needs = []
        self.asked = []
        self.fallback = []

    # -- edits, recorded so that they can be undone ------------------------------------------------------------
    def set(self, doc, path, value):
        parent = get(doc, path[:-1])
        before = parent[path[-1]] if (isinstance(parent, dict) and path[-1] in parent) or isinstance(parent, list) else MISSING
        if before is not MISSING and before == value:
            return
        self.edits.append((list(path), 'set', before if before is MISSING else copy.deepcopy(before), copy.deepcopy(value)))
        parent[path[-1]] = value

    def append(self, doc, path, value):
        lst = get(doc, path)
        self.edits.append((list(path) + [len(lst)], 'insert', None, copy.deepcopy(value)))
        lst.append(value)

    def remove(self, doc, path):
        lst = get(doc, path[:-1])
        self.edits.append((list(path), 'delete', copy.deepcopy(lst[path[-1]]), None))
        del lst[path[-1]]

    # -- one record ----------------------------------------------------------------------------------------------
    def run(self, doc):
        out = copy.deepcopy(doc)
        changed = {}   # (claim, instance) -> {old compact formula: new compact formula}
        for i, it in enumerate(out.get('items') or []):
            claim = it.get('kialo_claim_id')
            proposed = it.get('proposed_atoms') if isinstance(it.get('proposed_atoms'), dict) else {}
            english = English(self.lang, dict(proposed, **self.lex) if proposed else self.lex)
            for j, ins in enumerate(it.get('instances') or []):
                m = self.instance(out, ['items', i, 'instances', j], claim, ins, english)
                if m:
                    changed[(claim, ins.get('id'))] = m
                self.alternative(out, ['items', i, 'instances', j], claim, ins)
            self.fallback += english.fallback
        self.carry(out, changed)
        self.questions(out)
        return out

    def questions(self, doc):
        """The game's section: a challenge or a role naming the book's question where the game now asks its own."""
        rules = {}
        for key, sec in MAPPING.items():
            for wid, qs in (sec.get('questions') or {}).items():
                rules.setdefault(wid, []).extend((key, q) for q in qs)
        if not rules:
            return
        items = doc.get('items') or []
        by_id = {}
        for it in items:
            for x in it.get('instances') or []:
                by_id[x.get('id')] = x

        def asks(ins, formula):
            """The (section, rule) whose game question is asked at formula of ins, or None."""
            if not isinstance(ins, dict) or not isinstance(formula, str):
                return None
            f = nows(formula)
            for key, q in rules.get((ins.get('scheme') or {}).get('walton_id'), []):
                if q['locus'] == 'conclusion':
                    if f == nows((ins.get('conclusion') or {}).get('formula')):
                        return key, q
                elif any(p.get('role') == q['locus'] and nows(p.get('formula')) == f for p in ins.get('premises') or []):
                    t = parse(f)
                    if t is not None and t[0] == 'cmp' and t[1] == q['predicate']:
                        return key, q
            return None

        for i, it in enumerate(items):
            claim = it.get('kialo_claim_id')
            for k, c in enumerate(it.get('challenges') or []):
                hit = asks(by_id.get(c.get('instance')), c.get('formula'))
                if hit and c.get('cq') == hit[1]['cq'] and not c.get('wag_cq'):
                    self.set(doc, ['items', i, 'challenges', k, 'wag_cq'], hit[1]['wag_cq'])
                    self.asked.append({'claim': claim, 'where': 'challenge', 'instance': c.get('instance'),
                                       'cq': c.get('cq'), 'wag_cq': hit[1]['wag_cq'], 'section': hit[0]})
            role = it.get('role') if isinstance(it.get('role'), dict) else {}
            t = it.get('target') if isinstance(it.get('target'), dict) else {}
            a = t.get('actual') if isinstance(t.get('actual'), dict) else None
            if a and role.get('kind') == 'cq_answer' and a.get('part') != 'conclusion':
                hit = asks(by_id.get(a.get('instance')), a.get('formula'))
                if hit and hit[1]['locus'] == a.get('part') and role.get('cq') == hit[1]['cq']:
                    self.set(doc, ['items', i, 'role', 'cq'], hit[1]['wag_cq'])
                    self.asked.append({'claim': claim, 'where': 'role', 'instance': a.get('instance'),
                                       'cq': hit[1]['cq'], 'wag_cq': hit[1]['wag_cq'], 'section': hit[0]})
            for j, o in enumerate(t.get('other_kialo_parents') if isinstance(t.get('other_kialo_parents'), list) else []):
                if not isinstance(o, dict) or o.get('role') != 'cq_answer' or o.get('part') == 'conclusion':
                    continue
                hit = asks(by_id.get(o.get('instance')), o.get('formula'))
                if hit and hit[1]['locus'] == o.get('part') and o.get('cq') == hit[1]['cq']:
                    self.set(doc, ['items', i, 'target', 'other_kialo_parents', j, 'cq'], hit[1]['wag_cq'])
                    self.asked.append({'claim': claim, 'where': 'another parent', 'instance': o.get('instance'),
                                       'cq': hit[1]['cq'], 'wag_cq': hit[1]['wag_cq'], 'section': hit[0]})

    def instance(self, doc, path, claim, ins, english):
        s = ins.get('scheme') or {}
        wid = s.get('walton_id')
        if wid not in self.table:
            return None
        key, sec, m = self.table[wid]
        iid = ins.get('id')
        b = ins.get('bindings') if isinstance(ins.get('bindings'), dict) else {}
        fragment = s.get('fit') == 'fragment'
        now = self.W.get(wid)
        if now is not None and self.matches(ins, now, b, fragment) and (fragment or not self.matches(ins, m.get('before') or {}, b, fragment)):
            return None  # already in walton.yml's present form
        if 'before' in m and not self.matches(ins, m['before'], b, fragment):
            raise SystemExit('%s: %s (%s) is neither change 5\'s form of its scheme nor walton.yml\'s: not this '
                             'recode\'s to repair' % (claim, iid, wid))
        form = None
        if 'forms' in m:
            r = self.readings.get(iid)
            if r is not None and r.get('claim') == claim and r.get('bindings') == b and r.get('form') in m['forms']:
                form = r['form']
            else:
                why = m['reading']
                if r is not None:
                    why += '; the reading given for it (%s) does not pin this coding (its claim or bindings differ)' % r.get('by')
                self.needs.append({'claim': claim, 'instance': iid, 'walton_id': wid, 'section': key,
                                   'needed_for_validity': wid not in self.W, 'why': why})
                return None
        elif 'reading' in m:
            self.needs.append({'claim': claim, 'instance': iid, 'walton_id': wid, 'section': key,
                               'needed_for_validity': self.W.get(wid) is not None and not self.matches(ins, self.W[wid], b, fragment),
                               'why': m['reading']})
            return None
        spec = m['forms'][form] if form else m
        new_b = {v: b[v] for v in spec['variables'] if v in b} if form or 'variables' in spec else b
        fmap, what = {}, []
        if form:
            self.set(doc, path + ['scheme', 'walton_id'], form)
            self.set(doc, path + ['bindings'], new_b)
            what.append('%s read as %s (%s)' % (wid, form, self.readings[iid].get('by')))
        elif new_b != b:
            # a variable the new form drops, in no formula of it (D186: illustration's X)
            self.set(doc, path + ['bindings'], new_b)
            what.append('bindings %s' % ', '.join(sorted(new_b)))
        for role, old in spec.get('remove') or []:
            o = nows(subst(old, b))
            for k, p in reversed(list(enumerate(ins.get('premises') or []))):
                if p.get('role') == role and nows(p.get('formula')) == o:
                    self.remove(doc, path + ['premises', k])
                    what.append('%s %s removed' % (role, old))
                    break
        for role, old, new in spec.get('rename') or []:
            o, n = nows(subst(old, b)), nows(subst(new, new_b))
            for k, p in enumerate(ins.get('premises') or []):
                if p.get('role') == role and nows(p.get('formula')) == o:
                    self.set(doc, path + ['premises', k, 'formula'], n)
                    if 'en' in p:
                        self.set(doc, path + ['premises', k, 'en'], english(n))
                    fmap[o] = n
                    what.append('%s %s -> %s' % (role, old, new))
        if spec.get('conclusion'):
            old, new = spec['conclusion']
            o, n = nows(subst(old, b)), nows(subst(new, new_b))
            c = ins.get('conclusion') or {}
            if nows(c.get('formula')) == o:
                self.set(doc, path + ['conclusion', 'formula'], n)
                if 'en' in c and 'conclusion' not in (spec.get('keep_english') or []):
                    self.set(doc, path + ['conclusion', 'en'], english(n))
                fmap[o] = n
                what.append('conclusion %s -> %s' % (old, new))
        if not fragment:
            for role, f in spec.get('add') or []:
                g = nows(subst(f, new_b))
                if variables(g):
                    raise SystemExit('%s: %s binds no atom for %s' % (claim, iid, f))
                note = (m.get('added_note') or sec['added_note']).format(
                    role=role, decisions=m['decisions'], why=m.get('why', ''),
                    unless=', unless the claim states it' if role == 'premise' else '')
                self.append(doc, path + ['premises'], {'en': english(g), 'formula': g, 'note': note, 'role': role,
                                                       'status': 'supplied'})
                what.append('%s %s added, supplied' % (role, f))
        if isinstance(ins.get('note'), str) and fmap:
            note = ins['note']
            for o, n in sorted(fmap.items(), key=lambda x: -len(x[0])):
                note = re.sub(r'(?<![A-Za-z0-9_])' + re.escape(o) + r'(?![A-Za-z0-9_(])', lambda _: n, note)
            if note != ins['note']:
                self.set(doc, path + ['note'], note)
                what.append('note: its formulas as they now are')
        entry = {'claim': claim, 'instance': iid, 'walton_id': wid, 'now': form or wid, 'section': key, 'what': what}
        if spec.get('check'):
            entry['check'] = spec['check']  # a mapping made, whose result the record's reader should check
        self.mapped.append(entry)
        return fmap

    def matches(self, ins, formulas, b, fragment):
        want = shape(formulas, b)
        got = premises_of(ins)
        concl = [nows(subst(c, b)) for c in formulas.get('conclusions') or []]
        # D167: instance(x,G) may be written G(x), G a value word (validate.py's value_word_reading, which checks
        # the word against the case's contraries; the recode leaves the conclusion as it is written)
        concl += ['%s(%s)' % (m.group(2), m.group(1)) for m in
                  (re.fullmatch(r'instance\(([^(),]+),([^(),]+)\)', c) for c in concl) if m]
        c = nows((ins.get('conclusion') or {}).get('formula'))
        if fragment:
            return not (got - want) and (c in concl or c in ('', None))
        return got == want and c in concl and set(b) == set(formulas.get('variables') or [])

    def alternative(self, doc, path, claim, ins):
        alts = (ins.get('scheme') or {}).get('alternatives')
        for k, a in enumerate(alts if isinstance(alts, list) else []):
            aid = a.get('walton_id') if isinstance(a, dict) else a
            if aid not in self.table or aid in self.W:
                continue
            form = self.alternatives.get(ins.get('id'))
            m = self.table[aid][2]
            if form and form in (m.get('forms') or {}):
                self.set(doc, path + ['scheme', 'alternatives', k] + (['walton_id'] if isinstance(a, dict) else []), form)
                self.mapped.append({'claim': claim, 'instance': ins.get('id'), 'walton_id': 'alternative ' + aid,
                                    'now': form, 'section': self.table[aid][0],
                                    'what': ['alternative %s read as %s' % (aid, form)]})
            else:
                self.needs.append({'claim': claim, 'instance': ins.get('id'), 'walton_id': 'alternative ' + aid,
                                   'section': self.table[aid][0], 'needed_for_validity': False,
                                   'why': 'an alternative names %s, retired: which form it meant is a reading '
                                          '(nothing checks an alternative\'s id)' % aid})

    def carry(self, doc, changed):
        """A changed formula wherever else it occurs: the claim's other instances, the claim's challenges at a changed
        instance, and any claim's target at one."""
        items = doc.get('items') or []
        by_claim = collections.defaultdict(dict)
        for (claim, iid), m in changed.items():
            by_claim[claim].update(m)
        for i, it in enumerate(items):
            claim = it.get('kialo_claim_id')
            m = by_claim.get(claim)
            if not m:
                continue
            for j, ins in enumerate(it.get('instances') or []):
                if (claim, ins.get('id')) in changed:
                    continue
                for k, p in enumerate(ins.get('premises') or []):
                    was = p.get('formula')
                    new = self.replaced(was, m)
                    if new is not None:
                        self.set(doc, ['items', i, 'instances', j, 'premises', k, 'formula'], new)
                        changed.setdefault((claim, ins.get('id')), {})[nows(was)] = new
                        self.carried.append({'claim': claim, 'instance': ins.get('id'), 'where': 'premise',
                                             'was': was, 'now': new})
        for i, it in enumerate(items):
            claim = it.get('kialo_claim_id')
            for k, c in enumerate(it.get('challenges') or []):
                m = changed.get((claim, c.get('instance')))
                was = c.get('formula')
                new = self.replaced(was, m) if m else None
                if new is not None:
                    self.set(doc, ['items', i, 'challenges', k, 'formula'], new)
                    self.carried.append({'claim': claim, 'instance': c.get('instance'), 'where': 'challenge',
                                         'was': was, 'now': new})
            for tpath, t in targets(it, ['items', i]):
                at = t.get('claim') if 'claim' in t else t.get('claim_id')
                m = changed.get((at, t.get('instance')))
                was = t.get('formula')
                new = self.replaced(was, m) if m else None
                if new is not None:
                    self.set(doc, tpath + ['formula'], new)
                    self.carried.append({'claim': at, 'instance': t.get('instance'), 'where': 'the target of ' + str(claim),
                                         'was': was, 'now': new})

    def replaced(self, formula, m):
        if not isinstance(formula, str) or not m:
            return None
        g = nows(formula)
        if g in m:
            return m[g]
        out = g
        for o, n in sorted(m.items(), key=lambda x: -len(x[0])):
            r = replace_in(out, o, n)
            if r is not None:
                out = r
        return out if out != g else None


MISSING = object()


def get(doc, path):
    for k in path:
        doc = doc[k]
    return doc


def targets(it, base):
    """Every target object of an item ({claim, instance, part, formula}), with its path."""
    t = it.get('target') if isinstance(it.get('target'), dict) else {}
    if isinstance(t.get('actual'), dict):
        yield base + ['target', 'actual'], t['actual']
    for key in ('other_kialo_parents', 'accepted'):
        for k, o in enumerate(t.get(key) if isinstance(t.get(key), list) else []):
            if isinstance(o, dict):
                yield base + ['target', key, k], o


def undo(out, edits):
    back = copy.deepcopy(out)
    for path, kind, before, after in reversed(edits):
        parent = get(back, path[:-1])
        if kind == 'insert':
            if parent[path[-1]] != after:
                return None
            del parent[path[-1]]
        elif kind == 'delete':
            parent.insert(path[-1], copy.deepcopy(before))
        elif before is MISSING:
            del parent[path[-1]]
        else:
            parent[path[-1]] = copy.deepcopy(before)
    return back


def fix_carried_english(out, rc):
    """A carried premise's English, rendered again from the template for its new formula."""
    for path, kind, before, after in list(rc.edits):
        if kind == 'set' and path[-1] == 'formula' and path[-3] == 'premises':
            p = get(out, path[:-1])
            if 'en' in p and nows(p['formula']) == after:
                it = get(out, path[:2])
                proposed = it.get('proposed_atoms') if isinstance(it.get('proposed_atoms'), dict) else {}
                english = English(rc.lang, dict(proposed, **rc.lex) if proposed else rc.lex)
                en = english(after)
                rc.fallback += english.fallback
                if p['en'] != en:
                    rc.set(out, path[:-1] + ['en'], en)


def recode(doc, walton, lex, readings, alternatives):
    """(the recoded copy of doc, its Recode, with the edits, the mapped, the carried and the readings needed)."""
    rc = Recode(walton, lex, readings, alternatives)
    out = rc.run(doc)
    fix_carried_english(out, rc)
    return out, rc


def check(doc, out, rc, walton, lex, readings, alternatives):
    """The run's own checks; a line saying what failed, or None."""
    a, b = doc.get('items') or [], out.get('items') or []
    if [x.get('kialo_claim_id') for x in a] != [x.get('kialo_claim_id') for x in b]:
        return 'the claims or their order changed'
    if undo(out, rc.edits) != doc:
        return 'with every change undone, the output is not the input'
    again, rc2 = recode(out, walton, lex, readings, alternatives)
    if rc2.edits or again != out:
        return 'a second run would change more'
    return None


def dumps(doc, like, final_newline=None):
    """doc written as the input was: indent 1, its key order, its final newline if it had one."""
    nl = like.endswith('\n') if final_newline is None else final_newline
    return json.dumps(doc, ensure_ascii=False, indent=1) + ('\n' if nl else '')


def load_readings(arg):
    """(readings by instance id, alternatives by instance id, what was given)."""
    if not arg:
        return {}, {}, None
    if arg == 'gold':
        return dict(RULE_FAMILY['gold_readings']), dict(RULE_FAMILY['gold_alternatives']), 'gold'
    with open(arg, encoding='utf-8') as fh:
        r = json.load(fh)
    if not isinstance(r, dict) or r.get('format') != READINGS_FORMAT or not isinstance(r.get('readings'), dict):
        raise SystemExit('%s is not a readings file (%s)' % (arg, READINGS_FORMAT))
    for iid, x in r['readings'].items():
        if not (isinstance(x, dict) and isinstance(x.get('claim'), str) and isinstance(x.get('form'), str)
                and isinstance(x.get('bindings'), dict) and x.get('by') and x.get('why')):
            raise SystemExit('%s: %s: a reading names its claim, its form, the bindings it reads, by whom and why'
                             % (arg, iid))
    return r['readings'], dict(r.get('alternatives') or {}), arg


def report_of(rc, extra):
    by = collections.Counter(x['walton_id'] for x in rc.mapped)
    rep = dict(extra)
    rep.update({
        'table': {k: sorted(s['schemes']) for k, s in MAPPING.items()},
        'counts': {'mapped': len(rc.mapped), 'mapped_by_scheme': dict(sorted(by.items())),
                   'questions_named': len(rc.asked),
                   'carried': len(rc.carried),
                   'needs_a_reading': len(rc.needs),
                   'needs_a_reading_for_validity': sum(1 for x in rc.needs if x['needed_for_validity']),
                   'to_check': sum(1 for x in rc.mapped if x.get('check')),
                   'changes': len(rc.edits)},
        'mapped': rc.mapped, 'carried': rc.carried, 'needs_a_reading': rc.needs, 'questions_named': rc.asked,
        'english_not_from_a_template': sorted(set(rc.fallback)),
    })
    return rep


def load_walton():
    with open(WALTON_PATH, encoding='utf-8') as fh:
        walton = yaml.safe_load(fh)
    W = {s['id'] for s in walton['argument_schemes']}
    for sid, (key, sec, m) in schemes_of_table().items():
        for form in (m.get('forms') or {}):
            if form not in W:
                raise SystemExit('%s has no %s: apply proposal %s to walton.yml first' % (WALTON_PATH, form, sec['proposal']))
    return walton


# ---------------------------------------------------------------------------------------------------------------
# Gold mode.
# ---------------------------------------------------------------------------------------------------------------
GOLD_SHA256 = 'a3a469e11e2ea96ba76004b4bad35fe71db758a5ee40abe76206e87e56204b66'
BACK_TO_REVIEW = ('13292.46', '13292.29')  # their coding changes (rule read as rule_prescriptive)


def gold_mode(report_path):
    if sha(GOLD) != GOLD_SHA256:
        raise SystemExit('%s is not the gold this recode was written for (sha256 %s…): recoded already?'
                         % (GOLD, GOLD_SHA256[:12]))
    with open(GOLD, encoding='utf-8') as fh:
        raw = fh.read()
    gold = json.loads(raw)
    with open(LEX, encoding='utf-8') as fh:
        lex = json.load(fh)
    walton = load_walton()
    readings, alternatives, given = load_readings('gold')
    out, rc = recode(gold, walton, lex, readings, alternatives)
    why = check(gold, out, rc, walton, lex, readings, alternatives)
    if why:
        raise SystemExit('the gold: refused, its own check failed: ' + why)
    if any(x['needed_for_validity'] for x in rc.needs):
        raise SystemExit('the gold: a recode needs a reading the proposal does not make: %s' % rc.needs)
    before = {it['kialo_claim_id']: item_rev(it) for it in gold['items']}
    done = collections.OrderedDict()
    for x in rc.mapped:
        done.setdefault(x['claim'], []).append(x)
    for x in rc.carried:
        done.setdefault(x['claim'], [])
    G = {it['kialo_claim_id']: it for it in out['items']}
    WHAT = {
        '13292.46': ("its rule instance read as rule_prescriptive, as proposal D019-D020-D024-D026 reads the gold "
                     "(D026: the evaluation part, a higher rate on beef, is the rule's content, read as the conduct): "
                     "its rule premise rule_conduct(A,C), its conclusion is_required(C), E dropped; the challenge at "
                     "its rule premise follows. Its coding changed, so back to review"),
        '13292.29': ("its secondary rule instance read as rule_prescriptive, as the proposal reads the gold (the "
                     "liberty to choose is the rule's content, read as the conduct): rule_conduct(A,C), concluding "
                     "is_required(C), E dropped; #2's premise that carries #1's conclusion carries "
                     "is_required(state_stays_out_of_meat_eating), the challenge at the rule premise follows, and #2's "
                     "alternative rule is rule_prescriptive. Its coding changed, so back to review"),
        '13292.190': ("its alternative rule named rule_prescriptive, the form it means (tax design, a conduct; the "
                      "proposal's reading); its coding unchanged"),
        # D186 (recode_d186.py's words)
        '13292.104': ("alternative_normative's formulas mapped (proposal D186; D017, D016): can_be_required to "
                      "exclusive_requirement_alternatives, not_required to the negation of is_required; its coding "
                      "unchanged"),
        '13292.2': "the new exception of its scheme (proposal D186; D032), supplied; its coding unchanged",
        '13292.4': "the new exception of its scheme (proposal D186; D032), supplied; its coding unchanged",
        '13292.8': "the new exception of its scheme (proposal D186; D032), supplied; its coding unchanged",
    }
    # Why an agreement is carried, and the record, for an item whose coding the recode leaves as it was.
    CARRIED = {
        '13292.190': ("none: the proposal renames a retired scheme an alternative named, not this item's coding",
                      'docs/proposals/D019-D020-D024-D026.yml; docs/kialo-batch2/recode_c6.py'),
        '13292.104': ("none: proposal D186 changes the catalogue, not this item's coding",
                      'docs/proposals/D186.yml; docs/kialo-batch2/recode_c6.py'),
        '13292.2': ("none: proposal D186 changes the catalogue, not this item's coding",
                    'docs/proposals/D186.yml; docs/kialo-batch2/recode_c6.py'),
        '13292.4': ("none: proposal D186 changes the catalogue, not this item's coding",
                    'docs/proposals/D186.yml; docs/kialo-batch2/recode_c6.py'),
        '13292.8': ("none: proposal D186 changes the catalogue, not this item's coding",
                    'docs/proposals/D186.yml; docs/kialo-batch2/recode_c6.py'),
    }
    for x in rc.asked:
        done.setdefault(x['claim'], [])
    if sorted(done) != sorted(WHAT):
        raise SystemExit('the gold: the items changed are %s, not the ones this recode was written for' % sorted(done))
    for cid in done:
        fields = sorted({'instances'} | ({'challenges'} if any(x['claim'] == cid and x['where'] == 'challenge'
                                                                for x in rc.carried) else set()))
        G[cid]['adjudication'].setdefault('recoded', []).append(
            {'date': WHEN, 'by': BY, 'fields': fields, 'what': WHAT[cid]})
    out['history'].append({
        'date': WHEN, 'by': BY,
        'what': ("Change 6's recode, every section of recode_c6.py at once, from the gold of change 5. The rule family "
                 "(proposal D019-D020-D024-D026, version 6; walton.yml through edits.py, RULES_F20): rule is retired "
                 "for its two forms (D026), and the gold's two rule instances, 13292.46#1 and 13292.29#1, are read as "
                 "rule_prescriptive, the proposal's reading; 13292.29#2's premise carries "
                 "is_required(state_stays_out_of_meat_eating), the two challenges at their rule premises follow, and "
                 "the alternatives that named rule, 13292.190#1's and 13292.29#2's, name rule_prescriptive. The "
                 "catalogue fixes (proposal D186; CHANGE6_D186), as recode_d186.py mapped them, which this script "
                 "replaces: alternative_normative's premise is exclusive_requirement_alternatives(A,B) and its "
                 "conclusion the negation of is_required(B) (D017, D016), mapped in its one instance, 13292.104#3; "
                 "verbal_classification gains the exception doubtful_classification(F,G) (D032), which each of its "
                 "instances lists, status supplied (13292.2, 13292.4 and 13292.8). The candidates (proposal D188) "
                 "recode nothing, and the game's analogy (item A5) names no question of the gold anew. No other item "
                 "uses a changed scheme. 13292.46 and 13292.29 go back to review in d086-rounds.json; the agreements "
                 "of 13292.190, 13292.104, 13292.2, 13292.4 and 13292.8 are carried, an exchange 'change 6' saying "
                 "why. The pins renewed (walton.yml, links.json, positions.json, the game's NASCQ files, and "
                 "retired.json, which validate.py reads since).")})
    rounds = json.load(open(ROUNDS, encoding='utf-8'))
    R = rounds['claims']
    for cid in done:
        e = R[cid]
        if e['review'] != 'agreed' or e['agreed_rev'] != before[cid]:
            raise SystemExit('%s: not agreed at the revision it had before this recode (%s): the recode stops'
                             % (cid, e['review']))
        if cid in BACK_TO_REVIEW:
            was = e['agreed_by']
            e.setdefault('exchanges', []).append({
                'exchange': 'change 6', 'date': WHEN, 'draft': e['draft'] + 1,
                'reviewer': 'not yet: the recode changes its coding, which is reviewed again',
                'developer': WHAT[cid] + '; the agreement of ' + e['agreed_date'] + ' (' + was + ') is not carried',
                'record': 'docs/proposals/D019-D020-D024-D026.yml; docs/kialo-batch2/recode_c6.py'})
            e.update(draft=e['draft'] + 1, review='not reviewed', agreed_rev=None, agreed_by=None, agreed_date=None,
                     objections=[])
        else:
            reviewer, record = CARRIED[cid]
            e.update(agreed_rev=item_rev(G[cid]), agreed_date=WHEN)
            e.setdefault('exchanges', []).append({
                'exchange': 'change 6', 'date': WHEN, 'draft': e['draft'],
                'reviewer': reviewer,
                'developer': WHAT[cid] + ', so the agreement (' + e['agreed_by'] + ') is carried to the new revision',
                'record': record})
    left = [c for c, e in R.items() if e['review'] == 'agreed' and e['agreed_rev'] != item_rev(G[c])]
    if left:
        raise SystemExit('agreed at another revision than they have: %s' % left)
    text = dumps(out, raw, final_newline=False)
    with open(ROUNDS, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(rounds, indent=1, ensure_ascii=False) + '\n')
    with open(GOLD, 'w', encoding='utf-8') as fh:
        fh.write(text)
    print('%d instances mapped, %d formulas carried, %d questions named, in %d items (%s); back to review: %s; checking '
          'the gold (validate.py --repin)' % (len(rc.mapped), len(rc.carried), len(rc.asked), len(done), ', '.join(done),
                                             ', '.join(BACK_TO_REVIEW)))
    run = subprocess.run([sys.executable, '-I', '-B', DOC + 'validate.py', '--repin'], capture_output=True, text=True)
    print(run.stdout.strip()[-1500:])
    if run.returncode != 0:
        raise SystemExit('validate.py refuses the recoded gold: fix it, then copy it to ' + COPY)
    shutil.copyfile(GOLD, COPY + 'gold.json')
    print('copied to', COPY)
    if report_path:
        rep = report_of(rc, {'format': FORMAT, 'mode': 'gold', 'in': GOLD, 'in_sha256': GOLD_SHA256,
                             'lexicon': LEX, 'lexicon_sha256': sha(LEX), 'walton_sha256': sha(WALTON_PATH),
                             'readings': 'gold', 'out': GOLD, 'out_sha256': sha(GOLD), 'rounds_sha256': sha(ROUNDS)})
        with open(report_path, 'w', encoding='utf-8') as fh:
            json.dump(rep, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
    return 0


# ---------------------------------------------------------------------------------------------------------------
# Copy mode.
# ---------------------------------------------------------------------------------------------------------------
def copy_mode(args):
    with open(args.input, encoding='utf-8') as fh:
        raw = fh.read()
    doc = json.loads(raw)
    if dumps(doc, raw) != raw:
        raise SystemExit('%s is not written as json.dumps(indent=1) writes it: its untouched parts would change'
                         % args.input)
    if not isinstance(doc, dict) or not isinstance(doc.get('items'), list):
        raise SystemExit('%s is not a record of items' % args.input)
    with open(args.lexicon, encoding='utf-8') as fh:
        lex = json.load(fh)
    if not isinstance(lex, dict):
        raise SystemExit('%s is not an object of atoms' % args.lexicon)
    walton = load_walton()
    readings, alternatives, given = load_readings(args.readings)
    out, rc = recode(doc, walton, lex, readings, alternatives)
    why = check(doc, out, rc, walton, lex, readings, alternatives)
    if why:
        raise SystemExit('%s: refused, its own check failed: %s' % (args.input, why))
    text = dumps(out, raw)
    if os.path.abspath(args.out) == os.path.abspath(args.input):
        raise SystemExit('the copy mode writes another file than its input')
    with open(args.out, 'w', encoding='utf-8') as fh:
        fh.write(text)
    rep = report_of(rc, {'format': FORMAT, 'mode': 'copy', 'in': args.input, 'in_sha256': sha(args.input),
                         'lexicon': args.lexicon, 'lexicon_sha256': sha(args.lexicon),
                         'walton_sha256': sha(WALTON_PATH), 'readings': given,
                         'readings_sha256': sha(given) if given and given != 'gold' else None,
                         'out': args.out, 'out_sha256': hashlib.sha256(text.encode('utf-8')).hexdigest()})
    if args.report:
        with open(args.report, 'w', encoding='utf-8') as fh:
            json.dump(rep, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
    c = rep['counts']
    print('%s: %d instances mapped, %d formulas carried, %d need a reading (%d for validity) -> %s'
          % (args.input, c['mapped'], c['carried'], c['needs_a_reading'], c['needs_a_reading_for_validity'], args.out))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('input', nargs='?')
    ap.add_argument('--gold', action='store_true', help='recode the batch-2 gold in place (gold mode)')
    ap.add_argument('--out')
    ap.add_argument('--lexicon')
    ap.add_argument('--report')
    ap.add_argument('--readings', help="a readings file (%s), or 'gold' for the proposal's readings of the batch-2 "
                                       "gold" % READINGS_FORMAT)
    args = ap.parse_args(argv)
    if args.gold:
        if args.input or args.out or args.lexicon or args.readings not in (None, 'gold'):
            ap.error("--gold takes no input, output or lexicon, and only the proposals' readings (--readings gold): it "
                     "recodes the batch-2 gold in place")
        return gold_mode(args.report)
    if not (args.input and args.out and args.lexicon):
        ap.error('the copy mode needs IN, --out and --lexicon (or --gold)')
    return copy_mode(args)


if __name__ == '__main__':
    sys.exit(main())
