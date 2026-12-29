---
name: git-workflow-template
description: 用户主动为项目添加或更新 Git 工作流模板时使用。
argument-hint: "[保存目录，默认 docs/]"
disable-model-invocation: true
---

# 配置 Git 工作流模板

保存目录相对于项目根目录，默认为 `docs/`。

## Constraints

- 仅修改工作流文档和 `AGENTS.md` 中的入口。
- 以只读方式检查 Git 状态，不执行分支初始化或同步操作。
- 已有文档或入口时，沿用原路径并按需更新，避免重复创建。
- 保留已有自定义内容。涉及合并修改时，先说明差异，经用户确认后再执行。

## Configuration

1. 检查项目现有的本地分支、远端分支及跟踪关系。
2. 将[模板](assets/git-workflow-template.md)复制到保存目录。
   若项目使用其他分支名，在副本中按分支角色替换 `main` 和 `dev`。
3. 在项目根目录的 `AGENTS.md` 中添加或更新以下入口，
   用工作流文档相对于项目根目录的路径替换 `{{doc}}`。

```md
## Git Workflow

执行 Git 操作前，必须阅读并遵循 [Git 工作流]({{doc}})。
```

## Verification

- 验证 `AGENTS.md` 中的入口链接及工作流文档路径。
- 核对工作流文档中的分支名称与项目实际配置是否一致。
- 检查工作流的初始化状态，列出尚未完成及无法核实的事项。
