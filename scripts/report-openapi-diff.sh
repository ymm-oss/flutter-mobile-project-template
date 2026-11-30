#!/usr/bin/env bash
#
# 2 つのディレクトリの openapi/<api_name>/openapi.yaml を oasdiff で比べ、変更を Markdown で出力する。
# CI が PR にコメントする本文に使う。どの API にも変更がなければ、何も出力しない。
#
# oasdiff は openapi/mise.toml で固定した版を使う。
# 壊れる変更があっても、終了コードは 0 にする。
# head_dir の仕様書を読めないときだけ失敗する。base_dir の仕様書を読めないときは、比べられなかったことを出力して続ける。
# base_dir の仕様書で失敗させると、それを直す PR もマージできなくなるため。
#
# Usage: scripts/report-openapi-diff.sh <base_dir> <head_dir> [commit]
#   base_dir: 比べる元（ベースブランチを展開したディレクトリ）
#   head_dir: 比べる先（PR を展開したディレクトリ）
#   commit:   比べた PR のコミット。本文に載せる

set -euo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# oasdiff は openapi の下で実行するため、絶対パスにする
base_dir="$(cd "$1" && pwd)"
head_dir="$(cd "$2" && pwd)"
commit="${3:-}"

# mise exec はほかの足りないツール（Java など）も入れようとするため、入れてある oasdiff の場所を直接使う
if ! oasdiff_bin="$(mise -C "$root_dir/openapi" which oasdiff)"; then
  echo "error: oasdiff が見つかりません。mise -C openapi install を実行してください。" >&2
  exit 1
fi

oasdiff() {
  # .oasdiff.yaml などの設定で、比べた結果を oasdiff.com に上げる設定（open）を有効にさせない
  "$oasdiff_bin" "$@" --open=false
}

# どちらかにある API の名前を並べる
api_names() {
  for dir in "$base_dir" "$head_dir"; do
    for spec in "$dir"/openapi/*/openapi.yaml; do
      if [ -f "$spec" ]; then
        basename "$(dirname "$spec")"
      fi
    done
  done | sort -u
}

# oasdiff の JSON（level が 3 なら ERR、2 なら WARN、1 なら INFO）を、件数と表にする
to_markdown() {
  jq -r '
    def level_label: if . == 3 then ":x: 壊れる" elif . == 2 then ":warning: 要確認" else "互換あり" end;
    def cell: gsub("\r?\n"; " ") | gsub("\\|"; "\\|");
    (map(select(.level == 3)) | length) as $err
    | (map(select(.level == 2)) | length) as $warn
    | (map(select(.level == 1)) | length) as $info
    | "壊れる変更 \($err) 件、要確認 \($warn) 件、互換のある変更 \($info) 件",
      "",
      "| 区分 | API | 変更 |",
      "| --- | --- | --- |",
      (sort_by(-.level, .path // "", .operation // "")[]
        | "| \(.level | level_label) | \(if .path then "`\(.operation // "") \(.path)`" else "`\(.section // "")`" end) | \(.text | cell) |")
  '
}

sections=""
while IFS= read -r name; do
  base_spec="$base_dir/openapi/$name/openapi.yaml"
  head_spec="$head_dir/openapi/$name/openapi.yaml"
  heading="### \`$name\`（\`openapi/$name/openapi.yaml\`）"

  if [ ! -f "$head_spec" ]; then
    sections+="$heading"$'\n\n'":x: API の仕様書が削除されました。"$'\n\n'
    continue
  fi

  # PR の仕様書を読めるかを先に確かめる。同じ仕様書どうしを比べるため、oasdiff のエラーは base と表示する
  if ! oasdiff changelog "$head_spec" "$head_spec" --format json > /dev/null; then
    echo "error: PR の openapi/$name/openapi.yaml を読めません。" >&2
    exit 1
  fi

  if [ ! -f "$base_spec" ]; then
    sections+="$heading"$'\n\n'"新しく追加された API です。"$'\n\n'
    continue
  fi

  # ここで失敗するのは、ベースブランチの仕様書を読めないとき。エラーはジョブのログに出す
  if ! changes="$(oasdiff changelog "$base_spec" "$head_spec" --format json)"; then
    echo "warning: ベースブランチの openapi/$name/openapi.yaml を読めないため、比べませんでした。" >&2
    sections+="$heading"$'\n\n'":warning: ベースブランチの仕様書を読めないため、比べられませんでした。理由はジョブのログを見てください。"$'\n\n'
    continue
  fi
  if [ "$(jq 'length' <<< "$changes")" -eq 0 ]; then
    continue
  fi
  sections+="$heading"$'\n\n'"$(to_markdown <<< "$changes")"$'\n\n'
done < <(api_names)

if [ -z "$sections" ]; then
  exit 0
fi

compared=""
if [ -n "$commit" ]; then
  compared="（比べたコミット: ${commit}）"
fi

cat << EOF
## OpenAPI の仕様書の変更

この PR の仕様書を、ベースブランチの仕様書と [oasdiff](https://github.com/oasdiff/oasdiff) で比べた結果です${compared}。

- 壊れる: 公開済みのアプリ（古いバージョンを含む）が変更後の API とやりとりできなくなる変更です。
- 要確認: 仕様書だけでは壊れるかどうかを判断できない変更です。

壊れる変更があっても、CI は失敗しません。API の開発者と、古いバージョンのアプリへの影響や、API を出す時期を確かめてください。

$sections
EOF
