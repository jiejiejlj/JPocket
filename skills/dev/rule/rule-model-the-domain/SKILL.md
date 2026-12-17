---
name: rule-model-the-domain
description: "Apply when adding a status or flag that depends on existing state, when some state combinations are invalid, or when files repeat the same branches or assumptions about data shape. Express those constraints in the data model."
---

# Model the Domain

Represent domain concepts, relationships, and constraints directly in the data model. Where practical, make invalid states impossible to represent.

Before adding a flag that must stay in sync with another, identify which combinations are valid. When several places repeat the same checks or assumptions about data shape, look for the rule they share.

Keep simple local logic intact. Introduce an abstraction only when it enforces a meaningful constraint or removes repeated logic.

If the choice of representation is unclear, consult the [domain modeling examples](references/modeling-patterns.md).

**Scope.** Make local changes within the requested scope. If a refactor crosses module boundaries or changes a public API, explain the impact and agree on the approach with the user before editing.

**Verify** that valid cases still work and that the model prevents the invalid states or removes the repeated checks that motivated the change.
