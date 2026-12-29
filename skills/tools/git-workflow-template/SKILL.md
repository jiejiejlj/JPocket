---
name: git-workflow-template
description: 用户主动配置项目中的 Git 工作流。
disable-model-invocation: true
---

# Git 工作流模板

以当前项目根目录为基准，只补齐缺少的工作流文档和入口。

1. 将[模板](assets/git-workflow-template.md)复制到 `docs/git-workflow-template.md`。用项目分支名替换 `{{dev}}` 和 `{{main}}`，默认分别为 `dev` 和 `main`。
2. 在项目根目录的 `AGENTS.md` 中添加以下入口，链接使用文档的实际相对路径。

```md
## git workflow template

[Git 工作流索引](docs/git-workflow-template.md)
```
