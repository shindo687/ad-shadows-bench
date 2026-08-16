# ADBC-BLT2-01 — 能带群速度与曲率，三条路

**问题 ID：** `ADBC-BLT2-01`
**候选底稿：** `MatrixHarness:analysis/adbench-companion-requirements/candidates.json`（`ADBC-BLT2-01`，状态 `draft_not_accepted`）
**治理合同：** [AD-BENCH 章程 v0](../../../MatrixLab/docs/contracts/AD_BENCH_CHARTER_V0.md)
**格式参照：** `../thouless-benchmark/docs/ad-problems/`

**规格状态：** `frozen_v0`（2026-08-16 冻结于任何实现代码之前）。

> **窗口纪律。** 本文冻结的是**门的形式与定窗规则**，不是门的数字。章程 §5 禁止未实测常数进声明，
> 所以每个门的数值窗口在实测后以**带日期的 append 块**补入本文末尾，原判定不改写。
> 冻结前为settle模型选择所做的探索性探针（不是记录级测量）见
> [`evidence/probes/2026-08-16-domain-settling.md`](../../evidence/probes/2026-08-16-domain-settling.md)。

---

## 1. 科学问题

对一条由平滑傅里叶（star-function）插值得到的电子能带 E(k)，把插值式**微分**得到的群速度
v = ∇_k E 与能带曲率 C = ∇_k∇_k E（逆有效质量张量），是否与插值方案自身的闭式一阶、二阶
导数一致？两个导数阶各自成立吗？

这是能带描述符提取的核心量：σ ∝ v ⊗ v τ 里的 v，以及热电筛选里的有效质量张量 m* = C⁻¹，
都直接来自这一步。

## 2. 基准改编声明

**改编自文献，不声称复现论文。** 本题的物理体系是一条**构造的**单能带：简单立方晶格上的
bump-damped 抛物带，由注入的有效质量参数生成，再经宿主自身的最小二乘 star-function 插值。
它不是任何已发表材料的能带结构，本题也不声称复现 BoltzTraP/BoltzTraP2 论文中的任何数值。
文献锚（§7）提供的是**方法出处**——平滑傅里叶插值方案及其闭式导数的来源——不是 oracle。

oracle 按章程 §4 与 candidates.json 的 `gate_policy` 取**最高档**：本题同时具备
(1) 无需外部参照的**精确不变量**（倒格矢平移不变性、曲率张量对称性）与
(2) 宿主**随包发货的解析导数**（`getBands(curvature=True)` 一次调用同时返回 E、v、C）。
不使用任何文献数值作为 oracle。

## 3. 参数域、单位与含义

宿主 BoltzTraP2 内部使用 Hartree 原子单位。

| 量 | 符号 | 单位 | 冻结值 / 域 |
|-|-|-|-|
| 晶格常数 | a | Å（转 bohr 经 `BoltzTraP2.units.Angstrom`） | 4.2 |
| 晶格 | — | — | 简单立方，单原子 `ase.Atoms("Si", cell=a·I, pbc=True)` |
| k 网格 | NK³ | — | 10×10×10，经 spglib 约化到不可约点 |
| 注入有效质量 | m₀ | 电子质量 mₑ | 0.7 |
| 带偏置 | — | Ha | 0.5 |
| 插值因子 | FACTOR | — | 4 |
| 随机种子 | SEED | — | 20260816 |
| 评估点 | k | bohr⁻¹（**笛卡尔**） | 4 个内点，分数坐标由 `default_rng(SEED)` 在 [0.08, 0.35]³ 均匀抽取后左乘 `rlattvec` |
| 能量 | E | Ha | — |
| 群速度 | v | Ha·bohr | — |
| 曲率 | C | Ha·bohr² | — |
| 有效质量张量 | m\* = C⁻¹ | mₑ | 描述性输出，非门 |

