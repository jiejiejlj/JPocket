---
name: rule-exhaust-the-design-space
description: "Apply when facing a novel UI interaction or architectural decision with no precedent in the codebase. Build 2-3 competing prototypes and compare side by side before committing."
---

# Exhaust the Design Space

When a decision has no precedent in the codebase, do not commit to the first design that works. Build 2-3 prototypes that differ in approach, not in detail, and compare them side by side before choosing.

- Build each prototype only far enough to judge the decision: the core interaction or the key interface, not the polish.
- Name the criteria before building (for example: simplicity, how it handles the hardest case, how it extends), then run every prototype through the same scenario.
- Keep the winner, delete the rest, and write down in one line why the winner won.

It also applies to product design decisions where user experience depends on feel, not logic.

If the codebase already has a pattern for this kind of decision, follow it instead; this rule is for the first time.

The sign that you skipped this: the design is whatever the first working version happened to be.
