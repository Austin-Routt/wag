"""The replay reports source-bearing transformations without changing game rules.

Run from any directory: python3 -I test_to_wag_annotation_preservation.py
"""
import copy
import importlib.util
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True  # no __pycache__ beside to_wag.py: the tree stays clean

spec = importlib.util.spec_from_file_location('to_wag_audit', Path(__file__).with_name('to_wag.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class PreservationReceipt(unittest.TestCase):
    def setUp(self):
        self.instance = {'id': '1#1', 'bindings': {'W': 'reviewed_study', 'D': 'science', 'S': 'source_claim'},
                         'conclusion': {'formula': 'source_claim'},
                         'premises': [{'role': 'premise', 'formula': 'asserts(reviewed_study,source_claim)',
                                       'status': 'explicit', 'cite': 'context.1'},
                                      {'role': 'exception', 'formula': 'untrustworthy(reviewed_study)', 'status': 'supplied'}]}
        self.source = {'text': 'The study reports the source claim.'}
        self.annotation = {'kialo_claim_id': '1', 'literal': [self.source['text']], 'evidence': {'status': 'source', 'urls': ['https://example.invalid/study']}}
        self.argument = {'id': 'a1', 'scheme': 'AS:expert_opinion', 'conclusion': 'source_claim',
                         'premises': ['asserts(reviewed_study,source_claim)'], 'exceptions': ['untrustworthy(reviewed_study)']}
        self.action = {'variable_bindings': copy.deepcopy(self.instance['bindings'])}

    def receipt(self):
        return m.annotation_preservation(self.instance, self.source, self.annotation, self.argument, self.action)

    def test_expert_answer_retargeting_keeps_both_source_and_target(self):
        self.argument.update(conclusion='target_claim', premises=['asserts(reviewed_study,target_claim)'])
        self.action['variable_bindings']['S'] = 'target_claim'
        got = self.receipt()
        self.assertFalse(got['conclusion_equal'])
        self.assertEqual(got['binding_changes']['S'], {'annotated': 'source_claim', 'executed': 'target_claim'})
        self.assertEqual(got['premises']['missing'], ['asserts(reviewed_study,source_claim)'])
        self.assertEqual(got['premises']['added'], ['asserts(reviewed_study,target_claim)'])
        self.assertEqual(got['source_claim']['text'], self.source['text'])
        self.assertEqual(got['annotated']['premises'][0]['cite'], 'context.1')

    def test_same_conclusion_does_not_hide_other_premise_replacement(self):
        self.instance['bindings'] = {}
        self.instance['premises'] = [{'role': 'premise', 'formula': 'p', 'status': 'explicit'},
                                    {'role': 'premise', 'formula': 'implies(p,source_claim)', 'status': 'supplied'}]
        self.argument.update(scheme='AS:other', premises=['text_literal_claim'], exceptions=[])
        self.action['variable_bindings'] = {'P1': self.source['text']}
        got = self.receipt()
        self.assertTrue(got['conclusion_equal'])
        self.assertFalse(got['all_recorded_formulas_equal'])
        self.assertEqual(got['premises']['missing'], ['implies(p,source_claim)', 'p'])

    def test_exact_formulas_are_reported_without_claiming_truth(self):
        got = self.receipt()
        self.assertTrue(got['all_recorded_formulas_equal'])
        self.assertIn('not source entailment or truth', got['scope'])
        self.assertEqual(got['binding_changes'], {})

    def test_whitespace_display_and_negation_conventions_are_normalized(self):
        self.action['variable_bindings']['W'] = 'reviewed study'
        self.instance['conclusion']['formula'] = 'not( source_claim )'
        self.argument['conclusion'] = '\u00acsource_claim'
        got = self.receipt()
        self.assertTrue(got['conclusion_equal'])
        self.assertEqual(got['binding_changes'], {})

    def test_missing_engine_fields_are_unknown_not_equal(self):
        del self.argument['premises']
        got = self.receipt()
        self.assertIsNone(got['premises']['equal'])
        self.assertIsNone(got['all_recorded_formulas_equal'])

    def test_unresolved_formula_is_unknown_not_stringified(self):
        self.instance['premises'][0]['formula'] = {'unresolved': 'needs source review'}
        got = self.receipt()
        self.assertIsNone(got['premises']['equal'])

    def test_an_argument_with_no_exceptions_as_the_server_sends_it(self):
        # The server leaves exceptions out when there are none (ArgState, omitempty): that is none, not unknown.
        self.instance['premises'] = self.instance['premises'][:1]
        del self.argument['exceptions']
        got = self.receipt()
        self.assertTrue(got['exceptions']['equal'])
        self.assertTrue(got['all_recorded_formulas_equal'])
        # ...while an annotated exception the game does not have is still a difference.
        self.instance['premises'].append({'role': 'exception', 'formula': 'untrustworthy(reviewed_study)', 'status': 'supplied'})
        got = self.receipt()
        self.assertFalse(got['exceptions']['equal'])
        self.assertEqual(got['exceptions']['missing'], ['untrustworthy(reviewed_study)'])

    def test_one_known_difference_makes_the_receipt_unequal(self):
        self.argument['conclusion'] = 'target_claim'
        del self.argument['premises']
        got = self.receipt()
        self.assertFalse(got['conclusion_equal'])
        self.assertIsNone(got['premises']['equal'])
        self.assertIs(got['all_recorded_formulas_equal'], False)

    def test_the_games_other_is_not_a_change_of_bindings(self):
        self.argument.update(scheme='AS:other', premises=['the study reports the source claim'], exceptions=[])
        self.action['variable_bindings'] = {'C': 'source_claim', 'P1': self.source['text']}
        got = self.receipt()
        self.assertFalse(got['bindings_compared'])
        self.assertIsNone(got['binding_changes'])
        self.argument['scheme'] = 'AS:expert_opinion'
        got = self.receipt()
        self.assertTrue(got['bindings_compared'])
        self.assertIn('P1', got['binding_changes'])

    def test_summary_distinguishes_fallback_formula_changes_and_uncomparable_receipts(self):
        rows = [
            {'played': 'other-new', 'integration': 'coverage_gap',
             'annotation_preservation': {'conclusion_equal': False}},
            {'played': 'statement', 'integration': 'as_intended',
             'annotation_preservation': {'conclusion_equal': True}},
            {'played': 'inference', 'integration': 'as_intended',
             'annotation_preservation': {'conclusion_equal': None}},
            {'played': 'no: duplicate', 'integration': 'duplicate'},
        ]
        summary = m.summarize(rows, [], [], [], {}, '1', 'test', 'claim', 'in', '')
        self.assertEqual(summary['integration']['conclusion_changed'], 0)
        self.assertEqual(summary['annotation_preservation']['conclusion_formulas'],
                         {'equal': 1, 'different': 1, 'uncomparable': 1})
        self.assertEqual(summary['annotation_preservation']['receipts'], 3)

    def test_duplicate_premises_are_not_silently_discarded(self):
        self.instance['premises'].append(copy.deepcopy(self.instance['premises'][0]))
        got = self.receipt()
        self.assertFalse(got['premises']['equal'])
        self.assertEqual(got['premises']['missing'], ['asserts(reviewed_study,source_claim)'])


if __name__ == '__main__':
    unittest.main()
