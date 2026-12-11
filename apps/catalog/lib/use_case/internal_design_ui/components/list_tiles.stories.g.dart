// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'list_tiles.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<TextListTile, StoryArgs<TextListTile>>;
typedef _Scenario = TextListTileScenario;
typedef _Defaults = TextListTileDefaults;
typedef _Story = TextListTileStory;
typedef _Args = TextListTileArgs;
final TextListTileComponent = Component<TextListTile, StoryArgs<TextListTile>>(
  name: component.name ?? 'TextListTile',
  path: component.path ?? 'use_case/internal_design_ui/components',
  docsBuilder: component.docsBuilder,
  docComment: r'''example component''',
  stories: [$TextListTile..$generatedName = 'TextListTile'],
);
typedef TextListTileScenario = Scenario<TextListTile, TextListTileArgs>;
typedef TextListTileDefaults = Defaults<TextListTile, TextListTileArgs>;

class TextListTileStory extends Story<TextListTile, TextListTileArgs> {
  TextListTileStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    required super.args,
    StoryWidgetBuilder<TextListTile, TextListTileArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         builder:
             builder ??
             (context, args) => TextListTile(
               text: args.text,
               onTap: args.onTap,
               key: args.key,
             ),
       );
}

class TextListTileArgs extends StoryArgs<TextListTile> {
  TextListTileArgs({
    Arg<String>? text,
    required Arg<void Function()> onTap,
    Arg<Key?>? key,
  }) : this.textArg = $initArg('text', text, StringArg(''))!,
       this.onTapArg = $initArg('onTap', onTap, null)!,
       this.keyArg = $initArg('key', key, null);

  TextListTileArgs.fixed({
    String text = '',
    required void Function() onTap,
    Key? key,
  }) : this.textArg = $initArg('text', Arg.fixed(text), null)!,
       this.onTapArg = $initArg('onTap', Arg.fixed(onTap), null)!,
       this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null);

  final Arg<String> textArg;

  final Arg<void Function()> onTapArg;

  final Arg<Key?>? keyArg;

  String get text => textArg.value;

  void Function() get onTap => onTapArg.value;

  Key? get key => keyArg?.value;

  @override
  List<Arg?> get list => [textArg, onTapArg, keyArg];
}
