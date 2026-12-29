"""应用配置：全部来自环境变量，默认值只指向本机测试库。"""
from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel


DEFAULT_DATABASE_URL = (
    "postgresql+asyncpg://postgres:clawhunt123@127.0.0.1:5433/receipt_hub"
)
MAX_UPLOAD_BYTES = 52_428_800  # 50 MiB


class Settings(BaseModel):
    database_url: str
    media_root: Path
    max_upload_bytes: int = MAX_UPLOAD_BYTES
    app_name: str = "ReceiptHub"


def load_settings() -> Settings:
    api_root = Path(__file__).resolve().parent.parent
    return Settings(
        database_url=os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL),
        media_root=Path(
            os.environ.get("MEDIA_ROOT", str(api_root / "media"))
        ).resolve(),
    )


settings = load_settings()
