# JPocket 插件仓库框架 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 JPocket 搭成一个同时是 Claude Code 插件、Codex 插件、并且自带插件目录的 skill 仓库，配一个管理脚本（link / unlink / new / validate / bump）和 CI 校验。

**Architecture:** `skills/<名字>/SKILL.md` 是唯一内容源。四个 JSON 清单让 Claude Code（`.claude-plugin/`）和 Codex（根 `plugin.json` + `.agents/plugins/marketplace.json`）把仓库根识别为插件和插件目录。`scripts/jpocket.py` 是单文件、仅标准库的管理脚本，所有函数接收 `root`/`targets` 参数以便在临时目录里测试。

**Tech Stack:** Python 3.9+ 标准库（`argparse`、`json`、`re`、`pathlib`、`unittest`），GitHub Actions，`claude plugin validate`（本机可选）。

**Spec:** `docs/superpowers/specs/2026-12-11-jpocket-plugin-repo-design.md`

## Global Constraints

- Python 代码兼容 3.9（本机 `/usr/bin/python3` 是 3.9.6）：文件开头 `from __future__ import annotations`，不用 `match`、不在运行时用 `X | Y` 类型。
- 只用 Python 标准库；测试用 `unittest`，不用 pytest。
- 所有文件读写显式 `encoding="utf-8"`（CI 的 locale 可能不是 UTF-8）。
- 插件名、两个插件目录名都是 `jpocket`；初始版本 `0.1.0`。
- 版本号只出现在 `.claude-plugin/plugin.json` 和 `plugin.json`，两个 marketplace 文件不写 `version`。
- skill 名规则：`^[a-z0-9]+(-[a-z0-9]+)*$`，长度 ≤ 64，必须等于文件夹名；`description` 去掉首尾空白后非空，字符数 ≤ 1024。
- 清单里不写邮箱；作者只用 GitHub 账号 `jiejiejlj`、`https://github.com/jiejiejlj`。
- 脚本输出用英文；README、AGENTS.md 用中文；清单和示例 skill 的描述用英文。
- 测试命令：`python3 -m unittest discover -s tests -v`（在仓库根运行）。

## Review Focus

- 用户 `~/.claude/skills/<名字>` 已经是一个真实文件夹（不是链接）时，`link` 必须跳过并报告冲突，绝不覆盖或删除它。→ Task 4 `test_link_skips_real_directory`
- macOS 在 `skills/` 里留下的 `.DS_Store` 这类普通文件必须被忽略，不能被当成"缺 SKILL.md 的 skill"报错。→ Task 2 `test_validate_ignores_plain_files_in_skills`
- `description` 用 YAML 折叠写法（`description: >` 加缩进续行）或带冒号的引号字符串时，必须能正确解析，不能误报为缺失。→ Task 2 `test_parse_frontmatter_block_and_quoted`
- 中文 `description` 按字符数而不是字节数计长度：1024 个汉字通过，1025 个报错。→ Task 2 `test_description_length_counts_characters`
- skill 改名或删除后，`~/.claude/skills` 里留下指向本仓库的失效链接；`unlink` 必须把它清掉，但不碰指向别处的链接。→ Task 4 `test_unlink_removes_dangling_repo_links_only`

---

## File Structure

| 文件 | 职责 |
|------|------|
| `.claude-plugin/plugin.json` | Claude Code 插件清单（带版本号） |
| `.claude-plugin/marketplace.json` | Claude Code 插件目录，单个条目 `source: "./"` |
| `plugin.json` | 通用 Agent Plugins 清单，Codex 读取（带版本号） |
| `.agents/plugins/marketplace.json` | Codex 插件目录 |
| `skills/hello-jpocket/SKILL.md` | 示例 skill，用于端到端验证 |
| `templates/SKILL.md` | `new` 命令用的模板，含 `{{name}}` 占位 |
| `scripts/jpocket.py` | 管理脚本：解析、校验、新建、改版本、链接 |
| `tests/test_jpocket.py` | 管理脚本的单元测试 |
| `.github/workflows/validate.yml` | CI：跑单元测试和 validate |
| `AGENTS.md` / `CLAUDE.md` | 仓库约定（CLAUDE.md 只有一行 `@AGENTS.md`） |
| `README.md` | 安装说明 + 开发说明 |
| `LICENSE` / `.gitignore` | MIT；忽略 `__pycache__/`、`.DS_Store` |

