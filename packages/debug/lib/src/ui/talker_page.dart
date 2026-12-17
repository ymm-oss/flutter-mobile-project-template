import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';
import 'package:riverpod_annotation/riverpod_annotation.dart';
import 'package:talker_flutter/talker_flutter.dart';

part 'talker_page.g.dart';

@riverpod
Talker talker(Ref ref) => throw UnimplementedError();

class TalkerPage extends ConsumerWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final talker = ref.watch(talkerProvider);

    return Scaffold(
      // talker_flutter は package:flutter/material.dart の Theme と
      // Localizations を読むため、material_ui から橋渡しする。
      // talker_flutter が material_ui に移ったら外す。
      // https://github.com/Frezyx/talker/issues/514
      // ignore: deprecated_member_use
      body: MaterialUiCompatibilityBridge(
        child: TalkerScreen(talker: talker),
      ),
    );
  }
}
