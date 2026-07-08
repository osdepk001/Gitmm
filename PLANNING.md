# Gitmm — 项目文档

> 图形化 Git 桌面客户端，支持 **Gitee + GitHub** 双平台。
> 基于 PyQt5 + PyQt-Fluent-Widgets，底层走 `subprocess` 调系统 `git` 命令。

---

## 1. 项目概述

Gitmm 是一款运行在 Windows 上的纯图形化 Git 工具，完全免命令行。支持双平台令牌（PAT）配置，一键拉取/推送/克隆私有仓库。

- **当前版本**：v1.5.0
- **平台**：Windows 10 1809+ / Windows 11
- **Python**：3.10+
- **技术栈**：PyQt5 + PyQt-Fluent-Widgets + GitPython + keyring

---

## 2. 项目结构

```
Gitmm/
├── main.py                     # 入口
├── pyproject.toml              # 依赖 + 打包
├── requirements.txt
├── LICENSE                     # MIT
├── app/
│   ├── __init__.py             # __version__
│   ├── main_window.py          # 主窗口（左侧导航：仓库页 + 关于页）
│   ├── config.py               # 配置管理（用户/平台提交者/主题/外观）
│   ├── logger.py               # 日志
│   ├── signals.py              # 全局 Qt 信号总线
│   └── theme.py                # 主题（浅色/深色/自动）
├── core/
│   ├── backend/
│   │   ├── api_client.py       # API 客户端（HTTP/HTTPS 自适应）
│   │   ├── menu_service.py     # 动态菜单服务
│   │   └── update_service.py   # 更新检查服务
│   ├── credential/
│   │   └── keyring_store.py    # Windows 凭据管理（多平台命名空间）
│   ├── git_engine/
│   │   ├── command.py          # subprocess 调 git 命令
│   │   ├── git_bundle.py       # 内置 Git 管理（无系统 Git 时自动下载）
│   │   └── messages.py         # 错误信息中文化
│   └── platform/
│       ├── base.py             # PlatformClient 抽象基类
│       ├── detector.py         # URL 平台识别
│       ├── models.py           # 统一数据模型
│       ├── registry.py         # 平台注册表
│       ├── gitee/client.py     # Gitee API 客户端
│       └── github/client.py    # GitHub API 客户端
├── ui/
│   ├── pages/
│   │   ├── about.py            # 关于页（动态菜单 + 更新检查）
│   │   ├── config.py           # 设置页（提交者/令牌/主题）
│   │   └── repo.py             # 仓库主视图（核心页面）
│   ├── components/             # 自定义复合组件
│   ├── dialogs/                # 对话框
│   ├── widgets/                # 自定义控件
│   └── workers/                # 后台线程
├── src/images/                 # 图标资源
├── scripts/                    # 构建脚本
├── docs/                       # 文档目录
├── build/
│   ├── Gitmm.spec              # PyInstaller 配置
│   ├── installer.iss           # Inno Setup 安装脚本
│   └── output/                 # 安装包产物
└── tests/                      # 测试
```

---

## 3. 已实现功能

### 3.1 仓库管理
- 打开本地仓库（选择文件夹）
- 克隆远程仓库（输入 URL + 分支 + 本地路径）
- 连接远程仓库（输入 URL + 令牌，建立关联不克隆）
- 最近打开列表（持久化到配置）

### 3.2 平台账号集成
- Gitee + GitHub 双平台 PAT 令牌登录
- 令牌加密存储到 Windows 凭据管理器（keyring）
- 提交者信息分平台存储（Gitee/GitHub 分别配置 name + email）
- 全局默认提交者信息
- 启动时检查令牌有效性

### 3.3 仓库操作
- 一键推送（push）—— 后台线程 + 转圈动画
- 一键拉取（pull）—— 后台线程 + 转圈动画
- 全部拉取远程文件（fetch + checkout）
- 删除远程文件
- 多选拉取选中文件
- 远程文件树浏览（文件/文件夹分组）
- 提交历史查看

