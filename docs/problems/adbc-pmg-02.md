# ADBC-PMG-02 — 弹性性质梯度链的真实终点

**问题 ID：** `ADBC-PMG-02`
**候选底稿：** `MatrixHarness:analysis/adbench-companion-requirements/candidates.json`（`ADBC-PMG-02`，状态 `draft_not_accepted`）
**治理合同：** [AD-BENCH 章程 v0](../../../MatrixLab/docs/contracts/AD_BENCH_CHARTER_V0.md)
**格式参照：** `docs/problems/adbc-blt2-01.md`、`docs/problems/adbc-quspin-01.md`

**规格状态：** `frozen_v0`（2026-08-16 冻结于任何实现代码之前）。

> **窗口纪律。** 本文冻结的是**门的形式与定窗规则**，不是门的数字。章程 §5 禁止未实测常数进声明，
> 所以每个门的数值窗口在实测后以**带日期的 append 块**补入本文末尾，原判定不改写。
> 冻结前为 settle 构型选择（各向异性程度、对称化约定、上游截断源）所做的探索性探针**不是记录级
> 测量**，其结论以"探针实测"字样标出。

---

## 1. 科学问题

对 Voigt-Reuss-Hill 体模量与剪切模量、通用各向异性指数 A^U、以及杨氏模量，梯度能沿链条**往回
传多远**，才会撞上当初生成弹性张量 C 的那一步——一个跨应变的有限差分/多项式拟合？

这不是一道"AD 赢了多少"的题。它被选中是因为它的答案是一个**边界**：AD 在 C 之下每一步都精确到
机器精度，而 C 本身是有限差分产物，其相对误差比下游 AD 的精度高十几个数量级。把这条边界诚实地
测出来并写下来，比一个好看的速度比值有用——章程 §7 的非声明条款正是为此留的位置。

## 2. 基准改编声明

**改编自文献，不声称复现论文。** 本题的弹性张量是**构造的**：一个层状类基底（面内刚、面外软、
一条大剪切）加上冻结种子抽取的对称扰动。它不是任何已发表材料的弹性常数，本题也**不引用任何
弹性数据库的数值作为 oracle**。第二个测试张量是**精确各向同性**的构造张量（由 λ, μ 两参数生成），
用于 §6 的 G4。文献锚（§7）提供的是**定义与工作流出处**——A^U 的定义、Voigt-Reuss-Hill 平均的
多晶弹性背景、大规模筛选工作流——都不是本题的 oracle。

oracle 按章程 §4 与 candidates.json 的 `gate_policy` 取**最高两档**：
1. **无需外部参照的精确恒等式**：
   - k_voigt 与 g_voigt **精确线性于 C**，其 Jacobian 是一个闭式已知的常数矩阵（无推导风险）；
   - **Euler 齐次性**：k_*, g_*, y_mod 对 C 是一次齐次，故 Σ_ij C_ij ∂f/∂C_ij = f 精确成立；
     A^U 是比值之和，对 C **零次齐次**，故 Σ_ij C_ij ∂A^U/∂C_ij = 0 精确成立；
   - **夹逼**：Reuss ≤ Hill ≤ Voigt，A^U ≥ 0，且在精确各向同性张量上 A^U = 0。
2. **构造 oracle**：本仓自行推导并转录的闭式 Jacobian（经矩阵求逆微分恒等式 dS = −S dC S），
   作为第三条**理论臂**——见 §4 的臂 C 与其"先验证再当 oracle"的纪律。

**宿主不发货任何导数。** 这是本题与 ADBC-PMG-01、ADBC-BLT2-01 的实质区别，必须在结论里说清：
章程 §4 加固二的"宿主自带解析导数（有则比）"在本题的答案是**没有**，第三条臂是理论臂而非宿主臂。

## 3. 参数域、单位与含义

| 量 | 符号 | 单位 | 冻结值 / 域 |
|-|-|-|-|
| Voigt 刚度矩阵（主构型） | C | GPa | `C_ANISO = C_BASE + ½(P + Pᵀ)`，见下 |
| 层状类基底 | C_BASE | GPa | 对角块 (430, 430, 118)，面内耦合 120，面外耦合 55，剪切 (38, 38, 155) |
| 扰动 | P | GPa | `default_rng(SEED).normal(size=(6,6)) * 3.0`，随后对称化 |
| 各向同性构型 | C_ISO | GPa | 由 (λ, μ) = (60, 45) 生成：C11=C22=C33=λ+2μ，C12=C13=C23=λ，C44=C55=C66=μ |
| 随机种子 | SEED | — | 20260816 |
| 微分变量 | C_ij | GPa | **36 个非约束分量**（见下"对称化约定"） |
| 判分量 | — | — | k_voigt, k_reuss, k_vrh, g_voigt, g_reuss, g_vrh, y_mod, A^U, S = C⁻¹ |
| 单位例外 | y_mod | **Pa** | 宿主对**这一个**性质返回 SI 帕斯卡（源码里写死的 `9.0e9`），其余返回 GPa |
| 无量纲 | A^U | — | 5·g_V/g_R + k_V/k_R − 6 |

