"""Search the paired prompt catalog. Python 3.10+, no network or external packages."""
from __future__ import annotations
import argparse
from collections import Counter
from datetime import datetime, timezone, timedelta
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile

BASE=Path(__file__).resolve().parents[1]
ONLINE="https://lifeiyu-44.github.io/sunall-prompt-atlas/"


def locate(library):
    if library:
        path=Path(library).expanduser()
        return path/"catalog.json" if path.is_dir() else path
    cfg=BASE/"library.local.json"
    if cfg.is_file():return Path(json.loads(cfg.read_text(encoding="utf-8-sig"))["path"])
    return next((p for p in (BASE/"assets/catalog.json",BASE.parents[1]/"docs/catalog.json") if p.is_file()),None)


def search(path, query="", category=None, key=None, daily=False, full=False, limit=5):
    archive=path.suffix.lower()==".zip"
    if archive:
        with ZipFile(path) as z:
            info=z.getinfo("sunall-local/catalog.json")
            if info.file_size>20_000_000:raise ValueError("清单过大")
            obj=json.loads(z.read(info).decode("utf-8-sig"))
            present=set(z.namelist())
    else:
        obj=json.loads(path.read_text(encoding="utf-8-sig"))
    rows=obj["rows"]
    words=query.casefold().split()
    day=(datetime.now(timezone(timedelta(hours=8))).date()-datetime(1970,1,1).date()).days
    chosen=[]
    for r in rows:
        if key and r["id"]!=key:continue
        if category and r["category"]!=category:continue
        if daily and r["kind"]!="studio":continue
        body=r["prompt"]
        if r["kind"]=="studio":
            n=day+r['tile']
            body=body.replace("{主体}",r["ideas"][n%4] if daily else r["subject"])
            if daily:body+=r["accents"][n%5]+r["details"][n%3]
        desc=" ".join([r["id"],r["title"],r["category"],*r["tags"]]).casefold()
        content=desc+" "+(body+" "+r["note"]).casefold()
        if not all(w in content for w in words):continue
        item={k:r[k] for k in ("id","title","category","author","kind","tags")}
        item["url"]=r["url"] or ONLINE+"#"+r["id"]
        item["images"]=len(r["images"]) if r["kind"]!="studio" else 1
        item["characters"]=len(body)
        if key or full:
            item.update(prompt=body,note=r["note"])
            if r["kind"]=="studio":
                item.update(image_sheet=ONLINE+"art/"+r.get("sheet","studio")+".webp",
                            position=[r["tile"]//3+1,r["tile"]%3+1])
            else:
                pictures=[]
                for name in r["images"]:
                    if not name.startswith('art/') or '\\' in name or '..' in name:continue
                    if archive:
                        if "sunall-local/"+name in present:pictures.append("sunall-local/"+name)
                        continue
                    p=(path.parent/name).resolve()
                    if p.is_relative_to((path.parent/"art").resolve()) and p.is_file():
                        pictures.append(str(p))
                item["files"]=pictures
        score=sum(5*(w in r["title"].casefold())+2*(w in desc) for w in words)
        chosen.append((score,item))
    chosen.sort(key=lambda t:-t[0])
    return {"matches":len(chosen),"categories":dict(Counter(x['category'] for _,x in chosen)),"items":[a for _,a in chosen[:limit]]}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("words",nargs="*",help="关键词，空格分隔")
    cli.add_argument("--category")
    cli.add_argument("--library",default=os.getenv("PROMPT_ATLAS_CATALOG"))
    cli.add_argument("--id")
    cli.add_argument("--daily",action="store_true")
    cli.add_argument("--full",action="store_true")
    cli.add_argument("--limit",type=int,default=5)
    args=cli.parse_args()
    p=locate(args.library)
    if not p or not p.is_file():cli.error("没有找到图册，请指定 --library catalog.json")
    if not 0<=args.limit<=50:cli.error("--limit 取值为 0 到 50")
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(search(p," ".join(args.words),args.category,args.id,args.daily,args.full,args.limit),ensure_ascii=False,indent=2))
