# 更新图册

## 每次收到新资料时

运行导入命令时，程序会用话题号、楼层号和组号识别同一条提示词。保留原组号可以修订内容，新组号用来增加一条。未出现在本批次里的记录保持原样。图片按文件内容的 SHA-256 摘要命名，同一张图可以被多条提示词引用。

1. 把已核实作者与楼层、且有权保存的资料放在仓库外的新文件夹，例如 `../inbox`。
2. 文字使用 UTF-8 纯文本。图片保持原文件。把图片与文字的相对路径填进同一组。
3. 先预览新增、修改和不变的条数，再写入图册。下方两条命令以仓库根目录为当前目录。

```sh
python tools/import_local.py ../inbox --local ../sunall-local
python tools/import_local.py ../inbox --local ../sunall-local --apply
```

以下是合成示例，数字和文字只展示文件格式。不要以这些示例编号覆盖实际资料。

```json
[
  {
    "author": "sunall",
    "topic": "演示话题",
    "date": "2026-01-01",
    "url": "https://linux.do/t/topic/100/2",
    "groups": [
      {
        "slot": 1,
        "title": "窗边静物",
        "category": "产品静物",
        "tags": ["侧光", "玻璃"],
        "text": "prompt.txt",
        "images": ["photo.jpg"],
        "pairing": "同楼配图"
      }
    ]
  }
]
```

把上方结构存为 `posts.json`。每个楼层可有多个组。如果现有记录的编号是 `100-2-4`，修改时应使用第 2 楼、组号 4。组号可以不连续。原帖链接应去掉带个人标记的查询参数。看不出单图对应关系时保留同组图片并在 `pairing` 说明。只有文字时使用空数组。

有变动时，原始目录快照留在本地 `history/`，旧图片继续保留。空批次、重复编号、未知作者、附件缺失或原有图片被清空都会中止导入。先确认输出统计，再打开本地图册检查文字和图片。

## 只更新阅读器

```sh
python tools/atlas.py --local ../sunall-local
```

此命令依据本地已有的 `catalog.json` 重建页面和数据库。公开数据由仓库内的 `data/` 单独维护。请勿把本地图册中的 JSON、图片或数据库复制到 `docs/`。

## 更新线上预览快照

当前 `main/docs` 已明确用作授权预览入口，在页面启动前由 `preview-catalog.js` 注入合并目录：作者图册、提示词分类和今日汇总读取完整本地图册，同时保留原仓库的 12 组示例模板、今日变体与 2 条原帖索引。`full-catalog.json/js` 只含 210 条作者记录，供光册 Skill 检索；公开模板文件 `catalog.js`、`catalog.json`、`atlas.sqlite`、`data/` 保持不变。

```sh
python tools/publish_preview.py
python -m unittest discover -s tests
```

脚本读取 `.private/sunall-local`，校验摘要后同步作者快照 `full-catalog.js/json`、合并预览 `preview-catalog.js/json`、`atlas-full.sqlite` 与 `docs/art/`。完成后提交并推送 `docs/`，等待 GitHub Pages 重新构建即可。

## 制作本地 ZIP

导入后如需便携文件，在仓库目录运行以下命令。目标文件存在时会更新它。

```sh
python tools/bundle.py ../sunall-local ../sunall-local.zip
```

在图册中点「上传 ZIP」。程序只读文件目录、数据清单和所选原图，不执行包内的脚本。也可解压后打开 `sunall-local/index.html`。手动重新压缩的包可能使用不同格式，这时请使用打包命令重新生成。打包只收录现用图片和目录，不包含历史快照。

## 更新范围

本项目不运行论坛爬虫，也不保存登录信息。导入属于手动增量操作，未配置每日定时任务。每日变体和今日选读在打开页面或查询 SQLite 视图时按北京时间计算。数据库中的原帖记录数以实际导入为准。只讲方法的记录可以加上「方法笔记」标签，将从今日选读中排除。

本地数据没有加密。默认隐藏图片只影响浏览，请按个人文件妥善保管设备与备份。
