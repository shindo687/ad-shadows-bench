# APBS trypsin–BPTI 结合能网格收敛

论文：Cooper CD, Bardhan JP, Barba LA, *A Biomolecular Electrostatics
Solver Using Python, GPUs and Boundary Elements That Can Handle
Solvent-Filled Cavities and Stern Layers*。

- Bohrium paper ID：`813186120975122433`
- DOI：`10.1016/j.cpc.2013.10.028`
- 数据 DOI：`10.6084/m9.figshare.799703`，CC BY
- Status: `host_replayed`
- Evidence class: `strict_paper_reproduction`
- Executor: `runtests.py`
- 原软件：APBS `3.4.1` 及其 `coulomb` 工具

## 复现

- 使用作者 Figshare 中 4,074 原子的 trypsin–BPTI 复合物、trypsin
  receptor 和 BPTI ligand PQR；
- 对三个体系分别计算溶剂态减均匀介质参考态的极性溶剂化能；
- 用 APBS `coulomb` 工具计算复合物减 receptor 和 ligand 的真空库仑
  能，并按蛋白介电常数 4 缩放；
- 按论文自由能循环组合完整结合能；
- 复现论文六点 APBS 收敛曲线的前四个网格：`129×129×97`、
  `161×161×129`、`193×193×161` 和 `257×257×193`；
- 完整四点、三体系曲线独立运行两次。

## 尚未复现

- `385×385×257` 和 `449×449×385` 两个最大 APBS 网格；
- 论文 PyGBe 单表面/多表面 GPU 曲线及原硬件性能比较；
- 论文所有外推图的重新拟合。

这是论文 trypsin–BPTI APBS 结合能曲线的部分复现，不是整篇论文完整
复现，也没有把两个延期网格记为已执行。

## 输入和输出

- `input/complex.pqr`、`receptor.pqr`、`ligand.pqr`：作者公开体系；
- `input/solv_manual.in`：作者公开的 APBS 溶剂化模板；
- `output/trypsin_bpti_convergence.tsv`：每个网格的三项溶剂化能、
  库仑结合项、完整结合能、论文值、差值、时间和峰值 RSS。

论文数值只公开到 `0.01–0.1 kJ/mol`；三项溶剂化能容差为
`0.2 kJ/mol`，组合结合能容差为 `0.5 kJ/mol`；四点结合能最大绝对差
为 `0.0214498 kJ/mol`。输入 SHA-256 清单摘要为
`84a3bb5cfbafeb67974ee1dc256f7a70c50597655d29734412479f2c516f9baf`。

## AD 相关性

原子坐标、电荷、半径、离子强度和介电常数连续地影响三项溶剂化能和
库仑项；结合能是天然标量目标。该自由能循环允许检查对复合物共享参数的
完整反向梯度，网格节点数是自然规模轴。

## 计算资源和用时

- 资源上限：串行体系计算，单个 APBS 进程最多 `8 CPU`；
- 首次四点完整自由能循环：`95.876 s`，峰值 RSS `2649.4 MiB`；
- 第二次独立重复运行：`98.053 s`，峰值 RSS `2649.7 MiB`，所有能量
  逐项一致；
- 最新逐网格峰值 RSS：`478.8`、`827.3`、`1371.6`、`2649.7 MiB`；
- Candidate imports/calls：`0/0`。

运行：

```bash
python runtests.py
```
