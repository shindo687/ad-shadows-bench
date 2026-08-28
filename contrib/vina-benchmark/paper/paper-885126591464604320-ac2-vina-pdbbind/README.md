# 来源记录：AC2 论文中的 AutoDock Vina/PDBbind 基准

> **Sanitized snapshot boundary:** non-runnable historical evidence only.
> This tree omits this case's `runtests.py`, result archive, and compiled
> post-processing helper. The historical body below is not a current replay.

论文：DOI: 10.1021/acs.jcim.3c00054；paper ID: 885126591464604320

- Status: `host_replayed`
- Evidence class: `strict_paper_reproduction`
- Executor: `runtests.py`
- Candidate imports/calls: `0/0`
- Tolerance: 保留的 `case_runner` 使用原案例数值容差；阈值见复现清单及 `output/reference/`。

## 复现范围

复现：

- 这比单分子教程更适合作为科研性能测试：体系规模固定，搜索深度连续扩展， 同时保留完整 pose RMSD、相对 native score、pose 数和 CPU 时间。
- 已经下载并通过 Zenodo MD5 校验：
- 完整 `Struct_Params.tgz` 已在 `sichuan2` 下载并用发布者 MD5 `e4687292132e94ea60068fadc31cf978` 校验，SHA-256 为 `4ad8028151a023be42c5a7fb08139c2041960c2a81770c0d1ed51fa1b1fa48f8`，稳定路径是：
- `3udh` 在公开 `run_8e.csv` 中的锚点是：best/cl1/cl5/all RMSD 均为 `0.34 Å`， relative-native score `0.06`，98 个 pose，CPU time `0.05 min`。因此现在已有完整 本地输入和公开数值锚点。
- 正式复现使用 AutoDock Vina 1.2.7、commit `8eb40404...`、CPU=1、固定 seed `20260827`、盒中心 `[0,0,0]`、盒尺寸 `20 × 20 × 20 Å`、spacing `0.375 Å`、 exhaustiveness 8，并使用论文发布的 DockRMSD 二进制和重聚类脚本。
- | 科学量 | 论文 Vina 1.2.3 | 固定原版 1.2.7 | 差异 | 验收 | |---|---:|---:|---:|---| | 最佳 pose RMSD | 0.340 Å | 0.364 Å | +0.024 Å | PASS，低于论文定义的 2 Å 近天然阈值 | | 最佳 cluster 最小 RMSD | 0.340 Å | 0.364 Å | +0.024 Å | PASS | | 前五 cluster 最小 RMSD | 0.340 Å | 0.364 Å | +0.024 Å | PASS | | 全部 pose 最小 RMSD | 0.340 Å | 0.364 Å | +0.024 Å | PASS | | 最佳分数减 native 分数 | 0.060 kcal/mol | 0.071 kcal/mol | +0.011 kcal/mol | PASS | | pose 数 | 98 | 99 | +1 | PASS |
- 新原版的最佳亲和力是 `-7.393 kcal/mol`，native pose 总分为 `-7.464 kcal/mol`。99 个 pose 均含 17 个 ligand 原子，能量单调非降且所有数值 有限。固定 seed 的第二次独立运行生成完全相同的 `res.pdbqt` SHA-256：
- 正式 run 的 docking wall time 为约 `2.13 s`，包括 maps、native score、 DockRMSD 和聚类的完整 runner wall time 为约 `3.59 s`，峰值 RSS `623,928 KiB`。论文表的 CPU time 是 `0.05 min`，约 3 秒；两者处于同一量级， 但硬件和计时口径不同，因此不把它们相减作为性能回归判据。
- 实际计算规模：checks.all_poses_have_17_atoms=True。

尚未复现：

- 论文报告规模：除上述已执行计算外，没有把论文其他图表或参数扫描计入本案例。
- 作者公开项目规模：除上述明确执行的配置外，作者项目中的其他示例、参数或数据集未在本案例运行。
- 整篇论文全部计算：未执行上述清单之外的其余计算。

