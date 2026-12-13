# Sandboxed AVIF and HEIF rollout

The [Images design](../../holonight-images/docs/sdd/sandboxed-still-images/DESIGN.md)
describes the decoder and runtime contract. Viewer discovers AVIF, HEIF, HEIC and
HIF in its open dialog and browsing grid. Files discovers the same suffixes in
its grid and enables AVIF and HEIF previews for its sidebar and Quick Look
through File Browser. AVIF and HEIF disk cache reuse requires a matching source
revision from a qualified decode to keep externally cached HDR previews out of
these paths. The portal retains its existing preview eligibility.

Stage Images, Thumbnails, File Browser, Viewer, Files and the desktop portal
together through the umbrella installer in dependency order. The new bundle can
exceed the 128 MiB ceiling in older statically linked consumers. Rebuild the
consumers before activating the new runtime. Use a disposable root for local
installation and verify relocated decoding, both applications and the portal
with that staged runtime.

Local acceptance installed all six components and their providers into a
disposable root. The bundle measured 137,798,240 bytes (131.415 MiB) across
76 files. The relocated Images consumer exercised AVIF, HEIF, existing raster
formats, GIF and SVG. Viewer exercised open, navigation and the grid for all
four suffixes. Files exercised pane and Quick Look previews, grid generation,
memory and disk reuse, and cancellation. The portal continued to preview
its existing PNG and SVG fixtures. Missing and tampered plugins failed
closed. Rebuilt consumers also decoded PNG, JPEG and GIF from the previous
bundle with the same SVG protocol.
