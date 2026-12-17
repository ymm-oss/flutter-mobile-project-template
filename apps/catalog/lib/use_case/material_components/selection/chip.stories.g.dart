// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'chip.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<ChipPreview, StoryArgs<ChipPreview>>;
typedef _Scenario = ChipPreviewScenario;
typedef _Defaults = ChipPreviewDefaults;
typedef _Story = ChipPreviewStory;
typedef _Args = ChipPreviewArgs;
final ChipPreviewComponent = Component<ChipPreview, StoryArgs<ChipPreview>>(
  name: component.name ?? 'ChipPreview',
  path: component.path ?? 'use_case/material_components/selection',
  docsBuilder: component.docsBuilder,
  docComment: null,
  stories: [$Chip..$generatedName = 'Chip'],
);
typedef ChipPreviewScenario = Scenario<ChipPreview, ChipPreviewArgs>;
typedef ChipPreviewDefaults = Defaults<ChipPreview, ChipPreviewArgs>;

class ChipPreviewStory extends Story<ChipPreview, ChipPreviewArgs> {
  ChipPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    ChipPreviewArgs? args,
    StoryWidgetBuilder<ChipPreview, ChipPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? ChipPreviewArgs(),
         builder: builder ?? (context, args) => ChipPreview(key: args.key),
       );
}

class ChipPreviewArgs extends StoryArgs<ChipPreview> {
  ChipPreviewArgs({Arg<Key?>? key}) : this.keyArg = $initArg('key', key, null);

  ChipPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
