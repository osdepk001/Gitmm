"""Gitmm 入口。

启动方式：
    python main.py
    python -m gitmm  (装包后)
"""
from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    """入口函数。"""
    # 把项目根目录加到 sys.path，确保 PyInstaller 打包后也能 import app / core / ui
    root = Path(__file__).resolve().parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    # 启用高 DPI 缩放（必须在 QApplication 创建前设置）
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("Gitmm")
    app.setOrganizationName("osdepk")
    app.setApplicationDisplayName("Gitmm - 奶蛙的 Git 工具")

    # 应用 Fluent 主题（在创建窗口前）
    try:
        from qfluentwidgets import setTheme, Theme
        from app.config import load_config
        cfg = load_config()
        theme_map = {"light": Theme.LIGHT, "dark": Theme.DARK, "auto": Theme.AUTO}
        setTheme(theme_map.get(cfg.appearance.theme, Theme.AUTO))
    except ImportError:
        # 依赖未安装，跳过主题（让 QApplication 用默认样式）
        pass

    # 创建主窗口
    from app.main_window import MainWindow
    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
