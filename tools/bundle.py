"""创建可直接在图册页面中打开的 ZIP，仅读取已经构建的本地图册。"""
import argparse
import os
from pathlib import Path
import tempfile
from zipfile import ZIP_STORED, ZipFile
import atlas


def bundle(folder, target):
    site=Path(folder).resolve()
    out=Path(target).resolve()
    if out.is_relative_to(atlas.ROOT) and not out.is_relative_to(atlas.ROOT/".private"):
        raise ValueError("本地包不能放入公开项目目录")
    if out.suffix.lower()!=".zip":
        raise ValueError("输出文件应为 ZIP")
    catalog=atlas.read(site/"catalog.json")
    if catalog.get("private") is not True: raise ValueError("仅支持本地图册")
    rows=atlas.validate(catalog["rows"],site,True)
    media=sorted(set(m for r in rows for m in r["images"]))
    names=["catalog.json","atlas.sqlite","catalog.js","index.html","app.js","style.css","mark.svg","prompts.html","prompts.js","open-pack.js"]
    names += [name for name in ("README.txt","coverage.csv","pairs.csv","SUMMARY-PROMPT.md","SUMMARY-PROMPT.txt") if (site/name).is_file()]
    names += media
    if len(names)>=20000 or sum((site/n).stat().st_size for n in names)>=2**31-10000000:
        raise ValueError("图库过大，请用文件夹打开")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=out.parent,delete=False) as f:temp=Path(f.name)
    try:
        with ZipFile(temp,"w",compression=ZIP_STORED,allowZip64=False) as z:
            for name in names:
                p=site/name
                if p.is_symlink() or not p.resolve().is_relative_to(site):raise ValueError("不允许外部链接")
                z.write(p,"sunall-local/"+name)
        with ZipFile(temp) as z:
            if z.testzip() is not None or len(z.infolist())!=len(names):
                raise ValueError("压缩包校验失败")
        os.replace(temp,out)
    finally:
        if temp.exists():temp.unlink()
    print(f"{len(rows)} entries | {len(media)} photos | {out.stat().st_size} bytes")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("target",type=Path)
    a=parser.parse_args()
    bundle(a.folder,a.target)
