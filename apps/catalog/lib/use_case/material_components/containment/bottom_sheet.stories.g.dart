// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'bottom_sheet.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<BottomSheetPreview, StoryArgs<BottomSheetPreview>>;
typedef _Scenario = BottomSheetPreviewScenario;
typedef _Defaults = BottomSheetPreviewDefaults;
typedef _Story = BottomSheetPreviewStory;
typedef _Args = BottomSheetPreviewArgs;
final BottomSheetPreviewComponent =
    Component<BottomSheetPreview, StoryArgs<BottomSheetPreview>>(
      name: component.name ?? 'BottomSheetPreview',
      path: component.path ?? 'use_case/material_components/containment',
      docsBuilder: component.docsBuilder,
      docComment: r'''BottomSheet
https://api.flutter.dev/flutter/material/BottomSheet-class.html''',
      stories: [$BottomSheet..$generatedName = 'BottomSheet'],
    );
typedef BottomSheetPreviewScenario =
    Scenario<BottomSheetPreview, BottomSheetPreviewArgs>;
typedef BottomSheetPreviewDefaults =
    Defaults<BottomSheetPreview, BottomSheetPreviewArgs>;

class BottomSheetPreviewStory
    extends Story<BottomSheetPreview, BottomSheetPreviewArgs> {
  BottomSheetPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    BottomSheetPreviewArgs? args,
    StoryWidgetBuilder<BottomSheetPreview, BottomSheetPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? BottomSheetPreviewArgs(),
         builder:
             builder ?? (context, args) => BottomSheetPreview(key: args.key),
       );
}

class BottomSheetPreviewArgs extends StoryArgs<BottomSheetPreview> {
  BottomSheetPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  BottomSheetPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
