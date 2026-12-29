# JPocket

JPocket 是一个适用于 Claude Code、Codex 和其他 Agent Skills 工具的技能合集。装 `jpocket` 可获得全部技能，也可以只装常用的分包。

> **English:** JPocket is a pocket of agent skills packaged as a Claude Code plugin and a Codex plugin from one `skills/` folder.
> Install it in Claude Code with `/plugin marketplace add jiejiejlj/JPocket` then `/plugin install jpocket@jpocket`,
> in Codex with `codex plugin marketplace add jiejiejlj/JPocket` then `codex plugin add jpocket@jpocket`,
> or in any other Agent Skills tool with `npx skills add jiejiejlj/JPocket`.
> Choose `jpocket-dev@jpocket` for development, `jpocket-daily@jpocket` for everyday tasks, or `jpocket-tools@jpocket` for utilities.

## 选择安装范围

| 安装名 | 包含的技能 |
| --- | --- |
| `jpocket@jpocket` | 全部技能，保留 `jpocket:技能名` 的调用方式 |
| `jpocket-dev@jpocket` | [开发工作](skills/dev/)下的所有技能，包括对话协作、工程规则、项目审核和知识维护 |
| `jpocket-daily@jpocket` | [日常使用](skills/daily/)下的所有技能，包括话题交接 |
| `jpocket-tools@jpocket` | [实用工具](skills/tools/)下的所有技能，包括 Git 工作流模板和 Windows C 盘空间分析与清理 |

已安装全量包时无需再装分包，以免重复加载同一个技能。

## 按任务找技能

### 日常使用

[话题交接](skills/daily/topic-handoff/SKILL.md) 将当前会话中指定的话题及其相关上下文整理成独立文档，供新会话继续讨论。支持通过自然语言指定话题，生成文档前会与使用者确认交接话题和范围。

全量包中调用 `jpocket:topic-handoff`，日常使用包中调用 `jpocket-daily:topic-handoff`。

### 实用工具

手动调用 [Git 工作流模板](skills/tools/git-workflow-template/SKILL.md) 时，可指定当前项目内的文档目录，默认使用 `docs/`。例如传入 `guides/`，Agent 会将[模板](skills/tools/git-workflow-template/assets/git-workflow-template.md)复制到 `guides/git-workflow-template.md`，并在根目录的 `AGENTS.md` 中添加链接。全量包中调用 `jpocket:git-workflow-template`，工具包中调用 `jpocket-tools:git-workflow-template`。

[Windows C 盘空间分析和清理](skills/tools/win-c-cleaner/SKILL.md) 可用 `jpocket:win-c-cleaner` 或 `jpocket-tools:win-c-cleaner` 调用。从 0.15.0 起需要 PowerShell 7.0 及以上版本，可用 `pwsh.exe --version` 检查。Appx 模块不可用时会跳过 UWP 应用检查，磁盘分析和缓存清理仍可使用。

可以先说「看看 C 盘空间都用在哪了」或「分别预览 Chrome 和飞书的普通、代码和 GPU 缓存」。默认只检查。清理应用缓存前需确认并退出对应应用，保留 `CacheStorage` 和个人数据。

### 开发工作

下面是开发包内的分类。可以按名称前缀搜索，例如 `chat-`。会话交接在全量包中叫 `jpocket:chat-handoff`，在开发包中叫 `jpocket-dev:chat-handoff`。

