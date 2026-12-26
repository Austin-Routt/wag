"""The replay through WAG's own HTTP handler, with no port (revision 2's synthesis §6; R3.1, after the verifier V4 of
the reviews of revision 3: its pipe adapter, replay_check.py and drop_each_parent.py). replay_handler.go serves the
handler of this checkout's wag module on stdin and stdout, one JSON request a line. It is built with a build overlay
into a temporary folder, so it is not part of the module, and nothing is written in the checkout. to_wag.py's call()
is pointed at it, with a fresh handler for each replay. Cases H1-H5:

  H1  wag-report.json is the replay of gold.json, items.json and case.json beside it, byte for byte;
  H2  the items' order does not change the replay (R3): Review A's 13292.121 and V4's 13292.218, each moved just
      before its target, give the natural order's rows and counts;
  H3  a move whose target is absent is a cascade (R2): each of the 14 claims another claim targets is dropped in turn,
      as a parent the release holds back would be; a child then played with no target is as intended only when it
      lands on the game's claim or its negation, or is an amendment or another course;
  H4  a replay of three assigned claims with two records lists the third as missing, and exits 1 unless
      --allow-missing is given (Review A's partial-assignment control);
  H5  the claims D073 names move for the side their target chain implies: the replies to Con's argument 13292.7 by
      Pro, the backings of it by Con (test_to_wag_sides.py, D1-D13, has the rule's cases).

It needs Go on PATH, and takes about a minute: 19 replays, each through a fresh handler.

usage: python3 -I test_to_wag_handler.py
"""
import contextlib
import functools
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True  # no __pycache__ beside to_wag.py: the tree stays clean
HERE = Path(__file__).resolve().parent
MODULE = HERE.parent.parent / 'wag'  # the wag module, whose go.mod the adapter is built in
spec = importlib.util.spec_from_file_location('replay', HERE / 'to_wag.py')
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)

GOLD, ITEMS, CASE, REPORT = (HERE / n for n in ('gold.json', 'items.json', 'case.json', 'wag-report.json'))
WORK = {}  # the temporary folder and the built adapter


def setUpModule():
    """Builds replay_handler.go as the package of a folder the checkout does not have (the overlay's), with
    -mod=readonly, so that go.mod and go.sum are never changed."""
    work = Path(tempfile.mkdtemp(prefix='wag-replay-handler-'))
    WORK.update(dir=work, handler=work / 'replay-handler')
    virtual = MODULE / 'cmd' / 'kialo-batch2-replay-handler' / 'main.go'
    (work / 'overlay.json').write_text(json.dumps({'Replace': {str(virtual): str(HERE / 'replay_handler.go')}}))
    try:
        r = subprocess.run(['go', 'build', '-mod=readonly', '-overlay', str(work / 'overlay.json'), '-o',
                            str(WORK['handler']), './cmd/kialo-batch2-replay-handler'],
                           cwd=MODULE, capture_output=True, text=True, encoding='utf-8', errors='replace')
    except FileNotFoundError:
        raise RuntimeError('this test builds WAG\'s handler: it needs Go on PATH') from None
    if r.returncode:
        raise RuntimeError('replay_handler.go does not build: ' + (r.stderr or r.stdout).strip()[-2000:])


def tearDownModule():
    shutil.rmtree(WORK['dir'], ignore_errors=True)


def play(annotations, items, *extra):
    """to_wag.py on these files through a fresh handler: its exit status (0, or 1 for an exit with a message) and its
    report's bytes."""
    with tempfile.TemporaryDirectory(dir=WORK['dir']) as d:
        out = Path(d) / 'report.json'
        with subprocess.Popen([str(WORK['handler'])], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                              encoding='utf-8') as h:
            def call(base, path, body=None):
                # As to_wag.py's own call(): a status other than 2xx is the result's error.
                h.stdin.write(json.dumps({'Method': 'POST' if body is not None else 'GET', 'Path': path, 'Body': body}) + '\n')
                h.stdin.flush()
                res = json.loads(h.stdout.readline())
                if not 200 <= res['status'] < 300:
                    return {'result': {'error': 'HTTP %d: %s' % (res['status'], res['body'].strip())}}
                try:
                    return json.loads(res['body'])
                except ValueError:
                    return res['body']

            argv = ['to_wag.py', str(annotations), str(items), 'pipe://wag', '--report', str(out), *extra]
            replay.WALTON_TO_WAG.clear()
            code = 0
            try:
                with mock.patch.object(replay, 'call', call), mock.patch.object(sys, 'argv', argv), \
                        contextlib.redirect_stdout(io.StringIO()):
                    replay.main()
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 1
            finally:
                h.stdin.close()
        return code, out.read_bytes()