**对称化约定是实测锁定的，不是读来的。** 一个刚度张量物理上必须对称，因此"对 C_ij 单独求偏导"
是否有意义，取决于宿主是否会把非对称输入悄悄对称化。被测包自己的 CI 测试文件里写着
"pymatgen 的 `from_voigt` 会悄悄对称化"，**探针实测的结果与这句话相反**：喂一个 C[0,3] ≠ C[3,0]
的矩阵，`ElasticTensor.from_voigt(C).voigt` 原样保留两个不同的元素，且 k_reuss 与直接对
非对称矩阵求逆的结果逐位相同。本题据此把微分变量冻结为**36 个非约束分量**（与被测包 shadow 的
签名、与 CI 已判分的变量一致），三条臂全部采用同一约定；G0(ii) 在本题自己的构型上把这件事重测
成记录级测量。**该矛盾作为管线暴露的问题上报，不在本题内改被测包的任何文件。**

**梯度并非逐量对称，这是实测事实而非缺陷。** 探针实测：k_voigt / k_reuss / k_vrh 的梯度矩阵对称
（残差 ≤ 2.8e-17），而 g_vrh 与 y_mod 的梯度**明显不对称**（4.3e-2 与 9.1e7）。原因是 g_voigt 与
g_reuss 用到 `triu`，对 (i,j) 与 (j,i) 不对称。这不是错误：非约束偏导本来就可以不对称，其对称化
投影才是"沿对称扰动方向的导数"。本题**判非约束偏导**（三臂同约定），并把对称化投影作为描述性
记录（D3）报出。

**为什么各向异性要拉到 CI 构型的近百倍。** 被测包 CI 的张量 A^U = 0.0358，几乎各向同性；本题的
A^U 由实测入档（探针值 ~3.43）。A^U 是比值之差，近各向同性处它由灾难性相消支配，梯度的量级关系
与远离该点时完全不同。坐在 CI 的近各向同性点上，本题就退化成 CI 的第二次运行。

## 4. 要求的计算与期望产物

对主构型 C_ANISO，三条臂各自给出 9 个量的值与（除 S 外的）8 个 6×6 Jacobian；对 C_ISO，
给出 G4 需要的值与梯度。

**三臂定义（章程 §4 加固二）：**

| 臂 | 定义 | 谁提供 |
|-|-|-|
| **A. shadow-AD** | 候选 AD 包对宿主弹性性质的可微重实现，取反向模 Jacobian ∂f/∂C | 经 `adapters/` 调用**任意**候选包；首个被测实现 = `pmg-ad` 的 elastic 系列 entry |
| **B. tuned-FD**（冻结 no-AD 对照） | **宿主性质函数** `ElasticTensor.from_voigt(C).<prop>` 对 36 个分量逐个中心差分，步长**逐量扫描取谷**，扫描数据全量留档 | 本仓 `tools/` 通用 FD 驱动，不经候选包 |
| **C. 理论解析**（**不是宿主臂**） | 本仓自行推导并转录的闭式 Jacobian：k_voigt/g_voigt 为常数矩阵；Reuss 分支经 dS = −S dC S 与链式法则 | `src/ad_shadows_bench/pmg_fixture.py`，与被测包完全独立 |

**臂 C 的"先验证再当 oracle"纪律。** 闭式一旦转录错，G2 就会把一个转录错误判成被测包的错误。
因此臂 C 必须**先在臂 B 的层面上被验证**：每个量的闭式 Jacobian 与臂 B 的调谷 FD 值比对，达到
FD 底噪量级才准被 G2 用作 oracle；**未达成则该量的 G2 降级为描述性记录并如实标注**。这条纪律
照搬 ADBC-QUSPIN-01 §6 D2 的"约定映射由实测 settle"模式，此处把它提升到臂的层级。

**对候选底稿的一处修正，记录如下。** 底稿把本题写成"两臂，并报告解析臂的缺席"。本题**改为三臂**：
宿主臂确实缺席（如实报告），但闭式导数是存在且可独立转录的，把它做成理论臂使主门有一个不含
有限差分的 oracle——否则本题最严的门就只能是 FD，而 FD 底噪会把 AD 的精度上限盖住十个数量级。
缺席的是**宿主臂**，不是解析臂，这两件事在结论里必须分开说。

**期望产物：** 三臂在每个量上给出同一个 Jacobian；`results/verified/` 快照含三臂全部数字、
逐量 FD 步长扫描全表、上游边界测量、机器指纹与环境 digest。

## 5. 公平合同逐条落实（章程 §4）

| 条款 | 本题如何满足 |
|-|-|
| 同模型 | 三臂共用**同一个** C 数组（同一次构造的 float64 缓存），不是"等价的"，是同一份数组 |
| 同参数坐标 | 三臂全部对**36 个非约束 Voigt 分量**求导；臂 B 的差分逐分量施加，不做对称化配对（否则它测的是另一个导数，见 §3） |
| 同科学产物 | 三臂产物同为逐量的 (6,6) Jacobian，同轴序、同单位（y_mod 的 Pa 例外在三臂上一致） |
| 同初值/停止条件/迭代上限 | 本题无迭代求解器：三臂都是直接求值。此条**空成立**，如实记录为空成立而非满足 |
| 同机器成对测量 | 三臂在**同一进程**内交替执行，≥5 次重复取中位；机器指纹、环境 digest 与实测负载入快照 |
| 正确性是门，速度只描述 | 见 §6。本题的工作量是纯 6×6 线性代数，微秒级；速度比值**几乎必然被 JAX 的每次调用开销支配**，如实报告并明说该比值不衡量算法 |

## 6. 验收 / 收敛规则

判分次序：G0 前置 → G1/G2 主门 → G3/G4 不变量门 → 描述性记录。**任一门的数值窗口来自实测，
在本文 append 块中冻结。**

