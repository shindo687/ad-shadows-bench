# APBS 离子对 PMF 与溶剂化力

论文：Im W, Beglov D, Roux B, *Continuum solvation model: Computation of
electrostatic forces from numerical solutions to the Poisson-Boltzmann
equation*。

- Bohrium paper ID：`811048639613894659`
- DOI：`10.1016/S0010-4655(98)00016-2`
- Status: `host_replayed`
- Evidence class: `paper_seeded_derived_case`
- Executor: `runtests.py`
- 原软件：APBS `3.4.1`
- 输入来源：随 APBS 3.4.1 发布、明确标注为该论文两离子测试的案例

该论文发表于 APBS 之前，因此这里复现的是论文方法在 APBS 官方案例中的
实现，不计为“原论文直接使用 APBS”的严格复现。

## 复现

- 固定一个半径 `2 Å` 的单位正离子在 `x=-3 Å`；
- 将第二个同类离子从 `x=-2.5 Å` 移动到 `x=3.0 Å`，共 12 个位置；
- 每个位置计算极性/非极性溶剂化能；
- 每个位置计算移动离子的反应场、介电边界和非极性力；
- 对照论文图中人工读取的力曲线以及 APBS 3.0 保存的 `x=1 Å` 数值；
- 完整曲线独立运行两次。

## 尚未复现

- 论文全部分子体系和全部力算法对比；
- 论文原始绘图数据（APBS 案例只保存了从论文图中读取的近似值）；
- 与显式溶剂分子动力学的完整比较。

## 输入和输出

- `input/complex.in`：极性、参考介质和非极性三部分计算；
- `input/parm.dat`：离子参数；
- `output/ion_pair_curve.tsv`：距离轴、两类能量和移动离子的两类力，
  单位分别为 `kJ/mol` 与 `kJ/(mol Å)`。

runner 在临时目录生成每个位置的两原子 PDB，不保留普通 stdout/stderr。
两个输入文件的 SHA-256 清单摘要为
`19a7ac4f51ef08c499800ad8fe4a13922a8edd21703d7ec2d9e5e8c4f3f2e04f`。
`x=1 Å` 处的极性能、非极性能、极性力和非极性力与 APBS 3.0 归档值
的最大绝对差为 `0`。
验收容差为 `1e-8`（能量单位 `kJ/mol`，力单位 `kJ/(mol Å)`）。

## AD 相关性

原子坐标、半径、电荷、介电常数和非极性模型参数都是连续输入；能量是
标量目标，论文中的力就是能量对坐标导数对应的科学量。该案例可直接用于
检查 AD 坐标梯度能否复现原软件的极性和非极性力，并可扩展到多原子参数
优化。

## 计算资源和用时

- 资源上限：`1` 个进程，最多 `8 CPU`；
- 首次完整曲线：`29.982 s`，峰值 RSS `65.8 MiB`；
- 第二次独立重复运行：`31.740 s`，峰值 RSS `65.8 MiB`，12 点逐项一致；
- Candidate imports/calls：`0/0`。

运行：

```bash
python runtests.py
```
