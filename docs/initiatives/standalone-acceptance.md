# Standalone acceptance

[Screenshot’s change record](../../holonight-screenshot/docs/aidlc/2026-12-05-standalone-acceptance.md)
describes its pinned Arch gate and installed capture consumer. Screenshot uses
the same image digest and launcher as the other registered components. Its
integration check builds against a disposable Release installation, and the
umbrella builds and tests against the component revisions in its gitlinks.

The umbrella’s preview regressions use disposable provider and workload
fixtures, tracked transform excerpts, and scoped Python imports. The historical
experiment tools still verify the original evidence when run against it.

Verify each registered component with `task check:integration`. Verify the
umbrella with the candidate gitlinks using its own `task check:integration`.
The acceptance refresh also verifies the published Qt icon-cache merge and pins
the acceptance fixes in Images, System Services, Viewer, Shell, and the portal.
Publish changed components before publishing the umbrella revision that pins them.
Images and System Services precede their application consumers.
