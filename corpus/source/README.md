# corpus/source — 原始 snapshot（只读引用）

本目录通过相对路径引用外部数据快照。请从项目根目录运行脚本，用下方的 SHA-256 校验数据。

## 内容

| 文件 | 说明 |
|---|---|
| `SOURCE_POINTER.json` | snapshot 相对路径、分发包路径与其 SHA-256、只读策略 |
| `README.md` | 本说明 |

## 默认位置（相对于项目根目录）

```
../dsh-plugin-readme-corpus-20261118/dsh-plugin-readme-corpus-20261118/
```

`scripts/prepare_corpus.py` 的解析顺序：

1. `--source <dir>`
2. `corpus/source/readme_corpus.jsonl`（若你之后真的放了一份副本进来）
3. `corpus/source/SOURCE_POINTER.json` → `snapshot_path`
4. 环境变量 `DSH_CORPUS_SNAPSHOT`

## 只读约定

- 处理脚本只以 `"rb"` 打开源文件，从不写入。
- 每文件校验：`checksums.sha256`（49 个文件）→ 49/49 匹配。
- 分发包校验：`dsh-plugin-readme-corpus-20261118.tar.zst` →
  `f2bfe522f71c25f97a912574da943bf5803bb20cbe858a1b6ffa4910fe89226d`（与旁路 `.sha256` 一致）。
- 解压出的 `readme_corpus.jsonl` → `f187a7813dd083aa0f033c44b4a4710a78eeddbdcbe867cb3b054a5f5968537f`。

## 如果 snapshot 被移动

更新 `SOURCE_POINTER.json` 里的 `snapshot_path` 即可，或运行时传 `--source`。
指针失效时 `prepare_corpus.py` 会直接报错退出，不会静默产生空 corpus。
