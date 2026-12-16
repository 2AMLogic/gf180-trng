#!/usr/bin/env bash
# test-worktree-stale-vs-diverged-origin.sh - Regression tests for issue #68
#
# The "worktree already exists" staleness check in worktree.sh used to decide
# "stale, reset to $BASE_REF (origin/main)" using ONLY ahead/behind counts
# relative to $BASE_REF — it never looked at origin/$BRANCH_NAME, the
# worktree's own remote feature branch. If a local worktree branch ever
# reached 0-commits-ahead-of-main parity (for any reason: a prior reset, a
# squash-merge elsewhere, etc.) while origin/$BRANCH_NAME still held real,
# pushed, unmerged commits, the next `worktree.sh <issue-number>` invocation
# hard-reset the worktree straight to origin/main WITHOUT ever fetching or
# checking origin/$BRANCH_NAME — silently discarding the local worktree's
# view of those pushed commits (origin itself was untouched, but a Judge/
# Doctor/re-dispatched Builder trusting the worktree's checked-out state
# would review/edit the wrong code).
#
# Fix: before treating a worktree as stale, also fetch and compare against
# origin/$BRANCH_NAME. When that branch is live and unmerged it is the
# staleness reference in place of $BASE_REF: a worktree whose HEAD is behind
# it is reset onto the pushed tip (never onto main), and one that has diverged
# from it is preserved as it is.
#
# Coverage, against the installed .loom/scripts/worktree.sh:
#   1. Local branch at 0-ahead-of-main parity, origin/$BRANCH_NAME has real
#      unmerged commits reachable as a fast-forward from local HEAD -> the
#      pushed commits are NOT discarded: the re-invoke lands HEAD on the
#      pushed tip and names origin/<branch> as the reset target.
#   2. Local branch diverged from origin/$BRANCH_NAME (not a fast-forward
#      ancestor) -> the worktree is left exactly as it is (no reset to main,
#      no forced overwrite of local history either) and the output says so.
#   3. origin/$BRANCH_NAME does not exist yet (never pushed) -> degrades
#      gracefully to the ordinary behavior: stale-reset to $BASE_REF, no error.
#
# Pattern follows test-worktree-sentinel-reinvoke.sh: throwaway bare origin +
# repo copy of worktree.sh (+ lib/) in a mktemp dir.
#
# Home: this suite is repository-owned and lives outside the Loom-installed
# .loom/ tree on purpose. Loom's suite inventory requires every
# .loom/scripts/tests/test-*.sh to be listed in Loom's own ci-wired.txt or
# ci-excluded.txt, which a repository-owned suite never is; there it failed
# test-ci-suite-manifest-installed-layout.sh (#1228). A top-level scripts/
# directory is outside that inventory, and a Loom resync leaves it alone.
#
# Usage:
#   bash scripts/test-worktree-stale-vs-diverged-origin.sh   (npm run test:loom-worktree)
#
# Needs git and a loom-daemon providing `worktree-existing`: worktree.sh
# delegates its whole "already exists" arm to it, and without that daemon the
# arm always preserves, so scenario 1 cannot land on the pushed tip. That is
# why it is not on the PR-blocking check list; run it by hand after a Loom
# resync or a change to .loom/scripts/worktree.sh.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SCRIPTS_DIR="$REPO_ROOT/.loom/scripts"

WORKTREE_SH="$SCRIPTS_DIR/worktree.sh"
if [[ ! -f "$WORKTREE_SH" ]]; then
    echo "FATAL: installed worktree.sh not found at $WORKTREE_SH" >&2
    exit 1
fi

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

TESTS_RUN=0
TESTS_PASSED=0
TESTS_FAILED=0

pass() { TESTS_RUN=$((TESTS_RUN + 1)); TESTS_PASSED=$((TESTS_PASSED + 1)); echo -e "  ${GREEN}PASS${NC}: $1"; }
fail() { TESTS_RUN=$((TESTS_RUN + 1)); TESTS_FAILED=$((TESTS_FAILED + 1)); echo -e "  ${RED}FAIL${NC}: $1"; }

# Resolve to the physical path (pwd -P): on macOS /tmp is a symlink to
# /private/tmp, and worktree.sh's orphan-cleanup compares `git worktree list`
# paths (physical) against a resolved path. A symlinked temp root would make
# registered worktrees look unregistered and get spuriously recreated.
TMP_ROOT=$(mktemp -d "${TMPDIR:-/tmp}/loom-stale-vs-diverged.XXXXXX")
TMP_ROOT=$(cd "$TMP_ROOT" && pwd -P)
trap 'rm -rf "$TMP_ROOT"; cd "$REPO_ROOT" 2>/dev/null || true' EXIT

