// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtTest
import HolonightShell

TestCase {
    id: test
    name: "LauncherPerformance"
    when: windowShown
    visible: true
    width: 1200
    height: 800

    Component {
        id: surface
        Launcher { width: 1200; height: 800 }
    }

    function test_openSearchScroll() {
        const entries = []
        for (let i = 0; i < 120; ++i)
            entries.push({name: "App " + i, desktopFile: "app" + i + ".desktop"})
        LauncherService.seedResults(entries)
        for (let cycle = 0; cycle < 10; ++cycle) {
            LauncherService.setQuery("")
            LauncherService.setSelectedIndex(0)
            const start = Date.now()
            const launcher = surface.createObject(test)
            verify(launcher)
            verify(waitForRendering(launcher))
            const opened = Date.now()
            LauncherService.setQuery("app")
            const list = findChild(launcher, "launcherSearchList")
            verify(list)
            verify(waitForRendering(launcher))
            const searched = Date.now()
            for (let step = 0; step < 25; ++step)
                keyClick(Qt.Key_Down)
            compare(LauncherService.selectedIndex, 25)
            verify(waitForRendering(launcher))
            tryVerify(() => list.contentY > list.originY)
            console.log("M13D", cycle, opened - start, searched - opened, Date.now() - searched)
            keyClick(Qt.Key_Return)
            compare(LauncherService.lastLaunchedIndex, 25)
            launcher.destroy()
            wait(0)
        }
    }
}
