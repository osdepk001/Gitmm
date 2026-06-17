"""日志模块（文件 + 控制台双输出，按天滚动）。"""
from __future__ import annotations

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Optional


_LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)-30s | %(message)s"
_LOG_DATEFMT = "%Y-%m-%d %H:%M:%S"


def setup_logging(
    level: int = logging.INFO,
    log_dir: Optional[Path] = None,
    log_to_console: bool = True,
) -> Path:
    """初始化全局日志。

    返回日志目录路径，便于诊断。
    """
    if log_dir is None:
        log_dir = Path.home() / ".gitmm" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger("gitmm")
    root.setLevel(level)

    # 防止重复 handler（QApplication 多次创建场景）
    if root.handlers:
        return log_dir

    formatter = logging.Formatter(_LOG_FORMAT, datefmt=_LOG_DATEFMT)

    # 文件 handler：按天滚动，保留 7 天
    file_handler = logging.handlers.TimedRotatingFileHandler(
        log_dir / "gitmm.log",
        when="midnight",
        backupCount=7,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)
    root.addHandler(file_handler)

    # 控制台 handler（开发时看日志用；PyInstaller --windowed 模式下不可见）
    if log_to_console:
        console = logging.StreamHandler(sys.stderr)
        console.setFormatter(formatter)
        console.setLevel(level)
        root.addHandler(console)

    return log_dir


def get_logger(name: str) -> logging.Logger:
    """拿一个命名 logger。"""
    return logging.getLogger(f"gitmm.{name}")
