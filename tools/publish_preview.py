"""把已核对、有权保存的本地图册快照发布到 GitHub Pages 的预览入口。

读取仓库私有的本地图册目录。full-catalog.json/js 只保留 210 条作者记录，供光册
Skill 离线检索；preview-catalog.js/json 把同一批作者记录与公开模板、原帖索引合并，
在页面启动前注入 window.ATLAS，因此示例图文库、今日变体也仍然可见。
"""
from pathlib import Path
import json
import re

import atlas


ROOT = atlas.ROOT
SITE = atlas.SITE
PRIVATE = ROOT / ".private" / "sunall-local"
VERSION = "20270101b"
ASSETS = ("style.css", "mark.svg", "catalog.js", "preview-catalog.js", "open-pack.js", "app.js", "prompts.js", "index.html", "prompts.html")


def unversion(html):
    return re.sub(r'((?:src|href)="[^"]+?)\?v=[^"]*"', r'\1"', html)


def stamp(html):
    for asset in ASSETS:
        html = re.sub(r'(?<=["\'])' + re.escape(asset) + r'(?:\?v=[^"\']*)?(?=["\'])', asset + "?v=" + VERSION, html)
    return html


def script(html):
    html = unversion(html)
    for old in ("full-catalog.js", "preview-catalog.js"):
        html = html.replace(f'<script defer src="{old}"></script>\n', "")
    marker = '<script defer src="catalog.js"></script>\n'
    if marker not in html:
        raise ValueError("页面缺少 catalog.js 引用")
    return html.replace(marker, marker + '<script defer src="preview-catalog.js"></script>\n', 1)


def publish(source=PRIVATE):
    source = Path(source).resolve()
    catalog = atlas.read(source / "catalog.json")
    rows = atlas.validate(catalog["rows"], source, True)
    local_payload = {"private": True, "rows": rows}
    media = sorted({name for row in rows for name in row["images"]})
    (SITE / "art").mkdir(parents=True, exist_ok=True)
    for name in media:
        src, dst = source / name, SITE / name
        if not dst.exists() or atlas.digest(dst) != dst.stem:
            atlas.write(dst, src.read_bytes())
    def dump(payload):
        encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        return encoded, json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    encoded, pretty = dump(local_payload)
    atlas.write(SITE / "full-catalog.js", "window.ATLAS=" + encoded + ";\n")
    atlas.write(SITE / "full-catalog.json", pretty)
    public = [*atlas.read(ROOT / "data/studio.json"), *atlas.read(ROOT / "data/catalog.json")]
    atlas.validate(public, SITE)
    preview_payload = {"private": True, "rows": [*public, *rows]}
    encoded, pretty = dump(preview_payload)
    atlas.write(SITE / "preview-catalog.js", "window.ATLAS=" + encoded + ";\n")
    atlas.write(SITE / "preview-catalog.json", pretty)
    atlas.database(preview_payload["rows"], SITE / "atlas-full.sqlite")
    index = script((SITE / "index.html").read_text(encoding="utf-8"))
    index = index.replace('id="db" href="atlas.sqlite"', 'id="db" href="atlas-full.sqlite"')
    index = index.replace('id="export" href="catalog.json"', 'id="export" href="preview-catalog.json"')
    index = index.replace('id="export" href="full-catalog.json"', 'id="export" href="preview-catalog.json"')
    atlas.write(SITE / "index.html", stamp(index))
    prompts = script((SITE / "prompts.html").read_text(encoding="utf-8"))
    atlas.write(SITE / "prompts.html", stamp(prompts))
    print(f"preview ready | {len(rows)} local entries + {len(public)} public entries | {len(media)} images | {sum(len(r['prompt']) for r in rows)} local prompt chars")


if __name__ == "__main__":
    publish()
