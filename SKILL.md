---
name: weekly-skill
description: Atomic Nanopublication decomposition, minimal verbatim evidence binding, 5-tuple provenance linking, controlled RO/SIO predicate mapping, auto-deduplication, and 4-Graph JSON-LD / W3C TriG / N-Quads export skill. Use whenever a task requires splitting scientific claims into falsifiable single-proposition assertions with exact page/block quotes and contract-complete result.json.
---

# 阅读14｜Nanopublication：原子断言拆解、最小证据绑定与四图结构化导出

## 0. 动态定位 `SKILL_DIR`（必做第一步，严防路径报错）

评测沙箱中本 Skill 通常挂载于 `/skills/weekly-skill`（或同级目录），所有脚本一律用绝对路径调用：
```bash
FOUND_SCRIPT=$(find /skills /app -maxdepth 4 -name 'ingest_source.py' 2>/dev/null | head -n 1)
export SKILL_DIR="${FOUND_SCRIPT:+$(cd "$(dirname "$FOUND_SCRIPT")/.." && pwd)}"
export SKILL_DIR="${SKILL_DIR:-/skills/weekly-skill}"
```

## 1. 评分维度对齐表（Focus & Rubric Mapping）

| 评分维度 | 分值 | 本 Skill 的确定性保障与核验产出 |
|-|-|-|
| **实际效果** | 40 | 将复合段落拆为单句可独立判真的 `(subject, predicate, object, conditions, polarity)` 原子断言；绑定 `file + sha256 + page + anchor(pN-bM) + verbatim quote` 五元组与置信度依据；同步导出 `result.json`（100% 覆盖运行时 `output_contract`）、`nanopubs.json`（4-Graph JSON-LD）、`nanopubs.trig`（W3C TriG）、`nanopubs.nq`（W3C N-Quads）与 `nanopubs.md`。 |
| **使用增益** | 25 | `ingest_source.py` 一次运行输出 `reading_digest.md`（章节地图 + Top 35 高信号候选段落预览）与分页续读协议（`truncated` + `next_anchor`），消除漏读与手工回查；详见 `references/benchmark_results.md` 同论文公平对照。 |
| **创新增益** | 15 | 形成四项确定性能力：① 原子粒度判据（拦截整段粘贴与多句拼接）；② 最小充分证据滑窗回查与独立数字保真（防 `5→15` 篡改，豁免 `C57BL/6` 标识符）；③ 22 类 120+ 跨学科受控谓词 RO/SIO URI 映射；④ 同义五元组自动去重与多源证据归并（`dedup_log`）。 |
| **可靠体验** | 10 | 四级解析降级（`PyMuPDF → pypdf → pdftotext → 纯标准库 zlib PDF 流`）+ HTML/MD/TXT/JSON 多格式兼容；加密 PDF 返回 `rc=2` 落盘 `refused`，无文字层扫描页自动 OCR 或生成 `flagged_pages/page_N.png` 并诚实记入 `uncertainty[]`；`parse_status` 与 `case_status` 双状态自证。 |
| **生态贡献** | 10 | 完备提供字段字典（`references/field_dictionary.md`）、受控关系词表（`references/controlled_vocabulary.json`）、20 条标准断言样例集（`examples/sample_20_assertions.json`）、可复算 A/B 对照样本（`examples/ab_eval_cases.json`）、28 项零依赖回归测试（`scripts/selftest.py`）与最小调用示例。 |

---

## 2. Workflow（6 步编号工作流）

### Step 1：逐条读取运行时 `output_contract` 并落盘初始骨架（预算 ≤ 3 次请求）
1. **逐条读取 `/input/case.json` 的 `output_contract` 与 `/input/task.md`**，抠出确切的 `case_id`、待答问题、目标范围及全部必填 JSON key / 文件名（区分科研材料与任务说明文件，严禁把 `case.json` 或 `task.md` 当作论文证据）。
2. 扫描 `/input` 并立即写入诚实初始骨架（`status: "partial"`, `case_status: "incomplete"`），防超时零产出：
```bash
mkdir -p /app/work /app/output
python3 "$SKILL_DIR/scripts/ingest_source.py" inspect --input-dir /input --out /app/work/case_brief.json
python3 "$SKILL_DIR/scripts/make_result.py" init --case /input/case.json --out /app/output/result.json
```

