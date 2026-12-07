# Sandboxed GIF qualification

The [Images design note](../../holonight-images/docs/sdd/giflib-qualification/DESIGN.md)
records the Qt 6.12.1 failure, GIFLIB candidate identity, fixture results and
sandbox scope evidence. The [shared CI recipe](../../packaging/ci/README.md)
defines the environment used to retest the stock Qt GIF plug-in.

GIFLIB passed private qualification. The next milestone starts with the Images
provider. It owns captured source bytes, the sandboxed sequential session,
premultiplied frames, raw delays, intrinsic loop facts, restart, and distinct
end or error results. Viewer consumes that installed API and owns timing, loop
scheduling and one-frame look-ahead.

Verify the installed Images package and runtime bundle before staging Viewer
against it. Integration checks need to cover exact frames, raw delay transport,
finite and infinite playback, restart, end handling and cancellation during
decode. Viewer changes belong to that subsequent milestone.

## Installed provider milestone

The [installed GIF session design](../../holonight-images/docs/sdd/isolated-gif-session/DESIGN.md)
defines the Images API and local package acceptance. The umbrella installer
declares `giflib` before building Images against host libraries. Images bundles
and verifies that runtime library and advertises the GIF protocol capability.
Viewer adoption follows provider staging and compatibility verification.
