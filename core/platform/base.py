"""PlatformClient 抽象基类。

所有平台（Gitee / GitHub / 未来的 GitLab 等）必须实现本类。
UI 层只跟 PlatformClient 打交道，**绝不直接 import 某个具体平台实现**。
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List

import requests

from .models import Issue, PullRequest, Repo, User


class PlatformClient(ABC):
    """平台客户端抽象。"""

    # 子类必须设置
    name: str            # "gitee" / "github"
    display_name: str    # "Gitee" / "GitHub"
    web_base: str        # "https://gitee.com"
    api_base: str        # API 根地址

    def __init__(self, token: str) -> None:
        self.session = requests.Session()
        self.session.headers.setdefault("User-Agent", "Gitmm/0.1 (+https://gitee.com/osdepk/gitmm)")
        self._apply_auth(token)

    # ===== 子类必须实现 =====
    @abstractmethod
    def _apply_auth(self, token: str) -> None: ...

    @abstractmethod
    def get_user(self) -> User: ...

    @abstractmethod
    def list_repos(self, visibility: str = "all", page: int = 1, per_page: int = 100) -> List[Repo]: ...

    @abstractmethod
    def create_repo(
        self,
        name: str,
        *,
        private: bool = False,
        description: str = "",
        auto_init: bool = False,
    ) -> Repo: ...

    @abstractmethod
    def get_repo(self, owner: str, name: str) -> Repo: ...

    @abstractmethod
    def delete_repo(self, owner: str, name: str) -> None: ...

    @abstractmethod
    def list_issues(self, owner: str, name: str, state: str = "open") -> List[Issue]: ...

    @abstractmethod
    def list_pull_requests(self, owner: str, name: str, state: str = "open") -> List[PullRequest]: ...

    # ===== 通用辅助 =====
    def repo_web_url(self, owner: str, name: str) -> str:
        return f"{self.web_base}/{owner}/{name}"

    def clone_url(self, owner: str, name: str) -> str:
        return f"{self.web_base}/{owner}/{name}.git"

    def new_issue_web_url(self, owner: str, name: str) -> str:
        return f"{self.web_base}/{owner}/{name}/issues/new"

    def new_pr_web_url(self, owner: str, name: str) -> str:
        return f"{self.web_base}/{owner}/{name}/pulls/new"

    # ===== 通用 HTTP（子类可重写以处理平台特定错误）=====
    def _get(self, path: str, **kw) -> dict:
        r = self.session.get(self.api_base + path, timeout=15, **kw)
        r.raise_for_status()
        return r.json()

    def _post(self, path: str, **kw) -> dict:
        r = self.session.post(self.api_base + path, timeout=15, **kw)
        r.raise_for_status()
        return r.json()

    def _delete(self, path: str, **kw) -> None:
        r = self.session.delete(self.api_base + path, timeout=15, **kw)
        r.raise_for_status()

    # ===== 上下文协议 =====
    def __enter__(self) -> "PlatformClient":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.session.close()
