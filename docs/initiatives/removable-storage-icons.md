# Removable storage and icon resolution

## Contracts and delivery order

1. [System Services](../../holonight-system-services/docs/sdd/udisks2-storage/README.md)
   preserves the raw UDisks drive evidence and clears invalidated rotation rates
   while keeping row IDs stable.
2. [Devices](../../holonight-icons/docs/devices-design.md) and
   [Status](../../holonight-icons/docs/status-design.md) provide matching names
   in both themes. Reserve the trident for status and the enclosure for unknown
   hardware. Keep historical aliases for installed consumers.
3. [Qt Icons and Core](../../holonight-qt/docs/sdd/icon-lookup/README.md)
   expose the matched name and artwork. Single names shorten, lists are exact
   and ordered. Deferred and synchronous visuals track theme and file changes.
4. [Shell](../../holonight-shell/docs/sdd/storage-device-icons.md) keeps its
   local exact selection until a separate migration after the Qt release.
   Unknown drives and exhausted device lists try neutral symbolic then ordinary
   artwork. No neutral match leaves the header without artwork.

## Integration acceptance

Build native providers and run their installed consumers. Install into a fresh
prefix and stage both themes with `holonight-icons/scripts/stage.py --destdir`.
Configure Shell against those installed packages and put the staged data root
first. Run storage, notification, header, status slot and popup sizing tests.
At 1× and 2× check 22, 24, 32 and 48 logical pixels, including original,
semantic and muted output. Check both HoloNight variants, all three Papirus
variants, Breeze light and dark and Adwaita with hicolor fallback. Confirm
neutral unknown drives separately from status and SSD lookup.

On a live desktop change themes, fallback and artwork with the popup open.
Check focus and expansion, volume operations, notifications and the muted empty
state after final removal. Publication and live installation require separate
authorization. Pin only verified published revisions, then repeat integration
at those revisions.
