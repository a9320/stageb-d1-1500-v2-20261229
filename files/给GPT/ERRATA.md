# ERRATA · D1 run stageb-d1-20261229-1500 评估器缺陷与 v2 重评说明 · 2026-12-29

> 对象：D1 修复复验 run `stageb-d1-20261229-1500` 的 v1 评估结果 `final_result.json`（run_acceptance=FAIL）与 v1 评估器 `d1_finalize.py`。
> 性质：**勘误 + 补充评估（v2）**；原始 v1 证据目录与 v1 ZIP 未修改；未重跑 D1（未创建 dummy、未注册/启动 SYSTEM 任务、未改任何规则）。
> 依据：GPT建议65（ZIP 核验通过；授权「D1-1500 评估器缺陷修复与历史证据重评 v1」）。

## 一、v1 评估器两处缺陷

### 缺陷 1 — 条件 5（task cleanup）假阴性

- v1 `d1_finalize.py` 计算：`self_unreg = guard_result.get("self_unregister") == "SUCCESS"` → `5_task_cleanup = self_unreg and task_gone and benchpilot_zero`。
- 但 `guard_result.json` 是 guard 在**自注销之前**写入的 → 其中 `self_unregister` 为 `null`。
- 实际证据（同一 run）：`guard_log.txt` 14:21:17.051 `self_unregister=SUCCESS`；`guard_end result=PASS self_unregister=SUCCESS`；POSTCHECK（14:21:32）`task_exists=false`、`benchpilot_task_count=0`。
- 时间线：14:21:15.114 guard_result 写入 → 14:21:17.051 self_unregister=SUCCESS → 14:21:32 POSTCHECK（task_gone/benchpilot_zero）。
- 结论：v1 条件 5=false 系读取了注销前写入的 null 字段，**属评估器时序缺陷（假阴性）**，不是任务清理失败。

### 缺陷 2 — 条件 7（readback hash）时序缺陷

- v1 流程：先写 `run_acceptance="OPEN"` 的中间版本 → 计算 sha → 回读判 true → 再更新 conditions/run_acceptance 并重写 → 再算 sha；**条件 7 验证的是中间版本，而不是最终文件**。
- 交叉信号：v1 `final_result.json` 内嵌 `final_result_sha256` = `5e0f4acf935509f196be5b5c537e582b9b447b7d1c2d3ac9fea8c30cf82a8a3f`，而 MANIFEST 记录的最终 `final/final_result.json` sha256 = `f65ac8924b561c25dce9337f52bfc09c084c315c5ed9f354ee849da53e97a11e` —— 两者不一致。
- 结论：v1 `7_readback_hash=true` 不能直接采信；v2 以「最终写入 → 回读 → sha256 → 独立 sidecar → 读 sidecar 核对」重建，且不在结果文件内嵌自身 sha。

## 二、v2 修复（evaluator_v2.py）

- 条件 5：使用**同一 run 关联**的 guard_log `self_unregister=SUCCESS`（guard_start pid == guard_result.pid；run_id/task_name 一致；日志顺序 guard_result_written → self_unregister=SUCCESS → guard_end；时间序） + `task_gone` + `benchpilot_zero`。
- 条件 7：所有字段定稿 → 写 `final_result.v2.json` → 回读 → sha256 → 写独立 sidecar `final_result.v2.sha256` → 读 sidecar 核对；不内嵌自身 sha。
- 其余六项：从原始证据重新推导并交叉核验（MANIFEST 23/23 + companion；run_id/task_name 一致性；expected_object 锚；baseline hashes；profiles）。
- 回归测试：`evaluator_v2_tests/test_evaluator_v2.py`（12 用例，覆盖正常/缺失证据/跨 run PID 混用/时序倒置/task_gone 假/run_id 不符/基线不符/清单篡改/sidecar 篡改/v1 保留）。

## 三、v2 重评结果（对原始 1500 证据；只读）

| 条件 | v1 | v2 |
|---|---|---|
| 1_target_identity_check | true | True |
| 2_deletion_action | true | True |
| 3_post_object_set | true | True |
| 4_integrity_check | true | True |
| 5_task_cleanup | **false（假阴性）** | True |
| 6_final_result_write | true | True |
| 7_readback_hash | true（时序缺陷，不采信） | True |
| 8_evidence_complete | true | True |
| **run_acceptance** | **FAIL（原始，永久保留）** | **PASS** |

- v2 最终结果文件 sha256：`daf7fca9a0f2362d62dbef174c13feee2e36d31f12a037bf574416586262a9fd`（sidecar `final_result.v2.sha256` 同值）。
- 原始 v1 保留：`final_result.v1.json` 与 v1 `final/final_result.json` 逐字节一致（sha256 `f65ac8924b561c25dce9337f52bfc09c084c315c5ed9f354ee849da53e97a11e`）；原始 v1 证据目录与 ZIP（386,890 B，sha256 `7b208c78…2ed67f`）未修改。
- **状态：v2 重评结果待独立审查（GPT）；D1 运行验收最终认定待独立审查通过后确认。**

---

*ZCode 主会话，2026-12-29；evaluator_v2 + 重评包（不重跑、不改 v1 证据）。*
