# ad-shadows-bench

面向科学软件的 external-shadow 自动微分（AD）评测仓库。这里的 *external shadow*
指：不修改宿主软件源码，由独立候选包实现宿主定义的量及其导数；benchmark 经中立
adapter 调用候选包。Adapter 可以跨语言桥接并规范化 benchmark 数据，但不规定 Candidate
必须提供 Python API。

本仓同时承载三个相关但不能混为一谈的产品面：

| 产品面 | 回答的问题 | 当前机器权威 |
|-|-|-|
| **ADBC benchmark cases** | 已建成的 AD 包在真实科学工作流中是否算对、是否有用？ | [`benchmark/problems.json`](benchmark/problems.json) |
| **ADCT construction tasks** | 模型或 agent 能否为指定宿主构建完整、可集成、可审计的 AD 包？ | [`templates/adct-task-repo/`](templates/adct-task-repo/) 与 [`results/schema/`](results/schema/) |
| **Capability planning** | 下一批值得实现和接入的能力是什么？ | [`benchmark/lcm-capability-matrix.md`](benchmark/lcm-capability-matrix.md) |

## 当前 AD 包发布管线

新软件线采用 open-design v3 流程。每个 `<software>-ad-problem` 仓库从
[`templates/open-ad-problem-v1/`](templates/open-ad-problem-v1/) 实例化，其 `README.md`
是该软件线的产品权威：出题人只填宿主 pin、客观约束、狭窄非目标和发现指针，不提供
用户故事、工作流、规模、API 或实现路线；覆盖分母由 Solver 从宿主推导的求导审计
（`AUDIT.md`）给出。Solver 审计、切片、自检后冻结范围，实现独立的
`<software>-ad-package` 并以支持表声明能力；冻结 Candidate 随后由 Engineering 门、
Public Benchmark 和私有 Examiner 并行检查。

本仓 [`skills/`](skills/) 只保存当前九个轻量角色 skill（输入 / 动作 / 锚点 / 禁止 /
输出），不复制各软件的产品要求；Problem 就绪由 expected-v1 校验与 Author 自行执行的
bounded Problem preflight 共同判定。
registrar 只生成确定性 registry proposal，Registration Reviewer 和 Editor 分别负责资格
审查和最终 registry MR 决定。完整状态流见
[`docs/OPEN_DESIGN_RELEASE_V3.zh-CN.md`](docs/OPEN_DESIGN_RELEASE_V3.zh-CN.md)。被替代的
skill 已原字节移入 [`archive/skills/`](archive/skills/)，仅用于解释其精确历史 authority，
不再作为新任务入口。

```text
Problem commit + expected-v1 validator + bounded Problem preflight PASS -> problem_ready
Solver 审计 + 切片 + scope 自检 -> scope_frozen -> 实现 + optional engineering 自检 -> candidate_frozen
candidate_frozen -> Engineering 门 + Public Benchmark + Examiner
Engineering ACCEPT + Candidate CI -> merge + merge-binding receipt
三方同一身份闭合 + 全部注册 row 独立覆盖 -> registrar proposal
-> Registration Reviewer -> Editor -> registered
```

Candidate 无关的公开 workflow 发现可在 `problem_ready` 后发布；正式 public oracle 池、
Host replay、no-AD baseline 和 hidden case 在 `scope_frozen` 后与实现并行准备。公开 utility
benchmark 可持续追加，不必等待一个批次全部完成；Examiner truth 始终私有。

治理合同位于 `MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md`。本 README 是给合作者的
入口说明；与合同冲突时以合同为准。在本仓实施变更前还应阅读 [`AGENTS.md`](AGENTS.md)。

## ADBC 与 ADCT

本仓 ID 中：

- **ADBC** 表示一个 **AD-BENCH case**，例如 `ADBC-FIPY-01`。它评测一个已经存在的
  候选 AD 包，在固定宿主、参数坐标和科学产物上运行。
- **ADCT** 表示一个 **AD construction task**，例如 `ADCT-QUSPIN-pilot`。它要求求解方
  从公开合同出发，交付一个完整的 external-shadow AD 包。

两者不是平级关系。ADBC 可以承载公开 workflow family、科研比较或回归 case；
official package acceptance 的 L2 由 private examiner pack 对公开 task 中冻结的
workflow contract 独立实例化。公开 ADBC 可以成为 L2 设计与科研证据，但不自动等同于
official-final 的 private L2 instance：

```text
ADCT：构建完整 AD 包
 ├─ L1：单量值与梯度检查
 ├─ L2：按公开 workflow contract 检验组合与真实 consumer
 ├─ L3：参数规模增长时的结构标度与可行性
 └─ L4：容差与声明审计
```

通过一道 ADBC，只证明候选包在该科学问题的冻结域和验收门上通过；它不等于完整 ADCT
通过，也不代表覆盖了宿主的全部科学价值。

## ADCT template version lifecycle

