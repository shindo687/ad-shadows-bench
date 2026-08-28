# APBS lysozyme 溶剂化能网格收敛

论文：Cooper CD, Bardhan JP, Barba LA, *A Biomolecular Electrostatics
Solver Using Python, GPUs and Boundary Elements That Can Handle
Solvent-Filled Cavities and Stern Layers*。

- Bohrium paper ID：`813186120975122433`
- DOI：`10.1016/j.cpc.2013.10.028`
- 数据 DOI：`10.6084/m9.figshare.799702`，CC BY
- Status: `host_replayed`
- Evidence class: `strict_paper_reproduction`
- Executor: `runtests.py`
- 原软件：APBS `3.4.1`（论文数据生成于 2013 年）

## 复现

- 使用作者 Figshare 中的 lysozyme PQR 和 APBS 输入；
- 在 0.15 M 单价盐、300 K、蛋白/溶剂介电常数 4/80 下计算极性
  溶剂化能；
- 复现论文 APBS 网格收敛曲线的前四个真实网格：
  `97×65×97`、`129×97×129`、`161×129×161` 和 `257×161×257`；
- 每个点都保留原版 APBS 批量网格求解能力，不拆成标量网格调用；
- 完整四点曲线独立运行两次。

## 尚未复现

- 论文 APBS 曲线最后三个网格：`385×257×385`、`449×385×449`、
  `513×449×513`；最大点约 118 M 网格节点，超过当前本机内存档；
- 论文 PyGBe GPU 曲线、Richardson 外推的重新拟合和 APBS/PyGBe
  原硬件性能比较；
- 论文 trypsin–BPTI 和 peptide–RNA 结果（另行建案例，不混入本目录）。

因此这里是论文 APBS lysozyme 收敛曲线的部分复现，不是整篇论文的完整
复现，也没有把未运行的三个最大网格写成已完成。

## 输入和输出

- `input/built_parse.pqr`：作者公开的 lysozyme 输入；
- `input/lys.in`：作者公开的 APBS 配置；
- `output/lysozyme_grid_convergence.tsv`：四个网格的新运行值、论文值、
  差值、时间和峰值 RSS。

论文能量只公开到 `0.1 kJ/mol`，因此数值容差为 `0.2 kJ/mol`；四点最大
绝对差为 `0.0487815 kJ/mol`。输入文件 SHA-256 清单摘要为
`c83efa0f2a6e4b18252302ff0bff7d906386e275462b99f83ef0b32e10a9413b`。

## AD 相关性

坐标、电荷、半径、离子强度和介电常数是连续输入，极性溶剂化能是标量
输出。可直接定义与实验或高分辨率外推值的损失，对大量原子/模型参数求
梯度；网格节点数是自然规模轴，可检查梯度与计算成本的收敛。

## 计算资源和用时

- 资源上限：单进程，最多 `8 CPU`；
- 首次四点曲线：`24.897 s`，峰值 RSS `2260.1 MiB`；
- 第二次独立重复运行：`22.827 s`，峰值 RSS `2260.2 MiB`，四点能量
  逐项一致；
- 最新 runner 逐点 RSS 为 `217.2`、`416.0`、`762.6`、`2260.1 MiB`；
- Candidate imports/calls：`0/0`。

运行：

```bash
python runtests.py
```
