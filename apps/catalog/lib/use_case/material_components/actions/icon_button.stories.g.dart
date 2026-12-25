// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'icon_button.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<IconButtonPreview, StoryArgs<IconButtonPreview>>;
typedef _Scenario = IconButtonPreviewScenario;
typedef _Defaults = IconButtonPreviewDefaults;
typedef _Story = IconButtonPreviewStory;
typedef _Args = IconButtonPreviewArgs;
typedef _FilledScenario = IconButtonPreviewFilledScenario;
typedef _FilledDefaults = IconButtonPreviewFilledDefaults;
typedef _FilledStory = IconButtonPreviewFilledStory;
typedef _FilledArgs = IconButtonPreviewFilledArgs;
typedef _TonalScenario = IconButtonPreviewTonalScenario;
typedef _TonalDefaults = IconButtonPreviewTonalDefaults;
typedef _TonalStory = IconButtonPreviewTonalStory;
typedef _TonalArgs = IconButtonPreviewTonalArgs;
typedef _OutlinedScenario = IconButtonPreviewOutlinedScenario;
typedef _OutlinedDefaults = IconButtonPreviewOutlinedDefaults;
typedef _OutlinedStory = IconButtonPreviewOutlinedStory;
typedef _OutlinedArgs = IconButtonPreviewOutlinedArgs;
final IconButtonPreviewComponent =
    Component<IconButtonPreview, StoryArgs<IconButtonPreview>>(
      name: component.name ?? 'IconButtonPreview',
      path: component.path ?? 'use_case/material_components/actions',
      docsBuilder: component.docsBuilder,
      docComment: r'''IconButton
https://api.flutter.dev/flutter/material/IconButton-class.html''',
      stories: [
        $Default..$generatedName = 'Default',
        $Filled..$generatedName = 'Filled',
        $Tonal..$generatedName = 'Tonal',
        $Outlined..$generatedName = 'Outlined',
      ],
    );
typedef IconButtonPreviewScenario =
    Scenario<IconButtonPreview, IconButtonPreviewArgs>;
typedef IconButtonPreviewDefaults =
    Defaults<IconButtonPreview, IconButtonPreviewArgs>;

class IconButtonPreviewStory
    extends Story<IconButtonPreview, IconButtonPreviewArgs> {
  IconButtonPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    IconButtonPreviewArgs? args,
    StoryWidgetBuilder<IconButtonPreview, IconButtonPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? IconButtonPreviewArgs(),
         builder:
             builder ?? (context, args) => IconButtonPreview(key: args.key),
       );
}

class IconButtonPreviewArgs extends StoryArgs<IconButtonPreview> {
  IconButtonPreviewArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  IconButtonPreviewArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}

typedef IconButtonPreviewFilledScenario =
    Scenario<IconButtonPreview, IconButtonPreviewFilledArgs>;
typedef IconButtonPreviewFilledDefaults =
    Defaults<IconButtonPreview, IconButtonPreviewFilledArgs>;

class IconButtonPreviewFilledStory
    extends Story<IconButtonPreview, IconButtonPreviewFilledArgs> {
  IconButtonPreviewFilledStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    IconButtonPreviewFilledArgs? args,
    StoryWidgetBuilder<IconButtonPreview, IconButtonPreviewFilledArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? IconButtonPreviewFilledArgs(),
         builder:
             builder ??
             (context, args) => IconButtonPreview.filled(key: args.key),
       );
}

class IconButtonPreviewFilledArgs extends StoryArgs<IconButtonPreview> {
  IconButtonPreviewFilledArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  IconButtonPreviewFilledArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}

typedef IconButtonPreviewTonalScenario =
    Scenario<IconButtonPreview, IconButtonPreviewTonalArgs>;
typedef IconButtonPreviewTonalDefaults =
    Defaults<IconButtonPreview, IconButtonPreviewTonalArgs>;

class IconButtonPreviewTonalStory
    extends Story<IconButtonPreview, IconButtonPreviewTonalArgs> {
  IconButtonPreviewTonalStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    IconButtonPreviewTonalArgs? args,
    StoryWidgetBuilder<IconButtonPreview, IconButtonPreviewTonalArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? IconButtonPreviewTonalArgs(),
         builder:
             builder ??
             (context, args) => IconButtonPreview.tonal(key: args.key),
       );
}

class IconButtonPreviewTonalArgs extends StoryArgs<IconButtonPreview> {
  IconButtonPreviewTonalArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  IconButtonPreviewTonalArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}

typedef IconButtonPreviewOutlinedScenario =
    Scenario<IconButtonPreview, IconButtonPreviewOutlinedArgs>;
typedef IconButtonPreviewOutlinedDefaults =
    Defaults<IconButtonPreview, IconButtonPreviewOutlinedArgs>;

class IconButtonPreviewOutlinedStory
    extends Story<IconButtonPreview, IconButtonPreviewOutlinedArgs> {
  IconButtonPreviewOutlinedStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    IconButtonPreviewOutlinedArgs? args,
    StoryWidgetBuilder<IconButtonPreview, IconButtonPreviewOutlinedArgs>?
    builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? IconButtonPreviewOutlinedArgs(),
         builder:
             builder ??
             (context, args) => IconButtonPreview.outlined(key: args.key),
       );
}

class IconButtonPreviewOutlinedArgs extends StoryArgs<IconButtonPreview> {
  IconButtonPreviewOutlinedArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  IconButtonPreviewOutlinedArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
