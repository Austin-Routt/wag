"""The replay's routes of 11 December (the playability report, sections 3.5, 3.7 and 3.8; its section 3.4 is
test_to_wag_discussion.py's RC14b), on a made-up discussion, with a stand-in for the game that instantiates its
schemes as the engine does: cases RT1-RT3, every instance of a claim is played, so that a reply to a secondary
instance has a target (a chain); RT4-RT5, a thesis-independent scheme's conclusion is bound to its target's whole
formula, and a sign at a practical target is played as a subargument; RT6-RT7, a repeated challenge that gives a
reason is an argument for the negation of the premise it doubts, and an undercutter of an argument whose question
refuses Other declares that it attacks something else (D099 (4)).

usage: python3 -I test_to_wag_routes.py
"""
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True  # no __pycache__ beside to_wag.py: the tree stays clean
spec = importlib.util.spec_from_file_location('replay', Path(__file__).resolve().parent / 'to_wag.py')
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)

CLAIM = 'should_be_performed(tax_meat)'

# The stand-in's schemes: game id -> (Carneades id, conclusion, premises, exceptions, thesis-independent, answer
# variable). Variables are {X}; a conclusion that is a variable alone is bound to the statement a move is about.
SCHEMES = {
    'AS:negative_consequences': ('negative_consequences', '¬should_be_performed({A})', ['brings_about({A},{G})', 'bad({G})'],
                                 ['good_outweighs({A},{G})'], False, None),
    'AS:positive_consequences': ('positive_consequences', 'should_be_performed({A})', ['brings_about({A},{G})', 'good({G})'],
                                 ['bad_outweighs({A},{G})'], False, None),
    'AS:cause_to_effect': ('cause_to_effect', 'will_occur({E2})', ['has_occurred({E1})', 'causes({E1},{E2})'],
                           ['interference({E1},{E2})'], False, None),
    'AS:expert_opinion': ('expert_opinion', '{S}', ['expert({W},{D})', 'in_domain({S},{D})', 'asserts({W},{S})'],
                          ['untrustworthy({W})'], True, 'S'),
    'AS:sign': ('sign', 'true_in_situation({B})', ['finding_true({A})', 'indicated_true({B},{A})'], [], False, 'B'),
    # A practical scheme with a premise of fact, for a sign's subargument (RT5).
    'AS:practical_from_situation': ('practical_from_situation', 'should_be_performed({A})',
                                    ['true_in_situation({S})', 'brings_about({A},{G})'], [], False, None),
    'AS:bridge_possible_harm': ('bridge_from_possible_harm', '¬should_be_performed({A})',
                                ['may_be_unwise_to_perform({A},{G})', 'matters_to_decision({A},{G})'],
                                ['worth_finding_out_first({A},{G})'], False, None),
}
REFUSES_OTHER = {'AS:bridge_possible_harm': 'CQ:worth_finding_out_first'}


def free_key(text):
    words = ' '.join(text.split()).lower()
    return 'text_' + hashlib.sha1((words[:-1] if words.endswith('.') else words).encode()).hexdigest()[:16]


def neg(x):
    return x[1:] if x.startswith('¬') else '¬' + x


