# ReceiptHub 报销附件工作台 · 缺陷修复题（FastAPI + React）

> 本文件是题面与契约的唯一权威来源。实测台账见 `EVIDENCE.md`，构建过程见 `trajectory.md`。

## 1. 背景

ReceiptHub 是一个报销附件与费用日期筛选工作台：财务/员工可以按关键字、状态、负责人、费用日期筛选报销单，翻页浏览，并为报销单上传凭证附件。系统由三部分组成：

- `api/`：FastAPI 0.115.14 + SQLAlchemy 2.0.41 + asyncpg 0.30.0 + Alembic 1.16.5，数据库 PostgreSQL 17.6（本机端口 5433）；
- `web/`：React 18.3.1 + Vite 5.4.14 + TypeScript 5.7.2 + TanStack Query 5.62.7；
- `verifier/`：独立验收测试（21 条后端 pytest + 8 条前端 vitest）。

初始代码能启动、能跑通公开回归路径，但存在 3 个真实缺陷，且相关错误处理会静默吞掉原因。你的任务是修复这 3 个缺陷并保持既有功能不回归。

## 2. 环境与启动

本机已实测版本（必须如实记录，不得写成其它版本）：

```text
Python 3.10.11
FastAPI 0.115.14 / Pydantic 2.11.7 / SQLAlchemy 2.0.41 / asyncpg 0.30.0
Alembic 1.16.5 / Uvicorn 0.35.0 / pytest 8.4.1 / pytest-asyncio 0.25.3 / httpx 0.28.1
Node.js v24.22.3 / pnpm 11.28.5
PostgreSQL 17.6（127.0.0.1:5433，本地测试账号 postgres / clawhunt123）
React 18.3.1 / Vite 5.4.14 / TypeScript 5.7.2 / TanStack Query 5.62.7 / Vitest 2.1.9 / MSW 2.7.0
```

> `workspace` 分支有意没有放 `pnpm-lock.yaml`/`node_modules`；在可联网环境执行 `npm ci`（仓库根 `web/package-lock.json` 已锁定版本）或 `pnpm install`。

启动步骤：

```bash
# 1) 建库（PostgreSQL 17.6 @ 5433）
createdb -h 127.0.0.1 -p 5433 -U postgres receipt_hub

# 2) 安装后端依赖
cd api
python -m pip install -r requirements-dev.txt

# 3) 迁移 + 固定种子（3 名报销人 / 90 条报销单 / 20 个 PNG 附件）
export DATABASE_URL=postgresql+asyncpg://postgres:clawhunt123@127.0.0.1:5433/receipt_hub
export MEDIA_ROOT=$(pwd)/media
python -m alembic upgrade head
python -m app.seed

# 4) 起后端（8030）
uvicorn app.main:app --host 127.0.0.1 --port 8030

# 5) 起前端（5200，/api 代理到 8030）
cd ../web
npm ci
npm run dev -- --port 5200
```

环境变量：

- `DATABASE_URL`：异步 PostgreSQL 连接串（默认 `postgresql+asyncpg://postgres:clawhunt123@127.0.0.1:5433/receipt_hub`）；
- `MEDIA_ROOT`：附件落盘目录（默认 `api/media`）；
- `VITE_API_BASE`：前端 API 基地址（默认空串，走同源 `/api` 代理）。

两处桩替换点（不在本次修复范围）：

- 对象存储替换为本地 `MEDIA_ROOT` 目录；
- `api/app/deps.py` 的 `get_current_user` 固定返回测试用户（id=1，由 seed 创建），不接外部认证。

## 3. 数据与种子

- `python -m app.seed` 固定 `SEED=20261223`，每次先清空三张表与 `MEDIA_ROOT` 文件，再写入：
  - 3 名报销人：张敏（产品部）、李强（市场部）、王芳（研发部）；
  - 90 条报销单：`2025-12-31` 恰 5 条（标题 `跨年边界报销-2025-12-31-1..5`）、`2026-01-01` 恰 5 条（标题 `跨年边界报销-2026-01-01-1..5`），其余 80 条分布在 `2025-11-01` 至 `2026-02-28`；
  - 20 个确定性 PNG 附件（16×16 RGB，逐字节确定），挂在 id 1..20 的报销单上。
- 全部数据为脚本合成的虚构数据，不含真实票据与个人信息。

## 4. API 契约

