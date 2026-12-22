#!/usr/bin/env bash
#
# Claude Code SessionStart hook: tell Claude when the workspace of the session has not
# been bootstrapped yet. It does not run bootstrap itself: bootstrap runs the scripts of
# the checked-out branch, and whether to run them (for example on a pull request under
# review) is for Claude and the user to decide.
#
# The workspace comes from "cwd" in the hook input (JSON on stdin). In the desktop app,
# hooks are read from the main checkout and run at its root even when the session works
# in a git worktree, so neither the current directory nor $CLAUDE_PROJECT_DIR tells
# which workspace the session uses.
#
# Prints nothing when the workspace is ready. Otherwise it prints a notice to stdout and
# still exits 0: Claude Code adds the plain stdout of a SessionStart hook to Claude's
# context only on exit 0, and shows stderr to the user only.

set -uo pipefail

# With CDPATH set, a relative cd can move to another directory, and cd prints
# where it went, which breaks $(cd ... && pwd).
unset CDPATH

input="$(cat)"
root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

# jq is a mise tool of this repository; macOS also ships one.
read_session_dir() {
  if command -v jq >/dev/null 2>&1; then
    jq -r '.cwd // empty'
  elif command -v mise >/dev/null 2>&1; then
    (cd "$root_dir" && mise exec -- jq -r '.cwd // empty')
  fi
}
session_dir="$(printf '%s' "$input" | read_session_dir 2>/dev/null || true)"
# Without jq the input cannot be read. The current directory is right except for
# a worktree session in the desktop app; the mise tasks still guard that case.
[ -n "$session_dir" ] || session_dir="$PWD"

# Only handle a clone or worktree of this repository. The session can be somewhere else,
# for example after it moved to another directory and was resumed.
common_dir() {
  git -C "$1" rev-parse --path-format=absolute --git-common-dir 2>/dev/null
}
[ -d "$session_dir" ] || exit 0
session_common_dir="$(common_dir "$session_dir")" || exit 0
[ "$session_common_dir" = "$(common_dir "$root_dir")" ] || exit 0

workspace_dir="$(git -C "$session_dir" rev-parse --show-toplevel 2>/dev/null)" || exit 0

# The same check as tools/ensure-bootstrap.sh.
missing=()
[ -f "$workspace_dir/.dart_tool/package_config.json" ] || missing+=(".dart_tool/package_config.json")
if [ -f "$workspace_dir/tools/layer_lint/pubspec.yaml" ] &&
  [ ! -f "$workspace_dir/tools/layer_lint/.dart_tool/package_config.json" ]; then
  missing+=("tools/layer_lint/.dart_tool/package_config.json")
fi
[ "${#missing[@]}" -gt 0 ] || exit 0

cat <<EOF
This workspace has not been bootstrapped yet (missing: ${missing[*]}): $workspace_dir
Until it is, Dart may resolve packages from a parent directory, so raw dart commands can pass against the wrong sources.
The mise tasks that analyze, format, generate or test (\`mise run analyze\`, \`mise run test\`, \`mise run check\`, ...) run \`mise run bootstrap\` in this workspace first.
Bootstrap runs the scripts of the checked-out branch. Before you run it or those tasks, tell the user, and on a pull request under review follow the review steps first.
EOF
exit 0
