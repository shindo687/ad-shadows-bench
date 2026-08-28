# ID29 CeO2 translation-stage goniometer calibration

论文：Title: *New tools for calibrating diffraction setups*.；DOI: 10.1107/S1600577520000776；paper ID: 817353561980534785

- Status: `host_replayed`
- Evidence class: `strict_paper_reproduction`
- Executor: `runtests.py`
- Candidate imports/calls: `0/0`
- Tolerance: 保留的 `case_runner` 使用原案例数值容差；阈值见复现清单及 `output/reference/`。

## 复现范围

复现：

- 1. reads the seven experimental frames, PONI files, and ring control points; 2. reconstructs the paper's `GeometryTransformation` and `GoniometerRefinement`; 3. refines the six continuous parameters against CeO2 Bragg-ring residuals; 4. records every per-image `GeometryRefinement.residu1` vector; 5. evaluates centered finite-difference objective gradients and a matrix-free Hessian-vector product; and 6. merges the seven images through `MultiGeometry.integrate1d` into the paper's 0--65 degree, 10,000-bin profile.
- The fresh run also reproduces the complete residual vectors, gradient/HVP, per-position geometry, and 10,000-bin merged profile against a frozen original record with maximum absolute difference `0`. The gradient step-halving check, objective decrease, nonzero HVP, and finite-profile assertions all pass.
- The runner directly executes and numerically asserts the original scientific operation behind these seven required APIs:
- 实际计算规模：published_differences.final_parameter_max_abs=1.3837153645113176e-11；tolerances.published_parameter_max_abs=1e-09。

尚未复现：

- 论文报告规模：除上述已执行计算外，没有把论文其他图表或参数扫描计入本案例。
- 作者公开项目规模：除上述明确执行的配置外，作者项目中的其他示例、参数或数据集未在本案例运行。
- 整篇论文全部计算：未执行上述清单之外的其余计算。

## 输入

- `MX_ceria.tar.bz2`：12579787 bytes；规范科学文件或参考数据。
- `PMC7842211-fullTextXML.xml`：80820 bytes；规范科学文件或参考数据。
- `TTcalibration.ipynb`：3978443 bytes；规范科学文件或参考数据。

## 输出

- `reference/`：2 个文件，1554292 bytes；保留原有文件夹与原生格式。
- `result.json`：1553637 bytes；规范科学文件或参考数据。
- 独立重复运行已通过；原记录未提供一个跨全部输出的统一最大差值，规范科学输出仅保留一份。

## 计算资源和用时

- CPU核数和进程数：threads=1。
- GPU：未使用GPU。
- 峰值内存：peak_rss_kib=5578340。
- 正式运行时间：原记录未单独列出。

## 运行入口

`runtests.py` 是统一入口；它调用保留的 `case_runner.py` 核心，执行原科学计算和比较，并把规范结果写入 `output/`。

## 来源与校验

- The later centralized Candidate-comparison agent can consume this directory without regenerating expected values. This collection step does not read or modify the Candidate repository.
