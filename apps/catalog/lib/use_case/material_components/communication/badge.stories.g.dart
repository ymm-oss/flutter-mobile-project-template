// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'badge.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<BadgePreview, StoryArgs<BadgePreview>>;
typedef _Scenario = BadgePreviewScenario;
typedef _Defaults = BadgePreviewDefaults;
typedef _Story = BadgePreviewStory;
typedef _Args = BadgePreviewArgs;
final BadgePreviewComponent = Component<BadgePreview, StoryArgs<BadgePreview>>(
  name: component.name ?? 'BadgePreview',
  path: component.path ?? 'use_case/material_components/communication',
  docsBuilder: component.docsBuilder,
  docComment: r'''Badge
https://api.flutter.dev/flutter/material/Badge-class.html''',
  stories: [$Badge..$generatedName = 'Badge'],
);
typedef BadgePreviewScenario = Scenario<BadgePreview, BadgePreviewArgs>;
typedef BadgePreviewDefaults = Defaults<BadgePreview, BadgePreviewArgs>;

class BadgePreviewStory extends Story<BadgePreview, BadgePreviewArgs> {
  BadgePreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    BadgePreviewArgs? args,
    StoryWidgetBuilder<BadgePreview, BadgePreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? BadgePreviewArgs(),
         builder: builder ?? (context, args) => BadgePreview(key: args.key),
       );
}

class BadgePreviewArgs extends StoryArgs<BadgePreview> {
  BadgePreviewArgs({Arg<Key?>? key}) : this.keyArg = $initArg('key', key, null);

  BadgePreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