| 开发分类 | 技能 |
| --- | --- |
| [工程规则](skills/dev/rule/) | [设计深模块](skills/dev/rule/rule-design-deep-modules/SKILL.md) · [比较方案](skills/dev/rule/rule-exhaust-the-design-space/SKILL.md) · [重新设计](skills/dev/rule/rule-redesign-from-first-principles/SKILL.md) · [领域建模](skills/dev/rule/rule-model-the-domain/SKILL.md) · [保证幂等](skills/dev/rule/rule-make-operations-idempotent/SKILL.md) · [简化代码](skills/dev/rule/rule-subtract-before-you-add/SKILL.md) · [迁移旧接口](skills/dev/rule/rule-migrate-callers-then-delete-legacy-apis/SKILL.md) · [防止错误复发](skills/dev/rule/rule-encode-lessons-in-structure/SKILL.md) |
| [对话协作](skills/dev/chat/) | [复述目标](skills/dev/chat/chat-restate-goal/SKILL.md) · [深化要求](skills/dev/chat/chat-sharpen-task/SKILL.md) · [分轮追问](skills/dev/chat/chat-grilling/SKILL.md) · [探索替代方案](skills/dev/chat/chat-explore-alternatives/SKILL.md) · [审议决策](skills/dev/chat/chat-deliberate/SKILL.md) · [重述术语](skills/dev/chat/chat-reframe-terms/SKILL.md) · [简化回复](skills/dev/chat/chat-simplify-reply/SKILL.md) · [交接会话](skills/dev/chat/chat-handoff/SKILL.md) |
| [项目审核](skills/dev/audit/) | [审核智能体指令](skills/dev/audit/audit-agent-docs/SKILL.md) · [核对项目一致性](skills/dev/audit/audit-project-consistency/SKILL.md) |
| [知识维护](skills/dev/mgr/) | [维护领域术语表](skills/dev/mgr/mgr-maintain-domain-glossary/SKILL.md) · [记录设计决策](skills/dev/mgr/mgr-record-design-decisions/SKILL.md) |

## 安装

每个客户端只需添加一次 JPocket 插件目录。下面的命令安装全量包。只需要某个分包时，将第二条命令中的 `jpocket@jpocket` 换成 `jpocket-dev@jpocket`、`jpocket-daily@jpocket` 或 `jpocket-tools@jpocket`。

### Claude Code

在 Claude Code 里运行：

```
/plugin marketplace add jiejiejlj/JPocket
/plugin install jpocket@jpocket
```

Claude Code 2.1.275 及以上也可以一步完成：`/plugin install jpocket --marketplace jiejiejlj/JPocket`。

只装工具包时运行 `/plugin install jpocket-tools@jpocket`。

### Codex

```
codex plugin marketplace add jiejiejlj/JPocket
codex plugin add jpocket@jpocket
```

只装工具包时运行 `codex plugin add jpocket-tools@jpocket`。也可以在 Codex App 的插件列表里选择 JPocket 来源，再选全量包或分包。

在本项目测试的 Codex CLI 0.177.1 中，默认提供给模型的技能列表显示名称和路径，省略描述。想让描述也参与技能选择，可以单次运行 `codex -c features.omit_skill_descriptions=false`。用 `codex features list` 核对本机开关。显示描述仍不能保证规则一定触发。

### 其他工具

用 `npx skills add jiejiejlj/JPocket --list` 预览分组，再安装所需技能。

```
npx skills add jiejiejlj/JPocket
```

## 更新和切换

- Claude Code 先运行 `claude plugin marketplace update jpocket`，再按安装名更新插件，例如 `claude plugin update jpocket@jpocket` 或 `claude plugin update jpocket-dev@jpocket`，重启后生效。
- Codex 运行 `codex plugin marketplace upgrade jpocket`，再开启新会话。

已安装 `jpocket@jpocket` 的用户可直接更新，原调用名保持不变。

从 0.14.0 起，`win-c-cleaner` 归入工具包。以前单独安装了 `jpocket-daily` 来清理 C 盘的用户，请停用旧包，更新插件目录后改装 `jpocket-tools@jpocket`，并将调用名改为 `jpocket-tools:win-c-cleaner`。

如果以前单独安装了 `jpocket-rule`、`jpocket-chat`、`jpocket-audit` 或 `jpocket-mgr`，请停用旧包，更新插件目录后改装 `jpocket-dev@jpocket` 或 `jpocket@jpocket`。项目指令中引用了完整调用名的，也要相应更新插件前缀。例如改装开发包后，`jpocket-chat:chat-handoff` 改为 `jpocket-dev:chat-handoff`。

