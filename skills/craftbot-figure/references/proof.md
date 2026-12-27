# 从分层原稿到印刷校样

## 追踪原稿和返修

运行 `python3 scripts/check_layers.py /path/to/lineage.json`。只需 Python 3.9+ 标准库。此处路径是示例。将清单放在一个项目图稿目录顶层，按**实际生成次序**保存以下信息。公开仓库有一份[可运行样例](https://github.com/cfy2yue/craftbot-figure/blob/main/examples/craftbot-figure/layered/lineage.json)。

- 顶层的 `steps` 为数组。每步包含 `stage`（`element`、`block` 或 `figure`）、`image`、`prompt`、`image_sha256`、`prompt_sha256` 和 `inputs`。路径相对于清单，指向本目录或下级目录。哈希按初次留存的文件字节计算。记录实际工具名和可证实的模型版本，版本不详时用 `null`。
- `inputs` 按传图顺序列出参与生成的上游图片路径，初次生成的独立组件可用空数组。修订时新建版本，把被修改的稿件也列为输入。来源只供本地查阅时，单独注明用途，不把未传入的图列作模型输入。
- 顶层 `final` 指向选定的生成整图，`required_assets` 列出这张图必须用到的组件和模块通过稿。换稿要回到受影响的环节复验，不能靠重写哈希抹去版本差异。
- 退出码 0 说明记录的依赖与文件版本相符，1 表示需复查，2 表示文件或清单格式有误。脚本不能证明实际传了图，也不判断模型有没有画对。另存实际调用记录和看图结论。

## 按相同版面尺寸比较

先把成图和参考面板各自紧裁成一页 PDF、PNG 或 JPEG。不要将一幅图与整张论文页比较。参考仅在本地检查，留在分发目录外。脚本不访问网络。校样会包含你传入的参考图，文字检查结果也可能包含手稿片段。

在本技能目录运行。需要 Python 3.9+ 和 PyMuPDF。使用支持该解释器的新版包，推荐 1.26 或更高版本。

```sh
python3 -m pip install 'PyMuPDF>=1.24.4'
python3 scripts/proof.py draft.pdf --width-mm 180 --min-pt 6 --min-dpi 300 \
  --before earlier.pdf --ref reference.png --out check-wide
python3 scripts/proof.py draft.pdf --width-mm 89 --min-pt 6 --out check-narrow
```

数字是试排示例。依据实际刊会要求和图种替换。可省去参考与前稿，可重复传入 `--ref`。多页目标稿用 `--page 2` 指定目标页，对照文件取第一页。每次选择新的输出目录。加 `--strict` 时目标稿存在机械告警会返回 1，输入错误返回 2。

1. 先看 `thumb.png`，说出第一眼看到的对象。
2. 开 `compare.pdf`。每页左侧是本稿，右侧是上一版或一个参考，都按给定毫米宽度放置。纸质检查时选足够大的纸张、100% 比例并量取 20 mm 标尺。屏幕缩略预览不能证明纸质可读性。
3. 看 `gray.png` 的层次，再用 `color.png` 和原文件查细节。实际交付的 PDF、SVG、幻灯片等仍须用相应软件另行打开。
4. 查 `metrics.json` 中最小文字、偏小字的位置和最低有效位图分辨率。文字坐标以页左上为原点，单位毫米。PDF 文字转曲、插画中的字、隐形文字、裁切、复杂变换和字体子集都会影响结果。仅有位图时不猜字号。可见的文字批注也会进入校样。输出图片像素多不会提高源素材分辨率。

如果单栏缩印失败，重新分配画面和字级，或明确交付仅适用双栏的版本。脚本不会判定外观、科学逻辑或图注是否充分。
