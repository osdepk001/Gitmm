"""Gitmm 主窗口 —— 基于 FluentWindow（Win11 风格）。

使用 FluentWindow 内置的导航栏、页面切换动画、主题响应。
导航栏左下角：深色/浅色主题切换按钮（月亮/太阳图标）。
"""
from __future__ import annotations

from PyQt5.QtWidgets import QApplication

from qfluentwidgets import (
    FluentWindow,
    FluentIcon,
    NavigationItemPosition,
    NavigationToolButton,
    setTheme,
    setThemeColor,
    Theme,
    isDarkTheme,
)

from app import __version__
from ui.pages.about import AboutPage
from ui.pages.repo import RepoPage


class MainWindow(FluentWindow):
    """Gitmm 主窗口。"""

    def __init__(self) -> None:
        super().__init__()

        self.setWindowTitle(f"Gitmm v{__version__}")
        self.resize(1200, 780)
        self.setMinimumSize(960, 600)

        # 导航栏：展开宽度 240px，汉堡菜单折叠/展开
        self.navigationInterface.setVisible(True)
        self.navigationInterface.setExpandWidth(240)
        self.navigationInterface.setMenuButtonVisible(True)
        self.navigationInterface.setReturnButtonVisible(False)

        self._create_pages()
        self._create_theme_toggle()
        self._update_theme_icon()

    def _create_pages(self) -> None:
        # 仓库页
        self.repo_page = RepoPage(self)
        self.addSubInterface(
            self.repo_page,
            FluentIcon.FOLDER,
            "仓库",
            position=NavigationItemPosition.TOP,
        )

        # 关于页
        self.about_page = AboutPage(self)
        self.addSubInterface(
            self.about_page,
            FluentIcon.INFO,
            "关于",
            position=NavigationItemPosition.TOP,
        )

    # ------------------------------------------------------------------
    #  主题切换按钮（导航栏左下角）
    # ------------------------------------------------------------------
    def _create_theme_toggle(self) -> None:
        """在导航栏底部添加深色/浅色切换按钮。"""
        self._theme_btn = NavigationToolButton(FluentIcon.BRIGHTNESS, self)
        self._theme_btn.setToolTip("切换深色 / 浅色主题")

        self.navigationInterface.addWidget(
            routeKey="themeToggle",
            widget=self._theme_btn,
            onClick=self._on_toggle_theme,
            position=NavigationItemPosition.BOTTOM,
            tooltip="切换深色 / 浅色主题",
        )

    def _update_theme_icon(self) -> None:
        """根据当前主题更新按钮图标。"""
        if isDarkTheme():
            self._theme_btn.setIcon(FluentIcon.BRIGHTNESS)
            self._theme_btn.setToolTip("切换到浅色主题")
        else:
            self._theme_btn.setIcon(FluentIcon.QUIET_HOURS)
            self._theme_btn.setToolTip("切换到深色主题")

    def _on_toggle_theme(self) -> None:
        """切换深色 / 浅色主题。"""
        if isDarkTheme():
            new_theme = Theme.LIGHT
        else:
            new_theme = Theme.DARK

        setTheme(new_theme)

        # 持久化保存主题选择
        try:
            from app.config import load_config, save_config
            cfg = load_config()
            cfg.appearance.theme = "dark" if new_theme == Theme.DARK else "light"
            save_config(cfg)
        except Exception:
            pass

        # 同步更新 QPalette，确保原生控件跟随主题
        from app.theme import update_theme_palette
        update_theme_palette(QApplication.instance())

        # 通知仓库页刷新自适应样式
        if hasattr(self, "repo_page") and hasattr(self.repo_page, "refresh_theme"):
            self.repo_page.refresh_theme()

        # 通知关于页刷新菜单颜色
        if hasattr(self, "about_page") and hasattr(self.about_page, "refresh_theme"):
            self.about_page.refresh_theme()

        # 更新按钮图标
        self._update_theme_icon()