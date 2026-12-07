# Tier A 主数据集 — Corpus Inspection & Freeze Report

- 生成时间：2026-11-20T04:53Z（本地 2026-11-19 20:53 PST）
- 数据包：`dsh-plugin-readme-corpus-20261118`
- Schema：`dsh-plugin-readme-corpus/v2`
- 实验工作目录：`dsh-readme-rag/`
- 本阶段结论：**Tier A 24,339 条确认可用，已冻结**（源 24,340 条中按显式名单排除 1 条被截断的异常长 README，见 §8.1）；源数据无需修复

---

## 1. 实际读取的数据结构

数据包解压后有一层嵌套，真实根目录是
`dsh-plugin-readme-corpus-20261118/dsh-plugin-readme-corpus-20261118/`。

根据 `schema/schema.json` + 实际记录核对（不是按预设猜的）：

| 文件 | 行数 | 说明 |
|---|---:|---|
| `readme_corpus.jsonl` | 24,573 | 完整记录，**38 字段**，含 `readme` 正文 |
| `manifest.jsonl` | 24,573 | 同一条记录的元数据，**37 字段**，等于上一者去掉 `readme` |
| `readme_index.csv` | 24,573 | 轻量索引，12 列 |
| `ambiguous/ambiguous.jsonl` | — | 边界记录（未计入 accepted） |
| `rejected/rejected.jsonl` | — | 拒绝记录 |

`schema.json` 声明 18 个 required fields。实际观察到的字段并集与 schema 一致，
全部 24,573 条记录的 `schema_version` 均为 `dsh-plugin-readme-corpus/v2`。

关键字段含义（来自实际数据 + FINAL_REPORT 交叉确认）：

| 字段 | 含义 |
|---|---|
| `repo_id` | GitHub 数字 id（`github:1396773531`），无数字 id 时退化为 `github:<小写 owner/repo>` |
| `full_name` / `owner` / `repo_name` | `owner/repo` 及其拆分 |
| `repo_url` | canonical GitHub URL |
| `readme_path` / `readme_url` / `readme_canonical_url` | README 路径、抓取 URL、带 commit 的 GitHub blob URL |
| `readme_sha256` | 抓取到的**原始字节**哈希 |
| `content_sha256` | 归一化清洗后正文哈希（用于精确去重） |
| `readme_bytes` / `readme_chars` | 原始字节数 / 导出正文长度 |
| `readme_stats` | 校验阶段的统计（`chars`、`meaningful_chars`、`words`、`cjk_chars`、`headings`、`code_blocks`、`links`） |
| `commit_sha` / `version_id` / `version_type` | HEAD commit；解析失败时 `version_type=readme_sha256`，`version_id` 为哈希 |
| `discovery_sources` | 发现来源（可多个） |
| `readme_fetch_via` | 实际抓取通道：`raw` / `githack` / `cdn` |
| `validity` / `tier` / `has_dsh_manifest` / `validation_reasons` / `relevance_evidence` | 校验结论与证据 |

> 注意：`readme_stats.chars` 是**校验阶段**长度（含 `<img>`/base64），`readme_chars` 是**导出后**长度。
> 两者对 3,987 条记录不同（最大差 16,918），与 FINAL_REPORT §5.1 的解释一致，不是缺陷。

---

## 2. 数量与唯一性

全部与报告一致：

| 检查项 | 期望 | 实测 | 结果 |
|---|---:|---:|---|
| accepted 总数 | 24,573 | 24,573 | ✅ |
| Tier A | 24,340 | 24,340 | ✅ |
| Tier B | 233 | 233 | ✅ |
| `validity=valid` | 24,573 | 24,573 | ✅ |
| unique `repo_id` | 24,573 | 24,573（0 dup） | ✅ |
| unique `full_name` | 24,573 | 24,573（0 dup） | ✅ |
| unique `content_sha256` | 24,573 | 24,573（0 dup） | ✅ |
| unique `readme_sha256` | — | 24,573（0 dup） | ✅ |
| JSONL parse error | 0 | 0 | ✅ |
| 空行 | 0 | 0 | ✅ |