## 按项目启用知识维护

JPocket 用 `mgr-` 标识管理类 Skill。可以分别告诉 Agent「为这个项目启用[领域术语表维护](skills/dev/mgr/mgr-maintain-domain-glossary/SKILL.md)」或「为这个项目启用[设计决策记录](skills/dev/mgr/mgr-record-design-decisions/SKILL.md)」。也可以等第一次有内容需要记录时，再选择持续维护、只记录这一次或跳过。

启用后，Agent 会把对应约定写入项目使用的 `AGENTS.md`、`CLAUDE.md` 或等效文件。已有资料沿用原位置。没有现成文档时，Agent 在首条内容确认后才创建 `GLOSSARY.md` 或 `docs/adr/` 下的记录。可以单独关闭任一项，已有资料保留。

如果项目指令已引用 0.7.0 的这两个 Skill，请把对应名称的前缀从 `rule-` 改成 `mgr-`。其他规则名称不变。

## 全项目一致性审核

手动调用 [`audit-project-consistency`](skills/dev/audit/audit-project-consistency/SKILL.md) 即可从项目根目录开始审核，无需事先列出待核对的说法。Agent 对照现行文档、术语、决策、配置、接口、实现和测试，报告冲突双方的位置、影响、验证建议和未覆盖的范围。审核只读，不会自动修改资料或启用持续维护。

日常使用 `mgr-*` 时不会自动启动这项审核。如果想评估给 Agent 的指令是否冗余或有必要保留，使用 [`audit-agent-docs`](skills/dev/audit/audit-agent-docs/SKILL.md)。

## 开发

日常开发从 `dev` 创建任务分支，PR 目标选 `dev`。发布、热修复和回流见 [Git 工作流](docs/git-workflow-template.md)。

开发技能放在 `skills/dev/`，日常技能放在 `skills/daily/`，工具技能放在 `skills/tools/`。一级目录决定安装包，子目录用于整理文件。例如 `skills/dev/plan/` 已为开发计划预留。加入或移动技能后运行 `sync-packages`，脚本会同步两个客户端的全量清单和插件目录。空目录不会生成安装入口。仓库约定见 [AGENTS.md](AGENTS.md)。

编写或审核 `rule-*` 时，参阅 [Rule 类 Skill 编写指南](docs/rule-skill-guide.md)，了解触发条件、正文格式、授权边界和复测方法。管理类 Skill 的授权边界和复测场景见[管理类 Skill 指南](docs/mgr-skill-guide.md)。

```
python3 scripts/jpocket.py new <名字> --group dev/plan  # 在开发计划目录新建技能
python3 scripts/jpocket.py new <名字> --group daily     # 在日常目录新建技能
python3 scripts/jpocket.py new <名字> --group tools     # 在工具目录新建技能
python3 scripts/jpocket.py sync-packages   # 新增、移动、改名或移除 skill 后同步清单
python3 scripts/jpocket.py validate        # 检查所有 skill 和插件清单
python3 scripts/jpocket.py bump <版本号>    # 同时修改两个 plugin.json 的版本号
python3 scripts/jpocket.py check-bump origin/dev  # PR 目标为 main 时改用 origin/main
python3 scripts/jpocket.py link            # 把 skill 软链接到 ~/.claude/skills 和 ~/.agents/skills
python3 scripts/jpocket.py unlink          # 移除这些链接
```

新建时可以省略与名称前缀一致的 `--group`，例如 `new chat-example` 默认放入 `skills/dev/chat/`。

在自己的电脑上，`link` 和安装插件二选一，否则同一个 skill 会出现两次。此前使用过 `link` 的开发者，迁移目录后先运行 `unlink`，再运行 `link` 重建链接。通过插件安装的用户按上文更新即可。