# Each fixture uses its own repo's default .loom/worktrees directory.
unset LOOM_WORKTREE_ROOT

# Redact fixture paths so their names cannot satisfy a diagnostic. Strip the
# helper's terminal color reset so a branch at the end of a line matches '$'.
out_has() { # <captured-output-file> [grep options] <ERE>
    local text
    text="$(<"$1")"
    shift
    text="${text//"$TMP_ROOT"/<scratch>}"
    text="${text//$'\033[0m'/}"
    grep -Eq "$@" <<<"$text"
}

# Build a fresh throwaway repo with a bare origin/main and a copy of
# worktree.sh, returning its path via stdout.
make_repo() {
    local name="$1"
    local base="$TMP_ROOT/$name"
    git init -q -b main "$base/origin.git" --bare
    git init -q -b main "$base/repo"
    (
        cd "$base/repo"
        git config user.email t@t
        git config user.name t
        # Gitignore .loom-managed and .loom/worktrees/ (as real Loom repos
        # do, see this repo's own .gitignore) so the sentinel worktree.sh
        # writes into each worktree doesn't itself show up as an
        # "uncommitted change" and short-circuit the staleness check we're
        # exercising here. ".loom/" alone would NOT be enough: the sentinel
        # lives at the worktree ROOT (e.g. .loom/worktrees/issue-51/.loom-managed),
        # a sibling of ".loom/", not nested under it.
        printf '.loom-managed\n.loom/worktrees/\n' > .gitignore
        git add .gitignore
        git commit -q -m init
        git remote add origin "$base/origin.git"
        git push -q origin main
        mkdir -p .loom/scripts/lib
        cp "$WORKTREE_SH" .loom/scripts/worktree.sh
        if [[ -d "$SCRIPTS_DIR/lib" ]]; then
            cp -R "$SCRIPTS_DIR"/lib/* .loom/scripts/lib/ 2>/dev/null || true
        fi
        chmod +x .loom/scripts/worktree.sh
    )
    echo "$base/repo"
}

# --- Test 1: origin/$BRANCH_NAME ahead (fast-forward case) is preserved ---
echo "Test 1: local at main-parity + origin/<branch> holds a real unmerged FF commit"
REPO=$(make_repo t1)
(
    cd "$REPO"
    WT=".loom/worktrees/issue-51"

    # Create the worktree, add a commit, push it (simulates a builder that
    # pushed real PR work to origin/feature/issue-51).
    ./.loom/scripts/worktree.sh 51 >/dev/null 2>&1
    (
        cd "$WT"
        echo "pr work" > pr-work.txt
        git add pr-work.txt
        git commit -q -m "pr work"
        git push -q -u origin feature/issue-51
    )
    PUSHED_SHA=$(git -C "$WT" rev-parse HEAD)

    # Simulate the local worktree's branch pointer reverting to 0-ahead-of-main
    # parity (the exact symptom reported in #68) while origin/feature/issue-51
    # still holds the pushed commit.
    git -C "$WT" reset --hard origin/main >/dev/null 2>&1

    # Re-invoke worktree.sh for the same issue.
    ./.loom/scripts/worktree.sh 51 >"$TMP_ROOT/t1.out" 2>&1

    # Assert the pushed commit is NOT discarded: local HEAD must still contain it.
    if git -C "$WT" cat-file -e "$PUSHED_SHA" 2>/dev/null && \
       [[ "$(git -C "$WT" rev-parse HEAD)" == "$PUSHED_SHA" ]]; then
        echo "PRESERVED" > "$TMP_ROOT/t1.result"
    else
        echo "DISCARDED" > "$TMP_ROOT/t1.result"
    fi
)
if [[ "$(cat "$TMP_ROOT/t1.result" 2>/dev/null)" == "PRESERVED" ]]; then
    pass "pushed origin/feature/issue-51 commit is preserved (fast-forwarded), not silently discarded"
else
    fail "pushed origin/feature/issue-51 commit was DISCARDED by re-invoke (see $TMP_ROOT/t1.out)"
fi
# The installed helper reports the stale reset by its target rather than
# saying "fast-forward"; the target being the pushed branch is what keeps
# the pushed commits visible.
out_has "$TMP_ROOT/t1.out" 'Stale worktree reset to origin/feature/issue-51([[:space:]]|$)' \
    && pass "re-invoke output names origin/feature/issue-51 as the reset target" \
    || fail "re-invoke output does not name the pushed branch as the reset target (see $TMP_ROOT/t1.out)"

# --- Test 2: origin/$BRANCH_NAME diverged (non-fast-forward) -> warn, leave as-is ---
echo ""
echo "Test 2: local diverged from origin/<branch> (not a fast-forward) -> warn, no reset either way"
REPO=$(make_repo t2)
(
    cd "$REPO"
    WT=".loom/worktrees/issue-52"

    ./.loom/scripts/worktree.sh 52 >/dev/null 2>&1
    (
        cd "$WT"
        echo "v1" > pr-work.txt
        git add pr-work.txt
        git commit -q -m "v1"
        git push -q -u origin feature/issue-52
    )
    # Advance origin/main independently with an unrelated commit, so main's
    # new tip is NOT an ancestor of the (older-base) feature branch. Resetting
    # the local worktree to this new origin/main tip therefore makes local
    # HEAD genuinely non-fast-forward-able into origin/feature/issue-52 (a
    # true divergence — an amend-only rewrite wouldn't do this, since HEAD
    # would still trivially be an ancestor of the amended commit's unchanged
    # parent).
    echo "unrelated main work" > main-only.txt
    git add main-only.txt
    git commit -q -m "unrelated main-only commit"
    git push -q origin main
    # Now roll local worktree HEAD to this new, diverged main tip.
    (cd "$WT" && git fetch -q origin main && git reset --hard origin/main)
    LOCAL_SHA_BEFORE=$(git -C "$WT" rev-parse HEAD)

    ./.loom/scripts/worktree.sh 52 >"$TMP_ROOT/t2.out" 2>&1

    LOCAL_SHA_AFTER=$(git -C "$WT" rev-parse HEAD)
    if [[ "$LOCAL_SHA_AFTER" == "$LOCAL_SHA_BEFORE" ]]; then
        echo "UNCHANGED" > "$TMP_ROOT/t2.result"
    else
        echo "CHANGED" > "$TMP_ROOT/t2.result"
    fi
)
if [[ "$(cat "$TMP_ROOT/t2.result" 2>/dev/null)" == "UNCHANGED" ]]; then
    pass "diverged (non-FF) origin/<branch> is not silently reset over — worktree left as-is"
else
    fail "diverged (non-FF) origin/<branch> case unexpectedly changed local HEAD (see $TMP_ROOT/t2.out)"
fi
# The installed helper has no "diverged" wording: it reports the branch as
# ahead of and behind the pushed tip and preserves the worktree.
out_has "$TMP_ROOT/t2.out" -i 'preserving existing work' \
    && pass "re-invoke output reports the diverged worktree as preserved" \
    || fail "re-invoke output does not report the diverged worktree as preserved (see $TMP_ROOT/t2.out)"

# --- Test 3: origin/$BRANCH_NAME never pushed -> degrades gracefully to today's behavior ---
echo ""
echo "Test 3: origin/<branch> does not exist (never pushed) -> stale-reset behaves as before, no error"
REPO=$(make_repo t3)
(
    cd "$REPO"
    WT=".loom/worktrees/issue-53"
    ./.loom/scripts/worktree.sh 53 >/dev/null 2>&1
    # Never push feature/issue-53. Worktree is already at main-parity (fresh
    # branch off origin/main), so it's genuinely stale.
    ./.loom/scripts/worktree.sh 53 >"$TMP_ROOT/t3.out" 2>&1
)
if [[ $? -eq 0 ]] 2>/dev/null; then :; fi
out_has "$TMP_ROOT/t3.out" 'Stale worktree reset to (origin/)?main([[:space:]]|$)' \
    && pass "never-pushed branch: re-invoke still takes the ordinary stale-reset path (no error)" \
    || fail "never-pushed branch: re-invoke did not take the stale-reset path (see $TMP_ROOT/t3.out)"
out_has "$TMP_ROOT/t3.out" -i 'fatal|error' \
    && fail "never-pushed branch: unexpected error/fatal in output (see $TMP_ROOT/t3.out)" \
    || pass "never-pushed branch: no error from the best-effort origin/<branch> fetch"

# --- Summary ---
echo ""
echo "Tests run: $TESTS_RUN, Passed: $TESTS_PASSED, Failed: $TESTS_FAILED"
[[ $TESTS_FAILED -eq 0 ]] || exit 1
