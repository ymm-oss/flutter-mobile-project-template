// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'typography.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<TextThemePreview, StoryArgs<TextThemePreview>>;
typedef _Scenario = TextThemePreviewScenario;
typedef _Defaults = TextThemePreviewDefaults;
typedef _Story = TextThemePreviewStory;
typedef _Args = TextThemePreviewArgs;
final TextThemePreviewComponent =
    Component<TextThemePreview, StoryArgs<TextThemePreview>>(
      name: component.name ?? 'TextThemePreview',
      path: component.path ?? 'use_case/material_components/style',
      docsBuilder: component.docsBuilder,
      docComment: null,
      stories: [$Default..$generatedName = 'Default'],
    );
typedef TextThemePreviewScenario =
    Scenario<TextThemePreview, TextThemePreviewArgs>;
typedef TextThemePreviewDefaults =
    Defaults<TextThemePreview, TextThemePreviewArgs>;

class TextThemePreviewStory
    extends Story<TextThemePreview, TextThemePreviewArgs> {
  TextThemePreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    TextThemePreviewArgs? args,
    StoryWidgetBuilder<TextThemePreview, TextThemePreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? TextThemePreviewArgs(),
         builder: builder ?? (context, args) => TextThemePreview(key: args.key),
       );
}

class TextThemePreviewArgs extends StoryArgs<TextThemePreview> {
  TextThemePreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  TextThemePreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
