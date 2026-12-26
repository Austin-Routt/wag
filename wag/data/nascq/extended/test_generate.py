"""Tests of generate.py, the game's extended schemes (docs/game-rules.md §9). Run: python3 -I test_generate.py"""

import importlib.util
import json
import os
import sys
import unittest
from unittest import mock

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
        ground = {s['id'] for s in walton['argument_schemes'] if s['id'] not in game
                  and any(not gen.variables(gen.parse(f), []) for r in ('premises', 'assumptions', 'exceptions', 'conclusions')
                          for f in s.get(r) or [])}
        self.assertEqual(len(ground), 13)
        # witness_testimony is in since change 6 applied D034 (proposal D186): it was left out while it kept in_domain(D,S).
        self.assertEqual(set(n['excluded']) & set(by_id), {'credible_source', 'pop_scheme'} | ground)

    def test_no_extended_scheme_has_a_ground_formula(self):
        # The review of game-moves (b6da10c), finding 4: a ground formula is one statement of the board that every
        # instance of its scheme shares (one argument for regulative_rule's exception excuse undercut every instance,
        # until D105 gave the excuse the agent and the act in change 6; its warrant do_obligator is ground still).
        import yaml
        ext = yaml.safe_load(gen.generate()[1])
        n = json.loads(gen.generate()[0])
        for s in ext['argument_schemes']:
            for role in ('premises', 'assumptions', 'exceptions', 'conclusions'):
                for f in s.get(role) or []:
                    self.assertTrue(gen.variables(gen.parse(f), []), (s['id'], role, f))
        for wid in ('regulative_rule', 'ad_hominem', 'rule_physical_world_1'):
            self.assertNotIn('AS:' + wid, n['schemes'])
            self.assertTrue(n['excluded'][wid].startswith('a ground formula every instance would share: '), wid)

    def test_a_scheme_a_decision_corrects_is_left_out_until_walton_yml_has_the_correction(self):
        # Finding 11: witness_testimony kept the reversed in_domain(D,S) that D034 corrects, and was left out. Since
        # change 6 (proposal D186) walton.yml has in_domain(S,D), so it is in; a pending correction still leaves out a
        # scheme while walton.yml keeps the formula it corrects, and only that one.
        import yaml
        walton = {s['id']: s for s in yaml.safe_load(gen.read(gen.WALTON))['argument_schemes']}
        self.assertEqual(gen.PENDING, {})
        self.assertIn('in_domain(S,D)', [gen.compact(f) for f in walton['witness_testimony']['premises']])
        n = json.loads(gen.generate()[0])
        self.assertIn('AS:witness_testimony', n['schemes'])
        self.assertNotIn('witness_testimony', n['excluded'])
        why = 'a pending correction (the test)'
        with mock.patch.dict(gen.PENDING, {'witness_testimony': ('in_domain(S,D)', why),
                                           'verbal_classification': ('no_such_formula(O)', 'not this one')}):
            n = json.loads(gen.generate()[0])
        self.assertEqual(n['excluded']['witness_testimony'], why)
        self.assertNotIn('AS:witness_testimony', n['schemes'])
        self.assertNotIn('verbal_classification', n['excluded'])
        self.assertIn('AS:verbal_classification', n['schemes'])

    def test_the_kinds_follow_questions_the_game_asks_so(self):
        # Each judgement names a question of the game's own data, asked as the typing says: KIND's at an exception,
        # INFERENCE_KIND's alone at the inference.
        edges = json.loads(gen.read(gen.BASE[2]))['ask_edges']
        asked = {(e['cq'], e['scheme']): e.get('locus') for e in edges}
        for table, locus in ((gen.KIND, 'exception'), (gen.INFERENCE_KIND, 'argument')):
            for k, (cq, scheme, _) in table.items():
                self.assertEqual(asked.get((cq, scheme)), locus, (k, cq, scheme))
        for k in ('biased/1', 'inconsistent_with_other_witnesses/1', 'great_side_effects/2', 'greater_side_effects/1',
                  'means_good_outweighs/2', 'difference_for/3', 'future_losses_outweigh/1', 'preventable_otherwise/2'):
            self.assertIn(k, gen.KIND)
        # Change 6 (a) (D002): the game asks CQ:other_event of AS:sign at its exception more_reliable(A,B), so the two
        # kinds that followed it at the inference follow it to the exception, and the game asks no question alone at
        # the inference that a kind could follow.
        for k in ('more_coherent_explanation/2', 'causes_both/2'):
            self.assertEqual(gen.KIND[k][:2], ('CQ:other_event', 'AS:sign'), k)
        self.assertEqual(gen.INFERENCE_KIND, {})
        self.assertNotIn('argument', set(asked.values()))

    def test_the_variable_type_rule(self):
        # The tie-break is a rule of the docstring: agent and action only when every place gives that type alone; else
        # the type every place allows, the first alphabetically where several are left; none common, the first of all.
        p = {('p/2', 0): {'goal'}, ('q/2', 0): {'event', 'goal'}, ('r/1', 0): {'domain'}, ('s/1', 0): {'proposition'},
             ('a/1', 0): {'agent'}, ('b/1', 0): {'agent', 'entity'}}
        f = lambda *fs: [gen.parse(x) for x in fs]
        self.assertEqual(gen.var_type('G', f('p(G,X)', 'q(G,X)'), p, ''), 'goal')
        self.assertEqual(gen.var_type('G', f('q(G,X)'), p, ''), 'event')
        self.assertEqual(gen.var_type('D', f('r(D)', 's(D)'), p, ''), 'domain')
        self.assertEqual(gen.var_type('A', f('a(A)'), p, ''), 'agent')
        self.assertEqual(gen.var_type('A', f('a(A)', 'b(A)'), p, ''), 'entity')
        self.assertEqual(gen.var_type('Z', f('t(Z)'), p, ''), 'entity')
        self.assertEqual(gen.var_type('S', f('a(S)'), p, 'S'), 'proposition')

    def test_the_shared_places_type_no_variable(self):
        # Change 6 (a): the game's analogy types corresponds/2's places as claims (P1, P2) and difference_against/3's
        # as cases and a claim; the practical analogies fill the claim places with actions (D001), so those places say
        # nothing of their variables (SHARED_PLACES): X1 stays an entity and X2, the action recommended, an action, as
        # before. Since the D047 review of change 6 (a), round 3 (GAME #5), the places are left out by position: the
        # difference exceptions' two cases type their variables, so a fortiori's C2 and relevant_difference's C1 and C2
        # are cases, as analogy's are (they were entities while the whole predicates were left out).
        n = json.loads(gen.generate()[0])
        for gid in ('AS:practical_analogy_positive', 'AS:practical_analogy_negative'):
            v = n['schemes'][gid]['variables']
            self.assertEqual((v['X1']['type'], v['X2']['type']), ('entity', 'action'), gid)
            self.assertEqual((v['A1']['type'], v['A2']['type']), ('case', 'case'), gid)
        v = n['schemes']['AS:a_fortiori']['variables']
        self.assertEqual((v['P1']['type'], v['C1']['type'], v['C2']['type']), ('proposition', 'case', 'case'))
        v = n['schemes']['AS:relevant_difference']['variables']
        self.assertEqual((v['C1']['type'], v['C2']['type']), ('case', 'case'))
        self.assertEqual(gen.SHARED_PLACES, {('corresponds/2', 0), ('corresponds/2', 1), ('difference_against/3', 2),
                                             ('difference_for/3', 2)})
        p = {('c/2', 1): {'proposition'}, ('corresponds/2', 1): {'proposition'}, ('s/1', 0): {'action'},
             ('difference_against/3', 0): {'case'}, ('difference_against/3', 2): {'proposition'}}
        f = lambda *fs: [gen.parse(x) for x in fs]
        self.assertEqual(gen.var_type('X', f('corresponds(Y,X)', 's(X)'), p, ''), 'action')
        self.assertEqual(gen.var_type('X', f('c(Y,X)', 's(X)'), p, ''), 'entity')
        self.assertEqual(gen.var_type('A', f('difference_against(A,B,X)'), p, ''), 'case')
        self.assertEqual(gen.var_type('X', f('difference_against(A,B,X)', 's(X)'), p, ''), 'action')

    def test_the_correspondence_is_typed_alike_in_either_order(self):
        # The D047 review of change 6 (a), rounds 2 and 3 (GAME #5): corresponds/2 pairs two claims in argument from
        # analogy and a fortiori, and two actions in the practical analogies (D001), and the difference exceptions'
        # third place takes them likewise. (1) The layer is the same whatever the order in which the generator meets
        # the schemes, walton.yml's and the game's: their types, questions and edges (the order of the output and the
        # digests of the sources aside). (2) Whichever schemes type the shared places, and in whichever order they
        # do, the analogies' variables are typed alike: the shared places type nothing, where without SHARED_PLACES a
        # practical analogy's X1 would take the type of whichever scheme typed corresponds/2. The game plays these
        # types in wag/internal/game/analogy_pairs_test.go: the intended pairs accepted, a claim where an action is
        # typed and an action where a claim is typed refused.
        import yaml
        read = gen.read

        def reversed_order(rel):
            b = read(rel)
            if rel in (gen.WALTON, gen.CORE):
                d = yaml.safe_load(b)
                d['argument_schemes'].reverse()
                return yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=1000).encode('utf-8')
            if rel == gen.BASE[0]:
                return json.dumps(dict(reversed(list(json.loads(b).items()))), ensure_ascii=False).encode('utf-8')
            return b

        def layer(text):
            n = json.loads(text)
            del n['sources']
            n['ask_edges'] = sorted(n['ask_edges'], key=lambda e: e['cq'])
            return n

        shipped = gen.generate()
        with mock.patch.object(gen, 'read', reversed_order):
            other = gen.generate()
        self.assertEqual(layer(other[0]), layer(shipped[0]))
        self.assertEqual(list(json.loads(other[0])['schemes']), list(reversed(list(json.loads(shipped[0])['schemes']))))
        by_id = lambda t: {s['id']: s for s in yaml.safe_load(t)['argument_schemes']}
        self.assertEqual(by_id(other[1]), by_id(shipped[1]))
        self.assertEqual(yaml.safe_load(other[1])['language'], yaml.safe_load(shipped[1])['language'])
        # (2) The places as the game's schemes would type them: corresponds/2 as claims (the game's analogy), as
        # actions (were a practical analogy a game scheme), both, in either order, or neither.
        f = lambda *fs: [gen.parse(x) for x in fs]
        positive = f('right_to_do(A1,X1)', 'similar_to(A1,A2)', 'corresponds(X1,X2)', 'difference_against(A1,A2,X2)',
                     'should_be_performed(X2)')
        fortiori = f('in_case(P1,C1)', 'stronger_case(C2,C1,P2)', 'corresponds(P1,P2)', 'difference_against(C1,C2,P2)',
                     'P2')
        base = {('should_be_performed/1', 0): {'action'}, ('in_case/2', 0): {'proposition'}, ('in_case/2', 1): {'case'},
                ('similar_to/2', 0): {'case'}, ('similar_to/2', 1): {'case'}, ('difference_against/3', 0): {'case'},
                ('difference_against/3', 1): {'case'}}
        claims = {('corresponds/2', 0): {'proposition'}, ('corresponds/2', 1): {'proposition'},
                  ('difference_against/3', 2): {'proposition'}}
        actions = {('corresponds/2', 0): {'action'}, ('corresponds/2', 1): {'action'}, ('difference_against/3', 2): {'action'}}

        def registered(*typings):
            out = {k: set(v) for k, v in base.items()}
            for t in typings:
                for k, v in t.items():
                    out.setdefault(k, set()).update(v)
            return out

        for order in ((), (claims,), (actions,), (claims, actions), (actions, claims)):
            places = registered(*order)
            types = {v: gen.var_type(v, positive, places, '') for v in ('A1', 'A2', 'X1', 'X2')}
            types.update({'P1': gen.var_type('P1', fortiori, places, 'P2'), 'C2': gen.var_type('C2', fortiori, places, 'P2')})
            self.assertEqual(types, {'A1': 'case', 'A2': 'case', 'X1': 'entity', 'X2': 'action', 'P1': 'proposition',
                                     'C2': 'case'}, len(order))
        with mock.patch.object(gen, 'SHARED_PLACES', set()):
            self.assertEqual(gen.var_type('X1', positive, registered(claims), ''), 'proposition')
            self.assertEqual(gen.var_type('X1', positive, registered(actions), ''), 'action')

    def test_a_variable_that_stands_for_a_statement_is_a_proposition(self):
        # D181: a whole formula (or its negation), an argument of implies (negated or not), or the filler of a
        # reviewed statement place is a proposition, whatever its places' types; a variable in another place is not.
        p = {('a/1', 0): {'agent'}, ('e/1', 0): {'entity'}}
        f = lambda *fs: [gen.parse(x) for x in fs]
        self.assertEqual(gen.var_type('A', f('implies(A,B)', 'A', 'B'), p, 'B'), 'proposition')
        self.assertEqual(gen.var_type('A', f('implies(¬A,B)', 'B'), p, 'B'), 'proposition')
        self.assertEqual(gen.var_type('S', f('would_be_known(S)', '¬known(S)', '¬S'), p, ''), 'proposition')
        self.assertEqual(gen.var_type('A', f('generally_accepted(A)', 'e(A)'), p, ''), 'proposition')
        self.assertEqual(gen.var_type('A', f('a(A)', 'e(A)'), p, ''), 'entity')
        self.assertEqual(gen.var_type('P', f('good_group(G,P)', 'should_accept(P)'), p, ''), 'entity')

    def test_the_reviewed_statement_places_are_places_of_the_schemes(self):
        # Every reviewed place (D181) is a place of a predicate the extended language says, at an argument position its
        # template has, filled by a variable of some extended scheme; the places left out on review stay out; and
        # each variable the extended data types proposition stands for a statement by the rule.
        _, yaml_text = gen.generate()
        import yaml
        d = yaml.safe_load(yaml_text)
        filled = set()
        for s in d['argument_schemes']:
            for r in ('premises', 'assumptions', 'exceptions', 'conclusions'):
                for x in s.get(r) or []:
                    t = gen.parse(x)
                    body = t[1] if t[0] == 'neg' else t
                    if body[0] == 'cmp':
                        for i, a in enumerate(body[2]):
                            if (a[1] if a[0] == 'neg' else a)[0] == 'var':
                                filled.add((gen.key(body), i))
        for k, i in sorted(gen.STATEMENT_PLACES):
            self.assertIn(k, d['language'], k)
            self.assertGreater(d['language'][k].count('%s'), i, (k, i))
            self.assertIn((k, i), filled, (k, i))
        for left_out in (('should_accept/1', 0), ('to_think_acceptable/1', 0), ('descriptions_opposite/2', 1),
                         ('diagram_set/3', 2)):
            self.assertNotIn(left_out, gen.STATEMENT_PLACES)
        # A variable typed proposition stands for a statement (D181), is the answer variable, or fills only places
        # the game's own schemes type proposition (a fortiori's P1 in in_case(P1,C1), as analogy's A).
        core = yaml.safe_load(gen.read(gen.CORE))
        base = [json.loads(gen.read(x)) for x in gen.BASE]
        _, places, _, _ = gen.base_typing(core, base[0], base[2])
        n = json.loads(gen.generate()[0])
        by_id = {s['id']: s for s in d['argument_schemes']}
        typed = by_place = 0
        for gid, node in n['schemes'].items():
            s = by_id[node['carneades_id']]
            fs = [gen.parse(x) for r in ('premises', 'assumptions', 'exceptions', 'conclusions') for x in s.get(r) or []]
            for v, spec in node['variables'].items():
                if spec['type'] != 'proposition':
                    continue
                typed += 1
                if gen.stands_for_statement(v, fs) or v == node.get('answer_variable'):
                    continue
                self.assertEqual(gen.var_type(v, fs, places, ''), 'proposition', (gid, v))
                by_place += 1
        # 36 until change 6: rule's situation A, a statement by case/1's place, is the situation of each of its two
        # forms since D026 (rule_evaluative's A and rule_prescriptive's A); proposal D186 added two answer variables,
        # bridge_from_popular_opinion's A and witness_testimony's S (in the extended layer since D034 was applied), and
        # proposal D188 two more, reductio's S and C, each a statement by its places (merged on change 6 (a)'s
        # integration branch).
        self.assertEqual((typed, by_place), (41, 1))

    def test_the_typing_follows_the_game_and_marks_the_default_provisional(self):
        # Finding 10: the default keeps walton.yml's own typing, an exception, provisionally; a question about the
        # inference as a whole is asked there, provisionally; an exception the game asks alone at the inference
        # (INFERENCE_KIND) is asked there, as CQ:other_event was until change 6 (a), which leaves the table empty.
        n = json.loads(gen.generate()[0])
        edges = {e['cq']: e for e in n['ask_edges']}
        for cid, q in n['critical_questions'].items():
            locus = edges[cid]['locus']
            if q.get('provisional'):
                self.assertIn(cid, n['provisional'])
                if q['typed_as'] == 'exception':
                    self.assertEqual(locus, 'exception', cid)
                    self.assertTrue(edges[cid].get('pattern'), cid)
                    self.assertIn('kept', q['typing'], cid)
                else:
                    self.assertEqual((q['typed_as'], locus), ('assumption', 'argument'), cid)
                    self.assertIn('the inference as a whole', q['typing'], cid)
            elif q['typed_as'] == 'exception':
                self.assertEqual(locus, 'exception', cid)
                self.assertRegex(q['typing'], r'as the game asks CQ:\w+ of AS:\w+', cid)
            elif locus == 'argument':
                self.assertEqual(q['typed_as'], 'assumption', cid)
                self.assertRegex(q['typing'], r'as the game asks CQ:other_event of AS:sign', cid)
            else:
                self.assertEqual(locus, 'premise', cid)
        self.assertEqual(sorted(k for k, v in n['critical_questions'].items() if v.get('provisional')), n['provisional'])
        # 21 until change 5; its proposal D173 (version 3) added ten exceptions of a kind the game types nowhere
        # (end_too_slight, incentive_prediction's, lesser_evil's two, parallel_argument_refutation's, the four
        # pragmatic schemes' and treat_alike's), each kept as walton.yml types it, provisionally. 31 until change 6;
        # its proposal D019-D020-D024-D026 (version 6) added three: established_rule_actor's two exceptions (55.1 CQ2
        # and CQ3) and defeasible_modus_ponens's rule_excepted (walton/rule_excepted); established_rule's 55.1 CQ2 and
        # CQ3, provisional before as questions about the inference, are provisional still, at their exceptions. Its
        # proposal D186 added five: the new exceptions unconsidered_alternative (alternative_cognitive),
        # doubtful_classification (verbal_classification, 14/CQ2's second target) and acceptance_not_evidence
        # (bridge_from_popular_opinion), and witness_testimony's 3/CQ2 and 3/CQ5, in the layer since D034 was applied.
        # exception_to_rule's new exception, difference_against(C,C2,S), is typed as the game types analogy's. Its
        # proposal D188 added two more (partial_ground's carries_over and track_record's changed_since): 41 as change
        # 6 (a)'s integration branch merged the three. Its D047 review's round 1 rejected track_record, which went
        # with its changed_since (2026-12-25): 40.
        self.assertEqual(len(n['provisional']), 40)

    def test_a_target_s_own_paraphrase_is_its_question_s_text(self):
        # The D047 review of change 6 (a), round 3, RULES 1: 55.1 CQ1 is asked once per target, at has_conclusion(R,C)
        # (.a) and at applicable(R) (.b). applicable(R) names the rule alone, so every application of R shares it, and
        # a "no" to the question's own words, which are about this case, would undermine them all: its target gives
        # the question asked there its own, rule-wide words, and .a keeps the question's.
        import yaml
        path = os.path.join(gen.CATALOGUE, 'established_rule.yml')
        entry = yaml.safe_load(gen.read(path))
        q = next(x for x in entry['critical_questions'] if x['id'] == '55.1/CQ1')
        names = ['R', 'C']
        self.assertEqual([(t['formula'], t['locus']) for t in q['targets']],
                         [('has_conclusion(R,C)', 'premise'), ('applicable(R)', 'premise')])
        self.assertNotIn('paraphrase', q['targets'][0])
        own = q['targets'][1]['paraphrase']
        n = json.loads(gen.generate()[0])
        cqs, edges = n['critical_questions'], {e['cq']: e for e in n['ask_edges']}
        a, b = 'CQ:established_rule:55.1.CQ1.a', 'CQ:established_rule:55.1.CQ1.b'
        self.assertEqual((edges[a]['pattern'], edges[b]['pattern']), ('has_conclusion({R},{C})', 'applicable({R})'))
        self.assertEqual(cqs[a]['question_template_en'], gen.brace(' '.join(q['paraphrase'].split()), names))
        self.assertEqual(cqs[b]['question_template_en'], gen.brace(own, names))
        self.assertEqual(cqs[b]['question_template_en'], 'Does {R} govern the matter it is applied to at all?')
        self.assertNotIn('{C}', cqs[b]['question_template_en'])
        # Without the target's paraphrase both targets' questions take the question's; with the question no longer
        # drafted, neither paraphrase is used, and each question reads its formula.
        read = gen.read

        def edited(change):
            def fake(rel):
                if rel != path:
                    return read(rel)
                e = yaml.safe_load(read(rel))
                change(next(x for x in e['critical_questions'] if x['id'] == '55.1/CQ1'))
                return yaml.safe_dump(e, allow_unicode=True).encode('utf-8')
            return fake

        def without(x):
            del x['targets'][1]['paraphrase']

        def undrafted(x):
            x['status'] = 'todo'

        with mock.patch.object(gen, 'read', edited(without)):
            m = json.loads(gen.generate()[0])['critical_questions']
        self.assertEqual(m[b]['question_template_en'], cqs[a]['question_template_en'])
        self.assertEqual(m[a], cqs[a])
        with mock.patch.object(gen, 'read', edited(undrafted)):
            m = json.loads(gen.generate()[0])['critical_questions']
        for cid in (a, b):
            self.assertTrue(m[cid]['question_template_en'].startswith('Does it hold that '), m[cid])
            self.assertEqual(m[cid]['answer_en'], {'against': 'no', 'for': 'yes'})
        # In the extended schemes' entries, only this target has words of its own.
        own_targets = []
        for node in n['schemes'].values():
            wid = node['carneades_id']
            e = yaml.safe_load(gen.read(os.path.join(gen.CATALOGUE, wid + '.yml')))
            own_targets += [(wid, x['id'], t['formula']) for x in e.get('critical_questions') or []
                            for t in x.get('targets') or [] if 'paraphrase' in t]
        self.assertEqual(own_targets, [('established_rule', '55.1/CQ1', 'applicable(R)')])
        self.assertEqual(gen.target_text(q, None, names), '')
        self.assertEqual(gen.target_text({'status': 'todo'}, {'paraphrase': own}, names), '')
        self.assertEqual(gen.target_text(q, q['targets'][0], names), '')

    def test_a_bare_negative_of_56_cq1_presses_56_cq2(self):
        # The D047 review of change 6 (a), round 3, RULES 3: a reply that only denies that X is of a recognized kind
        # does not show that it is no exception; it presses 56 CQ2, at exception_backed(R,X), and X's qualification,
        # case_exception(R,X), stands. So 56 CQ1, at case_exception(R,X), is not asked alone: its `bare` names CQ2,
        # which is asked alone at the assumption (the game's Q1 reads it: TestExceptionalBareNegativeOnRecognition).
        n = json.loads(gen.generate()[0])
        cqs, edges = n['critical_questions'], {e['cq']: e for e in n['ask_edges']}
        cq1, cq2 = 'CQ:exceptional:56.CQ1', 'CQ:exceptional:56.CQ2'
        self.assertEqual(gen.PRESSES, {('exceptional', '56/CQ1'): '56/CQ2'})
        self.assertEqual(cqs[cq1]['bare'], cq2)
        self.assertEqual((edges[cq1]['locus'], edges[cq1]['pattern']), ('premise', 'case_exception({R},{X})'))
        self.assertEqual((edges[cq2]['locus'], edges[cq2]['pattern'], cqs[cq2]['typed_as']),
                         ('premise', 'exception_backed({R},{X})', 'assumption'))
        self.assertIn('not asked alone', cqs[cq1]['typing'])
        self.assertEqual(sorted(k for k, v in cqs.items() if 'bare' in v), [cq1])
        self.assertNotIn('bare', cqs[cq2])
        with mock.patch.dict(gen.PRESSES, {('exceptional', '56/CQ1'): '56/CQ9'}):
            with self.assertRaises(SystemExit):
                gen.generate()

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