class Game:
    """The game, as far as these cases need it: statements on the board, arguments, the questions asked, and the
    moves' refusals by their codes (S2, S7, S9, G1, Q2, P6). As the game, it refuses a scheme's argument for a free-text
    statement (no scheme concludes one: S9), and an argument already in the graph (G1)."""

    def __init__(self, schemes):
        self.schemes = schemes
        self.statements, self.arguments, self.raised, self.active = {CLAIM}, {}, set(), 'Pro'

    def meta(self):
        return {'extended': True, 'schemes': [{'id': g, 'carneades_id': v[0], 'thesis_independent': v[4], 'answer_variable': v[5]}
                                              for g, v in self.schemes.items()] +
                [{'id': 'AS:other', 'carneades_id': 'other', 'optional': True}]}

    def free(self, text):
        t = text.strip()
        return t if t in self.statements else free_key(t)

    @staticmethod
    def atom(v):
        v = str(v).strip()
        return v if '(' in v or v.startswith('¬') or v.startswith('text_') else v.replace(' ', '_').lower()

    def fill(self, pattern, bindings):
        missing = sorted(set(re.findall(r'\{(\w+)\}', pattern)) - set(bindings))
        if missing:
            raise ValueError('S2: missing variable binding(s): [%s]' % ' '.join(missing))
        return re.sub(r'\{(\w+)\}', lambda m: self.atom(bindings[m.group(1)]), pattern)

    def make(self, conclusion, premises, exceptions, scheme):
        for aid, x in self.arguments.items():
            if (x['scheme'], x['conclusion'], sorted(x['premises'])) == (scheme, conclusion, sorted(premises)) and scheme != 'question':
                raise ValueError('G1: this argument is already in the graph as %s' % aid)
        aid = 'a%d' % (len(self.arguments) + 1)
        self.arguments[aid] = {'conclusion': conclusion, 'premises': premises, 'exceptions': exceptions, 'scheme': scheme}
        self.statements |= {conclusion, *premises, *exceptions}
        return {'accepted': True, 'arg_ids': [aid]}

    def move(self, act):
        t = act['type']
        if t == 'abstain':
            return {'accepted': True}
        try:
            return self.play(act)
        except ValueError as e:
            return {'accepted': False, 'error': str(e)}

    def play(self, act):
        t, sid, target_arg = act['type'], act.get('target_stmt_id'), act.get('target_arg_id')
        b = dict(act.get('variable_bindings') or {})
        if sid and sid not in self.statements:
            raise ValueError('S7: statement "%s" is not on the board' % sid)
        if t == 'question':
            key = (target_arg, act.get('answers_cq_id'), act.get('target_premise_id'))
            if key in self.raised:
                raise ValueError('Q2: %s has already been raised about %s' % (key[1], target_arg))
            self.raised.add(key)
            return self.make('undercut_q(%s)' % target_arg, [], [], 'question')
        if t == 'assert':
            return self.make(act['statement'], [], [], 'wag_assertion')
        if act.get('answers_cq_id') and target_arg:
            self.raised.add((target_arg, act['answers_cq_id'], act.get('target_premise_id')))
        scheme = act.get('scheme_id')
        if act.get('attack_type') == 'undercutter':
            target = self.arguments[target_arg]
            if scheme == 'AS:other' and target['scheme'] in REFUSES_OTHER and not act.get('answers_cq_id') and act.get('ground') != 'other':
                raise ValueError('P6: an undercutter of %s, whose question CQ "%s" refuses Other, declares its ground: '
                                 '"ground": "other" for an attack on something other than whether the consequence could be '
                                 'found out first' % (target_arg, REFUSES_OTHER[target['scheme']]))
            return self.make('undercut(%s)' % target_arg, [self.free(b[k]) for k in sorted(b) if k.startswith('P')], [], scheme)
        landing = None
        if sid:
            landing = sid if t == 'support' else neg(sid)
        elif act.get('target_premise_id'):
            landing = act['target_premise_id'] if t == 'support' else neg(act['target_premise_id'])
        if scheme == 'AS:other':
            premises = [self.free(b[k]) for k in sorted(b) if re.fullmatch(r'P\d', k)]
            return self.make(landing or self.free(b.get('C') or 'x'), premises, [], scheme)
        cid, concl, prem, exc, _, answer = self.schemes[scheme]
        var = re.fullmatch(r'\{(\w+)\}', concl)
        if landing is not None and var:
            if var.group(1) in b and self.atom(b[var.group(1)]) != landing:
                raise ValueError('S9: the statement fixes %s: leave %s out' % (var.group(1), var.group(1)))
            b[var.group(1)] = landing
        elif landing is not None and (landing.lstrip('¬').startswith('text_') or self.fill(concl, b) != landing):
            raise ValueError('S9: %s cannot conclude %s: its conclusion has the form %s' % (cid, landing, concl))
        conclusion = landing if landing is not None else self.fill(concl, b)
        return self.make(conclusion, [self.fill(p, b) for p in prem], [self.fill(e, b) for e in exc], scheme)


def instance(iid, walton, conclusion, premises=(), exceptions=(), bindings=None, primary=True):
    return {'id': iid, 'primary': primary, 'scheme': {'walton_id': walton, 'fit': 'reconstructed'},
            'bindings': bindings or {}, 'conclusion': {'formula': conclusion, 'en': 'the text of ' + iid},
            'premises': [{'role': 'premise', 'formula': f} for f in premises] + [{'role': 'exception', 'formula': f} for f in exceptions]}


