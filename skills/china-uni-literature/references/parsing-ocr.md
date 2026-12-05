# PDF 规范化收录、智谱 GLM-OCR 优先解析与原件生命周期

## 一、收录登记与统一重命名（`adopt` / `manifest`）

拿到经 `paper-search download` 或馆藏浏览器下载的完整 PDF 后，将其收录到当前课程或毕业论文任务目录 `work/<任务ID>`：

```bash
paper-search adopt work/ rural-credit ./paper.pdf ./record.json ./review.json --keep-original
```
（或通过 `paper-search run paper_adopt --json-args '...'` 直接传入内联 JSON 对象。）

`adopt` 执行以下核验与产出：
1. 校验 `%PDF-` 文件头与 SHA-256，提取各页文本并核对首页题名与作者列表（扫描件可通过 `review.visual_identity_note` 记录视觉核验说明）。
2. 生成确定性 `paper_id`（`p-<14位哈希>`），写入 `work/<job>/papers/<paper_id>/source.pdf`、`evidence.json` 与 `pages.json`。
3. 在 `work/<job>/论文原件/` 下发布统一命名副本：**`来源 - 年份 - 题名 - paper_id.pdf`**（自动适配 Windows 路径长度上限与保留字过滤）。
4. 更新 `work/<job>/papers.json` 与可读清单 `work/<job>/paper-manifest.md`，供向学生汇报本批已收录文献列表。

## 二、智谱 GLM-OCR 优先解析（`parse` / `review-layout`）

运行以下命令将已收录论文转为可编辑、可回查页码的 Markdown 阅读包：

```bash
paper-search parse work/rural-credit p-xxxxxxxxxxxxxx
```

### 1. 默认首选后端：`zhipu-glm-ocr`
- 自动从用户配置（`paper-search config set ZHIPU_API_KEY <key>`）、工作区 `.env` 或环境变量读取 `ZHIPU_API_KEY`，调用智谱开放平台版面解析接口（模型 `glm-ocr`）。
- 逐页 3 倍超采样渲染（超 10 MB 自动无损切换高质 JPEG），支持 `--pages 1,3-8` 按页码区间解析与 `parse-checkpoints/` 逐页断点续跑，已成功解析的页面不会重复计费。
- **学术排版还原**：
  - **公式**：提取 LaTeX 数学公式，自动识别右侧居中公式编号并将跨行拆分公式合并为 `\begin{aligned}...\end{aligned}\tag{...}`；
  - **表格**：简单表输出标准 GFM 表格，含合并单元格（`rowspan`/`colspan`）的三线表输出结构化 HTML `<table>`；
  - **插图**：按检测框从原始 PDF 裁切高清插图保存至 `figures/pXXXX-bXXX-zhipu-glm-ocr.png`，在 `document.md` 中以相对路径引用；
  - **页码锚点**：每页生成 `<a id="p0001"></a>` 与 `[原页](source.pdf#page=1)` 双重定位。

### 2. 本地离线备选后端：`local`（`Docling + RapidOCR`）
- 当缺少 `ZHIPU_API_KEY` 或云端接口不可用时，程序返回明确提示；先告知原因并询问用户是否临时切换至本地解析，获确认后传 `--provider local` 运行本地 `Docling + RapidOCR`。
- 若用户一开始明确指定“使用本地解析”，直接传 `--provider local --no-cloud`。

### 3. 版面复核微调（`review-layout`）
若双栏首页基金注脚或页眉混入正文，可通过 `paper-search review-layout <job> <paper_id> <review.json>` 指定保留区域 `keep`、通栏截止线 `front_until` 或精确文本/公式勘误 `edits`，无损重渲染 `document.md`。

## 三、原件保留与受控清理（`purge-originals`）

- **默认保留原件**：未指定删除时 `keep_original` 为 `true`，`source.pdf` 与 `论文原件/` 长期保留。
- **按需受控清理**：当用户在任务前确认处理完删除 PDF 原件（收录时传 `--delete-original-after`），待 `document.md` 与引文排版全部完成后执行：
  ```bash
  paper-search purge-originals work/rural-credit --confirm-delete
  ```
  程序在校验 `parse-manifest.json` 存在有效已解析页后移除二进制 PDF，自动把 `document.md` 页头与综述/开题中的页码链接平滑切换至 `papers/<id>/document.md#pXXXX` 页锚点，保持证据链完整可查。
