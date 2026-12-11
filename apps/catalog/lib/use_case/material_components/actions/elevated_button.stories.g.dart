// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'elevated_button.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<ElevatedButtonPreview, StoryArgs<ElevatedButtonPreview>>;
typedef _Scenario = ElevatedButtonPreviewScenario;
typedef _Defaults = ElevatedButtonPreviewDefaults;
typedef _Story = ElevatedButtonPreviewStory;
typedef _Args = ElevatedButtonPreviewArgs;
final ElevatedButtonPreviewComponent =
    Component<ElevatedButtonPreview, StoryArgs<ElevatedButtonPreview>>(
      name: component.name ?? 'ElevatedButtonPreview',
      path: component.path ?? 'use_case/material_components/actions',
      docsBuilder: component.docsBuilder,
      docComment: r'''Common Buttons
https://api.flutter.dev/flutter/material/ButtonStyle-class.html''',
      stories: [$ElevatedButton..$generatedName = 'ElevatedButton'],
    );
typedef ElevatedButtonPreviewScenario =
    Scenario<ElevatedButtonPreview, ElevatedButtonPreviewArgs>;
typedef ElevatedButtonPreviewDefaults =
    Defaults<ElevatedButtonPreview, ElevatedButtonPreviewArgs>;

class ElevatedButtonPreviewStory
    extends Story<ElevatedButtonPreview, ElevatedButtonPreviewArgs> {
  ElevatedButtonPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    ElevatedButtonPreviewArgs? args,
    StoryWidgetBuilder<ElevatedButtonPreview, ElevatedButtonPreviewArgs>?
    builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? ElevatedButtonPreviewArgs(),
         builder:
             builder ?? (context, args) => ElevatedButtonPreview(key: args.key),
       );
}

class ElevatedButtonPreviewArgs extends StoryArgs<ElevatedButtonPreview> {
  ElevatedButtonPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  ElevatedButtonPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
