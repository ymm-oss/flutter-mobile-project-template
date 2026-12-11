// flutter_launcher_icons は executables を宣言しておらず、
// ワークスペースの外から `dart run flutter_launcher_icons` で実行できないため、ここから呼ぶ。
// 設定ファイルは作業ディレクトリから探すので、apps/app で実行する。
import 'package:flutter_launcher_icons/main.dart' as icons;

Future<void> main(List<String> args) => icons.createIconsFromArguments(args);
