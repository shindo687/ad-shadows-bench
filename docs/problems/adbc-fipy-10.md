# ADBC-FIPY-10 — 算术 face interpolation 的效用负对照

**问题 ID：** `ADBC-FIPY-10`  
**宿主：** FiPy  
**规格状态：** `draft_not_accepted`  
**scenario_class：** `synthetic_calibration`（逐字复制自 Wave 2A `SLATE.md`，本稿不重判）  
**size_ladder：** `— 非标度类题`（逐字复制自 Wave 2A `SLATE.md`，本稿不重判）  
**signature_id：** `jacobian_vector_to_vector` + `grad_vector_to_scalar`  
**protocol_id：** `fipy.arithmetic_face_map_and_linear_flux_wrt_cell_field`

> **窗口纪律。** 本题没有记录级测量。所有数值容差、有限差分步长窗口与任何拟合窗口均为
> `NO_MEASURED_BASIS`。本题虽有精确仿射 oracle，也不能把机器精度或其他题的窗口当作已测门。
>
> **命名纪律。** 这是新的 host-specific protocol。三个 scored methods 通过 additive
> method-level metadata 复用两类数学 signature；不复用、不拆分、不改名任何 wave-1 冻结
> compound capability。

---

## 1. 科学问题

FiPy 的 arithmetic cell-to-face interpolation 对 cell-valued field 是一个固定仿射映射。将其记为

\[
y(\phi)=A\phi+a,
\]

其中 \(A\) 与边界项 \(a\) 完全由冻结 mesh、distance weights 与 boundary-face policy 决定。
再令 \(S\) 为 FiPy face-to-cell conservative assembly（`add_over_faces`）的线性映射，\(W\) 为冻结
face coefficient / orientation 对角算子，\(c\) 为冻结 cell objective 权重：

\[
r(\phi)=S W y(\phi),\qquad Q(\phi)=c^\mathsf{T}r(\phi).
\]

本题检验三件事：候选能否给出 arithmetic face map 的常数 Jacobian；能否直接给出 face-to-cell
assembly 对 face field 的常数 Jacobian；能否在组合目标上返回精确链式 gradient。

这是**效用负对照**。即使 AD 完全正确，经典 no-AD 路线也只是装配固定稀疏矩阵并取转置；本题应
明确报告 AD 对科学可行性没有中心作用，而不是为了“覆盖入口”把它包装成效用证明。

## 2. 基准改编声明

**改编自文献，不声称复现论文。** 本题从有限体积 reconstruction / differentiable finite-volume
工作流中抽取 arithmetic interpolation 与 conservative assembly，构造一个未发表于任何论文的
仿射校准 fixture。文献仅作方法、工作流与宿主锚，不提供数值 oracle。

oracle 是我方独立装配的精确线性代数：

\[
J_y=A,\qquad J_s=S,\qquad \nabla_\phi Q=A^\mathsf{T}W^\mathsf{T}S^\mathsf{T}c.
\]

独立装配必须从冻结 mesh constants 与 host conventions 建立，不得调用候选 Jacobian 来生成
“oracle”。host values、稀疏矩阵 oracle 与 tuned FD 三路均记录。

## 3. capability metadata

| method | `signature_id` | input / output / differential object | `wrt` | representation | route | direct L2 role |
|-|-|-|-|-|-|-|
| `arithmetic_face_map` | `jacobian_vector_to_vector` | cell field / arithmetic face values / Jacobian | cell-valued field | `full`，允许另报 `jvp`/`vjp` | `direct` | `ADB-FIPY-002` 独立评分门 |
| `face_to_cell_flux_map` | `jacobian_vector_to_vector` | face flux / cell assembly / Jacobian | face-valued flux | `full`，允许另报 `jvp`/`vjp` | `direct` | `ADB-FIPY-001` 独立评分门 |
| `linear_flux_objective` | `grad_vector_to_scalar` | cell field / scalar flux functional / gradient | cell-valued field | `gradient` | `composed` through both maps | 组合主门，不替代两个 direct 门 |

共同 metadata：

- cell input shape `(n_cells,)`、face input/output shape `(n_faces,)`、assembled output shape
  `(n_cells,)`；
