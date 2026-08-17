# ADBC-FIPY-05 — 固定 limiter 分支的 minmod 通量目标

**问题 ID：** `ADBC-FIPY-05`  
**宿主：** FiPy  
**规格状态：** `draft_not_accepted`  
**scenario_class：** `edge_regime`（逐字复制自 Wave 2A `SLATE.md`，本稿不重判）  
**size_ladder：** `— 非标度类题`（逐字复制自 Wave 2A `SLATE.md`，本稿不重判）  
**signature_id：** `jacobian_vector_to_vector` + `grad_vector_to_scalar`  
**protocol_id：** `fipy.minmod_face_map_and_flux_objective_wrt_cell_field`

> **窗口纪律。** 本稿没有记录级测量。所有容差、有限差分步长窗口、branch-margin 窗口和收敛窗口
> 均为 `NO_MEASURED_BASIS`；不得把示例值、机器精度或其他题的窗口移植到本题。测量后只能以带日期
> append 冻结窗口，不能回写本稿把事后观察伪装成先验判据。
>
> **命名纪律。** 这是新的 host-specific `protocol_id`，两个数学对象以 additive method-level
> `signature_id` metadata 并列登记。它不复用、不拆分、不改名任何 wave-1 冻结 compound capability，
> 也不修改既有 registry key 或既有问题规格。

---

## 1. 科学问题

在有限体积通量限制离散中，FiPy 的 minmod cell-to-face 映射记为

\[
m_H:\phi\in\mathbb{R}^{n_c}\longmapsto m_H(\phi)\in\mathbb{R}^{n_f},
\]

其中 \(\phi\) 是 cell-valued field。给定冻结的 face coefficient / orientation 向量 \(q\)，定义
线性通量目标

\[
Q(\phi)=q^\mathsf{T}m_H(\phi).
\]

本题问：在 **FiPy 实际 limiter predicate 的同一固定分支内部**，候选包能否同时给出 face map 的
Jacobian 与通量目标的 gradient；而当输入跨过 branch surface 时，基准能否明确拒绝把两个单侧导数
混成一个“正确导数”。

题意不在于证明 minmod 处处可微。相反，题意就是把“分支内可微”与“分支面上无单一经典导数”分开。

## 2. 基准改编声明

**改编自文献，不声称复现论文。** 本题是围绕 FiPy host callable 构造的 branch-sensitive
有限体积变体，不复现任何论文的网格、初边值问题或数值表。文献锚只支持两件事：FiPy 是宿主；
limiter differentiation 是已发表的 adjoint hazard。文献数值不作 oracle。

oracle 分三层：

1. 固定 branch 后，minmod face map 是局部仿射/分段线性的；由 host predicate 与 mesh topology
   **独立装配**活动分支矩阵 \(A_b\)，作为我方复现锚点；
2. 精确链式关系 \(\nabla_\phi Q=A_b^\mathsf{T}q\)；
3. 在 branch trace 完全不变的步长上，对同一 FiPy host map 做 tuned finite difference。

只有完成 host predicate 的直接提取、独立装配与记录级运行后，前两项才从“构造路线”升级为
“已复现 oracle”。本稿不作该升级声明。

## 3. capability metadata

| method | `signature_id` | input / output / differential object | `wrt` | representation | route | 评分角色 |
|-|-|-|-|-|-|-|
| `face_map` | `jacobian_vector_to_vector` | cell field / minmod face values / Jacobian | cell-valued field | `full`，允许另报 `jvp`/`vjp` | `direct` host quantity | 主门；直接对应 `ADB-FIPY-012` |
| `flux_objective` | `grad_vector_to_scalar` | cell field / scalar flux objective / gradient | cell-valued field | `gradient` | `composed` through `face_map` | 主门 |

共同 metadata：

- input shape：`(n_cells,)`；output shape：`(n_faces,)`；flattening 与 FiPy face ordering 逐字绑定；
- units：由 fixture 的 cell field 与冻结 face coefficient 决定，接受前必须补齐，当前为
  `fixture_units_pending`；
