// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'slider.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<SliderPreview, StoryArgs<SliderPreview>>;
typedef _Scenario = SliderPreviewScenario;
typedef _Defaults = SliderPreviewDefaults;
typedef _Story = SliderPreviewStory;
typedef _Args = SliderPreviewArgs;
final SliderPreviewComponent =
    Component<SliderPreview, StoryArgs<SliderPreview>>(
      name: component.name ?? 'SliderPreview',
      path: component.path ?? 'use_case/material_components/selection',
      docsBuilder: component.docsBuilder,
      docComment: r'''Slider
https://api.flutter.dev/flutter/material/Slider-class.html''',
      stories: [$Slider..$generatedName = 'Slider'],
    );
typedef SliderPreviewScenario = Scenario<SliderPreview, SliderPreviewArgs>;
typedef SliderPreviewDefaults = Defaults<SliderPreview, SliderPreviewArgs>;

class SliderPreviewStory extends Story<SliderPreview, SliderPreviewArgs> {
  SliderPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    SliderPreviewArgs? args,
    StoryWidgetBuilder<SliderPreview, SliderPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? SliderPreviewArgs(),
         builder: builder ?? (context, args) => SliderPreview(key: args.key),
       );
}

class SliderPreviewArgs extends StoryArgs<SliderPreview> {
  SliderPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  SliderPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
