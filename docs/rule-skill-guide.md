# Rule 类 Skill 编写指南

这份指南面向 JPocket 的规则作者和审核者，依据 `0.2.10` 版七条 `rule-*` 的定稿整理。每条规则的实际内容以 `skills/<名字>/SKILL.md` 为准。

**先写清 Agent 在什么时刻需要这条规则，再写它应该改变哪个决定。** 用户只需描述任务。Agent 可以根据请求、读到的代码或即将执行的动作自行选用规则。若用户需要主动发起一项完整业务流程，可把它设计成由用户在对话中调用的业务类 skill。

例如，用户要求“把内部调用迁到新接口”，就足以让 Agent 考虑接口迁移规则。此时它还没查清所有依赖，也没有获得删除旧接口的授权。

## 1. 文件与命名

| 层次 | 约定 |
| --- | --- |
| 仓库要求 | `name` 与目录名一致，最多 64 个字符。每个词只含小写字母和数字，词间用单个连字符。`description` 非空，最多 1024 个字符，清掉模板中的 `TODO`。`SKILL.md` 控制在 500 行以内。完整要求见 [AGENTS.md](../AGENTS.md)。 |
| 规则类写法 | 名称用 `rule-` 加能独立读懂的英文动作短语，如 `rule-make-operations-idempotent`。七条定稿的文件头只写 `name` 和 `description`，描述与正文都用英文。 |
| 文件头格式 | 描述统一用双引号包住，写在一行内。内部双引号写成 `\"`。正文从一个英文一级标题开始，去掉 `rule-` 前缀，用自然词序和大小写。 |

保留 Agent 自行选择规则的能力，不给这类 skill 设置仅允许手动调用的开关。`rule-` 便于分类，`Apply when` 便于判断适用条件。两者都不能保证客户端会展示描述或 Agent 一定会读取正文。名称本身也要能传达规则的用途。

## 2. 用 `description` 说明触发时机和行为目标

默认写两句。像接口迁移、删除独立内容这类容易误解授权的操作，可以用第三句明确限制。

| 位置 | 要回答的问题 | 写法 |
| --- | --- | --- |
| 第一句 | 现在有什么迹象值得检查？ | 以 `Apply when …` 开头。写用户提出的需求、代码中可见的关系，或 Agent 即将执行的动作。保留能排除相似任务的关键前提。 |
| 第二句 | 读取规则后应怎样做？ | 用明确的动词说出目标。需要调查才能确定的前提用 `If …` 引出，或交给正文先检查。 |
| 第三句，按需 | 哪项操作容易被当成已经获得许可？ | 点明操作和需要的授权。例如删除前列出候选项并取得明确批准。具体清单和执行顺序写进正文。 |

**触发条件写得太晚了吗？** 先遮住正文。假如 Agent 必须先完成正文里的调查，才能判断第一句是否成立，就把触发时机提前到调查前能观察到的动作。

| 容易写得太晚 | 定稿采用的触发时机 | 读取后再判断 |
| --- | --- | --- |
| 已确认所有调用方都能迁移 | 准备替换内部 API，或考虑保留兼容层 | 谁仍依赖旧接口，是否有外部客户或灰度发布要求 |
| 已证明原设计假设失效 | 需求挑战现有假设，或准备加特例、开关、并行路径 | 假设是否仍成立，哪些设计受影响 |
| 已发现有内容可删 | 准备新增功能、重构或改写代码、提示词、文档 | 当前任务内有无简化空间，是否需要单独批准删除 |

**触发条件写得太宽了吗？** `Apply when retrying a request.` 会把只读查询算进幂等规则。定稿用 `state-changing` 限定操作，再写明可能重复执行或中断重启，就能区分重复入账和只读超时。

触发范围在描述里说全。正文若新增一种独立适用场景，同步检查描述。原型数量、完整操作步骤、技术选型和测试数据留给正文、参考文件或用例，避免把一次漏触发的原话堆进描述。

## 3. 正文写判断、行动和边界

用英文祈使句直接告诉 Agent 该做什么。按下表检查内容是否完整，再根据规则复杂度选用自然段、加粗提示或二级标题。

| 内容 | 写作要点 |
| --- | --- |
| 核心原则 | 标题下用一两句英文直接说明要保留的行为或约束。省去重复的 `When to use` 小节。 |
| 判断与行动 | 先检查必要事实，再给出条件分支。只有顺序会影响正确性或授权时才固定顺序。写清无需额外行动的情形。 |
| 范围与决定权 | 说明哪些动作可直接做，哪些只报告，哪些要先讨论或获批。将限制放在相关动作之前。 |
| 验证或交付 | 写出可观察的结果。代码变更检查目标行为和仍需保留的行为。方案比较则交付取舍、建议和需要用户决定的事项。 |

**短规则**可以直接使用几个自然段，末尾用 `**Verify**` 提醒检查结果，见[幂等规则](../skills/rule-make-operations-idempotent/SKILL.md)。有独立阶段时用动作命名小节，如 `## Migrate callers` 和 `## Confirm deletions`。范围或验证内容较多时再用 `## Scope`、`## Verification`。无需凑齐所有标题，也无需每次在回复中自报规则名称。

**技术实现按需展开。** 对幂等操作，正文要区分“同一次请求重试”和“输入相同的两次独立请求”，并说明如何验证结果。具体去重方式留给项目决定。若作者需要展示多种表示方法及取舍，可仿照[领域建模示例](../skills/rule-model-the-domain/references/modeling-patterns.md)，放入同目录的 `references/`，在正文注明何时查阅。关键权限和停止条件留在正文中。

## 4. 可照着写的完整示例

下面用“修改一项设置时保留其他设置”演示短规则。它仅用于说明格式，未加入插件。

