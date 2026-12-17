// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'date_picker.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<DatePickerDialogPreview, StoryArgs<DatePickerDialogPreview>>;
typedef _Scenario = DatePickerDialogPreviewScenario;
typedef _Defaults = DatePickerDialogPreviewDefaults;
typedef _Story = DatePickerDialogPreviewStory;
typedef _Args = DatePickerDialogPreviewArgs;
final DatePickerDialogPreviewComponent =
    Component<DatePickerDialogPreview, StoryArgs<DatePickerDialogPreview>>(
      name: component.name ?? 'DatePickerDialogPreview',
      path: component.path ?? 'use_case/material_components/selection',
      docsBuilder: component.docsBuilder,
      docComment: r'''DatePicker
https://api.flutter.dev/flutter/material/showDatePicker.html''',
      stories: [$DatePicker..$generatedName = 'DatePicker'],
    );
typedef DatePickerDialogPreviewScenario =
    Scenario<DatePickerDialogPreview, DatePickerDialogPreviewArgs>;
typedef DatePickerDialogPreviewDefaults =
    Defaults<DatePickerDialogPreview, DatePickerDialogPreviewArgs>;

class DatePickerDialogPreviewStory
    extends Story<DatePickerDialogPreview, DatePickerDialogPreviewArgs> {
  DatePickerDialogPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    DatePickerDialogPreviewArgs? args,
    StoryWidgetBuilder<DatePickerDialogPreview, DatePickerDialogPreviewArgs>?
    builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? DatePickerDialogPreviewArgs(),
         builder:
             builder ??
             (context, args) => DatePickerDialogPreview(key: args.key),
       );
}

class DatePickerDialogPreviewArgs extends StoryArgs<DatePickerDialogPreview> {
  DatePickerDialogPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  DatePickerDialogPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
