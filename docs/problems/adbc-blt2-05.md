# ADBC-BLT2-05 — 从学习权重到热容的组合梯度

**问题 ID：** `ADBC-BLT2-05`  
**宿主：** BoltzTraP2  
**规格状态：** `draft_not_accepted`  
**scenario_class：** `synthetic_calibration`  
**size_ladder：** `— 非标度类题`  
**主 signature_id：** `grad_vector_to_scalar`  
**主 protocol_id：** `blt2.heat_capacity_wrt_dos_sample_weights`  
**直接评分子门 signature_id：** `jacobian_vector_to_vector`  
**直接评分子门 protocol_id：** `blt2.dos_histogram_wrt_sample_weights`

> **窗口纪律。** 本稿没有记录级测量。所有物理取值区间、样本/分箱规模、FD 步长扫描区间、
> 容差与验收窗口均为 `NO_MEASURED_BASIS`。只能先冻结代数对象、比较臂与定窗程序；数字必须由
> 后续同机成对测量及散布产生，并以 append 补入。

## 1. 科学问题

给定固定的能量样本与固定的 DOS 分箱规则，上游学习或优化得到的样本权重 `w` 先经 BoltzTraP2
DOS histogram 形成离散 DOS，再进入 `calc_cv` 得到电子热容。问题是：热容对全部样本权重的组合
梯度是什么；同时，底层 `w -> DOS` 的完整 Jacobian 是否正确？

本题刻意把两层产物分开：

- 主产物是 `dC_v/dw`，有下游科学读数；
- 直接子产物是 histogram Jacobian，它必须有独立评分门才可贡献 `ADB-BLT2-002` 的 L2 覆盖，
  但 raw Jacobian 本身不被包装成独立科学突破。

## 2. 基准改编声明

**改编自文献，不声称复现论文。** BoltzTraP2 方法论文和 DOS 分箱/展宽方法文献只提供宿主方法与
背景。本题使用构造的能量样本、构造的上游权重和固定分箱，不取论文中的材料数据、DOS 曲线或
热容数值，也不声称重现任何论文结果。

oracle 是我方独立构造的 incidence Jacobian 与线性链式恒等式，不是文献数值。SLATE 明确要求
“不走文献数值 oracle”，本稿照录执行。

`scenario_class = synthetic_calibration` 与“刻意不包装成科学突破”的解释直接复制自 SLATE；
本稿不重新裁决。`size_ladder` 同样保持 `— 非标度类题`。

## 3. 参数域、单位与含义

令固定能量样本为 `e_j`，上游权重为 `w_j`，固定分箱后的 DOS 为 `g_i(w)`。以固定 incidence
矩阵 `H` 和宿主归一化因子 `q` 表示 histogram：`g(w) = q H w`。固定热容控制量后，独立线性
权重为 `a`，于是 `C_v(w) = a^T q H w`。

| 量 | 符号 / 形状 | 单位与约定 | 冻结状态 |
|-|-|-|-|
| 固定能量样本 | `e`, shape `(N,)` | 宿主能量单位；不是 `wrt` | 范围、`N`：`NO_MEASURED_BASIS` |
| 样本权重 | `w`, shape `(N,)` | 宿主 `weights=` 约定；唯一 `wrt` | admissible 集、归一化及扰动余量：`NO_MEASURED_BASIS` |
| 固定分箱 | edges / centers, shape tied to `M` | 宿主能量单位；bin 归属在微分时冻结 | 范围、间距、`M`：`NO_MEASURED_BASIS` |
| DOS | `g(w)`, shape `(M,)` | 宿主 DOS 单位；能量轴序 | 由同一 histogram 值函数产生 |
| 温度、化学势 | `T`, `mu` | 与 BLT2-04 同类宿主控制量；不是 `wrt` | `NO_MEASURED_BASIS` |
| 电子热容 | `C_v(w)`, scalar | 完全沿用宿主返回单位 | `unit_status: not_resolved_from_authority_set` |
| histogram Jacobian | `dg/dw`, shape `(M,N)` | DOS 单位 / weight 单位；行=bin，列=sample | full Jacobian |
| 组合梯度 | `dC_v/dw`, shape `(N,)` | 热容单位 / weight 单位；sample 原序 | full gradient |

分箱归属、归一化、边界包含规则、空 bin 政策和 dtype 都是固定离散控制，必须在实现前 append。
本题不对能量样本或 bin edges 求导。

### 微分域与分支政策

matrix 的 BLT2-002 行明确记录：在 `w` 上 histogram 严格线性，Jacobian 是固定 incidence 矩阵乘
归一化；host call 的非光滑性位于其他变量。故评分域对 `w` 无 branch。样本恰落 bin 边界时，
bin membership 仍是固定控制；若改变能量或边界，就进入另一个、未声明的微分问题。

## 4. capability 合同与方法级命名

