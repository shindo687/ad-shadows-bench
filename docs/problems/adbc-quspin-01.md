# ADBC-QUSPIN-01 — Hellmann-Feynman 作为被微分本征求解器的精确门

**问题 ID：** `ADBC-QUSPIN-01`
**候选底稿：** `MatrixHarness:analysis/adbench-companion-requirements/candidates.json`（`ADBC-QUSPIN-01`，状态 `draft_not_accepted`）
**治理合同：** [AD-BENCH 章程 v0](../../../MatrixLab/docs/contracts/AD_BENCH_CHARTER_V0.md)
**格式参照：** `../thouless-benchmark/docs/ad-problems/`

**规格状态：** `frozen_v0`（2026-08-16 冻结于任何实现代码之前）。

> **窗口纪律。** 本文冻结的是**门的形式与定窗规则**，不是门的数字。章程 §5 禁止未实测常数进
> 声明，所以每个门的数值窗口在实测后以**带日期的 append 块**补入本文末尾，原判定不改写。
> 冻结前为 settle 模型选择（周期 vs 开边界、简并对 AD 路径的影响、体量可行性）所做的探索性
> 探针（不是记录级测量）见
> [`evidence/probes/2026-08-16-domain-settling.md`](../../evidence/probes/2026-08-16-domain-settling.md)。

---

## 1. 科学问题

对横场 Ising 链，把**本征求解器**整个微分掉得到的 dE₀/dh，是否等于 Hellmann-Feynman 定理给出的
⟨0|∂H/∂h|0⟩？在临界点两侧与临界点上都成立吗？

Hellmann-Feynman 对非简并本征态是**精确恒等式**，不是近似——所以这道题的门是"对真值"，
不是容差谈判。dE₀/dh 本身也是物理量：它等于负的总横向磁化，扫 h 就是扫磁化曲线穿过量子相变。

## 2. 基准改编声明

**改编自文献，不声称复现论文。** 本题的体系是横场 Ising 链这一教科书模型的一个**有限尺寸
实例**（L = 10，周期边界），不是任何论文中报告的具体计算的复现。文献锚（§7）提供的是
**方法与定理出处**——Hellmann-Feynman 定理及其推广、被微分本征求解器的 AD 方法、宿主 QuSpin
本身、以及该模型的原始严格解——都不是本题的 oracle。

oracle 按章程 §4 与 candidates.json 的 `gate_policy` 取**最高档 (1)：无需外部参照的精确恒等式**。
本题用两条：

1. **Hellmann-Feynman**：dE_n/dλ = ⟨n|∂H/∂λ|n⟩，对非简并本征态精确；
2. **迹恒等式**：Σ_n dE_n/dh = d(Tr H)/dh = Tr(∂H/∂h) = −Tr(Σ_i σˣ_i) = **0**，精确，且**与
   简并无关**——它是本题正面测量"AD 路径能否穿过精确简并"的工具。

本题**不导入任何外部数值**作为门。

## 3. 参数域、单位与含义

哈密顿量（Pauli 约定，非自旋-1/2 约定）：

    H(h) = −J Σ_{i=0}^{L−1} σᶻ_i σᶻ_{i+1 mod L} − h Σ_{i=0}^{L−1} σˣ_i

| 量 | 符号 | 单位 | 冻结值 / 域 |
|-|-|-|-|
| 链长 | L | 座 | 10（Hilbert 维数 Ns = 1024） |
| 边界 | — | — | **周期**（bond i–(i+1 mod L)，共 L 条） |
| 交换耦合 | J | 能量（以 J 为单位，J ≡ 1） | 1.0 |
| 横场 | h | 同 J | 扫描 {0.2, 0.5, 0.8, 1.0, 1.2, 1.5, 2.0}，临界点在 h/J = 1 |
| 算符约定 | — | — | **Pauli**：`spin_basis_1d` 默认 `pauli=1`，σᶻ = diag(+1,−1)，σˣ = offdiag(1,1)。**不是** S = σ/2 |
| 矩阵 dtype | — | — | `complex128`（与被测包已判分 dtype 路径一致；本构型虚部恒为 0，作为实测事实声明） |
| 微分变量 | h | — | **标量**，1 个参数 |
| 产物 | dE₀/dh | 同 J | = −⟨0| Σ_i σˣ_i |0⟩ |
| 附带产物 | Δ = E₁ − E₀ | 同 J | 每个 h 都报告（HF 的前提） |

