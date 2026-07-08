"""凭据管理器 —— 用 keyring 加密存储各平台令牌。

命名空间：Gitmm.<platform>  (如 Gitmm.gitee, Gitmm.github)
"""
from __future__ import annotations

import keyring

SERVICE_PREFIX = "Gitmm"


def get_token(platform: str) -> str | None:
    """获取平台令牌；不存在返回 None。"""
    try:
        pwd = keyring.get_password(SERVICE_PREFIX, platform)
        return pwd or None
    except Exception:
        return None


def set_token(platform: str, token: str) -> None:
    """保存令牌到 Windows 凭据管理器。"""
    try:
        keyring.set_password(SERVICE_PREFIX, platform, token)
    except Exception as e:
        raise RuntimeError(f"无法保存令牌：{e}") from e


def delete_token(platform: str) -> None:
    """删除令牌。"""
    try:
        keyring.delete_password(SERVICE_PREFIX, platform)
    except keyring.errors.PasswordDeleteError:
        pass  # 不存在就算了
    except Exception:
        pass