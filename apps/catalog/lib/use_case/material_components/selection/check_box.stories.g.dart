// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'check_box.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<CheckboxPreview, StoryArgs<CheckboxPreview>>;
typedef _Scenario = CheckboxPreviewScenario;
typedef _Defaults = CheckboxPreviewDefaults;
typedef _Story = CheckboxPreviewStory;
typedef _Args = CheckboxPreviewArgs;
final CheckboxPreviewComponent =
    Component<CheckboxPreview, StoryArgs<CheckboxPreview>>(
      name: component.name ?? 'CheckboxPreview',
      path: component.path ?? 'use_case/material_components/selection',
      docsBuilder: component.docsBuilder,
      docComment: r'''Checkbox
https://api.flutter.dev/flutter/material/Checkbox-class.html''',
      stories: [$Default..$generatedName = 'Default'],
    );
typedef CheckboxPreviewScenario =
    Scenario<CheckboxPreview, CheckboxPreviewArgs>;
typedef CheckboxPreviewDefaults =
    Defaults<CheckboxPreview, CheckboxPreviewArgs>;

class CheckboxPreviewStory extends Story<CheckboxPreview, CheckboxPreviewArgs> {
  CheckboxPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    CheckboxPreviewArgs? args,
    StoryWidgetBuilder<CheckboxPreview, CheckboxPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? CheckboxPreviewArgs(),
         builder: builder ?? (context, args) => CheckboxPreview(key: args.key),
       );
}

class CheckboxPreviewArgs extends StoryArgs<CheckboxPreview> {
  CheckboxPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  CheckboxPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
