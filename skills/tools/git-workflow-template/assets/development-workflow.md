# Git 工作流

- 推荐通过 PR 合入改动。
- 推荐按 Conventional Commits 格式编写 commit message 和 PR 标题。

## Branch

### 分支定义

**核心分支**

- `{{main}}` 维护稳定版本。
- `{{dev}}` 集成下一版本的改动。

**日常分支**

按任务创建，如 `feat/search`、`fix/login`。

### 分支流程

| 任务 | 分支路径 | 建议合并方式 |
| --- | --- | --- |
| 日常开发与修复 | `{{dev}}` → `<类型>/<主题>` → `{{dev}}` | Squash and merge |
| 正式发布 | `{{dev}}` → `release/<版本>` → `{{main}}` | Create a merge commit |
| 已发布版本的紧急修复 | `{{main}}` → `hotfix/<版本>` → `{{main}}` | Squash and merge |
| 改动回流（`{{main}}` 存在独有改动时） | `{{main}}` → `{{dev}}` | 优先使用 fast-forward，分叉时使用 merge commit |

## Tag

新 tag 只能指向 `{{main}}` 上已验收的 commit。创建 tag 和发布需分别授权。