---

### Task 1: 插件清单、示例 skill、模板

**Files:**
- Create: `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `plugin.json`, `.agents/plugins/marketplace.json`
- Create: `skills/hello-jpocket/SKILL.md`, `templates/SKILL.md`
- Create: `LICENSE`, `.gitignore`

**Interfaces:**
- Produces: 上面四个清单的确切内容（Task 2 的 `check_manifests` 按这些字段校验）；模板里的占位符 `{{name}}` 和描述前缀 `TODO`（Task 3 的 `new_skill`、Task 2 的校验依赖它）。

- [ ] **Step 1: 写四个清单（确切内容）**

`.claude-plugin/plugin.json`：
```json
{
  "name": "jpocket",
  "version": "0.1.0",
  "description": "JPocket: a personal pocket of agent skills, shared by Claude Code and Codex.",
  "author": { "name": "jiejiejlj", "url": "https://github.com/jiejiejlj" },
  "homepage": "https://github.com/jiejiejlj/JPocket",
  "repository": "https://github.com/jiejiejlj/JPocket",
  "license": "MIT",
  "keywords": ["skills", "agent-skills"]
}
```

`plugin.json`（仓库根）：与上面相同的字段，开头多一行
`"$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",`。

`.claude-plugin/marketplace.json`：
```json
{
  "name": "jpocket",
  "owner": { "name": "jiejiejlj", "url": "https://github.com/jiejiejlj" },
  "plugins": [
    {
      "name": "jpocket",
      "source": "./",
      "description": "JPocket: a personal pocket of agent skills, shared by Claude Code and Codex."
    }
  ]
}
```

`.agents/plugins/marketplace.json`：
```json
{
  "name": "jpocket",
  "interface": { "displayName": "JPocket" },
  "plugins": [
    {
      "name": "jpocket",
      "source": { "source": "url", "url": "./" },
      "policy": { "installation": "AVAILABLE", "authentication": "ON_INSTALL" },
      "category": "Productivity"
    }
  ]
}
```

- [ ] **Step 2: 写示例 skill 和模板**

`skills/hello-jpocket/SKILL.md`：frontmatter `name: hello-jpocket`，
`description: Example skill from JPocket. Use when the user asks whether JPocket is installed or working (e.g. "is jpocket working?").`
正文：让 agent 回复一句 `JPocket is installed and working.`，并说明自己是从哪个工具加载的。正文不超过 15 行。

`templates/SKILL.md`：
```markdown
---
name: {{name}}
description: TODO — say what this skill does and exactly when the agent should use it.
---

# {{name}}

TODO: step-by-step instructions for the agent.
```

- [ ] **Step 3: 写 LICENSE（MIT，`Copyright (c) 2026 jiejiejlj`）和 `.gitignore`（`__pycache__/`、`.DS_Store`）**

- [ ] **Step 4: 校验**

Run: `for f in .claude-plugin/plugin.json .claude-plugin/marketplace.json plugin.json .agents/plugins/marketplace.json; do python3 -m json.tool "$f" >/dev/null && echo "ok $f"; done`
Expected: 四行 `ok ...`

Run: `claude plugin validate .`
Expected: `Validation passed`（允许 "passed with warnings"，但要把 warning 原文贴进任务报告）

- [ ] **Step 5: Commit**

```bash
git add .claude-plugin plugin.json .agents skills templates LICENSE .gitignore
git commit -m "feat: add plugin manifests, example skill and template"
```

---

### Task 2: `validate`（解析 frontmatter + 校验 skill 和清单）

**Files:**
- Create: `scripts/jpocket.py`
- Test: `tests/test_jpocket.py`

**Interfaces:**
- Consumes: Task 1 的四个清单和 `templates/SKILL.md` 的 `TODO` 前缀约定。
- Produces（后续任务复用，名字不可改）：
  - 常量 `REPO_ROOT: Path`（`Path(__file__).resolve().parent.parent`）、`NAME_RE`、`MAX_NAME = 64`、`MAX_DESC = 1024`、
    `VERSION_FILES = (".claude-plugin/plugin.json", "plugin.json")`、
    `MANIFEST_FILES = VERSION_FILES + (".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json")`、
    `SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")`
  - `parse_frontmatter(text: str) -> dict[str, str]`：无 frontmatter 时抛 `ValueError`
  - `skill_dirs(root: Path) -> list[Path]`：`root/skills` 下不以 `.` 开头的**文件夹**，按名字排序；`skills/` 不存在返回 `[]`
  - `check_skill(skill_dir: Path) -> list[str]`：错误信息列表，空表示通过
  - `check_manifests(root: Path) -> list[str]`
  - `validate(root: Path) -> list[str]`：`skill_dirs` 为空时给出 `"no skills found in skills/"`，否则汇总所有 `check_skill` 和 `check_manifests` 的错误
  - `main(argv: list[str] | None = None, root: Path = REPO_ROOT, targets: list[Path] | None = None) -> int`
  - 测试辅助（放在 `tests/test_jpocket.py`）：`make_repo(root: Path, skills: dict[str, str], version: str = "0.1.0") -> Path`，写出四个最小清单和给定的 `skills/<名字>/SKILL.md` 内容

