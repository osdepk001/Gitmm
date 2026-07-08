"""Git 命令执行核心。

所有 Git 操作通过 subprocess 调系统 `git` 命令，**绝不解析 stderr 来决定行为**（不同版本行为可能不同）。
跨 Gitee / GitHub 双平台通用，平台无关。

使用示例：
    from core.git_engine.command import GitCommand

    git = GitCommand("/path/to/repo")
    result = git.run(["status", "--porcelain"])
    if result.returncode == 0:
        print(result.stdout)
"""
from __future__ import annotations

import os
import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence


# ===== 异常 =====
class GitError(Exception):
    """Git 操作相关错误基类。"""


class GitNotFoundError(GitError):
    """系统未安装 git。"""

    def __init__(self) -> None:
        super().__init__(
            "未检测到 Git。\n\n"
            "解决方案：\n"
            "1. 运行 python scripts/setup_git.py 自动下载便携版 Git\n"
            "2. 或手动安装 Git for Windows: https://git-scm.com/download/win"
        )


class GitTimeoutError(GitError):
    """命令执行超时。"""

    def __init__(self, cmd: Sequence[str], timeout: int) -> None:
        super().__init__(f"git 命令超时（{timeout}s）：{' '.join(shlex.quote(c) for c in cmd)}")
        self.cmd = list(cmd)
        self.timeout = timeout


class GitCommandError(GitError):
    """命令返回非零退出码。"""

    def __init__(self, result: "GitResult") -> None:
        self.result = result
        snippet = (result.stderr or result.stdout or "").strip()[:500]
        super().__init__(
            f"git 命令失败（exit={result.returncode}）：{snippet}\n"
            f"  cmd: {' '.join(shlex.quote(c) for c in result.cmd)}"
        )


# ===== 数据类 =====
@dataclass
class GitResult:
    """单次 git 命令的执行结果。"""
    returncode: int
    stdout: str
    stderr: str
    cmd: List[str]

    @property
    def ok(self) -> bool:
        return self.returncode == 0

    def raise_if_failed(self) -> None:
        if not self.ok:
            raise GitCommandError(self)


# ===== 主类 =====
class GitCommand:
    """Git 命令执行器。

    默认调用内置 Git（resources/git/）或系统 `git` 命令；
    可在构造时指定别的二进制路径。
    所有方法都是**同步**的；异步封装在 ui.workers.git_worker 里做。
    """

    def __init__(
        self,
        repo_path: str | Path,
        git_binary: Optional[str] = None,
    ) -> None:
        self.repo_path = Path(repo_path)

        if git_binary is not None:
            self.git_binary = git_binary
        else:
            from core.git_engine.git_bundle import find_git
            self.git_binary = find_git()

    # ===== 入口 =====
    def run(
        self,
        args: Sequence[str],
        *,
        cwd: Optional[str | Path] = None,
        env: Optional[dict] = None,
        input_data: Optional[str] = None,
        timeout: int = 60,
        check: bool = True,
        encoding: str = "utf-8",
    ) -> GitResult:
        """执行 git 命令并捕获输出。

        Args:
            args:           git 子命令及参数，如 ["status", "--porcelain"]
            cwd:            工作目录，默认用 repo_path
            env:            额外环境变量；不传则继承当前环境
            input_data:     通过 stdin 喂给命令的文本
            timeout:        超时秒数；clone / push 这类可单独调大
            check:          True 时非零返回码会抛 GitCommandError
            encoding:       stdout / stderr 解码用

        Raises:
            GitNotFoundError:   系统找不到 git
            GitTimeoutError:    执行超时
            GitCommandError:    非零退出码（check=True 时）
        """
        cmd = [self.git_binary, *args]
        run_cwd = str(cwd or self.repo_path)
        run_env = {**os.environ, **(env or {})}

        # 避免 git 在交互式 prompt 卡住
        run_env.setdefault("GIT_TERMINAL_PROMPT", "0")
        run_env.setdefault("GIT_ASKPASS", "")  # 走我们自己的凭据，不弹 askpass
        # 禁用 Git Credential Manager 交互弹窗
        run_env.setdefault("GCM_INTERACTIVE", "Never")
        run_env.setdefault("GCM_PRESERVE_CREDS", "false")

        try:
            proc = subprocess.run(
                cmd,
                cwd=run_cwd,
                env=run_env,
                input=input_data,
                capture_output=True,
                text=True,
                encoding=encoding,
                errors="replace",
                timeout=timeout,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            )
        except FileNotFoundError as e:
            # 找不到 git 二进制
            raise GitNotFoundError() from e
        except subprocess.TimeoutExpired as e:
            raise GitTimeoutError(cmd, timeout) from e

        result = GitResult(
            returncode=proc.returncode,
            stdout=proc.stdout or "",
            stderr=proc.stderr or "",
            cmd=list(cmd),
        )
        if check:
            result.raise_if_failed()
        return result

    # ===== 常用便捷方法（薄封装）=====
    def version(self) -> str:
        """返回 git 版本字符串，如 'git version 2.54.0.windows.1'。"""
        r = self.run(["version"], timeout=10)
        return r.stdout.strip()

    def is_repository(self) -> bool:
        """当前路径是否是 git 仓库。"""
        r = self.run(["rev-parse", "--is-inside-work-tree"], check=False, timeout=10)
        return r.ok and r.stdout.strip() == "true"

    def current_branch(self) -> Optional[str]:
        """返回当前分支名；detached HEAD 时返回 None。"""
        r = self.run(["symbolic-ref", "--short", "HEAD"], check=False, timeout=10)
        return r.stdout.strip() if r.ok else None
