# ADBC-BLT2-04 — 电子热容对 DOS 形状的灵敏度

**问题 ID：** `ADBC-BLT2-04`  
**宿主：** BoltzTraP2  
**规格状态：** `draft_not_accepted`  
**scenario_class：** `typical_workload`  
**size_ladder：** `— 非标度类题`  
**signature_id：** `grad_vector_to_scalar`  
**protocol_id：** `blt2.heat_capacity_wrt_density_of_states`

> **窗口纪律。** 本稿没有记录级测量。所有物理取值区间、FD 步长扫描区间、容差和验收窗口均为
> `NO_MEASURED_BASIS`。本文只冻结问题、微分对象、比较臂、门的代数形式与定窗程序；任何数字门
> 必须由同机成对测量及散布产生，并以 append 方式补入，不能回写成仿佛本稿已有测量依据。

## 1. 科学问题

在温度与化学势固定时，离散电子态密度的形状变化会怎样改变 BoltzTraP2 `calc_cv` 给出的电子
热容？要求的科学产物是热容对整条离散 DOS 向量的梯度，而不是只对化学势或某个材料参数做一次
扫描。这个梯度可用于判断哪些能量区间的 DOS 形状最影响电子热容，并为上游结构、掺杂或模型参数
的组合灵敏度提供链式中间量。

本题从科学量出发定义：固定能量网格、温度、化学势及宿主求积约定，只把 DOS 向量作为微分变量。
adapter 必须实现这个量，不能把候选包 API 反过来写进问题定义。

## 2. 基准改编声明

**改编自文献，不声称复现论文。** BoltzTraP2 方法论文与 Sommerfeld 电子热容背景只用于说明
宿主计算链和科学动机。本题不取任何论文表格、材料数值或已发表热容作为 oracle，也不声称重现
任何材料。评分 oracle 来自固定控制量下 `calc_cv` 对 DOS 的线性/积分权重恒等式，以及宿主值函数
的独立调用。

`scenario_class = typical_workload` 与题面解释直接复制自 SLATE：电子热容分析是热电/输运表征的
生产用法。本稿不重新裁决该字段。

## 3. 参数域、单位与含义

| 量 | 符号 / 形状 | 单位与约定 | 冻结状态 |
|-|-|-|-|
| 单调能量网格 | `epsilon`, shape `(M,)` | 宿主能量单位；轴序与 `calc_cv` 一致 | 网格范围、间距、`M`：`NO_MEASURED_BASIS` |
| 离散态密度 | `g`, shape `(M,)` | 宿主 DOS 单位；有限且在科学 fixture 上非负 | 基准值、幅度范围、离边界余量：`NO_MEASURED_BASIS` |
| 温度 | `T`, scalar | K；固定控制量，不是 `wrt` | `NO_MEASURED_BASIS` |
| 化学势 | `mu`, scalar | 宿主能量单位；固定控制量，不是 `wrt` | `NO_MEASURED_BASIS` |
| 电子热容 | `C_v(g)`, scalar | 完全沿用宿主返回单位；授权材料未给出可安全冻结的单位字符串 | `unit_status: not_resolved_from_authority_set` |
| 微分产物 | `dC_v/dg`, shape `(M,)` | 热容单位 / DOS 单位；与 `g` 同轴序 | full gradient |

fixture 必须在实现前 append 冻结实际数组、dtype、宿主版本和控制量。不得用输出量级倒推单位。

### 微分域与分支政策

matrix 的 BLT2-001 行明确记录：对 DOS 而言该入口严格线性；Fermi-Dirac 截断作用在固定的能量和
化学势控制量上，不作用于本题的微分变量。因此本题对 `g` 的评分域内没有 branch。若实现改变能量
网格、温度或化学势，它已换了问题，不能把该变化混入 `dC_v/dg`。

FD 扰动必须留在已冻结的可接受 DOS 域内；扰动幅度与扫描范围均为 `NO_MEASURED_BASIS`。

## 4. capability 合同

本题按 PROPOSAL 的两层命名，不建立物理名与数学 signature 的一对一假象。

