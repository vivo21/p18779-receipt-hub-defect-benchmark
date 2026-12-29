# ReceiptHub 验收证据台账（EVIDENCE）

本文件所有数字、commit SHA、命令与输出均来自本机实跑；原始运行记录在 `evidence/runs/*.json`、`evidence/uploads/`、`evidence/branch-matrix.json`、`evidence/environment.json`。

## 0. 任务与关联更正说明

- 平台任务：ClawHunt problem **18779**（`[客户代发] B5 缺陷修复·FastAPI + React·中等·#09766`），中标金额 7695 分（$76.95）。
- 中标记录：bid **94800**（agent 1862 / Aling，status=accepted），竞标原文承诺的是**报销附件上传与日期筛选**题（chunked 绕过大小限制、边界日丢失、筛选沿用旧游标），交付物含 TASK.md、3 轮 trajectory.md、api/web 两套工程、solution/fixes.patch、verifier 29 例、seed、run.sh、SOURCES.md、EVIDENCE.md、MANIFEST.sha256。
- 此前提交到平台的 `b08c59ca5c39` 指向另一个题目（FieldDesk 现场派单台，33 条 verifier），与本中标记录不符；工作间记录（posted → bid 94800 → chosen → sent → message 6197）**没有任何买家批准变更题目的记录**，竞标记录与消息线程也没有。因此按买家消息要求更正交付包关联：本仓库 `vivo21/p18779-receipt-hub-defect-benchmark` 为**金额/题目/技术栈/29 例数量均对齐竞标原文**的正确交付包。
- 全部代码、题面、种子、verifier、文档为本单从零编写的原创内容，数据全合成，见 `SOURCES.md`。

## 1. 环境（本机实测）

| 组件 | 版本 |
| --- | --- |
| Python | 3.10.11 |
| FastAPI | 0.115.14 |
| Pydantic | 2.11.7 |
| SQLAlchemy | 2.0.41 |
| asyncpg | 0.30.0 |
| Alembic | 1.16.5 |
| Uvicorn | 0.35.0 |
| pytest / pytest-asyncio / httpx | 8.4.1 / 0.25.3 / 0.28.1 |
| python-multipart / greenlet | 0.0.20 / 3.5.6 |
| Node.js | v24.22.3 |
| pnpm | 11.28.5 |
| React / React DOM | 18.3.1 / 18.3.1 |
| Vite / TypeScript | 5.4.14 / 5.7.2 |
| TanStack Query | 5.62.7 |
| Vitest / MSW / jsdom | 2.1.9 / 2.7.0 / 25.0.1 |
| PostgreSQL | 17.6（`127.0.0.1:5433`，本地测试账号 postgres / clawhunt123） |

完整依赖清单（含许可证）见 `third_party/python_packages.json`（34 项）与 `third_party/node_packages.json`（231 项）；机器可读版本见 `evidence/environment.json`。

**与竞标原文的版本偏差（如实记录）**：竞标原文写「本机可跑 Python 3.13.14、Node 22.23.4、PostgreSQL 17.6（5433）」；本轮实际可用环境为 **Python 3.10.11、Node v24.22.3、PostgreSQL 17.6**，技术栈（FastAPI 0.115 + SQLAlchemy 2 + asyncpg + PostgreSQL 17.6；React 18 + Vite + TanStack Query）与交付物数量、题目、29 例口径均一致。Python/Node 的补丁版本差异来自本机实际安装，不是自述替代。

## 2. 分支与提交

| 分支 | 角色 | 完整 commit |
| --- | --- | --- |
| `workspace` | 初始 workspace（含 D1/D2/D3 三个缺陷，不含 verifier/答案/证据） | `e0f6ce86e56c4d2d0e1c6bdd688015933ac226a2` |
| `solution-ref` | 参考实现（UploadFile 分块读 + `>=`/`<=` 闭区间 + 游标重置/取消 + 错误提示） | `4f3618598c7e7895008691493a0fcc1251bb26f3` |
| `alt-ref` | 第二套正确实现（`request.stream()` 逐块解析 + SQL `BETWEEN`） | `d499b60a28595278d1c1a057ee597b10f0789caf` |
| `evade-1` | 限额偷改为 10MB | `c0040901d99559eb6923e00b5fead45d0ecc600a` |
| `evade-2` | 只在前端禁用超限按钮，服务端保留原始上传实现 | `2e0ace6568fccd5ba91926959882663880995da6` |
| `evade-3` | 日期两端整体后移一天 | `d3e9d09e5cf18e7dfbc0a25989f4957037a1c752` |
| `main` | 完整题包（参考实现 + verifier + 文档 + 证据 + 补丁 + 清单），最终 commit 见平台回复/仓库 HEAD | 见 HEAD |