Tier A 子集内同样满足：`repo_id` 24,340 unique、`content_sha256` 24,340 unique。
（以上为**源数据**口径；冻结后的主 corpus 为 24,339 条，差额即 §8.1 排除的那 1 条。）

---

## 3. README 正文完整性

| 检查项 | 结果 |
|---|---|
| 空 README / 缺失 `readme` | 0 |
| 仅空白字符 | 0 |
| 含 NUL 或控制字符 | 0 |
| 长度 < 500 字符 | 0（最短 504，与报告一致） |
| `readme_chars == len(readme)` | 冻结 corpus 24,339 条逐条核对，0 不符 |
| 编码异常（mojibake） | 0：对 24,573 条做 “GB18030 编码→UTF-8 解码后中文增多” 检测，命中 0，正文编码正常 |
| 正文长度统计 | 与报告完全一致（见 §6） |
| 抓取截断 | `raw/` 中 4 条 `truncated=True`（2.5 MB 上限），其中 **1 条为 accepted**：`losebird/dsh-plugin-market`，已排除出主 corpus（见 §8.1） |

Tier A 正文规模（**24,339 条，已排除 §8.1 那条**）：合计 **190,062,812 字符** / 265,278,016 UTF-8 字节，
min 504 / median 5,296.0 / p90 15,731.6 / p99 41,631.8 / max 437,293 / mean 7,808.98。

> 无 “明显损坏记录”。所有记录均通过 `>=500 chars` 与 `>=250 meaningful chars` 门槛；
> 唯一的完整性瑕疵是那条被 2.5 MB 抓取上限截断的记录，已按 §8.1 移出主 corpus 并留档。

---

## 4. Provenance 完整性

12 个 provenance 关键字段（`discovery_sources`、`readme_path`、`readme_url`、
`readme_canonical_url`、`readme_sha256`、`content_sha256`、`acquired_at`、
`validated_at`、`validity`、`tier`、`readme_fetch_via`、`readme_http_status`）
**空值计数全部为 0**。

18 个 required fields 中：

- 真正缺失（字段不存在或 `null`）：**0 条**
- 存在但为空列表：`relevance_evidence` **542 条**（541 Tier A + 1 Tier B）

这 542 条并非缺字段，而是“仅凭 `package.json` 的 `dsh` manifest 判定、README 中无关键词命中”的记录，
`validation_reasons=["dsh_manifest"]`，语义上合法。**不作修改**，已在
`tier_a_stats.json` 的 `empty_but_present_required_field_counts` 中单独记录。

**唯一一处轻微异常（仅记录，未修复）**：Tier B 记录 `sunqing975/dsh-skills-hub`
的 `relevance_evidence` 为空列表，但 `validation_reasons=["readme_evidence"]`。
按 Tier B 规则应保留 README 匹配到的正则证据，实际为空 —— 可能是导出时未回填。
该记录仅 1 条，且 Tier B 不进入主实验集，不影响 Tier A。

版本标识：

| 项 | 数量 |
|---|---:|
| `version_type=commit_sha` | 7,009（28.8%） |
| `version_type=readme_sha256` | 17,331（71.2%） |

与报告的 commit 覆盖率 28.7%（全 corpus 7,054）一致。

---

## 5. manifest ↔ corpus join

`manifest.jsonl` 与 `readme_corpus.jsonl` **严格逐行 1:1 对齐**：

- 对齐行数：24,573 / 24,573
- `repo_id` 错位：0
- 字段集合差异：0（manifest 恰好是 corpus 去掉 `readme`）
- 共有字段值差异：**0**

因此 join 可稳定用行号，也可用 `repo_id` / `full_name`。

---

## 6. 与原始报告的差异

18 项可对账指标中 **15 项完全一致，3 项为统计口径差异，均非数据缺陷**：

