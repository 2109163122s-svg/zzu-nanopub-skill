# 阅读14｜Nanopublication Skill（weekly-skill）

面向科研论文原子断言拆解、最小充分证据绑定、来源可追溯元数据抽取与 W3C Nanopublication 导出的 Agent Skill，适用于玻尔产品周赛「阅读14｜Nanopublication」（`product-arena-09-0e8befd4`）及通用科研知识图谱构建流水线。

## 1. 目录结构

```text
submission/
├── SKILL.md                             # Agent 入口：评分对齐表、6 步工作流、8 项核验清单与异常处置表
├── README.md                            # 本说明文档
├── environment/
│   └── resources.yaml                   # 评测环境依赖与文件清单（Harbor 约定）
├── scripts/
│   ├── ingest_source.py                 # 四级降级版面感知解析（PDF/HTML/MD/TXT/JSON）+ 文档结构与阅读摘要
│   ├── verify_nanopub.py                # 结构与语义 8 维确定性核验器（粒度/锚点/逐字/双向数字/实体/主被动方向/从句极性/词表）
│   ├── make_result.py                   # 契约零空值映射 + 同构四命名图 JSON-LD / TriG / N-Quads / MD + 双状态自证
│   ├── selftest.py                      # 28 项自动化回归与对抗核验测试（零二进制依赖）
│   └── benchmark_compare.py             # 公开论文解析基准 + 一键可复算 Base vs Skill A/B 评测（--ab-eval）
├── references/
│   ├── controlled_vocabulary.json       # 受控关系词表（22 类 120+ 跨学科谓词 RO/SIO URI 映射）
│   ├── field_dictionary.md              # 4-Graph 字段字典、断言粒度判据、去重与证据最小性规则
│   ├── method.md                        # 核心方法与通用摘要/抽取方案边界对比
│   ├── failure_modes.md                 # 扫描件/加密/跨图表/冲突/缺失/超时处置手册
│   └── benchmark_results.md             # 本地公开论文与可复算 A/B 对照实测数据（非平台正式案例）
└── examples/
    ├── minimal_example.md               # 最小调用示例（明确标明为示意输出）
    ├── sample_20_assertions.json        # 20 条标准原子断言与受控词表可复用样例集（合成示例）
    └── ab_eval_cases.json               # 同源论文摘录下 Base Agent vs Skill 10 条原始输出可复算对照集
```

## 2. 依赖与快速自查

- **Python 3.9+**（纯标准库即可运行 Markdown/TXT/HTML/JSON 流程、零依赖 PDF 流回退解析，以及全部核验与 JSON-LD / TriG / N-Quads 导出脚本）
- **PDF 输入四级自动降级**：`PyMuPDF`（推荐）→ `pypdf` → `pdftotext` → 纯标准库 `zlib` 流提取；扫描页可选 `tesseract` OCR。
- 一键运行 28 项回归与对抗测试及 A/B 复算：
```bash
python3 scripts/selftest.py
python3 scripts/benchmark_compare.py --ab-eval
```

## 3. 维护信息

- 协议版本：`weekly-skill/nanopub 5.0.0`
- 本地实测基准：见 `references/benchmark_results.md`
- 提交合规：全部为 UTF-8 纯文本文件，无软链、无二进制文件、无预制正式案例答案。
