# Screenshot portal integration

The umbrella installer enables Screenshot (including PickColor) and Access
alongside FileChooser and Settings. It builds against host dependencies and uses
the installed `HolonightScreenshot::Capture` package for a portal-only install.
When the other providers are already installed, use
`task install -- holonight-screenshot xdg-desktop-portal-holonight` to stage the
capture package before configuring the portal. Rebuilding the screenshot provider
also rebuilds an already managed portal. Standalone portal builds can enable the
same interfaces with `-DHOLONIGHT_PORTAL_SCREENSHOT=ON` and
`-DHOLONIGHT_PORTAL_ACCESS=ON`. The stock distro broker owns consent persistence
and document export.
[Capture design](../../holonight-screenshot/docs/capture.md)
[Capture backend design](../../xdg-desktop-portal-holonight/docs/sdd/screenshot.md)
[Access backend design](../../xdg-desktop-portal-holonight/docs/sdd/access.md)

## Desktop routing

Installing an interface makes its backend available to the broker. The session's
portal preferences select which backend handles the interface. The umbrella keeps
the shipped routing defaults and leaves personal preferences untouched.

For Hyprland, use the existing
[Hyprland preferences](../../holonight-shell/data/xdg-desktop-portal/holonight-hyprland-portals.conf)
as a starting point. Keep the other entries in your active
`~/.config/xdg-desktop-portal/hyprland-portals.conf` and add these optional
preferences under `[preferred]`.

```ini
org.freedesktop.impl.portal.Screenshot=holonight;hyprland
org.freedesktop.impl.portal.Access=holonight-access;gtk
```

Changing Access routing also affects permission prompts unrelated to screenshots.
To roll back, restore the previous session preferences and start a fresh session.
The generic HoloNight preferences use `default=*`. For interfaces that fall back
to this wildcard, the broker chooses the first matching installed backend in
lexical order. Adding either descriptor can therefore affect wildcard routing.
[Portal routing configuration](https://flatpak.github.io/xdg-desktop-portal/docs/portals.conf.html)

In an isolated session with stock xdg-desktop-portal 1.22.1 and the GTK and
Hyprland descriptors present, the generic HoloNight preferences selected Hyprland
for Screenshot with the legacy payload and HoloNight with the expanded payload.
GTK handled Access in both wildcard cases. With the explicit Hyprland preferences
above, the broker selected both HoloNight descriptors. The expanded wildcard and
explicit configurations both exposed Screenshot.PickColor on the public bus.

## Native release gate

Exercise Hyprland with long animations, then Sway and labwc with normal compositor
settings. Use `grim` and the wlroots layout adapter's `wlr-randr --json` where applicable.
Compare the former card area against solid and patterned references on mixed-scale
outputs, and confirm pointer and keyboard input return when the card clears.

Reset the Flatpak probe's screenshot permission between first-use Allow and Deny.
Repeat after saved decisions and with ask-every-time. Test Escape, request
cancellation, interactive capture, PickColor, and reading the exported PNG from
the Flatpak app. Check an Access prompt unrelated to screenshots. Compare the
interactive Area crop against the expected raster bounds across a mixed-scale seam.

Before broadening default routing, run this physical-display matrix with the
shipped preferences and the optional HoloNight preferences. Confirm the selected
descriptors in the stock broker's verbose log. Record any presentation failure or
capture artifacts with the compositor, scale, and animation settings.

[Hyprland investigation and acceptance results](hyprland-screenshot-investigation/README.md)
