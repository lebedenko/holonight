# Wallpapers swap between monitors when screen order changes

**Resolved · M11 · Config, Shell and Settings**

## Original reproduction

1. In Hyprland, assign different wallpapers to the laptop panel and an external monitor.
2. Log into labwc with the same monitors connected and the same HoloNight configuration.
3. When Qt lists the screens in the opposite order, the wallpapers swap.

Each monitor should keep its chosen wallpaper across sessions, regardless of
the order in which the compositor reports the screens.

## Legacy behavior

[WallpaperController](../../../holonight-settings/apps/settings/src/WallpaperController.cpp)
showed connector names but saved the selected image by list index in
`background.images`. [BackgroundManager](../../../holonight-shell/libs/holonight-surfaces/src/BackgroundManager.cpp)
looked up that index in Qt's current screen list. The saved paths contain no
monitor identity. Removing or re-enabling a screen can also change the indices.

## Implementation

[M11](../../sdd/monitor-wallpapers.md) saves individual assignments by connector
on Apply. Legacy files retain positional behavior until that first individual
Apply. Verify the displayed assignments before converting an existing list.

## Acceptance

All physical checks passed in Hyprland, Sway, stock labwc and HoloNight Desktop.

- Settings and Shell agree on each monitor's wallpaper after switching compositors, reconnecting a monitor, or disabling and re-enabling it.
- Changing one monitor's wallpaper leaves the others' assignments intact, including disconnected monitors.
- Existing image lists remain readable. Preserve the option to use one wallpaper on every monitor.