任务在实例化时只选择一个精确 scope 版本；v0.3 和 v0.4 不是候选包同时启用的运行模式。

| 版本 | 状态 | 新任务用途 |
|-|-|-|
| v0.3 | legacy frozen | 仅用于复现已绑定该模板字节的旧任务、候选与 receipt，不再原地升级 |
| v0.4 | prospective route-open | 新任务可冻结允许的 `native/bridge/shadow` 集合，由候选逐 entry 声明一条实际路线 |
| v1.0 | not frozen | 待两个不同类型科学软件完成出题、候选构建和 examiner 前向后收敛 |

v0.4 是迁移期的附加分支，不是永久双轨。它只在精确
`schema_version: adct-package-scope-v0.4` 时生效；sidecar 的存在不会升级
v0.3。新任务从 [`route-open-v0.4/TASK.md`](templates/adct-task-repo/route-open-v0.4/TASK.md)
开始，不继承根模板 `STATEMENT.md` 的 v0.3 native-only 文案。

## 当前状态

| 资产 | 当前数量与状态 |
|-|-|
| ADBC 题目规格 | 18 题，覆盖 BoltzTraP2、FiPy、MDAnalysis、pymatgen、QuSpin |
| 已运行 ADBC | 14 题有 runner、判分结论和 verified snapshot |
| Wave-2A mechanical scaffold | 4 题为 `graded=false`、`runner=null`；只有非计时机械检查，fixture/dtype 仍待 owner review |
| ADBC snapshot 文件 | 21 份；包含 repeatability 与 regrade，因此文件数不等于独立题数 |
| ADCT verified snapshot | 3 份 QuSpin 结果，遵循 `adct-result-snapshot-v0` |
| ADCT 公共模板 | v0.3 为 15 个冻结文件；prospective v0.4 overlay 为 15 个文件 |
| Capability candidate matrix | 54 行：20 direct、34 inferred；状态为 `candidate_unaccepted` |

上述数字描述当前提交。题目是否已运行及其最新快照以
[`benchmark/problems.json`](benchmark/problems.json) 为准；不要从文件名或目录存在性推断成熟度。

## ADBC 比较政策

每道 ADBC 在同一科学产物、同一参数坐标和同一冻结域上比较可用的路线：

| 路线 | 含义 |
|-|-|
| **A. shadow-AD** | 候选 AD 包，经 `adapters/` 按精确 capability/protocol ID 调用；问题代码不 import 或点名候选包 |
| **B. tuned-FD** | 冻结的 benchmark no-AD 对照；对宿主值函数逐题、逐阶扫描差分步长并保留扫描记录 |
| **C. 解析量 / 精确恒等式** | 宿主解析导数或独立精确恒等式；只有定义上存在时才使用，缺失时不人为发明第三臂 |

**科学正确性是门。墙钟速度的常数因子只描述、不计分。** 合同另行定义并有实测窗口支撑的
结构标度或可行性门可以计分，但不能由一次墙钟快慢替代。

正式 runner 遵守两趟纪律：

1. `--measure` 趟运行所需路线并报告偏差，但不产生 verdict；
2. 窗口由该测量及重复散布冻结进规格 append 和 runner 后，第二趟才判分。

未实测窗口不是待补的任意常数，而是当前还没有判分依据。结果快照只增不改，并绑定规格、
候选、环境 digest 与机器指纹。

## 仓库布局

```text
docs/problems/<id>.md             ADBC 逐题规格；规格冻结先于实现
benchmark/problems.json           ADBC 机器权威清单；静态题目身份加 snapshot 派生摘要
benchmark/problems_extra.json     主清单生成器摄入的附加题目身份
benchmark/lcm-capability-matrix.* 离线 capability 候选矩阵、schema 与可读视图
adapters/                          中立协议、候选适配器与 lazy registry
src/ad_shadows_bench/              宿主 fixture、FD、成对测量与机器指纹
results/verified/                  只增不改的 ADBC/ADCT 已验证快照
results/schema/                    ADCT 结果快照公开 schema
results/templates/                 不含结果事实的空快照模板
templates/open-ad-problem-v1/      当前 Problem Repo 模板（open-design v3 流程）
templates/adct-task-repo/          可复用的 ADCT 公开题仓模板
evidence/inputs/                   冻结输入副本
evidence/probes/                   作者探针与独立复核回执
tools/                             runners、机械 checks 与确定性 builders
```

推荐阅读路径：

- 看当前 benchmark 覆盖与结论：先读 [`benchmark/problems.json`](benchmark/problems.json)，
  再进入对应 problem spec 和 snapshot。
- 看如何接入候选包：读 [`adapters/interface.py`](adapters/interface.py) 与
  [`adapters/registry.py`](adapters/registry.py)。
- 看 ADCT 的公开交付面：从 [`templates/adct-task-repo/README.md`](templates/adct-task-repo/README.md)
  开始。
