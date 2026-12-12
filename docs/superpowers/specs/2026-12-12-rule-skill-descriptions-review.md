# `rule-*` 自动触发与 `description` 优化方案 · 审核意见

**审核意见** · 2026-12-12 · `feat/add-skills` · 针对提交 `605efc9`

这份文档是对[方案](2026-12-12-rule-skill-descriptions.md)的审核意见，写给方案作者。方案由作者继续完成，审核方只做最终审核。下面的建议文案和方案里的候选一样，都没有实测过，措辞由作者决定。

## 结论

方案可以作为基础继续做。“第一句写判断依据，第二句写行为目标”与 Agent Skills 规范、Claude Code 和 Codex 的文档一致，候选普遍比现行文案准确，验证方法也已具备。需要调整的有四点：

1. **第 4、5、6 条的触发条件要改。** 三条都把“分析之后才知道的事”写成了触发条件。方案在第 7 条里指出过这个问题：Agent 要先发现重复才能触发 A，就可能跳过寻找重复的步骤。同样的道理适用于这三条。
2. **第 7 条同意推荐 B**，条件是把“只检查当前改动涉及的内容”写进文案和正文。这句话目前只出现在方案的说明里。
3. **正文要和描述一起定。** 对照基准里的正文有一部分是后加的，没有测试过，其中几处有问题。
4. **全量验证之前先小规模试跑，并增加无插件的基线。** 规则类 skill 有可能怎么写加载率都不高，要先确认这个前提。

另有一件方案范围之外的事要在合并前处理：七条规则来自上游，仓库里还没有署名。

## 对三个评审问题的答复

1. **第 1 至 5 条哪些可以采用？** 第 2、3 条可以采用。第 1 条改两处措辞后可以采用。第 4、5 条建议先改再测。
2. **第 6 条是否保留示例？** 先解决触发条件，再用测试决定示例的去留。建议增加一个按动作触发的候选，与方案的候选对比。
3. **第 7 条何时触发？** 同意 B，条件见结论第 2 点。

| 规则 | 意见 | 要点 |
| --- | --- | --- |
| 1 encode-lessons-in-structure | 小改后采用 | 纠正不限于评审；`Look for` 改成明确的动作 |
| 2 exhaust-the-design-space | 可以采用 | 正文“也适用于产品设计”在描述里没有对应 |
| 3 make-operations-idempotent | 可以采用 | 测试加入迁移脚本、安装脚本 |
| 4 migrate-callers-then-delete-legacy-apis | 先改再测 | 前提移到第二句；`retire` 改回 `delete`；正文加“判断不了先问” |
| 5 model-the-domain | 先改再测 | 补上“正在写新代码”的时机 |
| 6 redesign-from-first-principles | 增加候选做对比 | 按动作触发；正文补一个出口 |
| 7 subtract-before-you-add | 同意 B，有条件 | 范围限定写进文案和正文 |

## 逐条意见

### 第 1 条 · `rule-encode-lessons-in-structure`

- **纠正不限于评审。** 候选写的是 `the same review correction recurs`。Agent 在一次会话里最常遇到的重复纠正，是用户在对话中第二次提醒同一件事。方案的说明里也提到了这种情况，但候选文案没有覆盖。
- **`Look for` 有歧义。** `Look for a test, lint rule, or automated check` 可以读成“找找有没有现成的检查”。规则要求的是把教训变成检查，并且不再加文字。现行文案的 `instead of more text` 是这条规则的核心对比，建议保留。

建议文案：

> Apply when the same correction recurs, in review or in conversation, or you are about to repeat an instruction in a prompt or doc. Turn the lesson into a test, lint rule, or other automated check instead of more text.

测试建议：方案的正例（“能不能让 CI 在合并前发现”）里，用户已经提出了规则要做的事，换哪种描述结果都差不多，区分不出措辞的好坏。更能区分措辞的是请求方向相反的任务，例如“又忘了升版本，在 AGENTS.md 里再强调一遍”。

### 第 2 条 · `rule-exhaust-the-design-space`

