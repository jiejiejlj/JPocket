---
name: rule-subtract-before-you-add
description: "Apply when adding features, refactoring, rewriting, or extending existing code or prompts. Before adding complexity, check what can be removed, simplified, or combined within the scope of the change."
---

# Subtract Before You Add

When evolving a system, remove complexity first, then build. Default to subtraction.

Make simplification a continual investment. Leave the design slightly simpler and more capable behind the same or smaller surface than you found it.

- Sequence removal before construction
- Cut before you polish (get to the minimum before investing in quality)
- Design for observed usage, not speculative edge cases
- No speculative validators, parsers, or guards beyond what the spec demands
- Simplify prompts (remove redundant instructions, excessive templates)
- When a reference has no novel content, delete it rather than leaving a stub

The sign that you skipped this: the diff only adds, and the new code sits next to dead or redundant code it could have replaced.
