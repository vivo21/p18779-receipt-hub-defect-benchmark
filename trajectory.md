# 需求变更与缺陷修复轨迹（3 轮）

> 本题包的原始选题来自中标提案（ClawHunt problem 18779，bid 94800）：报销附件上传与日期筛选缺陷修复。题目按「同一个报销工作台、连续 3 轮客户反馈」构造，三轮分别对应一个真实缺陷面：**chunked 绕过大小限制 → 边界日/跨年丢失 → 切换筛选沿用旧游标（空页）**。每轮都给出客户原文、根因、修复与验收用例。

## 第 0 轮 · 初始工程（修复前状态）

- 技术栈：FastAPI 0.115.14 + SQLAlchemy 2.0.41 + asyncpg 0.30.0 + Alembic 1.16.5 + PostgreSQL 17.6；React 18.3.1 + Vite 5.4.14 + TypeScript 5.7.2 + TanStack Query 5.62.7。
- 初始工程（`workspace` 分支）可以启动、可以跑通 CRUD/列表/导出等常规路径，但有意保留 3 个缺陷（D1/D2/D3，详见 `TASK.md` §5）。
- 种子固定 `SEED=20261223`：3 名报销人、90 条报销单（`2025-12-31` 与 `2026-01-01` 各 5 条边界）、20 个确定性 PNG 附件。

## 第 1 轮 · chunked 绕过上传大小限制

**客户反馈原文（合成）**

> 「财务用 `curl -H 'Transfer-Encoding: chunked' -F file=@51mb.bin ...` 上传 51MB 凭证，接口居然返回 201，`media/` 下还多了一个文件。合同写的是：单个附件 50MB 上限，超了要 413 且不能落文件；50MB 整要能传上去，空文件要 422。别只看 `Content-Length` 请求头。」

**根因（初始实现，`api/app/routers/uploads.py`）**

- 只检查 `Content-Length` 请求头；没有该请求头（chunked）时，把声明长度当作 0 字节，仍返回 201：51MB 请求被接收、写入一个 0 字节附件记录与文件，大小限制被绕过。
- 同时把 multipart 总长度（含边界与头部）当成文件大小，导致正好 50MB 的普通上传（`Content-Length = 52428800 + 头部/边界`）被误拒 413。
- 空文件没有任何校验。

**修复（`solution-ref` / `alt-ref`）**

- `solution-ref`：`create_attachment()` 使用 `UploadFile.read(1MiB)` 流式循环，按**文件内容字节**累计 `total`，`total > 52_428_800` 立即 413；临时文件在异常路径 `unlink(missing_ok=True)`，不落最终文件、不写 `attachments` 行；0 字节 422 `empty_file`；50MB 整 201 并落盘（sha256 与内容一致）。
- `alt-ref`（第二套正确实现）：改用 `request.stream()` 逐块解析 multipart（自行解析边界与头部），只把文件部分写入临时文件并累计字节，超过 50MB 同样 413 并清理；50MB 整 201。两套实现对 7 条上传用例全部通过。
- 前端：`web/src/components/ReceiptFilters.tsx` 统一定义 `describeUploadError()`，413 显示「文件超过 50MB 上限，未保存」，空文件 422 显示「文件为空，无法上传」；`AttachmentUpload.tsx` 不再把失败一律显示为通用文案。

**验收用例（后端 7 例，`verifier/tests/test_upload_limit.py`）**

| 用例 | 输入 | 期望 |
| --- | --- | --- |
| u1 | 无 Content-Length 的 51MB chunked | 413，`detail.code=file_too_large`，请求确实没有 Content-Length |
| u2 | 同上 | `media/` 文件集合不变，无 `.part` 残留 |
| u3 | 同上 | 附件表不新增记录 |
| u4 | 无 Content-Length 的 50MB chunked | 201，落盘 52428800 字节，sha256 一致，DB 一条记录 |
| u5 | 0 字节普通 multipart | 422 `empty_file`，不落盘 |
| u6 | 带 Content-Length 的 50MB 普通 multipart（请求体略大于 50MB） | 201（不能把 multipart 头部算进文件大小） |
| u7 | 无 Content-Length 的 0 字节 chunked | 422 `empty_file`，不落盘 |

## 第 2 轮 · 日期筛选丢失边界日、跨年查询为空

**客户反馈原文（合成）**

> 「筛选 2025-12-31 到 2025-12-31，一条都没有；筛 2025-12-31 到 2026-01-01 也是空。可种子里 12 月 31 日和 1 月 1 日各有 5 条。区间两端都要包含，跨年也要能查。CSV 导出也得按日期筛。」

**根因（初始实现，`api/app/repositories/receipt_repo.py`）**

- 查询条件用了 `expense_date > date_from` 与 `expense_date < date_to`（两端都被排除）；跨年区间 `2025-12-31 ~ 2026-01-01` 正好把两天的 10 条全部排除。
- `export_rows()` 完全没有把日期条件带入查询，导出始终是全部行。
- 非法日期已由 `date.fromisoformat` 处理为 422。

**修复**

