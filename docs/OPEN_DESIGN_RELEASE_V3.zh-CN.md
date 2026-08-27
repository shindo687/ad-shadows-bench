# ADCT 开放设计发布流程 v3

状态：面向新研究 AD 软件包的当前治理规范。v2（`OPEN_DESIGN_RELEASE_V2.md`）已被
替代，仅用于解释其精确历史发布；其角色 skill 原字节归档于
`archive/skills/*-open-design-v2/`。

英文文档是规范权威；本文件为同步中文说明。二者不一致时应修复翻译。

## 相对 v2 的变化

- Problem 从 `templates/open-ad-problem-v1` 实例化：一份跨软件逐字节共享的任务书，
  覆盖分母是从宿主推导的求导审计，而不是出题人提供的用户故事。出题人只填宿主
  pin、客观约束、狭窄非目标和发现指针。
- Development Plan 与 `DEVELOPMENT.md` 由 `AUDIT.md` + 垂直切片替代；Candidate
  的声明记录在支持表中。
- 审查分为**自检**（被审者在自己会话内起新鲜上下文 subagent 运行，advisory）与
  **门**（Orchestrator 运行，binding）。外部判断门只有 Engineering Review；Scope
  Review 默认为 Solver 自检，仅在 tripwire 触发时外部化。
- Problem Reviewer、Registration Reviewer 与 Editor 由脚本替代。
- 公开 oracle 在 Candidate 冻结前不发布。
- 门的修复循环设上限。

## 权威分工

Problem README.md 是产品权威，定义一个软件线的任务、求导审计、工作 checklist 和
验收边界。`problem.toml` 固定宿主、许可证、客观 `constraints` 和狭窄 `non_goals`；
`REFERENCES.md` 只保存发现指针，不含工作流。

冻结后，Candidate 的 `AUDIT.md`、支持表、README、正式文档、源码、制品、测试、示例
和工作流绑定实际实现的能力及其声明。

角色 skill 负责流程机制：精确输入、动作、锚点、禁止动作和输出。它们引用 exact
Problem，不重复产品要求。本文档只负责跨角色状态、identity join、并发和路由。

## 术语

- **Host**：固定版本的原始研究软件。
- **Problem**：已经接受的四文件产品合同。
- **Candidate**：Solver 构建的可安装 AD 软件包。
- **Candidate freeze**：精确源码、制品、环境、文档、测试、示例和声明；字节改变形成
  新 identity。
- **审计（`AUDIT.md`）**：Solver 从宿主推导的能力族表；判断范围的覆盖分母。
- **支持表**：Candidate 逐能力的声明（可求导输入、导数语义、适用范围、精度、误差
  标准、证据、路线）；所有验证 lane 的共同索引。
- **自检**：被审者用精确产物路径起的新鲜上下文 subagent 运行 reviewer skill；
  advisory；报告原样附上。同上下文自审不是自检。
- **门**：同一 reviewer skill 由 Orchestrator 运行；binding。
- **Oracle 池**：按宿主能力族建立的 Candidate 无关 oracle，`problem_ready` 后建立，
  冻结后、执行 Candidate 前对支持表实例化。
- **Adapter**：只做序列化并调用支持表中列出的入口；不能计算领域结果、修复输出、
  包装内部或定义 API。
- **Custody**：Candidate 执行不可访问的 Examiner 私有状态。
- **Tripwire**：按软件线的升级机制，在出现范围 gaming 证据后把自检变为外部门。

## 角色与脚本

| 角色 | Active skill | 权威边界 |
|---|---|---|
| Problem Author | `adct-problem-author` | 实例化 Problem；自检出题人可编辑字段 |
| Solver | `adct-solver` | 审计、切片、冻结范围、实现、冻结 Candidate |
| Scope Reviewer | `adct-scope-reviewer` | 默认为 Solver 自检；仅 tripwire 下外部门 |
| Engineering Reviewer | `adct-engineering-reviewer` | 冻结前 Solver 自检；外部门与 Candidate MR 批准者 |
| Public Benchmark | `adct-public-benchmark` | Candidate 无关公开 oracle（冻结前 embargo）；效用 |
| Examiner | `adct-examiner` | hidden oracle 池与 custody 资格检查 |
| Orchestrator | `adct-release-orchestrator` | 派发 identity 并路由状态 |

| 脚本 | 替代 | 功能 |
|---|---|---|
| `tools/validate_open_ad_problem.py` | Problem Reviewer | 模板一致性；通过即 `problem_ready` |
| registrar（`tools/registrar.py`，待补） | Registration Reviewer、Editor | join 收据、缺陷清零、生成注册记录、开 registry MR |

registrar 脚本落地前，Orchestrator 按下文"Identity join"一节手工执行其检查并记录为收据。

## 状态流

