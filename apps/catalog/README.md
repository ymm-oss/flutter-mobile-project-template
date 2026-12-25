# UI Catalog

This application serves as a UI catalog for the project.
You can preview UI components by importing and deploying them from the design packages and other relevant packages.

Supports preview in browser and macOS environments.

![widgetbook preview](docs/preview.jpg)

## Story Placement

The catalog uses [Widgetbook](https://docs.widgetbook.io/~v4) v4.
Write stories in `*.stories.dart` files and run `mise run gen` to generate `*.stories.g.dart` and `lib/components.g.dart`.

It is recommended to place stories under the use_case directory to mirror the directory structure of each package.
Each `*.stories.dart` file can contain stories of only one widget.

```text
lib
└── use_case
    ├── internal_design_ui
    │   └── components
    │       └── list_tiles.stories.dart
    |── ${package_name}
    |   └── components
    |       └── ...
    └── material_components
        ├── actions
        |   ├── elevated_button.stories.dart
        │   └── ...
        ├── communication
        │   │── badge.stories.dart
        |   └── ...
        └── ...
```

> Note: The folder of a component in the catalog is set by `path` of `ComponentMeta`.
>
> Without it, the folder follows the location of the `*.stories.dart` file under `lib`.

![ui structure](docs/ui_structure.jpg)
