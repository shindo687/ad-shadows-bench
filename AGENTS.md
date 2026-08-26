# Agent Instructions — ad-shadows-bench

本仓保存 Candidate 无关的科研 workflow pool、成对效用 benchmark 和 AD 包管线的公开 skill。
会话只读取派单中明确指定的本仓文件、相关 `skills/<name>/SKILL.md`，以及精确给出的外部输入。
缺失的历史文档、相邻仓库或参考实现不是隐含依赖，也不得通过扩大文件系统搜索来寻找。

## 搜索边界

- Orchestrator 派单必须实例化 [`templates/orchestrator-search-contract-v1.md`](templates/orchestrator-search-contract-v1.md)，不得只写占位 job-id。
- `allowed_search_roots` 默认只有派单中给出的 **exact repository or worktree path**；附加工件目录也必须给出解析后的精确绝对路径。
- `optional_ephemeral_root` 仅在 Orchestrator 已创建并显式给出某个单次任务目录时存在，例如精确的 `/tmp/adct-review-a17c/`；它不表示 `/tmp` 或通配的 job-id。
- Do not search `/`、`/home`、`/mnt/data`、`/tmp` 或这些目录的其他子树来猜测缺失输入，也不得对它们运行无界 `rg`/`find`。
- 指定路径不存在时，**report the missing path** 并 fail closed；不得自行寻找同名历史副本。
- 只有派单明确要求且精确路径已验证存在时，才可读取相邻参考仓库；不存在默认参考仓库。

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
