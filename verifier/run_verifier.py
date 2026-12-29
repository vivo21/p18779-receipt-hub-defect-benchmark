#!/usr/bin/env python3
"""ReceiptHub 独立 verifier 运行器：对指定 git 分支跑 21 后端 + 8 前端用例。

用法（在仓库根目录）：
    python verifier/run_verifier.py --branch solution-ref --node-bin <node.exe>

流程：
  1. `git archive <branch>` 解包到临时目录（不改当前工作树）；
  2. 后端：`pytest verifier/tests -q`，RECEIPT_HUB_ROOT 指向临时目录；
     夹具自动重建 receipt_hub_test 库 → alembic upgrade head → python -m app.seed；
  3. 前端：把 verifier/frontend/receipts.test.tsx 复制到候选 web/src/__verifier__/，
     复用当前仓库 web/node_modules（缺失时先安装），执行 vitest；
  4. 汇总 29 例结果，可写 --result-json。
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def run(cmd: list[str], cwd: Path, env: dict | None = None, timeout: int = 900):
    completed = subprocess.run(
        cmd,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return completed.returncode, completed.stdout, completed.stderr


def resolve_revision(branch: str) -> str:
    for candidate in (branch, f"origin/{branch}"):
        code, out, _ = run(["git", "rev-parse", "--verify", "--quiet", f"{candidate}^{{commit}}"], REPO_ROOT)
        if code == 0 and out.strip():
            return out.strip()
    raise SystemExit(f"cannot resolve branch/commit: {branch}")


def export_branch(branch: str, target: Path) -> str:
    revision = resolve_revision(branch)
    code, out, err = subprocess.run(
        ["git", "archive", "--format=tar", revision],
        cwd=str(REPO_ROOT),
        capture_output=True,
        timeout=300,
    ).returncode, None, None
    archive = subprocess.run(
        ["git", "archive", "--format=tar", revision],
        cwd=str(REPO_ROOT),
        capture_output=True,
        timeout=300,
    )
    if archive.returncode != 0:
        raise SystemExit(f"git archive failed: {archive.stderr.decode('utf-8','replace')[-500:]}")
    with tarfile.open(fileobj=io.BytesIO(archive.stdout), mode="r:") as tar:
        tar.extractall(target)
    return revision


def ensure_node_modules(web_dir: Path, node_bin: str, pnpm_script: str | None) -> None:
    modules = web_dir / "node_modules"
    if modules.exists():
        return
    if not pnpm_script:
        raise SystemExit(
            "web/node_modules 不存在；请先在仓库根执行 `pnpm install` 或传入 --pnpm-script"
        )
    print(f"[setup] pnpm install in {web_dir}")
    code, out, err = run([node_bin, pnpm_script, "install", "--reporter=silent"], web_dir, timeout=900)
    if code != 0:
        raise SystemExit(f"pnpm install failed:\n{out[-1500:]}\n{err[-1500:]}")


def link_node_modules(main_web: Path, candidate_web: Path) -> None:
    target = main_web / "node_modules"
    link = candidate_web / "node_modules"
    if link.exists():
        return
    if os.name == "nt":
        code, out, err = run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)], candidate_web
        )
        if code != 0:
            raise SystemExit(f"mklink node_modules failed:\n{out}\n{err}")
    else:
        link.symlink_to(target, target_is_directory=True)


def parse_pytest(output: str) -> dict:
    passed = failed = errors = 0
    for line in output.splitlines():
        match = re.search(r"(\d+) passed", line)
        if match:
            passed = int(match.group(1))
        match = re.search(r"(\d+) failed", line)
        if match:
            failed = int(match.group(1))
        match = re.search(r"(\d+) error", line)
        if match:
            errors = int(match.group(1))
    return {"passed": passed, "failed": failed, "errors": errors}


def parse_vitest(output: str) -> dict:
    passed = failed = 0
    for line in output.splitlines():
        if "Tests" not in line:
            continue
        match = re.search(r"(\d+) passed", line)
        if match:
            passed = int(match.group(1))
        match = re.search(r"(\d+) failed", line)
        if match:
            failed = int(match.group(1))
    return {"passed": passed, "failed": failed}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--branch", default="solution-ref")
    parser.add_argument("--node-bin", default=os.environ.get("NODE_BIN", "node"))
    parser.add_argument("--pnpm-script", default=os.environ.get("PNPM_SCRIPT"))
    parser.add_argument("--python-bin", default=sys.executable)
    parser.add_argument("--result-json", default=None)
    args = parser.parse_args()

    workdir = Path(tempfile.mkdtemp(prefix="receipt_hub_verifier_"))
    candidate = workdir / "candidate"
    candidate.mkdir(parents=True)
    try:
        commit = export_branch(args.branch, candidate)
        print(f"[branch] {args.branch} @ {commit}")
        print(f"[candidate] {candidate}")

        env = os.environ.copy()
        env["RECEIPT_HUB_ROOT"] = str(candidate)
        env["PYTHONPATH"] = str(candidate / "api")
        env.setdefault("PYTHONIOENCODING", "utf-8")
        backend_code, backend_out, backend_err = run(
            [args.python_bin, "-m", "pytest", "verifier/tests", "-q", "--tb=short"],
            REPO_ROOT,
            env=env,
            timeout=900,
        )
        backend = parse_pytest(backend_out + "\n" + backend_err)

        # 前端
        main_web = REPO_ROOT / "web"
        ensure_node_modules(main_web, args.node_bin, args.pnpm_script)
        candidate_web = candidate / "web"
        link_node_modules(main_web, candidate_web)
        test_dir = candidate_web / "src" / "__verifier__"
        test_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(
            REPO_ROOT / "verifier" / "frontend" / "receipts.test.tsx",
            test_dir / "receipts.test.tsx",
        )
        vitest = candidate_web / "node_modules" / "vitest" / "vitest.mjs"
        fenv = os.environ.copy()
        fenv.setdefault("PYTHONIOENCODING", "utf-8")
        frontend_code, frontend_out, frontend_err = run(
            [
                args.node_bin,
                str(vitest),
                "run",
                "src/__verifier__/receipts.test.tsx",
            ],
            candidate_web,
            env=fenv,
            timeout=600,
        )
        frontend = parse_vitest(frontend_out + "\n" + frontend_err)

        total_passed = backend["passed"] + frontend["passed"]
        total_failed = backend["failed"] + backend["errors"] + frontend["failed"]
        result = {
            "branch": args.branch,
            "commit": commit,
            "backend": backend,
            "frontend": frontend,
            "total_passed": total_passed,
            "total_failed": total_failed,
            "pass": backend_code == 0 and frontend_code == 0 and total_failed == 0,
            "exit_codes": {"backend": backend_code, "frontend": frontend_code},
            "backend_tail": (backend_out + backend_err)[-6000:],
            "frontend_tail": (frontend_out + frontend_err)[-4000:],
        }
        if args.result_json:
            result_path = Path(args.result_json)
            result_path.parent.mkdir(parents=True, exist_ok=True)
            result_path.write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        print(json.dumps({k: result[k] for k in ("branch", "commit", "backend", "frontend", "total_passed", "total_failed", "pass", "exit_codes")}, ensure_ascii=False, indent=2))
        if not result["pass"]:
            print("---- backend tail ----")
            print(backend_out[-4000:])
            print(backend_err[-2000:])
            print("---- frontend tail ----")
            print(frontend_out[-2500:])
            print(frontend_err[-1500:])
        return 0 if result["pass"] else 1
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
