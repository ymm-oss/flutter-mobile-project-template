// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'switch.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<SwitchPreview, StoryArgs<SwitchPreview>>;
typedef _Scenario = SwitchPreviewScenario;
typedef _Defaults = SwitchPreviewDefaults;
typedef _Story = SwitchPreviewStory;
typedef _Args = SwitchPreviewArgs;
typedef _AdaptiveScenario = SwitchPreviewAdaptiveScenario;
typedef _AdaptiveDefaults = SwitchPreviewAdaptiveDefaults;
typedef _AdaptiveStory = SwitchPreviewAdaptiveStory;
typedef _AdaptiveArgs = SwitchPreviewAdaptiveArgs;
final SwitchPreviewComponent =
    Component<SwitchPreview, StoryArgs<SwitchPreview>>(
      name: component.name ?? 'SwitchPreview',
      path: component.path ?? 'use_case/material_components/selection',
      docsBuilder: component.docsBuilder,
      docComment: r'''Switch
https://api.flutter.dev/flutter/material/Switch-class.html''',
      stories: [
        $Default..$generatedName = 'Default',
        $Adaptive..$generatedName = 'Adaptive',
      ],
    );
typedef SwitchPreviewScenario = Scenario<SwitchPreview, SwitchPreviewArgs>;
typedef SwitchPreviewDefaults = Defaults<SwitchPreview, SwitchPreviewArgs>;

class SwitchPreviewStory extends Story<SwitchPreview, SwitchPreviewArgs> {
  SwitchPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    SwitchPreviewArgs? args,
    StoryWidgetBuilder<SwitchPreview, SwitchPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? SwitchPreviewArgs(),
         builder: builder ?? (context, args) => SwitchPreview(key: args.key),
       );
}

class SwitchPreviewArgs extends StoryArgs<SwitchPreview> {
  SwitchPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  SwitchPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}

typedef SwitchPreviewAdaptiveScenario =
    Scenario<SwitchPreview, SwitchPreviewAdaptiveArgs>;
typedef SwitchPreviewAdaptiveDefaults =
    Defaults<SwitchPreview, SwitchPreviewAdaptiveArgs>;

class SwitchPreviewAdaptiveStory
    extends Story<SwitchPreview, SwitchPreviewAdaptiveArgs> {
  SwitchPreviewAdaptiveStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    SwitchPreviewAdaptiveArgs? args,
    StoryWidgetBuilder<SwitchPreview, SwitchPreviewAdaptiveArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? SwitchPreviewAdaptiveArgs(),
         builder:
             builder ??
             (context, args) => SwitchPreview.adaptive(key: args.key),
       );
}

class SwitchPreviewAdaptiveArgs extends StoryArgs<SwitchPreview> {
  SwitchPreviewAdaptiveArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  SwitchPreviewAdaptiveArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
