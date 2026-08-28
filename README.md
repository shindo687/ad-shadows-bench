# ad-shadows-bench

本仓用于构建、审查和评测面向研究软件的自动微分（AD）软件包。仓内保存当前通用角色、Problem 模板、公开 benchmark、适配器、验证结果和历史归档。

AD 软件包独立于原软件发布，但可以复用原软件的对象、数值核、求解器、伴随能力或扩展接口。本仓不规定必须使用 JAX、Julia、某种 API 或某条求导路线；实现需要在明确范围内保持数值语义正确，并证明其对真实研究或工程工作有用。

## 从这里开始

| 目标 | 入口 |
|---|---|
| 构建一个新的 AD 软件包 | Problem Author 从 [`templates/open-ad-problem-v1/`](templates/open-ad-problem-v1/) 创建 Problem；同一提交通过 validator 和 bounded preflight 后，再按 [`skills/adct-solver/SKILL.md`](skills/adct-solver/SKILL.md) 开发 |
| 添加公开 benchmark | 查看 [`benchmark/problems.json`](benchmark/problems.json)、[`docs/problems/`](docs/problems/) 和 [`adapters/`](adapters/) |
| 审查或注册一个软件包 | 查看 [`docs/OPEN_DESIGN_RELEASE_V3.zh-CN.md`](docs/OPEN_DESIGN_RELEASE_V3.zh-CN.md) 和对应角色 skill |
| 修改本仓 | 先阅读 [`AGENTS.md`](AGENTS.md)，在隔离 worktree 中修改并运行完整测试 |

旧版 AD construction task（ADCT）模板和角色仍保留，用于复现已经绑定其字节的历史结果，但不是新软件线的入口。历史模板位于 [`templates/adct-task-repo/`](templates/adct-task-repo/)，历史 skill 位于 [`archive/skills/`](archive/skills/)。

## 仓库中的两类工作

### AD 软件包构建

每条新软件线有两个独立仓库：

- `<software>-ad-problem-v1` 固定原软件版本、许可证、产品目标和外部约束；
- `<software>-ad-package-v1` 保存开发者设计的接口、实现、测试、文档、工作流程和可安装制品。

Problem 的 `README.md` 是该软件线的产品合同。开发者从原软件的公开 API、源码、测试、示例和文献中完成能力审计，选择实现路线，并用垂直切片验证函数值、导数和路线可行性。路线论证应覆盖代表性状态规模、参数数量、时间跨度、导数形式，以及时间和内存开销如何随规模增长。

### 公开 benchmark

AD Benchmark Case（ADBC）评测一个已经存在的 AD 软件包。问题规格、原软件基线和独立参考不依赖待测实现；`adapters/` 只负责数据转换和调用公开接口，不能替软件包计算结果或修复输出。

公开 benchmark 可以提供：

- 原软件函数值回放和独立正确性检查；
- 导数、边界和错误语义检查；
- 真实工作流程及无 AD 对照；
- 公开正确性与效用证据，包括负面或未达到预期的结果。

公开 benchmark 不替代 Engineering Review 或 Examiner，也不直接批准软件包合并或注册。

## 当前软件包流程

```text
Problem Author commit + validator PASS + bounded preflight PASS
  -> problem_ready
problem_ready
  -> 能力审计 + 垂直切片 + Scope 自检
  -> scope_frozen
  -> 软件包实现 + Public Benchmark case 构建 + Examiner 隐藏检查准备
  -> candidate_frozen
  -> Engineering Review | Public Benchmark | Examiner
  -> Engineering ACCEPT + CI -> 软件包 MR 合并
  -> 三条证据线在同一身份上闭合 -> identity_join_pass
  -> [等待 registrar 落地] registry proposal
  -> Registration Reviewer -> Editor -> registered
```

`scope_frozen` 后，软件包实现、公开 case 和隐藏检查可以并行。软件包字节改变会形成新身份；只重跑受影响的证据，不重启无关工作。

`tools/registrar.py` 目前尚未实现，因此当前流程在 `identity_join_pass` 停止。任何角色都不能临时拼装 registry proposal，也不能替代 Registration Reviewer 或 Editor。

### 三条独立证据线

