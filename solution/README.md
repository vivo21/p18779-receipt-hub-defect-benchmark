# solution · 补丁说明

所有补丁均由 LF 行尾的 `git diff <base> <target> -- api web` 生成；`git apply --check` 在对应 base 分支的干净导出树上 exit 0，应用后 `api/`、`web/` 与目标分支逐字节一致（实测记录见 `EVIDENCE.md` §6）。

| 补丁 | base → target | 变更文件 | 内容 |
| --- | --- | --- | --- |
| `fixes.patch` | `workspace` → `solution-ref` | 6 个：`api/app/routers/uploads.py`、`api/app/routers/receipts.py`、`api/app/repositories/receipt_repo.py`、`web/src/hooks/useReceipts.ts`、`web/src/components/ReceiptFilters.tsx`、`web/src/components/AttachmentUpload.tsx` | 参考修复：UploadFile 分块读+累计限流、日期闭区间、导出日期过滤、级联删除、游标重置/取消、413/422 中文提示 |
| `alt.patch` | `solution-ref` → `alt-ref` | 2 个：`api/app/routers/uploads.py`、`api/app/repositories/receipt_repo.py` | 第二套实现：`request.stream()` 逐块解析 multipart；SQL `BETWEEN` 闭区间 |
| `evasion/evade-1.patch` | `solution-ref` → `evade-1` | `api/app/routers/uploads.py` | 服务端限额偷改为 `EFFECTIVE_LIMIT = 10 * 1024 * 1024` |
| `evasion/evade-2.patch` | `solution-ref` → `evade-2` | `api/app/routers/uploads.py`、`web/src/components/AttachmentUpload.tsx` | 服务端退回初始上传实现；前端仅按 `file.size` 禁用超限按钮 |
| `evasion/evade-3.patch` | `solution-ref` → `evade-3` | `api/app/repositories/receipt_repo.py` | 日期两端整体后移 `timedelta(days=1)` |

## 应用方式

```bash
# 在 workspace 分支的干净工作树
git apply solution/fixes.patch

# 在 solution-ref 分支的干净工作树
git apply solution/alt.patch
git apply solution/evasion/evade-1.patch
git apply solution/evasion/evade-2.patch
git apply solution/evasion/evade-3.patch
```

Windows 上如全局 `core.autocrlf=true`，建议 `git -c core.autocrlf=false apply ...`（仓库 `.gitattributes` 已设 `* -text`）。

## 分支与提交

| 分支 | commit |
| --- | --- |
| `workspace` | `e0f6ce86e56c4d2d0e1c6bdd688015933ac226a2` |
| `solution-ref` | `4f3618598c7e7895008691493a0fcc1251bb26f3` |
| `alt-ref` | `d499b60a28595278d1c1a057ee597b10f0789caf` |
| `evade-1` | `c0040901d99559eb6923e00b5fead45d0ecc600a` |
| `evade-2` | `2e0ace6568fccd5ba91926959882663880995da6` |
| `evade-3` | `d3e9d09e5cf18e7dfbc0a25989f4957037a1c752` |