本题是新的 wave-2 compound problem。按 PROPOSAL 的 admission rules，不把两个数学对象藏在一个
signature 下，而使用同一问题内的两个方法级 `(signature_id, protocol_id)`：

| 方法 | input -> output | differential object | route / representation |
|-|-|-|-|
| `blt2.dos_histogram_wrt_sample_weights` | `R^N -> R^M` | `dg/dw` | direct / full Jacobian；JVP/VJP 可附加 |
| `blt2.heat_capacity_wrt_dos_sample_weights` | `R^N -> R` | `dC_v/dw` | composed / full gradient |

共同必填元数据：

- `wrt = sample_weights`；energy samples、bin rules、`T`、`mu` 均固定；
- histogram Jacobian 行轴为 DOS bins、列轴为原始 samples，组合梯度轴为原始 samples；
- sign convention 是正向导数，无 force 负号；
- units 见 §3，不从输出量级猜测；
- nonsmoothness policy 是“对 weights 无 branch；其他输入不在本题微分域”；
- host / physical quantities 分别为 BoltzTraP2 DOS histogram 与 `calc_cv` electronic heat capacity。

registry 查找使用各自 `protocol_id` 或 composite key，不得只按 signature 查找。两个方法都属于本题，
但只有通过独立 Jacobian 门，raw histogram 入口才计直接 L2。

## 5. 要求的计算与三臂定义

三臂共享同一 `(e, w, bins, T, mu)`、同一 histogram 归一化和同一热容值定义。

| 臂 | 定义 | 角色 |
|-|-|-|
| A. shadow-AD | 经接口中立 adapter 计算 `dg/dw` 与 `dC_v/dw` | 被测臂；两个微分对象都必须直接返回或以同一对象的合法 representation 返回 |
| B. frozen no-AD | 独立生成固定 incidence `H`、归一化 `q` 与热容权重 `a`，用闭式线性代数返回 `qH` 和 `(qH)^T a` | 冻结的 companion no-AD 基线；对应 matrix 的“closed-form linear algebra” |
| C. honest tuned-FD | 只调用同一 host value chain，对权重逐方向中心差分；步长逐题逐方向扫描，范围为 `NO_MEASURED_BASIS` | 诚实 FD 对比；扫描全量留档，不替代 B 的闭式基线 |

B 必须独立于候选包实现，不得导入或调用 A 的微分代码。C 的 oracle-assisted 谷与 self-tuned 选择
分开记录。速度和内存只描述，不计分；本题不建立成本标度门。

## 6. 验收与收敛规则

所有 acceptance windows、FD 扫描窗、相对/绝对容差和任何 margin 均为
`NO_MEASURED_BASIS`。后续定窗必须来自记录级散布，而非因为代数关系“看起来应该精确”就手填
机器精度。

| 门 | 判定对象 | 窗口 / 阈值 |
|-|-|-|
| G0 值链前置 | A 与 host chain 的 DOS、`C_v` 值分别一致 | `NO_MEASURED_BASIS` |
| G1 histogram 主子门 | A 的 `dg/dw` 与 B 的 `qH` 逐元素一致；这是 `ADB-BLT2-002` 的直接评分门 | `NO_MEASURED_BASIS` |
| G2 组合梯度主门 | A 的 `dC_v/dw` 与 B 的 `(qH)^T a` 逐分量一致 | `NO_MEASURED_BASIS` |
| G3 链式一致性 | A 的组合梯度与 A 自身 histogram Jacobian 转置乘下游 DOS 梯度一致 | `NO_MEASURED_BASIS` |
| G4 线性恒等式 | admissible 权重扰动满足 histogram 与热容链的加法、齐次及方向导数关系 | `NO_MEASURED_BASIS` |
| G5 honest-FD | C 的扫描形成可审计谷并与 B 比较；记录扫描边界是否包住谷 | `NO_MEASURED_BASIS` |
| G6 轴序 / 稀疏 incidence | 单样本权重探针只响应其固定 bin，并落在正确 Jacobian 列 | `NO_MEASURED_BASIS` |

本题无迭代求解器。若实现使用稀疏 Jacobian、JVP 或 VJP，仍须提供足以重构或逐列审计 G1 的路径；
representation 的工程选择不能取消直接子门。

## 7. 四元结构化出处与取得记录

### 7.1 论文

| key | 标识符 | 角色 | 本稿核验状态 |
|-|-|-|-|
| `toriyama2021` | arXiv `2103.03469` | DOS tetrahedron / smearing 方法背景；不是 oracle | 从授权 matrix 行转录；本稿未独立取全文或核验 |
| `boltztrap2_2018` | DOI `10.1016/j.cpc.2018.05.010` | BoltzTraP2 方法与宿主出处；不是 oracle | 从授权 matrix 行转录；matrix 声明其审计会话已解析标识符，本稿未独立联网复核 |

### 7.2 LKM 节点