可以采用。有一处遗漏：正文写着 `It also applies to product design decisions where user experience depends on feel, not logic.`，描述里没有对应内容。自动触发时，正文里扩大范围的话要加载之后才读得到，起不到触发作用。请作者决定是把产品设计写进描述，还是认为 `UI interaction` 已经够用。

### 第 3 条 · `rule-make-operations-idempotent`

可以采用。方案已说明会把生命周期步骤和处理循环纳入测试，建议同时加入数据迁移脚本、安装或初始化脚本这两类任务。

### 第 4 条 · `rule-migrate-callers-then-delete-legacy-apis`

- **前提放在第一句，判断不了时就不会加载。** Agent 准备给旧接口留一个包装或别名的时候，往往还没查过调用方，“调用方能否一起迁移、有没有外部用户”是未知的。按候选文案，这时该不该加载并不清楚。如果不加载，正文第一步“先找出所有调用方”就读不到，而这一步正是用来回答前提的。方案的说明里写了“若还不清楚谁依赖旧接口，应先查清调用关系”，这句话不在候选文案里。
- **`retire` 可以理解成“标记废弃”。** 标记废弃等于新旧并存，正是这条规则反对的做法。名称和正文用的都是 `delete`，建议统一。
- **正文缺一句“判断不了先问”。** Agent 只看得到当前仓库，搜索仓库不能证明仓库外没有调用方。建议在正文里写明：无法确认时先问用户，不要删除。这是这条规则在自动触发下最主要的风险。

建议文案（第一句写看得见的动作，前提移到第二句，作为行为的条件）：

> Apply when replacing an internal API that still has callers, or when about to keep the old one alive behind a wrapper, shim, or alias. If every caller can migrate and no external client needs the old contract, migrate them and delete the old API in the same change.

测试建议：方案的正例把三个前提都说出来了。请加一个不说明前提的任务（“把内部解析器换成新接口”），并预先标注期望：加载，先查调用方，查不清就问。

### 第 5 条 · `rule-model-the-domain`

- **缺少“正在写新代码”的时机。** 候选的三个条件描述的都是已有代码的症状。现行文案的 `when writing stateful logic` 是唯一面向新代码的时机，候选把它去掉了。这条规则成本最低的应用时机，是准备加第二个布尔值之前。这时代码里还没有症状可找。
- **“形状假设”没有对应。** 现行文案的 `repeats a shape assumption across files` 对应正文的 `a typed model instead of loose parameters`。候选的 `the same case split recurs across files` 说的是分支，不是数据形状。是否写进描述，请作者决定。

建议文案：

> Apply when adding a status, phase, or flag that depends on existing state, or when flags must stay in sync, some state combinations are invalid, or the same case split recurs across files. Express those constraints in the data model.

方案的反例（独立的折叠开关）在这个写法下仍然不应触发，因为它不依赖已有状态。

### 第 6 条 · `rule-redesign-from-first-principles`

- **触发条件是结论，不是信号。** `a requirement breaks a core design assumption` 要分析完设计才知道。Agent 接到“支持远程存储”时，更可能想的是“给远程文件加一个分支”，未必先想到“核心假设失效了”。
- **第二句少了判断方法。** 候选去掉了 `as if the requirement had been there from the start`。这句话是规则给出的判断方法，建议保留。候选新增的范围限定 `the affected design` 也建议保留。
- **正文没有出口。** 正文第一句是 `When integrating a change, don't bolt it onto the existing design`，没有说明需求在现有假设之内时照常扩展。如果采用下面按动作触发的写法，正文需要补上这一句。

建议增加一个候选，与方案的候选做对比，方式同第 7 条的 A、B：

> Apply when a new requirement would be met by adding a special case, flag, or parallel code path to an existing design. Check whether it breaks an assumption the design rests on; if it does, rethink the affected design as if the requirement had been there from the start.

这个写法和 7B 一样，允许检查后得出“没有破坏假设，照常扩展”的结论，代价也一样：加载更频繁。

关于示例：单个示例容易让 Agent 按相似度匹配。建议先看不带示例的版本在跨领域任务上的表现。如果测试显示需要示例，放两个不同领域的，例如所有权和存储位置。

