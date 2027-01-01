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
            self.assertIn('src="catalog.js?v=', html)
            self.assertIn('src="preview-catalog.js?v=', html)
            self.assertLess(html.index('src="catalog.js?v='), html.index('src="preview-catalog.js?v='))
            self.assertLess(html.index('src="preview-catalog.js?v='), html.index(f'src="{app}?v='))

    def test_snapshot_is_private_and_complete(self):
        payload = atlas.read(atlas.SITE / "full-catalog.json")
        preview = atlas.read(atlas.SITE / "preview-catalog.json")
        self.assertIs(payload["private"], True)
        self.assertEqual(len(payload["rows"]), 210)
        self.assertTrue(all(row["kind"] == "source" for row in payload["rows"]))
        source = [row for row in preview["rows"] if row["kind"] == "source"]
        studio = [row for row in preview["rows"] if row["kind"] == "studio"]
        references = [row for row in preview["rows"] if row["kind"] == "reference"]
        self.assertEqual(len(source), 210)
        self.assertEqual(len(studio), 12)
        self.assertEqual(len(references), 2)
        self.assertEqual(len(preview["rows"]), 224)
        self.assertEqual(source, payload["rows"])
        images = {name for row in preview["rows"] for name in row["images"]}
        self.assertEqual(len(images), 899)
        for name in images:
            self.assertEqual(atlas.digest(atlas.SITE / name), Path(name).stem)
        for name, expected in (("full-catalog.js", payload), ("preview-catalog.js", preview)):
            js = (atlas.SITE / name).read_text(encoding="utf-8")
            self.assertEqual(json.loads(js.removeprefix("window.ATLAS=").strip().removesuffix(";")), expected)
        import sqlite3
        with sqlite3.connect(atlas.SITE / "atlas-full.sqlite") as db:
            self.assertEqual(db.execute("pragma integrity_check").fetchone()[0], "ok")
            self.assertEqual(db.execute("select count(*) from entries").fetchone()[0], 224)
            self.assertEqual(db.execute("select count(*) from entries where kind='studio'").fetchone()[0], 12)


if __name__ == "__main__":
    unittest.main()
