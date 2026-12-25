// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'alert_dialog.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<AlertDialogPreview, StoryArgs<AlertDialogPreview>>;
typedef _Scenario = AlertDialogPreviewScenario;
typedef _Defaults = AlertDialogPreviewDefaults;
typedef _Story = AlertDialogPreviewStory;
typedef _Args = AlertDialogPreviewArgs;
typedef _AdaptiveScenario = AlertDialogPreviewAdaptiveScenario;
typedef _AdaptiveDefaults = AlertDialogPreviewAdaptiveDefaults;
typedef _AdaptiveStory = AlertDialogPreviewAdaptiveStory;
typedef _AdaptiveArgs = AlertDialogPreviewAdaptiveArgs;
final AlertDialogPreviewComponent =
    Component<AlertDialogPreview, StoryArgs<AlertDialogPreview>>(
      name: component.name ?? 'AlertDialogPreview',
      path: component.path ?? 'use_case/material_components/containment',
      docsBuilder: component.docsBuilder,
      docComment: r'''AlertDialog
https://api.flutter.dev/flutter/material/AlertDialog-class.html''',
      stories: [
        $Default..$generatedName = 'Default',
        $Adaptive..$generatedName = 'Adaptive',
      ],
    );
typedef AlertDialogPreviewScenario =
    Scenario<AlertDialogPreview, AlertDialogPreviewArgs>;
typedef AlertDialogPreviewDefaults =
    Defaults<AlertDialogPreview, AlertDialogPreviewArgs>;

class AlertDialogPreviewStory
    extends Story<AlertDialogPreview, AlertDialogPreviewArgs> {
  AlertDialogPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    AlertDialogPreviewArgs? args,
    StoryWidgetBuilder<AlertDialogPreview, AlertDialogPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? AlertDialogPreviewArgs(),
         builder:
             builder ?? (context, args) => AlertDialogPreview(key: args.key),
       );
}

class AlertDialogPreviewArgs extends StoryArgs<AlertDialogPreview> {
  AlertDialogPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  AlertDialogPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}

typedef AlertDialogPreviewAdaptiveScenario =
    Scenario<AlertDialogPreview, AlertDialogPreviewAdaptiveArgs>;
typedef AlertDialogPreviewAdaptiveDefaults =
    Defaults<AlertDialogPreview, AlertDialogPreviewAdaptiveArgs>;

class AlertDialogPreviewAdaptiveStory
    extends Story<AlertDialogPreview, AlertDialogPreviewAdaptiveArgs> {
  AlertDialogPreviewAdaptiveStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    AlertDialogPreviewAdaptiveArgs? args,
    StoryWidgetBuilder<AlertDialogPreview, AlertDialogPreviewAdaptiveArgs>?
    builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? AlertDialogPreviewAdaptiveArgs(),
         builder:
             builder ??
             (context, args) => AlertDialogPreview.adaptive(key: args.key),
       );
}

class AlertDialogPreviewAdaptiveArgs extends StoryArgs<AlertDialogPreview> {
  AlertDialogPreviewAdaptiveArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  AlertDialogPreviewAdaptiveArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
