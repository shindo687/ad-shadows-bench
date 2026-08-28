# APBS/AESOP：植物 LTP 电势相似性与丙氨酸扫描

论文：Harrison RES et al., *AESOP: A Python Library for Investigating
Electrostatics in Protein Interactions*。

- Bohrium paper ID：`813137935204352001`
- DOI：`10.1016/j.bpj.2017.04.005`
- Status: `source_acquired`
- Planned evidence class: `strict_paper_reproduction`
- 公开项目：`https://github.com/rohithmohan/aesop`
- 上游 commit：`5706aa538cbfe7e91158f9367bcac69c6facf7b6`

## 已获得

- `input/1MZL.pdb`、`SCA1.pdb`、`SCA3.pdb`：AESOP 官方植物 lipid
  transfer protein 示例；
- `code/run_ltp_ex1.py`：三种结构的 APBS 电势网格、两两 electrostatic
  similarity distance（ESD）和 electrostatic similarity index（ESI）；
- `code/run_ltp_ex2.py`：1MZL 全离子化残基丙氨酸扫描；
- `code/aesop.py`：论文公开的 AESOP 原始实现，含 `calcDX`、批量 APBS、
  Coulomb、突变库和结合自由能路径。

以上文件的 SHA-256 清单摘要为
`bbb850f2573e8920cde794069acdeaa515e79f7406fdc9e9eceebeba7d5e6c54`。

## 尚未复现

- 尚未运行 AESOP/APBS，因此 `output/` 为空；
- 尚未生成 PQR、DX、电势距离矩阵、ESI 网格和丙氨酸突变库；
- 尚未验证论文 Python 2.7 AESOP 与当前 APBS 3.4.1/PDB2PQR 的版本漂移；
- 官方示例未保存数值 ESD oracle，只有工作流和示例图；严格数值验收需要
  先在论文参考环境或可核对的已发表 LTP 表上建立 oracle。

这里保存的是论文公开的可执行源和完整科学输入，不把“源码拿到”写成
“原软件已复现”。后续优先用最新稳定 PDB2PQR/APBS 跑通；若 AESOP 的
Python 2 语法或旧输入格式不兼容，再对齐论文环境，并同时保留 3.4.1 的
直接 APBS 重放结果。

## AD 相关性

原子坐标、电荷、半径、介电常数和盐浓度是连续输入；ESD、ESI、电势
网格和突变前后结合自由能是连续输出。可定义蛋白家族电势相似性损失或
突变结合能目标，对大量电荷/半径/结构参数求梯度。结构数、突变数和网格
节点数是自然规模轴。

## 计划运行资源

- 正确性层：三结构 ESD/ESI，单机不超过 8 CPU；
- 规模层：1MZL 离子化残基丙氨酸扫描，保留上游批量/并行能力；
- Candidate imports/calls：`0/0`。

