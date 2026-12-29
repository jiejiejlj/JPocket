# JPocket 仓库约定

JPocket 是一个 agent skill 合集，同时是 Claude Code 插件、Codex 插件，并且自带两边的插件目录。

## 结构

- 维护技能时，开发工作放在 `skills/dev/`，日常使用放在 `skills/daily/`，实用工具放在 `skills/tools/`。领域中可直接放 `<名字>/SKILL.md`，也可加子目录，例如 `skills/dev/chat/chat-handoff/SKILL.md`。技能名在整个仓库内保持唯一，不要把 skill 复制到别处。
- `.claude-plugin/plugin.json`、`.codex-plugin/plugin.json` 是全量包清单，各写一份版本号。`skills` 数组列出直接包含技能文件夹的目录。根目录的通用 `plugin.json` 会覆盖 Codex 的目录配置，请勿添加。
- `.claude-plugin/marketplace.json`、`.agents/plugins/marketplace.json`：插件目录，不写版本号。
  第一项是全量包 `jpocket`。运行 `sync-packages` 后，每个有技能的一级目录对应一个领域包（`jpocket-dev`、`jpocket-daily` 或 `jpocket-tools`），空目录和子目录不单独发布。领域名称和说明维护在 `scripts/jpocket.py` 的 `PACKAGE_INFO`。
- `templates/SKILL.md.tmpl`：新建 skill 的模板。故意不叫 `SKILL.md`，免得安装工具把它当成 skill。
- `scripts/jpocket.py`：管理脚本，只用 Python 3.9+ 标准库。

## Git Workflow

执行 Git 操作前，必须阅读并遵循 [Git 工作流](docs/git-workflow-template.md)。

## 工具类 skill 的 PowerShell 约定

- `skills/tools/` 下的 PowerShell 脚本统一使用 PowerShell 7.0 及以上版本。每个 `.ps1`（含辅助脚本和对应测试）在开头声明 `#Requires -Version 7.0`，使用 UTF-8 编码。
- 在 `SKILL.md` 中写明运行环境和外部依赖。运行前检查 `pwsh`（Windows 上为 `pwsh.exe`）及其实际版本，用 `pwsh -NoProfile -File` 执行脚本。找不到可用版本时提示安装或升级并停止，不自动安装依赖。
- 不维护 Windows PowerShell 5.1 兼容代码，不回退到 `powershell.exe`，不通过兼容层调用旧模块。按需检查原生模块及所需命令。可选功能不可用时说明原因并跳过，缺少执行所需的检查或备份能力时停止该项操作。
- 使用 PowerShell 7+ 验证正常路径和依赖不可用的情况。涉及删除或系统变更的测试使用隔离数据。

## 新增或修改 skill 的流程

1. 运行 `python3 scripts/jpocket.py new <名字> --group <目录>` 从模板生成技能。目录相对于 `skills/`，例如 `dev/plan`、`daily/writing` 或 `tools`。原来的 `--group chat` 等简写仍适用。名称前缀只用于新建时推断默认目录，归属以所在领域为准。
2. 写 `description`：说清楚这个 skill 做什么，以及 agent **什么时候**该用它。工具靠这句话决定是否触发。
3. 写正文：给 agent 的分步说明。
4. 新增、移动、改名或移除 skill 后，运行 `python3 scripts/jpocket.py sync-packages` 同步全量包和分包，并更新 README 的「按任务找技能」。运行 `python3 scripts/jpocket.py validate` 检查格式和清单。
5. `python3 scripts/jpocket.py bump <新版本号>`：**只要改了 skill 就升版本**，否则已经安装的人收不到更新。
   规则从严：除了 `.github/`、`docs/`、`scripts/`、`templates/`、`tests/` 和 `.gitignore`、`AGENTS.md`、`CLAUDE.md`、`LICENSE`、`README.md`，
   改了其他任何文件都要升，新版本号必须比旧的大（按数字比，0.9.0 → 0.10.0 算变大）。名单在 `scripts/jpocket.py` 的 `NO_BUMP_PATHS`。
   - 新增 skill 或明显的新能力：升中间位，例如 0.1.0 → 0.2.0。
   - 修正措辞、修 bug：升最后一位，例如 0.2.0 → 0.2.1。
   - 日常开发运行 `python3 scripts/jpocket.py check-bump origin/dev`，目标为 `main` 时改用 `origin/main`。检查包含未提交的改动。
     CI 对 PR 按目标分支检查，推送到 `dev` 或 `main` 时与推送前的版本比较。
6. 提交。

编写或审核 `rule-*` 时，参阅 [Rule 类 Skill 编写指南](docs/rule-skill-guide.md)，核对触发条件、正文格式、授权边界和复测方法。

## 规则

- `name` 必须等于文件夹名，只用小写字母、数字和单个连字符（`^[a-z0-9]+(-[a-z0-9]+)*$`），最多 64 个字符。
- `description` 不能为空，最多 1024 个字符，不能保留模板里的 `TODO`。
- frontmatter 的值有下面任何一种情况，就把整个值用双引号包起来（里面的双引号写成 `\"`）：
  含有 `: ` 或 ` #`；以 `` ` ``、`@`、`[`、`{`、`*`、`&`、`!`、`%`、`|`、`>`、`- ` 等符号开头。
  单引号里的 `'` 要写成 `''`；引号包起来的值必须写在一行里。
  原因：有的写法会让 Claude Code 解析失败，把这个 skill 的字段全部当成空的（例如单引号里出现单独的 `'`）；
  有的写法会被严格的 YAML 解析器拒绝或悄悄截断（例如 ` #` 后面的内容会被当成注释丢掉）。`validate` 会拦下这些写法。
- `SKILL.md` 控制在 500 行以内。长内容放在同一文件夹的其他文件里，再在正文里引用。
- 不要手改版本号，用 `bump`，它会同时改两个 `plugin.json`。
- 改 `scripts/jpocket.py` 时先写测试：`python3 -m unittest discover -s tests -v`。

## 本机使用

- `python3 scripts/jpocket.py link`：把每个 skill 软链接到 `~/.claude/skills` 和 `~/.agents/skills`，改动立即生效。
- `python3 scripts/jpocket.py unlink`：移除这些链接，也会清掉改名或删除后留下的失效链接。
- 在自己的电脑上，`link` 和安装 JPocket 插件二选一，否则同一个 skill 会出现两次。
