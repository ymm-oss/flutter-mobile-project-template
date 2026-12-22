// talker_flutter が使う Material に合わせるため。
// ignore: deprecated_member_use
import 'package:flutter/material.dart' as legacy;
import 'package:material_ui/material_ui.dart';

/// `package:flutter/material.dart` を使う talker_flutter を、`material_ui` の
/// アプリで動かすための橋渡し。
///
/// Talker はボトムシートや画面を Navigator に積むため、Navigator より上
/// （`MaterialApp.builder`）に置く。
///
/// talker_flutter が `material_ui` に移ったら消す。
/// https://github.com/Frezyx/talker/issues/514
class TalkerCompatibilityBridge extends StatelessWidget {
  const new({required this.child, super.key});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    // 移行中のつなぎとして非推奨で公開されているため。
    // ignore: deprecated_member_use
    return MaterialUiCompatibilityBridge(
      // ブリッジは ScaffoldMessenger を橋渡ししない。
      child: legacy.ScaffoldMessenger(child: child),
    );
  }
}
