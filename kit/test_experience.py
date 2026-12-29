"""The Experience page: optional, rendered for both hosts, fed from kit/ (standard library).

The personal host copies only hub.json, the READMEs, LICENSE and kit/ from this
repository before it renders. A page whose text or drawings lived anywhere else
would be missing there, so these tests render from a root that holds nothing
but hub.json and kit/experience*.
"""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import render_hub as H

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'kit' / 'experience.json'
DRAWINGS = ROOT / 'kit' / 'experience'


def fresh_root(folder, with_page):
    root = Path(folder)
    shutil.copyfile(ROOT / 'hub.json', root / 'hub.json')
    if with_page:
        (root / 'kit').mkdir()
        shutil.copyfile(DATA, root / 'kit' / 'experience.json')
        shutil.copytree(DRAWINGS, root / 'kit' / 'experience')
    return root


class ExperienceTests(unittest.TestCase):
    def test_no_data_no_page(self):
        with tempfile.TemporaryDirectory() as d:
            root = fresh_root(d, with_page=False)
            self.assertEqual(H.main(['render_hub.py', str(root)]), 0)
            site = root / 'site'
            self.assertFalse((site / 'experience').exists())
            self.assertNotIn('href="experience/"', (site / 'index.html').read_text())
            self.assertNotIn('/experience/', (site / 'sitemap.xml').read_text())
            self.assertNotIn('.xp-figure', (site / 'styles.css').read_text())

    @unittest.skipUnless(DATA.exists(), 'this checkout has no Experience page')
    def test_page_on_both_hosts(self):
        with tempfile.TemporaryDirectory() as d:
            root = fresh_root(d, with_page=True)
            for host in ('teddashh', 'ted-h-com'):
                self.assertEqual(H.main(['render_hub.py', str(root), '--site-owner', host]), 0)
                site = root / 'site'
                origin = f'https://{host}.github.io'
                page = (site / 'experience' / 'index.html').read_text()
                self.assertIn(f'<link rel="canonical" href="{origin}/experience/">', page)
                self.assertIn('href="experience/"', (site / 'index.html').read_text())
                self.assertIn(f'<loc>{origin}/experience/</loc>', (site / 'sitemap.xml').read_text())
                self.assertIn('.xp-figure', (site / 'styles.css').read_text())
                for name in H.XP.DRAWING_FILES:
                    self.assertIn(f'src="{name}"', page)
                    drawing = site / 'experience' / name
                    self.assertTrue(drawing.is_file())
                    # the hub's rule for every image it serves: small, and no comments
                    self.assertLess(drawing.stat().st_size, 5000)
                    self.assertNotIn('<!--', drawing.read_text())

    @unittest.skipUnless(DATA.exists(), 'this checkout has no Experience page')
    def test_text_rules_stop_the_render(self):
        with tempfile.TemporaryDirectory() as d:
            root = fresh_root(d, with_page=True)
            data = json.loads(DATA.read_text())
            data['title']['en'] += ' \u2014 draft'   # an em dash, written as an escape so this file holds none
            (root / 'kit' / 'experience.json').write_text(json.dumps(data, ensure_ascii=False))
            self.assertEqual(H.main(['render_hub.py', str(root)]), 1)
            self.assertFalse((root / 'site').exists())


if __name__ == '__main__':
    unittest.main()
