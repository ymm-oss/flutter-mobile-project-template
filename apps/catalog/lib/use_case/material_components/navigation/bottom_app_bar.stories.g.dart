// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'bottom_app_bar.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<BottomAppBarPreview, StoryArgs<BottomAppBarPreview>>;
typedef _Scenario = BottomAppBarPreviewScenario;
typedef _Defaults = BottomAppBarPreviewDefaults;
typedef _Story = BottomAppBarPreviewStory;
typedef _Args = BottomAppBarPreviewArgs;
final BottomAppBarPreviewComponent =
    Component<BottomAppBarPreview, StoryArgs<BottomAppBarPreview>>(
      name: component.name ?? 'BottomAppBarPreview',
      path: component.path ?? 'use_case/material_components/navigation',
      docsBuilder: component.docsBuilder,
      docComment: r'''BottomAppBar
https://api.flutter.dev/flutter/material/BottomAppBar-class.html''',
      stories: [$BottomAppBar..$generatedName = 'BottomAppBar'],
    );
typedef BottomAppBarPreviewScenario =
    Scenario<BottomAppBarPreview, BottomAppBarPreviewArgs>;
typedef BottomAppBarPreviewDefaults =
    Defaults<BottomAppBarPreview, BottomAppBarPreviewArgs>;

class BottomAppBarPreviewStory
    extends Story<BottomAppBarPreview, BottomAppBarPreviewArgs> {
  BottomAppBarPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    BottomAppBarPreviewArgs? args,
    StoryWidgetBuilder<BottomAppBarPreview, BottomAppBarPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? BottomAppBarPreviewArgs(),
         builder:
             builder ?? (context, args) => BottomAppBarPreview(key: args.key),
       );
}

class BottomAppBarPreviewArgs extends StoryArgs<BottomAppBarPreview> {
  BottomAppBarPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  BottomAppBarPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