- [ ] **Step 1: 写失败的测试**

测试文件开头把 `scripts/` 加进 `sys.path` 再 `import jpocket`。每个测试用 `tempfile.TemporaryDirectory()`。

```python
def test_parse_frontmatter_block_and_quoted(self):
    text = "---\nname: a-b\ndescription: >\n  first line\n  second: line\nother: 'x: y'\n---\nbody\n"
    fm = jpocket.parse_frontmatter(text)
    self.assertEqual(fm["name"], "a-b")
    self.assertEqual(fm["description"], "first line second: line")
    self.assertEqual(fm["other"], "x: y")

def test_parse_frontmatter_crlf(self):
    fm = jpocket.parse_frontmatter("---\r\nname: a\r\ndescription: d\r\n---\r\n")
    self.assertEqual(fm, {"name": "a", "description": "d"})

def test_parse_frontmatter_missing_raises(self):
    with self.assertRaises(ValueError):
        jpocket.parse_frontmatter("# no frontmatter\n")

def test_valid_skill_passes(self):            # name == 文件夹名, 普通描述 → []
def test_name_must_match_directory(self):     # 文件夹 foo, name: bar → 错误信息含 "foo" 和 "bar"
def test_name_format_rejected(self):          # 文件夹和 name 都是 "Foo_Bar" / "a--b" / "-a" → 各有 1 条错误
def test_missing_description(self):           # 无 description → 错误含 "description"
def test_template_description_rejected(self): # description 以 "TODO" 开头 → 错误含 "TODO"
def test_missing_skill_md(self):              # skills/foo/ 空文件夹 → 错误含 "SKILL.md"

def test_description_length_counts_characters(self):
    # "汉" * 1024 → check_skill 返回 []；"汉" * 1025 → 1 条错误含 "1024"

def test_validate_ignores_plain_files_in_skills(self):
    # make_repo 含一个合法 skill，再写 skills/.DS_Store 和 skills/notes.txt → validate(root) == []

def test_validate_reports_no_skills(self):     # make_repo(skills={}) → ["no skills found in skills/"]
def test_versions_must_match(self):            # 把 plugin.json 的 version 改成 0.2.0 → 错误含 "0.1.0" 和 "0.2.0"
def test_version_must_be_semver(self):         # 两个 version 都是 "v1" → 错误含 "v1"
def test_plugin_names_must_match(self):        # 改 .agents/plugins/marketplace.json 的 plugins[0].name → 错误含该文件路径
def test_invalid_json_reported(self):          # plugin.json 写成 "{" → 错误含 "plugin.json"，不抛异常
def test_repo_itself_validates(self):          # validate(jpocket.REPO_ROOT) == []
def test_main_validate_exit_codes(self):       # main(["validate", "--no-claude"], root=好仓库) == 0；坏仓库 == 1
```

- [ ] **Step 2: 运行测试，确认失败**

Run: `python3 -m unittest discover -s tests -v`
Expected: FAIL（`ModuleNotFoundError: No module named 'jpocket'`）

- [ ] **Step 3: 实现 `scripts/jpocket.py` 的校验部分和 `main` 的 `validate` 子命令**

