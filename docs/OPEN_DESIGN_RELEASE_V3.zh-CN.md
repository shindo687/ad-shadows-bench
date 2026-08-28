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
- 审查分为**自检**（在 subagent 或独立 reviewer session 的新鲜上下文中运行，
  advisory）与**门**（Orchestrator 运行，binding）。Candidate 外部判断门是
  Engineering Review；Scope Review 默认为 Solver 自检，仅在 tripwire 触发时外部化。
- Problem 就绪由确定性 v1 校验与 Author 自行执行的 bounded Problem preflight 共同形成；
  它不是独立语义审查。registrar 只准备确定性的注册 proposal；Registration Reviewer
  与 Editor 保持为独立最终角色。
- 公开 workflow 发现和 correctness cases 可在 Candidate 冻结前发布；只有 Examiner
  truth 保持隐藏。
- 门的修复循环设上限。

## 权威分工

Problem README.md 是产品权威，定义一个软件线的任务、求导审计、工作 checklist 和
验收边界。`problem.toml` 固定宿主、许可证、客观 `constraints` 和狭窄 `non_goals`；
`REFERENCES.md` 保存发现指针，可包含论文、研究代码与真实使用 workflow，但不冻结
workflow specification 或验收用例。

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
- **自检**：reviewer skill 在新鲜独立上下文中运行，可以是 subagent 或独立 reviewer
  session；advisory；报告原样附上。同上下文自审不是自检。
- **门**：同一 reviewer skill 由 Orchestrator 运行；binding。
- **Oracle 池**：针对审计中纳入的能力族和重要边界建立的 Candidate 无关 oracle，
  `scope_frozen` 后建立，Candidate 冻结后、执行前对支持表实例化。
- **Adapter**：只做序列化并调用支持表中列出的入口；不能计算领域结果、修复输出、
  包装内部或定义 API。
- **Custody**：Candidate 执行不可访问的 Examiner 私有状态。
- **Tripwire**：按软件线的升级机制，在出现范围 gaming 证据后把自检变为外部门。

## 角色与脚本

| 角色 | Active skill | 权威边界 |
|---|---|---|
| Problem Author | `adct-problem-author` | 实例化 Problem，并 preflight 出题人可编辑字段 |
| Solver | `adct-solver` | 审计、切片、冻结范围、实现、冻结 Candidate |
| Scope Reviewer | `adct-scope-reviewer` | 默认为 Solver 自检；仅 tripwire 下外部门 |
| Engineering Reviewer | `adct-engineering-reviewer` | 可选 Solver 自检；外部门与 Candidate MR 批准者 |
| Public Benchmark | `adct-public-benchmark` | 可公开的 Candidate 无关 workflow，以及有界 correctness/utility 证据 |
| Examiner | `adct-examiner` | hidden oracle 池与 custody 资格检查 |
| Orchestrator | `adct-release-orchestrator` | 派发 identity 并路由状态 |
| Registration Reviewer | `adct-registration-reviewer` | 独立检查 identity join、覆盖、缺陷与公开声明资格 |
| Editor | `adct-editor` | 对 exact registry MR 作最终决定 |

| 脚本 | 替代 | 功能 |
|---|---|---|
| `tools/validate_open_ad_problem.py` | Problem 确定性 mechanics | exact v1 模板一致性；bounded Author preflight 另有 receipt |
| registrar（`tools/registrar.py`，尚未实现） | 注册确定性 mechanics | join exact receipts 并生成 registry proposal；不作 review verdict |

registrar 落地前，构建与质检可以到达 `identity_join_pass`，但注册停在这里；Orchestrator
不得临时编写 proposal，也不得替代 Registration Reviewer 或 Editor。

## 状态流

```text
Problem Author commit + expected-v1 validator pass + bounded Problem preflight PASS -> problem_ready

problem_ready -> Solver 审计 + 切片 + scope 自检 -> scope_frozen
problem_ready -> 公开 workflow 发现（可发布）
problem_ready -> Examiner custody/tooling provision

scope_frozen -> implementation_mr_open -> optional engineering 自检 -> candidate_frozen
scope_frozen -> Public Benchmark oracle pool
scope_frozen -> Examiner prepare_hidden_cases

candidate_frozen -> Engineering 门 | Public Benchmark | Examiner qualify_candidate
Engineering 门 -> engineering_accepted | must_fix | restart | insufficient_scope
engineering_accepted + candidate_ci_pass -> implementation_mr_merged（+ merge-binding receipt）

engineering_accepted + public_correctness_pass + examiner_pass
+ 每个拟注册 row 的独立 correctness coverage -> identity_join_pass
identity_join_pass -> registrar proposal -> Registration Review
-> registration_review_accepted -> Editor -> registered | rejected
```

规则：

- `scope_frozen` 由 Solver 在 `adct-scope-reviewer` 自检干净后声明，报告随 commit
  提交。tripwire 下，该 commit 需外部门 `APPROVE` 才能进入实现。