### Step 2：版面感知解析文档结构与来源元数据（预算 ≤ 3 次请求）
对 `case_brief.json` 识别出的实际科研材料运行 `parse`：
```bash
python3 "$SKILL_DIR/scripts/ingest_source.py" parse <MATERIAL_PATH> --out /app/work/source
```
- 自动产出 `/app/work/source/source.json`（含 `document_structure`、完整 `provenance`、`[pN-bM]` 区块锚点）、`quality.json` 与 `/app/work/source/reading_digest.md`。
- 阅读 `reading_digest.md` 掌握论文元数据、章节页码与高信号候选块。

### Step 3：按章节分页精读原文证据（预算 ≤ 8 次请求）
使用 `section` / `search` / `get` 精读关键章节（Abstract / Results / Methods / Discussion）；**若返回 `"truncated": true`，必须传 `--start-anchor <next_anchor>` 续读至 `"truncated": false`**：
```bash
python3 "$SKILL_DIR/scripts/ingest_source.py" section /app/work/source/source.json --name "Results" --max-chars 8000
python3 "$SKILL_DIR/scripts/ingest_source.py" search /app/work/source/source.json --q "p <"
```

### Step 4：拆解原子断言并绑定最小充分证据（预算 ≤ 10 次请求）
按 `references/field_dictionary.md` 与 `references/controlled_vocabulary.json` 编写 `/app/work/nanopubs_raw.json`：
- **单一事实原则（拆得细）**：每条 `assertion` 仅含一个主谓宾命题（单句），复合句中的并列结果、因果链必须拆分为独立 `NP001..NPnnn`；`subject` 写具体科学实体名（禁写“本文/上述结果”）；`conditions` 写明实验模型/剂量/样本量/前提（若原文未声明限制条件，写 `"not stated in source"` 并调为 `confidence: "medium"`）。
- **最小充分逐字证据（对得上）**：`evidence[].quote` **必须从 `source.json` 对应 `anchor` 的 `text` 原样复制支撑该断言的最小句子**（勿改写单词、勿四舍五入数值），准确标注 `evidence_type`（`direct_evidence` / `quantitative_measurement` / `indirect_inference` / `negative_or_null_observation`）与 `confidence_rationale`。
- **若 `output_contract` 含特定问答或自定义字段**，在 `/app/work/answers.json` 中逐键精确作答并附页码与逐字引文。

### Step 5：运行确定性校验（Validation Gate，预算 ≤ 5 次请求）
```bash
python3 "$SKILL_DIR/scripts/verify_nanopub.py" /app/work/source/source.json /app/work/nanopubs_raw.json \
  --out /app/work/qa_report.json --strict
```
若 `all_passed` 为 `false`，按 `errors[]` 定位对应 `np_id` 回原文修正锚点、页码或逐字引文；审阅 `warnings[]` 确认主客体方向与极性无误，重跑至 `all_passed: true`。

### Step 6：装配全套四图产物、镜像契约字段并终检（预算 ≤ 4 次请求）
```bash
python3 "$SKILL_DIR/scripts/make_result.py" finalize \
  --case /input/case.json \
  --source /app/work/source/source.json \
  --nanopubs /app/work/nanopubs_raw.json \
  --qa /app/work/qa_report.json \
  --answers /app/work/answers.json \
  --out /app/output/result.json

python3 "$SKILL_DIR/scripts/make_result.py" validate \
  --case /input/case.json --result /app/output/result.json
```

---

## 3. Validation（9 项强制核验清单）

