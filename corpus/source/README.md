# corpus/source — 原始 snapshot（只读引用）

这里**不是**数据的副本，而是一个指向已解压 snapshot 的指针目录。
原因：物理复制会在这个 OneDrive 同步目录里再放一份约 600 MB 的数据，
而 snapshot 本身已经由 `checksums.sha256` 与分发包 SHA-256 固定住，复制不增加任何保证。

## 内容

| 文件 | 说明 |
|---|---|
| `SOURCE_POINTER.json` | snapshot 绝对路径、分发包路径与其 SHA-256、只读策略 |
| `README.md` | 本说明 |

## 实际数据位置

```
../../dsh-plugin-readme-corpus-20261118/dsh-plugin-readme-corpus-20261118/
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
