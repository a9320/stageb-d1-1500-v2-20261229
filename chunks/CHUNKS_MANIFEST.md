# CHUNKS_MANIFEST · givegpt.rar · base64 分块（4 块）

**目标文件**：`givegpt.rar`，18222 字节，SHA-256 `fbe12148ceca61d1385cdbc7ec3559ae1a39e6aab39ee7e6443391feaf835453`。
**拼法**：按 part01 → part04 顺序，把每个 `chunks/partNN.txt` 的全部文本原样（无换行、无空白）依次拼接，
得到 24296 个字符的 base64 串；`base64.b64decode(...)` 后应为 18222 字节且 sha256 一致。
每块长度是 4 的倍数，可单独解码。

| 块 | 字符数 | 文本 sha256 | 解码字节数 | 解码后 sha256 |
|---|---|---|---|---|
| `part01.txt` | 8000 | `1b41ea4043d3405966b6c920f4cd3de82615e4fdb0fd1a736c77a2e37f283434` | 6000 | `5f3c3d2d47c29b9d9eb443f8c5bc082068f200462732fb797e15c8d8a6030d0b` |
| `part02.txt` | 8000 | `92641a14ef2b81ff53afd3861420f57e19a80c54b08ecd44386ae6ed7f7a6a8e` | 6000 | `48ff4a538ef77e6a11c8d006772226296d1dd91d87b76621e4efd8cb7ae5518c` |
| `part03.txt` | 8000 | `ea03c299378dac351911a417255cec1458121bb18a522a68c07baae652f16dea` | 6000 | `a97dadf9c8bf10d5b8430b7b32a4e48a3d3172a295b6dcdba036fe8f3f3ba5a5` |
| `part04.txt` | 296 | `4a36531ac708f8c0f1c0ea76b071b61558c62c16c9766f4b0eae66e0da97e46f` | 222 | `349cf2f0d0a944d7815a8e7ddc0781f4d78ddd33f12c474abb625f512d7af9ae` |

## 机器可读清单（JSON；顺序即拼接顺序）

```json
[{"part": "part01.txt", "chars": 8000, "text_sha256": "1b41ea4043d3405966b6c920f4cd3de82615e4fdb0fd1a736c77a2e37f283434", "decoded_bytes": 6000, "decoded_sha256": "5f3c3d2d47c29b9d9eb443f8c5bc082068f200462732fb797e15c8d8a6030d0b"}, {"part": "part02.txt", "chars": 8000, "text_sha256": "92641a14ef2b81ff53afd3861420f57e19a80c54b08ecd44386ae6ed7f7a6a8e", "decoded_bytes": 6000, "decoded_sha256": "48ff4a538ef77e6a11c8d006772226296d1dd91d87b76621e4efd8cb7ae5518c"}, {"part": "part03.txt", "chars": 8000, "text_sha256": "ea03c299378dac351911a417255cec1458121bb18a522a68c07baae652f16dea", "decoded_bytes": 6000, "decoded_sha256": "a97dadf9c8bf10d5b8430b7b32a4e48a3d3172a295b6dcdba036fe8f3f3ba5a5"}, {"part": "part04.txt", "chars": 296, "text_sha256": "4a36531ac708f8c0f1c0ea76b071b61558c62c16c9766f4b0eae66e0da97e46f", "decoded_bytes": 222, "decoded_sha256": "349cf2f0d0a944d7815a8e7ddc0781f4d78ddd33f12c474abb625f512d7af9ae"}]
```

