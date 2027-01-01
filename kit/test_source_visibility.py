"""Public presentation must not promise access to a private repository."""
import copy
import json
from pathlib import Path
import unittest

import render as R
import render_hub as H
import render_profile as P


def page():
    title = {"en": "Shop operations", "zh": "商店作業"}
    return {
        "repo": "teddashh/private-demo", "slug": "private-demo", "name": "Shop",
        "mark": "S", "title": title, "description": title,
        "hero": {"eyebrow": title, "headline": title, "lede": title,
                 "primary": {"href": "./demo/", "label": title},
                 "visual": {"type": "terminal", "title": title, "lines": []}},
        "capabilities": {"title": title, "items": []},
        "status": {"title": title}, "facts": [], "language": "PHP",
        "license": {"href": "LICENSE", "label": {"en": "License", "zh": "授權"}},
    }


class SourceVisibilityTests(unittest.TestCase):
    def test_public_default_keeps_repository_links_and_metadata(self):
        public = page()
        self.assertEqual(R.validate(public), [])
        default = R.render_page(public, {})
        self.assertIn('"codeRepository": "https://github.com/teddashh/private-demo"', default)
        self.assertIn('/private-demo/blob/main/LICENSE', default)
        public["source_visibility"] = "public"
        self.assertEqual(default, R.render_page(public, {}))

    def test_private_page_retains_demo_and_language_but_omits_derived_links(self):
        private = page() | {"source_visibility": "private"}
        self.assertEqual(R.validate(private), [])
        rendered = R.render_page(private, {})
        self.assertNotIn("github.com/teddashh/private-demo", rendered)
        self.assertNotIn('"codeRepository"', rendered)
        self.assertNotIn('"programmingLanguage"', rendered)
        self.assertIn('"@type": "SoftwareApplication"', rendered)
        self.assertIn('href="./demo/"', rendered)
        self.assertIn("Private source", rendered)
        self.assertIn("原始碼不公開", rendered)
        self.assertIn('data-language="zh"', rendered)

    def test_private_page_can_link_a_public_license(self):
        private = page() | {"source_visibility": "private"}
        private["license"]["href"] = "https://example.org/license"
        self.assertIn('href="https://example.org/license"', R.render_page(private, {}))

    def test_hub_and_every_profile_surface_omit_private_source_and_badges(self):
        hub = json.loads((Path(__file__).parent.parent / "hub.json").read_text())
        private = hub["groups"][0]["projects"][0]
        private.update(slug="private-demo", repo="teddashh/private-demo", source_visibility="private")
        private.pop("links", None)
        self.assertEqual(H.validate(hub), [])
        for rendered in [H.render_card(private), H.render_hub(hub), P.badges(private),
                         P.row(private, "en"), P.row(private, "zh"), P.pointer(private),
                         P.directory(hub), P.readme_block(hub, "en"), P.readme_block(hub, "zh")]:
            self.assertNotIn("github.com/teddashh/private-demo", rendered)
            self.assertNotIn("shields.io/github/stars/teddashh/private-demo", rendered)
            self.assertNotIn("shields.io/github/v/release/teddashh/private-demo", rendered)
        self.assertIn("/private-demo/", H.render_card(private))
        public = copy.deepcopy(private)
        public.pop("source_visibility")
        self.assertIn("github.com/teddashh/private-demo", H.render_card(public))
        self.assertIn("/stargazers", P.badges(public))

    def test_invalid_visibility_is_rejected(self):
        hub = json.loads((Path(__file__).parent.parent / "hub.json").read_text())
        for invalid in [None, False, "Private", "hidden", 1]:
            with self.subTest(value=invalid):
                self.assertTrue(any("source_visibility" in error for error in
                                    R.validate(page() | {"source_visibility": invalid})))
                hub["groups"][0]["projects"][0]["source_visibility"] = invalid
                self.assertTrue(any("source_visibility" in error for error in H.validate(hub)))


if __name__ == "__main__":
    unittest.main()
