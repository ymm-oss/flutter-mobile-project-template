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

# layers.yaml の allow 構成に依存しないよう、どのレイヤーにも登録されていない
# 固定名の一時ファイルを 1 つ作り、未登録エラー（layer_import）と
# riverpod_lint の missing_provider_scope の両方が出ることを検証する。
# 固定名にすることで、異常終了で残った場合も次の実行で確実に検知できる。
tmp_file="$root_dir/apps/app/lib/__layer_lint_smoke_check.dart"
if [ -e "$tmp_file" ]; then
  echo "error: temporary smoke check file already exists: $tmp_file" >&2
  exit 1
fi

cleanup() {
  rm -f "$tmp_file"
}
trap cleanup EXIT

cat <<'EOF' >"$tmp_file"
import 'package:flutter/widgets.dart';

/// layer_lint の未登録エラーと riverpod_lint の missing_provider_scope を出すための、スモーク検証用の関数。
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
  echo "error: dart analyze succeeded despite an unregistered layer file." >&2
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
