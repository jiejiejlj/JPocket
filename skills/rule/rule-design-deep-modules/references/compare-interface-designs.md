# Compare interface designs

Write down the caller's goal, the constraints every alternative must satisfy, and one difficult case that exposes the trade-off. Use real call sites where available. Keep the experiment as small as the decision allows.

By default, sketch two or three materially different interfaces. Choose useful directions from the following list. You can explore them directly. Parallel work is optional when authorized and available.

- **Minimal interface.** What is the smallest operation that can fulfill the whole contract?
- **Common caller.** Can the frequent case use sensible defaults without hiding an important choice?
- **Flexibility.** Which decisions do different callers demonstrably need to make for themselves?
- **Dependency placement.** Could selecting an adapter once during setup spare each caller from wiring it up?

For each design, show a call and what the caller must do on failure. Describe what stays inside the module and where dependencies can vary. Try the same difficult case with each sketch.

## Example: a report larger than memory

Assume a failed export must leave the previous report readable. The input arrives in chunks and the source can fail halfway through.

| Sketch | What the caller owns | What happens in the difficult case |
| --- | --- | --- |
| `publish(path, data)` with a byte buffer | Build the complete report before calling. | A source failure leaves the destination alone, but buffering the report exceeds the memory budget. |
| `publish(path, chunks)` with an iterable | Supply a sequence of chunks and handle the reported error. | The publisher consumes chunks, stages output, and discards it if iteration fails. |
| `begin(path)`, `write(chunk)`, `commit()`, `abort()` | Manage the session, including aborting on every failure path. | Streaming fits in memory, but every caller must know how to protect the previous report. |

Recommend the iterable here. It keeps memory bounded and puts cleanup in one place. A session might earn its extra complexity if callers independently decide when to commit after inspecting staged output.

Conclude with the deciding factor. Explain which obligations each caller loses or gains, where a likely change would land, and where substitution is needed. Flag any remaining product decision or change to a public contract for the user.
