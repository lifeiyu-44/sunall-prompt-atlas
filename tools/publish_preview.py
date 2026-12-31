"""把已核对、有权保存的本地图册快照发布到 GitHub Pages 的预览入口。

只读取仓库私有的本地图册目录，不改写公开模板数据。运行后由 full-catalog.js
在页面启动前覆盖 window.ATLAS，首页、提示词分类和今日汇总都会直接读取完整图册。
"""
from pathlib import Path
import json
import shutil

import atlas


ROOT = atlas.ROOT
SITE = atlas.SITE
PRIVATE = ROOT / ".private" / "sunall-local"


def script(html, name):
    tag = '<script defer src="full-catalog.js"></script>\n'
    if tag in html:
        return html
    marker = f'<script defer src="{name}"></script>\n'
    if marker not in html:
        raise ValueError(f"页面缺少 {name} 引用")
    return html.replace(marker, marker + tag, 1)


def publish(source=PRIVATE):
    source = Path(source).resolve()
    catalog = atlas.read(source / "catalog.json")
    rows = atlas.validate(catalog["rows"], source, True)
    payload = {"private": True, "rows": rows}
    media = sorted({name for row in rows for name in row["images"]})
    (SITE / "art").mkdir(parents=True, exist_ok=True)
    for name in media:
        src, dst = source / name, SITE / name
        if not dst.exists() or atlas.digest(dst) != dst.stem:
            atlas.write(dst, src.read_bytes())
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    atlas.write(SITE / "full-catalog.js", "window.ATLAS=" + encoded + ";\n")
    atlas.write(SITE / "full-catalog.json", json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    shutil.copyfile(source / "atlas.sqlite", SITE / "atlas-full.sqlite")
    index = script((SITE / "index.html").read_text(encoding="utf-8"), "catalog.js")
    index = index.replace('id="db" href="atlas.sqlite"', 'id="db" href="atlas-full.sqlite"')
    index = index.replace('id="export" href="catalog.json"', 'id="export" href="full-catalog.json"')
    atlas.write(SITE / "index.html", index)
    prompts = script((SITE / "prompts.html").read_text(encoding="utf-8"), "catalog.js")
    atlas.write(SITE / "prompts.html", prompts)
    print(f"preview ready | {len(rows)} entries | {len(media)} images | {sum(len(r['prompt']) for r in rows)} prompt chars")


if __name__ == "__main__":
    publish()
