# Files icon artwork across display scales

Files passes the logical icon extent for its list, grid and Places sidebar to
the [File Browser image provider](../../holonight-file-browser/src/icon_image_provider.cpp)
as the optional `logicalSize` URL parameter. The provider keys its pixmap cache
by icon name, logical extent and the physical dimensions requested by Qt Quick.
The physical dimensions determine the rendered output.

The [Qt icon resolver](../../holonight-qt/docs/sdd/icon-lookup/README.md)
ranks candidates for opted-in requests by distance from their logical size
range, then by distance from their physical size range. The existing theme
and name search order applies. Requests without a logical extent use the
default ranking, including Blueman's SNI menu lookup.

Build and stage HoloNight Qt, then build and stage File Browser against it.
Build Files against both staged packages. The Files provider regression checks
artwork and output dimensions at 100%, 125% and 200%, including a list and
Places cache collision at 32 physical pixels. The Qt resolver tests and a
20-logical-pixel Blueman lookup at 200% exercise the default ranking.
