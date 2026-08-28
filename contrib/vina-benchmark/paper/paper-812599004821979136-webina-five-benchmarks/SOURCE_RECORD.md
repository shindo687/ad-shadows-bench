# 来源记录：Webina 论文的五个原版 Vina 重对接基准

> **Sanitized snapshot boundary:** non-runnable historical evidence only.
> The retained `runtests.py` requires the removed
> `inputs/webina-paper-assets-3fd87d2c.tar.gz`. The historical body below is
> not a current replay or runnable-delivery claim.

- Status: `partial_replay`
- Evidence class: `strict_paper_reproduction_target`
- Executor: `runtests.py`
- 原版复现：**4/5 PASS；1/5 不可复现**
- Bohrium/LKM paper ID：`812599004821979136`
- 论文：J. Kochnev 等，*Webina: an Open-Source Library and Web App that Runs
  AutoDock Vina Entirely in the Web Browser*
- DOI：<https://doi.org/10.1093/bioinformatics/btaa579>
- PMCID：`PMC7575045`
- 论文代码：<https://github.com/durrantlab/webina>
- 代码许可：Apache-2.0
- Candidate imports/calls：`0/0`

## 科研任务与论文数值

论文为了验证 WebAssembly 移植没有改变 Vina 的科研结果，选择了五个结构和功能
差异明显、配体均为临床药物的蛋白–配体复合物，并用原版 AutoDock Vina 1.1.2
和 Webina 在完全相同的 seed 与参数下重对接。论文的原版 Vina 行为如下：

| PDB | 蛋白/配体 | Vina 最佳 pose RMSD | Vina score | Vina 时间 |
|---|---|---:|---:|---:|
| `1HWL` | HMG-CoA reductase / rosuvastatin | 0.8 Å | -8.1 kcal/mol | 22.3 s |
| `2P16` | factor Xa / apixaban | 1.3 Å | -10.1 kcal/mol | 14.3 s |
| `3LN1` | COX-2 / celecoxib | 0.6 Å | -12.0 kcal/mol | 8.9 s |
| `4LL3` | HIV protease / darunavir | 2.3 Å | -9.9 kcal/mol | 45.0 s |
| `4TZ4` | cereblon / S-lenalidomide | 2.3 Å | -6.5 kcal/mol | 4.0 s |

所有运行使用 `20 × 20 × 20 Å` 搜索盒、exhaustiveness 8、seed
`123456789` 和 4 CPU；盒中心逐体系公开。RMSD 由 Open Babel `obrms` 相对晶体
pose 计算。五项原版总时间为 94.5 秒，但该时间来自 2018 MacBook Pro，后续
本项目只把它作为论文资源锚点，不与本机 wall time 直接相减。

## 已获得的完整输入

仓库 commit `3fd87d2c4bc469dd8f4737218e7c174060fdb49f` 是首次加入论文案例文件的
manuscript-assets commit。本地归档包含五套 prepared receptor/ligand PDBQT 和
参数文件，还包含论文的 LARP1 与 PARP-1 科研示例。归档 SHA-256：

```text
a5cb9f033a1cb3f912d10e491f85e012300bc6d749ab6dcab1a296327cf1b45f
```

五个原始晶体 PDB 也已从 RCSB 本地化并逐文件记录 hash，用于提取已知 pose 和
重算 RMSD。论文全文 XML、5.87 MB 补充材料和来源 manifest 均在 `inputs/`。

## 原版 API 与 AD 相关性

该工作流真实组合了 `set_receptor()`、`set_ligand_from_file()`、
`compute_vina_maps()`、`dock()`、`poses()` 和 `energies()`。固定 PDBQT 拓扑后，
配体平移、旋转、扭转角、受体坐标和 score weights 都是有意义的连续输入；
最佳 pose 能量、固定 pose 打分和 RMSD 是连续科学输出。随机搜索与 top-pose
选择本身仍须与固定 pose 的普通 AD 分开。

## 固定原版运行结果

五项均已用 Vina 1.2.7、CPU=1、论文 seed/box/exhaustiveness 运行，完整 energies、
poses、图同构重原子 RMSD 和资源保存在 `fresh-output.json`。

| PDB | 论文 score | 新原版 score | 论文 RMSD | 新原版 RMSD | docking wall | 结果 |
|---|---:|---:|---:|---:|---:|---|
| `3LN1` | -12.0 | -12.024 | 0.600 Å | 0.618 Å | 14.90 s | PASS |
| `2P16` | -10.1 | -10.085 | 1.300 Å | 1.323 Å | 25.42 s | PASS |
| `1HWL` | -8.1 | -8.285 | 0.800 Å | 0.998 Å | 48.93 s | PASS |
| `4LL3` | -9.9 | -9.842 | 2.300 Å | 2.260 Å | 81.21 s | PASS |
| `4TZ4` | -6.5 | -7.644 | 2.300 Å | 5.931 Å | 7.16 s | REPRODUCIBILITY DRIFT |

五体系总 scientific wall 为 `181.03 s`，峰值 RSS `657,832 KiB`。RMSD 使用固定
受体坐标系中的元素标记分子图同构，不做刚体对齐；前三项另用 Open Babel
`obrms` 逐字核对，数值一致。

为排除 1.2.7 版本因素，`4TZ4` 又用归档的原版 Vina 1.1.2、论文 4 CPU 和相同
seed/box 重跑：score `-6.2 kcal/mol`，RMSD `6.149 Å`。它仍不复现论文
`-6.5/2.3`，说明差异不能只归因于 Vina 版本，更可能涉及论文 macOS 编译/线程
轨迹或未归档 reference/preparation。该项不通过放宽容差处理。

另外下载并核对了 wwPDB versioned archive 的 4TZ4 v1：其 19 个 LVY 重原子坐标
与当前 PDB 逐项完全相同，因此 2023 年之后的 PDB 修订不是原因。完整排除过程见
`DIAGNOSIS_4TZ4.md`。

因此本论文提供四个通过的严格科学体系，但父级五体系集合保持
`host_replayed_partial`，不把 4TZ4 冒充完成。

## 后续顺序

1. `3LN1`、`2P16`、`1HWL`、`4LL3` 已完成。
2. `4TZ4` 需要论文作者的确切 known-pose/preparation bytes 或原 macOS build 才能
   继续归因。
3. 可另选 LARP1 或 PARP-1 作为更接近实际研究问题的扩展。
