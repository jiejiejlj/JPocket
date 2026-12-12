---
name: rule-migrate-callers-then-delete-legacy-apis
description: "Apply when replacing an internal API or considering a compatibility shim for it. Check who depends on it. If all callers can migrate together and no external client needs the old contract, migrate them and delete the old API in one change."
---

# Migrate Callers Then Delete Legacy APIs

When a new internal API replaces an old one, finish the move in one wave: migrate every caller, then delete the old API. Do not keep both alive behind a compatibility layer, adapter, shim, or feature flag.

- Find every caller before changing anything (code, scripts, tests, docs, examples), so the wave has a known end
- Migrate the callers, then delete the old API together with its adapters and any flag that switched between the two
- Update tests to assert the new contract, and delete tests that only protect pre-refactor implementation details
- Finish by searching for the old name: apart from changelogs, it should no longer appear anywhere in the repo

**When this applies:**
- No external users depend on backward compatibility
- The project can absorb coordinated breaking changes
- The new API is part of a simplification or refactor initiative

If outside users depend on the old API (for example, a published library), this rule does not apply: deprecate the old API and plan its removal instead.

The sign that you skipped this: two ways to do the same thing, and new code still calling the old one.