- 看未来 capability 候选：读
  [`benchmark/lcm-capability-matrix.md`](benchmark/lcm-capability-matrix.md)，并保留其
  `candidate_unaccepted` 边界。

## 运行一个 ADBC 示例

不同宿主使用不同的冻结环境，不要把依赖混装到同一个解释器。先把对应解释器路径写入环境
变量；环境本身不随本仓分发：

```bash
export BLT2_PYTHON=/path/to/pinned-blt2-environment/bin/python

# 第一趟：测量，不判分；探索输出先写到仓库外
"${BLT2_PYTHON}" tools/run_adbc_blt2_01.py \
    --measure --out /tmp/adbc-blt2-01-measure.json

# 第二趟：使用已经过审并冻结的窗口判分
"${BLT2_PYTHON}" tools/run_adbc_blt2_01.py \
    --out /tmp/adbc-blt2-01-grade.json
```

不要把一次本地探索输出直接写入 `results/verified/`。正式快照需要匹配冻结规格、环境、机器
信息和项目 authority，并按 append-only 纪律复核后落盘。

重建 ADBC 机器清单：

```bash
python3 tools/build_problems_manifest.py
```

该命令会写 `benchmark/problems.json`；它不是只读检查。

## 离线机械检查

以下命令不运行 benchmark、不计时、不判分，也不写 verified snapshot：

```bash
python3 tools/check_adct_result_schema.py
python3 tools/check_frozen4_registry_discovery.py

python3 -m pip install -r tools/requirements-capability-matrix.txt
python3 tools/build_capability_matrix.py --check-schema
python3 tools/build_capability_matrix.py --check
```

Wave-2A 的四个未运行 scaffold 另有宿主环境内的非计时检查：

```bash
export FIPY_PYTHON=/path/to/pinned-fipy-environment/bin/python
export BLT2_PYTHON=/path/to/pinned-blt2-environment/bin/python

"${FIPY_PYTHON}" tools/check_adbc_fipy_05_10.py
"${BLT2_PYTHON}" tools/check_adbc_blt2_04_05.py
```

这些检查通过只证明公开结构或机械恒等式成立，不会把相应题目升级为 graded/verified。

## Optimizer interoperability pilot

[`docs/optimizer-interoperability-pilot.md`](docs/optimizer-interoperability-pilot.md)
定义了一条 consumer-side、SciPy-only 的公开机械链路：分别用一个现有 QuSpin objective 和一个
现有 FiPy objective 的 value/gradient callback 驱动 `scipy.optimize.minimize`。该 pilot 不使用
二阶能力选 backend，不写 `results/verified/`，也不构成 benchmark、科学正确性、性能或 acceptance
结论。

## 接入一个候选 AD 包

问题规格不应因候选实现而变化。最小接入路径是：

1. 复用已有 capability protocol，或在 `adapters/capabilities_<host>_*.py` 定义新的精确
   host/protocol 边界；早期共享协议仍位于 `adapters/interface.py`。
2. 在 `adapters/candidates/` 实现候选 adapter。跨边界只传 NumPy 数组/标量与 Python
   `int`、`float`、`complex`、`bool`，不传 JAX/Torch array 或 tracer。
3. 通过 `adapters/registry.py` lazy 注册。稳定共享能力可静态注册；包级 runner 也可在启动时
   调用 `register()`，避免无关宿主在 import 时被加载。
4. 先过 fresh-process registry discovery 和相关机械门，再进入该题的两趟测量。

registry 不提供默认候选，也拒绝静默覆盖同名 adapter；否则快照可能记录错误的候选身份。

## ADCT 公共面

[`templates/adct-task-repo/`](templates/adct-task-repo/) 是可复用骨架，不是一道已经实例化的题。
发布前必须替换全部 sentinel、固定宿主与环境、实现真实 native differentiation probe，并通过
公开 sanity 与 validator。公开检查是提交前提，不是数值正确性信号。

ADCT result snapshot 只保存候选/提交/scorer 身份、四层 receipt hash、环境与机器摘要、时间和
authority；不复制原始判分结果、窗口或 oracle 内容。结构见
[`results/schema/adct-result-snapshot.schema.json`](results/schema/adct-result-snapshot.schema.json)。

## 证据边界与非声明

- ADBC verified 结论只绑定其冻结问题域、候选提交、环境、机器和实测尺寸；不得外推到其他
  硬件、规模或整个宿主软件。
- `graded=false` 的 mechanical scaffold 没有正式 runner、实测数值窗口或 verified 结论。
- ADCT public sanity/validator 通过不等于四层判分通过；result snapshot 也不公开其引用的原始
  判分材料。
- LCM capability matrix 是离线候选规划资产，不是当前 API 已验证声明、benchmark verdict 或
  科学接受结论。
- 本仓不声明当前题集覆盖任一宿主或候选包的全部科学价值，也不声明 AD 在所有 regime 优于
  tuned finite differences。
