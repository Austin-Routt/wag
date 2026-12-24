"""Reads `go test -json` and fails on what a plain `go test` passes: a test that skipped where no allowlist allows it.

usage: go test -json ./... 2>&1 | python3 -I tools/check_go_test_json.py ALLOWLIST [STREAM]

The test step of tools/check-all.sh and of CI runs WAG's Go suite with -json and gives its output to this check, on
stdin or as the file STREAM. It writes what go test writes without -v (each package's line, the output of a test that
failed and of a build that failed, and every line that is not JSON, such as go's own messages), then every test that
skipped, with its reason and whether ALLOWLIST (tools/go-test-skips.txt) allows it, and a summary. It exits 1 when

  - a test or a package failed, or a build failed;
  - a test skipped that no line of ALLOWLIST allows;
  - a package started and gave no result, a test ran and gave none, or no package gave one (the stream was cut);

and 0 otherwise; 2 when ALLOWLIST cannot be read. A package with no test files is said, and is no failure. Until the
code review of 24 December 2026 (CODE-2, CODE-7), the gate and CI ran go test without -json and counted a skip as a
pass: TestRevision2PromptIsUnchanged skipped unseen from change 5 to change 6 (a).

A skip's reason is its message: what t.Skip logged, the last message the test's own output logs before it stopped
("--- SKIP"), with the lines it continues on. ALLOWLIST holds one skip a line, four fields separated by " | ":

    PACKAGE | TEST | REASON | WHY

PACKAGE is the package's path below its module (internal/server), or its whole import path; TEST the test's name as
go test gives it (a subtest's with its parent's, spaces written _), or NAME/* for any subtest of NAME; REASON a Python
regular expression that the reason matches from its start (re.match); WHY why the skip is allowed. Blank lines and
lines that begin with # are not read.
"""
import json
import re
import sys

SEPARATOR = ' | '
# The lines go test frames a test's output with (OutputType "frame" since Go 1.25; none before).
FRAME = re.compile(r'\s*(?:=== (?:RUN|PAUSE|CONT|NAME)|--- (?:PASS|FAIL|SKIP|BENCH):)')
# A message a test logs (t.Log, t.Skip, t.Error): its file and line, then the message.
MESSAGE = re.compile(r'\s*[^\s:]+\.go:\d+: ?')


class Entry:
    def __init__(self, package, test, reason, why, where):
        self.package, self.test, self.reason, self.why, self.where = package, test, reason, why, where

    def names(self, package, test):
        """Whether this entry names the test TEST of the package PACKAGE (an import path)."""
        if package != self.package and not package.endswith('/' + self.package):
            return False
        if self.test.endswith('/*'):
            return test.startswith(self.test[:-1])
        return test == self.test

    def allows(self, package, test, reason):
        return self.names(package, test) and self.reason.match(reason) is not None


def read_allowlist(text, name='the allowlist'):
    """The entries of an allowlist's text, in its order. A line that is no entry raises ValueError, naming the line."""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        where = '%s:%d' % (name, n)
        fields = [f.strip() for f in line.split(SEPARATOR, 3)]
        if len(fields) != 4 or not all(fields):
            raise ValueError('%s: not PACKAGE | TEST | REASON | WHY, four fields none of them empty: %r' % (where, line))
        package, test, reason, why = fields
        if any(c.isspace() for c in package + test):
            raise ValueError('%s: a package or a test is named without spaces (go test writes a subtest\'s _): %r'
                             % (where, line))
        if '*' in test[:-2] or (test.endswith('*') and not test.endswith('/*')):
            raise ValueError('%s: a test is named whole, or as NAME/* for any subtest of NAME: %r' % (where, test))
        try:
            rx = re.compile(reason)
        except re.error as e:
            raise ValueError('%s: the reason %r is no regular expression: %s' % (where, reason, e)) from None
        out.append(Entry(package, test, rx, why, where))
    return out


def skip_reason(lines):
    """A skipped test's reason: the last message its output logs before "--- SKIP" (t.Skip logs it, then stops the
    test), with the lines it continues on; '' where it logs none (t.SkipNow)."""
    messages, current = [], None
    for line in ''.join(lines).splitlines():
        m = None if FRAME.match(line) else MESSAGE.match(line)
        if m:
            current = [line[m.end():]]
            messages.append(current)
        elif current is not None and line[:1].isspace() and not FRAME.match(line):
            current.append(line.strip())         # go test indents the lines a message continues on
        else:
            current = None                       # a frame, or what the test wrote itself (fmt.Print)
    return '\n'.join(messages[-1]) if messages else ''


