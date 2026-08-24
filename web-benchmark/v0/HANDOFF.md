# Web benchmark v0 网页协作交接

## 可直接使用的入口

- 卡片与三状态：`packages.json`
- 七个冻结运行：`runs.json`
- 可发布陈述及类别：`claims.json`
- 统一非声明：`nonclaims.json`
- 表格/绘图输入：`tables/utility-overview.csv`
- QuSpin P 标度主图：`tables/quspin-p-scaling.csv`
- 画图约束：`figures-specs/figure-specs.json`
- 字段来源与摘要：`provenance.json`

`web-demo-v0.schema.json` 是 checker 实际执行的严格多文档 schema。每个 run 的主值、门限、单位，
每条 timing 的中位数与重复次数，以及 claims 中的复合 `values` 都有独立字段级 source binding；
verified claim 必须绑定其 run 的 primary source，historical source 只能出现在 supporting 列表。
`declared_unit` 的公开单位由 checker 内受信任的 normalization authority 决定，bundle 自报的
`normalized_value` 只做一致性检查；例如 PMG-03 的冻结源值 `angstrom/degrees` 在该指标上只能归一为
`degree`，不能由 bundle 改写成 `angstrom`。

网页第一屏只允许使用 manifest 的 `public_headline_policy.eligible_package_ids`。四个公开包包含七张
独立 case 卡，可显示 `utility=verified`；engineering 与 examiner 仍显示 `not_claimed`。AutoDock Vina 必须显示为
`review_pending / provisional`，不渲染结果数值、排名、通过徽章或 headline。

## 首批公开数值

| 包 | 案例 | 主实测偏差 | 门限 | 解释 |
|---|---|---:|---:|---|
| BoltzTraP2 | ADBC-BLT2-01 | 5.218048215738236e-15 Ha·bohr | 4.160314237760974e-14 | 速度相对宿主解析值 |
| FiPy | ADBC-FIPY-01 | 4.11191577454062e-7 | 1.4423412590281788e-5 | 尺度商中的恢复形状偏差 |
| pymatgen | ADBC-PMG-01 | 3.608224830031759e-15 eV/Å | 2.6529674967602855e-14 | 力相对宿主解析值 |
| QuSpin | ADBC-QUSPIN-01 | 1.9895196601282805e-13 J | 9.440756568175959e-12 | 基态导数相对 Hellmann–Feynman 恒等式 |
| BoltzTraP2 | ADBC-BLT2-02 | 5.360286881028742e-9 eta | 1e-7 | AD Newton 驻点偏差；7 次收敛，FD 到 100 次上限未收敛 |
| pymatgen | ADBC-PMG-03 | 1.4210854715202004e-14 degree | 1e-12 | 六参数晶胞精修最大角度偏差 |
| QuSpin | ADBC-QUSPIN-02 | 6.179196043731849e-12 | 4.421511128390815e-11 | 脉冲控制梯度相对精确 GRAPE |

七张通过卡必须以唯一 `case_id` 为键，保持 CSV 源顺序且不排序。每张卡只显示本案例的实测值、
原门限、单位和 `pass=true`；不得计算统一 `gate_fraction`，也不得形成跨软件精度排名。时间列只可
在同一 case facet 内展示，必须同时显示“描述性、不计分、不可外推”。FiPy 没有解析臂，空值不要补零。

QUSPIN-02 是网页必需主图，且唯一 primary public result 是 registry-resolved 快照：P=4…256，
L=5/6。AD 归一化成本指数为 0.02823124727706086 / 0.11445626673693739，FD 为
0.9575674305349221 / 1.0057806920554884。P=32 同机中位时间为 AD 0.2112658959995315 s、
FD 0.24424477000138722 s、精确 GRAPE 0.0077293579997785855 s。CSV 的 `fd_timing_kind`
必须参与样式：P≤16 是完整梯度直接计时；P>16
是同构 16 分量循环直接计时后按 P/16 结构缩放，不得渲染成“全部分量均直接计时”。

## 必须保留的边界

- ADBC utility 通过不等于 ADCT official-final，也不等于 engineering 或 private examiner 通过；
- 不声明复现论文数值，不声明覆盖宿主/候选包的全部科学价值；
- 不把硬件、规模或配置外的投影视为实测；v0 没有 projected 数值；
- 不访问、嵌入或推断 custody 材料；
- 不把 Vina 卡片加入四包汇总分母。

## 合作者验收

在仓库根目录运行：

```bash
PYTHONPATH=.:src python3 tools/check_web_benchmark_v0.py
PYTHONPATH=.:src pytest -q tests/test_web_benchmark_v0.py
```

验证通过后仍应由独立 reviewer 核对页面文案和状态颜色，尤其检查 Vina 没有误入 headline、图表或
`verified_runs` 分母。
