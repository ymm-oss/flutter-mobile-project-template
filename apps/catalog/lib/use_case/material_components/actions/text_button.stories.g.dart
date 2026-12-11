// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'text_button.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<TextButtonPreview, StoryArgs<TextButtonPreview>>;
typedef _Scenario = TextButtonPreviewScenario;
typedef _Defaults = TextButtonPreviewDefaults;
typedef _Story = TextButtonPreviewStory;
typedef _Args = TextButtonPreviewArgs;
final TextButtonPreviewComponent =
    Component<TextButtonPreview, StoryArgs<TextButtonPreview>>(
      name: component.name ?? 'TextButtonPreview',
      path: component.path ?? 'use_case/material_components/actions',
      docsBuilder: component.docsBuilder,
      docComment: r'''Common Buttons
https://api.flutter.dev/flutter/material/ButtonStyle-class.html''',
      stories: [$TextButton..$generatedName = 'TextButton'],
    );
typedef TextButtonPreviewScenario =
    Scenario<TextButtonPreview, TextButtonPreviewArgs>;
typedef TextButtonPreviewDefaults =
    Defaults<TextButtonPreview, TextButtonPreviewArgs>;

class TextButtonPreviewStory
    extends Story<TextButtonPreview, TextButtonPreviewArgs> {
  TextButtonPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    TextButtonPreviewArgs? args,
    StoryWidgetBuilder<TextButtonPreview, TextButtonPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? TextButtonPreviewArgs(),
         builder:
             builder ?? (context, args) => TextButtonPreview(key: args.key),
       );
}

class TextButtonPreviewArgs extends StoryArgs<TextButtonPreview> {
  TextButtonPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  TextButtonPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