`parse_frontmatter` 的规则（这是测试没完全确定的部分）：
- 先把 `\r\n` 换成 `\n`；第一行必须正好是 `---`，到下一个正好是 `---` 的行为止；找不到就 `ValueError`。
- 顶层行 `key: value`（`key` 不缩进）。`value` 去掉首尾空白；被成对的 `'` 或 `"` 包住时去掉引号。
- `value` 是 `>`、`>-`、`|`、`|-` 时，收集后面所有缩进行（去掉缩进）：`>` 系用空格连接，`|` 系用 `\n` 连接，最后去掉首尾空白。
- 其他行（列表、嵌套）忽略。

`check_manifests`：四个 `MANIFEST_FILES` 都要存在并能 `json.loads`（失败记一条错误后跳过这个文件的其余检查）；以 `.claude-plugin/plugin.json` 的 `name` 为基准，`plugin.json` 的 `name` 和两个 marketplace 里每个 `plugins[].name` 都要相等；两个 `VERSION_FILES` 的 `version` 相等且匹配 `SEMVER_RE`。错误信息带文件相对路径。

`main`：`argparse` 子命令 `validate`（可选 `--no-claude`）。打印每条错误（`error: ...`），有错返回 1。没有错误、没有 `--no-claude`、且 `shutil.which("claude")` 存在时，再跑 `claude plugin validate <root>`，退出码非 0 就返回 1。全部通过打印 `ok: N skills, manifests consistent (version X)` 并返回 0。文件末尾 `if __name__ == "__main__": sys.exit(main())`。

- [ ] **Step 4: 运行测试，确认通过**

Run: `python3 -m unittest discover -s tests -v`
Expected: 全部 PASS

Run: `python3 scripts/jpocket.py validate`
Expected: `ok: 1 skills, manifests consistent (version 0.1.0)`，退出码 0

- [ ] **Step 5: Commit**

```bash
git add scripts/jpocket.py tests/test_jpocket.py
git commit -m "feat: add jpocket validate for skills and manifests"
```

---

### Task 3: `new` 和 `bump`

**Files:**
- Modify: `scripts/jpocket.py`
- Test: `tests/test_jpocket.py`

**Interfaces:**
- Consumes: `NAME_RE`、`MAX_NAME`、`VERSION_FILES`、`SEMVER_RE`、`main`（Task 2）；`templates/SKILL.md`（Task 1）。
- Produces: `new_skill(root: Path, name: str) -> Path`（返回新建的 `SKILL.md` 路径；名字不合法或已存在时抛 `ValueError`）；`bump(root: Path, version: str) -> None`（版本不合法时抛 `ValueError`）；`main` 新增子命令 `new NAME`、`bump VERSION`。

- [ ] **Step 1: 写失败的测试**

```python
def test_new_skill_creates_from_template(self):
    # 临时仓库里复制真实 templates/SKILL.md；new_skill(root, "my-skill")
    # → skills/my-skill/SKILL.md 存在，parse_frontmatter 后 name == "my-skill"，正文含 "# my-skill"，不含 "{{name}}"
    # → check_skill 报 TODO 错误（提醒用户去填描述）

def test_new_skill_rejects_bad_names(self):
    for bad in ["My-Skill", "my skill", "技能", "-a", "a" * 65]:
        # 抛 ValueError，且 skills/ 下没有新文件夹

def test_new_skill_refuses_existing(self):    # 已有 skills/foo → 抛 ValueError，原 SKILL.md 内容不变

def test_bump_updates_both_versions(self):
    # bump(root, "0.2.0") → 两个 VERSION_FILES 的 version == "0.2.0"；其他字段和 key 顺序不变；
    # 文件以 2 空格缩进、结尾一个换行；两个 marketplace 文件字节不变；validate(root) == []

def test_bump_rejects_invalid_version_atomically(self):
    for bad in ["v1.2.3", "1.2", "1.2.3-beta", ""]:
        # 抛 ValueError，两个 VERSION_FILES 字节不变

def test_main_new_and_bump(self):             # main(["new","x-y"], root=...) == 0；main(["bump","9.9.9"], root=...) == 0；main(["bump","bad"], root=...) == 1
```

