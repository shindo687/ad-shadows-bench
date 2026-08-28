# APBS 蛋白–RNA 结合能的盐浓度依赖

论文：García-García C, Draper DE, *Electrostatic Interactions in a
Peptide–RNA Complex*。

- Bohrium paper ID：`812394754879782914`
- DOI：`10.1016/S0022-2836(03)00615-6`
- Status: `host_replayed`
- Evidence class: `paper_seeded_derived_case`
- Executor: `runtests.py`
- 原软件：APBS `3.4.1`
- 输入来源：论文作者提供并随 APBS 3.4.1 发布的最小化结构

APBS 官方文档说明本案例“沿用论文计算”。现有证据能确认论文的 PB 科学
任务、作者结构和 APBS 重建流程，但尚不能确认原论文直接调用了 APBS，
所以不计为严格的“论文使用 APBS”复现。

## 复现

- 使用 998 原子的复合物、379 原子的肽和 619 原子的 RNA；
- 在 `0.025–0.800 M` 的 18 个 KCl 浓度上分别运行非线性
  Poisson–Boltzmann 聚焦计算；
- 计算复合物减去肽和 RNA 的静电结合能曲线；
- 对 `ΔG`–`ln[KCl]` 曲线拟合有效结合离子数；
- 两次独立运行的 18 个结合能逐项一致。

## 尚未复现

- 论文的实验滴定原始数据；
- 论文中的全部结构变体和全部热力学分析；
- 旧版 UHBD/PB 参数化下的所有对照值。

## 输入和输出

- `input/model_outNB.pqr`：蛋白–RNA 复合物；
- `input/model_outNpep.pqr`：肽；
- `input/model_outBoxB19.pqr`：RNA；
- `input/template.in`：与 APBS 论文案例相同的三体系非线性 PB 输入模板；
- `output/salt_binding_curve.tsv`：18 个盐浓度上的新运行值和 APBS 3.0
  归档值，单位 `kJ/mol`。

为避免保存约 108 个与本案例数值断言无关的 DX 网格，runner 只移除了
模板中的 `write qdens/ndens` 行；网格、边界条件、三体系能量和结合能
计算不变。全部输入的 SHA-256 清单摘要为
`17b9818723d555b443afbc5f47f8dc28a14cecc493fb925bc12e3d3323a9b199`。

18 点与 APBS 3.0 归档曲线的最大绝对差为 `1e-10 kJ/mol`；拟合得到
`d(ΔG)/d ln[KCl] = 11.2820816 kJ/mol`。能量验收容差为
`1e-8 kJ/mol`。

## AD 相关性

离子强度、离子半径、溶剂/溶质介电常数、原子电荷、半径和坐标均为
连续输入；18 点结合能曲线、盐浓度斜率或与实验曲线的加权误差可作为
连续输出/标量目标。这是参数拟合、盐敏感性和结构–电荷联合优化的直接
工作负载。

## 计算资源和用时

- 资源上限：`1` 个进程，最多 `8 CPU`；
- 首次完整曲线：`79.365 s`，峰值 RSS `305.3 MiB`；
- 第二次独立重复运行：`96.165 s`，峰值 RSS `305.3 MiB`，18 点逐项一致；
- Candidate imports/calls：`0/0`。

运行：

```bash
python runtests.py
```
