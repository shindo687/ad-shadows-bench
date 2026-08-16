# Agent Instructions — ad-shadows-bench

本仓是五个 AD 外挂包的跨包效用基准（同时是 AD 包构建题的验收套件 L2 层）。在本仓工作的
agent 会话必须先读：

1. `MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md`（治理合同：domain-first 规格、公平合同、
   正确性计分速度只描述、接口中立条款、append 纪律）
2. `MatrixLab:docs/guides/EXTRACTION_PROTOCOL_V0.md`（出处：四元 provenance，paper_id 连接键）
3. 格式参照 `../thouless-benchmark`（本地克隆）

## 硬规则

- 规格先于实现冻结：`docs/problems/<id>.md` 写齐（含四元出处、companion 分类、冻结 no-AD
  对照、branch_distance_from_graded_domain 字段）才准写实现；
- **接口中立**：实现经 `adapters/` 薄层调用被测包，问题代码不 import 任何具体 AD 包的内部；
- 一切窗口/步长来自实测记录，禁止未实测常数；FD 基线逐题步长扫描取谷并记录扫描数据；
- 成对测量 ≥5 次取中位，机器指纹与环境 digest 入 `results/verified/` 快照，快照只增不改；
- agent 不 commit——落盘为界，集成者提交；
- 增量落盘：每完成一个阶段立即写盘，禁止憋大招。

## 结构

`docs/problems/` 逐题规格 · `benchmark/*.json` 机器权威清单 · `adapters/` 接口中立适配层 ·
`results/verified/` 冻结测量 · `evidence/` 出处与复现指针 · `tools/` 成对测量驱动
