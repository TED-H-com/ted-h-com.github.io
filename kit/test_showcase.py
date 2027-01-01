"""Regressions for publishing a local, read-only demo on both hub hosts."""
from pathlib import Path
import tempfile
import unittest

import render as R
import render_hub as H
import showcase


class ShowcaseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.project = dict(slug="Shop", source_visibility="private", hosted=True)
        self.site = self.root / "site"
        (self.site / "demo/assets").mkdir(parents=True)
        (self.site / "shots").mkdir()
        self.index = self.site / "index.html"
        self.index.write_text('<link href="https://teddashh.github.io/Shop/">Private source'
                              '<a href="./demo/">Demo</a><img src="shots/buyer.png">')
        (self.site / "shots/buyer.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        for name in ["app.js", "styles.css", "lang.js", "logo.svg", "favicon.svg"]:
            (self.site / name).write_text("placeholder")
        self.demo = self.site / "demo/index.html"
        self.demo.write_text("""<meta content="connect-src 'none'; form-action 'none'">
            <script src="./assets/main-Dd12_-3A.js"></script>""")
        self.chunk = self.site / "demo/assets/main-Dd12_-3A.js"
        self.chunk.write_text('import("./buyer-Ab1234CD.js")')
        (self.site / "demo/assets/buyer-Ab1234CD.js").write_text("buyer()")

    def test_both_hosts_use_local_pages_without_redirects(self):
        old = H.SITE_ROOT
        self.addCleanup(setattr, H, "SITE_ROOT", old)
        for owner in ("ted-h-com", "teddashh"):
            H.SITE_ROOT = f"https://{owner}.github.io"
            self.assertEqual(H.project_pages(self.project), {"en": "/Shop/", "zh": "/Shop/?lang=zh-TW"})
            self.assertEqual(H.moved_pages({"groups": [{"projects": [self.project]}]}), {})

    def test_import_only_reachable_static_assets(self):
        for name in ("page.json", ".env", "shots/extra.png", "demo/assets/extra-12345678.js",
                     "demo/assets/main-Dd12_-3A.js.map"):
            (self.site / name).write_text("never publish this")
        files = showcase.collect(self.site, self.project)
        self.assertIn("shots/buyer.png", files)
        self.assertIn("demo/assets/buyer-Ab1234CD.js", files)
        self.assertNotIn(b"never publish this", files.values())
        dest = self.root / "rendered"
        showcase.write(dest, files)
        self.assertEqual(files, showcase.collect(dest, self.project))

    def test_missing_asset_or_symlink_rejected(self):
        self.chunk.unlink()
        with self.assertRaises(R.PageError):
            showcase.collect(self.site, self.project)
        self.chunk.symlink_to(self.index)
        with self.assertRaises(R.PageError):
            showcase.collect(self.site, self.project)

    def test_reject_source_reference_or_source_map(self):
        for text in ("//# sourceMappingURL=data:application/json", "https://github.com/teddashh/Shop"):
            self.chunk.write_text(text)
            with self.assertRaises(R.PageError):
                showcase.collect(self.site, self.project)

    def test_reject_live_demo_or_path_escape(self):
        for slug in ("..", "../Shop", "/Shop"):
            with self.assertRaises(R.PageError):
                showcase.collect(self.site, self.project | {"slug": slug})
        self.demo.write_text(self.demo.read_text().replace("connect-src 'none'", "connect-src *"))
        with self.assertRaises(R.PageError):
            showcase.collect(self.site, self.project)


if __name__ == "__main__":
    unittest.main()
