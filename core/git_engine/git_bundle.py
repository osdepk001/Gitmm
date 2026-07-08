"""内置 Git 管理 —— 优先使用软件自带的便携版 Git，回退到系统 Git。

策略：
1. 开发模式：检查 resources/git/bin/git.exe
2. PyInstaller 打包：检查 _MEIPASS/git/bin/git.exe
3. 回退：系统 PATH 中的 git

下载便携版 Git（MinGit）：
- URL: https://github.com/git-for-windows/git/releases
- 使用 MinGit 最小化版本，仅包含必要的 git 二进制文件
"""
from __future__ import annotations

import os
import shutil
import sys
import zipfile
from pathlib import Path
from typing import Optional


def _project_root() -> Path:
    """获取项目根目录。"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    current = Path(__file__).resolve()
    for p in (current, *current.parents):
        if (p / "pyproject.toml").is_file() and (p / "app").is_dir():
            return p
    return current.parents[3] if len(current.parents) >= 3 else current


def _bundled_git_dir() -> Optional[Path]:
    """获取内置 Git 目录。"""
    # PyInstaller 打包后
    if getattr(sys, "_MEIPASS", False):
        bundled = Path(sys._MEIPASS) / "git"
        if (bundled / "bin" / "git.exe").exists():
            return bundled
        if (bundled / "git.exe").exists():
            return bundled

    # 开发模式
    root = _project_root()
    candidates = [
        root / "resources" / "git",
        root / "git",
    ]
    for d in candidates:
        if (d / "bin" / "git.exe").exists():
            return d
        if (d / "git.exe").exists():
            return d

    return None


def find_git() -> str:
    """查找 git 可执行文件路径。

    优先使用内置 Git，回退到系统 Git。
    返回 git 可执行文件的路径或 "git"（系统 PATH）。
    """
    bundled = _bundled_git_dir()
    if bundled is not None:
        git_exe = bundled / "bin" / "git.exe"
        if git_exe.exists():
            return str(git_exe)
        git_exe = bundled / "git.exe"
        if git_exe.exists():
            return str(git_exe)

    # 回退：检查系统 PATH
    system_git = shutil.which("git")
    if system_git:
        return system_git

    return "git"


def has_bundled_git() -> bool:
    """是否已内置 Git。"""
    return _bundled_git_dir() is not None


def get_git_dir() -> Path:
    """获取 Git 安装目录（用于设置环境变量等）。"""
    bundled = _bundled_git_dir()
    if bundled is not None:
        return bundled
    # 系统 Git：从 which 获取路径
    git_path = shutil.which("git")
    if git_path:
        return Path(git_path).parent.parent
    return Path(".")


def download_portable_git() -> Optional[Path]:
    """下载便携版 Git（MinGit）到 resources/git/。

    从 GitHub Releases 下载 MinGit 最小化版本。
    返回解压后的目录路径，失败返回 None。
    """
    import urllib.request
    import tempfile

    # MinGit 下载地址（当前版本）
    git_version = "2.47.1.windows.2"
    zip_name = f"MinGit-{git_version}-64-bit.zip"
    url = f"https://github.com/git-for-windows/git/releases/download/v{git_version}/{zip_name}"

    root = _project_root()
    target = root / "resources" / "git"

    # 如果已存在，跳过
    if (target / "bin" / "git.exe").exists():
        return target

    target.mkdir(parents=True, exist_ok=True)

    try:
        print(f"[GitBundle] 正在下载 Git 便携版 ({git_version})...")
        tmp_zip = target / zip_name
        try:
            urllib.request.urlretrieve(url, str(tmp_zip))
        except Exception:
            print(f"[GitBundle] 下载失败，请手动下载: {url}")
            return None

        print(f"[GitBundle] 正在解压...")
        with zipfile.ZipFile(str(tmp_zip), "r") as zf:
            zf.extractall(str(target))

        # 清理 zip 文件
        tmp_zip.unlink(missing_ok=True)

        if (target / "bin" / "git.exe").exists():
            print(f"[GitBundle] Git 便携版安装完成: {target}")
            return target
        else:
            print("[GitBundle] 解压后未找到 git.exe，可能下载的版本不匹配")
            return None
    except Exception as e:
        print(f"[GitBundle] 安装失败: {e}")
        return None