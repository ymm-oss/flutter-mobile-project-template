// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'time_picker.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<TimePickerDialogPreview, StoryArgs<TimePickerDialogPreview>>;
typedef _Scenario = TimePickerDialogPreviewScenario;
typedef _Defaults = TimePickerDialogPreviewDefaults;
typedef _Story = TimePickerDialogPreviewStory;
typedef _Args = TimePickerDialogPreviewArgs;
final TimePickerDialogPreviewComponent =
    Component<TimePickerDialogPreview, StoryArgs<TimePickerDialogPreview>>(
      name: component.name ?? 'TimePickerDialogPreview',
      path: component.path ?? 'use_case/material_components/selection',
      docsBuilder: component.docsBuilder,
      docComment: r'''TimePicker
https://api.flutter.dev/flutter/material/showTimePicker.html''',
      stories: [$TimePicker..$generatedName = 'TimePicker'],
    );
typedef TimePickerDialogPreviewScenario =
    Scenario<TimePickerDialogPreview, TimePickerDialogPreviewArgs>;
typedef TimePickerDialogPreviewDefaults =
    Defaults<TimePickerDialogPreview, TimePickerDialogPreviewArgs>;

class TimePickerDialogPreviewStory
    extends Story<TimePickerDialogPreview, TimePickerDialogPreviewArgs> {
  TimePickerDialogPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    TimePickerDialogPreviewArgs? args,
    StoryWidgetBuilder<TimePickerDialogPreview, TimePickerDialogPreviewArgs>?
    builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? TimePickerDialogPreviewArgs(),
         builder:
             builder ??
             (context, args) => TimePickerDialogPreview(
               key: args.key,
               portrait: args.portrait,
             ),
       );
}

class TimePickerDialogPreviewArgs extends StoryArgs<TimePickerDialogPreview> {
  TimePickerDialogPreviewArgs({Arg<Key?>? key, Arg<bool>? portrait})
    : this.keyArg = $initArg('key', key, null),
      this.portraitArg = $initArg('portrait', portrait, BoolArg(true))!;

  TimePickerDialogPreviewArgs.fixed({Key? key, bool portrait = true})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null),
      this.portraitArg = $initArg('portrait', Arg.fixed(portrait), null)!;

  final Arg<Key?>? keyArg;

  final Arg<bool> portraitArg;

  Key? get key => keyArg?.value;

  bool get portrait => portraitArg.value;

  @override
  List<Arg?> get list => [keyArg, portraitArg];
}
