// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'navigation_bar.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<NavigationBarPreview, StoryArgs<NavigationBarPreview>>;
typedef _Scenario = NavigationBarPreviewScenario;
typedef _Defaults = NavigationBarPreviewDefaults;
typedef _Story = NavigationBarPreviewStory;
typedef _Args = NavigationBarPreviewArgs;
final NavigationBarPreviewComponent =
    Component<NavigationBarPreview, StoryArgs<NavigationBarPreview>>(
      name: component.name ?? 'NavigationBarPreview',
      path: component.path ?? 'use_case/material_components/navigation',
      docsBuilder: component.docsBuilder,
      docComment: r'''NavigationBar
https://api.flutter.dev/flutter/material/NavigationBar-class.html''',
      stories: [$NavigationBar..$generatedName = 'NavigationBar'],
    );
typedef NavigationBarPreviewScenario =
    Scenario<NavigationBarPreview, NavigationBarPreviewArgs>;
typedef NavigationBarPreviewDefaults =
    Defaults<NavigationBarPreview, NavigationBarPreviewArgs>;

class NavigationBarPreviewStory
    extends Story<NavigationBarPreview, NavigationBarPreviewArgs> {
  NavigationBarPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    NavigationBarPreviewArgs? args,
    StoryWidgetBuilder<NavigationBarPreview, NavigationBarPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? NavigationBarPreviewArgs(),
         builder:
             builder ?? (context, args) => NavigationBarPreview(key: args.key),
       );
}

class NavigationBarPreviewArgs extends StoryArgs<NavigationBarPreview> {
  NavigationBarPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  NavigationBarPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
