# 来源记录：HTHQ-GNINA 论文中的十靶点原版 Vina 筛选

> **Sanitized snapshot boundary:** non-runnable historical evidence only.
> This tree omits this case's `runtests.py` and required reconstruction manifest.
> The historical body below is preserved as source evidence, not a current
> replay or runnable-delivery claim.

论文：DOI: 10.3390/molecules30163361；paper ID: 1162457460435320832

- Status: `host_replayed`
- Evidence class: `paper_seeded_derived_case`
- Executor: `runtests.py`
- Candidate imports/calls: `0/0`
- Tolerance: 保留的 `case_runner` 使用原案例数值容差；阈值见复现清单及 `output/reference/`。

## 复现范围

复现：

- 论文用 YASARA 25.1.13 在 pH 7.4 清理和质子化蛋白，再用 AutoDockTools 1.5.7 生成 PDBQT；作者没有发布 prepared receptor/ligand PDBQT。因此本记录保存了 完整论文输出、SMILES、PDB、chain、网格和准备方法，但不能声称拥有论文逐字节 输入。后续使用公开工具重建的 SYK PDBQT 必须标为 `paper_seeded_derived_case`， 并把 preparation drift 与 Vina 版本 drift 分开。
- 使用公开 PDB-REDO `3EMG`，提取 chain A 和 ligand `685`；由 Open Babel 3.1.0 在 pH 7.4 生成 rigid receptor/ligand PDBQT。该 preparation 与论文的 YASARA/ADT 路径不同，完整命令、warning 和 hashes 保存在 `RECONSTRUCTION_MANIFEST.json`。
- 独立 oracle/formal 两次输出完全一致；formal docking wall `96.85 s`，完整流程 `97.94 s`，峰值 RSS `589,764 KiB`。该结果证明公开工具重建仍几乎精确恢复论文 科学结论，但证据等级保持 paper-derived，不升级为严格论文输入。 验收容差为 RMSD 不高于 `2 Å`、相对论文 pK 绝对差不高于 `1.5`，同时固定 seed 的 current-original projection 必须精确复现。
- 实际计算规模：fresh.rmsd_atom_count=28。

尚未复现：

- 论文报告规模：除上述已执行计算外，没有把论文其他图表或参数扫描计入本案例。
- 作者公开项目规模：除上述明确执行的配置外，作者项目中的其他示例、参数或数据集未在本案例运行。
- 整篇论文全部计算：未执行上述清单之外的其余计算；派生案例不代表独立复现整篇论文。

## 输入

- `PMC12388557-fullTextXML.xml`：119905 bytes；规范科学文件或参考数据。
- `hthq-gnina-paper-data-04204039.tar.gz`：448341 bytes；规范科学文件或参考数据。
- `molecules-3791594-supplementary.pdf`：1517516 bytes；规范科学文件或参考数据。
- `reconstructed-3emg/`：4 个文件，379892 bytes；保留原有文件夹与原生格式。
- `targets/`：2 个文件，406394 bytes；保留原有文件夹与原生格式。

## 输出

- `attempts/`：1 个文件，34686 bytes；保留原有文件夹与原生格式。
- `reference/`：2 个文件，4155 bytes；保留原有文件夹与原生格式。
- `result.json`：5595 bytes；规范科学文件或参考数据。
- 独立重复运行已通过；原记录未提供一个跨全部输出的统一最大差值，规范科学输出仅保留一份。

## 计算资源和用时

- CPU核数和进程数：cpu_allocation=1。
- GPU：未使用GPU。
- 峰值内存：peak_rss_KiB=589764。
- 正式运行时间：wall_seconds=97.93753440799992。

## 运行入口

`runtests.py` 是统一入口；它调用保留的 `case_runner.py` 核心，执行原科学计算和比较，并把规范结果写入 `output/`。

## 来源与校验

- 仓库 README 写 decoy 失败为 172，但对冻结 CSV 的直接 `#NUM!` 计数是 171； 两者的差异保留在来源记录中，不自行改写数据。

### 输入哈希与公开数值记录

<details><summary>已合并：expected/published-values.json</summary>

