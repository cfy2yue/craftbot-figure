# 一幅图怎样讲清要预测的那一格

同一细胞有七个示意性的表达值。遮住其中一个后，模型能否结合可见表达和空间邻域估计这一项？这一页展示如何把问题画清楚。没有使用实验数据，也不比较模型的表现。

[生成整图](figure.png) · [160 mm 校样 PDF](figure.pdf) · [可编辑复刻 SVG](rebuild.svg) · [复刻 PDF](rebuild.pdf) · [图片与提示词版本记录](lineage.json)

![修改后的目标细胞与被遮挡的表达项，两路输入汇入同一个空间模型](figure.png)

**English caption**　**Estimating a masked gene expression value in its spatial context.** a, An orange cell identifies the target within a schematic tissue. The enlarged view illustrates its neighborhood. b, A spatial model uses the local context and the observed entries of the target cell’s expression profile to estimate the fourth entry. The dashed outline marks the masked input and the solid outline marks the prediction. Colors are illustrative. The drawing provides no reference value or performance estimate.

## 取舍

我们试排了两条路线。一条把组织、邻域、输入、模型和输出依次横排。另一条让组织与放大图共用半幅，把遮挡前后的同一位置上下对齐。第二条更容易看清到底改了哪一格。[Prov-GigaPath 图 1](https://www.nature.com/articles/s41586-024-07441-w/figures/1)提供了跨尺度追踪对象的参考，[SpatialGlue 图 1](https://www.nature.com/articles/s41592-024-02316-4/figures/1)提醒我们把多路输入的汇合点讲清楚。校样时同宽对照原图。没有将论文图片作为生图输入。

## 每一次传图与返修

下表列的是实际输入顺序。点击图名查看原始图片，点击末列可读当步提示词。工作时给橙色细胞起的文件名是 `cell-alt.png`，归档为 `cell.png`，原始提示词保留工作名。工作流首选 Image 2.6。本次通过内置 `image_gen` 执行，接口未提供型号选择或版本回执，实际型号未核实。

| 生成结果 | 传入图片 | 按最终用途检查 | 提示词 |
| --- | --- | --- | --- |
| [组织](tissue.png) · 1402 × 1122 | 无 | 整体轮廓紧凑，缩小后仍能分辨三个腔隙。 | [原文](tissue.txt) |
| [目标细胞](cell.png) · 1254 × 1254 | 组织 | 橙色细胞与蓝色组织笔触相近，缩到约 9 mm 仍只有一个清晰的深色核。 | [原文](cell.txt) |
| [表达条](profile.png) · 2172 × 724 | 无 | 七格、第四格虚线。空白表示遮挡，不能读成零。 | [原文](profile.txt) |
| [空间模块初版](block-context-v1.png) · 1706 × 922 | 组织、目标细胞 | 目标偏大，容易误读为尺寸差异。标注线像过程箭头。退回本层。 | [原文](block-context-v1.txt) |
| [空间模块修订](block-context.png) · 1706 × 922 | 空间模块初版 | 放大图中目标由约 255 × 253 px 缩至约 185 × 176 px，引线去掉箭头。组织小图仍有轻微比例差异。 | [原文](block-context.txt) |
| [预测模块](block-profile.png) · 1402 × 1122 | 表达条 | 逐格查两行，只有第四格改变身份。其余格按相同顺序对应。 | [原文](block-profile.txt) |
| [整图初版](figure-v1.png) · 1921 × 819 | 空间模块修订、预测模块 | 独立审阅者看懂了“补第四格”，却不确定每格是什么，也看不清模型收到哪些信息。 | [原文](figure-v1.txt) |
| [整图修订](figure.png) · 1921 × 819 | 整图初版 | 标题点明目标细胞基因表达，横向和纵向箭头都指向模型，另标组织为示意。 | [原文](figure.txt) |

**边界**　局部视野是示意重绘，不能从中读取精确邻居数、距离或真实组织学信息。色块无量纲刻度，前后颜色有轻微重绘差异。图中未规定模型具体读取哪类空间特征。若要示范一个可复算的近邻估计器，另见[数值练习](../README.md)。两幅图采用不同的示例。

## 等宽校样与后续复刻

生成整图按 160 mm 宽排版时约 305 dpi。`figure.pdf` 保留原图，为单张位图，字不可单独编辑。打开灰度校样时，仍可通过圆圈、引线、虚实轮廓和列位置定位目标。打印前需要在目标纸张上再看一次。

在通过以上检查后才[按生成稿重建](rebuild.py)。SVG 和复刻 PDF 使用可选取的英文标签、色块、模型箭头与预测引线。左侧组织与放大图保留原始像素，局部引线随位图保留。复刻 PDF 可提取 9 段文字，最小约 8.51 pt。1092 × 454 像素的组织裁片在复刻版中保持逐像素相同。字形由 Avenir Next Demi Bold 近似，PDF 嵌入字体子集，SVG 的字形受本机字体影响。14 个色块使用原区域的代表色，浅纹理有差异。两种版本均含生成式插画，请按用途和目标刊会规则选择。

在本目录运行以下命令，将复刻结果写入一个新目录。需要 Python 3.9+。

```sh
python3 -m pip install Pillow reportlab
python3 rebuild.py --out replica
python3 ../../../skills/craftbot-figure/scripts/check_layers.py lineage.json
```

脚本通过文件摘要发现原路径内容被换过，也能检查另存的选定版本是否真正连入最终图。若第一次修改了表达条，它会同时提示检查预测模块、整图初版和整图修订。新的传图记录仍需由绘图者填写，详情见[分层指南](../../../skills/craftbot-figure/references/design.md)。
