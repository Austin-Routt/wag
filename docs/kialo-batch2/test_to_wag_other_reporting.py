"""The replay's label for a claim coded Other: cases T1-T9 (d086-first-gold.md §6; ChatGPT's patch 03; T8
after step 1's planted defects, T9 after its independent review); and for a changed conclusion, cases
T10-T19 with T6 corrected (F3 of the external review of exchange 3, ChatGPT's patch 01 with the check's
changes); and for a bare assertion, cases T29-T31 (since the assert move, docs/game-rules.md §10: its own statement
asserted at its target, which asks no question; but a bare denial coded as the answer to a question the game asks
alone at that premise is that challenge, as before, and falls back to the assertion, question_changed, where the game
refuses it or does not ask it alone there: the review of game-moves, b6da10c, finding 3b); and for a move at a premise
of a claim played with Other, cases
T32-T36 (S7: the premise as the game keys Other's free text; their stand-in, Engine, keys it as the game does). A
capturing transport stands in for the server: the tests
read labels only. It concludes as the
engine does: a move about a statement or a premise, that formula or its negation; an answer at an
exception, the exception for an attack and its negation for a defence; a new argument, the formula given."""
import contextlib, copy, hashlib, importlib.util, io, json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
sys.dont_write_bytecode = True  # no __pycache__ beside to_wag.py: the tree stays clean
spec = importlib.util.spec_from_file_location('replay', Path(__file__).parent / 'to_wag.py')
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)

