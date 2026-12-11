// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'segmented_button.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<SegmentedButtonPreview, StoryArgs<SegmentedButtonPreview>>;
typedef _Scenario = SegmentedButtonPreviewScenario;
typedef _Defaults = SegmentedButtonPreviewDefaults;
typedef _Story = SegmentedButtonPreviewStory;
typedef _Args = SegmentedButtonPreviewArgs;
final SegmentedButtonPreviewComponent =
    Component<SegmentedButtonPreview, StoryArgs<SegmentedButtonPreview>>(
      name: component.name ?? 'SegmentedButtonPreview',
      path: component.path ?? 'use_case/material_components/actions',
      docsBuilder: component.docsBuilder,
      docComment: r'''SegmentedButton
https://api.flutter.dev/flutter/material/SegmentedButton-class.html''',
      stories: [$SegmentedButton..$generatedName = 'SegmentedButton'],
    );
typedef SegmentedButtonPreviewScenario =
    Scenario<SegmentedButtonPreview, SegmentedButtonPreviewArgs>;
typedef SegmentedButtonPreviewDefaults =
    Defaults<SegmentedButtonPreview, SegmentedButtonPreviewArgs>;

class SegmentedButtonPreviewStory
    extends Story<SegmentedButtonPreview, SegmentedButtonPreviewArgs> {
  SegmentedButtonPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    SegmentedButtonPreviewArgs? args,
    StoryWidgetBuilder<SegmentedButtonPreview, SegmentedButtonPreviewArgs>?
    builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? SegmentedButtonPreviewArgs(),
         builder:
             builder ??
             (context, args) => SegmentedButtonPreview(key: args.key),
       );
}

class SegmentedButtonPreviewArgs extends StoryArgs<SegmentedButtonPreview> {
  SegmentedButtonPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  SegmentedButtonPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
