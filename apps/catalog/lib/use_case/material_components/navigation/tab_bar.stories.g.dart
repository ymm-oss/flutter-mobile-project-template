// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'tab_bar.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<TabBarPreview, StoryArgs<TabBarPreview>>;
typedef _Scenario = TabBarPreviewScenario;
typedef _Defaults = TabBarPreviewDefaults;
typedef _Story = TabBarPreviewStory;
typedef _Args = TabBarPreviewArgs;
final TabBarPreviewComponent =
    Component<TabBarPreview, StoryArgs<TabBarPreview>>(
      name: component.name ?? 'TabBarPreview',
      path: component.path ?? 'use_case/material_components/navigation',
      docsBuilder: component.docsBuilder,
      docComment: r'''TabBar
https://api.flutter.dev/flutter/material/TabBar-class.html''',
      stories: [$TabBar..$generatedName = 'TabBar'],
    );
typedef TabBarPreviewScenario = Scenario<TabBarPreview, TabBarPreviewArgs>;
typedef TabBarPreviewDefaults = Defaults<TabBarPreview, TabBarPreviewArgs>;

class TabBarPreviewStory extends Story<TabBarPreview, TabBarPreviewArgs> {
  TabBarPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    TabBarPreviewArgs? args,
    StoryWidgetBuilder<TabBarPreview, TabBarPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? TabBarPreviewArgs(),
         builder: builder ?? (context, args) => TabBarPreview(key: args.key),
       );
}

class TabBarPreviewArgs extends StoryArgs<TabBarPreview> {
  TabBarPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  TabBarPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
