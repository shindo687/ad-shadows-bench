# ad-shadows-bench

跨包 AD 效用基准。治理合同见 `MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md`；本 README 为
派生文档，与合同冲突时以合同为准。在本仓工作前先读 [`AGENTS.md`](AGENTS.md)。

## 这个仓库测什么

每题三条臂给出**同一个科学产物**，比对后判分（章程 §4 加固二）：

| 臂 | 是什么 |
|-|-|
| **A. shadow-AD** | 候选 AD 包，经 `adapters/` 按**能力名**调用——问题代码不 import 也不点名任何候选包 |
| **B. tuned-FD** | 冻结的 no-AD 对照：宿主值函数的中心差分，步长**逐题逐阶扫描取谷**，扫描全表留档 |
| **C. 宿主解析 / 精确恒等式** | 宿主自带的解析导数，或无需外部参照的精确恒等式 |

**正确性是门，速度只描述不计分。** 速度比值进快照，不进判定。

## 布局

```
docs/problems/<id>.md      逐题规格，先于实现冻结；门的数值窗口以带日期 append 块补入
benchmark/problems.json    机器权威清单，由 tools/build_problems_manifest.py 从快照派生
adapters/                  接口中立层：interface.py 声明能力，candidates/ 每包一个适配器
src/ad_shadows_bench/      宿主侧 fixture 与测量管线（fd 扫描、成对计时、机器指纹）
results/verified/          冻结测量快照，只增不改
evidence/                  出处与探针记录
tools/                     逐题三臂驱动
```

## 跑一道题

两个宿主在两个环境里，**不要混用**：

```bash
# ADBC-BLT2-01 (BoltzTraP2)
/home/pchou/Documents/LLM/MatrixHarness/envs/blt2/bin/python \
    tools/run_adbc_blt2_01.py --out results/verified/<date>-adbc-blt2-01.json

# ADBC-QUSPIN-01 (QuSpin)
/home/pchou/Documents/LLM/quspin-ad-env/bin/python \
    tools/run_adbc_quspin_01.py --out results/verified/<date>-adbc-quspin-01.json

python3 tools/build_problems_manifest.py      # 重建 benchmark/problems.json
```

**两趟纪律。** 章程 §5 禁止未实测常数进声明，所以驱动带 `--measure`：该趟跑完全部臂但
**不判分**，窗口从它的输出填进驱动常量与规格 append 块，第二趟才判分。驱动里 `WINDOWS`
为空不是占位，是"数字还不存在"这个状态本身。

## 加一个候选包

改两处，问题文件一行不动——这是章程 §3 接口中立条款的可操作检验：

1. `adapters/candidates/<name>.py` 实现 `adapters/interface.py` 里的能力协议；
2. `adapters/registry.py` 加一行。

能力边界上只过 numpy 与 python 标量，不过框架对象（jax array / torch tensor / tracer）——
换 AD 框架的候选包必须能在边界形状不变的前提下实现同一能力，这是唯一不依赖善意的中立性检验。
