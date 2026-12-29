# 来源与授权说明（ReceiptHub 缺陷修复题）

## 1. 原创声明

本题包（`TASK.md`、`trajectory.md`、`api/` 初始工程与参考实现、`web/` 初始工程与修复、第二套实现、三类规避样本、`verifier/` 29 例、种子脚本与证据文档）均为本单专门从零编写，场景「ReceiptHub 报销附件工作台」为虚构，不来自任何真实企业系统，未复制任何外部项目源码、付费素材、真实票据或客户数据。

- 代码、题面、界面、种子数据、verifier、测试、文档：原创，MIT 许可（见 `LICENSE`）。
- 样式与图标：全部为手写 CSS 与文字，无第三方图标库、无图片素材。
- 种子数据：`python -m app.seed`（`SEED=20261223`，3 名报销人、90 条报销单、20 个由脚本生成的 16×16 PNG 附件），不含真实个人姓名、真实票据或有效凭证。

## 2. 授权范围

作者（本单交付方）授权平台与买家将本题包、其代码、文档、种子数据和衍生改作用于 AI 模型训练、评测、验证与改写加工；授权覆盖本题包全部原创内容，不包含任何第三方无权转授的内容。开源依赖按各自许可证使用，详见 `THIRD_PARTY_NOTICES.md` 与 `third_party/python_packages.json`、`third_party/node_packages.json`。

## 3. 第三方依赖与许可证（均为 MIT / BSD / Apache-2.0 等宽松许可）

### Python（后端运行与测试）

| 包 | 版本 | 许可证 |
| --- | --- | --- |
| fastapi | 0.115.14 | MIT |
| pydantic | 2.11.7 | MIT |
| SQLAlchemy | 2.0.41 | MIT |
| asyncpg | 0.30.0 | Apache-2.0 |
| alembic | 1.16.5 | MIT |
| uvicorn | 0.35.0 | BSD-3-Clause |
| python-multipart | 0.0.20 | Apache-2.0 |
| greenlet | 3.5.6 | MIT |
| pytest | 8.4.1 | MIT |
| pytest-asyncio | 0.25.3 | Apache-2.0 |
| httpx | 0.28.1 | BSD-3-Clause |

### Node（前端运行与测试）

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

完整传递依赖清单（名称、版本、许可证）见 `third_party/python_packages.json`（本机 venv 实测）与 `third_party/node_packages.json`（`pnpm-lock.yaml`/`package-lock.json` 实测）。

## 4. 数据与合规边界

- 不含真实生产数据、有效凭证、个人隐私或无权对外交付的第三方内容；
- 本地 PostgreSQL 账号 `postgres / clawhunt123` 仅为题目自带说明的本机测试库凭证，不指向任何生产或外部服务；
- 对象存储以本地 `MEDIA_ROOT` 桩替代，`get_current_user` 以固定测试用户桩替代，未接入真实认证/存储服务。
