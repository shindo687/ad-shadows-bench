# Rosetta 计算丙氨酸扫描：1A22 H18A

论文：Kortemme T, Baker D, *A Simple Physical Model for Binding Energy Hot
Spots in Protein–Protein Complexes*。

- Bohrium paper ID：`812441391916384256`
- DOI：`10.1073/pnas.202485799`
- Status: `source_acquired`
- Planned evidence class: `strict_paper_reproduction`
- 公开 benchmark：`https://github.com/Kortemme-Lab/ddg`

## 已获得

- `input/1A22_0001.pdb`：上游固定氢位置的人生长激素–受体复合物；
- `input/record.json`：hGH 链 A H18A，论文 Rosetta `ΔΔG = 1.84`，
  实验 `ΔΔG = -0.5`，并标记为真实界面残基；
- `input/mutation.resfile`：H18A；
- `input/pack.resfile`：默认不额外重排邻域的任务定义；
- `code/alascan.xml`：RosettaScripts `DdGScan`/`ddG`/`ReportToDB` 协议；
- `code/setup_alanine_scanning.py` 和 `interfaces_defs.py`：上游完整基准
  任务生成逻辑，确认 1A22 的 partner chains 为 A/B。

以上文件的 SHA-256 清单摘要为
`bd92da48d777113c81a7ccc1abe5f14398330a28ccb3503868e775227dff0540`。
完整 380 行公开数据表的 SHA-256 为
`05ea5c9093bcf6bd65afa53bd722ce931afcf94f32506656de47cd5a6d020c4f`。

## 尚未复现

- 尚未安装/运行 `rosetta_scripts`，所以 `output/` 为空；
- 尚未重新得到论文 `1.84` Rosetta energy-unit 结果；
- 尚未运行 19 个界面、380 条实验记录或其中 233 个真实界面突变；
- 尚未比较 `interface`、`score12`、`talaris2014` 和当前 score function
  的版本漂移。

源仓库说明完整计算丙氨酸扫描可在普通工作站以分钟级运行；这与
`ddg_monomer` 每条可能数十小时的生产协议不同。当前仍然只称为来源已
获得，不能因公开表已有 `DDG_calc` 就冒充本机原软件重放。

## AD 相关性

固定 H18A 后，侧链 rotamer/扭转角、局部坐标和 score weights 是连续参数；
bound/unbound energy difference 是标量目标。完整 233 个界面突变可以形成
批量实验损失，对 score weights 求统一梯度。

## 计划运行资源

- 单案例与完整基准均限制在最多 8 CPU；
- 保留 RosettaScripts 批量和 SQLite 输出能力；
- Candidate imports/calls：`0/0`。