## 输入

- `README`：1321 bytes；规范科学文件或参考数据。
- `Results.tgz`：369299 bytes；规范科学文件或参考数据。
- `Scripts.tgz`：18680 bytes；规范科学文件或参考数据。
- `ac2-pdbbind-3udh-subset.tar.gz`：671131 bytes；规范科学文件或参考数据。
- `selected-3udh/`：17 个文件，3616097 bytes；保留原有文件夹与原生格式。
- `upstream-analysis-scripts/`：5 个文件，46548 bytes；保留原有文件夹与原生格式。

## 输出

- `attempts/`：7 个文件，718012 bytes；保留原有文件夹与原生格式。
- `reference/`：2 个文件，2911 bytes；保留原有文件夹与原生格式。
- `result.json`：25369 bytes；规范科学文件或参考数据。
- 独立重复运行已通过；原记录未提供一个跨全部输出的统一最大差值，规范科学输出仅保留一份。

## 计算资源和用时

- CPU核数和进程数：cpu_allocation=1。
- GPU：未使用GPU。
- 峰值内存：peak_rss_KiB=623928。
- 正式运行时间：dock_wall_seconds=2.1300141429992436。

## 运行入口

`runtests.py` 是统一入口；它调用保留的 `case_runner.py` 核心，执行原科学计算和比较，并把规范结果写入 `output/`。

## 来源与校验

- 论文、公开项目和数据身份已由旧来源记录合并到本README顶部及输入清单。

### 输入哈希与公开数值记录

<details><summary>已合并：expected/published-values.json</summary>

```json
{
  "candidate_calls": 0,
  "candidate_imports": 0,
  "case": "3udh",
  "data_doi": "10.5281/zenodo.7940100",
  "doi": "10.1021/acs.jcim.3c00054",
  "formal_acceptance": {
    "all_poses_min_rmsd_A_max": 2.0,
    "best_cluster_min_rmsd_A_max": 2.0,
    "best_five_clusters_min_rmsd_A_max": 2.0,
    "best_pose_rmsd_A_max": 2.0,
    "best_score_minus_native_abs_difference_kcal_per_mol_max": 1.0,
    "pose_count_max": 100,
    "pose_count_min": 80,
    "reason": "The paper did not publish its Vina random seed and used Vina 1.2.3, while this campaign pins 1.2.7. The formal scientific criterion is recovery of a near-native best pose, with exact numerical differences retained rather than hidden."
  },
  "paper_id": "885126591464604320",
  "published_protocol": {
    "box_size_A": [
      20.0,
      20.0,
      20.0
    ],
    "center_A": [
      0.0,
      0.0,
      0.0
    ],
    "cpu": 1,
    "energy_range_kcal_per_mol": 100.0,
    "exhaustiveness": 8,
    "ligand": "lig-rand.pdbqt",
    "num_modes": 100,
    "random_seed": null,
    "receptor": "protein.pdbqt",
    "reference_ligand": "lig.mol2"
  },
  "published_software": {
    "name": "AutoDock Vina",
    "version": "1.2.3"
  },
  "published_values": {
    "all_poses_min_rmsd_A": 0.34,
    "best_cluster_min_rmsd_A": 0.34,
    "best_five_clusters_min_rmsd_A": 0.34,
    "best_pose_rmsd_A": 0.34,
    "best_score_minus_native_score_kcal_per_mol": 0.06,
    "cpu_time_min": 0.05,
    "pose_count": 98
  },
  "schema_version": 1,
  "source_member": "Results/PDBbind-core-v2016/VINA/redock/run_8e.csv"
}
```

</details>

<details><summary>已合并：inputs/SOURCE_MANIFEST.json</summary>

