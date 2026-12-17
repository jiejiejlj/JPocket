---
name: audit-project-consistency
description: "Run a read-only, project-wide consistency audit on explicit invocation. Compare current documentation, domain language, decisions, contracts, configuration, implementation and tests. Report evidence, impact and coverage gaps."
disable-model-invocation: true
---

# Audit Project Consistency

Start at the project root. Discover what to check without asking the user for individual claims. Respect explicit exclusions. Report in the user's language. Keep the audit read-only. Do not edit project files, update records, enable maintenance or invoke other skills to make repairs.

## Map the project

Identify the current revision and relevant local changes when available. Include all first-party modules, shared libraries, entry points and cross-module interfaces. Locate current user and developer documentation, glossaries, requirements, design decisions, schemas, configuration, implementation and tests where present.

Use the project's own conventions. A missing glossary, ADR directory or test suite alone is not a contradiction. Skip dependencies, build artifacts and obsolete snapshots unless they define a current contract.

## Compare the evidence

Work through the inventory by module and across boundaries. Track what you checked, sampled or could not inspect. For large projects, cover each area before going deeper on consequential discrepancies. Prioritize promises users rely on, shared invariants and decisions affecting several modules.

- Trace published behavior, defaults, domain definitions and active decisions to the relevant entry points, configuration precedence, implementation paths and test assertions.
- Check the reverse direction. Look for public behavior or changed defaults that invalidate existing guidance. Compare producers with consumers and examples with the interfaces they use.
- Compare like versions, contexts and deployment modes. Distinguish current behavior from requirements, future plans and superseded decisions. A changed implementation alone cannot establish a change in intent.
- Look for exceptions to broad claims such as “all” or “only”. One supporting path cannot prove a universal claim. A missing search result cannot prove absence. Treat unexecuted tests as evidence of expectations only.

Use existing evidence and safe read-only checks. If verification would require writes, external access or unavailable runtime state, record the missing evidence. Do not expose secrets.

## Report actionable discrepancies

Lead with the most consequential findings. Group repeated symptoms by cause. For each finding, give the affected scope, the conflicting statements or behaviors, precise locations on both sides (path and line or symbol), practical impact and the smallest next check or correction. Explain which source should change only when evidence supports that choice.

Distinguish confirmed conflicts from differences limited to particular conditions. List unresolved questions separately with what would settle them. Avoid treating a planned feature or intentional exception as a defect.

End with coverage by area, including exclusions, sampling and blocked checks. If no conflicts were found, say so within the inspected scope. Never claim a full pass for a partial audit.