### 3.4 网络检测
- 启动时检测 GitHub / Gitee 连通性（TCP + HTTPS）
- 右上角显示延迟状态（绿色=正常，黄色=警告，红色=超时）
- 缓存上次检测结果，下次启动时先显示

### 3.5 主题与配置
- 左下角一键切换浅色 / 深色主题
- 主题、最近打开仓库、提交者元数据等持久化到 `~/.gitmm/config.json`
- 全局提交者信息（name + email）
- 分平台提交者信息（Gitee / GitHub 分别配置）
- 平台 PAT 令牌加密存储到 Windows 凭据管理器

### 3.6 关于页
- 版本信息展示
- 检查更新（对接后台网站）
- 动态菜单（从后台 API 加载，支持跳转系统浏览器）

### 3.7 安装包
- PyInstaller onedir 打包
- Inno Setup 安装程序
- 桌面快捷方式 + 开始菜单 + 卸载功能
- 内置 Git（无系统 Git 时自动下载）

---

## 4. 核心设计

### 4.1 Git 引擎

所有 Git 操作通过 `subprocess` 调系统 `git` 命令，不依赖 GitPython 做复杂操作。

```python
# core/git_engine/command.py
class GitCommand:
    def run(self, args, *, cwd=None, timeout=60, check=True) -> GitResult:
        ...
```

- 统一异常处理：`GitCommandError` 携带 cmd/stdout/stderr
- 超时保护：默认 60s，特殊操作可调
- 字符编码：UTF-8 + `errors="replace"`

### 4.2 Worker 线程模式

所有 Git 命令和网络请求都在后台 `QThread` 中执行，主线程只更新 UI。

- `_PingWorker`：网络连通性检测
- `_LsRemoteWorker`：远程文件列表
- `_GitWorker`：通用 git 命令序列
- `_PullWorker`：git pull 操作
- `_PullSelectedWorker`：拉取选中文件

### 4.3 平台 API 集成

抽象基类 `PlatformClient` 屏蔽 Gitee/GitHub 差异，UI 层只通过工厂方法获取实例。

- URL 自动识别：`detect_platform(url)` → `"gitee"` / `"github"`
- 工厂注册：`registry.get_platform_class(name)`
- PAT 多平台命名空间：keyring 中用 `gitee:default` / `github:default` 区分

### 4.4 后台 API

对接后台网站，提供更新检查、用户上报、动态菜单功能。

---

## 5. 配置存储

| 数据 | 位置 | 格式 |
|------|------|------|
| 应用配置 | `~/.gitmm/config.json` | JSON（pydantic） |
| 平台令牌 | Windows 凭据管理器 | keyring 加密 |
| 最近打开 | `config.json` 内 `last_repos` 字段 | JSON 数组 |

---

## 6. 打包流程

```powershell
# 1. PyInstaller 打包
pyinstaller --clean build/Gitmm.spec
# → dist/Gitmm/

# 2. Inno Setup 安装程序
& "C:\Program Files\Inno Setup 7\ISCC.exe" build/installer.iss
# → build/output/Gitmm-Setup-1.5.0.exe
```

---

## 7. 技术选型

| 组件 | 选型 | 原因 |
|------|------|------|
| GUI | PyQt5 + PyQt-Fluent-Widgets | 工业级稳定，Fluent Design 风格 |
| Git 引擎 | subprocess `git` 命令 | 与系统 git 完全一致 |
| 平台 API | requests + 自定义 PlatformClient | 双平台统一接口 |
| 配置 | pydantic | 类型安全，JSON 序列化 |
| 凭据 | keyring | Windows 凭据管理器加密存储 |
| 打包 | PyInstaller + Inno Setup | 专业安装包 |

---

## 8. 待实现功能

- 文件状态视图（Modified / Staged / Untracked / Deleted）
- Diff 查看器（unified / split 模式）
- 提交对话框（多行 message）
- 可视化分支图（DAG 渲染）
- 冲突解决器（三栏对比）
- Stash 暂存 / Tag 标签
- 多标签页工作区
- 内嵌终端

---

**最后更新**：2026-07-08
**版本**：v1.5.0