**Pauli 约定是实测锁定的，不是读来的。** QuSpin `spin_basis_1d` 默认 `pauli=1`；若误按 S = σ/2
理解，每个耦合都会差因子 2，临界点会落错位置。本题在 G0 中以宿主自身的单座算符矩阵实测复核
该约定（quspin-ad 的 `convention_probe` 已在其 fixture 上实测过同一事实，本题在自己的构型上
独立复核而非引用）。

**为什么 L = 10 而不是更大。** 探针实测：Ns = 1024 时一次稠密对角化约 0.95 s，一次 AD 梯度约
1.0 s；L = 12（Ns = 4096）体量放大约 60 倍，超出"单机秒级"的可行性判据（提取协议 §2 过滤器 ④）。
L = 10 同时保证 h = 0.2 处基态间隙仍**数值可分辨**（见 §6 门 G2）。

**为什么周期边界而不是开边界。** 周期边界是该模型的标准形态，也是**更难**的形态：平移对称性
使激发谱出现大量精确简并，而简并正是 quspin-ad 为本 entry 声明的危险边界。探针实测周期边界下
AD 路径**未**失败（详见 §9(b)），所以本题选择留在难的一侧并把它变成一个门，而不是绕开它。

## 4. 要求的计算与期望产物

对扫描中每个 h，三条臂各自给出 dE₀/dh；附带给出 E₀(h)、Δ(h)。

**三臂定义（章程 §4 加固二）：**

| 臂 | 定义 | 谁提供 |
|-|-|-|
| **A. shadow-AD** | 候选 AD 包对宿主本征值谱的可微重实现，取 E₀ = spectrum[0] 对 h 的反向模导数 | 经 `adapters/` 调用**任意**候选包；首个被测实现 = `quspin-ad` 的 `eigvalsh_spectrum` |
| **B. tuned-FD**（冻结 no-AD 对照） | **宿主值函数** `quspin.operators.hamiltonian(...).eigvalsh()[0]` 对 h 的中心差分，步长**扫描取谷**，扫描数据全量留档 | 本仓 `tools/` 通用 FD 驱动，不经候选包 |
| **C. 解析（Hellmann-Feynman）** | −⟨0| Σ_i σˣ_i |0⟩，其中 \|0⟩ 与 Σσˣ **都由宿主 QuSpin 提供**（`hamiltonian(...).eigh()` 的基态列 + QuSpin 构造的 σˣ_total 稠密矩阵） | QuSpin 本体 |

**对候选底稿的一处刻意偏离，记录如下。** 底稿把臂 C 描述为"可由同一包内另一个 entry
（`groundstate_expt_value`）计算"。本题**不这样做**：若臂 C 由被测包计算，两条臂共享同一个
JAX 本征分解，门就退化成包与自身的比较。臂 C 因此全部走宿主 QuSpin，与被测包**完全独立**。
这条偏离是本先导题对底稿的实质修正。

**期望产物：** 三臂在每个 h 上给出同一个 dE₀/dh；`results/verified/` 快照含三臂全部数字、
每个 h 的 FD 步长扫描全表、每个 h 的间隙、机器指纹与环境 digest。

## 5. 公平合同逐条落实（章程 §4）

