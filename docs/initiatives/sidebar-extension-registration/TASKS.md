# Sidebar Extension Registration Tasks

| Owner | Work package | State |
|---|---|---|
| Outage Watch | Deliver the standalone daemon and the private tab. | Local acceptance passed |
| HoloNight Shell | Implement the shared sidebar registry and explicitly enabled local extension loading. | Native build and focused QML checks passed |
| HoloNight umbrella | Verify built-in navigation, private tab loading without a rebuild, and daemon restart recovery. | Local QML and D-Bus acceptance passed |

On 2026-12-09, the fixture and controlled-clock tests passed. The desktop notification service acknowledged one reminder, and restarting the daemon with the same fixture did not replay it. The daemon published group `2.1` as fresh over D-Bus, with 20:00 to 21:00 Kyiv time matching the operator's live publication. Both the plain JSON response and the JSON-LD collection normalized to that interval.

The offscreen Shell QML harness selected all built-in tab IDs, loaded the enabled private tab from a staged path, skipped the disabled entry, and rejected a duplicate built-in ID. On a private D-Bus session the tab showed the schedule, reported service unavailability after daemon shutdown, and recovered after daemon restart.
