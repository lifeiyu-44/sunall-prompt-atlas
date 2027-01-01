# 光册 · Prompt Atlas

[打开 GitHub Pages 图册](https://lifeiyu-44.github.io/sunall-prompt-atlas/) · [直接在 GitHub 阅读分类提示词](CATALOG.md) · [查看 sunall 的公开活动入口](https://linux.do/u/sunall/activity)

> **当前线上预览**：GitHub Pages 已内置截至 2026-12-31 的完整本地图册快照（210 条记录、193 段提示词、17 条方法笔记、899 张图片），并与原仓库的 12 组示例模板、2 条原帖索引合并展示：默认进入「作者图册」，点「图文库」或「今日变体」仍可看示例样片与提示词。页面读取合并后的 `docs/preview-catalog.json`、`docs/atlas-full.sqlite` 与 `docs/art/`；`docs/full-catalog.json` 保留纯作者数据供光册 Skill 离线检索。内容含成人向图文，仅限有权查看的成年人在授权范围内使用，请勿公开转发。

光册将提示词、同组图片、场景和原帖楼层放在一起。可以搜索全文、收藏、切换同组配图、复制整段文字，也可以在没有服务器的电脑上使用。

![六个日常摄影场景](docs/art/daily.webp)

![本项目原创样片，依次展示海边人像、香水、雨夜、山路版画、早餐与灯塔模型](docs/art/studio.webp)

## 浏览图册

[按分类查看全文](https://lifeiyu-44.github.io/sunall-prompt-atlas/prompts.html) · [今日汇总](https://lifeiyu-44.github.io/sunall-prompt-atlas/prompts.html?view=today) · [下载 Codex Skill](https://lifeiyu-44.github.io/sunall-prompt-atlas/sunall-prompts.zip) · [查看 Skill](skills/sunall-prompts/SKILL.md)

**按场景使用 Skill**　打开 [13 类速查与例句](skills/sunall-prompts/SKILL.md) 可以直接看每类的写法。安装后可试「用 `$sunall-prompts` 查交通出行里的列车场景，把机位改到对面座位」。独立包提供离线索引，需要全文时用 `--online` 或 `--library` 指定图册 ZIP。更新作者清单后，运行 `python tools/build_skill.py` 核对分类与示例并重建下载包。

- **图文库** 直接展示 12 组项目原创样片与模板。点击图片可替换主体，卡片下方可复制整段。
- **上传 ZIP** 选择光册导出的完整 ZIP 文件，页面会解包、校验图片摘要并匹配到对应记录。关闭后可在同一浏览器再次打开。文件不发送到 GitHub。点击「移除图册」即可回到公开图文库。
- **提示词分类** 按场景查看全文、复制整组或查看今日汇总。选读按北京时间轮换，打开页面或返回标签页时重新计算。
- **今日变体** 每个原创模板搭配 60 个不同组合，共 720 个。样片为基础构图参考。日期轮换不代表新增了作者的帖子。
- **原帖索引** 收录可公开核实的方法与出处。完整本地快照只用于当前获授权的线上预览，对外传播前请自行核对授权范围。只读取自己有权保存、查看的图册。成人内容仅供成年人查看。

按 `/` 开始搜索，按 `Esc` 关闭详情，按左右方向键切换配图。

## 目录和数据库

| 路径 | 用途 |
| --- | --- |
| [data/studio.json](data/studio.json) | 原创模板、可替换主体与样片位置 |
| [data/catalog.json](data/catalog.json) | 可公开的来源索引 |
| [docs/catalog.json](docs/catalog.json) | 页面和外部工具共用的公开目录 |
| [docs/atlas.sqlite](docs/atlas.sqlite) | 公开 SQLite 快照，包含 entries、images、tags、variants |
| [tools/atlas.py](tools/atlas.py) | 校验、合并、生成页面数据、Markdown 目录和数据库 |
| [tools/import_local.py](tools/import_local.py) | 从核对好的本地文件导入原文与图片 |
| [tools/bundle.py](tools/bundle.py) | 生成可以离线解压、也可直接选择打开的本地 ZIP |
| [更新说明](UPDATE.md) | 增量包格式、更新方法与隐私边界 |

本仓库当前只在 `main/docs` 保存一份经授权用于预览的本地图册快照，不含登录凭据。不要另建公开镜像或转发本地 ZIP；公开传播须核对转载授权和平台内容规则。参考 [LINUX DO 服务条款](https://linux.do/tos) 和 [GitHub 内容政策](https://docs.github.com/en/site-policy/acceptable-use-policies/github-sexually-obscene-content)。

## 本地构建

使用 Python 3.11 或更高版本及带序列化支持的 SQLite。前端无需 Node 依赖或打包工具。

```sh
python tools/atlas.py
python -m unittest discover -s tests
```

直接打开 `docs/index.html`。如需发布自己的公开目录，可将 GitHub Pages 的来源设置为 `main` 分支的 `/docs`。不要把本地图册目录设为发布来源。

```sql
SELECT category, count(*) AS prompts
FROM entries
WHERE kind IN ('studio', 'source')
GROUP BY category
ORDER BY prompts DESC;
```

公开数据库的 `SELECT * FROM today` 会按北京时间返回当天的 12 个模板变体。本地数据库使用 `SELECT * FROM daily_selection` 查询各场景的今日选读。两个视图都在查询时计算，不会在后台写入数据。
