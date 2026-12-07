# v2 变更摘要（一页）

- 版本：`dsh-readme-eval/v2`
- 父版本：`dsh-readme-eval/v1`（未修改）
- dataset：`sha256:ef566c55ae1a175a26b988ab50a790bad39807f77742da357118193ac858168c`
- 335 条 query，dev 171 / test 164，query 文本、split、seed 全部未变

## 裁决

| 类别 | 数量 |
|---|---:|
| 第一轮已确认 | 3 |
| 本轮批准 | 77 |
| 未决（保留 v1 标签） | 19 |

77 项批准建议的构成：保持相关 15、部分满足 18、新增相关 3、不相关 3、补引文 18、保持+记录说明 20。

## 标签变化

| 标签 | v1 | v2 | 变化 |
|---|---:|---:|---|
| relevant | 502 | 487 | −16 转部分满足，−2 判不相关，+3 新增 |
| partially_relevant | 0 | 18 | +16 来自 relevant，+2 来自 ambiguous |
| ambiguous | 151 | 146 | −5（3 判不相关，2 转部分满足） |
| evidence 条目 | 488 | 529 | +41（获批引文 53 条，12 条原已存在，去重） |

具体改动：

- **判不相关（2）**：`q-advanced_dsh_user-004` 的 `Alphainfix/wechat-clawbot`（Limitations: “No group chats.”）与 `luzhengyangtx/dsh-telegram-duty`（FAQ: “Will the bot answer messages in groups? No …”）。
- **新增相关（3）**：`q-advanced_dsh_user-002` → `lsnnn123/dsh-screenshot-win`；`q-devops_infra-012` → `hi-wenw/dsh-telegram-channel`；`q-plugin_developer-006` → `MikotoMyWife/dsh-mcp-loader`。
- **ambiguous 判不相关（3）**：`q-devops_infra-011` → `1azybug/dsh-real-time-computer-use`；`q-devops_infra-014` → `Shadoso-w/dsh-cli-mode`；`q-web_profile-009` → `pd90506/dsh-ollama`。
- **转部分满足（18）**：16 个来自 relevant、2 个来自 ambiguous（`snnh/dsh-llm-service-lite`、`adithyanraj03/dsh-schedule-later`）。
- **补引文（18 题 / 53 条）**：全部写入对应 query 的 evidence，带 `provenance.review_row_id`；原有 evidence 一条未删。

## 未决项（19）与评分处理

- 构成：11 项“证据不足”（repo 级）+ 6 项第一轮待定（repo 级）+ 1 项 ambiguous 待定 + 1 项 query 级证据说明 = 19；其中 **17 项 label 级、2 项 query 级**。
- 处理：**v1 标签与所属名单原样保留**，不做任何删除；每条的 `review.pending[]` 记录 `status=pending_review`、`v1_label`、原因与来源轮次。
- 评分：这些 pair **不得当作 negative**。报告主表按 v2 原样计分（pending 沿用 v1 标签），并额外给一行 “excluding pending” 的敏感性结果；Phase 3 pooling 时必须重新裁决。
- 交叉情况：`q-web_profile-012` 的 `hsiu1214/dsh-a2a-notify` 有两条记录——D063（query 级“证据不足”，未决）与 D040（repo 级“部分满足”，已批准）。D063 不锁标签，故该 repo 按 D040 记为 partially_relevant；若你希望 D063 锁住 v1 标签，撤销 D040 即可。

## 校验

- v2 构建自检：**17/17 通过**（335 题、dev/test、文本/split/seed 未变、标签变动与预期一致、53 条引文、19 项未决、v1 未改）。
- v1 完整性：`verify_audit_exports.py` **19/19 通过**，dev/test hash 与 Phase 2 manifest 一致。

## 文件

| 文件 | SHA-256 |
|---|---|
| `data/eval_reviewed/v2/eval_dev.jsonl` | `1ba92e1d522db6f2f08202af1a2973288cc87df22b0cceddf16bfa7e6c498451` |
| `data/eval_reviewed/v2/eval_test.jsonl` | `b7243585c7c88299ac50aee25b55e7c135014520518099cda14c5ea10fb31152` |
| `data/eval_reviewed/v2/EVAL_MANIFEST_V2.json` | 见 manifest |
| `data/eval_reviewed/v2/decisions_v2.csv` | 见 manifest |