- axis ordering：FiPy cell order 与 face order，不准候选自行重排；
- fixed discrete controls：mesh connectivity、interior/exterior face treatment、face orientation、
  branch trace、目标系数 \(q\)；
- nonsmoothness policy：只在固定 branch 的开集内部评分经典导数；branch surface 单列负控；
- host package / physical quantity：FiPy minmod cell-to-face interpolation / flux-limited sensitivity。

`protocol_id` 是调用与物理语义的唯一 host-specific 名称；不得仅以任一 `signature_id` 做 registry
lookup，也不得使用裸 `gradient` / `jacobian` 作为 capability 名。

## 4. 参数域、单位与含义

本稿先冻结 domain-first 语义，不伪造尚未提取的 fixture 数字。

| 量 | 符号 | 域 / 约定 | 当前状态 |
|-|-|-|-|
| FiPy mesh | \(\mathcal M\) | 固定 finite-volume mesh；cell/face ordering 与 boundary-face policy 不变 | exact fixture `pending_before_acceptance` |
| cell field | \(\phi\) | 有限实数的 cell-valued field | 冻结语义 |
| host face map | \(m_H(\phi)\) | 必须调用 `fipy.variables.minmodCellToFaceVariable._MinmodCellToFaceVariable` 所定义的量 | 冻结语义 |
| branch trace | \(b_H(\phi)\) | 来自 **host 实际 predicate** 的逐 face 活动分支；不得从“minmod”名称猜 slope-ratio 阈值 | predicate extraction pending |
| face coefficient | \(q\) | 固定、与 \(\phi\) 无关，含通量方向/权重；不得使目标对所有评分方向退化为零 | exact values pending |
| face product | \(m_H\) | face-valued vector | 冻结 |
| scalar product | \(Q=q^\mathsf{T}m_H\) | scalar | 冻结 |
| size ladder | — | `— 非标度类题` | 从 SLATE 复制 |

fixture 必须含三类点：

- **branch-interior scored points**：所有用于 FD 的扰动都保持 `b_H` 完全相同；
- **two-sided guard points**：位于同一 branch surface 两侧，分别在各自开集内评分单侧局部导数；
- **surface negative controls**：精确落在 tie / sign / selection surface 上，只验证“不输出伪造的唯一
  经典导数”这一 policy，不把任一单侧值当真值。

活动 predicate、边界面行为和 branch distance 的精确定义必须从 host callable 直接提取后 append。
`matrix.json` 已明确警告：该实现不存在可由名称推断的 slope-ratio 路线；本稿因此不写猜测公式。

## 5. 要求的计算、arms 与期望产物

| arm | 定义 | 判分地位 |
|-|-|-|
| **A. shadow-AD** | 经薄 adapter 调用任意候选包，实现本题新 `protocol_id`；返回 face values、full Jacobian、scalar objective 与 gradient | 被测臂 |
| **B. tuned-FD（冻结的 same-model no-AD arm）** | 在同一 mesh、同一 \(\phi\)、同一 \(q\) 上调用 FiPy host face map；中心或单侧 stencil 只能使用 branch trace 不变的步长，扫描全表留档 | 跨实现 no-AD 基线 |
| **C. branch-linear reproduction anchor** | 从 host predicate 与 mesh topology 独立装配 \(A_b\)，给出 \(A_b\) 与 \(A_b^\mathsf{T}q\) | 独立构造 oracle；不是 host-shipped analytic derivative |
| **D. first-order-upwind fallback** | 按 companion 盘点冻结为“拿掉 limiter derivative 后的实际替代路线”；同一 forward context 下以 first-order-upwind linearization 取 sensitivity | 描述性 counterfactual；因改变线性化模型，不得判 A 的正确性 |

Arm D 落实 `matrix.json` 的 no-AD 反事实，但它改变了 limiter linearization，不能伪装成公平合同下的
同科学产物。公平、同模型的数值比较只在 A/B/C 之间进行。

