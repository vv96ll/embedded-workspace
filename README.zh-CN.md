# Embedded Workspace Skill

[English](README.md) | 简体中文

跨 AI Agent 的嵌入式产品工作区 Skill：用于初始化嵌入式产品目录、生成精炼的 `AGENTS.md` 规则与 `README.md` 索引，以及按用途整理根目录散落资料。仅依赖 Python 3.9+ 标准库，无需 SDK 或硬件。

## 初始化目录结构

```text
workspace/
├── AGENTS.md
├── README.md
├── .gitignore
├── .gitattributes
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

更新已安装的 Skill 时，可直接对 Agent 说“更新 `embedded-workspace`”，或在安装目录运行 `python <skill-path>/scripts/update_skill.py --dry-run`（确认后去掉 `--dry-run`，需清理旧版本残留文件可加 `--prune`），也可在克隆目录 `git pull` 后重新复制覆盖。

## 通过 Agent 使用

- **新建初始化**：“使用 `embedded-workspace` 初始化这个产品工作区，不创建固件工程、不移动已有资料。”
- **重新初始化 / 迁移老项目**：“使用 `embedded-workspace` 重新初始化当前已有工作区，增量合并最新 `AGENTS.md` 与 `.gitattributes` 规则；如需要迁移现有目录或散落文件，先检查引用并给出方案让我确认。”
- **整理资料**：“按用途整理根目录新增资料，新版原理图先标为 `pending`，并更新资料索引。”
- **更新 Skill 本身**：“更新 `embedded-workspace`。”

## 命令行工具

```powershell
python embedded-workspace/scripts/init_workspace.py "D:/projects/example"
python embedded-workspace/scripts/init_workspace.py "D:/projects/example" --dry-run
python embedded-workspace/scripts/init_workspace.py "D:/projects/example" --adapter claude --adapter gemini
python embedded-workspace/scripts/init_workspace.py "D:/projects/example" --reset-rules --dry-run

python "D:/path/to/installed/embedded-workspace/scripts/update_skill.py" --dry-run
python "D:/path/to/installed/embedded-workspace/scripts/update_skill.py"
```

默认绝不覆盖已有文件；`--reset-rules` 仅在显式重置时更新受管规则/配置文件，且永远不会覆盖 `README.md`。`update_skill.py` 还支持 `--ref <branch|tag|sha>` 指定分支/标签/提交，以及 `--prune` 清理旧版残留文件。默认生成的 `.gitattributes` 约定文本文件使用 LF、`.bat`/`.cmd` 使用 CRLF，对 `.hex`/`.s19`/`.srec` 标记 `-text` 并对 `.bin`/`.elf`/`.axf`/`.uf2` 标记 `binary`，以保护固件镜像与校验和。`--adapter claude` 会额外生成引用 `@AGENTS.md` 的 `CLAUDE.md` 与 `firmware/CLAUDE.md`，`--adapter gemini` 会额外生成引用 `@./AGENTS.md` 的 `GEMINI.md` 与 `firmware/GEMINI.md`。

`init_workspace.py` 面向新建或标准目录布局；若已有工作区使用非标准目录名（如 `fw/`、`hw/`），建议让 Agent 基于 `embedded-workspace/assets/` 做定向补齐与合并，而不要创建平行目录。

## 验证测试

```powershell
python -m unittest discover -s tests -v
```
