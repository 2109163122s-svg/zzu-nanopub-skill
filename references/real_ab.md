# 真实同模型公平 A/B 对照实测报告（`paper.pdf`）

> **声明**：本报告记录在本地对公开论文 `paper.pdf`（*Nat Commun* 2020 `circKcnt2`，14 页双栏 PDF，`sha256:ce4bab9f`）进行的**同模型（`flash`）、同论文、双独立 Agent** 实测对照结果，**不是平台隐藏案例成绩**。

## 1. 实验设置（公平对照）

| 对照组 | 模型 | 会话 ID | Skill 权限 | 工具调用数（含输出写盘） | 端到端耗时 |
|-|-|-|-|-|-|
| **Arm A（Base Agent）** | `flash` | `f4dbd57c-ae66-424e-a0e4-43ee6ae6417b` | **无 Skill**（仅用通用 Python 读取 PDF） | 5 次（2 `run_command` + 2 `read_file` + 1 `write_file`） | 63 s（Python 计时 55.3 s） |
| **Arm B（Skill Agent）** | `flash` | `45b53bbb-5dd6-42dd-a4ef-a2e42349a3cb` | **加载 `weekly-skill/nanopub 5.0.0`** | 13 次（4 `read_file` + 2 `write_file` + 7 `run_command`） | 90 s |

## 2. 确定性复核对照结果（`verify_nanopub.py --strict --pedantic` + 产物核验）

| 评估指标 | Arm A（无 Skill 基线） | Arm B（加载本 Skill） | 实测增益与差距原因 |
|-|-|-|-|
| 抽取断言数（Abstract + Results） | 8 条 | 8 条 | 同规模抽样 |
| 原子粒度合格率（`atomic_pass_rate`） | 8 / 8 (**100%**) | 8 / 8 (**100%**) | 均按单句拆分 |
| **受控词表映射率（`vocab_mapped_rate`）** | 3 / 8 (**37.5%**，5 条为自由文本谓词) | **8 / 8 (100%)** | **+62.5 pp**（直接映射 RO/SIO URI） |
| **区块锚点覆盖率（`[pN-bM]` + `bbox`）** | **0 / 16 (0%)**（仅给出页码） | **8 / 8 (100%)**（含 8/8 `bbox` 坐标） | **+100.0 pp**（可精确回查物理块） |
| **同页原文逐字子串命中率** | **8 / 16 (50.0%)**（半数存在跨行/微调改写） | **8 / 8 (100.0%)**（滑窗与子串全通过） | **+50.0 pp**（杜绝改写与错页） |
| **`verify_nanopub --strict --pedantic` 通过率** | `rc=1`（**21 处错误**：16 缺锚点 + 5 非受控词） | **`rc=0` (`all_passed: true`, 0 错 0 警)** | **从不通过 → 100% 全通过** |
| **机器可读导出与契约收口** | 仅 1 个自定义 JSON（无 RDF / 无 checks） | `result.json`（`status: success`, `4/4` 契约全绿, `9/9` checks）+ `nanopubs.json` / `.trig` / `.nq` / `assertions.jsonl` / `nanopubs.md` | 完整四图与流式交付 |

## 3. 成本与效率权衡（诚实分析）

- **耗时与请求数**：Arm B 比 Arm A 多花 `27 s`（90 s vs 63 s）与 `8` 次工具调用（13 vs 5），额外成本主要来自读取 `SKILL.md`/`reading_digest.md`/`candidates.md` 与执行 `verify_nanopub` + `finalize` + `validate` 确定性门禁。
- **质量与返工收益**：这 `27 s` 换来了**受控词表映射 +62.5 pp、逐字原句命中率 +50.0 pp、区块锚点与 `bbox` 坐标 +100 pp**，以及标准四图 RDF 与 9 项自证检查表，避免了人工复核与下游解析失败的返工成本。