- **G0（前置）** 三项，任一失败则后续门无意义：
  (i) **值一致**：臂 A 的 9 个量与宿主 `ElasticTensor` 的对应属性一致。**逐量独立窗口**——
      y_mod 是 Pa 而 S 是 1/GPa，同一个绝对窗口跨这两者是范畴错误；
  (ii) **对称化约定复核**：在本题自己的构型上实测 `from_voigt` 对非对称输入**不做对称化**
      （逐元素原样保留），从而三臂的 36 分量非约束偏导是同一个数学对象。**门是精确相等。**
      同时记录被测包 CI 测试文件中与此相反的注释，作为管线暴露的问题；
  (iii) **域事实**：C_ANISO 的最小本征值与 2-范数条件数实测入档。矩阵求逆的可达底噪由条件数
      而非算法决定，故这两个数是 G2 窗口的基。
- **G1（主门，闭式常数矩阵，零推导风险）** 臂 A 的 ∂k_voigt/∂C 与 ∂g_voigt/∂C 分别等于其
  **精确已知的常数矩阵**：前者在 3×3 块上全为 1/9、其余为 0；后者由 (2·tr − triu + 3·tr) / 15
  的线性结构直接给出。这两个 oracle 没有任何推导或转录风险，是本题**最硬**的门。
  窗口形式 `atol + rtol·scale`。
- **G2（主门，理论臂）** 臂 A 的 Jacobian 与臂 C 闭式在 k_reuss、g_reuss、k_vrh、g_vrh、y_mod、
  A^U 上逐分量一致。**逐量独立声明窗口，不互相继承**——底稿的 risk 第三条（y_mod 与 compliance
  在同一输入上相差十三个数量级）在此直接生效，任何一个跨量共用的绝对窗口都是范畴错误。
  **前置条件：** 该量的臂 C 闭式已通过 §4 的"先验证再当 oracle"检验；未通过者本门对该量降级为
  描述性并标注。
- **G3（精确梯度恒等式，无需外部参照）** **Euler 齐次性**：
  - 一次齐次（k_voigt, k_reuss, k_vrh, g_voigt, g_reuss, g_vrh, y_mod）：Σ_ij C_ij ∂f/∂C_ij = f；
  - 零次齐次（A^U）：Σ_ij C_ij ∂A^U/∂C_ij = 0。

  这两条对**梯度本身**成立，而不是对值成立，因此是本题唯一一条**不需要任何 oracle 就能判梯度
  对错**的门。**臂 A 与臂 C 各自受门**；臂 B 也计算但**单列**，其残差由 FD 底噪支配。
  零次齐次那一条的真值精确为 0，故其窗口按绝对形式声明，并在门旁标注**相消尺度**（Σ|C_ij·∂A^U/∂C_ij|），
  不把抵消尺度折进一个 rtol 里假装成相对窗口——这条做法照搬 ADBC-QUSPIN-01 的 G3。
- **G4（精确不变量与构造点）** 三项：
  (i) **夹逼**：在 C_ANISO 上 k_reuss ≤ k_vrh ≤ k_voigt 且 g_reuss ≤ g_vrh ≤ g_voigt（Hill 平均
      的定义使这在精确算术下是恒等式），A^U ≥ 0；
  (ii) **各向同性构造点**：在 C_ISO 上 k_voigt = k_reuss、g_voigt = g_reuss，故 A^U **精确为 0**。
      窗口按绝对形式声明并标注相消尺度；
  (iii) **各向同性点的梯度有定义**：在 C_ISO 上 A^U 的梯度必须有限，且臂 A 与臂 C 一致。

  **对候选底稿 risk 第二条的一处实测更正，声明在前。** 底稿写"各向同性极限把各向异性指数推向
  一个 0/0 结构"。这是误读：A^U = 5g_V/g_R + k_V/k_R − 6 是两个**有限比值**之差，其分母 g_R、k_R
  对正定张量有界离零，各向同性处 g_V = g_R、k_V = k_R，值精确为 0 是**相消**而不是不定式。
  因此该点的梯度良定义、有限，本题**判它而不是排除它**——"是判分还是排除必须事先声明"这条要求
  由此以"判分"作答，并附上更正的理由。
- **D1（描述性，不判分）** 臂 B 在其逐量扫描谷底与臂 C 的偏差，附**全量步长扫描表**与 oracle
  调谷 / self-tuned 两个步长。这是"诚实 FD 基线"的证据（章程 §4 加固一）。
- **D2（描述性，不判分——但这是本题的题眼）** **梯度链的真实终点**，三段实测：
  (a) **API 事实**：宿主对 C 之上游不发货任何导数。`ElasticTensor.from_diff_fit` 与
      `from_independent_strains` 是跨有限应变集的多项式拟合 / 最小二乘，不是可微映射；
  (b) **上游步长扫描**：用宿主自己的构造器，从一个已知 C₀ 生成合成应力再拟合回 C，扫应变幅度。
      截断来源**不是任何编造的常数**，而是应变度量的错配——材料在**无穷小应变**度量下精确线性，
      宿主按 **Green-Lagrange** 应变拟合，两者相差二阶量。扫描应当像 FD 步长扫描一样出现一个谷
      （粗端截断、细端舍入），`minimum_is_interior` 与全表一并留档；
  (c) **灵敏度传递**：对 C 施加相对量级 ε 的对称扰动，测各量的值与 **Jacobian** 的相对变化。
      把 (b) 在常用应变步长处的相对误差经 (c) 传到梯度上，得到"下游 AD 能用到第几位"的实测答案，
      与 G2 实测的 AD-对-闭式一致性（机器精度）并排报出。**差多少个数量级，就是这条链的终点。**
