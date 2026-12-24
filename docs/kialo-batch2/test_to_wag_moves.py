"""The replay's new moves (docs/game-rules.md §9-§11), on a made-up discussion, with a capturing transport in place of
the server, as in test_to_wag_order.py: cases M1-M2, the extended schemes (a walton.yml scheme the game's own data
does not play is played with its own game scheme when the server has the extended schemes); M3-M5, bare assertions
(D147: a claim coded none is the assertion of its own statement at its target); M6-M8, a condition its target's
argument presupposes (D102's open formula: the claim's statement revealed in that argument, then argued for, the row
labelled revealed); M9-M10, the review of game-moves (b6da10c): a receipt is of the argument as its move made it, without
a premise a later claim revealed in it, and a bare assertion's target is handled as the main path handles one (T22, and
a cascade where its statement is not on the board); M11-M12, a statement variable's value sent as its formula and a
played argument's premises keyed by template position (D181); M11b, a nested negation compared in either spelling
(D182); M13-M14, a stage's value that the game's language cannot read (D181's S2) sent once more as the words of the
premise that states it (release v2's REGISTER.md §9). test_to_wag_handler.py plays the gold through WAG's own handler.
With these, test_to_wag_norm.py's cases N1-N7 run here: the replay reads a formula as the board keys it, double
negations cancelled in either spelling (D185; the code review of 24 December 2026, CODE-3). N5 builds a program of the
engine with Go, so this test needs Go on PATH.

usage: python3 -I test_to_wag_moves.py
"""
import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True  # no __pycache__ beside to_wag.py: the tree stays clean
spec = importlib.util.spec_from_file_location('replay', Path(__file__).resolve().parent / 'to_wag.py')
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)
# test_to_wag_norm.py's cases N1-N7, run with this file's (it is no step of its own).
spec = importlib.util.spec_from_file_location('test_to_wag_norm', Path(__file__).resolve().parent / 'test_to_wag_norm.py')
norm_cases = importlib.util.module_from_spec(spec)
spec.loader.exec_module(norm_cases)
NormEngineKeys, NormNegatedClaim = norm_cases.NormEngineKeys, norm_cases.NormNegatedClaim

CLAIM = 'will_occur(price_rise)'


def instance(cid, walton, conclusion, premises=(), bindings=None):
    return {'id': cid + '#1', 'primary': True, 'scheme': {'walton_id': walton, 'fit': 'reconstructed'},
            'bindings': bindings or {}, 'premises': [{'role': r, 'formula': f} for r, f in premises],
            'conclusion': {'formula': conclusion, 'en': 'text of ' + cid}}


def record(cid, target, inst, part='conclusion', formula=CLAIM, kind='independent_pro', polarity='for', cq=None,
           instance_id=None):
    return {'kialo_claim_id': cid, 'literal': ['text of ' + cid], 'instances': [inst],
            'role': {'kind': kind, 'polarity': polarity, 'cq': cq},
            'target': {'actual': {'claim': target, 'instance': instance_id or target + '#1', 'part': part,
                                  'formula': formula}}}


THESIS = {'kialo_claim_id': 'x.1', 'literal': ['Prices will rise.'],
          'instances': [instance('x.1', 'none', CLAIM)]}

CAUSE = instance('x.2', 'cause_to_effect', CLAIM, [('premise', 'has_occurred(tax)'), ('premise', 'causes(tax,price_rise)'),
                                                   ('exception', 'interference(tax,price_rise)')],
                 {'E1': 'tax', 'E2': 'price_rise'})


def items(*placed):
    return {'discussion': {'id': 'x', 'title': 'Prices', 'thesis_claim_id': 'x.1'},
            'items': [{'kialo_claim_id': 'x.1', 'text': 'Prices will rise.', 'kialo_parents': []}] +
                     [{'kialo_claim_id': c, 'text': 'text of ' + c,
                       'kialo_parents': [{'claim_id': p, 'relation': rel}]} for c, p, rel in placed]}


def row(report, cid):
    return next(m for m in report['moves'] if m['claim'] == cid)


META = {'schemes': [{'id': 'AS:other', 'carneades_id': 'other', 'optional': True}]}
EXTENDED_META = {'extended': True,
                 'schemes': META['schemes'] + [{'id': 'AS:cause_to_effect', 'carneades_id': 'cause_to_effect', 'extended': True}]}


