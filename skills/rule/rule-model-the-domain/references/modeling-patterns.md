# Domain modeling examples

Start with the constraint the model should enforce. Choose the simplest representation that fits the project's conventions. These examples are options.

## States and transitions

Suppose an upload has two flags, `isRunning` and `isComplete`. If an upload cannot be both running and complete, two independent flags allow a contradiction.

- **Enum.** A single status such as `idle`, `running`, `complete`, or `failed` expresses mutually exclusive phases.
- **Discriminated union.** If each phase carries different data, use variants such as `Running(progress)`, `Complete(fileId)`, and `Failed(error)`. Only a completed upload has a file ID.
- **State machine.** If the order of events matters, model the allowed transitions. For example, a completion event is valid only while an upload is running.

Keep independent facts separate. A panel can be collapsed during any upload phase, so its visibility can remain a separate flag.

## Repeated assumptions and decisions

| Signal | Option | What to check |
| --- | --- | --- |
| Several callers pass a start and end date and each checks their order. | A typed date range that validates its bounds when created. | Can a caller still construct an inverted range? |
| Several modules branch on the same export format to pick a handler. | A map from format to handler, or a registry if handlers are added dynamically. | Can a format be added in one place? Is the behavior for unknown formats clear? |
| Multiple event handlers update related fields in different orders. | A reducer that computes the next state from the current state and an event. | Does the same state and event always produce the same valid result? |

## Collection access

| Observed need | Option | Trade-off |
| --- | --- | --- |
| Frequent lookups by ID repeatedly scan a large collection. | An index keyed by ID. | Updates must keep the index consistent. A scan may suffice for small collections. |
| Pending jobs must be taken in arrival order. | A first-in, first-out queue. | Confirm that retries and priorities can respect that order. |
| Several views store separate copies of the same editable record. | A normalized collection with one record per ID and references from each view. | Each view must handle missing or removed records. |
