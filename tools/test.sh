#!/usr/bin/env bash
#
# Run the tests of all packages, or only the given test files or directories.
#
# Usage: tools/test.sh [path...]
#   path: a test file, a directory of tests, or a package directory.
#         Relative paths are resolved from the repository root.
#
# With MISE_TASK_OUTPUT=summary, which AI agents set, only failed tests are printed.

set -uo pipefail

# With CDPATH set, cd prints the directory it moved to, which breaks $(cd ... && pwd).
unset CDPATH

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root_dir" || exit 1

# mise holds a task's output back in this style and prints it only when the task fails.
# An agent reads every line of it, so leave out the tests that passed.
runner_args=()
if [ "${MISE_TASK_OUTPUT:-}" = "summary" ]; then
  runner_args=(--reporter failures-only)
fi

status=0

# Let melos choose the packages and the runner, so its packageFilters stay the only source.
# The test script is made of steps, which ignore --scope and the arguments, so call each step.
# Run all steps even when an earlier one fails, so one run shows all the failures.
if [ $# -eq 0 ]; then
  for script in test:flutter test:dart; do
    # ${array[@]+...} keeps bash 3.2 (macOS) from failing on an empty array under set -u.
    dart run melos run "$script" --no-select ${runner_args[@]+-- "${runner_args[@]}"} || status=1
  done
  if [ -f tools/layer_lint/pubspec.yaml ]; then
    (cd tools/layer_lint && dart test ${runner_args[@]+"${runner_args[@]}"}) || status=1
  fi
  exit "$status"
fi

output_file="$(mktemp)"
trap 'rm -f "$output_file"' EXIT

for target in "$@"; do
  if [ ! -e "$target" ]; then
    echo "Not found: $target (paths are resolved from the repository root)" >&2
    exit 1
  fi

  if [ -d "$target" ]; then
    target_path="$(cd "$target" && pwd)"
  else
    target_path="$(cd "$(dirname "$target")" && pwd)/$(basename "$target")"
  fi

  # The package is the nearest directory with a pubspec.yaml.
  package_dir="$target_path"
  [ -d "$package_dir" ] || package_dir="$(dirname "$package_dir")"
  while [ ! -f "$package_dir/pubspec.yaml" ] && [ "$package_dir" != "/" ]; do
    package_dir="$(dirname "$package_dir")"
  done
  # -ef compares the directories themselves, so another spelling of the root is caught too.
  if [ "$package_dir" -ef "$root_dir" ] || [ ! -f "$package_dir/pubspec.yaml" ]; then
    echo "Not inside a package: $target (pass a path under apps/, packages/, samples/ or tools/, or no path to test all packages)" >&2
    exit 1
  fi

  # Empty when the target is the package directory itself: run all its tests.
  test_path="${target_path#"$package_dir"}"
  test_path="${test_path#/}"

  # Anything else makes the test runner fail with an unclear error, or run more than asked.
  case "$test_path" in
    '' | test | test/*_test.dart) ;;
    *)
      if [ ! -d "$target_path" ] || [ "${test_path#test/}" = "$test_path" ]; then
        echo "Not a test: $target (pass a *_test.dart file, a directory under test/ or a package directory)" >&2
        exit 1
      fi
      ;;
  esac

  # tools/layer_lint is a standalone Dart package outside the pub workspace.
  if [ "$package_dir" -ef "$root_dir/tools/layer_lint" ]; then
    (cd "$package_dir" && dart test ${runner_args[@]+"${runner_args[@]}"} ${test_path:+"$test_path"}) || status=1
    continue
  fi

  package_name="$(sed -n 's/^name: *//p' "$package_dir/pubspec.yaml")"
  script_args=(${runner_args[@]+"${runner_args[@]}"} ${test_path:+"$test_path"})

  # A package matches the filters of at most one of the two steps. For a step that does not
  # match, melos 8.10.0 prints NoPackageFoundScriptException with its usage (about 110 lines)
  # and exits 0. Hold the output of each step back to drop that, and to tell whether any ran.
  ran=false
  for script in test:flutter test:dart; do
    script_status=0
    dart run melos run "$script" --no-select --scope="$package_name" \
      ${script_args[@]+-- "${script_args[@]}"} >"$output_file" 2>&1 || script_status=$?
    if [ "$script_status" -eq 0 ] && grep -q 'NoPackageFoundScriptException' "$output_file"; then
      continue
    fi
    ran=true
    cat "$output_file"
    [ "$script_status" -eq 0 ] || status=1
  done

  if [ "$ran" = false ]; then
    if [ -n "$test_path" ]; then
      # A named test that did not run must not pass, or a failing test would go unnoticed.
      echo "No tests were run: $target (the packageFilters of test:flutter and test:dart in pubspec.yaml exclude $package_name)" >&2
      status=1
    else
      # A package directory runs nothing, as when testing all packages.
      echo "No tests to run: $target (the packageFilters of test:flutter and test:dart in pubspec.yaml exclude $package_name)"
    fi
  fi
done

exit "$status"
