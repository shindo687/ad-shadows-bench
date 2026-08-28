# ADBC-APBS-01 — HCA–acetazolamide 屏蔽静电结合能的参数梯度

**问题 ID：** `ADBC-APBS-01`  
**宿主：** APBS `3.4.1`  
**规格状态：** `draft_not_accepted`  
**protocol_id：** `apbs_compatible.screened_binding_energy_gradient.v1`  
**companion_classification：** `helpful`  
**branch_distance_from_graded_domain：** `infinite_no_data_dependent_branch_in_positive_parameter_domain`

## 1. 科学问题与产品边界

以 APBS 官方 `hca-bind` 案例中的 HCA receptor 和 acetazolamide ligand PQR
为输入，计算均匀介质中的 Debye–Hückel 屏蔽库仑结合能

\[
G(\epsilon,I,s)=\frac{k_e s}{\epsilon}
\sum_{i\in L}\sum_{j\in R}\frac{q_iq_j\exp[-\kappa(\epsilon,I,T)r_{ij}]}{r_{ij}},
\]

并用 forward-mode automatic differentiation（前向自动微分，即在执行值计算时同步传播每个
输入方向的导数）返回对溶剂介电常数 `epsilon`、离子强度 `I` 和 ligand charge scale `s`
的完整梯度。

这是一个使用 APBS PQR 数据和 APBS 连续参数约定的 **APBS-compatible surrogate**，不是
APBS Poisson–Boltzmann 离散求解器的可微实现。它不替代 APBS 的分子表面、空间变化介电常数、
离子排斥层、边界条件、网格聚焦或反应场能。任何结果不得表述为“APBS 3.4.1 已支持 AD”或
“候选梯度就是 APBS 梯度”。

## 2. 四元出处

| 对象 | 精确出处 | 本题用途 |
|-|-|-|
| Host | APBS `3.4.1`；Ubuntu 包记录 `3.4.1-5.1ubuntu2` | 目标版本与参数语义 |
| 官方 workflow | APBS 3.4.1 `hca-bind/apbs-smol.in`；本仓 `contrib/apbs-benchmark/paper/APBS-AD-04-hca-binding-energy/` | HCA/acetazolamide PQR、三体系结合能工作流 |
| 科学模型 | Debye–Hückel 均匀介质屏蔽库仑能；本题按 SI 常数写成 Å、mol/L、kJ/mol | 明确且可独立复算的 surrogate primal |
| 原始 Host 数值 | `-54.05979017066 kJ/mol`，APBS 3.4.1、`sdie=78.54`、零盐 | 只记录模型差异，不作为 surrogate correctness oracle |

官方 workflow 输入的清单摘要与已有回放证据见其 README；本题不修改原始 runner 和冻结输出。

## 3. 参数、输出与支持表

| 参数 | 域 | 单位/顺序 |
|-|-|-|
| solvent dielectric | `[20, 100]` | 无量纲；梯度第 0 项 |
| ionic strength | `[0.01, 0.30]` | mol/L；梯度第 1 项 |
| ligand charge scale | `[0.5, 1.5]` | 无量纲；梯度第 2 项 |
| temperature | 固定 `298.15` | K；setup 常量，不求导 |

输入 PQR 由 Host 侧解析为 `float64` 的 `(n_atoms, 4)` 数组，列为 `x,y,z,q`，经薄 adapter
传给 Candidate。输出为一个有限标量能量 `kJ/mol` 和 shape `(3,)` 的有限梯度，轴顺序严格同上。
Candidate 不读取 APBS 内部状态，也不从 APBS stdout 反推梯度。

支持表只有一行：

| public method | value | derivative | route | 声明边界 |
|-|-|-|-|-|
| `screened_binding_energy_value_and_gradient` | Debye–Hückel pair energy | full forward-mode gradient wrt `(epsilon,I,s)` | direct | APBS-compatible surrogate only |

## 4. Arms 与冻结 no-AD 对照

| arm | 定义 | 地位 |
|-|-|-|
| A. Candidate AD | 由 Candidate 自己的 dual-number 运算执行同一 pair model，并一次返回 value + 3-vector gradient | 被测臂 |
| B. closed-form derivative | 独立 NumPy oracle 按公式显式写出三个偏导 | 主 correctness oracle；不调用 Candidate dual 类 |
| C. tuned central FD | 对独立 primal 的每个参数扫描多个相对步长，逐参数取误差谷底 | **冻结 no-AD arm** |
| D. APBS original | 已冻结的 APBS 三体系 LPBE 结合能 | 仅量化 surrogate gap；不参与 A/B/C 正确性 |

有限差分扫描点必须在首次远端运行中完整保留。容差必须由远端实测后写入结果与状态记录，不能
先猜一个“机器精度级”窗口。A/B/C 使用相同 PQR、参数、物理常数和输出单位。

## 5. 公开正确性要求

至少覆盖三个参数点（低盐、默认盐、高盐），每个点检查：

1. Candidate value 与独立 closed-form primal；
2. Candidate 三分量梯度与独立显式偏导；
3. Candidate 三分量梯度与 tuned central FD 的谷底；
4. `s=0` 时 value 为零且 `dG/dε=dG/dI=0`；`dG/ds` 保持为未缩放配对能；
5. 非正介电常数、负离子强度、重合原子和非有限输入 fail closed；
6. 对 ligand/receptor 同时刚体平移时 value/gradient 不变；
7. 完整 `18 × 2482 = 44,676` pair HCA workflow 可执行并返回有限结果。

公开 receipt 必须列出适用行、通过/失败检查数、最大误差、完整 FD 扫描、机器指纹、Python/NumPy
版本、git commit/tree 和输入摘要。至少五次成对测量才可产生性能声明；本题的定向 correctness
运行不自动构成性能证据。

## 6. Slice 规模与成本

- ligand atoms：18；receptor atoms：2482；pair 数：44,676；
- 参数维数：3；时间/迭代深度：单次 pair reduction，无迭代求解；
- derivative product：完整 `(3,)` gradient；
- dual forward mode 的时间与内存随 pair 数和参数维数近似线性增长；
- APBS 原 workflow 每个目标包含三次 LPBE solve；本 surrogate 不复用其网格、assembly 或 solver，
  因此牺牲 APBS 语义和规模能力，换取一个可在缺失 APBS runtime 时明确验证的 AD 切片。

## 7. 非声明

- 不声称覆盖 APBS 极性/非极性求解器、forces、DX potential、grid convergence 或其他 24 条 workflow；
- 不声称 surrogate value 接近 APBS binding energy；差异必须照实报告；
- 不声称公开 benchmark 通过等于 Engineering、Examiner、注册或发布接受；
- 不访问 Examiner 私有材料；不把 Candidate 自己的梯度用于建立 oracle。