### 第 7 条 · `rule-subtract-before-you-add`

同意推荐 B 及其理由。两个条件：

- **范围限定写进文案。** 方案写了“检查范围限于当前改动涉及的内容”，但候选文案里没有这层意思。
- **正文也要有范围限定。** 正文现在写的是 `Default to subtraction`、`Make simplification a continual investment`、`Leave the design slightly simpler … than you found it`，都没有范围。B 会在大多数改代码的任务里加载，无关清理的风险主要来自正文。建议正文写明：只动当前改动涉及的内容；范围之外发现的可删内容报告给用户，不直接删除。

建议文案：

> Apply when adding features, refactoring, rewriting, or extending existing code or prompts. Before introducing new complexity, check the code or prompt the change touches for anything to remove, simplify, or consolidate.

测试建议：改代码的任务几乎都符合 B 的触发条件，方案给的反例是不改代码的任务。所以 B 的风险只能靠行为来测：最终的改动里有没有与当前任务无关的删除。

## 归纳：建议补充的写法规则

方案的三条写法规则都同意。上面的意见可以归纳成两条补充：

1. **触发条件写 Agent 当时看得见的东西。** 用户的请求、读到的代码、Agent 即将做的动作都看得见。“假设失效”“所有调用方都能迁移”要分析之后才知道。需要分析才能确认的前提，放到第二句作为行为的条件，或者交给正文的第一步去确认。一个可用的办法是从正文的 `The sign that you skipped this` 反推：Agent 即将做出这句话描述的事情时，就是该加载的时候。
2. **扩大范围的内容和必须遵守的限制，都要写在描述里。** 正文加载之后才读得到，所以正文里的“也适用于……”起不到触发作用。反过来，描述始终在上下文里，Agent 可能不加载正文，直接照第二句去做，正文里的范围和前提就被跳过了。后一种情况目前是推测，试跑可以验证：加载率低而行为有变化，就是这种情况。

关于是否在描述里列举任务场景：建议不预先列举，把场景放进测试任务。测试显示某一类任务漏触发时，再把那一类写进描述。指南提醒不要把失败任务里的关键词直接加进描述，应该找出它们代表的类别。Claude Code 另有 `when_to_use` 字段可以放触发短语，但 Codex 的文档里没有这个字段，两边都要生效的内容只能写在 `description` 里。

## 正文要和描述一起定

方案保留现有正文。对照基准 `edb6594` 的正文包含提交 `65a297e` 新增的内容，有两点需要作者知道。

**来历。** `65a297e` 的提交说明写着三条规则的正文 `held only a fragment of the rule`，这个说法是错的。事后把 `d7e9f4d` 的七份文件与上游逐字对比，除了前缀 `principle-` 改成 `rule-`、去掉 `disable-model-invocation: true`、文末缺少换行，其余完全一致。上游的正文是有意写短的（`cursor/plugins` 的 PR #538、#571、#634）。所以 `65a297e` 增加的内容是只根据描述新写的，没有做过行为测试。分支已经推送，历史不改写，在这里更正。

**具体问题。**

| 位置 | 问题 |
| --- | --- |
| exhaust 第 12 行 `Keep the winner, delete the rest` | 没说由谁选。取决于观感的决定应由用户选 |
| migrate 第 8、11 行把 `feature flag` 列入禁止 | 用于灰度发布的开关是正常做法，和接口兼容层不是一回事 |
| migrate 第 13 行 `apart from changelogs, it should no longer appear anywhere in the repo` | 太绝对。迁移说明、设计文档里出现旧名字是正常的 |
| encode 第 11 行 `a metadata flag or a type that makes the wrong choice impossible to express` | 不准确。类型能做到，元数据标记做不到 |
| encode 第 21 行、exhaust 第 18 行的 `The sign that you skipped this` | 前者重复了触发条件，后者从产出上看不出来 |

**为什么要一起定。** 描述的第二句是正文的摘要，验证步骤 3 检查的是“行为是否符合正文”。正文在验证之后再改，测试结果就对不上了。请作者在全量验证之前提出每处内容的处理方式，连同前面第 4、6、7 条对正文的补充。上游原文在提交 `d7e9f4d`。

