# 第三方依赖与许可证（THIRD_PARTY_NOTICES）

本题包为原创代码；运行时与测试使用的开源依赖如下。完整传递依赖（名称、版本、许可证表达式）见：

- `third_party/python_packages.json`：本机 venv 实测 **34** 个 Python 包（全部含许可证字段）；
- `third_party/node_packages.json`：本机 `web/node_modules`（pnpm 安装，对应 `package-lock.json`/`pnpm-lock.yaml`）实测 **231** 个 Node 包（全部含许可证字段）。

## Python（直接依赖）

| 包 | 版本 | 许可证 |
| --- | --- | --- |
| fastapi | 0.115.14 | MIT |
| pydantic | 2.11.7 | MIT |
| SQLAlchemy | 2.0.41 | MIT |
| asyncpg | 0.30.0 | Apache-2.0 |
| alembic | 1.16.5 | MIT |
| uvicorn | 0.35.0 | BSD-3-Clause |
| python-multipart | 0.0.20 | Apache-2.0 |
| greenlet | 3.5.6 | MIT AND PSF-2.0 |
| pytest | 8.4.1 | MIT |
| pytest-asyncio | 0.25.3 | Apache-2.0 |
| httpx | 0.28.1 | BSD-3-Clause |

## Node（直接依赖）

| 包 | 版本 | 许可证 |
| --- | --- | --- |
| react / react-dom | 18.3.1 | MIT |
| @tanstack/react-query | 5.62.7 | MIT |
| vite | 5.4.14 | MIT |
| @vitejs/plugin-react | 4.3.4 | MIT |
| typescript | 5.7.2 | Apache-2.0 |
| vitest | 2.1.9 | MIT |
| msw | 2.7.0 | MIT |
| jsdom | 25.0.1 | MIT |
| @testing-library/react | 16.1.0 | MIT |
| @testing-library/jest-dom | 6.6.3 | MIT |
| @testing-library/user-event | 14.5.2 | MIT |

## 说明

- 所有第三方依赖均为 MIT / BSD / Apache-2.0 / PSF-2.0 等宽松许可证，无 GPL/AGPL 传递依赖（以 JSON 清单中的 `license` 字段为准）。
- 题目不含第三方源码拷贝、图片素材、真实票据或客户数据；UI 图标为手写文字/CSS。
- 若平台/买家需要逐包核对，直接读取 `third_party/python_packages.json` 与 `third_party/node_packages.json`。