脚本只依赖 Python 3.9+ 标准库。测试：`python3 -m unittest discover -s tests -v`。

## 参考

### Gutiz 的 [win-c-cleaner](https://github.com/Gutiz/win-c-cleaner)

JPocket 收录了这个技能及其 PowerShell 脚本，调整了预览、确认、驱动筛选和备份校验。详见[上游提交与本地改动](skills/tools/win-c-cleaner/UPSTREAM.md)。该技能采用 [Apache-2.0 许可](skills/tools/win-c-cleaner/LICENSE)。

### Lauren Tan（poteto）的 [pstack](https://github.com/cursor/plugins/tree/main/pstack)

JPocket 从 [pstack 的工程原则](https://github.com/cursor/plugins/tree/main/pstack#principles)中选取了七条，改写为 `rule-*` 技能。

- 设计方案时，[比较多种原型](skills/dev/rule/rule-exhaust-the-design-space/SKILL.md)。如果原有假设不再成立，就[从第一性原理重新设计](skills/dev/rule/rule-redesign-from-first-principles/SKILL.md)。
- 编写代码时，[用领域模型表达约束](skills/dev/rule/rule-model-the-domain/SKILL.md)，为可能重试的操作[保证幂等性](skills/dev/rule/rule-make-operations-idempotent/SKILL.md)。
- 维护代码时，[先简化再扩展](skills/dev/rule/rule-subtract-before-you-add/SKILL.md)，[先迁移调用方再删除旧接口](skills/dev/rule/rule-migrate-callers-then-delete-legacy-apis/SKILL.md)，并[用自动检查防止同类错误反复出现](skills/dev/rule/rule-encode-lessons-in-structure/SKILL.md)。

[简化回复](skills/dev/chat/chat-simplify-reply/SKILL.md)、[用专业术语重述问题](skills/dev/chat/chat-reframe-terms/SKILL.md)和[审核智能体文档](skills/dev/audit/audit-agent-docs/SKILL.md)分别参考了 [bro](https://github.com/cursor/plugins/blob/main/pstack/skills/bro/SKILL.md)、[reframe](https://github.com/cursor/plugins/blob/main/pstack/skills/reframe/SKILL.md) 和 [no-prose](https://github.com/cursor/plugins/blob/main/pstack/skills/no-prose/SKILL.md)。

### Matt Pocock 的 [Skills for Real Engineers](https://github.com/mattpocock/skills)

- [深模块设计](skills/dev/rule/rule-design-deep-modules/SKILL.md)改编自 [codebase-design](https://github.com/mattpocock/skills/blob/main/skills/engineering/codebase-design/SKILL.md)，强调用简单的接口封装复杂行为。
- JPocket 将 [domain-modeling](https://github.com/mattpocock/skills/blob/main/skills/engineering/domain-modeling/SKILL.md) 中的两项工作拆成可独立启用的技能，分别用于[维护领域术语表](skills/dev/mgr/mgr-maintain-domain-glossary/SKILL.md)和[记录设计决策](skills/dev/mgr/mgr-record-design-decisions/SKILL.md)。
- [分轮追问](skills/dev/chat/chat-grilling/SKILL.md)和[会话交接](skills/dev/chat/chat-handoff/SKILL.md)分别改编自 [grilling](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md) 和 [handoff](https://github.com/mattpocock/skills/blob/main/skills/productivity/handoff/SKILL.md)。

### Felix Rieseberg 的 [How to be more ambitious](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/)

[深化任务要求](skills/dev/chat/chat-sharpen-task/SKILL.md)参考了文章中「Depth」一节的提示词。改写任务前，先明确专家会补充哪些要求、查阅哪些一手材料、使用哪些方法和工具，以及如何独立验证结果。

<details>
<summary>pstack 和 Skills for Real Engineers 的版权与 MIT 许可声明</summary>

```text
MIT License

Copyright (c) 2026 Lauren Tan
Copyright (c) 2026 Matt Pocock

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

</details>
