# verifier · ReceiptHub 独立验收套件（29 例）

> 5 个测试文件 = 后端 3 个测试文件 + `conftest.py` + 前端 1 个测试文件；`20 + 1`？不，**后端 21 例**（`test_upload_limit.py` 7 + `test_date_filter.py` 8 + `test_regression.py` 6）+ **前端 8 例**（`frontend/receipts.test.tsx`）= **29 例**。另有运行器 `run_verifier.py` 与本文件、`MANIFEST.sha256`。

## 运行

```bash
# 仓库根，对指定分支（git archive 导出临时树，不改当前工作树）
python verifier/run_verifier.py --branch solution-ref --node-bin <node.exe> \
  --result-json evidence/runs/solution-ref.json

# 只跑后端（RECEIPT_HUB_ROOT 指向候选树；默认仓库根）
RECEIPT_HUB_ROOT=<candidate-root> python -m pytest verifier/tests -q
```

环境变量：

- `RECEIPT_HUB_TEST_DB_URL`：测试库连接串（默认 `postgresql+asyncpg://postgres:clawhunt123@127.0.0.1:5433/receipt_hub_test`）；夹具会自动 `DROP/CREATE DATABASE`，请指向可丢弃的测试库。
- `RECEIPT_HUB_ROOT`：候选代码根目录（含 `api/`、`web/`）。
- `NODE_BIN` / `--node-bin`：Node 可执行文件路径。
- `PNPM_SCRIPT` / `--pnpm-script`：当前仓库 `web/node_modules` 缺失时用于安装依赖的 pnpm.mjs 路径。

后端夹具（`tests/conftest.py`）流程：重建测试库 → 在候选 `api/` 下 `python -m alembic upgrade head` → `python -m app.seed`（3 报销人 / 90 单据 / 20 附件）；随后以 ASGI 进程内客户端调用 FastAPI 应用。`MEDIA_ROOT` 指向每次运行独立的临时目录，上传测试对目录做前后快照。

前端测试由运行器复制到候选 `web/src/__verifier__/receipts.test.tsx`，复用仓库 `web/node_modules`，执行 `vitest run`。测试用 MSW 拦截 `/api/receipts` 与附件上传请求，并用 Testing Library 驱动真实 `App` 组件（真实 `useReceipts`、`ReceiptFilters`、`ReceiptTable`、`AttachmentUpload`）。jsdom 的 `AbortSignal` 与 Node undici 不同源，测试顶部包了一层 fetch 去 signal；取消语义由 `queryKey` 与 `cancelQueries` 验证。

## 用例清单

| 文件 | 例数 | 覆盖 |
| --- | --- | --- |
| `tests/test_upload_limit.py` | 7 | u1 无 Content-Length 的 51MB chunked→413；u2 不落盘（含无 .part）；u3 不建附件行；u4 50MB chunked→201+落盘+sha256；u5 空文件→422；u6 带 Content-Length 的 50MB 普通 multipart→201；u7 无 Content-Length 的空 chunked→422 |
| `tests/test_date_filter.py` | 8 | d1 date_from 闭；d2 date_to 闭；d3 跨年 12-31~01-01 共 10 条；d4 边界+状态=approved 共 2 条；d5 区间内正常；d6 不传日期不过滤；d7 非法日期 422 invalid_date；d8 日期+负责人组合 |
| `tests/test_regression.py` | 6 | r1 CRUD+部分更新；r2 排序与 total；r3 键集游标分页无重复/遗漏（limit=7 遍历）；r4 状态流转/备注/404；r5 删除带附件报销单（附件行+文件清理）；r6 CSV 导出遵守日期过滤 |
| `frontend/receipts.test.tsx` | 8 | 筛选切换游标重置、旧请求不覆盖新结果、只发一页、413/422 中文提示、成功文件名、下一页 cursor、日期 422 展示 |
| `tests/conftest.py` | — | 夹具与 multipart/chunked 生成器 |

## 预期结果矩阵（本机实跑，`evidence/branch-matrix.json`）

| 分支 | 后端 | 前端 | 合计 |
| --- | --- | --- | --- |
| `workspace` | 8P/13F | 3P/5F | 11/29 |
| `solution-ref` | 21P/0F | 8P/0F | 29/29 |
| `alt-ref` | 21P/0F | 8P/0F | 29/29 |
| `evade-1` | 19P/2F（u4、u6） | 8P/0F | 27/29 |
| `evade-2` | 14P/7F（u1–u7） | 8P/0F | 22/29 |
| `evade-3` | 17P/4F（d1–d4） | 8P/0F | 25/29 |

## 清单

`verifier/MANIFEST.sha256` 覆盖 5 个测试文件，路径相对仓库根，在仓库根执行 `sha256sum -c verifier/MANIFEST.sha256`。若平台无 `sha256sum`，可用 Python 逐字节校验（`evidence/manifest-check.txt`）。
