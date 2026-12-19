# Command palette integration

Install [the Qt provider](../holonight-qt/docs/sdd/command-palette.md) into
a development prefix before building [Files](../holonight-files/docs/sdd/command-palette.md).
Put the prefix first in CMAKE_PREFIX_PATH and its lib/qt6/qml directory first
in QML_IMPORT_PATH. Verify the installed Qt package, Core isolation, both
runtime styles, Files command tests and the portable Files smoke lane.

The chooser and Viewer can each supply their own command catalog and popup
eligibility rules. Keep chooser acceptance and Viewer shortcut metadata local.
Shell can bind its existing launcher to HnCommandModel directly. A future
launcher integration needs to expand the Apps/Clipboard boolean to a mode enum
and strip mode prefixes before setting query. The launcher owns its mode
selector, slash commands, dismissal and presentation.
