# 冻结视觉模型如何用少量正常图识别工业缺陷——以 CVPR 2026 为主线的文献综述

**阅读范围**　文献综述

## 研究问题

工业产线冷启动时，每种产品只有 1、2 或 4
张正常参考图，且缺陷标签稀缺。冻结预训练视觉编码器后，应该如何描述正常外观，才能同时发现异常图像、定位缺陷并控制推理开销？本文考察
2026 年 CVPR 主会的 SubspaceAD 与
FastRef，把它们放到正常参考建模的演进中比较。此处的“免训练”指无需对目标任务微调骨干权重。建立参考库、拟合
PCA 或在推理时更新原型仍有计算成本。

## 研究方法

采用聚焦的叙述性综述，检索截至 2026 年 12 月 2 日。用
`few-shot industrial anomaly detection`、`training-free`、`normal subspace`
和题名或 DOI 在 CVF Open Access、arXiv、Crossref 和 SpringerLink
检索或回溯，在 DataCite 与 MDPI 补核。其中 SpringerLink 通过 Edge 和安财
WebVPN
访问。核心纳入冻结表征、正常样本参考以及有工业基准结果的研究。保留一项严格零样本研究和一项使用全部正常训练图的研究，作为样本预算边界。用
DOI
或题名、首作者和会议年份合并重复版本，优先阅读已收录论文的公开接收稿或期刊正式版。LocalSubspaceAD
单列其 arXiv v1 状态。筛选和版本决策可在检索台账回查。 [检索与原页记录](cvpr-2026-sources.json)

## 材料与数据

纳入 7 篇，含 4 篇会议主会论文、2 篇期刊论文和 1 篇预印本。MVTec AD 和
VisA 是多数少样本研究共用的基准。FastRef 补充 MPDD 和
RealIAD，LocalSubspaceAD 补充 Real-IAD。图像 AUROC
衡量识别异常样本的排序能力，像素 AUROC/AUPR 和 AUPRO
衡量不同层面的缺陷定位表现。正文采用每篇论文明确的设置和对应表格，性能差值仅用于解释同文对照或有明确配对协议的实验。

## 主要发现

现有证据最支持把**正常参考怎么组织**当作独立设计变量。近邻检索保留每个正常图块的细节。全局
PCA 用较小的统计模型概括正常变化，在 VisA
上尤其值得作为基线。查询自适应能补少样本覆盖不足，但同时会把异常带入重建。把正常特征分组成多个局部子空间则更有利于
PCB
等外观组成复杂的类别，单实例类别的收益可能反向。生产部署需要同时看误报、定位和延迟，单个基准的平均
AUROC 无法决定哪种方案更合适。

## 局限

样本为定向筛选的英文研究，未估计所有数据库的召回率，也未复跑论文的视觉模型实验。不同论文的骨干、输入分辨率、参考抽样、阈值和硬件存在差异。MVTec
AD 与 VisA 的平均分无法覆盖新产线的光照变化、良品分布漂移和罕见缺陷。对
LocalSubspaceAD 的发现按预印本证据处理。

## 分歧与证据缺口

两篇 CVPR 2026 主会研究从不同环节入手。SubspaceAD 压缩参考表征，FastRef
在处理查询图时修正参考。现有报告尚难判断，在相同
DINOv2、分辨率、参考图和计算预算下，两者能否叠加，以及面对带噪或不典型的正常参考时，哪一种更容易造成漏检。SubspaceAD
摘要与表 1 的单样本数据不一致，本文使用表 1
的五种子结果，并保留摘要差异的来源。

## 可收敛的研究问题

在固定 DINOv2 骨干、输入分辨率和每类相同的 1/2/4
张参考图后，按类别正常外观的异质性选择全局或局部
PCA，能否在相同部署预算下，比固定全局 PCA 更稳定地降低误报？可在 MVTec
AD、VisA 与 Real-IAD
预先划定无缺陷验证集，锁定阈值和评分规则，配对比较近邻检索、全局
PCA、局部 PCA，再加一个带与不带 FastRef
的消融组。报告以类别为单位的区间估计、固定低误报率下的召回率、像素
AUPR/AUPRO，以及批量为 1 的 P95 延迟和每类模型存储。

