# Gitmm — 图形化 Git 桌面客户端

> 一款运行在 Windows 上的纯图形化 Git 工具，完全免命令行。
> 支持 **Gitee + GitHub** 双平台，基于 `PySide6 + PyQt-Fluent-Widgets`，底层用 `GitPython` + `subprocess` 双引擎。

> ⚠️ 这份文档是**项目规划**，不是代码。所有标记 `📌` 的部分会另外再开任务。
> 文档是给「自己开启项目开发」用的，所以越详细越好 —— 边写边把决策固化下来。

---

## 0. 为什么做这个

| 当前痛点 | 现象 | 想要的 |
|----------|------|--------|
| IDE 自带 Git 工具 | 频繁出错、提示不友好、对 PowerShell 5 兼容差 | **独立、稳定、可视化反馈** |
| 命令行 git | 记不住、容易打错、`git push` 网络超时无重试 | **一键执行 + 进度可视化** |
| 第三方 GUI (SourceTree / Fork / GitHub Desktop) | SourceTree 已停更，Fork 收费，GitHub Desktop 不支持 Gitee | **Gitee + GitHub 双平台全支持**，免费 |
| 同时在 Gitee 和 GitHub 维护代码 | 两套工具来回切，PAT 各自存、URL 各自记 | **同一窗口管理双平台账号**，remote URL 自动识别 |
| 经常提交到 Gitee | gitee.com 走国内 CDN，push/pull 很快 | **Gitee 体验深度优化**（但 GitHub 也不能落下） |
| GitHub 私有仓库 | 网页操作不便 | **一键 clone / push / pull + 个人令牌加密保存** |

### 名字选择
- `Gitmm` —— 简洁、不绑平台、好读、好记
- 副标题：**奶蛙的 Git 工具**（与上一代软件同源；Gitee 工具 → Git 工具，平台中立）

---

## 1. 目标用户与使用场景

| 用户类型 | 典型操作 | 工具需要满足 |
|----------|----------|--------------|
| 独立开发者 / 学生 | clone → 改 → commit → push 反复循环（Gitee / GitHub 都有） | 一键 clone、一键 push、双平台 PAT 自动保存 |
| 多项目切换者 | 维护 5+ 个 Gitee + GitHub 仓库 | 仓库列表 + 最近打开 + 工作区标签页 + 平台分组 |
| 协作参与者 | 处理 PR / Issue、Code Review | 远程分支查看、PR 一键打开平台网页 |
| 教学场景 | 给新人演示 Git 流程 | 可视化分支图、撤销操作友好 |
| 双平台镜像用户 | 国内 Gitee + 国际 GitHub 同名仓库 | 一个工具同时管两套 remote |

> 📌 不做：纯命令行脚本工具、自带 Git 服务器、Subversion/SVN 支持、GitLab / Bitbucket 支持。

---

## 2. 技术选型

### 2.1 前端 GUI

| 候选 | 评分 | 结论 |
|------|------|------|
| **PySide6 + PyQt-Fluent-Widgets** | ⭐⭐⭐⭐⭐ | ✅ **采用** |
| PyQt5 + PyQt-Fluent-Widgets | ⭐⭐⭐⭐ | 备选，PySide6 商用更友好（LGPL） |
| PyQt6 + PyQt6-Fluent-Widgets | ⭐⭐⭐⭐ | 可选，社区里 PySide6 更主流 |
| Tkinter / CustomTkinter | ⭐⭐ | 颜值不足，否决 |
| Electron | ⭐⭐⭐ | 体积大（>100MB），否决 |
| Flutter Desktop | ⭐⭐ | 生态弱，否决 |

> **选 PySide6 的核心理由**：
> 1. Qt 工业级稳定，IDE 级控件齐全
> 2. Fluent Design 风格现代、Windows 11 体验一致
> 3. LGPL 商用友好（不像 PyQt6 强制 GPL）
> 4. 文档完备，社区活跃

### 2.2 Git 引擎

| 候选 | 用途 | 评价 |
|------|------|------|
| **subprocess `git` 命令** | 主要路径 | ✅ 与系统 git 完全一致行为 |
| **GitPython 3.x** | 解析输出、对象查询 | ✅ 辅助用 |
| ~~pygit2~~ | — | 跳过：需 libgit2 二进制依赖 |
| ~~Dulwich~~ | — | 跳过：与官方 git 偶有差异 |

> **策略**：**默认调系统 `git` 命令**（用户机器上一般都有），**复杂解析用 GitPython**。
> 如果用户机器没装 git，启动时给出引导安装链接。

### 2.3 其它依赖

| 包 | 用途 | 版本 |
|----|------|------|
| `PySide6` | Qt6 Python 绑定 | ≥ 6.6 |
| `PyQt-Fluent-Widgets[full]` | Fluent Design 组件库 | ≥ 1.6（PySide6 版） |
| `GitPython` | Git 对象库 | ≥ 3.1.40 |
| `keyring` | 凭据本地加密存储 | ≥ 24 |
| `requests` | Gitee + GitHub API | ≥ 2.31 |
| `Pillow` | 头像 / 缩略图 | ≥ 10 |
| `pywin32` | Windows 集成（系统托盘、快捷方式） | ≥ 306（仅 Windows） |
| `darkdetect` | 跟随系统暗色模式 | ≥ 1.12 |
| `qframelesswindow` | Win11 圆角标题栏 | ≥ 0.3 |

### 2.4 Python 版本
- **最低 Python 3.10**
- 推荐 3.11（性能更好）

---

## 3. 功能规格

按优先级分四批交付。

### 3.1 MVP（第 1-2 周）—— 必须能用

- [ ] **F.1 仓库管理**
  - 打开本地仓库（选择文件夹）
  - 克隆远程仓库（Gitee URL + 分支）
  - 初始化新仓库
  - 最近打开列表（持久化）

- [ ] **F.2 变更视图**
  - 工作区文件树（未跟踪 / 修改 / 暂存 / 已提交 状态色块）
  - 选中文件 → 右侧 diff 预览（unified / split 切换）
  - 大文件自动按 1MB 截断提示

- [ ] **F.3 提交**
  - 多行 commit message（标题 + 详细）
  - 一键 `git add .` / 取消暂存
  - 一键 `git commit`
  - 提交后自动 push（可关闭）

- [ ] **F.4 分支**
  - 当前分支高亮显示
  - 创建 / 切换 / 删除 分支
  - 远程分支拉取

- [ ] **F.5 推送 / 拉取**
  - 一键 push（带进度条）
  - 一键 pull（rebase / merge 模式可选）
  - 失败时给出**可读的中文错误提示**

- [ ] **F.6 日志**
  - 提交历史时间线（按分支筛选）
  - 图形化分支图（DAG 渲染）
  - 双击 commit 查看详情 / 回滚

### 3.2 进阶（第 3-4 周）—— 提升体验

- [ ] **F.7 冲突解决器**
  - 冲突文件列表
  - 三栏 / 双栏对比
  - "用我的 / 用对方 / 合并" 一键按钮

- [ ] **F.8 Stash 暂存**
  - 暂存当前改动
  - 查看 stash 列表
  - 应用 / 弹出 / 删除

- [ ] **F.9 标签 Tag**
  - 创建轻量标签 / 注释标签
  - 推送到远程
  - 删除标签

- [ ] **F.10 子模块**
  - 子模块列表
  - 一键 update / init

- [ ] **F.11 平台账号集成（Gitee + GitHub 通用）**
  - 平台选择器：设置里切换当前激活平台（支持多账号同时登录）
  - 个人访问令牌（PAT）登录，两个平台分别存储：
    - Gitee：`https://gitee.com/personal_access_tokens` 生成
    - GitHub：`https://github.com/settings/tokens` 生成（Fine-grained 优先，classic 也兼容）
  - 账号信息展示：头像、用户名、邮箱、剩余 API 配额
  - Token 加密存储到 Windows 凭据管理器（keyring），重启免重输
  - 登录态检测：启动时检查 token 有效性，无效时引导重新登录

- [ ] **F.11.a Gitee 深度集成**
  - 一键创建 Gitee 仓库（基于本地，自动 `git remote add origin`）
  - 列出我的 Gitee 仓库（按更新时间 / 名称排序，搜索过滤）
  - 在 Gitee 网页打开当前仓库（按钮 / 菜单项）
  - 查看 Gitee Issue / PR 列表（只读，详情跳网页）
  - Gitee 专属优化：clone 走国内 CDN、push/pull 失败重试更激进

- [ ] **F.11.b GitHub 深度集成**
  - 一键创建 GitHub 仓库（基于本地，可选 public / private / add README / add .gitignore）
  - 列出我的 GitHub 仓库（自己的 + 协作者身份下 starred）
  - 在 GitHub 网页打开当前仓库
  - 查看 GitHub Issue / PR 列表（带未读数）
  - GitHub 专属：支持 `https://x-access-token:TOKEN@github.com/xxx.git` 形式凭据注入

### 3.3 高级（第 5-8 周）—— 差异化

- [ ] **F.12 工作区**
  - 标签页多仓库并行
  - 拖拽文件到标签页切换仓库