@functools.lru_cache(maxsize=None)
def natural():
    """The replay of the committed files, in the items' own order: (exit status, report bytes)."""
    return play(GOLD, ITEMS)


def written(name, doc):
    path = WORK['dir'] / name
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding='utf-8')
    return path


def norm(formula):
    return replay.norm(formula)


# What a row says of its move, apart from the game's argument ids, which follow the order of play.
def what(m):
    ex = m.get('executed') or {}
    return {'integration': m['integration'], 'played': m['played'], 'conclusion_preserved': m.get('conclusion_preserved'),
            'executed': {k: ex.get(k) for k in ('how', 'scheme_id', 'cq', 'type', 'target_stmt', 'conclusion', 'premise')},
            'has_target_argument': bool(ex.get('target_arg')), 'played_without_target': m.get('played_without_target')}


COUNTS = ('played', 'with_their_scheme', 'as_challenges', 'with_other', 'as_intended_not_other', 'secondary_played',
          'not_played', 'integration', 'missing', 'annotation_preservation')


class Handler(unittest.TestCase):
    maxDiff = None  # a changed row is shown whole

    def test_h1_the_committed_report_is_the_replay_of_the_committed_files(self):
        code, got = natural()
        self.assertEqual(code, 0)
        want = REPORT.read_bytes()
        if got != want:
            a, b = json.loads(got), json.loads(want)
            self.fail('the replay through the handler is not wag-report.json: %s differ' %
                      sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)))

    def test_h2_the_items_order_does_not_change_the_replay(self):
        base = json.loads(natural()[1])
        rows = {m['claim']: what(m) for m in base['moves']}
        for cid, before in (('13292.121', '13292.115'), ('13292.218', '13292.118')):
            with self.subTest(moved=cid, before=before):
                doc = json.loads(ITEMS.read_text(encoding='utf-8'))
                it = doc['items']
                row = it.pop(next(i for i, r in enumerate(it) if r['kialo_claim_id'] == cid))
                it.insert(next(i for i, r in enumerate(it) if r['kialo_claim_id'] == before), row)
                code, got = play(GOLD, written('items-%s-before-%s.json' % (cid, before), doc), '--case', str(CASE))
                self.assertEqual(code, 0)
                rep = json.loads(got)
                now = {m['claim']: what(m) for m in rep['moves']}
                self.assertEqual({c: {'natural order': rows.get(c), 'moved': now.get(c)}
                                  for c in sorted(set(rows) | set(now)) if rows.get(c) != now.get(c)}, {})
                self.assertEqual({k: rep[k] for k in COUNTS}, {k: base[k] for k in COUNTS})

    def test_h3_a_move_whose_target_is_absent_is_a_cascade(self):
        gold = json.loads(GOLD.read_text(encoding='utf-8'))
        thesis = json.loads(ITEMS.read_text(encoding='utf-8'))['discussion']['thesis_claim_id']
        targets = {}
        for r in gold['items']:
            t = ((r.get('target') or {}).get('actual') or {}).get('claim')
            if t and t != thesis:
                targets.setdefault(t, []).append(r['kialo_claim_id'])
        self.assertEqual((len(targets), sum(map(len, targets.values()))), (14, 34))
        claim = norm(json.loads(natural()[1])['claim'])
        game = (claim, '¬' + claim)
        kept = set()
        for t, kids in sorted(targets.items()):
            without = dict(gold, items=[r for r in gold['items'] if r['kialo_claim_id'] != t])
            code, got = play(written('gold-without-%s.json' % t, without), ITEMS, '--case', str(CASE), '--allow-missing')
            rep = json.loads(got)
            self.assertEqual((code, rep['missing']['claims']), (0, [t]))
            rows = {m['claim']: m for m in rep['moves']}
            for k in kids:
                m, ex = rows[k], rows[k].get('executed') or {}
                if m['integration'] != 'as_intended' or ex.get('target_stmt') or ex.get('target_arg'):
                    continue
                # Played with no target, and as intended: only where it lands on the game's claim or its negation, or
                # is an argument of its own.
                lands = norm(m['intended']['target_formula']) in game and norm(ex.get('conclusion')) in game
                own = m['intended']['role'] in ('action_amendment', 'alternative_means')
                self.assertTrue(lands or own, '%s, with %s dropped: as intended, with no target' % (k, t))
                kept.add((t, k, 'lands' if lands else m['intended']['role']))
            if t == '13292.218':
                # V4-1: 13292.224 backs a premise of 13292.218; with 13292.218 held back, its new argument backs
                # nothing on the board. It was counted as intended, and "as intended and not Other" rose from 22 to 23.
                # As intended, as many as in the whole replay: 28 since 13292.192 is played at 13292.6's premise as
                # the game keys Other's premises (S7; 27 before); 31 (and 25 not Other) since the extended schemes
                # (docs/game-rules.md §9), which play 13292.3, .30 and .46 with their own schemes, not Other; 32 since
                # bare assertions are asserted (§10): 13292.137, a duplicate challenge, is an assertion as intended,
                # 13292.208 an assertion that answers no question (question_changed), and 13292.14, coded Other,
                # rebuts 13292.13's asserted statement as intended; 33 (26) since a condition an argument presupposes
                # is revealed in it (§11): 13292.8, its target's formula open under D102, is argued for there; 33 (26)
                # since its label is `revealed` and 13292.208 is a challenge again (the review of game-moves); 40 (28)
                # since the replay routes of 11 December: the fragments, 13292.218 held back here, are as intended
                # (§3.4), and so are the claims at a secondary instance, now played (§3.5: 13292.182, .194, .198, .202);
                # with the thesis-independent binding (§3.7), 13292.224 would be, but it is the cascade here; 41 (29)
                # since change 6 (a): 13292.61 plays with the game's analogy in its two-case form (D001), as intended,
                # where the game's old form refused its bindings (S2) and it was played with Other.
                m = rows['13292.224']
                self.assertEqual((m['played'], m['integration'], m.get('played_without_target')),
                                 ('new', 'cascade', '13292.218'))
                self.assertEqual((rep['integration']['as_intended'], rep['as_intended_not_other']), (41, 29))
        # What stays as intended, as V4 found it: four amendments, and four moves about the claim or its negation.
        self.assertEqual(kept, {('13292.115', '13292.121', 'lands'), ('13292.7', '13292.180', 'lands'),
                                ('13292.7', '13292.36', 'lands'), ('13292.7', '13292.56', 'lands'),
                                ('13292.118', '13292.123', 'action_amendment'),
                                ('13292.12', '13292.194', 'action_amendment'),
                                ('13292.121', '13292.235', 'action_amendment'),
                                ('13292.13', '13292.145', 'action_amendment')})

    def test_h4_a_missing_assigned_record_is_listed_and_refused(self):
        assigned = {'13292.1', '13292.13', '13292.7'}
        doc = json.loads(ITEMS.read_text(encoding='utf-8'))
        three = written('three-items.json', dict(doc, items=[r for r in doc['items'] if r['kialo_claim_id'] in assigned]))
        gold = json.loads(GOLD.read_text(encoding='utf-8'))
        two = written('two-records.json',
                      dict(gold, items=[r for r in gold['items'] if r['kialo_claim_id'] in assigned - {'13292.7'}]))
        for extra, exit_status in (((), 1), (('--allow-missing',), 0)):
            with self.subTest(options=extra):
                code, got = play(two, three, '--case', str(CASE), *extra)
                self.assertEqual((code, json.loads(got)['missing']), (exit_status, {'count': 1, 'claims': ['13292.7']}))

    def test_h5_the_claims_d073_names_move_for_the_side_their_chain_implies(self):
        # D073's question (22 November 2026): replies to Con's arguments were moved by Con (13292.25 and 13292.33, at
        # 13292.7, Con's) and backings of them by Pro (13292.180 and 13292.36). 13292.127, the question's fifth, now
        # targets the thesis's argument by the discussion (13292.1#2), against it: Con's under either rule. The
        # bare denial 13292.208 of a premise of Con's 13292.104 is still the challenge its record names, asked by Pro.
        rows = {m['claim']: m for m in json.loads(natural()[1])['moves']}
        self.assertEqual({c: rows[c]['side'] for c in ('13292.7', '13292.25', '13292.33', '13292.180', '13292.36',
                                                       '13292.127', '13292.208')},
                         {'13292.7': 'con', '13292.25': 'pro', '13292.33': 'pro', '13292.180': 'con',
                          '13292.36': 'con', '13292.127': 'con', '13292.208': 'pro'})
        self.assertEqual((rows['13292.208']['played'], rows['13292.208']['integration']), ('challenge', 'as_intended'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
