# C-1 ADCT score-profile schema independent review

## Verdict

`independent_structure_acceptance/pass`

本结论仅绑定 author commit
`7387e5e66e42a026f1b554ff08f5fdd90351c572`（tree
`e6f2e03dde6a6b690e1cce9764484c9bced2149d`，parent
`e14e3409845756a01d2f745e3065124095761924`）。审查时 worktree HEAD 与该
commit 完全相等。

权限来源是 `MatrixHarness@fb2ae942648a6d8b196c1f005088c8b20ec76eb1` 的
`analysis/orchestration-queue/FOR_CODEX.md:164-169` 末节 C-1：新增可选
`score_profile_sha256`，允许 lowercase 64-hex 或 null，保留闭合对象，并同步正负控。
治理边界遵循 `AGENTS.md:11-19`、
`MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md:50-65` 与
`MatrixLab:docs/guides/EXTRACTION_PROTOCOL_V0.md:67-71`。本次未读取任何
`results/verified` 文件内容或结果数值，未计时、未判分、未写快照，且未读取防火墙禁止的
MatrixHarness analysis 或参考仓内容。

## 逐项裁决

1. **确认：新增字段真正 optional，且只接受 null 或 true-end lowercase 64-hex。**
   顶层 `required` 未加入该字段（`results/schema/adct-result-snapshot.schema.json:7-20`），
   property 是 null/string 二选一，string 使用
   `^[0-9a-f]{64}(?![\\s\\S])`（同文件 `:158-163`）。标准库 checker 仅在键存在时验证
   （`tools/check_adct_result_schema.py:112-113`），并以 `fullmatch` 再收紧真实字符串边界
   （`:72-76`）。独立 probe 确认 omitted、null、精确 64-hex 通过，尾随换行拒绝。

2. **确认：旧记录省略字段仍通过。** schema 的 required 集未变，checker 采用
   `required <= keys <= allowed`（`tools/check_adct_result_schema.py:23-38,92-96`），且访问
   optional 字段前检查存在性（`:112-113`）。独立以未改 empty template 作为 legacy-shaped
   record，Draft 2020-12 validator 与标准库 checker 均通过。

3. **确认：额外字段仍闭合。** schema 顶层 `additionalProperties:false`
   （`results/schema/adct-result-snapshot.schema.json:5-6`），四个 receipt 子对象也保持闭合
   （例如 `:84-97`）；checker 对顶层 allowed set 和 receipt 精确键集合分别闭合
   （`tools/check_adct_result_schema.py:92-96,117-133`）。独立 probe 确认额外顶层字段拒绝；
   作者实际运行的控制还覆盖顶层 raw/identity 字段、receipt 子字段与 score-profile
   object/多余子字段（`:282-288,334-348,391-393`）。

4. **确认：`schema_version` 保持 v0 的兼容策略在授权范围内自洽。** title/const 仍是 v0，
   description 明确这是 v0.1-compatible optional addition，且 legacy omission 保持有效
   （`results/schema/adct-result-snapshot.schema.json:3-4,22-24`）；author log 也明确记录同一
   决策（`evidence/probes/2026-08-18-adct-score-profile-schema.md:26-31`）。这里确认的是
   **新 validator 接受旧 v0 record** 的向后读取兼容；不外推为旧 validator 能接受带新字段的
   record。

5. **确认：checker 的 required / allowed / empty-template 逻辑一致。** 三个集合分别定义且
   `allowed = required | optional`（`tools/check_adct_result_schema.py:23-42`）；record 门恰好要求
   required 全含且不得超出 allowed（`:92-96`）；empty-template fact set 包含 optional 字段，
   用 `.get()` 兼容 omission，并拒绝所有非空事实与非空 layer receipt（`:136-150`）。独立
   probe 确认 omitted/null empty template 通过、non-null digest 被 empty-template 门拒绝。

6. **确认：populated 正控确实含新字段。** 作者正控在 constructed record 中显式写入
   `score_profile_sha256`（`tools/check_adct_result_schema.py:260-278`，具体见 `:271`），实际
   checker 运行通过。独立 probe 另行构造含字段的 populated record，并同时通过标准库 checker
   与 installed `Draft202012Validator`。

7. **确认：指定负控真实运行并拒绝。** 作者 main 实际包含非哈希、尾随换行、object、object
   with extra child 四类控制（`tools/check_adct_result_schema.py:320-348`），以及
   empty-template-nonnull 控制（`:405-413`）。本次直接运行
   `python3 tools/check_adct_result_schema.py`，上述五项均出现在 rejected 清单；总计 26 个
   record negatives 与 5 个 schema-drift controls 被拒绝。独立 probe 未复用作者 main 的
   构造，再以两套 validator 重建前四项，并由 `validate_empty_template` 重建第五项，结果相同。

8. **确认：schema drift 锁住 property / pattern / optional。** allowed properties 必须精确等于
   allowed set（`tools/check_adct_result_schema.py:164-172`），新字段必须保持 nullable string
   且 pattern 必须精确等于 SHA-256 pattern（`:181-184`），required 集必须精确等于旧 required
   set，且另有 optional 明示门（`:169-170,185-186`）。作者 main 实际运行 property-removal
   drift（`:449-455`）；独立 probe 分别变异 property、pattern、required/optional，三者均被
   `validate_schema_shape` 拒绝。

9. **确认：模板未改。** parent 与 author commit 的
   `results/templates/adct-quspin-empty.json` blob 均为
   `1e50d77865981484b9124221bd7439f9bc4c8d70`；commit 的三条变更路径也不含模板。此核对只用
   Git blob identity，没有读取结果值。

10. **确认：`results/verified` tree 不变。** parent 与 author commit 的该 tree 均为
    `244155dab012b1d7c62590a6cef68cc5893f4a27`；commit 只改 schema、checker 并新增 author log。
    此核对只用 Git tree identity，没有展开任何 verified snapshot。

## 独立 probe 回执

- 标准库作者 checker：pass；26/26 record negatives、5/5 schema-drift controls rejected；
  输出声明 `custody_material_read=false`、`grading_performed=false`、`snapshot_written=false`。
- 独立脚本：`/tmp/c1_score_profile_independent_probe.py`（repo 外临时文件）；installed
  `Draft202012Validator.check_schema` 通过，legacy omission/null/populated 正控通过，指定四类
  score-profile 负控、额外顶层字段、缺失 required 均拒绝；empty-template-nonnull 由 checker
  语义门拒绝；property/pattern/optional drift 均拒绝。
- Git 身份核对：template blob 与 `results/verified` tree 在 parent/author commit 两端分别相等。

## Fixes

- must-fix：无。
- should-fix：无。

## Nonclaims

- 这是独立结构验收，不是保管侧、benchmark、科学正确性、分数或发布验收。
- 合法 64-hex 只证明引用字段的语法；不证明被引用 score profile 存在、内容正确、canonicalization
  已冻结、producer 已实现或三轴分数语义已接受。
- 本次没有读取或验证任何结果值、oracle、计时、性能、候选身份或 custody payload。
- v0.1-compatible 的实测事实是新 schema/checker 接受省略字段的旧记录；由于旧 v0 schema 本身
  顶层闭合，本审查不声明旧版 validator 会接受携带新 optional 字段的新记录。
- 未 commit、未 push；作者三个文件零修改，唯一仓内新增是本 review 文件。