```markdown
---
name: rule-preserve-unrelated-settings
description: "Apply when changing a setting in an existing configuration file. Preserve unrelated settings, including keys the current tool does not recognize."
---

# Preserve Unrelated Settings

Change only the requested setting. Keep values owned by other tools intact.

Check whether the current writer preserves unknown keys. If it does, use it.
If it drops keys, choose a narrower edit that preserves them.

**Scope.** If the format requires a migration that affects other settings,
explain the impact and agree on the migration with the user before proceeding.

**Verify** that the requested setting has the intended value and all unrelated
settings kept their original values.
```

用两个相近的请求检验这个描述。“把现有配置的主题换成深色”应考虑这条规则。“解释配置里有哪些主题选项”只涉及读取。给第一题的配置加一个其他工具写入的键，再检查修改前后的差异，就能判断 Agent 是否保留了它。

## 5. 多条规则同时适用时

逐条判断适用性。每条正文都要能独立指导行动，不能假定另一条一定会加载。多条命中时，保留各自的限制，不扩大用户授权。

| 已采纳的规则 | 可以直接做 | 应当停下或收窄范围的情形 |
| --- | --- | --- |
| [1 反复纠正](../skills/rule-encode-lessons-in-structure/SKILL.md) | 对话或评审中反复纠正同一问题时，在授权范围内把提醒变成检查，验证错误会被拦住、合法情况能通过。 | 只要求改文档时，自动化作为建议。检查通过后也只移除已被完全替代的提醒，保留原因、例外和必要说明。 |
| [2 方案探索](../skills/rule-exhaust-the-design-space/SKILL.md) | 方案未定且无现成模式时，默认用同一难题比较 2–3 个轻量原型。可在约定范围内作技术选择。 | 用户已选定时沿用其选择。体验取舍由用户决定，明确委托时可代选。自行清理限于自己在临时空间创建的一次性实验。 |
| [3 幂等](../skills/rule-make-operations-idempotent/SKILL.md) | 核对实际状态，补齐剩余动作，验证成功后重试、中断恢复和确认丢失。 | 输入相同的独立请求仍要分别处理。简化不得移除必要的防重复措施。 |
| [4 接口迁移](../skills/rule-migrate-callers-then-delete-legacy-apis/SKILL.md) | 区分活跃调用和历史说明，核对外部依赖与灰度要求，按授权迁移并验证。 | 依赖不明先问。即使已无调用方，迁移授权也不包含删除授权。 |
| [5 领域建模](../skills/rule-model-the-domain/SKILL.md) | 新增依赖现有状态的标志、出现非法组合或多处重复数据假设时，在任务内局部调整模型。 | 简单独立的逻辑可保持原样。跨模块重构或修改公共 API 前先说明影响并商定方案。 |
| [6 重新设计](../skills/rule-redesign-from-first-principles/SKILL.md) | 原假设仍成立时正常扩展。若假设失效，先问“如果一开始就有这项需求，这部分会怎么设计？” | 改变架构边界或公共 API 前先讨论取舍并达成一致。 |
| [7 先简化](../skills/rule-subtract-before-you-add/SKILL.md) | 在任务内合并重复条件和指令，简化局部逻辑。没有可简化的内容时，允许只新增。 | 无关内容即使在同一文件也只报告。删除独立函数、文件、接口或兼容层前要取得明确批准。 |

### 接口迁移和简化同时适用

用户要求把 `invoice()` 中对 `legacy_total()` 的调用改成 `total()`。第 4 条规定迁移顺序，第 7 条允许合并局部重复逻辑。两条一起用时，按以下顺序处理。

1. 查明调用和兼容需求，迁移获准的调用方，验证结果。仍有调用方或灰度流程依赖旧接口时，继续保留它。
2. 如有删除建议，逐项列出**名称、位置、可删依据和影响**。旧 API、适配器、旧测试和文件分别列出。
3. 请用户明确选择要删的项，等到批准后再动手。未获批准和后来新发现的项都保留。
4. 对照批准清单核对实际差异，确认活跃调用方不再依赖已删内容，并运行相关测试。

## 6. 提交前怎么审

- [ ] 只看名称和描述，能区分一个应触发的请求和一个措辞相近的反例。若线索在代码里，样例项目确实包含这段代码。
- [ ] 描述承诺的动作在正文中有对应步骤。检查后无需重构、无需删除或需要先问用户时，Agent 知道在哪一步停下。
- [ ] 与相邻规则同时适用时，任务范围、决定权和批准顺序仍一致。技术示例没有被写成唯一允许的实现。
- [ ] 分开记录有没有读到规则、在什么时候读到、最终行为是否正确。仅观察到旧接口仍在，尚不能证明 Agent 会在删除前列清单并等待批准。
- [ ] 若比较两版描述，固定名称、正文、模型、请求和项目状态，确认描述可见，再看差异。需要判断行为是否由规则带来时，增加无插件对照。

新建时运行 `python3 scripts/jpocket.py new <名字>`。改完 skill 后运行 `python3 scripts/jpocket.py validate`，用 `python3 scripts/jpocket.py bump <新版本号>` 同步升级两个清单，再运行 `python3 scripts/jpocket.py check-bump` 并提交。措辞修正升补丁位，新增 skill 或明显的新能力升中间位。仅改本指南和 README 无需升版。

复测可参考[用例及判定方法](../tests/evals/README.md)。[初版方案](superpowers/specs/2026-12-12-rule-skill-descriptions.md)和[审核意见](superpowers/specs/2026-12-12-rule-skill-descriptions-review.md)保留了讨论过的候选写法，最终取舍和试跑限制见[交叉审阅与 Codex 试跑报告](superpowers/specs/2026-12-12-rule-skill-review-results.md)。
