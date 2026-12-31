"""把逐条核对过的本地提示词和原图合入一份离线图册。不会连接论坛、GitHub 或远程服务。"""
import argparse
import re
from pathlib import Path
import atlas


def member(root, name):
    if not isinstance(name,str) or not name or "\\" in name or ":" in name:
        raise ValueError("文件名须为相对路径")
    raw=Path(name)
    if raw.is_absolute() or ".." in raw.parts:
        raise ValueError("不能读取导入包外的路径")
    file=root/raw
    if file.is_symlink() or not file.resolve().is_relative_to(root) or not file.is_file():
        raise ValueError("附件不存在或离开导入包")
    return file


def image_type(p):
    with p.open("rb") as f:
        head=f.read(16)
    if head.startswith(b"\xff\xd8\xff"): return "jpg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):return "png"
    if head[:4]==b"RIFF" and head[8:12]==b"WEBP":return "webp"
    if head[:6] in (b"GIF87a",b"GIF89a"):return "gif"
    if head[4:12] in (b"ftypavif",b"ftypavis"):return "avif"
    raise ValueError("不支持的图片格式")


def prepare(folder):
    folder=Path(folder).resolve()
    records=atlas.read(member(folder,"posts.json"))
    if not isinstance(records,list) or not records:raise ValueError("没有新记录")
    rows,media=[],{}
    for rec in records:
        if rec["author"]!="sunall":raise ValueError("作者不是 sunall")
        post=atlas.URL.fullmatch(rec["url"])
        if not post:raise ValueError("需要无个人参数的原帖链接")
        topic,num=post[1],post[2] or "1"
        for item in rec["groups"]:
            order=str(item["slot"])
            if not re.fullmatch("[1-9][0-9]*",order):raise ValueError("组号无效")
            base=f"{topic}-{num}-{order}"
            text=member(folder,item["text"]).read_text(encoding="utf-8-sig").strip()
            photos=[]
            for name in item.get("images",[]):
                p=member(folder,name)
                key="art/"+atlas.digest(p)+"."+image_type(p)
                if key not in photos:
                    photos.append(key)
                    media[key]=p
            note=item.get("pairing","同一组图片，具体对应关系见原帖。" if photos else "本组无配图。")
            rows.append(dict(id=base,author="sunall",kind="source",url=f"https://linux.do/t/topic/{topic}/{num}",
                             title=item["title"],date=rec["date"],category=item["category"],tags=item.get("tags",[]),
                             note=f"{rec['topic']} · 第 {num} 楼。{note}",prompt=text,images=photos,pairing=note))
    return rows,media


def import_bundle(folder, site, apply=False):
    site=Path(site).resolve()
    allowed=atlas.ROOT/".private"
    if site.is_relative_to(atlas.ROOT) and not site.is_relative_to(allowed):
        raise ValueError("目标必须位于公开项目之外")
    rows,media=prepare(folder)
    catalog=site/"catalog.json"
    if catalog.exists() and atlas.read(catalog).get("private") is not True:
        raise ValueError("拒绝覆盖公开图册")
    old=atlas.read(catalog)["rows"] if catalog.exists() else []
    merged=atlas.merge(old,rows)
    if any(r["kind"]!="source" for r in merged):
        raise ValueError("目标应为本地图册")
    atlas.validate([dict(r,images=[]) for r in merged],site,True)
    if (site/"art").is_symlink() or not (site/"art").resolve().is_relative_to(site):
        raise ValueError("图像目录离开图册")
    for name,path in media.items():
        p=site/name
        if p.is_symlink() or (p.exists() and atlas.digest(p)!=p.stem):raise ValueError("目标图片路径冲突")
    delta=len(merged)-len(old)
    edits=sum(a!=b for a,b in zip(old,merged))
    print(f"+{delta} new | {edits} updated | {len(rows)-delta-edits} unchanged")
    if apply:
        for name,file in media.items():
            if not (site/name).exists():atlas.write(site/name,file.read_bytes())
        atlas.update(site,rows)
    return merged


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path,help="含 posts.json 的文件夹")
    cli.add_argument("--local",type=Path,required=True,help="本地图册所在文件夹")
    cli.add_argument("--apply",action="store_true",help="写入文件，省略时只预览差异")
    args=cli.parse_args()
    import_bundle(args.folder,args.local,args.apply)