```json
{
  "candidate_calls": 0,
  "candidate_imports": 0,
  "formal_acceptance": {
    "near_native_rmsd_A_max": 2.0,
    "reason": "The prepared YASARA/AutoDockTools bytes were not published. This disclosed derived reconstruction uses Open Babel at pH 7.4 and therefore checks near-native recovery and bounded pK drift while retaining exact differences.",
    "vina_pK_abs_difference_max": 1.5
  },
  "paper_original": "AutoDock Vina 1.2.5",
  "protocol": {
    "exhaustiveness": 32,
    "ligand_preparation": "Open Babel 3.1.1 at pH 7.4 plus xTB 6.7.1 ALPB water optimization",
    "protein_preparation": "YASARA 25.1.13 Clean > All at pH 7.4, followed by AutoDockTools 1.5.7 PDBQT conversion"
  },
  "published_csv_counts": {
    "decoys": 4000,
    "experimental_ligands": 13144,
    "finite_vina_scores": 16960,
    "observed_vina_failures": 184
  },
  "redocking": [
    {
      "chain": "B",
      "pdb": "6O4W",
      "rmsd_A": 1.19,
      "target": "Acetylcholinesterase",
      "vina_pK": 7.61
    },
    {
      "chain": "C",
      "pdb": "2XYN",
      "rmsd_A": 6.54,
      "target": "Tyrosine-protein kinase ABL2",
      "vina_pK": 5.99
    },
    {
      "chain": "A",
      "pdb": "4HT2",
      "rmsd_A": 6.78,
      "target": "Carbonic anhydrase II",
      "vina_pK": 4.57
    },
    {
      "chain": "A",
      "pdb": "3EMG",
      "rmsd_A": 1.04,
      "target": "SYK kinase",
      "vina_pK": 6.29
    },
    {
      "chain": "B",
      "pdb": "4DJW",
      "rmsd_A": 7.31,
      "target": "Beta-secretase 1",
      "vina_pK": 5.95
    },
    {
      "chain": "A",
      "pdb": "1KE9",
      "rmsd_A": 1.96,
      "target": "Cyclin-dependent kinase 2",
      "vina_pK": 6.52
    },
    {
      "chain": "A",
      "pdb": "5OLH",
      "rmsd_A": 8.33,
      "target": "Adenosine A2a receptor",
      "vina_pK": 6.04
    },
    {
      "chain": "B",
      "pdb": "7BVQ",
      "rmsd_A": 6.23,
      "target": "Dopamine D3 receptor",
      "vina_pK": 4.74
    },
    {
      "chain": "A",
      "pdb": "4O09",
      "rmsd_A": 0.95,
      "target": "HSP90alpha",
      "vina_pK": 8.19
    },
    {
      "chain": "B",
      "pdb": "5EDU",
      "rmsd_A": 7.3,
      "target": "HDAC 6",
      "vina_pK": 4.79
    }
  ],
  "schema_version": 1,
  "selected_syk": {
    "box_size_A": [
      22.0,
      30.0,
      26.0
    ],
    "center_A": [
      17.324,
      40.93,
      9.178
    ],
    "chain": "A",
    "decoys": 400,
    "experimental_ligands": 80,
    "ligand_resname": "685",
    "pdb": "3EMG"
  }
}
```

</details>

<details><summary>已合并：inputs/SOURCE_MANIFEST.json</summary>

```json
{
  "candidate_calls": 0,
  "candidate_imports": 0,
  "doi": "10.3390/molecules30163361",
  "files": [
    {
      "bytes": 448341,
      "members": 4,
      "path": "hthq-gnina-paper-data-04204039.tar.gz",
      "sha256": "9bd9ccffa8bf54d9df45978715495898f538eb630c69fefcb9af3e01eede09d5"
    },
    {
      "bytes": 119905,
      "path": "PMC12388557-fullTextXML.xml",
      "sha256": "3a7a4550e90b33db88375237456eee8154d88846df6a2b572cb648aa365f7e4b"
    },
    {
      "bytes": 1517516,
      "path": "molecules-3791594-supplementary.pdf",
      "sha256": "e24b8cd9a48962734f4d3f53072ec3aa86533c5b50e399062a7c2da9f0f90360"
    }
  ],
  "licence": "Article is CC-BY-4.0; the GitHub data repository has no explicit LICENSE file, so retain internal provenance and do not infer a redistribution licence",
  "paper_data_shape": {
    "decoys": 4000,
    "experimental_ligands": 13144,
    "finite_vina_scores": 16960,
    "targets": 10,
    "vina_failures": 184
  },
  "paper_id": "1162457460435320832",
  "pmcid": "PMC12388557",
  "repository_commit": "04204039c9a911afe390c3c6fb61d99f5606ba82",
  "repository_commit_role": "Initial data release cited by the paper; later commits change references only",
  "schema_version": 1,
  "selected_target_sources": [
    {
      "path": "targets/3emg_pdb-redo_final.pdb",
      "sha256": "3c2780a624afddb3133e0302ddcd65e84546ceeb02b8984d1d622f79edfa7a8c",
      "source": "https://pdb-redo.eu/db/3emg/3emg_final.pdb"
    },
    {
      "path": "targets/3EMG_rcsb.pdb",
      "sha256": "5414836b0685139e5483f0b34215f75525e4d24b20d805f5566b23e6a8445942",
      "source": "https://files.rcsb.org/download/3EMG.pdb"
    }
  ],
  "source_repository": "https://github.com/rocco-b/HTHQ-GNINA"
}
```

</details>

<details><summary>已合并：inputs/reconstructed-3emg/RECONSTRUCTION_MANIFEST.json</summary>

