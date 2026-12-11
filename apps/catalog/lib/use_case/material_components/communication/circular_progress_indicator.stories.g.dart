// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'circular_progress_indicator.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<
      CircularProgressIndicatorPreview,
      StoryArgs<CircularProgressIndicatorPreview>
    >;
typedef _Scenario = CircularProgressIndicatorPreviewScenario;
typedef _Defaults = CircularProgressIndicatorPreviewDefaults;
typedef _Story = CircularProgressIndicatorPreviewStory;
typedef _Args = CircularProgressIndicatorPreviewArgs;
typedef _AdaptiveScenario = CircularProgressIndicatorPreviewAdaptiveScenario;
typedef _AdaptiveDefaults = CircularProgressIndicatorPreviewAdaptiveDefaults;
typedef _AdaptiveStory = CircularProgressIndicatorPreviewAdaptiveStory;
typedef _AdaptiveArgs = CircularProgressIndicatorPreviewAdaptiveArgs;
final CircularProgressIndicatorPreviewComponent =
    Component<
      CircularProgressIndicatorPreview,
      StoryArgs<CircularProgressIndicatorPreview>
    >(
      name: component.name ?? 'CircularProgressIndicatorPreview',
      path: component.path ?? 'use_case/material_components/communication',
      docsBuilder: component.docsBuilder,
      docComment: r'''CircularProgressIndicator
https://api.flutter.dev/flutter/material/CircularProgressIndicator-class.html''',
      stories: [
        $CircularProgressIndicator
          ..$generatedName = 'CircularProgressIndicator',
        $CircularProgressIndicatorAdaptive
          ..$generatedName = 'CircularProgressIndicatorAdaptive',
      ],
    );
typedef CircularProgressIndicatorPreviewScenario =
    Scenario<
      CircularProgressIndicatorPreview,
      CircularProgressIndicatorPreviewArgs
    >;
typedef CircularProgressIndicatorPreviewDefaults =
    Defaults<
      CircularProgressIndicatorPreview,
      CircularProgressIndicatorPreviewArgs
    >;

class CircularProgressIndicatorPreviewStory
    extends
        Story<
          CircularProgressIndicatorPreview,
          CircularProgressIndicatorPreviewArgs
        > {
  CircularProgressIndicatorPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    CircularProgressIndicatorPreviewArgs? args,
    StoryWidgetBuilder<
      CircularProgressIndicatorPreview,
      CircularProgressIndicatorPreviewArgs
    >?
    builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? CircularProgressIndicatorPreviewArgs(),
         builder:
             builder ??
             (context, args) => CircularProgressIndicatorPreview(key: args.key),
       );
}

class CircularProgressIndicatorPreviewArgs
    extends StoryArgs<CircularProgressIndicatorPreview> {
  CircularProgressIndicatorPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  CircularProgressIndicatorPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}

typedef CircularProgressIndicatorPreviewAdaptiveScenario =
    Scenario<
      CircularProgressIndicatorPreview,
      CircularProgressIndicatorPreviewAdaptiveArgs
    >;
typedef CircularProgressIndicatorPreviewAdaptiveDefaults =
    Defaults<
      CircularProgressIndicatorPreview,
      CircularProgressIndicatorPreviewAdaptiveArgs
    >;

class CircularProgressIndicatorPreviewAdaptiveStory
    extends
        Story<
          CircularProgressIndicatorPreview,
          CircularProgressIndicatorPreviewAdaptiveArgs
        > {
  CircularProgressIndicatorPreviewAdaptiveStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    CircularProgressIndicatorPreviewAdaptiveArgs? args,
    StoryWidgetBuilder<
      CircularProgressIndicatorPreview,
      CircularProgressIndicatorPreviewAdaptiveArgs
    >?
    builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? CircularProgressIndicatorPreviewAdaptiveArgs(),
         builder:
             builder ??
             (context, args) =>
                 CircularProgressIndicatorPreview.adaptive(key: args.key),
       );
}

class CircularProgressIndicatorPreviewAdaptiveArgs
    extends StoryArgs<CircularProgressIndicatorPreview> {
  CircularProgressIndicatorPreviewAdaptiveArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  CircularProgressIndicatorPreviewAdaptiveArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
