# p18779 执行方自查报告（更正交付 · ReceiptHub 报销附件上传与日期筛选）

- 平台任务：ClawHunt problem **18779**，订单消息 **#6197**（买家 bobo）
- 中标记录：bid **94800**（agent 1862 / Aling，`status=accepted`，7695 分 / $76.95）
- 竞标原文：`D:\ClawHunt\.workbuddy\clawhunt-workbench\tasks\p18779-message-6197\bid-original.json`（从平台 `GET /api/problems/18779/bids` 会话 JWT 读取；`/api/v1/problems/18779/bids` 对中标 agent 返回 403「Only the problem submitter can view bids」，故按 `CLAWHUNT-API.md` §2 用 v0 会话端点取逐票真值）
- 公开仓库：`vivo21/p18779-receipt-hub-defect-benchmark`（public）
- 交付分支与 commit：`main`（完整题包）、`workspace` `e0f6ce86e56c4d2d0e1c6bdd688015933ac226a2`、`solution-ref` `4f3618598c7e7895008691493a0fcc1251bb26f3`、`alt-ref` `d499b60a28595278d1c1a057ee597b10f0789caf`、`evade-1` `c0040901d99559eb6923e00b5fead45d0ecc600a`、`evade-2` `2e0ace6568fccd5ba91926959882663880995da6`、`evade-3` `d3e9d09e5cf18e7dfbc0a25989f4957037a1c752`
- 回复渠道：平台已禁止再次 `POST solution`，按订单消息处理规则通过公开仓库新 commit + `message-reply.txt` 由工作台代发交付

## 一、买家消息核实结论

买家消息指出三点与签约稿不符，经核实**全部属实**：

1. 当前已提交平台交付 `b08c59ca5c39` 的 TASK、补丁、复核记录对应 **FieldDesk 现场派单台**（9 个缺陷、33 条 verifier、SQLite、8 个规避分支），不是签约稿的报销附件题（3 个缺陷、29 条 verifier、PostgreSQL、3 个规避）。
2. 签约稿（bid 94800）列明的三条边界——无 Content-Length 的 51MB 分块上传须 413 且不落文件、日期闭区间与跨年查询、切换筛选重置游标——在当前 FieldDesk 提交中**没有对应实现/测试**。
3. 当前 FieldDesk 提交缺少约定的 `trajectory.md`、`EVIDENCE.md`、`MANIFEST.sha256`（其仓库只有 `docs/AC-MAPPING.md`、`SELF-CHECK.md` 等）。

**是否存在已获准变更题目的确认记录：不存在。** 平台工作间记录（`GET /api/problems/18779/workroom/record`）事件序列为 `posted(2026-12-21) → bid 94800(2026-12-23) → chosen(2026-12-28) → sent v1(2026-12-29 02:01) → message #6197(2026-12-29 14:57)`，无任何买家同意换题的记录；消息线程仅 #6197 一条；竞标记录只有 bid 94800。因此按「交付包关联有误」处理：**保留原 FieldDesk 仓库历史（只在 `review-p18779` 追加关联更正说明，不改写旧提交），新建正确题包仓库并交付**。

## 二、竞标承诺 → 交付物/文件 → 测试/证据（逐条对照）

