"""Tests of flags.py, the report of an annotator's own flagged doubts (D122; R6 of the pilot's phase 1).

Run: python3 -I docs/kialo-batch2/test_flags.py
"""
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True  # no __pycache__ beside flags.py: the tree stays clean
HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("flags", os.path.join(HERE, "flags.py"))
fl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fl)

PAD = 'x ' * 200  # more than a passage's context, so that two phrases this far apart make two passages


def call(role, name, item, thinking=None, error=None):
    resp = None if thinking is None else {'text': '{}', 'thinking': thinking}
    return json.dumps({'role': role, 'name': name, 'item': item, 'call': {'response': resp, 'error': error}})


class Run:
    """A run's folder, as WAG's annotation run writes it (docs/llm.md, "Annotation")."""

    def __init__(self, annotators, calls, extra=None):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        os.mkdir(os.path.join(self.dir, 'annotations'))
        for name, items in annotators.items():
            with open(os.path.join(self.dir, 'annotations', name + '.json'), 'w', encoding='utf-8') as fh:
                json.dump({'format': 2, 'items': items}, fh)
        if calls is not None:
            with open(os.path.join(self.dir, 'calls.jsonl'), 'w', encoding='utf-8') as fh:
                fh.write('\n'.join(calls) + '\n')
        for path, text in (extra or {}).items():
            with open(os.path.join(self.dir, path), 'w', encoding='utf-8') as fh:
                fh.write(text)

    def close(self):
        self.tmp.cleanup()


def item(cid, notes):
    return {'kialo_claim_id': cid, 'notes': notes}


class Flags(unittest.TestCase):
    def setUp(self):
        self.run = Run(
            {'a': [item('13292.10', {'text': 'Clear enough. It could also be read as a premise attack.'}),
                   item('13292.2', 'Format 1 notes: the compendium number is uncertain.'),
                   item('13292.3', None),
                   item('13292.4', {'text': 'Nothing to say.'}),
                   item('13292.5', {'text': 'A strict reading of §4 would leave it null; ' + PAD + 'with strain.'})],
             'b': [item('13292.2', {'text': 'Plain.'})]},
            [call('annotator', 'a', '13292.4', thinking='I am weighing either reading and the tension between them.'),
             call('annotator', 'a', '13292.3', thinking='Unclear at first.'),
             call('annotator', 'a', '13292.3', thinking='Still ambiguous on the second ask.'),
             call('annotator', 'a', '13292.6', error='the provider failed'),
             '{"role": "annotator", "name": "a", "item": "13292.9", "call"',  # half a line, left by a crash
             call('reviewer', 'r', '13292.2', thinking='The annotators contradict each other.'),
             call('reviewer', 'b', '13292.2', thinking='A reviewer named as an annotator: uncertain, and not read.'),
             call('annotator', 'b', '13292.2', thinking='Nothing flagged here.'),
             call('annotator', 'c', '13292.2', thinking='No annotator file: uncertain, and not read.')])

    def tearDown(self):
        self.run.close()

    def report(self, name):
        return {r['annotator']: r for r in fl.flags(self.run.dir)['annotators']}[name]

    def test_claims_in_numeric_order_with_their_counts(self):
        a = self.report('a')
        self.assertEqual(a['claims'], ['13292.2', '13292.3', '13292.4', '13292.5', '13292.10'])
        # 13292.2 uncertain; .3 unclear, ambiguous; .4 either reading, tension; .5 strict reading, with strain; .10 could also be read
        self.assertEqual(a['matches'], 8)
        self.assertEqual(fl.flags(self.run.dir)['unreadable_call_lines'], 1)  # the run's, not an annotator's

    def test_both_note_formats_and_reasoning_are_read(self):
        got = {(p['claim'], p['source']) for p in self.report('a')['passages']}
        self.assertIn(('13292.2', 'notes'), got)  # format 1's string
        self.assertIn(('13292.10', 'notes'), got)  # format 2's {"text": ...}
        self.assertIn(('13292.4', 'reasoning'), got)

    def test_overlapping_matches_are_one_passage(self):
        p = [p for p in self.report('a')['passages'] if p['claim'] == '13292.4']
        self.assertEqual(len(p), 1)
        self.assertEqual(p[0]['phrases'], ['either reading', 'tension'])

    def test_distant_matches_are_two_passages(self):
        p = [p for p in self.report('a')['passages'] if p['claim'] == '13292.5']
        self.assertEqual([x['phrases'] for x in p], [['strict reading'], ['with strain']])

    def test_each_call_of_a_claim_is_named(self):
        p = [x['source'] for x in self.report('a')['passages'] if x['claim'] == '13292.3']
        self.assertEqual(p, ['reasoning, call 1 of 2', 'reasoning, call 2 of 2'])

    def test_only_the_annotators_own_calls(self):
        # The reviewer's reasoning and an annotator with no file are not read; b flagged nothing.
        b = self.report('b')
        self.assertEqual((b['claims'], b['matches'], b['passages']), ([], 0, []))
        self.assertNotIn('c', {r['annotator'] for r in fl.flags(self.run.dir)['annotators']})

    def test_passage_keeps_its_context(self):
        p = [x for x in self.report('a')['passages'] if x['claim'] == '13292.10'][0]
        self.assertEqual(p['passage'], 'Clear enough. It could also be read as a premise attack.')

    def test_command_line_text_and_json(self):
        with tempfile.TemporaryDirectory() as out:
            path = os.path.join(out, 'flags.json')
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                status = fl.main([self.run.dir, '--json', path])
            self.assertEqual(status, 0)
            text = buf.getvalue()
            self.assertIn(self.run.dir + ' (1 line of calls.jsonl could not be read)\n', text)
            self.assertIn('-- annotator a: 8 matches in 5 claims: 13292.2, 13292.3, 13292.4, 13292.5, 13292.10\n', text)
            self.assertIn('-- annotator b: 0 matches in 0 claims: none\n', text)
            self.assertIn('[13292.4, reasoning: either reading; tension]', text)
            with open(path, encoding='utf-8') as fh:
                doc = json.load(fh)
            self.assertEqual(doc['format'], 'wag-annotator-flags/1')
            self.assertEqual(doc['pattern'], fl.PATTERN.pattern)
            self.assertEqual([r['run'] for r in doc['runs']], [self.run.dir])
            self.assertEqual([a['annotator'] for a in doc['runs'][0]['annotators']], ['a', 'b'])
            self.assertEqual(doc['runs'][0]['unreadable_call_lines'], 1)