| 条款 | 本题如何满足 |
|-|-|
| 同模型 | 三臂共用**同一组**由宿主构造的常数算符矩阵 M = (Σσᶻσᶻ, Σσˣ)，构造一次并缓存；H(h) = −J·M₀ − h·M₁ 对三臂逐位相同 |
| 同参数坐标 | 三臂全部对**标量 h** 求导（臂 A 经 h ↦ θ = (−J, −h) 的链式法则在被微分函数**内部**完成，不在外部换算），臂 B 的差分直接施加在 h 上 |
| 同科学产物 | 三臂产物同为标量 dE₀/dh，同符号约定 |
| 同初值/停止条件/迭代上限 | 三臂都用**稠密**本征分解（LAPACK），无迭代容差、无初值、无迭代上限可分歧。此条**空成立**，如实记录为空成立。（刻意不用 Lanczos/`eigsh`：那会把求解器容差引入公平合同，属另一道题） |
| 同机器成对测量 | 三臂在**同一进程**内对同一个 h 交替执行，≥5 次重复取中位；机器指纹与环境 digest 入快照 |
| 正确性是门，速度只描述 | 见 §6。本题的速度比值**预期对 AD 不利且如实报告**：只有 1 个参数，AD 一次反向传播 vs FD 两次前向求值，AD 无参数数量优势可言（章程 §7：低维、廉价函数 regime 的反例照实测报告） |

## 6. 验收 / 收敛规则

判分次序：G0 前置 → G1 主门 → G2 前提门 → G3 简并穿越门 → 描述性记录。**任一门的数值窗口
来自实测，在本文 append 块中冻结。**

- **G0（前置）** 三项，任一失败则后续门无意义：
  (i) **值一致**：臂 A 的 E₀(h) 与宿主 `eigvalsh()[0]` 在全部扫描 h 上一致；
  (ii) **约定一致**：宿主单座 σᶻ 的对角为 (+1, −1) 而非 (+0.5, −0.5)，σˣ 为 offdiag(1,1)——
       在本题自己的 basis 上实测；
  (iii) **Hermiticity 与虚部**：H(h) 的 Hermiticity 残差，以及本构型下 Im H ≡ 0 的实测值
       （后者是 §9(a) 的 dtype 轴距离的证据，不是缺陷）。
- **G1（主门，精确恒等式）** |臂 A − 臂 C| 在**每个**扫描 h 上。Hellmann-Feynman 对非简并基态
  精确，故门是**机器精度级一致**，不是容差谈判——章程 §4"正确性是 CI 门"在本题取到本批最严
  形态。窗口形式 `atol + rtol`，窗口值来自实测（跨全部 h 的最大偏差 + 记录的余量）。
- **G2（前提门，HF 的适用性）** 每个扫描 h 上的基态间隙 Δ(h) = E₁ − E₀ 必须**严格为正且数值
  可分辨**。门槛来自实测：Δ 与 |E₀| 的比值需高于本机 LAPACK 在该维数上的实测本征值分辨率。
  **把间隙做成门而不是只做报告**，是对候选底稿 risk 条目"the sweep must stay where the gap is
  resolved, and the gap must be reported alongside"的加固：只报告不判分的话，某次扫描滑进
  不可分辨区时不会有人被拦下。
- **G3（精确不变量，简并穿越）** 迹恒等式：Σ_n dE_n/dh 必须为 **0**，因为
  d(Tr H)/dh = Tr(∂H/∂h) = −Tr(Σσˣ) = 0 恒成立。**这条门的价值在于它覆盖整条谱，包括那些
  彼此精确简并的能级**——周期边界的平移对称性使谱中出现大量简并对，而简并正是被测 entry
  声明的危险边界。若 AD 路径在简并处产生 NaN 或伪值，本门失败；臂 A 只取 E₀ 时则看不出来。
  窗口来自实测。
- **D1（描述性，不判分）** 臂 B 在其扫描谷底与臂 C 的偏差，逐 h 一条，附**全量步长扫描表**。
  这是"诚实 FD 基线"的证据（章程 §4 加固一），也是本题对 FD 能力上限的唯一陈述。