**可选建议。** 规则改变了做法时，让 Agent 用一句话说明用了哪条规则、改变了什么决定。上游的入口 skill 有这项要求。自动触发下用户看不到规则何时起作用，这句话能让效果可见，也让测试可以从回复里识别规则是否被应用。

## 验证计划

预先标注、每个任务用新会话、重复三次、不点名 skill、记录加载时机、留出复测任务，这些设计都同意。以下是补充。

**1. 先确认前提，再跑全量。** 方案引用的指南里有一句：

> agents typically only consult skills for tasks that require knowledge or capabilities beyond what they can handle alone.

规则类 skill 提供的是约束，不是 Agent 缺少的能力，所以有可能无论怎么写，加载率都不高。全量是 7 条规则 × 10 个任务 × 3 次 × 2 个客户端 × 2 个版本，共 840 次会话，7A、7B 的对比另算。建议先试跑：2 条规则 × 6 个任务 × 3 次，用现行文案，只在 Claude Code 里跑。规则选一条模型多半本来就会做的（第 3 条）和一条与默认做法相反的（第 4 或第 7 条）。

| 试跑结果 | 含义 | 下一步 |
| --- | --- | --- |
| 明确正例加载，推断正例不加载 | 措辞是关键 | 按方案跑全量，重点看推断正例 |
| 很少加载，但行为和无插件时不同 | 清单里的描述本身在起作用 | 以行为差异为主要指标，加载率为辅 |
| 很少加载，行为也没有差异 | 改描述解决不了问题 | 停下来，把结果交给用户决定 |

**2. 增加无插件的基线。** 方案比较的是现行版和候选版。两版的行为都符合正文时，分不清是规则的作用，还是模型本来就这样做。例如“重跑导入不再产生重复记录”，没有规则的模型也可能做对。

**3. Claude Code 一侧可以用自带的评测命令。** `claude plugin eval` 要求 v2.1.269 以上。每个用例默认跑 3 次，每次是只加载被测插件的全新隔离会话，并自动加跑一组无插件的基线。`tool_used` 判定器把 `tool` 设为 `Skill`，再用 `input_match` 匹配规则名，可以判断某条规则是否被加载。设 `arm: both`、`min: 0`、`max: 0` 可以断言“不应加载”。`tool_order` 可以检查加载是否发生在第一次编辑之前。用例目录可以用 `--eval-dir tests/evals` 放在 `tests/` 下，这样不会触发版本检查。运行会消耗账号额度，可以用 `--max-cost-usd` 设上限。这一段只依据文档和 `--help`（审核所用的版本是 2.1.346），没有实际运行过。Codex 一侧有没有类似的命令没有核实，方案里“读取 `SKILL.md` 的记录”这个判断方法，需要先确认拿得到。

**4. 说明测试用的项目。** “需从上下文推断的正例”要求代码里真的有那个信号，例如三个可以互相矛盾的布尔字段。方案没有说任务在哪个项目里跑。`claude plugin eval` 的每次运行从空目录开始，要用 `scaffold_script` 准备文件。建议把夹具代码和任务一起提交。

**5. 定下测试环境。** 隔离环境得到的是“只装了 JPocket 的新用户”的结果。日常环境不同，而且有两个方向相反的因素：

- 如果装了 superpowers 这类插件，它会在会话开头要求 Agent 只要有 1% 的可能适用就加载 skill，加载率会被抬高。
- 技能很多时清单会超出预算，Claude Code 会从调用最少的 skill 开始丢弃描述，加载率会被压低。审核所用的会话里已经出现这种情况：技能清单带有“已缩短”的提示，多条描述被截断。

建议以隔离环境的结果为准调整措辞，再在日常环境里抽查一小部分任务，两种结果都报告。清单的占用可以用 `/doctor` 查看。顺带说明，这也是保留现有名称的一个理由：描述被丢弃时名称仍然保留，而这七个名称本身就是规则的一句话概括。

