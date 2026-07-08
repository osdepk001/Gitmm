"""配置管理（基于 pydantic，JSON 持久化到 ~/.gitmm/config.json）。"""
from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field


class UserConfig(BaseModel):
    """Git 全局用户身份（CLI 模式使用）。

    平台面板（GitHub/Gitee）使用 platform_committers 分别存储。
    """
    name: str = ""
    email: str = ""
    platform_committers: dict = Field(default_factory=dict)
    # platform_committers: {"github": {"name": "...", "email": "..."}, "gitee": {...}}


class AppearanceConfig(BaseModel):
    """外观设置。"""
    theme: str = "auto"        # "light" / "dark" / "auto"
    language: str = "zh_CN"    # "zh_CN" / "en_US"


class AccountConfig(BaseModel):
    """某个 (平台, 账号) 下的账号信息。

    Token 本身存到 keyring，这里只存元数据。
    """
    platform: str               # "gitee" / "github"
    account: str = "default"    # 账号名
    login: str = ""             # 平台用户名
    display_name: str = ""      # 显示名
    avatar_url: str = ""
    last_used: str = ""         # ISO 8601


class AppConfig(BaseModel):
    """根配置对象。"""
    user: UserConfig = Field(default_factory=UserConfig)
    appearance: AppearanceConfig = Field(default_factory=AppearanceConfig)
    default_clone_dir: str = str(Path.home() / "Gitmm")
    last_repos: List[str] = Field(default_factory=list)   # 最近打开的仓库路径
    accounts: List[AccountConfig] = Field(default_factory=list)


CONFIG_PATH = Path.home() / ".gitmm" / "config.json"


def load_config(path: Optional[Path] = None) -> AppConfig:
    """从 JSON 加载配置；不存在或解析失败时返回默认值。"""
    p = path or CONFIG_PATH
    if not p.exists():
        return AppConfig()
    try:
        return AppConfig.model_validate_json(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, ValueError):
        # 配置损坏时不要 crash，返回默认 + 备份原文件
        backup = p.with_suffix(".json.bak")
        try:
            p.rename(backup)
        except OSError:
            pass
        return AppConfig()


def save_config(cfg: AppConfig, path: Optional[Path] = None) -> None:
    """把配置写回 JSON（原子写：先写 .tmp 再 rename）。"""
    p = path or CONFIG_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(cfg.model_dump_json(indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)
