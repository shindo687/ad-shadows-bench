# Agent Instructions — ad-shadows-bench

本仓保存 Candidate 无关的科研 workflow pool、成对效用 benchmark 和 AD 包管线的公开 skill。
会话只读取派单中明确指定的本仓文件、相关 `skills/<name>/SKILL.md`，以及精确给出的外部输入。
缺失的历史文档、相邻仓库或参考实现不是隐含依赖，也不得通过扩大文件系统搜索来寻找。

## 当前角色与产品权威

- 新任务只能调度 `skills/` 下当前通用角色 skill；`archive/skills/` 是原字节历史 authority，
  不可作为缺失输入时的 fallback，也不可从其中拼装新流程。
- 每条软件线的 exact Problem Repo `README.md` 是产品要求的唯一权威。角色 skill 只规定过程、
  输入身份、输出、非声明和无效化规则；不得自行补写或覆盖产品要求。
- bounded Problem preflight 由 Problem Author 自行执行，只核对 Host pin、许可证、客观
  constraints、狭窄 non-goals 与 discovery pointers；它不是独立语义审查，也不选择 scope。
- Candidate 的实际公开 surface、实现边界和声明在 freeze 后由其 exact `AUDIT.md`、支持表、
  README、source、artifacts、tests 和 examples 共同绑定。
- 自检在 subagent 或独立 reviewer session 的新鲜上下文中运行，是 advisory；只有
  Orchestrator 运行的门改变状态。Scope Reviewer 默认为 Solver 自检；Engineering 门审
  exact frozen Candidate，并作为 Candidate Implementation MR 的批准者。
- Public Benchmark 与 Examiner 可和 Engineering 门并行，但它们控制注册资格，不批准
  Candidate MR。Candidate 无关的公开 workflow 与有界 public cases 可在冻结前发布；只有
  Examiner truth 保持私有。registrar 只生成确定性 proposal，Registration Reviewer 与
  Editor 分别负责独立资格审查和最终 registry MR 决定。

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
- agent 可以 commit、push 并创建 MR，但不得自行 merge MR；
- 增量落盘：每完成一个阶段立即写盘，禁止憋大招。

## 结构

`docs/problems/` 逐题规格 · `benchmark/*.json` 机器权威清单 · `adapters/` 接口中立适配层 ·
`results/verified/` 冻结测量 · `evidence/` 出处与复现指针 · `tools/` 成对测量驱动
