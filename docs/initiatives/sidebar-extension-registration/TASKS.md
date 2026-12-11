# Sidebar Extension Registration Tasks

| Owner | Work package | State |
|---|---|---|
| HoloNight Shell | Implement the shared sidebar registry and explicitly enabled local extension loading. | Native build and focused QML checks passed |
| HoloNight umbrella | Verify built-in navigation and staged extension loading without a rebuild. | Local QML acceptance passed |

The offscreen Shell QML harness selected all built-in tab IDs, loaded the enabled tab from a staged path, skipped the disabled entry, and rejected a duplicate built-in ID.

The staged extension also exercised absolute and manifest-relative SVG paths, both sidebar foreground colors, and the fallback for absent, missing, and malformed artwork. Built-in and legacy registrations kept their existing icons.
