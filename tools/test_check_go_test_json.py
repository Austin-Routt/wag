"""check_go_test_json.py: go test -json read so that a skip is seen (the code review of 24 December 2026, CODE-2 and
CODE-7: the gate and CI counted a skipped test as a pass). Cases G1-G12:

  G1   a run that passes passes, a package with no test files said;
  G2   a test that failed fails the run, its output shown;
  G3   a build that failed fails the run, its output shown;
  G4   a skip the allowlist allows passes, shown with its reason and why it is allowed;
  G5   a skip it does not allow fails: a test no line names, or a reason the line does not allow;
  G6   a skip's reason is the last message the test logged, with the lines it continues on;
  G7   a line names a package by its path below the module, a test whole or as NAME/* for its subtests;
  G8   a stream cut short fails: a package or a test with no result, or no result at all; go's own lines are shown;
  G9   the allowlist is read strictly: each line four fields, a test without spaces, a reason a regular expression;
  G10  go test -json of Go 1.27 and of Go 1.24 (the CI's two versions) are read alike;
  G11  the committed allowlist names packages and tests that exist;
  G12  tools/check-all.sh and CI run the same test step.

usage: python3 -I tools/test_check_go_test_json.py
"""
import importlib.util
import json
import os
import re
import sys
import unittest

sys.dont_write_bytecode = True  # no __pycache__ beside the check: the tree stays clean
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location('check_go_test_json', os.path.join(HERE, 'check_go_test_json.py'))
chk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(chk)

PKG = 'github.com/yourorg/wag/internal/server'


def ev(action, test=None, output=None, pkg=PKG, **more):
    e = dict({'Action': action, 'Package': pkg}, **more)
    if test is not None:
        e['Test'] = test
    if output is not None:
        e['Output'] = output
    return json.dumps(e)


def ran(test, result='pass', *messages, pkg=PKG):
    """A test's events as go test -json gives them: run, its output (each message logged at x_test.go), its result."""
    out = [ev('run', test, pkg=pkg), ev('output', test, '=== RUN   %s\n' % test, pkg=pkg)]
    for i, m in enumerate(messages):
        first, *more = m.split('\n')
        out.append(ev('output', test, '    x_test.go:%d: %s\n' % (10 + i, first), pkg=pkg))
        out += [ev('output', test, '        %s\n' % x, pkg=pkg) for x in more]
    out += [ev('output', test, '--- %s: %s (0.00s)\n' % (result.upper(), test), pkg=pkg), ev(result, test, pkg=pkg)]
    return out


def package(*tests, pkg=PKG, result='pass'):
    """A package's events: start, its tests' (lists of events), its line and its result."""
    line = {'pass': 'ok  \t%s\t0.012s\n' % pkg, 'fail': 'FAIL\t%s\t0.012s\n' % pkg}[result]
    return [ev('start', pkg=pkg)] + [x for t in tests for x in t] + [ev('output', output=line, pkg=pkg), ev(result, pkg=pkg)]


def no_tests(pkg='github.com/yourorg/wag/data'):
    return [ev('start', pkg=pkg), ev('output', output='?   \t%s\t[no test files]\n' % pkg, pkg=pkg), ev('skip', pkg=pkg)]


def allowlist(*lines):
    return chk.read_allowlist('\n'.join(lines) + '\n', 'allow')


