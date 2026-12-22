#!/usr/bin/env bash
#
# layers.yaml と docs/ARCHITECTURE.md のレイヤー図の一致、および
# layer_lint の analyzer plugin が、ルートの analysis_options.yaml で無効化されずに動作していることを確認する。
# analysis_options.yaml の plugins に riverpod_lint があるときは、riverpod_lint の動作も確認する。
#
# Usage: scripts/check-layer-lint.sh

set -euo pipefail

# CDPATH が設定されていると、相対パスの cd が別のディレクトリへ移動したり
# 移動先を標準出力に出したりして $(cd ... && pwd) が壊れる。
unset CDPATH

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# パスはすべてリポジトリのルートからの相対パス。
layers_config="layers.yaml"
architecture_doc="docs/ARCHITECTURE.md"
analysis_options="analysis_options.yaml"
# スモーク検証の一時ファイルを置くパッケージ。flutter と、riverpod_lint を使うなら flutter_riverpod に依存していること。
smoke_package_dir="apps/app"

echo "Checking architecture diagram matches $layers_config..."
if ! (
  cd "$root_dir/tools/layer_lint" &&
    dart run layer_lint:generate_diagram --check \
      --config "../../$layers_config" \
      --output "../../$architecture_doc"
); then
  echo "$architecture_doc のレイヤー図を再生成するには mise run gen を実行してください。" >&2
  exit 1
fi

# analysis_options.yaml の plugins に riverpod_lint があるか（コメントアウトされた行は数えない）。
riverpod_lint_enabled() {
  awk '
    /^[^[:space:]#]/ { in_plugins = ($0 ~ /^plugins:[[:space:]]*(#.*)?$/); next }
    in_plugins && /^[[:space:]]+riverpod_lint:/ { found = 1 }
    END { exit !found }
  ' "$root_dir/$analysis_options"
}

# layer_lint は解析するファイルから親ディレクトリをたどり、最も近い layers.yaml を使う。
# そこで、検証専用の最小の layers.yaml を一時ディレクトリに置き、どのレイヤーにも登録されていない
# 一時ファイルの未登録エラー（layer_import）を検証する。ルートの layers.yaml の内容には左右されない。
# 固定名にすることで、異常終了で残った場合も次の実行で確実に検知できる。
tmp_dir="$root_dir/$smoke_package_dir/lib/__layer_lint_smoke_check"
tmp_file="$tmp_dir/smoke_check.dart"
if ! mkdir "$tmp_dir" 2>/dev/null; then
  if [ -e "$tmp_dir" ] || [ -L "$tmp_dir" ]; then
    echo "error: temporary smoke check directory already exists: $tmp_dir" >&2
  else
    echo "error: failed to create temporary smoke check directory: $tmp_dir" >&2
  fi
  exit 1
fi

cleanup() {
  rm -rf -- "$tmp_dir"
}
trap cleanup EXIT

# 解析するファイルのパッケージとは別のパッケージだけを登録し、一時ファイルを未登録にする。
cat <<'EOF' >"$tmp_dir/layers.yaml"
layers:
  - id: layer_lint_smoke_check
    match: ["package:layer_lint_smoke_check/"]
    kind: package
    diagram: false
EOF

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

if ! grep -Eq 'error[[:space:]]+-.*登録されていません.*-[[:space:]]+layer_import([[:space:]]|$)' <<<"$analyze_output"; then
  echo "error: expected unregistered layer_import error was not reported by dart analyze:" >&2
  echo "$analyze_output" >&2
  exit 1
fi

if riverpod_lint_enabled; then
  echo "Checking riverpod_lint analyzer plugin is active..."
  if ! grep -Eq -- '-[[:space:]]+missing_provider_scope([[:space:]]|$)' <<<"$analyze_output"; then
    echo "error: expected riverpod_lint missing_provider_scope was not reported by dart analyze:" >&2
    echo "riverpod_lint と layer_lint の依存が衝突し、riverpod_lint が無効化されている可能性があります。" >&2
    echo "$analyze_output" >&2
    exit 1
  fi
  echo "OK: architecture diagram is up to date and layer_lint / riverpod_lint plugins are active."
else
  echo "Skipped riverpod_lint check: riverpod_lint is not in the plugins of $analysis_options."
  echo "OK: architecture diagram is up to date and layer_lint plugin is active."
fi