**微分变量是笛卡尔 k，不是我们的选择。** 一旦以宿主解析导数为 oracle，微分变量由宿主固定。
该结论是 blt2-ad 在 `MatrixHarness:analysis/adpkg-blt2-entry-inventory/convention-probe.json`
中对五个候选约定交叉实测得到的（+dE/dk_cartesian 落在 FD 底噪，亚军差 8.6e7 倍）；本题**沿用
该约定并在自己的 fixture 上独立复核**（见 §6 门 G0），不从源码读取。

**评估点刻意远离 Γ。** 群速度在 Γ 因对称性为零，坐在对称点上的探针会报出一个什么也不说明的
零梯度。

## 4. 要求的计算与期望产物

对每个评估点 k，三条臂各自给出：

1. **一阶产物** v(k) ∈ ℝ³ = ∇_k E
2. **二阶产物** C(k) ∈ ℝ³ˣ³ = ∇_k∇_k E
3. 附带 E(k) ∈ ℝ（值一致性前置）

**三臂定义（章程 §4 加固二）：**

| 臂 | 定义 | 谁提供 |
|-|-|-|
| **A. shadow-AD** | 候选 AD 包对宿主 E(k) 的可微重实现，取 AD 一阶与二阶导 | 经 `adapters/` 调用**任意**候选包；首个被测实现 = `blt2-ad` |
| **B. tuned-FD**（冻结 no-AD 对照） | **宿主值函数** `fite.getBands(...)[0]` 的中心差分：一阶用中心一阶差分，二阶用中心二阶差分（对角）与四点交叉差分（非对角）。步长**逐阶逐题扫描取谷**，扫描数据全量留档 | 本仓 `tools/` 通用 FD 驱动，不经候选包 |
| **C. 宿主解析** | `fite.getBands(kp, equivalences, lattvec, coeffs, curvature=True)` 的返回元素 1（解析速度）与 2（解析曲率） | BoltzTraP2 本体 |

**冻结的 no-AD 对照就是臂 B，且只是臂 B。** 另一种无 AD 路径——对宿主**解析速度**做一阶差分
得到曲率——**不作为对照臂**，因为它依赖宿主恰好发货了一阶解析导数，不能推广到不发货的宿主。
它作为**描述性仪器对比**记录（blt2-ad 实测两种仪器底噪相差 6121 倍），不参与判分。

**期望产物：** 三条臂在两个导数阶上给出同一个 v 与 C；`results/verified/` 快照含三臂全部数字、
FD 步长扫描全表、机器指纹与环境 digest。

## 5. 公平合同逐条落实（章程 §4）

| 条款 | 本题如何满足 |
|-|-|
| 同模型 | 三臂共用**同一个** fixture 实例（同一次最小二乘拟合产出的 `coeffs`），由 `src/ad_shadows_bench/blt2_fixture.py` 构建一次并缓存。不是"等价的"，是同一份数组 |
| 同参数坐标 | 三臂全部对**笛卡尔 k** 求导；臂 B 的差分在笛卡尔 k 上施加；宿主接口要分数坐标，转换在被测函数之外完成 |
| 同科学产物 | 三臂产物同为 (v, C)，形状与轴序相同 |
| 同初值/停止条件/迭代上限 | 本题无迭代求解器：三臂都是直接求值，无停止条件可分歧。此条**空成立**，并如实记录为空成立而非满足 |
| 同机器成对测量 | 三臂在**同一进程**内交替执行，≥5 次重复取中位；机器指纹与环境 digest 入快照 |
| 正确性是门，速度只描述 | 见 §6；速度比值只报告，不计分。本题的速度比值**尤其接近无意义**：宿主解析导数是免费的，且被测的两条路一条在 JAX 一条在 Python 循环外的编译核里 |

## 6. 验收 / 收敛规则

判分次序：G0 前置 → G1/G2 主门 → G3/G4 不变量门 → 描述性记录。**任一门的数值窗口来自实测，
在本文 append 块中冻结。**

- **G0（前置，约定复核）** 宿主解析速度确实等于 +dE/dk_cartesian：在本题自己的 fixture 上，
  把宿主解析速度与宿主值函数的中心差分比对，并确认分数坐标候选**决定性地更差**（证明评估点
  能区分约定，而不是坐在两者恰好一致的地方）。窗口 = 实测 FD 底噪。
