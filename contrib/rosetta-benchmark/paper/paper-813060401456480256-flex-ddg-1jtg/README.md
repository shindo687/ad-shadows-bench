# Rosetta Flex ddG：1JTG 蛋白–蛋白界面突变

论文：Barlow KA et al., *Flex ddG: Rosetta Ensemble-Based Estimation of
Changes in Protein–Protein Binding Affinity upon Mutation*。

- Bohrium paper ID：`813060401456480256`
- DOI：`10.1021/acs.jpcb.7b11367`
- Status: `source_acquired`
- Planned evidence class: `strict_paper_reproduction`
- 公开项目：`https://github.com/Kortemme-Lab/flex_ddG_tutorial`
- 上游 commit：`2bef78cf4ee92877070434ee3be5fec3f5812eec`
- 许可：MIT

## 已获得

- `input/1JTG_AB.pdb`：论文教程的蛋白复合物；
- `input/mutations.*`：界面突变定义以及野生型对照；
- `input/chains_to_move.txt`：结合自由能计算中的界面链定义；
- `code/ddG-backrub.xml`：Backrub、野生型/突变体最小化及界面能计算；
- `code/run_example_1.py`：上游原始启动脚本；
- `code/analyze_flex_ddG.py`：从 Rosetta SQLite 输出计算 WT/突变体
  `ΔG` 和 `ΔΔG` 的上游分析代码。

以上文件的 SHA-256 清单摘要为
`cb2442f2bd1309109ca60afd245b9df8c726865971d69dc68446b910afe1b59e`。

## 尚未复现

- 尚未运行 Rosetta，因此 `output/` 为空；
- 尚未生成 Backrub ensemble、WT/突变体最小化结构、SQLite 输出和
  `ΔΔG`；
- 论文生产设置要求每个突变至少 35 条独立轨迹、每条 35,000 次
  Backrub trial 和最多 5,000 次梯度最小化；教程的 10 trial/5 iteration
  仅是快速演示，不能冒充论文规模；
- 尚未复现整套 SKEMPI 基准和论文 GAM 重加权结果。

当前阻塞是缺少已安装且许可合规的 `rosetta_scripts` 原软件。最新
PyRosetta 包不能自动等同于包含全部命令行应用的 Rosetta 发行版，因此在
实际验证前不提供 `runtests.py`，也不声称任何原软件数值。

## AD 相关性

固定突变身份后，Backrub 角度、主链/侧链扭转角、Cartesian 坐标和 score
weights 都是连续参数；WT/突变体 ensemble-averaged interface `ΔΔG` 是天然
标量目标。论文生产规模还提供轨迹数、Backrub 步数和最小化迭代数三条
自然规模轴。

## 计划运行资源

- 本地正确性层：教程 quick settings，预计单进程、最多 8 CPU；
- 论文生产层：至少 35 条独立轨迹，适合后续集群队列；
- Candidate imports/calls：`0/0`。

