"""全局 Qt 信号总线。

跨页面 / 跨线程通信用，避免对象之间的硬引用耦合。
"""
from __future__ import annotations

from PyQt5.QtCore import QObject, pyqtSignal


class SignalBus(QObject):
    """单例信号总线。"""

    # ===== 仓库相关 =====
    repo_opened = Signal(str)          # 路径
    repo_closed = Signal(str)          # 路径
    repo_state_changed = Signal(str)   # 路径（status 改变时）

    # ===== 平台账号 =====
    account_added = Signal(str, str)        # (platform, account)
    account_removed = Signal(str, str)      # (platform, account)
    account_changed = Signal(str, str)      # (platform, account)

    # ===== 平台操作 =====
    platform_repo_created = Signal(str, str)  # (platform, repo_full_name)
    platform_repos_refreshed = Signal(str)    # platform

    # ===== UI 提示 =====
    toast_requested = Signal(str, str)    # (level, message)  level=info/success/warning/error
    progress_started = Signal(str)        # 任务名
    progress_finished = Signal(str, bool) # 任务名, 成功?


# 全局唯一实例
bus = SignalBus()