- axis ordering：FiPy cell order / face order 原样绑定；`ADB-FIPY-001` 的 face-valued input 不得
  被错误套用统一 cell 长度；
- units：由 fixture 的 field、face coefficient 与 cell objective 定义；接受前补齐，当前为
  `fixture_units_pending`；
- derivative representation：direct maps 的 `full` Jacobian 是必需产物；actions 只是同一对象的
  可选表示，不另起 capability；
- route：两个 direct maps 与一个 composed objective 分开声明，不能用“组合中调用过”冒充 direct L2；
- nonsmoothness：无数据依赖 branch；boundary-face treatment 是固定离散 convention，不是 branch；
- host / quantity：FiPy arithmetic face interpolation、face-to-cell sum、linear flux functional。

本题出现两种 `wrt` 轴：cell field 与 face field。它们及 composition/axis change 已显式登记，符合
PROPOSAL 对组合量与 inventory entry 参数轴不同场景的规则。

## 4. 参数域、单位与含义

| 量 | 符号 | 域 / 约定 | 当前状态 |
|-|-|-|-|
| FiPy mesh | \(\mathcal M\) | 固定 finite-volume mesh；cell/face ordering、distance weights、boundary-face policy 不变 | exact fixture `pending_before_acceptance` |
| cell field | \(\phi\) | finite real cell-valued vector | 冻结语义 |
| face flux input | \(f\) | finite real face-valued vector，长度与 face count 一致 | 冻结语义 |
| arithmetic map | \(y=A\phi+a\) | FiPy `CellVariable.arithmeticFaceValue` 的 host quantity | 冻结语义；\(A,a\) 待独立装配 |
| assembly map | \(s=Sf\) | FiPy `_AddOverFacesVariable` 的 host quantity | 冻结语义；\(S\) 待独立装配 |
| face coefficient | \(W\) | 固定线性 face operator，不依赖 \(\phi\) | exact values pending |
| cell objective weight | \(c\) | 固定且避免恒等式被零权重掩盖 | exact values pending |
| scalar objective | \(Q=c^\mathsf{T}SW(A\phi+a)\) | scalar | 冻结 |
| size ladder | — | `— 非标度类题` | 从 SLATE 复制 |

fixture 要含彼此不同的有限 cell fields 与独立 face fields，以验证 Jacobian 不随评估点变化；exact
mesh、fields、\(W\)、\(c\) 与 units 必须在接受前冻结。它们是问题数据，不得在看到候选结果后挑选。

## 5. 要求的计算、arms 与期望产物

| arm | 定义 | 判分地位 |
|-|-|-|
| **A. shadow-AD** | 经薄 adapter 调用任意候选包，实现本题新 `protocol_id`，返回两个 direct maps、两个 full Jacobians、组合 objective 与 gradient | 被测臂 |
| **B. exact sparse transpose（冻结 no-AD arm）** | 从 mesh constants 独立装配 \(A,a,S,W,c\)，以前向稀疏算子与手写 transpose 给出全部产物 | 主 oracle 与 companion no-AD 基线 |
| **C. tuned-FD** | 分别对 FiPy host arithmetic map、host face-to-cell map 与组合 host objective 做逐题步长扫描；扫描全表留档 | 次级跨实现诊断 |
| **D. host-shipped analytic derivative** | 不存在于获准来源 | 明示缺席，不伪造第三方解析 API |

Arm B 正是本题“拿掉 AD 后怎么办”的答案：固定线性算子及其转置立即可得。它与 A 使用同一模型、
同一参数坐标和同一科学产物，因而既是公平 no-AD arm，也是比 FD 更强的精确 oracle。

期望产物：host/candidate values、\(A,a,S\)、两个 candidate Jacobians、所有 JVP/VJP consistency
checks（若提供）、组合 gradient、精确 transpose gradient、FD 扫描、稀疏模式、机器指纹与环境
digest。速度只描述，不计分。

## 6. 公平合同与验收规则

### 6.1 公平合同

