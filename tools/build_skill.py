"""Sync the offline search index and create the deterministic, text-only Skill ZIP."""
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import atlas

BASE = atlas.ROOT / "skills/sunall-prompts"
PACKAGE = atlas.SITE / "sunall-prompts.zip"
FILES = ("SKILL.md", "agents/openai.yaml", "scripts/find.py",
         "assets/catalog.json", "assets/author-index.json")


def index_data(rows):
    entries = []
    for r in rows:
        if r["kind"] != "source" or r["author"] != "sunall":
            raise ValueError("作者清单包含非作者记录")
        item = {k: r[k] for k in ("id", "title", "category", "author", "kind", "tags", "url")}
        item.update(characters=len(r["prompt"]), image_count=len(r["images"]))
        entries.append(item)
    return {"index_only": True, "rows": entries}


def check_guide(rows, text):
    """Catch new or missing categories and stale links before packaging."""
    ids = {r["id"]: r for r in rows}
    if not rows or len(ids) != len(rows):
        raise ValueError("清单为空或编号重复")
    counts = Counter((r["category"], "方法笔记" in r["tags"]) for r in rows)
    categories = {r["category"] for r in rows}
    sections = re.findall(r"^### (.+)$", text, re.M)
    if set(sections) != categories or len(sections) != len(categories):
        raise ValueError("请为每个分类编写独立的写法和例句")
    checked = set()
    for line in text.splitlines():
        if not line.startswith("| ") or "/#" not in line:
            continue
        cat, prompts, notes, _, link = [s.strip() for s in line.strip("|").split("|")]
        row = ids.get(link.split("/#")[-1].rstrip(")"))
        if not row or row["category"] != cat or "方法笔记" in row["tags"]:
            raise ValueError(f"{cat} 的示例编号或类型与图册不一致")
        if (int(prompts), int(notes)) != (counts[cat, False], counts[cat, True]):
            raise ValueError(f"{cat} 的统计有变化，请同步更新 SKILL.md")
        checked.add(cat)
    if checked != categories:
        raise ValueError("速查表缺少分类")


def build():
    rows = atlas.read(atlas.SITE / "full-catalog.json")["rows"]
    check_guide(rows, (BASE / "SKILL.md").read_text(encoding="utf-8"))
    payload = index_data(rows)
    atlas.write(BASE / "assets/author-index.json", json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    atlas.write(BASE / "assets/catalog.json", (atlas.SITE / "catalog.json").read_bytes())
    buf = BytesIO()
    with ZipFile(buf, "w", compression=ZIP_DEFLATED) as package:
        for name in FILES:
            info = ZipInfo("sunall-prompts/" + name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            package.writestr(info, (BASE / name).read_bytes(), compress_type=ZIP_DEFLATED)
    atlas.write(PACKAGE, buf.getvalue())
    print(f"{len(rows)} indexed entries | {len({r['category'] for r in rows})} categories | {PACKAGE.name}")


if __name__ == "__main__":
    build()
