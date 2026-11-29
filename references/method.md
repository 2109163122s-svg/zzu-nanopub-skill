# 方法对比与技术边界（Evidence-Bound Nanopublication）

## 1. 解决科研 Nanopublication 构建的四大核心痛点

| 痛点 | 基础 Agent 常见失败 | 本 Skill 的确定性护栏 |
|-|-|-|
| **拆得细** | 把整段 Results 或 Abstract 直接塞进一个 `assertion` 字段，无法独立判真 | `verify_nanopub.py` 强制执行原子粒度判据（单句主谓宾命题，拦截 `>480` 字或 `≥3` 句整段粘贴），确保条条可独立判真 |
| **对得上** | 仅给出笼统页码甚至改写引文/篡改数值 | 强制绑定 `file + sha256 + page + anchor(pN-bM) + quote` 证据五元组 + 逐字滑窗核验 + 独立数字保真 + 极性/方向一致性复核 |
| **追得回** | 缺失 DOI/作者/年份或无法回到原文定位 | `ingest_source.py` 四级解析降级自动抽取 `document_structure` 与 `provenance`，生成 `reading_digest.md` 导航摘要并与每条断言强绑定 |
| **读得懂** | 仅输出自由格式 Markdown 或遗漏隐藏 `output_contract` 字段 | `make_result.py` 运行时优先级语义映射 100% 覆盖 `output_contract`（零 `null` 兜底），同步导出 4-Graph JSON-LD（`nanopubs.json`）、W3C TriG（`nanopubs.trig`）、W3C N-Quads（`nanopubs.nq`）与 `nanopubs.md` |

## 2. 相对已有方案的边界

- **对比通用摘要/抽取脚本**：通用抽取没有受控关系词表、极性冲突检测与断言数字溯源，容易把“未显著改变”误抽成正向因果；本 Skill 在 0 次额外模型请求下以确定性规则兜底。
- **已知边界**：对于仅存在于纯图片/表格截图中的数值（无文字层），若无 OCR 或正文未提及，应将其标注为 `evidence_type: "figure_or_table_observation"` 并同步写入 `uncertainty[]`，严禁凭空补全图内精确数值。
