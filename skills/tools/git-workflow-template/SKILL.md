---
name: git-workflow-template
description: 用户主动配置项目中的 Git 工作流。
argument-hint: "[保存目录，默认 docs/]"
disable-model-invocation: true
---

# 设置 Git 工作流模板

保存目录相对于当前项目根目录，默认为 `docs/`。保留已有内容，只补齐缺少的文档和入口。

1. 将[模板](assets/git-workflow-template.md)复制到保存目录。若项目使用其他分支名，在副本中相应替换 `main` 和 `dev`。
2. 在项目根目录的 `AGENTS.md` 中添加以下入口，用文档的实际相对路径替换 `{{doc}}`。

```md
## git workflow template

[Git 工作流]({{doc}})
```