class OtherReporting(unittest.TestCase):

    def route(self, wid='other', role='premise_attack', polarity='against', cq=None, refuse_cq=False, new_statement=False, conclusion_kind="matched", lose_reply=False, part='premise', new_conclusion='new_statement',
              conclusion=None, parent_wid='negative_consequences', parent_concludes=None, board=None, cq_error='S-test: scripted CQ refusal',
              target_formula=None, thesis_formula=None, moves=None, refuse_assert=None, statements=()):
        # conclusion: the reply's annotated conclusion, given (T21, T22); parent_wid: the parent's scheme (one the
        # game lacks plays it with Other, T24); parent_concludes: the formula the parent's argument concludes in
        # place of its annotated one (T22); board: with it, a move about a statement that is neither the thesis,
        # an argument's conclusion nor one of these is refused (S7), as the game refuses it (T22); cq_error: the
        # refusal of a scripted CQ route (T24); target_formula, thesis_formula: the reply's target formula and the
        # thesis's conclusion as written (T25); moves: the options the game lists at an argument
        # (/api/games/{id}/moves?target=...), each a dict as MoveOption is (T29-T31; else none is listed); statements:
        # more statements on the board, as the game keys them (T40).
        # Every call is kept in self.calls.
        claim = 'should_be_performed(tax_meat)'
        premise = 'brings_about(tax_meat,starvation_from_reduced_meat_access)'

        def inst(cid, wid, formula, bindings):
            return {'id': cid + '#1', 'primary': True, 'scheme': {'walton_id': wid, 'fit': 'reconstructed'}, 'bindings': bindings, 'premises': [], 'conclusion': {'formula': formula, 'en': formula or 'Reply'}}
        ann = {'items': [{'kialo_claim_id': 'thesis', 'instances': [inst('thesis', 'none', thesis_formula or claim, {})]}, {'kialo_claim_id': 'parent', 'literal': ['A reconstructed consequence argument.'], 'instances': [inst('parent', parent_wid, '¬' + claim, {'A': 'tax_meat', 'G': 'starvation_from_reduced_meat_access'})], 'role': {'kind': 'independent_con', 'polarity': 'against'}, 'target': {'actual': {'claim': 'thesis', 'part': 'conclusion', 'formula': claim}}}, {'kialo_claim_id': 'reply', 'literal': ['The people said to be harmed do not consume the taxed good.'], 'instances': [inst('reply', wid, ('¬' if polarity == 'against' else '') + premise, {})], 'role': {'kind': role, 'polarity': polarity, 'cq': cq}, 'target': {'actual': None if new_statement else {'claim': 'parent', 'instance': 'parent#1', 'part': part, 'formula': target_formula or (None if part == 'inference' else '¬' + claim if part == 'conclusion' else premise)}}}]}
        if part == 'exception':
            # R8: a claim at an exception concludes it against the argument, its negation for it.
            ann["items"][-1]["instances"][0]["conclusion"]["formula"] = ('¬' if polarity == 'for' else '') + premise
        if conclusion_kind == "different":
            ann["items"][-1]["instances"][0]["conclusion"]["formula"] = "background_fact"
        elif conclusion_kind == "null":
            ann["items"][-1]["instances"][0]["conclusion"]["formula"] = None
        elif conclusion_kind == "spaced":
            ann["items"][-1]["instances"][0]["conclusion"]["formula"] = "¬ brings_about( tax_meat , starvation_from_reduced_meat_access )"
        elif conclusion_kind == "not":
            ann["items"][-1]["instances"][0]["conclusion"]["formula"] = "not(brings_about(tax_meat,starvation_from_reduced_meat_access))"
        if conclusion is not None:
            ann["items"][-1]["instances"][0]["conclusion"]["formula"] = conclusion
        # Each claim placed as Kialo places it: the side that moves is composed along the target chain, and a claim
        # that names no target has its placement's side (D073).
        placed = {'parent': [{'claim_id': 'thesis', 'relation': 'con'}],
                  'reply': [{'claim_id': 'parent', 'relation': 'pro' if polarity == 'for' else 'con'}]}
        items = {'discussion': {'thesis_claim_id': 'thesis'}, 'items': [{'kialo_claim_id': x['kialo_claim_id'], 'text': 'Synthetic routing fixture', 'kialo_parents': placed.get(x['kialo_claim_id'], [])} for x in ann['items']]}
        state = {'id': 'test', 'active': 'Pro', 'arguments': {}, 'statements': {claim: {'label': 'out'}}}
        state['statements'].update((k, {'label': 'in'}) for k in statements)
        actions = []
        self.calls = []

        def transport(base, path, body=None):
            self.calls.append((path, body))
            if path == '/api/meta':
                return {'schemes': [{'id': 'AS:negative_consequences', 'carneades_id': 'negative_consequences'}, {'id': 'AS:other', 'carneades_id': 'other', 'optional': True}]}
            if path.endswith('/export'):
                return {'data_sha256': 'capturing-transport-only'}
            if moves is not None and '/moves?target=' in path:
                return moves
            if path.endswith('/move'):
                action = body['action']
                actions.append(action)
                if action.get('type') == 'abstain':
                    state['active'] = 'Con' if state['active'] == 'Pro' else 'Pro'
                    return {'result': {'accepted': True}}
                target = action.get('target_stmt_id')
                if board is not None and target and target != claim and target not in board and \
                        target not in (a['conclusion'] for a in state['arguments'].values()):
                    return {'result': {'accepted': False, 'error': f'S7: statement "{target}" is not on the board'}}
                if refuse_cq and action.get('answers_cq_id'):
                    return {'result': {'accepted': False, 'error': cq_error}}
                if refuse_assert and action.get('type') == 'assert':
                    return {'result': {'accepted': False, 'error': refuse_assert}}
                aid = 'a' + str(len(state['arguments']) + 1)
                if lose_reply and action.get('target_stmt_id') == premise:
                    # T8: the move is accepted, but its argument is not in the state, so no conclusion shows.
                    state['active'] = 'Con' if state['active'] == 'Pro' else 'Pro'
                    return {'result': {'accepted': True, 'arg_ids': ['a_lost']}}
                formula = action.get('target_stmt_id') or action.get('target_premise_id')
                if not formula and action.get('answers_cq_id') and part == 'exception':
                    formula = premise  # the exception: E for an attack, ¬E for a defence (answers.go)
                    formula = formula if action.get('type') == 'attack' else '¬' + formula
                elif action.get('attack_type') == 'undercutter':
                    formula = 'undercut(' + action['target_arg_id'] + ')'
                elif not formula:
                    formula = new_conclusion
                elif action.get('type') == 'attack':
                    formula = '¬' + formula if not formula.startswith('¬') else formula[1:]
                if parent_concludes and action.get('text') == 'A reconstructed consequence argument.':
                    formula = parent_concludes
                state['arguments'][aid] = {'conclusion': formula}
                state['active'] = 'Con' if state['active'] == 'Pro' else 'Pro'
                return {'result': {'accepted': True, 'arg_ids': [aid]}}
            return state
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            for n, v in [('annotations.json', ann), ('items.json', items), ('case.json', {})]:
                (p / n).write_text(json.dumps(v))
            argv = ['to_wag.py', str(p / 'annotations.json'), str(p / 'items.json'), 'http://capture', '--report', str(p / 'report.json')]
            replay.WALTON_TO_WAG.clear()
            with mock.patch.object(replay, 'call', transport), mock.patch.object(sys, 'argv', argv), contextlib.redirect_stdout(io.StringIO()):
                replay.main()
            report = json.loads((p / 'report.json').read_text())
            self.report = report
            self.summary = report['integration']
            self.rows = {x['claim']: x for x in report['moves']}
            result = next((x for x in report['moves'] if x['claim'] == 'reply'))
        return (result, actions)

    def test_t25_ids_sent_without_gos_whitespace(self):
        # Case T25 (the check of L and K2, W4): the replay sends a statement's id as norm compares it, without
        # Go's whitespace; the game looks a statement up as written, so an id with a tab was refused (S7).
        premise = 'brings_about(tax_meat,starvation_from_reduced_meat_access)'
        for space in ('\t', '\u00a0', '\u3000'):
            with self.subTest(space=repr(space)):
                written = premise.replace(',', ',' + space, 1)
                result, actions = self.route(target_formula=written, board={premise})
                self.assertEqual(actions[-1]['target_stmt_id'], premise)
                self.assertEqual(result['integration'], 'as_intended')
                # A bare denial, played as the assertion of its own statement against that premise (D147).
                result, actions = self.route(wid='none', target_formula=written)
                self.assertEqual((actions[-1]['type'], actions[-1]['target_stmt_id'], actions[-1]['polarity']),
                                 ('assert', premise, 'against'))
                # An answer through a question at that premise, by a scheme the game has.
                result, actions = self.route(wid='negative_consequences', role='cq_answer', cq='CQ:likelihood', target_formula=written)
                self.assertTrue(any(a.get('target_premise_id') == premise for a in actions), actions)
                self.assertFalse(any(space in json.dumps(a, ensure_ascii=False) for a in actions), actions)
                # The thesis's conclusion, the game's claim.
                self.route(thesis_formula='should_be_performed(' + space + 'tax_meat)')
                made = [b for path, b in self.calls if path == '/api/games']
                self.assertEqual(made[0]['claim'], 'should_be_performed(tax_meat)')

    def test_t26_the_replay_maps_no_scheme_to_other(self):
        # Case T26: an optional scheme (Other, which /api/meta marks so) is not mapped, so a claim coded other
        # is played with Other first, and a conclusion_changed row is its first route's move (T24). The
        # game's data has no scheme whose carneades_id is other (TestT26NoPlayedSchemeIsOther, in Go, reads
        # /api/meta itself).
        meta = {'schemes': [{'id': 'AS:negative_consequences', 'carneades_id': 'negative_consequences'},
                            {'id': 'AS:other', 'carneades_id': 'other', 'optional': True}]}
        self.assertNotIn('other', replay.game_schemes(meta))
        data = json.loads((Path(__file__).parent / '../../wag/data/nascq/schemes.json').read_text(encoding='utf-8'))
        self.assertFalse([k for k, v in data.items() if v.get('carneades_id') == 'other'])

    def test_an2_the_files_read_as_go_reads_them(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / 'items.json').write_text(json.dumps({'discussion': {'thesis_claim_id': 'thesis'}, 'items': []}))
            for raw, why in ((b'{"items": [], "items": []}', "gives the member 'items' twice in one object"),
                             (b'{"Items": []}', 'requires an items array'),
                             (b'{"items": [{"kialo_claim_id": "x", "n": NaN}]}', 'is not JSON (NaN is not a JSON value)')):
                with self.subTest(why=why):
                    (p / 'ann.json').write_bytes(raw)
                    r = subprocess.run([sys.executable, '-I', '-B', str(Path(__file__).parent / 'to_wag.py'), str(p / 'ann.json'),
                                        str(p / 'items.json'), 'http://127.0.0.1:9'], capture_output=True, text=True)
                    self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                    self.assertNotIn('Traceback', r.stderr)
                    self.assertEqual(r.stderr.strip(), f"{p / 'ann.json'}: {why}")
            (p / 'ann.json').write_text('{"items": []}')
            (p / 'items.json').write_text('{"items": []}')
            r = subprocess.run([sys.executable, '-I', '-B', str(Path(__file__).parent / 'to_wag.py'), str(p / 'ann.json'),
                                str(p / 'items.json'), 'http://127.0.0.1:9'], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertEqual(r.stderr.strip(), f"{p / 'items.json'}: its discussion names no thesis (thesis_claim_id)")

    def test_t27_the_cq_other_routes_premise_without_gos_whitespace(self):
        # Case T27 (W3 of the check of M): an answer coded Other is played through its question (route
        # cq-other); its premise is sent as T25's four other sites send theirs.
        premise = 'brings_about(tax_meat,starvation_from_reduced_meat_access)'
        for space in ('\t', '\u00a0', '\u3000'):
            with self.subTest(space=repr(space)):
                written = premise.replace(',', ',' + space, 1)
                result, actions = self.route(wid='other', role='cq_answer', cq='CQ:likelihood', target_formula=written)
                sent = [a for a in actions if a.get('answers_cq_id') == 'CQ:likelihood' and a.get('scheme_id') == 'AS:other']
                self.assertTrue(sent, actions)
                self.assertEqual(sent[0]['target_premise_id'], premise)
                self.assertFalse(any(space in json.dumps(a, ensure_ascii=False) for a in actions), actions)

    def test_an3_to_an5_the_files_read_as_go_reads_them(self):
        # Cases AN3-AN5 (the check of M): an annotation file's items with a number beyond float64's range,
        # a format Go refuses, a claim given twice; and items.json read by the shared reader.
        import subprocess
        run = lambda p: subprocess.run([sys.executable, '-I', '-B', str(Path(__file__).parent / 'to_wag.py'),
                                        str(p / 'ann.json'), str(p / 'items.json'), 'http://127.0.0.1:9'],
                                       capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / 'items.json').write_text(json.dumps({'discussion': {'thesis_claim_id': 'thesis'}, 'items': []}))
            for raw, why in ((b'{"items": [{"kialo_claim_id": "x", "n": [1e400]}]}', "item 1 holds a number beyond float64's range, which Go refuses there"),
                             (b'{"format": "", "items": []}', "its format '' is not wag-annotation/1 or wag-annotation/2"),
                             (b'{"format": 2, "items": []}', "its format 2 is not wag-annotation/1 or wag-annotation/2"),
                             (b'{"items": [{"kialo_claim_id": "x"}, {"kialo_claim_id": "x"}]}', 'two items are x')):
                with self.subTest(why=why):
                    (p / 'ann.json').write_bytes(raw)
                    r = run(p)
                    self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                    self.assertNotIn('Traceback', r.stderr)
                    self.assertEqual(r.stderr.strip(), f"{p / 'ann.json'}: {why}")
            (p / 'ann.json').write_text('{"items": []}')
            for raw, why in ((b'{"items": [], "items": []}', "gives the member 'items' twice in one object"),
                             (b'{"items": [], "x": NaN}', 'is not JSON (NaN is not a JSON value)')):
                with self.subTest(items_json=why):
                    (p / 'items.json').write_bytes(raw)
                    r = run(p)
                    self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                    self.assertNotIn('Traceback', r.stderr)
                    self.assertEqual(r.stderr.strip(), f"{p / 'items.json'}: {why}")

    def test_an3b_an5b_gj1b_formats_the_case_record_and_the_loader(self):
        # Cases AN3b, AN5b and GJ1b (the check of batch O): the format's near misses refused; the case
        # record read by the shared reader, before any call to the server (one line naming the file); and
        # the reader loaded by its path, with no bytecode written beside the script.
        import os, shutil, subprocess
        here = Path(__file__).parent
        run = lambda p, *extra: subprocess.run([sys.executable, '-I', '-B', str(here / 'to_wag.py'), str(p / 'ann.json'),
                                                str(p / 'items.json'), 'http://127.0.0.1:9', *extra],
                                               capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / 'items.json').write_text(json.dumps({'discussion': {'thesis_claim_id': 'thesis'}, 'items': []}))
            for fmt in (' wag-annotation/1', 'WAG-annotation/1', 'wag-annotation/2 '):
                with self.subTest(format=fmt):
                    (p / 'ann.json').write_text(json.dumps({'format': fmt, 'items': []}))
                    r = run(p)
                    self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                    self.assertEqual(r.stderr.strip(),
                                     f"{p / 'ann.json'}: its format {fmt!r} is not wag-annotation/1 or wag-annotation/2")
            (p / 'ann.json').write_text('{"items": []}')
            # No case.json beside items.json, and none given: one line, not a traceback.
            r = run(p)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertNotIn('Traceback', r.stderr)
            self.assertTrue(r.stderr.strip().startswith(f"{p / 'case.json'}: "), r.stderr)
            for raw, why in ((b'{"a": 1, "a": 2}', "gives the member 'a' twice in one object"),
                             (b'{"a": NaN}', 'is not JSON (NaN is not a JSON value)'),
                             (b'{"a": ' + b'[' * 10001 + b']' * 10001 + b'}', 'is nested deeper than Go reads, 10,000 levels'),
                             (b'{"a": ', None)):
                for given in (False, True):
                    with self.subTest(case=raw[:12], given=given):
                        path = p / ('given.json' if given else 'case.json')
                        path.write_bytes(raw)
                        r = run(p, '--case', str(path)) if given else run(p)
                        path.unlink()
                        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                        self.assertNotIn('Traceback', r.stderr)
                        if why is None:
                            self.assertTrue(r.stderr.strip().startswith(f"{path}: is not JSON"), r.stderr)
                        else:
                            self.assertEqual(r.stderr.strip(), f"{path}: {why}")
        # GJ1b: two copies of to_wag.py in one process, each with its own gojson.py; and run with -I (no -B).
        folders = []
        for k in range(2):
            f = tempfile.mkdtemp()
            self.addCleanup(shutil.rmtree, f, True)
            for name in ('to_wag.py', 'gojson.py'):
                shutil.copy(here / name, f)
            with open(os.path.join(f, 'gojson.py'), 'a', encoding='utf-8') as fh:
                fh.write(f"\nWHICH = {k}\n")
            folders.append(f)
        sentinel = type(sys)('gojson')
        sys.modules['gojson'] = sentinel
        path = list(sys.path)
        try:
            for k, f in enumerate(folders):
                spec = importlib.util.spec_from_file_location(f'to_wag_copy_{k}', os.path.join(f, 'to_wag.py'))
                m = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(m)
                self.assertEqual(m.go_load.__globals__['WHICH'], k)
                self.assertEqual(sys.path, path)
                self.assertIs(sys.modules['gojson'], sentinel)
        finally:
            sys.modules.pop('gojson', None)
        r = subprocess.run([sys.executable, '-I', os.path.join(folders[0], 'to_wag.py'), '--help'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(os.path.join(folders[0], '__pycache__')), os.listdir(folders[0]))

    def test_t28_as_intended_and_not_other_is_reported_beside_as_intended(self):
        # The review of revision 2 (C E10; D, on K33's bar): "as intended" counts a claim coded Other and played with
        # Other to its own conclusion, so on gold v1 27 moves of 49 are as intended where only 22 are as intended and
        # not Other. K43 reports both: the summary's as_intended_not_other leaves out every move played with Other.
        result, _ = self.route()
        self.assertEqual((result['played'], result['integration']), ('other', 'as_intended'))
        moves = self.report['moves']
        with_scheme = [m['claim'] for m in moves if m['integration'] == 'as_intended' and m['played'] in ('cq', 'statement', 'new', 'inference', 'challenge')]
        self.assertEqual(self.report['as_intended_not_other'], len(with_scheme))
        self.assertEqual(self.summary['as_intended'], self.report['as_intended_not_other'] + 1)

    def test_t1_explicit_other_premise_attack_is_intended(self):
        result, _ = self.route()
        self.assertEqual(result['played'], 'other')
        self.assertEqual(result['integration'], 'as_intended')
        self.assertEqual(result['executed']['conclusion'], result['intended']['conclusion'])

    def test_t2_explicit_other_premise_support_is_intended(self):
        result, _ = self.route(role='premise_backing', polarity='for')
        self.assertEqual(result['integration'], 'as_intended')

    def test_t3_unavailable_scheme_stays_coverage_gap(self):
        result, _ = self.route(wid='verbal_classification')
        self.assertEqual(result['integration'], 'coverage_gap')

    def test_t4_lost_named_cq_route_stays_failed(self):
        result, actions = self.route(role='cq_answer', cq='CQ:likelihood', refuse_cq=True)
        self.assertEqual(result['played'], 'other')
        self.assertEqual(result['integration'], 'failed')
        self.assertTrue(any((a.get('answers_cq_id') for a in actions)))

    def test_t5_free_new_statement_not_promoted_by_this_fix(self):
        result, _ = self.route(new_statement=True, role='independent_pro', polarity='for')
        self.assertEqual(result['played'], 'other-new')
        self.assertEqual(result['integration'], 'coverage_gap')
    def test_t6_different_own_conclusion_is_not_intended(self):
        # T6, corrected by F3: a changed conclusion has a label of its own, for Other as for a named
        # scheme (it was failed, which the README keeps for a move the game refused).
        result, _ = self.route(conclusion_kind="different")
        self.assertEqual(result["played"], "other")
        self.assertNotEqual(result["intended"]["conclusion"], result["executed"]["conclusion"])
        self.assertEqual(result["integration"], "conclusion_changed")
        self.assertEqual(result["conclusion_change"], {"annotated": "background_fact",
                                                       "executed": "¬brings_about(tax_meat,starvation_from_reduced_meat_access)"})
        self.assertIs(result["conclusion_preserved"], False)

    def test_t7_null_own_conclusion_is_not_intended(self):
        result, _ = self.route(conclusion_kind="null")
        self.assertEqual(result["played"], "other")
        self.assertIsNone(result["intended"]["conclusion"])
        self.assertEqual(result["integration"], "failed")

    def test_t8_two_missing_conclusions_are_not_the_same(self):
        result, _ = self.route(conclusion_kind="null", lose_reply=True)
        self.assertEqual(result["played"], "other")
        self.assertIsNone(result["intended"]["conclusion"])
        self.assertIsNone(result["executed"]["conclusion"])
        self.assertEqual(result["integration"], "failed")

    def test_t9_spelling_of_the_same_conclusion_is_intended(self):
        for kind in ("spaced", "not"):
            with self.subTest(kind=kind):
                result, _ = self.route(conclusion_kind=kind)
                self.assertEqual(result["played"], "other")
                self.assertNotEqual(result["intended"]["conclusion"], result["executed"]["conclusion"])
                self.assertEqual(result["executed"]["conclusion"], "¬brings_about(tax_meat,starvation_from_reduced_meat_access)")
                self.assertEqual(result["integration"], "as_intended")

    def test_t10_named_scheme_changed_conclusion(self):
        result, _ = self.route(wid='negative_consequences', conclusion_kind='different')
        self.assertEqual(result['played'], 'statement')
        self.assertEqual(result['integration'], 'conclusion_changed')
        self.assertEqual(result['conclusion_change']['annotated'], 'background_fact')
        self.assertEqual(result['conclusion_change']['executed'], '¬brings_about(tax_meat,starvation_from_reduced_meat_access)')
        self.assertIs(result['conclusion_preserved'], False)
        # The summary counts the label (one not among its keys would vanish from the counts).
        self.assertEqual(self.summary['conclusion_changed'], 1)
        self.assertEqual(self.summary['as_intended'], 1)  # the parent

    def test_t11_named_scheme_same_conclusion_stays_intended(self):
        result, _ = self.route(wid='negative_consequences')
        self.assertEqual(result['played'], 'statement')
        self.assertEqual(result['integration'], 'as_intended')
        self.assertIs(result['conclusion_preserved'], True)
        self.assertNotIn('conclusion_change', result)

    def test_t12_named_scheme_null_conclusion_is_failed(self):
        result, _ = self.route(wid='negative_consequences', conclusion_kind='null')
        self.assertEqual(result['played'], 'statement')
        self.assertEqual(result['integration'], 'failed')
        self.assertIsNone(result['conclusion_preserved'])

    def test_t13_answer_through_its_question_changed_conclusion(self):
        for wid in ('negative_consequences', 'other'):
            with self.subTest(wid=wid):
                result, _ = self.route(wid=wid, role='cq_answer', cq='CQ:likelihood', conclusion_kind='different')
                self.assertEqual(result['played'], 'cq-other' if wid == 'other' else 'cq')
                self.assertEqual(result['integration'], 'conclusion_changed')
                self.assertEqual(result['conclusion_change']['annotated'], 'background_fact')

    def test_t14_answer_through_its_question_same_conclusion(self):
        for wid in ('negative_consequences', 'other'):
            with self.subTest(wid=wid):
                result, _ = self.route(wid=wid, role='cq_answer', cq='CQ:likelihood')
                self.assertEqual(result['played'], 'cq-other' if wid == 'other' else 'cq')
                self.assertEqual(result['integration'], 'as_intended')
                self.assertIs(result['conclusion_preserved'], True)

    def test_t14b_an_answer_at_a_premise_names_that_premise_in_its_row(self):
        # The third party's review of the test design, F08: an answer to a critical question at a premise names the
        # premise in its move (target_premise_id), as the board has it, and its row named only the argument.
        for wid in ('negative_consequences', 'other'):
            with self.subTest(wid=wid):
                result, actions = self.route(wid=wid, role='cq_answer', cq='CQ:likelihood')
                sent = [x for x in actions if x.get('answers_cq_id')][-1]
                self.assertTrue(sent.get('target_premise_id'))
                self.assertEqual(result['executed']['premise'], sent['target_premise_id'])
        # An answer at an exception names no premise, and its row none.
        result, _ = self.route(wid='negative_consequences', role='cq_answer', cq='CQ:side_effect', part='exception')
        self.assertNotIn('premise', result['executed'])

    def test_t15_answer_at_an_exception_attack_and_defence(self):
        # R8: a claim at an exception concludes it against the argument, its negation for it; the engine
        # concludes the exception for an attack and its negation for a defence (answers.go).
        for polarity in ('against', 'for'):
            with self.subTest(polarity=polarity):
                result, actions = self.route(wid='negative_consequences', role='cq_answer', cq='CQ:side_effect',
                                             polarity=polarity, part='exception')
                self.assertEqual(result['played'], 'cq')
                self.assertEqual(actions[-1]['type'], 'attack' if polarity == 'against' else 'support')
                self.assertEqual(result['integration'], 'as_intended')
                self.assertIs(result['conclusion_preserved'], True)

    def test_t16_a_new_argument(self):
        premise = 'brings_about(tax_meat,starvation_from_reduced_meat_access)'
        for made, label in ((premise, 'as_intended'), ('another_formula', 'conclusion_changed')):
            with self.subTest(made=made):
                result, _ = self.route(wid='negative_consequences', new_statement=True, role='independent_pro',
                                       polarity='for', new_conclusion=made)
                self.assertEqual(result['played'], 'new')
                self.assertEqual(result['integration'], label)

    def test_t17_conclusion_preserved_on_rows_of_other_labels(self):
        # A coverage gap keeps its label, and says whether its argument concludes the claim's conclusion.
        result, _ = self.route(wid='verbal_classification', conclusion_kind='different')
        self.assertEqual(result['integration'], 'coverage_gap')
        self.assertIs(result['conclusion_preserved'], False)
        result, _ = self.route(wid='verbal_classification')
        self.assertIs(result['conclusion_preserved'], True)
        # A bare assertion is compared as the statement it asserts, its own (D147).
        result, _ = self.route(wid='none')
        self.assertEqual(result['played'], 'assert')
        self.assertIs(result['conclusion_preserved'], True)

    def test_t19_an_undercutter_of_an_inference_is_not_compared(self):
        result, actions = self.route(wid='negative_consequences', role='undercutter', part='inference')
        self.assertEqual(result['played'], 'inference')
        self.assertEqual(result['executed']['conclusion'], 'undercut(a1)')
        self.assertEqual(result['integration'], 'as_intended')
        self.assertNotIn('conclusion_preserved', result)


    def test_t20_a_new_other_argument_is_not_compared(self):
        # Cases T20-T24: the independent check of F3, F5 and F6 (d086-first-gold.md §6). A new Other
        # argument concludes the statement the game makes from the claim's English (its C): null, not
        # compared; its label as before (T5). In the batch, 13292.14, .46 and .61.
        for wid in ('other', 'verbal_classification'):
            with self.subTest(wid=wid):
                result, actions = self.route(wid=wid, new_statement=True, role='independent_pro', polarity='for',
                                             new_conclusion='A synthetic claim of its own.')
                self.assertEqual(result['played'], 'other-new')
                self.assertEqual(actions[-1]['variable_bindings']['C'], result['intended']['conclusion'])
                self.assertEqual(result['integration'], 'coverage_gap')
                self.assertIn('conclusion_preserved', result)
                self.assertIsNone(result['conclusion_preserved'])
                self.assertNotIn('conclusion_change', result)

    def test_t37_a_claim_whose_scheme_the_game_lacks_concludes_its_formula_on_the_board(self):
        # Case T37 (D109, as choice (C6) of proposal D019-D020-D024-D026 reads it; d086-first-gold.md §6): a claim coded
        # with a scheme the game lacks, played as a new Other argument, binds C to its instance's formula where that
        # formula is a statement on the board (here the thesis), which the game takes as that statement (free.go), and
        # its conclusion is compared: the same formula, so preserved, its label coverage_gap as before.
        claim = 'should_be_performed(tax_meat)'
        result, actions = self.route(wid='verbal_classification', new_statement=True, role='independent_pro',
                                     polarity='for', conclusion=claim, new_conclusion=claim)
        self.assertEqual(result['played'], 'other-new')
        self.assertEqual(actions[-1]['variable_bindings']['C'], claim)
        self.assertEqual((result['integration'], result['conclusion_preserved']), ('coverage_gap', True))
        self.assertNotIn('conclusion_change', result)

    def test_t38_a_coverage_gap_that_concludes_another_formula_names_both(self):
        # Case T38 (D109, choice (C6)): the same claim, the game's move concluding another statement: the row is no
        # success, and it names both formulas, as a conclusion_changed row does.
        claim = 'should_be_performed(tax_meat)'
        result, actions = self.route(wid='verbal_classification', new_statement=True, role='independent_pro',
                                     polarity='for', conclusion=claim, new_conclusion='another_statement')
        self.assertEqual(actions[-1]['variable_bindings']['C'], claim)
        self.assertEqual((result['integration'], result['conclusion_preserved']), ('coverage_gap', False))
        self.assertEqual(result['conclusion_change'], {'annotated': claim, 'executed': 'another_statement'})

    def test_t40_a_coverage_gap_finds_its_formula_under_the_boards_key(self):
        # Case T40 (D109 with B2, change 6 (b): one key for a proposition): the record writes a negation inside its
        # formula ¬, the board keys it not(...), as the engine writes it inside a term; the lookup reads the two alike
        # (norm), the move binds C to the board's key, which the game takes as that statement, and the conclusion is
        # compared, the same proposition, so preserved.
        written, keyed = 'implies(tax_meat,\u00acmeat_affordable)', 'implies(tax_meat,not(meat_affordable))'
        result, actions = self.route(wid='verbal_classification', new_statement=True, role='independent_pro',
                                     polarity='for', conclusion=written, new_conclusion=keyed, statements={keyed})
        self.assertEqual(result['played'], 'other-new')
        self.assertEqual(actions[-1]['variable_bindings']['C'], keyed)
        self.assertEqual((result['integration'], result['conclusion_preserved']), ('coverage_gap', True))
        self.assertNotIn('conclusion_change', result)

    def test_t39_not_on_the_board_or_coded_other_concludes_the_english(self):
        # Case T39 (D109 does not reach them; T20 as before): a claim whose formula is no statement on the board, and a
        # claim coded with Other whose formula is one, played as a new Other argument, conclude the claim's English
        # (its conclusion's en), uncompared. (A claim coded with a scheme the game has, as 13292.61 is, is first
        # played with that scheme, and reaches a new Other argument only if the game refuses it: D109 does not reach
        # it either, by the same test of the scheme.)
        claim = 'should_be_performed(tax_meat)'
        for wid, conclusion in (('verbal_classification', 'good(tax_meat)'), ('other', claim)):
            with self.subTest(wid=wid, conclusion=conclusion):
                result, actions = self.route(wid=wid, new_statement=True, role='independent_pro', polarity='for',
                                             conclusion=conclusion, new_conclusion='A synthetic claim of its own.')
                self.assertEqual(result['played'], 'other-new')
                # the fixture's English for the reply's conclusion (route's inst), not its formula
                self.assertEqual(actions[-1]['variable_bindings']['C'], 'brings_about(tax_meat,starvation_from_reduced_meat_access)')
                self.assertNotEqual(actions[-1]['variable_bindings']['C'], conclusion)
                self.assertIsNone(result['conclusion_preserved'])
                self.assertNotIn('conclusion_change', result)
                # uncompared, the row still names both (D109, choice (C6); the D047 review of change 6 (a), round 1,
                # RULES #6): the instance's formula, and the statement the move concluded, the one the game made of C
                self.assertEqual(result['intended']['conclusion'], conclusion)
                self.assertEqual(result['executed']['conclusion'], 'A synthetic claim of its own.')

    def test_t21_go_whitespace_in_a_conclusion_is_no_change(self):
        # As T9: the formulas are compared without Go's whitespace (a tab, U+00A0, U+3000), as
        # validate.py and agreement.py compare them.
        premise = 'brings_about(tax_meat,starvation_from_reduced_meat_access)'
        for space in ('\t', '\u00a0', '\u3000', ' \t\u3000'):
            for wid in ('other', 'negative_consequences'):
                with self.subTest(space=repr(space), wid=wid):
                    result, _ = self.route(wid=wid, conclusion='¬' + space + premise.replace(',', ',' + space))
                    self.assertEqual(result['executed']['conclusion'], '¬' + premise)
                    self.assertEqual(result['integration'], 'as_intended')
                    self.assertIs(result['conclusion_preserved'], True)

    def test_t22_a_claim_at_the_conclusion_of_a_changed_conclusion(self):
        # Its target's argument concludes another formula (conclusion_changed): the move is about the
        # target's annotated conclusion, which is not on the board: a cascade.
        claim = 'should_be_performed(tax_meat)'
        result, actions = self.route(wid='negative_consequences', role='independent_con', polarity='against',
                                     part='conclusion', conclusion=claim, parent_concludes='other_formula(tax_meat)',
                                     board=set())
        self.assertEqual(self.rows['parent']['integration'], 'conclusion_changed')
        self.assertTrue(result['played'].startswith('no: '), result['played'])
        self.assertIn('S7', result['played'])
        self.assertEqual({a.get('target_stmt_id') for a in actions[-2:]}, {'¬' + claim})
        self.assertEqual(result['integration'], 'cascade')
        # Where the annotated conclusion is on the board, the move is made about it, as intended.
        result, actions = self.route(wid='negative_consequences', role='independent_con', polarity='against',
                                     part='conclusion', conclusion=claim, parent_concludes='other_formula(tax_meat)',
                                     board={'¬' + claim})
        self.assertEqual(result['played'], 'statement')
        self.assertEqual(actions[-1]['target_stmt_id'], '¬' + claim)
        self.assertEqual(result['integration'], 'as_intended')
        self.assertIs(result['conclusion_preserved'], True)
        # A target whose conclusion is kept: the move is about its argument's conclusion, as before.
        result, actions = self.route(wid='negative_consequences', role='independent_con', polarity='against',
                                     part='conclusion', conclusion=claim, board=set())
        self.assertEqual(self.rows['parent']['integration'], 'as_intended')
        self.assertEqual(result['played'], 'statement')
        self.assertEqual(result['integration'], 'as_intended')

    def test_t23_an_annotated_conclusion_and_none_executed_is_failed(self):
        # T8 with an annotated conclusion: the executed argument shows none, so nothing is compared.
        for wid in ('other', 'negative_consequences'):
            with self.subTest(wid=wid):
                result, _ = self.route(wid=wid, lose_reply=True)
                self.assertIsNotNone(result['intended']['conclusion'])
                self.assertIsNone(result['executed']['conclusion'])
                self.assertEqual(result['integration'], 'failed')
                self.assertIsNone(result['conclusion_preserved'])
                self.assertNotIn('conclusion_change', result)

    def test_t24_a_later_route_after_a_refused_question(self):
        # Corrected on the tests' first run (d086-first-gold.md §6): a row labelled conclusion_changed
        # is always the first route's move, so no refusal precedes it and the cascade rule cannot reach
        # it. What can occur: the question route refused (S8, the target played with Other), the
        # statement route taken, concluding another formula: not as intended (T4), so a cascade.
        result, actions = self.route(wid='negative_consequences', role='cq_answer', cq='CQ:likelihood',
                                     refuse_cq=True, conclusion_kind='different', parent_wid='verbal_classification',
                                     cq_error='S8: premise "brings_about(tax_meat,starvation_from_reduced_meat_access)" not found in argument "a1"')
        self.assertEqual(self.rows['parent']['integration'], 'coverage_gap')
        self.assertEqual(result['played'], 'statement')
        self.assertTrue(any('S8' in e for e in result['fallback_after']))
        self.assertIs(result['conclusion_preserved'], False)
        self.assertEqual(result['integration'], 'cascade')
        # The same without the refusal: the question route is the first, its move as intended in role,
        # its argument concluding another formula: conclusion_changed, and never a cascade.
        result, _ = self.route(wid='negative_consequences', role='cq_answer', cq='CQ:likelihood',
                               conclusion_kind='different', parent_wid='verbal_classification')
        self.assertEqual(result['played'], 'cq')
        self.assertNotIn('fallback_after', result)
        self.assertEqual(result['integration'], 'conclusion_changed')

    # The questions the game asks alone at the reply's target premise, in the order it lists them, and one it
    # takes only as an answer there (T29-T31).
    PREMISE = 'brings_about(tax_meat,starvation_from_reduced_meat_access)'

    def options(self, *cqs, answer_only=()):
        return ([{'cq': c, 'locus': 'premise', 'stmt': self.PREMISE, 'question': True} for c in cqs] +
                [{'cq': c, 'locus': 'premise', 'stmt': self.PREMISE, 'question': False} for c in answer_only])

    def asserted(self, actions, asked=()):
        """The reply's one assertion, after the questions asked (none, or the challenge tried first)."""
        self.assertEqual([a['answers_cq_id'] for a in actions if a.get('type') == 'question'], list(asked), actions)
        made = [a for a in actions if a.get('type') == 'assert']
        self.assertEqual(len(made), 1, actions)
        return made[0]

    def challenge(self, actions):
        asked = [a for a in actions if a.get('type') == 'question']
        self.assertEqual(len(asked), 1, actions)
        self.assertEqual(asked[0]['target_premise_id'], self.PREMISE)
        self.assertFalse([a for a in actions if a.get('type') == 'assert'], actions)
        return asked[0]['answers_cq_id']

    def test_t29_a_bare_denial_coded_as_an_answer_is_the_challenge_the_game_asks(self):
        # Case T29 (31115.345; D147; the review of game-moves, b6da10c, finding 3b): a bare denial coded as the answer
        # to CQ:evidence, at a premise where the game asks CQ:likelihood and CQ:evidence alone. It is that challenge,
        # as intended, as before the assert move (in game-moves' first version it was the assertion of its own
        # statement, question_changed).
        result, actions = self.route(wid='none', role='cq_answer', cq='CQ:evidence',
                                     moves=self.options('CQ:likelihood', 'CQ:evidence'))
        self.assertEqual(self.challenge(actions), 'CQ:evidence')
        self.assertEqual((result['played'], result['executed']['cq'], result['integration']),
                         ('challenge', 'CQ:evidence', 'as_intended'))
        self.assertNotIn('question_change', result)
        self.assertNotIn('conclusion_preserved', result)  # a challenge makes no argument (T17)
        self.assertEqual((self.summary['as_intended'], self.report['as_challenges'], self.report['as_assertions']), (2, 1, 0))
        # A bare denial that names no question (a premise attack): the assertion of its own statement, as intended.
        result, actions = self.route(wid='none', moves=self.options('CQ:likelihood', 'CQ:evidence'))
        self.assertIsNone(result['intended']['cq'])
        a = self.asserted(actions)
        self.assertEqual((a['statement'], a['target_stmt_id'], a['polarity']), ('¬' + self.PREMISE, self.PREMISE, 'against'))
        self.assertEqual((result['played'], result['integration'], result['executed']['statement']),
                         ('assert', 'as_intended', '¬' + self.PREMISE))
        self.assertNotIn('question_change', result)
        # A positive answer coded none (for the premise): no challenge, the assertion, question_changed.
        result, actions = self.route(wid='none', role='cq_answer', cq='CQ:evidence', polarity='for',
                                     moves=self.options('CQ:likelihood', 'CQ:evidence'))
        self.asserted(actions)
        self.assertEqual((result['integration'], result['question_change']),
                         ('question_changed', {'annotated': 'CQ:evidence', 'executed': None}))

    def test_t30_a_bare_assertion_at_each_part_of_its_target(self):
        # Case T30: at a premise, for or against it; at an exception, for it when against the argument (the
        # polarity is the stance on the argument, R8); at the target's conclusion; at its inference, against the
        # argument, which the assertion's argument undercuts; its own statement each time.
        for part, role, polarity, target, asserted_polarity in (
                ('premise', 'premise_backing', 'for', self.PREMISE, 'for'),
                ('exception', 'cq_answer', 'against', self.PREMISE, 'for'),
                ('conclusion', 'rebuttal', 'against', '¬should_be_performed(tax_meat)', 'against'),
                ('inference', 'undercutter', 'against', None, 'against')):
            with self.subTest(part=part):
                result, actions = self.route(wid='none', role=role, polarity=polarity, part=part,
                                             conclusion='reply_states_this')
                a = self.asserted(actions)
                self.assertEqual((a['statement'], a.get('target_stmt_id'), a['polarity']),
                                 ('reply_states_this', target, asserted_polarity))
                if part == 'inference':
                    self.assertEqual(a['target_arg_id'], 'a1')  # the parent's argument
                self.assertEqual((result['played'], result['executed']['statement']), ('assert', 'reply_states_this'))
                self.assertIs(result['conclusion_preserved'], True)

    def test_t31_a_refused_assertion_is_labelled_by_its_refusal(self):
        # Case T31: an assertion the game refuses is failed, or a duplicate where it was made already (A3: the same
        # side, statement, target and polarity).
        for error, label in (('A3: Con asserted ¬p so already (move 2)', 'duplicate'), ('A2: scripted refusal', 'failed')):
            with self.subTest(error=error):
                result, actions = self.route(wid='none', refuse_assert=error)
                self.assertTrue(result['played'].startswith('no: assert: '), result['played'])
                self.assertEqual((result['integration'], result['executed']), (label, None))
                self.assertEqual(self.report['as_assertions'], 0)

    def test_t31b_a_challenge_refused_or_not_asked_alone_falls_back_to_the_assertion(self):
        # The review of game-moves (b6da10c), finding 3b: its question not asked alone at that premise (listed only as
        # an answer, not listed, or a book's question), the claim is the assertion of its own statement,
        # question_changed, the challenge's refusal kept. Refused as a repeated challenge (Q2, asked there already), it
        # gives a reason, its own statement, and is an argument against the premise it doubts (the playability report,
        # section 3.8; test_to_wag_routes.py, RT6): question_changed too, its move an Other attack, not an assertion.
        q2 = 'Q2: CQ:likelihood has already been raised about a1'
        for named, listed, tried in (
                ('CQ:evidence', self.options('CQ:likelihood', answer_only=('CQ:evidence',)),
                 'challenge: the game does not ask CQ:evidence alone at ' + self.PREMISE),
                ('CQ:evidence', [], 'challenge: the game does not ask CQ:evidence alone at ' + self.PREMISE),
                ('28 CQ1', self.options('CQ:likelihood'), 'challenge: the game does not ask 28 CQ1 alone at ' + self.PREMISE)):
            with self.subTest(named=named, listed=[(o['cq'], o['question']) for o in listed]):
                result, actions = self.route(wid='none', role='cq_answer', cq=named, moves=listed)
                self.asserted(actions)
                self.assertEqual((result['played'], result['integration'], result['question_change'], result['fallback_after']),
                                 ('assert', 'question_changed', {'annotated': named, 'executed': None}, [tried]))
        result, actions = self.route(wid='none', role='cq_answer', cq='CQ:likelihood', moves=self.options('CQ:likelihood'),
                                     refuse_cq=True, cq_error=q2)
        self.assertFalse([a for a in actions if a.get('type') == 'assert'], actions)
        self.assertEqual((result['played'], result['integration'], result['question_change'], result['fallback_after']),
                         ('other', 'question_changed', {'annotated': 'CQ:likelihood', 'executed': None}, ['challenge: ' + q2]))
        self.assertEqual((result['executed']['type'], result['executed']['target_stmt'], result['repeated_challenge']['refused']),
                         ('attack', self.PREMISE, q2))

def free_key(text):
    """The id the game gives free text that is no statement of the board (FreeStatementID, carneades/free.go): text_ and
    the first 16 hex digits of the sha1 of its words, lowercased, spaces collapsed, a final period dropped."""
    words = ' '.join(text.split()).lower()
    return 'text_' + hashlib.sha1((words[:-1] if words.endswith('.') else words).encode()).hexdigest()[:16]


class Engine:
    """A stand-in for the server that keys statements as the game does: an argument made with Other has free-text
    premises, each the statement whose id is its text if the board has one, else free_key(text) (addFreeArgument); a
    move about a statement names one on the board (else S7), and a question or an answer at a premise names a premise
    of its argument (else S8). An answer at an exception concludes the exception the question is about (exceptions:
    question -> formula) for an attack, its negation for a defence; an argument of a scheme of the game has the
    premises official gives that scheme."""
    SCHEMES = {'schemes': [{'id': 'AS:negative_consequences', 'carneades_id': 'negative_consequences'},
                           {'id': 'AS:other', 'carneades_id': 'other', 'optional': True}]}

    def __init__(self, claim, exceptions=None, official=None):
        self.claim, self.exceptions, self.official = claim, exceptions or {}, official or {}
        self.statements, self.arguments, self.history, self.moves, self.active = {claim}, {}, [], [], 'Pro'

    def free(self, text):
        t = text.strip()
        return t if t in self.statements else free_key(t)

    @staticmethod
    def opposite(x):
        return x[1:] if x.startswith('¬') else '¬' + x

    def refusal(self, act):
        """Why the game refuses the move, or None."""
        if act.get('target_stmt_id') and act['target_stmt_id'] not in self.statements:
            return 'S7: statement "%s" is not on the board' % act['target_stmt_id']
        if act.get('target_arg_id'):
            arg = self.arguments.get(act['target_arg_id'])
            if arg is None:
                return 'S7: target argument "%s" not found in graph' % act['target_arg_id']
            if act.get('target_premise_id') and act['target_premise_id'] not in arg['premises']:
                return 'S8: premise "%s" not found in argument "%s"' % (act['target_premise_id'], act['target_arg_id'])
        return None

    def conclusion(self, act):
        if act.get('target_stmt_id') or act.get('target_premise_id'):
            x = act.get('target_stmt_id') or act['target_premise_id']
            return x if act['type'] == 'support' else self.opposite(x)
        if act.get('attack_type') == 'undercutter':
            return 'undercut(%s)' % act['target_arg_id']
        if act.get('answers_cq_id'):
            e = self.exceptions[act['answers_cq_id']]
            return e if act['type'] == 'attack' else self.opposite(e)
        return self.free(act['variable_bindings']['C']) if act['scheme_id'] == 'AS:other' else 'new_statement'

    def __call__(self, base, path, body=None):
        if path == '/api/meta':
            return self.SCHEMES
        if path.endswith('/export'):
            return {'data_sha256': 'engine-stand-in', 'history': self.history}
        if '/moves?' in path:
            return []
        if not path.endswith('/move'):
            return {'id': 'test', 'active': self.active, 'arguments': self.arguments,
                    'statements': {s: {'label': 'out'} for s in self.statements}}
        act = copy.deepcopy(body['action'])
        self.moves.append(act)
        if act['type'] != 'abstain':
            why = self.refusal(act)
            if why:
                return {'result': {'accepted': False, 'error': why}}
        self.active = 'Con' if self.active == 'Pro' else 'Pro'
        if act['type'] in ('abstain', 'question'):
            return {'result': {'accepted': True}}
        if act['type'] == 'assert':
            # The assertion of a formula (docs/game-rules.md §10): for or against its target, by an assertion's
            # argument from the statement; none for the target itself or its opposite.
            stmt, target = act['statement'], act.get('target_stmt_id')
            self.statements.add(stmt)
            if not target or stmt in (target, self.opposite(target)):
                self.history.append({'Action': act, 'ArgIDs': []})
                return {'result': {'accepted': True, 'arg_ids': []}}
            aid = 'a%d' % (len(self.arguments) + 1)
            concl = target if act['polarity'] == 'for' else self.opposite(target)
            self.arguments[aid] = {'id': aid, 'scheme': 'wag_assertion', 'conclusion': concl, 'premises': [stmt]}
            self.statements.add(concl)
            self.history.append({'Action': act, 'ArgIDs': [aid]})
            return {'result': {'accepted': True, 'arg_ids': [aid]}}
        concl = self.conclusion(act)
        if act['scheme_id'] == 'AS:other':
            texts = [act['variable_bindings'].get('P%d' % i, '') for i in range(1, 7)]
            premises = [self.free(t) for t in texts if t.strip()]
            if concl in premises:
                return {'result': {'accepted': False, 'error': 'the premise %r is the conclusion itself' % concl}}
        else:
            premises = list(self.official.get(act['scheme_id'], []))
        aid = 'a%d' % (len(self.arguments) + 1)
        self.arguments[aid] = {'id': aid, 'scheme': act['scheme_id'], 'conclusion': concl, 'premises': premises}
        self.statements.update([concl] + premises)
        self.history.append({'Action': act, 'ArgIDs': [aid]})
        return {'result': {'accepted': True, 'arg_ids': [aid]}}


class OtherPremisesOnTheBoard(unittest.TestCase):
    """S7 (14258's replay, 9 December): a move at a premise of a claim played with Other named the premise's formula,
    but the game keys Other's free-text premises by a hash of their words, and refused it: "S7: statement ... is not
    on the board". Cases T32-T36: the move names the id the game gave the premise, read from the argument the claim's
    move made."""
    CLAIM = 'should_be_performed(ban_animal_testing)'
    CONSEQUENCE = 'brings_about(ban_animal_testing,hindered_medical_development)'
    EXCEPTION = 'good_outweighs(ban_animal_testing,hindered_medical_development)'
    BENEFIT = 'human_benefit_outweighs_harm_to_animals'
    APPLIES = 'past_balance_applies_to_proposed_ban'

    @staticmethod
    def record(cid, wid, conclusion, premises=(), role=None, target=None, fit='reconstructed'):
        rec = {'kialo_claim_id': cid, 'literal': ['The words of %s.' % cid],
               'instances': [{'id': cid + '#1', 'primary': True, 'scheme': {'walton_id': wid, 'fit': fit},
                              'bindings': {}, 'conclusion': {'formula': conclusion, 'en': 'The conclusion of %s.' % cid},
                              'premises': [{'role': 'premise', 'formula': f, 'status': 'supplied'} for f in premises]}]}
        if role:
            kind, polarity, cq = role
            rec['role'] = {'kind': kind, 'polarity': polarity, 'cq': cq}
        if target:
            claim, part, formula = target
            rec['target'] = {'actual': {'claim': claim, 'instance': claim + '#1', 'part': part, 'formula': formula}}
        return rec

    def discussion(self, *claims):
        """The thesis; 4, a consequence argument against it; 12, coded Other, answering CQ:good_outweighs at its
        exception from two premises (as 14258.4 and 14258.12); and the claims given."""
        return [self.record('thesis', 'none', self.CLAIM),
                self.record('4', 'negative_consequences', '¬' + self.CLAIM, [self.CONSEQUENCE],
                            ('independent_con', 'against', None), ('thesis', 'conclusion', self.CLAIM)),
                self.record('12', 'other', '¬' + self.EXCEPTION, [self.BENEFIT, self.APPLIES],
                            ('cq_answer', 'for', 'CQ:good_outweighs'), ('4', 'exception', self.EXCEPTION))] + list(claims)

    def replay(self, records):
        self.engine = Engine(self.CLAIM, exceptions={'CQ:good_outweighs': self.EXCEPTION},
                             official={'AS:negative_consequences': [self.CONSEQUENCE]})
        items = {'discussion': {'thesis_claim_id': 'thesis'},
                 'items': [{'kialo_claim_id': r['kialo_claim_id'], 'text': 'Synthetic routing fixture', 'kialo_parents': []}
                           for r in records]}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            for n, v in [('annotations.json', {'items': records}), ('items.json', items), ('case.json', {})]:
                (p / n).write_text(json.dumps(v))
            argv = ['to_wag.py', str(p / 'annotations.json'), str(p / 'items.json'), 'http://capture',
                    '--report', str(p / 'report.json')]
            replay.WALTON_TO_WAG.clear()
            with mock.patch.object(replay, 'call', self.engine), mock.patch.object(sys, 'argv', argv), \
                    contextlib.redirect_stdout(io.StringIO()):
                replay.main()
            report = json.loads((p / 'report.json').read_text())
        return report, {r['claim']: r for r in report['moves']}

    def moves_of(self, cid):
        return [m for m in self.engine.moves if m.get('text') == 'The words of %s.' % cid or
                m.get('type') == 'question' and cid == 'deny']

    def test_t32_a_move_at_a_premise_of_a_claim_played_with_other(self):
        # Case T32 (14258.1453 and .11 at 14258.12's premise): 12's move with Other binds its record's premises, which
        # the game keys by their words; a premise attack and a premise backing, coded Other, are made about the
        # premise as the game keyed it, and are as intended: each concludes the premise, or its negation, compared as
        # the formula it stands for. The game refuses the premise's formula itself (S7), as it did before.
        attack = self.record('1453', 'other', '¬' + self.BENEFIT, ['number_animals_harmed_exceeds_humans_helped'],
                             ('premise_attack', 'against', None), ('12', 'premise', self.BENEFIT))
        backing = self.record('11', 'other', self.BENEFIT, ['lifesaving_drugs_from_animal_tests'],
                              ('premise_backing', 'for', None), ('12', 'premise', self.BENEFIT))
        report, rows = self.replay(self.discussion(attack, backing))
        key = free_key(self.BENEFIT)
        self.assertIn('S7', self.engine.refusal({'type': 'attack', 'target_stmt_id': self.BENEFIT}))
        for cid, kind, concluded in (('1453', 'attack', '¬' + key), ('11', 'support', key)):
            with self.subTest(claim=cid):
                row = rows[cid]
                self.assertEqual([(m['type'], m['target_stmt_id']) for m in self.moves_of(cid)], [(kind, key)],
                                 row['played'])
                self.assertEqual((row['played'], row['integration'], row['conclusion_preserved']),
                                 ('other', 'as_intended', True))
                self.assertEqual((row['executed']['target_stmt'], row['executed']['conclusion']), (key, concluded))
                self.assertEqual(row['executed']['formula_of'][key], self.BENEFIT)
        self.assertEqual(report['integration']['as_intended'], 4)  # 4, 12, 1453 and 11
        parent = self.moves_of('12')[-1]
        self.assertEqual(parent['variable_bindings'], {'P1': self.BENEFIT, 'P2': self.APPLIES})
        self.assertEqual((rows['12']['played'], rows['12']['integration']), ('cq-other', 'as_intended'))
        self.assertEqual(self.engine.arguments[rows['12']['arg']]['premises'], [key, free_key(self.APPLIES)])
        self.assertEqual(rows['12']['executed']['formula_of'], {key: self.BENEFIT, free_key(self.APPLIES): self.APPLIES})

    def test_t33_a_bare_denial_of_such_a_premise_is_asserted_against_it(self):
        # Case T33: a bare denial of 12's premise asserts its own statement against the premise as 12's argument has
        # it (until the assert move, it asked its question about that premise).
        deny = self.record('deny', 'none', 'past_balance_does_not_apply', (), ('premise_attack', 'against', None),
                           ('12', 'premise', self.APPLIES))
        deny['instances'][0]['scheme']['fit'] = 'none'
        report, rows = self.replay(self.discussion(deny))
        asserted = [m for m in self.engine.moves if m['type'] == 'assert']
        self.assertEqual([(m['statement'], m['target_stmt_id'], m['polarity']) for m in asserted],
                         [('past_balance_does_not_apply', free_key(self.APPLIES), 'against')])
        row = rows['deny']
        self.assertEqual((row['played'], row['integration'], row['executed']['statement']),
                         ('assert', 'as_intended', 'past_balance_does_not_apply'))
        self.assertEqual(row['executed']['formula_of'], {free_key(self.APPLIES): self.APPLIES})

    def test_t34_another_premise_of_a_fragment(self):
        # Case T34 (13292.192 at 13292.6's premise; RC15 in the game): a fragment backs 4's premise with Other, its
        # other premise its own; the backed premise is not among its premises (it is the move's conclusion), and a
        # move at its other premise is made at the fragment's own argument, about that premise as the game keyed it.
        slowed = 'would_be_realized(deforestation_slowed,reduced_meat_consumption)'
        frag = self.record('frag', 'negative_consequences', None, [self.CONSEQUENCE, slowed],
                           ('premise_backing', 'for', None), ('4', 'premise', self.CONSEQUENCE), fit='fragment')
        attack = self.record('192', 'other', '¬' + slowed, ['cropland_clearing_offsets_spared_pasture'],
                             ('premise_attack', 'against', None), ('frag', 'premise', slowed))
        report, rows = self.replay(self.discussion(frag, attack))
        self.assertEqual(self.moves_of('frag')[-1]['variable_bindings'], {'P1': slowed})
        self.assertEqual((rows['frag']['played'], rows['frag']['integration'], rows['frag']['fragment']), ('other', 'as_intended', True))
        self.assertEqual(self.moves_of('192')[-1]['target_stmt_id'], free_key(slowed))
        self.assertEqual(free_key(slowed), self.engine.arguments[rows['frag']['arg']]['premises'][0])
        self.assertEqual((rows['192']['played'], rows['192']['integration']), ('other', 'as_intended'))

    def test_t35_a_claim_at_its_conclusion_and_a_premise_already_on_the_board(self):
        # Case T35: a claim at the conclusion of 11, which was played about 12's premise, is a move about that
        # statement, as the game keyed it: compared as its formula, it concludes what the claim's record concludes,
        # so it is not taken for an argument of its own (a new one). And a premise the board already has as its
        # formula (12's record naming 4's consequence) is that statement: the game keeps its id, and a move at it
        # names the formula.
        backing = self.record('11', 'other', self.BENEFIT, ['lifesaving_drugs_from_animal_tests'],
                              ('premise_backing', 'for', None), ('12', 'premise', self.BENEFIT))
        pro = self.record('pro', 'other', self.BENEFIT, ['the_benefit_is_measured'],
                          ('independent_pro', 'for', None), ('11', 'conclusion', self.BENEFIT))
        records = self.discussion(backing, pro)
        records[2]['instances'][0]['premises'].append({'role': 'premise', 'formula': self.CONSEQUENCE, 'status': 'supplied'})
        attack = self.record('denies', 'other', '¬' + self.CONSEQUENCE, ['research_moves_to_alternatives'],
                             ('premise_attack', 'against', None), ('12', 'premise', self.CONSEQUENCE))
        report, rows = self.replay(records + [attack])
        key = free_key(self.BENEFIT)
        self.assertEqual((rows['11']['played'], (rows['11']['executed'] or {}).get('conclusion')), ('other', key))
        self.assertEqual(self.moves_of('pro')[-1].get('target_stmt_id'), key, rows['pro']['played'])
        self.assertEqual((rows['pro']['played'], rows['pro']['integration'], rows['pro']['executed']['conclusion']),
                         ('other', 'as_intended', key))
        self.assertEqual(self.engine.arguments[rows['12']['arg']]['premises'], [key, free_key(self.APPLIES), self.CONSEQUENCE])
        self.assertNotIn(self.CONSEQUENCE, rows['12']['executed']['formula_of'].values())
        self.assertEqual(self.moves_of('denies')[-1]['target_stmt_id'], self.CONSEQUENCE)
        self.assertEqual((rows['denies']['played'], rows['denies']['integration']), ('other', 'as_intended'))

    def test_t36_the_premises_and_their_ids(self):
        # Case T36: an Other move binds the record's premises and assumptions, at most six, each once, without the
        # move's target or conclusion or their negations, else the claim's words; and the ids the game gave them are
        # read from its argument, position by position, for the formulas only.
        inst = {'premises': [{'role': 'premise', 'formula': 'p'}, {'role': 'assumption', 'formula': 'q( a , b )'},
                             {'role': 'exception', 'formula': 'e'}, {'role': 'premise', 'formula': 'not(t)'},
                             {'role': 'premise', 'formula': '¬t'}, {'role': 'premise', 'formula': 'p'}]}
        self.assertEqual(replay.other_premises(inst, 'Words.', ('t',)), {'P1': 'p', 'P2': 'q(a,b)'})
        self.assertEqual(replay.other_premises(inst, 'Words.', ('¬t', None)), {'P1': 'p', 'P2': 'q(a,b)'})
        self.assertEqual(replay.other_premises(inst, 'Words.', ()), {'P1': 'p', 'P2': 'q(a,b)', 'P3': 'not(t)'})
        self.assertEqual(replay.other_premises({'premises': []}, 'Words.', ()), {'P1': 'Words.'})
        many = {'premises': [{'role': 'premise', 'formula': 'p%d' % i} for i in range(8)]}
        self.assertEqual(len(replay.other_premises(many, 'Words.', ())), 6)
        act = {'scheme_id': 'AS:other', 'variable_bindings': {'P1': 'p', 'P2': 'not(t)'}}
        self.assertEqual(replay.free_keys(inst, act, {'premises': ['text_1', 'text_2']}), {'p': 'text_1', '¬t': 'text_2'})
        self.assertEqual(replay.free_keys(inst, act, {'premises': ['text_1']}), {})  # not the move's premises
        self.assertEqual(replay.free_keys(inst, dict(act, scheme_id='AS:negative_consequences'),
                                          {'premises': ['p', 'not(t)']}), {})
        words = {'scheme_id': 'AS:other', 'variable_bindings': {'P1': 'Words.', 'C': 'A conclusion.'}}
        self.assertEqual(replay.free_keys(inst, words, {'premises': ['text_3']}), {})


if __name__ == '__main__':
    unittest.main(verbosity=2)
