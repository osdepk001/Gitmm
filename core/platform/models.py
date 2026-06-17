"""平台无关的统一数据模型。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class User:
    """平台用户。"""
    id: int
    login: str
    name: str = ""
    email: str = ""
    avatar_url: str = ""
    platform: str = ""  # "gitee" / "github"


@dataclass
class Repo:
    """平台仓库（统一视图）。"""
    id: int
    name: str
    full_name: str                # "owner/name"
    owner: str
    description: str = ""
    private: bool = False
    default_branch: str = "main"
    html_url: str = ""            # 网页地址
    clone_url: str = ""           # https clone URL
    ssh_url: str = ""             # git@... SSH URL
    updated_at: str = ""          # ISO 8601
    platform: str = ""


@dataclass
class Issue:
    """Issue（只读视图，详情跳网页）。"""
    id: int
    number: int
    title: str
    state: str = "open"           # "open" / "closed"
    html_url: str = ""
    author: str = ""
    created_at: str = ""
    platform: str = ""


@dataclass
class PullRequest:
    """Pull Request（只读视图）。"""
    id: int
    number: int
    title: str
    state: str = "open"
    html_url: str = ""
    author: str = ""
    created_at: str = ""
    platform: str = ""


@dataclass
class Branch:
    """远程分支。"""
    name: str
    is_default: bool = False
    last_commit_sha: str = ""
    last_commit_message: str = ""