def record(cid, target, instances, part='conclusion', formula=CLAIM, kind='independent_pro', polarity='for', cq=None,
           target_instance=None):
    return {'kialo_claim_id': cid, 'literal': ['the words of ' + cid], 'instances': instances,
            'role': {'kind': kind, 'polarity': polarity, 'cq': cq},
            'target': {'actual': {'claim': target, 'instance': target_instance or target + '#1', 'part': part, 'formula': formula}}}


THESIS = {'kialo_claim_id': 'x.1', 'literal': ['Tax meat.'], 'instances': [instance('x.1#1', 'none', CLAIM)]}


class Routes(unittest.TestCase):
    def replay(self, records, schemes=None, extra=()):
        game = Game(dict(SCHEMES if schemes is None else schemes))
        calls = []
        parents = {r['kialo_claim_id']: r['target']['actual']['claim'] for r in records}
        items = {'discussion': {'id': 'x', 'title': 'Tax', 'thesis_claim_id': 'x.1'},
                 'items': [{'kialo_claim_id': 'x.1', 'text': 'Tax meat.', 'kialo_parents': []}] +
                          [{'kialo_claim_id': c, 'text': 'the words of ' + c, 'kialo_parents': [{'claim_id': p, 'relation': 'pro'}]}
                           for c, p in parents.items()]}

        def transport(base, path, body=None):
            calls.append((path, copy.deepcopy(body)))
            if path == '/api/meta':
                return game.meta()
            if path.endswith('/export'):
                return {'data_sha256': 'stand-in'}
            if path == '/api/games':
                return {'id': 'test'}
            if '/moves?target=' in path:
                # The questions the game asks alone at each premise of the argument: CQ:evidence (T29's shape).
                target = game.arguments.get(path.rsplit('=', 1)[1]) or {}
                return [{'cq': 'CQ:evidence', 'locus': 'premise', 'stmt': p, 'question': True} for p in target.get('premises') or []]
            if path.endswith('/move'):
                res = game.move(body['action'])
                if res.get('accepted'):
                    game.active = 'Con' if game.active == 'Pro' else 'Pro'
                return {'result': res}
            return {'id': 'test', 'active': game.active, 'arguments': copy.deepcopy(game.arguments),
                    'statements': {s: {'label': 'in'} for s in game.statements}}

        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / 'annotations.json').write_text(json.dumps({'items': [THESIS] + records}))
            (p / 'items.json').write_text(json.dumps(items))
            (p / 'case.json').write_text('{}')
            argv = ['to_wag.py', str(p / 'annotations.json'), str(p / 'items.json'), 'http://stand-in',
                    '--report', str(p / 'report.json'), *extra]
            replay.WALTON_TO_WAG.clear()
            with mock.patch.object(replay, 'call', transport), mock.patch.object(sys, 'argv', argv), \
                    contextlib.redirect_stdout(io.StringIO()):
                replay.main()
            report = json.loads((p / 'report.json').read_text())
        self.game = game
        return report, {m['claim']: m for m in report['moves']}, [b['action'] for path, b in calls if path.endswith('/move')]

    # --- RT1-RT3: chains (the playability report, section 3.5) -------------------------------------------------------

    def test_rt1_a_reply_to_a_secondary_instance_is_played_at_its_argument(self):
        # 13292.180's shape: the primary argues against the thesis from a harm; its secondary, cause to effect,
        # concludes the harm's occurrence, which is no premise of the primary by its formula. It is played as an
        # argument of its own, with its scheme, after the primary (Walton 1996, p. 89; Walton and Gordon 2015, p. 517:
        # a serial argument's stages), and a reply at its exception is played there. Before, the secondary was not
        # played, and the reply was a cascade ("its target, the instance x.2#2, ... is not played").
        harm = record('x.2', 'x.1', [
            instance('x.2#1', 'negative_consequences', '¬' + CLAIM, ['brings_about(tax_meat,anemia)', 'bad(anemia)'],
                     ['good_outweighs(tax_meat,anemia)'], {'A': 'tax_meat', 'G': 'anemia'}),
            instance('x.2#2', 'cause_to_effect', 'will_occur(anemia)', ['has_occurred(less_meat)', 'causes(less_meat,anemia)'],
                     ['interference(less_meat,anemia)'], {'E1': 'less_meat', 'E2': 'anemia'}, primary=False)],
            kind='independent_con', polarity='against')
        reply = record('x.3', 'x.2', [instance('x.3#1', 'other', 'interference(less_meat,anemia)', ['iron_supplements_exist'])],
                       part='exception', formula='interference(less_meat,anemia)', kind='cq_answer', polarity='against',
                       target_instance='x.2#2')
        report, rows, moves = self.replay([harm, reply])
        sec = rows['x.2']['secondary']
        self.assertEqual([(s['instance'], s['played'], s['how'], s['integration']) for s in sec],
                         [('x.2#2', True, 'new', 'as_intended')])
        self.assertEqual(self.game.arguments[sec[0]['arg']]['conclusion'], 'will_occur(anemia)')
        self.assertEqual((rows['x.3']['played'], rows['x.3']['integration'], rows['x.3']['executed']['target_stmt']),
                         ('other', 'as_intended', 'interference(less_meat,anemia)'))
        self.assertEqual((report['secondary_played'], report['secondary_integration']), (1, {'as_intended': 1}))

    def test_rt2_a_secondary_carrying_a_premise_of_a_primary_played_with_other(self):
        # 14258.413's shape: the secondary concludes a premise of the primary, which was played with Other, so the
        # premise is on the board as free text (free_keys). The secondary is played for it, at the id the game gave it
        # (board_id); the game's scheme concludes no free text (S9), so it is played there with Other, as the main path
        # plays a claim at such a premise, and labelled as the main path labels that fallback (failed: the game has the
        # scheme). It is not made an argument of its own, which would conclude another statement and back nothing on
        # the board. A reply at its premise is played at its argument, where its Other move put that premise (free
        # text). Before, a secondary was played only after a primary played with its own scheme.
        cheaper = record('x.2', 'x.1', [
            instance('x.2#1', 'other', CLAIM, ['will_occur(cheaper_veg)', 'good(cheaper_veg)']),
            instance('x.2#2', 'cause_to_effect', 'will_occur(cheaper_veg)', ['has_occurred(tax_meat)', 'causes(tax_meat,cheaper_veg)'],
                     ['interference(tax_meat,cheaper_veg)'], {'E1': 'tax_meat', 'E2': 'cheaper_veg'}, primary=False)])
        reply = record('x.3', 'x.2', [instance('x.3#1', 'other', '¬causes(tax_meat,cheaper_veg)', ['imports_set_prices'])],
                       part='premise', formula='causes(tax_meat,cheaper_veg)', kind='premise_attack', polarity='against',
                       target_instance='x.2#2')
        report, rows, moves = self.replay([cheaper, reply])
        sec = rows['x.2']['secondary'][0]
        key = free_key('will_occur(cheaper_veg)')
        self.assertEqual((sec['played'], sec['how'], sec['premise'], sec['integration']), (True, 'other', key, 'failed'))
        self.assertEqual(len(sec['fallback_after']), 1, sec)
        self.assertTrue(sec['fallback_after'][0].startswith('statement: S9'), sec)
        self.assertEqual(self.game.arguments[sec['arg']]['conclusion'], key)
        self.assertNotIn('will_occur(cheaper_veg)', self.game.statements)
        self.assertEqual((rows['x.3']['played'], rows['x.3']['integration'], rows['x.3']['executed']['target_stmt']),
                         ('other', 'as_intended', free_key('causes(tax_meat,cheaper_veg)')))
        self.assertEqual(report['secondary_integration'], {'failed': 1})

    def test_rt3_a_secondary_whose_scheme_the_game_lacks_is_played_with_other(self):
        # The game lacks the secondary's scheme (a rule): it is played with Other, as the main path plays such a
        # claim, and labelled as the main path labels that fallback (coverage_gap); a reply at its conclusion is
        # played there.
        ruled = record('x.2', 'x.1', [
            instance('x.2#1', 'negative_consequences', '¬' + CLAIM, ['brings_about(tax_meat,anemia)', 'bad(anemia)'], (),
                     {'A': 'tax_meat', 'G': 'anemia'}),
            instance('x.2#2', 'rule', 'required(iron_intake)', ['rule_says(health_code,iron_intake)'], (), {'R': 'health_code'},
                     primary=False)], kind='independent_con', polarity='against')
        reply = record('x.3', 'x.2', [instance('x.3#1', 'other', '¬required(iron_intake)', ['no_such_code'])],
                       formula='required(iron_intake)', kind='rebuttal', polarity='against', target_instance='x.2#2')
        report, rows, moves = self.replay([ruled, reply])
        sec = rows['x.2']['secondary'][0]
        self.assertEqual((sec['played'], sec['how'], sec['integration'], sec['wag_id']), (True, 'other-new', 'coverage_gap', None))
        self.assertEqual((rows['x.3']['played'], rows['x.3']['integration']), ('other', 'as_intended'))
        self.assertEqual(report['secondary_integration'], {'coverage_gap': 1})

    def test_rt3b_an_argument_already_on_the_board_is_a_duplicate_and_its_replies_play_there(self):
        # 13292.45 and 13292.194: two amendments make the same argument (scheme, conclusion and premises). The game
        # refuses the second (G1); it is a duplicate of the first, not made again with Other, and a reply to it is
        # played at that argument. So is a stage that another claim's stage made already.
        amend = lambda cid: record(cid, 'x.1', [instance(cid + '#1', 'positive_consequences', 'should_be_performed(tax_meat_safely)',
                                                         ['brings_about(tax_meat_safely,jobs_kept)', 'good(jobs_kept)'], (),
                                                         {'A': 'tax_meat_safely', 'G': 'jobs_kept'})], kind='action_amendment')
        reply = record('x.4', 'x.3', [instance('x.4#1', 'other', '¬good(jobs_kept)', ['jobs_move_anyway'])], part='premise',
                       formula='good(jobs_kept)', kind='premise_attack', polarity='against')
        report, rows, moves = self.replay([amend('x.2'), amend('x.3'), reply])
        first, second = rows['x.2'], rows['x.3']
        self.assertEqual(first['integration'], 'as_intended')
        self.assertEqual((second['integration'], second['duplicate_of'], second['executed']), ('duplicate', first['arg'], None))
        self.assertTrue(second['played'].startswith('no: new: G1'), second['played'])
        self.assertEqual([m['type'] for m in moves if m.get('scheme_id') == 'AS:other'], ['attack'], moves)  # x.4's alone
        self.assertEqual((rows['x.4']['played'], rows['x.4']['integration']), ('other', 'as_intended'))

    def test_rt3c_a_duplicate_with_other_keeps_its_free_text_premises_for_its_stages(self):
        # 34335's shape (the stage-1 replay, 13 December): two claims bridge to the thesis by the same Other argument
        # (the same premise and conclusion, M8), each with a stage of its own that concludes that premise. The game
        # refuses the second bridge (G1): it is a duplicate of the first, whose Other move put the premise on the board
        # as free text (free_keys). The duplicate's stage is played for that premise, where the board has it, as the
        # first claim's stage is, and a reply at the stage's premise is played at its argument. Before, a duplicate
        # kept no free-text ids: its stage named the premise's formula, which is no statement of the board, the game
        # refused it (S7), and the replies to the stage were cascades.
        bridge = lambda cid, cause: record(cid, 'x.1', [
            instance(cid + '#1', 'other', CLAIM, ['will_occur(cheaper_veg)']),
            instance(cid + '#2', 'cause_to_effect', 'will_occur(cheaper_veg)',
                     ['has_occurred(%s)' % cause, 'causes(%s,cheaper_veg)' % cause], ['interference(%s,cheaper_veg)' % cause],
                     {'E1': cause, 'E2': 'cheaper_veg'}, primary=False)])
        reply = record('x.4', 'x.3', [instance('x.4#1', 'other', '¬causes(subsidy_cut,cheaper_veg)', ['subsidies_irrelevant'])],
                       part='premise', formula='causes(subsidy_cut,cheaper_veg)', kind='premise_attack', polarity='against',
                       target_instance='x.3#2')
        report, rows, moves = self.replay([bridge('x.2', 'tax_meat'), bridge('x.3', 'subsidy_cut'), reply])
        first, second = rows['x.2'], rows['x.3']
        self.assertEqual((second['integration'], second['duplicate_of']), ('duplicate', first['arg']))
        key = free_key('will_occur(cheaper_veg)')
        for row in (first, second):
            sec = row['secondary'][0]
            self.assertEqual((sec['played'], sec['how'], sec['premise'], sec['integration']), (True, 'other', key, 'failed'), sec)
            self.assertEqual(self.game.arguments[sec['arg']]['conclusion'], key)
        self.assertNotEqual(first['secondary'][0]['arg'], second['secondary'][0]['arg'])
        self.assertEqual((rows['x.4']['played'], rows['x.4']['integration'], rows['x.4']['executed']['target_stmt']),
                         ('other', 'as_intended', free_key('causes(subsidy_cut,cheaper_veg)')))
        self.assertEqual(report['secondary_integration'], {'failed': 2})


    # --- RT4-RT5: a conclusion of another form (the playability report, section 3.7) ---------------------------------

    def test_rt4_a_thesis_independent_scheme_concludes_its_targets_whole_formula(self):
        # 13292.224 and 31115.182: an expert opinion whose record binds the expert's statement S to a narrower
        # statement than its target premise. Expert opinion is thesis-independent (Pyon and Ri 2022, p. 801), as the
        # game marks it: the replay binds S to the target's whole formula, the formula its move concludes, and compares
        # the row with it, giving the record's own binding beside it (`conclusion_bound`). Before, it sent the record's
        # S, the game took it out ("leave S out"), and the row was conclusion_changed.
        parent = record('x.2', 'x.1', [instance('x.2#1', 'positive_consequences', CLAIM, ['brings_about(tax_meat,less_emissions)',
                                                                                        'good(less_emissions)'], (),
                                                 {'A': 'tax_meat', 'G': 'less_emissions'})])
        expert = record('x.3', 'x.2', [instance('x.3#1', 'expert_opinion', 'meat_tax_cuts_herd_sizes',
                                                ['expert(ipcc,emissions)', 'asserts(ipcc,meat_tax_cuts_herd_sizes)'], (),
                                                {'W': 'ipcc', 'D': 'emissions', 'S': 'meat_tax_cuts_herd_sizes'})],
                        part='premise', formula='brings_about(tax_meat,less_emissions)', kind='premise_backing')
        report, rows, moves = self.replay([parent, expert])
        m = rows['x.3']
        self.assertEqual((m['played'], m['integration'], m['conclusion_preserved']), ('statement', 'as_intended', True))
        self.assertEqual(m['conclusion_bound'], {'variable': 'S', 'annotated': 'meat tax cuts herd sizes',
                                                 'bound': 'brings_about(tax_meat,less_emissions)'})
        sent = [x for x in moves if x.get('scheme_id') == 'AS:expert_opinion']
        self.assertEqual([x['variable_bindings']['S'] for x in sent], ['brings_about(tax_meat,less_emissions)'])  # one move, bound

    def test_rt5_a_sign_at_a_practical_target_is_a_subargument_for_a_premise_of_fact(self):
        # Sign concludes that something holds, not that an action should be taken (Pyon and Ri 2022, p. 801). A sign
        # rebutting a practical conclusion is played for the premise of fact of its target's argument that its own
        # conclusion is (a chain): as intended. With no such premise, it is an argument of its own, which does not bear
        # on its target: failed, its argument on the board. Before, the game refused it at the practical target (S9),
        # and it was played with Other there.
        parent = record('x.2', 'x.1', [instance('x.2#1', 'practical_from_situation', CLAIM,
                                                ['true_in_situation(herds_shrinking)', 'brings_about(tax_meat,less_emissions)'], (),
                                                {'A': 'tax_meat', 'S': 'herds_shrinking', 'G': 'less_emissions'})])
        sign = lambda cid, b: record(cid, 'x.2', [instance(cid + '#1', 'sign', 'true_in_situation(%s)' % b,
                                                           ['finding_true(fewer_cattle_sold)', 'indicated_true(%s,fewer_cattle_sold)' % b], (),
                                                           {'A': 'fewer_cattle_sold', 'B': b})], kind='rebuttal', polarity='against')
        report, rows, moves = self.replay([parent, sign('x.3', 'herds_shrinking'), sign('x.4', 'farms_closing')])
        linked, alone = rows['x.3'], rows['x.4']
        self.assertEqual((linked['played'], linked['integration'], linked['executed']['target_stmt'], linked['subargument']),
                         ('statement', 'as_intended', 'true_in_situation(herds_shrinking)',
                          {'premise': 'true_in_situation(herds_shrinking)', 'how': 'statement'}))
        self.assertEqual((alone['played'], alone['integration'], alone['executed']['scheme_id'], alone['subargument']),
                         ('new', 'failed', 'AS:sign', {'premise': None, 'how': 'new'}))
        self.assertEqual(self.game.arguments[alone['arg']]['conclusion'], 'true_in_situation(farms_closing)')


    # --- RT6-RT7: a repeated challenge, and an undercutter (the playability report, section 3.8) ---------------------

    def test_rt6_a_repeated_challenge_that_gives_a_reason_argues_against_the_premise(self):
        # 31115.319's shape: a bare denial coded as the answer to CQ:evidence at a premise where that question was asked
        # already (Q2: the game asks a question once of an argument's premise). It gives a reason, its own statement:
        # another argument for the point the first made, the premise's negation (Walton and Gordon 2015, p. 525), with
        # Other, its reason as its premise; the record names a question the move does not ask: question_changed. Before,
        # it was the assertion of its statement against the premise.
        parent = record('x.2', 'x.1', [instance('x.2#1', 'positive_consequences', CLAIM, ['brings_about(tax_meat,less_emissions)',
                                                                                        'good(less_emissions)'], (),
                                                 {'A': 'tax_meat', 'G': 'less_emissions'})])
        deny = lambda cid, why: record(cid, 'x.2', [instance(cid + '#1', 'none', why)], part='premise',
                                       formula='brings_about(tax_meat,less_emissions)', kind='cq_answer', polarity='against',
                                       cq='CQ:evidence')
        report, rows, moves = self.replay([parent, deny('x.3', 'no_study_shows_it'), deny('x.4', 'emissions_shift_to_imports')])
        first, second = rows['x.3'], rows['x.4']
        self.assertEqual((first['played'], first['integration']), ('challenge', 'as_intended'))
        self.assertEqual((second['played'], second['integration'], second['executed']['type'], second['executed']['target_stmt']),
                         ('other', 'question_changed', 'attack', 'brings_about(tax_meat,less_emissions)'))
        self.assertEqual(second['question_change'], {'annotated': 'CQ:evidence', 'executed': None})
        self.assertTrue(second['repeated_challenge']['refused'].startswith('Q2'), second)
        self.assertEqual(self.game.arguments[second['arg']]['conclusion'], '¬brings_about(tax_meat,less_emissions)')
        self.assertIs(second['conclusion_preserved'], True)  # its statement is the argument's premise
        self.assertFalse([m for m in moves if m['type'] == 'assert'], moves)

    def test_rt7_an_undercutter_of_a_bridge_names_its_ground(self):
        # 31115.164's shape: an undercutter, coded Other, of a bridge's argument, whose question (is the consequence
        # worth finding out first?) refuses Other. The claim names no question, so it attacks something else: it says
        # so (P6's "ground": "other"), as D099 (4) keeps such an undercutter, and is played, as intended. Before, P6
        # refused it, and it was not played.
        bridge = record('x.2', 'x.1', [instance('x.2#1', 'bridge_from_possible_harm', '¬' + CLAIM,
                                                ['may_be_unwise_to_perform(tax_meat,job_losses)', 'matters_to_decision(tax_meat,job_losses)'],
                                                ['worth_finding_out_first(tax_meat,job_losses)'], {'A': 'tax_meat', 'G': 'job_losses'})],
                        kind='independent_con', polarity='against')
        under = record('x.3', 'x.2', [instance('x.3#1', 'other', None, ['every_procedure_carries_risk'])], part='inference',
                       formula=None, kind='undercutter', polarity='against')
        report, rows, moves = self.replay([bridge, under])
        m = rows['x.3']
        self.assertEqual((m['played'], m['integration'], m['executed']['ground'], m['executed']['conclusion']),
                         ('inference-other', 'as_intended', 'other', 'undercut(%s)' % rows['x.2']['arg']))
        self.assertTrue(m['fallback_after'][0].startswith('inference-other: P6'), m)


if __name__ == '__main__':
    unittest.main()