- **D2（描述性，不判分）** 自由费米子闭式基态能的交叉核对。**约定映射由实测 settle**：先在
  值层面把闭式与宿主 E₀(h) 比对，只有比对达到数值一致时该闭式才被记录为可用的第四条路，
  否则如实记录为"未达成"并停止使用。**不从记忆或论文转录任何未经本次数值验证的公式**。
- **D3（描述性，不判分）** 物理读数：每座横向磁化 ⟨σˣ⟩/L = −(dE₀/dh)/L 随 h 的曲线，及其在
  h/J = 1 附近的行为。有限 L 下无真正奇异性，故只描述不断言相变位置。

**收敛规则：** 本题**不设收敛准则**——稠密 LAPACK 直接分解，无迭代。有限尺寸效应（L = 10 距
热力学极限的距离）**不在本题范围内**，D3 只作描述不作外推。

## 7. 四元结构化出处

取得次序与 ADBC-BLT2-01 相同的**保管约束下次序倒置**：agent 无 `MATRIXLAB_TOKEN`，P1（WTN 边
队列）未执行，P3/P2 先行，WTN 侧只用本地已物化的候选索引交叉核对，P1 交叉核对留给集成者。

### 7.1 论文（arXiv / DOI）

**每条锚由本 agent 经 Crossref API 逐个复核**（2026-08-16）：

| key | DOI | 标题（Crossref 返回，为准） | 期刊 / 年 | 复核结论 |
|-|-|-|-|-|
| `hf_physa2011` | `10.1016/j.physa.2011.03.015` | Describing the ground state of quantum systems through statistical mechanics | Physica A, 2011 | **一致**（A. M. C. Souza） |
| `hf_gen2010` | `10.1016/j.physleta.2009.12.005` | Generalization of the Hellmann–Feynman theorem | Phys. Lett. A, 2010 | **一致**（Esteve, Falceto, García Canal；仅连字符/短横差异） |
| `adeig2020` | `10.1103/physrevb.101.245139` | Automatic differentiation of dominant eigensolver and its applications in quantum physics | Phys. Rev. B, 2020 | **一致**（Xie, Liu, Wang；arXiv:2001.04121） |
| `quspin2017` | `10.21468/scipostphys.2.1.003` | QuSpin: a Python package for dynamics and exact diagonalisation of quantum many body systems part I**: spin chains** | SciPost Phys., 2017 | **标题补全**：底稿截断了副标题 "part I: spin chains"，非矛盾但不完整（Weinberg & Bukov） |
| `pfeuty1970` | `10.1016/0003-4916(70)90270-8` | The one-dimensional Ising model with a transverse field | Ann. Phys., 1970 | **一致**（Pierre Pfeuty） |

**角色：** `hf_physa2011` 与 `hf_gen2010` 是**定理出处**（Hellmann-Feynman 及其推广）；
`adeig2020` 是**方法出处**（被微分本征求解器在量子物理中的应用）；`quspin2017` 是**宿主出处**；
`pfeuty1970` 是**模型严格解出处**，只服务 D2 的交叉核对，且其公式的约定映射必须由本题实测
settle 后才可使用（见 §6 D2）。**五条锚全部不是本题的 oracle。**

### 7.2 LKM 节点

| 对象 | LKM 节点 ID | 取得方式 |
|-|-|-|
| `hf_physa2011` | `gcn_b5fd2b8cb3cf420e` | 来自 candidates.json / matrix.json |
| `hf_gen2010` | `811817335072489472` | 同上 |
| `adeig2020` | `812601880118034432` | 同上 |
| `quspin2017` | 无节点 ID | 底稿标 `source: lkm` 未附节点 ID |
| `pfeuty1970` | 无节点 ID | 底稿标 `source: web` |

**本 agent 未独立水合 LKM 节点**（无凭据 / 属集成者步骤）。节点 ID 按原样转录并标注
`lkm_node_verified: false`。注意两种 ID 形态并存（`gcn_` 前缀与纯数字），转录时未做归一化。