- **G1（主门，一阶）** 臂 A 的 v 与臂 C 的 v 逐分量一致。**这是"对真值"的门**：oracle 是宿主
  随包发货的解析导数，门里没有有限差分，因而没有步长、没有截断底噪。窗口形式 `atol + rtol`
  （章程与 blt2-ad 检查表第 5 条：本项目跨包实测的量级轴要求绝对窗口单用是范畴错误）。
- **G2（主门，二阶）** 臂 A 的 C 与臂 C 的 C 逐分量一致。同为无 FD 的门。窗口**独立声明，
  不从 G1 继承**——二阶量的尺度与 AD 路径深度都与一阶不同。
- **G3（精确不变量，无需外部参照）** 倒格矢平移不变性：对任意倒格矢 G，
  E(k+G) = E(k)、v(k+G) = v(k)、C(k+G) = C(k)。star-function 插值式按构造周期，故这是
  **精确恒等式**，`gate_policy` 的第 (1) 档。**三条臂各自受此门约束**（臂 B 也要过，其残差
  由 FD 底噪而非周期性破坏支配——这一区分要在快照里说清）。
- **G4（精确不变量）** 曲率张量对称：C = Cᵀ。臂 A 与臂 C 各自受门。
- **D1（描述性，不判分）** 臂 B 在其扫描谷底与臂 C 的偏差，一阶与二阶各一，附全量步长扫描表。
  这是"诚实 FD 基线"的证据，也是本题对 FD 能力上限的唯一陈述。
- **D2（描述性，不判分）** 仪器对比：对宿主解析速度做一阶差分 vs 对宿主值做二阶差分，两者
  各自的最优底噪与比值。
- **D3（描述性，不判分）** 有效质量张量 m\* = C⁻¹ 在近 Γ 点的本征值，与**注入**的 m₀ = 0.7 比较。
  **刻意不设为门**：该残差由插值误差（有限网格 + bump 阻尼）支配，不由微分正确性支配，
  把它设成门会用一个测插值质量的数字去判微分的对错。构造 oracle（注入参数）优于文献数值，
  故本题**不引用任何文献有效质量**。

**收敛规则：** 本题无迭代过程，不设收敛准则；网格/插值因子的收敛性**不在本题范围内**，
D3 的偏差即其代价的如实记录。

## 7. 四元结构化出处

按[提取协议 v0](../../../MatrixLab/docs/guides/EXTRACTION_PROTOCOL_V0.md) §1 的身份连接键要求，
四元齐备则三产品回流可闭环。本题的实际取得次序是**保管约束下的次序倒置**：agent 无
`MATRIXLAB_TOKEN`，故 P1（WTN 边队列）未执行，改由 P3/P2 先行，WTN 侧只用本地已物化的候选索引
交叉核对——**记录如下，P1 交叉核对留给集成者**。

### 7.1 论文（arXiv / DOI）

**每条锚由本 agent 经 Crossref API 逐个复核**（2026-08-16）。candidates.json 与 matrix.json 中
有两条标题与 Crossref 返回**实质不符**，此处用 Crossref 返回的标题为准并标出更正：

| key | DOI | 标题（Crossref 返回，为准） | 期刊 / 年 | 复核结论 |
|-|-|-|-|-|
| `boltztrap2006` | `10.1016/j.cpc.2006.03.007` | BoltzTraP. A code for calculating band-structure dependent quantities | Comput. Phys. Commun., 2006 | **一致**（Madsen & Singh） |
| `boltztrap2_2018` | `10.1016/j.cpc.2018.05.010` | BoltzTraP2, a program for interpolating band structures and calculating semi-classical transport coefficients | Comput. Phys. Commun., 2018 | **一致**（Madsen, Carrete, Verstraete） |
| `adplanewave2025` | `10.1038/s41524-025-01880-3` | Algorithmic differentiation for plane-wave DFT: materials design, error control and **learning model parameters** | npj Comput. Mater., 2025 | **标题更正**：底稿作 "learning models"，实为 "learning model parameters"（Schmitz, Ploumhans, Herbst；arXiv:2509.07785） |
| `dosmass2022` | `10.1002/adfm.202203852` | Approach to Determine the Density-of-States Effective Mass with Carrier Concentration-Dependent **Seebeck Coefficient** | Adv. Funct. Mater., 2022 | **标题更正**：底稿作 "…Measurements"，实为 "…Seebeck Coefficient" |