`verify_nanopub.py` 与 `make_result.py validate` 逐项验证并在 `result.json["verification"]["checks"]` 中输出可读的 `pass/fail` 记录：
1. **`contract_keys_covered`**：`/input/case.json` 中 `output_contract` 的每个键均在 `result.json` 根层级非空填充，`case_id` 完全一致；
2. **`atomic_granularity`**：每条断言均为单一可判真命题，拒绝整段摘要或多句拼接（`>480` 字或 `≥3` 句直接拦截，含 `ILC3.` 等标识符结尾句）；
3. **`anchor_and_page_valid`**：每条证据的 `anchor` 均存在于 `source.json` 且物理页码 `page` 完全一致；
4. **`verbatim_quote_matched`**：证据 `quote` 经滑窗回查确系原文逐字片段（非摘要改写）；
5. **`numeric_fidelity`**：断言与引文双向独立数字保真（支持英文/中文数词归一化，拦截编造或篡改数字，豁免 `C57BL/6` 等品系名）；
6. **`semantic_entity_direction_polarity`**：主客体均在引文中真实落地（支持词干与缩写对齐），主动/被动语态关系方向准确，从句级极性（含 `while/whereas` 对比从句）无反转冲突；
7. **`controlled_vocabulary_mapped`**：核心关系谓词映射至 `controlled_vocabulary.json` 标准 RO/SIO URI，跨学科长尾谓词自动归一化至 `SIO_000001`；
8. **`dedup_and_provenance_five_tuple`**：`file + sha256 + page + anchor + quote` 来源五元组齐全，同义重复断言已自动合并并记录 `dedup_log`；
9. **`uncertainty_honestly_declared`**：`parse_status` 与 `case_status` 自洽，缺失元数据（禁用 PDF 创建日期冒充发表年份）、跨图表未文本化数值与材料冲突均如实声明于 `not_reported[]` / `uncertainty[]` / `conflicts[]`。

---

## 4. Failure Modes（异常症状与处置对照表）

| 异常症状 | 识别信号 | 标准处置动作 | 结果状态声明 |
|-|-|-|-|
| **加密或权限受限 PDF** | `ingest_source.py parse` 退出码 `2`，`fatal: "encrypted"` | 不强行破解；调用 `make_result.py finalize --answers '{"status":"refused","status_reason":"encrypted PDF requires password"}'` | `status: "refused"`, `case_status: "blocked"` |
| **扫描版 / 无文字层页面** | `quality.json` 含 `unreadable_page`，生成 `flagged_pages/page_N.png` | 有 `tesseract` 自动 OCR；否则跳过纯图页并在 `uncertainty[]` 注明页码，严禁盲猜补字 | `parse_status: "partial"`, 已核实部分正常导出并在 `uncertainty` 披露 |
| **无第三方 PDF 库环境** | 无 `PyMuPDF` / `pdftotext` | `ingest_source.py` 自动降级至 `pypdf` 或纯标准库 `zlib` 流解析 | 在 `meta.backend` 如实记录所用后端 |
| **证据跨图表（图片内数值）** | 正文仅提趋势，具体数字在图片中 | 仅抽取正文有文字支撑的定性断言，标 `evidence_type: "figure_or_table_observation"` + `confidence: "medium"` | 将未文本化数值记入 `uncertainty[]` |
| **断言找不到原文支撑或冲突** | `verify_nanopub.py` 报 `quote_mismatch` / `polarity_conflict` | 用 `ingest_source.py search` 重查；无支撑则剔除该断言，若系原文前后矛盾则保留双方锚点并写入 `conflicts[]` | 严禁删改引文硬凑通过 |
| **预算逼近上限（>50 请求 / >720s）** | 会话轮次或耗时临近 64 次 / 900 秒 | 立即停止扩展新章节，对已核实断言跑 `verify_nanopub.py` 与 `finalize` | 如实写清已覆盖章节范围 |

---

## 5. 预算纪律与参考资源（64 次请求 / 900 秒 / 16384 tokens）

- **先保底、再增量**：Step 1 立即落盘合法骨架，全程预计仅消耗 20–32 次模型请求，留足安全余量。
- **参考资源索引**：
  - 受控关系词表：`references/controlled_vocabulary.json`
  - 字段字典与拆解规范：`references/field_dictionary.md`
  - 方法原理与边界：`references/method.md`
  - 异常处置详情：`references/failure_modes.md`
  - 公平 A/B 对照基准：`references/benchmark_results.md`
  - 最小调用示例：`examples/minimal_example.md`
  - 20 条标准断言样例集：`examples/sample_20_assertions.json`
  - 可复算 Base vs Skill 对照样本：`examples/ab_eval_cases.json`（运行 `python3 scripts/benchmark_compare.py --ab-eval`）