def check(stream, allow, out):
    """Reads go test -json's lines from STREAM and writes, by OUT (a function of one line), what go test writes without
    -v, then every skip with its reason and whether ALLOW (entries) allows it, then a summary. Returns the exit status,
    1 or 0."""
    started, results = [], {}            # packages in the order they started; a package's result
    output = {}                          # (package, test) -> the output of a test that is running
    building = {}                        # import path -> its build output, until its build ends
    ran, done = [], set()
    passed, failed, skipped, broken = 0, [], [], []
    for raw in stream:
        line = raw.rstrip('\r\n')
        try:
            e = json.loads(line)
        except ValueError:
            e = None
        if not isinstance(e, dict) or not isinstance(e.get('Action'), str):
            if line.strip():
                out(line)                # go's own: "go: downloading ...", a message of the toolchain
            continue
        act, pkg, test = e['Action'], e.get('Package'), e.get('Test')
        if act == 'build-output':
            building.setdefault(e.get('ImportPath'), []).append(e.get('Output') or '')
        elif act == 'build-fail':
            broken.append(e.get('ImportPath'))
            out(''.join(building.pop(e.get('ImportPath'), [])).rstrip('\n'))
        elif not isinstance(pkg, str):
            continue
        elif act == 'start':
            started.append(pkg)
        elif test is None:
            if act == 'output' and (e.get('Output') or '').strip() != 'PASS':   # go test without -v writes no PASS
                out((e.get('Output') or '').rstrip('\n'))     # ok, FAIL, "? [no test files]", and what no test wrote
            elif act in ('pass', 'fail', 'skip'):
                results[pkg] = act
        elif act == 'run':
            ran.append((pkg, test))
            output[(pkg, test)] = []
        elif act == 'output':
            output.setdefault((pkg, test), []).append(e.get('Output') or '')
        elif act in ('pass', 'fail', 'skip'):
            done.add((pkg, test))
            lines = output.pop((pkg, test), [])
            if act == 'pass':
                passed += 1
            elif act == 'fail':
                failed.append((pkg, test))
                out(''.join(lines).rstrip('\n'))
            else:
                skipped.append((pkg, test, skip_reason(lines), lines))

    problems = ['FAIL %s %s' % t for t in failed]
    problems += ['FAIL %s' % p for p in started if results.get(p) == 'fail']
    problems += ['the build of %s failed' % b for b in broken]
    problems += ['%s started and gave no result: the stream ends before it' % p for p in started if p not in results]
    problems += ['%s %s ran and gave no result' % t for t in ran if t not in done]
    if not results:
        problems.append('no package gave a result: go test did not run, or its output is not -json')
    allowed = 0
    for pkg, test, reason, lines in skipped:
        entry = next((x for x in allow if x.allows(pkg, test, reason)), None)
        out('SKIP %s %s: %s' % (pkg, test, reason.replace('\n', '\n     ') or '(no reason given)'))
        if entry:
            allowed += 1
            out('     allowed (%s): %s' % (entry.where, entry.why))
        else:
            named = [x.where for x in allow if x.names(pkg, test)]
            out('     NOT ALLOWED: %s; a test that skips because the data changed fails, or is made to test what it is '
                'for. Its output:' % ('the reason is not the one %s allows' % ', '.join(named) if named
                                      else 'no line of the allowlist names the test'))
            for x in ''.join(lines).splitlines():
                out('       ' + x)
            problems.append('SKIP %s %s, which the allowlist does not allow' % (pkg, test))
    notests = [p for p in started if results.get(p) == 'skip']
    out('go test: %d packages, %d ok, %d with no test files, %d failed; %d tests passed, %d skipped (%d allowed), %d failed'
        % (len(started), sum(r == 'pass' for r in results.values()), len(notests),
           sum(r == 'fail' for r in results.values()), passed, len(skipped), allowed, len(failed)))
    for p in problems:
        out('  ' + p)
    out('FAIL' if problems else 'PASS')
    return 1 if problems else 0


def main(argv):
    if len(argv) not in (2, 3):
        sys.stderr.write(__doc__)
        return 2
    try:
        with open(argv[1], encoding='utf-8') as fh:
            allow = read_allowlist(fh.read(), argv[1])
    except (OSError, ValueError) as e:
        sys.stderr.write('%s: %s\n' % (argv[1], getattr(e, 'strerror', None) or e))
        return 2

    def out(line):
        sys.stdout.write(line + '\n')
        sys.stdout.flush()
    if len(argv) == 3:
        with open(argv[2], encoding='utf-8', errors='replace') as fh:
            return check(fh, allow, out)
    return check(io_lines(sys.stdin), allow, out)


def io_lines(fh):
    """The lines of a text stream as they come (a pipe from go test, read while it runs)."""
    return iter(fh.readline, '')


if __name__ == '__main__':
    if hasattr(sys.stdin, 'reconfigure'):
        sys.stdin.reconfigure(encoding='utf-8', errors='replace')
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main(sys.argv))