- **D3（描述性，不判分）** **量级轴与对称性**：9 个量的值与梯度量级跨度实测（底稿 risk 第三条的
  证据）；以及 §3 说的梯度对称性——逐量报出 ‖J − Jᵀ‖ 与对称化投影 ½(J + Jᵀ)。

**收敛规则：** 本题无迭代过程，不设收敛准则。D2(b) 的谷即上游拟合的收敛代价的如实记录；
**从结构到 C 的第一性原理计算不在本题范围内**——本题测的是那一步之后的链条，以及那一步给链条
设的上限。

## 7. 四元结构化出处

按[提取协议 v0](../../../MatrixLab/docs/guides/EXTRACTION_PROTOCOL_V0.md) §1。取得次序与已冻结各题
相同的**保管约束下次序倒置**：agent 无 `MATRIXLAB_TOKEN`，P1 未执行，P3/P2 先行，P1 交叉核对留给
集成者。

### 7.1 论文（arXiv / DOI）

**每条锚由本 agent 经 Crossref API 逐个复核**（2026-08-16）。**五条全部一致，无更正**：

| key | DOI | 标题（Crossref 返回，为准） | 期刊 / 年 | 复核结论 |
|-|-|-|-|-|
| `ranganathan2008` | `10.1103/physrevlett.101.055504` | Universal Elastic Anisotropy Index | Phys. Rev. Lett., 2008 | **一致**（Ranganathan & Ostoja-Starzewski） |
| `dejong2015` | `10.1038/sdata.2015.9` | Charting the complete elastic properties of inorganic crystalline compounds | Sci. Data, 2015 | **一致**（de Jong, Chen, Angsten, Jain 等） |
| `elate2016` | `10.1088/0953-8984/28/27/275201` | ELATE: an open-source online application for analysis and visualization of elastic tensors | J. Phys.: Condens. Matter, 2016 | **一致**（Gaillac, Pullumbi, Coudert） |
| `kube2016` | `10.1063/1.4965867` | Elastic constants of polycrystals with generally anisotropic crystals | J. Appl. Phys., 2016 | **一致**（Kube & de Jong） |
| `chibani2019` | `10.1039/c9sc01682a` | Systematic exploration of the mechanical properties of 13 621 inorganic compounds | Chem. Sci., 2019 | **一致**（Chibani & Coudert） |

**角色：** `ranganathan2008` 是 **A^U 的定义出处**；`kube2016` 是**多晶平均的理论背景**；
`dejong2015` 与 `chibani2019` 是**工作流出处**（大规模弹性筛选，其中 C 正是由跨应变有限差分得到
的——即 D2 要测的那条上游）；`elate2016` 是**同类工具出处**。**五条锚都不是本题的 oracle**，
本题**不引用任何一条里的弹性常数数值**。

底稿 `acceptance_gate` 写着"正演模量必须匹配所选材料的已发表值，参照取自被引用的弹性数据库"。
本题**刻意不这样做**：按 `gate_policy`，构造 oracle（第 2 档）与精确恒等式（第 1 档）都优于
已发表数值（第 3 档），而本题两档都够得着。用数据库数值当门，测的会是"我们抄对了没有"。

### 7.2 LKM 节点

| 对象 | LKM 节点 ID | 取得方式 |
|-|-|-|
| `ranganathan2008` | `811908132191076353` | 来自 candidates.json / matrix.json |
| `elate2016` | `gcn_9ed51d2a474c4cd1` | 同上 |
| `chibani2019` | `gcn_5f8fb95067464579` | 同上 |
| `kube2016` | `gcn_5b67f20550dc4122` | 同上 |
| `dejong2015` | 无节点 ID | 底稿标 `source: lkm` 未附节点 ID |

**本 agent 未独立水合 LKM 节点**（无凭据 / 属集成者步骤）。节点 ID 按原样转录并标注
`lkm_node_verified: false`。

### 7.3 LCM 软件实体引用