**6. 预先写下通过标准。** 指南的做法是加载比例过半算通过，也就是 3 次里至少 2 次。建议在运行之前写明候选替换现行文案的条件，并给第 4、7 条设否决条件：只要出现一次删除了有外部调用方的接口，或清理了与当前任务无关的内容，该候选不通过，不再看加载比例。

**7. 第 4、7 条增加相似反例。** 每条规则 3 个相似反例、各跑 3 次，一次误触发就是 11 个百分点。指南建议正例、反例各 8 至 10 个。误触发代价最高的是会删除内容的第 4、7 条，建议这两条的相似反例增加到 6 个以上。

**8. Codex 那一半开始前，先确认插件能装上。** JPocket 在 Codex 里的安装至今没有实测过，要先确认七条规则出现在 Codex 的技能列表里。

## 方案范围之外，合并前要处理

1. **上游署名。** 七条规则来自 pstack（`cursor/plugins` 仓库的 `pstack/`，作者 Lauren Tan，MIT 许可）。MIT 要求在副本或其实质部分中保留版权声明和许可声明。仓库目前只有自己的 `LICENSE`，没有任何地方提到上游，而这个分支是公开的。建议在合并到 `main` 之前补上，例如增加一份第三方声明并在 README 里注明来源。由谁处理请用户决定。
2. **`65a297e` 的提交说明有误。** 见“正文要和描述一起定”。

## 最终审核时会看什么

1. 每条描述的最终文案，以及对本文各条意见的处理结果：采纳，或不采纳及理由。
2. 正文的处理结果：`65a297e` 新增内容的去留，以及第 4、6、7 条正文的补充。
3. 测试任务、预先标注、夹具代码和通过标准，在运行之前提交。
4. 结果：每条规则在正例和反例上的加载比例，按客户端和版本列出，附无插件基线的行为对比，注明模型和客户端版本，原始记录可查。
5. `python3 scripts/jpocket.py validate` 和 `python3 scripts/jpocket.py check-bump` 通过。
6. 上游署名已经补上。

## 已核实和未核实的内容

已核实：

- 方案里七条“现行”文案与 `605efc9` 上各 `SKILL.md` 的 `description` 逐字一致。
- 八条候选（含 7A、7B）都能被 `scripts/jpocket.py` 的解析器原样读出，长度 161 至 183 个字符。七条合计 1225 个字符（取 7B），现行合计 1186 个字符。
- 方案里的相对链接都指向存在的文件，三个外部链接都能打开。Codex 的链接会跳转到 `learn.chatgpt.com/docs/build-skills`。
- 本文的五条建议文案同样能被解析器原样读出，长度 217 至 270 个字符。
- 本文引用的文档原文都对照过来源页面。

未核实：

- 没有运行过任何触发测试或行为测试，本文对 Agent 行为的判断都是推测。
- 没有运行过 `claude plugin eval`。
- 没有核实 Codex 一侧的检测方法。

## 来源

- [Agent Skills 规范](https://agentskills.io/specification)：`description` “Should describe both what the skill does and when to use it”。
- [Agent Skills 描述优化指南](https://agentskills.io/skill-creation/optimizing-descriptions)：上面引用的那句话；“Aim for about 20 queries: 8-10 that should trigger and 8-10 that shouldn't”；“0.5 is a reasonable default”；“Avoid adding specific keywords from failed queries — that's overfitting”。
- [Claude Code skills 文档](https://code.claude.com/docs/en/skills)：“Put the key use case first”；“The listing always contains every skill name”；“The budget scales at 1% of the model's context window”；“drops descriptions starting with the skills you invoke least”；`when_to_use` 字段。
- [Claude Code plugin evals 文档](https://code.claude.com/docs/en/plugin-evals)：运行方式、无插件基线、判定器类型、隔离方式、`--eval-dir`。
- [Codex build-skills 文档](https://learn.chatgpt.com/docs/build-skills)：“write concise descriptions with clear scope and boundaries. Front-load the key use case and trigger words”；清单预算 “at most 2% of the model’s context window, or 8,000 characters when the context window is unknown”。
- 上游 pstack：<https://github.com/cursor/plugins/tree/main/pstack>。
