// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format width=80

// coverage:ignore-file
// ignore_for_file: type=lint
// ignore_for_file: unused_import, prefer_relative_imports, directives_ordering, unused_element, strict_raw_type

part of 'text_field.stories.dart';

// **************************************************************************
// StoryGenerator
// **************************************************************************

typedef _Component = Component<TextFieldPreview, StoryArgs<TextFieldPreview>>;
typedef _Scenario = TextFieldPreviewScenario;
typedef _Defaults = TextFieldPreviewDefaults;
typedef _Story = TextFieldPreviewStory;
typedef _Args = TextFieldPreviewArgs;
typedef _OutlineScenario = TextFieldPreviewOutlineScenario;
typedef _OutlineDefaults = TextFieldPreviewOutlineDefaults;
typedef _OutlineStory = TextFieldPreviewOutlineStory;
typedef _OutlineArgs = TextFieldPreviewOutlineArgs;
final TextFieldPreviewComponent =
    Component<TextFieldPreview, StoryArgs<TextFieldPreview>>(
      name: component.name ?? 'TextFieldPreview',
      path: component.path ?? 'use_case/material_components/text_inputs',
      docsBuilder: component.docsBuilder,
      docComment: r'''TextField
https://api.flutter.dev/flutter/material/TextField-class.html''',
      stories: [
        $Default..$generatedName = 'Default',
        $Outline..$generatedName = 'Outline',
      ],
    );
typedef TextFieldPreviewScenario =
    Scenario<TextFieldPreview, TextFieldPreviewArgs>;
typedef TextFieldPreviewDefaults =
    Defaults<TextFieldPreview, TextFieldPreviewArgs>;

class TextFieldPreviewStory
    extends Story<TextFieldPreview, TextFieldPreviewArgs> {
  TextFieldPreviewStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    TextFieldPreviewArgs? args,
    StoryWidgetBuilder<TextFieldPreview, TextFieldPreviewArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? TextFieldPreviewArgs(),
         builder:
             builder ??
             (context, args) =>
                 TextFieldPreview(key: args.key, obscureText: args.obscureText),
       );
}

class TextFieldPreviewArgs extends StoryArgs<TextFieldPreview> {
  TextFieldPreviewArgs({Arg<Key?>? key, Arg<bool>? obscureText})
    : this.keyArg = $initArg('key', key, null),
      this.obscureTextArg = $initArg(
        'obscureText',
        obscureText,
        BoolArg(false),
      )!;

  TextFieldPreviewArgs.fixed({Key? key, bool obscureText = false})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null),
      this.obscureTextArg = $initArg(
        'obscureText',
        Arg.fixed(obscureText),
        null,
      )!;

  final Arg<Key?>? keyArg;

  final Arg<bool> obscureTextArg;

  Key? get key => keyArg?.value;

  bool get obscureText => obscureTextArg.value;

  @override
  List<Arg?> get list => [keyArg, obscureTextArg];
}

typedef TextFieldPreviewOutlineScenario =
    Scenario<TextFieldPreview, TextFieldPreviewOutlineArgs>;
typedef TextFieldPreviewOutlineDefaults =
    Defaults<TextFieldPreview, TextFieldPreviewOutlineArgs>;

class TextFieldPreviewOutlineStory
    extends Story<TextFieldPreview, TextFieldPreviewOutlineArgs> {
  TextFieldPreviewOutlineStory({
    super.name,
    super.designLink,
    super.setup,
    super.modes,
    TextFieldPreviewOutlineArgs? args,
    StoryWidgetBuilder<TextFieldPreview, TextFieldPreviewOutlineArgs>? builder,
    super.scenarios,
    super.excludeFromTests,
  }) : super(
         args: args ?? TextFieldPreviewOutlineArgs(),
         builder:
             builder ??
             (context, args) => TextFieldPreview.outline(
               key: args.key,
               obscureText: args.obscureText,
             ),
       );
}

class TextFieldPreviewOutlineArgs extends StoryArgs<TextFieldPreview> {
  TextFieldPreviewOutlineArgs({Arg<Key?>? key, Arg<bool>? obscureText})
    : this.keyArg = $initArg('key', key, null),
      this.obscureTextArg = $initArg(
        'obscureText',
        obscureText,
        BoolArg(false),
      )!;

  TextFieldPreviewOutlineArgs.fixed({Key? key, bool obscureText = false})
    : this.keyArg = $initArg('key', key == null ? null : Arg.fixed(key), null),
      this.obscureTextArg = $initArg(
        'obscureText',
        Arg.fixed(obscureText),
        null,
      )!;

  final Arg<Key?>? keyArg;

  final Arg<bool> obscureTextArg;

  Key? get key => keyArg?.value;

  bool get obscureText => obscureTextArg.value;

  @override
  List<Arg?> get list => [keyArg, obscureTextArg];
}
