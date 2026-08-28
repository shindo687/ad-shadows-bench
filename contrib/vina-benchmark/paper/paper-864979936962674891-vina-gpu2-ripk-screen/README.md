# 来源记录：Vina-GPU 2.0 论文的原版 Vina 大规模对照

> **Sanitized snapshot boundary:** non-runnable historical evidence only.
> This tree omits this case's `runtests.py` and required source archive. The
> retained `case_runner.py` is not a runnable entry point in this snapshot.

论文：DOI: 10.1021/acs.jcim.2c01504；paper ID: 864979936962674891

- Status: `host_replayed`
- Evidence class: `public_project_reproduction`
- Executor: `runtests.py`
- Candidate imports/calls: `0/0`
- Tolerance: 保留的 `case_runner` 使用原案例数值容差；阈值见复现清单及 `output/reference/`。

## 复现范围

复现：

- 论文用 RIPK1 和 RIPK3 两个蛋白激酶对 9,125 个 DrugBank 分子进行虚拟筛选， 逐分子比较原版 AutoDock Vina、Vina-GPU、QuickVina 2、QuickVina-W 及三种 GPU 版本。补充材料包含两个靶点、每个 9,125 行的完整 docking score 表，共 18,250 个原版 Vina 大规模数值锚点。
- 论文报告 RIPK3 上原版 Vina 的完整筛选耗时 `154.38 h`，Vina-GPU+ 为 `2.55 h`；原版 Vina 平均 score 为 `-7.54 kcal/mol`。原版 top-3 为：
- - ACS Figshare article `22307534` 的 384 页完整补充表已经下载并通过发布者 MD5 `9e3975203ebf22e8bb9cdb77678bc93d` 校验。 - 论文时代 commit `342dd8a8432cdb1647c3dd13e4f2352fb96dbd10` 的本地归档包含 `2bm2` prepared receptor/ligand/config，以及 30 个 DrugBank PDBQT 小样本。 - `2bm2` 搜索盒中心为 `[40.415, 110.986, 82.673] Å`，尺寸 `30 × 30 × 30 Å`。
- 仓库小样本不是论文完整 9,125 分子库，且 30 个文件没有保留完整 DrugBank accession 映射。因此本地层级是公开项目复现；完整筛选层级保留论文分数和资源 来源，但在取得可合法使用的完整 DrugBank ligand bytes 前不宣称可重跑。
- 独立 oracle/formal 两次运行的完整 energy arrays 和 PDBQT output hashes 完全一致； formal 总 wall `73.67 s`，峰值 RSS `619,508 KiB`。这验证了真实 ligand 柔性增加时搜索成本显著上升，但不是 9,125 分子 RIPK 论文大规模复现。 验收容差为固定 seed 下科学 projection 与输出 hash 精确相等；所有 energy 有限 且按亲和力非降排序。
- 本地 public-project 层级现在完成；完整 RIPK1/RIPK3 层仍需合法 prepared receptor 与 DrugBank ligand bytes。

尚未复现：

- 论文报告规模：除上述已执行计算外，没有把论文其他图表或参数扫描计入本案例。
- 作者公开项目规模：除上述明确执行的配置外，作者项目中的其他示例、参数或数据集未在本案例运行。
- 整篇论文全部计算：未执行上述清单之外的其余计算。

## 输入

- `ci2c01504_si_001.pdf`：5599386 bytes；规范科学文件或参考数据。
- `paper-assets/`：36 个文件，843114 bytes；保留原有文件夹与原生格式。
- `vina-gpu2-paper-assets-342dd8a8.tar.gz`：197178 bytes；规范科学文件或参考数据。

## 输出

- `attempts/`：4 个文件，98982 bytes；保留原有文件夹与原生格式。
- `reference/`：2 个文件，7714 bytes；保留原有文件夹与原生格式。
- `result.json`：7429 bytes；规范科学文件或参考数据。
- 独立重复运行已通过；原记录未提供一个跨全部输出的统一最大差值，规范科学输出仅保留一份。

## 计算资源和用时

- CPU核数和进程数：cpu_allocation=1。
- GPU：未使用GPU。
- 峰值内存：peak_rss_KiB=619508。
- 正式运行时间：wall_seconds=73.66989251699852。

## 运行入口

`runtests.py` 是统一入口；它调用保留的 `case_runner.py` 核心，执行原科学计算和比较，并把规范结果写入 `output/`。

## 来源与校验

