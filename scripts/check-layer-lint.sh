#!/usr/bin/env bash
#
# layers.yaml と docs/ARCHITECTURE.md のレイヤー図の一致、および
# layer_lint と riverpod_lint の analyzer plugin が、ルートの analysis_options.yaml で
# どちらも無効化されずに動作していることを確認する。
#
# Usage: scripts/check-layer-lint.sh

set -euo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "Checking architecture diagram matches layers.yaml..."
(
  cd "$root_dir/tools/layer_lint"
  dart run bin/generate_diagram.dart --check --config ../../layers.yaml --output ../../docs/ARCHITECTURE.md
)

tmp_target_name="__layer_lint_smoke_target_$$.dart"
tmp_target="$root_dir/packages/infrastructure/lib/$tmp_target_name"
tmp_file="$root_dir/apps/app/lib/presentation/__layer_lint_smoke_check_$$.dart"
for path in "$tmp_target" "$tmp_file"; do
  if [ -e "$path" ]; then
    echo "error: temporary smoke check file already exists: $path" >&2
    exit 1
  fi
done

cleanup() {
  rm -f "$tmp_file" "$tmp_target"
}
trap cleanup EXIT

cat <<'EOF' >"$tmp_target"
/// layer_lint のスモーク検証用のダミーファイル。
EOF

cat <<EOF >"$tmp_file"
// ignore_for_file: unused_import

import 'package:flutter/widgets.dart';
import 'package:internal_infrastructure/$tmp_target_name';

/// riverpod_lint の missing_provider_scope を出すための、スモーク検証用の関数。
void layerLintSmokeCheckRunApp() => runApp(const SizedBox());
EOF

echo "Checking layer_lint analyzer plugin is active..."
set +e
analyze_output="$(cd "$root_dir" && dart analyze --fatal-infos "$tmp_file" 2>&1)"
analyze_status=$?
set -e

if grep -qF "An error occurred while executing an analyzer plugin" <<<"$analyze_output"; then
  echo "error: analyzer plugin crashed during dart analyze:" >&2
  echo "$analyze_output" >&2
  exit 1
fi

if [ "$analyze_status" -eq 0 ]; then
  echo "error: dart analyze succeeded despite a forbidden layer import." >&2
  echo "layer_lint プラグインが無効化されている可能性があります（SDK 更新時の analysis_server_plugin バージョン不一致など）。" >&2
  echo "$analyze_output" >&2
  exit 1
fi

if ! grep -Eq 'error[[:space:]]+-.*-[[:space:]]+layer_import([[:space:]]|$)' <<<"$analyze_output"; then
  echo "error: expected layer_import error was not reported by dart analyze:" >&2
  echo "$analyze_output" >&2
  exit 1
fi

if ! grep -Eq -- '-[[:space:]]+missing_provider_scope([[:space:]]|$)' <<<"$analyze_output"; then
  echo "error: expected riverpod_lint missing_provider_scope was not reported by dart analyze:" >&2
  echo "riverpod_lint と layer_lint の依存が衝突し、riverpod_lint が無効化されている可能性があります。" >&2
  echo "$analyze_output" >&2
  exit 1
fi

echo "OK: architecture diagram is up to date and layer_lint / riverpod_lint plugins are active."
