# Published XPAD spatial-distortion correction

论文：Title: *pyFAI: a Python library for high performance azimuthal integration on GPU*.；DOI: 10.1107/S1600576715004306；paper ID: 814645240198594562

- Status: `host_replayed`
- Evidence class: `strict_paper_reproduction`
- Executor: `runtests.py`
- Candidate imports/calls: `0/0`
- Tolerance: 保留的 `case_runner` 使用原案例数值容差；阈值见复现清单及 `output/reference/`。

## 复现范围

复现：

- The modular XPAD detector has nonuniform gaps and pixel locations. The paper and official notebook use pyFAI's detector metrology plus `Distortion.correct` to redistribute the measured LaB6 intensity onto an eye-friendly regular image. The runner reconstructs the exact `Xpad_flat` detector, materializes the original CSR redistribution plan, and executes the published correction.
- - evaluates a deterministic image-intensity direction through the CSR map; - applies the exact transposed CSR map to a fixed output cotangent; - verifies `<cotangent, J*direction> = <J^T*cotangent, direction>` to `6.4e-12`; and - checks the derivative against repeated public `Distortion.correct` calls.
- This VJP is useful for propagating a corrected-image fitting or reconstruction loss back to raw detector pixels while keeping detector topology fixed.
- | Quantity | Published notebook | Fresh replay | Difference | |---|---:|---:|---:| | Input shape | `960 x 560` | `960 x 560` | exact | | Corrected shape | `1153 x 578` | `1153 x 578` | exact | | Input intensity sum | `11,120,798.0` | `11,120,798.0` | `0` | | Corrected intensity sum | `11,120,797.978917753` | `11,120,797.978917753` | `0` |
- The materialized CSR plan contains 1,097,418 nonzero weights. Public `correct()` and the independently applied CSR plan agree within `0.02` per output pixel; the larger tolerance covers float32 accumulation order, not a change in scientific result. Complete array hashes, summaries, plan hashes, JVP/VJP hashes, and selected values are frozen under `expected/` and reproduced with maximum recorded difference `0`.
- - `distortion_fixed_plan_vjp`: directly executes the original public `Distortion.correct`, freezes the exact original CSR topology, computes its transposed action, and asserts a scalar scientific-loss directional check.

尚未复现：

- 论文报告规模：除上述已执行计算外，没有把论文其他图表或参数扫描计入本案例。
- 作者公开项目规模：除上述明确执行的配置外，作者项目中的其他示例、参数或数据集未在本案例运行。
- 整篇论文全部计算：未执行上述清单之外的其余计算。

## 输入

- `Distortion.ipynb`：2173060 bytes；规范科学文件或参考数据。
- `LaB6_18.57keV_frame_13.edf`：2150912 bytes；规范科学文件或参考数据。

## 输出

- `reference/`：2 个文件，11340 bytes；保留原有文件夹与原生格式。
- `result.json`：11194 bytes；规范科学文件或参考数据。
- 独立重复运行记录：| Quantity | Published notebook | Fresh replay | Difference | |---|---:|---:|---:| | Input shape | `960 x 560` | `960 x 560` | exact | | Corrected shape | `1153 x 578` | `1153 x 578` | exact | | Input intensity sum | `11,120,798.0` | `11,120,798.0` | `0` | | Corrected intensity sum | `11,120,797.978917753` | `11,120,797.978917753` | `0` |

## 计算资源和用时

- CPU核数和进程数：threads=1。
- GPU：未使用GPU。
- 峰值内存：peak_rss_kib=279248。
- 正式运行时间：原记录未单独列出。

## 运行入口

`runtests.py` 是统一入口；它调用保留的 `case_runner.py` 核心，执行原科学计算和比较，并把规范结果写入 `output/`。

## 来源与校验

- 论文、公开项目和数据身份已由旧来源记录合并到本README顶部及输入清单。