### 7.3 LCM 软件实体引用

链上软件三个：宿主 QuSpin、被测包 quspin-ad、AD 引擎 JAX。

| 软件 | LCM / WTN-LCM-lite 记录 | 状态 |
|-|-|-|
| **QuSpin** | `MatrixLab:candidates/wtn-lcm-lite-top3000-candidate-index-v1/bundle.json`，record `node:000251`；`identity.canonical_name = "QuSpin"`，`identity.status = "resolved"`；license `BSD-3-Clause`（`status: verified`）；repository `https://github.com/QuSpin/QuSpin`（`status: confirmed`）；documentation `https://quspin.github.io/QuSpin/` | `candidate_state: candidate_unaccepted`，`identity_classification.*: not_computed` — **候选记录，非已接受 LCM subject**，如实标注 |
| **quspin-ad** | 无 LCM 实体 | 本项目内部包，未发布、未注册；`lcm_entity: n/a (internal, unreleased)` |
| **JAX** | 未在本会话中定位 | `lcm_entity: not_located_this_session` |

版本绑定（本题实测环境，非 LCM 记录）：QuSpin 1.0.1 + quspin-extensions 0.1.8 +
parallel-sparse-tools 0.2.5（宿主的编译核不在名为 `quspin` 的发行版里，见其 HOST_VERSIONS.md），
jax/jaxlib 0.11.0 CPU，numpy 2.5.2，scipy 1.18.0，Python 3.12.13。

### 7.4 WTN 边 / 子图 ID

**`n/a`。** 与 ADBC-BLT2-01 同因：本题实例化的软件对是（QuSpin → quspin-ad）与
（quspin-ad → JAX），quspin-ad 是本项目未发布的内部包，**不在 WTN 图中**，故不存在承载本题的
WTN 边。可定位的只是 WTN**节点**绑定：QuSpin = `node:000251`
（`node_record_sha256 b0e43100071bf1799c1964f98361892da6c3afe87792bf44da2fb49d0f0096b2`）——节点不是边。
WTN 边队列查询需 `MATRIXLAB_TOKEN`，属集成者步骤。

**待集成者补做：** 查 WTN 中是否存在以 `node:000251` 为端点、落在我方 env 栈内的边可与本题绑定。

## 8. companion 分类

**`helpful`**（与 `matrix.json` 行 `ADB-QUSPIN-003` 一致，本题不改判）。

按 `classification_rule` 的反事实检验：拿掉 AD，dE₀/dh **照常可得且精确**——Hellmann-Feynman
给出闭式，代价只是一次本征分解加一次期望值。参数只有 1 个，无"代价随参数数目增长"的情形。
因此不是 `essential`。也不是 `not_central`：dE₀/dh 就是横向磁化，有独立物理读数。

**由此本题的定位必须说清：它是标定题，不是效用证明题。** 它被选为先导正是因为门"对真值"。
本包中真正 `essential` 的方向（脉冲整形的逐时间片梯度、无闭式的纠缠熵导数）是另外两道候选题
的事，本题**不代表**它们。

use_case_category：`sensitivity_analysis`。

## 9. branch_distance_from_graded_domain