- [ ] **Step 2: 运行测试，确认失败**

Run: `python3 -m unittest discover -s tests -v`
Expected: 新测试 FAIL（`AttributeError: module 'jpocket' has no attribute 'new_skill'`）

- [ ] **Step 3: 实现 `new_skill`、`bump` 和两个子命令**

`bump` 先校验版本，再读入两个文件，全部成功后才写回（`json.dumps(data, indent=2, ensure_ascii=False) + "\n"`）。`main` 捕获 `ValueError`，打印 `error: ...` 返回 1；`new` 成功打印新文件路径和下一步提示 `edit the description, then run: python3 scripts/jpocket.py validate`。

- [ ] **Step 4: 运行测试，确认通过**

Run: `python3 -m unittest discover -s tests -v`
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
git add scripts/jpocket.py tests/test_jpocket.py
git commit -m "feat: add jpocket new and bump commands"
```

---

### Task 4: `link` 和 `unlink`

**Files:**
- Modify: `scripts/jpocket.py`
- Test: `tests/test_jpocket.py`

**Interfaces:**
- Consumes: `skill_dirs`、`main`（Task 2）。
- Produces:
  - `DEFAULT_TARGETS = [Path.home() / ".claude" / "skills", Path.home() / ".agents" / "skills"]`
  - `link(root: Path, targets: list[Path]) -> list[tuple[str, Path]]`：每个（skill × 目标目录）一条，状态是 `"linked"`、`"unchanged"`、`"conflict"` 之一，第二项是目标路径
  - `unlink(root: Path, targets: list[Path]) -> list[Path]`：返回被删除的链接
  - `main` 新增子命令 `link`、`unlink`；`targets` 参数为 `None` 时用 `DEFAULT_TARGETS`

- [ ] **Step 1: 写失败的测试**

```python
def test_link_creates_symlinks_in_every_target(self):
    # 两个 skill、两个临时目标目录（不存在，要自动创建）→ 4 条 "linked"；
    # 每个 target/<name> 是链接，resolve() == (root/"skills"/name).resolve()

def test_link_is_idempotent(self):            # 再跑一次 → 全是 "unchanged"

def test_link_skips_real_directory(self):
    # target/foo 是真实文件夹且里面有 keep.txt → foo 的状态 "conflict"，keep.txt 还在，target/foo 不是链接

def test_link_skips_foreign_symlink(self):    # target/foo 是指向别处的链接 → "conflict"，链接目标不变

def test_unlink_removes_dangling_repo_links_only(self):
    # target/ 里放：指向 root/skills/foo 的链接（foo 存在）、指向 root/skills/gone 的失效链接、
    # 指向其他目录的链接、一个真实文件夹 → unlink 后只剩后两个；返回值恰好是前两个路径

def test_main_link_uses_given_targets(self):  # main(["link"], root=..., targets=[tmp]) == 0；有 conflict 时 == 1
```

- [ ] **Step 2: 运行测试，确认失败**

Run: `python3 -m unittest discover -s tests -v`
Expected: 新测试 FAIL（`AttributeError: ... 'link'`）

- [ ] **Step 3: 实现 `link`、`unlink` 和两个子命令**

"指向本仓库"的判断：用 `os.readlink` 读出链接目标，相对路径就按链接所在目录拼成绝对路径，再 `os.path.normpath`，然后看它是否在 `(root / "skills")` 之下（`Path.is_relative_to`，3.9 可用；`root` 先 `resolve()`）。不要用 `Path.resolve()` 判断失效链接。`link` 把链接写成指向 skill 文件夹的绝对路径。`main link` 每条打印 `linked|unchanged|conflict  <路径>`；有 conflict 返回 1，并提示 `remove or rename the existing entry, then re-run`。`main unlink` 打印每个被删除的路径。

- [ ] **Step 4: 运行测试，确认通过**

Run: `python3 -m unittest discover -s tests -v`
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
git add scripts/jpocket.py tests/test_jpocket.py
git commit -m "feat: add jpocket link and unlink commands"
```

---

### Task 5: CI、仓库约定、README

**Files:**
- Create: `.github/workflows/validate.yml`, `AGENTS.md`, `CLAUDE.md`
- Modify: `README.md`