class Check(unittest.TestCase):
    def run_check(self, stream, *lines):
        out = []
        status = chk.check(iter(x + '\n' for x in stream), allowlist(*lines), out.append)
        return status, '\n'.join(out)

    def test_g1_a_run_that_passes_passes(self):
        status, out = self.run_check(package(ran('TestA'), ran('TestB')) + no_tests())
        self.assertEqual(status, 0, out)
        self.assertIn('ok  \t%s\t0.012s' % PKG, out)
        self.assertIn('?   \tgithub.com/yourorg/wag/data\t[no test files]', out)
        self.assertIn('go test: 2 packages, 1 ok, 1 with no test files, 0 failed; 2 tests passed, 0 skipped (0 allowed), '
                      '0 failed', out)
        self.assertTrue(out.endswith('PASS'), out)
        self.assertNotIn('=== RUN', out)                 # a passing test's output is not shown, as without -v

    def test_g2_a_test_that_failed_fails(self):
        status, out = self.run_check(package(ran('TestA'), ran('TestB', 'fail', 'it is wrong'), result='fail'))
        self.assertEqual(status, 1)
        self.assertIn('    x_test.go:10: it is wrong\n--- FAIL: TestB (0.00s)', out)
        self.assertIn('  FAIL %s TestB' % PKG, out)
        self.assertIn('  FAIL %s\n' % PKG, out)
        self.assertTrue(out.endswith('FAIL'), out)

    def test_g3_a_build_that_failed_fails(self):
        imp = PKG + ' [%s.test]' % PKG
        stream = [json.dumps({'ImportPath': imp, 'Action': 'build-output', 'Output': '# %s\n' % imp}),
                  json.dumps({'ImportPath': imp, 'Action': 'build-output', 'Output': 'x_test.go:5:2: undefined: f\n'}),
                  json.dumps({'ImportPath': imp, 'Action': 'build-fail'}),
                  ev('start'), ev('output', output='FAIL\t%s [build failed]\n' % PKG), ev('fail', FailedBuild=imp)]
        status, out = self.run_check(stream)
        self.assertEqual(status, 1)
        self.assertIn('x_test.go:5:2: undefined: f', out)
        self.assertIn('the build of %s failed' % imp, out)

    def test_g4_a_skip_the_allowlist_allows_passes(self):
        status, out = self.run_check(package(ran('TestA'), ran('TestPy', 'skip', 'no python3')),
                                     'internal/server | TestPy | no python3$ | python3 is not on PATH')
        self.assertEqual(status, 0, out)
        self.assertIn('SKIP %s TestPy: no python3\n     allowed (allow:1): python3 is not on PATH' % PKG, out)
        self.assertIn('1 tests passed, 1 skipped (1 allowed), 0 failed', out)

    def test_g5_a_skip_the_allowlist_does_not_allow_fails(self):
        line = 'internal/server | TestPy | no python3$ | python3 is not on PATH'
        # A test no line names: TestRevision2PromptIsUnchanged's skip until change 6 (a).
        status, out = self.run_check(package(ran('TestRevision2PromptIsUnchanged', 'skip', 'the shipped data moved')), line)
        self.assertEqual(status, 1)
        self.assertIn('SKIP %s TestRevision2PromptIsUnchanged: the shipped data moved\n     NOT ALLOWED: no line of the '
                      'allowlist names the test' % PKG, out)
        self.assertIn('       --- SKIP: TestRevision2PromptIsUnchanged (0.00s)', out)       # its output, shown
        self.assertIn('  SKIP %s TestRevision2PromptIsUnchanged, which the allowlist does not allow' % PKG, out)
        # A test a line names, skipping for another reason than the one it allows: the docs moved, not python3.
        status, out = self.run_check(package(ran('TestPy', 'skip', 'the docs are not here: no such file')), line)
        self.assertEqual(status, 1)
        self.assertIn('NOT ALLOWED: the reason is not the one allow:1 allows', out)
        # The reason is matched from its start: "no python3$" is that message alone.
        status, _ = self.run_check(package(ran('TestPy', 'skip', 'no python3 and more')), line)
        self.assertEqual(status, 1)
        status, _ = self.run_check(package(ran('TestPy', 'skip', 'perhaps no python3')), line)
        self.assertEqual(status, 1)

    def test_g6_a_skips_reason_is_its_last_message(self):
        lines = lambda *xs: [x + '\n' for x in xs]
        self.assertEqual(chk.skip_reason(lines('=== RUN   T', '    x_test.go:3: no symbolic links here: one',
                                               '        two', '--- SKIP: T (0.00s)')), 'no symbolic links here: one\ntwo')
        self.assertEqual(chk.skip_reason(lines('=== RUN   T', '    x_test.go:3: a note first',
                                               '    x_test.go:4: no python3', '--- SKIP: T (0.00s)')), 'no python3')
        self.assertEqual(chk.skip_reason(lines('=== RUN   T', '--- SKIP: T (0.00s)')), '')          # t.SkipNow
        # What the test wrote itself is no part of a message.
        self.assertEqual(chk.skip_reason(lines('=== RUN   T', '    x_test.go:3: no python3', 'printed',
                                               '--- SKIP: T (0.00s)')), 'no python3')
        # A message logged after the skip (a cleanup's) is the last: the skip is then not allowed by the skip's reason,
        # and its output is shown.
        self.assertEqual(chk.skip_reason(lines('    x_test.go:3: no python3', '    x_test.go:2: cleaned up')), 'cleaned up')

    def test_g7_a_line_names_a_package_and_a_test(self):
        allow = allowlist('internal/server | TestR6/* | no symbolic links here: | links',
                          'internal/server | TestX/one | no symbolic links here: | links')
        yes = lambda pkg, test: any(x.allows(pkg, test, 'no symbolic links here: x') for x in allow)
        self.assertTrue(yes(PKG, 'TestR6/a_link_below'))
        self.assertTrue(yes(PKG, 'TestR6/deeper/still_deeper'))
        self.assertFalse(yes(PKG, 'TestR6'))
        self.assertFalse(yes(PKG, 'TestR6x/a_link_below'))
        self.assertTrue(yes(PKG, 'TestX/one'))
        self.assertFalse(yes(PKG, 'TestX/two'))
        self.assertFalse(yes(PKG, 'TestX'))
        self.assertTrue(yes('internal/server', 'TestX/one'))
        self.assertFalse(yes('github.com/yourorg/wag/internal/serverx', 'TestX/one'))
        self.assertFalse(yes('github.com/yourorg/wag/internal/annotate', 'TestX/one'))
        self.assertTrue(any(x.allows(PKG, 'T', '') for x in allowlist('%s | T | $ | none given' % PKG)))   # a whole path

    def test_g8_a_stream_cut_short_fails(self):
        whole = package(ran('TestA'), ran('TestB'))
        status, out = self.run_check(whole[:-2])         # the package's line and result are lost
        self.assertEqual(status, 1)
        self.assertIn('%s started and gave no result: the stream ends before it' % PKG, out)
        status, out = self.run_check(whole[:6])          # cut in TestB, which ran and gave no result
        self.assertEqual(status, 1)
        self.assertIn('%s TestB ran and gave no result' % PKG, out)
        status, out = self.run_check([])
        self.assertEqual(status, 1)
        self.assertIn('no package gave a result', out)
        status, out = self.run_check(['go: errors parsing go.mod:', 'go.mod:3: unknown directive: x'])
        self.assertEqual(status, 1)
        self.assertIn('go.mod:3: unknown directive: x', out)
        # go's own lines (stderr, given with 2>&1) are shown, and do not fail a run that passes.
        status, out = self.run_check(['go: downloading example.com/m v1.0.0'] + whole)
        self.assertEqual(status, 0, out)
        self.assertTrue(out.startswith('go: downloading example.com/m v1.0.0'), out)

    def test_g9_the_allowlist_is_read_strictly(self):
        self.assertEqual(allowlist('', '# a comment', '   ', '  # another'), [])
        x, = allowlist('internal/server | TestA | no python3$ | python3 | is not on PATH')
        self.assertEqual((x.package, x.test, x.reason.pattern, x.why, x.where),
                         ('internal/server', 'TestA', 'no python3$', 'python3 | is not on PATH', 'allow:1'))
        for bad, why in [('internal/server | TestA | no python3$', 'four fields'),
                         ('internal/server | TestA |  | why', 'four fields'),
                         ('internal/server | Test A | x | why', 'without spaces'),
                         ('internal/server | TestA | no (python3 | why', 'no regular expression'),
                         ('internal/server | TestA* | x | why', 'NAME/*'),
                         ('internal/server | Test*/a | x | why', 'NAME/*'),
                         ('internal/server|TestA|x|why', 'four fields')]:
            with self.subTest(bad):
                with self.assertRaises(ValueError) as e:
                    allowlist('# first', bad)
                self.assertIn('allow:2', str(e.exception))
                self.assertIn(why, str(e.exception))

    def test_g10_both_go_versions_are_read_alike(self):
        # GO127 is go test -json of Go 1.27.4 on a package of made-up tests; Go 1.24.13 gave the same lines without
        # "OutputType". Both are CI's versions (.github/workflows/ci.yml).
        go127 = GO127.strip().splitlines()
        go124 = [re.sub(r',"OutputType":"[a-z-]+"', '', x) for x in go127]
        self.assertNotEqual(go124, go127)
        allow = ('example.com/zz/ok | TestSub/* | no symbolic links here: | links',
                 'ok | TestSub/deeper/still_deeper | file modes are Unix$ | the operating system',
                 r'ok | TestSkipMultiline | no symbolic links here: first line\nsecond line$ | links')
        for name, stream in (('1.27', go127), ('1.24', go124)):
            with self.subTest(name):
                status, out = self.run_check(stream, *allow)
                self.assertEqual(status, 1)                  # the build of nobuild failed
                self.assertIn('nobuild/nobuild_test.go:5:28: undefined: undefinedThing', out)
                self.assertIn('?   \texample.com/zz/notests\t[no test files]', out)
                self.assertIn('SKIP example.com/zz/ok TestSub/a_skip: no symbolic links here: symlink a b: operation not '
                              'permitted\n     allowed (allow:1)', out)
                self.assertIn('SKIP example.com/zz/ok TestSub/deeper/still_deeper: file modes are Unix\n     allowed (allow:2)', out)
                self.assertIn('SKIP example.com/zz/ok TestSkipMultiline: no symbolic links here: first line\n     second line\n'
                              '     allowed (allow:3)', out)
                self.assertIn('SKIP example.com/zz/ok TestSkipNoMessage: (no reason given)\n     NOT ALLOWED', out)
                self.assertIn('SKIP example.com/zz/ok TestCleanupLogsAfterSkip: cleaned up\n     NOT ALLOWED', out)
                self.assertIn('go test: 3 packages, 1 ok, 1 with no test files, 1 failed; 3 tests passed, 5 skipped '
                              '(3 allowed), 0 failed', out)
                problems = [x.strip() for x in out.split('go test: ', 1)[1].splitlines()[1:-1]]
                self.assertEqual(problems, ['FAIL example.com/zz/nobuild',
                                            'the build of example.com/zz/nobuild [example.com/zz/nobuild.test] failed',
                                            'SKIP example.com/zz/ok TestSkipNoMessage, which the allowlist does not allow',
                                            'SKIP example.com/zz/ok TestCleanupLogsAfterSkip, which the allowlist does not '
                                            'allow'])

    def test_g11_the_committed_allowlist_names_tests_that_exist(self):
        path = os.path.join(ROOT, 'tools', 'go-test-skips.txt')
        with open(path, encoding='utf-8') as fh:
            allow = chk.read_allowlist(fh.read(), path)
        self.assertGreater(len(allow), 20)
        for x in allow:
            with self.subTest(x.where):
                d = os.path.join(ROOT, 'wag', *x.package.split('/'))
                self.assertTrue(os.path.isdir(d), '%s: no package %s in the wag module' % (x.where, x.package))
                src = []
                for f in sorted(os.listdir(d)):
                    if f.endswith('_test.go'):
                        with open(os.path.join(d, f), encoding='utf-8') as fh:
                            src.append(fh.read())
                src = '\n'.join(src)
                name, *subs = x.test.split('/')
                self.assertRegex(src, r'\nfunc %s\(t \*testing\.T\)' % re.escape(name), '%s: no test %s in %s' % (x.where, name, d))
                for sub in subs:
                    # A subtest is named as t.Run names it, go test writing its spaces _.
                    self.assertTrue(sub == '*' or any('"%s"' % n in src for n in (sub, sub.replace('_', ' '))),
                                    '%s: no subtest %s of %s in %s' % (x.where, sub, name, d))
                self.assertNotRegex(x.reason.pattern, r'docs are not here|no catalogue|no register|no candidates|no open',
                                    '%s: a skip because the data changed is not allowed' % x.where)

    def test_g12_the_gate_and_ci_run_the_same_test_step(self):
        with open(os.path.join(ROOT, 'tools', 'check-all.sh'), encoding='utf-8') as fh:
            gate = [x for x in fh.read().splitlines() if x.startswith('step test ')]
        with open(os.path.join(ROOT, '.github', 'workflows', 'ci.yml'), encoding='utf-8') as fh:
            ci = fh.read()
        m = re.search(r'\n      - name: go test\n(.*?)\n      - name: ', ci, re.S)
        self.assertEqual(len(gate), 1, 'tools/check-all.sh has one step test')
        self.assertTrue(m, "ci.yml's go job has a step go test")
        for cmd in ('python3 -I ../tools/test_check_go_test_json.py', 'set -o pipefail',
                    'go test -count=1 -timeout 30m -json ./... 2>&1 | python3 -I ../tools/check_go_test_json.py '
                    '../tools/go-test-skips.txt'):
            with self.subTest(cmd):
                self.assertIn(cmd, gate[0])
                self.assertIn(cmd, m.group(1))


