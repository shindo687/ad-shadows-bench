# 4TZ4 不复现诊断

结论：现有证据最支持 **Vina 随机全局搜索轨迹的编译器/平台依赖**，并伴随论文
未归档 exact macOS binary/known-pose 文件；不是搜索盒、seed、输入 PDBQT、RMSD
实现或单纯 Vina 1.2.7 升级造成的。

## 已排除

| 假设 | 证据 | 结论 |
|---|---|---|
| 参数抄错 | 仓库参数为 center `[-45.4991,55.52895,-94.9417]`、20 Å box、exhaustiveness 8、seed `123456789`；运行完全一致 | 排除 |
| prepared receptor/ligand 不同 | 使用论文首次加入 manuscript assets 的 commit `3fd87d2c...` 原始 PDBQT，并校验 hashes | 排除 |
| RMSD 映射错误 | 元素标记图同构 RMSD 为 `5.931 Å`；Open Babel 3.1 `obrms` 对同一输出为 `5.931 Å` | 排除 |
| 当前 PDB 修订改变 LVY pose | wwPDB versioned archive 的 4TZ4 v1 与当前版本 19 个 LVY 重原子坐标逐项完全相同，最大差和 RMSD 都为 0 | 排除 |
| 仅由 Vina 1.2.7 升级引起 | 归档 Linux Vina 1.1.2、论文 4 CPU/seed/box 得到 score `-6.2`、RMSD `6.149 Å`，仍不等于论文 `-6.5/2.3 Å` | 排除 |

## 最可能原因

论文明确使用 **Vina 1.1.2 macOS 64-bit**。Vina 的 `dock()` 是 Monte Carlo +
局部优化的随机、分支敏感搜索；即使 seed 相同，不同编译器、数学库、浮点舍入和
线程调度也可能使一次接受/拒绝或排序发生变化，之后搜索轨迹分叉。论文自己也说明
不同编译器产生轻微差异。4TZ4 的搜索显然位于对这种分叉敏感的体系：论文 macOS
轨迹找到了 score `-6.5`、RMSD `2.3 Å` 的 top pose，而归档 Linux 1.1.2 找到
`-6.2/6.149 Å`，当前 Linux 1.2.7 找到更低分但错误的 `-7.644/5.931 Å`。

四个其他 Webina benchmark 在同一 runner、晶体提取和 RMSD 实现下都重现，说明
不存在影响整套测试的系统性 bug。

## 无法完全闭合的缺口

仓库发布了 receptor/ligand PDBQT 和参数，但没有发布：

- 论文实际运行的 macOS Vina 1.1.2 可执行文件及编译身份；
- 论文 RMSD 使用的 exact known-pose 文件；
- 完整 Vina stdout/output PDBQT。

因此现在可以把根因定位为平台/轨迹级可复现性问题，但无法证明是哪一个具体浮点
分支首先发生改变。该项保持 partial，不调整容差。