```json
{
  "candidate_calls": 0,
  "candidate_imports": 0,
  "data_doi": "10.5281/zenodo.7940100",
  "doi": "10.1021/acs.jcim.3c00054",
  "files": [
    {
      "bytes": 1321,
      "md5": "f4afc9ea8c9025bfeac6f98a02ee9a99",
      "path": "README",
      "sha256": "cf691e5d00c558e211e5d2be806be83979595ed3c78bf70836b6cbb56e2f3552"
    },
    {
      "bytes": 18680,
      "md5": "445423799d8aa722fa1334c354e6b5c2",
      "path": "Scripts.tgz",
      "sha256": "7e2c70c2c8b61e27cec4818979c5ca68cd7766e651ec7d39bcccac871f32889f"
    },
    {
      "bytes": 369299,
      "md5": "0d21e4ad441f706b4de19a1fb5a83547",
      "path": "Results.tgz",
      "sha256": "287f7134200c90f0cc94b336d06b0e0227fd28ef64dcc8cf3682180a8bf39bea"
    },
    {
      "bytes": 671131,
      "derivation": "Exact 3udh directory plus published README/example-vina.inp/all.txt extracted from the MD5-verified Struct_Params.tgz archive",
      "path": "ac2-pdbbind-3udh-subset.tar.gz",
      "sha256": "ff5c69673a895c47860ea18c1cff7f2434561253de31a82b4cafc9ab573dfc51"
    }
  ],
  "full_archive": {
    "acquisition_status": "verified_remote_and_minimum_case_extracted",
    "bytes": 272975600,
    "download_url": "https://zenodo.org/api/records/7940100/files/Struct_Params.tgz/content",
    "downloaded_to_local_workspace": false,
    "md5": "e4687292132e94ea60068fadc31cf978",
    "path": "Struct_Params.tgz",
    "remote_path": "<remote-cpu-environment>:<external-path>",
    "sha256": "4ad8028151a023be42c5a7fb08139c2041960c2a81770c0d1ed51fa1b1fa48f8"
  },
  "licence": "CC-BY-4.0",
  "paper_id": "885126591464604320",
  "schema_version": 1,
  "zenodo_record": 7940100
}
```

</details>

<details><summary>已合并：output.new/reference/published-values.json</summary>

```json
{
  "candidate_calls": 0,
  "candidate_imports": 0,
  "case": "3udh",
  "data_doi": "10.5281/zenodo.7940100",
  "doi": "10.1021/acs.jcim.3c00054",
  "formal_acceptance": {
    "all_poses_min_rmsd_A_max": 2.0,
    "best_cluster_min_rmsd_A_max": 2.0,
    "best_five_clusters_min_rmsd_A_max": 2.0,
    "best_pose_rmsd_A_max": 2.0,
    "best_score_minus_native_abs_difference_kcal_per_mol_max": 1.0,
    "pose_count_max": 100,
    "pose_count_min": 80,
    "reason": "The paper did not publish its Vina random seed and used Vina 1.2.3, while this campaign pins 1.2.7. The formal scientific criterion is recovery of a near-native best pose, with exact numerical differences retained rather than hidden."
  },
  "paper_id": "885126591464604320",
  "published_protocol": {
    "box_size_A": [
      20.0,
      20.0,
      20.0
    ],
    "center_A": [
      0.0,
      0.0,
      0.0
    ],
    "cpu": 1,
    "energy_range_kcal_per_mol": 100.0,
    "exhaustiveness": 8,
    "ligand": "lig-rand.pdbqt",
    "num_modes": 100,
    "random_seed": null,
    "receptor": "protein.pdbqt",
    "reference_ligand": "lig.mol2"
  },
  "published_software": {
    "name": "AutoDock Vina",
    "version": "1.2.3"
  },
  "published_values": {
    "all_poses_min_rmsd_A": 0.34,
    "best_cluster_min_rmsd_A": 0.34,
    "best_five_clusters_min_rmsd_A": 0.34,
    "best_pose_rmsd_A": 0.34,
    "best_score_minus_native_score_kcal_per_mol": 0.06,
    "cpu_time_min": 0.05,
    "pose_count": 98
  },
  "schema_version": 1,
  "source_member": "Results/PDBbind-core-v2016/VINA/redock/run_8e.csv"
}
```

</details>
