# Deep module vocabulary

Use these terms to reason about a design. In code and user-facing explanations, keep the project's names for the same concepts.

| Term | Meaning | Example from a report export |
| --- | --- | --- |
| Module | A function, class, package, or larger unit that offers behavior through an interface. | The report publisher. |
| Interface | Everything a caller needs to know to use the module correctly, including ordering, errors, configuration, and resource costs. | What to pass to `publish`, when the report becomes visible, and what a failure leaves behind. |
| Implementation | The code that delivers the promised behavior. | Stage the output, write it, then replace the previous report. |
| Depth | How much behavior a given amount of interface knowledge buys. | A caller can safely publish without learning the staging protocol. |
| Leverage | The benefit callers and tests get from reusing that behavior. | Both scheduled and manual exports get the same failure handling. |
| Locality | How tightly a change and its verification can be confined. | A change to temporary file cleanup affects the publisher and its tests alone. |
| Seam | A point where behavior can vary without editing the code that uses it. | The publisher can write to a different store through the same storage interface. |
| Adapter | A specific way to fulfill an interface at a seam. | A filesystem store or an in-memory test store. |

A single `run(options)` method can still be shallow if callers must understand every internal phase to construct `options`. Compare what callers have to learn and remember. Line counts and method counts alone cannot tell you the depth.
