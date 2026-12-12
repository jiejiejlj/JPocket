---
name: rule-redesign-from-first-principles
description: "Apply when a requirement challenges an existing design assumption or would introduce a special case, flag, or parallel code path. If the assumption no longer holds, rethink the affected design as if the requirement had been there from the start."
---

# Redesign From First Principles

Identify the assumptions behind the affected design and check them against the new requirement.

If those assumptions still hold, extend the existing design normally.

If an assumption no longer holds, ask what you would design if the requirement had been there from the start. Trace where the old assumption still shapes the system.

## Scope

When an assumption fails, proceed directly only if the redesign is local, stays within the requested scope, and preserves architectural boundaries and public APIs.

Otherwise, explain which assumption failed, the design you propose, its impact, and the trade-offs. Agree on the approach with the user before editing. Do not add a special case, flag, or parallel code path to bypass this decision.

Consider the affected design as a whole, then deliver the changes incrementally. Preserve unrelated behavior.

## Verification

Verify both the new requirement and the existing behavior that must still hold. After a redesign, check the affected code, tests, and documentation for any remaining reliance on the old assumption.