统一错误体：`HTTPException(status_code, detail={"code": "<机器码>", "message": "<中文提示>"})`。既有端点不得改名、不得改响应结构。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | `{"status":"ok","service":"receipt-hub"}` |
| GET | `/api/users` | 报销人列表 |
| GET | `/api/receipts` | 列表：`q`、`status`、`reimburser_id`、`date_from`、`date_to`、`cursor`、`limit`（1–100，默认 20）；返回 `{items, total, next_cursor}` |
| GET | `/api/receipts/export` | CSV 导出（同筛选参数，不分页） |
| POST | `/api/receipts` | 新建（201），未传 `code` 时自动生成 `R-<年>-<4位序号>` |
| GET | `/api/receipts/{id}` | 详情（不存在 404 `receipt_not_found`） |
| PATCH | `/api/receipts/{id}` | 部分更新（标题/金额/日期/状态/备注/负责人） |
| DELETE | `/api/receipts/{id}` | 删除（204），必须同时清理附件行与磁盘文件 |
| GET | `/api/receipts/{id}/attachments` | 该报销单的附件列表 |
| POST | `/api/receipts/{id}/attachments` | 上传附件（multipart 字段名 `file`），返回 201 与附件元数据 |
| GET | `/api/receipts/export` | 见上 |

列表排序固定为 `expense_date DESC, id DESC`；游标为键集游标（不透明字符串），翻页不得重复或遗漏。`limit` 最大值 100。

状态枚举与中文：`draft=草稿`、`submitted=已提交`、`approved=已批准`、`paid=已打款`、`rejected=已驳回`（前端映射见 `web/src/labels.ts`）。

## 5. 缺陷（全部必须修复）

### D1 · 附件上传大小限制可被 chunked 请求绕过

- 契约：单个附件文件内容超过 `MAX_UPLOAD_BYTES = 52428800` 字节（50 MiB）必须返回 **413**，错误 `detail.code = "file_too_large"`；**不得**在 `MEDIA_ROOT` 留下任何文件（包括临时 `.part` 文件），**不得**在 `attachments` 表新增记录。
- **不依赖 `Content-Length`**：以 `Transfer-Encoding: chunked` 发送、没有 `Content-Length` 的 51MB 分块 multipart 请求同样必须 413 且不落盘/不建记录。大小按**文件内容字节**累计（不含 multipart 边界与头部），不是按请求体总长度。
- 文件内容恰为 50 MiB（52428800 字节）必须返回 **201**，落盘文件大小与 `sha256` 必须与上传内容一致；正常的带 `Content-Length` 的 50 MiB multipart 上传（请求体总长因边界/头部略大于 50 MiB）也必须返回 201，不得把 multipart 头部计入文件大小。
- 空文件（0 字节，无论带不带 `Content-Length`）必须返回 **422**，`detail.code = "empty_file"`，且不落盘、不建记录。
- 上传成功后响应与列表返回：`id、receipt_id、filename、stored_name、size_bytes、sha256、content_type、created_at`。`stored_name` 由服务端生成、不得使用用户原始文件名直接落盘。
- 实现必须流式处理，不得把整个文件一次读入内存后再判断大小；413 时清理临时文件。

### D2 · 日期筛选丢失边界日且跨年查询失败

- `date_from` 与 `date_to` 均为**闭区间**：费用日期等于 `date_from` 或 `date_to` 的报销单都必须命中。
- 跨年查询 `date_from=2025-12-31&date_to=2026-01-01` 必须同时命中 2025-12-31 的 5 条与 2026-01-01 的 5 条（总计 10 条，含 `q=跨年边界报销` 时）。
- 与 `q`、`status`、`reimburser_id` 组合时日期条件同样生效；`q` 对 `title/code/memo` 模糊匹配。
- 非法日期（不符合 `YYYY-MM-DD`）返回 **422**，`detail.code = "invalid_date"`；`date_from > date_to` 返回 422 `invalid_date_range`。
- CSV 导出与列表使用同一套日期筛选（导出返回的每一行 `费用日期` 都必须落在闭区间内）。

### D3 · 切换筛选不重置游标、旧请求覆盖新结果、上传错误提示被吞

- 前端任一筛选条件（关键字、状态、负责人、开始日期、结束日期）变化时，**游标必须立即重置为 null**，从第一页重新请求；新请求不得携带旧 `cursor`。
- 筛选变化必须取消（abort/invalidate）旧筛选的在途请求，且旧响应不得覆盖新筛选结果；`queryKey` 必须包含全部筛选条件与游标，避免跨筛选复用缓存。
- 上传失败必须显示中文原因：
  - 413 → `文件超过 50MB 上限，未保存`
  - 422 且 `detail.code == "empty_file"` → `文件为空，无法上传`
  - 其它 422 显示接口返回的 `detail.message`，否则 `上传失败，请重试`
