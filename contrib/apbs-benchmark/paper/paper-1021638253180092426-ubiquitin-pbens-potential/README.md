# APBS ubiquitin 近表面电势网格

论文：Yu B. et al., *Gadolinium-Based NMR Spin Relaxation Measurements of
Near-Surface Electrostatic Potentials of Biomolecules*。

- Bohrium paper ID：`1021638253180092426`
- DOI：`10.1021/jacs.4c04433`
- Status: `host_replayed`
- Evidence class: `strict_paper_reproduction`
- Executor: `runtests.py`
- 原软件：APBS `3.4.1`（论文使用 APBS `3.0`）
- 公开项目：`https://github.com/IwaharaLab/PBENS`，commit
  `bfc5ef4951b6cbc203c105ac10c939e4f883744d`

## 复现

- 使用论文公开的 `1ubq.pqr` 和 APBS 输入；
- 在 pH 7.5、24 mM 单价盐、298.15 K、蛋白/溶剂介电常数 2/78.54
  下运行非线性 Poisson–Boltzmann 计算；
- 使用论文真实的 `128 Å × 128 Å × 128 Å` 精细区域和 `0.5 Å`
  网格间隔，生成 `257³ = 16,974,593` 点的完整 APBS DX 电势；
- 两次独立运行生成的约 225 MB DX 文件 SHA-256 完全相同；
- 验证总静电能、网格原点/间隔、节点数和电势分布统计。

## 尚未复现

- 论文 PBENS MATLAB 后处理得到的逐 HN `phi_ENS`：公开仓库包含代码但
  不含作者输出文件，并说明需向作者索取；当前环境也没有 MATLAB；
- G48A Fyn SH3 和 15-bp DNA：支持信息公开了 APBS 参数，但 PBENS 仓库
  没有这两个体系的 PQR 输入；
- NMR 原始谱、所有实验 `phi_ENS` 数值和整篇论文的统计分析。

## 输入和输出

- `input/1ubq.pqr`：论文项目公开的 AMBER/PROPKA pH 7.5 结构；
- `input/1ubq_ic24mM_forPhiENS_2.0.in`：论文 APBS 输入；
- `output/ubiquitin_potential_summary.tsv`：总能量、网格几何、完整 DX
  哈希以及全部 16,974,593 个电势值的最小值、最大值、均值和 RMS。

完整原生 DX 文件由 runner 在临时目录生成并逐字节验收，不永久保存；
单次文件约 225 MB。两个输入文件的 SHA-256 清单摘要为
`f7448756454289f66c40350971d1a560d29478312a09c02764cfa1f708203efb`。

APBS 3.4.1 的完整 DX SHA-256 为
`ae6a6d6bd5d331c5eb2abf84d24408c6143f2b52cd89eeef955666d759f85a73`。
能量验收容差为 `1e-8 kJ/mol`，电势统计容差为 `1e-9 kT/e`。

## AD 相关性

原子坐标、电荷、半径、盐浓度、离子半径和介电常数是连续输入；完整
电势网格是连续输出。论文把电势网格进一步压缩为与 NMR 实验比较的
`phi_ENS` 标量/向量，因此可对力场和溶剂参数定义实验拟合损失并求梯度。
网格节点数、原子数和实验核位点数都可作为自然规模轴。

## 计算资源和用时

- 资源：单进程，最多 `8 CPU`；
- 首次完整运行：`29.48 s`，峰值 RSS `3.74 GiB`；
- 第二次独立重复运行：`28.14 s`，峰值 RSS `3.74 GiB`，完整 DX 哈希
  与能量一致；
- Candidate imports/calls：`0/0`。

运行：

```bash
python runtests.py
```
