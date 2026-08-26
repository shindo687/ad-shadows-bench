# ADCT 开放设计发布流程 v2

状态：建议作为面向研究的 AD 软件默认流程。已有 v1/v1.1 权威保持不变，
继续服务其对应的精确发布。

英文文档是流程规范权威；本文件是同步的中文说明。二者出现不一致时，以英文
流程合同为准并修复翻译。

## 核心原则

研究任务书定义“为什么做、解决什么、面向谁、声明边界是什么”，不提前
预测软件接口。Solver 调研研究问题、自主设计产品和 API、选择 AD 路线，
并在候选包冻结时第一次冻结实际接口。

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

## 候选包冻结

冻结前的接口和路线都可迭代。候选包冻结同时绑定源码、可安装制品、环境、
测试和示例，以及：

- 面向用户的 `README.md`；
- `DEVELOPMENT.md`：记录 Host/API 与研究调研、原型和设计理由、实际发布
  接口、导数量、domain、route、Host 依赖、测试/集成映射和限制。

README 与 DEVELOPMENT 是规范文档对；源码、制品和测试仍是可执行事实。
DEVELOPMENT 可以链接可选辅助设计文档。Candidate 自己生成的机器能力元数据
是可选产品元数据，不是冻结门槛，也不是验收证据。

所有对外声明的 AD 接口都必须正确，但不要求覆盖原软件全部 API。正确却不
形成有意义研究能力的碎片可以被 Engineering Reviewer 判定为范围不足。负
性能结果必须保留，不能支持正向效率宣传。

如果当前 Host 用户并不主要使用 Python，Python optimizer/研究 Agent handoff
是原生产品外的一层调用翻译，不要求用 Python 重写 Host 研究逻辑。

## 状态流

```text
problem_ready -> candidate_frozen
candidate_frozen -> engineering_accepted | must_fix | restart
candidate_frozen -> insufficient_research_scope（范围不足）
candidate_frozen -> public_correctness_pass | public_correctness_fail
candidate_frozen -> examiner_pass | candidate_fail | examiner_invalid
三项正确性证据闭合 -> registration_review -> registered | rejected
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

## 证据边界

LKM 用于发现，不是 oracle。论文用于提出研究问题；若只实现紧凑适配，必须
明确不是整篇论文复现。正确性来自 host parity、解析或独立数值关系、导数
检验、领域不变量和 held-out 变化。公开或隐藏测试数据都不得进入实现逻辑。