class Unreadable(unittest.TestCase):
    def status(self, *runs):
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            return fl.main(list(runs)), err.getvalue()

    def test_a_folder_that_is_not_a_run(self):
        with tempfile.TemporaryDirectory() as d:
            status, err = self.status(d)
        self.assertEqual(status, 2)
        self.assertIn('no annotations/ folder', err)

    def test_a_run_with_no_annotator(self):
        run = Run({}, None)
        try:
            status, err = self.status(run.dir)
        finally:
            run.close()
        self.assertEqual(status, 2)
        self.assertIn('no annotator file', err)

    def test_a_malformed_annotator_file(self):
        run = Run({}, None, extra={'annotations/a.json': '{"items": '})
        try:
            status, err = self.status(run.dir)
        finally:
            run.close()
        self.assertEqual(status, 2)
        self.assertIn('a.json', err)

    def test_one_bad_folder_does_not_hide_a_good_one(self):
        good = Run({'a': [item('c.1', 'uncertain')]}, None)
        try:
            with tempfile.TemporaryDirectory() as bad:
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    status = fl.main([bad, good.dir])
        finally:
            good.close()
        self.assertEqual(status, 2)
        self.assertIn('-- annotator a: 1 match in 1 claim: c.1\n', out.getvalue())
        self.assertNotIn('could not be read', out.getvalue())

    def test_no_calls_file_reads_the_notes(self):
        run = Run({'a': [item('c.1', 'with strain')]}, None)
        try:
            r = fl.flags(run.dir)
        finally:
            run.close()
        self.assertEqual((r['annotators'][0]['claims'], r['annotators'][0]['matches'], r['unreadable_call_lines']), (['c.1'], 1, 0))


class Phrases(unittest.TestCase):
    """The phrases are phase 1's, unchanged: its runs' counts compare with a later run's."""

    def test_each_phrase_of_phase_1(self):
        for text in ['strict reading', 'the rule calls for null', 'the rule says', 'the rule requires', 'the rule allows',
                     'contradicts', 'conflicts with', 'conflict with', 'tension', 'inconsistent', 'ambiguous', 'unclear',
                     'Uncertain', 'uncertainty', 'with strain', 'could also be read', 'could instead be read',
                     'could instead', 'either reading', 'not covered', 'the guidelines do not say',
                     "the guidelines don't say", 'no event atom', 'has no conclusion formula']:
            self.assertTrue(fl.PATTERN.search(text), text)

    def test_ordinary_text_is_not_flagged(self):
        for text in ['The claim states the premise.', 'a clear rule', 'certain', 'could be']:
            self.assertFalse(fl.PATTERN.search(text), text)


if __name__ == '__main__':
    unittest.main()
