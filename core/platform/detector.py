"""从 remote URL 识别平台。

支持三种 URL 形式：
- HTTPS:           https://github.com/owner/repo.git
- HTTPS with auth: https://user:token@github.com/owner/repo.git
- SSH:             git@github.com:owner/repo.git
"""
from __future__ import annotations

import re
from typing import Optional, Tuple
from urllib.parse import urlparse


# 平台官方域名
PLATFORM_HOSTS = {
    "gitee":  "gitee.com",
    "github": "github.com",
}


def _extract_host(url: str) -> str:
    """从 URL 提取 host 主机名，统一为小写。"""
    url = (url or "").strip()
    if not url:
        return ""
    # SSH 形式：git@github.com:owner/repo.git → 把 : 换成 /
    ssh = re.match(r"^[\w\-]+@([^:]+):", url)
    if ssh:
        return ssh.group(1).lower()
    try:
        return (urlparse(url).hostname or "").lower()
    except ValueError:
        return ""


def detect_platform(url: str) -> Optional[str]:
    """从 remote URL 识别平台；识别失败返回 None。"""
    host = _extract_host(url)
    if not host:
        return None
    for name, domain in PLATFORM_HOSTS.items():
        if host == domain or host.endswith("." + domain):
            return name
    return None


def _extract_path_parts(url: str) -> list[str]:
    """提取 owner/repo 部分。"""
    url = (url or "").strip()
    if not url:
        return []
    # SSH: git@github.com:owner/repo.git
    ssh = re.match(r"^[\w\-]+@[^:]+:(.+)$", url)
    if ssh:
        return [p for p in ssh.group(1).split("/") if p]

    try:
        p = urlparse(url)
    except ValueError:
        return []
    # path 形如 /owner/repo.git
    return [seg for seg in p.path.split("/") if seg]


def parse_repo_url(url: str) -> Optional[Tuple[str, str, str]]:
    """解析 remote URL → (platform, owner, repo) 三元组；失败返回 None。"""
    platform = detect_platform(url)
    if not platform:
        return None
    parts = _extract_path_parts(url)
    if len(parts) < 2:
        return None
    owner, repo = parts[0], parts[1]
    # 去掉 .git 后缀
    if repo.endswith(".git"):
        repo = repo[:-4]
    return platform, owner, repo
