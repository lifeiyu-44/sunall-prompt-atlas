import sys
import tempfile
import unittest
from zipfile import ZipFile, ZIP_STORED
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import atlas
from bundle import bundle


class TestPack(unittest.TestCase):
    def test_zip_only_current_items(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            dest=base/"album"
            target=base/"read.zip"
            art=atlas.SITE/"art/studio.webp"
            img=f"art/{atlas.digest(art)}.webp"
            atlas.write(dest/img,art.read_bytes())
            r=dict(id="321-1-2",kind="source",title="样片",category="测试",date="2026-01-01",
                   tags=["样例"],images=[img],url="https://linux.do/t/topic/321/1",
                   author="sunall",note="模拟数据",prompt="示例文字")
            atlas.render([r],dest,True)
            atlas.write(dest/"art/other.png",b"not in catalog")
            atlas.write(dest/"history/other.json",b"not in catalog")
            bundle(dest,target)
            with ZipFile(target) as z:
                self.assertIsNone(z.testzip())
                self.assertIn("sunall-local/catalog.json",z.namelist())
                self.assertIn("sunall-local/"+img,z.namelist())
                self.assertTrue(all(i.compress_type==ZIP_STORED for i in z.infolist()))
                self.assertTrue(all("other" not in i for i in z.namelist()))
                self.assertEqual(z.read("sunall-local/"+img),art.read_bytes())
            with self.assertRaises(ValueError):bundle(dest,atlas.ROOT/"secret.zip")

    def test_reject_public_album(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                bundle(atlas.SITE,Path(tmp)/"read.zip")
