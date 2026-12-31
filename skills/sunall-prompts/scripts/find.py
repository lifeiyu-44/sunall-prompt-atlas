"""Search the Sunall author index, a supplied atlas or the studio examples."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path, PurePosixPath
import sys
from urllib.error import URLError
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

BASE = Path(__file__).resolve().parents[1]
SITE = "https://lifeiyu-44.github.io/sunall-prompt-atlas/"
STUDIO_PAGE = "https://github.com/lifeiyu-44/sunall-prompt-atlas/blob/main/CATALOG.md"
SNAPSHOT = SITE + "full-catalog.json"
TEMPLATES = BASE / "assets/catalog.json"
INDEX = BASE / "assets/author-index.json"
MAX_BYTES = 20_000_000


def local_path(value):
    p = Path(value).expanduser()
    if p.is_dir():
        return p / ("full-catalog.json" if (p / "full-catalog.json").is_file() else "catalog.json")
    return p


def locate(library=None):
    if library:
        return local_path(library)
    cfg = BASE / "library.local.json"
    if cfg.is_file():
        path = Path(json.loads(cfg.read_text(encoding="utf-8-sig"))["path"]).expanduser()
        return local_path(BASE / path)
    # Only prefer a repository snapshot when the script really lives inside its skills tree.
    if BASE.parent.name == "skills":
        repo = BASE.parent.parent
        snapshot = repo / "docs/full-catalog.json"
        if snapshot.is_file() and (repo / "tools/atlas.py").is_file():
            return snapshot
    return INDEX if INDEX.is_file() else TEMPLATES


def read_library(path):
    members = None
    if path == SNAPSHOT:
        # Only --online uses the network. Never pass forum sessions or follow user-supplied URLs.
        with urlopen(SNAPSHOT, timeout=20) as response:
            content = response.read(MAX_BYTES + 1)
    elif path.suffix.lower() == ".zip":
        with ZipFile(path) as z:
            info = z.getinfo("sunall-local/catalog.json")
            if info.file_size > MAX_BYTES:
                raise ValueError("压缩包清单过大")
            content = z.read(info)
            members = set(z.namelist())
    else:
        if path.stat().st_size > MAX_BYTES:
            raise ValueError("清单过大")
        content = path.read_bytes()
    if len(content) > MAX_BYTES:
        raise ValueError("清单过大")
    obj = json.loads(content.decode("utf-8-sig"))
    if not isinstance(obj, dict) or not isinstance(obj.get("rows"), list):
        raise ValueError("请选择包含 rows 的图册清单")
    return obj["rows"], members, obj.get("index_only") is True


def record_type(row):
    if row["kind"] == "reference":
        return "reference"
    return "note" if "方法笔记" in row["tags"] else "prompt"


def select_daily(rows, day):
    groups = defaultdict(list)
    for row in sorted(rows, key=lambda r: r["id"]):
        if record_type(row) == "prompt":
            groups[row["category"]].append(row)
    return [items[day % len(items)] for items in groups.values()]


def attachment_paths(row, path, members):
    result = []
    for name in row["images"]:
        parts = PurePosixPath(name).parts
        if not name.startswith("art/") or "\\" in name or ".." in parts:
            continue
        if members is not None:
            if "sunall-local/" + name in members:
                result.append("sunall-local/" + name)
        elif path == SNAPSHOT:
            result.append(SITE + name)
        else:
            p = (path.parent / name).resolve()
            if p.is_relative_to((path.parent / "art").resolve()) and p.is_file():
                result.append(str(p))
    return result


def search(path, query="", category=None, key=None, daily=False, full=False, limit=5,
           kind=None, day=None):
    rows, members, index_only = read_library(path)
    if day is None:
        day = (datetime.now(timezone(timedelta(hours=8))).date() - date(1970, 1, 1)).days
    if daily:
        rows = select_daily(rows, day)
    words = query.casefold().split()
    counts = defaultdict(Counter)
    chosen = []
    for r in rows:
        typ = record_type(r)
        if (key and r["id"] != key) or (category and r["category"] != category) or (kind and typ != kind):
            continue
        body = r.get("prompt", "")
        if r["kind"] == "studio":
            n = day + r["tile"]
            body = body.replace("{主体}", r["ideas"][n % 4] if daily else r["subject"])
            if daily:
                body += r["accents"][n % 5] + r["details"][n % 3]
        desc = " ".join([r["id"], r["title"], r["category"], *r["tags"]]).casefold()
        content = desc + " " + (body + " " + r.get("note", "")).casefold()
        if not all(word in content for word in words):
            continue
        item = {k: r[k] for k in ("id", "title", "category", "author", "kind", "tags")}
        item["type"] = typ
        item["url"] = r["url"] or STUDIO_PAGE
        if r["kind"] == "source":
            item["atlas_url"] = SITE + "#" + r["id"]
        item["images"] = r["image_count"] if index_only else (
            1 if r["kind"] == "studio" else len(r["images"]))
        item["characters"] = r["characters"] if index_only else len(body)
        if (key or full) and not index_only:
            item.update(prompt=body, note=r["note"])
            if r["kind"] == "studio":
                item.update(image_sheet=SITE + "art/" + r.get("sheet", "studio") + ".webp",
                            position=[r["tile"] // 3 + 1, r["tile"] % 3 + 1])
            else:
                item["files"] = attachment_paths(r, path, members)
                if r.get("pairing"):
                    item["pairing"] = r["pairing"]
        score = sum(5 * (w in r["title"].casefold()) + 2 * (w in desc) for w in words)
        counts[r["category"]][typ] += 1
        chosen.append((score, item))
    chosen.sort(key=lambda pair: -pair[0])
    ordered = sorted(counts, key=lambda c: -sum(counts[c].values()))
    result = {
        "matches": len(chosen),
        "categories": {c: sum(counts[c].values()) for c in ordered},
        "by_type": {c: {t: counts[c][t] for t in ("prompt", "note", "reference")} for c in ordered},
        "index_only": index_only,
        "items": [item for _, item in chosen[:limit]],
    }
    if index_only:
        result["hint"] = "离线索引仅检索标题、分类、标签和编号。全文与配图请用 atlas_url、--online 或 --library 指定图册。"
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("words", nargs="*", help="关键词，空格分隔")
    cli.add_argument("--category", help="按完整类别名筛选")
    cli.add_argument("--categories", action="store_true", help="按类统计提示词、方法笔记和出处")
    cli.add_argument("--type", dest="kind", choices=("prompt", "note", "reference"))
    cli.add_argument("--id", help="编号精确查找")
    sources = cli.add_mutually_exclusive_group()
    sources.add_argument("--library", help="图册文件夹、ZIP 或 JSON 清单")
    sources.add_argument("--templates", action="store_true", help="使用内置原创模板和公开出处")
    sources.add_argument("--online", action="store_true", help="读取项目发布的 JSON 快照，不访问论坛")
    cli.add_argument("--daily", action="store_true", help="按北京时间从每类选一段")
    cli.add_argument("--full", action="store_true", help="包含全文与配图路径")
    cli.add_argument("--limit", type=int, help="最多返回多少条明细，0 表示只统计")
    args = cli.parse_args()
    limit = args.limit if args.limit is not None else (50 if args.daily else 5)
    if not 0 <= limit <= 50:
        cli.error("--limit 取值为 0 到 50")
    if args.daily and args.kind in ("note", "reference"):
        cli.error("--daily 只从提示词中选取")
    try:
        library = args.library or os.getenv("PROMPT_ATLAS_CATALOG")
        if args.online:
            path = SNAPSHOT
        elif args.templates or (not library and args.id and args.id.startswith("studio-")):
            path = TEMPLATES
        else:
            path = locate(library)
        result = search(path, " ".join(args.words), args.category, args.id, args.daily,
                        args.full, 0 if args.categories else limit, args.kind)
    except (BadZipFile, OSError, ValueError, KeyError, TypeError, URLError) as error:
        cli.error(f"无法读取图册，请检查来源和格式。{error}")
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
