"""线上预览快照的离线校验。"""
from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import atlas


class TestPreview(unittest.TestCase):
    def test_pages_load_full_snapshot_before_app(self):
        for name, app in (("index.html", "app.js"), ("prompts.html", "prompts.js")):
            html = (atlas.SITE / name).read_text(encoding="utf-8")
            self.assertLess(html.index('src="catalog.js"'), html.index('src="full-catalog.js"'))
            self.assertLess(html.index('src="full-catalog.js"'), html.index(f'src="{app}"'))

    def test_snapshot_is_private_and_complete(self):
        payload = atlas.read(atlas.SITE / "full-catalog.json")
        self.assertIs(payload["private"], True)
        self.assertEqual(len(payload["rows"]), 210)
        images = {name for row in payload["rows"] for name in row["images"]}
        self.assertEqual(len(images), 899)
        for name in images:
            self.assertEqual(atlas.digest(atlas.SITE / name), Path(name).stem)
        js = (atlas.SITE / "full-catalog.js").read_text(encoding="utf-8")
        self.assertEqual(json.loads(js.removeprefix("window.ATLAS=").strip().removesuffix(";")), payload)
        self.assertTrue((atlas.SITE / "atlas-full.sqlite").is_file())


if __name__ == "__main__":
    unittest.main()
