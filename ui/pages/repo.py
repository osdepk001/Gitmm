"""仓库页 —— Win11 Fluent 风格。

功能：
1. 启动时自动检测 GitHub / Gitee 连通性，超时 2 秒显示“网络超时”
2. 连接仓库后只建立关联，点击拉取才克隆/拉取远程文件
3. 连接成功后显示本地目录信息
4. 三个浏览选项合并为一个文件显示区，点击切换显示内容
5. 浅色/深色主题自适应
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtWidgets import (
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QStackedWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from qfluentwidgets import (
    BodyLabel,
    CaptionLabel,
    CardWidget,
    FluentIcon,
    IndeterminateProgressRing,
    InfoBar,
    InfoBarPosition,
    isDarkTheme,
    LineEdit,
    MessageBox,
    Pivot,
    PrimaryPushButton,
    PushButton,
    SingleDirectionScrollArea,
    StrongBodyLabel,
    TextEdit,
    TitleLabel,
    ToolButton,
)


# ===== QListWidget 样式（深色/浅色自适应） =====
def _tree_qss() -> str:
    if isDarkTheme():
        return """
            QTreeWidget {
                background-color: rgba(255,255,255,0.04);
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 6px; padding: 4px; outline: none;
                color: #ffffff; font-size: 13px;
            }
            QTreeWidget::item { padding: 5px 8px; border-radius: 4px; }
            QTreeWidget::item:hover { background-color: rgba(255,255,255,0.06); }
            QTreeWidget::item:selected { background-color: rgba(0,120,212,0.2); }
            QTreeWidget::branch { background: transparent; }
        """
    return """
        QTreeWidget {
            background-color: rgba(0,0,0,0.03);
            border: 1px solid rgba(0,0,0,0.08);
            border-radius: 6px; padding: 4px; outline: none;
            color: #000000; font-size: 13px;
        }
        QTreeWidget::item { padding: 5px 8px; border-radius: 4px; }
        QTreeWidget::item:hover { background-color: rgba(0,0,0,0.05); }
        QTreeWidget::item:selected { background-color: rgba(0,120,212,0.15); }
        QTreeWidget::branch { background: transparent; }
    """


def _separator_qss() -> str:
    """分割线颜色自适应。"""
    c = "rgba(255,255,255,0.08)" if isDarkTheme() else "rgba(0,0,0,0.08)"
    return f"color: {c}; max-width: 1px;"





# ===== 连通性检测线程 =====
_HOSTS = {
    "github": "https://github.com",
    "gitee": "https://gitee.com",
    "cli": "",
}


class _PingWorker(QThread):
    """后台线程：检测与目标域名的连通性（超时 2 秒）。"""
    ok = pyqtSignal(str, int)    # platform, latency_ms
    fail = pyqtSignal(str, str)  # platform, reason

    def __init__(self, platform: str, parent=None) -> None:
        super().__init__(parent)
        self._platform = platform
        self._host = _HOSTS.get(platform, "")

    def run(self) -> None:
        import socket
        import time
        import urllib.request
        import ssl

        if not self._host:
            self.fail.emit(self._platform, "无目标")
            return

        host = self._host.replace("https://", "").replace("http://", "").rstrip("/")
        port = 443

        try:
            t0 = time.perf_counter()
            sock = socket.create_connection((host, port), timeout=2)
            sock.close()
            tcp_ms = int((time.perf_counter() - t0) * 1000)
        except socket.timeout:
            self.fail.emit(self._platform, "网络超时")
            return
        except Exception as e:
            self.fail.emit(self._platform, f"TCP 失败：{e}")
            return

        try:
            ctx = ssl.create_default_context()
            req = urllib.request.Request(
                f"https://{host}", headers={"User-Agent": "gitmm"}
            )
            t1 = time.perf_counter()
            with urllib.request.urlopen(req, timeout=2, context=ctx) as resp:
                resp.read(64)
            total_ms = int((time.perf_counter() - t1) * 1000) + tcp_ms
            self.ok.emit(self._platform, total_ms)
        except urllib.error.URLError as e:
            reason = str(e.reason) if hasattr(e, "reason") else str(e)
            if "timeout" in reason.lower() or isinstance(e.reason, socket.timeout):
                self.fail.emit(self._platform, "网络超时")
            else:
                self.fail.emit(self._platform, f"HTTPS 失败：{reason}")
        except socket.timeout:
            self.fail.emit(self._platform, "网络超时")
        except Exception as e:
            self.fail.emit(self._platform, f"HTTPS 失败：{e}")


# ===== 远程文件浏览线程 =====
class _LsRemoteWorker(QThread):
    """后台线程：获取远程仓库文件列表（含类型）。"""
    done = pyqtSignal(list)  # [(path, kind), ...]  kind: file/folder
    fail = pyqtSignal(str)
    branch_used = pyqtSignal(str)  # 实际使用的远程分支名

    def __init__(self, repo_path: Path, remote_url: str, parent=None) -> None:
        super().__init__(parent)
        self._repo_path = repo_path
        self._remote_url = remote_url
        print(f"[DEBUG] _LsRemoteWorker created: repo={repo_path}")

    def __del__(self) -> None:
        print(f"[DEBUG] _LsRemoteWorker __del__: worker being garbage collected")

    def run(self) -> None:
        print(f"[DEBUG] _LsRemoteWorker.run() STARTED")
        try:
            from core.git_engine.command import GitCommand
            git = GitCommand(self._repo_path)

            # 记录原始 remote URL，操作完成后恢复，避免令牌残留在 .git/config
            original_url = ""
            if self._remote_url:
                r_orig = git.run(["remote", "get-url", "origin"], check=False)
                if r_orig.ok:
                    original_url = r_orig.stdout.strip()
                else:
                    git.run(["remote", "add", "origin", self._remote_url], check=False)
                if self._remote_url != original_url:
                    git.run(["remote", "set-url", "origin", self._remote_url], check=False)

            try:
                entries = []

                # 优先尝试本地 HEAD（已拉取过）
                r = git.run(
                    ["ls-tree", "-r", "HEAD"],
                    check=False, timeout=30,
                )
                print(f"[DEBUG] _LsRemoteWorker: ls-tree HEAD ok={r.ok}")
                branch_used_name = ""
                if r.ok:
                    entries = self._parse_ls_tree(r.stdout)
                    if entries:
                        # 本地有文件：获取当前分支名
                        br = git.run(["rev-parse", "--abbrev-ref", "HEAD"], check=False, timeout=10)
                        branch_used_name = br.stdout.strip() if br.ok else ""
                if not entries:
                    # 本地 HEAD 无内容：先 fetch 所有远程分支
                    print(f"[DEBUG] _LsRemoteWorker: local HEAD empty, fetching origin...")
                    fetch_r = git.run(
                        ["fetch", "origin"],
                        check=False, timeout=120,
                    )
                    print(f"[DEBUG] _LsRemoteWorker: fetch ok={fetch_r.ok}")
                    if not fetch_r.ok:
                        self.fail.emit(
                            fetch_r.stderr.strip() or "无法获取远程仓库数据，请检查仓库地址和令牌"
                        )
                        return

                    # 从 git branch -r 获取远程分支列表
                    branch_r = git.run(
                        ["branch", "-r"],
                        check=False, timeout=30,
                    )
                    print(f"[DEBUG] _LsRemoteWorker: branch -r ok={branch_r.ok}, stdout={branch_r.stdout[:500]}")
                    if not branch_r.ok:
                        self.fail.emit(
                            branch_r.stderr.strip() or "无法获取远程分支列表"
                        )
                        return

                    # 逐个尝试远程分支的 ls-tree
                    remote_branches = []
                    for line in branch_r.stdout.splitlines():
                        stripped = line.strip()
                        if stripped and "->" not in stripped:
                            remote_branches.append(stripped)
                    print(f"[DEBUG] _LsRemoteWorker: remote branches={remote_branches}")

                    ls_tree_r = None
                    for branch in remote_branches:
                        print(f"[DEBUG] _LsRemoteWorker: trying ls-tree {branch}")
                        ls_tree_r = git.run(
                            ["ls-tree", "-r", branch],
                            check=False, timeout=60,
                        )
                        print(f"[DEBUG] _LsRemoteWorker: ls-tree {branch} ok={ls_tree_r.ok}")
                        if ls_tree_r.ok:
                            branch_used_name = branch
                            break

                    if ls_tree_r is None or not ls_tree_r.ok:
                        self.fail.emit(
                            (ls_tree_r.stderr.strip() if ls_tree_r else "")
                            or "无法解析远程文件树，请确认远程仓库有文件"
                        )
                        return

                    entries = self._parse_ls_tree(ls_tree_r.stdout)

                if branch_used_name:
                    self.branch_used.emit(branch_used_name)
                self.done.emit(entries)
            finally:
                # 恢复原始 remote URL，清除令牌
                if self._remote_url and original_url and self._remote_url != original_url:
                    git.run(["remote", "set-url", "origin", original_url], check=False)
        except Exception as e:
            self.fail.emit(str(e))

    def _parse_ls_tree(self, stdout: str) -> list[tuple[str, str]]:
        """解析 git ls-tree 输出：返回 [(path, kind), ...]。"""
        entries = []
        for line in stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            parts = line.split(maxsplit=3)
            if len(parts) < 4:
                continue
            obj_type = parts[1]  # blob / tree
            path = parts[3]
            kind = "folder" if obj_type == "tree" else "file"
            entries.append((path, kind))
        return entries


class _GitWorker(QThread):
    """后台执行 git 命令序列，避免阻塞 UI。"""
    done = pyqtSignal(bool, str)  # ok, message

    def __init__(self, repo_path: Path, commands: list, parent=None,
                 remote_url: str = "") -> None:
        super().__init__(parent)
        self._repo_path = repo_path
        self._commands = commands  # [[args...], ...]
        self._remote_url = remote_url

    def run(self) -> None:
        try:
            from core.git_engine.command import GitCommand
            git = GitCommand(self._repo_path)
            # 记录原始 remote URL，操作完成后恢复，避免令牌残留在 .git/config
            original_url = ""
            if self._remote_url:
                r_orig = git.run(["remote", "get-url", "origin"], check=False)
                if r_orig.ok:
                    original_url = r_orig.stdout.strip()
                else:
                    git.run(["remote", "add", "origin", self._remote_url], check=False)
                if self._remote_url != original_url:
                    git.run(["remote", "set-url", "origin", self._remote_url],
                            check=False)
            try:
                last_msg = ""
                for args in self._commands:
                    timeout = 300 if args and args[0] == "push" else 120
                    print(f"[DEBUG] _GitWorker: running git {' '.join(args)}")
                    r = git.run(args, check=False, timeout=timeout)
                    print(f"[DEBUG] _GitWorker: ok={r.ok}, stdout={r.stdout.strip()[:100]}, stderr={r.stderr.strip()[:100]}")
                    if not r.ok:
                        self.done.emit(False, (r.stderr.strip() or "未知错误")[:300])
                        return
                    last_msg = r.stdout.strip()
                self.done.emit(True, last_msg or "完成")
            finally:
                # 恢复原始 remote URL，清除令牌
                if self._remote_url and original_url and self._remote_url != original_url:
                    git.run(["remote", "set-url", "origin", original_url],
                            check=False)
        except Exception as e:
            self.done.emit(False, str(e))


class _PullSelectedWorker(QThread):
    """后台线程：从远程仓库拉取选中文件到本地。"""
    done = pyqtSignal(bool, str)  # ok, message

    def __init__(self, repo_path: Path, remote_url: str,
                 paths: list[tuple[str, str]], branch: str = "",
                 parent=None) -> None:
        super().__init__(parent)
        self._repo_path = repo_path
        self._remote_url = remote_url
        self._paths = paths  # [(path, kind), ...]
        self._branch = branch  # 指定分支名，为空则自动检测

    def run(self) -> None:
        try:
            from core.git_engine.command import GitCommand
            git = GitCommand(self._repo_path)

            # 记录原始 remote URL，操作完成后恢复
            original_url = ""
            r_orig = git.run(["remote", "get-url", "origin"], check=False)
            if r_orig.ok:
                original_url = r_orig.stdout.strip()
            else:
                git.run(["remote", "add", "origin", self._remote_url], check=False)
            if self._remote_url != original_url:
                git.run(["remote", "set-url", "origin", self._remote_url], check=False)

            try:
                # 先 fetch 最新
                fetch_r = git.run(["fetch", "origin"], check=False, timeout=120)
                if not fetch_r.ok:
                    self.done.emit(False, (fetch_r.stderr.strip() or "fetch 失败")[:300])
                    return

                # 使用指定分支，或自动检测远程默认分支
                branch = self._branch or self._detect_default_branch(git)
                print(f"[DEBUG] _PullSelectedWorker: branch={branch}")

                # 逐个 checkout
                success_count = 0
                fail_msgs = []
                for path, kind in self._paths:
                    r = git.run(
                        ["checkout", "-f", f"origin/{branch}", "--", path],
                        check=False, timeout=60,
                    )
                    if r.ok:
                        success_count += 1
                    else:
                        err = (r.stderr.strip() or "失败")[:80]
                        fail_msgs.append(f"{path}: {err}")
                        print(f"[DEBUG] _PullSelectedWorker: checkout failed for {path}: {err}")

                if success_count:
                    msg = f"已拉取 {success_count} 项"
                    if fail_msgs:
                        msg += f"，{len(fail_msgs)} 项失败"
                    self.done.emit(True, msg)
                else:
                    self.done.emit(False, "\n".join(fail_msgs)[:300])
            finally:
                if original_url and self._remote_url != original_url:
                    git.run(["remote", "set-url", "origin", original_url],
                            check=False)
        except Exception as e:
            self.done.emit(False, str(e))

    def _detect_default_branch(self, git) -> str:
        """检测远程默认分支，返回分支名（如 'main' 或 'master'）。"""
        # 方法 1：ls-remote --symref（最可靠）
        symref_r = git.run(["ls-remote", "--symref", "origin", "HEAD"],
                           check=False, timeout=60)
        if symref_r.ok:
            for line in symref_r.stdout.splitlines():
                line = line.strip()
                if line.startswith("ref: refs/heads/"):
                    branch = line.split("refs/heads/", 1)[1].split()[0].rstrip()
                    return branch

        # 方法 2：从 branch -r 中查找 HEAD 别名
        br_r = git.run(["branch", "-r"], check=False, timeout=30)
        if br_r.ok:
            for line in br_r.stdout.splitlines():
                line = line.strip()
                if "->" in line:
                    # 格式: origin/HEAD -> origin/main
                    parts = line.split("->")
                    if len(parts) >= 2:
                        branch = parts[1].strip().replace("origin/", "")
                        return branch

        # 方法 3：从 fetch 后获取的远程分支列表中找匹配
        if br_r.ok:
            remotes = []
            for line in br_r.stdout.splitlines():
                stripped = line.strip()
                if stripped and "->" not in stripped:
                    name = stripped.replace("origin/", "")
                    if name in ("main", "master"):
                        return name
                    remotes.append(name)
            if remotes:
                return remotes[0]

        return "main"


# ===== 平台面板 =====
class _PullWorker(QThread):
    """后台执行 git pull 操作，避免阻塞 UI。"""

    done = pyqtSignal(bool, str)  # ok, message

    def __init__(self, repo_path: Path, remote_url: str, parent=None) -> None:
        super().__init__(parent)
        self._repo_path = repo_path
        self._remote_url = remote_url
        print(f"[DEBUG] _PullWorker created: repo={repo_path}, url={remote_url[:50]}...")

    def __del__(self) -> None:
        print(f"[DEBUG] _PullWorker __del__: worker being garbage collected")

    def run(self) -> None:
        print(f"[DEBUG] _PullWorker.run() STARTED")
        try:
            from core.git_engine.command import GitCommand
            git = GitCommand(self._repo_path)

            # 记录原始 remote URL，操作完成后恢复
            original_url = ""
            if self._remote_url:
                r_orig = git.run(["remote", "get-url", "origin"], check=False)
                if r_orig.ok:
                    original_url = r_orig.stdout.strip()
                else:
                    git.run(["remote", "add", "origin", self._remote_url], check=False)
                if self._remote_url != original_url:
                    git.run(["remote", "set-url", "origin", self._remote_url], check=False)

            try:
                # 判断本地是否已有有效提交历史（HEAD 存在且树非空）
                has_commit_r = git.run(["rev-parse", "HEAD"], check=False)
                has_files = False
                if has_commit_r.ok:
                    ls_r = git.run(["ls-tree", "HEAD"], check=False)
                    has_files = ls_r.ok and bool(ls_r.stdout.strip())
                print(f"[DEBUG] _PullWorker: has_commit={has_commit_r.ok}, has_files={has_files}")

                if has_commit_r.ok and has_files:
                    # 有提交历史：pull
                    current_branch = git.current_branch() or "main"
                    print(f"[DEBUG] _PullWorker: pulling origin/{current_branch}")
                    r = git.run(["pull", "origin", current_branch], timeout=300, check=False)
                else:
                    # 空仓库：先 fetch，再获取远程分支并 checkout
                    print(f"[DEBUG] _PullWorker: fetching origin...")
                    fetch_r = git.run(["fetch", "origin"], timeout=300, check=False)
                    print(f"[DEBUG] _PullWorker: fetch ok={fetch_r.ok}")
                    if not fetch_r.ok:
                        self.done.emit(False, (fetch_r.stderr.strip() or "fetch 失败")[:300])
                        return

                    # 从 git branch -r 获取远程分支名
                    branch_r = git.run(["branch", "-r"], check=False, timeout=30)
                    print(f"[DEBUG] _PullWorker: branch -r ok={branch_r.ok}, stdout={branch_r.stdout[:300]}")
                    remote_branch = None
                    if branch_r.ok:
                        for line in branch_r.stdout.splitlines():
                            stripped = line.strip()
                            if stripped and "->" not in stripped:
                                remote_branch = stripped
                                break
                    if not remote_branch:
                        self.done.emit(False, "无法获取远程分支列表")
                        return

                    # 提取短分支名: origin/master -> master
                    short_branch = remote_branch
                    if "/" in remote_branch:
                        short_branch = remote_branch.split("/", 1)[1]
                    print(f"[DEBUG] _PullWorker: checkout -f -B {short_branch} {remote_branch}")
                    r = git.run(
                        ["checkout", "-f", "-B", short_branch, remote_branch],
                        timeout=60, check=False,
                    )

                print(f"[DEBUG] _PullWorker: result ok={r.ok}, stdout={r.stdout[:80]}, stderr={r.stderr[:80]}")
                if r.ok:
                    self.done.emit(True, (r.stdout.strip() or "完成")[:120])
                else:
                    self.done.emit(False, (r.stderr.strip() or "未知错误")[:300])
            finally:
                # 恢复原始 remote URL，清除令牌
                if self._remote_url and original_url and self._remote_url != original_url:
                    git.run(["remote", "set-url", "origin", original_url], check=False)
        except Exception as e:
            self.done.emit(False, str(e))


class _PlatformPanel(QWidget):
    """单个平台（GitHub / Gitee / CLI）面板。"""

    def __init__(self, platform: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._platform = platform
        self._repo_path: Optional[Path] = None
        self._project_dir: Optional[Path] = None
        self._ls_remote_worker: Optional[_LsRemoteWorker] = None
        self._last_remote_branch: Optional[str] = None  # 远程文件浏览使用的分支名
        self._build_ui()

    def set_project_dir(self, path: Optional[Path]) -> None:
        self._project_dir = path

    # ------------------------------------------------------------------
    #  UI 构建
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(12)

        root.addWidget(self._card_committer_token())
        root.addWidget(self._card_repo_url())

        # 连接/断开按钮行
        conn_row = QHBoxLayout()
        conn_row.setSpacing(10)
        self._connect_btn = PrimaryPushButton(FluentIcon.LINK, "连接仓库", self)
        self._connect_btn.setFixedHeight(40)
        self._connect_btn.clicked.connect(self._on_connect)
        conn_row.addWidget(self._connect_btn, stretch=3)

        self._disconnect_btn = PushButton(FluentIcon.CANCEL_MEDIUM, "断开仓库连接", self)
        self._disconnect_btn.setFixedHeight(40)
        self._disconnect_btn.setEnabled(False)
        self._disconnect_btn.clicked.connect(self._on_disconnect)
        conn_row.addWidget(self._disconnect_btn, stretch=1)
        root.addLayout(conn_row)

        # 本地目录信息（连接成功后显示）
        self._local_dir_card = self._card_local_dir()
        self._local_dir_card.setVisible(False)
        root.addWidget(self._local_dir_card)

        # 拉取 / 推送
        root.addWidget(self._card_pull_push())

        # 三个浏览选项（切换下方文件显示区）
        root.addWidget(self._card_browse_tabs())

        # 文件显示区
        root.addWidget(self._card_file_display(), stretch=1)

        root.addStretch(1)
        self._load_committer()

    # ---------- 卡片 ----------

    def _card_committer_token(self) -> CardWidget:
        """提交者信息 + 令牌 在同一排（令牌在提交者后面）。"""
        c = CardWidget()
        lay = QVBoxLayout(c)
        lay.setContentsMargins(12, 8, 12, 10)
        lay.setSpacing(10)

        top = QHBoxLayout()
        top.setSpacing(10)

        # 提交者信息
        committer_lay = QVBoxLayout()
        committer_lay.setSpacing(4)
        committer_lay.addWidget(StrongBodyLabel("提交者信息", c))
        row = QHBoxLayout()
        row.setSpacing(8)
        self._name_edit = LineEdit(c)
        self._name_edit.setPlaceholderText("用户名")
        self._name_edit.setMinimumWidth(200)
        self._name_edit.setMaximumWidth(260)
        self._name_edit.editingFinished.connect(self._save_committer)
        row.addWidget(self._name_edit)
        self._email_edit = LineEdit(c)
        self._email_edit.setPlaceholderText("邮箱")
        self._email_edit.setMinimumWidth(260)
        self._email_edit.setMaximumWidth(340)
        self._email_edit.editingFinished.connect(self._save_committer)
        row.addWidget(self._email_edit)
        committer_lay.addLayout(row)
        top.addLayout(committer_lay, stretch=3)

        # 令牌（放在提交者后面）
        token_lay = QVBoxLayout()
        token_lay.setSpacing(4)
        title = "令牌（推送必需）" if self._platform != "cli" else "令牌"
        token_lay.addWidget(StrongBodyLabel(title, c))
        self._token_edit = LineEdit(c)
        self._token_edit.setEchoMode(self._token_edit.Password)
        if self._platform == "cli":
            self._token_edit.setPlaceholderText("本地仓库无需令牌")
            self._token_edit.setEnabled(False)
        else:
            platform_display = "GitHub" if self._platform == "github" else "Gitee"
            self._token_edit.setPlaceholderText(
                f"{platform_display} 个人访问令牌"
            )
        self._token_edit.editingFinished.connect(self._save_token)
        token_lay.addWidget(self._token_edit)
        top.addLayout(token_lay, stretch=3)

        lay.addLayout(top)
        return c

    def _card_repo_url(self) -> CardWidget:
        c = CardWidget()
        lay = QVBoxLayout(c)
        lay.setContentsMargins(12, 8, 12, 10)
        lay.setSpacing(8)
        lay.addWidget(StrongBodyLabel("仓库地址", c))
        self._url_edit = LineEdit(c)
        if self._platform == "cli":
            self._url_edit.setPlaceholderText("本地仓库目录路径")
        else:
            platform_host = "github.com" if self._platform == "github" else "gitee.com"
            self._url_edit.setPlaceholderText(
                f"https://{platform_host}/owner/repo.git"
            )
        self._url_edit.editingFinished.connect(self._on_url_edited)
        lay.addWidget(self._url_edit)
        return c

    def _on_url_edited(self) -> None:
        """仓库地址编辑完成，自动保存（支持清空）。"""
        url = self._url_edit.text().strip()
        self._save_repo_url(self._platform, url)

    def _card_local_dir(self) -> CardWidget:
        """连接成功后显示的本地目录信息卡。"""
        c = CardWidget()
        lay = QVBoxLayout(c)
        lay.setContentsMargins(12, 8, 12, 10)
        lay.setSpacing(6)
        lay.addWidget(StrongBodyLabel("本地目录", c))
        self._local_dir_label = CaptionLabel("（未连接）", c)
        self._local_dir_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self._local_dir_label.setWordWrap(True)
        lay.addWidget(self._local_dir_label)
        return c

    def _card_pull_push(self) -> CardWidget:
        c = CardWidget()
        lay = QHBoxLayout(c)
        lay.setContentsMargins(12, 8, 12, 10)
        lay.setSpacing(10)

        self._pull_btn = PushButton(FluentIcon.DOWNLOAD, "拉取", c)
        self._pull_btn.setFixedHeight(34)
        self._pull_btn.setEnabled(False)
        self._pull_btn.clicked.connect(self._on_pull)
        lay.addWidget(self._pull_btn)

        self._push_btn = PrimaryPushButton(FluentIcon.UP, "推送全部", c)
        self._push_btn.setFixedHeight(34)
        self._push_btn.setEnabled(False)
        self._push_btn.clicked.connect(self._on_push)
        lay.addWidget(self._push_btn)
        return c

    def _card_browse_tabs(self) -> CardWidget:
        """三个浏览选项：远程仓库 / 项目目录 / 修改文件。"""
        c = CardWidget()
        lay = QHBoxLayout(c)
        lay.setContentsMargins(12, 8, 12, 10)
        lay.setSpacing(10)

        self._tab_remote_btn = PushButton(FluentIcon.GLOBE, "浏览远程仓库", c)
        self._tab_remote_btn.setFixedHeight(34)
        self._tab_remote_btn.setCheckable(True)
        self._tab_remote_btn.setEnabled(False)
        self._tab_remote_btn.clicked.connect(self._on_tab_remote)
        lay.addWidget(self._tab_remote_btn)

        self._tab_local_btn = PushButton(FluentIcon.FOLDER, "浏览项目目录", c)
        self._tab_local_btn.setFixedHeight(34)
        self._tab_local_btn.setCheckable(True)
        self._tab_local_btn.setEnabled(False)
        self._tab_local_btn.clicked.connect(self._on_tab_local)
        lay.addWidget(self._tab_local_btn)

        self._tab_modified_btn = PushButton(FluentIcon.EDIT, "浏览修改文件", c)
        self._tab_modified_btn.setFixedHeight(34)
        self._tab_modified_btn.setCheckable(True)
        self._tab_modified_btn.setEnabled(False)
        self._tab_modified_btn.clicked.connect(self._on_tab_modified)
        lay.addWidget(self._tab_modified_btn)

        return c

    def _card_file_display(self) -> CardWidget:
        """文件显示区：根据选中的浏览选项显示对应列表。"""
        c = CardWidget()
        lay = QVBoxLayout(c)
        lay.setContentsMargins(12, 8, 12, 10)
        lay.setSpacing(8)

        # 标题行 + 加载动画 + 刷新按钮
        header = QHBoxLayout()
        self._display_title = StrongBodyLabel("文件", c)
        header.addWidget(self._display_title)
        self._display_loading = IndeterminateProgressRing(c)
        self._display_loading.setFixedSize(20, 20)
        self._display_loading.setStrokeWidth(3)
        self._display_loading.setVisible(False)
        header.addWidget(self._display_loading)
        header.addStretch(1)
        self._display_refresh_btn = ToolButton(FluentIcon.SYNC, c)
        self._display_refresh_btn.setFixedSize(28, 28)
        self._display_refresh_btn.clicked.connect(self._refresh_current_display)
        header.addWidget(self._display_refresh_btn)
        lay.addLayout(header)

        # 使用 StackedWidget 切换三类树
        self._display_stack = QStackedWidget(c)
        self._display_stack.setMinimumHeight(200)

        self._remote_tree = QTreeWidget(c)
        self._remote_tree.setStyleSheet(_tree_qss())
        self._remote_tree.setColumnCount(2)
        self._remote_tree.setHeaderHidden(True)
        self._remote_tree.setRootIsDecorated(True)
        self._remote_tree.setSelectionMode(QTreeWidget.ExtendedSelection)
        self._remote_tree.itemExpanded.connect(self._on_remote_item_expanded)
        self._remote_tree.itemClicked.connect(self._on_tree_item_clicked)
        self._display_stack.addWidget(self._remote_tree)

        self._local_tree = QTreeWidget(c)
        self._local_tree.setStyleSheet(_tree_qss())
        self._local_tree.setColumnCount(2)
        self._local_tree.setHeaderHidden(True)
        self._local_tree.setRootIsDecorated(True)
        self._local_tree.setSelectionMode(QTreeWidget.ExtendedSelection)
        self._local_tree.itemExpanded.connect(self._on_local_item_expanded)
        self._local_tree.itemClicked.connect(self._on_tree_item_clicked)
        self._display_stack.addWidget(self._local_tree)

        self._mod_tree = QTreeWidget(c)
        self._mod_tree.setStyleSheet(_tree_qss())
        self._mod_tree.setColumnCount(2)
        self._mod_tree.setHeaderHidden(True)
        self._mod_tree.setRootIsDecorated(False)
        self._mod_tree.setSelectionMode(QTreeWidget.ExtendedSelection)
        self._mod_tree.itemClicked.connect(self._on_tree_item_clicked)
        self._display_stack.addWidget(self._mod_tree)

        # 配置列宽：第 0 列自适应，第 1 列固定给操作按钮
        for tree in (self._remote_tree, self._local_tree, self._mod_tree):
            hdr = tree.header()
            hdr.setStretchLastSection(False)
            hdr.setSectionResizeMode(0, QHeaderView.Stretch)
            hdr.setSectionResizeMode(1, QHeaderView.Fixed)
            tree.setColumnWidth(1, 60)

        lay.addWidget(self._display_stack)

        # 批量操作按钮行（根据当前 tab 显示不同按钮）
        action_row = QHBoxLayout()
        action_row.setSpacing(8)

        # 远程仓库：拉取选中 + 删除选中
        self._pull_selected_btn = PushButton(FluentIcon.DOWNLOAD, "拉取选中文件", c)
        self._pull_selected_btn.setFixedHeight(32)
        self._pull_selected_btn.setVisible(False)
        self._pull_selected_btn.clicked.connect(self._on_pull_selected)
        action_row.addWidget(self._pull_selected_btn)

        self._delete_remote_selected_btn = PushButton(FluentIcon.DELETE, "删除选中文件", c)
        self._delete_remote_selected_btn.setFixedHeight(32)
        self._delete_remote_selected_btn.setVisible(False)
        self._delete_remote_selected_btn.clicked.connect(self._on_delete_remote_selected)
        action_row.addWidget(self._delete_remote_selected_btn)

        # 本地/修改：推送选中 + 删除选中
        self._push_selected_btn = PushButton(FluentIcon.UP, "推送选中文件", c)
        self._push_selected_btn.setFixedHeight(32)
        self._push_selected_btn.setVisible(False)
        self._push_selected_btn.clicked.connect(self._on_push_selected)
        action_row.addWidget(self._push_selected_btn)

        self._delete_local_selected_btn = PushButton(FluentIcon.DELETE, "删除选中文件", c)
        self._delete_local_selected_btn.setFixedHeight(32)
        self._delete_local_selected_btn.setVisible(False)
        self._delete_local_selected_btn.clicked.connect(self._on_delete_local_selected)
        action_row.addWidget(self._delete_local_selected_btn)

        action_row.addStretch(1)
        lay.addLayout(action_row)

        return c

    # ------------------------------------------------------------------
    #  数据加载
    # ------------------------------------------------------------------
    def _load_committer(self) -> None:
        """加载提交者信息：平台面板按平台分离存储，CLI 面板使用全局配置。"""
        try:
            from app.config import load_config
            cfg = load_config()
            if self._platform != "cli":
                # 平台面板：从 platform_committers 加载
                pc = cfg.user.platform_committers.get(self._platform, {})
                if pc.get("name"):
                    self._name_edit.setText(pc["name"])
                if pc.get("email"):
                    self._email_edit.setText(pc["email"])
            else:
                # CLI 面板：使用全局配置
                if cfg.user.name:
                    self._name_edit.setText(cfg.user.name)
                if cfg.user.email:
                    self._email_edit.setText(cfg.user.email)
        except Exception:
            pass

        if self._platform != "cli":
            try:
                from core.credential.keyring_store import get_token
                t = get_token(self._platform)
                if t:
                    self._token_edit.setText(t)
            except Exception:
                pass
            # 加载该平台保存的仓库 URL
            self._url_edit.setText(self._load_repo_url(self._platform))

    @staticmethod
    def _load_repo_url(platform: str) -> str:
        """从 ~/.gitmm/repo_urls.json 读取指定平台的仓库 URL。"""
        try:
            p = Path.home() / ".gitmm" / "repo_urls.json"
            if p.exists():
                import json
                data = json.loads(p.read_text(encoding="utf-8"))
                url = data.get(platform, "")
                return url.rstrip(",;.，；。") if url else ""
        except Exception:
            pass
        return ""

    @staticmethod
    def _save_repo_url(platform: str, url: str) -> None:
        """保存指定平台的仓库 URL 到 ~/.gitmm/repo_urls.json。"""
        try:
            p = Path.home() / ".gitmm" / "repo_urls.json"
            p.parent.mkdir(parents=True, exist_ok=True)
            import json
            data = {}
            if p.exists():
                data = json.loads(p.read_text(encoding="utf-8"))
            data[platform] = url
            p.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                         encoding="utf-8")
        except Exception:
            pass

    def _save_committer(self) -> bool:
        """保存提交者信息到配置文件和 git config --global。

        平台面板按平台分离存储，CLI 面板使用全局配置。
        允许清空：用户删除后保存空值，重启不再恢复。
        """
        name = self._name_edit.text().strip()
        email = self._email_edit.text().strip()

        # 1. 保存到应用配置文件（持久化，空值也保存）
        try:
            from app.config import load_config, save_config
            cfg = load_config()
            if self._platform != "cli":
                # 平台面板：按平台分离存储
                cfg.user.platform_committers[self._platform] = {
                    "name": name, "email": email
                }
            else:
                # CLI 面板：使用全局配置
                cfg.user.name = name
                cfg.user.email = email
            save_config(cfg)
        except Exception:
            pass

        # 2. 同步到 git config --global（供 git 命令使用）
        import tempfile
        from core.git_engine.command import GitCommand
        git = GitCommand(tempfile.gettempdir())
        if name:
            git.run(["config", "--global", "user.name", name])
        else:
            git.run(["config", "--global", "--unset", "user.name"], check=False)
        if email:
            git.run(["config", "--global", "user.email", email])
        else:
            git.run(["config", "--global", "--unset", "user.email"], check=False)
        return True

    def _save_token(self) -> None:
        if self._platform == "cli":
            return
        t = self._token_edit.text().strip()
        from core.credential.keyring_store import set_token, delete_token
        if not t:
            # 令牌为空，删除已保存的令牌
            delete_token(self._platform)
            return
        set_token(self._platform, t)

    def _build_remote_url_with_token(self) -> str:
        """构造带令牌的 remote URL，避免弹密码框。

        - Gitee 要求 {username}:{token} 格式，否则会把 token 当成 username 导致认证失败
        - GitHub 只用 {token} 即可
        - username 从 URL 的 owner 路径提取（https://gitee.com/owner/repo.git -> owner）
        """
        url = self._url_edit.text().strip().rstrip(",;.，；。")
        token = self._token_edit.text().strip()
        print(f"[DEBUG] _build_remote_url_with_token: url={url[:50]}, token={'***' if token else '(empty)'}")
        if not token or "://" not in url:
            return url

        scheme, rest = url.split("://", 1)

        # 从 URL 提取 owner 作为用户名
        from urllib.parse import urlparse
        parsed = urlparse(url)
        path_parts = parsed.path.strip("/").split("/")
        owner = path_parts[0] if path_parts and path_parts[0] else ""

        if self._platform == "gitee":
            # Gitee 需要 username:token 格式
            username = owner or token
            return f"{scheme}://{username}:{token}@{rest}"
        else:
            # GitHub 只用 token 即可
            return f"{scheme}://{token}@{rest}"

    # ------------------------------------------------------------------
    #  浏览选项切换
    # ------------------------------------------------------------------
    def _set_tab_checked(self, tab: str) -> None:
        """tab: remote / local / modified"""
        self._tab_remote_btn.setChecked(tab == "remote")
        self._tab_local_btn.setChecked(tab == "local")
        self._tab_modified_btn.setChecked(tab == "modified")

        self._current_tab = tab

        if tab == "remote":
            self._display_stack.setCurrentIndex(0)
            self._display_title.setText("远程仓库文件")
            # 远程：显示拉取选中 + 删除选中
            self._pull_selected_btn.setVisible(True)
            self._delete_remote_selected_btn.setVisible(True)
            self._push_selected_btn.setVisible(False)
            self._delete_local_selected_btn.setVisible(False)
            self._refresh_remote_files()
        elif tab == "local":
            self._display_stack.setCurrentIndex(1)
            self._display_title.setText("项目目录文件")
            # 本地：显示推送选中 + 删除选中
            self._pull_selected_btn.setVisible(False)
            self._delete_remote_selected_btn.setVisible(False)
            self._push_selected_btn.setVisible(True)
            self._delete_local_selected_btn.setVisible(True)
            self._refresh_local_files()
        else:
            self._display_stack.setCurrentIndex(2)
            self._display_title.setText("已修改文件")
            # 修改：显示推送选中 + 删除选中
            self._pull_selected_btn.setVisible(False)
            self._delete_remote_selected_btn.setVisible(False)
            self._push_selected_btn.setVisible(True)
            self._delete_local_selected_btn.setVisible(True)
            self._refresh_modified_files()

    def _on_tab_remote(self) -> None:
        self._set_tab_checked("remote")

    def _on_tab_local(self) -> None:
        self._set_tab_checked("local")

    def _on_tab_modified(self) -> None:
        self._set_tab_checked("modified")

    def _refresh_current_display(self) -> None:
        if self._current_tab == "remote":
            self._refresh_remote_files()
        elif self._current_tab == "local":
            self._refresh_local_files()
        else:
            self._refresh_modified_files()

    def _set_loading(self, loading: bool) -> None:
        self._display_loading.setVisible(loading)
        self._display_refresh_btn.setEnabled(not loading)

    def _create_tree_item(
        self,
        name: str,
        kind: str,
        full_path: str,
        *,
        action_callback=None,
        action_icon=None,
        action_tip: str = "",
    ) -> QTreeWidgetItem:
        icon = "📁" if kind == "folder" else "📄"
        action_text = ""
        if action_callback is not None:
            action_text = action_tip or "操作"
        item = QTreeWidgetItem([f"{icon} {name}", action_text])
        item.setData(0, Qt.UserRole, full_path)
        item.setData(0, Qt.UserRole + 1, kind)
        item.setData(0, Qt.UserRole + 2, action_callback)
        item.setTextAlignment(1, Qt.AlignCenter)
        if kind == "folder":
            # 加一个伪子节点，展开时替换为真实内容
            placeholder = QTreeWidgetItem(["加载中…", ""])
            placeholder.setData(0, Qt.UserRole + 1, "placeholder")
            item.addChild(placeholder)
        return item

    def _on_tree_item_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """点击文件项：第 1 列触发操作（删除/推送）。"""
        if column != 1:
            return
        callback = item.data(0, Qt.UserRole + 2)
        if callback is None:
            return
        full_path = item.data(0, Qt.UserRole)
        kind = item.data(0, Qt.UserRole + 1)
        callback(full_path, kind)

    # ------------------------------------------------------------------
    #  连接仓库（仅关联，不克隆）
    # ------------------------------------------------------------------
    def _on_connect(self) -> None:
        """连接仓库：仅建立本地目录与远程仓库的关联，不自动克隆。"""
        print(f"[DEBUG] _on_connect called, platform={self._platform}")
        if not self._save_committer():
            print(f"[DEBUG] _on_connect: _save_committer failed")
            return
        self._save_token()

        url = self._url_edit.text().strip().rstrip(",;.，；。")
        if not url:
            InfoBar.warning("提示", "请输入仓库地址",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return
        if not (url.startswith("http://") or url.startswith("https://") or url.startswith("git@")):
            InfoBar.warning("提示", "请输入有效的仓库地址",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return

        # 保存该平台的仓库 URL
        self._save_repo_url(self._platform, url)

        # 提取仓库名作为子目录名
        repo_name = url.rstrip("/").rsplit("/", 1)[-1]
        if repo_name.endswith(".git"):
            repo_name = repo_name[:-4]
        if not repo_name:
            InfoBar.warning("提示", "无法从仓库地址中提取仓库名",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return

        # 必须先设定项目目录
        if not self._project_dir:
            InfoBar.warning(
                "未设定项目目录",
                "请先点击右上角“设定项目目录”选择本地目录",
                parent=self.window(), duration=4000, position=InfoBarPosition.TOP
            )
            return

        target_path = self._project_dir / repo_name

        self._repo_path = target_path

        # 如果目标路径已经是 git 仓库，直接复用
        if target_path.exists():
            try:
                from core.git_engine.command import GitCommand
                if GitCommand(target_path).is_repository():
                    InfoBar.success("连接成功", f"已复用本地仓库：{target_path}",
                                    parent=self.window(), position=InfoBarPosition.TOP)
                    self._on_connected()
                    return
            except Exception:
                pass

            # 目录存在但不是 git 仓库：询问是否清空
            has_files = any(target_path.iterdir())
            if has_files:
                box = MessageBox(
                    "目录已存在",
                    f"目标目录已存在且包含文件：\n{target_path}\n\n是否清空该目录并重新建立仓库关联？",
                    self.window()
                )
                box.yesButton.setText("清空并关联")
                box.cancelButton.setText("取消")
                if not box.exec():
                    self._repo_path = None
                    return
                import shutil
                try:
                    for item in target_path.iterdir():
                        if item.is_dir():
                            shutil.rmtree(item)
                        else:
                            item.unlink()
                except Exception as e:
                    InfoBar.error("清空失败", str(e),
                                  parent=self.window(), position=InfoBarPosition.TOP)
                    self._repo_path = None
                    return

        # 初始化空 git 仓库并关联远程 origin，不拉取
        try:
            from core.git_engine.command import GitCommand
            target_path.mkdir(parents=True, exist_ok=True)
            git = GitCommand(target_path)
            print(f"[DEBUG] _on_connect: git init at {target_path}")
            git.run(["init"], check=True)
            print(f"[DEBUG] _on_connect: git remote add origin {url}")
            git.run(["remote", "add", "origin", url], check=False)
            print(f"[DEBUG] _on_connect: connection successful")
            InfoBar.success("连接成功", f"已关联远程仓库：{target_path}\n点击“拉取”下载文件",
                            parent=self.window(), position=InfoBarPosition.TOP)
        except Exception as e:
            InfoBar.error("连接失败", str(e),
                          parent=self.window(), position=InfoBarPosition.TOP)
            self._repo_path = None
            return

        self._on_connected()

    def _on_connected(self) -> None:
        print(f"[DEBUG] _PlatformPanel._on_connected called, repo_path={self._repo_path}")
        if not self._repo_path:
            print(f"[DEBUG] _on_connected: no repo_path, returning")
            return

        # 显示本地目录信息
        self._local_dir_label.setText(str(self._repo_path))
        self._local_dir_card.setVisible(True)

        # 启用按钮
        self._pull_btn.setEnabled(True)
        self._push_btn.setEnabled(True)
        self._disconnect_btn.setEnabled(True)
        self._tab_remote_btn.setEnabled(True)
        self._tab_local_btn.setEnabled(True)
        self._tab_modified_btn.setEnabled(True)

        # 连接仓库按钮显示已连接
        self._connect_btn.setText("已连接")
        self._connect_btn.setIcon(FluentIcon.ACCEPT)

        # 默认选中浏览项目目录
        self._set_tab_checked("local")

    # ------------------------------------------------------------------
    #  文件树刷新
    # ------------------------------------------------------------------
    def _refresh_modified_files(self) -> None:
        self._mod_tree.clear()
        if not self._repo_path:
            return
        from core.git_engine.command import GitCommand
        git = GitCommand(self._repo_path)
        r = git.run(["status", "--porcelain"], check=False)
        if not r.ok:
            return
        for line in r.stdout.splitlines():
            if not line.strip():
                continue
            status = line[:2].strip()
            path = line[3:].strip()
            item = self._create_tree_item(
                f"[{status or ' '}]  {path}",
                "file",
                path,
                action_callback=self._on_push_file,
                action_icon=FluentIcon.UP,
                action_tip="推送",
            )
            self._mod_tree.addTopLevelItem(item)

    def _refresh_local_files(self) -> None:
        """本地项目目录：只加载根目录，子目录点击展开时异步加载。"""
        self._local_tree.clear()
        if not self._repo_path:
            return
        self._load_local_dir(self._repo_path, self._local_tree.invisibleRootItem())

    def _load_local_dir(self, dir_path: Path, parent_item: QTreeWidgetItem) -> None:
        """同步加载一个目录的下一级到 parent_item。"""
        try:
            entries = sorted(dir_path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except Exception:
            return
        for entry in entries:
            name = entry.name
            kind = "folder" if entry.is_dir() else "file"
            full = str(entry.relative_to(self._repo_path)).replace("\\", "/")
            if full == ".":
                continue
            item = self._create_tree_item(
                name,
                kind,
                full,
                action_callback=self._on_push_file if kind == "file" else None,
                action_icon=FluentIcon.UP if kind == "file" else None,
                action_tip="推送",
            )
            parent_item.addChild(item)

    def _on_local_item_expanded(self, item: QTreeWidgetItem) -> None:
        """展开本地文件夹时加载其下一级。"""
        if item.data(0, Qt.UserRole + 1) != "folder":
            return
        # 已经有真实子节点（非占位）则不加载
        if item.childCount() > 0:
            first = item.child(0)
            if first and first.data(0, Qt.UserRole + 1) != "placeholder":
                return
        # 清除占位节点
        item.takeChildren()
        rel_path = item.data(0, Qt.UserRole)
        target = self._repo_path / rel_path
        self._set_loading(True)
        self._load_local_dir(target, item)
        self._set_loading(False)

    def _refresh_remote_files(self) -> None:
        print(f"[DEBUG] _refresh_remote_files called, repo_path={self._repo_path}")
        self._remote_tree.clear()
        if not self._repo_path:
            print(f"[DEBUG] _refresh_remote_files: no repo_path, returning")
            return
        if self._ls_remote_worker is not None:
            try:
                if self._ls_remote_worker.isRunning():
                    print(f"[DEBUG] _refresh_remote_files: worker is running, returning")
                    return
            except RuntimeError:
                print(f"[DEBUG] _refresh_remote_files: worker C++ object deleted, resetting")
                self._ls_remote_worker = None

        self._set_loading(True)

        remote_url = self._build_remote_url_with_token()
        print(f"[DEBUG] _refresh_remote_files: remote_url={remote_url[:60]}...")

        self._ls_remote_worker = _LsRemoteWorker(self._repo_path, remote_url)
        self._ls_remote_worker.done.connect(self._on_remote_files_done)
        self._ls_remote_worker.fail.connect(self._on_remote_files_fail)
        self._ls_remote_worker.branch_used.connect(self._on_remote_branch_used)
        self._ls_remote_worker.finished.connect(self._on_remote_files_finished)
        self._ls_remote_worker.finished.connect(self._ls_remote_worker.deleteLater)
        self._ls_remote_worker.start()
        print(f"[DEBUG] _refresh_remote_files: worker started")

    def _on_remote_branch_used(self, branch: str) -> None:
        """记录远程文件浏览使用的分支名，供删除等操作使用。"""
        self._last_remote_branch = branch
        print(f"[DEBUG] _on_remote_branch_used: branch={branch}")

    def _on_remote_files_done(self, entries: list) -> None:
        """entries 是 [(path, kind), ...]；构建到 QTreeWidget 的一级。"""
        print(f"[DEBUG] _on_remote_files_done: got {len(entries)} entries")
        self._remote_tree.clear()
        self._remote_files_cache = list(entries)
        self._build_remote_tree(entries, self._remote_tree.invisibleRootItem(), "")

    def _build_remote_tree(
        self,
        entries: list,
        parent_item: QTreeWidgetItem,
        prefix: str,
    ) -> None:
        """根据 prefix 把 entries 中属于该前缀下一级的文件/文件夹加入 parent_item。"""
        children: dict[str, str] = {}
        for path, kind in entries:
            rest = path[len(prefix):].lstrip("/") if prefix else path
            if not rest:
                continue
            parts = rest.split("/", 1)
            name = parts[0]
            is_folder = len(parts) == 2
            child_kind = "folder" if is_folder else kind
            if name not in children:
                children[name] = child_kind
            elif child_kind == "folder":
                children[name] = "folder"

        for name, kind in sorted(children.items(), key=lambda x: (x[1] != "folder", x[0].lower())):
            full = f"{prefix}/{name}".lstrip("/") if prefix else name
            item = self._create_tree_item(
                name,
                kind,
                full,
                action_callback=self._on_delete_remote_path,
                action_icon=FluentIcon.DELETE,
                action_tip="删除",
            )
            parent_item.addChild(item)

    def _on_remote_item_expanded(self, item: QTreeWidgetItem) -> None:
        """展开远程文件夹时加载其下一级。"""
        if item.data(0, Qt.UserRole + 1) != "folder":
            return
        if item.childCount() > 0:
            first = item.child(0)
            if first and first.data(0, Qt.UserRole + 1) != "placeholder":
                return
        item.takeChildren()
        prefix = item.data(0, Qt.UserRole)
        if hasattr(self, "_remote_files_cache"):
            self._set_loading(True)
            self._build_remote_tree(self._remote_files_cache, item, prefix)
            self._set_loading(False)

    def _on_remote_files_fail(self, reason: str) -> None:
        print(f"[DEBUG] _on_remote_files_fail: reason={reason}")
        self._set_loading(False)
        self._ls_remote_worker = None
        parent = self.window() or self
        try:
            InfoBar.error("远程文件获取失败", reason,
                          parent=parent, duration=5000,
                          position=InfoBarPosition.TOP)
        except Exception:
            pass

    def _on_remote_files_finished(self) -> None:
        self._set_loading(False)
        self._ls_remote_worker = None
        self._remote_tree.resizeColumnToContents(1)
        self._remote_tree.setColumnWidth(1, max(40, self._remote_tree.columnWidth(1)))

    # ------------------------------------------------------------------
    #  拉取 / 推送
    # ------------------------------------------------------------------
    def _on_pull(self) -> None:
        """拉取：使用后台线程避免阻塞 UI。"""
        print(f"[DEBUG] _on_pull called, repo_path={self._repo_path}")
        if not self._repo_path:
            print(f"[DEBUG] _on_pull: no repo_path, returning")
            return
        self._pull_btn.setEnabled(False)
        self._set_loading(True)
        remote_url = self._build_remote_url_with_token()
        print(f"[DEBUG] _on_pull: remote_url={remote_url[:60]}...")
        self._pull_worker = _PullWorker(self._repo_path, remote_url)
        self._pull_worker.done.connect(self._on_pull_worker_done)
        self._pull_worker.finished.connect(self._pull_worker.deleteLater)
        self._pull_worker.finished.connect(lambda: setattr(self, '_pull_worker', None))
        self._pull_worker.start()
        print(f"[DEBUG] _on_pull: worker started")

    def _on_pull_worker_done(self, ok: bool, msg: str) -> None:
        print(f"[DEBUG] _on_pull_worker_done: ok={ok}, msg={msg[:80]}")
        self._set_loading(False)
        self._pull_btn.setEnabled(True)
        if ok:
            InfoBar.success("已拉取", msg[:120],
                            parent=self.window(), position=InfoBarPosition.TOP)
        else:
            InfoBar.error("拉取失败", msg[:300],
                          parent=self.window(), position=InfoBarPosition.TOP)
        self._on_connected()

    def _on_push(self) -> None:
        """推送全部：弹出 commit 说明对话框，add all + commit + push。"""
        if not self._repo_path:
            return
        msg = self._commit_dialog("推送全部文件", "请输入推送说明：")
        if msg is None:
            return
        if not msg.strip():
            msg = "推送所有文件"
        self._run_git_worker(
            [["add", "-A"], ["commit", "-m", msg], ["push", "-u", "origin", "HEAD"]],
            "所有文件已推送",
        )

    def _run_git_worker(self, commands: list, success_msg: str,
                        post_action=None) -> None:
        """启动后台 git worker 执行命令序列。

        post_action: 操作完成后执行的回调（如刷新远程文件列表）。
        """
        self._set_loading(True)
        # 构造带令牌的 remote URL，避免弹密码框
        remote_url = self._build_remote_url_with_token()
        self._git_worker = _GitWorker(self._repo_path, commands, self, remote_url)
        self._git_worker.success_msg = success_msg
        self._git_worker._post_action = post_action
        self._git_worker.done.connect(self._on_git_worker_done)
        self._git_worker.start()

    def _on_git_worker_done(self, ok: bool, msg: str) -> None:
        print(f"[DEBUG] _on_git_worker_done: ok={ok}, msg={msg[:80]}")
        self._set_loading(False)
        if ok:
            InfoBar.success("完成", getattr(self._git_worker, "success_msg", "完成"),
                            parent=self.window(), position=InfoBarPosition.TOP)
        else:
            InfoBar.error("操作失败", msg,
                          parent=self.window(), position=InfoBarPosition.TOP)
        self._refresh_modified_files()
        # 执行操作后回调（如刷新远程文件列表）
        post_action = getattr(self._git_worker, "_post_action", None)
        if post_action:
            post_action()

    # ------------------------------------------------------------------
    #  Commit 说明对话框
    # ------------------------------------------------------------------
    def _commit_dialog(self, title: str, label: str) -> Optional[str]:
        """弹出 commit 说明输入对话框（qfluentwidgets 风格），返回输入文本；取消返回 None。"""
        box = MessageBox(title, label, self.window())
        box.yesButton.setText("推送")
        box.cancelButton.setText("取消")
        # 在内容标签下方插入文本编辑框
        edit = TextEdit(box)
        edit.setPlaceholderText("输入推送说明…")
        edit.setFixedHeight(80)
        box.textLayout.addWidget(edit)
        if not box.exec():
            return None
        return edit.toPlainText().strip()

    # ------------------------------------------------------------------
    #  单文件操作
    # ------------------------------------------------------------------
    def _on_delete_remote_path(self, path: str, kind: str) -> None:
        """删除远程仓库中的指定文件或文件夹（git rm + commit + push）。"""
        if not self._repo_path:
            return

        if kind == "folder":
            msg = f"确定要删除远程仓库中的文件夹及其所有内容吗？\n{path}"
            git_args = ["rm", "-r", "--cached", path]
        else:
            msg = f"确定要从仓库中删除文件吗？\n{path}"
            git_args = ["rm", "--cached", path]

        box = MessageBox("确认删除", msg, self.window())
        box.yesButton.setText("删除")
        box.cancelButton.setText("取消")
        if not box.exec():
            return

        # 确定 checkout 目标分支（与远程文件浏览使用同一分支）
        remote_branch = self._last_remote_branch or "origin/master"
        short_branch = remote_branch.split("/", 1)[1] if "/" in remote_branch else remote_branch
        self._run_git_worker(
            [
                ["fetch", "origin"],
                ["checkout", "-f", "-B", short_branch, remote_branch],
                git_args,
                ["commit", "-m", f"删除: {path}"],
                ["push", "-u", "origin", "HEAD"],
            ],
            f"已删除 {path}",
            post_action=self._refresh_remote_files,
        )

    def _on_push_file(self, path: str, kind: str) -> None:
        """推送指定文件：弹出 commit 说明对话框。"""
        if not self._repo_path:
            return
        msg = self._commit_dialog("推送文件", f"推送文件：{path}\n请输入推送说明：")
        if msg is None:
            return
        if not msg.strip():
            msg = f"推送修改: {path}"
        self._run_git_worker(
            [["add", path], ["commit", "-m", msg], ["push", "-u", "origin", "HEAD"]],
            f"已推送 {path}",
        )

    def _on_push_selected(self) -> None:
        """批量推送选中的文件。"""
        if not self._repo_path:
            return
        tree = self._local_tree if self._current_tab == "local" else self._mod_tree
        items = tree.selectedItems()
        if not items:
            InfoBar.warning("提示", "请先选中要推送的文件",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return
        paths = []
        for it in items:
            if it.data(0, Qt.UserRole + 1) == "file":
                p = it.data(0, Qt.UserRole)
                if p:
                    paths.append(p)
        if not paths:
            InfoBar.warning("提示", "选中的都不是文件",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return
        msg = self._commit_dialog(
            "批量推送", f"将推送 {len(paths)} 个文件\n请输入推送说明："
        )
        if msg is None:
            return
        if not msg.strip():
            msg = f"批量推送 {len(paths)} 个文件"
        commands = [["add", p] for p in paths]
        commands.append(["commit", "-m", msg])
        commands.append(["push", "-u", "origin", "HEAD"])
        self._run_git_worker(commands, f"已推送 {len(paths)} 个文件")

    # ------------------------------------------------------------------
    #  批量拉取 / 删除
    # ------------------------------------------------------------------
    def _collect_selected_paths(self, tree: QTreeWidget, kinds: tuple = ("file",)) -> list:
        """从 tree 收集选中项中匹配 kinds 的相对路径列表。"""
        paths = []
        for it in tree.selectedItems():
            kind = it.data(0, Qt.UserRole + 1)
            if kind in kinds:
                p = it.data(0, Qt.UserRole)
                if p:
                    paths.append((p, kind))
        return paths

    def _on_pull_selected(self) -> None:
        """从远程仓库拉取选中的文件/文件夹到本地工作区。"""
        if not self._repo_path:
            return
        items = self._remote_tree.selectedItems()
        if not items:
            InfoBar.warning("提示", "请先选中要拉取的文件",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return

        # 收集路径（文件 + 文件夹）
        paths = []
        for it in items:
            kind = it.data(0, Qt.UserRole + 1)
            p = it.data(0, Qt.UserRole)
            if p:
                paths.append((p, kind))
        if not paths:
            InfoBar.warning("提示", "未选中有效项",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return

        # 确认对话框
        preview = "\n".join(f"  {'📁' if k == 'folder' else '📄'} {p}" for p, k in paths[:10])
        if len(paths) > 10:
            preview += f"\n  …共 {len(paths)} 项"
        box = MessageBox(
            "确认拉取",
            f"将从远程仓库拉取以下内容到本地：\n{preview}",
            self.window()
        )
        box.yesButton.setText("拉取")
        box.cancelButton.setText("取消")
        if not box.exec():
            return

        # 使用后台线程，避免阻塞 UI
        self._set_loading(True)
        remote_url = self._build_remote_url_with_token()
        # 使用与远程文件列表相同的分支，确保 checkout 的文件路径存在
        branch = getattr(self, '_last_remote_branch', '')
        self._pull_selected_worker = _PullSelectedWorker(
            self._repo_path, remote_url, paths, branch=branch,
        )
        self._pull_selected_worker.done.connect(self._on_pull_selected_done)
        self._pull_selected_worker.finished.connect(
            self._pull_selected_worker.deleteLater
        )
        self._pull_selected_worker.finished.connect(
            lambda: setattr(self, '_pull_selected_worker', None)
        )
        self._pull_selected_worker.start()

    def _on_pull_selected_done(self, ok: bool, msg: str) -> None:
        """拉取选中文件完成回调。"""
        self._set_loading(False)
        if ok:
            InfoBar.success("拉取完成", msg,
                            parent=self.window(), position=InfoBarPosition.TOP)
        else:
            InfoBar.error("拉取失败", msg[:300],
                          parent=self.window(), position=InfoBarPosition.TOP)
        self._refresh_modified_files()

    def _on_delete_remote_selected(self) -> None:
        """批量删除远程仓库中选中的文件/文件夹。"""
        if not self._repo_path:
            return
        items = self._remote_tree.selectedItems()
        if not items:
            InfoBar.warning("提示", "请先选中要删除的文件",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return

        # 收集路径
        paths = []
        for it in items:
            kind = it.data(0, Qt.UserRole + 1)
            p = it.data(0, Qt.UserRole)
            if p:
                paths.append((p, kind))
        if not paths:
            InfoBar.warning("提示", "未选中有效项",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return

        # 确认对话框
        preview = "\n".join(f"  {'📁' if k == 'folder' else '📄'} {p}" for p, k in paths[:10])
        if len(paths) > 10:
            preview += f"\n  …共 {len(paths)} 项"
        box = MessageBox(
            "确认删除",
            f"将从远程仓库删除以下内容（仅从 git 跟踪移除，本地保留）：\n{preview}",
            self.window()
        )
        box.yesButton.setText("删除")
        box.cancelButton.setText("取消")
        if not box.exec():
            return

        # 构造 git rm 命令序列，先 fetch+checkout 确保本地有文件
        remote_branch = self._last_remote_branch or "origin/master"
        short_branch = remote_branch.split("/", 1)[1] if "/" in remote_branch else remote_branch
        commands = [
            ["fetch", "origin"],
            ["checkout", "-f", "-B", short_branch, remote_branch],
        ]
        for path, kind in paths:
            if kind == "folder":
                commands.append(["rm", "-r", "--cached", path])
            else:
                commands.append(["rm", "--cached", path])
        commands.append(["commit", "-m", f"批量删除 {len(paths)} 项"])
        commands.append(["push", "-u", "origin", "HEAD"])

        self._run_git_worker(commands, f"已删除 {len(paths)} 项",
                            post_action=self._refresh_remote_files)

    def _on_delete_local_selected(self) -> None:
        """批量删除本地项目目录中选中的文件/文件夹。"""
        if not self._repo_path:
            return
        tree = self._local_tree if self._current_tab == "local" else self._mod_tree
        items = tree.selectedItems()
        if not items:
            InfoBar.warning("提示", "请先选中要删除的文件",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return

        # 收集路径
        paths = []
        for it in items:
            kind = it.data(0, Qt.UserRole + 1)
            p = it.data(0, Qt.UserRole)
            if p:
                paths.append((p, kind))
        if not paths:
            InfoBar.warning("提示", "未选中有效项",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return

        # 确认对话框
        preview = "\n".join(f"  {'📁' if k == 'folder' else '📄'} {p}" for p, k in paths[:10])
        if len(paths) > 10:
            preview += f"\n  …共 {len(paths)} 项"
        box = MessageBox(
            "确认删除",
            f"将从本地磁盘永久删除以下内容（不可恢复）：\n{preview}",
            self.window()
        )
        box.yesButton.setText("删除")
        box.cancelButton.setText("取消")
        if not box.exec():
            return

        # 执行本地删除
        import shutil
        success_count = 0
        fail_msgs = []
        for path, kind in paths:
            full_path = self._repo_path / path
            try:
                if kind == "folder":
                    if full_path.exists() and full_path.is_dir():
                        shutil.rmtree(full_path)
                        success_count += 1
                else:
                    if full_path.exists() and full_path.is_file():
                        full_path.unlink()
                        success_count += 1
            except Exception as e:
                fail_msgs.append(f"{path}: {e}")

        if success_count:
            msg = f"已删除 {success_count} 项"
            if fail_msgs:
                msg += f"，{len(fail_msgs)} 项失败"
            InfoBar.success("删除完成", msg,
                            parent=self.window(), position=InfoBarPosition.TOP)
            # 刷新当前显示
            self._refresh_current_display()
        else:
            InfoBar.error("删除失败", "\n".join(fail_msgs)[:300],
                          parent=self.window(), position=InfoBarPosition.TOP)

    # ------------------------------------------------------------------
    #  断开连接
    # ------------------------------------------------------------------
    def _on_disconnect(self) -> None:
        box = MessageBox("断开连接",
                         "确定要断开当前仓库连接吗？\n本地文件不会被删除。",
                         self.window())
        box.yesButton.setText("断开")
        box.cancelButton.setText("取消")
        if not box.exec():
            return
        self._repo_path = None
        self._local_dir_card.setVisible(False)

        # 重置按钮状态
        self._connect_btn.setText("连接仓库")
        self._connect_btn.setIcon(FluentIcon.LINK)
        self._disconnect_btn.setEnabled(False)
        self._pull_btn.setEnabled(False)
        self._push_btn.setEnabled(False)
        self._tab_remote_btn.setEnabled(False)
        self._tab_local_btn.setEnabled(False)
        self._tab_modified_btn.setEnabled(False)

        # 清空文件显示区
        self._remote_tree.clear()
        self._local_tree.clear()
        self._mod_tree.clear()
        self._display_title.setText("文件")
        self._display_stack.setCurrentIndex(0)

        InfoBar.info("已断开", "仓库连接已断开",
                     parent=self.window(), position=InfoBarPosition.TOP)

    # ------------------------------------------------------------------
    #  外部接入：项目目录
    # ------------------------------------------------------------------
    def set_repo_path(self, path: Path) -> None:
        """由 RepoPage 设定项目目录后调用。"""
        self._repo_path = path
        self._url_edit.setText(str(path))
        self._on_connected()

    def refresh_theme(self) -> None:
        """主题切换后刷新样式。"""
        self._remote_tree.setStyleSheet(_tree_qss())
        self._local_tree.setStyleSheet(_tree_qss())
        self._mod_tree.setStyleSheet(_tree_qss())


# ===== CLI 命令行面板 =====
class _CliCmdWorker(QThread):
    """后台执行单条 git 命令，返回完整输出。"""
    done = pyqtSignal(bool, str, str)  # ok, stdout, stderr

    def __init__(self, repo_path: Path, args: list, parent=None) -> None:
        super().__init__(parent)
        self._repo_path = repo_path
        self._args = args

    def run(self) -> None:
        try:
            from core.git_engine.command import GitCommand
            git = GitCommand(self._repo_path)
            timeout = 300 if self._args and self._args[0] in ("push", "pull", "clone", "fetch") else 120
            r = git.run(self._args, check=False, timeout=timeout)
            self.done.emit(r.ok, r.stdout, r.stderr)
        except Exception as e:
            self.done.emit(False, "", str(e))


def _terminal_qss() -> str:
    """黑色终端样式表。"""
    return """
        QPlainTextEdit#terminalOutput {
            background-color: #0C0C0C;
            color: #CCCCCC;
            border: 1px solid #333333;
            border-radius: 6px;
            font-family: 'Cascadia Code', 'Consolas', 'Courier New', monospace;
            font-size: 13px;
            padding: 8px;
        }
        QLineEdit#terminalInput {
            background-color: #0C0C0C;
            color: #00FF41;
            border: 1px solid #333333;
            border-radius: 6px;
            font-family: 'Cascadia Code', 'Consolas', 'Courier New', monospace;
            font-size: 13px;
            padding: 6px 8px;
            selection-background-color: #264F78;
        }
        QLineEdit#terminalInput:disabled {
            color: #666666;
        }
    """


class _CliPanel(QWidget):
    """命令行面板：黑色终端风格，直接连接本地 git 仓库。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._repo_path: Optional[Path] = None
        self._project_dir: Optional[Path] = None
        self._cmd_worker: Optional[_CliCmdWorker] = None
        self._cmd_history: list[str] = []
        self._history_idx = -1
        self._build_ui()
        self._load_committer()

    def set_project_dir(self, path: Optional[Path]) -> None:
        self._project_dir = path

    # ------------------------------------------------------------------
    #  UI 构建
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)

        # 顶部：提交者 + 路径 + 连接（紧凑布局）
        self._card_top_widget = self._card_top()
        root.addWidget(self._card_top_widget)

        # 模式切换条：半命令行 / 全命令行
        mode_row = QHBoxLayout()
        mode_row.setContentsMargins(12, 0, 12, 0)
        mode_row.setSpacing(8)
        mode_row.addStretch(1)
        self._mode_btn = PushButton(FluentIcon.FONT_SIZE, "切换全命令行", self)
        self._mode_btn.setFixedHeight(28)
        self._mode_btn.setToolTip("全命令行模式：隐藏配置面板，纯终端操作（和 Git Bash 一样）")
        self._mode_btn.clicked.connect(self._toggle_mode)
        mode_row.addWidget(self._mode_btn)
        root.addLayout(mode_row)

        # 终端区域（占主要空间）
        self._terminal_widget = self._card_terminal()
        root.addWidget(self._terminal_widget, stretch=1)

        # 全命令行模式状态
        self._full_mode = False

    def _toggle_mode(self) -> None:
        """切换半命令行 / 全命令行模式。

        全命令行模式：隐藏配置面板和快捷按钮，纯终端操作（和 Git Bash 一样）。
        进入全命令行时自动连接上次使用的仓库，无需手动连接即可输入命令。
        """
        self._full_mode = not self._full_mode
        self._card_top_widget.setVisible(not self._full_mode)
        # 快捷命令工具栏在全命令行模式下隐藏
        if hasattr(self, "_toolbar_widget"):
            self._toolbar_widget.setVisible(not self._full_mode)

        if self._full_mode:
            self._mode_btn.setText("半命令行")
            self._mode_btn.setToolTip("返回半命令行模式")
            # 清屏，不显示版本号，纯 git bash 风格
            self._terminal.clear()
            # 自动连接上次使用的仓库
            self._auto_connect_for_full_mode()
        else:
            self._mode_btn.setText("切换全命令行")
            self._mode_btn.setToolTip("全命令行模式：隐藏配置面板，纯终端操作（和 Git Bash 一样）")
            self._terminal.clear()

    def _auto_connect_for_full_mode(self) -> None:
        """全命令行模式下自动连接上次使用的仓库。"""
        try:
            from app.config import load_config
            cfg = load_config()
            if cfg.last_repos:
                repo_path = Path(cfg.last_repos[0])
                if repo_path.exists():
                    self._path_edit.setText(str(repo_path))
                    from core.git_engine.command import GitCommand
                    git = GitCommand(repo_path)
                    if git.is_repository():
                        self._repo_path = repo_path
                        self._cmd_edit.setEnabled(True)
                        self._cmd_edit.setFocus()
                        # 打印简洁的 git bash 风格提示
                        try:
                            r = git.run(["rev-parse", "--abbrev-ref", "HEAD"], check=False)
                            branch = r.stdout.strip() if r.ok else "master"
                        except Exception:
                            branch = "master"
                        # 显示当前路径和分支（git bash 风格）
                        self._append_output(f"{repo_path.name} ({branch})\n", color="#00FF41")
                        return
        except Exception:
            pass
        # 没有上次仓库，提示用户
        self._append_output("请先在半命令行模式下连接仓库\n", color="#FFD700")
        self._append_output("（点击右上角「半命令行」按钮返回配置面板）\n", color="#CCCCCC")

    def _card_top(self) -> CardWidget:
        """顶部配置卡：提交者信息 + 仓库路径 + 连接按钮。"""
        c = CardWidget()
        lay = QVBoxLayout(c)
        lay.setContentsMargins(12, 8, 12, 10)
        lay.setSpacing(8)

        # 提交者信息行
        committer_row = QHBoxLayout()
        committer_row.setSpacing(8)
        committer_row.addWidget(CaptionLabel("用户名:", c))
        self._name_edit = LineEdit(c)
        self._name_edit.setPlaceholderText("用户名")
        self._name_edit.setMinimumWidth(220)
        self._name_edit.setMaximumWidth(280)
        self._name_edit.editingFinished.connect(self._save_committer)
        committer_row.addWidget(self._name_edit)
        committer_row.addWidget(CaptionLabel("邮箱:", c))
        self._email_edit = LineEdit(c)
        self._email_edit.setPlaceholderText("邮箱")
        self._email_edit.setMinimumWidth(280)
        self._email_edit.setMaximumWidth(360)
        self._email_edit.editingFinished.connect(self._save_committer)
        committer_row.addWidget(self._email_edit)
        committer_row.addStretch(1)
        lay.addLayout(committer_row)

        # 仓库路径行
        path_row = QHBoxLayout()
        path_row.setSpacing(8)
        self._path_edit = LineEdit(c)
        self._path_edit.setPlaceholderText("本地 git 仓库路径，例如：E:\\Projects\\MyRepo")
        path_row.addWidget(self._path_edit, stretch=1)
        self._browse_btn = ToolButton(FluentIcon.FOLDER, c)
        self._browse_btn.setFixedSize(36, 33)
        self._browse_btn.setToolTip("浏览选择目录")
        self._browse_btn.clicked.connect(self._on_browse)
        path_row.addWidget(self._browse_btn)
        lay.addLayout(path_row)

        # 远程仓库地址行
        remote_row = QHBoxLayout()
        remote_row.setSpacing(8)
        self._remote_edit = LineEdit(c)
        self._remote_edit.setPlaceholderText("远程仓库地址（可选），例如：https://github.com/user/repo.git")
        remote_row.addWidget(self._remote_edit, stretch=1)
        self._remote_set_btn = PushButton("关联", c)
        self._remote_set_btn.setFixedHeight(33)
        self._remote_set_btn.setToolTip("将此地址设为 origin 远程仓库")
        self._remote_set_btn.clicked.connect(self._on_set_remote)
        remote_row.addWidget(self._remote_set_btn)
        lay.addLayout(remote_row)

        # 连接按钮行
        conn_row = QHBoxLayout()
        conn_row.setSpacing(8)
        self._connect_btn = PrimaryPushButton(FluentIcon.LINK, "连接仓库", c)
        self._connect_btn.setFixedHeight(36)
        self._connect_btn.clicked.connect(self._on_connect)
        conn_row.addWidget(self._connect_btn, stretch=3)

        self._disconnect_btn = PushButton(FluentIcon.CANCEL_MEDIUM, "断开", c)
        self._disconnect_btn.setFixedHeight(36)
        self._disconnect_btn.setEnabled(False)
        self._disconnect_btn.clicked.connect(self._on_disconnect)
        conn_row.addWidget(self._disconnect_btn, stretch=1)
        lay.addLayout(conn_row)

        return c

    def _card_terminal(self) -> QWidget:
        """黑色终端区域。"""
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        # 快捷命令工具栏（包装为 widget，便于全命令行模式下隐藏）
        self._toolbar_widget = QWidget(w)
        toolbar = QHBoxLayout(self._toolbar_widget)
        toolbar.setContentsMargins(0, 0, 0, 0)
        toolbar.setSpacing(6)
        toolbar.addWidget(CaptionLabel("快捷:", self._toolbar_widget))
        quick_cmds = [
            ("status", "status"), ("log --oneline -10", "log"),
            ("branch -a", "branch"), ("diff --stat", "diff"),
            ("stash list", "stash"), ("remote -v", "remote"),
            ("fetch --all", "fetch"), ("pull", "pull"),
        ]
        for cmd, label in quick_cmds:
            btn = PushButton(label, self._toolbar_widget)
            btn.setFixedHeight(28)
            btn.clicked.connect(lambda _, x=cmd: self._run_quick(x))
            toolbar.addWidget(btn)
        toolbar.addStretch(1)

        self._clear_btn = PushButton(FluentIcon.DELETE, "清屏", self._toolbar_widget)
        self._clear_btn.setFixedHeight(28)
        self._clear_btn.clicked.connect(self._on_clear)
        toolbar.addWidget(self._clear_btn)
        lay.addWidget(self._toolbar_widget)

        # 终端输出区（黑色背景）
        from PyQt5.QtWidgets import QPlainTextEdit
        self._terminal = QPlainTextEdit(w)
        self._terminal.setObjectName("terminalOutput")
        self._terminal.setReadOnly(True)
        self._terminal.setMinimumHeight(300)
        self._terminal.setStyleSheet(_terminal_qss())
        lay.addWidget(self._terminal, stretch=1)

        # 命令输入行（终端风格）
        from PyQt5.QtWidgets import QLineEdit
        input_row = QHBoxLayout()
        input_row.setSpacing(0)
        input_row.setContentsMargins(0, 0, 0, 0)

        self._prompt_label = CaptionLabel("$ git", w)
        self._prompt_label.setStyleSheet(
            "color: #00FF41; font-family: 'Cascadia Code', 'Consolas', monospace;"
            "font-size: 13px; padding: 6px 4px 6px 8px; background-color: #0C0C0C;"
            "border: 1px solid #333333; border-right: none; border-radius: 6px 0 0 6px;"
        )
        input_row.addWidget(self._prompt_label)

        self._cmd_edit = QLineEdit(w)
        self._cmd_edit.setObjectName("terminalInput")
        self._cmd_edit.setPlaceholderText("输入 git 子命令后回车执行，↑↓ 切换历史")
        self._cmd_edit.returnPressed.connect(self._on_run_command)
        self._cmd_edit.setEnabled(False)
        self._cmd_edit.installEventFilter(self)
        self._cmd_edit.setStyleSheet(
            _terminal_qss() + "QLineEdit#terminalInput { border-radius: 0 6px 6px 0; }"
        )
        input_row.addWidget(self._cmd_edit, stretch=1)
        lay.addLayout(input_row)

        return w

    # ------------------------------------------------------------------
    #  终端输出
    # ------------------------------------------------------------------
    def _append_output(self, text: str, color: str = "#CCCCCC") -> None:
        """向终端追加输出文本。"""
        from PyQt5.QtGui import QTextCursor, QColor, QTextCharFormat
        cursor = self._terminal.textCursor()
        cursor.movePosition(QTextCursor.End)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color))
        fmt.setFontFamily("Cascadia Code")
        cursor.setCharFormat(fmt)
        cursor.insertText(text)
        self._terminal.setTextCursor(cursor)
        self._terminal.ensureCursorVisible()

    def _append_prompt(self, cmd: str) -> None:
        """打印命令提示行。"""
        self._append_output(f"\n$ git {cmd}\n", color="#00FF41")

    def _on_clear(self) -> None:
        """清屏。"""
        self._terminal.clear()

    # ------------------------------------------------------------------
    #  数据加载
    # ------------------------------------------------------------------
    def _load_committer(self) -> None:
        """加载提交者信息：仅从应用配置文件加载（用户填入的才保存）。"""
        try:
            from app.config import load_config
            cfg = load_config()
            if cfg.user.name:
                self._name_edit.setText(cfg.user.name)
            if cfg.user.email:
                self._email_edit.setText(cfg.user.email)
        except Exception:
            pass

    def _save_committer(self) -> bool:
        """保存提交者信息到配置文件和 git config --global。

        允许清空：用户删除后保存空值，重启不再恢复。
        """
        name = self._name_edit.text().strip()
        email = self._email_edit.text().strip()

        # 1. 保存到应用配置文件（持久化，空值也保存）
        try:
            from app.config import load_config, save_config
            cfg = load_config()
            cfg.user.name = name
            cfg.user.email = email
            save_config(cfg)
        except Exception:
            pass

        # 2. 同步到 git config --global（供 git 命令使用）
        import tempfile
        from core.git_engine.command import GitCommand
        git = GitCommand(tempfile.gettempdir())
        if name:
            git.run(["config", "--global", "user.name", name])
        else:
            # 清空 git config 中的 user.name
            git.run(["config", "--global", "--unset", "user.name"], check=False)
        if email:
            git.run(["config", "--global", "user.email", email])
        else:
            # 清空 git config 中的 user.email
            git.run(["config", "--global", "--unset", "user.email"], check=False)
        return True

    # ------------------------------------------------------------------
    #  浏览 / 连接
    # ------------------------------------------------------------------
    def _on_browse(self) -> None:
        start = self._path_edit.text().strip() or ""
        d = QFileDialog.getExistingDirectory(self, "选择本地 git 仓库目录", start)
        if d:
            self._path_edit.setText(d)

    def _on_set_remote(self) -> None:
        """关联远程仓库地址到 origin。"""
        if not self._repo_path:
            InfoBar.warning("提示", "请先连接本地仓库",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return
        url = self._remote_edit.text().strip()
        if not url:
            InfoBar.warning("提示", "请输入远程仓库地址",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return
        if not (url.startswith("http://") or url.startswith("https://")
                or url.startswith("git@") or url.startswith("ssh://")):
            InfoBar.warning("提示", "请输入有效的仓库地址（http/https/ssh）",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return

        from core.git_engine.command import GitCommand
        git = GitCommand(self._repo_path)
        # 检查是否已有 origin
        r = git.run(["remote", "get-url", "origin"], check=False)
        if r.ok:
            # 已有 origin，更新地址
            git.run(["remote", "set-url", "origin", url], check=False)
            self._append_output(f"\n[已更新远程仓库 origin]\n", color="#FFD700")
        else:
            # 没有 origin，添加
            git.run(["remote", "add", "origin", url], check=False)
            self._append_output(f"\n[已添加远程仓库 origin]\n", color="#FFD700")
        self._append_output(f"origin -> {self._mask_token(url)}\n", color="#56B6C2")

        # 显示当前远程列表
        r = git.run(["remote", "-v"], check=False)
        if r.ok and r.stdout.strip():
            self._append_output(f"{self._mask_token(r.stdout)}", color="#56B6C2")

        InfoBar.success("已关联", "远程仓库地址已设置",
                        parent=self.window(), position=InfoBarPosition.TOP,
                        duration=3000)

    def _on_connect(self) -> None:
        if not self._save_committer():
            return
        path_text = self._path_edit.text().strip()
        if not path_text:
            InfoBar.warning("提示", "请输入或选择本地仓库路径",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return

        repo_path = Path(path_text)
        if not repo_path.exists():
            InfoBar.error("连接失败", f"路径不存在：{repo_path}",
                          parent=self.window(), position=InfoBarPosition.TOP)
            return

        from core.git_engine.command import GitCommand
        git = GitCommand(repo_path)
        if not git.is_repository():
            box = MessageBox(
                "非 Git 仓库",
                f"该目录不是 git 仓库：\n{repo_path}\n\n是否在此目录初始化新仓库？",
                self.window()
            )
            box.yesButton.setText("初始化")
            box.cancelButton.setText("取消")
            if not box.exec():
                return
            try:
                git.run(["init"], check=True)
                self._append_output(f"已在 {repo_path} 初始化 git 仓库\n", color="#FFD700")
            except Exception as e:
                InfoBar.error("初始化失败", str(e),
                              parent=self.window(), position=InfoBarPosition.TOP)
                return

        self._repo_path = repo_path
        # 保存到 last_repos，供全命令行模式自动连接
        try:
            from app.config import load_config, save_config
            cfg = load_config()
            path_str = str(repo_path)
            if path_str in cfg.last_repos:
                cfg.last_repos.remove(path_str)
            cfg.last_repos.insert(0, path_str)
            cfg.last_repos = cfg.last_repos[:10]  # 最多保留 10 个
            save_config(cfg)
        except Exception:
            pass
        self._on_connected()

    def _on_connected(self) -> None:
        if not self._repo_path:
            return
        from core.git_engine.command import GitCommand
        git = GitCommand(self._repo_path)

        # 打印连接信息到终端
        self._append_output(f"\n{'='*50}\n", color="#00FF41")
        self._append_output(f"已连接: {self._repo_path}\n", color="#00FF41")

        # 分支信息
        try:
            r = git.run(["rev-parse", "--abbrev-ref", "HEAD"], check=False)
            branch = r.stdout.strip() if r.ok else "unknown"
            self._append_output(f"当前分支: {branch}\n", color="#56B6C2")
        except Exception:
            branch = "unknown"

        try:
            r = git.run(["remote", "-v"], check=False)
            if r.ok and r.stdout.strip():
                self._append_output(f"远程仓库:\n{self._mask_token(r.stdout)}", color="#56B6C2")
            # 回填远程地址到输入框
            r_url = git.run(["remote", "get-url", "origin"], check=False)
            if r_url.ok and r_url.stdout.strip():
                self._remote_edit.setText(r_url.stdout.strip())
        except Exception:
            pass
        self._append_output(f"{'='*50}\n\n", color="#00FF41")

        # 启用控件
        self._disconnect_btn.setEnabled(True)
        self._cmd_edit.setEnabled(True)
        self._cmd_edit.setFocus()
        self._connect_btn.setText("已连接")
        self._connect_btn.setIcon(FluentIcon.ACCEPT)

        # 自动运行一次 status
        self._run_quick("status")

    def _on_disconnect(self) -> None:
        box = MessageBox("断开连接",
                         "确定要断开当前仓库连接吗？",
                         self.window())
        box.yesButton.setText("断开")
        box.cancelButton.setText("取消")
        if not box.exec():
            return
        self._repo_path = None
        self._disconnect_btn.setEnabled(False)
        self._cmd_edit.setEnabled(False)
        self._connect_btn.setText("连接仓库")
        self._connect_btn.setIcon(FluentIcon.LINK)
        self._append_output("\n[已断开仓库连接]\n", color="#FFD700")
        InfoBar.info("已断开", "仓库连接已断开",
                     parent=self.window(), position=InfoBarPosition.TOP)

    # ------------------------------------------------------------------
    #  命令执行
    # ------------------------------------------------------------------
    def eventFilter(self, obj, event):
        """拦截命令输入框的上下方向键，实现历史命令导航。"""
        from PyQt5.QtCore import QEvent
        if obj is self._cmd_edit and event.type() == QEvent.KeyPress:
            key = event.key()
            if key == Qt.Key_Up:
                if self._cmd_history and self._history_idx > 0:
                    self._history_idx -= 1
                    self._cmd_edit.setText(self._cmd_history[self._history_idx])
                return True
            if key == Qt.Key_Down:
                if self._cmd_history and self._history_idx < len(self._cmd_history) - 1:
                    self._history_idx += 1
                    self._cmd_edit.setText(self._cmd_history[self._history_idx])
                else:
                    self._history_idx = len(self._cmd_history)
                    self._cmd_edit.clear()
                return True
            # Ctrl+L 清屏
            if key == Qt.Key_L and (event.modifiers() & Qt.ControlModifier):
                self._on_clear()
                return True
        return super().eventFilter(obj, event)

    def _on_run_command(self) -> None:
        if not self._repo_path:
            return
        cmd_text = self._cmd_edit.text().strip()
        if not cmd_text:
            return

        # 去掉前导 "git "
        if cmd_text.lower().startswith("git "):
            cmd_text = cmd_text[4:]

        import shlex
        try:
            args = shlex.split(cmd_text)
        except ValueError as e:
            self._append_output(f"命令解析错误：{e}\n", color="#FF6B6B")
            return

        if not args:
            return

        # 危险命令确认
        dangerous = {"push", "reset", "clean", "checkout", "rebase", "merge", "cherry-pick"}
        if args[0] in dangerous:
            box = MessageBox(
                "确认执行",
                f"即将执行命令：\ngit {' '.join(args)}\n\n该命令可能修改仓库状态，是否继续？",
                self.window()
            )
            box.yesButton.setText("执行")
            box.cancelButton.setText("取消")
            if not box.exec():
                self._append_output("[已取消]\n", color="#FFD700")
                return

        # 记录历史
        if not self._cmd_history or self._cmd_history[-1] != cmd_text:
            self._cmd_history.append(cmd_text)
            self._history_idx = len(self._cmd_history)

        # 打印命令提示行
        self._append_prompt(cmd_text)
        self._cmd_edit.clear()
        self._run_args(args)

    def _run_quick(self, cmd: str) -> None:
        """快捷命令：直接执行。"""
        if not self._repo_path:
            InfoBar.warning("提示", "请先连接仓库",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return
        import shlex
        args = shlex.split(cmd)
        if not args:
            return
        self._cmd_edit.setText(cmd)
        self._append_prompt(cmd)
        self._cmd_edit.clear()
        self._run_args(args)

    def _run_args(self, args: list) -> None:
        """启动后台线程执行 git 命令。"""
        if self._cmd_worker and self._cmd_worker.isRunning():
            InfoBar.warning("提示", "上一条命令仍在执行",
                            parent=self.window(), position=InfoBarPosition.TOP)
            return

        self._cmd_worker = _CliCmdWorker(self._repo_path, args, self)
        self._cmd_worker.done.connect(self._on_cmd_done)
        self._cmd_worker.start()

    def _mask_token(self, text: str) -> str:
        """隐藏输出中的令牌明文。

        匹配 URL 中的 userinfo 凭据（http(s)://user:token@host），
        将 token 部分替换为 ***。
        """
        import re
        # 匹配 http(s)://username:password@host 中的 password 部分
        return re.sub(
            r"(https?://[^:/@\s]+:)[^@\s]+(@)",
            r"\1***\2",
            text,
        )

    def _on_cmd_done(self, ok: bool, stdout: str, stderr: str) -> None:
        if stdout:
            self._append_output(self._mask_token(stdout), color="#E0E0E0")
        if stderr:
            # git 的 stderr 有时是正常信息（如警告），用黄色显示
            self._append_output(self._mask_token(stderr), color="#FFD700")
        if ok:
            self._append_output(f"[exit: 0]\n", color="#00FF41")
        else:
            self._append_output(f"[exit: non-zero]\n", color="#FF6B6B")

    def refresh_theme(self) -> None:
        """主题切换后刷新样式（终端保持黑色，其他控件跟随主题）。"""
        # 终端区域保持黑色，无需刷新
        # 顶部卡片、按钮等 qfluentwidgets 控件会自动跟随主题
        # 强制刷新顶部卡片样式
        if hasattr(self, "_card_top_widget"):
            self._card_top_widget.setStyle(self._card_top_widget.style())


# ===== 仓库页 =====
class RepoPage(SingleDirectionScrollArea):
    """仓库页：顶部平台 Pivot + 平台面板 + 右上角工具条。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("repoPage")
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        container = QWidget(self)
        self.setWidget(container)
        root = QVBoxLayout(container)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(14)

        # ===== 顶部工具条 =====
        root.addWidget(self._build_toolbar())

        # ===== 平台切换 =====
        self._pivot = Pivot(container)
        self._stack = QStackedWidget(container)
        self._p_gh = _PlatformPanel("github", container)
        self._p_gt = _PlatformPanel("gitee", container)
        self._p_cli = _CliPanel(container)
        self._stack.addWidget(self._p_gh)
        self._stack.addWidget(self._p_gt)
        self._stack.addWidget(self._p_cli)

        # 先初始化状态变量，再连接信号
        self._project_dir: Optional[Path] = None
        self._current_platform = "github"
        self._ping_worker: Optional[_PingWorker] = None
        # 缓存各平台检测结果，用于页面切换后恢复颜色
        self._ping_cache: dict[str, tuple[str, str]] = {}  # platform -> (text, color)

        self._pivot.addItem("github", "GitHub", None)
        self._pivot.addItem("gitee", "Gitee", None)
        self._pivot.addItem("cli", "命令行", None)
        self._pivot.currentItemChanged.connect(self._on_platform_changed)
        # 默认选中 GitHub，显示小蓝条
        self._pivot.setCurrentItem("github")

        root.addWidget(self._pivot)
        root.addWidget(self._stack)
        root.addStretch(1)

        # 启动后自动检测 GitHub 连通性
        QTimer.singleShot(500, self._ping_current)

    def showEvent(self, event) -> None:
        """页面显示时恢复连通性状态颜色（避免切换页面后变灰）。"""
        super().showEvent(event)
        # 延迟恢复，确保控件已完成布局
        QTimer.singleShot(50, self._restore_ping_status)

    # ------------------------------------------------------------------
    #  工具条
    # ------------------------------------------------------------------
    def _build_toolbar(self) -> QFrame:
        bar = QFrame(self)
        bar.setFixedHeight(44)
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        lay.addWidget(TitleLabel("仓库", bar))
        lay.addStretch(1)

        # 设定项目目录
        self._set_dir_btn = PushButton(FluentIcon.FOLDER, "设定项目目录", bar)
        self._set_dir_btn.setFixedHeight(30)
        self._set_dir_btn.setToolTip("选择一个本地目录作为项目目录；之后连接仓库直接关联到此目录")
        self._set_dir_btn.clicked.connect(self._on_set_project_dir)
        lay.addWidget(self._set_dir_btn)

        self._dir_label = CaptionLabel("（未设定）", bar)
        self._dir_label.setMaximumWidth(280)
        self._dir_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(self._dir_label)

        # 分割线
        sep = QFrame(bar)
        sep.setFrameShape(QFrame.VLine)
        sep.setStyleSheet(_separator_qss())
        sep.setFixedHeight(20)
        lay.addSpacing(8)
        lay.addWidget(sep)
        lay.addSpacing(8)

        # wifi 连通性
        self._wifi_btn = ToolButton(FluentIcon.WIFI, bar)
        self._wifi_btn.setFixedSize(30, 30)
        self._wifi_btn.setToolTip("点击重新检测当前平台连通性")
        self._wifi_btn.clicked.connect(self._ping_current)
        lay.addWidget(self._wifi_btn)

        self._status_label = CaptionLabel("未检测", bar)
        self._status_label.setMinimumWidth(120)
        self._status_label.setStyleSheet("color: #FFD700;")  # 黄色：未检测
        lay.addWidget(self._status_label)

        self._refresh_btn = ToolButton(FluentIcon.SYNC, bar)
        self._refresh_btn.setFixedSize(30, 30)
        self._refresh_btn.setToolTip("重新检测连通性")
        self._refresh_btn.clicked.connect(self._ping_current)
        lay.addWidget(self._refresh_btn)

        return bar

    # ------------------------------------------------------------------
    #  项目目录
    # ------------------------------------------------------------------
    def _on_set_project_dir(self) -> None:
        start = str(self._project_dir) if self._project_dir else ""
        d = QFileDialog.getExistingDirectory(self, "选择本地项目目录", start)
        if not d:
            return
        path = Path(d)
        self._project_dir = path
        self._dir_label.setText(str(path))

        # 同步到所有面板
        self._p_gh.set_project_dir(path)
        self._p_gt.set_project_dir(path)
        self._p_cli.set_project_dir(path)

        InfoBar.success("已设定", f"项目目录：{path}",
                        parent=self.window(), duration=2500,
                        position=InfoBarPosition.TOP)

    def _current_panel(self) -> QWidget | None:
        idx = self._stack.currentIndex()
        if idx == 0:
            return self._p_gh
        if idx == 1:
            return self._p_gt
        if idx == 2:
            return self._p_cli
        return None

    # ------------------------------------------------------------------
    #  连通性检测
    # ------------------------------------------------------------------
    def _ping_current(self) -> None:
        if self._current_platform == "cli":
            self._status_label.setText("本地模式")
            self._status_label.setStyleSheet("color: #56B6C2;")  # 青色
            return

        if self._ping_worker and self._ping_worker.isRunning():
            return

        self._status_label.setText("检测中…")
        self._status_label.setStyleSheet("color: #FFD700;")  # 黄色：检测中
        self._status_label.style().unpolish(self._status_label)
        self._status_label.style().polish(self._status_label)
        self._status_label.update()

        self._ping_worker = _PingWorker(self._current_platform, self)
        self._ping_worker.ok.connect(self._on_ping_ok)
        self._ping_worker.fail.connect(self._on_ping_fail)
        self._ping_worker.start()

    def _on_ping_ok(self, platform: str, latency_ms: int) -> None:
        if platform != self._current_platform:
            return
        display = "GitHub" if platform == "github" else "Gitee"
        text = f"{display} · {latency_ms} ms"
        color = "#6CCB5F"
        self._ping_cache[platform] = (text, color)
        self._status_label.setText(text)
        self._status_label.setStyleSheet(f"color: {color};")
        self._status_label.style().unpolish(self._status_label)
        self._status_label.style().polish(self._status_label)
        self._status_label.update()

    def _on_ping_fail(self, platform: str, reason: str) -> None:
        if platform != self._current_platform:
            return
        display = "GitHub" if platform == "github" else "Gitee"
        text = "网络超时" if reason == "网络超时" else "失败"
        full_text = f"{display} · {text}"
        color = "#FF6B6B"
        self._ping_cache[platform] = (full_text, color)
        self._status_label.setText(full_text)
        self._status_label.setStyleSheet(f"color: {color};")
        self._status_label.style().unpolish(self._status_label)
        self._status_label.style().polish(self._status_label)
        self._status_label.update()
        if reason == "网络超时":
            InfoBar.warning("网络超时", f"{display} 连接超时，请检查网络",
                            parent=self.window(), duration=4000,
                            position=InfoBarPosition.TOP)
        else:
            InfoBar.error("连通性失败", f"{display}：{reason}",
                          parent=self.window(), duration=4000,
                          position=InfoBarPosition.TOP)

    def _restore_ping_status(self) -> None:
        """从缓存恢复当前平台的连通性状态（页面切换回来时调用）。"""
        if self._current_platform == "cli":
            self._status_label.setText("本地模式")
            self._status_label.setStyleSheet("color: #56B6C2;")
            self._status_label.style().unpolish(self._status_label)
            self._status_label.style().polish(self._status_label)
            self._status_label.update()
            return
        cached = self._ping_cache.get(self._current_platform)
        if cached:
            text, color = cached
            self._status_label.setText(text)
            self._status_label.setStyleSheet(f"color: {color};")
            self._status_label.style().unpolish(self._status_label)
            self._status_label.style().polish(self._status_label)
            self._status_label.update()
        else:
            self._status_label.setText("未检测")
            self._status_label.setStyleSheet("color: #FFD700;")
            self._status_label.style().unpolish(self._status_label)
            self._status_label.style().polish(self._status_label)
            self._status_label.update()

    def _on_platform_changed(self, route_key: str) -> None:
        idx = {"github": 0, "gitee": 1, "cli": 2}.get(route_key, 0)
        self._stack.setCurrentIndex(idx)
        self._current_platform = route_key
        self._ping_current()

    # ------------------------------------------------------------------
    #  主题切换刷新
    # ------------------------------------------------------------------
    def refresh_theme(self) -> None:
        """主题切换后刷新所有面板样式。"""
        self._p_gh.refresh_theme()
        self._p_gt.refresh_theme()
        self._p_cli.refresh_theme()
