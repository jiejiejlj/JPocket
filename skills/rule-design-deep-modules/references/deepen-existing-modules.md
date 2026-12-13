# Deepen a group of modules

Trace one success and one failure through the current calls. Mark which decisions belong to the caller and which must always happen together. Shared dependencies alone are a weak reason to merge modules.

## Choose where dependencies can vary

Start with the project's existing mechanisms. Introduce a seam when a real variation needs it, such as reproducing a failure that cannot be triggered reliably with the production dependency. A second adapter is useful evidence. Avoid building one just to justify an abstraction.

| Dependency | Design option | What to exercise |
| --- | --- | --- |
| In-process computation or state | Keep related logic together. Use ordinary functions for pure calculations. | Call the operation directly with representative inputs and check the result or state change. |
| Locally replaceable resource | Use a temporary directory, local database, or suitable substitute privately. | Check behavior the substitute actually supports. Use the real resource when semantics such as locking matter. |
| Remote service the project owns | Keep the business decision in the module. Isolate transport behind a small interface if it varies independently. | Simulate success and failure locally. Check the real adapter against the service contract. |
| External provider | Isolate provider-specific requests, responses, and errors in an adapter when needed. | Simulate provider outcomes, including ambiguous failures. Use existing contract fixtures or an authorized sandbox to check the mapping. |

Supply replaceable dependencies where the module is assembled. Keep internal seams private when only the implementation or its tests need them. Separate calculations from effects when useful, preserving required writes, notifications, and retry behavior.

## Publish a report

Suppose every caller opens a temporary file, writes a report, replaces the destination on success, and cleans up after a failed write. The caller chooses the destination and content. The publisher can own staging, replacement, and cleanup.

```python
# Each caller currently needs the entire protocol.
staged = stage(destination)
try:
    staged.write(report_bytes)
    staged.replace_destination()
except Exception:
    staged.discard()
    raise

# With that protocol inside the publisher, each caller needs one operation.
publish(destination, report_bytes)
```

For this contract, exercise a successful replacement and a write that fails partway through. Inspect the destination and staging directory. On failure, the previous report must remain intact, no temporary file may leak, and the caller must learn that the write failed. An assertion about the order of private helper calls alone would miss these guarantees.

## Check coverage before proposing removals

Map each existing test to the behavior it protects. Run the new interface tests alongside the relevant old tests. Check that a regression such as truncating the previous report would fail a test. Keep focused tests for distinct guarantees, including adapter contracts and edge cases the interface tests cannot reach. Only propose a redundant test for removal after demonstrating equivalent coverage and checking for remaining users. Follow the approval steps in the main rule.
