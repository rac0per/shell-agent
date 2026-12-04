# Shell Agent V2

面向 Windows、macOS 和 Linux 的安全运维 Agent。用户查看程序、参数、工作目录和目标，确认后执行。产品方向是桌面 GUI，共用同一执行逻辑的 CLI 用于终端操作和自动化测试。

## 当前版本

V2 初始化提交建立 Python 包和 CLI 入口。执行、审批、模型接入、RAG 和 GUI 将在后续提交中实现。

```sh
python -m pip install -e .
python -m shell_agent --help
shell-agent --version
```

需要 Python 3.10 或更新版本。

从 V1 按功能迁移可复用代码。一个功能迁入 V2 时，将实现及对应测试放进新结构，保留 V1 原件供核对。

本地 Conda 环境和模型权重可以留在原路径。`__pycache__/` 和 `*.egg-info/` 由 Python 或安装工具生成。Git 忽略这些目录。

## 目录

```text
src/shell_agent/   Python 包与 CLI 入口
pyproject.toml     构建配置和 CLI 注册
archive/v1/        本地 V1 文件归档，由 Git 忽略
```

任务状态、审批和执行逻辑将与界面分开。先用 CLI 验证三端执行语义，再接入共享执行逻辑的 GUI。首个安全运维场景是本机监听端口与进程排查，经确认后导出报告。

## V1 归档

V1 的代码、论文和文档保存在本地 `archive/v1/`。Git 分支 `v1-archive` 指向原 V1 提交并保留它的完整提交历史。V2 从该提交继续发展，使用 `v2` 分支。

```sh
git log v1-archive
git worktree add ../shell-agent-v1 v1-archive
```
