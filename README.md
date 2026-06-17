# Gitmm

> 奶蛙的 Git 工具 — 图形化 Git 桌面客户端，支持 **Gitee + GitHub** 双平台。

一款运行在 Windows 上的纯图形化 Git 工具，完全免命令行。
基于 PySide6 + PyQt-Fluent-Widgets，底层走 `subprocess` 调系统 `git` 命令。

![License](https://img.shields.io/badge/license-MIT-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-blue)

## 特性

- 🟢 **零命令行** — 全部操作点点鼠标即可
- 🟠 **Gitee 深度集成** — PAT 登录、列出我的仓库、一键创建
- ⚫ **GitHub 深度集成** — PAT 登录、列出我的仓库、Fine-grained token 支持
- 🌿 **可视化分支图** — DAG 渲染，颜色按作者区分
- 📜 **提交历史** — 时间线、详情查看、回滚
- 🔄 **冲突解决器** — 三栏对比 + 一键用本地 / 远程
- 💾 **PAT 加密存储** — 落到 Windows 凭据管理器
- 🎨 **Fluent Design** — 跟随系统亮 / 暗主题

## 快速开始

### 准备环境

- Windows 10 1809+ / Windows 11
- Python 3.10+（推荐 3.11）
- Git for Windows（[下载](https://git-scm.com/download/win)）

### 安装

```powershell
# 克隆
git clone https://gitee.com/osdepk/gitmm.git
cd gitmm

# 创建虚拟环境
python -m venv venv
.\venv\Scripts\Activate.ps1

# 安装依赖
pip install -r requirements.txt

# 启动
python main.py
```

### 打包成 exe

```powershell
pip install -r requirements.txt -r requirements-build.txt
python scripts\build.py
# 产物：dist\Gitmm\Gitmm.exe
```

## 文档

- [PLANNING.md](PLANNING.md) — 完整项目规划（架构、模块设计、路线图）
- [docs/architecture.md](docs/architecture.md) — 架构说明（待写）
- [docs/api.md](docs/api.md) — API 文档（待写）

## 路线图

| 阶段 | 内容 | 目标 |
|------|------|------|
| MVP | 仓库打开 / 克隆 / 变更 / 提交 / 推送 / 拉取 / 分支 / 日志 | 2 周 |
| 进阶 | 冲突解决 / Stash / Tag / Gitee+GitHub PAT 登录 / DAG / 暗色 | 2 周 |
| 高级 | 内嵌终端 / Blame / LFS / 多标签页 / 系统托盘 | 4 周 |
| 打磨 | 国际化 / 性能 / 自动更新 | 持续 |

## 不做的事

- ❌ macOS / Linux 适配（聚焦 Windows）
- ❌ GitLab / Bitbucket / 自建 Gitea 支持（只做 Gitee + GitHub）
- ❌ 插件系统
- ❌ 团队协作 / PR Review（跳转到 Gitee / GitHub 网页）

## 协议

MIT © 2026 osdepk
