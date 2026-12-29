---
name: git-workflow-template
description: 当用户要求接入 Git 工作流模板时，为指定项目添加工作流文档和 AGENTS.md 入口。
---

# Git 工作流模板

保留项目已有内容，只补齐缺少的文档和入口。

1. 将[双分支模板](assets/simple-workflow.md)或用户指定的 [PR 模板](assets/development-workflow.md)复制到 `docs/development-workflow.md`。将 `{{dev}}` 和 `{{main}}` 替换为项目分支名，默认分别为 `dev` 和 `main`。
2. 将[入口片段](assets/agents-entry.md)追加到项目根目录的 `AGENTS.md`，用工作流文档的相对路径替换 `{{doc}}`。
