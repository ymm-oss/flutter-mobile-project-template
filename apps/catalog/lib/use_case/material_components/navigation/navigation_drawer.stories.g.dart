// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'navigation_drawer.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<NavigationDrawerPreview, StoryArgs<NavigationDrawerPreview>>;
typedef _Scenario = NavigationDrawerPreviewScenario;
typedef _Defaults = NavigationDrawerPreviewDefaults;
typedef _Story = NavigationDrawerPreviewStory;
typedef _Args = NavigationDrawerPreviewArgs;
final NavigationDrawerPreviewComponent =
    Component<NavigationDrawerPreview, StoryArgs<NavigationDrawerPreview>>(
      name: component.name ?? 'NavigationDrawerPreview',
      path: component.path ?? 'use_case/material_components/navigation',
      docsBuilder: component.docsBuilder,
      docComment: r'''NavigationDrawer
https://api.flutter.dev/flutter/material/NavigationDrawer-class.html''',
      stories: [$NavigationDrawer..$generatedName = 'NavigationDrawer'],
    );
typedef NavigationDrawerPreviewScenario =
    Scenario<NavigationDrawerPreview, NavigationDrawerPreviewArgs>;
typedef NavigationDrawerPreviewDefaults =
    Defaults<NavigationDrawerPreview, NavigationDrawerPreviewArgs>;

class NavigationDrawerPreviewStory
    extends Story<NavigationDrawerPreview, NavigationDrawerPreviewArgs> {
  NavigationDrawerPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    NavigationDrawerPreviewArgs? args,
    StoryWidgetBuilder<NavigationDrawerPreview, NavigationDrawerPreviewArgs>?
    builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? NavigationDrawerPreviewArgs(),
         builder:
             builder ??
             (context, args) => NavigationDrawerPreview(key: args.key),
       );
}

class NavigationDrawerPreviewArgs extends StoryArgs<NavigationDrawerPreview> {
  NavigationDrawerPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  NavigationDrawerPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
