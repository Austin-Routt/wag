#!/usr/bin/env bash
# Every check of CI (.github/workflows/ci.yml), run on this working tree with
# the go and python3 on PATH. Keep the two in step: a step added to CI is added
# here. The review bundle's run-offline.sh runs this (tools/review-bundle.sh).
# One step is not CI's: the private release check, run when WAG_RELEASE_CHECK is set (at the end).
#
#   bash tools/check-all.sh UPSTREAM_WALTON_YML [LOGDIR]
#
# UPSTREAM_WALTON_YML is walton.yml of the schemes library the cleaning was
# written for (SHA-256 1976202ac6bd538526ea75488659ec9880641ec03534d6e098f6f6dd1bcc099c;
# CI fetches it, the review bundle carries it). Each step's output is in
# LOGDIR (a new temporary directory if none is given). The exit status is 0
# only if every step passes; the last step also requires the tree unchanged.
set -uo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
[ $# -ge 1 ] || { echo "usage: bash tools/check-all.sh UPSTREAM_WALTON_YML [LOGDIR]" >&2; exit 2; }
[ -f "$1" ] || { echo "error: no file $1" >&2; exit 2; }
upstream="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
logs="${2:-$(mktemp -d)}"
mkdir -p "$logs" && logs="$(cd "$logs" && pwd)"
fail=0
step() {
	local name=$1
	shift
	if "$@" > "$logs/$name.log" 2>&1; then
		echo "PASS $name"
	else
		echo "FAIL $name ($logs/$name.log)"
		fail=1
	fi
}
echo "== $(go version); $(python3 --version 2>&1); commit $(git -C "$root" rev-parse HEAD 2>/dev/null || echo unknown)"

# The Go job.
cd "$root/wag" || exit 2
step vet go vet ./...
# The game package alone takes four minutes on two cores, and go test's default
# limit is ten for a package: on a busy machine the step failed on time, not on
# a test (the review of 13 December 2026). The limit is stated, and generous.
# go test -json, read by tools/check_go_test_json.py (its own tests first): a
# failed test or build fails the step, every skip is shown with its reason, and
# a skip tools/go-test-skips.txt does not allow fails it (the code review of 24
# December 2026, CODE-2 and CODE-7: a skipped test was counted as a pass).
step test bash -c 'python3 -I ../tools/test_check_go_test_json.py && set -o pipefail && go test -count=1 -timeout 30m -json ./... 2>&1 | python3 -I ../tools/check_go_test_json.py ../tools/go-test-skips.txt'
step evidence go run ./cmd/wag-evidence ../examples/evidence/bundle.json
step engine bash -c 'cd .. && bash tools/engine-tests.sh'
step lint go run ./cmd/wag-cli --lint
step catalogue-gen bash -c 'go run ./cmd/wag-cli --catalogue-gen && git diff --exit-code -- data/catalogue data/nascq data/schemes/core.yml ../docs/decisions.md ../docs/candidates.md'
step catalogue-check go run ./cmd/wag-cli --catalogue-check
step registry bash -c 'python3 ../tools/test_registry_gate.py && bash ../tools/check-registry.sh'
step decision-status bash -c 'python3 -I ../tools/test_check_decision_status.py && python3 -I ../tools/check_decision_status.py'
step doc-counts bash -c 'python3 -I ../tools/test_check_doc_counts.py && python3 -I ../tools/check_doc_counts.py'

# The Python job.
cd "$root" || exit 2
step validate python3 -I docs/kialo-batch2/validate.py
step test-validate python3 -I docs/kialo-batch2/test_validate.py
step test-agreement python3 -I docs/kialo-batch2/test_agreement.py
step test-verify-gold python3 -I docs/kialo-batch2/test_verify_gold.py
step test-to-wag-inference python3 -I docs/kialo-batch2/test_to_wag_inference.py
step test-to-wag-other python3 -I docs/kialo-batch2/test_to_wag_other_reporting.py
step test-to-wag-unresolved python3 -I docs/kialo-batch2/test_to_wag_unresolved.py
step test-to-wag-discussion python3 -I docs/kialo-batch2/test_to_wag_discussion.py
step test-to-wag-preservation python3 -I docs/kialo-batch2/test_to_wag_annotation_preservation.py
step test-flags python3 -I docs/kialo-batch2/test_flags.py
step test-votes python3 -I docs/kialo-batch2/votes/test_consensus.py
step test-routes python3 -I docs/kialo-routes/test_routes.py
step test-ask-check python3 -I docs/kialo-routes/test_ask_check.py
step test-converge python3 -I docs/kialo-routes/test_converge.py
step test-migrate-d167 python3 -I docs/kialo-routes/test_migrate_d167.py
step test-migrate-c5-exceptions python3 -I docs/kialo-routes/test_migrate_c5_exceptions.py
step test-recode-c6 python3 -I docs/kialo-batch2/test_recode_c6.py
step test-own-scheme python3 -I docs/kialo-routes/test_own_scheme.py
step test-fidelity python3 -I docs/kialo-routes/test_fidelity.py
step test-to-wag-inputs python3 -I docs/kialo-batch2/test_to_wag_inputs.py
step test-to-wag-order python3 -I docs/kialo-batch2/test_to_wag_order.py
step test-to-wag-sides python3 -I docs/kialo-batch2/test_to_wag_sides.py
step test-to-wag-handler python3 -I docs/kialo-batch2/test_to_wag_handler.py
step test-to-wag-value-fact python3 -I docs/kialo-batch2/test_to_wag_value_fact.py
step test-to-wag-moves python3 -I docs/kialo-batch2/test_to_wag_moves.py
step test-to-wag-routes python3 -I docs/kialo-batch2/test_to_wag_routes.py
step extended-schemes python3 -I wag/data/nascq/extended/test_generate.py
step rebuild bash -c 'sh docs/scheme-registry/walton-clean/check/run.sh "$1" && python3 -B tools/check_d084_migration.py && python3 -B tools/check_d081_migration.py && { test -z "$(git status --porcelain)" || { echo "the tree changed:"; git status --porcelain; exit 1; }; }' rebuild "$upstream"

# The releases (the third-party review of 21 December 2026 found the tests passing while five of the seven Kialo
# releases failed the record contract after change 5). They are private, so CI has no step for them: where the
# workspace is at hand, WAG_RELEASE_CHECK names its check (wag-workspace kialo/check_releases.py), which validates
# every current release with this tree's validate.py. It writes nothing here.
# Where the workspace sits beside the tree (or WAG_WORKSPACE names it), an unset WAG_RELEASE_CHECK fails, so that a
# merge made without the release check cannot pass unseen (the system review of 24 December 2026, PLAN-14);
# WAG_RELEASE_CHECK=skip skips the check on purpose, and says so.
ws="${WAG_WORKSPACE:-$(dirname "$root")/wag-workspace}"
if [ "${WAG_RELEASE_CHECK:-}" = skip ]; then
	echo "SKIP releases (WAG_RELEASE_CHECK=skip: skipped on purpose)"
elif [ -n "${WAG_RELEASE_CHECK:-}" ]; then
	step releases python3 -I "$WAG_RELEASE_CHECK" "$root"
elif [ -f "$ws/kialo/check_releases.py" ]; then
	echo "FAIL releases (the workspace $ws is beside the tree, but WAG_RELEASE_CHECK is not set: name its check, or set WAG_RELEASE_CHECK=skip)"
	fail=1
else
	echo "SKIP releases (WAG_RELEASE_CHECK is not set: the releases are private, and CI does not have them)"
fi

echo "ALL $([ $fail = 0 ] && echo PASS || echo FAIL) (logs in $logs)"
exit $fail
