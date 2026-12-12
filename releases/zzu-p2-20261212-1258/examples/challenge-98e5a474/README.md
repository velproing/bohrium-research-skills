# 循环水路的测量与控制

这是一份合成示例。材料中的设备、信号和读数仅用于演示图稿制作与局部修改。

[初版可编辑图稿](drawing/figure.svg) · [初版 PDF](drawing/figure.pdf) · [修订版可编辑图稿](revised/figure.svg) · [修订版 PDF](revised/figure.pdf)

![修订后的控制示意图](revised/figure.png)

## 独立复核

1. 对照 [材料](materials.txt) 第 4 至 9 行和 [关系表](drawing/relations.json)，逐条核对方向和作用类型。图面下方保留了温度阈值，红色 T 形端点落在计量泵侧。
2. 用 [读数表](readings.csv) 的 station 列匹配 [图稿模型](spec.json) 中的 row_key。原表顺序与图面顺序不同。改变表格顺序后可重新出图，检查每个数值、单位和类别标识。
3. 查看 [修改请求](changes.json) 和 [审计记录](revised/edit_audit.json)。修改只涉及 label-F-0 的显示文字。原图的 [元素来源表](drawing/data_map.json) 用于核对其余内容。
4. [导出记录](revised/export_checks.json) 提供实际页面尺寸、PNG 像素、PDF 字体和文件摘要。两版均采用 180 × 126 mm、300 dpi。

## 重现

从本示例目录运行，将变量 SKILL 设为本题脚本所在目录。依赖与合成输入格式见作品内的 EXAMPLE.md。

~~~sh
python "$SKILL/run.py" --case case.json --spec spec.json --out proof --dpi 300
python "$SKILL/svg_edit.py" --source proof/figure.svg --changes changes.json --case-root . --out copy.svg --audit changes-audit.json
python "$SKILL/run.py" --case case.json --edited-svg copy.svg --audit changes-audit.json --out revision-proof --dpi 300
~~~

脚本生成的 result.json 保留待核验状态。本示例中的两份记录已根据实际材料、导出件和改动区域完成复核。不同渲染引擎可能带来字体替换和像素差异。
