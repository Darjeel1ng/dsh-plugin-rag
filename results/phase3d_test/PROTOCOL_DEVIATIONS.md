# Phase 3D 协议偏离与实现记录

协议 `reports/PHASE3D_PROTOCOL.md` 与配置 `configs/phase3d_test.json` 冻结于
`2026-12-06T06:21:39Z`。以下是执行中发生的、**不改变研究设计**的实现层偏离与修复。

## 1. Judge 输出的 `status` 大小写/同义词

部分 judge 把 `status` 写成 `OK`、`JUDGED`、`COMPLETED` 等。ingest 在**不改变标签、
理由与证据**的前提下把状态归一为 `ok` / `NEEDS_RETRY` / `INSUFFICIENT_EVIDENCE`；
原始 worker id 保留在 `worker` 字段，`judge` 统一记为 `deepseek-flash`。
影响：无标签变化；仅 schema 兼容。

## 2. 一个 dense 查询的候选深度是 85 而不是 100

`q-devops_infra-031` 的 dense top-300 chunk 只属于 85 个 repo，因此该 query 的
dense 深排名只有 85 个 repo。`candidate_depth=100` 是上界，不是保证；
hybrid 使用实际可用的 85 路 dense 候选。已写入 `RANKING_VALIDATION.json` 的
`min_base_repo_depth` 与 `depth_note`。影响：单个 query，无配置改动。

## 3. 盲判批次目录中的临时文件

一个 judge 在 `data/phase3d_test/batches/` 写了临时 JSON（`chunk_bulzz.json`）。
已移到 `tmp/stray_chunk_bulzz.json`；批次扫描改为只接受 `batch_\d{3}\.json`，
避免把临时文件当成批次。影响：无。

## 4. qrels 构建时补入裁决证据（实现 bug 修复）

第一次构建 v4-test 时，裁决把 `li-sky/dsh-aiservice-deeplink` 从 not_relevant 改为
partially_relevant，但 qrels 构建只从主判记录取证据，导致该正例短暂无证据。
修复为：裁决/物体审计为最终正例时，其已验证引文也进入正例证据集合，并写入
`evidence_changes_v4_test.jsonl`（action `added_evidence_phase3d_adjudication`）。
影响：1 个正例的证据；标签不变。

## 5. docQA 物体审计（质量闸门，非协议改动）

对 48 条 identified docQA 题上的 4 个正例，按协议同一 rubric 做独立盲审
（`data/phase3d_test/object_audit/`），2 个降级、2 个维持。原因：主判 judge 对
"same_package / target_behaviour" 的判断需要独立复核。记录旧值/新值/依据于
`data/eval_reviewed/v4_test/docqa_object_audit.json`。影响：2 个标签变化。

## 6. 未发生的偏离

- 没有根据 test 成绩改权重、k、池深、证据预算或指标；
- 没有重跑检索（一次完成，断点续跑未被触发）；
- 没有失败批次需要重试；
- 没有人工复核。
