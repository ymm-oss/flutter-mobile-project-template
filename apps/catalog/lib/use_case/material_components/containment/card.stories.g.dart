// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'card.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<CardPreview, StoryArgs<CardPreview>>;
typedef _ElevatedScenario = CardPreviewElevatedScenario;
typedef _ElevatedDefaults = CardPreviewElevatedDefaults;
typedef _ElevatedStory = CardPreviewElevatedStory;
typedef _ElevatedArgs = CardPreviewElevatedArgs;
typedef _OutlinedScenario = CardPreviewOutlinedScenario;
typedef _OutlinedDefaults = CardPreviewOutlinedDefaults;
typedef _OutlinedStory = CardPreviewOutlinedStory;
typedef _OutlinedArgs = CardPreviewOutlinedArgs;
typedef _FilledScenario = CardPreviewFilledScenario;
typedef _FilledDefaults = CardPreviewFilledDefaults;
typedef _FilledStory = CardPreviewFilledStory;
typedef _FilledArgs = CardPreviewFilledArgs;
final CardPreviewComponent = Component<CardPreview, StoryArgs<CardPreview>>(
  name: component.name ?? 'CardPreview',
  path: component.path ?? 'use_case/material_components/containment',
  docsBuilder: component.docsBuilder,
  docComment: r'''Card
https://api.flutter.dev/flutter/material/Card-class.html''',
  stories: [
    $Elevated..$generatedName = 'Elevated',
    $Outlined..$generatedName = 'Outlined',
    $Filled..$generatedName = 'Filled',
  ],
);
typedef CardPreviewElevatedScenario =
    Scenario<CardPreview, CardPreviewElevatedArgs>;
typedef CardPreviewElevatedDefaults =
    Defaults<CardPreview, CardPreviewElevatedArgs>;

class CardPreviewElevatedStory
    extends Story<CardPreview, CardPreviewElevatedArgs> {
  CardPreviewElevatedStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    CardPreviewElevatedArgs? args,
    StoryWidgetBuilder<CardPreview, CardPreviewElevatedArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? CardPreviewElevatedArgs(),
         builder:
             builder ?? (context, args) => CardPreview.elevated(key: args.key),
       );
}

class CardPreviewElevatedArgs extends StoryArgs<CardPreview> {
  CardPreviewElevatedArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  CardPreviewElevatedArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}

typedef CardPreviewOutlinedScenario =
    Scenario<CardPreview, CardPreviewOutlinedArgs>;
typedef CardPreviewOutlinedDefaults =
    Defaults<CardPreview, CardPreviewOutlinedArgs>;

class CardPreviewOutlinedStory
    extends Story<CardPreview, CardPreviewOutlinedArgs> {
  CardPreviewOutlinedStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    CardPreviewOutlinedArgs? args,
    StoryWidgetBuilder<CardPreview, CardPreviewOutlinedArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? CardPreviewOutlinedArgs(),
         builder:
             builder ?? (context, args) => CardPreview.outlined(key: args.key),
       );
}

class CardPreviewOutlinedArgs extends StoryArgs<CardPreview> {
  CardPreviewOutlinedArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  CardPreviewOutlinedArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}

typedef CardPreviewFilledScenario =
    Scenario<CardPreview, CardPreviewFilledArgs>;
typedef CardPreviewFilledDefaults =
    Defaults<CardPreview, CardPreviewFilledArgs>;

class CardPreviewFilledStory extends Story<CardPreview, CardPreviewFilledArgs> {
  CardPreviewFilledStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    CardPreviewFilledArgs? args,
    StoryWidgetBuilder<CardPreview, CardPreviewFilledArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? CardPreviewFilledArgs(),
         builder:
             builder ?? (context, args) => CardPreview.filled(key: args.key),
       );
}

class CardPreviewFilledArgs extends StoryArgs<CardPreview> {
  CardPreviewFilledArgs({Arg<Key?>? key})
    : this.keyArg = $initArg('key', key, null);

  CardPreviewFilledArgs.fixed({Key? key})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<Key?>? keyArg;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [keyArg];
}