```json
{
  "candidate_calls": 0,
  "candidate_imports": 0,
  "classification": "paper_seeded_derived_input_reconstruction",
  "commands": [
    {
      "command": [
        "<external-path>",
        "<external-path>",
        "-O",
        "<external-path>",
        "-xr",
        "-p",
        "7.4"
      ],
      "output": "==============================\n*** Open Babel Warning  in PerceiveBondOrders\n  Failed to kekulize aromatic bonds in OBMol::PerceiveBondOrders (title is <external-path>\n\n1 molecule converted\n",
      "returncode": 0
    },
    {
      "command": [
        "<external-path>",
        "<external-path>",
        "-O",
        "<external-path>",
        "-p",
        "7.4"
      ],
      "output": "1 molecule converted\n",
      "returncode": 0
    }
  ],
  "files": {
    "3emg-685-A-ligand.pdb": {
      "bytes": 2276,
      "sha256": "c826db61415469fda45c6939284830de55db0617c735e8cd3eed2a0882b24f0a"
    },
    "3emg-685-A-ligand.pdbqt": {
      "bytes": 3635,
      "sha256": "6942caa4414903905e45295bcac39583585f61b66e40717be2b979546501a523"
    },
    "3emg-chain-A-protein.pdb": {
      "bytes": 168569,
      "sha256": "0b789bc52529f4b48abcd77284e9f81842169df71b06d13a95775d975d52f857"
    },
    "3emg-chain-A-receptor.pdbqt": {
      "bytes": 205412,
      "sha256": "8ac16e4a0fed7834e784ccbf0d16cb51cc5522a6fcfebaa94a89af22a01468c2"
    }
  },
  "paper_difference": "The paper used YASARA 25.1.13 followed by AutoDockTools 1.5.7; those prepared bytes were not published.",
  "preparation": "Open Babel 3.1.0 wheel binaries, pH 7.4; receptor rigid (-xr)",
  "schema_version": 1,
  "selection": "chain A ATOM records; HETATM residue 685 chain A",
  "source": "inputs/targets/3emg_pdb-redo_final.pdb",
  "source_sha256": "3c2780a624afddb3133e0302ddcd65e84546ceeb02b8984d1d622f79edfa7a8c"
}
```

</details>

<details><summary>已合并：output.new/reference/published-values.json</summary>

```json
{
  "candidate_calls": 0,
  "candidate_imports": 0,
  "formal_acceptance": {
    "near_native_rmsd_A_max": 2.0,
    "reason": "The prepared YASARA/AutoDockTools bytes were not published. This disclosed derived reconstruction uses Open Babel at pH 7.4 and therefore checks near-native recovery and bounded pK drift while retaining exact differences.",
    "vina_pK_abs_difference_max": 1.5
  },
  "paper_original": "AutoDock Vina 1.2.5",
  "protocol": {
    "exhaustiveness": 32,
    "ligand_preparation": "Open Babel 3.1.1 at pH 7.4 plus xTB 6.7.1 ALPB water optimization",
    "protein_preparation": "YASARA 25.1.13 Clean > All at pH 7.4, followed by AutoDockTools 1.5.7 PDBQT conversion"
  },
  "published_csv_counts": {
    "decoys": 4000,
    "experimental_ligands": 13144,
    "finite_vina_scores": 16960,
    "observed_vina_failures": 184
  },
  "redocking": [
    {
      "chain": "B",
      "pdb": "6O4W",
      "rmsd_A": 1.19,
      "target": "Acetylcholinesterase",
      "vina_pK": 7.61
    },
    {
      "chain": "C",
      "pdb": "2XYN",
      "rmsd_A": 6.54,
      "target": "Tyrosine-protein kinase ABL2",
      "vina_pK": 5.99
    },
    {
      "chain": "A",
      "pdb": "4HT2",
      "rmsd_A": 6.78,
      "target": "Carbonic anhydrase II",
      "vina_pK": 4.57
    },
    {
      "chain": "A",
      "pdb": "3EMG",
      "rmsd_A": 1.04,
      "target": "SYK kinase",
      "vina_pK": 6.29
    },
    {
      "chain": "B",
      "pdb": "4DJW",
      "rmsd_A": 7.31,
      "target": "Beta-secretase 1",
      "vina_pK": 5.95
    },
    {
      "chain": "A",
      "pdb": "1KE9",
      "rmsd_A": 1.96,
      "target": "Cyclin-dependent kinase 2",
      "vina_pK": 6.52
    },
    {
      "chain": "A",
      "pdb": "5OLH",
      "rmsd_A": 8.33,
      "target": "Adenosine A2a receptor",
      "vina_pK": 6.04
    },
    {
      "chain": "B",
      "pdb": "7BVQ",
      "rmsd_A": 6.23,
      "target": "Dopamine D3 receptor",
      "vina_pK": 4.74
    },
    {
      "chain": "A",
      "pdb": "4O09",
      "rmsd_A": 0.95,
      "target": "HSP90alpha",
      "vina_pK": 8.19
    },
    {
      "chain": "B",
      "pdb": "5EDU",
      "rmsd_A": 7.3,
      "target": "HDAC 6",
      "vina_pK": 4.79
    }
  ],
  "schema_version": 1,
  "selected_syk": {
    "box_size_A": [
      22.0,
      30.0,
      26.0
    ],
    "center_A": [
      17.324,
      40.93,
      9.178
    ],
    "chain": "A",
    "decoys": 400,
    "experimental_ligands": 80,
    "ligand_resname": "685",
    "pdb": "3EMG"
  }
}
```

</details>
