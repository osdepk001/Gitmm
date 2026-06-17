"""Git 命令执行引擎。

所有 Git 操作通过 subprocess 调系统 `git` 命令，复杂解析用 GitPython。
跨 Gitee / GitHub 双平台通用，平台相关逻辑在 core.platform 里。
"""
