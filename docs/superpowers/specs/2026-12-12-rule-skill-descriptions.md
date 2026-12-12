# JPocket `rule-*` 自动触发与 `description` 优化方案

**评审稿** · 2026-12-12 · `feat/add-skills` · 对照基准 `edb6594`

用户只需描述需求，Agent 根据任务和代码中的具体信号选择适用的工程规则。业务流程类 skill 则可由用户在对话中主动调用。

本次只评审七条规则的英文 `description`，保留现有名称、正文和调用配置。候选文案尚未写入 skill，实际触发效果待验证。

## 请评审的三个选择

1. **第 1 至 5 条中，哪些候选文案可以采用？** 重点检查描述是否遗漏正文覆盖的场景。第 4 条涉及删除旧 API，建议优先确认兼容性边界。
2. **第 6 条是否保留具体示例？** “单个所有者变成多个”能解释设计假设失效的含义，也可能让 Agent 忽略存储、权限等其他变化。建议用不同领域的任务比较原文与候选。
3. **第 7 条应在什么时候触发？** 推荐 B，让 Agent 在扩展现有实现前先检查简化空间。A 只在已经看到重复或替代关系时触发，干扰更少，也可能错过检查时机。

## 描述怎么写

[Codex](https://developers.openai.com/codex/skills/) 和 [Claude Code](https://code.claude.com/docs/en/skills) 都支持按任务选择 skill。Agent 可以先看到名称和描述，选中后再读取正文。`rule-` 用于命名分类，`Apply when` 用于说明适用条件。两者都无法保证每次加载。

- **第一句写判断依据。** 优先用 `Apply when`，接上用户需求、读代码后能发现的特征，或 Agent 即将做出的决定。影响适用性的前提也放在这里。
- **第二句写行为目标。** 说明规则能帮助 Agent 做出什么改变。操作步骤、原型数量和检查清单留在正文。
- **每条独立判断。** 同一任务可以触发多条规则。例如，文件同步中断后重跑会重复写入，应考虑幂等性。读到实现后，如果还发现多个状态标志必须同步，再考虑领域建模。

以下示例只判断所在小节的规则。所有触发预期都是待验证的假设。

## 逐条对照

### 1. 把反复纠正的问题变成自动检查 · [`rule-encode-lessons-in-structure`](../../../skills/rule-encode-lessons-in-structure/SKILL.md)

| 现行 | 候选 |
| --- | --- |
| Apply when you catch yourself writing the same instruction a second time, or notice a recurring correction. Encode the rule as a lint, metadata flag, runtime check, or script instead of more text. | Apply when the same review correction recurs or you are about to repeat an instruction in a prompt or doc. Look for a test, lint rule, or automated check that prevents the mistake. |

把重复的评审意见和即将重复写入的指令放在前面。候选点名了评审、提示词和文档，评审时也要考虑用户在对话中反复纠正同一个问题的情况。

- **应触发**　“好几个 PR 都忘了给插件升版本，能不能让 CI 在合并前发现？”
- **不应触发**　“帮我给新同事写一份首次发布插件的说明。”

### 2. 探索不同的设计方案 · [`rule-exhaust-the-design-space`](../../../skills/rule-exhaust-the-design-space/SKILL.md)

| 现行 | 候选 |
| --- | --- |
| Apply when facing a novel UI interaction or architectural decision with no precedent in the codebase. Build 2-3 competing prototypes and compare side by side before committing. | Apply when a UI interaction or architecture decision is still open and the project has no established pattern to follow. Compare distinct prototypes before choosing. |

增加“方案仍未确定”这个前提。即使项目里没有先例，用户已经选定交互方式时，也不需要额外制作多个原型。

- **应触发**　“这是项目第一次做批量选择，移动端交互还没定，帮我比较几种做法。”
- **不应触发**　“按现有列表的多选交互给归档页加上同样的功能。”

### 3. 让重复执行的操作保持幂等 · [`rule-make-operations-idempotent`](../../../skills/rule-make-operations-idempotent/SKILL.md)

| 现行 | 候选 |
| --- | --- |
| Apply when designing commands, lifecycle steps, or processing loops that run amid crashes, restarts, and retries. Converge to the same end state regardless of partial prior runs. | Apply when implementing or fixing a state-changing command, job, or event handler that may run twice or restart after partial failure. Make retries converge without duplicate effects. |

明确操作会改变状态，覆盖重复事件和中断恢复，也能识别修复现有故障的请求。原文提到的生命周期步骤和处理循环仍需纳入测试。

- **应触发**　“导入任务在第 500 行崩溃了，重跑后前半批数据写了两遍。”
- **不应触发**　“这个只读查询偶尔超时，帮我加一次重试。”

### 4. 迁移调用方后移除旧 API · [`rule-migrate-callers-then-delete-legacy-apis`](../../../skills/rule-migrate-callers-then-delete-legacy-apis/SKILL.md)

| 现行 | 候选 |
| --- | --- |
| Apply when introducing a new internal API while old callers still exist. Migrate callers and delete the old API in the same wave instead of preserving compatibility layers. | Apply when replacing an internal API if all callers can migrate together and no external clients need the old contract. Migrate callers and retire the old API in the same change. |

将“替换内部接口、调用方可一起迁移、没有外部兼容需求”提前到描述中。若还不清楚谁依赖旧接口，应先查清调用关系，不能据此直接删除。

- **应触发**　“把内部解析器换成新接口，全部调用方都在这个仓库，可以一起迁移，没有对外发布。”
- **不应触发**　“升级已发布 SDK 的接口，现有客户在下个版本仍需使用旧签名。”

### 5. 用数据模型表达状态约束 · [`rule-model-the-domain`](../../../skills/rule-model-the-domain/SKILL.md)

| 现行 | 候选 |
| --- | --- |
| Apply when writing stateful logic, or when code branches a lot or repeats a shape assumption across files. | Apply when flags must stay in sync, some state combinations are invalid, or the same case split recurs across files. Express those constraints in the data model. |

用具体的状态关系替代“有状态逻辑”和“分支很多”。判断重点是数据模型能否排除非法状态或消除重复判断。

- **应触发**　“上传失败后偶尔还在显示成功。”读代码后发现三个独立的布尔字段可以同时表示上传中、成功和失败。
- **不应触发**　“给侧边栏加一个独立的折叠开关。”

### 6. 在核心假设失效时重新设计 · [`rule-redesign-from-first-principles`](../../../skills/rule-redesign-from-first-principles/SKILL.md)

| 现行 | 候选 |
| --- | --- |
| Apply when a new requirement changes an assumption the existing design was built on, rather than fitting inside it. Redesign as if the requirement had been there from the start, instead of bolting it on. | Apply when a requirement breaks a core design assumption, such as moving from one owner per resource to multiple owners. Rethink the affected design before adding a special case. |

现行描述已经限定了设计假设发生变化。候选增加一个例子，建议用下面这个与所有权无关的场景检验它能否帮助 Agent 识别同类问题。

- **应触发**　“原来所有文件都有本地路径，现在要支持只能通过对象 ID 访问的远程存储。”
- **不应触发**　“给现有文件详情增加一个展示文件大小的字段。”

### 7. 新增之前先检查简化空间 · [`rule-subtract-before-you-add`](../../../skills/rule-subtract-before-you-add/SKILL.md)

| 版本 | description |
| --- | --- |
| 现行 | Apply when sequencing an addition, refactor, or rewrite. Remove dead code, redundant validators, and stub references first, then build on the simpler base. |
| A · 发现重叠后触发 | Apply before adding code, checks, or prompt instructions when the change would duplicate or supersede existing behavior. Identify what can be removed or combined first. |
| **B · 开始改动前检查（推荐）** | Apply when adding features, refactoring, rewriting, or extending existing code or prompts. Check what can be removed, simplified, or consolidated before introducing new complexity. |

**推荐 B。** 如果 Agent 要先发现重复才能触发 A，就可能跳过寻找重复的步骤。B 允许检查后得出“没有可删内容”的结论，代价是普通开发任务也可能更频繁地加载这条规则。检查范围限于当前改动涉及的内容。

- **应触发**　（A、B）“给导入流程加校验，入口和解析器里已经各有一段相同的检查。”
- **不应触发**　（A、B）“解释一下现有校验的执行顺序，不修改代码。”

**区分 A 和 B 的用例**　“给已有导入器加一种新格式。”请求和初始上下文都没有显示重复时，B 应在动手前检查一次。A 要等到发现现有逻辑会被重复或替代时才适用。

## 如何验证评审结论

参考 [Agent Skills 的描述优化指南](https://agentskills.io/skill-creation/optimizing-descriptions)，分别比较现行版和候选版。第 7 条单独比较 A、B，保持其余六条描述相同。

1. 每条规则准备 10 个中英文任务，包含 3 个明确正例、3 个需从上下文推断的正例、3 个措辞相似的反例、1 个多规则协同任务。预先标注哪些规则应加载、哪些不应加载，以及判断所需的信息何时可见。
2. 在 Claude Code 和 Codex 中分别启用全部七条规则。每次只安装一个版本，保持同一客户端内的模型、项目状态和请求一致。每个任务从新会话开始，重复 3 次，避免直接点名 skill。
3. 根据调用记录或读取对应 `SKILL.md` 的记录判断是否加载，单独记录加载时机。分别统计正例中的加载比例和反例中的误触发比例。再看行为是否符合正文，例如重跑导入是否仍产生重复记录。
4. 逐条比较漏触发、误触发和执行结果。重点复查外部 API 兼容性、跨领域的设计变更，以及 B 是否引发无关清理。保留部分未用来调整措辞的任务做复测。

评审通过后再修改对应的 `skills/<名字>/SKILL.md`，按[仓库约定](../../../AGENTS.md)校验并升级补丁版本。本次文档提交不改变插件版本。
