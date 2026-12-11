# JPocket 插件仓库框架：设计（短版）

日期：2026-12-11

## 意图

JPocket 是个人 skill 仓库，内容只维护一份，Claude Code 和 Codex 共用。
目前主要自己用，同时公开，让别人能一条命令装进自己的工具。
这一步只搭框架，真实的 skill 以后慢慢加。

## 目标、非目标、反目标

**目标**
- `skills/` 是唯一的内容来源。
- 别人在 Claude Code 和 Codex 里各用一条命令安装，之后在工具里一键更新。
- 我在本地改 skill，两个工具立即生效，不用重新安装。
- 新增 skill 成本低：一条命令生成模板，一条命令校验。

**非目标（这次不做，结构上留好扩展空间）**
- Cursor、Gemini CLI 等其他工具。以后各加一个清单文件即可。
- 按主题拆成多个插件（方案 C）。
- 服务器、网页、注册表。
- 上架官方插件目录。

**反目标（做出来能用，但出现这些就算失败）**
- 同一个 skill 的内容复制在好几处，改了一处其他没跟上。
- 各清单的版本号不一致，导致某个工具装到旧版本。
- 运行校验要先装第三方包。

## 方案

| 方案 | 做法 | 取舍 |
|------|------|------|
| A 只放 skill 加软链接 | `skills/` 加链接脚本 | 最简单；但工具里没有更新入口，skill 名没有前缀，可能撞名 |
| **B 插件仓库（已选）** | `skills/` 加 Claude Code 和 Codex 的插件清单 | 一条命令安装，可一键更新，skill 带 `jpocket:` 前缀；代价是要同步 4 个清单，用脚本兜底 |
| C 一个仓库多个插件 | `plugins/<分组>/skills/` | 现在没内容可分；以后从 B 挪文件夹就能升级 |

放弃的方向：自建服务器加网页的"平台"。它和"目前主要自己用"不匹配，维护成本高。

选 B 的理由：结构和 A 完全兼容（`npx skills add` 照样能用），
在 A 的基础上几乎不多花成本，就能让别人在两个工具里都可以一条命令安装、一键更新。

## 设计

```
JPocket/
├── skills/
│   └── hello-jpocket/SKILL.md          # 示例 skill，用来端到端验证安装；加入第一个真实 skill 时删掉
├── templates/SKILL.md.tmpl             # 新建 skill 用的模板（故意不叫 SKILL.md，免得被安装工具当成 skill）
├── .claude-plugin/
│   ├── plugin.json                     # Claude Code 插件清单
│   └── marketplace.json                # Claude Code 插件目录，source 指向仓库根 "./"
├── plugin.json                         # 通用 Agent Plugins 清单（Codex 读取），自动发现 skills/
├── .agents/plugins/marketplace.json    # Codex 插件目录
├── scripts/jpocket.py                  # 管理脚本，只用 Python 3 标准库
├── .github/workflows/validate.yml      # push 和 PR 时自动跑校验
├── AGENTS.md                           # 仓库约定：怎么加 skill（Codex 会读）
├── CLAUDE.md                           # 只写一行 @AGENTS.md，让 Claude Code 读同一份约定
├── README.md                           # 安装说明（给别人）和开发说明（给自己）
└── LICENSE                             # MIT
```

**名字**：插件和插件目录都叫 `jpocket`。别人在 Claude Code 里装的是 `jpocket@jpocket`，
skill 显示为 `jpocket:<skill名>`。

**别人怎么装**
- Claude Code：`/plugin marketplace add jiejiejlj/JPocket`，然后 `/plugin install jpocket@jpocket`
- Codex：`codex plugin marketplace add jiejiejlj/JPocket`，然后在 App 的插件列表里安装（Codex 没有命令行安装命令）
- 其他支持 Agent Skills 的工具：`npx skills add jiejiejlj/JPocket`

**我自己怎么用**：运行 `python3 scripts/jpocket.py link`，把每个 `skills/<名字>` 软链接到
`~/.claude/skills/` 和 `~/.agents/skills/`。改完立即生效。
本机不要同时 link 和安装插件，否则同一个 skill 会出现两次。

**`scripts/jpocket.py` 的子命令**
- `link` / `unlink`：创建或移除软链接。
  - 目标位置已经有同名的真实文件夹，或者有指向别处的链接时，跳过并给出提示，不覆盖。
  - `unlink` 只删除指向本仓库的链接。
- `new <名字>`：从模板生成 `skills/<名字>/SKILL.md`。名字不合法或者已存在时报错。
- `validate`：
  - 每个 skill 文件夹里都有 `SKILL.md`。
  - 文件开头有 `name` 和 `description`。
  - `name` 等于文件夹名，只能用小写字母、数字和连字符，不超过 64 个字符。
  - `description` 不能为空，不超过 1024 个字符。
  - 所有 JSON 清单都能解析，插件名一致，两个 `plugin.json` 的版本号一致。
  - 本机装了 `claude` 命令时，额外跑一次 `claude plugin validate .`。
- `bump <版本号>`：一次性改掉两个 `plugin.json` 里的版本号。

## 我替你做的决定（都可以改）

- 脚本用 Python 3，只用标准库。macOS 自带（你本机是 3.9.6），不用 pip，比 bash 更好处理 JSON 和文件开头的字段。
- 许可证用 MIT。公开给别人用需要一个许可证，MIT 限制最少。
- 放一个示例 skill `hello-jpocket`。没有 skill 就无法验证两个工具真的能装上。
- Codex 清单用仓库根目录的 `plugin.json`（通用 Agent Plugins 格式）。Codex 官方文档说新插件应该用这个格式，`.codex-plugin/plugin.json` 只是兼容旧版的备用位置。这个格式也是跨工具的标准，符合"通用"的目标。（原设计写的是 `.codex-plugin/plugin.json`，查完文档后改了。）
- 版本号只写在两个 `plugin.json` 里，两个 marketplace 文件不写。Claude Code 以 `plugin.json` 的版本为准，在 marketplace 里再写一份只会多一个要同步的地方。
- 版本从 `0.1.0` 开始。

## 留给实现时确定

- 各清单的具体字段以 Claude Code 和 Codex 官方文档为准，`interface` 这类展示字段取最小可用集合。
- 收尾时实际验证：在 Claude Code 里从本地路径添加插件目录并装上，确认能看到 `jpocket:hello-jpocket`。Codex 没有命令行安装命令，推送到 GitHub 后由你在 App 里手动验证。
- Codex 插件目录里，指向仓库根目录的写法 `{"source": "url", "url": "./"}` 官方文档没给例子，这里沿用 superpowers 已经发布的写法，需要在 Codex 里实测确认。
