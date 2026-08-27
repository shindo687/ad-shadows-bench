# ADCT 开放设计发布流程

状态：已于 2026-08-28 被 `OPEN_DESIGN_RELEASE_V3.zh-CN.md` 替代。仅用于解释绑定到本
文档及 `archive/skills/*-open-design-v2/` 角色 skill 的精确发布。历史 v1、v1.1、v2
skill 只对其精确发布有效，并保存在 `archive/skills/`。

英文文档是规范权威；本文件为同步中文说明。二者不一致时应修复翻译。

## 权威分工

Problem README.md 是产品权威，定义一个软件线的任务、用户、产品原则、交付
要求、验收边界和非目标。`problem.toml` 固定 Host 与许可证；
`REFERENCES.md` 保存发现证据和 workflow seeds。

Candidate 冻结后，其 README、DEVELOPMENT、源码、制品、测试和示例绑定实际
实现的能力。Development Plan 是可审查意图，不是不可变 API 合同或验收证据。

角色 skills 负责流程机制：所需精确输入、允许和禁止的动作、输出、verdict、
nonclaim 与失效规则。它们引用 exact Problem，不重复产品要求。本文档只负责
跨角色状态、identity join、并发和路由。

## 术语

- **Host**：固定版本的原始研究软件。
- **Problem**：已经接受的四文件产品合同。
- **Candidate**：Solver 构建的可安装 AD 软件包。
- **Candidate freeze**：精确源码、制品、环境、文档、测试、示例和声明；字节
  改变形成新 identity。
- **Adapter**：只负责转换和调用；不能计算领域结果、修复输出或定义 API。
- **独立 oracle**：不使用 Candidate 输出得到的预期事实。
- **Custody**：Candidate 执行不可访问的 Examiner 私有状态。

## 当前角色 skills

| 角色 | Active skill | 权威边界 |
|---|---|---|
| Problem Author | `adct-problem-author` | 编写 Problem 产品合同 |
| Problem Reviewer | `adct-problem-reviewer` | 接受或退回 exact Problem |
| Solver | `adct-solver` | 设计并实现 Candidate |
| Development Reviewer | `adct-development-reviewer` | 实现前审查方案 |
| Engineering Reviewer | `adct-engineering-reviewer` | 审查冻结的公开字节 |
| Public Benchmark | `adct-public-benchmark` | 维护公开正确性与 utility 证据 |
| Examiner | `adct-examiner` | 维护 hidden cases 与 custody 资格检查 |
| Registration Reviewer | `adct-registration-reviewer` | 绑定注册资格和公开声明 |
| Editor | `adct-editor` | 追加 exact 授权注册记录 |
| Orchestrator | `adct-release-orchestrator` | 派发 identity 并路由状态 |

每个角色在其作用点独立运行。角色可以读取 skill 要求的公开上游输出，但不
继承其他角色的私有推理或权威。

## 仓库

使用稳定仓库：

- `<software>-ad-problem` 保存 Problem；
- `<software>-ad-package` 保存一个软件包产品。

新的规范仓库名不写 `-v1`、`-v2`、`-bootstrap`、`-research-vN` 等流程版本或
临时状态。实质不同且并存的产品可以使用描述性产品限定词，而不是 pipeline
版本。软件包语义版本和安装/import 名仍由 Solver 决定。

## 状态流

```text
Problem Author -> Problem Reviewer -> problem_ready
problem_ready -> Development Plan MR -> Development Reviewer APPROVE
精确获批的 Plan MR 合并 -> design_approved
design_approved -> implementation_mr_open -> candidate_frozen

candidate_frozen -> Engineering Review
candidate_frozen -> Public Benchmark
candidate_frozen -> Examiner qualification

candidate_frozen -> engineering_accepted | must_fix | restart
candidate_frozen -> insufficient_research_scope
engineering_accepted + candidate_ci_pass -> implementation_mr_merged

engineering_accepted + public_correctness_pass + examiner_pass
  -> identity_join_pass

identity_join_pass + candidate_defect_clearance_pass
  + claims_license_provenance_pass
  -> Registration Review -> Editor -> registered | rejected
```

Candidate-independent 公开 workflow 与 Examiner preparation 可在
`problem_ready` 后开始。Candidate freeze 后，Engineering Review、Candidate-
bound Public Benchmark 和 Examiner qualification 独立并行。Candidate MR 由
Engineering Review 与公开 Candidate CI 决定；Benchmark 与 Examiner 约束注册，
不是 Candidate MR approver。

Fresh Engineering Reviewer 是 Candidate MR approver。合并后必须验证 reviewed
Candidate tree 与 artifact digests 未改变，并生成轻量 merge-binding receipt；
如果 merge 改变 executable bytes，就形成新 Candidate identity，必须 fresh review。

Development Reviewer 的 `APPROVE` 是闭合的审查结论，但本身不是
`design_approved`；Orchestrator 或仓库维护者合并精确获批的 Plan MR 后才产生
`design_approved`。Development Reviewer 不执行合并，也不拥有后续 Candidate 权限。

Utility 证据可追加，可在注册前后完成。负面或缺失 utility 不阻止有界正确性
注册，也不能支持正向 utility 声明。

## Identity join 与缺陷清零

所有 join 收据必须绑定同一个 Problem、Candidate source/tree、artifact 字节和
适用的环境/Adapter identity。注册还要求不存在开放 blocking Candidate defect，
且每个已关闭 blocker 都有独立可验证的解决证据。Solver 自行关闭不等于验证；
修复只能注册经验证的 successor。

## 故障路由

- Problem 任务或 Host 缺陷 -> Problem Author 与新 Problem identity；
- Candidate/API/artifact 缺陷 -> Solver successor 与 fresh affected evidence；
- 公开 case/Adapter/oracle 缺陷 -> Public Benchmark，保留 Candidate 与无关收据；
- hidden case/Adapter/oracle/runner 缺陷 -> Examiner，保留 Candidate 与公开证据；
- 环境失败 -> blocked lane，不是 Candidate correctness verdict；
- 不支持的声明 -> 执行 identity 不变时缩窄并重新绑定声明。

不得重启未受影响的 lane。Candidate-independent workflow 与 hidden case 定义在
Candidate repair 后继续有效；Problem 任务或 Host pin 改变会使依赖准备失效。

缺失或无法验证的必要公开输入进入 `BLOCKED_INPUT`，不产生设计或 Candidate
verdict。若授权的 Engineering review 环境无法运行必要 runtime 或 artifact，则进入
`BLOCKED_REVIEW_ENVIRONMENT`；它不产生 `engineering_accepted`，环境补齐后可以对同一
冻结 Candidate 重新派单。方案阶段的范围不足属于带 `scope_insufficient` 等原因的
`MUST_REVISE`；已经实现的软件包若被证明范围过窄，可以得到
`INSUFFICIENT_RESEARCH_SCOPE`。两者都不能用来替代缺失的复审证据。

## 既有 Candidate

既有 Candidate 不补造追溯性 Development Plan。注册前，Engineering Review 从
实际字节与 Problem 证据给出轻量能力和产品方向判断。局部缺陷使用 successor；
只有基础产品不匹配、继续修补相当于不透明重写时才 clean restart。历史 identity
和 Candidate-independent 证据全部保留。

## 归档 skills

所有被替代的角色和 pipeline skills 位于 `archive/skills/`，不再是 active
dispatch target，只用于解释精确历史权威。当前输入缺失时不得回退到 archived
skill。
