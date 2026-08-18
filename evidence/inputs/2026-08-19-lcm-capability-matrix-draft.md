# LCM 能力矩阵草案

**状态**：draft
**来源**：`analysis/lcm-integration-mining-20260819/REPORT.md`

## 结论

这份 LCM 挖掘结果已经足够作为能力矩阵的输入，但不能直接当最终矩阵。原因很简单：

- QuSpin 和 FiPy 有直接 workflow 证据，适合先做高置信能力层。
- BoltzTraP2、MDAnalysis、pymatgen 目前只有关系边和领域惯例支撑，适合做 provisional/inferred 层。
- 直接证据和类比推断混在同一层，会让后续覆盖率、优先级和验收口径失真。

## 建议的分层

| 层 | 含义 | 适用 hosts |
|---|---|---|
| `direct` | 直接 workflow 证据支持 | QuSpin, FiPy |
| `inferred` | 仅有关系边 + 领域惯例 | BoltzTraP2, MDAnalysis, pymatgen |

## 这份报告里最重要的可执行信息

- QuSpin: 10 个候选，其中 6 个来自直接 workflow 证据。
- FiPy: 10 个候选，其中 5 个来自直接 workflow 证据。
- BoltzTraP2: 10 个候选，全为 inferred。
- MDAnalysis: 12 个候选，全为 inferred。
- pymatgen: 12 个候选，全为 inferred。

## 应保留的关键字段

矩阵生成器后续至少要保留这些字段：

- `host`
- `capability_id`
- `capability_name`
- `evidence_level`
- `evidence_kind` (`workflow`, `relation`, `analogical`)
- `workflow_ids`
- `cross_host_chains`
- `entry_composition`
- `new_entry`
- `priority`

## 推荐的生成器契约

1. 输入只读冻结报告，不重跑 LCM 测量。
2. 输出机器可读 JSON + 人读 Markdown。
3. 直接证据和 inferred 必须显式分开。
4. CI 只检查 schema 和派生物差异，不做任何测量重跑。
5. 任何覆盖率指标都要支持加权版本，不能默认把 inferred 当成 direct。

## 作为后续 bench 设计的用途

这份矩阵应当作为：

- capability registry 的种子输入
- 题仓 L2 capability 的优先级依据
- 未来 20 题扩展时的宿主内/跨宿主覆盖图

它不是 benchmark verdict，也不是科学接受结论。
