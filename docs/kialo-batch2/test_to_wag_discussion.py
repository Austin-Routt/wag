"""The replay plays an instance by the discussion (D096): cases RC11-RC17 and RC20 (d086-first-gold.md §6;
annotation-records.md §13). A capturing transport stands in for the server: it accepts every move but one
it is told to refuse, and a question already raised about the same premise of the same argument."""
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
spec = importlib.util.spec_from_file_location('replay', Path(__file__).parent / 'to_wag.py')
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)

CLAIM = 'should_be_performed(tax_meat)'
PREMISE = 'brings_about(tax_meat,less_emissions)'


def instance(iid, scheme, formula, primary=True, premises=(), by=None, bindings=None):
    x = {'id': iid, 'primary': primary, 'scheme': {'walton_id': scheme, 'fit': 'reconstructed'},
         'bindings': bindings or {}, 'premises': [{'role': 'premise', 'formula': f, 'status': 'supplied'} for f in premises],
         'conclusion': {'formula': formula, 'en': formula}}
    if by:
        x['by'] = by
    return x


class DiscussionReplay(unittest.TestCase):
    def run_replay(self, ann, refuse_scheme=None, refuse=None):
        items = {'discussion': {'thesis_claim_id': 'thesis'}, 'items': [
            {'kialo_claim_id': x['kialo_claim_id'], 'text': 'Synthetic routing fixture', 'kialo_parents': []}
            for x in ann['items']]}
        state = {'id': 'test', 'active': 'Pro', 'arguments': {}, 'statements': {CLAIM: {'label': 'out'}}}
        moves = []
        asked = set()

        def transport(base, path, body=None):
            if path == '/api/meta':
                return {'schemes': [{'id': 'AS:positive_consequences', 'carneades_id': 'positive_consequences'},
                                    {'id': 'AS:negative_consequences', 'carneades_id': 'negative_consequences'},
                                    {'id': 'AS:other', 'carneades_id': 'other', 'optional': True}]}
            if path.endswith('/export'):
                return {'data_sha256': 'capturing-transport-only'}
            if path.endswith('/move'):
                moves.append(copy.deepcopy(body))
                act = body['action']
                if act['type'] == 'abstain':
                    state['active'] = 'Con' if state['active'] == 'Pro' else 'Pro'
                    return {'result': {'accepted': True}}
                if act['type'] == 'question':
                    key = (act.get('target_arg_id'), act.get('target_premise_id'))
                    if key in asked:
                        return {'result': {'accepted': False, 'error': f"Q2: {act.get('answers_cq_id')} has already been "
                                                                       f"raised about {key[0]}"}}
                    asked.add(key)
                    state['active'] = 'Con' if state['active'] == 'Pro' else 'Pro'
                    return {'result': {'accepted': True}}
                if act['type'] == 'assert':
                    # The game refuses the same assertion twice (A3: side, statement, target, polarity).
                    key = (state['active'], act.get('statement'), act.get('target_stmt_id'), act.get('target_arg_id'),
                           act.get('polarity'))
                    if key in asked:
                        return {'result': {'accepted': False, 'error': f"A3: {key[0]} asserted {key[1]} so already"}}
                    asked.add(key)
                if refuse_scheme and act.get('scheme_id') == refuse_scheme or refuse and refuse(body):
                    return {'result': {'accepted': False, 'error': 'S-test: scripted refusal'}}
                aid = 'a' + str(len(state['arguments']) + 1)
                stmt = act.get('target_stmt_id') or 'new_statement'
                if act.get('type') == 'attack':
                    stmt = '¬' + stmt if not stmt.startswith('¬') else stmt[1:]
                state['arguments'][aid] = {'conclusion': stmt}
                state['active'] = 'Con' if state['active'] == 'Pro' else 'Pro'
                return {'result': {'accepted': True, 'arg_ids': [aid]}}
            if '/moves?' in path:
                return []
            return state

        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            for name, value in [('annotations.json', ann), ('items.json', items), ('case.json', {})]:
                (p / name).write_text(json.dumps(value))
            argv = ['to_wag.py', str(p / 'annotations.json'), str(p / 'items.json'), 'http://capture',
                    '--report', str(p / 'report.json')]
            replay.WALTON_TO_WAG.clear()
            with mock.patch.object(replay, 'call', transport), mock.patch.object(sys, 'argv', argv), \
                    contextlib.redirect_stdout(io.StringIO()):
                replay.main()
            report = json.loads((p / 'report.json').read_text())
        return report, [m for m in moves if m['action']['type'] != 'abstain']

    def thesis_with_discussion(self):
        disc = instance('thesis#2', 'positive_consequences', CLAIM, primary=False, premises=[PREMISE],
                        by='the discussion', bindings={'A': 'tax_meat', 'G': 'less_emissions'})
        thesis = {'kialo_claim_id': 'thesis', 'instances': [instance('thesis#1', 'none', CLAIM), disc]}
        reply = {'kialo_claim_id': 'reply', 'literal': ['The tax would not cut emissions.'],
                 'instances': [instance('reply#1', 'other', '¬' + PREMISE)],
                 'role': {'kind': 'premise_attack', 'polarity': 'against', 'cq': None},
                 'target': {'actual': {'claim': 'thesis', 'instance': 'thesis#2', 'part': 'premise', 'formula': PREMISE}}}
        return {'items': [thesis, reply]}

    def test_rc11_the_theses_discussion_instance_is_played_first(self):
        report, moves = self.run_replay(self.thesis_with_discussion())
        first = moves[0]['action']
        self.assertEqual((first['type'], first.get('target_stmt_id'), first.get('scheme_id')),
                         ('support', CLAIM, 'AS:positive_consequences'))
        self.assertEqual([d['instance'] for d in report['discussion']], ['thesis#2'])
        self.assertTrue(report['discussion'][0]['played'])
        self.assertEqual(report['discussion'][0]['side'], 'pro')
        entry = next(x for x in report['moves'] if x['claim'] == 'reply')
        self.assertNotEqual(entry['integration'], 'cascade')
        self.assertEqual(entry['executed']['target_stmt'], PREMISE)
        self.assertEqual([x['claim'] for x in report['moves']], ['reply'])

    def test_rc12_another_claims_discussion_instance_follows_its_claim(self):
        parent_stmt = 'brings_about(tax_meat,cheaper_veg)'
        sub = 'brings_about(cheaper_veg,healthier_diets)'
        disc = instance('parent#2', 'positive_consequences', parent_stmt, primary=False, premises=[sub],
                        by='the discussion', bindings={'A': 'cheaper_veg', 'G': 'healthier_diets'})
        parent = {'kialo_claim_id': 'parent', 'literal': ['The tax makes vegetables cheaper.'],
                  'instances': [instance('parent#1', 'other', parent_stmt), disc],
                  'role': {'kind': 'independent_pro', 'polarity': 'for', 'cq': None},
                  'target': {'actual': {'claim': 'thesis', 'instance': 'thesis#1', 'part': 'conclusion', 'formula': CLAIM}}}
        reply = {'kialo_claim_id': 'reply', 'literal': ['Cheaper vegetables would not change diets.'],
                 'instances': [instance('reply#1', 'other', '¬' + sub)],
                 'role': {'kind': 'premise_attack', 'polarity': 'against', 'cq': None},
                 'target': {'actual': {'claim': 'parent', 'instance': 'parent#2', 'part': 'premise', 'formula': sub}}}
        thesis = {'kialo_claim_id': 'thesis', 'instances': [instance('thesis#1', 'none', CLAIM)]}
        report, moves = self.run_replay({'items': [thesis, parent, reply]})
        whys = [m.get('why', '') for m in moves]
        i_parent = next(i for i, w in enumerate(whys) if w.startswith('Kialo parent:'))
        i_disc = next(i for i, w in enumerate(whys) if 'parent#2' in w)
        i_reply = next(i for i, w in enumerate(whys) if w.startswith('Kialo reply:'))
        self.assertTrue(i_parent < i_disc < i_reply, whys)
        d = moves[i_disc]['action']
        self.assertEqual((d['type'], d.get('scheme_id'), d.get('target_stmt_id')),
                         ('support', 'AS:positive_consequences', parent_stmt))
        entry = next(x for x in report['moves'] if x['claim'] == 'reply')
        self.assertNotEqual(entry['integration'], 'cascade')

    def with_fragment(self, stated):
        """The thesis's discussion instance, a fragment that backs its premise PREMISE but states
        `stated`, and a bare denial of what the fragment states."""
        ann = self.thesis_with_discussion()
        ann['items'] = ann['items'][:1]
        frag_inst = instance('frag#1', 'positive_consequences', None, premises=[stated], bindings={'G': 'less_emissions'})
        frag_inst['scheme']['fit'] = 'fragment'
        frag_inst['premises'][0]['status'] = 'explicit'
        frag = {'kialo_claim_id': 'frag', 'literal': ['The tax would cut emissions.'], 'instances': [frag_inst],
                'role': {'kind': 'premise_backing', 'polarity': 'for', 'cq': None},
                'target': {'actual': {'claim': 'thesis', 'instance': 'thesis#2', 'part': 'premise', 'formula': PREMISE}}}
        deny = {'kialo_claim_id': 'deny', 'literal': ['It would not.'],
                'instances': [instance('deny#1', 'none', 'no_cut')],
                'role': {'kind': 'premise_attack', 'polarity': 'against', 'cq': None},
                'target': {'actual': {'claim': 'frag', 'instance': 'frag#1', 'part': 'premise', 'formula': stated}}}
        deny['instances'][0]['scheme']['fit'] = 'none'
        ann['items'] += [frag, deny]
        return ann

    def test_rc14_a_denial_of_what_a_fragment_states_is_asserted_against_that_premise(self):
        # Since the assert move (docs/game-rules.md §10) a bare denial asserts its own statement against the premise
        # the fragment states, on the board in the argument the fragment backs (before, it challenged it there).
        report, moves = self.run_replay(self.with_fragment(PREMISE))
        disc_arg = report['discussion'][0]['arg']
        frag = next(x for x in report['moves'] if x['claim'] == 'frag')
        self.assertEqual((frag['integration'], frag.get('fragment')), ('as_intended', True))
        self.assertNotEqual(frag['arg'], disc_arg)
        q = [m['action'] for m in moves if m['action']['type'] == 'assert']
        self.assertEqual(len(q), 1, moves)
        self.assertEqual((q[0]['statement'], q[0]['target_stmt_id'], q[0]['polarity']), ('no_cut', PREMISE, 'against'))
        deny = next(x for x in report['moves'] if x['claim'] == 'deny')
        self.assertEqual((deny['played'], deny['integration'], deny['executed']['target_stmt']),
                         ('assert', 'as_intended', PREMISE))

    def test_rc14b_a_fragment_at_the_premise_it_backs_is_as_intended_for_a_fragment(self):
        # The playability report, section 3.4 (Walton 2006, pp. 23 and 169; Walton, Reed and Macagno 2008,
        # pp. 385-386: a partial substitution instance of its parent's scheme): a fragment played at the premise it
        # backs (RC14) is the record's own move, graded as intended, not apart; the row keeps `fragment: true`, and the
        # summary counts the fragments (`fragments`), so the count stays visible. Before, its label was `fragment`.
        report, _ = self.run_replay(self.with_fragment(PREMISE))
        frag = next(x for x in report['moves'] if x['claim'] == 'frag')
        self.assertEqual((frag['played'], frag['integration'], frag['fragment'], frag['executed']['target_stmt']),
                         ('other', 'as_intended', True, PREMISE))
        self.assertIsNone(frag['conclusion_preserved'])  # the record states no conclusion of its own
        self.assertNotIn('fragment', report['integration'])
        self.assertEqual(report['fragments'], 1)
        # A move at the premise it backs is still made at the argument it backs, not at a claim played with Other.
        deny = next(x for x in report['moves'] if x['claim'] == 'deny')
        self.assertEqual(deny['integration'], 'as_intended')

    def test_rc15_another_premise_of_a_fragment_is_not_moved(self):
        other = 'brings_about(tax_meat,less_methane)'
        report, moves = self.run_replay(self.with_fragment(other))
        q = [m['action'] for m in moves if m['action']['type'] == 'assert']
        self.assertEqual(len(q), 1, moves)
        self.assertEqual((q[0]['target_stmt_id'], q[0]['polarity']), (other, 'against'))

    def test_rc14_a_second_denial_is_a_duplicate(self):
        ann = self.with_fragment(PREMISE)
        deny = next(x for x in ann['items'] if x['kialo_claim_id'] == 'deny')
        again = copy.deepcopy(deny)
        again['kialo_claim_id'], again['instances'][0]['id'] = 'deny2', 'deny2#1'
        ann['items'].append(again)
        report, moves = self.run_replay(ann)
        second = next(x for x in report['moves'] if x['claim'] == 'deny2')
        self.assertEqual((second['integration'], second['executed']), ('duplicate', None))
        self.assertTrue(second['played'].startswith('no: assert: A3'), second['played'])

    def thesis_and(self, disc_formula, claims=()):
        thesis = {'kialo_claim_id': 'thesis', 'instances': [
            instance('thesis#1', 'none', CLAIM),
            instance('thesis#2', 'positive_consequences', disc_formula, primary=False, premises=[PREMISE],
                     by='the discussion', bindings={'A': 'tax_meat', 'G': 'less_emissions'})]}
        return {'items': [thesis] + list(claims)}

    def test_against_its_claims_statement(self):
        report, moves = self.run_replay(self.thesis_and('¬' + CLAIM))
        d = report['discussion'][0]
        self.assertEqual((d['played'], d['side'], d['target_stmt']), (True, 'con', CLAIM))
        act = moves[0]['action']
        self.assertEqual((act['type'], act['target_stmt_id']), ('attack', CLAIM))

    def test_rc16_what_a_negated_statement_negates(self):
        con = {'kialo_claim_id': 'con', 'literal': ['The tax should not be adopted.'],
               'instances': [instance('con#1', 'other', '¬' + CLAIM),
                             instance('con#2', 'positive_consequences', CLAIM, primary=False, premises=[PREMISE],
                                      by='the discussion', bindings={'A': 'tax_meat', 'G': 'less_emissions'})],
               'role': {'kind': 'independent_con', 'polarity': 'against', 'cq': None},
               'target': {'actual': {'claim': 'thesis', 'instance': 'thesis#1', 'part': 'conclusion', 'formula': CLAIM}}}
        thesis = {'kialo_claim_id': 'thesis', 'instances': [instance('thesis#1', 'none', CLAIM)]}
        report, moves = self.run_replay({'items': [thesis, con]})
        d = report['discussion'][0]
        self.assertEqual((d['instance'], d['played'], d['side'], d['target_stmt']), ('con#2', True, 'pro', CLAIM))
        act = next(m['action'] for m in moves if 'con#2' in m.get('why', ''))
        self.assertEqual((act['type'], act['target_stmt_id'], act['scheme_id']),
                         ('support', CLAIM, 'AS:positive_consequences'))

    def test_rc22_a_negated_statement_argued_as_stated(self):
        # The fourth combination (the check of the D096 fixes, N2): the claim states ¬S and its
        # reconstruction concludes ¬S, so the claim's own side argues for ¬S.
        con = {'kialo_claim_id': 'con', 'literal': ['The tax should not be adopted.'],
               'instances': [instance('con#1', 'other', '¬' + CLAIM),
                             instance('con#2', 'negative_consequences', '¬' + CLAIM, primary=False, premises=[PREMISE],
                                      by='the discussion', bindings={'A': 'tax_meat', 'G': 'jobs_lost'})],
               'role': {'kind': 'independent_con', 'polarity': 'against', 'cq': None},
               'target': {'actual': {'claim': 'thesis', 'instance': 'thesis#1', 'part': 'conclusion', 'formula': CLAIM}}}
        thesis = {'kialo_claim_id': 'thesis', 'instances': [instance('thesis#1', 'none', CLAIM)]}
        report, moves = self.run_replay({'items': [thesis, con]})
        d = report['discussion'][0]
        self.assertEqual((d['instance'], d['played'], d['side'], d['target_stmt']), ('con#2', True, 'con', '¬' + CLAIM))
        act = next(m['action'] for m in moves if 'con#2' in m.get('why', ''))
        self.assertEqual((act['type'], act['target_stmt_id'], act['scheme_id']),
                         ('support', '¬' + CLAIM, 'AS:negative_consequences'))

    def test_rc17_neither_its_claims_statement_nor_its_negation(self):
        report, moves = self.run_replay(self.thesis_and(PREMISE))
        d = report['discussion'][0]
        self.assertFalse(d['played'])
        self.assertIn('neither', d['error'])
        self.assertEqual(moves, [])

    def test_rc20_a_fragment_the_game_refuses(self):
        report, moves = self.run_replay(self.with_fragment(PREMISE),
                                        refuse=lambda body: body.get('why', '').startswith('Kialo frag:'))
        disc_arg = report['discussion'][0]['arg']
        frag = next(x for x in report['moves'] if x['claim'] == 'frag')
        self.assertTrue(str(frag['played']).startswith('no:'), frag)
        deny = next(x for x in report['moves'] if x['claim'] == 'deny')
        self.assertEqual((deny['played'], deny['executed']['target_stmt']), ('assert', PREMISE))
        self.assertTrue(disc_arg)

    def test_a_claim_not_played_leaves_its_reconstruction_off_the_board(self):
        parent_stmt = 'brings_about(tax_meat,cheaper_veg)'
        parent = {'kialo_claim_id': 'parent', 'literal': ['The tax makes vegetables cheaper.'],
                  'instances': [instance('parent#1', 'other', parent_stmt),
                                instance('parent#2', 'positive_consequences', parent_stmt, primary=False, premises=[PREMISE],
                                         by='the discussion', bindings={'A': 'tax_meat', 'G': 'cheaper_veg'})],
                  'role': {'kind': 'independent_pro', 'polarity': 'for', 'cq': None},
                  'target': {'actual': {'claim': 'thesis', 'instance': 'thesis#1', 'part': 'conclusion', 'formula': CLAIM}}}
        thesis = {'kialo_claim_id': 'thesis', 'instances': [instance('thesis#1', 'none', CLAIM)]}
        report, moves = self.run_replay({'items': [thesis, parent]},
                                        refuse=lambda body: body.get('why', '').startswith('Kialo parent:'))
        d = report['discussion'][0]
        self.assertEqual((d['instance'], d['played']), ('parent#2', False))
        self.assertEqual(d['error'], 'its claim parent is not on the board')

    def test_a_claim_with_no_statement(self):
        ann = self.with_fragment(PREMISE)
        frag = next(x for x in ann['items'] if x['kialo_claim_id'] == 'frag')
        frag['instances'].append(instance('frag#2', 'positive_consequences', CLAIM, primary=False, premises=[PREMISE],
                                          by='the discussion', bindings={'A': 'tax_meat', 'G': 'less_emissions'}))
        report, moves = self.run_replay(ann)
        d = next(x for x in report['discussion'] if x['instance'] == 'frag#2')
        self.assertFalse(d['played'])
        self.assertEqual(d['error'], 'frag has no statement for it to argue')

    def test_a_reconstruction_is_not_played_as_a_carried_instance(self):
        sub = 'brings_about(tax_meat,cheaper_veg)'
        parent = {'kialo_claim_id': 'parent', 'literal': ['Cheaper vegetables are good.'],
                  'instances': [instance('parent#1', 'positive_consequences', CLAIM, premises=[sub],
                                         bindings={'A': 'tax_meat', 'G': 'cheaper_veg'}),
                                instance('parent#2', 'positive_consequences', sub, primary=False, premises=[PREMISE],
                                         by='the discussion', bindings={'A': 'tax_meat', 'G': 'cheaper_veg'})],
                  'role': {'kind': 'independent_pro', 'polarity': 'for', 'cq': None},
                  'target': {'actual': {'claim': 'thesis', 'instance': 'thesis#1', 'part': 'conclusion', 'formula': CLAIM}}}
        thesis = {'kialo_claim_id': 'thesis', 'instances': [instance('thesis#1', 'none', CLAIM)]}
        report, moves = self.run_replay({'items': [thesis, parent]})
        self.assertFalse([m for m in moves if 'parent#2' in m.get('why', '')], moves)
        entry = next(x for x in report['moves'] if x['claim'] == 'parent')
        self.assertNotIn('secondary', entry)
        d = report['discussion'][0]
        self.assertEqual((d['instance'], d['played']), ('parent#2', False))
        self.assertIn('neither', d['error'])

    def test_rc13_a_refused_discussion_instance(self):
        report, moves = self.run_replay(self.thesis_with_discussion(), refuse_scheme='AS:positive_consequences')
        d = report['discussion'][0]
        self.assertFalse(d['played'])
        self.assertIn('scripted refusal', d['error'])
        entry = next(x for x in report['moves'] if x['claim'] == 'reply')
        self.assertEqual(entry['integration'], 'cascade')


if __name__ == '__main__':
    unittest.main(verbosity=2)
