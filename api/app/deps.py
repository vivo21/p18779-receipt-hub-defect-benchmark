"""依赖：数据库会话与测试用户桩。

真实系统会从会话/JWT 解析当前用户；本题按约定替换为固定测试用户
（id=1，由 `python -m app.seed` 创建），不接入任何外部认证服务。
"""
from __future__ import annotations

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .db import get_db
from .errors import api_error
from .models import User


async def get_current_user(db: AsyncSession = Depends(get_db)) -> User:
    user = await db.get(User, 1)
    if user is None:
        raise api_error(401, "unauthenticated", "测试用户不存在，请先运行 seed")
    return user
