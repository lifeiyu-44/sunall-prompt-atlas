"""一份目录同时构建静态页面、SQLite 和 GitHub 分类索引。只使用本地文件。"""
from __future__ import annotations
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs"
URL = re.compile(r"https://linux\.do/t/topic/([1-9]\d*)(?:/([1-9]\d*))?")
MEDIA = re.compile(r"art/[a-f0-9]{64}\.(?:jpeg|jpg|webp|png|gif|avif)")
ALLOWED = set("id title kind date category tags images url author note prompt tile sheet subject ideas accents details permission pairing".split())


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for piece in iter(lambda: f.read(262144), b""):
            h.update(piece)
        return h.hexdigest()


def validate(rows, site, private=False):
    if not isinstance(rows, list) or not rows:
        raise ValueError("拒绝空目录")
    seen, checked = set(), set()
    for r in rows:
        key = r["id"]
        if not re.fullmatch("[a-z0-9-]{1,90}", key) or key in seen or set(r) - ALLOWED:
            raise ValueError(f"{key} 编号重复或字段不合法")
        seen.add(key)
        for name in ("title", "category", "author", "date", "kind", "url", "note", "prompt"):
            if not isinstance(r.get(name), str) or (name not in ("url","note","prompt") and not r[name].strip()):
                raise ValueError(f"{key} 缺少 {name}")
        datetime.date.fromisoformat(r["date"])
        for name in ("tags", "images"):
            if not isinstance(r[name],list) or any(not isinstance(v,str) for v in r[name]):
                raise ValueError(f"{key} {name} 应为字符串数组")
        if r["kind"] == "studio":
            if r.get("sheet","studio") not in ("daily","studio") or not key.startswith("studio-") or r["url"] or r["author"] != "Prompt Atlas" or r["images"]:
                raise ValueError("模板必须独立署名")
            if "{主体}" not in r["prompt"] or not r["subject"] or not r["ideas"] or r["tile"] not in range(6):
                raise ValueError("模板缺少变量或预览")
            for field, size in (("ideas",4),("accents",5),("details",3)):
                if len(set(r[field]))!=size or len(r[field])!=size or not all(isinstance(t,str) and t.strip() for t in r[field]):
                    raise ValueError("变体选项数量不匹配")
        else:
            m = URL.fullmatch(r["url"])
            if not m or r["author"] != "sunall" or not re.fullmatch(m[1]+"-"+(m[2] or "1")+r"(?:-\d+)?",key):
                raise ValueError(f"{key} 请检查作者、话题和楼层")
            if r["kind"] == "reference":
                if r["images"] or r["prompt"]:
                    raise ValueError("出处索引只能包含说明和原帖链接")
            elif r["kind"] == "source":
                if not r["prompt"].strip():
                    raise ValueError("缺少提示词")
                if not private and not r.get("permission","").strip():
                    raise ValueError("公开正文或配图前需记录公开授权范围")
            else:
                raise ValueError("未知来源类型")
        for img in r["images"]:
            if not MEDIA.fullmatch(img):
                raise ValueError("仅允许已入库的本地图片")
            if img not in checked:
                p = site / img
                if p.is_symlink() or not p.resolve().is_relative_to(site.resolve()) or digest(p) != p.stem:
                    raise ValueError("图像内容与摘要不符")
                checked.add(img)
    return rows


def merge(old, incoming):
    if not incoming or not isinstance(incoming, list):
        raise ValueError("空批次未写入")
    by_id = {a["id"]: a for a in old}
    if len({r["id"] for r in incoming}) != len(incoming):
        raise ValueError("批次内编号冲突")
    for r in incoming:
        prior = by_id.get(r["id"])
        if prior and (prior["kind"] != r["kind"] or (prior["images"] and not r["images"])):
            raise ValueError(f"{r['id']} 来源改变或图片清空，请人工复核")
        by_id[r["id"]] = r
    return list(by_id.values())


def write(path, data):
    b = data.encode("utf-8") if isinstance(data, str) else data
    if path.exists() and path.read_bytes() == b:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(b)
    os.replace(f.name, path)


def variants(r):
    for day in range(60):
        n=day+r["tile"]
        subject=r["ideas"][n%4]
        extra=r["accents"][n%5]+r["details"][n%3]
        yield r["id"],day,subject,r["prompt"].replace("{主体}",subject)+extra


