"""关于页 —— Win11 Fluent 风格。"""
from __future__ import annotations

import webbrowser
from threading import Thread

from PyQt5.QtCore import Qt, pyqtSignal, QObject
from PyQt5.QtWidgets import (
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
)

from qfluentwidgets import (
    BodyLabel,
    CardWidget,
    IndeterminateProgressBar,
    InfoBar,
    InfoBarPosition,
    PrimaryPushButton,
    PushButton,
    SingleDirectionScrollArea,
    StrongBodyLabel,
    TitleLabel,
)

from app import __version__


class _MenuSignals(QObject):
    loaded = pyqtSignal(list)  # List[MenuItem]
    failed = pyqtSignal(str)


class _UpdateSignals(QObject):
    found = pyqtSignal(object)   # UpdateInfo
    none = pyqtSignal()          # 无更新
    failed = pyqtSignal(str)     # 检查失败


class AboutPage(SingleDirectionScrollArea):
    """关于页。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("aboutPage")
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self._menu_signals = _MenuSignals()
        self._menu_signals.loaded.connect(self._on_menus_loaded)
        self._menu_signals.failed.connect(self._on_menus_failed)

        self._update_signals = _UpdateSignals()
        self._update_signals.found.connect(self._on_update_found)
        self._update_signals.none.connect(self._on_update_none)
        self._update_signals.failed.connect(self._on_update_failed)

        container = QWidget(self)
        self.setWidget(container)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(14)

        # 标题行 + 检查更新按钮
        title_row = QHBoxLayout()
        title_row.setSpacing(12)
        title_row.addWidget(TitleLabel("关于 Gitmm", container))
        title_row.addStretch(1)
        self._update_btn = PrimaryPushButton("检查更新", container)
        self._update_btn.setFixedHeight(33)
        self._update_btn.clicked.connect(self._on_check_update)
        title_row.addWidget(self._update_btn)
        layout.addLayout(title_row)

        # 信息卡
        layout.addWidget(self._card_info(container))

        # 更多选项卡（后台动态菜单，无内容时隐藏）
        self._more_card = self._card_more(container)
        self._more_card.setVisible(False)  # 默认隐藏，有菜单时才显示
        layout.addWidget(self._more_card)

        layout.addStretch(1)

        # 启动后异步加载菜单
        self._load_menus_async()

    # ------------------------------------------------------------------
    #  信息卡
    # ------------------------------------------------------------------
    def _card_info(self, parent: QWidget) -> CardWidget:
        card = CardWidget(parent)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(18, 14, 18, 14)
        cl.setSpacing(10)

        cl.addWidget(StrongBodyLabel("信息", card))

        rows = [
            ("作者", "osdepk"),
            ("邮箱", "osdepk@outlook.com"),
            ("平台", "Windows 10 / 11 (x64)"),
        ]
        for k, v in rows:
            cl.addWidget(BodyLabel(f"{k}：{v}", card))
        return card

    # ------------------------------------------------------------------
    #  更多选项卡（后台动态菜单）
    # ------------------------------------------------------------------
    def _card_more(self, parent: QWidget) -> CardWidget:
        card = CardWidget(parent)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(18, 14, 18, 14)
        cl.setSpacing(10)

        # 标题
        cl.addWidget(StrongBodyLabel("更多", card))

        # 加载进度条
        self._menu_progress = IndeterminateProgressBar(card)
        self._menu_progress.setVisible(False)
        cl.addWidget(self._menu_progress)

        # 菜单容器
        self._menu_container = QWidget(card)
        self._menu_layout = QVBoxLayout(self._menu_container)
        self._menu_layout.setContentsMargins(0, 0, 0, 0)
        self._menu_layout.setSpacing(6)
        self._menu_items = []  # 缓存菜单项，供主题切换时重新渲染
        cl.addWidget(self._menu_container)

        return card

    # ------------------------------------------------------------------
    #  异步加载菜单
    # ------------------------------------------------------------------
    def _load_menus_async(self) -> None:
        """异步从后台拉取动态菜单。"""
        self._menu_progress.setVisible(True)

        def worker():
            try:
                from core.backend.menu_service import fetch_menus
                items = fetch_menus()
                self._menu_signals.loaded.emit(items)
            except Exception as e:
                self._menu_signals.failed.emit(str(e))

        Thread(target=worker, daemon=True).start()

    def _on_menus_loaded(self, items: list) -> None:
        """菜单加载完成。"""
        self._menu_progress.setVisible(False)
        self._menu_items = items
        self._render_menus(items)

    def _render_menus(self, items: list) -> None:
        """渲染菜单项到更多卡片。"""
        # 清空旧菜单
        while self._menu_layout.count():
            child = self._menu_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        # 无菜单项时隐藏整个卡片
        if not items:
            self._more_card.setVisible(False)
            return

        # 有菜单项时显示卡片并渲染
        self._more_card.setVisible(True)
        for item in items:
            self._menu_layout.addWidget(self._create_menu_widget(item, depth=0))

    def _on_menus_failed(self, reason: str) -> None:
        self._menu_progress.setVisible(False)
        self._more_card.setVisible(False)
        # 静默失败，不弹窗打扰用户

    def _create_menu_widget(self, item, depth: int = 0) -> QWidget:
        """递归创建菜单项控件 —— 蓝色文字，点击打开链接。"""
        from qfluentwidgets import isDarkTheme
        w = QWidget(self._menu_container)
        lay = QHBoxLayout(w)
        lay.setContentsMargins(depth * 20, 6, 0, 6)
        lay.setSpacing(8)

        title = item.title or "未命名"
        if item.url:
            # 有链接：蓝色可点击文字（深色/浅色模式自适应）
            link = BodyLabel(title, w)
            link.setCursor(Qt.PointingHandCursor)
            # 深色模式用亮蓝，浅色模式用深蓝
            blue_color = "#4FC3F7" if isDarkTheme() else "#0078D4"
            link.setStyleSheet(
                f"color: {blue_color}; text-decoration: underline;"
                "border: none; background: transparent;"
            )
            link.mousePressEvent = lambda e, u=item.url: self._open_url(u)
            lay.addWidget(link)
        else:
            # 无链接：普通文字
            lay.addWidget(BodyLabel(title, w))

        lay.addStretch(1)

        # 递归渲染子菜单
        for child in (item.children or []):
            lay.addWidget(self._create_menu_widget(child, depth + 1))

        return w

    def _open_url(self, url: str) -> None:
        """在系统默认浏览器打开链接。"""
        if not url:
            return
        if not (url.startswith("http://") or url.startswith("https://")):
            url = "https://" + url
        webbrowser.open(url)

    # ------------------------------------------------------------------
    #  检查更新
    # ------------------------------------------------------------------
    def _on_check_update(self) -> None:
        """点击检查更新。"""
        self._update_btn.setEnabled(False)
        self._update_btn.setText("检查中…")

        def worker():
            try:
                from core.backend.update_service import check_update
                info = check_update(__version__)
                if info:
                    self._update_signals.found.emit(info)
                else:
                    self._update_signals.none.emit()
            except Exception as e:
                self._update_signals.failed.emit(str(e))

        Thread(target=worker, daemon=True).start()

    def _on_update_found(self, info) -> None:
        """发现新版本。"""
        self._update_btn.setEnabled(True)
        self._update_btn.setText("检查更新")
        from qfluentwidgets import MessageBox
        box = MessageBox(
            "发现新版本",
            f"最新版本：v{info.version}\n当前版本：v{__version__}\n\n"
            f"更新说明：\n{info.changelog or '（无）'}",
            self.window(),
        )
        box.yesButton.setText("前往下载")
        box.cancelButton.setText("稍后再说")
        if info.force_update:
            # 强制更新：隐藏取消按钮
            box.cancelButton.hide()
        if box.exec():
            if info.download_url:
                self._open_url(info.download_url)

    def _on_update_none(self) -> None:
        """已是最新版本。"""
        self._update_btn.setEnabled(True)
        self._update_btn.setText("检查更新")
        InfoBar.success("已是最新", f"当前版本 v{__version__} 已是最新",
                        parent=self.window(), position=InfoBarPosition.TOP,
                        duration=3000)

    def _on_update_failed(self, reason: str) -> None:
        """检查更新失败。"""
        self._update_btn.setEnabled(True)
        self._update_btn.setText("检查更新")
        InfoBar.warning("检查失败", "无法连接更新服务器，请稍后重试",
                        parent=self.window(), position=InfoBarPosition.TOP,
                        duration=4000)

    def refresh_theme(self) -> None:
        """主题切换后重新渲染菜单项，确保蓝色文字适配当前主题。"""
        if self._menu_items:
            self._render_menus(self._menu_items)
