import 'package:flutter/widgets.dart';
import 'package:internal_design_ui/components/list_tiles/text_list_tile.dart';
import 'package:widgetbook/widgetbook.dart';

part 'list_tiles.stories.g.dart';

const component = ComponentMeta(path: 'components/list_tiles');

const meta = Meta(TextListTile.new);

final $TextListTile = _Story(
  args: _Args(
    text: StringArg('text'),
    onTap: ConstArg(() {}),
  ),
);
