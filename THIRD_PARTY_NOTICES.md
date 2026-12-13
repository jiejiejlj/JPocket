# 第三方声明

## pstack

以下七条规则改编自 Lauren Tan（poteto）的 [pstack 原则](https://github.com/cursor/plugins/tree/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills)。表中的上游链接固定到核对过的源码版本。JPocket 保留了原则的名称主干，将前缀改为 `rule-`，允许 Agent 自动选择，并重写了描述和正文。

| JPocket | pstack |
| --- | --- |
| [rule-encode-lessons-in-structure](skills/rule-encode-lessons-in-structure/SKILL.md) | [principle-encode-lessons-in-structure](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/principle-encode-lessons-in-structure/SKILL.md) |
| [rule-exhaust-the-design-space](skills/rule-exhaust-the-design-space/SKILL.md) | [principle-exhaust-the-design-space](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/principle-exhaust-the-design-space/SKILL.md) |
| [rule-make-operations-idempotent](skills/rule-make-operations-idempotent/SKILL.md) | [principle-make-operations-idempotent](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/principle-make-operations-idempotent/SKILL.md) |
| [rule-migrate-callers-then-delete-legacy-apis](skills/rule-migrate-callers-then-delete-legacy-apis/SKILL.md) | [principle-migrate-callers-then-delete-legacy-apis](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/principle-migrate-callers-then-delete-legacy-apis/SKILL.md) |
| [rule-model-the-domain](skills/rule-model-the-domain/SKILL.md) | [principle-model-the-domain](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/principle-model-the-domain/SKILL.md) |
| [rule-redesign-from-first-principles](skills/rule-redesign-from-first-principles/SKILL.md) | [principle-redesign-from-first-principles](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/principle-redesign-from-first-principles/SKILL.md) |
| [rule-subtract-before-you-add](skills/rule-subtract-before-you-add/SKILL.md) | [principle-subtract-before-you-add](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/skills/principle-subtract-before-you-add/SKILL.md) |

Copyright (c) 2026 Lauren Tan

上述七个规则目录中的 `LICENSE` 均保留 [pstack 的 MIT 许可全文](https://github.com/cursor/plugins/blob/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack/LICENSE)，以便单独安装时随规则一起分发。可查看[本地副本](skills/rule-model-the-domain/LICENSE)。

## codebase-design

[rule-design-deep-modules](skills/rule-design-deep-modules/SKILL.md) 改编自 Matt Pocock 的 [codebase-design](https://github.com/mattpocock/skills/tree/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/engineering/codebase-design)。JPocket 重写了触发条件、设计步骤和示例，补充了跨模块改动和删除测试的授权要求。

Copyright (c) 2026 Matt Pocock

规则目录中的 [LICENSE](skills/rule-design-deep-modules/LICENSE) 保留了[上游 MIT 许可全文](https://github.com/mattpocock/skills/blob/8497ce434abe59d36dc159ef47d46b4f84912c4f/LICENSE)。

## domain-modeling

[领域术语表维护](skills/mgr-maintain-domain-glossary/SKILL.md)和[设计决策记录](skills/mgr-record-design-decisions/SKILL.md)改编自 Matt Pocock 的 [domain-modeling](https://github.com/mattpocock/skills/tree/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/engineering/domain-modeling)。JPocket 拆分了触发条件和授权范围，增加了项目级启用与关闭流程，保留被替代的决策及其理由。

Copyright (c) 2026 Matt Pocock

两个管理类 Skill 目录分别保留了[上游 MIT 许可全文](https://github.com/mattpocock/skills/blob/8497ce434abe59d36dc159ef47d46b4f84912c4f/LICENSE)，见[术语表维护许可](skills/mgr-maintain-domain-glossary/LICENSE)和[决策记录许可](skills/mgr-record-design-decisions/LICENSE)。
