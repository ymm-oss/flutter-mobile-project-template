// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'divider.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<DividerPreview, StoryArgs<DividerPreview>>;
typedef _Scenario = DividerPreviewScenario;
typedef _Defaults = DividerPreviewDefaults;
typedef _Story = DividerPreviewStory;
typedef _Args = DividerPreviewArgs;
typedef _VerticalScenario = DividerPreviewVerticalScenario;
typedef _VerticalDefaults = DividerPreviewVerticalDefaults;
typedef _VerticalStory = DividerPreviewVerticalStory;
typedef _VerticalArgs = DividerPreviewVerticalArgs;
final DividerPreviewComponent =
    Component<DividerPreview, StoryArgs<DividerPreview>>(
      name: component.name ?? 'DividerPreview',
      path: component.path ?? 'use_case/material_components/containment',
      docsBuilder: component.docsBuilder,
      docComment: r'''Divider
https://api.flutter.dev/flutter/material/Divider-class.html''',
      stories: [
        $Default..$generatedName = 'Default',
        $Vertical..$generatedName = 'Vertical',
      ],
    );
typedef DividerPreviewScenario = Scenario<DividerPreview, DividerPreviewArgs>;
typedef DividerPreviewDefaults = Defaults<DividerPreview, DividerPreviewArgs>;

class DividerPreviewStory extends Story<DividerPreview, DividerPreviewArgs> {
  DividerPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    DividerPreviewArgs? args,
    StoryWidgetBuilder<DividerPreview, DividerPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? DividerPreviewArgs(),
         builder: builder ?? (context, args) => DividerPreview(key: args.key),
       );
}

class DividerPreviewArgs extends StoryArgs<DividerPreview> {
  DividerPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  DividerPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}

typedef DividerPreviewVerticalScenario =
    Scenario<DividerPreview, DividerPreviewVerticalArgs>;
typedef DividerPreviewVerticalDefaults =
    Defaults<DividerPreview, DividerPreviewVerticalArgs>;

class DividerPreviewVerticalStory
    extends Story<DividerPreview, DividerPreviewVerticalArgs> {
  DividerPreviewVerticalStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    DividerPreviewVerticalArgs? args,
    StoryWidgetBuilder<DividerPreview, DividerPreviewVerticalArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? DividerPreviewVerticalArgs(),
         builder:
             builder ??
             (context, args) => DividerPreview.vertical(key: args.key),
       );
}

class DividerPreviewVerticalArgs extends StoryArgs<DividerPreview> {
  DividerPreviewVerticalArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  DividerPreviewVerticalArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
