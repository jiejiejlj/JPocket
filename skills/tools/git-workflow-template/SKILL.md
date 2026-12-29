---
name: git-workflow-template
description: 用户主动配置项目中的 Git 工作流。
argument-hint: "[工作流文档目录，默认 docs/]"
disable-model-invocation: true
---

# Git 工作流模板

调用时可指定当前项目内的文档目录，路径相对于项目根目录，默认 `docs/`。只补齐缺少的文档和入口。

1. 将[模板](assets/git-workflow-template.md)复制到该目录，保留文件名。用项目分支名替换 `{{dev}}` 和 `{{main}}`，默认分别为 `dev` 和 `main`。
2. 在项目根目录的 `AGENTS.md` 中添加以下入口，用文档的实际相对路径替换 `{{doc}}`。

```md
## git workflow template

[Git 工作流索引]({{doc}})
```
