---
name: rule-make-operations-idempotent
description: "Apply when implementing or fixing a state-changing command, job, or event handler that may run twice or restart after partial failure. Make retries converge without duplicate effects."
---

# Make Operations Idempotent

Retrying the same operation should have the same effect as completing it once. Treat independent requests separately, even when their inputs match.

After an interruption, compare the actual state with the intended outcome and complete only the remaining work. If confirmation was lost, establish what already took effect before repeating an action.

**Verify** that retries after success, partial failure, or lost confirmation reach the intended state without duplicating external effects.