## 从视觉语言提示到正常图块检索

WinCLIP+ 利用文本描述与正常参考，适合比较类别语义先验的贡献。AnomalyDINO
省去文本分支，把图块表征与正常记忆库匹配。原论文在 MVTec AD 和 VisA
的单样本结果见下表。两项研究说明局部正常参考很有价值，也提示有限的图块库容易把背景或未覆盖的良品变化判成异常。

- WinCLIP+ 在冻结 CLIP
  上把正常参考图的图像块和窗口与文本状态提示结合。<sup>\[1\]</sup>　[WinCLIP:
  Zero-/Few-Shot Anomaly Classification and Segmentation, PDF 第 5
  页](https://openaccess.thecvf.com/content/CVPR2023/papers/Jeong_WinCLIP_Zero-Few-Shot_Anomaly_Classification_and_Segmentation_CVPR_2023_paper.pdf#page=5)
- 表 1 给出 1-shot 图像 AUROC，MVTec AD 为 93.1%，VisA 为
  83.8%。<sup>\[1\]</sup>　[WinCLIP: Zero-/Few-Shot Anomaly
  Classification and Segmentation, PDF 第 7
  页](https://openaccess.thecvf.com/content/CVPR2023/papers/Jeong_WinCLIP_Zero-Few-Shot_Anomaly_Classification_and_Segmentation_CVPR_2023_paper.pdf#page=7)
- 表 4 给出 1-shot 像素 AUROC，MVTec AD 为 95.2%，VisA 为
  96.4%。<sup>\[1\]</sup>　[WinCLIP: Zero-/Few-Shot Anomaly
  Classification and Segmentation, PDF 第 8
  页](https://openaccess.thecvf.com/content/CVPR2023/papers/Jeong_WinCLIP_Zero-Few-Shot_Anomaly_Classification_and_Segmentation_CVPR_2023_paper.pdf#page=8)
- 图像块在 DINOv2
  特征库中做最近邻匹配，查询图中较大的图块距离用于图像级评分。<sup>\[2\]</sup>　[AnomalyDINO:
  Boosting Patch-Based Few-Shot Anomaly Detection with DINOv2, PDF 第 4
  页](https://openaccess.thecvf.com/content/WACV2025/papers/Damm_AnomalyDINO_Boosting_Patch-Based_Few-Shot_Anomaly_Detection_with_DINOv2_WACV_2025_paper.pdf#page=4)
- 表 2 中 672 像素的 AnomalyDINO-S 在 MVTec AD 的 1-shot 图像和像素
  AUROC 为 96.6% 和 96.8%。<sup>\[2\]</sup>　[AnomalyDINO: Boosting
  Patch-Based Few-Shot Anomaly Detection with DINOv2, PDF 第 6
  页](https://openaccess.thecvf.com/content/WACV2025/papers/Damm_AnomalyDINO_Boosting_Patch-Based_Few-Shot_Anomaly_Detection_with_DINOv2_WACV_2025_paper.pdf#page=6)
- 表 3 对应配置在 VisA 的 1-shot 图像和像素 AUROC 为 87.4% 和
  97.8%。<sup>\[2\]</sup>　[AnomalyDINO: Boosting Patch-Based Few-Shot
  Anomaly Detection with DINOv2, PDF 第 7
  页](https://openaccess.thecvf.com/content/WACV2025/papers/Damm_AnomalyDINO_Boosting_Patch-Based_Few-Shot_Anomaly_Detection_with_DINOv2_WACV_2025_paper.pdf#page=7)

## CVPR 2026 的两条路线

SubspaceAD 用冻结 DINOv2-G 的图块特征拟合单个 PCA
子空间，检索时可以只保留均值和主方向。FastRef 则在处理查询图时调整正常原型，同时约束重构结果与原始正常分布的偏差。它能作为已有方法的插件。作者的同表结果显示，在
1-shot 下，加入 FastRef 把 AnomalyDINO 的 RealIAD 图像 AUROC 从 73.3%
提高到 77.8%，VisA 从 82.2% 提高到 84.6%。这两个差值只来自 FastRef
自己的对照，未与下表跨论文拼接。

- 冻结 DINOv2-G 提取图块表征，PCA
  拟合正常子空间，查询残差用于异常判定。<sup>\[3\]</sup>　[SubspaceAD:
  Training-Free Few-Shot Anomaly Detection via Subspace Modeling, PDF 第
  3 页](https://openaccess.thecvf.com/content/CVPR2026/papers/Lendering_SubspaceAD_Training-Free_Few-Shot_Anomaly_Detection_via_Subspace_Modeling_CVPR_2026_paper.pdf#page=3)
- 表 1 的 1-shot 结果为 MVTec AD 97.1/97.5、VisA 93.4/98.2（图像/像素
  AUROC，单位 %）。正文第 4.5
  节支持该表的报告口径。<sup>\[3\]</sup>　[SubspaceAD: Training-Free
  Few-Shot Anomaly Detection via Subspace Modeling, PDF 第 6
  页](https://openaccess.thecvf.com/content/CVPR2026/papers/Lendering_SubspaceAD_Training-Free_Few-Shot_Anomaly_Detection_via_Subspace_Modeling_CVPR_2026_paper.pdf#page=6)
- 摘要的四个 1-shot 数值为 98.0/97.6 和 93.3/98.3，与表 1
  的逐项数据不一致。<sup>\[3\]</sup>　[SubspaceAD: Training-Free
  Few-Shot Anomaly Detection via Subspace Modeling, PDF 第 1
  页](https://openaccess.thecvf.com/content/CVPR2026/papers/Lendering_SubspaceAD_Training-Free_Few-Shot_Anomaly_Detection_via_Subspace_Modeling_CVPR_2026_paper.pdf#page=1)
- 作者消融了特征层、主干规模和 PCA
  方差阈值。较大主干有准确率收益，也影响部署成本。<sup>\[3\]</sup>　[SubspaceAD:
  Training-Free Few-Shot Anomaly Detection via Subspace Modeling, PDF 第
  8 页](https://openaccess.thecvf.com/content/CVPR2026/papers/Lendering_SubspaceAD_Training-Free_Few-Shot_Anomaly_Detection_via_Subspace_Modeling_CVPR_2026_paper.pdf#page=8)
- 推理时用查询特征更新原型，并通过最优传输把原型拉回正常分布，试图限制查询缺陷对原型的污染。<sup>\[4\]</sup>　[FastRef:
  Fast Prototype Refinement for Few-shot Industrial Anomaly Detection,
  PDF 第 3 页](https://openaccess.thecvf.com/content/CVPR2026/papers/Li_FastRef_Fast_Prototype_Refinement_for_Few-shot_Industrial_Anomaly_Detection_CVPR_2026_paper.pdf#page=3)
- 表 2 中，单样本下加 FastRef 的 AnomalyDINO 在 VisA 图像 AUROC 从 82.2%
  到 84.6%，在 RealIAD 从 73.3% 到 77.8%。<sup>\[4\]</sup>　[FastRef:
  Fast Prototype Refinement for Few-shot Industrial Anomaly Detection,
  PDF 第 7 页](https://openaccess.thecvf.com/content/CVPR2026/papers/Li_FastRef_Fast_Prototype_Refinement_for_Few-shot_Industrial_Anomaly_Detection_CVPR_2026_paper.pdf#page=7)
- FastRef 的 AnomalyDINO 试验使用 DINOv2 最小款和 448
  像素输入，不能把其基线直接等同于其他论文的 672
  像素配置。<sup>\[4\]</sup>　[FastRef: Fast Prototype Refinement for
  Few-shot Industrial Anomaly Detection, PDF 第 6
  页](https://openaccess.thecvf.com/content/CVPR2026/papers/Li_FastRef_Fast_Prototype_Refinement_for_Few-shot_Industrial_Anomaly_Detection_CVPR_2026_paper.pdf#page=6)

## 单个正常子空间什么时候不够

LocalSubspaceAD 用 k-means 把正常图块分簇，每簇拟合
PCA，并按最小重投影残差评分。10 个种子的同主干比较中，DINOv2 在 VisA
的图像 AUROC 平均增益为 1.36 个百分点，PCB 组为 2.78 点，但单实例组为
−0.69
点。结果支持“正常外观越多样，局部模型越值得试”的假设。组件数过大会增加计算，也可能让少样本簇变得过稀。

- 主实验在三个数据集用
  1/2/4-shot，并让重新运行的基线共享支持样本。<sup>\[5\]</sup>　[One
  Subspace Is Not Enough: LocalSubspaceAD for Training-Free Few-Shot
  Anomaly Detection, PDF 第 5
  页](https://arxiv.org/pdf/2611.32424v1#page=5)
- 预印本表 2、表 3 采用同主干比较。VisA DINOv2 图像 AUROC 平均提高 1.36
  个百分点，PCB 组提高 2.78 点，单实例组下降 0.69
  点。<sup>\[5\]</sup>　[One Subspace Is Not Enough: LocalSubspaceAD for
  Training-Free Few-Shot Anomaly Detection, PDF 第 8
  页](https://arxiv.org/pdf/2611.32424v1#page=8)

## 两个样本预算边界

没有目标参考图时，FreqPrompt-AD
通过冻结视觉语言模型把高频残差信息与局部文本证据结合。它的增益来自自己的严格零样本对照。正常参考充足时，DT-FS
的两个冻结 DINOv3 特征层分别检索，再合并异常得分。在 DT-FS
的同骨干对照中，VisA 像素 AUPR 提升 3.920
个百分点。其归一化消融还显示，逐图缩放会抹去绝对距离尺度，影响跨图异常排序。这两篇期刊论文对“参考预算与打分如何相互作用”有用，未纳入少样本数字对比。

- 严格零样本分支在其四个数据集同口径对照中，相较 DLVP-CLIP
  的平均图像/像素 AUROC 提升 2.05/2.15
  个百分点。<sup>\[6\]</sup>　[FreqPrompt-AD: Frequency-guided local
  semantic prompting for zero-shot industrial anomaly detection and
  segmentation, PDF 第 11
  页](https://link.springer.com/content/pdf/10.1007/s44443-026-01084-9.pdf#page=11)
- 类别记忆库从全部正常训练图抽取图块，每类每次至多保存 8192
  个图块索引。这个研究的参考预算与 1-shot
  实验不同。<sup>\[7\]</sup>　[Unsupervised Industrial Anomaly Detection
  and Localization via Anomaly Score Fusion of Dual-Layer DINOv3
  Features, PDF 第 5
  页](https://www.mdpi.com/2079-9292/15/21/5060/pdf#page=5)
- 表 6 显示同主干下先独立检索再融合可提高像素 AUPR。表 7
  的事后诊断显示逐图归一化会削弱跨图排序。<sup>\[7\]</sup>　[Unsupervised
  Industrial Anomaly Detection and Localization via Anomaly Score Fusion
  of Dual-Layer DINOv3 Features, PDF 第 13
  页](https://www.mdpi.com/2079-9292/15/21/5060/pdf#page=13)

## 单样本结果对照

下表为各论文所列配置，单位为 %，单元格顺序为图像 AUROC / 像素
AUROC。它用来定位证据和设置差异。不同方法的随机种子、骨干与输入分辨率未统一。

| 方法和数据出处 | MVTec AD | VisA | 模型或本行的比较条件 |
|----|---:|---:|----|
| WinCLIP+，CVPR 2023 表 1、4<sup>\[1\]</sup> | 93.1 / 95.2 | 83.8 / 96.4 | CLIP 加正常参考 |
| AnomalyDINO-S，WACV 2025 表 2、3<sup>\[2\]</sup> | 96.6 / 96.8 | 87.4 / 97.8 | DINOv2-S，672 像素 |
| SubspaceAD，CVPR 2026 表 1<sup>\[3\]</sup> | 97.1 / 97.5 | 93.4 / 98.2 | DINOv2-G，672 像素，五种子均值 |
| AnomalyDINO 加 FastRef，CVPR 2026 表 2<sup>\[4\]</sup> | 97.0 / 96.5 | 84.6 / 97.2 | DINOv2-S，448 像素 |

- 表 1 给出 1-shot 图像 AUROC，MVTec AD 为 93.1%，VisA 为
  83.8%。<sup>\[1\]</sup>　[WinCLIP: Zero-/Few-Shot Anomaly
  Classification and Segmentation, PDF 第 7
  页](https://openaccess.thecvf.com/content/CVPR2023/papers/Jeong_WinCLIP_Zero-Few-Shot_Anomaly_Classification_and_Segmentation_CVPR_2023_paper.pdf#page=7)
- 表 4 给出 1-shot 像素 AUROC，MVTec AD 为 95.2%，VisA 为
  96.4%。<sup>\[1\]</sup>　[WinCLIP: Zero-/Few-Shot Anomaly
  Classification and Segmentation, PDF 第 8
  页](https://openaccess.thecvf.com/content/CVPR2023/papers/Jeong_WinCLIP_Zero-Few-Shot_Anomaly_Classification_and_Segmentation_CVPR_2023_paper.pdf#page=8)
- 表 2 中 672 像素的 AnomalyDINO-S 在 MVTec AD 的 1-shot 图像和像素
  AUROC 为 96.6% 和 96.8%。<sup>\[2\]</sup>　[AnomalyDINO: Boosting
  Patch-Based Few-Shot Anomaly Detection with DINOv2, PDF 第 6
  页](https://openaccess.thecvf.com/content/WACV2025/papers/Damm_AnomalyDINO_Boosting_Patch-Based_Few-Shot_Anomaly_Detection_with_DINOv2_WACV_2025_paper.pdf#page=6)
- 表 3 对应配置在 VisA 的 1-shot 图像和像素 AUROC 为 87.4% 和
  97.8%。<sup>\[2\]</sup>　[AnomalyDINO: Boosting Patch-Based Few-Shot
  Anomaly Detection with DINOv2, PDF 第 7
  页](https://openaccess.thecvf.com/content/WACV2025/papers/Damm_AnomalyDINO_Boosting_Patch-Based_Few-Shot_Anomaly_Detection_with_DINOv2_WACV_2025_paper.pdf#page=7)
- 表 1 的 1-shot 结果为 MVTec AD 97.1/97.5、VisA 93.4/98.2（图像/像素
  AUROC，单位 %）。正文第 4.5
  节支持该表的报告口径。<sup>\[3\]</sup>　[SubspaceAD: Training-Free
  Few-Shot Anomaly Detection via Subspace Modeling, PDF 第 6
  页](https://openaccess.thecvf.com/content/CVPR2026/papers/Lendering_SubspaceAD_Training-Free_Few-Shot_Anomaly_Detection_via_Subspace_Modeling_CVPR_2026_paper.pdf#page=6)
- 表 2 中，单样本下加 FastRef 的 AnomalyDINO 在 VisA 图像 AUROC 从 82.2%
  到 84.6%，在 RealIAD 从 73.3% 到 77.8%。<sup>\[4\]</sup>　[FastRef:
  Fast Prototype Refinement for Few-shot Industrial Anomaly Detection,
  PDF 第 7 页](https://openaccess.thecvf.com/content/CVPR2026/papers/Li_FastRef_Fast_Prototype_Refinement_for_Few-shot_Industrial_Anomaly_Detection_CVPR_2026_paper.pdf#page=7)
- FastRef 的 AnomalyDINO 试验使用 DINOv2 最小款和 448
  像素输入，不能把其基线直接等同于其他论文的 672
  像素配置。<sup>\[4\]</sup>　[FastRef: Fast Prototype Refinement for
  Few-shot Industrial Anomaly Detection, PDF 第 6
  页](https://openaccess.thecvf.com/content/CVPR2026/papers/Li_FastRef_Fast_Prototype_Refinement_for_Few-shot_Industrial_Anomaly_Detection_CVPR_2026_paper.pdf#page=6)

## 来源证据

- 冻结 DINOv2-G 提取图块表征，PCA
  拟合正常子空间，查询残差用于异常判定。<sup>\[3\]</sup>　[SubspaceAD:
  Training-Free Few-Shot Anomaly Detection via Subspace Modeling, PDF 第
  3 页](https://openaccess.thecvf.com/content/CVPR2026/papers/Lendering_SubspaceAD_Training-Free_Few-Shot_Anomaly_Detection_via_Subspace_Modeling_CVPR_2026_paper.pdf#page=3)
- 表 1 的 1-shot 结果为 MVTec AD 97.1/97.5、VisA 93.4/98.2（图像/像素
  AUROC，单位 %）。正文第 4.5
  节支持该表的报告口径。<sup>\[3\]</sup>　[SubspaceAD: Training-Free
  Few-Shot Anomaly Detection via Subspace Modeling, PDF 第 6
  页](https://openaccess.thecvf.com/content/CVPR2026/papers/Lendering_SubspaceAD_Training-Free_Few-Shot_Anomaly_Detection_via_Subspace_Modeling_CVPR_2026_paper.pdf#page=6)
- 推理时用查询特征更新原型，并通过最优传输把原型拉回正常分布，试图限制查询缺陷对原型的污染。<sup>\[4\]</sup>　[FastRef:
  Fast Prototype Refinement for Few-shot Industrial Anomaly Detection,
  PDF 第 3 页](https://openaccess.thecvf.com/content/CVPR2026/papers/Li_FastRef_Fast_Prototype_Refinement_for_Few-shot_Industrial_Anomaly_Detection_CVPR_2026_paper.pdf#page=3)
- 表 2 中，单样本下加 FastRef 的 AnomalyDINO 在 VisA 图像 AUROC 从 82.2%
  到 84.6%，在 RealIAD 从 73.3% 到 77.8%。<sup>\[4\]</sup>　[FastRef:
  Fast Prototype Refinement for Few-shot Industrial Anomaly Detection,
  PDF 第 7 页](https://openaccess.thecvf.com/content/CVPR2026/papers/Li_FastRef_Fast_Prototype_Refinement_for_Few-shot_Industrial_Anomaly_Detection_CVPR_2026_paper.pdf#page=7)
- 预印本表 2、表 3 采用同主干比较。VisA DINOv2 图像 AUROC 平均提高 1.36
  个百分点，PCB 组提高 2.78 点，单实例组下降 0.69
  点。<sup>\[5\]</sup>　[One Subspace Is Not Enough: LocalSubspaceAD for
  Training-Free Few-Shot Anomaly Detection, PDF 第 8
  页](https://arxiv.org/pdf/2611.32424v1#page=8)
- 严格零样本分支在其四个数据集同口径对照中，相较 DLVP-CLIP
  的平均图像/像素 AUROC 提升 2.05/2.15
  个百分点。<sup>\[6\]</sup>　[FreqPrompt-AD: Frequency-guided local
  semantic prompting for zero-shot industrial anomaly detection and
  segmentation, PDF 第 11
  页](https://link.springer.com/content/pdf/10.1007/s44443-026-01084-9.pdf#page=11)
- 表 6 显示同主干下先独立检索再融合可提高像素 AUPR。表 7
  的事后诊断显示逐图归一化会削弱跨图排序。<sup>\[7\]</sup>　[Unsupervised
  Industrial Anomaly Detection and Localization via Anomaly Score Fusion
  of Dual-Layer DINOv3 Features, PDF 第 13
  页](https://www.mdpi.com/2079-9292/15/21/5060/pdf#page=13)
## 参考文献

\[1\] Jeong J, Zou Y, Kim T, et al. WinCLIP: Zero-/Few-Shot Anomaly Classification and Segmentation\[C/OL\]//2023 IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), 2023: 19606-19616. <https://openaccess.thecvf.com/content/CVPR2023/html/Jeong_WinCLIP_Zero-Few-Shot_Anomaly_Classification_and_Segmentation_CVPR_2023_paper.html>. DOI:[10.1109/cvpr52729.2023.01878](https://doi.org/10.1109/cvpr52729.2023.01878).

\[2\] Damm S, Laszkiewicz M, Lederer J, et al. AnomalyDINO: Boosting Patch-Based Few-Shot Anomaly Detection with DINOv2\[C/OL\]//2025 IEEE/CVF Winter Conference on Applications of Computer Vision (WACV), 2025: 1319-1329. <https://openaccess.thecvf.com/content/WACV2025/html/Damm_AnomalyDINO_Boosting_Patch-Based_Few-Shot_Anomaly_Detection_with_DINOv2_WACV_2025_paper.html>. DOI:[10.1109/wacv61041.2025.00136](https://doi.org/10.1109/wacv61041.2025.00136).

\[3\] Lendering C, Akdag E, Bondarev E. SubspaceAD: Training-Free Few-Shot Anomaly Detection via Subspace Modeling\[C/OL\]//IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), 2026: 28557-28566. <https://openaccess.thecvf.com/content/CVPR2026/papers/Lendering_SubspaceAD_Training-Free_Few-Shot_Anomaly_Detection_via_Subspace_Modeling_CVPR_2026_paper.pdf>.

\[4\] Li Y, Tian L, Dai Y, et al. FastRef: Fast Prototype Refinement for Few-shot Industrial Anomaly Detection\[C/OL\]//IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), 2026: 43040-43049. <https://openaccess.thecvf.com/content/CVPR2026/html/Li_FastRef_Fast_Prototype_Refinement_for_Few-shot_Industrial_Anomaly_Detection_CVPR_2026_paper.html>.

\[5\] Pröll D, Hegenbart S. One Subspace Is Not Enough: LocalSubspaceAD for Training-Free Few-Shot Anomaly Detection\[PP/OL\]. V1. arXiv (2026-11-24) \[2026-12-02\]. <https://arxiv.org/abs/2611.32424v1>. DOI:[10.48550/arxiv.2611.32424](https://doi.org/10.48550/arxiv.2611.32424).

\[6\] Qiao S, Liu C. FreqPrompt-AD: Frequency-guided local semantic prompting for zero-shot industrial anomaly detection and segmentation\[J/OL\]. Journal of King Saud University Computer and Information Sciences, 2026, 38(7): 696. <https://link.springer.com/article/10.1007/s44443-026-01084-9>. DOI:[10.1007/s44443-026-01084-9](https://doi.org/10.1007/s44443-026-01084-9).

\[7\] Liang B, Liang W, Liang H, et al. Unsupervised Industrial Anomaly Detection and Localization via Anomaly Score Fusion of Dual-Layer DINOv3 Features\[J/OL\]. Electronics, 2026, 15(21): 5060. <https://www.mdpi.com/2079-9292/15/21/5060>. DOI:[10.3390/electronics15215060](https://doi.org/10.3390/electronics15215060).
