# Web benchmark v0

这是从 `results/verified/` 公开冻结快照导出的网页协作数据包，不是新的 benchmark run，也不改变
任何 problem spec、gate、窗口或计分。入口是 `manifest.json`；网页合作者通常只需加载
`packages.json`、`runs.json`、`claims.json` 和 `tables/utility-overview.csv`。

## 方法

1. 在源码提交 `5f8950a6e6ac8145498fb87c8a42375f9da0bf4e` 上，从
   `benchmark/problems.json` 选择七个 `graded=true`、`all_gates_pass=true` 的案例；四个 `-01`
   保留为校准/三臂卡，QUSPIN-02、BLT2-02 与 PMG-03 承担网页主叙事；
2. 只抄录对应 frozen snapshot 中已有的数字，并用 `source_id + JSON Pointer + SHA-256` 绑定；
3. 将网页语义拆为 `measured`、`structural`、`workflow`；`projected` 只定义类别，v0 数量为 0；
4. 将 engineering、examiner、utility 三状态分别存储，禁止从 utility 反推前两者；
5. 墙钟时间保留原成对测量中位数，但标记为 `descriptive_not_scored`；
6. AutoDock Vina 没有公开 utility 证据，只给 `review_pending/provisional` 卡片，无 run、claim、数值或 headline。

QUSPIN-02 的唯一 primary public result 是 `2026-08-16-adbc-quspin-02-registry-resolved.json`；
早期 staged-adapter 快照只作历史 join 说明，不向网页提供 headline 或曲线数值。

运行 `PYTHONPATH=.:src python3 tools/check_web_benchmark_v0.py` 可检查跨文件引用、源摘要、JSON
Pointer 字段绑定、七个 case 键的唯一性、QUSPIN-02 的 P 曲线分类和 Vina 的 fail-closed 边界。
`web-demo-v0.schema.json` 是实际执行的 Draft 2020-12 多文档 schema；checker 会严格验证
packages、runs、claims、nonclaims、figure specs 与 provenance，拒绝缺字段和额外字段。