| 指标 | 报告 | 实测 | 原因 |
|---|---:|---:|---|
| `readme_bytes_total` | 275,016,092 | 275,016,092 | ✅ 一致。注意这是 `sum(readme_bytes)`（原始抓取字节），不是清洗后 UTF-8 字节（269,581,061）。首轮 inspection 误用了后者，已修正 |
| `readme_chars_p99` | 41,589 | 41,589 | ✅ 一致，但只有用 `sorted[int(0.99*N)]` 索引口径才能复现；`nearest_rank`=41,500、`linear`=41,524.92。属 percentile 定义差异 |
| `readme_chars_mean` | 7,877 | 7,877.06 | ✅ 报告存的是 `int()` 截断值 |
| 其余 15 项 | — | — | 完全一致，含 median 5,288、p90 15,704、min 504、max 2,097,323、字符总量 193,562,974、fetch_via `{raw:14372, githack:4058, cdn:6143}`、readme_path `{README.md:24568, readme.md:4, docs/README.md:1}` |

**结论：没有需要修复的数据问题。原始数据未被改动。**

---

## 7. 原始 snapshot 完整性

| 校验 | 结果 |
|---|---|
| `checksums.sha256` 逐文件校验（49 个文件，约 700 MB） | **49/49 匹配**，0 缺失 |
| 分发压缩包 `dsh-plugin-readme-corpus-20261118.tar.zst` | `f2bfe522…9226d`，与 `.sha256` 旁文件**一致** |
| 本阶段对 snapshot 的写入 | **无**（只读打开，未创建/删除/修改任何文件） |

---

## 8. Processed corpus

工作目录 `dsh-readme-rag/`：

| 文件 | 记录数 | 大小 | SHA-256 |
|---|---:|---:|---|
| `data/processed/tier_a_corpus.jsonl` | 24,339 | 311,717,830 B（297.3 MiB） | `ef566c55ae1a175a26b988ab50a790bad39807f77742da357118193ac858168c` |
| `data/processed/tier_a_manifest.jsonl` | 24,339 | 41,333,477 B | `e665a53d96f82842ce04b1f7d80d36bb40cbcf2dc61446d33d8051a732fb1369` |
| `data/holdout/tier_b_corpus.jsonl` | 233 | 2,230,637 B | `c8613e7ba15403ddedea358ca490dc766af46d8a9c183932189e4fb4d24bdc57` |
| `data/holdout/excluded_corpus.jsonl` | 1 | 2,514,314 B | `54ef2b030a05835112c98a55b87953e4ccc61254929043c53e6274a520f4b8a7` |
| `data/processed/tier_a_stats.json` | — | 2.6 KB | Tier A 统计 |
| `datasets/FROZEN_DATASET_MANIFEST.json` | — | — | 冻结清单 |

源快照基准：

| 文件 | 大小 | SHA-256 |
|---|---:|---|
| `readme_corpus.jsonl` | 318,791,054 B | `f187a7813dd083aa0f033c44b4a4710a78eeddbdcbe867cb3b054a5f5968537f` |
| `manifest.jsonl` | 44,002,757 B | `0f1332e2c6456902ff8c44209dae0325b0886f2cbcdb5710c4ab08202ed2bb5b` |

**Dataset ID：`sha256:ef566c55ae1a175a26b988ab50a790bad39807f77742da357118193ac858168c`**

处理规则：记录保持源文件顺序、字段逐一原样保留（不重新分类、不重新校验、不改正文），
仅做规范化重序列化（UTF-8、紧凑分隔符、`\n` 结尾、无时间戳），因此对固定快照可复现。
Tier B 完整保留在 `data/holdout/`，不进入主实验集。

### 8.1 排除决定（1 条）

按你的要求，把唯一的异常长 repo 移出主 corpus：

| 项 | 值 |
|---|---|
| repo | `losebird/dsh-plugin-market` |
| tier | A |
| 清洗后长度 | 2,097,323 字符（第二名 `Ericwong5021/deepseek-plugin-store` 为 437,293，仅为它的 20.8%） |
| 原因 | `raw.truncated=true`：抓取时撞上 2,500,000 字节上限，正文尾部确定缺失 |
| 影响 | 主 corpus 24,340 → **24,339**；字符总量减少 2,097,323；`max` 从 2,097,323 降到 437,293 |
| 留档 | 完整记录（38 字段，含正文）写入 `data/holdout/excluded_corpus.jsonl` |