`dosmass2022` 在本题中**降级为背景引用**：它是 DOS 有效质量测定方法的文献锚，而本题的 m\*
交叉核对（D3）用的是**注入参数**构造 oracle，不引用其任何数值。

**角色：** `boltztrap2006` 与 `boltztrap2_2018` 是**方法出处**（平滑傅里叶插值及其闭式导数）；
`adplanewave2025` 是**动机出处**（电子结构计算中的算法微分）；两者都不是本题的 oracle。

### 7.2 LKM 节点

| 对象 | LKM 节点 ID | 取得方式 |
|-|-|-|
| `boltztrap2_2018` | `813033196668059649` | 来自 candidates.json / matrix.json，源自 companion 盘点会话的 LKM 检索 |
| 其余三锚 | 无 LKM 节点 ID | 底稿只标 `source: lkm` 未附节点 ID |

**本 agent 未独立水合 LKM 节点**（无凭据 / 属集成者步骤）。节点 ID 按原样转录并如实标注其
未复核状态：`lkm_node_verified: false`。

### 7.3 LCM 软件实体引用

链上软件三个：宿主 BoltzTraP2、被测包 blt2-ad、AD 引擎 JAX。

| 软件 | LCM / WTN-LCM-lite 记录 | 状态 |
|-|-|-|
| **BoltzTraP2** | `MatrixLab:candidates/wtn-lcm-lite-top3000-candidate-index-v1/bundle.json`，record `node:000021`；`identity.canonical_name = "BoltzTraP2"`，`identity.status = "resolved"`；license `GNU General Public License v3.0 only`（`status: verified`）；repository `https://gitlab.com/sousaw/BoltzTraP2`（`status: confirmed`） | `candidate_state: candidate_unaccepted`，`identity_classification.*: not_computed` — **候选记录，非已接受 LCM subject**，如实标注 |
| **blt2-ad** | 无 LCM 实体 | 本项目内部包，未发布、未注册；`lcm_entity: n/a (internal, unreleased)` |
| **JAX** | 未在本会话中定位 | `lcm_entity: not_located_this_session` |

版本绑定（本题实测环境，非 LCM 记录）：BoltzTraP2 26.3.1，jax/jaxlib 0.11.0 CPU，
numpy 2.5.2，scipy 1.18.0，spglib 2.7.0，ase 3.29.0，Python 3.12.8。

### 7.4 WTN 边 / 子图 ID

**`n/a`。** 理由如实记录，不是"没查到"：

- 本题实例化的软件对是（BoltzTraP2 → blt2-ad）与（blt2-ad → JAX）。blt2-ad 是本项目未发布的
  内部包，**不在 WTN 图中**，因此不存在承载本题的 WTN 边；
- 可定位的只是 WTN**节点**绑定：BoltzTraP2 = `node:000021`
  （`wtn_commit c1a89631ac7ed645ac07e4a7bc7eba5920995d42`，
  `node_record_sha256 5b467c7c3bb213676348db8ab466cf59314570c7981d1f24e95492f6281e7773`）——
  节点不是边；
- WTN 边队列查询需 `MATRIXLAB_TOKEN`，按提取协议 §1 属集成者步骤，本 agent 不碰。

**待集成者补做：** P1 交叉核对——查 WTN 中是否存在以 `node:000021` 为端点、落在我方 env 栈内
的边可与本题绑定；若有，本题可作为该边的执行担保升级素材（提取协议 §4 产品之三）。

## 8. companion 分类

**`helpful`**（与 `MatrixHarness:analysis/adbench-companion-requirements/matrix.json` 行
`ADB-BLT2-005` / `ADB-BLT2-006` 一致，本题不改判）。

