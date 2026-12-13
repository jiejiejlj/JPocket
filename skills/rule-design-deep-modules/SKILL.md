---
name: rule-design-deep-modules
description: "Apply when a module needs a new or simpler interface, callers repeat the same low-level steps, a dependency needs to be replaceable, or tests rely on private implementation details. Encapsulate shared decisions behind an interface that callers and tests can use directly."
---

# Design Deep Modules

A deep module lets callers do a lot with a small interface. Keep the decisions that change together in one place.

## Trace a caller

Trace a representative use case. Identify what the caller must know beyond the signature, including setup, call order, invariants, failure handling, and side effects. Use the project's terminology. Consult the [glossary](references/glossary.md) when distinguishing depth, seams, and adapters.

**Deletion test.** Imagine removing the module. Which decisions would callers have to reconstruct? If nothing gets harder, check whether it still protects a contract or isolates a change. This is a thought experiment only.

Encapsulate repeated steps in an operation named for the caller's goal. Reuse an existing operation where possible. Leave genuine choices with the caller. Keep the current design if a new layer would only forward calls or move complexity into configuration.

Use the [deepening examples](references/deepen-existing-modules.md) to place a dependency or check whether interface tests cover existing behavior. Keep test-only details private.

Follow the chosen design or established pattern unless asked to revisit it. If the user wants alternatives or the decision is open with no project precedent, [compare interfaces](references/compare-interface-designs.md) on the same difficult case.

## Scope and verification

For a review, show how the calling code would change and explain the trade-off without editing files. Implement only requested changes. Before a cross-module refactor or public API change, explain the impact and agree on the approach with the user.

Test observable outcomes through the interface, including failures and required side effects. Check what callers no longer have to manage and where a future change would land. Preserve tests that cover distinct behavior.

During API migration, move only authorized callers and verify them first. Check for remaining clients and rollout requirements. Keep the old API and its tests if still needed or in doubt. Ask about unknown dependencies. Propose removal when nothing depends on the old API.

Before deleting any standalone item, including a test or adapter, list its name, location, evidence for removal, and impact. Wait for explicit approval for each item.
