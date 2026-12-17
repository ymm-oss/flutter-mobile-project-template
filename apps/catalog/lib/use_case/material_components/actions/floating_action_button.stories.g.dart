// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'floating_action_button.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<
      FloatingActionButtonPreview,
      StoryArgs<FloatingActionButtonPreview>
    >;
typedef _Scenario = FloatingActionButtonPreviewScenario;
typedef _Defaults = FloatingActionButtonPreviewDefaults;
typedef _Story = FloatingActionButtonPreviewStory;
typedef _Args = FloatingActionButtonPreviewArgs;
final FloatingActionButtonPreviewComponent =
    Component<
      FloatingActionButtonPreview,
      StoryArgs<FloatingActionButtonPreview>
    >(
      name: component.name ?? 'FloatingActionButtonPreview',
      path: component.path ?? 'use_case/material_components/actions',
      docsBuilder: component.docsBuilder,
      docComment: r'''FloatingActionButton
https://api.flutter.dev/flutter/material/FloatingActionButton-class.html''',
      stories: [$FloatingActionButton..$generatedName = 'FloatingActionButton'],
    );
typedef FloatingActionButtonPreviewScenario =
    Scenario<FloatingActionButtonPreview, FloatingActionButtonPreviewArgs>;
typedef FloatingActionButtonPreviewDefaults =
    Defaults<FloatingActionButtonPreview, FloatingActionButtonPreviewArgs>;

class FloatingActionButtonPreviewStory
    extends
        Story<FloatingActionButtonPreview, FloatingActionButtonPreviewArgs> {
  FloatingActionButtonPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    FloatingActionButtonPreviewArgs? args,
    StoryWidgetBuilder<
      FloatingActionButtonPreview,
      FloatingActionButtonPreviewArgs
    >?
    builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? FloatingActionButtonPreviewArgs(),
         builder:
             builder ??
             (context, args) => FloatingActionButtonPreview(key: args.key),
       );
}

class FloatingActionButtonPreviewArgs
    extends StoryArgs<FloatingActionButtonPreview> {
  FloatingActionButtonPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  FloatingActionButtonPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