按 matrix.json 的 `classification_rule`（反事实检验：拿掉 AD 科学会怎样）：拿掉 AD，本题的两个
导数**照常可得**——宿主 `getBands(curvature=True)` 一次调用就发货了解析一阶与二阶导。AD 在这里
改善的是工作量、稳健性与可组合性，**不改变可行性**，因此不是 `essential`；它也不是
`not_central`，因为 v 与 C 本身是有独立科学读数的物理量（输运积分与有效质量），不是纯数值原语。

**由此本题的定位必须说清：它是标定题，不是效用证明题。** 它被选为先导，正是因为门"对真值"——
在验证被测包的同时验证整条测量管线。任何"AD 在本题上有用"的读法都是误读。

use_case_category：`sensitivity_analysis`。

## 9. branch_distance_from_graded_domain

**字段定义（本仓在此冻结其含义）：** 两部分。
(a) 本题评估构型与**候选包 CI 已判分域**（其 fixture 与评分点）的距离，逐轴陈述；
(b) 评估点到被微分路径上**最近的 branch / 非光滑 / 简并点**的距离。
两者都要写：与已判分点重合的基准题什么也没多测，跨过已声明 branch 的基准题测的是包从未声称的东西。

### (a) 与 blt2-ad CI 已判分域的距离 — **刻意非零**

本题**不复用** blt2-ad 的 `fixture.py`。理由是章程 §1：AD-BENCH 以 CI 质量门为前提而不重复它；
坐在同一个 fixture 的同一批 k 点上，本题就退化成 CI 的第二次运行。

| 轴 | blt2-ad CI fixture | 本题 | 距离 |
|-|-|-|-|
| 晶格常数 | 5.0 Å | 4.2 Å | 不同实例 |
| k 网格 | 8³ | 10³ | 不同实例 |
| 插值因子 | 5 | 4 | 不同实例 |
| 注入有效质量 | 1.0 mₑ | 0.7 mₑ | 不同实例 |
| star 成员总数 | 8385（CI 中作为 declared fact 判分） | 由本题 fixture 实测，入快照 | 不同实例 |
| 评估 k 点 | `fixture.k_cartesian(4)` | 本仓自己的 RNG 流，分数域相同 | 不同抽样 |
| 宿主 API / 约定 / dtype 路径 | `fite.getBands`，笛卡尔 k，float64 裸数组 | **相同** | 距离 0 |
| 被测函数 | `entries/getbands_energy/shadow.py:band_energy` | **同一函数对象** | 距离 0 |

**结论：** 同 API、同约定、同 dtype 路径，**不同 fixture 实例与不同评估点**。本题因此测的是
"该 shadow 在 CI 之外的一个构型上是否仍对"，而不是 CI 结论的复述。

### (b) 到最近 branch 的距离 — **不存在 branch**

被微分路径 `E(k) = Σ_n [Re(c_n) cos(R_n·k) − Im(c_n) sin(R_n·k)]` 在微分变量 k 上是**有限
傅里叶和**：没有绝对值、没有排序、没有截断、没有 mask。star 结构与系数 `c_n` 是相对 k 的
常数，宿主源码里的所有分支都落在被微分路径之外。

因此 `branch_distance_from_graded_domain.(b) = not_applicable — 微分变量上无 branch 存在`。
该判断**在本题自己的 fixture 上由 G3（倒格矢平移不变性精确成立）与 G4（曲率对称性精确成立）
两个门实测支撑**，不只是引用 matrix.json 的 `validity_boundary_and_measured_hazard`。

**推广边界（章程 §7 非声明）：** 正因为无 branch，本题的结论**不得**外推到有 branch 的 entry。
候选底稿的 risk 条目在此原样生效。

## 10. 非声明

- 不声称复现 BoltzTraP/BoltzTraP2 论文的任何数值；
- 不声称本题的速度比值可外推到其他硬件、其他能带规模或其他 fixture；
- 不声称 AD 在本题上优于 FD 或优于宿主解析导数——宿主解析导数是免费的，本题的存在理由是标定；
- 不声称 LKM 节点 ID 已复核（见 §7.2），不声称 WTN 边存在（见 §7.4）；
- 不声称本题覆盖 blt2-ad 的科学价值：它只覆盖 8 个 entry 中的 1 个的一条路径。

