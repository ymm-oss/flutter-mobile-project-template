// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'list_tile.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<ListTilePreview, StoryArgs<ListTilePreview>>;
typedef _Scenario = ListTilePreviewScenario;
typedef _Defaults = ListTilePreviewDefaults;
typedef _Story = ListTilePreviewStory;
typedef _Args = ListTilePreviewArgs;
typedef _DividerScenario = ListTilePreviewDividerScenario;
typedef _DividerDefaults = ListTilePreviewDividerDefaults;
typedef _DividerStory = ListTilePreviewDividerStory;
typedef _DividerArgs = ListTilePreviewDividerArgs;
final ListTilePreviewComponent =
    Component<ListTilePreview, StoryArgs<ListTilePreview>>(
      name: component.name ?? 'ListTilePreview',
      path: component.path ?? 'use_case/material_components/containment',
      docsBuilder: component.docsBuilder,
      docComment: r'''ListTile
https://api.flutter.dev/flutter/material/ListTile-class.html''',
      stories: [
        $Default..$generatedName = 'Default',
        $Divider..$generatedName = 'Divider',
      ],
    );
typedef ListTilePreviewScenario =
    Scenario<ListTilePreview, ListTilePreviewArgs>;
typedef ListTilePreviewDefaults =
    Defaults<ListTilePreview, ListTilePreviewArgs>;

class ListTilePreviewStory extends Story<ListTilePreview, ListTilePreviewArgs> {
  ListTilePreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    ListTilePreviewArgs? args,
    StoryWidgetBuilder<ListTilePreview, ListTilePreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? ListTilePreviewArgs(),
         builder: builder ?? (context, args) => ListTilePreview(key: args.key),
       );
}

class ListTilePreviewArgs extends StoryArgs<ListTilePreview> {
  ListTilePreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  ListTilePreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}

typedef ListTilePreviewDividerScenario =
    Scenario<ListTilePreview, ListTilePreviewDividerArgs>;
typedef ListTilePreviewDividerDefaults =
    Defaults<ListTilePreview, ListTilePreviewDividerArgs>;

class ListTilePreviewDividerStory
    extends Story<ListTilePreview, ListTilePreviewDividerArgs> {
  ListTilePreviewDividerStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    ListTilePreviewDividerArgs? args,
    StoryWidgetBuilder<ListTilePreview, ListTilePreviewDividerArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? ListTilePreviewDividerArgs(),
         builder:
             builder ??
             (context, args) => ListTilePreview.divider(key: args.key),
       );
}

class ListTilePreviewDividerArgs extends StoryArgs<ListTilePreview> {
  ListTilePreviewDividerArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  ListTilePreviewDividerArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
