// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'app_bar.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<AppBarPreview, StoryArgs<AppBarPreview>>;
typedef _Scenario = AppBarPreviewScenario;
typedef _Defaults = AppBarPreviewDefaults;
typedef _Story = AppBarPreviewStory;
typedef _Args = AppBarPreviewArgs;
final AppBarPreviewComponent =
    Component<AppBarPreview, StoryArgs<AppBarPreview>>(
      name: component.name ?? 'AppBarPreview',
      path: component.path ?? 'use_case/material_components/navigation',
      docsBuilder: component.docsBuilder,
      docComment: r'''AppBar
https://api.flutter.dev/flutter/material/AppBar-class.html''',
      stories: [$Default..$generatedName = 'Default'],
    );
typedef AppBarPreviewScenario = Scenario<AppBarPreview, AppBarPreviewArgs>;
typedef AppBarPreviewDefaults = Defaults<AppBarPreview, AppBarPreviewArgs>;

class AppBarPreviewStory extends Story<AppBarPreview, AppBarPreviewArgs> {
  AppBarPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    AppBarPreviewArgs? args,
    StoryWidgetBuilder<AppBarPreview, AppBarPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? AppBarPreviewArgs(),
         builder: builder ?? (context, args) => AppBarPreview(key: args.key),
       );
}

class AppBarPreviewArgs extends StoryArgs<AppBarPreview> {
  AppBarPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  AppBarPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
