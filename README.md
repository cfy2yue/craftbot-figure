# Craftbot Figure

为科研 **Figure 1 和方法图**设计的 Codex 技能。先调研优秀原图，用 **Image 2.6** 逐层画组件、模块和整图，再用外部读者能否复述来指导返修。适合 Agent 评测框架、基于个体的仿真、AI 结构生物学和组学。

[复制完整提示词](skills/craftbot-figure/references/prompt.md) · [查看分层生成记录](examples/craftbot-figure/layered/README.md) · [查阅原图选例](skills/craftbot-figure/references/atlas.md) · [拿现稿做审查](skills/craftbot-figure/references/review.md)

![从组织局部和目标细胞的遮挡表达谱估计一个值。教学示意图。](examples/craftbot-figure/layered/figure.png)

**示意任务**　一个细胞的表达谱里有一项被遮挡了。读者能否只看图，就找到这个细胞、模型收到的空间信息和唯一需要估计的位置？这幅图用于讲解制作方法，不包含实验观测或性能结论。[对照生成原稿和可编辑复刻](examples/craftbot-figure/layered/README.md)。

## 直接使用

将下面的委托连同论文材料发给已安装技能的 Codex，或将[独立版提示词](skills/craftbot-figure/references/prompt.md)交给能查阅文献、传入图片并生成图片的助手。

> $craftbot-figure 根据当前项目的正文、代码和原始材料制作 Figure 1。先找能解决同一表达难题的顶刊和顶会原图，指出哪些地方值得学，哪些地方可以做得更好。全程用白底。讲并列能力就用中心简图，讲判据则从原文追到结论。需要叠放文献时优选 5–8 篇真文献，后页各露一行，前页展开关键原句。分数靠近证据，去掉仪表盘式进度条。默认用 Image 2.6 先生成组件，实际传入组件生成各模块，再用通过检查的模块生成整图。多来源总览可以用图谱式构图。按对象和阅读场景自行挑选风格。所有文献须能追溯到真文献，缺原页时请我提供 PDF。逐层按版面尺寸验收，允许回到下层重做。请新读者先看图复述，再检查美工与文字克制、事实与误读、配色与层次。把参考图、上一稿和本稿同宽对照，先修最影响理解的地方。整图通过后再尝试等比例复刻可编辑版，保留生成原图和未解决的差异。

### 安装

```sh
git clone https://github.com/cfy2yue/craftbot-figure.git
cd craftbot-figure
python3 install.py craftbot-figure
```

安装器只复制本技能，默认位置是 `~/.codex/skills/craftbot-figure`。设置过 `CODEX_HOME` 时使用其下的 `skills/`。已有同名路径会跳过。安装后打开新会话，输入 `$craftbot-figure`。Python 3.9+ 即可安装。绘图和参考图输入由运行环境提供，安装器不会下载模型或配置付费服务。

远端已经有这份仓库时，可从仓库根目录运行 `python3 install.py`。先检查安装器返回的路径。已有同名技能时安装器不会替换它。安装目录中的 [SKILL.md](skills/craftbot-figure/SKILL.md) 和 [完整提示词](skills/craftbot-figure/references/prompt.md) 均可离线阅读。生成图片需要环境本身提供相应工具。暂时只能读写文件时，先整理逐层提示词、允许传入的素材、目标尺寸和回传路径，待图片回传后从对应层验收。

## 按题目选风格

讲并列能力，用白底简图。讲判据，从有真实出处的一句话连到结论。讲多尺度问题，试一张远看有主体、近看有细节的图谱。结构、数值比较和软件演示各有不同的处理方式。[看选择依据及试稿方法](skills/craftbot-figure/references/design.md)。

所有构图默认白底。文献集合可将 5–8 篇真实来源平行错开，每页露出一行，最前一篇保留关键摘引。只找到少量相关资料就减少张数。背景文献与实际用于判断的原文分开标明。文献的前页、后页和局部放大都要有据可查。正式出图缺首页或正文时，请用户提供对应 PDF。[文献与摘录检查](skills/craftbot-figure/references/sources.md)附有可选的离线核对工具，不会自行上传材料。

## 按哪一步开始

| 手里的材料 | 做法 |
| --- | --- |
| 只有方法、数据和结论 | [看同类原图](skills/craftbot-figure/references/atlas.md)，用两种阅读路线试排，选一个对象贯穿全图。 |
| 有插画或部分面板 | [逐层生成](skills/craftbot-figure/references/design.md)，实际传入合格图片。上层发现误读时，回到最早出错的组件或模块。 |
| 已有完整稿 | [三项审查](skills/craftbot-figure/references/review.md)，先遮住图注请人复述，再核对证据。记录读错的位置，改完用新稿验证。 |
| 需要改字号、栏宽或交矢量稿 | 在生成稿基础上[复刻并校样](skills/craftbot-figure/references/proof.md)，检查表意与细节。明确哪些层仍是位图。 |

默认首选 Image 2.6。若工具不显示实际模型版本，生成记录需明确标出。图片参考不能传入时，报告缺失环节。代码复刻放在整图验收后。实验照片、精确结构、测量曲线和数据图层仍须来自可核验的原始材料。投稿前请核对目标刊会对生成式图像的要求。

## 四个独立的科学核验练习

下列程序化样图用来检查距离、掩码、信息隔离和个体更新。它们与页首的模型生图示例分开存放。[查看图注、返修记录和离线复现方法](examples/craftbot-figure/README.md)。

| 题目 | 读者能否看出 | 可编辑图与校样 |
| --- | --- | --- |
| AI 结构生物学 | 线性序列上相差 62 位的残基，在空间中相隔多远？ | [SVG](examples/craftbot-figure/figures/fold.svg) · [双栏](examples/craftbot-figure/figures/fold.pdf) · [单栏重排](examples/craftbot-figure/figures/fold-narrow.pdf) · [前后对照](examples/craftbot-figure/before-after.pdf) |
| 空间组学 | 哪个零值参与平均，哪个缺失值需要预测？ | [SVG](examples/craftbot-figure/figures/spatial.svg) · [PDF](examples/craftbot-figure/figures/spatial.pdf) |
| Agent 评测 | 工具的返回和测试答案各在什么时候可见？ | [SVG](examples/craftbot-figure/figures/harness.svg) · [PDF](examples/craftbot-figure/figures/harness.pdf) |
| 个体仿真 | 一次局部转向如何联系到群体方向一致性？ | [SVG](examples/craftbot-figure/figures/shoal.svg) · [PDF](examples/craftbot-figure/figures/shoal.pdf) |

## 检查和使用范围

```sh
python3 -m unittest discover -s tests -p 'test_figure*.py'
```

可选校样工具使用 PyMuPDF，缺少它时对应测试自动跳过。详见[定尺与灰度检查](skills/craftbot-figure/references/proof.md)。同宽校样可能包含手稿和参考面板，只在获准的范围内使用。

原创说明、技能、程序和测试采用 [MIT](LICENSE)。生成示意图的制作过程与输入见[来源记录](examples/craftbot-figure/layered/README.md)。公开结构数据来源为 [PDB 1UBQ](https://www.rcsb.org/structure/1UBQ)。引用论文的图形及第三方作品归相应权利人所有，仓库只提供参考链接和独立分析。