| 必填元数据 | 冻结内容 |
|-|-|
| input space | `R^M`，flattening 为能量轴原序的一维 DOS 数组 |
| output space / topology | `R`，标量电子热容 |
| differential object | 一阶 full gradient |
| `wrt` | density of states `g`，不是 `epsilon`、`T` 或 `mu` |
| units / axis ordering | 见 §3；梯度轴严格对应能量网格轴 |
| representation | `full`；JVP/VJP 可作附加方法，但不能替代主产物 |
| sign convention | `dC_v/dg`，无 force 负号 |
| route | `direct` |
| fixed discrete controls | 能量网格、求积约定、温度、化学势、dtype |
| nonsmoothness policy | 对 `g` 无 branch；其他变量上的截断在本题中冻结 |
| host / physical quantity | BoltzTraP2 `calc_cv` / electronic heat capacity |

registry 查找必须使用 `protocol_id` 或 `(signature_id, protocol_id)`；不得只按
`grad_vector_to_scalar` 假定跨宿主可调用兼容。

## 5. 要求的计算与三臂定义

对同一份 `(epsilon, g, T, mu)`，记录 `C_v` 与 `dC_v/dg`。

| 臂 | 定义 | 角色 |
|-|-|-|
| A. shadow-AD | 经接口中立 adapter 调用任意候选包，对宿主量的可微实现求 full gradient | 被测臂 |
| B. frozen no-AD | 对宿主 `calc_cv` 值函数逐 DOS 方向重算，并逐题、逐方向扫描中心 FD 步长取谷；扫描范围为 `NO_MEASURED_BASIS` | 冻结的 no-AD 对照；落实 matrix 的“移动输入后重算”基线 |
| C. independent algebraic | 按同一能量网格、控制量与求积约定，独立构造线性积分权重 `a`，使 `C_v(g)=a^T g`，返回 `a` | 我方复现锚点，不是文献数值，也不是宿主发货的导数声明 |

公平合同：三臂共享同一数组、同一控制量、同一输出定义和轴序；同进程交替测量，重复与机器指纹
按章程执行。速度、内存和 AD/FD 比值只描述，不计分。B 臂的 oracle-assisted 调谷结果与不看 A/C
答案的 self-tuned 结果必须分开记录，不能让 no-AD 臂消费被测臂答案。

## 6. 验收与收敛规则

所有门的接受表达式使用 `atol + rtol * scale` 或对应的无量纲残差形式；其中 `atol`、`rtol`、
scale 定义所需的数值范围以及任何 branch/window 数字均为 `NO_MEASURED_BASIS`。

| 门 | 判定对象 | 窗口 / 阈值 |
|-|-|-|
| G0 值等价前置 | A 的 `C_v` 与同输入宿主值一致，先证明微分的是同一科学函数 | `NO_MEASURED_BASIS` |
| G1 主梯度门 | A 的 `dC_v/dg` 与 C 的独立积分权重逐分量一致 | `NO_MEASURED_BASIS` |
| G2 honest-FD 门 | B 在完整步长扫描中形成可审计谷，并与 C 比较；谷是否被扫描区间包围须记录 | `NO_MEASURED_BASIS` |
| G3 线性恒等式门 | 对冻结的 admissible 扰动，方向导数与 `a^T delta_g` 一致，并满足加法/齐次关系 | `NO_MEASURED_BASIS` |
| G4 轴序门 | 稀疏 DOS 探针只激活对应能量轴的解析权重，防止 reshape 或转置错误 | `NO_MEASURED_BASIS` |

本题无迭代求解收敛条件。网格收敛、温度扫描和化学势扫描不在本题评分作用域；如记录，只能作为
描述性附录，不能借此改变 `wrt`。

## 7. 四元结构化出处与取得记录

### 7.1 论文 / 教材

| key | 标识符 | 角色 | 本稿核验状态 |
|-|-|-|-|
| `boltztrap2_2018` | DOI `10.1016/j.cpc.2018.05.010` | BoltzTraP2 方法与宿主链出处；不是 oracle | 从授权 matrix 行转录；matrix 声明其审计会话已解析标识符，本稿未独立联网复核 |
| `sommerfeld_ch` | DOI `10.1016/b978-0-12-385030-0.00003-7` | Sommerfeld 电子热容背景；不是数值 oracle | 从授权 matrix 行转录；本稿未独立复核 |