- `boltztrap2_2018`：`813033196668059649`，从授权 matrix 与同宿主 exemplar 转录；
  `lkm_node_verified_this_draft: false`。
- `toriyama2021`：matrix 标 `source: lkm` 但未提供节点 ID；`lkm_node: not_supplied`。

### 7.3 LCM 软件实体

- BoltzTraP2：同宿主 exemplars 绑定到 WTN-LCM-lite 候选记录 `node:000021`；状态
  `candidate_unaccepted`。本稿未重新查询，也不把候选状态升级为 accepted。
- 候选 AD 包：接口中立，尚未选定；`lcm_entity: not_applicable_until_candidate_binding`。

### 7.4 WTN 边 / 子图

`wtn_edge_or_subgraph_id: not_frozen_from_authority_set`。授权材料没有本题软件链的可绑定边 ID；
本稿未执行 P1 查询，不把 BoltzTraP2 节点 ID 冒充边 ID。实际候选包绑定后由集成者补查。

本稿只使用用户授权的七个路径；没有做 P2 新鲜度检索、P3 released-code 承载测试、论文数值提取
或我方复现。出处块因此是可审计的缺口记录，不是“四元齐备”声明。

## 8. companion 分类与冻结 no-AD 基线

本题保留两个层次，不把下游科学用途反向赋给 raw primitive：

| 层次 | classification | 理由 |
|-|-|-|
| 题级 `weights -> DOS -> C_v` | `helpful` | 直接复制 SLATE：拿掉 AD 仍有闭式线性链；AD 改善组合与审计，不改变可行性 |
| `ADB-BLT2-002` raw `dos_weights` | `not_central` | 直接复制 matrix：Jacobian 是常数 incidence；只作为组合目标有意义 |
| `ADB-BLT2-001` downstream `calc_cv` | `helpful` | 直接复制 matrix/SLATE：热容灵敏度有科学读数，但低维扫描或解析线性路线仍可行 |

**frozen no-AD arm：§5 臂 B。** 即闭式 incidence 与线性链，不是把 AD 关闭后仍走候选包，也不是
用一个未记录的 FD 步长。C 另行保留为章程要求的 honest tuned-FD 对比。

use_case_category：raw 入口为 `ml_coupling`，下游入口为 `sensitivity_analysis`（均从 matrix 转录）。

## 9. branch_distance_from_graded_domain

- 对候选包 CI 已判分域的距离：matrix 只给 `ci_green`、线性 hazard 与入口级信息，没有本题的
  样本、分箱、控制量或 CI fixture 距离；故为 `NO_MEASURED_BASIS`，实现前 append 逐轴测量。
- 到 `wrt=weights` 上最近 branch 的距离：不适用；映射严格线性。改变能量或 bin membership 的
  branch 不在本题微分域，不能被本题通过所担保。

## 10. 非声明

- 不声称 raw histogram Jacobian 有独立科学效用；它是明确标注的校准/组合子门；
- 不声称已实现、已测量、已接受或已有数字窗口；
- 不声称复现论文、真实材料 DOS 或实验热容；
- 不声称 AD 优于闭式线性代数或 tuned-FD；
- 不把直接子门通过外推到能量、bin edges 或动态分箱的微分；
- 不主张成本标度或内存门，`size_ladder` 保持 SLATE 的 `— 非标度类题`。

## 11. 2026-08-17 WTN status amendment（effective）

本题是单宿主 BoltzTraP2 的 constructed histogram/heat-capacity benchmark；文献 provenance
没有在题面中实例化 software pair/chain。因此当前定义的有效状态为：

`wtn_edge_or_subgraph_id: n/a`

这是有理由的 single-host constructed `n/a`，取代 §7.4 的
`not_frozen_from_authority_set` 作为当前 effective WTN 口径。候选 AD adapter 不自动构成文献软件对/链；
此 `n/a` 也不声明 WTN 中没有 BoltzTraP2 相关记录。若未来改题为真正跨软件
实例，必须另行 append 实际 edge/subgraph authority。

## 12. 2026-08-17 arm-role amendment（effective）

不新增、删除或改变任何计算路线；仅修订三臂的 benchmark 角色：

- 现有 Arm A 仍为 shadow-AD 被测臂。
- 现有 Arm C（同一 host value chain 上逐方向、逐题扫描的 honest tuned-FD）是
  **effective frozen benchmark no-AD arm**。
- 现有 Arm B（闭式 `qH` / `(qH)^T a`）是独立 analytic/companion 第三臂和精确
  oracle，**不占用 frozen no-AD 标签**。

本 append 取代 §5 臂表及 §8 中与上述 effective roles 冲突的旧标签。G1/G2 仍以现有
B 的闭式结果作正确性 oracle；G5 仍记录现有 C 的全量步长扫描，但其报告角色现为
frozen no-AD。三臂仍共享原规格的输入、坐标、科学产物和测量条件。此修订没有
新路线、新 fixture、新窗口或新数值。
