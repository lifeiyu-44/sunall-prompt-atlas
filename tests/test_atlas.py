"""离线回归，不访问论坛，不需要浏览器或账号。"""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import atlas


def sample(**changes):
    r = dict(id="100-2-1", kind="source", title="示例", category="测试", date="2026-01-01",
             tags=["测试"], images=[], url="https://linux.do/t/topic/100/2",
             author="sunall", note="合成测试数据", prompt="第一行\n第二行")
    return dict(r,**changes)


class TestAtlas(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.site=Path(t.name)/"site"

    def test_same_batch_is_idempotent(self):
        r=sample()
        self.assertEqual(atlas.merge([r],[r]),[r])

    def test_edit_preserves_unrelated_records(self):
        extra=sample(id="100-2-2")
        self.assertEqual(atlas.merge([sample(),extra],[sample(prompt="新版")]),[sample(prompt="新版"),extra])

    def test_reject_empty_batch(self):
        with self.assertRaises(ValueError): atlas.merge([sample()],[])

    def test_reject_duplicate(self):
        with self.assertRaises(ValueError): atlas.merge([],[sample(),sample()])

    def test_no_implicit_photo_drop(self):
        with self.assertRaises(ValueError): atlas.merge([sample(images=["x"])],[sample()])

    def test_publication_requires_provenance(self):
        with self.assertRaises(ValueError): atlas.validate([sample()],self.site)
        atlas.validate([sample(permission="合成测试记录")],self.site)

    def test_no_reference_carries_source(self):
        with self.assertRaises(ValueError):atlas.validate([sample(kind="reference")],self.site)

    def test_no_personal_links(self):
        for url in ["https://linux.do/t/topic/100/2?u=example","https://linux.do.example/t/topic/100/2","javascript:void(0)"]:
            with self.assertRaises(ValueError):atlas.validate([sample(url=url)],self.site,True)

    def test_require_target_author(self):
        for row in [sample(id="100-3-1"),sample(author="other"),sample(cookie="secret")]:
            with self.assertRaises(ValueError):atlas.validate([row],self.site,True)

    def test_reject_external_and_parent_media(self):
        for img in ["../secret.jpg","https://example.com/1.png","art/script.js"]:
            with self.assertRaises(ValueError):atlas.validate([sample(images=[img])],self.site,True)

    def test_media_digest(self):
        b=b"fixture"
        name="art/"+hashlib.sha256(b).hexdigest()+".png"
        atlas.write(self.site/name,b)
        atlas.validate([sample(images=[name])],self.site,True)
        atlas.write(self.site/name,b+"more".encode())
        with self.assertRaises(ValueError): atlas.validate([sample(images=[name])],self.site,True)

    def test_private_and_public_separate(self):
        with self.assertRaises(ValueError): atlas.update(atlas.SITE,[sample()])

    def test_sqlite_matches_and_history(self):
        atlas.update(self.site,[sample()])
        original=(self.site/"catalog.json").read_bytes()
        atlas.update(self.site,[sample()])
        self.assertFalse((self.site/"history").exists())
        atlas.update(self.site,[sample(prompt="已改动")])
        self.assertEqual(next((self.site/"history").glob("*.json")).read_bytes(),original)
        with sqlite3.connect(self.site/"atlas.sqlite") as db:
            self.assertEqual(db.execute("select prompt from entries").fetchone()[0],"已改动")
            self.assertEqual(db.execute("pragma integrity_check").fetchone()[0],"ok")
        db.close()
        with self.assertRaises(ValueError):atlas.update(self.site,[sample(author="other")])
        self.assertEqual(atlas.read(self.site/"catalog.json")["rows"][0]["prompt"],"已改动")

    def test_text_does_not_become_html(self):
        text='</script>\n<script>alert(1)</script>'
        atlas.update(self.site,[sample(prompt=text)])
        self.assertNotIn("</script>",(self.site/"catalog.js").read_text(encoding="utf8"))
        self.assertEqual(atlas.read(self.site/"catalog.json")["rows"][0]["prompt"],text)

    def test_public_exports(self):
        expected=atlas.read(atlas.ROOT/"data/studio.json")+atlas.read(atlas.ROOT/"data/catalog.json")
        payload=atlas.read(atlas.SITE/"catalog.json")
        self.assertFalse(payload["private"])
        js=(atlas.SITE/"catalog.js").read_text(encoding="utf8")
        self.assertEqual(json.loads(js.removeprefix("window.ATLAS=").strip().removesuffix(";")),payload)
        self.assertEqual(payload["rows"],expected)
        with sqlite3.connect(f"{(atlas.SITE/'atlas.sqlite').as_uri()}?mode=ro",uri=True) as con:
            self.assertEqual([json.loads(d) for d, in con.execute("select data_json from entries order by rowid")],expected)
        con.close()

    def test_daily_variants(self):
        from datetime import datetime, timezone, timedelta
        day=datetime.now(timezone(timedelta(hours=8))).date()
        n=(day-datetime(1970,1,1).date()).days
        rows=atlas.read(atlas.ROOT/"data/studio.json")
        with sqlite3.connect(f"{(atlas.SITE/'atlas.sqlite').as_uri()}?mode=ro",uri=True) as db:
            self.assertEqual(db.execute("select count(*),count(distinct prompt) from variants").fetchone(),(len(rows)*60,len(rows)*60))
            actual=dict(db.execute("select entry,prompt from today"))
            self.assertEqual(len(actual),len(rows))
            for r in rows:
                i=n+r["tile"]
                p=r["prompt"].replace("{主体}",r["ideas"][i%4])+r["accents"][i%5]+r["details"][i%3]
                self.assertEqual(actual[r["id"]],p)
        db.close()

    def test_private_picks_exclude_notes(self):
        items=[sample(),sample(id="100-2-2"),sample(id="100-2-3",category="第二类"),
               sample(id="100-2-4",category="笔记",tags=["方法笔记"])]
        atlas.render(items,self.site,True)
        with sqlite3.connect(self.site/"atlas.sqlite") as db:
            categories=list(db.execute("select category from daily_selection"))
            self.assertEqual(set(categories),{("测试",),("第二类",)})
            self.assertEqual(len(categories),2)
        db.close()


if __name__=="__main__":unittest.main()
