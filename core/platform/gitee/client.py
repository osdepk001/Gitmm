"""Gitee 平台 Client。

API 文档：https://gitee.com/api/v5/swagger
"""
from __future__ import annotations

from typing import List

from ..base import PlatformClient
from ..models import Issue, PullRequest, Repo, User


class GiteeClient(PlatformClient):
    """Gitee Open API v5 客户端。"""

    name = "gitee"
    display_name = "Gitee"
    web_base = "https://gitee.com"
    api_base = "https://gitee.com/api/v5"

    # ===== 认证 =====
    def _apply_auth(self, token: str) -> None:
        self.session.headers.update({
            "Authorization": f"token {token}",
            "Content-Type": "application/json; charset=utf-8",
        })

    # ===== 账号 =====
    def get_user(self) -> User:
        data = self._get("/user")
        return User(
            id=data["id"],
            login=data["login"],
            name=data.get("name") or "",
            email=data.get("email") or "",
            avatar_url=data.get("avatar_url") or "",
            platform=self.name,
        )

    # ===== 仓库 =====
    def list_repos(self, visibility: str = "all", page: int = 1, per_page: int = 100) -> List[Repo]:
        items = self._get("/user/repos", params={
            "visibility": visibility, "page": page, "per_page": per_page, "sort": "updated",
        })
        return [self._to_repo(it) for it in items]

    def create_repo(
        self,
        name: str,
        *,
        private: bool = False,
        description: str = "",
        auto_init: bool = False,
    ) -> Repo:
        data = self._post("/user/repos", json={
            "name": name,
            "private": private,
            "description": description,
            "auto_init": auto_init,
        })
        return self._to_repo(data)

    def get_repo(self, owner: str, name: str) -> Repo:
        data = self._get(f"/repos/{owner}/{name}")
        return self._to_repo(data)

    def delete_repo(self, owner: str, name: str) -> None:
        self._delete(f"/repos/{owner}/{name}")

    # ===== Issue / PR =====
    def list_issues(self, owner: str, name: str, state: str = "open") -> List[Issue]:
        items = self._get(f"/repos/{owner}/{name}/issues", params={
            "state": state, "page": 1, "per_page": 50,
        })
        # Gitee 的 issues 列表里会混入 PR，需要过滤
        return [
            Issue(
                id=it["id"], number=it["number"], title=it["title"],
                state=it["state"], html_url=it["html_url"],
                author=it["user"]["login"] if it.get("user") else "",
                created_at=it["created_at"], platform=self.name,
            )
            for it in items if "pull_request" not in it
        ]

    def list_pull_requests(self, owner: str, name: str, state: str = "open") -> List[PullRequest]:
        items = self._get(f"/repos/{owner}/{name}/pulls", params={
            "state": state, "page": 1, "per_page": 50,
        })
        return [
            PullRequest(
                id=it["id"], number=it["number"], title=it["title"],
                state=it["state"], html_url=it["html_url"],
                author=it["user"]["login"] if it.get("user") else "",
                created_at=it["created_at"], platform=self.name,
            )
            for it in items
        ]

    # ===== 内部 =====
    def _to_repo(self, data: dict) -> Repo:
        owner_data = data.get("owner") or {}
        return Repo(
            id=data["id"],
            name=data["name"],
            full_name=data["full_name"],
            owner=owner_data.get("login", ""),
            description=data.get("description") or "",
            private=bool(data.get("private", False)),
            default_branch=data.get("default_branch") or "master",
            html_url=data.get("html_url") or "",
            clone_url=data.get("clone_url") or "",
            ssh_url=data.get("ssh_url") or "",
            updated_at=data.get("updated_at") or "",
            platform=self.name,
        )
