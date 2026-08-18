# Registry 最小草案

**状态**：draft

## 目的

Registry 只记录“某个 host 目前有什么 capability、证据强不强、由谁消费”，不承担测量、不承担判分、不承担 benchmark 生成。

## 最小字段

- `host`
- `capability_id`
- `capability_name`
- `evidence_level`
- `evidence_kind`
- `workflow_ids`
- `cross_host_chains`
- `entry_composition`
- `new_entry`
- `priority`

## 规则

1. `direct` 和 `inferred` 必须分层存。
2. 任何 coverage 统计必须支持加权。
3. 只读冻结输入，不重跑测量。
4. Registry 产物是生成视图，不是事实来源。
5. 先接 QuSpin / FiPy，再接 inferred hosts。

## 关系

- `LCM_CAPABILITY_MATRIX_DRAFT.md` 提供矩阵输入口径。
- `FOR_CODEX.md` 的 `C-4` 负责生成器实现。
- 这个草案只定义消费侧看什么，不定义实现细节。