期望产物：每个 fixture 的 host/candidate face values、branch trace、\(A_b\)、candidate Jacobian、
candidate gradient、\(A_b^\mathsf{T}q\)、FD 扫描与有效/无效步长标签、两侧 guard slope、surface
policy verdict、Arm D 的描述性偏差、机器指纹与环境 digest。墙钟只描述，不计分。

## 6. 公平合同与验收规则

### 6.1 公平合同

| 条款 | 本题落实 |
|-|-|
| 同模型 | A/B/C 使用同一 FiPy mesh constants、同一 face ordering、同一输入、同一 \(q\) 与同一固定 branch；D 明示为改变 linearization 的描述性反事实 |
| 同参数坐标 | A/B/C 均对原始 cell-valued \(\phi\) 求导，无隐藏归一化或重参数化 |
| 同科学产物 | face-map Jacobian 与同一 scalar flux objective gradient 分开对齐 |
| 同离散控制 | mesh、boundary-face policy、branch trace 与目标系数全部预先冻结 |
| 同机器成对测量 | 按章程的成对重复测量与环境记录执行；重复数沿用章程，不在本稿另造数字 |
| 正确性先于速度 | G0–G5 先判；任何时间数据仅作描述 |

### 6.2 门与占位窗口

所有数值窗口都必须由 `--measure` 趟散布和 FD 谷底产生：

| 门 | 断言 | 窗口 |
|-|-|-|
| **G0 值前置** | A 的 face values 与 Q 分别等于 host FiPy 值 | `atol = NO_MEASURED_BASIS`；`rtol = NO_MEASURED_BASIS` |
| **G1 branch 前置** | scored stencil 中每个扰动的 `b_H` 与基点完全一致；two-sided fixture 各自在本侧一致 | branch equality 为精确离散断言；branch-margin window = `NO_MEASURED_BASIS` |
| **G2 face-map 主门** | A 的 full Jacobian 等于独立装配的 \(A_b\) | `atol = NO_MEASURED_BASIS`；`rtol = NO_MEASURED_BASIS` |
| **G3 objective 主门** | A 的 gradient 同时满足 \(\nabla Q=A_b^\mathsf{T}q\) 与 candidate `Jᵀq` | `atol = NO_MEASURED_BASIS`；`rtol = NO_MEASURED_BASIS` |
| **G4 跨实现门** | A 与 B 在 FD 谷底的 Jacobian actions / gradient 一致，只纳入 branch trace 不变的步长 | FD scan window = `NO_MEASURED_BASIS`；comparison window = `NO_MEASURED_BASIS` |
| **G5 branch guard** | 两侧局部导数各自匹配对应 \(A_b\)；surface 点返回 declared nonsmooth / excluded verdict，不冒充唯一导数 | side windows = `NO_MEASURED_BASIS`；surface policy 为精确枚举断言 |

判分次序为 G0 → G1 → G2/G3 → G4 → G5。任何跨 branch 的中心差分不得进入 G4 谷底选择；它应
保留在扫描记录中，作为为什么本题是 `edge_regime` 的证据。

描述性记录：Arm D 与原 limiter sensitivity 的差异、FD 谷形、每个 face 的活动分支、branch
distance、稀疏模式、墙钟。没有实测基线前不得设置内存门或标度门。

## 7. 四元结构化出处与 provenance

本节只转录获准来源中的现有事实。本次起草没有联网复核、没有 WTN 查询、没有水合 LKM 节点、
没有运行论文代码，也没有我方复现。

### 7.1 论文（arXiv / DOI）

| key | identifier | title | role | 本稿核验状态 |
|-|-|-|-|-|
| `fikl2022` | `arXiv:2209.03270` | A Comprehensive Study of Adjoint-Based Optimization of Non-Linear Systems with Application to Burgers' Equation | limiter / nonlinear-adjoint hazard 的方法锚 | 从 FIPY `matrix.json` 行转录；`identifier_verified_this_draft: false` |
| `fipy2009` | `10.1109/mcse.2009.52` | FiPy: Partial Differential Equations with Python | 宿主锚 | 从 FIPY `matrix.json` 行转录；`identifier_verified_this_draft: false` |

