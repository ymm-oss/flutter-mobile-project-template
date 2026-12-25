// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'snack_bar.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<SnackBarPreview, StoryArgs<SnackBarPreview>>;
typedef _Scenario = SnackBarPreviewScenario;
typedef _Defaults = SnackBarPreviewDefaults;
typedef _Story = SnackBarPreviewStory;
typedef _Args = SnackBarPreviewArgs;
final SnackBarPreviewComponent =
    Component<SnackBarPreview, StoryArgs<SnackBarPreview>>(
      name: component.name ?? 'SnackBarPreview',
      path: component.path ?? 'use_case/material_components/communication',
      docsBuilder: component.docsBuilder,
      docComment: r'''SnackBar
https://api.flutter.dev/flutter/material/SnackBar-class.html''',
      stories: [$SnackBar..$generatedName = 'SnackBar'],
    );
typedef SnackBarPreviewScenario =
    Scenario<SnackBarPreview, SnackBarPreviewArgs>;
typedef SnackBarPreviewDefaults =
    Defaults<SnackBarPreview, SnackBarPreviewArgs>;

class SnackBarPreviewStory extends Story<SnackBarPreview, SnackBarPreviewArgs> {
  SnackBarPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    SnackBarPreviewArgs? args,
    StoryWidgetBuilder<SnackBarPreview, SnackBarPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? SnackBarPreviewArgs(),
         builder: builder ?? (context, args) => SnackBarPreview(key: args.key),
       );
}

class SnackBarPreviewArgs extends StoryArgs<SnackBarPreview> {
  SnackBarPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  SnackBarPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
