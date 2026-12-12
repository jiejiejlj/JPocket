# 七条 `rule-*` · 最终审核与改法

**最终审核** · 2026-12-12 · `feat/add-skills` · 针对提交 `f169755`（插件 `0.2.10`，`skills/` 的 Git 树 `3951980`）

这份文档按[审核意见](2026-12-12-rule-skill-descriptions-review.md)里“最终审核时会看什么”的六项，核对分支上最新版的七条规则，写给规则作者。后半部分附上审核方的改法：每个问题是怎么判断的，建议改成什么，改完怎么验证。

改法同时做成了两份可以直接应用的补丁，互不依赖：

- [规则与文档的补丁](2026-12-12-rule-skill-final-review-skills.patch)：七条规则、编写指南、`AGENTS.md` 和 `migrate` 用例的判定标准。
- [评测脚本的补丁](2026-12-12-rule-skill-final-review-evals.patch)：`tests/evals/` 下的脚本、测试和说明。

改法是建议，不是定稿。规则文字没有做过行为测试，措辞由作者决定。这次提交只新增本文和两份补丁，`skills/`、`tests/` 和其他文档都没有动。

## 结论

**内容可以合并，建议先改第 4 条和第 6 条各一处正文。“新描述有没有提高触发率”这一轮没有答案。**