- scope 自检可由 subagent 或独立 reviewer session 执行。engineering 自检是建议项；
  缺失不阻断已经可派发的 binding Engineering 门。Reviewer 只拿 exact artifacts，
  不拿被审者的 prompt 或摘要。
- Public workflow discovery 可在 `problem_ready` 后发布；有界 public cases 和 oracle
  可在 `scope_frozen` 后发布。Examiner inputs 与 truth 保持私有。Candidate 冻结后，
  两条 lane 都先对支持表实例化 case，再执行 Candidate。
- 每条 lane 的收据带覆盖声明：检查了支持表的哪些能力族、没检查哪些。注册声明 =
  通过独立 correctness coverage 的 support-table rows；失败行拒绝，未覆盖行保持明确
  nonclaim 或 exclusion。
- 门的 `MUST_FIX` / `MUST_REVISE` 循环每门最多三轮，超过由 Orchestrator 路由到
  `RESTART` 或人工决定。自检轮次是被审者自己的预算。
- **Tripwire**：某软件线的 Engineering 门一旦返回规范状态
  `INSUFFICIENT_SCOPE`，该线后续 `scope_frozen` commit 需外部 Scope 门。接收旧收据时，
  将旧别名 `INSUFFICIENT_RESEARCH_SCOPE` 规范化为 `INSUFFICIENT_SCOPE`；两者触发同一
  tripwire，新角色输出只使用规范状态名。
- Candidate 冻结前的 scope-to-delivery 核对若改变审计、路线、纳入交付或真实 workflow
  承诺，必须产生 successor `scope_frozen` identity，并刷新受影响的 public/hidden pools；
  tripwire 已触发时，受影响实现恢复前必须由外部 Scope 门批准该 identity。
- Successor Scope Review 采用 delta-aware 方式：输入包括 predecessor and successor
  `scope_frozen` identities 与 exact diff。Reviewer 浏览完整 successor audit，重查 changed
  rows 和受影响的 adjacent families；只有内容与 evidence identities 均未变化的行才复用。
  影响边界不清或跨越产品主干时升级为 full scope review。收据记录
  `reviewed_changed`、`checked_adjacent`、`reused_unchanged`、`not_checked`；不新增 delta schema。
- Scope review 应结合有来源的 workflow，分别核对状态规模、参数维数、时间步数或迭代深度、
  所需导数形式，以及时间和内存开销如何随规模增长；缩小切片或单一代表性维度不能证明其他
  维度。Candidate 重实现主要数值核时，其审计应记录没有复用的明显可行 Host 资产或混合路线，
  以及是否有语义、规模能力或生态兼容性无法保留；如有则说明，未发现也如实记录。本条不新增
  artifact、schema、角色、框架要求或偏好路线。
- 合并后验证 reviewed tree 与 artifact digests 未变并生成 merge-binding receipt；
  改变可执行字节的合并形成新 Candidate identity。
- Utility 证据只追加，可在注册前后完成。负面或缺失 utility 不阻止有界正确性注册，
  也不能支持正向 utility 声明。

## Identity join 与缺陷清零

所有 join 收据必须绑定同一个 Problem、scope、Candidate source/tree、artifact 字节和适用的
环境/Adapter identity。注册还要求不存在开放 blocking Candidate defect，且每个已关闭
blocker 都有独立可验证的解决证据。每个拟注册 support-table row 还必须有通过的独立
correctness coverage；未覆盖行保持 nonclaim 或 exclusion。Solver 自行关闭不等于验证；
修复只能注册经验证的 successor。注册记录包含 Problem commit、Candidate commit 与
artifact digests、环境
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
冻结 Candidate 重新派单。必需的 fresh scope 检查可使用 subagent 或独立 reviewer
session；只有两者都不可用时才进入 `BLOCKED_INPUT`。bounded Problem preflight 由 Author
自行执行，不要求独立上下文。engineering 自检不可用不阻断
已经可派发的 binding Engineering 门，也不得用同上下文自审替代。
`INSUFFICIENT_SCOPE` 指实现比冻结审计窄、或审计本身相对宿主
不足且无理由；它路由到 Solver 范围修订并触发 tripwire。旧收据可能写作
`INSUFFICIENT_RESEARCH_SCOPE`；接收时只规范化状态名，不改变 verdict 语义或被审身份。

## 既有 Candidate

既有 Candidate 不补造追溯性审计。注册前，Engineering Review 从实际字节与最新 exact
Problem 给出轻量能力和产品方向判断。局部缺陷使用 successor；只有基础产品不匹配、
继续修补相当于不透明重写时才 clean restart。历史 identity 和 Candidate 无关证据全部
保留。

## 归档 skills

所有被替代的角色和 pipeline skills 位于 `archive/skills/`，不再是 active dispatch
target，只用于解释精确历史权威。当前输入缺失时不得回退到 archived skill。
