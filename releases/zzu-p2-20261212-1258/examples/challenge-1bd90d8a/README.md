# 校准条件与传感器响应

这里用合成数据演示分组柱状图的生成、复核和定向编辑。两个系列均以毫伏为单位。A 的误差线表示给定的 95% 置信区间，B 的误差线表示均值上下各一个标准差。两者含义不同，不能直接比较区间宽度或推断显著性。

![修改标题后的分组柱状图](revision/figure.png)

[查看可编辑 SVG](revision/figure.svg) · [下载 PDF](revision/figure.pdf) · [查看原始图](chart/figure.png) · [查看原始长表](inputs/observations.csv)

## 从图形追溯到原始行

1. 在 [数据映射](revision/data_map.json) 查找 `mark-A-2`。它对应 [原表](inputs/observations.csv) 第 4 行，均值为 −1.30 mV，区间为 −1.80 到 −0.90 mV，样本量为 6。
2. 在 [导出核验记录](revision/annotation_check.json) 中用 `source_row_column_to_marks` 的行号和列名反查 SVG 对象。误差线的两个端点可用 `svg_stem_id` 定位。坐标采用 SVG 左上角为原点的点数。
3. 原表第 7 行的 B 组稀释对照没有观测值。图中保留空位，页脚指出缺失的系列和条件。没有补零或推断误差。

## 复现与修改

从样例目录运行以下命令，将 `path/to/skill` 换成本版本代码目录。输出使用两个新目录，保留现有示例。

```sh
python path/to/skill/run.py --case inputs/case.json --spec inputs/spec.json --out reproduced
python path/to/skill/chart_edit.py --case inputs/case.json --source-dir reproduced --changes inputs/changes.json --out revised
```

[原始说明](inputs/definitions.txt) 的第 8 行只要求修改标题。[编辑记录](revision/edit_audit.json) 保存旧标题、新标题和可逆检查结果。已重新打开导出的 PDF 与 PNG，核对类别、单位、正负方向、误差说明、样本量和缺失位置。脚本的原始状态保留在各子目录，人工可视检查和文件比对结果见 [独立复核记录](review.json)。真实任务还需逐案检查科学含义、字体和输出要求。
