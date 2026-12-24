"""Discussions whose thesis is of value or of fact, replayed through WAG's own HTTP handler (D163, 10 December 2026,
amending D140 (d)). Before, the server refused their case record (its thesis names no action) and the replay made no
game of them. The handler is built as test_to_wag_handler.py builds it, from this checkout's wag module. The
discussions are made up for the tests. Cases VF6-VF11:

  VF6  a value thesis: a pro plays for the claim; a con whose record concludes the thesis's declared contrary
       (inaccurate against accurate, D138) is played as the game's attack on the claim, and its conclusion, the
       claim's negation on the board, is compared as that contrary (`contrary_as_negation`), as intended;
  VF7  moves at such a con: a pro that concludes the same contrary supports the con's statement on the board, and is
       compared so; a con that concludes the contrary's contrary (accurate) attacks it, and concludes the claim;
  VF8  a fact thesis: a pro and a con that concludes the claim's negation, played and compared as in a policy
       discussion; the report names the kind and counts no contrary;
  VF9  a reply that concludes a formula that is neither the statement, its negation nor a contrary of it is not
       read as an attack (an independent con of its own is played as a new argument, as before);
  VF10 replies to a discussion instance that argues against the thesis play at that instance (D182);
  VF11 a discussion step on such a reply, concluding the reply's statement, plays at the statement as the game wrote
       it, whichever way the record spells its nested negation, and a reply to that step's ground plays as intended
       (D183; before, the record's ¬ inside missed the game's not(...) and was refused, S7, and the reply below it
       was a cascade).

It needs Go on PATH.

usage: python3 -I test_to_wag_value_fact.py
"""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True  # no __pycache__ beside to_wag.py: the tree stays clean
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('handler', HERE / 'test_to_wag_handler.py')
handler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(handler)
setUpModule, tearDownModule = handler.setUpModule, handler.tearDownModule

TEXT = {'v.1': 'The portrait is an accurate depiction of its sitter.',
        'v.2': 'The painter worked from life, over forty sittings.',
        'v.3': 'The portrait flatters its sitter: it hides the scar on his cheek.',
        'v.4': 'The sitter paid the painter to leave the scar out.',
        'v.5': 'The scar was painted over by a later restorer, not by the painter.',
        'v.6': 'The frame is worth more than the painting.'}
PARENT = {'v.2': ('v.1', 'pro'), 'v.3': ('v.1', 'con'), 'v.4': ('v.3', 'pro'), 'v.5': ('v.3', 'con'),
          'v.6': ('v.1', 'con')}
ACCURATE, INACCURATE = 'accurate(the_portrait)', 'inaccurate(the_portrait)'
REDUCES = 'reduces(night_ferry,late_shift_absences)'


def items(texts, parents, thesis_id):
    return {'discussion': {'id': thesis_id.split('.')[0], 'title': texts[thesis_id], 'thesis_claim_id': thesis_id},
            'items': [{'kialo_claim_id': c, 'text': t,
                       'kialo_parents': [{'claim_id': parents[c][0], 'relation': parents[c][1]}] if c in parents else []}
                      for c, t in texts.items()]}


def case(kind, formula, cid):
    c = {'format': 'wag-case/1', 'id': cid + '-case', 'discussion': cid.split('.')[0],
         'thesis': {'claim': cid, 'kind': kind, 'formula': formula},
         'default_context': 'present', 'contexts': [{'id': 'present', 'text': 'Judged now.'}],
         'actors': [], 'actions': []}
    if kind == 'value':
        c['contraries'] = [['accurate', 'inaccurate']]
    return c


def thesis(cid, formula, text):
    return {'kialo_claim_id': cid, 'literal': [text],
            'instances': [{'id': cid + '#1', 'primary': True, 'scheme': {'walton_id': 'none', 'fit': 'none'},
                           'bindings': {}, 'premises': [], 'conclusion': {'formula': formula, 'en': text}}]}


def reply(cid, text, premise, concludes, role, polarity, target, target_formula):
    """A reply coded with Other: one premise, its conclusion, at its target's conclusion."""
    return {'kialo_claim_id': cid, 'literal': [text],
            'instances': [{'id': cid + '#1', 'primary': True, 'scheme': {'walton_id': 'other', 'fit': 'reconstructed'},
                           'bindings': {}, 'premises': [{'role': 'premise', 'formula': premise}],
                           'conclusion': {'formula': concludes, 'en': text}}],
            'role': {'kind': role, 'polarity': polarity, 'cq': None},
            'target': {'actual': {'claim': target, 'instance': target + '#1', 'part': 'conclusion',
                                  'formula': target_formula}}}


def value_records():
    return {'format': 'wag-annotation/2', 'items': [
        thesis('v.1', ACCURATE, TEXT['v.1']),
        reply('v.2', TEXT['v.2'], 'worked_from_life(the_painter)', ACCURATE, 'independent_pro', 'for', 'v.1', ACCURATE),
        reply('v.3', TEXT['v.3'], 'hides(the_portrait,the_scar)', INACCURATE, 'independent_con', 'against', 'v.1',
              ACCURATE),
        reply('v.4', TEXT['v.4'], 'paid_to_omit(the_sitter,the_scar)', INACCURATE, 'independent_pro', 'for', 'v.3',
              INACCURATE),
        reply('v.5', TEXT['v.5'], 'painted_over_later(the_scar)', ACCURATE, 'independent_con', 'against', 'v.3',
              INACCURATE)]}


