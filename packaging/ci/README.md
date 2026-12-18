# Shared development and acceptance image

Every component and the umbrella pins the same image in `scripts/ci/image.txt`.
The current digest is the existing full Arch environment, dated 2026/11/27, including
Clang 23, Qt 6.12.1, REUSE, testing tools and the separately packaged QMarkdown provider.
Native builds can use newer installed tools; container acceptance defines the gate.

The umbrella checks image pins for every component declared in `.gitmodules`.
Unregistered local checkouts are outside this check and may use other build tools.
In this Arch snapshot, `qt6-base` also supplies Qt Wayland client libraries, private
development files and scanner tools; a separate `qt6-wayland` package is not needed.

Build the next image from the umbrella root:

```sh
docker build -f packaging/ci/Dockerfile.arch -t holonight-development .
```

There is one package list, `arch.packages`, one dated Arch archive and one Dockerfile.
QMarkdown is built by the existing `packaging/qmarkdown/PKGBUILD` and installed with
pacman. It stays outside umbrella installer ownership. Runtime acceptance starts fresh
containers from the same image and copies only staged payloads into them.

Refresh the archive date and base digest deliberately. Verify the new image, publish
when authorized, resolve its registry digest, then update every `scripts/ci/image.txt`
together. Never replace pins with mutable tags or invent a digest for an unpublished image.
Logs print the exact image, compiler, Qt and tool versions for local and GitHub checks.
The existing digest remains in use until a replacement is built and verified.
The development target checks the complete ELF dependency closure of both KDE AVIF
and HEIF plugins, including the FFmpeg library loaded dynamically by HEIF. Qualify a replacement with Images' isolated decoding, staged
runtime bundle and installed consumer checks before publication. Use an immutable
local image ID with `holonight-images/scripts/ci/container.py integration --image-id`.
Then refresh the shared registry pins, test Images and Thumbnails before File Browser,
and test Viewer, Files and the portal against their own pinned providers. The umbrella
checks workflow syntax and synchronized quality helpers before ecosystem integration.

`task check` automatically acquires the image and pinned provider sources, then runs
without networking. Docker, Python 3, Git and tar are the host launcher prerequisites.
No separate preparation command or binary cache is required.

The published image includes AppStreamQt, `archlinux-appstream-data` and `kimageformats`
for Packages icon acceptance. Component acceptance checks these dependencies read-only and requires
successful staged JPEG XL decoding. Before publishing, use Packages' explicit
`--image-id sha256:...` override to test an immutable local image; keep registry pins
unchanged until authorized publication.