### 7.2 LKM 节点

- `boltztrap2_2018`：`813033196668059649`，从授权 matrix 与同宿主 exemplar 转录；
  `lkm_node_verified_this_draft: false`。
- `sommerfeld_ch`：授权材料未提供 LKM 节点；`lkm_node: not_supplied`。

### 7.3 LCM 软件实体

- BoltzTraP2：同宿主 exemplars 把它绑定到 WTN-LCM-lite 候选记录 `node:000021`；该记录状态为
  `candidate_unaccepted`，不是已接受 LCM subject。本稿未重新查询或提升其状态。
- 候选 AD 包：接口中立，尚未选定；`lcm_entity: not_applicable_until_candidate_binding`。

### 7.4 WTN 边 / 子图

`wtn_edge_or_subgraph_id: not_frozen_from_authority_set`。授权材料没有给本题实例化软件链的可绑定
边 ID，本稿没有访问令牌、没有执行 P1 查询，也不把节点 ID 冒充边 ID。集成者绑定实际候选包后
必须补做 P1 交叉核对。

取得次序是受限的桌面起草：只使用用户授权的 SLATE、章程、提取协议、命名提案、两个同宿主
exemplar 与 matrix 的 BLT2 行；未做论文全文提取、P2 新鲜度检索、P3 released-code 承载测试或
我方复现。因此本稿仍是 `draft_not_accepted`。

## 8. companion 分类与冻结 no-AD 基线

**companion classification：`helpful`。** 该值沿用 matrix 的 `ADB-BLT2-001` 与 SLATE 预判：
热容对 DOS 的灵敏度有独立科学读数，但固定控制量下映射线性，传统扫描/重算可行；AD 改善组合性、
审计性和工程工作量，不改变科学可行性。

**frozen no-AD arm：§5 臂 B。** 它是同一宿主值函数上的逐方向重算与诚实 tuned-FD；不得换成
全局固定步长，不得在看到 A/C 后选择一个未记录的有利步长，也不得用 C 的线性权重冒充生产基线。

use_case_category：`sensitivity_analysis`（从 matrix 转录）。

## 9. branch_distance_from_graded_domain

- 对候选包 CI 已判分域的距离：授权材料只给 `ci_green` 和入口级 hazard，没有本题 fixture 与 CI
  fixture 的逐轴可比较值；故为 `NO_MEASURED_BASIS`，实现前必须 append 实测距离表。
- 到微分路径 branch 的距离：对 `g` 不适用，因为映射严格线性且无 branch。能量、温度、化学势
  上的截断不属于本题 `wrt`，只能作为固定控制事实记录。

## 10. 非声明

- 不声称已实现、已测量、已接受或已有任何可用数字窗口；
- 不声称复现任何论文或真实材料的热容数值；
- 不声称 AD 比解析线性权重或 tuned-FD 更快、更准；
- 不把 `ci_green`、线性恒等式或有限 fixture 当作发布/科学验收；
- 不外推到改变能量网格、温度、化学势或 DOS 参数化的工作流；
- 不主张成本标度或内存门，`size_ladder` 保持 SLATE 的 `— 非标度类题`。

## 11. 2026-08-17 WTN status amendment（effective）

本题是单宿主 BoltzTraP2 值链上的 constructed benchmark；文献条目只作为该宿主科学
上下文的 provenance，题面没有实例化 software pair/chain。因此当前定义的有效状态为：

`wtn_edge_or_subgraph_id: n/a`

这是有理由的 single-host constructed `n/a`，取代 §7.4 的
`not_frozen_from_authority_set` 作为当前 effective WTN 口径。候选 AD adapter 是被测对象，不因此自动
形成文献工作流中的软件对/链。此 `n/a` 不声明 WTN 中没有 BoltzTraP2 相关记录；若未来
改题为真正的跨软件实例，必须另行 append 实际 edge/subgraph authority。