**字段定义**同 [ADBC-BLT2-01 §9](adbc-blt2-01.md#9-branch_distance_from_graded_domain)：
(a) 与候选包 CI 已判分域的距离，(b) 到最近 branch / 非光滑 / 简并点的距离。

### (a) 与 quspin-ad CI 已判分域的距离 — **刻意非零，且在多条轴上很远**

本题**不复用** quspin-ad 的 `ci/hostfix.py` fixture。

| 轴 | quspin-ad CI fixture | 本题 | 距离 |
|-|-|-|-|
| 链长 / 维数 | L = 4，Ns = 16 | L = 10，Ns = 1024 | **64 倍维数** |
| 微分参数个数 | 16（整个 θ 向量） | **1**（标量 h） | 反向模的优势轴被刻意压到最小 |
| 耦合结构 | 四个通道**刻意非均匀**（避开平移简并） | Jzz、hx **均匀**，hy = hz = 0 | **相反方向** |
| 谱简并 | 刻意 generic 非简并（简并另由 `THETA_DEGENERATE` 单独构造探测） | 平移对称性造成大量精确简并 | **本题坐在 CI 刻意避开的地方** |
| 虚部 | hy ≠ 0 使 H 真复 | Im H ≡ 0（complex128 容器内的实矩阵） | dtype 容器相同，**数值内容轴不同** |
| 边界条件 | 周期（L 条 bond） | 周期（L 条 bond） | 距离 0 |
| 宿主 API / 算符约定 | `spin_basis_1d` + `hamiltonian`，`pauli=1` | **相同** | 距离 0 |
| 被测函数 | `entries/eigvalsh_spectrum/shadow.py:eigvalsh_spectrum` | **同一函数对象** | 距离 0 |

**结论：** 同 API、同约定、同被测函数，但**维数、参数数、耦合结构与简并结构四条轴全部远离
CI 判分点**，且其中简并一条是**朝着 CI 刻意避开的方向**去的。本题因此真正在测"该 shadow 在
它被判分过的域之外还成不成立"。

### (b) 到最近 branch 的距离 — **激发谱上距离为 0，基态上距离 = 实测间隙**

被微分路径上的 branch 是**本征值简并**：排序后的本征值在能级交叉处有拐点，且 AD 引擎对
本征分解的求导规则含 1/(w_i − w_j) 形式的项。

- **基态层面：** 距离 = 每个 h 上实测的间隙 Δ(h)，**逐 h 记录并作为门 G2**。间隙在铁磁相
  （h < J）随 L 指数变小，所以扫描的低 h 端是本题距 branch 最近的地方——这正是候选底稿
  risk 条目指出的张力，本题把它**声明在前**而不是发现在后。
- **激发谱层面：** 距离 = **0**。周期边界的平移对称性使谱中存在**精确**简并对（数量由实测
  记录入快照）。本题因此**坐在已声明的奇点上**，而不是靠近它。
- **对此的处置：** 不绕开，而是把它变成门 G3（迹恒等式覆盖整条谱）。冻结前的探索性探针已在
  L = 8 与 L = 10、周期与开边界四种构型上确认 AD 路径在简并存在时**未**产生 NaN 或伪值；
  该探针是 settle 模型选择的依据，其数字**不作为门的窗口**（窗口由记录级测量给出）。

**推广边界（章程 §7 非声明）：** 本题的简并穿越结论只对**本 entry（`eigvalsh_spectrum`，
只取本征值）**成立。取本征**向量**的路径（如 `groundstate_projector`）在简并子空间内根本没有
良定义的方向导数——quspin-ad 自己实测过：在构造的精确简并点，本征值 Jacobian 有限但无意义
（1e-16 的耦合扰动使其移动 2.0，是其自身量级的两倍）。本题的结论**不得**外推到那里。

## 10. 非声明

- 不声称复现 Pfeuty 1970 或任何论文中的数值；D2 的闭式若被使用，其约定映射由本题实测 settle，
  且只作描述不作门；
- 不声称本题的速度比值可外推到其他 L、其他参数数目或其他硬件；**预期 AD 在本题上不快**，
  如实报告；
- 不声称 AD 路径能穿过一切简并：结论限于只取本征值的路径（见 §9(b) 推广边界）；
- 不声称 L = 10 的结果可外推到热力学极限，不断言相变位置；
- 不声称 LKM 节点 ID 已复核（见 §7.2），不声称 WTN 边存在（见 §7.4）；
- 不声称本题覆盖 quspin-ad 的科学价值：它只覆盖 13 个 entry 中的 1 个。
