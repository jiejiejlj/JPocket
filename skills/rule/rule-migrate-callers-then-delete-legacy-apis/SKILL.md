---
name: rule-migrate-callers-then-delete-legacy-apis
description: "Apply when replacing an internal API or considering a compatibility shim for it. Migrate callers within the requested scope, then propose removing the old API if nothing still depends on it. Obtain explicit user approval before deleting anything."
---

# Migrate Callers Then Delete Legacy APIs

Migrate callers first. If nothing still depends on the old API afterwards, propose removing it. Permission to migrate does not imply permission to delete.

## Migrate callers

Identify active callers and distinguish them from historical references. Check whether callers can switch together and whether external clients or rollout requirements still depend on the old contract. A repository search alone cannot rule out external clients.

Within the requested scope, migrate callers and update their tests, examples, and documentation. Verify that the new contract preserves the intended behavior. Leave other callers on the old API. Add a wrapper, alias, or shim only if the user requests one.

Preserve the old API, its tests, and compatibility code while they are still needed. Unless the user explicitly requested a change to the old API itself, obtain the same approval as for deletion before rewriting it in place, even as a wrapper around the new API.

## Confirm deletions

After verification, report the status of the old API and take the corresponding action.

- **Something still depends on it.** Keep it and say what depends on it.
- **You cannot tell.** Keep it and ask the user about the dependencies you could not check.
- **Nothing depends on it.** Propose removing it, even when the user asked only for the migration.

List each proposed removal by name and location, including obsolete APIs, adapters, tests, and files. Explain why each is safe to remove and what its removal would affect.

Ask the user which items to remove and wait for explicit approval, even when no callers remain. Delete only approved items. Keep everything else, including any newly discovered candidates, until the user approves them.

**Verify** that no active caller depends on a removed API, the relevant tests pass, and every deletion matches the approved list.
