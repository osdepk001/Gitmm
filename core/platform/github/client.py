"""GitHub 平台 Client。

API 文档：https://docs.github.com/zh/rest
"""
from __future__ import annotations

from typing import List

from ..base import PlatformClient
from ..models import Issue, PullRequest, Repo, User


class GitHubClient(PlatformClient):
    """GitHub REST API v3 客户端。"""

    name = "github"
    display_name = "GitHub"
    web_base = "https://github.com"
    api_base = "https://api.github.com"

    def __init__(self, token: str) -> None:
        super().__init__(token)
        # GitHub 要求显式版本头
        self.session.headers.setdefault("Accept", "application/vnd.github+json")
        self.session.headers.setdefault("X-GitHub-Api-Version", "2022-11-28")

    # ===== 认证 =====
    def _apply_auth(self, token: str) -> None:
        self.session.headers["Authorization"] = f"Bearer {token}"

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
        # GitHub 用 affiliation 区分（owner / collaborator / organization_member）
        # 这里只列 owner 名下的；visibility=private 走 type=private
        params: dict = {"page": page, "per_page": per_page, "sort": "updated"}
        if visibility == "private":
            params["visibility"] = "private"
        else:
            params["affiliation"] = "owner"
        items = self._get("/user/repos", params=params)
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
        # GitHub 的 issues 列表也会混入 PR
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
            default_branch=data.get("default_branch") or "main",
            html_url=data.get("html_url") or "",
            clone_url=data.get("clone_url") or "",
            ssh_url=data.get("ssh_url") or "",
            updated_at=data.get("updated_at") or "",
            platform=self.name,
        )
