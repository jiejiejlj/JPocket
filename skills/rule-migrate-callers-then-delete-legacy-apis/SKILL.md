---
name: rule-migrate-callers-then-delete-legacy-apis
description: "Apply when replacing an internal API or considering a compatibility shim for it. Migrate callers within the requested scope. List proposed deletions and obtain explicit user approval before deleting anything."
---

# Migrate Callers Then Delete Legacy APIs

Migrate callers first. Permission to migrate does not imply permission to delete.

## Migrate callers

Identify active callers and distinguish them from historical references. Check whether callers can switch together and whether external clients or rollout requirements still depend on the old contract. A repository search alone cannot rule out external clients.

Within the requested scope, migrate callers and update tests, examples, and documentation. Verify that the new contract preserves the intended behavior.

Preserve the old API and compatibility code for as long as callers or the rollout require them. If dependencies are unclear, ask the user before proposing removal.

## Confirm deletions

Before deleting anything, list each proposed removal by name and location, including obsolete APIs, adapters, tests, and files. Explain why each is safe to remove and what its removal would affect.

Ask the user which items to remove and wait for explicit approval, even when no callers remain. Delete only approved items. Keep everything else, including any newly discovered candidates, until the user approves them.

**Verify** that no active caller depends on a removed API, the relevant tests pass, and every deletion matches the approved list.
