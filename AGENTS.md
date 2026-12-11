# JPocket 仓库约定

JPocket 是一个 agent skill 合集，同时是 Claude Code 插件、Codex 插件，并且自带两边的插件目录。

## 结构

- `skills/<名字>/SKILL.md`：**唯一的内容来源**。不要把 skill 复制到别处。
- `.claude-plugin/plugin.json`、`plugin.json`：插件清单，各写一份版本号。
- `.claude-plugin/marketplace.json`、`.agents/plugins/marketplace.json`：插件目录，不写版本号。
- `templates/SKILL.md`：新建 skill 的模板，不会被加载。
- `scripts/jpocket.py`：管理脚本，只用 Python 3.9+ 标准库。

## 新增或修改 skill 的流程

1. `python3 scripts/jpocket.py new <名字>`：从模板生成 `skills/<名字>/SKILL.md`。
2. 写 `description`：说清楚这个 skill 做什么，以及 agent **什么时候**该用它。工具靠这句话决定是否触发。
3. 写正文：给 agent 的分步说明。
4. `python3 scripts/jpocket.py validate`：检查格式和清单。
5. `python3 scripts/jpocket.py bump <新版本号>`：**只要改了 skill 就升版本**，否则已经安装的人收不到更新。
   - 新增 skill 或明显的新能力：升中间位，例如 0.1.0 → 0.2.0。
   - 修正措辞、修 bug：升最后一位，例如 0.2.0 → 0.2.1。
6. 提交。

第一个真实 skill 加入时，删除 `skills/hello-jpocket`。

## 规则

- `name` 必须等于文件夹名，只用小写字母、数字和单个连字符（`^[a-z0-9]+(-[a-z0-9]+)*$`），最多 64 个字符。
- `description` 不能为空，最多 1024 个字符，不能保留模板里的 `TODO`。
- frontmatter 的值里如果有 `: `，整个值要用引号包起来。否则 YAML 不合法，Claude Code 会把这个 skill 的字段全部当成空的。
- `SKILL.md` 控制在 500 行以内。长内容放在同一文件夹的其他文件里，再在正文里引用。
- 不要手改版本号，用 `bump`，它会同时改两个 `plugin.json`。
- 改 `scripts/jpocket.py` 时先写测试：`python3 -m unittest discover -s tests -v`。

## 本机使用

- `python3 scripts/jpocket.py link`：把每个 skill 软链接到 `~/.claude/skills` 和 `~/.agents/skills`，改动立即生效。
- `python3 scripts/jpocket.py unlink`：移除这些链接，也会清掉改名或删除后留下的失效链接。
- 在自己的电脑上，`link` 和安装 JPocket 插件二选一，否则同一个 skill 会出现两次。
