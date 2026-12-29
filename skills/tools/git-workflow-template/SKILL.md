---
name: git-workflow-template
description: 用户主动为项目添加或更新 Git 工作流模板时使用。
argument-hint: "[保存目录，默认 docs/]"
disable-model-invocation: true
---

# 设置 Git 工作流模板

保存目录相对于当前项目根目录，默认为 `docs/`。

> 更新时保留已有自定义内容。涉及合并修改时，先向用户说明差异，确认后再执行。

- 仅修改工作流文档和入口，不执行 Git 初始化或同步操作。
- 已有工作流文档或入口时，复用原有路径并按需更新，避免重复创建。

1. 检查项目现有的本地分支、远端分支及跟踪关系。
2. 将[模板](assets/git-workflow-template.md)复制到保存目录。
   若项目使用其他分支名，在副本中相应替换 `main` 和 `dev`。
3. 在项目根目录的 `AGENTS.md` 中添加以下入口，
   用文档的实际相对路径替换 `{{doc}}`。

```md
## Git Workflow

执行 Git 操作前，必须阅读并遵循 [Git 工作流]({{doc}})。
```

4. 核实文档路径和入口链接，检查工作流的初始化状态，列出尚未完成的事项。
