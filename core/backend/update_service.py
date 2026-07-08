"""软件更新检查服务 —— 从 Gitmm 后台 API 检查新版本。"""
from __future__ import annotations

from typing import Optional


class UpdateInfo:
    """更新信息。"""

    def __init__(self, version: str = "", version_code: int = 0,
                 download_url: str = "", changelog: str = "",
                 force_update: bool = False) -> None:
        self.version = version                  # 最新版本号字符串，如 "1.0.0"
        self.version_code = version_code        # 版本号数字（保留兼容）
        self.download_url = download_url        # 下载链接
        self.changelog = changelog              # 更新日志
        self.force_update = force_update        # 是否强制更新

    @classmethod
    def from_dict(cls, d: dict) -> "UpdateInfo":
        return cls(
            version=d.get("latest_version", ""),
            version_code=0,
            download_url=d.get("download_url", ""),
            changelog=d.get("changelog", ""),
            force_update=bool(d.get("force_update", False)),
        )


def _version_to_code(version: str) -> int:
    """版本号字符串转数字。"""
    parts = version.strip().split(".")
    s = "".join(parts[:3])
    try:
        return int(s)
    except ValueError:
        return 0


def _compare_version(v1: str, v2: str) -> int:
    """语义化版本比较：返回 >0 (v1>v2), 0 (相等), <0 (v1<v2)。"""
    def parse(v: str):
        parts = []
        for p in v.strip().split("."):
            try:
                parts.append(int(p))
            except ValueError:
                parts.append(0)
        return parts

    a, b = parse(v1), parse(v2)
    while len(a) < len(b):
        a.append(0)
    while len(b) < len(a):
        b.append(0)
    for x, y in zip(a, b):
        if x != y:
            return x - y
    return 0


def check_update(current_version: str) -> Optional[UpdateInfo]:
    """检查更新。

    策略：优先 HTTP（2 秒超时），失败后自动切 HTTPS 重试。
    返回 UpdateInfo（有新版本时）或 None（无更新/无法连接）。
    """
    from core.backend.api_client import check_update as api_check

    data = api_check(current_version)
    if data is None:
        return None

    if not data.get("has_update"):
        return None

    info = UpdateInfo.from_dict(data)
    if not info.version:
        return None

    # 语义化版本比较：确认确实有更新
    cmp = _compare_version(info.version, current_version)
    if cmp <= 0:
        return None

    return info