**Interfaces:**
- Consumes: Task 2–4 的命令行用法（`python3 scripts/jpocket.py link|unlink|new NAME|validate|bump VERSION`）。

- [ ] **Step 1: 写 CI**

`.github/workflows/validate.yml`：触发 `push` 和 `pull_request`；`ubuntu-latest`；`actions/checkout@v4`；`actions/setup-python@v5` 用 `python-version: "3.9"`；两步：`python -m unittest discover -s tests -v`、`python scripts/jpocket.py validate --no-claude`。

- [ ] **Step 2: 写 AGENTS.md 和 CLAUDE.md**

`CLAUDE.md` 只有一行 `@AGENTS.md`。`AGENTS.md`（中文，≤ 60 行）写清楚：
- 仓库是什么，`skills/` 是唯一内容源，不要在别处复制 skill
- 新增 skill 的流程：`new <名字>` → 写 description（说清楚做什么、什么时候用）和正文 → `validate` → `bump`（改了 skill 就要升版本，否则已安装的人收不到更新）→ 提交
- 规则：名字规则和长度限制（同 Global Constraints）；`SKILL.md` 控制在 500 行以内，长内容放同目录的其他文件并在正文里引用
- 不要手改版本号，用 `bump`；本机 `link` 和安装插件二选一
- 第一个真实 skill 加入时删除 `skills/hello-jpocket`

- [ ] **Step 3: 重写 README.md（中文）**

章节：一句话介绍；安装（Claude Code 两条命令 `/plugin marketplace add jiejiejlj/JPocket`、`/plugin install jpocket@jpocket`；Codex `codex plugin marketplace add jiejiejlj/JPocket` 后在 App 插件列表安装；其他工具 `npx skills add jiejiejlj/JPocket`）；更新（Claude Code `/plugin marketplace update jpocket`，Codex `codex plugin marketplace upgrade jpocket`）；开发（五个子命令各一行 + "link 和安装插件二选一"）；许可证 MIT。

- [ ] **Step 4: 本地跑一遍 CI 的命令**

Run: `python3 -m unittest discover -s tests -v && python3 scripts/jpocket.py validate --no-claude`
Expected: 测试全部 PASS，最后一行 `ok: 1 skills, manifests consistent (version 0.1.0)`

- [ ] **Step 5: Commit**

```bash
git add .github AGENTS.md CLAUDE.md README.md
git commit -m "docs: add CI, repo conventions and install guide"
```

---

### Task 6: 端到端验证

**Files:** 无改动（只在 scratchpad 临时目录里操作，不碰用户的 `~/.claude`）

- [ ] **Step 1: 在隔离的 Claude Code 配置里装插件**

```bash
T=$(mktemp -d)
export CLAUDE_CONFIG_DIR="$T/cfg" CLAUDE_CODE_PLUGIN_CACHE_DIR="$T/plugins"
claude plugin marketplace add "$PWD"
claude plugin install jpocket@jpocket
claude plugin list --json
claude plugin details jpocket@jpocket
```
Expected: `list` 里有 `jpocket`；`details` 列出 skill `hello-jpocket`。确认 `ls ~/.claude/plugins/cache` 里没有新出现 `jpocket`（隔离生效）。若隔离没生效，停下并报告，不要清理用户目录。

- [ ] **Step 2: 用临时目标目录试一次 link**

Run: `python3 -c "import sys; sys.path.insert(0,'scripts'); import jpocket, tempfile, pathlib; t=pathlib.Path(tempfile.mkdtemp()); print(jpocket.link(jpocket.REPO_ROOT,[t])); print(sorted(p.name for p in t.iterdir()))"`
Expected: 一条 `linked`，目录里有 `hello-jpocket`

- [ ] **Step 3: 报告给用户的手动验证清单（推送到 GitHub 之后）**

- Codex App：`codex plugin marketplace add jiejiejlj/JPocket`（或在 App 里添加），在插件列表里安装 JPocket，新会话里问 "is jpocket working?"，应触发 `hello-jpocket`。重点确认 `.agents/plugins/marketplace.json` 的 `{"source": "url", "url": "./"}` 能被识别。
- 自己日常使用：`python3 scripts/jpocket.py link`（会写入 `~/.claude/skills` 和 `~/.agents/skills`）。
