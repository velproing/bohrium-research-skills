# 先核对答案，再将它交给讲者

`source_located` 只说明引文出现在指定文件及页/行/章节中。新增 `answer_support` 分开记录答案状态：

| 状态 | 备注行为 |
|---|---|
| complete_source_excerpt | 完整原句或一组完整原句可作为回答 |
| contradicted | 已发现数值、单位、分组或限定冲突；不写入可讲答案 |
| editorial_review_required | 概括或改写尚需审阅；展示完整来源语句，隐去拟定答案 |
| editorially_reviewed | 已记录具名的来源对照判断；仍不是机器证明科学结论成立 |
| source_unresolved | 引文位置未通过核对；不提供答案 |

每个科学问答应有对应文件、准确页码或行/章节范围、原文引用和证据强度。支持材料如果被从限时主幻灯片中删去，问答仍保留在收尾页备注，明确标记 source-only；该内容不算已经向听众讲过。

对于必要的非逐字概括，添加如下内容。示例说明不得直接照抄为实际审阅：

```json
{
  "answer_review": {
    "reviewer": "actual agent or reviewer identity",
    "evidence_indices": [1],
    "scope_explanation": "Explain specifically how this answer preserves the cited condition, uncertainty and scope."
  }
}
```

明确的数值冲突不能由该字段绕过。对没有数字的因果或机制改写，规则无法判断科学蕴含关系；必须真正读原文并记录判断，不能批量填写空泛“已核对”。被隔离的问题要修复后重跑，不能将存在待核验问题的汇报标为完成。

PDF 引用优先 pdftotext，缺失时使用 pypdf；无需预先转换成带答案的文本。扫描 PDF、图中文字及缺少公式文本的材料仍需逐页图像审查。来源检查记录 SHA-256，避免将文件更换后继续当成相同证据。

本地验证为明确标注的合成材料，同一输入和同一模板生成完整五页汇报。旧版可成功生成；但它会把引用旁错误的 99% 和错误稳定性说法写入备注，新版隔离两项，正确完整原句仍可通过。两种听众设置分别选入方法细节和概念背景，均保留问题、结果、限制及决策，并保持 300 秒讲述加 60 秒问答。时间来自词数估计和分配，未声称真人实测排练。

正式提交前须将候选最终版本发布到 GitHub 本题目录，写入 `GITHUB_URL.txt` 并未登录核验。本发布版本的对应链接见GITHUB_URL.txt，不使用此前版本链接充当本次链接。