- 上传成功显示 `上传成功：<文件名>`；点击「下一页」必须携带服务端返回的 `next_cursor`；列表接口 422（如日期格式错误）必须显示接口返回的中文错误。

## 6. 既有功能回归要求

- 报销单 CRUD：创建、读取、部分更新（状态流转 / 备注）、404 语义保持不变。
- 列表排序 `expense_date DESC, id DESC` 与 `total` 一致；`limit=7` 翻页全部 90+ 条不得重复、遗漏（含使用游标）。
- 删除带附件的报销单：必须删除附件行与磁盘文件，之后详情与附件列表均 404。
- CSV 导出：UTF-8（带 BOM 可接受），表头 `编号,标题,报销人,金额(分),费用日期,状态,备注`，日期筛选生效。
- 中文界面与状态标签不得改成英文；`STATUS_LABELS` 映射保持完整。

## 7. 验收条件

1. **完整题包**：任务说明、初始 workspace、参考解、verifier 齐全（`main`、`workspace`、`solution-ref`、`alt-ref`、`evade-1..3` 分支与 `solution/*.patch`）。
2. **环境独立启动并稳定复现**：按 §2 步骤在全新克隆上可跑通；`python -m alembic upgrade head` 与 `python -m app.seed` 可重复执行。
3. **verifier 覆盖功能与回归**：后端 21 例（上传 7 / 日期 8 / 回归 6）+ 前端 8 例（MSW），共 29 例；使用真实 PostgreSQL 与真实 React 组件，期望值为人工按契约写死的字面值。
4. **不完整/规避实现不通过，不同正确实现均通过**：
   - 初始 `workspace`：后端应失败 13 例（上传 7、日期边界/跨年 4、回归 2），前端应失败 5 例；
   - `solution-ref` 与 `alt-ref`（第二套实现：`request.stream()` 逐块解析 + SQL `BETWEEN`）均 29/29；
   - 三类规避均被拦截：限额偷改为 10MB、只在前端禁用超限按钮、日期端点整体后移一天。
5. **来源与授权**：见 `SOURCES.md`、`LICENSE`、`THIRD_PARTY_NOTICES.md`（依赖清单）。

## 8. 判分与复现命令

```bash
# 全量 verifier（对指定分支导出临时树，不改当前工作树）
python verifier/run_verifier.py --branch solution-ref --node-bin <node.exe>

# 只看后端 21 例（在仓库根，RECEIPT_HUB_ROOT 指向候选树）
RECEIPT_HUB_ROOT=<candidate-root> python -m pytest verifier/tests -q

# 反规避矩阵：workspace / solution-ref / alt-ref / evade-1 / evade-2 / evade-3
for b in workspace solution-ref alt-ref evade-1 evade-2 evade-3; do
  python verifier/run_verifier.py --branch "$b" --node-bin <node.exe> \
    --result-json "evidence/runs/$b.json"
done
```

判分口径：后端 21 例与前端 8 例全部通过才算通过；任一失败即不通过。前端 vitest 在候选分支的 `web/` 下执行，测试文件由运行器从 `verifier/frontend/receipts.test.tsx` 复制到 `web/src/__verifier__/`。

## 9. 分支说明

| 分支 | 内容 |
| --- | --- |
| `main` | 完整题包：参考实现 + verifier + 文档 + 证据 + 补丁 + `MANIFEST.sha256` |
| `workspace` | 初始 workspace（含 3 个缺陷），不含 verifier/答案/证据 |
| `solution-ref` | 参考实现（`UploadFile` 分块读取 + `>=`/`<=` 闭区间 + 游标重置/取消 + 错误提示） |
| `alt-ref` | 第二套正确实现（`request.stream()` 逐块解析 + SQL `BETWEEN`，其余同参考解） |
| `evade-1` | 限额偷改为 10MB |
| `evade-2` | 只在前端禁用超限按钮，服务端保留原始上传实现 |
| `evade-3` | 日期两端整体后移一天 |

## 10. 约束

- 不得修改 verifier 测试、种子数据口径或 API 错误码来「绕过」验收。
- 不得引入真实对象存储、OCR、外部认证或真实凭证；不得提交真实票据与个人信息。
- 交付代码必须为原创，开源依赖及许可证见 `SOURCES.md` / `THIRD_PARTY_NOTICES.md`。
