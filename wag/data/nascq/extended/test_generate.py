"""Tests of generate.py, the game's extended schemes (docs/game-rules.md §9). Run: python3 -I test_generate.py"""

import importlib.util
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def load():
    spec = importlib.util.spec_from_file_location('wag_extended_generate', os.path.join(HERE, 'generate.py'))
    module = importlib.util.module_from_spec(spec)
    before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = before
    return module


gen = load()


class Generate(unittest.TestCase):
    def test_the_committed_files_are_what_it_writes(self):
        nascq_text, yaml_text = gen.generate()
        with open(os.path.join(HERE, 'nascq.json'), encoding='utf-8') as fh:
            self.assertEqual(fh.read(), nascq_text, 'run python3 -I wag/data/nascq/extended/generate.py')
        with open(os.path.join(HERE, 'schemes.yml'), encoding='utf-8') as fh:
            self.assertEqual(fh.read(), yaml_text, 'run python3 -I wag/data/nascq/extended/generate.py')

    def test_the_formulas_are_walton_ymls_and_the_game_schemes_are_left_out(self):
        import yaml
        walton = yaml.safe_load(gen.read(gen.WALTON))
        by_id = {s['id']: s for s in walton['argument_schemes']}
        ext = yaml.safe_load(gen.generate()[1])
        n = json.loads(gen.generate()[0])
        game = {v['carneades_id'] for v in json.loads(gen.read(gen.BASE[0])).values()}
        for s in ext['argument_schemes']:
            self.assertNotIn(s['id'], game)
            w = by_id[s['id']]
            for role in ('premises', 'assumptions', 'exceptions', 'conclusions'):
                self.assertEqual(s.get(role) or [], [gen.compact(f) for f in w.get(role) or []], (s['id'], role))
            self.assertIn('AS:' + s['id'], n['schemes'])
        self.assertEqual(set(n['excluded']) & set(by_id), {'credible_source', 'pop_scheme'})

    def test_the_typing_follows_the_game_and_marks_the_default_provisional(self):
        n = json.loads(gen.generate()[0])
        edges = {e['cq']: e for e in n['ask_edges']}
        for cid, q in n['critical_questions'].items():
            locus = edges[cid]['locus']
            if q.get('provisional'):
                self.assertEqual((q['typed_as'], locus), ('assumption', 'argument'), cid)
                self.assertIn(cid, n['provisional'])
            elif q['typed_as'] == 'exception':
                self.assertEqual(locus, 'exception', cid)
                self.assertRegex(q['typing'], r'as the game asks CQ:\w+ of AS:\w+', cid)
            else:
                self.assertEqual(locus, 'premise', cid)
        self.assertEqual(sorted(k for k, v in n['critical_questions'].items() if v.get('provisional')), n['provisional'])

    def test_reading_fills_templates_as_go_does(self):
        self.assertEqual(gen.go_sprintf('I will bring about %[2]s if you go ahead with %[1]s.', ['{A}', '{B}']),
                         'I will bring about {B} if you go ahead with {A}.')
        self.assertEqual(gen.go_sprintf('100%% of %s', ['{X}']), '100% of {X}')
        lang = {'causes/2': 'Event %s causes event %s.', 'based_on_evidence/1': 'The assertion %s is based on evidence.',
                'asserts/2': '%s asserts that %s is true.'}
        self.assertEqual(gen.reading(gen.parse('causes(E1,E2)'), lang), 'Event {E1} causes event {E2}.')
        self.assertEqual(gen.reading(gen.parse('based_on_evidence(asserts(W,S))'), lang),
                         'The assertion "{W} asserts that {S} is true" is based on evidence.')
        self.assertEqual(gen.reading(gen.parse('¬causes(E1,E2)'), lang), 'It is not the case that event {E1} causes event {E2}'.replace('event {E1}', 'Event {E1}', 0) if False else
                         'It is not the case that "Event {E1} causes event {E2}"')
        self.assertEqual(gen.brace('Is X an acceptable thing for P to do?', ['P', 'X']), 'Is {X} an acceptable thing for {P} to do?')


if __name__ == '__main__':
    unittest.main()
