"""Check the shipped Skill against the author's catalog, both in-tree and standalone."""
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import atlas
import build_skill


def load_script(path):
    spec = importlib.util.spec_from_file_location("atlas_skill_find", path / "scripts/find.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


class SkillTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = atlas.read(atlas.SITE / "full-catalog.json")["rows"]
        cls.module = load_script(build_skill.BASE)
        cls.temp = TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.folder = Path(cls.temp.name) / "sunall-prompts"
        with ZipFile(build_skill.PACKAGE) as archive:
            for name in build_skill.FILES:
                atlas.write(cls.folder / name, archive.read("sunall-prompts/" + name))
        cls.standalone = load_script(cls.folder)

    def test_guide_matches_counts_and_example_links(self):
        text = (build_skill.BASE / "SKILL.md").read_text(encoding="utf-8")
        build_skill.check_guide(self.rows, text)
        for section in text.split("\n### ")[1:]:
            self.assertIn("\n> ", section)

    def test_repo_searches_full_snapshot(self):
        path = self.module.locate()
        self.assertEqual(path, atlas.SITE / "full-catalog.json")
        found = self.module.search(path, category="交通出行", query="列车", full=True)
        self.assertEqual(found["matches"], 3)
        for item in found["items"]:
            original = next(r for r in self.rows if r["id"] == item["id"])
            self.assertEqual(item["prompt"], original["prompt"])
            self.assertEqual(len(item["files"]), len(original["images"]))

    def test_bundled_index_has_no_source_bodies(self):
        index = atlas.read(self.standalone.locate())
        self.assertTrue(index["index_only"])
        self.assertEqual(index, build_skill.index_data(self.rows))
        for row in index["rows"]:
            self.assertFalse({"prompt", "images", "note", "pairing"} & row.keys())

    def test_all_categories_work_in_extracted_package(self):
        both = (self.module, self.standalone)
        for m in both:
            data = m.search(m.locate(), limit=0)
            self.assertEqual(data["matches"], 210)
            self.assertEqual(len(data["categories"]), 13)
            self.assertEqual(m.search(m.locate(), kind="prompt", limit=0)["matches"], 193)
            self.assertEqual(m.search(m.locate(), kind="note", limit=0)["matches"], 17)
            for category in data["categories"]:
                result = m.search(m.locate(), category=category, kind="prompt")
                self.assertTrue(result["items"])
                self.assertTrue(all(x["category"] == category for x in result["items"]))

    def test_daily_selection_is_aligned_and_skips_notes(self):
        def ids(module, day):
            matches = module.search(module.locate(), daily=True, limit=50, day=day)["items"]
            self.assertEqual(len(matches), 13)
            self.assertTrue(all(x["type"] == "prompt" for x in matches))
            return {x["category"]: x["id"] for x in matches}
        self.assertEqual(ids(self.module, 12), ids(self.standalone, 12))
        self.assertNotEqual(ids(self.module, 12), ids(self.module, 13))

    def test_lookup_and_legacy_templates(self):
        m = self.standalone
        result = m.search(m.locate(), key="3362919-1-3", full=True)
        self.assertTrue(result["index_only"])
        self.assertEqual(result["items"][0]["atlas_url"], m.SITE + "#3362919-1-3")
        self.assertNotIn("prompt", result["items"][0])
        self.assertEqual(m.search(m.TEMPLATES, limit=0)["matches"], 14)
        self.assertNotIn("{主体}", m.search(m.TEMPLATES, key="studio-train")["items"][0]["prompt"])

    def test_download_is_current(self):
        with ZipFile(build_skill.PACKAGE) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(set(archive.namelist()), {"sunall-prompts/" + n for n in build_skill.FILES})
            for name in build_skill.FILES:
                self.assertEqual(archive.read("sunall-prompts/" + name), (build_skill.BASE / name).read_bytes())
        self.assertEqual(atlas.read(self.module.TEMPLATES), atlas.read(atlas.SITE / "catalog.json"))


if __name__ == "__main__":
    unittest.main()