---

## Append 2026-08-16 — 门窗口冻结（实测）

本块按前言的**窗口纪律**补入：上文冻结的是门的形式，此处补入其数值窗口。**原判定一字不改。**

**记录级测量：** [`results/verified/2026-08-16-adbc-blt2-01.json`](../../results/verified/2026-08-16-adbc-blt2-01.json)
（快照只增不改）。驱动 `tools/run_adbc_blt2_01.py`，两趟：`--measure` 趟只报测量不判分，
窗口由该趟填入驱动与本块，第二趟才判分。

**测量环境：** AMD Ryzen 7 8845H，Linux 6.18.33.2-microsoft-standard-WSL2，Python 3.12.8，
BoltzTraP2 26.3.1，jax/jaxlib 0.11.0（CPU，x64 已开），numpy 2.5.2，scipy 1.18.0，
spglib 2.7.0，ase 3.29.0；env digest `sha256:7e609c1dc9171bb3…`（33 个发行版全表在快照内）。
本仓工作树在测量时为 `bebc514f70f8-dirty`（本次实现尚未提交，按实标注而非粉饰）。

**快照怎么指回本文。** 每次 append 都会改整文件哈希，而 append 里装的正是这一趟测出来的窗口——
整文件哈希会自我追逐。故快照记两个：`spec.sha256_whole_file_at_grading`（当时磁盘上那一版）与
`spec.frozen_body_sha256`（**第一个 append 块以上**的部分，即实现存在之前就冻结的那份判定）。
**连接键用后者**，它跨一切后续 append 稳定。

**本题 fixture 实测规模（§9(a) 距离表的证据）：** 不可约 k 点 56，等价类 325，
**star 成员总数 10827**（对照 blt2-ad CI fixture 的 8385——不同实例，非复述）。

### 窗口

窗口一律取 `atol + rtol·scale` 形式。**G4 原本写成单一绝对窗口 1e-16，被 `--measure` 趟以实测
1.33e-15 否掉**，改为 atol+rtol——这正是本项目跨包检查表第 5 条（绝对窗口单用是量级轴上的
范畴错误）在本题上自己撞出来的，如实记录而非事后描述成设计。

| 门 | 窗口 | 允许值 | 实测最坏 | 余量 | 判定 |
|-|-|-|-|-|-|
| **G0** 约定复核 | 判别比 ≥ 1e4 | 1.0e4 | **1.379e8** | 1.4e4× | **过** |
| **G1** 一阶 | `1e-15 + 1e-13·\|v\|` | 4.160e-14 | **5.218e-15** | 8× | **过** |
| **G2** 二阶 | `1e-14 + 1e-13·\|C\|` | 3.048e-13 | **1.310e-14** | 23× | **过** |
| **G3** 平移不变（臂 A/C） | `1e-13 + 1e-12·\|C\|` | 3.048e-12 | **1.221e-14** | 250× | **过** |
| **G4** 曲率对称（臂 A/C） | `1e-16 + 1e-14·\|C\|` | 2.958e-14 | **1.332e-15** | 22× | **过** |

scale 取全评估点最大值：`\|v\| = 4.060e-01`，`\|C\| = 2.948e+00`（Ha·bohr / Ha·bohr²）。
G2 的窗口**独立于 G1 声明**，未继承。

**G0 判别比的读法。** 笛卡尔读法调谷底噪 3.461e-10，分数读法调谷底噪 8.093e-02，比值 1.379e8——
**两侧都做了步长扫描**，所以这是两个调优底噪之比，不是调优数对未调优数。评估点确实能区分约定。

**G3 臂 B 单列。** 臂 B 也受此门约束，其残差 **2.220e-06**（一阶 5.55e-11、二阶 1.11e-08 量级），
由 FD 底噪支配而非周期性破坏——两种读数分列，不并成一个判定。

