"""Keep installed providers ahead of the applications that consume them."""

import configparser
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from install_catalog import ASSET_ONLY_SUBMODULES, CATALOG, select


class InstallOrder(unittest.TestCase):
    def test_every_submodule_is_classified_exactly_once(self):
        config = configparser.ConfigParser()
        config.read(ROOT / ".gitmodules")
        self.assertCountEqual([*CATALOG, *ASSET_ONLY_SUBMODULES],
                              [config[section]["path"] for section in config.sections()])

    def test_all_dependency_edges_precede_consumers(self):
        order = list(CATALOG)
        for consumer, component in CATALOG.items():
            for provider in component.dependencies:
                self.assertLess(order.index(provider), order.index(consumer))

    def test_system_services_provider_precedes_qt(self):
        order = list(CATALOG)
        self.assertLess(order.index("holonight-system-services"), order.index("holonight-qt"))

    def test_search_provider_precedes_files(self):
        order = list(CATALOG)
        self.assertLess(order.index("holonight-search"), order.index("holonight-files"))

    def test_thumbnail_provider_precedes_consumers(self):
        order = list(CATALOG)
        provider = order.index("holonight-thumbnails")
        self.assertLess(order.index("holonight-images"), provider)
        self.assertLess(provider, order.index("holonight-files"))
        self.assertLess(provider, order.index("holonight-viewer"))

    def test_portal_backend_follows_installed_providers(self):
        order = list(CATALOG)
        backend = order.index("xdg-desktop-portal-holonight")
        for provider in ("holonight-qt", "holonight-search", "holonight-file-browser", "holonight-screenshot"):
            self.assertLess(order.index(provider), backend)
            self.assertIn(provider, CATALOG["xdg-desktop-portal-holonight"].dependencies)

    def test_portal_scoped_selection(self):
        screenshot = "holonight-screenshot"
        portal = "xdg-desktop-portal-holonight"
        self.assertEqual(select([portal], {screenshot}), [portal])
        self.assertEqual(select([screenshot], set()), [screenshot])
        self.assertEqual(select([screenshot], {portal}), [screenshot, portal])
        self.assertEqual(select([portal, screenshot], set()), [screenshot, portal])
        self.assertIn("HOLONIGHT_PORTAL_SCREENSHOT=ON", CATALOG[portal].options)
        self.assertIn("HOLONIGHT_PORTAL_ACCESS=ON", CATALOG[portal].options)