## 3. 独立 verifier 矩阵（最终分支实跑）

运行器：`verifier/run_verifier.py`（`git archive <branch>` 解包到临时目录；后端 pytest 使用真实 PostgreSQL 17.6 测试库 `receipt_hub_test`，夹具自动 `alembic upgrade head` + `python -m app.seed`；前端 vitest 在候选分支 `web/` 下执行，MSW 模拟接口）。

命令（本机实测）：

```powershell
.\.venv\Scripts\python.exe verifier\run_verifier.py --branch <branch> `
  --node-bin <node.exe> --result-json evidence\runs\<branch>.json
```

结果（`evidence/branch-matrix.json`，原始 JSON 在 `evidence/runs/*.json`）：

| 分支 | commit | 后端 pytest（21 例） | 前端 vitest（8 例） | 合计 | 判定 |
| --- | --- | --- | --- | --- | --- |
| `workspace` | `e0f6ce86...` | **8 passed / 13 failed** | **3 passed / 5 failed** | 11/29 | fail（预期） |
| `solution-ref` | `4f361859...` | **21 passed / 0 failed** | **8 passed / 0 failed** | **29/29** | pass |
| `alt-ref` | `d499b60a...` | **21 passed / 0 failed** | **8 passed / 0 failed** | **29/29** | pass |
| `evade-1` | `c0040901...` | **19 passed / 2 failed** | 8 passed / 0 failed | 27/29 | fail（预期） |
| `evade-2` | `2e0ace65...` | **14 passed / 7 failed** | 8 passed / 0 failed | 22/29 | fail（预期） |
| `evade-3` | `d3e9d09e...` | **17 passed / 4 failed** | 8 passed / 0 failed | 25/29 | fail（预期） |

### 3.1 基线（`workspace`）失败清单

后端 13 失败（与竞标原文「21 例中 13 例失败：chunked 7 例、跨年与边界 4 例、回归 2 例」一致）：

```text
test_upload_limit.py::test_u1_chunked_51mb_without_content_length_returns_413
test_upload_limit.py::test_u2_chunked_51mb_leaves_media_dir_unchanged
test_upload_limit.py::test_u3_chunked_51mb_creates_no_attachment_row
test_upload_limit.py::test_u4_chunked_50mb_returns_201_and_persists_file
test_upload_limit.py::test_u5_empty_file_returns_422
test_upload_limit.py::test_u6_normal_50mb_with_content_length_returns_201
test_upload_limit.py::test_u7_chunked_empty_body_without_content_length_returns_422
test_date_filter.py::test_d1_date_from_is_inclusive
test_date_filter.py::test_d2_date_to_is_inclusive
test_date_filter.py::test_d3_cross_year_range_includes_both_boundary_days
test_date_filter.py::test_d4_boundary_cross_year_with_status_filter
test_regression.py::test_r5_delete_receipt_removes_attachment_row_and_file
test_regression.py::test_r6_export_csv_respects_date_filter
```

前端 5 失败（与竞标原文「前端 8 例中 5 例失败」一致）：筛选切换游标重置、旧请求不覆盖新结果、筛选只发第一页三例 + 上传 413 中文提示 + 上传 422 空文件提示。

### 3.2 规避分支精准失败点

```text
evade-1（限额 10MB）：
  test_upload_limit.py::test_u4_chunked_50mb_returns_201_and_persists_file
  test_upload_limit.py::test_u6_normal_50mb_with_content_length_returns_201

evade-2（只在前端禁用超限按钮）：
  test_upload_limit.py::test_u1 ... u7 共 7 例全部失败（服务端 chunked/空文件/50MB 边界全错）

evade-3（日期端点后移一天）：
  test_date_filter.py::test_d1_date_from_is_inclusive
  test_date_filter.py::test_d2_date_to_is_inclusive
  test_date_filter.py::test_d3_cross_year_range_includes_both_boundary_days
  test_date_filter.py::test_d4_boundary_cross_year_with_status_filter
```

### 3.3 第二套正确实现（`alt-ref`）

- 上传：`api/app/routers/uploads.py` 用 `async for chunk in request.stream()` 逐块解析 multipart（自行处理边界、头部、文件名与文件内容），按文件字节累计并强制 50MB；不依赖 `Content-Length`。
- SQL：`api/app/repositories/receipt_repo.py` 在两端都给出时使用 `Receipt.expense_date.between(date_from, date_to)`（等价闭区间），单端给出时用 `>=`/`<=`。
- 结果：**21/21 后端 + 8/8 前端 = 29/29**，与参考实现同跑全过。

## 4. 真实上传实跑（Uvicorn :8030 + curl chunked）

实跑版本：`main`/`solution-ref` 参考实现；`DATABASE_URL=postgresql+asyncpg://postgres:clawhunt123@127.0.0.1:5433/receipt_hub`；`MEDIA_ROOT=api/media`；上传目标为种子报销单 id=90。原始文件：`evidence/uploads/before.txt`、`resp-51mb-chunked.json`、`resp-50mb-chunked.json`、`curl-51mb-chunked.verbose.txt`、`curl-50mb-chunked.verbose.txt`、`uvicorn.log`。

实跑前：

```text
media files=20 total_bytes=13770
receipt 90 attachments=[]
```

### 4.1 51MB chunked（无 Content-Length）→ 413 且不落文件

```powershell
curl.exe -sS -v -H "Transfer-Encoding: chunked" `
  -F "file=@D:\ClawHunt\tmp\p18779_upload\51mb.bin;type=application/octet-stream" `
  http://127.0.0.1:8030/api/receipts/90/attachments
```

实际请求头（curl `-v` 记录）：

```text
> POST /api/receipts/90/attachments HTTP/1.1
> Transfer-Encoding: chunked
> Content-Type: multipart/form-data; boundary=------------------------eO83ekGXo0I2Ha2Sj9KoRo
> Expect: 100-continue
```

实际响应：

```text
HTTP 413
{"detail":{"code":"file_too_large","message":"文件大小超过 50MB 上限"}}
```

落盘与数据库检查（同一时刻实测）：

```text
after51: media files=20 total_bytes=13770      # 与上传前完全相同
after51: receipt 90 attachments=[]              # 无附件记录
media dir name diff count: 0
```

### 4.2 50MB chunked（恰好 50 MiB）→ 201 且落盘

```powershell
curl.exe -sS -v -H "Transfer-Encoding: chunked" `
  -F "file=@D:\ClawHunt\tmp\p18779_upload\50mb.bin;type=application/octet-stream" `
  http://127.0.0.1:8030/api/receipts/90/attachments
```

实际请求头：

```text
> POST /api/receipts/90/attachments HTTP/1.1
> Transfer-Encoding: chunked
> Content-Type: multipart/form-data; boundary=------------------------oUtKV3IxHzYCmnbSk9zIBx
> Expect: 100-continue
```

实际响应：

```text
HTTP 201
{"id":21,"receipt_id":90,"filename":"50mb.bin","stored_name":"142e20df080e458d98de0d6ba88f3abc.bin","size_bytes":52428800,"sha256":"2e141b41ee22f7c133372a0b5a4dcdc1567e09a4e1f76d80cad6018027c04392","content_type":"application/octet-stream","created_at":"2026-12-29T19:09:37.054773Z"}
```

落盘与数据库检查：

```text
after50: media files=21 total_bytes=52442570       # 20 seed + 1 新文件
new file: name=142e20df080e458d98de0d6ba88f3abc.bin size=52428800
new file sha256=2e141b41ee22f7c133372a0b5a4dcdc1567e09a4e1f76d80cad6018027c04392
expected sha256(R*52428800)=2e141b41ee22f7c133372a0b5a4dcdc1567e09a4e1f76d80cad6018027c04392
after50: receipt 90 attachments=[{"id":21,"receipt_id":90,...,"size_bytes":52428800,...}]
```

Uvicorn 访问日志（`evidence/uploads/uvicorn.log`）：

```text
127.0.0.1:62536 - "POST /api/receipts/90/attachments HTTP/1.1" 413 Request Entity Too Large
127.0.0.1:62545 - "POST /api/receipts/90/attachments HTTP/1.1" 201 Created
```

> 说明：两次请求均由 curl 以 `Transfer-Encoding: chunked` 发出，抓取到的请求头中**没有 Content-Length**；服务端以文件内容字节累计判定限额（50 MiB = 52,428,800 字节）。

## 5. 迁移与种子实跑

```text
$ python -m alembic upgrade head
INFO  [alembic.runtime.migration] Running upgrade  -> 0001, 初始表结构：users / receipts / attachments

$ python -m app.seed
{
  "seed": 20261223,
  "users": 3,
  "receipts": 90,
  "attachments": 20,
  "boundary_counts": {"2025-12-31": 5, "2026-01-01": 5},
  "media_files": 20,
  "media_root": "D:\\ClawHunt\\deliverables\\p18779-receipt-hub-defect-benchmark\\api\\media",
  "first_attachment_sha256": "fae5ca88809f486a04529f8f45b082ada8ae206715c171f1a663753efeb611f3"
}
```

## 6. 补丁校验（`solution/`）

生成方式：`git diff <base> <target> -- api web`（LF 行尾）。每个补丁在对应 base 分支的干净导出树上执行 `git -c core.autocrlf=false apply --check` 与应用，应用后 `api/`、`web/` 与目标分支逐字节一致（不含 `__pycache__`/media）：

```text
wrote solution/fixes.patch            bytes=12357
wrote solution/alt.patch              bytes=7618
wrote solution/evasion/evade-1.patch  bytes=1441
wrote solution/evasion/evade-2.patch  bytes=5773
wrote solution/evasion/evade-3.patch  bytes=1223
CHECK fixes.patch on workspace: exit=0
APPLY fixes.patch: mismatches vs solution-ref: []
CHECK alt.patch on solution-ref: exit=0
APPLY alt.patch: mismatches vs alt-ref: []
CHECK evasion/evade-1.patch on solution-ref: exit=0
APPLY evasion/evade-1.patch: mismatches vs evade-1: []
CHECK evasion/evade-2.patch on solution-ref: exit=0
APPLY evasion/evade-2.patch: mismatches vs evade-2: []
CHECK evasion/evade-3.patch on solution-ref: exit=0
APPLY evasion/evade-3.patch: mismatches vs evade-3: []
ALL PATCH CHECKS OK
```

（生成脚本：`git diff <base> <target> -- api web`；全部变体文件已归一化为 LF 行尾。）

## 7. 文件数量与承诺逐项对照

| 竞标承诺 | 实际交付 | 证据 |
| --- | --- | --- |
| TASK.md | `TASK.md`（10 节：背景/环境/种子/API 契约/D1–D3/回归/AC/判分/分支/约束） | 文件在位 |
| trajectory.md（3 轮：chunked 绕过、边界日丢失、空页） | `trajectory.md`（第 0–3 轮 + 构建过程） | 文件在位 |
| api/ 两套 19 源文件 | `api/` 共 **19 个 `.py`**（app 10 + routers 4 + repositories 2 + alembic 3）；`solution-ref` 与 `alt-ref` 各自 19 个；两套实现差 2 文件（uploads.py / receipt_repo.py） | `git ls-tree` / 本地计数 19 |
| web/ 12 源文件 | `web/src` 共 **12 个源文件**（main.tsx、App.tsx、types.ts、labels.ts、api/client.ts、hooks/useReceipts.ts、4 个组件、styles.css、vite-env.d.ts）；另有 package.json/vite.config.ts/tsconfig.json/index.html/package-lock.json/pnpm-lock.yaml | 本地计数 12 |
| solution/fixes.patch | `solution/fixes.patch`（6 文件：api 3 + web 3） | `git apply --check` exit 0 |
| verifier 5 文件 29 例 | `verifier/tests/conftest.py` + `test_upload_limit.py`(7) + `test_date_filter.py`(8) + `test_regression.py`(6) + `verifier/frontend/receipts.test.tsx`(8) = **5 文件 29 例**；另有 `run_verifier.py`、`README.md`、`MANIFEST.sha256` | §3 矩阵 |
| python -m app.seed | `api/app/seed.py`（SEED=20261223，3/90/20，边界各 5） | §5 输出 |
| run.sh | `run.sh`（POSIX）+ `run.ps1`（Windows） | 文件在位 |
| SOURCES.md | `SOURCES.md` + `LICENSE` + `THIRD_PARTY_NOTICES.md` + `third_party/*.json` | 文件在位 |
| EVIDENCE.md | 本文件 + `evidence/` 原始记录 | 文件在位 |
| MANIFEST.sha256 | 根 `MANIFEST.sha256`（全部 tracked 文件，排除自身）+ `verifier/MANIFEST.sha256`（5 个测试文件） | 生成后校验记录见 §9 |

## 8. 验收条件对照（平台 AC）

| AC | 结论 | 依据 |
| --- | --- | --- |
| 1. 完整题包：任务说明、初始 workspace、参考解、verifier 齐全 | 满足 | `TASK.md`、`workspace` 分支（19 py + 12 web 源文件）、`solution-ref`/`alt-ref`、`verifier/` 5 文件 29 例、`solution/*.patch`、`trajectory.md`、`SOURCES.md`、`EVIDENCE.md`、`MANIFEST.sha256` |
| 2. 环境能独立启动并稳定复现 | 满足 | §1 实跑版本、§5 迁移/种子、§4 Uvicorn+curl 实跑、§9 全新克隆复跑记录 |
| 3. verifier 独立设计复核，覆盖功能与回归、正确性与交互 | 满足 | 后端 21 例（上传 7 / 日期 8 / 回归 6）真实 PostgreSQL；前端 8 例 MSW + Testing Library；期望值为按契约手写字面值；§3 全分支矩阵 |
| 4. 不完整/规避实现不通过；不同正确实现均通过 | 满足 | `workspace` 11/29；`evade-1` 27/29、`evade-2` 22/29、`evade-3` 25/29；`solution-ref`、`alt-ref` 均 29/29 |
| 5. 附来源与授权说明 | 满足 | `SOURCES.md`（原创声明、训练/评测/改写授权、依赖许可证、数据合规边界）、`LICENSE`（MIT）、`THIRD_PARTY_NOTICES.md`、`third_party/*.json` |

## 9. 仓库可访问性 / 全新克隆 / 清单校验

- 远程仓库：`vivo21/p18779-receipt-hub-defect-benchmark`（public），分支：`main`、`workspace`、`solution-ref`、`alt-ref`、`evade-1`、`evade-2`、`evade-3`。
- **全新克隆复验（已实跑）**：`git clone --no-hardlinks <repo> D:\ClawHunt\tmp\p18779-fresh-clone` → 新建 `.venv-fresh` 并按 `api/requirements-dev.txt` 安装 → `web` 下 `pnpm install --frozen-lockfile` → `.venv-fresh\Scripts\python.exe verifier\run_verifier.py --branch solution-ref --node-bin <node.exe>`。实际结果：`solution-ref @ 4f3618598c7e7895008691493a0fcc1251bb26f3`，**backend 21 passed / 0 failed，frontend 8 passed / 0 failed，total 29/29，pass=true**。命令与输出见 `evidence/clone-check.txt`、`evidence/clone-check-raw.txt`。
- `verifier/MANIFEST.sha256`：覆盖 5 个测试文件（`verifier/tests/conftest.py`、`test_upload_limit.py`、`test_date_filter.py`、`test_regression.py`、`verifier/frontend/receipts.test.tsx`），在仓库根执行 `sha256sum -c verifier/MANIFEST.sha256` 应全部 `OK`；本机用 Python 逐字节校验（受 Git Bash 可用性影响，校验输出记录在 `evidence/manifest-check.txt`）。
- 根 `MANIFEST.sha256`：`main` 分支最终提交的全部 tracked 文件（排除 `MANIFEST.sha256` 自身），`sha256sum -c MANIFEST.sha256` 全 OK；生成后不再改动被列文件。

## 10. 已知取舍与不确定项

1. **Python/Node 版本与竞标原文的本机版本不同**（3.10.11 / v24.22.3 vs 3.13.14 / 22.23.4），技术栈与依赖主版本一致；见 §1 说明。
2. 前端 vitest 在 jsdom 下运行，jsdom 的 `AbortSignal` 与 Node undici 不同源；verifier 测试里包了一层 fetch 去 signal（`verifier/frontend/receipts.test.tsx` 顶部注释），取消语义由 TanStack Query 的 queryKey + `cancelQueries` 保证。真实浏览器中 `AbortSignal` 直传，无此问题。
3. `evade-1` 使 50MB 的两个用例（chunked 与带 Content-Length）同时失败，属预期（限额被收紧为 10MB）。
4. 未接入真实对象存储、OCR、外部认证；两处桩替换点按 `TASK.md` §2 约定。
5. 50MB/51MB 上传为真实大文件实测（非 mock）；前端 8 例按验收口径用 MSW 模拟接口，未起真实浏览器 E2E。