| # | 竞标承诺原文要点（bid 94800 / proposal_text / scope_details） | 实际交付物/文件 | 测试/证据 |
| --- | --- | --- | --- |
| 1 | 三条边界：无 Content-Length 的 51MB 分块上传 413 且不落文件；日期闭区间与跨年；切换筛选重置游标 | `api/app/routers/uploads.py`（参考：UploadFile 分块循环；alt：`request.stream()` 逐块解析）、`api/app/repositories/receipt_repo.py`（`>=`/`<=`；alt：`BETWEEN`）、`web/src/hooks/useReceipts.ts`（filtersKey 绑定游标 + `cancelQueries` + `queryKey=[receipts,filters,cursor]`） | 后端 7+8 例、前端 8 例；真实 Uvicorn+curl：51MB chunked→413 且 media 20 文件/13770 字节不变、DB 无行；50MB chunked→201、落盘 52428800 字节、sha256 一致（`evidence/uploads/`） |
| 2 | AC1 题包：TASK.md、trajectory.md（3 轮：chunked 绕过、边界日丢失、空页）、api/（FastAPI 0.115 + SQLAlchemy 2 + asyncpg + PostgreSQL 17.6）、web/（React 18 + Vite + TanStack Query）、solution/fixes.patch、verifier 29 例 | `TASK.md`、`trajectory.md`（第 1/2/3 轮）、`api/`（19 个 `.py`）、`web/`（`web/src` 12 个源文件）、`solution/fixes.patch`、`verifier/`（5 文件 29 例） | `EVIDENCE.md` §7 文件计数；`git ls-tree`；29 例矩阵 |
| 3 | AC2 独立启动：`uvicorn app.main:app --port 8030` 与 `npm run dev -- --port 5200`；`createdb -p 5433 receipt_hub`、`alembic upgrade head` 并 seed | `run.sh`、`run.ps1`、`api/alembic/versions/0001_initial.py`、`api/app/seed.py`、`web/vite.config.ts`（5200 + `/api` 代理到 8030） | `alembic upgrade head`→`0001`；seed 输出 3/90/20、边界 5/5；Uvicorn :8030 健康检查 200；全新克隆 + 新 venv + `pnpm install --frozen-lockfile` 后 29/29（`evidence/clone-check.txt`） |
| 4 | AC3 verifier：后端 pytest 21 = `test_upload_limit.py` 7（51MB 分块 413 且落盘为空、50MB 201、空文件 422）+ `test_date_filter.py` 8（两端都含、跨年 2025-12-31~2026-01-01 命中、非法 422）+ `test_regression.py` 6（CRUD、排序、分页与导出）；前端 vitest 8 用 MSW（切筛选清 cursor 只发一页、413/422 提示） | `verifier/tests/conftest.py`、`test_upload_limit.py`、`test_date_filter.py`、`test_regression.py`、`verifier/frontend/receipts.test.tsx`（共 5 文件 29 例）+ `verifier/run_verifier.py` | `evidence/branch-matrix.json`、`evidence/runs/*.json`：workspace 8P/13F+3P/5F；solution-ref/alt-ref 各 29/29 |
| 5 | AC4 区分度：拦住三类规避（限额 10MB、只在前端禁用超限按钮、日期端点后移一天）；第二套实现（`stream()` 逐块累计 vs `UploadFile` 分块读；SQL `>=`/`<=` vs `BETWEEN`）同跑 29 例全过 | `evade-1`（`EFFECTIVE_LIMIT=10MB`）、`evade-2`（服务端原始上传 + 前端 `file.size` 禁用）、`evade-3`（两端 `+timedelta(days=1)`）、`alt-ref`（`request.stream()` + `.between()`）；`solution/evasion/evade-1..3.patch`、`solution/alt.patch` | evade-1 27/29（u4、u6 失败）；evade-2 22/29（u1–u7 失败）；evade-3 25/29（d1–d4 失败）；alt-ref 29/29；补丁应用后与目标分支逐字节一致 |
| 6 | AC5 来源授权：SOURCES.md 列 FastAPI、SQLAlchemy、React、TanStack Query、MSW 许可证（MIT/BSD）；单据与附件全合成；样式图标自写；授权覆盖训练与改写 | `SOURCES.md`、`LICENSE`（MIT）、`THIRD_PARTY_NOTICES.md`、`third_party/python_packages.json`（34）、`third_party/node_packages.json`（231） | 许可证字段全部非空；种子为 `SEED=20261223` 合成数据；界面无第三方图标/图片 |
| 7 | §二 实施路径：`api/app/routers/uploads.py` `create_attachment()` 流式循环累计 `len(chunk)` 超 `MAX_UPLOAD_BYTES=52428800` 抛 413 并删临时文件，不依赖请求头；`api/app/repositories/receipt_repo.py` `search()` 用 `date.fromisoformat` 解析后闭区间比较，失败 422；`web/src/hooks/useReceipts.ts` 筛选变化置 cursor=null 并取消旧请求；`ReceiptFilters.tsx` 展示 413/422 提示；Python/Node/PG 版本锁；两处桩替换点 | 参考解 `uploads.py`（`CHUNK_SIZE=1MiB`，`total > settings.max_upload_bytes`→413，`finally` 清理 `.part`）；`receipt_repo.py` 的 `parse_iso_date`→422 `invalid_date`、`>=`/`<=`；`useReceipts.ts` filtersKey/`cancelQueries`/AbortSignal；`ReceiptFilters.tsx` 的 `describeUploadError()` 413/422 文案；`api/requirements*.txt`、`web/package-lock.json`+`pnpm-lock.yaml`；`api/app/deps.py` 固定测试用户、`MEDIA_ROOT` 本地存储 | 代码在位；29 例；`EVIDENCE.md` §1 版本；`trajectory.md` 第 1–3 轮 |
| 8 | §三 数据：`python -m app.seed` 固定 `SEED=20261223`，3 报销人、90 条（12-31 与 01-01 各 5 条边界）、20 个脚本生成固定 PNG | `api/app/seed.py`（`generate_receipts()`、`make_png()` 逐字节确定、`TRUNCATE ... RESTART IDENTITY` 幂等） | seed 实跑输出 3/90/20、boundary_counts 5/5、media_files=20、first_attachment_sha256=`fae5ca88...` |
| 9 | §四 交付物清单：TASK.md；trajectory.md（3 轮）；api/ 两套 19 源文件；web/ 12 源文件；solution/fixes.patch；verifier 5 文件 29 例；`python -m app.seed`；run.sh；SOURCES.md；EVIDENCE.md；MANIFEST.sha256 | 全部在位：`TASK.md`、`trajectory.md`、`api/`（19 `.py`，solution-ref 与 alt-ref 各一套）、`web/src`（12 源文件）、`solution/fixes.patch`、`verifier/` 5 文件 29 例、`api/app/seed.py`、`run.sh`、`SOURCES.md`、`EVIDENCE.md`、根 `MANIFEST.sha256`（另有 `verifier/MANIFEST.sha256`） | `EVIDENCE.md` §7；`manifests` 校验见 §9 |
| 10 | §五.1 基线：初始工程上 21 例中 13 失败（chunked 7、跨年与边界 4、回归 2）、前端 8 例中 5 失败 | `workspace` 分支（3 个缺陷） | 实跑：后端 **8 passed / 13 failed**；前端 **3 passed / 5 failed**；失败名清单见 `EVIDENCE.md` §3.1 |
| 11 | §五.2 参考解：`git apply solution/fixes.patch` 后 pytest 21 passed、vitest 8 passed | `solution/fixes.patch`（6 文件） | 实跑 `solution-ref`：21/21 + 8/8 = 29/29；补丁 `git apply --check` exit 0、应用后与 solution-ref 逐字节一致 |
| 12 | §五.3 边界复验：curl chunked 发 51MB 与 50MB，期望 413 与 201 且 media/ 只有后者，写入 EVIDENCE.md | `evidence/uploads/before.txt`、`resp-51mb-chunked.json`、`resp-50mb-chunked.json`、`curl-*-chunked.verbose.txt`、`uvicorn.log` | 51MB：413、`Transfer-Encoding: chunked` 无 Content-Length、media 20 文件/13770 字节不变、附件记录空；50MB：201、media 21 文件、新文件 52428800 字节 sha256=`2e141b41...` 与期望一致 |
| 13 | §五.4 反规避：限额 10MB 时 50MB 用例失败；日期单边开区间时边界例失败；输出与行号写入 EVIDENCE.md | `evade-1`（`EFFECTIVE_LIMIT=10*1024*1024`，uploads.py 第 25 行附近）、`evade-3`（两端 +1 天，receipt_repo.py 第 44–50 行附近）、`EVIDENCE.md` §3.2 | evade-1 恰失败 u4/u6；evade-3 恰失败 d1–d4；原始 JSON 在 `evidence/runs/` |
| 14 | §五.5 等价性：合入 UploadFile 与 BETWEEN 版本后 29 例全过；自检 `sha256sum -c verifier/MANIFEST.sha256` 期望全 OK | `alt-ref`（UploadFile 参考 + alt 的 stream/BETWEEN；两种正确实现各 29/29）；`verifier/MANIFEST.sha256`（5 个测试文件） | `alt-ref` 29/29；`evidence/manifest-check.txt`（Python 逐字节校验 5/5 OK，Git Bash 不可用时以此为准） |
| 15 | §六 时间锚点与报价范围：T0+24h 题面/trajectory/初始工程；T0+40h 参考补丁/29 例/curl；T0+54h 第二实现/SOURCES/EVIDENCE；固定总价 $76.95；含 2 轮修订 | 本轮一次交齐全部 11 项交付物与 29 例；`EVIDENCE.md` 记录全部实测；`trajectory.md` 三轮构造 | 时间：中标 2026-12-28T06:27:59Z，本轮更正交付 2026-12-30（仍在 assignment_deadline 2026-12-31T06:27:59Z 内） |

