# 维护手册

## 工作区与运行环境

仓库源码位于 `skill/`，安装脚本 `setup.ps1` 将 Skill 复制到目标加载目录并写入 `.env.aufe-install` 工作区与运行时绑定。命令行可通过环境变量 `AUFE_WORKSPACE`、`AUFE_PYTHON`、`AUFE_MODELS`、`AUFE_PANDOC` 覆盖默认路径。

- **解析路由与凭据**：`parse` 默认优先调用智谱 `GLM-OCR`，优先读取 `--env`（默认 `<workspace>/.env`）中的 `ZHIPU_API_KEY`，其次读取进程环境变量；缺少 Key 时返回明确提示供调用方询问用户是否临时切换 `--provider local`。日志与 `parse-manifest.json` 仅保留请求回执 ID 与用量，不写入密钥明文。
- **重命名、登记与原件生命周期**：`adopt` 在写入 `papers/<id>/source.pdf` 与 `evidence.json` 的同时，在 `论文原件/` 生成「`来源 - 年份 - 题名 - paper_id.pdf`」副本，并更新 `papers.json` 与 `paper-manifest.md`。默认保留原件（`keep_original: true`）；仅在用户明确要求删除原件且 Markdown 阅读包已生成后，通过 `purge-originals --confirm-delete` 清理 PDF 原件并同步更新阅读包页头与清单状态。
- **多文稿渲染**：同一引文体例渲染多份文档时，使用 `format --output-name review`、`format --output-name proposal` 隔离输出目录并自动重算证据相对路径。

## 更新、依赖锁定与回退

1. 修改代码或文档前，运行 `setup.ps1 doctor` 确认当前绑定的 `skill` 与 `workspace` 路径。
2. 完成修改并通过测试后，运行 `setup.ps1 update` 将仓库 `skill/` 同步至本机已安装 Skill 目录（旧目录自动备份于 `.aufe-skill-backups`）；如需回退，切回旧提交后再次运行 `setup.ps1 update`，工作区任务数据与 `.env` 不受影响。
3. 变更 Python 依赖时重新生成带哈希的 Windows x64 CPython 3.12 锁文件 `requirements-windows.lock`，并实测 GLM-OCR、本地 Docling/RapidOCR 及 Pandoc 引文输出。

## 交付前回归检查

在工作区使用非 Windows Store 的兼容 Python 3.12 环境依次执行：

```bash
python -X utf8 -B tests/check.py
python -X utf8 -B tests/check_reading.py
python -X utf8 -B tests/official_examples.py
```

提交与发布前检查 `git status` 与 `git diff`，确认未混入 `.env`、个人论文原件或 `work/` 临时任务目录，并核对 Git 作者身份配置正确。