两条都不是数值 oracle。`matrix.json` 的全局 `anchor_policy` 记载其生成会话曾解析并核对 identifier；
本稿未重复该动作，不能把“来源文件声称已核验”改写成“本稿已核验”。

### 7.2 LKM 节点

| object | LKM node | provenance |
|-|-|-|
| `fikl2022` | `gcn_805386f5f5e9448d` | 从 `ADB-FIPY-012` 行转录 |
| `fipy2009` | `gcn_93aea451b12c4b25` | 从 `ADB-FIPY-012` 行转录 |

`lkm_node_verified_this_draft: false`。节点只作索引，不作 oracle 担保。

### 7.3 LCM 软件实体引用

| software | reference | status / honesty boundary |
|-|-|-|
| FiPy | WTN-LCM-lite record `node:000663` | 从已接受 FiPy exemplar 转录；`candidate_state: candidate_unaccepted`；本稿未重查 |
| fipy-ad | `n/a` | 内部、未发布，获准来源中无 LCM 实体 |
| candidate AD engine | `not_located_this_draft` | 候选中立；不得预绑 JAX 或任何具体实现 |

### 7.4 WTN 边 / 子图 ID

`n/a`。基准链含内部未发布候选包，获准 exemplar 已说明这类链不存在可声称的 WTN edge。P1
WTN edge-queue 查询本稿未执行；SLATE 只把本题记为 P1 结构种子/经典 hazard 路线，不能升级为
已绑定、已执行或已担保的边。

## 8. companion 分类与冻结 no-AD 反事实

**companion：`conditional`**，与 `ADB-FIPY-012` 行及 SLATE 一致，本稿不改判。

反事实检验：拿掉 AD，实践中通常不直接微分原 minmod limiter，而在 adjoint linearization 中换成
平滑 limiter 或 first-order upwind。其原因不是梯度“难算一点”，而是 branch surface 上没有一个
可跨分支沿用的经典导数；只有先冻结 branch，原 limiter 的局部导数才是同一个数学对象。

- **冻结的公平 no-AD arm：** Arm B，same-model、branch-preserving tuned FD；
- **冻结的 workflow counterfactual：** Arm D，first-order-upwind linearization；只描述，不判正确性；
- **禁止的解释：** 不得把 Arm D 与 A 的差异叫作 AD error，因为两者微分的模型不同。

`use_case_category: sensitivity_analysis`。

## 9. branch_distance_from_graded_domain

### 9.1 与候选 CI 已判分域的距离

`not_assessed_in_this_draft`。获准 `matrix.json` 只证明 `ADB-FIPY-012.entry_ci_status = ci_green`，
没有给出 CI fixture 的输入、branch trace 或距离。本稿不读取其他文件，也不伪造“远离 CI”的轴。
接受前必须由集成者补齐逐轴对照。

### 9.2 到最近 branch surface 的距离

距离必须在 **host 实际 predicate space** 定义，而不是由模块名推测。形式上记为
\(\delta_H(\phi)\)：使任一 face 的活动 predicate 改变所需的最小输入扰动。其范数、归一化、tie
处理和 boundary-face policy 均待 host predicate 提取后冻结。

- scored interior：要求 \(\delta_H(\phi)\) 满足实测 branch-margin window；该窗口为
  `NO_MEASURED_BASIS`；
- two-sided guard：两侧分别报告有符号距离与活动 branch；
- surface negative control：\(\delta_H=0\) 作为精确构造状态，只判 policy，不判唯一导数。

## 10. 非声明

- 不声称复现任何论文数值、代码或 released workflow；
- 不声称 P1/P2/P3 漏斗已经完成；
- 不声称 minmod 在 branch surface 可微，也不把跨 branch FD 当 oracle；
- 不声称 Arm D 与原 limiter 是同一模型；
- 不声称存在任何已测 tolerance、window、FD step、branch margin、速度或内存门；
- 不声称本题已实现、已冻结或已接受；
- 不声称 direct L2 覆盖已经成立：`ADB-FIPY-012` 只有在 `face_map` 独立评分门实现并通过后才可计入。