| 条款 | 本题落实 |
|-|-|
| 同模型 | A/B/C 使用同一 mesh constants、boundary convention、fields、\(W\) 与 \(c\) |
| 同参数坐标 | arithmetic map 与 objective 对 cell field 求导；assembly direct subgate 对 face field 求导；两轴不混写 |
| 同科学产物 | 两个 direct vector maps 与一个 scalar objective 分列；composition 不能替代 direct gate |
| 同离散控制 | face/cell ordering、distance weighting、boundary treatment 与 orientation 预先冻结 |
| 同机器成对测量 | 遵循章程重复测量与环境记录；本稿不新增未测重复数或时间门 |
| 正确性先于速度 | exact affine gates 先判；墙钟仅描述 |

### 6.2 门与占位窗口

| 门 | 断言 | 窗口 |
|-|-|-|
| **G0 值前置** | A 的 arithmetic face values、face-to-cell assembly、Q 分别等于 FiPy host values | `atol = NO_MEASURED_BASIS`；`rtol = NO_MEASURED_BASIS` |
| **G1 arithmetic direct 主门** | candidate \(J_y\) 等于独立装配 \(A\)，且 sparsity / axis order 一致 | value window = `NO_MEASURED_BASIS`；zero-pattern window = `NO_MEASURED_BASIS` |
| **G2 assembly direct 主门** | candidate \(J_s\) 等于独立装配 \(S\)；face-valued input 轴不得误当 cell 轴 | value window = `NO_MEASURED_BASIS`；zero-pattern window = `NO_MEASURED_BASIS` |
| **G3 composition 主门** | candidate \(\nabla Q=A^\mathsf{T}W^\mathsf{T}S^\mathsf{T}c\)，并与其 own `Jᵀ` chain 一致 | `atol = NO_MEASURED_BASIS`；`rtol = NO_MEASURED_BASIS` |
| **G4 affine invariants** | Jacobians 在不同评估点完全不变；增量满足 exact superposition / affine residual identity | comparison window = `NO_MEASURED_BASIS` |
| **G5 tuned-FD cross-check** | C 在各自扫描谷底与 B 的 exact Jacobian actions / gradient 一致 | FD scan window = `NO_MEASURED_BASIS`；comparison window = `NO_MEASURED_BASIS` |

判分次序 G0 → G1/G2 → G3/G4 → G5。G1 与 G2 是独立 direct L2 子门；只有二者都实现并通过时，
SLATE 中 `ADB-FIPY-002, ADB-FIPY-001` 的拟议覆盖才有候选证据。

描述性记录：精确稀疏 operator 的 storage、candidate AD overhead、FD 谷形与墙钟。`size_ladder` 已由
SLATE 判为不适用；不得为本题追加标度或内存门。

## 7. 四元结构化出处与 provenance

本节仅转录获准的 FIPY `matrix.json` rows 与两个已接受 FiPy exemplars。本次起草没有联网核验、
没有 WTN 查询、没有 LKM hydration、没有论文代码运行，也没有记录级复现。

### 7.1 论文（arXiv / DOI）

| key | identifier | title | role | 本稿核验状态 |
|-|-|-|-|-|
| `sejekan2016` | `10.1016/j.compfluid.2016.08.002` | Improving finite-volume diffusive fluxes through better reconstruction | arithmetic reconstruction 方法锚 | 从 `ADB-FIPY-002` 行转录；`identifier_verified_this_draft: false` |
| `difvm2026` | `arXiv:2603.15920` | DiFVM: A Vectorized Graph-Based Finite Volume Solver for Differentiable CFD on Unstructured Meshes | differentiable finite-volume 工作流锚 | 从 `ADB-FIPY-001` 行转录；`identifier_verified_this_draft: false` |
| `fipy2009` | `10.1109/mcse.2009.52` | FiPy: Partial Differential Equations with Python | 宿主锚 | 从两个 FIPY rows 转录；`identifier_verified_this_draft: false` |

三条都不是数值 oracle。`matrix.json` 的全局 `anchor_policy` 记载其生成会话曾解析并核对 identifier；
本稿没有独立复核，因此不继承该会话的第一人称核验声明。

### 7.2 LKM 节点

| object | LKM node | provenance |
|-|-|-|
| `sejekan2016` | `gcn_50871bf5107844a7` | 从 `ADB-FIPY-002` 行转录 |
| `difvm2026` | `1240988054269722625` | 从 `ADB-FIPY-001` 行转录 |
| `fipy2009` | `gcn_93aea451b12c4b25` | 从两个 rows 转录 |

