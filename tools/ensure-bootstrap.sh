#!/usr/bin/env bash
#
# Bootstrap this workspace (the clone or git worktree that contains this script) only
# when it has not been bootstrapped yet. The mise task bootstrap:ensure runs it.
#
# A workspace counts as bootstrapped when it has .dart_tool/package_config.json and,
# when tools/layer_lint/pubspec.yaml exists, tools/layer_lint/.dart_tool/package_config.json.
# Without the root file, Dart looks for one in the parent directories. A git worktree
# under .claude/worktrees/ then resolves packages from the main checkout, so
# analysis and tests pass against the wrong sources instead of failing.
# Without the tools/layer_lint file, analyzing tools/layer_lint fails because it is a
# standalone package outside the pub workspace. A project may remove tools/layer_lint,
# and bootstrap then skips it.
#
# Only the existence of the files is checked. This does not notice that
# pubspec.lock changed after the last bootstrap, or that a bootstrap failed
# after it had created the files.
#
# This also fails when `mise run` was started inside a git work tree nested in this one,
# such as a worktree under .claude/worktrees/. mise reads the mise.toml of the parent
# directories too: when the nested worktree's mise.toml does not define a task, the
# task of this workspace runs here, and its results would be about the wrong sources.
# `mise -C <dir>` is not covered: mise leaves no trace of <dir> for the task, so only
# the directory where `mise run` was started is checked.

set -euo pipefail

# With CDPATH set, a relative cd can move to another directory, and cd prints
# where it went, which breaks $(cd ... && pwd).
unset CDPATH

workspace_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# mise sets MISE_ORIGINAL_CWD to the directory where `mise run` was started.
# Both sides go through git, so symlinks in the paths do not matter.
# When either side cannot be resolved, the check is skipped.
caller_dir="${MISE_ORIGINAL_CWD:-}"
if [ -n "$caller_dir" ] && [ -d "$caller_dir" ]; then
  caller_workspace="$(git -C "$caller_dir" rev-parse --show-toplevel 2>/dev/null || true)"
  this_workspace="$(git -C "$workspace_dir" rev-parse --show-toplevel 2>/dev/null || true)"
  # Only a work tree nested in this one makes mise fall back to this mise.toml.
  # A caller elsewhere (for example `mise -C` from another repository) is fine.
  if [ -n "$caller_workspace" ] && [ -n "$this_workspace" ] &&
    [[ "$caller_workspace" == "$this_workspace"/* ]]; then
    {
      echo "This mise task was started in $caller_workspace, but it runs in $this_workspace."
      echo "The mise.toml in $caller_workspace probably does not define the task, so mise took it from the parent directory."
      echo "Its results would be about $this_workspace, not about $caller_workspace."
      echo "Run the task on a branch whose mise.toml defines it, for example after merging main into the branch."
    } >&2
    exit 1
  fi
fi

package_config="$workspace_dir/.dart_tool/package_config.json"
layer_lint_package_config="$workspace_dir/tools/layer_lint/.dart_tool/package_config.json"
has_layer_lint=false
[ -f "$workspace_dir/tools/layer_lint/pubspec.yaml" ] && has_layer_lint=true

missing=()
[ -f "$package_config" ] || missing+=(".dart_tool/package_config.json")
if [ "$has_layer_lint" = true ] && [ ! -f "$layer_lint_package_config" ]; then
  missing+=("tools/layer_lint/.dart_tool/package_config.json")
fi

if [ "${#missing[@]}" -eq 0 ]; then
  exit 0
fi

echo "Not bootstrapped yet: $workspace_dir" >&2
echo "Running bootstrap there first (missing: ${missing[*]})." >&2

# mise does not put itself on PATH for its tasks, so when it was started by its full
# path, look in the usual places too.
mise_bin="$(command -v mise || true)"
if [ -z "$mise_bin" ]; then
  for candidate in "$HOME/.local/bin/mise" /opt/homebrew/bin/mise /usr/local/bin/mise; do
    if [ -x "$candidate" ]; then
      mise_bin="$candidate"
      # bootstrap.sh looks for mise on PATH and skips `mise install` without it.
      # Append, so that nothing already on PATH is hidden.
      PATH="$PATH:$(dirname "$candidate")"
      break
    fi
  done
fi
if [ -z "$mise_bin" ]; then
  echo "mise was not found, so bootstrap could not run. See https://mise.jdx.dev/getting-started.html" >&2
  exit 1
fi

# Output goes to stderr, so stdout stays empty for callers that read it.
(cd "$workspace_dir" && "$mise_bin" run bootstrap) >&2

# bootstrap skips steps whose tools are missing and can still exit 0, so check the result.
still_missing=()
[ -f "$package_config" ] || still_missing+=("$package_config")
if [ "$has_layer_lint" = true ] && [ ! -f "$layer_lint_package_config" ]; then
  still_missing+=("$layer_lint_package_config")
fi
if [ "${#still_missing[@]}" -gt 0 ]; then
  echo "bootstrap finished, but still missing: ${still_missing[*]}" >&2
  exit 1
fi