class Replay(unittest.TestCase):
    def replay(self, records, items_doc, meta, refuse=(), extra=(), strict=False, answer=None):
        """to_wag.py through the capturing transport: the report and the calls. It accepts every move but those
        whose type, or scheme, is in refuse, and, strict, a move about a statement that is neither the thesis nor a
        conclusion or a premise of an argument on the board (S7, as the game refuses it); a move at a statement
        concludes it (its negation for an attack), a new argument the statement its text names. answer, if given, is
        asked first: a result it returns is the game's."""
        state = {'id': 'test', 'active': 'Pro', 'arguments': {}, 'statements': {CLAIM: {'label': 'in'}}}
        calls = []

        def transport(base, path, body=None):
            calls.append((path, copy.deepcopy(body)))
            if path == '/api/meta':
                return copy.deepcopy(meta)
            if path.endswith('/export'):
                return {'data_sha256': 'capturing-transport-only'}
            if path == '/api/games':
                return {'id': 'test'}
            if path.endswith('/move'):
                act = body['action']
                state['active'] = 'Con' if state['active'] == 'Pro' else 'Pro'
                if act['type'] == 'abstain':
                    return {'result': {'accepted': True}}
                given = answer(act) if answer else None
                if given is not None:
                    state['active'] = 'Con' if state['active'] == 'Pro' else 'Pro'
                    return {'result': given}
                if act['type'] in refuse or act.get('scheme_id') in refuse:
                    state['active'] = 'Con' if state['active'] == 'Pro' else 'Pro'
                    return {'result': {'accepted': False, 'error': 'refused by the test'}}
                on_board = {CLAIM} | {x['conclusion'] for x in state['arguments'].values()} | \
                    {p for x in state['arguments'].values() for p in x['premises']}
                if strict and act.get('target_stmt_id') and act['target_stmt_id'] not in on_board:
                    state['active'] = 'Con' if state['active'] == 'Pro' else 'Pro'
                    return {'result': {'accepted': False, 'error': 'S7: statement "%s" is not on the board' % act['target_stmt_id']}}
                aid = 'a' + str(len(state['arguments']) + 1)
                if act['type'] == 'reveal':
                    # A premise added to the argument: no argument of its own.
                    state['arguments'][act['target_arg_id']]['premises'].append(act['statement'])
                    return {'result': {'accepted': True, 'arg_ids': []}}
                if act['type'] == 'assert':
                    # The game's assertion: its argument, from the statement to its target (or the target's
                    # undercutter); none for an assertion with no target.
                    t = act.get('target_stmt_id') or ('undercut(%s)' % act['target_arg_id'] if act.get('target_arg_id') else None)
                    if t is None:
                        return {'result': {'accepted': True, 'arg_ids': []}}
                    made = t if act['polarity'] == 'for' or t.startswith('undercut(') else '¬' + t
                    state['arguments'][aid] = {'conclusion': made, 'premises': [act['statement']], 'scheme': 'wag_assertion'}
                    return {'result': {'accepted': True, 'arg_ids': [aid]}}
                if act.get('target_stmt_id'):
                    made = ('¬' if act['type'] == 'attack' else '') + act['target_stmt_id']
                else:
                    made = (act.get('variable_bindings') or {}).get('C') or CLAIM
                state['arguments'][aid] = {'conclusion': made, 'premises': [], 'scheme': act.get('scheme_id')}
                return {'result': {'accepted': True, 'arg_ids': [aid]}}
            if '/moves?' in path:
                return []
            return copy.deepcopy(state)

        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / 'annotations.json').write_text(json.dumps({'items': [THESIS] + records}))
            (p / 'items.json').write_text(json.dumps(items_doc))
            (p / 'case.json').write_text('{}')
            argv = ['to_wag.py', str(p / 'annotations.json'), str(p / 'items.json'), 'http://capture',
                    '--report', str(p / 'report.json'), *extra]
            replay.WALTON_TO_WAG.clear()
            with mock.patch.object(replay, 'call', transport), mock.patch.object(sys, 'argv', argv), \
                    contextlib.redirect_stdout(io.StringIO()):
                replay.main()
            return json.loads((p / 'report.json').read_text()), calls

    def test_m14_a_carried_value_the_language_cannot_read_is_sent_again_as_its_words(self):
        # Release v2's REGISTER.md §9 and D182: a stage whose ground the game refuses as outside its language (D181's
        # S2), a formula of the record, is sent once more with the words of the premise that states it, and reported.
        ground, words = 'counts_as(food,diet_change)', 'Dearer food is only a change of diet.'
        meta = {'extended': True, 'schemes': EXTENDED_META['schemes'] + [
            {'id': 'AS:defeasible_modus_ponens', 'carneades_id': 'defeasible_modus_ponens', 'extended': True,
             'variables': {'A': {'type': 'proposition'}, 'B': {'type': 'proposition'}},
             'carneades': {'premises': ['implies(A,B)', 'A'], 'conclusions': ['B']}}]}
        stage = {'id': 'x.2#2', 'primary': False, 'scheme': {'walton_id': 'defeasible_modus_ponens', 'fit': 'reconstructed'},
                 'bindings': {'A': ground, 'B': 'has_occurred(tax)'},
                 'conclusion': {'formula': 'has_occurred(tax)', 'en': 'The tax came.'},
                 'premises': [{'role': 'premise', 'formula': 'implies(%s,has_occurred(tax))' % ground, 'en': 'If so, it came.'},
                              {'role': 'premise', 'formula': ground, 'en': words}]}
        rec = record('x.2', 'x.1', copy.deepcopy(CAUSE))  # the stage carries the primary's premise has_occurred(tax)
        rec['instances'].append(stage)
        refusal = ('S2: the value of A, "%s", is a formula with counts_as/2, which neither the game\'s language nor a '
                   'statement of the board has: write a formula of the language (p, ¬p, implies(p,q)) or a statement of '
                   'the board, or the statement in words' % ground)

        def answer(act):
            if act.get('scheme_id') == 'AS:defeasible_modus_ponens' and '(' in (act.get('variable_bindings') or {}).get('A', ''):
                return {'accepted': False, 'error': refusal}
            return None

        report, calls = self.replay([rec], items(('x.2', 'x.1', 'pro')), meta, answer=answer)
        sent = [b['action']['variable_bindings']['A'] for path, b in calls
                if path.endswith('/move') and b['action'].get('scheme_id') == 'AS:defeasible_modus_ponens']
        self.assertEqual(sent, [ground, words])
        x = next(x for x in row(report, 'x.2')['secondary'] if x['instance'] == 'x.2#2')
        self.assertIs(x['played'], True)
        self.assertEqual(x['with_words'], {'variable': 'A', 'value': ground, 'words': words})

    def test_m1_a_server_with_the_extended_schemes_plays_them(self):
        # The game is made with "extended", and a claim coded with a walton.yml scheme the game's own data lacks is
        # played with its game scheme, AS:<walton id>, as intended: before (14258's and 31115's replays, 9 December),
        # with Other, a coverage gap, its critical questions lost.
        report, calls = self.replay([record('x.2', 'x.1', CAUSE)], items(('x.2', 'x.1', 'pro')), EXTENDED_META)
        made = [b for path, b in calls if path == '/api/games']
        self.assertEqual(len(made), 1)
        self.assertIs(made[0].get('extended'), True)
        m = row(report, 'x.2')
        self.assertEqual((m['played'], m['integration'], m['executed']['scheme_id']), ('statement', 'as_intended', 'AS:cause_to_effect'))
        self.assertEqual(m['intended']['wag_id'], 'AS:cause_to_effect')

    def test_m2_a_server_without_them_is_asked_for_none_and_the_claim_is_a_coverage_gap(self):
        # A server on data from before the extended schemes (wag-server --data on a frozen folder) says nothing of
        # them: the game is made as before, and the claim is played with Other, a coverage gap.
        report, calls = self.replay([record('x.2', 'x.1', CAUSE)], items(('x.2', 'x.1', 'pro')), META)
        made = [b for path, b in calls if path == '/api/games']
        self.assertNotIn('extended', made[0])
        m = row(report, 'x.2')
        self.assertEqual((m['played'], m['integration'], m['executed']['scheme_id']), ('other', 'coverage_gap', 'AS:other'))

    def test_m3_bare_assertions_are_asserted_at_their_targets(self):
        # D147 (docs/game-rules.md §10; 14258.13, .511, .224): a claim coded none states its own proposition, for or
        # against its target, with no argument. x.2 asserts its statement for the thesis; x.3 asserts its own for
        # x.2's; x.4, an undercutter, asserts its own against the inference from x.2's statement to the thesis.
        # Before, none of them was played ("no scheme").
        x2 = record('x.2', 'x.1', instance('x.2', 'none', 'alternatives_exist'))
        x3 = record('x.3', 'x.2', instance('x.3', 'none', 'organ_chips_work'), formula='alternatives_exist')
        x4 = record('x.4', 'x.2', instance('x.4', 'none', 'people_accept_the_trade_off'), part='inference', formula=None,
                    kind='undercutter', polarity='against')
        report, calls = self.replay([x2, x3, x4], items(('x.2', 'x.1', 'pro'), ('x.3', 'x.2', 'pro'), ('x.4', 'x.2', 'con')),
                                    EXTENDED_META)
        acts = [b['action'] for path, b in calls if path.endswith('/move') and b['action']['type'] == 'assert']
        self.assertEqual([(a['statement'], a.get('target_stmt_id'), a.get('target_arg_id'), a['polarity']) for a in acts],
                         [('alternatives_exist', CLAIM, None, 'for'), ('organ_chips_work', 'alternatives_exist', None, 'for'),
                          ('people_accept_the_trade_off', None, row(report, 'x.2')['executed']['arg'], 'against')])
        for cid in ('x.2', 'x.3', 'x.4'):
            m = row(report, cid)
            self.assertEqual((m['played'], m['integration'], m['conclusion_preserved']), ('assert', 'as_intended', True), cid)
            self.assertNotIn('annotation_preservation', m)  # an assertion is no argument of a scheme
        self.assertEqual((report['as_assertions'], report['played'], report['not_played']), (3, 3, 0))

    def test_m4_a_clarification_is_no_reason_and_a_missing_target_is_a_cascade(self):
        clar = record('x.2', 'x.1', instance('x.2', 'none', 'the_tax_is_per_kilo'), kind='clarification')
        orphan = record('x.4', 'x.3', instance('x.4', 'none', 'prices_follow_costs'), formula='x3_states_this')
        report, _ = self.replay([clar, orphan], items(('x.2', 'x.1', 'pro'), ('x.3', 'x.1', 'pro'), ('x.4', 'x.3', 'pro')),
                                EXTENDED_META, extra=['--allow-missing'])
        self.assertEqual((row(report, 'x.2')['played'], row(report, 'x.2')['integration']),
                         ('no: a clarification is no reason for or against its target', 'not_played'))
        self.assertEqual((row(report, 'x.4')['played'], row(report, 'x.4')['integration']),
                         ('no: its target (x.3, conclusion) is not on the board', 'cascade'))

    def test_m5_a_refused_assertion_is_failed(self):
        report, _ = self.replay([record('x.2', 'x.1', instance('x.2', 'none', 'alternatives_exist'))],
                                items(('x.2', 'x.1', 'pro')), EXTENDED_META, refuse=('assert',))
        m = row(report, 'x.2')
        self.assertEqual((m['played'], m['integration']), ('no: assert: refused by the test', 'failed'))

    def d102(self, cid, target, inst, why='The claim states a background condition the parent presupposes (D102).'):
        rec = record(cid, target, inst, part='premise', formula={'unresolved': why}, kind='premise_backing')
        return rec

    def test_m6_a_condition_the_argument_presupposes_is_revealed_in_it(self):
        # D102 (14258.1421, 31115.166): a premise backing whose target's formula is open states a condition its target's
        # argument presupposes. Its own statement is revealed as an assumption of that argument (docs/game-rules.md
        # §11), and a claim at its statement is played there. Before, neither was played.
        x2 = record('x.2', 'x.1', CAUSE)
        x3 = self.d102('x.3', 'x.2', instance('x.3', 'none', 'taxes_reach_prices'))
        x4 = record('x.4', 'x.3', instance('x.4', 'none', 'shops_pass_on_taxes'), formula='taxes_reach_prices')
        report, calls = self.replay([x2, x3, x4], items(('x.2', 'x.1', 'pro'), ('x.3', 'x.2', 'pro'), ('x.4', 'x.3', 'pro')),
                                    EXTENDED_META)
        acts = [b['action'] for path, b in calls if path.endswith('/move') and b['action']['type'] in ('reveal', 'assert')]
        arg = row(report, 'x.2')['arg']
        self.assertEqual([(a['type'], a.get('target_arg_id'), a.get('target_stmt_id'), a['statement']) for a in acts],
                         [('reveal', arg, None, 'taxes_reach_prices'), ('assert', None, 'taxes_reach_prices', 'shops_pass_on_taxes')])
        m = row(report, 'x.3')
        # The review of game-moves (b6da10c), finding 3a: the row's own label, revealed, not as_intended (its target's
        # premise is the replay's reading); the summary counts it apart.
        self.assertEqual((m['played'], m['integration'], m['executed']['revealed'], m['conclusion_preserved']),
                         ('reveal', 'revealed', {'statement': 'taxes_reach_prices', 'arg': arg}, True))
        self.assertEqual(m['unresolved_target'], {'formula': 'The claim states a background condition the parent presupposes (D102).'})
        self.assertEqual((row(report, 'x.4')['played'], row(report, 'x.4')['integration']), ('assert', 'as_intended'))
        self.assertEqual((report['revealed'], report['not_played'], report['integration']['revealed'],
                          report['integration']['as_intended']), (1, 0, 1, 2))

    def test_m7_a_claim_with_a_scheme_argues_for_the_condition_it_reveals(self):
        # 13292.8 (verbal classification), 14258.1800 (established rule): revealed, then argued for with its scheme.
        vc = instance('x.3', 'cause_to_effect', 'will_occur(shortage)', [('premise', 'has_occurred(drought)'),
                                                                        ('premise', 'causes(drought,shortage)')],
                      {'E1': 'drought', 'E2': 'shortage'})
        report, calls = self.replay([record('x.2', 'x.1', CAUSE), self.d102('x.3', 'x.2', vc)],
                                    items(('x.2', 'x.1', 'pro'), ('x.3', 'x.2', 'pro')), EXTENDED_META)
        moves = [b['action'] for path, b in calls if path.endswith('/move') and b['action']['type'] != 'abstain']
        self.assertEqual([(a['type'], a.get('scheme_id'), a.get('target_stmt_id')) for a in moves[1:]],
                         [('reveal', None, None), ('support', 'AS:cause_to_effect', 'will_occur(shortage)')])
        m = row(report, 'x.3')
        self.assertEqual((m['played'], m['integration'], m['executed']['scheme_id'], m['executed']['revealed']['statement']),
                         ('statement', 'revealed', 'AS:cause_to_effect', 'will_occur(shortage)'))
        self.assertEqual(report['integration']['revealed'], 1)

    def test_m8_only_d102s_shape_is_revealed(self):
        # A reason that says the pass could not see the parent ("not shown") is a lookup never made, not D102; a
        # D102 record whose target's argument is not on the board is a cascade.
        report, _ = self.replay([record('x.2', 'x.1', CAUSE),
                                 self.d102('x.3', 'x.2', instance('x.3', 'none', 'p'), why="The parent's record is not shown."),
                                 self.d102('x.5', 'x.4', instance('x.5', 'none', 'q'))],
                                items(('x.2', 'x.1', 'pro'), ('x.3', 'x.2', 'pro'), ('x.4', 'x.1', 'pro'), ('x.5', 'x.4', 'pro')),
                                EXTENDED_META, extra=['--allow-missing'])
        self.assertEqual((row(report, 'x.3')['played'], row(report, 'x.3')['integration']),
                         ('no: unresolved target: formula', 'not_played'))
        self.assertEqual((row(report, 'x.5')['played'], row(report, 'x.5')['integration']),
                         ("no: its target's argument (x.4#1) is not on the board", 'cascade'))
        self.assertEqual(report['revealed'], 0)

    def test_m9_a_receipt_is_of_the_argument_as_its_move_made_it(self):
        # The review of game-moves (b6da10c), finding 12: x.2's receipt listed the premise x.3 revealed in its argument
        # later (the gold's changed premises went from 15 to 16); it is the replay's reading, not the annotation's.
        report, _ = self.replay([record('x.2', 'x.1', CAUSE), self.d102('x.3', 'x.2', instance('x.3', 'none', 'taxes_reach_prices'))],
                                items(('x.2', 'x.1', 'pro'), ('x.3', 'x.2', 'pro')), EXTENDED_META)
        receipt = row(report, 'x.2')['annotation_preservation']
        self.assertNotIn('taxes_reach_prices', receipt['executed']['premises'])
        self.assertNotIn('taxes_reach_prices', receipt['premises']['added'])

    def test_m10_a_bare_assertions_target_is_handled_as_the_main_path_handles_one(self):
        # The review of game-moves (b6da10c), finding 3c. T22: x.2's argument concludes another formula than its
        # annotation (conclusion_changed), so x.3, a bare assertion at x.2's conclusion, is about x.2's annotated
        # conclusion, which is not on the board: refused (S7), a cascade, where it was asserted at the formula x.2's
        # argument concludes, as intended. And x.5, a bare denial of a premise of x.4, which was played with Other (the
        # game lacks its scheme), names that premise as its formula, not on the board: a cascade, where it was failed.
        shortage = instance('x.2', 'cause_to_effect', 'will_occur(shortage)', [('premise', 'has_occurred(drought)')],
                            {'E1': 'drought', 'E2': 'shortage'})
        x3 = record('x.3', 'x.2', instance('x.3', 'none', 'no_drought_this_year'), formula='will_occur(shortage)',
                    kind='rebuttal', polarity='against')
        rule = instance('x.4', 'rule', CLAIM, [('premise', 'rule_applies(tax)')], {'R': 'tax'})
        x5 = record('x.5', 'x.4', instance('x.5', 'none', 'no_rule_applies'), part='premise', formula='rule_applies(tax)',
                    kind='premise_attack', polarity='against')
        report, calls = self.replay([record('x.2', 'x.1', shortage), x3, record('x.4', 'x.1', rule), x5],
                                    items(('x.2', 'x.1', 'pro'), ('x.3', 'x.2', 'con'), ('x.4', 'x.1', 'pro'), ('x.5', 'x.4', 'con')),
                                    EXTENDED_META, strict=True)
        self.assertEqual(row(report, 'x.2')['integration'], 'conclusion_changed')
        asserted = [b['action'] for path, b in calls if path.endswith('/move') and b['action']['type'] == 'assert']
        self.assertEqual([a.get('target_stmt_id') for a in asserted], ['will_occur(shortage)', 'rule_applies(tax)'])
        for cid in ('x.3', 'x.5'):
            m = row(report, cid)
            self.assertEqual((m['integration'], m['executed']), ('cascade', None), cid)
            self.assertTrue(m['played'].startswith('no: assert: S7'), m['played'])
        self.assertEqual(row(report, 'x.4')['integration'], 'coverage_gap')



