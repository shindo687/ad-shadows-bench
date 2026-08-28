# APBS 烷烃非极性溶剂化

论文：Wagoner JA, Baker NA, *Assessing implicit models for nonpolar mean
solvation forces: The importance of dispersion and volume terms*。

- Bohrium paper ID：`812085687728734214`
- DOI：`10.1073/pnas.0600118103`
- Status: `host_replayed`
- Evidence class: `strict_paper_reproduction`
- Executor: `runtests.py`
- 原软件：APBS `3.4.1`
- 输入来源：APBS 3.4.1 随包提供的论文案例

## 复现

- 使用论文案例中的 11 种烷烃结构和参数表计算非极性溶剂化能；
- 计算 SASA、溶剂可及体积、表面张力项、压力体积项和 WCA 色散项；
- 复现 APBS 官方论文案例保存的 11 个总非极性溶剂化能；
- 复现五烷的 17 个原子非极性溶剂化力向量；
- 两次独立运行的能量和力结果逐项相同。

## 尚未复现

- 论文全部显式溶剂分子动力学轨迹；
- 论文的全部平均溶剂力曲线和统计误差；
- 论文中的完整模型参数拟合。

## 输入和输出

- `input/alkanes.in`：11 个分子的批量 APBS 非极性计算；
- `input/apbs-forces.in`：五烷逐原子非极性力计算；
- `input/*.pdb`：论文案例提供的 11 个烷烃结构；
- `input/parm.dat`：原案例参数；
- `output/alkane_energies.tsv`：分子名、APBS 3.4.1 新运行值和 APBS
  3.0 归档值，单位均为 `kJ/mol`。
- `output/pentane_forces.tsv`：17 个原子的三维新运行力和 APBS 3.0
  归档力，单位 `kJ/(mol Å)`。

按文件名排序后全部输入的 SHA-256 清单摘要为
`abf4a74a176ec5538e836b01e79bc82757c3e4b5cb2750a91ace2063e0b96780`。

能量最大绝对误差为 `0 kJ/mol`，验收容差为 `1e-10 kJ/mol`。
APBS 3.4.1 与归档 APBS 3.0 的 51 个力分量最大差为
`0.0098432 kJ/(mol Å)`，力验收容差为 `0.02 kJ/(mol Å)`。运行时还检查输出数量、数值有限性以及
`SASA + pressure-volume + WCA = total` 的计算路径。

## AD 相关性

连续输入包括原子坐标、半径、表面张力 `gamma`、压力 `press` 和 WCA
体相密度 `bconc`；连续输出是每个分子的非极性溶剂化能。可定义对论文
实验/显式溶剂目标的标量拟合损失，对整组连续参数求梯度。

## 计算资源和用时

- 资源：`1 CPU`；
- 首次完整独立运行：`4.922 s`，峰值 RSS `11.4 MiB`；
- 第二次独立重复运行：`5.027 s`，峰值 RSS `11.5 MiB`，结果逐项相同；
- Candidate imports/calls：`0/0`。

运行：

```bash
python runtests.py
```
