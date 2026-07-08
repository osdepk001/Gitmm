"""后台动态菜单/下载链接服务 —— 从 Gitmm 后台拉取。"""
from __future__ import annotations

import json
from pathlib import Path
from typing import List

from core.backend.api_client import get_downloads


# 本地缓存路径
_CACHE_PATH = Path.home() / ".gitmm" / "menu_cache.json"


class MenuItem:
    """菜单项。"""

    def __init__(self, title: str = "", url: str = "",
                 icon: str = "", children: Optional[List["MenuItem"]] = None) -> None:
        self.title = title
        self.url = url
        self.icon = icon
        self.children = children or []

    @classmethod
    def from_dict(cls, d: dict) -> "MenuItem":
        title = d.get("title") or d.get("name") or ""
        url = d.get("url", "")
        icon = d.get("icon", "")
        children_raw = d.get("children", [])
        children = [cls.from_dict(c) for c in children_raw] if isinstance(children_raw, list) else []
        return cls(title=title, url=url, icon=icon, children=children)

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "url": self.url,
            "icon": self.icon,
            "children": [c.to_dict() for c in self.children],
        }


class DownloadItem:
    """下载链接项。"""

    def __init__(self, id: int = 0, platform: str = "", disk_name: str = "",
                 disk_url: str = "", sort_order: int = 0) -> None:
        self.id = id
        self.platform = platform
        self.disk_name = disk_name
        self.disk_url = disk_url
        self.sort_order = sort_order

    @classmethod
    def from_dict(cls, d: dict) -> "DownloadItem":
        return cls(
            id=int(d.get("id", 0) or 0),
            platform=d.get("platform", ""),
            disk_name=d.get("disk_name", ""),
            disk_url=d.get("disk_url", ""),
            sort_order=int(d.get("sort_order", 0) or 0),
        )


def _load_cache() -> List[MenuItem]:
    """从本地缓存加载菜单。"""
    try:
        if _CACHE_PATH.exists():
            data = json.loads(_CACHE_PATH.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return [MenuItem.from_dict(d) for d in data]
    except Exception:
        pass
    return []


def _save_cache(items: List[MenuItem]) -> None:
    """保存菜单到本地缓存。"""
    try:
        _CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        _CACHE_PATH.write_text(
            json.dumps([i.to_dict() for i in items], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def fetch_menus() -> List[MenuItem]:
    """拉取后台动态菜单。

    策略：优先 HTTP（2 秒超时），失败后自动切 HTTPS 重试。
    成功后缓存到本地，离线时返回缓存。
    """
    from core.backend.api_client import get_menus
    raw = get_menus()
    if raw is None:
        return _load_cache()

    items = [MenuItem.from_dict(d) for d in raw]
    if not items:
        return _load_cache()

    _save_cache(items)
    return items


def fetch_downloads(platform: str = "windows") -> List[DownloadItem]:
    """拉取下载链接列表（从新 API）。"""
    raw = get_downloads(platform)
    if raw is None:
        return []
    items = [DownloadItem.from_dict(d) for d in raw]
    items.sort(key=lambda x: x.sort_order)
    return items