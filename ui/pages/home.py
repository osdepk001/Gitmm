"""主页（无仓库状态）：Logo + 三个大按钮 + 最近打开的仓库。"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QVBoxLayout, QWidget

try:
    from qfluentwidgets import (
        TitleLabel,
        SubtitleLabel,
        PrimaryPushButton,
        PushButton,
        FluentIcon as FIF,
    )
except ImportError:
    # 占位：让模块在没装 qfluentwidgets 时也能被 import（仅供编辑器识别）
    TitleLabel = SubtitleLabel = PrimaryPushButton = PushButton = QWidget  # type: ignore
    class FIF:  # type: ignore
        HOME = FOLDER = ADD = None  # noqa


class HomePage(QWidget):
    """主页：欢迎 + 三大入口（打开 / 克隆 / 新建）。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("homePage")

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(20)

        # Logo 占位（实际应换成 SVG）
        title = TitleLabel("🐸 Gitmm", self)
        subtitle = SubtitleLabel("奶蛙的 Git 工具 - 支持 Gitee + GitHub", self)

        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(40)

        # 三个大按钮
        btn_row = QVBoxLayout()
        btn_row.setSpacing(12)

        self.btn_open = PrimaryPushButton("📂  打开本地仓库", self)
        self.btn_clone = PushButton("⤓  克隆远程仓库", self)
        self.btn_new = PushButton("✚  新建本地仓库", self)

        for btn in (self.btn_open, self.btn_clone, self.btn_new):
            btn.setMinimumWidth(280)
            btn.setMinimumHeight(44)
            btn_row.addWidget(btn, alignment=Qt.AlignmentFlag.AlignCenter)

        layout.addLayout(btn_row)
        layout.addStretch(1)

        # 信号留待后续接上
        self.btn_open.clicked.connect(self._on_open)
        self.btn_clone.clicked.connect(self._on_clone)
        self.btn_new.clicked.connect(self._on_new)

    # ===== 占位回调（待 M1 实装）=====
    def _on_open(self) -> None:
        from app.signals import bus
        from qfluentwidgets import InfoBar
        InfoBar.info("提示", "打开本地仓库功能将在 M1 实现", parent=self)

    def _on_clone(self) -> None:
        from app.signals import bus
        from qfluentwidgets import InfoBar
        InfoBar.info("提示", "克隆远程仓库功能将在 M1 实现", parent=self)

    def _on_new(self) -> None:
        from qfluentwidgets import InfoBar
        InfoBar.info("提示", "新建本地仓库功能将在 M1 实现", parent=self)