`lkm_node_verified_this_draft: false`。节点只作索引，不作 oracle 担保。

### 7.3 LCM 软件实体引用

| software | reference | status / honesty boundary |
|-|-|-|
| FiPy | WTN-LCM-lite record `node:000663` | 从已接受 FiPy exemplar 转录；`candidate_state: candidate_unaccepted`；本稿未重查 |
| fipy-ad | `n/a` | 内部、未发布，获准来源中无 LCM 实体 |
| candidate AD engine | `not_located_this_draft` | 候选中立；不得硬编码为某一 AD framework |

### 7.4 WTN 边 / 子图 ID

`n/a`。内部候选包不在获准来源所描述的 WTN 图中，当前只能转录 FiPy node binding，不能声称存在
承载本题的 edge。P1 edge-queue 查询未执行；本题也不使用文献数值 oracle。

## 8. companion 分类与冻结 no-AD arm

**companion：`not_central`**，与 `ADB-FIPY-002`、`ADB-FIPY-001` rows 及 SLATE 的负对照判定一致。

反事实检验：拿掉 AD，科学工作流照常。arithmetic interpolation 与 face-to-cell assembly 是固定
仿射/线性算子；经典 discrete adjoint 直接使用它们的 transpose。AD 的作用是组合方便与 engine
correctness 校准，不改变问题是否可求。

**冻结 no-AD arm = Arm B：独立装配的 exact sparse operator + hand-written transpose。** tuned FD
仅为 Arm C 的诊断，不能把它描绘成该线性问题最合理的生产基线。

`use_case_category: sensitivity_analysis`。

## 9. branch_distance_from_graded_domain

### 9.1 与候选 CI 已判分域的距离

`not_assessed_in_this_draft`。获准来源只给出 `ADB-FIPY-001/002.entry_ci_status = ci_green`，没有 CI
fixture 逐轴数据。本稿不读取其他文件，因此不声称本题已远离或复用了 CI graded domain。

### 9.2 到最近 branch / 非光滑点的距离

`not_applicable — arithmetic interpolation 与 add-over-faces 对其输入是固定 affine/linear maps；
本题的 boundary-face treatment 是冻结 convention，不是数据依赖 branch。`

输入域只接收有限实数。任何 NaN/Inf policy 属输入验证，不被包装成 branch-distance 科学结论。

## 10. 非声明

- 不声称复现任何论文数值、代码或 published fixture；
- 不声称 AD 对本题具有中心科学效用；本题是 synthetic calibration / negative control；
- 不声称“在组合中调用”就等于 direct L2 覆盖；`ADB-FIPY-001` 与 `002` 必须分别过 G2 与 G1；
- 不声称存在任何已测 tolerance、window、FD step、速度、内存或标度门；
- 不声称 LKM 节点或 LCM record 已由本稿复核，不声称 WTN edge 存在；
- 不声称本题已实现、已冻结或已接受。

---

## 11. 2026-08-17 review revision — effective arm roles

本节只修正章程 §4 所要求的臂角色与报告标签，不改变既有数学对象、fixture、门、窗口、测量程序或
任何计算路线；原 §§1--10 保留为历史草案正文。

- **A. shadow-AD** 保持原定义与被测地位不变。
- 原 **C. tuned-FD** 是同一 FiPy host value path 上逐题步长扫描的路线；自本修订起，它是本题有效的
  **frozen benchmark no-AD arm**。完整扫描仍须记录，且不得由候选 AD 或 exact oracle 结果静默选择步长。
- 原 **B. exact sparse transpose** 自本修订起仅是独立的 **analytic / oracle / companion third arm**：它保留
  固定稀疏算子、手写 transpose 与“拿掉 AD 后的实际 counterfactual”价值，但不再占用 `frozen no-AD`
  标签。

因此，§5、§8 以及 G5 中对 B/C 的“frozen no-AD”或“诊断”角色描述，均以本节为准；三条既有路线仍
共享同一模型、参数坐标、科学产物和同机公平合同。该角色修订不新增数值、算法或接受结论，留待原 FiPy
reviewer 复核。
