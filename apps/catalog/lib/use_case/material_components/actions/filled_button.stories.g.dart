// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'filled_button.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<FilledButtonPreview, StoryArgs<FilledButtonPreview>>;
typedef _Scenario = FilledButtonPreviewScenario;
typedef _Defaults = FilledButtonPreviewDefaults;
typedef _Story = FilledButtonPreviewStory;
typedef _Args = FilledButtonPreviewArgs;
typedef _TonalScenario = FilledButtonPreviewTonalScenario;
typedef _TonalDefaults = FilledButtonPreviewTonalDefaults;
typedef _TonalStory = FilledButtonPreviewTonalStory;
typedef _TonalArgs = FilledButtonPreviewTonalArgs;
final FilledButtonPreviewComponent =
    Component<FilledButtonPreview, StoryArgs<FilledButtonPreview>>(
      name: component.name ?? 'FilledButtonPreview',
      path: component.path ?? 'use_case/material_components/actions',
      docsBuilder: component.docsBuilder,
      docComment: r'''Common Buttons
https://api.flutter.dev/flutter/material/ButtonStyle-class.html''',
      stories: [
        $Default..$generatedName = 'Default',
        $Tonal..$generatedName = 'Tonal',
      ],
    );
typedef FilledButtonPreviewScenario =
    Scenario<FilledButtonPreview, FilledButtonPreviewArgs>;
typedef FilledButtonPreviewDefaults =
    Defaults<FilledButtonPreview, FilledButtonPreviewArgs>;

class FilledButtonPreviewStory
    extends Story<FilledButtonPreview, FilledButtonPreviewArgs> {
  FilledButtonPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    FilledButtonPreviewArgs? args,
    StoryWidgetBuilder<FilledButtonPreview, FilledButtonPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? FilledButtonPreviewArgs(),
         builder:
             builder ?? (context, args) => FilledButtonPreview(key: args.key),
       );
}

class FilledButtonPreviewArgs extends StoryArgs<FilledButtonPreview> {
  FilledButtonPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  FilledButtonPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}

typedef FilledButtonPreviewTonalScenario =
    Scenario<FilledButtonPreview, FilledButtonPreviewTonalArgs>;
typedef FilledButtonPreviewTonalDefaults =
    Defaults<FilledButtonPreview, FilledButtonPreviewTonalArgs>;

class FilledButtonPreviewTonalStory
    extends Story<FilledButtonPreview, FilledButtonPreviewTonalArgs> {
  FilledButtonPreviewTonalStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    FilledButtonPreviewTonalArgs? args,
    StoryWidgetBuilder<FilledButtonPreview, FilledButtonPreviewTonalArgs>?
    builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? FilledButtonPreviewTonalArgs(),
         builder:
             builder ??
             (context, args) => FilledButtonPreview.tonal(key: args.key),
       );
}

class FilledButtonPreviewTonalArgs extends StoryArgs<FilledButtonPreview> {
  FilledButtonPreviewTonalArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  FilledButtonPreviewTonalArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
