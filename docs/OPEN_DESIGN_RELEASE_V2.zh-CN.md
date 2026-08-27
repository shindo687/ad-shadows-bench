# ADCT 开放设计发布流程 v2

状态：建议作为面向研究的 AD 软件默认流程。已有 v1/v1.1 权威保持不变，
继续服务其对应的精确发布。

英文文档是流程规范权威；本文件是同步的中文说明。二者出现不一致时，以英文
流程合同为准并修复翻译。

## 核心原则

研究任务书定义“为什么做、解决什么、面向谁、声明边界是什么”，不提前
预测软件接口。Solver 调研研究问题、自主设计产品和 API、选择 AD 路线，
并在候选包冻结时第一次冻结实际接口。

默认互操作目标是为研究代码、优化器和自动化 Agent 提供清晰的 Python/JAX
可微调用方式，使声明为可微的输入和输出能够参与软件包明确支持的 JAX 变换。
这不强制纯 JAX 后端，也不要求把 Host 对象或数值核心重写为 JAX；后端可以
桥接或复用 Host，采用自定义或解析导数规则、伴随、隐式微分、原生可微实现，
或其他如实说明的路线。如果这一互操作目标会实质损害正确性、研究价值、
易用性或效率，可以给出有证据的例外。例外可以改变所支持的 JAX 变换，但
不免除清晰 Python 接口；替代方案仍应向研究代码、优化器和自动化 Agent
提供文档化的 value 与导数能力。

Solver 应先评估成熟 Host 的领域对象、数据模型、数值实现、测试和 workflow
中哪些能够可靠复用。复用不是硬性要求；如果分析、小型 probe 或证据支持
对明确的连续数值能力作有界重实现，能够得到更可靠或可独立验证的 AD、更强
的组合能力、更好的性能与规模扩展、易用性、可维护性或研究能力，就可以选择
重实现。所选边界和用户代码改写必须清楚、可验证。

## 术语

- **AD**：自动微分（automatic differentiation）。**ADCT**：本发布流程的项目
  名称，不是 Candidate 公共 API。
- **Host**：固定版本的原始研究软件。
- **Problem Brief**：研究目标与边界权威，不是 API 规格。
- **Candidate**：Solver 构建的可安装 AD 软件包。
- **当前用户与工作流背景**：已知语言、对象、数据和下游使用方式；用于帮助
  设计，不约束实现语言或架构。
- **Route**：真正计算导数的实现方法。
- **Candidate freeze**：第一次同时绑定 API、制品字节、环境和声明；字节改变
  会形成新的 Candidate identity 和新的冻结记录。
- **Adapter**：可以转换数据、批处理、规范 shape/dtype/device 和翻译错误；
  不能计算领域结果，也不能定义 Candidate 公共 API。
- **独立 oracle**：不使用 Candidate 输出而得到预期结果的方法。
- **Held-out**：Solver 不可见的模型、输入或工作流变化。

## 角色

- **Problem Author**：编写简短、可读的研究任务书，固定原软件版本，提供
  官方资料、论文、workflow 和 no-AD 证据；不规定 entry、signature、WRT
  布局或 route。
- **Solver**：可主动使用 Bohrium LKM 发现真实研究问题，再用原论文、官方
  资料和 host probe 核实关键设计依据；自主决定接口、架构、路线和有界
  发布能力。
- **开发方案 Reviewer（Development Reviewer）**：在实现前审查 Candidate Repo
  的开发方案 MR，主动挑战能力机会和无证据排除，但不拥有 API 或路线；该
  MR 合并后职责结束。
- **Engineering Reviewer**：独立审查冻结制品的领域与数值语义、API 连贯性、工程
  质量、依赖、来源和声明。
- **公开基准（Public Benchmark）**：维护可复现研究问题、独立 oracle、原
  软件/no-AD 基线、配对效率和 scaling。薄 adapter 只调用 Candidate 公共
  API，不反向决定软件设计。
- **隐藏质检（Lean Examiner）**：维护不向 Solver 公开的研究变体和独立
  预期。隐藏研究问题可提前冻结；Candidate 冻结后只补调用 adapter。
- **Registration Reviewer 与 Editor**：前者绑定公开复审、正确性基准和脱敏
  Examiner 收据；独立 **Editor 追加** 已获证据支持的注册记录，不重跑上游。

