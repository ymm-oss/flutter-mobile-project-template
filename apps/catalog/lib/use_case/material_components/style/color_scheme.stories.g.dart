// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'color_scheme.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<ColorSchemePreview, StoryArgs<ColorSchemePreview>>;
typedef _Scenario = ColorSchemePreviewScenario;
typedef _Defaults = ColorSchemePreviewDefaults;
typedef _Story = ColorSchemePreviewStory;
typedef _Args = ColorSchemePreviewArgs;
final ColorSchemePreviewComponent =
    Component<ColorSchemePreview, StoryArgs<ColorSchemePreview>>(
      name: component.name ?? 'ColorSchemePreview',
      path: component.path ?? 'use_case/material_components/style',
      docsBuilder: component.docsBuilder,
      docComment: null,
      stories: [$Default..$generatedName = 'Default'],
    );
typedef ColorSchemePreviewScenario =
    Scenario<ColorSchemePreview, ColorSchemePreviewArgs>;
typedef ColorSchemePreviewDefaults =
    Defaults<ColorSchemePreview, ColorSchemePreviewArgs>;

class ColorSchemePreviewStory
    extends Story<ColorSchemePreview, ColorSchemePreviewArgs> {
  ColorSchemePreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    ColorSchemePreviewArgs? args,
    StoryWidgetBuilder<ColorSchemePreview, ColorSchemePreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? ColorSchemePreviewArgs(),
         builder:
             builder ?? (context, args) => ColorSchemePreview(key: args.key),
       );
}

class ColorSchemePreviewArgs extends StoryArgs<ColorSchemePreview> {
  ColorSchemePreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  ColorSchemePreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