| 证据线 | 主要检查 | 不负责 |
|---|---|---|
| Engineering Review | 安装、公开接口、数值与导数正确性、错误语义、文档、制品和声明一致性 | 隐藏检查、公开效用结论、最终注册 |
| Public Benchmark | 与待测实现无关的 workflow、公开正确性、无 AD 对照、性能和能力提升 | 批准软件包 MR、访问私有 Examiner 内容 |
| Examiner | 私有隐藏检查、已知正确实现和错误实现的区分能力、待测软件包资格检查 | 修改软件包、替代 Engineering Review、公开隐藏判定依据 |

软件包首先需要整体取得 Engineering `ACCEPT`。每个拟注册的支持表条目还需要来自 Public Benchmark、Examiner 或两者的独立正确性覆盖；未覆盖或失败的条目保持为明确的排除或非声明。

## 当前角色

[`skills/`](skills/) 中只有当前通用角色：

- `adct-problem-author`
- `adct-solver`
- `adct-scope-reviewer`
- `adct-engineering-reviewer`
- `adct-public-benchmark`
- `adct-examiner`
- `adct-release-orchestrator`
- `adct-registration-reviewer`
- `adct-editor`

角色 skill 规定输入、动作、停止点和无效化规则，不重复各软件的产品要求。完整状态和身份规则见 [`docs/OPEN_DESIGN_RELEASE_V3.zh-CN.md`](docs/OPEN_DESIGN_RELEASE_V3.zh-CN.md)。

## 仓库布局

```text
templates/open-ad-problem-v1/   当前 Problem 模板
skills/                         当前通用角色
archive/skills/                 历史角色原字节归档
docs/problems/                  ADBC 公开问题规格
benchmark/problems.json         ADBC 机器清单
adapters/                       中立调用协议和适配器
src/ad_shadows_bench/           fixture、有限差分、测量和机器信息
results/verified/               只增不改的公开验证结果
results/schema/                 公开结果 schema
evidence/                       输入、探针和复核证据
tools/                          runner、validator 和确定性 builder
```

## 添加公开 benchmark

1. 先写与待测实现无关的问题规格，固定原软件、输入域、参数坐标、输出和正确性依据。
2. 在 `adapters/` 中调用待测软件包的公开接口。不要导入其内部模块，也不要在 adapter 中补做科学计算。
3. 为无 AD 基线扫描并记录合适的有限差分步长，或使用原软件已有的解析、伴随或其他真实基线。
4. 先测量，再冻结误差或性能窗口；成对计时至少重复五次并保留机器和环境信息。
5. 结果通过复核后追加到 `results/verified/`。不要覆盖已有结果。

当前题目及结果入口是 [`benchmark/problems.json`](benchmark/problems.json)。单个 case 通过只证明该软件包在固定问题域、提交、环境和规模上通过，不能外推到整个原软件。

## 常用检查

运行完整仓库测试：

```bash
PYTHONPATH=.:src pytest -q
```

检查 Problem 模板实例化：

```bash
python3 tools/validate_open_ad_problem.py \
  --expected-template-id open-ad-problem-v1 \
  /path/to/problem-repo
```

重建 ADBC 机器清单：

```bash
python3 tools/build_problems_manifest.py
```

最后一条命令会修改 `benchmark/problems.json`，不是只读检查。

## 提交规则

修改前阅读 [`AGENTS.md`](AGENTS.md)，只搜索任务明确给出的仓库或 worktree。缺少输入时停止并报告，不要扩大到 `/home`、`/mnt/data`、`/tmp` 或其他会话目录寻找替代材料。

agent 可以 commit、push 并创建 MR，但不得自行 merge MR。提交前至少运行相关定向测试、完整测试和 `git diff --check`。

## 证据边界

- MR、作者自测或绿色 CI 不等于 Engineering `ACCEPT`。
- Public Benchmark 只对已执行的公开 case 和精确身份负责。
- Examiner 的隐藏材料和私有 receipt 不进入公开仓库，也不能被待测软件包访问。
- 缺少或失败的 utility 结果不能支持加速、扩展性或新增能力声明。
- 本仓不声明任何 AD 软件包覆盖原软件的全部能力，也不声明 AD 在所有问题和规模上优于无 AD 方法。
