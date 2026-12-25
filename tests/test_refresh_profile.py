from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.refresh_profile import refresh
from scripts.site_status import render
from datetime import datetime, timezone


class RefreshTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        assets = self.root / 'assets'
        assets.mkdir()
        (assets / 'site-status.svg').write_text(render([False, True], datetime.now(timezone.utc)))
        (assets / 'commit-count.svg').write_text('<svg><title>Commits: total 12</title></svg>')
        self.readme = self.root / 'README.md'
        self.tag = '<img src="./assets/commit-count.svg" />'

    def test_install_and_repeat(self):
        self.readme.write_text(self.tag)
        refresh(self.root)
        first = self.readme.read_bytes()
        self.assertIn(b'Visit kamilolczyk.com', first)
        self.assertLess(first.index(b'href="https://kamilolczyk.com/"'), first.index(b'href="https://loomsix.com/"'))
        self.assertEqual(first.count(b'width="50%"'), 2)
        for host, state in [('kamilolczyk.com', 'OFFLINE'), ('loomsix.com', 'ONLINE')]:
            self.assertIn(state, (self.root / f'assets/status-{host}.svg').read_text())
        self.assertIn(b'alt="Commits: total 12"', first)
        refresh(self.root)
        self.assertEqual(self.readme.read_bytes(), first)

    def test_duplicate_fails_without_writing(self):
        self.readme.write_text(self.tag * 2)
        with self.assertRaises(ValueError):
            refresh(self.root)
        self.assertEqual(self.readme.read_text(), self.tag * 2)
