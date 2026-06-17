"""平台注册表 / 工厂。

UI 层通过 `get_platform("gitee")(token)` 拿到具体 client，
不直接 import GiteeClient / GitHubClient。
"""
from __future__ import annotations

from typing import Dict, List, Type

from .base import PlatformClient
from .gitee.client import GiteeClient
from .github.client import GitHubClient


_REGISTRY: Dict[str, Type[PlatformClient]] = {
    "gitee": GiteeClient,
    "github": GitHubClient,
}


def register(name: str, cls: Type[PlatformClient]) -> None:
    """注册新平台（插件或测试用）。"""
    if not issubclass(cls, PlatformClient):
        raise TypeError(f"{cls} 必须继承 PlatformClient")
    _REGISTRY[name] = cls


def get_platform_class(name: str) -> Type[PlatformClient]:
    """拿平台类；找不到则抛 ValueError。"""
    if name not in _REGISTRY:
        raise ValueError(f"不支持的平台：{name!r}（已知：{all_platforms()}）")
    return _REGISTRY[name]


def get_platform(name: str, token: str) -> PlatformClient:
    """工厂：name + token → PlatformClient 实例。"""
    return get_platform_class(name)(token)


def all_platforms() -> List[str]:
    """返回所有已注册平台名。"""
    return list(_REGISTRY.keys())
