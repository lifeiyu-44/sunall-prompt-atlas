# 光册 · Prompt Atlas

[打开 GitHub Pages 图册](https://lifeiyu-44.github.io/sunall-prompt-atlas/) · [直接在 GitHub 阅读分类提示词](CATALOG.md) · [查看 sunall 的公开活动入口](https://linux.do/u/sunall/activity)

光册将提示词、同组图片、场景和原帖楼层放在一起。可以搜索全文、收藏、切换同组配图、复制整段文字，也可以在没有服务器的电脑上使用。

![本项目原创样片，依次展示海边人像、香水、雨夜、山路版画、早餐与灯塔模型](docs/art/studio.webp)

## 浏览图册

- **场景图库** 提供本项目独立编写的模板。点击卡片可以替换主体。样片由 AI 合成，用于示意构图和风格。
- **今日变体** 按打开页面时的北京时间，组合主体、场景细节与质感。6 个场景各有 60 个版本，合计 360 个组合，每日展示 6 个。它不会访问论坛，也不意味着新增了作者帖子。
- **今日选读** 打开本地图册后，可查看从每个场景轮换选出的作者原文。单独说明做法的帖子在「方法笔记」里。
- **原帖索引** 收录能公开核实的创作方法和出处。图文的权利归相应作者所有。本项目为非官方整理。
- **打开本地图册** 选择本项目导出的 ZIP，或选择包含 `catalog.json` 与 `art/` 的本地文件夹。可以按作者话题、提示词、方法笔记和场景筛选。文件只在本机读取。刷新会解除载入，收藏编号保存在浏览器的本地存储中。
- **离线阅读** 解压本地图册后，双击其中的 `index.html`。无需登录 GitHub。请只使用自己有权保存和阅读的资料。成人内容仅供成年人查看，配图默认隐藏。

按 `/` 搜索，按 `Esc` 关闭详情，按左右方向键切换已展开的配图。复制权限受限时，页面会选中全文，方便手动复制。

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

公开仓库不包含用户的本地图册、登录凭据、限级帖正文或原图。请勿将本地包提交到 GitHub。公开发布须核对转载授权和平台内容规则。参考 [LINUX DO 服务条款](https://linux.do/tos) 和 [GitHub 内容政策](https://docs.github.com/en/site-policy/acceptable-use-policies/github-sexually-obscene-content)。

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

公开数据库的 `SELECT * FROM today` 会按北京时间返回当天的 6 个模板变体。本地数据库使用 `SELECT * FROM daily_selection` 查询各场景的今日选读。两个视图都在查询时计算，不会在后台写入数据。