class StatementValues(unittest.TestCase):
    """M11-M12, D181: a statement variable's value is sent as its formula, and a played argument's premises are keyed
    by template position."""

    def setUp(self):
        self.saved = (dict(replay.STATEMENT_VARIABLES), dict(replay.TEMPLATES))
        replay.STATEMENT_VARIABLES.clear()
        replay.TEMPLATES.clear()
        replay.STATEMENT_VARIABLES['AS:defeasible_modus_ponens'] = {'A', 'B'}
        replay.TEMPLATES['AS:defeasible_modus_ponens'] = (['implies(A,B)', 'A'], [])
        replay.TEMPLATES['AS:expert_opinion'] = (['expert(W,D)', 'in_domain(S,D)', 'asserts(W,S)'], ['based_on_evidence(W)'])

    def tearDown(self):
        replay.STATEMENT_VARIABLES.clear()
        replay.STATEMENT_VARIABLES.update(self.saved[0])
        replay.TEMPLATES.clear()
        replay.TEMPLATES.update(self.saved[1])

    def test_m11_a_statement_variables_formula_is_sent_as_the_formula(self):
        got = replay.binding_values({'A': '¬ wage_freeze', 'B': 'implies(a_b, c)', 'C': 'f(x_y)'}, 'AS:defeasible_modus_ponens')
        # A and B are statement variables: their formulas whole (compact); C is not: its words, as before.
        self.assertEqual(got, {'A': '¬wage_freeze', 'B': 'implies(a_b,c)', 'C': 'f(x y)'})
        # An atom is sent as words, as before: the game makes the same atom of them.
        self.assertEqual(replay.binding_values({'A': 'wage_freeze'}, 'AS:defeasible_modus_ponens'), {'A': 'wage freeze'})
        # A scheme the game declares no statement variable of (an older server's meta): words, as before.
        self.assertEqual(replay.binding_values({'A': '¬p'}, 'AS:other_scheme'), {'A': '¬p'})

    def test_m13_a_value_outside_the_language_is_read_from_the_refusal_and_found_in_the_premises(self):
        error = ('S2: the value of A, "counts_as(food,diet_change)", is a formula with counts_as/2, which neither the '
                 "game's language nor a statement of the board has: write a formula of the language")
        self.assertEqual(replay.words_refusal(error), ('A', 'counts_as(food,diet_change)'))
        self.assertIsNone(replay.words_refusal('S2: the value of A, "q)", does not read as a formula'))
        sec = {'premises': [{'formula': 'implies(counts_as(food,diet_change),slight(tax))', 'en': 'If so, slight.'},
                            {'formula': 'counts_as( food, diet_change )', 'en': ' Dearer food is only a change of diet. '}]}
        self.assertEqual(replay.premise_words(sec, 'counts_as(food,diet_change)'), 'Dearer food is only a change of diet.')
        self.assertIsNone(replay.premise_words(sec, 'counts_as(food,other)'))
        self.assertIsNone(replay.premise_words({'premises': [{'formula': 'p(x)', 'en': ' '}]}, 'p(x)'))

    def test_m11b_nested_negation_is_compared_without_renaming_other_predicates(self):
        self.assertEqual(replay.norm('implies(a,not(p(x,y)))'), 'implies(a,¬p(x,y))')
        self.assertEqual(replay.norm('not(implies(not(a),not(b)))'), '¬implies(¬a,¬b)')
        self.assertEqual(replay.norm('cannot(a,not(b,c))'), 'cannot(a,not(b,c))')

    def test_m12_premises_are_keyed_by_template_position(self):
        inst = {'premises': [{'role': 'premise', 'formula': 'implies(¬p, ¬q)'}, {'role': 'premise', 'formula': '¬p'}]}
        act = {'scheme_id': 'AS:defeasible_modus_ponens'}
        # The game wrote the answer's negation inside the conditional as not(...): the record's formula names its id.
        self.assertEqual(replay.template_keys(inst, act, {'premises': ['implies(¬p,not(q))', '¬p']}),
                         {'implies(¬p,¬q)': 'implies(¬p,not(q))'})
        # The same spelling: nothing to key; a different predicate at a position: not keyed; other numbers: nothing.
        self.assertEqual(replay.template_keys(inst, act, {'premises': ['implies(¬p,¬q)', '¬p']}), {})
        self.assertEqual(replay.template_keys(inst, act, {'premises': ['other(¬p,not(q))', '¬p']}), {})
        self.assertEqual(replay.template_keys(inst, act, {'premises': ['implies(¬p,not(q))']}), {})
        # Other is keyed by free_keys, not by position.
        self.assertEqual(replay.template_keys(inst, {'scheme_id': 'AS:other'}, {'premises': ['a', 'b']}), {})
        # An answer's premises include the scheme's assumptions, in their order; a new argument's may not.
        expert = {'premises': [{'role': 'premise', 'formula': 'expert(w,d)'}, {'role': 'premise', 'formula': 'in_domain(¬p,d)'},
                               {'role': 'premise', 'formula': 'asserts(w,¬p)'}, {'role': 'assumption', 'formula': 'based_on_evidence(w)'}]}
        self.assertEqual(replay.template_keys(expert, {'scheme_id': 'AS:expert_opinion'},
                                              {'premises': ['expert(w,d)', 'in_domain(not(p),d)', 'asserts(w,not(p))', 'based_on_evidence(w)']}),
                         {'in_domain(¬p,d)': 'in_domain(not(p),d)', 'asserts(w,¬p)': 'asserts(w,not(p))'})


if __name__ == '__main__':
    unittest.main()