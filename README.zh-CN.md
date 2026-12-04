# Embedded Workspace Skill

[English](README.md) | 简体中文

跨 AI Agent 的嵌入式产品工作区 Skill：用于初始化嵌入式产品目录、生成精炼的 `AGENTS.md` 规则与 `README.md` 索引，以及按用途整理根目录散落资料。仅依赖 Python 3.9+ 标准库，无需 SDK 或硬件。

## 初始化目录结构

```text
workspace/
├── AGENTS.md
├── README.md
├── .gitignore
├── requirements/   # 需求、规格与验收标准
├── hardware/       # 原理图、PCB、BOM、制造文件与器件手册
├── firmware/       # 固件工程
│   └── AGENTS.md   # 固件专用规则
├── software/       # 配套软件与独立工具
└── docs/           # 项目设计、接口与使用文档
```

按需创建 `mechanical/`、`assets/`、`references/`、`tasks/`、`tests/`、`scripts/`、`releases/`。分类与版本规则（`current` / `pending` / `superseded`）见 [layout.md](embedded-workspace/references/layout.md)。

## 安装与更新

克隆本仓库后，**只复制内层的 `embedded-workspace/` 文件夹**到所用 Agent 的 Skill 目录：

- **Codex**：`~/.codex/skills/embedded-workspace/`（或 `$CODEX_HOME/skills/embedded-workspace/`）
- **Claude Code**：`~/.claude/skills/embedded-workspace/` 或 `.claude/skills/embedded-workspace/`
- **Antigravity**：`~/.gemini/config/skills/embedded-workspace/`
- **其他 Agent**：详见 [agent-adapters.md](embedded-workspace/references/agent-adapters.md)，或直接让 Agent 读取 [SKILL.md](embedded-workspace/SKILL.md)。

更新时只需在本地克隆目录执行 `git pull`，再重新复制 `embedded-workspace/` 覆盖即可。

## 通过 Agent 使用

- “使用 `embedded-workspace` 初始化这个产品工作区，不创建固件工程、不移动已有资料。”
- “补齐当前已有工作区的 `AGENTS.md` 和 `README.md`，保留现有目录名和各 Git 仓库。”
- “按用途整理根目录新增资料，新版原理图先标为 `pending`，并更新资料索引。”

## 命令行初始化

```powershell
python embedded-workspace/scripts/init_workspace.py "D:/projects/example"
python embedded-workspace/scripts/init_workspace.py "D:/projects/example" --dry-run
python embedded-workspace/scripts/init_workspace.py "D:/projects/example" --adapter claude
python embedded-workspace/scripts/init_workspace.py "D:/projects/example" --adapter gemini
```

脚本绝不覆盖已有文件；`--adapter claude` 会额外生成引用 `@AGENTS.md` 的 `CLAUDE.md` 与 `firmware/CLAUDE.md`，`--adapter gemini` 会额外生成引用 `@./AGENTS.md` 的 `GEMINI.md` 与 `firmware/GEMINI.md`。

`init_workspace.py` 面向新建或标准目录布局；若已有工作区使用非标准目录名（如 `fw/`、`hw/`），建议让 Agent 基于 `embedded-workspace/assets/` 做定向补齐与合并，而不要创建平行目录。

## 验证测试

```powershell
python -m unittest discover -s tests -v
```
