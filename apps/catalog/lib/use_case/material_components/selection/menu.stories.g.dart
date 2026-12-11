// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'menu.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<MenuAnchorPreview, StoryArgs<MenuAnchorPreview>>;
typedef _Scenario = MenuAnchorPreviewScenario;
typedef _Defaults = MenuAnchorPreviewDefaults;
typedef _Story = MenuAnchorPreviewStory;
typedef _Args = MenuAnchorPreviewArgs;
final MenuAnchorPreviewComponent =
    Component<MenuAnchorPreview, StoryArgs<MenuAnchorPreview>>(
      name: component.name ?? 'MenuAnchorPreview',
      path: component.path ?? 'use_case/material_components/selection',
      docsBuilder: component.docsBuilder,
      docComment: r'''Menu
https://api.flutter.dev/flutter/material/MenuAnchor-class.html''',
      stories: [$Menu..$generatedName = 'Menu'],
    );
typedef MenuAnchorPreviewScenario =
    Scenario<MenuAnchorPreview, MenuAnchorPreviewArgs>;
typedef MenuAnchorPreviewDefaults =
    Defaults<MenuAnchorPreview, MenuAnchorPreviewArgs>;

class MenuAnchorPreviewStory
    extends Story<MenuAnchorPreview, MenuAnchorPreviewArgs> {
  MenuAnchorPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    MenuAnchorPreviewArgs? args,
    StoryWidgetBuilder<MenuAnchorPreview, MenuAnchorPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? MenuAnchorPreviewArgs(),
         builder:
             builder ?? (context, args) => MenuAnchorPreview(key: args.key),
       );
}

class MenuAnchorPreviewArgs extends StoryArgs<MenuAnchorPreview> {
  MenuAnchorPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  MenuAnchorPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
