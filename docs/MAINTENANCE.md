# 代理维护手册

## 工作区

Git 仓库维护源位于 `skill/`。安装入口在已验证的目标下复制 Skill 并写入本机工作区绑定。命令行可用 `AUFE_WORKSPACE` 覆盖绑定，用 `AUFE_PYTHON`、`AUFE_MODELS` 或 `AUFE_PANDOC` 指定独立组件。第三方 API 优先读任务显式传入或工作区的 `.env`，再使用进程环境变量。日志只记录 Key 是否存在。

运行时默认位于工作区的 `runtime/`。维护者可在安装或更新时用 `-RuntimePath` 绑定另一个经过校验的本机运行时。移动工作区时在目标设备重建环境，以免沿用虚拟环境中的绝对解释器路径。

按 [任务接口](../skill/references/inputs.md) 交接本地任务输入。原 PDF、原始解析、页级检查点与人工复核分开保存。相同体例的多个文档用 `format --output-name review` 和 `format --output-name proposal` 各自渲染。格式候选与已核文类依格式目录。

## 更新和回退

先核验仓库来源和目标提交，运行 `setup.ps1 doctor` 确认实际 Skill 路径及工作区。随后对同一位置运行 `setup.ps1 update`，复测新的 Codex 会话与核心任务。更新时原 Skill 保存在同盘的 `.aufe-skill-backups`。需要回退时以旧版本源运行更新，核验实际加载目录，保留任务与真实 `.env`。

更新依赖时重建 Windows CPython 3.12 x64 带哈希的 lock，按已解析版本实测布局、OCR、公式和 Pandoc 引文。更换模型或供应商时记录数据授权、实际服务、输入模态、请求回执和失败恢复。更新格式时分别核查官方版本、语种与文献类型。跨设备仅按接收端实际证据记录通过。

## 交付检查

运行 `tests/check.py`、`tests/check_reading.py`、`tests/official_examples.py`。以公开和合成材料做真实短测，机构样本仅保存本地回执。发布前核对敏感路径、安装范围、Git 身份、版本与远端哈希。维护者设备按工作区约定同步已安装来源；学生只需运行仓库安装入口。
