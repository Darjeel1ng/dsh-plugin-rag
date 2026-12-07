# v3.1-dev 变更清单（docQA 对象身份修订）

- 版本 `dsh-readme-eval/v3.1`，父版本 `dsh-readme-eval/v3`（未修改）
- 复核范围：197 个 Phase 3C 新增 docQA 正例（85 relevant / 112 partial），12 个批次
- 规则：先判对象身份（同一包 / 可验证别名 / 官方迁移 / 明确记录目标插件行为的文档），再判答案完整度
- **改动 197 个，未改动 0 个**

## 标签转移

| 旧标签 | 新标签 | 数量 |
|---|---|---:|
| partially_relevant | not_relevant | 112 |
| relevant | not_relevant | 85 |

对象判定分布：`{'different': 197}`；答案完整度：`{'none': 197}`
引文校验：229 通过 / 0 失败

## 证据

- evidence 变更记录 387 条（降级 pair 的旧引文移出指标集合、留在审计记录）
- heading 修正 **4** 处：

| query | chunk_id | 原 heading | 修正后 |
|---|---|---|---|
| q-security_privacy-016 | `md_cap512-9f0b6295f6c138dd` | English > Installation and quick start > Standalone CLI | English > Dynamic Analysis (Phase B) > Lockfile dependency intelligence > Bun |
| q-technical_power_user-003 | `md_cap512-0e56f1ba6b001873` | dsh-copy-image > English > Known limitations | dsh-copy-image > English > Fixed in 0.2.0 |
| q-technical_power_user-005 | `md_cap512-52cc4fc54015811e` | dsh-compaction-manager > How compaction runs | dsh-compaction-manager > Install |
| q-windows_desktop-007 | `md_cap512-c94c0879f8616cf1` | dsh-plugin-health > When DSH will not start at all | dsh-plugin-health > What 3.x promises |

## 验收

| 检查 | 结果 |
|---|---|
| queries_171 | PASS |
| v3_relevant_preserved_except_reviewed | PASS |
| target_pairs_197 | PASS |
| every_target_has_final_verdict | PASS |
| no_duplicate_verdicts | PASS |
| labels_valid | PASS |
| quotes_verified | PASS |
| positives_have_evidence | PASS |
| headings_consistent | PASS |
