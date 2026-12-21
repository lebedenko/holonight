# Linked SVG documents in Viewer

Build and stage installed packages in this order.

1. [Images isolated linked SVG contract](../../../holonight-images/docs/sdd/isolated-linked-svg/DESIGN.md) at local commit `8b373e5` provides discovery and rendering from bytes.
2. [File Browser source capture](../../../holonight-file-browser/docs/sdd/svg-source-capture/DESIGN.md) pins and validates files on the caller's worker.
3. [Viewer document ownership](../../../holonight-viewer/docs/sdd/linked-svg/DESIGN.md) retains one immutable source per successful open.

Verify Core-only and installed consumers, staged and relocated Viewer,
protected generation changes, pixel comparisons, worker cleanup and syscall
traces. The grid and passive previews are outside this migration. Publication,
pins and deployment remain separate decisions.