```text
Problem Author commit + validator pass -> problem_ready

problem_ready -> Solver 审计 + 切片 + scope 自检 -> scope_frozen
problem_ready -> Public Benchmark oracle 池（embargo）
problem_ready -> Examiner prepare_hidden_cases

scope_frozen -> implementation_mr_open -> engineering 自检 -> candidate_frozen

candidate_frozen -> Engineering 门 | Public Benchmark | Examiner qualify_candidate
Engineering 门 -> engineering_accepted | must_fix | restart | insufficient_scope
engineering_accepted + candidate_ci_pass -> implementation_mr_merged（+ merge-binding receipt）

engineering_accepted + public_correctness_pass + examiner_pass -> identity_join_pass
identity_join_pass + 缺陷清零 + 声明/许可证/来源 -> registry MR -> registered | rejected
```

规则：

- `scope_frozen` 由 Solver 在 `adct-scope-reviewer` 自检干净后声明，报告随 commit
  提交。tripwire 下，该 commit 需外部门 `APPROVE` 才能进入实现。
- 门派单要求附带自检报告；缺失即退回，不派 reviewer。门 reviewer 只拿精确产物，
  不拿被审者的 prompt 或摘要。harness 记录自检 transcript。
- Public Benchmark 的 case、基线和 oracle 在 `candidate_frozen` 前不发布。冻结后，
  Benchmark 与 Examiner 都先对支持表实例化 case，再执行 Candidate。
- 每条 lane 的收据带覆盖声明：检查了支持表的哪些能力族、没检查哪些。注册声明 =
  支持表减去任一证据失败的行；覆盖声明只记录，不作门。
- 门的 `MUST_FIX` / `MUST_REVISE` 循环每门最多三轮，超过由 Orchestrator 路由到
  `RESTART` 或人工决定。自检轮次是被审者自己的预算。
- **Tripwire**：某软件线的 Engineering 门一旦返回 `INSUFFICIENT_SCOPE`，该线后续
  `scope_frozen` commit 需外部 Scope 门。
- 合并后验证 reviewed tree 与 artifact digests 未变并生成 merge-binding receipt；
  改变可执行字节的合并形成新 Candidate identity。
- Utility 证据只追加，可在注册前后完成。负面或缺失 utility 不阻止有界正确性注册，
  也不能支持正向 utility 声明。

## Identity join 与缺陷清零

所有 join 收据必须绑定同一个 Problem、Candidate source/tree、artifact 字节和适用的
环境/Adapter identity。注册还要求不存在开放 blocking Candidate defect，且每个已关闭
blocker 都有独立可验证的解决证据。Solver 自行关闭不等于验证；修复只能注册经验证的
successor。注册记录包含 Problem commit、Candidate commit 与 artifact digests、环境
digest、支持的声明、排除与非声明、各 lane 的覆盖声明与收据 digest、许可证与来源。

## 故障路由

- Problem 任务或 Host 缺陷 -> Problem Author 与新 Problem identity；
- Candidate/API/artifact 缺陷 -> Solver successor 与 fresh affected evidence；
- 公开 case/Adapter/oracle 缺陷 -> Public Benchmark，保留 Candidate 与无关收据；
- hidden case/Adapter/oracle/runner 缺陷 -> Examiner，保留 Candidate 与公开证据；
- 环境失败 -> blocked lane，不是 Candidate correctness verdict；
- 不支持的声明 -> 执行 identity 不变时缩窄并重新绑定声明。

不得重启未受影响的 lane。Oracle 池与 hidden case 定义在 Candidate 修复后继续有效；
Problem 任务或 Host pin 改变会使依赖准备失效。

缺失或无法验证的必要公开输入进入 `BLOCKED_INPUT`，不产生 verdict。授权的
Engineering review 环境无法运行必要 runtime 或 artifact 时进入
`BLOCKED_REVIEW_ENVIRONMENT`；它不产生 `engineering_accepted`，环境补齐后可对同一
冻结 Candidate 重新派单。必需自检时缺少 subagent 能力同样进入 `BLOCKED_INPUT`，不得
用同上下文自审替代。`INSUFFICIENT_SCOPE` 指实现比冻结审计窄、或审计本身相对宿主
不足且无理由；它路由到 Solver 范围修订并触发 tripwire。

## 既有 Candidate

既有 Candidate 不补造追溯性审计。注册前，Engineering Review 从实际字节与最新 exact
Problem 给出轻量能力和产品方向判断。局部缺陷使用 successor；只有基础产品不匹配、
继续修补相当于不透明重写时才 clean restart。历史 identity 和 Candidate 无关证据全部
保留。

## 归档 skills

所有被替代的角色和 pipeline skills 位于 `archive/skills/`，不再是 active dispatch
target，只用于解释精确历史权威。当前输入缺失时不得回退到 archived skill。
