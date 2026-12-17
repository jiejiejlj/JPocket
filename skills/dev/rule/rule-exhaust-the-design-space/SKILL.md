---
name: rule-exhaust-the-design-space
description: "Apply when a UI interaction or architecture decision is still open and the project has no established pattern to follow. Compare distinct prototypes before choosing."
---

# Exhaust the Design Space

Compare distinct approaches while the decision is still open. Follow the user's chosen design or an established project pattern unless the task calls for revisiting it.

## Compare alternatives

Choose the criteria and a representative hard case up front. By default, prototype 2–3 genuinely different approaches. Use the smallest experiment that reveals the trade-off. An interface sketch, a rough interaction, or a focused benchmark may be enough.

Try each approach on the same case and compare the results side by side. Stop once you can explain which trade-off matters.

## Make the decision

- **Architecture and performance.** Choose within the agreed scope. Base performance decisions on measurements under the same workload. If the choice changes module boundaries or a public API, discuss the impact and agree on the approach with the user before implementation.
- **UI and product experience.** Show the alternatives, explain the trade-offs, and recommend one. Wait for the user to choose unless they explicitly delegated the decision to you.

Once the choice is made, state the deciding factor in one sentence. Clean up only your own disposable experiments in scratch space. Keep requested alternatives and obtain approval before deleting project files.
