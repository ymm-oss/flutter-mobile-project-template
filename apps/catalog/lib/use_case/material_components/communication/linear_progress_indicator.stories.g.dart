// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'linear_progress_indicator.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<
      LinearProgressIndicatorPreview,
      StoryArgs<LinearProgressIndicatorPreview>
    >;
typedef _Scenario = LinearProgressIndicatorPreviewScenario;
typedef _Defaults = LinearProgressIndicatorPreviewDefaults;
typedef _Story = LinearProgressIndicatorPreviewStory;
typedef _Args = LinearProgressIndicatorPreviewArgs;
final LinearProgressIndicatorPreviewComponent =
    Component<
      LinearProgressIndicatorPreview,
      StoryArgs<LinearProgressIndicatorPreview>
    >(
      name: component.name ?? 'LinearProgressIndicatorPreview',
      path: component.path ?? 'use_case/material_components/communication',
      docsBuilder: component.docsBuilder,
      docComment: r'''CircularProgressIndicator
https://api.flutter.dev/flutter/material/CircularProgressIndicator-class.html''',
      stories: [
        $LinearProgressIndicator..$generatedName = 'LinearProgressIndicator',
      ],
    );
typedef LinearProgressIndicatorPreviewScenario =
    Scenario<
      LinearProgressIndicatorPreview,
      LinearProgressIndicatorPreviewArgs
    >;
typedef LinearProgressIndicatorPreviewDefaults =
    Defaults<
      LinearProgressIndicatorPreview,
      LinearProgressIndicatorPreviewArgs
    >;

class LinearProgressIndicatorPreviewStory
    extends
        Story<
          LinearProgressIndicatorPreview,
          LinearProgressIndicatorPreviewArgs
        > {
  LinearProgressIndicatorPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    LinearProgressIndicatorPreviewArgs? args,
    StoryWidgetBuilder<
      LinearProgressIndicatorPreview,
      LinearProgressIndicatorPreviewArgs
    >?
    builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? LinearProgressIndicatorPreviewArgs(),
         builder:
             builder ??
             (context, args) => LinearProgressIndicatorPreview(key: args.key),
       );
}

class LinearProgressIndicatorPreviewArgs
    extends StoryArgs<LinearProgressIndicatorPreview> {
  LinearProgressIndicatorPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  LinearProgressIndicatorPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
