"""`python -m app` 打印配置摘要（用于快速检查环境）。"""
from __future__ import annotations

from .config import settings


def main() -> None:
    print(
        f"receipt-hub v1.0.0 | db={settings.database_url} | "
        f"media_root={settings.media_root} | max_upload_bytes={settings.max_upload_bytes}"
    )


if __name__ == "__main__":
    main()