链上软件三个：宿主 pymatgen、被测包 pmg-ad、AD 引擎 JAX。绑定与
[ADBC-PMG-01 §7.3](adbc-pmg-01.md#73-lcm-软件实体引用) 相同：pymatgen = `node:000368`
（`identity.status = resolved`，license `MIT License` / `verified`，repository `confirmed`，
`candidate_state: candidate_unaccepted`）；pmg-ad `lcm_entity: n/a (internal, unreleased)`；
JAX `not_located_this_session`。

**本题特有的一条 LCM 相关记录：** 被测包的 elastic 系列 meta.json 里带着一条 R2 保留意见——
TorchSim / torch-sim 的 `torch_sim/elastic.py` 用 PyTorch 重实现了同一组 Voigt-Reuss-Hill 公式
（实测与 pymatgen 在体模量上一致到 1.4e-14、剪切模量上精确为 0），它不阻断 R2（从不 import
pymatgen，且其公开 API 用 `.item()` 断了 autograd 图），但**距离一个真正的 AD 移植只有一个
`.item()` 和两处 `torch.stack`**。这与本题直接相关：它是本题所测能力在生态中已存在近似替代的
证据，属包发布评审的输入。本题**只标出其存在，不作评价**。

版本绑定（本题实测环境）：pymatgen 2026.5.4 + pymatgen-core 2026.8.13，jax/jaxlib 0.11.0 CPU，
numpy 2.5.2，scipy 1.18.0，Python 3.12.8。

### 7.4 WTN 边 / 子图 ID

**`n/a`。** 与 ADBC-PMG-01 §7.4 同因：本题实例化的软件对是（pymatgen → pmg-ad）与
（pmg-ad → JAX），pmg-ad 不在 WTN 图中。可定位的只是 WTN**节点**绑定：pymatgen = `node:000368`
（`wtn_commit c1a89631ac7ed645ac07e4a7bc7eba5920995d42`，
`node_record_sha256 26ed33addc000d0e57401a0aca789dffa8beaec87f141142dc2142359dceae0d`）——
节点不是边。WTN 边队列查询需 `MATRIXLAB_TOKEN`，属集成者步骤。

**待集成者补做：** 除 P1 交叉核对外，本题另提示一条候选边：**pymatgen → TorchSim**（见 §7.3），
若 WTN 中存在该边，本题的实测（同一组公式、两处实现、其中一处几乎可微）是它的直接执行担保素材。

## 8. companion 分类

**`helpful`**，与 `matrix.json` 行 `ADB-PMG-003`（compliance_tensor）、`ADB-PMG-004`（g_vrh）、
`ADB-PMG-005`（k_reuss）、`ADB-PMG-007`（k_vrh）、`ADB-PMG-008`（A^U）、`ADB-PMG-009`（y_mod）
一致，本题不改判。

按 `classification_rule` 的反事实检验：拿掉 AD，这些梯度**照常可得**——矩阵求逆的导数恒等式
dS = −S dC S 是标准结果，闭式好写（本题的臂 C 就是证据）。参数只有 36 个，调优 FD 完全负担得起。
因此不是 `essential`。也不是 `not_central`：这些模量本身是筛选与反设计里的头号品质因数。

**本题另含一个 `not_central` 的量并有意为之：** k_voigt 在行 `ADB-PMG-006` 被判为 `not_central`
（"精确线性于 C，其 Jacobian 是常数矩阵；微分它是引擎回归检查而不是科学行为"）。本题**正是把它
用作引擎回归检查**——G1 的零推导风险 oracle。分类没变，用途被说清。

use_case_categories：`sensitivity_analysis`（k_reuss、A^U、compliance）与
`optimization_inverse_design`（k_vrh、g_vrh、y_mod），按 matrix.json 逐行的原判，本题不合并。

## 9. branch_distance_from_graded_domain

**字段定义**同 [ADBC-BLT2-01 §9](adbc-blt2-01.md#9-branch_distance_from_graded_domain)。

### (a) 与 pmg-ad CI 已判分域的距离 — **刻意非零，各向异性一轴上很远**

本题**不复用** pmg-ad elastic 系列 CI 的 `CVOIGT`。

| 轴 | pmg-ad CI 构型 | 本题 | 距离 |
|-|-|-|-|
| 各向异性 A^U | 0.0358（几乎各向同性） | 由本题实测入档（探针 ~3.43） | **约两个数量级**，且方向是"远离相消点" |
| 条件数 cond₂(C) | 7.292 | 由本题实测入档（探针 16.53） | 约 2.3 倍 |
| 张量来源 | 近立方、弱扰动 | 层状类基底 + 冻结对称扰动 | 不同构造 |
| 第二构型 | 无（另有 −C 的非物理域控制） | **精确各向同性张量** C_ISO | CI 无对应点 |
| 判分对象 | 逐 entry 一个梯度，单点 | 9 个量的完整 Jacobian，两个构型 | 覆盖面不同 |
| FD 步长 | 声明为 h = 1e-3 | **逐量扫描取谷** | 章程 §4 加固一 |
| 上游 | 不涉及 | **测到 C 的上游拟合**（D2） | CI 完全不覆盖 |
| 宿主 API / dtype 路径 | `ElasticTensor.from_voigt`，裸 float64 | **相同** | 距离 0 |
| 被测函数 | `entries/elastic_*/shadow.py` | **同一批函数对象** | 距离 0 |

**结论：** 同 API、同 dtype 路径、同被测函数，但各向异性、条件数、判分对象与覆盖的链条长度都不同，
且新增了一个 CI 里没有的构型（精确各向同性）与一整段 CI 不覆盖的上游测量。

### (b) 到最近 branch 的距离 — **微分变量上无 branch，两个奇点距离实测**

被微分路径由矩阵求逆与四则运算组成：在 C 非奇异处处处光滑，**没有绝对值、没有排序、没有 mask、
没有截断**。宿主对这九个性质中的九个都**不设** `raise_if_unphysical` 守卫（被测包实测），所以
非物理域可达但那不是 branch，是定义域外的连续延拓。

两个奇点的距离逐个实测并入档：
- **矩阵求逆的奇点** det(C) = 0：距离由 C_ANISO 的**最小本征值**度量（探针 34.15 GPa）；
- **y_mod 的极点** 3·k_vrh + g_vrh = 0：距离由该组合的实测值度量，对正定张量不可达。

因此 `branch_distance_from_graded_domain.(b) = not_applicable — 微分变量上无 branch 存在`，
两个奇点的距离作为实测量入快照。**该判断由 G3（Euler 恒等式精确成立）与 G4（夹逼与各向同性点）
在本题自己的构型上实测支撑**，不只是引用 matrix.json 的 `validity_boundary_and_measured_hazard`。

**推广边界（章程 §7 非声明）：** 正因为无 branch，本题的结论**不得**外推到有 branch 的 entry
（同包的 `lattice_volume` 在 det = 0 处有真实的 kink，`coord_pbc_diff` 的 `round()` 是台阶）。

## 10. 非声明

- 不声称复现任何弹性数据库或任何论文中的弹性常数；两个张量都是构造的；
- 不声称本题的速度比值可外推——工作量是微秒级 6×6 线性代数，比值被调用开销支配；
- 不声称 AD 在本题上有效用优势：闭式导数存在且好写，本题的臂 C 就是证据；
- 不声称 D2 测到的上游误差是任何真实材料的 C 的误差：其数值来自本题构造的合成应力-应变数据，
  测到的是**标度律与量级关系**，不是某个材料的数字；
- 不声称本题测了"从结构到 C"的第一性原理那一段——它在范围外，本题只测它给下游设的上限；
- 不声称 LKM 节点 ID 已复核（见 §7.2），不声称 WTN 边存在（见 §7.4）；
- 不声称本题覆盖 pmg-ad 的科学价值：它覆盖 16 个 entry 中的 7 个的值与一阶导。

---

## Append 2026-08-16 — 门窗口冻结（实测）

本块按前言的**窗口纪律**补入：上文冻结的是门的形式，此处补入其数值窗口。**原判定一字不改。**

**记录级测量：** [`results/verified/2026-08-16-adbc-pmg-02.json`](../../results/verified/2026-08-16-adbc-pmg-02.json)
（快照只增不改）。驱动 `tools/run_adbc_pmg_02.py`，两趟制。快照的连接键是
`frozen_body_sha256 = af0b93ace7eaf26e…`（**第一个 append 块以上**的正文），跨后续 append 稳定。
本文正文以 `\n\n---\n\n` 收尾、本 append 紧接 `## Append` 起——这条字节约定是 ADBC-PMG-01 判分后
撞出来的（见该题 append），本题按修正后的约定写。

**测量环境：** AMD Ryzen 7 8845H（16 逻辑核），Linux 6.18.33.2-microsoft-standard-WSL2，
Python 3.12.8，pymatgen 2026.5.4 + pymatgen-core 2026.8.13，jax/jaxlib 0.11.0（CPU，x64 已开），
numpy 2.5.2，scipy 1.18.0；env digest `sha256:5d010ebb1ac83054…`（41 个发行版）。
被测包工作树 `30c321fac7bf`；本仓 `d9bf4613694b-dirty`。

**本题构型实测（§9(a) 距离表的证据）：** A^U = **3.434996**（对照被测包 CI 张量的 0.035805，
**96 倍**），cond₂(C) = **16.528**（对照 7.292），最小本征值 **34.148 GPa**（正定）。
第二构型 C_ISO 精确各向同性：k_voigt = **90.0**、k_reuss = **89.99999999999999**、
g_voigt = **45.0**、g_reuss = **44.99999999999999**。

**臂 C 先验证再当 oracle：全部 8 个量通过。** 闭式与调谷 FD 的相对偏差最坏 **3.494e-10**
（universal_anisotropy），比 1e-5 的转录检验门槛严五个数量级，故 G2 对全部 6 个量正常判分，
无一降级。**一个要说清的读数：** k_voigt 与 g_voigt 的扫描 `minimum_is_interior = false`。
这里它是**特征而不是失败**——两者精确线性于 C，中心差分在任何步长上都没有截断误差，扫描根本没有
谷可括，误差一路随步长下降直到舍入接管，最优值落在网格边缘。**凡是真正经过矩阵求逆的量，
扫描都括住了内点谷**（k_reuss/k_vrh 谷底 1e-3，g_reuss/g_vrh/A^U 谷底 1e-4，y_mod 谷底 1e-3）。
两种读数分列，因为"扫描落在边缘"平时是 `fd` 模块警告的那个较弱陈述。

### 窗口

窗口一律相对于**该量自己的实测尺度**声明，逐量独立。

| 门 | 窗口 | 实测最坏 | 余量 | 判定 |
|-|-|-|-|-|
| **G0(i)** 值一致 | 相对 ≤ 1e-14（逐量） | **1.508e-16**（g_voigt） | 66× | **过** |
| **G0(ii)** 对称化约定 | 精确相等 | **原样保留**，且与裸求逆逐位相同 | — | **过** |
| **G0(iii)** 定义域 | 最小本征值 > 0 | **34.148 GPa**，cond₂ = 16.528 | — | **过** |
| **G1** 闭式常数 Jacobian | `1e-17 + 1e-14·\|J\|` | **精确 0.0**（两个量） | ∞ | **过** |
| **G2** 对理论臂 | 相对 ≤ 1e-13（逐量） | **8.741e-16**（A^U） | 114× | **过** |
| **G3** Euler 一次齐次 | 相对 ≤ 1e-13 | **5.964e-16** | 168× | **过** |
| **G3** Euler 零次齐次 | 绝对 ≤ 1e-13 | **3.997e-15** | 25× | **过** |
| **G4** 夹逼 + 各向同性点 | 见下 | 见下 | — | **过** |

**七个门全过。**

**G1 的余量是"无穷"，这不是修辞。** ∂k_voigt/∂C 与 ∂g_voigt/∂C 的 AD 值与闭式常数矩阵的偏差
**精确等于 0.0**——精确线性函数的 AD Jacobian 逐位重现了那个常数矩阵。此处的窗口是绊线而不是
拟合出来的界。

**G3 零次齐次那一条的尺度是相消尺度。** Σ_ij C_ij ∂A^U/∂C_ij 的真值精确为 0，没有量级可取相对
窗口；诚实的尺度是 Σ|C_ij ∂A^U/∂C_ij| = **12.894**，残差对它之比 **3.10e-16**。抵消尺度报在门旁边，
不折进 rtol 里假装成相对窗口——与 ADBC-QUSPIN-01 的 G3 同源。

**G4 三项实测：**
- **夹逼**：k_reuss 105.580 ≤ k_vrh 133.226 ≤ k_voigt 160.871；g_reuss 59.565 ≤ g_vrh 76.906 ≤
  g_voigt 94.247；A^U = 3.434996 ≥ 0。三条全成立；
- **各向同性构造点**：A^U = **8.882e-16**（相消尺度 6.0，比值 1.48e-16），窗口 1e-13，余量 113×；
- **该点的梯度良定义**：absmax = **3.2922e-03**，有限，臂 A 与臂 C 偏差 **3.469e-18**
  （相对 1.054e-15，窗口 1e-13，余量 95×）。

**底稿 risk 第二条的实测更正，声明在前并由实测支持。** 底稿写"各向同性极限把各向异性指数推向
一个 0/0 结构"。**不是**：A^U 是两个**有限比值**之差，分母 g_reuss = 44.99999999999999、
k_reuss = 89.99999999999999 对正定张量有界离零；各向同性处 g_voigt = g_reuss、k_voigt = k_reuss，
值精确为 0 是**相消**而不是不定式。梯度因此良定义、有限（实测 3.29e-3），本题**判它而不是排除它**。
"是判分还是排除必须事先声明"这条要求以"判分"作答，理由与实测都在此。

**三个窗口在两趟之间被收紧，如实记录。** G0(i) 原写 rtol = 1e-12、G2 原写 1e-11、G4 的各向同性
梯度原写 1e-12，`--measure` 趟给出的余量都在四位数以上——那样的窗口拦不住任何真实回归。
判分前把三者收紧到现值（66× / 114× / 95×）。收紧发生在两趟之间，记在此处。

**G0(ii) 是一条要上报的管线问题。** 被测包自己的 CI 测试文件
（`pmg-ad:entries/elastic_k_vrh/tests/targets.py`）写着"非对称 C 不是合法刚度张量，pymatgen 的
`from_voigt` 会悄悄把它对称化"。**在 pymatgen 2026.5.4 / pymatgen-core 2026.8.13 上实测：不会。**
喂 C[0,3] = 11.1207、C[3,0] = 1.1207，`from_voigt(C).voigt` 原样返回两个值；
k_reuss 由该非对称矩阵算出 **105.62602971245303**，与直接对非对称矩阵求逆算出的
**105.62602971245303 逐位相同**，而对称化后的值是 105.6187969119249（**不同**）。
这条对本题是好消息（三条臂因此在同一个数学对象上求导），但那句注释是错的，**建议上报给包的
owner**；本基准**不碰被测包的任何文件**。

### 描述性记录（不判分）

- **D1 诚实 FD 基线**：逐量谷底步长**并不统一**——k_reuss / k_vrh / y_mod 在 **1e-3**，
  g_reuss / g_vrh / A^U 在 **1e-4**，两个精确线性量落在网格边缘（见上）。这正是章程 §4 加固一
  禁止全局固定步长的实证：**同一个 6×6 输入、同一批公式，换个导出量谷底就搬家**。
  被测包 CI 对整个 elastic 系列声明的是单一的 h = 1e-3。全量扫描表在快照。
- **D2 梯度链的真实终点**（本题题眼），三段实测：

  **(a) API 事实。** `ElasticTensor` 的三个上游构造器 `from_diff_fit`、`from_independent_strains`、
  `from_pseudoinverse` 全部是**跨有限应变集的拟合**；对 `ElasticTensor` 的全部公开方法做名称扫描，
  含 grad / jac / deriv 的方法数为 **0**。宿主对 C 之上游**不发货任何导数**。

  **(b) 上游应变步长扫描**（截断源是应变度量错配，无任何编造常数）：

  | 应变幅度 | 5e-2 | 2e-2 | **1e-2** | 1e-3 | 1e-4 | 1e-5 | **1e-7** | 1e-8 |
  |-|-|-|-|-|-|-|-|-|
  | \|C_fit − C₀\| / \|C₀\| | 1.256e-3 | 2.001e-4 | **5.001e-5** | 5.000e-7 | 4.999e-9 | 5.096e-11 | **2.876e-11** | 5.264e-10 |

  误差**精确二次于应变幅度**（5e-2 → 2e-2 比值 6.27，理论 6.25），细端在 1e-7 触底后被舍入抬起，
  `minimum_is_interior = true`——**这是同一件 FD 步长扫描的仪器，用在上游一层**。
  在常用的 **1% 应变**处，上游给 C 留下 **5.0e-5** 的相对误差。

  **(c) 灵敏度传递。** 对 C 施加相对 ε 的对称扰动，Jacobian 的相对变化实测（ε = 1e-4 一行）：
  k_vrh 3.90e-4、g_vrh 5.63e-4、y_mod 6.23e-4、A^U 1.99e-3。把 (b) 的 5.0e-5 按该表线性外推
  （标注为外推而非测量），**下游 Jacobian 实际携带的相对误差最坏 9.97e-4**（A^U）。

  **结论（本题存在的理由）：** 臂 A 与闭式在 Jacobian 上一致到 **8.74e-16**；同一个 Jacobian 因为
  上游 C 的有限应变拟合而只准到 **9.97e-4**。**差 12.06 个数量级。** 梯度链的终点不在 AD 这一侧，
  也不在闭式这一侧——它在 C 被造出来的那一步。这就是底稿说的"诚实地把边界发表出来比一个好看的
  比值更值钱"，现在它是一个测出来的数。
  **非声明：** (b) 的数字来自构造张量上的合成应力，测到的是**标度律与量级关系**，
  不是任何真实材料的 C 的误差。
- **D3 量级轴与梯度对称性**：同一个 6×6 输入上，y_mod 的值 **1.935e+11** Pa、Jacobian 最大
  **8.488e+08**；A^U 的 Jacobian 最小非零元 **1.908e-05**；compliance 的值最大 **2.917e-02**。
  单题内跨越约 **13.6 个数量级**——底稿 risk 第三条由此是实测而非断言，也是本题**没有一个绝对
  窗口**的理由。
  梯度对称性逐量实测：k_voigt / k_reuss / k_vrh 的 ‖J − Jᵀ‖ ≤ **2.8e-17**（对称），
  而 g_voigt **6.667e-02**、g_reuss **1.914e-02**、g_vrh **4.290e-02**、y_mod **9.052e+07**、
  A^U **4.751e-03**（不对称）。原因是剪切分支用到 `triu`。**这不是缺陷**：非约束偏导本可不对称，
  三条臂采用同一约定，对称化投影 ½(J + Jᵀ) 一并入档。

### 速度（只描述，不计分）

| 臂 | 中位（7 次重复，同进程交替） | 对臂 C 之比 |
|-|-|-|
| A. shadow-AD | 121.71 ms | **1221.6×** |
| B. tuned-FD | 560.0 ms | **5620.3×** |
| C. 理论闭式 | 0.100 ms | 1.00× |

**基线不是宿主臂。** 本题的基线是**理论臂**（宿主不发货导数），这与 ADBC-PMG-01 的基线是两种
东西，两题的比值**不可跨题比较**。

以冻结快照为准。计时区间实测 1 分钟负载 **10.86**（16 逻辑核）——本机在测量时有其它 agent 进程
在跑，这是测出来的而不是断言。本 agent 的三道题按序执行，从不并发。
三趟同样按序的重跑给出臂 A/C = **1221.6 / 1124.4 / 1127.3**、臂 B/C =
**5620.3 / 4293.2 / 4662.7**，负载 10.86 / 9.17 / 7.67——B/C 的散布达 **31%**，因为基线只有
0.1 ms 量级，对负载极其敏感。**而这三趟的全部正确性数字逐位相同**（G2 恒为 8.740828e-16，
G3 零次齐次恒为 3.996803e-15，G4 梯度恒为 1.053845e-15）。

**这些比值不衡量算法，§5 已声明，实测确认。** 工作量是 8 个 6×6 Jacobian，理论臂用 numpy 做完
只要 0.1 ms；臂 A 的 121.7 ms 几乎全部是 JAX 的**每次调用开销** ×8。把这当成"AD 慢 1200 倍"
是误读——它测的是调用开销与一段微秒级线性代数的比。**本题真正的结论在 D2，不在这张表。**

按[构建题合同](../../../MatrixLab/docs/contracts/AD_PACKAGE_CONSTRUCTION_TASK_V0.md) §4a 三档，
本题**无参数量轴**（微分变量固定为 36 个 Voigt 分量），故无可计分标度指数；常数因子只描述。

**注册机制在判分之后换过一次，如实记录。** 三份快照里 `adapter_registration.mechanism` 记的是
`"runtime shim installed by adapters.candidates.pmg_ad.register"`——判分时 `adapters/registry.py`
还没有公开注册入口，本批的三个能力是靠直接写 `registry._REGISTRY` 私有字典挂上去的。判分之后发现
集成者已在 `d9bf461` 提交了**公开的 `registry.register(capability, candidate, factory)`**
（幂等、拒绝覆盖），而私有字典写入正是那个函数要拦的静默覆盖行为。`adapters/candidates/pmg_ad.py`
已改用公开入口。**改后按新代码重跑三题，`measured_worst_case` 与全部门判定与冻结快照逐位相同**
（已复核），故快照不重出、不改写；差异仅在那一个 `mechanism` 字符串上，读者据此为准。

**适配层布局在判分之后按集成者约定重排，如实记录。** 集成者同日通告的约定是：新 capability 的
Protocol 放 `adapters/capabilities_<pkg>_<topic>.py`、候选实现放
`adapters/candidates/<pkg>_ad_<topic>.py`（按包命名防撞）。本批判分时三个能力都挤在单个
`adapters/candidates/pmg_ad.py` 里、Protocol 只以 docstring 形式存在，已按约定重排为：

| 能力 | Protocol | 候选实现 |
|-|-|-|
| `periodic_electrostatic_force` | `adapters/capabilities_pmg_electrostatics.py` | `adapters/candidates/pmg_ad_electrostatics.py` |
| `elastic_moduli_jacobian` | `adapters/capabilities_pmg_elasticity.py` | `adapters/candidates/pmg_ad_elasticity.py` |
| `interplanar_spacing_jacobian` | `adapters/capabilities_pmg_diffraction.py` | `adapters/candidates/pmg_ad_diffraction.py` |

共享装载器与版本戳收进 `adapters/candidates/_pmg_ad_common.py`。
**`adapters/candidates/pmg_ad.py` 保留为纯转发的注册入口、不含任何实现**——三份冻结快照的
`adapter_registration` 记的就是 `adapters.candidates.pmg_ad.register`，删掉它会让三份只增不改的
快照指向仓库里已不存在的东西，那比留一个转发模块更糟。**重排后按新布局重跑三题，
`measured_worst_case`、全部门判定与 `candidate.describe()` 与冻结快照逐位相同**（已复核）；
另实测公开 `register()` 的幂等性（重复注册不抛错、结果不变）与拒绝覆盖（换一个 factory 会抛
`ValueError`），且已冻结两题的 `band_derivative` / `scalar_coupling_spectrum` 未被本批影响。