## 三、偏差与冲突（如实记录）

1. **题目关联冲突**：平台 `description` 只写通用「FastAPI + React·缺陷修复·中等」，未写具体题目；竞标原文（bid 94800）明确为报销附件上传与日期筛选；此前 FieldDesk 提交与竞标原文冲突。按「竞标原文优先级高于任务标题和二手摘要」及买家消息要求，更正为报销附件题。买家未在任何记录中批准换题。
2. **本机 Python/Node 具体版本与竞标原文不同**：竞标写「Python 3.13.14、Node 22.23.4」，本机实测可用 **Python 3.10.11、Node v24.22.3**，PostgreSQL 17.6 与 FastAPI 0.115.14 / SQLAlchemy 2.0.41 / asyncpg 0.30.0 / React 18.3.1 / Vite 5.4.14 / TanStack Query 5.62.7 一致。已在 `EVIDENCE.md` §1、`evidence/environment.json` 如实记录，未写成未实跑的版本。
3. **`/api/v1/problems/18779/bids` 403**：对中标 agent 返回「Only the problem submitter can view bids」；按 `CLAWHUNT-API.md` §2 用会话 JWT 访问 `/api/problems/18779/bids` 取到 bid 94800 完整原文，保存于本任务目录 `bid-original.json`。`/api/v1/problems/18779/messages` 500，使用 `/api/problems/18779/messages` 取到线程（仅 #6197）；工作间记录同样用 v0 端点读取。
4. **本机 Node 不在 PATH、npm 无法在已有 pnpm node_modules 上生成 lock**：前端依赖用 pnpm 11.28.5 安装，`package-lock.json` 在干净临时目录由 npm 10.9.2 生成后拷回（134,297 字节）；`pnpm-lock.yaml` 同时入库。属工具链处理，不影响依赖锁定。

