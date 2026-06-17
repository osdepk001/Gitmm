"""错误信息本地化。

把 git 命令 / 平台 API 的英文错误翻译成中文友好提示。
"""
from __future__ import annotations

import re
from typing import List, Tuple


# (pattern, friendly_message)
ERROR_MAP: List[Tuple[str, str]] = [
    # ===== git 命令 =====
    (r"fatal: not a git repository",                 "当前文件夹不是 Git 仓库"),
    (r"error: failed to push some refs",             "推送被拒绝：远程有新的提交，请先拉取"),
    (r"CONFLICT \(.*?\): Merge conflict in (.+)",     r"合并冲突：文件 \1"),
    (r"Please tell me who you are",                  "请先在「设置 → 用户」中配置用户名和邮箱"),
    (r"Permission denied \(publickey\)",             "SSH 认证失败：检查密钥或改用 HTTPS"),
    (r"Could not resolve host",                      "网络错误：无法连接到远程服务器"),
    (r"Authentication failed",                       "认证失败：用户名或 PAT 错误"),
    (r"fatal: refusing to merge unrelated histories","无法合并：本地与远程没有共同祖先，可考虑 pull --allow-unrelated-histories"),
    (r"fatal: .* already exists",                    "目标已存在"),
    (r"nothing to commit, working tree clean",       "没有需要提交的改动"),
    (r"Your branch is ahead of .* by .* commit",     "本地领先远程"),
    (r"Your branch is behind .* by .* commit",        "本地落后远程，建议先拉取"),
    (r"remote: Repository not found",                "远程仓库不存在或无访问权限"),
    (r"fatal: bad config",                           "git 配置错误"),
    (r"error: Your local changes .* would be overwritten",
                                                       "操作会覆盖本地未提交的改动，请先 commit 或 stash"),

    # ===== 平台 API（按 HTTP 状态码分）=====
    (r"401|Unauthorized|Bad credentials",            "Token 无效或已过期，请在「账号」页重新登录"),
    (r"403 .*rate limit|X-RateLimit",                "平台 API 限流，请稍后重试"),
    (r"403 .*abuse|abuse detection",                 "操作被平台判定为滥用，请稍后再试"),
    (r"404 .*Not Found|Project not found",           "仓库不存在或无访问权限"),
    (r"422|Unprocessable|Validation Failed",         "请求参数错误，请检查表单填写"),
    (r"500|Internal Server Error",                   "平台服务异常，请稍后重试"),
]


def humanize(stderr: str) -> str:
    """把英文错误翻译成中文友好提示；无法匹配时回退到原文摘要。"""
    if not stderr:
        return "操作失败"
    for pattern, msg in ERROR_MAP:
        if re.search(pattern, stderr, re.IGNORECASE):
            return msg
    # 截取 stderr 头 200 字符
    snippet = stderr.strip()[:200]
    return f"操作失败：{snippet}"
