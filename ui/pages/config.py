"""配置页 —— Win11 Fluent 风格。"""
from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QApplication,
    QFormLayout,
    QVBoxLayout,
    QWidget,
)

from qfluentwidgets import (
    CardWidget,
    CaptionLabel,
    ComboBox,
    InfoBar,
    PrimaryPushButton,
    SingleDirectionScrollArea,
    StrongBodyLabel,
    TitleLabel,
)


class ConfigPage(SingleDirectionScrollArea):
    """配置页：主题。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("configPage")
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        container = QWidget(self)
        self.setWidget(container)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(14)

        layout.addWidget(TitleLabel("配置", container))

        hint = CaptionLabel("提示：提交者信息、仓库地址、令牌请在「仓库」页配置。", container)
        layout.addWidget(hint)

        # 外观卡片
        card = CardWidget()
        cl = QVBoxLayout(card)
        cl.setContentsMargins(18, 14, 18, 14)
        cl.setSpacing(10)

        cl.addWidget(StrongBodyLabel("外观", card))

        form = QFormLayout()
        form.setSpacing(10)

        self._theme_combo = ComboBox(card)
        self._theme_combo.addItems(["自动（跟随系统）", "浅色", "深色"])
        self._theme_combo.setMinimumWidth(220)
        form.addRow("主题", self._theme_combo)

        self._theme_btn = PrimaryPushButton("应用", card)
        self._theme_btn.clicked.connect(self._on_save_theme)
        form.addRow("", self._theme_btn)

        cl.addLayout(form)
        layout.addWidget(card)

        layout.addStretch(1)
        self._load_theme()

    def _on_save_theme(self) -> None:
        idx = self._theme_combo.currentIndex()
        theme_map = {0: "auto", 1: "light", 2: "dark"}
        theme = theme_map[idx]
        try:
            from app.config import load_config, save_config
            cfg = load_config()
            cfg.appearance.theme = theme
            save_config(cfg)
        except Exception:
            pass

        from qfluentwidgets import setTheme, Theme
        t = {"auto": Theme.AUTO, "light": Theme.LIGHT, "dark": Theme.DARK}[theme]
        setTheme(t)

        # 同步更新 QPalette
        from app.theme import update_theme_palette
        update_theme_palette(QApplication.instance())

        # 通知仓库页刷新自适应样式
        win = self.window()
        if hasattr(win, "repo_page") and hasattr(win.repo_page, "refresh_theme"):
            win.repo_page.refresh_theme()

        InfoBar.success("已应用", f"主题已切换为「{theme}」", parent=self.window())

    def _load_theme(self) -> None:
        try:
            from app.config import load_config
            cfg = load_config()
            t = cfg.appearance.theme
            idx = {"auto": 0, "light": 1, "dark": 2}.get(t, 0)
            self._theme_combo.setCurrentIndex(idx)
        except Exception:
            self._theme_combo.setCurrentIndex(0)