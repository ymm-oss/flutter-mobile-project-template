// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'outlined_button.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<OutlinedButtonPreview, StoryArgs<OutlinedButtonPreview>>;
typedef _Scenario = OutlinedButtonPreviewScenario;
typedef _Defaults = OutlinedButtonPreviewDefaults;
typedef _Story = OutlinedButtonPreviewStory;
typedef _Args = OutlinedButtonPreviewArgs;
final OutlinedButtonPreviewComponent =
    Component<OutlinedButtonPreview, StoryArgs<OutlinedButtonPreview>>(
      name: component.name ?? 'OutlinedButtonPreview',
      path: component.path ?? 'use_case/material_components/actions',
      docsBuilder: component.docsBuilder,
      docComment: r'''Common Buttons
https://api.flutter.dev/flutter/material/ButtonStyle-class.html''',
      stories: [$OutlinedButton..$generatedName = 'OutlinedButton'],
    );
typedef OutlinedButtonPreviewScenario =
    Scenario<OutlinedButtonPreview, OutlinedButtonPreviewArgs>;
typedef OutlinedButtonPreviewDefaults =
    Defaults<OutlinedButtonPreview, OutlinedButtonPreviewArgs>;

class OutlinedButtonPreviewStory
    extends Story<OutlinedButtonPreview, OutlinedButtonPreviewArgs> {
  OutlinedButtonPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    OutlinedButtonPreviewArgs? args,
    StoryWidgetBuilder<OutlinedButtonPreview, OutlinedButtonPreviewArgs>?
    builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? OutlinedButtonPreviewArgs(),
         builder:
             builder ?? (context, args) => OutlinedButtonPreview(key: args.key),
       );
}

class OutlinedButtonPreviewArgs extends StoryArgs<OutlinedButtonPreview> {
  OutlinedButtonPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  OutlinedButtonPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