**值前置。** 臂 A 与宿主 E(k) 偏差 4.441e-16（1 ulp 量级）。

### 描述性记录（不判分）

- **D1 诚实 FD 基线**：oracle 调谷后，一阶最坏 **3.461e-10**，二阶最坏 **3.040e-06**。
  谷底步长一阶四点**一致为 1e-6**，二阶**逐点不同**（1e-4 / 1e-5 / 1e-4 / 1e-5）——同一道题内
  换个导数阶、换个评估点谷底就搬家，这正是章程 §4 加固一禁止全局固定步长的实证。
  **四个评估点的两个扫描全部 `minimum_is_interior = true`**——扫描真的括住了谷，不是落在
  网格边缘。每趟另记不看 oracle 的 self-tuned 步长（一阶逐点 1e-5 / 1e-5 / 1e-6 / 1e-6，
  误差 8.563e-10 / 8.865e-10 / 2.900e-10 / 1.123e-10），与 oracle 调谷分开报告。
  全量扫描表在快照。
- **D2 仪器对比**：对宿主**解析速度**做一阶差分的底噪，比对宿主**值**做二阶差分好
  **1.98e3–7.93e3 倍**（逐点 7933 / 1982 / 6469 / 4991）。同量级复现了 blt2-ad 在其自己
  fixture 上实测的 6121 倍。该仪器**不作为对照臂**：它要求宿主恰好发货一阶解析导数。
- **D3 有效质量**（近 Γ，分数坐标 (0.02,0.02,0.02)）：m\* 本征值 0.6315 / 0.6479 / 0.6479，
  Γ 点 0.6301（三重简并）。**注入** m₀ = 0.7，偏离 ~7–10%。臂 A 与臂 C 的 m\* 一致到 1e-15，
  即该偏离全部来自插值误差（有限网格 + bump 阻尼），与微分正确性无关——这正是它**不设为门**
  的理由，实测支持了冻结时的判断。
- **候选包路由交叉核对**（非门，非规格 D 项）：用包的另一个 entry（对其闭式速度取雅可比）
  拿二阶，与主路由偏差 **1.554e-15**。两条路由不打架。

### 速度（只描述，不计分）

| 臂 | 中位（7 次重复，同进程交替） | 对臂 C 之比 |
|-|-|-|
| A. shadow-AD | 49.60 ms | 2.65× |
| B. tuned-FD | 277.55 ms | 14.82× |
| C. 宿主解析 | 18.73 ms | 1.00× |

以冻结快照为准；计时区间实测负载 1.66（16 逻辑核），无其它基准进程争用。

**这一栏的返工与漂移全部记在这里。** 首次判分趟两题被**并发**启动（两个宿主两个环境各一个
重进程），实测把臂 A/C 之比从 2.25 抬到 2.37、臂 B/C 从 14.39 抬到 16.42；故判分趟改为按序重跑，
且**负载采样此后进入每份快照**——"当时没别的在跑"这句话从此是测量而非断言。此后**三趟同样按序、
同样无争用**的重跑给出臂 A/C = **2.25 / 2.53 / 2.65**、臂 B/C = **14.39 / 14.86 / 14.82**，
即一个约 15% 的运行间散布，且与实测负载（1.16 / 0.45 / 1.66）并不单调对应。

**而这几趟的全部正确性数字逐位相同**（G1 恒为 5.218048e-15，G2 恒为 1.310063e-14，……）。
这个对照就是章程 §4"速度只描述不计分"的实证：判分量在本管线上是确定性的，速度量不是。
任何把这些比值当门的读法都被这一对数字直接否掉。

工作负载三臂同一：4 个冻结评估点上的 (v, C)。**本比值近乎无意义**（§5 已声明）：宿主解析导数
是免费的。按[构建题合同](../../../MatrixLab/docs/contracts/AD_PACKAGE_CONSTRUCTION_TASK_V0.md)
§4a 三档，本题**无参数量轴**（微分变量固定为 3 个），故无可计分标度指数；常数因子只描述。