class ValueAndFact(unittest.TestCase):
    maxDiff = None

    def replay(self, name, records, its_items, its_case):
        code, got = handler.play(handler.written(name + '-records.json', records),
                                 handler.written(name + '-items.json', its_items),
                                 '--case', str(handler.written(name + '-case.json', its_case)), '--allow-missing')
        self.assertEqual(code, 0)
        rep = json.loads(got)
        return rep, {m['claim']: m for m in rep['moves']}

    def test_vf6_vf7_a_value_thesis_and_its_contrary(self):
        texts = {k: TEXT[k] for k in ('v.1', 'v.2', 'v.3', 'v.4', 'v.5')}
        rep, rows = self.replay('value', value_records(), items(texts, PARENT, 'v.1'), case('value', ACCURATE, 'v.1'))
        self.assertEqual((rep['kind'], handler.norm(rep['claim']), rep['played'], rep['not_played']),
                         ('value', ACCURATE, 4, 0))
        self.assertNotIn('no_profile', rep)
        # VF6: the pro supports the claim; the con, which concludes the contrary, attacks it.
        for cid, typ, concl in (('v.2', 'support', ACCURATE), ('v.3', 'attack', '¬' + ACCURATE)):
            with self.subTest(claim=cid):
                m = rows[cid]
                ex = m['executed']
                self.assertEqual((ex['type'], handler.norm(ex['target_stmt']), handler.norm(ex['conclusion'])),
                                 (typ, ACCURATE, concl))
                self.assertEqual((m['integration'], m['conclusion_preserved']), ('as_intended', True))
        self.assertEqual(rows['v.3']['contrary_as_negation'], {'annotated': INACCURATE, 'as': '¬' + ACCURATE})
        self.assertNotIn('contrary_as_negation', rows['v.2'])
        # VF7: at the con's statement, which the board has as the claim's negation.
        m = rows['v.4']
        self.assertEqual((m['executed']['type'], handler.norm(m['executed']['target_stmt']),
                          handler.norm(m['executed']['conclusion'])), ('support', '¬' + ACCURATE, '¬' + ACCURATE))
        self.assertEqual((m['integration'], m['conclusion_preserved'], m['contrary_as_negation']),
                         ('as_intended', True, {'annotated': INACCURATE, 'as': '¬' + ACCURATE}))
        m = rows['v.5']
        self.assertEqual((m['executed']['type'], handler.norm(m['executed']['target_stmt'])), ('attack', '¬' + ACCURATE))
        self.assertEqual((handler.norm(m['executed']['conclusion']), m['integration'], m['conclusion_preserved']),
                         (ACCURATE, 'as_intended', True))
        self.assertNotIn('contrary_as_negation', m)
        self.assertEqual(rep['contrary_as_negation'], 2)
        self.assertEqual(rep['integration']['as_intended'], 4)

    def test_vf8_a_fact_thesis(self):
        texts = {'f.1': 'The night ferry reduces absences after late shifts.',
                 'f.2': 'Since it began, the hospital has had fewer absences after late shifts.',
                 'f.3': 'Absences fell as much at the clinic the ferry does not serve.'}
        parents = {'f.2': ('f.1', 'pro'), 'f.3': ('f.1', 'con')}
        records = {'format': 'wag-annotation/2', 'items': [
            thesis('f.1', REDUCES, texts['f.1']),
            reply('f.2', texts['f.2'], 'fewer_absences_since(night_ferry)', REDUCES, 'independent_pro', 'for', 'f.1',
                  REDUCES),
            reply('f.3', texts['f.3'], 'fell_as_much_elsewhere(late_shift_absences)', '¬' + REDUCES, 'independent_con',
                  'against', 'f.1', REDUCES)]}
        rep, rows = self.replay('fact', records, items(texts, parents, 'f.1'), case('fact', REDUCES, 'f.1'))
        self.assertEqual((rep['kind'], rep['played'], rep['integration']['as_intended']), ('fact', 2, 2))
        self.assertNotIn('contrary_as_negation', rep)
        self.assertEqual((rows['f.3']['executed']['type'], handler.norm(rows['f.3']['executed']['conclusion']),
                          rows['f.3']['conclusion_preserved']), ('attack', '¬' + REDUCES, True))

    def test_vf10_replies_to_a_discussion_argument_against_the_thesis(self):
        # D073, D096, D181. Pro replies to Con's reconstruction, recorded under the thesis.
        texts = {'f.1': 'The ferry reduces absences.', 'f.2': 'Absences fell more among ferry riders.'}
        opposite = '¬' + REDUCES
        # Since change 6 (D020) the step's rule premise is defeasibly_implies(A,B).
        conditional = 'defeasibly_implies(clinic,' + opposite + ')'
        th = thesis('f.1', REDUCES, texts['f.1'])
        th['instances'].append({
            'id': 'f.1#2', 'primary': False, 'by': 'the discussion',
            'scheme': {'walton_id': 'defeasible_modus_ponens', 'fit': 'reconstructed'},
            'bindings': {'A': 'clinic', 'B': opposite}, 'conclusion': {'formula': opposite},
            'premises': [{'role': 'premise', 'formula': conditional}, {'role': 'premise', 'formula': 'clinic'}]})
        for scheme, part, target, board, conclusion in (
                ('other', 'conclusion', opposite, opposite, REDUCES),
                ('none', 'conclusion', opposite, opposite, REDUCES),
                ('other', 'premise', conditional, 'defeasibly_implies(clinic,not(' + REDUCES + '))', '¬' + conditional)):
            with self.subTest(scheme=scheme, part=part):
                r = reply('f.2', texts['f.2'], 'fewer_absences', conclusion,
                          'rebuttal' if part == 'conclusion' else 'premise_attack', 'against', 'f.1', target)
                r['target']['actual'].update(instance='f.1#2', part=part)
                if scheme == 'none':
                    r['instances'][0].update(scheme={'walton_id': 'none', 'fit': 'none'}, premises=[])
                rep, rows = self.replay('against', {'items': [th, r]}, items(texts, {'f.2': ('f.1', 'pro')}, 'f.1'),
                                        case('fact', REDUCES, 'f.1'))
                m = rows['f.2']
                self.assertEqual((rep['discussion'][0]['side'], m['side']), ('con', 'pro'))
                self.assertEqual((m.get('executed') or {}).get('target_stmt'), board, m['played'])
                self.assertEqual((m['integration'], m['conclusion_preserved']), ('as_intended', True))

    def test_vf11_a_discussion_step_on_a_reply_reaches_its_statement(self):
        # D183. The reply's conclusion negates a conditional whose consequent is a negation; the game writes that
        # inner negation not(...), the record writes it either way.
        safe = 'safe(bridge)'
        texts = {'b.1': 'The bridge is safe.', 'b.2': 'Corrosion does not settle it.', 'b.3': 'No inspection was made.'}

        def step(claim, ground, conclusion):
            return {'id': claim + '#2', 'primary': False, 'by': 'the discussion',
                    'scheme': {'walton_id': 'defeasible_modus_ponens', 'fit': 'reconstructed'},
                    'bindings': {'A': ground, 'B': conclusion}, 'conclusion': {'formula': conclusion},
                    'premises': [{'role': 'premise', 'formula': 'defeasibly_implies(%s,%s)' % (ground, conclusion)},
                                 {'role': 'premise', 'formula': ground}]}

        for inner in ('¬' + safe, 'not(' + safe + ')'):
            with self.subTest(inner=inner):
                cond = 'defeasibly_implies(corrosion,%s)' % inner
                th = thesis('b.1', safe, texts['b.1'])
                th['instances'].append(step('b.1', 'corrosion', '¬' + safe))
                r = reply('b.2', texts['b.2'], 'surface_only', '¬' + cond, 'premise_attack', 'against', 'b.1', cond)
                r['target']['actual'].update(instance='b.1#2', part='premise')
                r['instances'].append(step('b.2', 'inspected', '¬' + cond))
                child = reply('b.3', texts['b.3'], 'no_record', '¬inspected', 'premise_attack', 'against', 'b.2',
                              'inspected')
                child['target']['actual'].update(instance='b.2#2', part='premise')
                rep, rows = self.replay('chain', {'items': [th, r, child]},
                                        items(texts, {'b.2': ('b.1', 'pro'), 'b.3': ('b.2', 'con')}, 'b.1'),
                                        case('fact', safe, 'b.1'))
                self.assertEqual(rows['b.2']['integration'], 'as_intended')
                on_board = rows['b.2']['executed']['conclusion']
                self.assertEqual(on_board, '¬defeasibly_implies(corrosion,not(%s))' % safe)
                st = next(d for d in rep['discussion'] if d['instance'] == 'b.2#2')
                self.assertTrue(st['played'], st.get('error'))
                self.assertEqual(st['target_stmt'], on_board)
                self.assertEqual(rows['b.3']['integration'], 'as_intended')

    def test_vf9_a_formula_that_is_no_contrary_is_not_an_attack(self):
        texts = {k: TEXT[k] for k in ('v.1', 'v.2', 'v.6')}
        records = value_records()
        records['items'] = records['items'][:2] + [
            reply('v.6', TEXT['v.6'], 'worth_more(the_frame,the_portrait)', 'overpriced(the_portrait)',
                  'independent_con', 'against', 'v.1', ACCURATE)]
        rep, rows = self.replay('no-contrary', records, items(texts, PARENT, 'v.1'), case('value', ACCURATE, 'v.1'))
        m = rows['v.6']
        self.assertEqual(m['played'], 'other-new')  # an argument of its own, as an independent con was before
        self.assertNotIn('contrary_as_negation', m)
        self.assertNotIn('contrary_as_negation', rep)


if __name__ == '__main__':
    unittest.main(verbosity=2)
