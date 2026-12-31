import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import import_local
import atlas


class TestImport(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.folder=Path(t.name)/"input"
        self.site=Path(t.name)/"album"
        self.folder.mkdir()
        self.item=dict(slot=1,title="样片",category="静物",text="item.txt",images=["shot.webp"])
        self.rec=dict(author="sunall",topic="合成测试",url="https://linux.do/t/topic/999/3",
                      date="2026-01-01",groups=[self.item])
        atlas.write(self.folder/"item.txt","拍一张桌面静物。")
        atlas.write(self.folder/"shot.webp",(atlas.SITE/"art/studio.webp").read_bytes())

    def run_import(self,save=True):
        atlas.write(self.folder/"posts.json",json.dumps([self.rec]))
        return import_local.import_bundle(self.folder,self.site,save)

    def test_dry_run(self):
        self.run_import(False)
        self.assertFalse(self.site.exists())

    def test_import_and_readback(self):
        result=self.run_import()
        self.assertEqual(result[0]["id"],"999-3-1")
        self.assertEqual(result[0]["prompt"],"拍一张桌面静物。")
        self.assertEqual(len(result[0]["images"]),1)
        self.assertTrue((self.site/result[0]["images"][0]).exists())
        self.assertEqual(self.run_import(),result)
        atlas.write(self.folder/"item.txt","编辑过的文字")
        self.assertEqual(self.run_import()[0]['prompt'],"编辑过的文字")
        self.assertTrue((self.site/"history").exists())

    def test_reject_missing(self):
        self.item['images']=['missing.jpg']
        with self.assertRaises(ValueError):self.run_import()
        self.assertFalse(self.site.exists())

    def test_reject_traversal(self):
        self.item['text']='../photo.png'
        with self.assertRaises(ValueError):self.run_import()
        self.assertFalse(self.site.exists())

    def test_reject_non_photo(self):
        self.item["images"]=["item.txt"]
        with self.assertRaises(ValueError):self.run_import()

    def test_reject_public(self):
        self.site=atlas.SITE
        with self.assertRaises(ValueError):self.run_import()
