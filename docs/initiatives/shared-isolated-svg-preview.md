# Shared isolated SVG preview

The Files preview pane, Quick Look and the desktop portal file chooser all use
the shared File Browser preview service. For each SVG request it lets Images
validate and retain the source before checking memory or thumbnail caches. A
disk hit uses the isolated PNG decoder. A miss renders once at the selected
128, 256, 512 or 1024 pixel tier, or at the original requested bound when it
exceeds the largest tier. The exact fractional geometry and existing cache
keys and policy markers are preserved. Pixels become eligible for publication
and storage after worker exit, verified cleanup, and a fresh check of the
open file and native path identity.

Build and stage Images first, then Thumbnails, File Browser, Files, the portal
and Viewer using the same native Release prefix. Images supplies the current
bundle contract and reproduction commands. The installer continues to own
runtime migration and protected generation selection. Use the staged runtime
explicitly for development acceptance. [Images design and acceptance](../../holonight-images/docs/sdd/shared-isolated-svg-preview/DESIGN.md)

Enable testing in the Release consumer builds and use the staged QML import and
library paths. Run the following from the umbrella checkout with an isolated
`XDG_CACHE_HOME` and `QT_QPA_PLATFORM=offscreen`:

```sh
runtime="$prefix/libexec/holonight-images/runtime"
"$files_build/tests/files-smoke" --image-runtime "$runtime" \
  --gtest_filter='PreviewService.Svg*:ThumbnailService.Svg*:QuickLookPresentationTest.Svg*'
python3 xdg-desktop-portal-holonight/scripts/private-bus.py \
  --config xdg-desktop-portal-holonight/tests/dbus-session.conf -- \
  "$portal_build/tests/portal-tests" isolatedPreviewPresentation isolatedPreviewErrors \
  isolatedSvgValidationAndGeometry --image-runtime "$runtime" --fixtures "$fixtures"
```

The portal presentation fixture directory contains 160 × 80 solid red and
blue PNGs named `01-red.png` and `02-blue.png` and a green SVG named
`03-vector.svg`. Keep the user session bus environment available for Images.
The portal test bus is independent and disables activation. Use the Images
relocated package and protected GIF tests for the raster and GIF bundle
regressions.