## 轻量研究任务书

双语模板只有 `README.md`、`README.en.md`、`REFERENCES.md` 和
`problem.toml`。任务书说明研究目标、当前用户与工作流、值得求导的
连续量、workflow seeds、能力/效率方向、最低交付、约束和非目标。

旧 Task、API inventory 或 workflow pool 只能作为发现证据，不形成接口
覆盖分母。正常接口和路线选择不请求 owner 决策；只有目标矛盾、权威缺失
或真正扩大研究任务时才升级。

## 仓库身份

新仓库使用稳定、无流程版本后缀的名称：

- `<software>-ad-problem`：只保存四文件研究任务书；
- `<software>-ad-package`：保存由 Solver 设计实现的 AD 软件包。

新仓库名不写 `-v1`、`-v2`、`-bootstrap`、`-research-vN` 等流程代际或临时
状态。流程/schema 版本写入提交中的 metadata 与 receipt；软件包自身的版本
号以及安装/import 名称仍由 Solver 按正常发布规则决定。

## 开发方案与 Candidate 合并请求

实现前，Solver 在 Candidate Repo 提交开发方案 MR，以 `DEVELOPMENT.md` 记录
已核实 workflow、可行性分析及已有 probe、拟议公共接口与路线、可微量/产品/domain、
验证、集成、与 Host 的关系和兼容边界、复用或重实现的理由，以及不支持边界。
开发方案 Reviewer 返回 `APPROVE` 或 `MUST_REVISE`。

原型不是默认审查门槛。可行性可以由 Host 源码与官方行为、文献、源码和算法
分析以及可用 AD primitive 支撑。只有某个核心风险无法由这些材料判断时，
Reviewer 才可要求小型可行性 spike；不得为了批准方案而先要求生产级实现。

对重要的能力遗漏，Reviewer 判断其是否符合任务、是否有真实研究或消费者
价值、是否存在有界且分析/算法上可信的路线，以及能否独立验证。Solver 可以
实现、证明拟议 API 已可组合得到该能力，或给出有证据的排除理由。仅写“以后
再做”或“超出范围”不构成证据。这是定性挑战，不设固定接口数、Host API 覆盖
分母或全部导数产品矩阵。

如果方案放弃可可靠复用的 Host 资产，或者保留的 Host 路径实质削弱了前述
Solver 决策标准，Reviewer 都应要求给出理由；不得指定必须复用或使用纯 JAX。

开发方案 MR 合并后，Development Reviewer 的职责结束，不再审批普通实现
变化。方案不是不可变 API 合同；Solver 可附理由更新 `DEVELOPMENT.md`、API、
路线和有界范围。Fresh Engineering Reviewer 审查最终冻结字节和文档。只有
Problem 任务或 Host pin 改变才返回 Problem 权威。

## 候选包冻结

冻结前的接口和路线都可迭代。候选包冻结同时绑定源码、可安装制品、环境、
测试和示例，以及：

- 面向用户的 `README.md`；
- `DEVELOPMENT.md`：记录 Host/API 与研究调研、可行性分析及已有 probe、设计理由、实际发布
  接口、导数量、domain、route、Host 依赖、测试/集成映射和限制。

README 与 DEVELOPMENT 是规范文档对；源码、制品和测试仍是可执行事实。
DEVELOPMENT 可以链接可选辅助设计文档。Candidate 自己生成的机器能力元数据
是可选产品元数据，不是冻结门槛，也不是验收证据。

冻结 identity 是 Candidate 实现 MR 的 HEAD。Candidate CI、已解决的 blocking
discussion 和 Fresh Engineering Review 决定其合并。Public Benchmark 与 Lean
Examiner 不是 Candidate MR approver；资格结果待定、失败或 invalid 本身不阻止
已获 Engineering 接受的 Candidate 合并。Candidate 合并表示
`engineering_accepted`，不表示 `registered`。

所有对外声明的 AD 接口都必须正确，但不要求覆盖原软件全部 API。正确却不
形成有意义研究能力的碎片可以被 Engineering Reviewer 判定为范围不足。负
性能结果必须保留，不能支持正向效率宣传。

