---
name: rule-subtract-before-you-add
description: "Apply when adding features, refactoring, or rewriting code, prompts, or documentation. Check for simplifications within the task before adding complexity. Get explicit user approval before deleting functions, files, APIs, or compatibility layers."
---

# Subtract Before You Add

Before adding complexity, check whether simplifying or combining existing work would meet the requirement. Avoid speculative abstractions, redundant checks, and unnecessary instructions.

## Scope

Within the requested change, simplify local logic, merge duplicate conditions, and consolidate repeated instructions without a separate approval step. Preserve required behavior, compatibility, and intentional safeguards.

Report unrelated cleanup opportunities without acting on them, even in a file you are already editing.

## Confirm deletions

Before deleting a standalone item such as a function, file, API, or compatibility layer, list its name and location, explain why it appears unnecessary, and describe the impact. Wait for explicit user approval and delete only approved items.

During an API migration, migrate callers and verify the new behavior first. Obtain approval for every proposed deletion, including obsolete tests and adapters.

**Verify** that the change meets the requirement without duplicating existing behavior or removing anything outside the agreed scope. An additions-only change is fine when there is nothing useful to simplify.
