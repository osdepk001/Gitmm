"""Gitmm 主窗口。

基于 PyQt-Fluent-Widgets 的 FluentWindow，左侧导航 + 右侧堆叠页面。
骨架阶段只放 4 个空页面：主页 / 文件 / 提交 / 设置。
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QWidget

try:
    from qfluentwidgets import (
        FluentWindow,
        NavigationItemPosition,
        FluentIcon as FIF,
    )
except ImportError as exc:  # pragma: no cover - 依赖未装时
    raise SystemExit(
        "未找到 PyQt-Fluent-Widgets，请先运行：\n"
        "    pip install -r requirements.txt"
    ) from exc

from app import __version__
from ui.pages.home import HomePage
from ui.pages.repo import RepoPage
from ui.pages.commits import CommitsPage
from ui.pages.settings import SettingsPage


class MainWindow(FluentWindow):
    """Gitmm 主窗口。"""

    def __init__(self) -> None:
        super().__init__()

        # ===== 窗口基础 =====
        self.setWindowTitle(f"Gitmm - 奶蛙的 Git 工具 v{__version__}")
        self.resize(1200, 760)
        self.setMinimumSize(960, 600)

        # ===== 创建页面（每个页面是一个 QWidget）=====
        self.home_page = HomePage(self)
        self.repo_page = RepoPage(self)
        self.commits_page = CommitsPage(self)
        self.settings_page = SettingsPage(self)

        # ===== 注册到左侧导航 =====
        self.addSubInterface(self.home_page, FIF.HOME, "主页")
        self.addSubInterface(
            self.repo_page, FIF.FOLDER, "仓库",
            position=NavigationItemPosition.SCROLL,
        )
        self.addSubInterface(
            self.commits_page, FIF.HISTORY, "提交",
            position=NavigationItemPosition.SCROLL,
        )

        # 设置页放最底部
        self.addSubInterface(
            self.settings_page, FIF.SETTING, "设置",
            position=NavigationItemPosition.BOTTOM,
        )

        # ===== 默认首页 =====
        self.stackedWidget.setCurrentWidget(self.home_page)
