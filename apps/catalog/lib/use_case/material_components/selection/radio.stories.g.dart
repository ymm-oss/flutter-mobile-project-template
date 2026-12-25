// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'radio.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<RadioPreview, StoryArgs<RadioPreview>>;
typedef _Scenario = RadioPreviewScenario;
typedef _Defaults = RadioPreviewDefaults;
typedef _Story = RadioPreviewStory;
typedef _Args = RadioPreviewArgs;
final RadioPreviewComponent = Component<RadioPreview, StoryArgs<RadioPreview>>(
  name: component.name ?? 'RadioPreview',
  path: component.path ?? 'use_case/material_components/selection',
  docsBuilder: component.docsBuilder,
  docComment: r'''Radio
https://api.flutter.dev/flutter/material/Radio-class.html''',
  stories: [$Radio..$generatedName = 'Radio'],
);
typedef RadioPreviewScenario = Scenario<RadioPreview, RadioPreviewArgs>;
typedef RadioPreviewDefaults = Defaults<RadioPreview, RadioPreviewArgs>;

class RadioPreviewStory extends Story<RadioPreview, RadioPreviewArgs> {
  RadioPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    RadioPreviewArgs? args,
    StoryWidgetBuilder<RadioPreview, RadioPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? RadioPreviewArgs(),
         builder: builder ?? (context, args) => RadioPreview(key: args.key),
       );
}

class RadioPreviewArgs extends StoryArgs<RadioPreview> {
  RadioPreviewArgs({Arg<Key?>? key}) : this.keyArg = $initArg('key', key, null);

  RadioPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
