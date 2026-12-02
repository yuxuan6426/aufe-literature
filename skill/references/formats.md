# 目标格式与版本

先识别目标。课程作业以教师公布要求为准。毕业论文查安财校级、学院和当前届次发布的模板。期刊及会议投稿查对应投稿阶段的指南。无指定要求的中文任务使用现行 GB/T 7714，英文任务先确认常用的学科体例。不同名称的 Harvard 变体各自建档。

## 查新和选择

1. 用 `formats` 找对应条目，阅读条目的官方来源、版本与验收状态。按用户的课程、学院、届次、期刊或当届会议名称检索对应规则。
2. 用 `style-check JOB ID` 检查上游规则来源。任务中每个格式首次排版自动查看。来源摘要变化时，打开官方页核对影响范围、生效日期及差异。记录为新候选版本，保留历史版本资产和回执。
3. 向用户呈现差异，旧版用对应历史条目加 `--use-saved`。新版经过目标类型样例验收后，用新版本的条目。若官方来源不可达，提示日期和回执中的原因。网络证书验证失败时，可由浏览器查阅官方页面，再由用户决定是否用 `--use-saved` 沿用已验收版本。候选样式可带 `--draft` 生成标记样例。
4. 用 Pandoc 3.9.0.2 处理 CSL。每个已收录的样式保留来源、版本和 SHA-256。回执记录检查结果、样式及输出摘要。规范核查与渲染审核发现差异时，保留官方规则优先，并按其示例修订。

## 验收维度

查正文引用、文末排序、多作者截断、同作者同年区别、中英混排、双语姓名、DOI 与 URL、在线优先、文章号与页码。各场景增加适用的会议论文、学位论文、专著、标准、网页、数据集和软件。核查 CSL 的正文与书目结果，对学校、刊物和当届会议的覆盖以当前可查的官方规则和实际样例为依据。

已验收样式会注明已验证的文献类型和语种。不同文献类型和语种按对应样式的验收范围处理。GB/T 7714—2025 两种体例支持 `[PP/OL]`，成稿使用实际访问日期和有效公开地址。审阅其他样式可先生成草稿。

公共入口包括 [国家标准现行信息](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=C6CE52E55AC09B9C79A20AEA77CEDD14)、[APA 参考文献样例](https://apastyle.apa.org/style-grammar-guidelines/references/examples/)、[Chicago 引文指南](https://www.chicagomanualofstyle.org/tools_citationguide.html)、[MLA 引文指南](https://style.mla.org/works-cited/works-cited-a-quick-guide/)、[OSCOLA](https://www.law.ox.ac.uk/oscola) 和 [CSL 样式仓库](https://github.com/citation-style-language/styles)。