- 仓库小样本不是论文完整 9,125 分子库，且 30 个文件没有保留完整 DrugBank accession 映射。因此本地层级是公开项目复现；完整筛选层级保留论文分数和资源 来源，但在取得可合法使用的完整 DrugBank ligand bytes 前不宣称可重跑。

### 输入哈希与公开数值记录

<details><summary>已合并：expected/published-values.json</summary>

```json
{
  "candidate_calls": 0,
  "candidate_imports": 0,
  "large_scale": {
    "molecules_per_target": 9125,
    "original_vina_score_count": 18250,
    "ripk3_original_vina_mean_score_kcal_per_mol": -7.54,
    "ripk3_original_vina_top3": [
      {
        "drugbank_id": "DB14773",
        "score_kcal_per_mol": -13.3
      },
      {
        "drugbank_id": "DB06896",
        "score_kcal_per_mol": -13.0
      },
      {
        "drugbank_id": "DB11977",
        "score_kcal_per_mol": -13.0
      }
    ],
    "ripk3_original_vina_total_hours": 154.38,
    "ripk3_vina_gpu_plus_total_hours": 2.55,
    "targets": [
      "RIPK1",
      "RIPK3"
    ]
  },
  "local_project_tier": {
    "box_size_A": [
      30.0,
      30.0,
      30.0
    ],
    "center_A": [
      40.415,
      110.986,
      82.673
    ],
    "receptor": "2bm2_protein.pdbqt",
    "reference_ligand": "2bm2_ligand.pdbqt",
    "sample_ligands": 30
  },
  "paper_id": "864979936962674891",
  "schema_version": 1,
  "source": "ci2c01504_si_001.pdf"
}
```

</details>

<details><summary>已合并：inputs/SOURCE_MANIFEST.json</summary>

```json
{
  "candidate_calls": 0,
  "candidate_imports": 0,
  "doi": "10.1021/acs.jcim.2c01504",
  "files": [
    {
      "bytes": 197178,
      "members": 38,
      "path": "vina-gpu2-paper-assets-342dd8a8.tar.gz",
      "sha256": "775adfa782e1a415084a3f6dda9b7b46a6c84973ae239105179108756510b5a3"
    },
    {
      "bytes": 5599386,
      "figshare_article_id": 22307534,
      "figshare_file_id": 39680405,
      "md5": "9e3975203ebf22e8bb9cdb77678bc93d",
      "pages": 384,
      "path": "ci2c01504_si_001.pdf",
      "sha256": "4f495aa11f4b410eba041f289eadc52b85919237f37b7e8649bea2dacd27d5fc"
    }
  ],
  "licence": "Apache-2.0 for repository code and examples; CC-BY-NC-4.0 for the ACS Figshare supplement",
  "paper_id": "864979936962674891",
  "repository_commit": "342dd8a8432cdb1647c3dd13e4f2352fb96dbd10",
  "repository_commit_role": "Paper-era commit before acceptance and publication",
  "schema_version": 1,
  "source_repository": "https://github.com/DeltaGroupNJUPT/Vina-GPU-2.0",
  "supplement_doi": "10.1021/acs.jcim.2c01504.s001"
}
```

</details>

<details><summary>已合并：output.new/reference/published-values.json</summary>

```json
{
  "candidate_calls": 0,
  "candidate_imports": 0,
  "large_scale": {
    "molecules_per_target": 9125,
    "original_vina_score_count": 18250,
    "ripk3_original_vina_mean_score_kcal_per_mol": -7.54,
    "ripk3_original_vina_top3": [
      {
        "drugbank_id": "DB14773",
        "score_kcal_per_mol": -13.3
      },
      {
        "drugbank_id": "DB06896",
        "score_kcal_per_mol": -13.0
      },
      {
        "drugbank_id": "DB11977",
        "score_kcal_per_mol": -13.0
      }
    ],
    "ripk3_original_vina_total_hours": 154.38,
    "ripk3_vina_gpu_plus_total_hours": 2.55,
    "targets": [
      "RIPK1",
      "RIPK3"
    ]
  },
  "local_project_tier": {
    "box_size_A": [
      30.0,
      30.0,
      30.0
    ],
    "center_A": [
      40.415,
      110.986,
      82.673
    ],
    "receptor": "2bm2_protein.pdbqt",
    "reference_ligand": "2bm2_ligand.pdbqt",
    "sample_ligands": 30
  },
  "paper_id": "864979936962674891",
  "schema_version": 1,
  "source": "ci2c01504_si_001.pdf"
}
```

</details>
