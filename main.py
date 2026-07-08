"""Gitmm 入口。

启动方式：
    python main.py
    python -m gitmm  (装包后)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def _setup_high_dpi() -> None:
    """在创建 QApplication 之前开启 Qt 高 DPI 支持。"""
    try:
        from PyQt5.QtCore import Qt
        from PyQt5.QtWidgets import QApplication

        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    except Exception:
        pass


def _project_root() -> Path:
    """找到项目根目录（含 pyproject.toml 的目录）。

    打包后（PyInstaller frozen）使用 exe 所在目录。
    """
    if getattr(sys, "frozen", False):
        # PyInstaller 打包后：exe 所在目录
        return Path(sys.executable).resolve().parent
    start = Path(__file__).resolve().parent
    for p in (start, *start.parents):
        if (p / "pyproject.toml").is_file() and (p / "app").is_dir():
            return p
    return start


def _resource_path(relative: str, root: Path) -> Path:
    """获取资源路径，兼容开发模式和 PyInstaller 打包模式。"""
    if getattr(sys, "_MEIPASS", False):
        # PyInstaller onedir/onefile 模式：资源在 _MEIPASS 中
        return Path(sys._MEIPASS) / relative
    return root / relative


def _report_user_startup() -> None:
    """异步上报用户信息到后台，不阻塞启动。"""
    from threading import Thread
    def _run():
        try:
            import platform
            import uuid
            from app import __version__
            from core.backend.api_client import report_user

            machine_code = str(uuid.getnode())
            device_name = platform.node()
            report_user(
                machine_code=machine_code,
                device_name=device_name,
                app_version=__version__,
            )
        except Exception:
            pass
    Thread(target=_run, daemon=True).start()


def _check_git_available() -> None:
    """检查 Git 是否可用，不可用时提示用户。"""
    import shutil
    from core.git_engine.git_bundle import find_git, has_bundled_git

    git_path = find_git()
    if git_path and git_path != "git":
        # Git 已找到（内置或系统）
        return

    # 检查系统 Git
    system_git = shutil.which("git")
    if system_git:
        return

    # Git 不可用
    print("[Gitmm] 警告: 未检测到 Git，请运行 python scripts/setup_git.py 或安装 Git for Windows")
    print("[Gitmm] 下载地址: https://git-scm.com/download/win")


def main() -> int:
    """入口函数。"""
    root = _project_root()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    _setup_high_dpi()

    # 强制走 windows 平台插件
    os.environ.setdefault("QT_QPA_PLATFORM", "windows")

    from PyQt5.QtGui import QFont, QIcon
    from PyQt5.QtWidgets import QApplication

    app = QApplication(sys.argv)
    app.setApplicationName("Gitmm")
    app.setOrganizationName("osdepk")
    app.setApplicationDisplayName("Gitmm")

    # 设置软件图标
    logo_path = _resource_path("src/images/Gitmm.png", root)
    if logo_path.exists():
        app.setWindowIcon(QIcon(str(logo_path)))

    # 全局字体：微软雅黑（Windows 11 默认中文字体）
    font = QFont("Microsoft YaHei", 10)
    app.setFont(font)

    # 加载保存的主题
    from app.theme import apply_dark_theme, apply_light_theme, apply_auto_theme
    try:
        from app.config import load_config
        cfg = load_config()
        theme = cfg.appearance.theme
    except Exception:
        theme = "dark"
    if theme == "light":
        apply_light_theme(app)
    elif theme == "auto":
        apply_auto_theme(app)
    else:
        apply_dark_theme(app)

    from app.main_window import MainWindow
    window = MainWindow()
    window.show()

    # 启动时异步上报用户信息（不阻塞 UI）
    _report_user_startup()

    # 检查 Git 是否可用
    _check_git_available()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())