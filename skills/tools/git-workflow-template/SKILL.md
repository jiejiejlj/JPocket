---
name: git-workflow-template
description: 为项目设计、接入或精简 Git 工作流，在 AGENTS.md 中添加索引。适用于建立 dev/main 双分支骨架、自定义分支方案、约定 PR 目标和发版回流，或整理重复的工作流文档。日常提交、切分支和发版无需使用。
---

# Git 分支工作流模板

只写影响决策的项目约定。用一张表表达任务、分支路径和合入规则。省略 Git 操作教程、可推断的步骤和未启用的方案。

## 选择与定制

1. 查看 `git status -sb`、`git branch -avv`、`git remote` 及项目已有指南、PR 模板和 CI。优先采用用户指定的规则，其次沿用项目约定。合入目标有歧义时先确认。
2. 默认用[双分支骨架](assets/simple-workflow.md)。按任务提 PR 并单独发版时，用 [PR 发布流程](assets/development-workflow.md)。
3. 每种例外加一行，专用规则优先于默认行。若允许绕过开发分支进入稳定分支，写明回流方式。可按下例扩展分支表。

```md
| 隔离试验 | `dev` → `topic/<主题>` → `dev` | 验证通过后合回 |
```

项目特有的检查、权限和发布条件只写一次。已有说明就链接，缺少时只补关键约束。精简旧指南时保留独有规则、手写内容和仍被引用的锚点。

## 接入

在本 Skill 目录运行预览。脚本只依赖 Python 3.10+ 标准库。

```sh
python -X utf8 scripts/setup_workflow.py "/path/to/project"
python -X utf8 scripts/setup_workflow.py "/path/to/project" --workflow pr --dev develop --main trunk --remote upstream --doc guides/git.md
```

- 只要求设计时展示预览。用户要求接入时，核对改动范围和项目权限，追加 `--apply`。只写文档，不建分支。
- 在根目录 `AGENTS.md` 中保留[单一入口](assets/agents-entry.md)，默认指向 `docs/development-workflow.md`。已有等价指南时用 `--doc` 指定原路径。脚本不覆盖已有指南，按需直接编辑。
- 新建指南自动链接已有的贡献、验收、更新记录和 PR 模板。项目使用其他路径时调整相对链接。仅在用户要求修改通用模板时编辑 `assets/`。

## 验证

沿入口核对链接和实际分支名，推演日常提交、稳定版更新及已启用的例外。重跑预览应无新增差异。检查 `git status -sb` 和 `git diff --check`，报告改动和尚未创建的分支。