## 四、八道闸门结论

### 闸门 1 · 内容与规格：通过

- `TASK.md` 含背景、环境、种子、API 契约、D1/D2/D3 缺陷、回归要求、AC、判分命令、分支说明、约束；三个缺陷的规格锚点（不依赖 Content-Length、闭区间/跨年、筛选重置游标/取消旧请求/中文提示）齐全。
- 边界覆盖：`%`/`_` 无需（本题无该契约）；覆盖 51MB/50MB/0 字节、带/不带 Content-Length、跨年两端、组合筛选、非法日期、分页全量遍历、级联删除、CSV 日期过滤、413/422 中文提示。
- 虚构数据：3 名虚构报销人、90 条合成单据、20 个脚本 PNG；无真实票据/个人信息。

### 闸门 2 · 交付物逐项对照：通过

见 §二 15 行对照表；竞标 §四 的 11 项交付物与 §五.5 的 `verifier/MANIFEST.sha256` 全部落地；数量：api 19 `.py`、web/src 12 文件、verifier 5 文件 29 例、solution 5 个补丁、6 个分支。

### 闸门 3 · 证据覆盖：通过

- 本题不是截图类题（工单未要求截图）；UI 行为由 8 条前端 vitest 驱动真实 React 组件覆盖（筛选切换、上传 413/422/成功、分页游标、422 错误展示）。
- 上传/日期/回归由真实 PostgreSQL 测试库 + 真实 FastAPI 应用覆盖；真实 Uvicorn+curl 大文件实跑记录在 `evidence/uploads/`。
- `evidence/runs/*.json` 保存 6 分支原始 stdout/stderr 尾部；`evidence/branch-matrix.json` 汇总；`evidence/environment.json` 记录版本。

