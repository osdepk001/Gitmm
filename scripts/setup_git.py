"""下载便携版 Git（MinGit）到 resources/git/。

使用方法：
    python scripts/setup_git.py

下载后会解压到 resources/git/ 目录，软件启动时自动使用。
"""
from __future__ import annotations

import sys
from pathlib import Path

# 确保项目根目录在 sys.path
root = Path(__file__).resolve().parent.parent
if str(root) not in sys.path:
    sys.path.insert(0, str(root))

from core.git_engine.git_bundle import download_portable_git, has_bundled_git


def main() -> int:
    print("=" * 50)
    print("  Gitmm - 便携版 Git 安装工具")
    print("=" * 50)

    if has_bundled_git():
        print("\n内置 Git 已存在，无需重复下载。")
        from core.git_engine.git_bundle import _bundled_git_dir
        d = _bundled_git_dir()
        if d:
            print(f"  路径: {d}")
        return 0

    print("\n未检测到内置 Git，正在从 GitHub 下载便携版...")
    print("（MinGit - Git for Windows 最小化版本）\n")

    result = download_portable_git()
    if result:
        print(f"\n安装成功！Git 已就绪: {result}")
        return 0
    else:
        print("\n安装失败。请手动下载并解压到 resources/git/ 目录。")
        print("下载地址: https://github.com/git-for-windows/git/releases")
        print("下载 MinGit-*-64-bit.zip 并解压到 resources/git/")
        return 1


if __name__ == "__main__":
    sys.exit(main())