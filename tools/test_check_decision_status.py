"""check_decision_status.py: the status file and the register held together (the register audit of 2026-12-21).

usage: python3 -I tools/test_check_decision_status.py
"""
import copy
import importlib.util
import os
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('check_decision_status', os.path.join(HERE, 'check_decision_status.py'))
chk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(chk)

REGISTER = {'decisions': [
    {'id': 'D001', 'status': 'decided', 'decided': {'recorded': 'docs/x.md'}},
    {'id': 'D002', 'status': 'decided', 'decided': {'recorded': 'docs/decisions.yml; to apply: the game (stage 2)'}},
    {'id': 'D003', 'status': 'open'}]}
STATUS = {'format': chk.FORMAT, 'decisions': {
    'D001': {'status': 'applied', 'verified': True, 'components': {'game': 'applied'}, 'evidence': ['tools/check_decision_status.py']},
    'D002': {'status': 'pending', 'verified': True, 'components': {'game': 'pending'}, 'blocker': 'change 6'},
    'D003': {'status': 'open', 'verified': False}}}


class Check(unittest.TestCase):
    def failures(self, register=REGISTER, status=STATUS):
        return chk.problems(register, status, root=os.path.dirname(HERE))

    def test_s1_agreeing_files_pass(self):
        self.assertEqual(self.failures(), [])

    def test_s2_a_stale_marker_and_a_hidden_remainder_fail(self):
        st = copy.deepcopy(STATUS)
        st['decisions']['D002']['status'] = 'applied'
        self.assertIn('stale marker', ' '.join(self.failures(status=st)))
        st = copy.deepcopy(STATUS)
        st['decisions']['D001']['status'] = 'partial'
        st['decisions']['D001']['blocker'] = 'x'
        self.assertIn('does not say what is left', ' '.join(self.failures(status=st)))

    def test_s3_missing_and_extra_entries_fail(self):
        st = copy.deepcopy(STATUS)
        del st['decisions']['D001']
        st['decisions']['D009'] = {'status': 'applied', 'verified': False}
        got = ' '.join(self.failures(status=st))
        self.assertIn('D001: in the register, with no status', got)
        self.assertIn('D009: a status for a decision the register does not have', got)

    def test_s4_values_blockers_open_and_evidence_are_checked(self):
        st = copy.deepcopy(STATUS)
        st['decisions']['D001']['components'] = {'game': 'done'}
        st['decisions']['D001']['evidence'] = ['docs/no-such-file.md (a note)']
        del st['decisions']['D002']['blocker']
        st['decisions']['D003']['status'] = 'pending'
        got = ' '.join(self.failures(status=st))
        for want in ('component game: done', 'no-such-file.md does not exist', 'D002: pending, with no blocker named',
                     'D003: the register says open'):
            self.assertIn(want, got)

    def test_s5_the_command_reads_the_repository_files(self):
        with tempfile.TemporaryDirectory() as td:
            import yaml
            reg, st = os.path.join(td, 'r.yml'), os.path.join(td, 's.yml')
            yaml.safe_dump(REGISTER, open(reg, 'w', encoding='utf-8'))
            yaml.safe_dump(STATUS, open(st, 'w', encoding='utf-8'))
            self.assertEqual(chk.main(['x', reg, st]), 0)
            bad = copy.deepcopy(STATUS)
            bad['decisions']['D002']['status'] = 'policy'
            yaml.safe_dump(bad, open(st, 'w', encoding='utf-8'))
            self.assertEqual(chk.main(['x', reg, st]), 1)


if __name__ == '__main__':
    unittest.main()