实现方式：`prepare_corpus.py` 里的 `EXCLUDED_REPOS` 白名单（按 `full_name` 键，
每条写清理由）。它是**显式且可逆**的——删掉对应条目重跑即可恢复，不依赖长度阈值，
也不会误伤其它长 README。`smoke_test.py` 会校验被排除的 repo 确实不在主 corpus 中。

> 注：其它 18 条 ≥100k 字符、4 条 ≥200k 字符的 README 未受影响（它们没有被截断，
> 是完整的正文）。如果你想要“按长度上限一刀切”，改成阈值规则即可，告诉我阈值。

---

## 9. 后续程序从哪里开始读

```python
CORPUS = "dsh-readme-rag/data/processed/tier_a_corpus.jsonl"      # 主 corpus，逐行 JSON
META   = "dsh-readme-rag/datasets/FROZEN_DATASET_MANIFEST.json"    # 先读它，校验 sha256 再跑实验
```

推荐启动流程：

```python
import hashlib, json

frozen = json.load(open(META, encoding="utf-8"))
assert frozen["dataset_id"] == "sha256:ef566c55ae1a175a26b988ab50a790bad39807f77742da357118193ac858168c"

# 校验（可选，约 2 秒）：确认读到的是同一个 dataset
h = hashlib.sha256()
with open(CORPUS, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h.update(chunk)
assert h.hexdigest() == frozen["processed_corpus"]["sha256"]

# 读取
with open(CORPUS, encoding="utf-8") as f:
    for line in f:
        rec = json.loads(line)          # repo_id / full_name / readme / content_sha256 / ...
```

只要 `dataset_id` 与 `processed_corpus.sha256` 不变，就认为后续实验使用的是同一个 dataset。
`tier_a_manifest.jsonl` 可用于不读正文的元数据扫描（例如统计、分层抽样）。

---

## 10. 复现与验证

```bash
python scripts/prepare_corpus.py      # 重建 Tier A corpus + manifest（确定性）
python scripts/smoke_test.py          # 重读全量，校验记录数 / schema / sha256
python scripts/inspect_corpus.py      # 重新生成本报告的底层统计
```

- 多次运行 `prepare_corpus.py`（含只改统计/校验逻辑的中间版本）产出的 `tier_a_corpus.jsonl`
  **SHA-256 始终相同**（排除前 `ca29cfdd…0962`，排除后 `ef566c55…168c`，改版后重跑仍为
  `ef566c55…168c`），确定性已验证。
- `smoke_test.py`：**21/21 通过**（记录数、文件大小、sha256、schema、tier、唯一性、
  `readme_chars` 一致性、Tier B holdout、排除项留档与“被排除 repo 不在主 corpus”）。
- 运行耗时：prepare ≈ 4 s，smoke ≈ 10 s（本地 SSD）。

---

## 11. 已知限制

1. **已被排除**：`losebird/dsh-plugin-market` 因 `raw.truncated=true`（2.5 MB 抓取上限）
   且长度是第二名 4.8 倍，按 §8.1 移出主 corpus，完整记录留档在
   `data/holdout/excluded_corpus.jsonl`。数据包本身的这条痕迹未改动。
2. Tier B 精确率仅 44%（报告 §4.5），故排除出主实验集；Tier A 99.84%。
3. `commit_sha` 覆盖 28.8%，其余以 `readme_sha256` 作为版本标识 —— 下游若需严格版本对齐，
   应按 `version_type` 分层处理。
4. 29% 的 README 来自 jsDelivr/githack CDN，可能比 HEAD 晚数小时；`readme_fetch_via` 已记录通道。
5. `stars` / `description` / `language` 来自发现快照，可能过期；4,480 条 Tier A 记录 `language` 为空。
6. `sunqing975/dsh-skills-hub`（Tier B）`relevance_evidence` 为空但 `validation_reasons=["readme_evidence"]`，
   疑似导出时未回填证据，仅 1 条且不进入主实验集。
7. 本阶段**未**做 chunking / embedding / retrieval / 评测集构建。