def database(rows, path):
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript("""
        PRAGMA foreign_keys=ON;
        PRAGMA user_version=2;
        CREATE TABLE entries (
          id TEXT PRIMARY KEY, kind TEXT NOT NULL, title TEXT NOT NULL, category TEXT NOT NULL,
          published TEXT NOT NULL, author TEXT NOT NULL, url TEXT NOT NULL, prompt TEXT NOT NULL,
          note TEXT NOT NULL, pairing TEXT, data_json TEXT NOT NULL
        );
        CREATE TABLE images (
          entry TEXT REFERENCES entries(id), position INTEGER NOT NULL, path TEXT NOT NULL,
          PRIMARY KEY(entry,position)
        );
        CREATE TABLE tags (entry TEXT REFERENCES entries(id),tag TEXT, PRIMARY KEY(entry,tag));
        CREATE INDEX by_scene ON entries(category,published);
        CREATE INDEX by_tag ON tags(tag);
        CREATE TABLE variants (
          entry TEXT REFERENCES entries(id), slot INTEGER NOT NULL, subject TEXT NOT NULL,
          prompt TEXT NOT NULL, PRIMARY KEY(entry,slot)
        );
        CREATE VIEW today AS
          SELECT date('now','+8 hours') AS day,e.category,v.subject,v.prompt,v.entry
          FROM variants v JOIN entries e ON e.id=v.entry
          WHERE v.slot = (CAST(strftime('%s','now') AS INTEGER)+28800)/86400 % 60;
        CREATE VIEW daily_selection AS
          WITH ranked AS (
            SELECT e.*,row_number() OVER (PARTITION BY category ORDER BY id) - 1 AS rank,
              count(*) OVER (PARTITION BY category) AS total
            FROM entries e WHERE e.kind='source' AND NOT EXISTS
              (SELECT 1 FROM tags t WHERE t.entry=e.id AND t.tag='方法笔记')
          )
          SELECT id,category,title,url,prompt FROM ranked
          WHERE rank=(CAST(strftime('%s','now') AS INTEGER)+28800)/86400 % total;
        """)
        for r in rows:
            conn.execute("INSERT INTO entries VALUES (?,?,?,?,?,?,?,?,?,?,?)", (
                r["id"],r["kind"],r["title"],r["category"],r["date"],r["author"],r["url"],
                r["prompt"],r["note"],r.get("pairing"),json.dumps(r,ensure_ascii=False)))
            conn.executemany("INSERT INTO images VALUES (?,?,?)",[(r["id"],i,x) for i,x in enumerate(r["images"],1)])
            conn.executemany("INSERT INTO tags VALUES (?,?)",[(r["id"],t) for t in set_sorted(r["tags"])])
            if r["kind"]=="studio":
                conn.executemany("INSERT INTO variants VALUES (?,?,?,?)",variants(r))
        conn.commit()
        if conn.execute("PRAGMA integrity_check").fetchone() != ("ok",) or conn.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("SQLite 完整性检查失败")
        write(path,conn.serialize())
    finally:
        conn.close()


def set_sorted(values):
    return sorted(set(values))



def markdown(rows):
    from html import escape
    md = ["# 场景目录", "", "[打开可搜索的图册](https://lifeiyu-44.github.io/sunall-prompt-atlas/)", "",
          "工作室样片和模板由本项目制作。论坛资料单独列出，每条保留原帖链接。", ""]
    for r in rows:
        if r["kind"] == "reference":
            md.extend([f"### [{escape(r['title'])}]({r['url']})", "", escape(r["note"]), ""])
            continue
        md.extend([f"### {escape(r['category'])} · {escape(r['title'])}", ""])
        if r["url"]:
            md.extend([f"[{r['author']} 原帖]({r['url']})", ""])
        for img in r["images"]:
            md.extend([f"![对应图片](docs/{img})", ""])
        prompt = r["prompt"].replace("{主体}",r["subject"]) if r["kind"] == "studio" else r["prompt"]
        md.extend(["    " + s for s in prompt.splitlines()])
        md.extend(["",escape(r["note"]),""])
    return "\n".join(md)


def render(rows, site, private=False):
    site.mkdir(parents=True,exist_ok=True)
    validate(rows,site,private)
    payload = {"private":private,"rows":rows}
    encoded = json.dumps(payload,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    database(rows,site/"atlas.sqlite")
    write(site/"catalog.js","window.ATLAS="+encoded+";\n")
    write(site/"catalog.json",json.dumps(payload,ensure_ascii=False,indent=2)+"\n")
    if private:
        for name in ("index.html","app.js","style.css","mark.svg","prompts.html","prompts.js","open-pack.js"):
            write(site/name,(SITE/name).read_bytes())
    else:
        write(ROOT/"CATALOG.md",markdown(rows))
    print(f"{len(rows)} entries | {len({i for r in rows for i in r['images']})} media files")


def update(folder, incoming=None, private=True):
    site = Path(folder).resolve()
    path = site/"catalog.json" if private else ROOT/"data/catalog.json"
    if private and (site == ROOT or site.is_relative_to(ROOT) and not site.is_relative_to(ROOT/".private")):
        raise ValueError("本地相册请保存到仓库外，或放到 .private 内")
    if private:
        old = read(path)["rows"] if path.exists() else []
        if any(r["kind"] != "source" for r in old):
            raise ValueError("目录不是本地图册")
    else:
        old = read(path)
    rows = merge(old, incoming) if incoming is not None else old
    if any(r["kind"] == "studio" for r in rows):
        raise ValueError("模板请在 data/studio.json 中维护")
    if private and any(r["kind"] != "source" for r in rows):
        raise ValueError("本地目录只接受有原始出处的内容")
    combined = rows if private else [*read(ROOT/"data/studio.json"),*rows]
    validate(combined,site,private)
    if private and path.exists() and rows != old:
        prev = path.read_bytes()
        write(site/"history"/(hashlib.sha256(prev).hexdigest()[:16]+".json"),prev)
    render(combined,site,private)
    if not private and rows != old:
        write(path,json.dumps(rows,ensure_ascii=False,indent=2)+"\n")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--local",type=Path, help="私有图册目录，默认从公开目录构建")
    p.add_argument("--batch",type=Path, help="已经核对的 JSON 数组，图片需预先存入目标的 art 目录")
    p.add_argument("--publish",action="store_true", help="允许将已获转载授权的增量合并进公开目录")
    a=p.parse_args()
    if a.batch and not a.local and not a.publish:
        p.error("导入请指定 --local，公开导入必须显式使用 --publish")
    if a.local and a.publish:
        p.error("--local 和 --publish 不可同时指定")
    update(a.local or SITE, read(a.batch) if a.batch else None, private=bool(a.local))


if __name__ == "__main__":
    main()