Candidate 必须说明哪些 Host 对象、数值内核、数据和 workflow 被复用或包装，
哪些语义被重新实现，以及用户可以依赖的兼容性和所需代码改写。声称兼容或
复用的行为，应参考原软件公开 API 测试、官方示例、回归案例和 workflow
进行验证。新的公开接口应覆盖 value、derivative、domain/error、实际声明的
JAX transformation 和集成行为；该策略不要求覆盖原软件全部 API。

如果当前 Host 用户并不主要使用 Python，应评估哪些原生调用方式与任务目标
相关并记录决定；当前用法提供背景，但不直接决定设计。Python/JAX optimizer
与研究 Agent handoff 是互操作层，不要求替换 Host 原生实现或 API。

## 状态流

```text
problem_ready -> development_plan_mr -> design_approved
design_approved -> candidate_frozen（Candidate 实现 MR HEAD）
candidate_frozen -> engineering_accepted | must_fix | restart
candidate_frozen -> insufficient_research_scope（范围不足）
candidate_frozen -> public_correctness_pass | public_correctness_fail
candidate_frozen -> examiner_pass | candidate_fail | examiner_invalid
三项正确性证据同 identity 闭合 -> identity_join_pass
identity_join_pass + candidate_defect_clearance_pass
  + claims_license_provenance_pass
  -> registration_review -> registered | rejected
```

Review、公开正确性基准和隐藏质检可在 Candidate 冻结后并行。研究 workflow
与 Utility 证据可在注册前后继续追加，不是正确性注册的硬门槛；正确性注册
不自动产生加速、scaling 或新研究范式声明。

Fresh Engineering Reviewer 从冻结字节独立重建并绑定
`SURFACE_INVENTORY.json`，记录公共接口、能力族、可微输入/产品、domain、
route/Host 依赖、不支持边界、证据位置及差异。它只是导航证据，不定义
Candidate API，不是 oracle 或 verdict。Examiner 与 Public Benchmark 可在其
可用时消费；若先并行启动，则各自从冻结证据重建所需 surface，并在最终汇合
前比较 inventory。

Candidate 字节改变后要重做 Candidate-bound 的复审、基准和 Examiner；无需
重建不依赖 Candidate 的 workflow 或隐藏研究问题。研究目标或 Host pin 改变
则形成新的 Problem 权威。

## 注册边界与缺陷清零

三份收据绑定同一 Candidate 后，orchestrator 才创建 Registry 注册 MR。
Registration Reviewer 与 Editor 只在 Registry Repo 动作，不是 Candidate MR
approver。注册还要求 `candidate_defect_clearance_pass`：精确 identity 不存在开放
的 blocking Candidate defect，所有已关闭 blocking issue 都有独立可核验的解决
证据；Solver 自行关闭 issue 不等于验证。修复只能注册经验证的 successor；
duplicate 的 canonical issue 仍 blocking 时不能放行。
`claims_license_provenance_pass` 绑定有界声明、nonclaim、license 和 provenance。

## 既有 Candidate 迁移

未经历 Development Review 的既有 Candidate，在注册前由 fresh Engineering
Reviewer 做一次轻量能力覆盖判断，不补做追溯性的开发方案 MR。判断以实际接口
及 Host/workflow 证据为准，将重要遗漏记录为 blocking、showcase-priority 或
enhancement issue。只有 blocking 缺口需要 successor Candidate；该 follow-up
不伪造方案历史，也不为覆盖判断重跑完整 Engineering Review。

同一判断还把基础产品方向分为“保留（`retain`）”“可修复（`repairable`）”
或“建议重启（`restart_recommended`）”。局部接口、模块、文档、测试或数值
缺陷通常属于可修复；只有基础抽象、Host 关系、研究语义或用户模型与当前交付
合同根本冲突，而且继续修补实际上会变成不透明重写时，才建议重启。旧 Candidate
及复审证据保持不变；重启从当前 Problem Brief 和新的 Solver 开发方案开始，
不依赖 Candidate 的 workflow 与 benchmark 资产继续复用。

## 证据边界

LKM 用于发现，不是 oracle。论文用于提出研究问题；若只实现紧凑适配，必须
明确不是整篇论文复现。正确性来自 host parity、解析或独立数值关系、导数
检验、领域不变量和 held-out 变化。公开或隐藏测试数据都不得进入实现逻辑。
