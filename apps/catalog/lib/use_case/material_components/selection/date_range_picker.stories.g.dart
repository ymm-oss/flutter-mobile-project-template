// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'date_range_picker.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component =
    Component<
      DateRangePickerDialogPreview,
      StoryArgs<DateRangePickerDialogPreview>
    >;
typedef _Scenario = DateRangePickerDialogPreviewScenario;
typedef _Defaults = DateRangePickerDialogPreviewDefaults;
typedef _Story = DateRangePickerDialogPreviewStory;
typedef _Args = DateRangePickerDialogPreviewArgs;
final DateRangePickerDialogPreviewComponent =
    Component<
      DateRangePickerDialogPreview,
      StoryArgs<DateRangePickerDialogPreview>
    >(
      name: component.name ?? 'DateRangePickerDialogPreview',
      path: component.path ?? 'use_case/material_components/selection',
      docsBuilder: component.docsBuilder,
      docComment: r'''DateRangePicker
https://api.flutter.dev/flutter/material/showDateRangePicker.html''',
      stories: [$DateRangePicker..$generatedName = 'DateRangePicker'],
    );
typedef DateRangePickerDialogPreviewScenario =
    Scenario<DateRangePickerDialogPreview, DateRangePickerDialogPreviewArgs>;
typedef DateRangePickerDialogPreviewDefaults =
    Defaults<DateRangePickerDialogPreview, DateRangePickerDialogPreviewArgs>;

class DateRangePickerDialogPreviewStory
    extends
        Story<DateRangePickerDialogPreview, DateRangePickerDialogPreviewArgs> {
  DateRangePickerDialogPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    DateRangePickerDialogPreviewArgs? args,
    StoryWidgetBuilder<
      DateRangePickerDialogPreview,
      DateRangePickerDialogPreviewArgs
    >?
    builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? DateRangePickerDialogPreviewArgs(),
         builder:
             builder ??
             (context, args) => DateRangePickerDialogPreview(key: args.key),
       );
}

class DateRangePickerDialogPreviewArgs
    extends StoryArgs<DateRangePickerDialogPreview> {
  DateRangePickerDialogPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  DateRangePickerDialogPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