- [ ] **F.13 撤销 / 重做**
  - 危险操作二次确认
  - 一键 `git reset --hard` 撤销（带时间窗口确认）
  - reflog 视图

- [ ] **F.14 钩子 (Hooks)**
  - 图形化编辑 pre-commit / post-commit 等钩子
  - 钩子执行日志

- [ ] **F.15 差异增强**
  - 按行 blame（谁改的）
  - 跨 commit 差异
  - 字符级 diff

- [ ] **F.16 LFS 大文件**
  - 检测 .gitattributes
  - LFS 跟踪 / 拉取进度

- [ ] **F.17 终端内嵌**
  - 内嵌 xterm.js 或 ConPTY（Windows）
  - 双向同步：GUI 操作 + 终端操作
  - **仅在用户主动开启时显示**（避免混乱）

### 3.4 打磨（持续）

- [ ] **F.18 设置**
  - 全局用户 name / email
  - 默认编辑器
  - HTTP 代理
  - SSH key 路径
  - 主题（亮 / 暗 / 跟随系统）
  - 语言（中文 / English）

- [ ] **F.19 系统集成**
  - 系统托盘：未提交变更提醒
  - 文件资源管理器右键菜单：「用 Gitmm 打开」
  - 开机自启（可选）

- [ ] **F.20 更新检查**
  - 检查 [osdepk.cn](http://osdepk.cn) 上的最新版本
  - 检测到新版本弹窗提示下载

---

## 4. 信息架构与界面设计

### 4.1 整体布局（Fluent Window）

```
┌──────────────────────────────────────────────────────────────────┐
│ [≡] Gitmm                                [— □ ×]            │ ← 标题栏
├──────────────────────────────────────────────────────────────────┤
│  📂 仓库  ⌂ 主页                                       [头像 ▾]  │ ← 顶栏
├────────────┬─────────────────────────────────────────────────────┤
│            │                                                     │
│  📋 文件   │  ┌─────────────────────────────────────────────┐    │
│  🌿 分支   │  │  src/main.py  M  +12 -3                     │    │
│  📜 日志   │  │  ─────────────────────────────────────────  │    │
│  ⚙ 设置   │  │  + import requests                          │    │
│            │  │  + def fetch(): ...                         │    │
│            │  │  - # TODO: fix                              │    │
│            │  └─────────────────────────────────────────────┘    │
│            │                                                     │
│            │  提交信息:                                          │
│            │  ┌──────────────────────────────────────────────┐   │
│            │  │ feat: add fetch helper                      │   │
│            │  └──────────────────────────────────────────────┘   │
│            │  [✓ 提交]  [✓ 提交并推送]  [⤴ 推送]  [⤵ 拉取]      │
└────────────┴─────────────────────────────────────────────────────┘
```

### 4.2 主页（无仓库时）

- 居中显示 Logo + 「打开本地仓库」「克隆远程仓库」「新建仓库」三个大按钮
- 下方显示「最近打开的仓库」卡片网格（缩略图 + 路径 + 最后提交时间）
- 右上角「设置」入口

### 4.3 文件视图（核心）

左侧 4 状态分组：
- 🟢 已暂存 (Staged)
- 🟡 已修改 (Modified)
- 🔴 未跟踪 (Untracked)
- ⚪ 已删除 (Deleted)

每个文件右侧操作：暂存 / 取消暂存 / 还原 / 查看 diff

### 4.4 分支图（核心亮点）

- 横向 DAG 布局，提交节点圆形 + 颜色（按 author 区分）
- 鼠标 hover 显示 commit 摘要
- 双击节点 checkout
- 右键菜单：revert / cherry-pick / 创建分支 / 创建标签

### 4.5 视觉规范

| 元素 | 颜色 (Light) | 颜色 (Dark) |
|------|--------------|-------------|
| 背景 | `#FAFAFA` | `#1F1F1F` |
| 强调色 | `#0078D4` (Fluent Blue) | `#4CC2FF` |
| 成功 | `#107C10` | `#6CCB5F` |
| 警告 | `#B26B00` | `#FCE100` |
| 错误 | `#C42B1C` | `#FF99A4` |
| 状态色 | 绿/黄/红/灰 Fluent 调色板 | 同色降低饱和度 |

字体：`Segoe UI Variable`（Win11）、`Microsoft YaHei UI`（中文）

### 4.6 图标
- 使用 [Fluent UI System Icons](https://github.com/microsoft/fluentui-system-icons) SVG 集合
- 自带 16/20/24/28/32 五种尺寸
- 单色，可通过 `currentColor` 着色

---

## 5. 项目结构

```
Gitmm/
├── pyproject.toml              # 依赖 + 打包
├── requirements.txt
├── README.md
├── LICENSE                     # MIT
├── main.py                     # 入口
├── app/
│   ├── __init__.py
│   ├── main_window.py          # FluentWindow 主窗口
│   ├── config.py               # 配置管理
│   ├── logger.py               # 日志
│   └── signals.py              # 全局 Qt 信号总线
│
├── core/                       # 与 UI 解耦的业务逻辑
│   ├── __init__.py
│   ├── git_engine/
│   │   ├── __init__.py
│   │   ├── command.py          # subprocess 调 git 命令
│   │   ├── parser.py           # 输出解析
│   │   ├── status.py           # 仓库状态
│   │   ├── diff.py             # diff 解析
│   │   ├── log.py              # 提交日志
│   │   ├── branch.py           # 分支
│   │   ├── remote.py           # 远程操作
│   │   ├── stash.py
│   │   ├── tag.py
│   │   └── merge.py            # 冲突标记解析
│   ├── platform/               # 双平台抽象层（Gitee + GitHub）
│   │   ├── __init__.py
│   │   ├── base.py              # PlatformClient 抽象基类
│   │   ├── detector.py          # 从 remote URL 识别平台
│   │   ├── registry.py          # 平台注册表 / 工厂方法
│   │   ├── models.py            # Repo / User / Issue 等统一数据模型
│   │   ├── gitee/
│   │   │   ├── __init__.py
│   │   │   ├── client.py        # GiteeClient 实现
│   │   │   └── auth.py          # Gitee PAT 存储
│   │   └── github/
│   │       ├── __init__.py
│   │       ├── client.py        # GitHubClient 实现
│   │       └── auth.py          # GitHub PAT 存储
│   ├── ssh/
│   │   ├── __init__.py
│   │   └── key_manager.py      # SSH 密钥生成 / 添加
│   └── credential/
│       ├── __init__.py
│       └── keyring_store.py    # Windows 凭据管理（多平台命名空间）
│
├── ui/                         # PySide6 + Fluent Widgets
│   ├── __init__.py
│   ├── pages/
│   │   ├── home.py             # 主页（无仓库状态）
│   │   ├── repo.py             # 仓库主视图
│   │   ├── commits.py          # 提交历史 / DAG
│   │   ├── branches.py
│   │   ├── settings.py
│   │   ├── accounts.py         # 平台账号管理（Gitee + GitHub 标签页）
│   │   └── about.py
│   ├── components/             # 自定义复合组件
│   │   ├── platform_picker.py  # 平台选择下拉框组件
│   │   ├── diff_viewer.py
│   │   ├── branch_graph.py
│   │   ├── file_tree.py
│   │   ├── commit_node.py
│   │   ├── progress_overlay.py
│   │   └── toast.py
│   ├── dialogs/
│   │   ├── clone.py            # 克隆（含平台选择）
│   │   ├── create_repo.py      # 创建仓库（含平台选择 + 平台特定选项）
│   │   ├── commit.py
│   │   ├── merge_conflict.py
│   │   ├── auth.py             # PAT 输入（Gitee / GitHub 通用）
│   │   └── progress.py
│   ├── resources/
│   │   ├── icons/              # SVG 图标
│   │   ├── images/             # 启动图
│   │   ├── fonts/              # 嵌入字体（可选）
│   │   └── styles/             # QSS
│   │       ├── light.qss
│   │       ├── dark.qss
│   │       └── custom.qss
│   └── workers/                # 后台线程
│       ├── git_worker.py       # QThread 调 git 命令
│       ├── network_worker.py
│       └── progress_worker.py
│
├── tests/
│   ├── unit/
│   │   ├── test_git_command.py
│   │   ├── test_parser.py
│   │   ├── test_platform_detector.py
│   │   ├── test_gitee_client.py
│   │   ├── test_github_client.py
│   │   └── test_keyring_store.py
│   ├── integration/
│   │   └── test_dual_platform_flow.py
│   └── fixtures/
│       ├── sample_repo/        # 测试用 git 仓库
│       ├── gitee_responses/    # 录制的 Gitee API 响应 JSON
│       └── github_responses/   # 录制的 GitHub API 响应 JSON
│
├── scripts/
│   ├── build.py                # PyInstaller 打包
│   ├── dev.py                  # 开发启动
│   └── release.py              # 发版
│
└── docs/
    ├── architecture.md
    ├── api.md
    └── screenshots/
```

---

## 6. 关键模块设计

### 6.1 Git Engine —— 命令执行核心

**核心原则**：所有 Git 操作通过 `subprocess` 调系统 `git` 命令，**绝不解析 stderr 来决定行为**（不同版本行为可能不同）。

```python
# core/git_engine/command.py
from dataclasses import dataclass
from typing import List, Optional
import subprocess

@dataclass
class GitResult:
    returncode: int
    stdout: str
    stderr: str
    cmd: List[str]

class GitCommand:
    def __init__(self, repo_path: str, git_binary: str = "git"):
        self.repo_path = repo_path
        self.git_binary = git_binary

    def run(
        self,
        args: List[str],
        *,
        cwd: Optional[str] = None,
        env: Optional[dict] = None,
        input_data: Optional[str] = None,
        timeout: int = 60,
        check: bool = True,
    ) -> GitResult:
        """执行 git 命令并捕获输出"""
        cmd = [self.git_binary] + args
        try:
            result = subprocess.run(
                cmd,
                cwd=cwd or self.repo_path,
                env={**__import__("os").environ, **(env or {})},
                input=input_data,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
            )
        except subprocess.TimeoutExpired as e:
            raise GitTimeoutError(cmd, timeout) from e
        except FileNotFoundError as e:
            raise GitNotFoundError() from e

        git_result = GitResult(
            returncode=result.returncode,
            stdout=result.stdout,
            stderr=result.stderr,
            cmd=cmd,
        )
        if check and result.returncode != 0:
            raise GitCommandError(git_result)
        return git_result
```

**关键设计点**：
1. **统一异常**：`GitCommandError` 携带 cmd / stdout / stderr，前端做友好提示
2. **超时保护**：默认 60s，clone / push 可单独设置 5min
3. **字符编码**：UTF-8 + `errors="replace"`，避免 Windows 中文路径乱码
4. **环境变量**：可注入 `GIT_TERMINAL_PROMPT=0`、`GIT_ASKPASS` 等

### 6.2 Worker 线程模式

**所有 Git 命令都在后台线程跑**，主线程只更新 UI：

```python
# ui/workers/git_worker.py
from PySide6.QtCore import QThread, Signal

class GitWorker(QThread):
    progress = Signal(str)              # 进度文本
    finished_with_result = Signal(object)  # 成功 + 数据
    failed = Signal(str)                # 失败 + 错误信息

    def __init__(self, command: GitCommand, args: list):
        super().__init__()
        self.command = command
        self.args = args

    def run(self):
        try:
            result = self.command.run(self.args, check=False)
            if result.returncode == 0:
                self.finished_with_result.emit(result)
            else:
                self.failed.emit(self._humanize_error(result))
        except GitTimeoutError:
            self.failed.emit("操作超时，请检查网络或重试")
        except GitNotFoundError:
            self.failed.emit("未检测到 git，请先安装 Git for Windows")
        except Exception as e:
            self.failed.emit(f"未知错误：{e}")
```

**前端使用**：
```python
worker = GitWorker(self.git, ["push", "origin", "main"])
worker.progress.connect(self.status_bar.showMessage)
worker.failed.connect(self._show_error_toast)
worker.finished_with_result.connect(self._on_push_done)
self._active_workers.append(worker)  # 防止 GC
worker.finished.connect(lambda: self._active_workers.remove(worker))
worker.start()
```

### 6.3 错误信息本地化

`git` 命令的英文错误对新手不友好，需要中文化：

```python
# core/git_engine/messages.py
ERROR_MAP = [
    (r"fatal: not a git repository", "当前文件夹不是 Git 仓库"),
    (r"error: failed to push some refs", "推送被拒绝：远程有新的提交，请先拉取"),
    (r"CONFLICT \(.*?\): Merge conflict in (.+)", r"合并冲突：文件 \1"),
    (r"Please tell me who you are", "请先在「设置 → 用户」中配置用户名和邮箱"),
    (r"Permission denied \(publickey\)", "SSH 认证失败：检查密钥或改用 HTTPS"),
    (r"Could not resolve host", "网络错误：无法连接到远程服务器"),
    (r"Authentication failed", "认证失败：用户名或密码错误"),
]

def humanize(stderr: str) -> str:
    for pattern, msg in ERROR_MAP:
        if re.search(pattern, stderr, re.IGNORECASE):
            return msg
    return f"操作失败：{stderr[:200]}"
```

### 6.4 平台 API 集成（Gitee + GitHub 双平台）

**统一用 REST API + 个人访问令牌 (PAT)**，不碰 OAuth 复杂流程。
**所有 UI 看到的都是统一接口**，由 `PlatformClient` 抽象基类负责屏蔽差异。

#### 6.4.1 抽象基类

```python
# core/platform/base.py
from abc import ABC, abstractmethod
from typing import List, Optional
from .models import User, Repo, Issue, PullRequest

class PlatformClient(ABC):
    """所有平台必须实现的接口；UI 层只跟它打交道。"""

    name: str            # "gitee" / "github"
    display_name: str    # "Gitee" / "GitHub"
    web_base: str        # "https://gitee.com" / "https://github.com"
    api_base: str        # 平台 API 根地址

    def __init__(self, token: str):
        self.session = requests.Session()
        self._apply_auth(token)

    @abstractmethod
    def _apply_auth(self, token: str) -> None: ...

    # ===== 账号 =====
    @abstractmethod
    def get_user(self) -> User: ...

    # ===== 仓库 =====
    @abstractmethod
    def list_repos(self, visibility: str = "all", page: int = 1,
                   per_page: int = 100) -> List[Repo]: ...

    @abstractmethod
    def create_repo(self, name: str, *, private: bool = False,
                    description: str = "", auto_init: bool = False) -> Repo: ...

    @abstractmethod
    def get_repo(self, owner: str, name: str) -> Repo: ...

    @abstractmethod
    def delete_repo(self, owner: str, name: str) -> None: ...

    # ===== Issue / PR =====
    @abstractmethod
    def list_issues(self, owner: str, name: str, state: str = "open") -> List[Issue]: ...

    @abstractmethod
    def list_pull_requests(self, owner: str, name: str, state: str = "open") -> List[PullRequest]: ...

    # ===== URL 拼接 =====
    def repo_web_url(self, owner: str, name: str) -> str:
        return f"{self.web_base}/{owner}/{name}"

    def clone_url(self, owner: str, name: str) -> str:
        return f"{self.web_base}/{owner}/{name}.git"

    # ===== 内部请求 =====
    def _get(self, path: str, **kw) -> dict:
        r = self.session.get(self.api_base + path, timeout=15, **kw)
        r.raise_for_status()
        return r.json()

    def _post(self, path: str, **kw) -> dict:
        r = self.session.post(self.api_base + path, timeout=15, **kw)
        r.raise_for_status()
        return r.json()

    def _delete(self, path: str, **kw) -> None:
        r = self.session.delete(self.api_base + path, timeout=15, **kw)
        r.raise_for_status()
```

#### 6.4.2 Gitee 实现

```python
# core/platform/gitee/client.py
from ..base import PlatformClient
from ..models import User, Repo, Issue, PullRequest

class GiteeClient(PlatformClient):
    name = "gitee"
    display_name = "Gitee"
    web_base = "https://gitee.com"
    api_base = "https://gitee.com/api/v5"

    def _apply_auth(self, token: str) -> None:
        self.session.headers.update({
            "Authorization": f"token {token}",
            "Content-Type": "application/json; charset=utf-8",
        })

    def get_user(self) -> User:
        data = self._get("/user")
        return User(
            id=data["id"], login=data["login"], name=data.get("name") or "",
            email=data.get("email") or "", avatar_url=data.get("avatar_url") or "",
            platform=self.name,
        )

    def list_repos(self, visibility="all", page=1, per_page=100) -> List[Repo]:
        items = self._get("/user/repos", params={
            "visibility": visibility, "page": page, "per_page": per_page, "sort": "updated",
        })
        return [self._to_repo(it) for it in items]

    def create_repo(self, name, *, private=False, description="", auto_init=False) -> Repo:
        data = self._post("/user/repos", json={
            "name": name, "private": private, "description": description, "auto_init": auto_init,
        })
        return self._to_repo(data)

    # ... 其余方法略，按 Gitee API 文档实现
    def _to_repo(self, data: dict) -> Repo:
        return Repo(
            id=data["id"], name=data["name"], full_name=data["full_name"],
            owner=data["owner"]["login"], description=data.get("description") or "",
            private=data["private"], default_branch=data["default_branch"],
            html_url=data["html_url"], clone_url=data["clone_url"],
            ssh_url=data["ssh_url"], updated_at=data["updated_at"],
            platform=self.name,
        )
```

#### 6.4.3 GitHub 实现

```python
# core/platform/github/client.py
from ..base import PlatformClient
from ..models import User, Repo, Issue, PullRequest

class GitHubClient(PlatformClient):
    name = "github"
    display_name = "GitHub"
    web_base = "https://github.com"
    api_base = "https://api.github.com"

    def __init__(self, token: str):
        super().__init__(token)
        # GitHub 要求显式版本头
        self.session.headers["Accept"] = "application/vnd.github+json"
        self.session.headers["X-GitHub-Api-Version"] = "2022-11-28"

    def _apply_auth(self, token: str) -> None:
        self.session.headers["Authorization"] = f"Bearer {token}"

    def get_user(self) -> User:
        data = self._get("/user")
        return User(
            id=data["id"], login=data["login"], name=data.get("name") or "",
            email=data.get("email") or "", avatar_url=data.get("avatar_url") or "",
            platform=self.name,
        )

    def list_repos(self, visibility="all", page=1, per_page=100) -> List[Repo]:
        # GitHub 用 affiliation 替代 visibility
        aff = "owner" if visibility == "private" else visibility
        items = self._get("/user/repos", params={
            "affiliation": aff, "page": page, "per_page": per_page, "sort": "updated",
        })
        return [self._to_repo(it) for it in items]

    def create_repo(self, name, *, private=False, description="", auto_init=False) -> Repo:
        data = self._post("/user/repos", json={
            "name": name, "private": private, "description": description, "auto_init": auto_init,
        })
        return self._to_repo(data)

    def _to_repo(self, data: dict) -> Repo:
        return Repo(
            id=data["id"], name=data["name"], full_name=data["full_name"],
            owner=data["owner"]["login"], description=data.get("description") or "",
            private=data["private"], default_branch=data["default_branch"],
            html_url=data["html_url"], clone_url=data["clone_url"],
            ssh_url=data["ssh_url"], updated_at=data["updated_at"],
            platform=self.name,
        )

    def list_pull_requests(self, owner, name, state="open") -> List[PullRequest]:
        # GitHub 用 /pulls 端点（Gitee 用 /pulls 也支持但参数名不同）
        items = self._get(f"/repos/{owner}/{name}/pulls", params={"state": state})
        return [PullRequest(
            id=it["number"], title=it["title"], state=it["state"],
            html_url=it["html_url"], author=it["user"]["login"],
            created_at=it["created_at"], platform=self.name,
        ) for it in items]
```

#### 6.4.4 平台注册表与工厂

```python
# core/platform/registry.py
from typing import Dict, Type
from .base import PlatformClient
from .gitee.client import GiteeClient
from .github.client import GitHubClient

_REGISTRY: Dict[str, Type[PlatformClient]] = {
    "gitee": GiteeClient,
    "github": GitHubClient,
}

def get_platform_class(name: str) -> Type[PlatformClient]:
    if name not in _REGISTRY:
        raise ValueError(f"不支持的平台：{name}（已知：{list(_REGISTRY)}）")
    return _REGISTRY[name]

def all_platforms() -> list[str]:
    return list(_REGISTRY.keys())
```

#### 6.4.5 URL 自动识别

```python
# core/platform/detector.py
import re
from typing import Optional

_PATTERNS = [
    ("gitee",  re.compile(r"(?:^|@)gitee\.com[:/]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", re.I)),
    ("github", re.compile(r"(?:^|@)github\.com[:/]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", re.I)),
]

def detect_platform(url: str) -> Optional[str]:
    """从 remote URL 自动识别平台，返回 'gitee' / 'github' / None。"""
    for name, pat in _PATTERNS:
        if pat.search(url):
            return name
    return None

def parse_repo_url(url: str) -> Optional[tuple[str, str, str]]:
    """返回 (platform, owner, repo)，识别失败返回 None。"""
    for name, pat in _PATTERNS:
        m = pat.search(url)
        if m:
            return name, m.group(1), m.group(2)
    return None
```

#### 6.4.6 PAT 存储（多平台命名空间）

```python
# core/credential/keyring_store.py
import keyring
from typing import Dict, Optional

SERVICE = "Gitmm"  # Windows 凭据管理器里的「Internet 或网络地址」

def _key(platform: str, account: str = "default") -> str:
    return f"{platform}:{account}"

def save_token(platform: str, token: str, account: str = "default") -> None:
    keyring.set_password(SERVICE, _key(platform, account), token)

def load_token(platform: str, account: str = "default") -> Optional[str]:
    return keyring.get_password(SERVICE, _key(platform, account))

def delete_token(platform: str, account: str = "default") -> None:
    try:
        keyring.delete_password(SERVICE, _key(platform, account))
    except keyring.errors.PasswordDeleteError:
        pass

def list_accounts() -> Dict[str, list[str]]:
    """枚举所有已保存的 (platform, account) 组合。"""
    result: Dict[str, list[str]] = {}
    for cred in keyring.get_credential(SERVICE, None) or []:
        # 解析 username 形如 "gitee:default" / "github:work"
        if ":" in cred.username:
            plat, acc = cred.username.split(":", 1)
            result.setdefault(plat, []).append(acc)
    return result
```

**存储后 Windows 凭据管理器里的条目长这样**：
```
Internet 地址: Gitmm
用户名:         gitee:default
密码:           *****（Gitee PAT）
```

```
Internet 地址: Gitmm
用户名:         github:work
密码:           *****（GitHub PAT，账号名 work 区分多账号）
```

> 一个 Gitmm 服务名下挂多个 (平台, 账号) 对，**互不干扰**。

### 6.5 配置管理

```python
# app/config.py
from pydantic import BaseModel
from pathlib import Path

class UserConfig(BaseModel):
    name: str = ""
    email: str = ""

class AppearanceConfig(BaseModel):
    theme: str = "auto"  # light / dark / auto
    language: str = "zh_CN"

class AppConfig(BaseModel):
    user: UserConfig = UserConfig()
    appearance: AppearanceConfig = AppearanceConfig()
    default_clone_dir: str = str(Path.home() / "Gitmm")
    last_repos: list[str] = []  # 最近打开

CONFIG_PATH = Path.home() / ".gitmm" / "config.json"

def load_config() -> AppConfig:
    if CONFIG_PATH.exists():
        return AppConfig.model_validate_json(CONFIG_PATH.read_text(encoding="utf-8"))
    return AppConfig()

def save_config(cfg: AppConfig):
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(cfg.model_dump_json(indent=2), encoding="utf-8")
```

---

## 7. 关键交互流程

### 7.1 克隆仓库

```
[主页] → 点「克隆远程仓库」
        ↓
[对话框] 输入 URL + 目标路径 + 分支
        ↓
[进度对话框] 实时显示：
  - "正在连接 gitee.com ..."
  - "正在接收对象 1234/5678 (43%)"
  - "正在 delta 压缩 ..."
  - "完成"
        ↓
[主页] 克隆成功后自动打开该仓库
```

进度解析（关键！）：
```python
# git clone 输出解析
# Receiving objects:  45% (234/520), 1.23 MiB | 2.45 MiB/s
# Resolving deltas:  100% (123/123), done.
PATTERN = re.compile(r"(\w[\w\s]+):\s+(\d+)%(?: \((\d+)/(\d+)\))?")
```

### 7.2 提交 + 推送

```
[仓库视图] 修改文件 → 文件树自动刷新
         ↓
[点击「提交」按钮]
         ↓
[提交对话框] 多行 message 输入
         - 标题 (必填)
         - 详细描述 (可选, Markdown 预览)
         - 选项：✓ 提交后自动推送
         ↓
[后台] git add -A → git commit → git push
         ↓
[Toast 通知] 成功 / 失败 + 详细日志按钮
```

### 7.3 合并冲突解决

```
[拉取后检测到冲突] → 弹窗：「3 个文件有冲突」
         ↓
[冲突文件列表] 选中文件
         ↓
[三栏对比]  本地 | 合并结果 | 远程
         - 冲突块高亮
         - 「用本地」「用远程」「保留双方」按钮
         ↓
[全部解决] → 自动 stage + 提示 commit merge
```

---

## 8. 视觉与交互细节

### 8.1 主题切换

```python
from qfluentwidgets import setTheme, Theme
from darkdetect import isDark

def apply_theme(theme: str):
    if theme == "auto":
        setTheme(Theme.DARK if isDark() else Theme.LIGHT)
    elif theme == "dark":
        setTheme(Theme.DARK)
    else:
        setTheme(Theme.LIGHT)
```

监听系统主题变化（Windows）：
```python
# 使用 win32api 监听 WM_SETTINGCHANGE
# 或简单的 QTimer 轮询（30s 一次）
```

### 8.2 动画与反馈
- 加载状态：Fluent `IndeterminateProgressRing`
- 进度条：Fluent `ProgressBar` + 百分比文字
- 操作完成：`InfoBar.success()` 顶部下滑通知
- 操作失败：`InfoBar.error()` + 「查看日志」按钮
- 危险操作：二次确认 + 倒计时按钮（5s 后才可点）

### 8.3 快捷键

| 快捷键 | 操作 |
|--------|------|
| `Ctrl+O` | 打开本地仓库 |
| `Ctrl+Shift+O` | 克隆远程仓库 |
| `Ctrl+Enter` | 提交（暂存 + commit） |
| `Ctrl+Shift+Enter` | 提交并推送 |
| `Ctrl+P` | 推送 |
| `Ctrl+Shift+P` | 拉取 |
| `Ctrl+Shift+B` | 切换分支 |
| `Ctrl+L` | 跳到日志 |
| `Ctrl+,` | 设置 |
| `F5` | 刷新状态 |
| `Esc` | 取消当前操作 |

### 8.4 拖拽支持
- 拖文件夹到主窗口 → 打开为仓库
- 拖 `.git` 文件夹 → 打开其父目录
- 拖远程 URL 到主窗口 → 弹出克隆对话框

---

## 9. 性能与稳定性

### 9.1 性能
- **大仓库**：状态查询走 `git status -uno -z` + 后台线程，不阻塞 UI
- **大文件 diff**：> 1MB 提示用户「在外部编辑器中打开」
- **提交历史**：分页加载（每页 200 条）
- **分支图**：DAG 节点虚拟化（只渲染视口内）

### 9.2 稳定性
- 所有 git 命令超时保护（默认 60s，特殊操作可调）
- Worker 线程异常不能 crash 主线程：try/except 包住
- 文件操作（读 .git/index）失败时优雅降级
- 网络操作失败重试：最多 3 次，指数退避
- 写操作（commit / push）失败时**保留现场**，不丢失改动

### 9.3 安全
- **绝不**把 PAT / 密码写入配置或日志
- 写日志时**掩码**敏感信息（`https://xxx:TOKEN@xxx` → `https://***@xxx`）
- 危险命令（reset --hard、clean -fd）必须二次确认
- 子进程环境清理：不传 HOME 之外的敏感变量

---

## 10. 测试策略

### 10.1 单元测试
- `core/git_engine/` 全部覆盖
- 用 `pytest + tmp_path` 在临时目录建真实 git 仓库测试
- 边界场景：空仓库、冲突、子模块、bare 仓库、大文件

### 10.2 集成测试
- 启动 GUI → 模拟用户操作 → 验证结果
- 用 `pytest-qt` 驱动 Qt 事件循环
- 截图回归测试（关键页面）

### 10.3 兼容性测试
- Windows 10 (21H2+)
- Windows 11
- Python 3.10 / 3.11 / 3.12
- Git 2.30+ / 2.40+ / 最新版

---

## 11. 打包与安装包制作

> 本节覆盖两件事：**① PyInstaller 把 Python 打成 exe**；**② 用 Inno Setup 把 exe 包成**带安装向导、桌面快捷方式、开始菜单、卸载项的**专业安装程序**。
> 两步合起来才是一个能发给用户用的「奶蛙管理安装包.exe」。

### 11.0 图标规范

| 项目 | 路径 / 规格 |
|------|------------|
| 源图标（PNG） | `app/resources/icons/app.png`（设计稿 1024×1024） |
| Windows ICO | `app/resources/icons/app.ico`（含 16/24/32/48/64/128/256 七种尺寸） |
| 安装包侧栏图 | `app/resources/images/installer-sidebar.bmp`（164×314，24-bit） |
| 安装包顶部图 | `app/resources/images/installer-header.bmp`（55×164） |
| 卸载图标 | 复用 `app.ico` |
| 应用启动闪屏 | 可选（PyInstaller `--splash`） |

**icon 转换脚本**（[scripts/build_icon.py](file:///e:/Program/Gitmm/scripts/build_icon.py)）：

```python
"""把 app.png 转成多尺寸 app.ico"""
from PIL import Image
import sys, os

src = sys.argv[1] if len(sys.argv) > 1 else "app/resources/icons/app.png"
dst = sys.argv[2] if len(sys.argv) > 2 else "app/resources/icons/app.ico"
sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
img = Image.open(src)
img.save(dst, format="ICO", sizes=sizes)
print(f"OK: {dst}")
```

**快捷方式图标**最终都引用 `app.ico`，从 exe 主图标继承，**不会出现无图标 / 默认丑图标的情况**。

### 11.1 PyInstaller 配置

> 输出：`dist/Gitmm/Gitmm.exe`（**onedir 模式**，启动快、便于调试）

**入口脚本** [scripts/build.py](file:///e:/Program/Gitmm/scripts/build.py)：

```python
"""打包 Gitmm 成 onedir 目录。"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist" / "Gitmm"
BUILD = ROOT / "build"
SPEC = ROOT / "Gitmm.spec"
ICON = ROOT / "app" / "resources" / "icons" / "app.ico"

def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    if BUILD.exists():
        shutil.rmtree(BUILD)
    SPEC.unlink(missing_ok=True)

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "main.py",
        "--name=Gitmm",
        "--noconfirm",
        "--clean",
        "--windowed",                  # GUI 不弹控制台
        "--onedir",                    # ★ 用 onedir，启动比 onefile 快
        f"--icon={ICON}",              # exe 主图标
        "--add-data=app/resources;app/resources",
        "--collect-all=qfluentwidgets",
        "--collect-all=PySide6",
        "--collect-submodules=keyring.backends",
        "--hidden-import=keyring.backends.Windows",
        "--splash=app/resources/images/splash.png",  # 可选启动图
        # 排除无用包，减小体积
        "--exclude-module=tkinter",
        "--exclude-module=matplotlib",
        "--exclude-module=numpy.tests",
        "--exclude-module=pytest",
    ]
    subprocess.check_call(cmd, cwd=ROOT)
    print(f"\n✅ 产物：{DIST}/Gitmm.exe")

if __name__ == "__main__":
    main()
```

**spec 文件**（首次运行后生成，**之后手工调优**）：

```python
# Gitmm.spec（生成后手改以下片段）
a = Analysis(
    ['main.py'],
    datas=[('app/resources', 'app/resources')],
    hiddenimports=['keyring.backends.Windows'],
    excludes=['tkinter', 'matplotlib', 'numpy.tests', 'pytest'],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Gitmm',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,                       # ★ UPX 压缩
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,                  # 不弹控制台
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='app/resources/icons/app.ico',
    version='app/version_info.txt', # 资源版本号
)
coll = COLLECT(
    exe, a.binaries, a.zipfiles, a.datas,
    strip=False, upx=True, upx_exclude=[], name='Gitmm',
)
```

**资源版本** [app/version_info.txt](file:///e:/Program/Gitmm/app/version_info.txt)：

```python
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=(1, 0, 0, 0),
    prodvers=(1, 0, 0, 0),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable('040904B0', [
        StringStruct('CompanyName', 'osdepk'),
        StringStruct('FileDescription', 'Gitmm - 奶蛙的 Git 工具'),
        StringStruct('FileVersion', '1.0.0.0'),
        StringStruct('InternalName', 'Gitmm'),
        StringStruct('OriginalFilename', 'Gitmm.exe'),
        StringStruct('ProductName', 'Gitmm'),
        StringStruct('ProductVersion', '1.0.0.0'),
        StringStruct('LegalCopyright', 'Copyright (c) 2026 osdepk'),
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [2052, 1200])])  # 2052=中文
  ]
)
```

> 📌 **不签名**：个人项目 + 自签名证书可后续加。
> 首次启动 SmartScreen 警告时引导用户「更多信息 → 仍要运行」。

### 11.2 安装包制作（Inno Setup）

> 选 **Inno Setup** 而不是 NSIS，原因是：
> - ✅ 原生支持中文（自带 ChineseSimplified.isl，**不出现 UI 乱码**）
> - ✅ Pascal 脚本可写高级逻辑（检测 git、检测 .NET 等）
> - ✅ 启动快、安装包小、Win7~Win11 全兼容
> - ✅ 社区成熟，PyInstaller 文档示例多

**安装依赖**：

```powershell
# 用 choco 安装
choco install innosetup -y
# 或下载：https://jrsoftware.org/isdl.php
# 验证：
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" /?  # 应该输出帮助
```

**ISS 脚本** [deployment/installer/Gitmm.iss](file:///e:/Program/Gitmm/deployment/installer/Gitmm.iss)：

```iss
; ============================================================
;  Gitmm 安装包脚本
;  作者：osdepk <898838164@qq.com>
;  编译：ISCC.exe Gitmm.iss
; ============================================================

#define MyAppName "Gitmm"
#define MyAppDisplayName "Gitmm - 奶蛙的 Git 工具"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "osdepk"
#define MyAppURL "https://gitee.com/osdepk"
#define MyAppExeName "Gitmm.exe"
#define MyAppCopyright "Copyright (c) 2026 osdepk"

[Setup]
; ===== 基本信息 =====
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}      ; 唯一 GUID, 不要改
AppName={#MyAppName}
AppDisplayName={#MyAppDisplayName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppDisplayName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
AppCopyright={#MyAppCopyright}
; ===== 路径 =====
DefaultDirName={autopf}\{#MyAppName}                  ; C:\Program Files\Gitmm
DefaultGroupName={#MyAppDisplayName}
; ===== 图标（全部用 app.ico）=====
SetupIconFile=..\app\resources\icons\app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppDisplayName}
; ===== 压缩与输出 =====
OutputDir=..\dist\installer
OutputBaseFilename=Gitmm-{#MyAppVersion}-Setup
;Compression=lzma2/ultra64
;SolidCompression=yes
Compression=lzma
SolidCompression=yes
; ===== 权限 =====
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
; ===== 兼容性 =====
MinVersion=10.0                                 ; 最低 Win10
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; ===== 杂项 =====
DisableProgramGroupPage=yes
AllowNoIcons=yes
; 卸载前确认
Uninstallable=yes
CloseApplicationsFilter=exe,md5
; 主题（Win11）—— 需要 Inno Setup 6.2+
; WizardStyle=modern
[Languages]
Name: "chinesesimp"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"
;Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加任务："; Flags: checkedalone
Name: "quicklaunchicon"; Description: "创建快速启动栏快捷方式"; GroupDescription: "附加任务："; Flags: unchecked
Name: "fileassoc"; Description: "关联 .git 仓库目录（双击 Gitmm.bat 打开）"; GroupDescription: "附加任务："

[Files]
; PyInstaller onedir 产物
Source: "..\dist\Gitmm\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; 注意：PyInstaller onedir 已经包含 exe 和所有 dll/pyc，这里只搬运

[Dirs]
; 创建日志/缓存目录
Name: "{app}\logs"
Name: "{app}\cache"

[Icons]
; 开始菜单快捷方式（用 app.ico）
Name: "{group}\{#MyAppDisplayName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
; 桌面快捷方式
Name: "{commondesktop}\{#MyAppDisplayName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
; 快速启动栏
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\{#MyAppDisplayName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: quicklaunchicon
; 卸载项
Name: "{group}\{cm:UninstallProgram,{#MyAppDisplayName}}"; Filename: "{uninstallexe}"; IconFilename: "{uninstallexe}"

[Registry]
; 注册到「已安装程序」列表
Root: HKLM; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{#MyAppName}_is1"; Flags: uninsdeletekey

[Run]
; 安装完成后是否启动
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppDisplayName}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; 卸载时清理
Type: filesandordirs; Name: "{app}\cache"
Type: filesandordirs; Name: "{app}\logs"
; 保留用户配置（不删 logs 之外的东西）
; 真正全删：Type: filesanddirs; Name: "{app}"

[Messages]
; 自定义部分中文文案，避免翻译生硬
BeveledLabel=奶蛙的 Git 工具  |  osdepk  © 2026

[Code]
// ===== 安装前检查 =====
function InitializeSetup(): Boolean;
var
  ResultCode: Integer;
begin
  // 检查 git 是否存在
  if not Exec('cmd.exe', '/c where git', '', SW_HIDE, ewWaitUntilTerminated, ResultCode) or (ResultCode <> 0) then
  begin
    if MsgBox('未检测到 Git for Windows。' + #13#10 +
              'Gitmm 需要 Git 才能运行。' + #13#10#13#10 +
              '是否打开下载页面？',
              mbConfirmation, MB_YESNO) = IDYES then
    begin
      ShellExec('open', 'https://git-scm.com/download/win', '', '', SW_SHOWNORMAL, ResultCode);
    end;
    // 不强制中断，提示用户也可以装好 git 再启动 Gitmm
  end;
  Result := True;
end;

// ===== 卸载前关闭进程 =====
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
  begin
    // 强制关闭正在运行的实例，避免文件被占用
    Exec('taskkill.exe', '/F /IM {#MyAppExeName}', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  end;
end;
```

**编译命令**（`scripts/build_installer.py`）：

```python
"""调用 ISCC.exe 编译 Inno Setup 脚本。"""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ISS = ROOT / "deployment" / "installer" / "Gitmm.iss"
ISCC_CANDIDATES = [
    r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    r"C:\Program Files\Inno Setup 6\ISCC.exe",
]

def find_iscc():
    for p in ISCC_CANDIDATES:
        if Path(p).exists():
            return p
    raise FileNotFoundError("找不到 ISCC.exe，请先安装 Inno Setup 6")

def main():
    iscc = find_iscc()
    print(f"Using: {iscc}")
    subprocess.check_call([iscc, str(ISS)])
    out = ROOT / "dist" / "installer" / f"Gitmm-Setup.exe"
    print(f"\n✅ 安装包：{out}")

if __name__ == "__main__":
    main()
```

### 11.3 端到端打包流程

```powershell
# 1. 准备图标（PNG → ICO）
python scripts/build_icon.py

# 2. PyInstaller 打成 onedir
python scripts/build.py
# → dist/Gitmm/Gitmm.exe

# 3. 跑一下冷启动测试（确保图标显示正常）
.\dist\Gitmm\Gitmm.exe
# 检查：任务栏图标、窗口标题栏图标、Alt+Tab 缩略图是否都是奶蛙图标

# 4. 跑干净环境测试（在虚拟机或 sandboxie）
# 卸载旧版 → 双击安装新版本 → 桌面 / 开始菜单 / 卸载列表 都有图标
# 安装路径、git 检测、首次启动都正常

# 5. Inno Setup 包成安装包
python scripts/build_installer.py
# → dist/installer/Gitmm-1.0.0-Setup.exe

# 6. 上传到 gitee / 网盘
```

### 11.4 安装包交付物清单

最终发给用户的目录结构：

```
Gitmm-1.0.0-Setup.exe       ← 唯一交付物，约 90MB
```

安装后：

```
C:\Program Files\Gitmm\
├── Gitmm.exe                ← 主程序（图标 = app.ico）
├── Qt6*.dll / PySide6\*.pyd    ← 依赖
├── app/resources/                ← 资源
├── _internal/                   ← PyInstaller 内部
└── logs/, cache/                 ← 运行期产生

桌面:
🖥️ Gitmm - 奶蛙的 Git 工具.lnk     ← 图标 = app.ico

开始菜单:
📂 Gitmm - 奶蛙的 Git 工具\
   ├── Gitmm - 奶蛙的 Git 工具
   └── 卸载 Gitmm - 奶蛙的 Git 工具

控制面板 → 程序和功能:
📦 Gitmm - 奶蛙的 Git 工具 v1.0.0
   发布者: osdepk    大小: ~90MB
```

**关键图标一致性保证**：

| 位置 | 图标来源 | 备注 |
|------|----------|------|
| `Gitmm.exe` 主图标 | PyInstaller `--icon=app.ico` | 7 个尺寸内嵌 |
| 安装包 setup.exe 图标 | `SetupIconFile` | 用 app.ico |
| 桌面快捷方式 | `IconFilename={app}\Gitmm.exe` | 从 exe 继承 |
| 开始菜单快捷方式 | 同上 | 从 exe 继承 |
| 卸载项图标 | `UninstallDisplayIcon` | 从 exe 继承 |
| 任务栏 / Alt-Tab | 系统从 exe 读取 | 多尺寸保证清晰 |
| 资源管理器「已安装」列表 | `UninstallDisplayIcon` | 从 exe 继承 |

**所有图标 100% 来自同一个 `app.ico`，绝不会出现「桌面是奶蛙、开始菜单是默认、卸载是白色方块」的混乱情况**。

### 11.5 兼容性矩阵

| 环境 | 支持情况 |
|------|----------|
| Windows 10 1809+ | ✅ 完整支持 |
| Windows 11 21H2+ | ✅ 完整支持（含 WinUI 风格标题栏） |
| Windows Server 2019/2022 | ✅ 支持 |
| Windows 7 / 8.1 | ❌ 不支持（PySide6 6.6+ 已停止支持） |
| Wine / 虚拟机 | ⚠️ 理论上能跑，GUI 可能异常 |

### 11.6 体积优化

- ✅ **UPX 压缩**（`--upx`）—— 减少 30-50% 体积
- ✅ **`--exclude-module`** —— 排除 tkinter/matplotlib/pytest 等
- ✅ **onedir 而非 onefile** —— 启动快 5-10 倍（onefile 启动时解压到临时目录）
- 📌 **后续可加**：Nuitka 编译（体积再减 30%，启动更快），但配置复杂

预估体积：

| 模式 | 体积 | 启动速度 |
|------|------|----------|
| onedir + UPX | **85-100MB** | 1.5s |
| onedir 无 UPX | 110-130MB | 1.5s |
| onefile + UPX | 70-80MB | 4-5s |
| Nuitka 编译 | 50-60MB | 0.8s |

---

## 12. 路线图

### Phase 1 — MVP（2 周）
- 仓库打开 / 克隆 / 初始化
- 文件状态 + diff
- 提交 + 推送 + 拉取
- 分支切换
- 提交历史
- 基础 Fluent UI 主题

### Phase 2 — 进阶（2 周）
- 冲突解决器
- Stash / Tag
- Gitee + GitHub PAT 登录，我的仓库列表（双平台账号管理）
- 图形化分支图（DAG）
- 暗色模式

### Phase 3 — 高级（4 周）
- 内嵌终端
- Blame / 跨 commit diff
- LFS 支持
- 系统托盘 + 文件资源管理器集成
- 多标签页工作区

### Phase 4 — 打磨（持续）
- 国际化（英文）
- 性能优化
- 文档站
- 自动更新

---

## 13. 风险与对策

| 风险 | 影响 | 对策 |
|------|------|------|
| 用户没装 git | 无法使用 | 启动检测，给出下载链接 |
| 网络问题 clone 失败 | 体验差 | 重试 + 断点续传（`git fetch` 重连） |
| PyInstaller 打包体积大 | 下载慢 | UPX 压缩 + 按需 lazy load |
| 中文 commit message 在 PowerShell 乱码 | 提交信息错乱 | 强制 UTF-8 + `chcp 65001` |
| 不同 Git 版本命令差异 | 行为不一致 | 在 engine 层做兼容（用 `--porcelain` 模式） |
| Qt 在高分屏模糊 | 视觉差 | `Qt.AA_EnableHighDpiScaling` + SVG 图标 |
| SmartScreen 拦截 | 用户放弃 | 提供 SHA256 校验和 + 文档说明 |

---

## 14. 不做的事（划清边界）

- ❌ 不做 macOS / Linux 适配（聚焦 Windows，跨平台留给以后）
- ❌ 不做 GitLab / Bitbucket / Coding / 自建 Gitea 支持（聚焦 Gitee + GitHub 双平台）
- ❌ 不做插件系统（避免早期过度设计）
- ❌ 不做云端同步用户配置
- ❌ 不做 AI 自动 commit message（虽然很酷，但 MVP 不做）
- ❌ 不做团队协作 / PR Review（跳转到 Gitee / GitHub 网页）
- ❌ 不做 Git LFS 服务器

---

## 15. 立即可启动的 TODO

按依赖顺序，第一周目标：

1. **Day 1-2：项目骨架**
   - [ ] 创建仓库、配置 pyproject.toml
   - [ ] `pip install` 全部依赖
   - [ ] 跑通 `FluentWindow` + 左侧导航 + 3 个空页面
   - [ ] 配置 `darkdetect` 跟随系统主题

2. **Day 3-4：Git Engine 核心**
   - [ ] `core/git_engine/command.py` 完整实现
   - [ ] `core/git_engine/status.py` 状态查询
   - [ ] 单元测试：临时仓库跑 add / commit / status

3. **Day 5-6：文件视图**
   - [ ] `components/file_tree.py` 4 状态分组
   - [ ] 右侧 `diff_viewer.py`（基于 `QTextBrowser` + 简单 diff 库）
   - [ ] 接到 `GitWorker`

4. **Day 7：MVP 集成**
   - [ ] 提交对话框
   - [ ] push / pull 按钮
   - [ ] 端到端：clone → 改 → commit → push 全跑通
   - [ ] 录 demo 视频

---

## 16. 参考资料

- [PyQt-Fluent-Widgets 官方文档](https://qfluentwidgets.com/)
- [PySide6 官方文档](https://doc.qt.io/qtforpython-6/)
- [GitPython 文档](https://gitpython.readthedocs.io/)
- [Gitee Open API v5](https://gitee.com/api/v5/swagger)
- [GitHub REST API 文档](https://docs.github.com/zh/rest)
- [GitHub PAT (Fine-grained tokens)](https://github.com/settings/tokens?type=beta)
- [GitHub 认证方式对比](https://docs.github.com/zh/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)
- [Pro Git 简体中文](https://git-scm.com/book/zh/v2)
- [Microsoft Fluent Design](https://fluent2.microsoft.design/)
- [Fluent UI System Icons](https://github.com/microsoft/fluentui-system-icons)
- [Qt for Python 最佳实践](https://www.qt.io/product/qt6/qml-book)

---

## 17. 双平台架构设计（Gitee + GitHub）

本章是 Gitee + GitHub 双平台支持的**总览**，具体实现细节见 [6.4 平台 API 集成](#64-平台-api-集成gitee--github-双平台)。
读这章能回答：**「为什么 Git 命令一行不用改就能支持两个平台？」「加第三个平台要动哪些文件？」**

### 17.1 核心思想：把"平台"看作可插拔策略

```
┌─────────────────────────────────────────────────────────────┐
│  UI 层（PySide6）                                            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                  │
│  │ 克隆对话框│  │ 我的仓库 │  │ 创建仓库 │   ← 全部只调      │
│  └─────┬────┘  └─────┬────┘  └─────┬────┘     PlatformClient │
│        │             │             │        抽象方法         │
│        └─────────────┼─────────────┘                        │
│                      ▼                                       │
│  ┌──────────────────────────────────────────────────────┐  │
│  │          PlatformClient (abstract)                    │  │
│  │   get_user / list_repos / create_repo / list_prs...  │  │
│  └────────┬─────────────────────────────┬───────────────┘  │
│           │                             │                   │
│  ┌────────▼─────────┐         ┌─────────▼────────┐         │
│  │   GiteeClient    │         │   GitHubClient   │         │
│  │  gitee.com/api/v5│         │  api.github.com  │         │
│  └──────────────────┘         └──────────────────┘         │
└─────────────────────────────────────────────────────────────┘
```

**关键约定**：
- **UI 层绝不直接 import GiteeClient 或 GitHubClient**，必须通过工厂拿 `PlatformClient`
- 同一时刻，**一个进程可以同时持有多个平台的 client 实例**（Gitee + GitHub 都登录着）
- Git 操作（push/pull/clone/branch）走 `subprocess`，**完全不经过 platform 层**

### 17.2 新增第三个平台要做的事

假设未来要加 GitLab，**只需 4 个步骤**：

1. 在 `core/platform/gitlab/` 下新建 `client.py`，继承 `PlatformClient` 实现 6 个 `@abstractmethod`
2. 在 `core/platform/registry.py` 的 `_REGISTRY` 加一行 `"gitlab": GitLabClient`
3. 在 `core/platform/detector.py` 的 `_PATTERNS` 加一行匹配规则
4. 在 `ui/dialogs/auth.py` 加一个平台 tab + PAT 输入框

**UI 层的所有平台相关代码自动可用**。这就是抽象的价值。

### 17.3 Git 命令为什么不用动

| 操作 | 命令 | 平台相关？ |
|------|------|-----------|
| clone | `git clone https://github.com/x/y.git` | **无关**，URL 自带平台信息 |
| push | `git push origin main` | 无关 |
| pull | `git pull --rebase` | 无关 |
| fetch | `git fetch --all` | 无关 |
| remote add | `git remote add origin <url>` | 无关，URL 自带平台 |
| 凭据 | git 调 Git Credential Manager | **无关**，PAT 走系统凭据管理器 |

→ **结论**：`core/git_engine/` 0 改动。

### 17.4 URL 自动识别：自动给用户挑平台

```python
# 用户在克隆框粘贴一个 URL 时的处理流程
def on_url_pasted(url: str) -> PlatformClient:
    platform = detect_platform(url)
    if platform is None:
        # 兜底：弹平台选择对话框
        platform = ask_user_to_choose_platform()
    token = load_token(platform)
    if token is None:
        # 兜底：弹 PAT 输入对话框
        token = ask_user_to_enter_pat(platform)
    return get_platform_class(platform)(token)
```

**UI 效果**：
- 粘贴 `git@gitee.com:osdepk/demo.git` → 自动选 Gitee，自动填 PAT
- 粘贴 `https://github.com/osdepk/demo` → 自动选 GitHub，自动填 PAT
- 粘贴 `https://gitlab.com/x/y` → 提示「暂不支持此平台」

### 17.5 PAT 存储的多平台命名空间

| 平台 | 账号 | keyring username | 凭据管理器条目 |
|------|------|-----------------|---------------|
| Gitee | 默认 | `gitee:default` | Internet 地址: Gitmm，用户名: gitee:default |
| Gitee | 工作账号 | `gitee:work` | 用户名: gitee:work |
| GitHub | 默认 | `github:default` | 用户名: github:default |
| GitHub | 个人 | `github:personal` | 用户名: github:personal |

> 一个 Windows 凭据管理器服务名下挂 N 个 (平台 × 账号) 对，**互不干扰**，
> 重装系统或迁移时整组一起导走。

### 17.6 UI 层多平台呈现

#### 17.6.1 主页 - 我的仓库（按平台分组）

```
┌──────────────────────────────────────────────────────────────┐
│  我的仓库                          [Gitee ▾]  [GitHub ▾]      │
├──────────────────────────────────────────────────────────────┤
│  🟠 Gitee (8)                                                 │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐                │
│  │ naiwa-mgr  │ │ blog       │ │ docs       │                │
│  │ main • 2h  │ │ dev • 1d   │ │ main • 3d  │                │
│  └────────────┘ └────────────┘ └────────────┘                │
│                                                              │
│  ⚫ GitHub (12)                                                │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐                │
│  │ dotfiles   │ │ scripts    │ │ cheatsheets│                │
│  │ main • 1w  │ │ main • 2w  │ │ main • 1mo │                │
│  └────────────┘ └────────────┘ └────────────┘                │
└──────────────────────────────────────────────────────────────┘
```

#### 17.6.2 仓库视图 - 顶栏平台标识

```
┌──────────────────────────────────────────────────────────────────────┐
│ [≡] Gitmm - naiwa-manager  •  🟠 Gitee  •  main  •  ↑1 ↓0   [×]    │
└──────────────────────────────────────────────────────────────────────┘
```

平台 logo + 平台名让用户**一眼看清这是 Gitee 还是 GitHub**，
避免 push 错平台（曾经 GiteeGit/GitHub 双 remote 时容易出）。

#### 17.6.3 创建仓库对话框

```
┌─────────────────────────────────────────────────────┐
│  在平台创建仓库                              [×]      │
├─────────────────────────────────────────────────────┤
│  平台:  ◉ Gitee   ○ GitHub                          │
│                                                     │
│  仓库名: [ naiwa-manager          ]                  │
│  描述:   [ 奶蛙管理器 v2            ]                │
│  可见性: ◉ 公开   ○ 私有                            │
│                                                     │
│  ✓ 创建后自动设为 origin 并 push                     │
│                                                     │
│              [取消]              [创建]              │
└─────────────────────────────────────────────────────┘
```

Gitee 走 `https://gitee.com/api/v5/user/repos`，
GitHub 走 `https://api.github.com/user/repos`，
**UI 一份，调用两份**。

### 17.7 错误处理双平台差异

| 场景 | Gitee 报错 | GitHub 报错 | 统一处理 |
|------|-----------|------------|---------|
| 401 未授权 | `401 Unauthorized: ...token...` | `401 Bad credentials` | 都映射为「Token 无效或过期，请重新登录」 |
| 403 限流 | 直接 403，无 header | `403 + X-RateLimit-Remaining: 0` | 读 header，Gitee 用本地计数 |
| 404 仓库不存在 | `404 Project Not Found` | `404 Not Found` | 都映射为「仓库不存在或无权限」 |
| 422 字段错误 | `422 Unprocessable Entity` + 字段详情 | `422 Validation Failed` + `errors[].message` | 都解析 errors 数组展示给用户 |

**实现位置**：[6.3 错误信息本地化](#63-错误信息本地化) 里的 `ERROR_MAP` 扩到双平台。

### 17.8 端到端流程示例

**用户在 Gitee 上新建仓库**：

```
[用户操作]  主页 → "在 Gitee 创建仓库" → 填表 → 点「创建」
     ↓
[UI 层]   detect platform = "gitee",  load token from keyring("gitee:default")
     ↓
[Platform 层]  GiteeClient(token).create_repo(name="naiwa-manager", private=False)
     ↓
[Gitee API]  POST https://gitee.com/api/v5/user/repos  →  返回 repo json
     ↓
[Platform 层]  解析为统一 Repo 模型
     ↓
[UI 层]   弹 toast: "Gitee 仓库创建成功"
     ↓
[Git 层]  git remote add origin https://gitee.com/osdepk/naiwa-manager.git
     ↓
[UI 层]   切到仓库视图，可以直接 commit + push
```

整个流程**没有任何硬编码的平台名称**，要把 Gitee 换成 GitHub 只需在 UI 上点一下「平台: GitHub」。

### 17.9 一图流总结

```
+-----------------------------------------------------+
|                      UI 层                          |
|  (克隆对话框 / 仓库视图 / 我的仓库 / 设置页)         |
+--------------------+--------------------------------+
                     |
                     | 只用 PlatformClient 接口
                     v
+-----------------------------------------------------+
|                core/platform/                       |
|  +----------+  +----------+  +-----------+           |
|  | base.py  |  | detector |  | registry  |           |
|  +----^-----+  +----^-----+  +-----^-----+           |
|       |             |              |                 |
|  +----+-----+  +----+-----+  +-----+-----+           |
|  | Gitee    |  | GitHub   |  | (将来:    |           |
|  | Client   |  | Client   |  |  GitLab)  |           |
|  +----+-----+  +----+-----+  +-----------+           |
+-------|------------|--------------------------------+
        |            |
        v            v
   gitee.com    api.github.com
   /api/v5
        |            |
        +------+-----+
               v
+-----------------------------------------------------+
|                core/git_engine/                     |
|  (subprocess 调 git 命令，与平台无关)                |
+-----------------------------------------------------+
               |
               v
+-----------------------------------------------------+
|               系统层                                |
|  git.exe / Windows 凭据管理器 / SSH Agent            |
+-----------------------------------------------------+
```

---

## 附录 A：mockup 草图

### 主页（无仓库状态）

```
┌─────────────────────────────────────────────────────────────┐
│ [≡] Gitmm                                       [— □ ×] │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│                                                             │
│                        🐸                                    │
│                      Gitmm                               │
│              奶蛙的 Git 工具 v0.1                           │
│                                                             │
│      ┌────────────┐  ┌────────────┐  ┌────────────┐        │
│      │  📂 打开   │  │  ⤓ 克隆    │  │  ✚ 新建    │        │
│      │  本地仓库  │  │  远程仓库  │  │  本地仓库  │        │
│      └────────────┘  └────────────┘  └────────────┘        │
│                                                             │
│  ──── 最近打开 ────                                         │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐               │
│  │ naiwa-mgr  │ │ blog       │ │ docs       │               │
│  │ main • 2h  │ │ dev • 1d   │ │ main • 3d  │               │
│  └────────────┘ └────────────┘ └────────────┘               │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 仓库视图（主界面）

```
┌──────────────────────────────────────────────────────────────────────┐
│ [≡] Gitmm - naiwa-manager  •  main  •  ↑1 ↓0               [×] │
├────────────┬─────────────────────────────────────────────────────────┤
│            │  ◀ ▶  📂  ⤴ 推送  ⤵ 拉取  🔄 刷新         🔍 搜索 │ 工具栏
│  📋 文件   ├─────────────────────────────────────────────────────────┤
│  🌿 分支   │  ┌──────────────────────┬──────────────────────────┐   │
│  📜 日志   │  │ 文件状态             │  src/main.py             │   │
│  🔖 标签   │  │ ─────────────────── │  ──────────────────────  │   │
│  📦 暂存   │  │ 🟡 已修改 (2)       │  @@ -10,7 +10,9 @@       │   │
│  🐙 Gitee │  │   M  main.js        │  -# 旧代码               │   │
│  ⚙ 设置   │  │   M  style.css      │  +# 新代码               │   │
│            │  │                      │  +def new():             │   │
│            │  │ 🟢 已暂存 (1)       │   pass                   │   │
│            │  │   A  README.md      │                          │   │
│            │  │                      │  ...                     │   │
│            │  │ 🔴 未跟踪 (3)       │                          │   │
│            │  │   ?? app.py         │                          │   │
│            │  │   ?? test.py        │                          │   │
│            │  │   ?? .gitignore     │                          │   │
│            │  ├──────────────────────┴──────────────────────────┤   │
│            │  │ ✓ 暂存所有   ↶ 还原所有                          │   │
│            │  │ ─────────────────────────────────────────────── │   │
│            │  │ 提交信息:                                         │   │
│            │  │ ┌────────────────────────────────────────────┐  │   │
│            │  │ │ feat: add new module                       │  │   │
│            │  │ │                                            │  │   │
│            │  │ │ - 实现新功能                                 │  │   │
│            │  │ │ - 修复已知问题                               │  │   │
│            │  │ └────────────────────────────────────────────┘  │   │
│            │  │ [✓ 提交]  [✓✓ 提交并推送]  ☐ 自动推送            │   │
│            │  └──────────────────────────────────────────────────┘   │
│            │                                                         │
├────────────┴─────────────────────────────────────────────────────────┤
│ main  •  0 ↑ 0 ↓  •  ✓ 工作区干净                                  │ 状态栏
└──────────────────────────────────────────────────────────────────────┘
```

### 提交历史（分支图）

```
┌──────────────────────────────────────────────────────────────────────┐
│ 提交历史                              🔍 [搜索]  分支: [main ▾]      │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  * abc1234  2小时前  osdepk  ← HEAD                                  │
│  │            feat: add clipboard copy                             │
│  │   1f +12 -3                                                      │
│  │                                                                  │
│  ● def5678  昨天    osdepk                                           │
│  │            fix: search engine fallback                          │
│  │   3f +45 -12                                                     │
│  │                                                                  │
│  ● 789abcd  3天前   osdepk                                           │
│  │            docs: update README                                  │
│  │                                                                  │
│  ● 012efab  1周前   osdepk                                           │
│  │            initial commit                                       │
│  │                                                                  │
│  └─ main                                                            │
│                                                                      │
│  [查看选中提交]  [回滚]  [Cherry-pick]  [创建分支]                    │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 附录 B：常用 Git 命令映射

| UI 操作 | 对应 Git 命令 |
|---------|---------------|
| 暂存文件 | `git add <file>` |
| 暂存所有 | `git add -A` |
| 取消暂存 | `git restore --staged <file>` |
| 提交 | `git commit -m "..."` |
| 推送 | `git push` |
| 强制推送 | `git push --force-with-lease` |
| 拉取 | `git pull --rebase` |
| 拉取 (merge) | `git pull` |
| 克隆 | `git clone <url> <dir>` |
| 浅克隆 | `git clone --depth 1 <url>` |
| 切换分支 | `git checkout <branch>` |
| 新建分支 | `git checkout -b <branch>` |
| 删除分支 | `git branch -d <branch>` |
| 强制删除 | `git branch -D <branch>` |
| 暂存改动 | `git stash` |
| 恢复暂存 | `git stash pop` |
| 打标签 | `git tag v1.0.0` |
| 推标签 | `git push origin v1.0.0` |
| 查看状态 | `git status --porcelain` |
| 查看 diff | `git diff` / `git diff --staged` |
| 查看日志 | `git log --graph --oneline --all` |
| 撤销提交 | `git reset --soft HEAD~1` |
| 硬重置 | `git reset --hard HEAD~1` |
| 清理未跟踪 | `git clean -fd` |

---

**最后更新**：2026-06-17  
**版本**：v0.2.0-planning  
**作者**：osdepk <898838164@qq.com>  
**变更**：从单平台 GiteeMate 改名为 Gitmm，新增 GitHub 平台支持，新增第 17 节双平台架构设计。
