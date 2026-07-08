"""Gitmm 主题 —— 基于 PyQt-Fluent-Widgets 原生主题系统。

遵循复刻指南第 10 节颜色规范。
同时设置 QPalette，确保原生 Qt 控件也跟随主题。
"""
from __future__ import annotations

from PyQt5.QtGui import QPalette, QColor
from PyQt5.QtWidgets import QWidget

from qfluentwidgets import setTheme, setThemeColor, Theme, isDarkTheme


# 深色主题色板（Win11 Fluent Dark）
_DARK_BG = "#1F1F1F"          # 窗口背景
_DARK_BASE = "#2B2B2B"        # 输入框/列表背景
_DARK_TEXT = "#FFFFFF"        # 主文字
_DARK_TEXT_DISABLED = "#808080"
_DARK_WINDOW = "#202020"      # 窗口色

# 浅色主题色板（Win11 Fluent Light）
_LIGHT_BG = "#F3F3F3"
_LIGHT_BASE = "#FFFFFF"
_LIGHT_TEXT = "#000000"
_LIGHT_TEXT_DISABLED = "#A0A0A0"
_LIGHT_WINDOW = "#F9F9F9"


def _apply_palette(app, dark: bool) -> None:
    """设置 QApplication 的 QPalette，并强制所有已存在控件刷新。"""
    pal = QPalette()

    if dark:
        pal.setColor(QPalette.Window, QColor(_DARK_WINDOW))
        pal.setColor(QPalette.WindowText, QColor(_DARK_TEXT))
        pal.setColor(QPalette.Base, QColor(_DARK_BASE))
        pal.setColor(QPalette.AlternateBase, QColor(_DARK_BG))
        pal.setColor(QPalette.Text, QColor(_DARK_TEXT))
        pal.setColor(QPalette.Button, QColor(_DARK_BG))
        pal.setColor(QPalette.ButtonText, QColor(_DARK_TEXT))
        pal.setColor(QPalette.ToolTipBase, QColor(_DARK_BASE))
        pal.setColor(QPalette.ToolTipText, QColor(_DARK_TEXT))
        pal.setColor(QPalette.Disabled, QPalette.WindowText, QColor(_DARK_TEXT_DISABLED))
        pal.setColor(QPalette.Disabled, QPalette.Text, QColor(_DARK_TEXT_DISABLED))
        pal.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(_DARK_TEXT_DISABLED))
    else:
        pal.setColor(QPalette.Window, QColor(_LIGHT_WINDOW))
        pal.setColor(QPalette.WindowText, QColor(_LIGHT_TEXT))
        pal.setColor(QPalette.Base, QColor(_LIGHT_BASE))
        pal.setColor(QPalette.AlternateBase, QColor(_LIGHT_BG))
        pal.setColor(QPalette.Text, QColor(_LIGHT_TEXT))
        pal.setColor(QPalette.Button, QColor(_LIGHT_BG))
        pal.setColor(QPalette.ButtonText, QColor(_LIGHT_TEXT))
        pal.setColor(QPalette.ToolTipBase, QColor(_LIGHT_BASE))
        pal.setColor(QPalette.ToolTipText, QColor(_LIGHT_TEXT))
        pal.setColor(QPalette.Disabled, QPalette.WindowText, QColor(_LIGHT_TEXT_DISABLED))
        pal.setColor(QPalette.Disabled, QPalette.Text, QColor(_LIGHT_TEXT_DISABLED))
        pal.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(_LIGHT_TEXT_DISABLED))

    app.setPalette(pal)

    # 强制刷新所有已存在控件的 palette（app.setPalette 不会自动触发重绘）
    for w in app.topLevelWidgets():
        _refresh_widget_palette(w, pal)


def _refresh_widget_palette(widget, pal: QPalette) -> None:
    """递归刷新控件及其子控件的 palette。"""
    widget.setPalette(pal)
    for child in widget.children():
        if isinstance(child, QWidget):
            _refresh_widget_palette(child, pal)


def apply_dark_theme(app) -> None:
    """应用深色主题 + Windows 蓝主题色。"""
    setTheme(Theme.DARK)
    setThemeColor("#0078D4")  # Windows 11 默认蓝
    _apply_palette(app, dark=True)


def apply_light_theme(app) -> None:
    """应用浅色主题。"""
    setTheme(Theme.LIGHT)
    setThemeColor("#0078D4")
    _apply_palette(app, dark=False)


def apply_auto_theme(app) -> None:
    """自动跟随系统主题。"""
    setTheme(Theme.AUTO)
    setThemeColor("#0078D4")
    _apply_palette(app, dark=isDarkTheme())


def update_theme_palette(app) -> None:
    """切换主题后调用，更新 QPalette。"""
    _apply_palette(app, dark=isDarkTheme())


# 主题色辅助函数：根据当前主题返回合适的颜色
def theme_bg() -> str:
    """卡片背景色。"""
    return "rgba(255,255,255,0.04)" if isDarkTheme() else "rgba(0,0,0,0.04)"


def theme_border() -> str:
    """边框色。"""
    return "rgba(255,255,255,0.1)" if isDarkTheme() else "rgba(0,0,0,0.1)"


def theme_secondary_text() -> str:
    """次要文字色。"""
    return "rgba(255,255,255,0.5)" if isDarkTheme() else "rgba(0,0,0,0.5)"