- `solution-ref`：两端改为 `>=` 与 `<=`；`export_rows()` 与列表共享同一套筛选条件。
- `alt-ref`：两端都给出时使用 SQL `BETWEEN`（等价闭区间），单端给出时仍用 `>=` / `<=`；导出同样复用。
- 非法日期 422 `invalid_date`、`date_from > date_to` 422 `invalid_date_range` 保持稳定。

**验收用例（后端 8 例，`verifier/tests/test_date_filter.py`）**

- d1 `date_from` 当天命中（12-31 的 5 条）；d2 `date_to` 当天命中（12-31 的 5 条）；
- d3 跨年 2025-12-31 ~ 2026-01-01 命中 10 条；d4 跨年边界 + `status=approved` 命中 2 条；
- d5 区间内正常命中且日期均在区间内；d6 不传日期不过滤（返回 90 条）；
- d7 非法日期 422 `invalid_date`；d8 日期 + 负责人筛选组合命中 4 条。

## 第 3 轮 · 切换筛选沿用旧游标导致空页、旧响应覆盖新结果

**客户反馈原文（合成）**

> 「我在第 2 页把状态切到『已批准』，列表直接空了——请求里还带着第 2 页的 cursor。切关键字、切日期也一样。筛选一变就该回到第一页、把旧请求取消掉。还有上传失败只显示『上传失败，请重试』，到底为什么失败看不出。」

**根因（初始实现）**

- `web/src/hooks/useReceipts.ts`：游标只存在组件状态里，筛选变化时不清空；`queryKey` 未包含日期条件；没有取消旧查询、`queryFn` 也未接收 `signal`，旧筛选的在途请求完成后会落到旧缓存/旧视图。
- `web/src/components/AttachmentUpload.tsx`：`onError` 一律显示「上传失败，请重试」，吞掉 413/422 的中文原因。

**修复**

- `useReceipts`：用 `filtersKey` 把「当前游标属于哪一组筛选」绑定；筛选一变，派生游标立即为 `null`；`useEffect` 只取消旧筛选的查询（`cancelQueries` + predicate 比较 queryKey[1] 的 JSON），不误伤新查询；`queryKey = ['receipts', filters, activeCursor]`；`queryFn` 传入 `AbortSignal`；对外暴露 `goNext/goPrev/hasPrev/hasNext`。
- `AttachmentUpload`：用 `ApiError.status/code` 走 `describeUploadError()`，413 → 「文件超过 50MB 上限，未保存」；空文件 422 → 「文件为空，无法上传」；其它显示接口 `message` 或「上传失败，请重试」。
- `ReceiptFilters.tsx` 同时展示「日期为闭区间；单个附件不超过 50MB，空文件不可上传」的提示。

**验收用例（前端 8 例，`verifier/frontend/receipts.test.tsx`，MSW 模拟接口）**

1. 第 2 页切状态筛选 → 游标重置、从第一页请求、显示新筛选结果、不显示空态；
2. 切日期筛选时旧请求（延迟 300ms）不覆盖新结果（`新筛选-甲` 保持显示，旧行不出现）；
3. 第 2 页切关键字 → 新请求不带 cursor、只发第一页、不显示第 2 页内容；
4. 上传 413 → 显示「文件超过 50MB 上限，未保存」，不显示成功；
5. 上传 422 空文件 → 显示「文件为空，无法上传」，不显示成功；
6. 上传合法文件 → 显示「上传成功：报销单-合法.pdf」；
7. 点击下一页 → 请求携带服务端返回的 `cursor-page-2`；
8. 列表接口返回日期 422 → 页面显示「date_from 日期格式应为 YYYY-MM-DD」。

## 构建与验证过程（本轮交付）

1. 按中标提案落地 `api/`（19 个 `.py`）、`web/`（`web/src` 12 个源文件）、`TASK.md`、`run.sh`、`SOURCES.md`、`LICENSE`。
2. 编写 5 个 verifier 测试文件共 29 例（后端 21 + 前端 8）与运行器 `verifier/run_verifier.py`。
3. 从 `workspace` 生成 `solution-ref` 修复（6 个文件），再派生 `alt-ref`（2 个文件换成 `request.stream()` + `BETWEEN`）与 `evade-1/2/3`。
4. 实跑 6 分支矩阵（结果见 `EVIDENCE.md` §4）：`workspace` 后端 8/21、前端 3/8；`solution-ref` 与 `alt-ref` 29/29；`evade-1` 27/29（50MB 两例失败）；`evade-2` 22/29（上传 7 例失败）；`evade-3` 25/29（日期边界/跨年 4 例失败）。
5. 真实 Uvicorn（8030）+ curl chunked 实跑：51MB → 413 且 `media/` 与 DB 均无变化；50MB → 201、落盘 52428800 字节、sha256 一致。原始记录在 `evidence/uploads/`。
6. 生成 `solution/*.patch` 并逐个在对应基线分支上 `git apply --check` + 应用后与目标分支逐字节比对（全部一致）；生成 `verifier/MANIFEST.sha256` 与根 `MANIFEST.sha256`。