GO127 = r"""
{"ImportPath":"example.com/zz/nobuild [example.com/zz/nobuild.test]","Action":"build-output","Output":"# example.com/zz/nobuild [example.com/zz/nobuild.test]\n"}
{"ImportPath":"example.com/zz/nobuild [example.com/zz/nobuild.test]","Action":"build-output","Output":"nobuild/nobuild_test.go:5:28: undefined: undefinedThing\n"}
{"ImportPath":"example.com/zz/nobuild [example.com/zz/nobuild.test]","Action":"build-fail"}
{"Action":"start","Package":"example.com/zz/nobuild"}
{"Action":"output","Package":"example.com/zz/nobuild","Output":"FAIL\texample.com/zz/nobuild [build failed]\n","OutputType":"frame"}
{"Action":"fail","Package":"example.com/zz/nobuild","Elapsed":0,"FailedBuild":"example.com/zz/nobuild [example.com/zz/nobuild.test]"}
{"Action":"start","Package":"example.com/zz/notests"}
{"Action":"output","Package":"example.com/zz/notests","Output":"?   \texample.com/zz/notests\t[no test files]\n"}
{"Action":"skip","Package":"example.com/zz/notests","Elapsed":0}
{"Action":"start","Package":"example.com/zz/ok"}
{"Action":"run","Package":"example.com/zz/ok","Test":"TestSkipNoMessage"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSkipNoMessage","Output":"=== RUN   TestSkipNoMessage\n","OutputType":"frame"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSkipNoMessage","Output":"--- SKIP: TestSkipNoMessage (0.00s)\n","OutputType":"frame"}
{"Action":"skip","Package":"example.com/zz/ok","Test":"TestSkipNoMessage","Elapsed":0}
{"Action":"run","Package":"example.com/zz/ok","Test":"TestSkipMultiline"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSkipMultiline","Output":"=== RUN   TestSkipMultiline\n","OutputType":"frame"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSkipMultiline","Output":"    ok_test.go:11: no symbolic links here: first line\n"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSkipMultiline","Output":"        second line\n"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSkipMultiline","Output":"--- SKIP: TestSkipMultiline (0.00s)\n","OutputType":"frame"}
{"Action":"skip","Package":"example.com/zz/ok","Test":"TestSkipMultiline","Elapsed":0}
{"Action":"run","Package":"example.com/zz/ok","Test":"TestCleanupLogsAfterSkip"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestCleanupLogsAfterSkip","Output":"=== RUN   TestCleanupLogsAfterSkip\n","OutputType":"frame"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestCleanupLogsAfterSkip","Output":"    ok_test.go:20: no true(1) on this computer\n"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestCleanupLogsAfterSkip","Output":"    ok_test.go:19: cleaned up\n"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestCleanupLogsAfterSkip","Output":"--- SKIP: TestCleanupLogsAfterSkip (0.00s)\n","OutputType":"frame"}
{"Action":"skip","Package":"example.com/zz/ok","Test":"TestCleanupLogsAfterSkip","Elapsed":0}
{"Action":"run","Package":"example.com/zz/ok","Test":"TestSub"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSub","Output":"=== RUN   TestSub\n","OutputType":"frame"}
{"Action":"run","Package":"example.com/zz/ok","Test":"TestSub/a_pass"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSub/a_pass","Output":"=== RUN   TestSub/a_pass\n","OutputType":"frame"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSub/a_pass","Output":"--- PASS: TestSub/a_pass (0.00s)\n","OutputType":"frame"}
{"Action":"pass","Package":"example.com/zz/ok","Test":"TestSub/a_pass","Elapsed":0}
{"Action":"run","Package":"example.com/zz/ok","Test":"TestSub/a_skip"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSub/a_skip","Output":"=== RUN   TestSub/a_skip\n","OutputType":"frame"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSub/a_skip","Output":"    ok_test.go:25: no symbolic links here: symlink a b: operation not permitted\n"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSub/a_skip","Output":"--- SKIP: TestSub/a_skip (0.00s)\n","OutputType":"frame"}
{"Action":"skip","Package":"example.com/zz/ok","Test":"TestSub/a_skip","Elapsed":0}
{"Action":"run","Package":"example.com/zz/ok","Test":"TestSub/deeper"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSub/deeper","Output":"=== RUN   TestSub/deeper\n","OutputType":"frame"}
{"Action":"run","Package":"example.com/zz/ok","Test":"TestSub/deeper/still_deeper"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSub/deeper/still_deeper","Output":"=== RUN   TestSub/deeper/still_deeper\n","OutputType":"frame"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSub/deeper/still_deeper","Output":"    ok_test.go:27: file modes are Unix\n"}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSub/deeper/still_deeper","Output":"--- SKIP: TestSub/deeper/still_deeper (0.00s)\n","OutputType":"frame"}
{"Action":"skip","Package":"example.com/zz/ok","Test":"TestSub/deeper/still_deeper","Elapsed":0}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSub/deeper","Output":"--- PASS: TestSub/deeper (0.00s)\n","OutputType":"frame"}
{"Action":"pass","Package":"example.com/zz/ok","Test":"TestSub/deeper","Elapsed":0}
{"Action":"output","Package":"example.com/zz/ok","Test":"TestSub","Output":"--- PASS: TestSub (0.00s)\n","OutputType":"frame"}
{"Action":"pass","Package":"example.com/zz/ok","Test":"TestSub","Elapsed":0}
{"Action":"output","Package":"example.com/zz/ok","Output":"PASS\n","OutputType":"frame"}
{"Action":"output","Package":"example.com/zz/ok","Output":"ok  \texample.com/zz/ok\t0.002s\n"}
{"Action":"pass","Package":"example.com/zz/ok","Elapsed":0}
"""


if __name__ == '__main__':
    unittest.main(verbosity=2)
