---
name: git-workflow-template
description: 用户主动为项目添加或更新 Git 工作流模板时使用。
argument-hint: "[保存目录，默认 docs/]"
disable-model-invocation: true
---

仅修改工作流文档和项目根目录 `AGENTS.md` 中的入口。只读检查本地分支、远端分支及跟踪关系，不初始化或同步分支。

沿用已有文档或入口指向的路径。没有既定路径时，使用指定目录（相对于项目根目录，默认 `docs/`）。

文档缺失时复制[模板](assets/git-workflow-template.md)，已有文档对照模板按需更新。保留自定义内容，合并修改前先说明差异并征得用户确认。

若项目分支名不同，将文档中的 `main` 和 `dev` 分别替换为稳定分支和开发分支的实际名称。

在 `AGENTS.md` 中添加或更新以下入口，用文档相对于项目根目录的路径替换 `{{doc}}`。

```md
## Git Workflow

执行 Git 操作前，必须阅读并遵循 [Git 工作流]({{doc}})。
```

核对入口链接和分支名称，列出分支初始化中尚未完成或无法核实的事项。