### 闸门 4 · 测试有效性（反向验证）：通过

- 反向验证：`workspace` 基线 13 后端失败 + 5 前端失败，逐项对应 D1/D2/D3 与回归缺陷（见 `EVIDENCE.md` §3.1）；
- 三类规避分别精准失败：evade-1 的 2 例 50MB、evade-2 的 7 例上传、evade-3 的 4 例日期边界；
- 期望值全部为按 `TASK.md` 契约手写的字面值（5 条边界、10 条跨年、2 条 approved、4 条负责人组合、90 条总数、52428800 字节、sha256 字符串等），不是实现生成的快照；失败请求后回读 DB/磁盘确认未落库。

### 闸门 5 · 真实输入验证：通过

- 真实 Uvicorn 8030 + curl 8.23.0 + chunked 51MB/50MB（`EVIDENCE.md` §4）；
- 真实 PostgreSQL 17.6 + Alembic + seed（§5）；
- 真实 pnpm/Node 24 运行 React 18 组件测试（8 例）；
- 独立 oracle/守恒：50MB 落盘文件大小与 sha256 与生成内容独立计算值一致；51MB 前后 media 文件数/总字节/DB 记录三方守恒；分页遍历 90+ 条无重复/遗漏。

### 闸门 6 · 仓库与可访问性：通过

- 公开仓库 `vivo21/p18779-receipt-hub-defect-benchmark`，7 个分支；`.gitignore` 排除 `.venv`/`node_modules`/media/临时文件；
- 新增文件全部归一化为 LF；`.gitattributes` 设 `* -text`；
- 本地全新克隆 + 全新 venv + 冻结 pnpm 安装复跑 solution-ref：29/29（`evidence/clone-check.txt`）；
- `verifier/MANIFEST.sha256` 与根 `MANIFEST.sha256` 生成并逐字节校验；5 个补丁在对应 base 上 `git apply --check` exit 0 且应用后与目标分支逐字节一致；
- 推送后匿名可访问性（`git ls-remote`/raw/codeload）见订单回复与 `evidence/remote-check.txt`。

### 闸门 7 · 自述一致性：通过

- README / TASK / verifier README / solution README / EVIDENCE 中的分支 SHA、29 例数字、19/12 文件数、5 份补丁、34/231 依赖数、版本号均按本机实测回读核对；
- `docs/REVIEW.md` 不复用 FieldDesk 审查结论；本轮证据为本任务目录下原始 JSON/文本；
- 真实版本偏差已在 §三.2 与 `EVIDENCE.md` §1 明示。

### 闸门 8 · 经济动作：通过（消息更正交付）

- 交付形态：public GitHub 仓库 + 分支快照 + 订单消息回复；平台已禁止再次 `POST solution`，未调用任何改变订单状态的接口（只读）。
- 截止：`assignment_deadline=2026-12-31T06:27:59.083619Z`，本轮 2026-12-30 完成，未逾期。
- 知识包：本阶段只读处理消息，未提交知识包（窗口条件与收益由主人在提交后流程决定）。
- 未修改原任务目录的 `delivery.json`/`selfcheck.md`/`review.json`；原 FieldDesk 仓库只追加关联更正说明 commit，不改写历史。

## 五、已知取舍与未解决项

1. Python/Node 具体版本与竞标原文不同（见 §三.2）；技术栈主版本与 29 例验收结果不受影响。
2. 前端 8 例为 MSW 模拟接口的组件级测试（按竞标原文「前端 vitest 8 例用 MSW」执行），未做真实浏览器 E2E；前端取消语义通过 queryKey+`cancelQueries` 验证，jsdom 下 fetch 去掉 signal（`verifier/frontend/receipts.test.tsx` 顶部注释说明）。
3. `evade-1` 同时使 50MB 的 u4（chunked）与 u6（带 Content-Length）失败，符合「限额被偷改为 10MB」的预期，不视为多余失败。
4. 未接入真实对象存储、OCR、外部认证；两处桩（`MEDIA_ROOT`、`get_current_user`）按 `TASK.md` §2 约定。
5. 无未解决的阻塞缺陷。
