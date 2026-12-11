// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'navigation_rail.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<NavigationRailPreview, StoryArgs<NavigationRailPreview>>;
typedef _Scenario = NavigationRailPreviewScenario;
typedef _Defaults = NavigationRailPreviewDefaults;
typedef _Story = NavigationRailPreviewStory;
typedef _Args = NavigationRailPreviewArgs;
final NavigationRailPreviewComponent =
    Component<NavigationRailPreview, StoryArgs<NavigationRailPreview>>(
      name: component.name ?? 'NavigationRailPreview',
      path: component.path ?? 'use_case/material_components/navigation',
      docsBuilder: component.docsBuilder,
      docComment: null,
      stories: [$NavigationRail..$generatedName = 'NavigationRail'],
    );
typedef NavigationRailPreviewScenario =
    Scenario<NavigationRailPreview, NavigationRailPreviewArgs>;
typedef NavigationRailPreviewDefaults =
    Defaults<NavigationRailPreview, NavigationRailPreviewArgs>;

class NavigationRailPreviewStory
    extends Story<NavigationRailPreview, NavigationRailPreviewArgs> {
  NavigationRailPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    NavigationRailPreviewArgs? args,
    StoryWidgetBuilder<NavigationRailPreview, NavigationRailPreviewArgs>?
    builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? NavigationRailPreviewArgs(),
         builder:
             builder ?? (context, args) => NavigationRailPreview(key: args.key),
       );
}

class NavigationRailPreviewArgs extends StoryArgs<NavigationRailPreview> {
  NavigationRailPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  NavigationRailPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