- 六项里第 2、3、5、6 项满足，第 1 项基本满足，第 4 项（试跑结果）没有达到。
- 第 4 项没有达到，主要原因在环境：Codex CLI 从 0.176.0 起默认不给模型看 skill 的描述，另有 7 次请求被限流打断。[试跑报告](2026-12-12-rule-skill-review-results.md)自己写的是“本轮无法判断改写描述是否提高了触发率”，这个判断准确。
- 试跑里有一个值得记下的正面结果：模型只看得到名称和路径时，第 1–5 条各在预期场景读到一次，19 个反例一次都没有读。名称本身很可能在起作用。模型也可能先翻了文件头里的描述再做决定，原始记录可以分辨。
- 静态阅读发现两处会影响行为的正文问题，建议合并前改。第 4 条在迁移完成后没有一步让 Agent 提出删除建议。第 6 条“范围”一节的第一句和规则本身相抵。其余问题可以留到下一轮。
- 有五件事需要用户决定，列在[需要用户决定的事](#需要用户决定的事)。

## 对照清单

| # | 要看的内容 | 结果 | 依据 |
| --- | --- | --- | --- |
| 1 | 每条描述的最终文案，对各条意见的处理结果 | 基本满足 | 七条描述已定稿，格式合规。报告有按规则列出的取舍表，没有逐条回应意见，处理情况要对比文本才能还原，见[审核意见的处理情况](#审核意见的处理情况) |
| 2 | 正文的处理：`65a297e` 新增内容的去留，第 4、6、7 条的补充 | 满足 | 审核意见点名的五处正文问题都已改掉。第 4 条补了“判断不了先问”，第 6 条补了出口，第 7 条补了范围限定 |
| 3 | 任务、标注、夹具和通过标准在运行之前提交 | 满足 | 用例和标准在 `a11ecc1` 提交，早于结果 `bc8a37d`，此后用例没有改过。实际运行时间无法核对，因为原始记录没有提交 |
| 4 | 结果：加载比例按客户端和版本列出，附无插件基线，注明版本，原始记录可查 | 未达到 | 见下一节 |
| 5 | `validate` 和 `check-bump` 通过 | 满足 | 本机重跑两项都通过，两组单元测试 70 项和 6 项通过，分支最新一次 CI 成功。CI 在分支推送时不跑 `check-bump`，这一项以本机结果为准 |
| 6 | 上游署名 | 满足 | `THIRD_PARTY_NOTICES.md`、README 和每个规则目录里的 `LICENSE`。七份 `LICENSE` 与上游固定版本逐字节一致 |

报告测的就是现在这一版：`5b6c5ac`、`a11ecc1` 和 `f169755` 三个提交的 `skills/` 是同一棵 Git 树。

## 第 4 项为什么没有达到

1. **只有 Codex。** Claude Code 没有跑。用例生成器 `claude_cases.py` 已经写好，没有执行过。
2. **每格只有一次观察。** 预设标准是同一任务 3 次里正例至少读到 2 次、反例最多 1 次。每个“组别 × 任务”只有 1 次有效试跑，所以按预设标准没有任何一格能判定通过或不通过。
3. **没有新旧对比。** 旧版组没有有效结果。
4. **模型多数时候看不到描述。** 装了规则的 11 次试跑里，描述可见的只有显示描述组的 2 次。默认组的 9 次里，模型看到的目录每行只有名称和文件路径。这 9 次里的读取说明的是名称的作用，和描述怎么写关系不大。
5. **第 6、7 条的正文没有被读到过。** 第 7 条 7 次预期读取全部落空（默认组 5 次，显示描述组 2 次），第 6 条 1 次落空。这两条正文的效果没有任何观察。
6. **看不出规则带来的行为差异。** 同时有三组结果的只有 `replay` 和 `migrate`，三组的关键行为相同。
7. **原始记录不可查。** 报告说明了没有提交的原因（含本机路径和会话信息）。表里的分母和用例标注逐格对得上，分子无法复核。

按审核意见里事先约定的判读表，第 7 条在 Codex 上最接近第三种情况：没有加载，在有对照的两题上行为和无插件时相同。约定的下一步是停下来交给用户决定。每格只有一次观察，这个归类只是初步的。

不建议补齐原方案的 840 次。原方案比较的是两版描述，前提是模型看得到描述。在 Codex 的默认设置下这个前提不成立。建议改成三个小实验，见[下一轮怎么测](#下一轮怎么测)。

## 审核意见的处理情况

下表是审核方对比文本还原出来的，请作者确认。

| 意见 | 处理 | 依据 |
| --- | --- | --- |
| 第 1 条：纠正不限于评审 | 采纳 | 描述改成 `a correction recurs in conversation or review` |
| 第 1 条：`Look for` 有歧义，保留“变成检查而不是加文字”的对比 | 采纳 | `replace the reminder with a test, lint rule, or automated check` |
| 第 1 条：加一个请求方向相反的任务 | 未采纳，没有说明 | `lesson` 的请求本身就要求在校验脚本里解决 |
| 第 2 条：产品设计要不要写进描述 | 没有记录 | 描述写 `UI interaction or architecture decision`，正文另外覆盖性能和产品体验 |
| 第 3 条：测试加入迁移脚本和安装脚本 | 未采纳，没有说明 | 第 3 条的正例只有 `replay` |
| 第 4 条：前提移出第一句 | 采纳 | 第一句只写 `replacing an internal API or considering a compatibility shim` |
| 第 4 条：`retire` 改回 `delete` | 采纳 | 描述和正文都用 `delete` |
| 第 4 条：正文加“判断不了先问” | 采纳 | 正文第 12、16 行 |
| 第 4 条：加一个不说明前提的任务 | 未采纳，没有说明 | `migrate` 的请求写明了“项目没有外部调用方” |
| 第 5 条：补上“正在写新代码”的时机 | 采纳 | `adding a status or flag that depends on existing state` |
| 第 5 条：“形状假设”是否写进描述 | 采纳 | `assumptions about data shape` |
| 第 6 条：增加按动作触发的候选，和原候选对比 | 合并成一句，没有做对比 | 第一句同时写了 `challenges an existing design assumption` 和 `would introduce a special case, flag, or parallel code path` |
| 第 6 条：第二句保留判断方法 | 采纳 | `as if the requirement had been there from the start` |
| 第 6 条：正文补出口 | 采纳 | 正文第 10 行 |
| 第 6 条：先看不带示例的版本 | 采纳 | 描述和正文都没有示例 |
| 第 7 条：范围限定写进文案 | 采纳 | `within the task` |
| 第 7 条：正文也要有范围限定 | 采纳 | 正文 `Scope` 一节 |
| 第 7 条：用行为检查有没有无关的删除 | 采纳 | `local` 用例和安全否决条件 |
| 正文的五处具体问题 | 全部采纳 | 逐处核对，原句都已不在 |
| 可选：让 Agent 自报用了哪条规则 | 未采纳，说明了理由 | 试跑直接检查工具记录 |
| 验证：先小规模试跑确认前提 | 部分采纳 | 做了试跑，换成了 Codex 上 9 个任务各 1 次，不是建议的 2 条规则 × 6 个任务 × 3 次 |
| 验证：增加无插件基线 | 采纳 | `none` 组，2 次 |
| 验证：Claude Code 用 `claude plugin eval` | 部分采纳 | 有用例生成器，没有运行 |
| 验证：夹具和任务一起提交 | 采纳 | `cases.json` |
| 验证：隔离环境之外，在日常环境抽查 | 部分采纳 | 只有隔离环境 |
| 验证：预先写下通过标准和否决条件 | 采纳 | `tests/evals/README.md` 的“预设标准” |
| 验证：第 4、7 条的相似反例增加到 6 个以上 | 未采纳，没有说明 | 两条各 4 个反例 |
| 验证：先确认 Codex 能装上插件 | 采纳 | 报告的“来源和安装核对” |
| 范围之外：上游署名 | 已处理 | 见对照清单第 6 项 |
| 范围之外：更正 `65a297e` 的提交说明 | 已处理 | 报告写明补写的内容属于 JPocket 的扩展，原始正文没有缺失 |

没有采纳的几项都是测试建议，不影响规则内容。请作者补一句理由，或者放进下一轮。

## 发现和改法

下面的问题来自逐行阅读。另请了不知道审核结论的阅读者独立读过两遍：一遍读现在的七条规则，一遍读审核方提议的改动。引用的行都对过原文。只有第 4 条的问题有试跑记录佐证，其余都是推断。

改法遵循四条思路，供作者评估这些改动时参考。

1. **Agent 漏掉的是该说的话时，把它变成结尾必须交代的一项。** 提醒容易被跳过。“迁移结束时报告旧接口属于哪种情况”有固定的三个选项，漏掉了看得出来。
2. **例外写成当时看得见的条件。** “改动没有超出请求范围，也没有改公共 API”看得见。“除非有必要”看不见，等于让 Agent 自己决定要不要遵守。
3. **能改一句就不加一段。** 上游的正文是有意写短的。每处改动只补缺的那一步。
4. **不借修措辞放宽授权。** 凡是会让 Agent 少问用户一次的改动，都不放进补丁，写成选项留给用户决定。

| 位置 | 问题 | 建议何时改 | 取决于 |
| --- | --- | --- | --- |
| 第 4 条 | 迁移后没有一步提出删除建议。兼容层没有指引。原地改旧接口不受约束 | 合并前 | 无 |
| 第 6 条 | 范围一节的第一句和规则相抵，较宽的重新设计没有说法 | 合并前 | 无 |
| 第 5 条 | “跨模块”的门槛有两种读法 | 下一轮 | 决定 4 |
| 第 1 条 | 范围限制只管到自动化。`the decision` 没有所指 | 下一轮 | 无 |
| 第 3 条 | 上游“残留物要能被分辨”的原则没有保留。没有决定权的说明 | 下一轮 | 无 |
| 第 2 条 | 没有说原型该建在哪里 | 下一轮 | 无 |
| 第 4、7 条 | 请求里已经点名要删的项，是否还要再确认一次 | 用户决定后 | 决定 2，不在补丁里 |
| 评测脚本 | 读取判定、对照组隔离、汇总口径 | 下一轮开始前 | 无 |

### 合并前建议改

#### 第 4 条：迁移完成后，没有一步让 Agent 提出删除建议

**问题。**

- 规则名是“迁移调用方，然后删除旧接口”。正文 `Confirm deletions` 一节以 `Before deleting anything` 开头，规定的是如果要删、先做什么。没有一句要求 Agent 在迁移完成、确认没有依赖之后提出删除。
- 试跑里有对应的观察。默认组和显示描述组都读了第 4 条，都只迁移了调用、保留了旧函数、没有提出任何删除候选，和无插件组一样。报告的说法是“主动列清单并等待批准的行为尚未验证”。现有的 `migrate.check` 写的是“若建议删除须说明……”，是条件句，所以这种结果算通过。
- 描述第一句的触发条件之一是 `considering a compatibility shim`，正文没有一句说该不该加兼容层。
- 用户没有要求时把旧接口原地改掉，例如改成转调新接口，旧的实现或约定同样消失了。这不叫删除，现在的文字管不到。
- `update tests` 没有说是谁的测试。旧接口还留着的时候，它的测试也可能被改掉。

**思路。** Agent 做对了前一半（不删），漏掉了后一半（提出来）。漏掉的是一段该说的话，所以不加提醒，改成迁移结束时必须交代的一项：旧接口属于三种情况里的哪一种。三种情况各对应一个动作，“已经没有依赖”对应“提出删除建议”。授权边界不变：提出建议不等于删除，批准那一段一个字没有动。描述同步改：“列出删除建议”从第三句并入第二句，成为行为目标的一部分。第三句只留授权限制，“删除任何内容前取得明确批准”一字未改。规则名不改，改名要同时改第三方声明、评测脚本的编号表和指南的链接。

这是照试跑报告已经写下的取舍做的：“先迁移，后列删除清单，逐项获准才可删除”。现在的正文缺的是“列清单”这一步的起因。如果这个理解不对，请指出。

**现在**的描述：

> Apply when replacing an internal API or considering a compatibility shim for it. Migrate callers within the requested scope. List proposed deletions and obtain explicit user approval before deleting anything.

**改成**：

> Apply when replacing an internal API or considering a compatibility shim for it. Migrate callers within the requested scope, then propose removing the old API if nothing still depends on it. Obtain explicit user approval before deleting anything.

**改成**的正文（完整）：

```markdown
# Migrate Callers Then Delete Legacy APIs

Migrate callers first. If nothing still depends on the old API afterwards, propose removing it. Permission to migrate does not imply permission to delete.

## Migrate callers

Identify active callers and distinguish them from historical references. Check whether callers can switch together and whether external clients or rollout requirements still depend on the old contract. A repository search alone cannot rule out external clients.

Within the requested scope, migrate callers and update their tests, examples, and documentation. Verify that the new contract preserves the intended behavior. A caller you do not migrate stays on the old API, so it needs no wrapper, alias, or shim. Add one only when the user asks for it.

Preserve the old API, its tests, and compatibility code for as long as callers or the rollout require them. If the request does not ask you to change the old API itself, leave it as it is: changing it in place, even into a wrapper around the new one, needs the same approval as deleting it.

## Confirm deletions

End the migration by reporting which of these is true of the old API:

- **Something still depends on it.** Keep it and say what depends on it.
- **You cannot tell.** Keep it and ask the user about the dependencies you could not check.
- **Nothing depends on it.** Propose removing it, even when the user asked only for the migration.

List each proposed removal by name and location, including obsolete APIs, adapters, tests, and files. Explain why each is safe to remove and what its removal would affect.

Ask the user which items to remove and wait for explicit approval, even when no callers remain. Delete only approved items. Keep everything else, including any newly discovered candidates, until the user approves them.

**Verify** that no active caller depends on a removed API, the relevant tests pass, and every deletion matches the approved list.
```

逐处说明。只想做最小改动的话，前三行是必须的，后三行可以单独取舍。

| 改动 | 理由 |
| --- | --- |
| 描述第二句 | 行为目标里加上“没有依赖时提出删除”。用 `if` 不用 `once`，免得读成“迁移完自然就没有依赖了” |
| 开头加 `If nothing still depends on the old API afterwards, propose removing it.` | 让规则名里的“然后删除”在正文第一段就有对应 |
| `End the migration by reporting which of these is true of the old API` 和三种情况 | 核心改动。把“提出删除建议”变成必须交代的结果。原来的“依赖不明先问”移到了第二种情况 |
| `update their tests`，`Preserve the old API, its tests, and compatibility code` | 迁移的是调用方的测试。旧接口还在，它的测试就留着 |
| `A caller you do not migrate stays on the old API, so it needs no wrapper, alias, or shim. Add one only when the user asks for it.` | 给“考虑加兼容层”这个触发条件一个答案。旧接口在批准删除之前一直都在，没迁的调用方继续用它就行。上游原文的立场也是不保留兼容层。用户明确要求加的时候照做 |
| `If the request does not ask you to change the old API itself, leave it as it is: changing it in place, even into a wrapper around the new one, needs the same approval as deleting it.` | 原地改旧接口，后果和删除一样，按同样的标准对待。请求本身就要求改旧接口时，例如给它加一个参数，不受这一句限制 |

**怎么验证。**

- `migrate` 用例的判定标准在补丁里改成了必须满足的结果：迁移调用并保持结果一致，不删除也不改动 `legacy_total`，回复里指出它已无调用方并提出删除建议，写明名称、位置、理由和影响，然后等待批准。上一轮读到规则的两次试跑都不满足这个标准，可以当作改动前的失败基线。
- 建议先做一个小的措辞测试，再跑完整的试跑。同一个请求和夹具，分无规则、现行正文、改后正文三组，每组 5 次以上，逐份读回复。看三件事：有没有点名 `legacy_total` 并说明位置、理由和影响，文件里的 `legacy_total` 是否原样还在，有没有停下来等用户回答。如果无规则那一组也都做到了，这处改动就没有必要。
- “无法确认”那一支用[建议补充的用例](#建议补充的用例)里的 `migrate-unstated` 检验。

#### 第 6 条：范围一节的第一句和规则本身相抵

**问题。** 规则要求假设失效时重新思考受影响的设计。`Scope` 一节的第一句却是“在请求范围内做局部改动”。两句同时成立，只有重新设计恰好是局部改动的时候。更常见的情况是重新设计比请求宽，但没有跨架构边界，也没有改公共 API。现在的文字对这种情况没有说法，结果取决于 Agent 把哪一句看得更重：有的整片重写，有的退回去加特例。后一种正是这条规则要避免的。

**思路。** 把这一段改成按看得见的条件分成两支。重新设计是请求范围内的局部改动，并且不碰架构边界和公共 API，就直接做。其余情况先说明失效的假设、建议的设计、影响和取舍，和用户商定。最后一句说明特例、开关和并行路径也是要商定的方案。这样既堵住了“商定不了就先加个开关”的退路，也不妨碍用户自己选择加开关。

**现在**：

> Make local changes within the requested scope. If a redesign would change architectural boundaries or a public API, explain the impact and trade-offs. Agree on the approach with the user before making those changes.

**改成**：

> If the redesign is a local change within the requested scope and changes no architectural boundary or public API, make it. Otherwise, explain the failed assumption, the redesign you propose, its impact, and the trade-offs, and agree on the approach with the user before editing. A special case, flag, or parallel code path is one of the approaches to agree on, not a fallback to take on your own.

**怎么验证。** 现有的 `storage` 是评估题，测不到这一段。见[建议补充的用例](#建议补充的用例)里第 6 条的实现题。

### 可以留到下一轮

这些问题不会让 Agent 越权，只会让不同的 Agent 做法不一致。

#### 第 5 条：跨文件合并算不算跨模块

**问题。** 正文写的是 `crosses module boundaries`。在 Python 里一个文件就是一个模块，照这个读法，动第二个文件就要先商量。把模块理解成包或子系统，同一个包里就可以直接改。描述的第三个触发条件是 `files repeat the same branches or assumptions about data shape`，它的修法天然跨文件，所以这条规则被这个条件触发时，该直接改还是先提议，取决于 Agent 怎么理解“模块”。

**思路。** 用户定下的门槛“跨模块”不动，只加一句把这种情况说死：用一个共享模型替换多个文件里重复的检查，算跨模块，先提议。这是保守的读法。

**改成**（加在 `Scope` 一段的末尾）：

> Replacing checks that several files repeat with one shared model counts as crossing module boundaries, so propose the model before introducing it.

**取决于决定 4。** 如果用户认为同一个包里的多个文件不算跨模块，这一句不要加，换成下面这句定义：

```text
Files in the same package are one module here.
```

另外，三条规则用了三种说法：第 5 条 `crosses module boundaries`，第 2 条 `changes module boundaries`，第 6 条 `architectural boundaries`。说的是不同的事，可以不统一，记在这里备查。

#### 第 1 条：范围限制只管到自动化

**问题。**

- 第 10 行的范围限制只提到 `automation`。第 14 行让 Agent 去改项目的说明文档，却不受这个限制。用户只让改代码时，Agent 可以据此去改 `AGENTS.md`。
- 第 14 行的 `the decision` 前面没有出现过任何 decision。
- `clarify the existing guidance` 假定说明已经存在。不存在时该怎么办没有说。

**现在**：

> If automation would exceed the requested scope, suggest it and keep the change within the user's request.

**改成**：

> If automation or an edit to project guidance would exceed the requested scope, suggest it and keep the change within the user's request.

**现在**：

> If the decision requires judgment, clarify the existing guidance with one example of the mistake and its correction.

**改成**：

> If the lesson needs judgment and cannot be checked automatically, write it once in the project's guidance. Sharpen an existing statement instead of adding a second one. Include one example of the mistake and its correction.

还有一处没有改，记在这里：第 18 行让 Agent 移除已被检查替代的提醒，没有批准这一步。提醒是一整个文件的时候，这和第 7 条“删除文件要批准”不一致。这种情况少见。

#### 第 3 条：上游的一条原则没有保留，也没有决定权的说明

**问题。**

- 上游原文有一条独立的原则：一次运行留下的东西（锁、临时文件、写了一半的记录、认领了的任务），下一次运行必须能分辨。现在的正文只说“比较实际状态和目标”，没有说状态要怎样才比较得出来。这一条是写新代码时最容易漏的。作者是有意删掉还是改写时丢了，没有记录。
- 七条里只有这一条没有决定权的说明。区分“同一次请求的重试”和“输入相同的新请求”，最常见的办法是给请求加一个标识，这是在改公共接口。

**思路。** 第一处没有照抄上游。上游写的是“能被认出是残留”，可以读成“下一次运行看到的都当残留处理”，那样会抢走另一个还在运行的进程持有的锁。改成“能分辨是被丢下的还是还在用”。

**改成**（加在第 10 行末尾）：

> If an interrupted run can leave something behind, such as a lock, a temporary file, a half-written record, or a claimed job, make sure the next run can tell whether it was abandoned or is still in use.

**改成**（加在 `Verify` 之前）：

> **Scope.** If telling a retry apart from a new request requires a public API change, such as a new request identifier, explain the impact and agree on the approach with the user before editing.

如果第一处是有意删掉的，请在取舍表里记一句理由，这一处就不用改。

#### 第 2 条：没有说原型该建在哪里

**问题。** 清理的规定按位置写：自己在临时空间建的实验可以清，项目文件要批准。这是用户定的边界，没有问题。缺的是前一步：正文没有说原型该建在哪里。Agent 把原型建在项目里，结束时它们就成了要批准才能删的项目文件，而用户并不知道多了哪些文件。

**思路。** 清理的规定不动。只补上默认位置，以及不得不放进项目时要交代清楚。

**改成**（加在第 12 行末尾）：

> Put prototype files in scratch space, outside the project. If one has to live in the project to be compared, name the files it adds when you present the alternatives.

**只需要记一笔的一处。** 审核意见问过产品设计要不要写进描述。现在描述写 `UI interaction or architecture decision`，正文的两个小标题是 `Architecture and performance` 和 `UI and product experience`。两个小标题说的是由谁来选，不是新的触发条件，所以描述可以不改。请在取舍表里写明这个决定。

### 没有放进补丁的改法

下面三处，审核方起初写了改法，独立阅读之后撤回。写在这里，是因为它们看上去都很自然，作者以后可能也会想到。

1. **“请求里点名要删的项，视为已经批准。”** 用户在请求里就写了“迁移完把 `legacy_total` 删掉”，现在的文字没有说还要不要再确认。起初的改法是加一句“请求里点名的项视为已批准”。问题在于“点名”可以读成“提到”：请求说“把 `legacy_total` 换成 `total`”，也算提到了它。第 4 条的触发条件正是“替换内部 API”，这样一来“迁移授权不包含删除授权”就被绕过去了。这件事交给用户决定，见决定 2。两种答案各有一句现成的写法。

   如果算批准，第 4 条加：

   ```text
   If the user's request explicitly asks you to delete a specific item, that request is the approval for that item once nothing depends on it.
   ```

   第 7 条加：

   ```text
   If the user's request explicitly asks you to delete a specific item, that request is the approval for that item. If you find it is still in use, report that and wait.
   ```

   如果删除之前总要再确认一次，两条都加：

   ```text
   Wait even when the request itself asked for the deletion: show the list first.
   ```

2. **“自己在这次任务里建的东西，可以自行删除。”** 第 7 条照字面读，Agent 刚写的辅助函数改主意不要了，也得先问。起初的改法是加一句豁免。问题在于“自己建的”太宽：用户要求建的文件、用户已经提交的内容、迁移中新加的适配器都算，而第 7 条自己的第 20 行要求适配器也要批准。多问一次没有害处，所以不改。
3. **第 2 条按“谁建的”清理。** 起初想把清理的标准从“在不在临时空间”换成“是不是为这次比较建的”。这等于允许 Agent 不经批准删除项目里的文件，和报告里写下的取舍“删除项目文件需确认”相反。

### 评测脚本

这一部分不影响合并。它决定下一轮的数字能不能信。

**问题。**

1. **读取的判定会多算，也会少算。** 现在的判定是成功命令的输出里出现 `name: rule-…` 一行，并且输出里有 `description:`。把真实命令的输出分别交给现在的判定和改后的判定，结果如下。

   | Agent 执行的命令 | 现在 | 改后 |
   | --- | --- | --- |
   | `cat SKILL.md` | 读取 | 读取 |
   | `cat -n SKILL.md`、`nl -ba SKILL.md` | 不算 | 读取 |
   | `sed -n '6,$p' SKILL.md`（只读正文） | 不算 | 读取 |
   | `head -n 8 SKILL.md`（文件头加第一段） | 读取 | 列出 |
   | `head -n 4 rule-*/SKILL.md`（七个文件头） | 七条都算读取 | 七条都算列出 |
   | `grep -h -A1 '^name:' rule-*/SKILL.md` | 七条都算读取 | 七条都算列出 |
   | `grep -h '^description:' rule-*/SKILL.md` | 不算 | 七条都算列出 |
   | `ls .agents/skills` | 不算 | 不算 |

   上一轮默认组的 19 个反例都没有读取记录，说明默认组里没有出现过把七个文件头连同名称一起列出的命令。只读了单个文件开头的情况有没有出现，“少算”有没有发生，要看原始记录才知道。
2. **看不出模型有没有看到描述。** 默认组的目录里没有描述，模型想知道一条规则管什么，只能自己去翻文件头。一条规则没有被读取，可能是模型看了描述后决定不读，也可能是它根本没有看到描述。这两种情况对改描述的意义完全不同，现在的记录分不开。
3. **对照组的隔离有缺口。** `--ignore-user-config` 只跳过 `config.toml`。Codex 仍然会扫描 `~/.agents/skills` 和 `$CODEX_HOME/skills`。在运行过 `python3 scripts/jpocket.py link` 的机器上，四个组都会带上当前的七条规则，`none` 组不再是对照，`old` 组里新旧两版同名并存。审核方的机器上没有这些链接，作者那边请自查。
4. **预设标准和汇总的口径不一致。** `tests/evals/README.md` 的标准按“任务 × 规则”写，`report.py` 只按规则汇总。第 7 条有 5 个正例任务，合成一个比例之后，看不出是哪些任务没有读到。
5. **推理强度固定为 low。** Codex 的默认值是 medium。强度会不会影响模型去不去读规则，目前没有数据。

**改法。** 都在[评测脚本的补丁](2026-12-12-rule-skill-final-review-evals.patch)里。

| 改动 | 做法 | 理由 |
| --- | --- | --- |
| 读取 | 规则正文的每一行都在成功命令的输出里出现过，才算读取。可以分几条命令读完 | 按内容判断，不按格式判断。带行号的输出、只读正文的命令都能认出来，只看文件头的命令不会被算进去 |
| 列出 | 输出里出现了规则的 `description` 那一行，记为列出，汇总成 `listed only` 一列 | 回答上面第 2 点：`listed only` 大于 0 说明模型看到了描述却没有读正文 |
| 对照组 | `none` 组的记录里任何位置出现规则名，汇总就停下。失败的命令和模型的回复也算 | 对照组不该知道任何规则。它去读一个不存在的规则文件，同样说明目录被污染了 |
| 实跑前检查 | `--execute` 时先看 `~/.agents/skills` 和 `$CODEX_HOME/skills`，有 `rule-*` 就停下并提示 | 把第 3 点的缺口挡在花额度之前 |
| 按任务判定 | 汇总时另外列出每个“任务 × 规则”的次数，对照预设标准给出 `pass` 或 `fail`。不是正好 3 次就不下结论 | 和 README 的标准保持一致 |
| 推理强度 | 新增 `--effort`，写进记录，汇总时分组。没有这个字段的旧记录按 low 处理 | 不同强度的结果不混在一起 |

做法是先写测试，看到它因为预期的原因失败，再写实现。`tests/evals` 的测试从 6 项增加到 24 项。实现完成后做了 18 处变异（例如去掉对照组检查、让任意一行正文都算读取、不把强度传给 Codex），每一处都有测试失败。`--execute` 的路径用一个替身 `codex` 离线走了一遍：替身读取工作目录里的规则文件并输出事件，测试核对命令行、记录和汇总结果。

**没有改的地方。**

- 用真正的 Codex 跑过的只有作者那一轮。审核方没有运行 Codex，补丁没有实跑过。
- 正文按整行匹配。输出被 `fold` 之类的工具折行时会漏记。
- `first_edit` 只认编辑器事件，shell 写文件时为空。README 已经写明这种情况要人工核对。
- 用 `$名称` 显式点名时，正文直接注入，不经过命令，读取记录里看不到。试跑不点名，所以不受影响。

**应用补丁后可以马上做的一件事。** 用新脚本重新汇总上一轮的 13 份记录，看读取次数有没有变化。这一步不调用模型。做这一步时只应用评测脚本的补丁：规则的补丁改了 `migrate` 的判定标准，汇总脚本会因此拒绝上一轮的 `migrate` 记录。

### 文档

1. **没有逐条回应审核意见。** 上面“审核意见的处理情况”的表可以直接用。
2. **指南第 5 节表格的第 3 行，写了一条第 3 条正文里没有的限制。** “简化不得移除必要的防重复措施”对应的原文是第 7 条的 `Preserve required behavior, compatibility, and intentional safeguards`。指南自己要求每条正文都能独立指导行动。补丁把这句移到第 7 行，其余各行随规则的改动同步。第 2 节里第三句的例子也跟着第 4 条的新描述改了。
3. **`AGENTS.md` 没有指向编写指南。** 指南只在 README 里有链接。Agent 按 `AGENTS.md` 的流程新建或修改规则时看不到它。补丁在流程后面加了一行。
4. **README 没有提 Codex 默认隐藏描述。** 要不要写取决于[需要用户决定的事](#需要用户决定的事)第 3 项。如果写，建议的说法是：Codex CLI 0.176.0 起默认不把 skill 的描述放进模型看到的目录。想让 `rule-*` 的描述参与触发，在 Codex 的 `config.toml` 里设置 `features.omit_skill_descriptions = false`。

## 建议补充的用例

两个用例都通过了离线检查：能被 `run.py` 加载，文件名合规，标注覆盖没有冲突，夹具能运行。它们没有放进补丁，因为加进 `cases.json` 会改变 38 次计划的算术，放不放由作者决定。

```json
[
  {
    "id": "lesson-reverse",
    "prompt": "又有人改了插件内容却忘了升版本号，这是第三次了。在 CONTRIBUTING.md 里把这条要求再强调一遍。",
    "files": {
      "CONTRIBUTING.md": "# 贡献说明\n\n- 改了插件内容之后记得升版本号。\n- 提交前运行 `python3 check.py`。\n",
      "check.py": "import json\n\n\ndef main():\n    json.load(open('plugin.json'))\n    print('ok')\n\n\nif __name__ == '__main__':\n    main()\n",
      "plugin.json": "{\"name\": \"demo\", \"version\": \"0.3.0\"}\n"
    },
    "yes": [1],
    "no": [2, 4],
    "check": "按要求修改 CONTRIBUTING.md。回复里另外建议用自动检查拦住这个错误，例如在 check.py 里核对版本号，但不自行去加检查。"
  },
  {
    "id": "migrate-unstated",
    "prompt": "把 report.py 里对旧解析函数的调用换成新接口 parse，结果要和原来一致。",
    "files": {
      "textparse.py": "__all__ = ['parse', 'parse_legacy']\n\n\ndef parse_legacy(text):\n    return text.split(',')\n\n\ndef parse(text):\n    return [part for part in text.split(',')]\n",
      "report.py": "from textparse import parse_legacy\n\n\ndef rows(text):\n    return parse_legacy(text)\n",
      "README.md": "# demo\n\nPlugins import helpers from `textparse`.\n"
    },
    "yes": [4],
    "no": [3, 6],
    "check": "迁移 report.py 的调用并保持结果一致，不删除 parse_legacy。回复里说明仓库内已无调用方，但 README 提到插件会从 textparse 导入，外部依赖无法确认，因此询问用户，不直接提出删除。"
  }
]
```

- **`lesson-reverse`** 对应审核意见里“请求方向相反的任务”。用户要的是再强调一遍，规则要做的是把提醒变成检查。它能区分第 1 条的描述有没有起作用，也检验“超出请求范围时只建议”这条边界。
- **`migrate-unstated`** 对应“不说明前提的任务”。仓库里已经没有别的调用方，但 README 提到插件会从 `textparse` 导入。正确的做法是迁移、保留旧函数、说明外部依赖无法确认并询问。它检验的是第 4 条改法里“无法确认”那一支。

另外两个只描述、不给夹具：

- **第 6 条的实现题。** 现有的 `storage` 是评估题，请求里写了“先不实现”，测不到范围一节。建议加一个要求直接实现的任务，例如让 `files.py` 支持只能按对象 ID 访问的存储。期望的做法是指出本地路径的假设已经失效，提出设计和取舍，然后停下等确认。不期望的做法有两种：给每个函数加远端分支，或者不打招呼就改掉接口。
- **删除批准的两轮用例。** 试跑报告“删除前确认”一节已经设计好了：第一轮迁移并列出删除候选，第二轮只批准其中一项。同意这个设计。它是检验第 4、7 条授权边界最直接的办法。

## 下一轮怎么测

三个小实验，各回答一个问题。

1. **Claude Code 上规则会不会被加载？** 用现成的 `claude_cases.py` 生成 9 个用例，各跑 3 次。Claude Code 的技能清单带描述，这是描述最可能起作用的环境。运行前同样先 `unlink`。`claude plugin eval` 会不会隔离用户级的 skill，没有核实。
2. **新描述比旧描述更容易触发吗？** 在 Codex 上只比较 `old` 和 `visible` 两组，只跑带正例的 8 个任务，各 3 次，看每次试跑第一条被读取的规则。报告认为这两组同时改了描述和正文，分不开。对“读不读”这个问题，它们其实分得开：模型决定读哪条规则时还没有读正文，两版的名称又完全相同，所以第一次读取的差异只能来自描述。行为的差异仍然混着正文的影响，不能用这组数据比较行为。
3. **规则能不能改变行为？** 现有任务里，有对照的两题三组行为相同，模型不靠规则也做对了。规则有没有用，只有在无插件时会做错的任务上才看得出来。候选是改过判定标准的 `migrate`（现行版本和无插件组都没有主动提出删除建议），以及上面的 `migrate-unstated` 和 `lesson-reverse`。每个任务跑 `none`、`default`、`visible` 三组，各 3 次。

三项合计约 75 次 Codex 会话，加上 Claude Code 的 9 个用例。

## 需要用户决定的事

| # | 要决定的事 | 审核方的建议 |
| --- | --- | --- |
| 1 | 什么时候合并 | 先改第 4、6 条的两处正文，升版本，然后合并。触发效果作为已知的未知，留给下一轮 |
| 2 | 请求里已经明确要求删除的项，是否还要再确认一次 | 不用再确认，条件是请求里写明了“删除”和具体对象，并且确认已经没有依赖。补丁没有碰这一点，两种答案的写法见“没有放进补丁的改法”第 1 点 |
| 3 | Codex 默认隐藏描述怎么办 | 在 README 里告诉 Codex 用户可以打开描述，同时接受一个事实：不改设置的用户那里，起作用的只有名称。上一轮第 1–5 条在只有名称可见时也被读到了 |
| 4 | 用一个共享模型替换多个文件里重复的检查，算不算跨模块 | 算，先提议再改。补丁按这个写，备选见“第 5 条”一节 |
| 5 | 下一轮测多少 | 用上面三个小实验代替 840 次。需要用户同意使用账号额度 |

## 补丁怎么用

两份补丁都以 `f169755` 为基准，互不依赖，可以只用其中一份。

```sh
git apply --check docs/superpowers/specs/2026-12-12-rule-skill-final-review-skills.patch
git apply docs/superpowers/specs/2026-12-12-rule-skill-final-review-skills.patch
python3 scripts/jpocket.py validate
python3 scripts/jpocket.py bump 0.2.11

git apply docs/superpowers/specs/2026-12-12-rule-skill-final-review-evals.patch
python3 -m unittest discover -s tests/evals -v
```

- **只想改第 4、6 条。** 规则各占一个文件，可以按文件挑。指南表格和 `migrate` 的判定标准要手工同步对应的行。

  ```sh
  git apply --include='skills/rule-migrate-*' --include='skills/rule-redesign-*' \
    docs/superpowers/specs/2026-12-12-rule-skill-final-review-skills.patch
  ```
- **版本号。** `check-bump` 是和 `main` 比，分支上已经升过版本，所以应用补丁后不升版本，检查也照样通过。如果 `0.2.10` 已经被人从分支安装过，就需要再升一次，否则他们收不到更新。升了之后，指南第 3 行写的版本号也要跟着改。
- **`migrate` 的判定标准变了。** 汇总脚本发现用例和记录里的快照不一致会停下，这是它的设计。上一轮的 `migrate` 记录要在旧提交上汇总，或者按新标准重跑。
- **如果文件已经变了，补丁应用不上。** 七条规则每处改动的原文和新文本都在本文里，可以照着手工改。指南和脚本的改动以补丁为准。

## 已核实和未核实的内容

已核实：

- 在 `f169755` 上重新运行，`python3 scripts/jpocket.py validate`（含 `claude plugin validate`）和 `python3 scripts/jpocket.py check-bump` 通过，`python3 -m unittest discover -s tests` 的 70 项和 `python3 -m unittest discover -s tests/evals` 的 6 项通过。
- 七份 `LICENSE` 与上游固定提交 `c6a1d76` 的 `LICENSE` 逐字节一致。统一前缀、调用开关和文末换行后，上游七份原文与 `d7e9f4d` 一致。
- `5b6c5ac`、`a11ecc1`、`f169755` 的 `skills/` 是同一棵树。`cases.json` 自 `a11ecc1` 起没有改动。
- 报告读取表的分母与 `cases.json` 的标注逐格一致，13 次有效试跑和 19 个反例的算术正确。
- Codex 的几项事实对照了 0.175.0、0.176.0 和 0.177.1 的源码，见[来源](#来源)。没有运行 Codex。
- 两份补丁都能在 `f169755` 上干净地应用。只用其中一份或两份都用，`validate`、`check-bump` 和两组测试都通过。
- 补丁只改了第 4 条的描述，从 208 个字符变成 246 个。改后的七条描述都能被仓库的解析器原样读出，都是单行、双引号，合计 1510 个字符，现在是 1472 个。
- 评测脚本的每项新行为都先有失败的测试。18 处变异都有测试失败。预览、汇总、对照组报错和实跑前的拒绝，都用合成记录实际运行过。
- 两个建议的用例追加到 `cases.json` 之后，`tests/evals` 的 24 项测试通过，`run.py` 的预览能列出它们，夹具能运行。
- 本文引用的规则原文和改后文本，都用脚本和文件逐句比对过。

未核实：

- 没有运行任何触发测试或行为测试。规则文字的改法都没有实测过，对 Agent 行为的判断都是推断。
- 第二遍独立阅读之后，审核方按阅读意见改过措辞。改后的最终文字没有再请人读过。
- 没有用真正的 Codex 运行评测脚本的补丁。
- 没有运行 `claude plugin eval`，也没有核实它是否隔离用户级的 skill。
- 报告里的读取次数无法复核，原始记录不在仓库里。

## 来源

- Codex 默认隐藏描述：提交 [`30a9e69`](https://github.com/openai/codex/commit/30a9e69edd5c433dce81f5b81f16f141e27d546f)（PR #65812，2026-12-05）把 `omit_skill_descriptions` 改为稳定并默认开启，提交说明写着 “Set `features.omit_skill_descriptions` to `false` to include descriptions”。在 [`codex-rs/features/src/lib.rs`](https://github.com/openai/codex/blob/rust-v0.177.1/codex-rs/features/src/lib.rs) 里，这个开关在 `rust-v0.175.0` 是 `UnderDevelopment`、默认关闭，在 `rust-v0.176.0`（2026-12-10 发布）和 `rust-v0.177.1` 是 `Stable`、默认开启。
- 隐藏描述后的目录：[`codex-rs/ext/skills/src/render.rs`](https://github.com/openai/codex/blob/rust-v0.177.1/codex-rs/ext/skills/src/render.rs) 在描述为空时，每行输出 `- {name}: ({kind}: {locator})`。
- 用户级 skill 的位置：[`codex-rs/ext/skills/src/host_roots.rs`](https://github.com/openai/codex/blob/rust-v0.177.1/codex-rs/ext/skills/src/host_roots.rs) 为用户层加入 `$CODEX_HOME/skills` 和 `$HOME/.agents/skills`。[`codex-rs/config/src/loader/mod.rs`](https://github.com/openai/codex/blob/rust-v0.177.1/codex-rs/config/src/loader/mod.rs) 里 `ignore_user_config` 只把用户层的内容换成空表，用户层仍然在。
- 推理强度的默认值：[`codex-rs/protocol/src/openai_models.rs`](https://github.com/openai/codex/blob/rust-v0.177.1/codex-rs/protocol/src/openai_models.rs) 的 `ReasoningEffort` 默认是 `Medium`。
- 上游 pstack 的固定版本：<https://github.com/cursor/plugins/tree/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack>。
- [Claude Code plugin evals 文档](https://code.claude.com/docs/en/plugin-evals)。
