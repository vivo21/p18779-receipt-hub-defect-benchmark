# ReceiptHub · 报销附件上传与日期筛选缺陷修复题包（p18779）

> ClawHunt problem **18779** / 中标 bid **94800** 的**更正交付包**。题目：报销附件上传与日期筛选缺陷修复（FastAPI + React，中等，29 例 verifier）。此前提交的 `b08c59ca5c39` 对应 FieldDesk 现场派单台，与签约竞标原文不符；本仓库按竞标原文交付。

## 目录

```text
TASK.md                     题面与契约（唯一权威，含 D1/D2/D3 与验收口径）
trajectory.md               3 轮客户反馈轨迹（chunked 绕过 / 边界日丢失 / 空页）
SOURCES.md                  来源、授权范围与依赖许可证
THIRD_PARTY_NOTICES.md      第三方依赖许可证汇总
LICENSE                     MIT
EVIDENCE.md                 实测台账（版本、分支 SHA、29 例矩阵、curl 实跑、补丁校验、克隆复验）
SELF-CHECK.md               八道闸门自查结论与竞标承诺逐条对照
run.sh / run.ps1            一键迁移 + 种子 + verifier
MANIFEST.sha256             main 分支全部 tracked 文件的 sha256（排除自身）
api/                        FastAPI 0.115 + SQLAlchemy 2 + asyncpg + Alembic + PostgreSQL 17.6（19 个 .py）
web/                        React 18 + Vite 5 + TypeScript + TanStack Query（web/src 12 个源文件）
verifier/                   5 个测试文件 29 例（后端 pytest 21 + 前端 vitest 8）+ 运行器 + MANIFEST
solution/                   fixes.patch / alt.patch / evasion/evade-1..3.patch
evidence/                   runs/*.json、branch-matrix.json、environment.json、uploads/ 原始实跑记录
third_party/                python_packages.json（34）/ node_packages.json（231）
```

## 分支

| 分支 | 内容 | 29 例结果 |
| --- | --- | --- |
| `main` | 完整题包（参考实现 + verifier + 文档 + 证据 + 补丁 + 清单） | 29/29 |
| `workspace` | 初始 workspace（含 3 个缺陷；不含 verifier/答案/证据） | 11/29（后端 8P/13F，前端 3P/5F） |
| `solution-ref` | 参考实现 | 29/29 |
| `alt-ref` | 第二套正确实现（`request.stream()` + SQL `BETWEEN`） | 29/29 |
| `evade-1` | 限额偷改为 10MB | 27/29 |
| `evade-2` | 只在前端禁用超限按钮 | 22/29 |
| `evade-3` | 日期两端整体后移一天 | 25/29 |

## 快速开始

环境要求：Python 3.10+、Node 18+、PostgreSQL 17.6（本机 `127.0.0.1:5433`，本地测试账号 `postgres / clawhunt123`）。详见 `TASK.md` §2。

```bash
createdb -h 127.0.0.1 -p 5433 -U postgres receipt_hub
cd api && python -m pip install -r requirements-dev.txt
export DATABASE_URL=postgresql+asyncpg://postgres:clawhunt123@127.0.0.1:5433/receipt_hub
export MEDIA_ROOT=$(pwd)/media
python -m alembic upgrade head && python -m app.seed
uvicorn app.main:app --host 127.0.0.1 --port 8030
# 另开终端
cd web && npm install && npm run dev -- --port 5200
```

Windows PowerShell：

```powershell
pwsh -File run.ps1 -Branch solution-ref -NodeBin <node.exe>
```

## 验收（29 例）

```bash
# 仓库根；node_modules 缺失时会自动尝试 pnpm install（可传 --pnpm-script）
python verifier/run_verifier.py --branch solution-ref --node-bin <node.exe>

# 全矩阵（每个分支一次）
for b in workspace solution-ref alt-ref evade-1 evade-2 evade-3; do
  python verifier/run_verifier.py --branch "$b" --node-bin <node.exe> --result-json "evidence/runs/$b.json"
done
```

- 后端 21 例（`verifier/tests`）：上传 7 / 日期 8 / 回归 6，真实 PostgreSQL 测试库自动重建 → `alembic upgrade head` → `python -m app.seed`。
- 前端 8 例（`verifier/frontend/receipts.test.tsx`）：MSW 模拟接口，验证切筛选清游标/取消旧请求/只发第一页、413/422 中文提示、上传成功、下一页游标、日期 422 展示。
- 运行器用 `git archive <branch>` 导出临时候选树，不修改当前工作树。

## 文档索引

- 题面与契约：[TASK.md](TASK.md)
- 三轮轨迹：[trajectory.md](trajectory.md)
- 实测证据：[EVIDENCE.md](EVIDENCE.md)
- 自查与竞标逐项对照：[SELF-CHECK.md](SELF-CHECK.md)
- 来源授权：[SOURCES.md](SOURCES.md)、[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)
- 补丁说明：[solution/README.md](solution/README.md)
- verifier 说明：[verifier/README.md](verifier/README.md)

## 许可

原创内容 MIT（见 `LICENSE`）；第三方依赖均为 MIT / BSD / Apache-2.0 / PSF-2.0 等宽松许可，详见 `THIRD_PARTY_NOTICES.md`。
