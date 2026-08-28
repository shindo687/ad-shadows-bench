# Rosetta ddg_monomer：T4 lysozyme 107L G44S

论文：Kellogg EH, Leaver-Fay A, Baker D, *Role of Conformational Sampling
in Computing Mutation-Induced Changes in Protein Structure and Stability*。

- DOI：`10.1002/prot.22921`
- Status: `source_acquired`
- Planned evidence class: `strict_paper_reproduction`
- 公开 benchmark：`https://github.com/Kortemme-Lab/ddg`
- 实验数据集：Kellogg，1,210 条记录、75 个 PDB

## 已获得

- `input/107L.pdb`：T4 lysozyme X-ray 结构；
- `input/record.json`：Kellogg 数据集 Record 1，链 A 的 G44S，实验
  `ΔΔG = -0.53 kcal/mol`（按 benchmark 符号约定）；
- `code/run_preminimization.py`：上游约束预最小化流程；
- `code/run_ddg.py`：论文 row-16 `ddg_monomer` 协议捕获。

这些紧凑文件的 SHA-256 清单摘要为
`266a0c90983c8b86334112959b182cc6633e34daa697df95e1049de5eeb7f62b`。
完整公开 `kellogg.json` 的 SHA-256 为
`3b6bf56dce73e0945deaab827c6a96f979be3f75689760299762d54e39b5a849`；
完整 JSON 没有重复放入本目录，`record.json` 已保存本案例需要的原始行和
来源哈希。

## 尚未复现

- 尚未安装/运行 `minimize_with_cst` 与 `ddg_monomer`，`output/` 为空；
- 尚未生成约束、预最小化结构以及 50 对 WT/突变体结构；
- 尚未计算 Rosetta `ΔΔG`，也没有与 `-0.53 kcal/mol` 比较；
- 尚未运行 1,210 条完整 Kellogg 基准。

论文生产协议不是快速单结构打分：预最小化通常每个结构 1–2 分钟，随后
每条记录默认生成 50 对 WT/突变体；上游说明单条小于 400 residues 的记录
仍可能需要 30 小时。`--test` 仅生成 2 对结构，结果明确不可用于论文分析，
因此后续只能把它作为安装正确性层，不能冒充论文规模。

## AD 相关性

固定 G44S 突变后，WT/突变体 Cartesian 坐标、主链/侧链扭转角、约束权重
和 score weights 都是连续参数；两组最低能结构的能量差是标量目标。参数
数、结构对数、最小化迭代数和数据集记录数都是自然规模轴。

## 计划运行资源

- 本地正确性层：上游 `--test`，最多 8 CPU，结果只检查流程和数值稳定性；
- 论文案例层：Record 1 的完整 50 对结构；
- 完整 1,210 条基准：集群任务，不能在本地 pilot 后写成已复现；
- Candidate imports/calls：`0/0`。

