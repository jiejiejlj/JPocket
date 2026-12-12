---
name: rule-encode-lessons-in-structure
description: "Apply when a correction recurs in conversation or review, or you are about to repeat an instruction in a prompt or doc. Where possible, replace the reminder with a test, lint rule, or automated check."
---

# Encode Lessons in Structure

When the same instruction or correction comes up a second time, the text is not working. Turn the lesson into something that enforces itself, so it holds without anyone having to remember it:

- a lint rule or a test that fails on the mistake
- a metadata flag or a type that makes the wrong choice impossible to express
- a runtime check that stops with a clear message
- a script or command that does the step correctly every time

Put the check where the mistake happens (editor, test run, CI, or the script itself), and make its error message say what to do instead.

If the lesson needs judgment and cannot be encoded, make the instruction more prominent and add an example of the failure mode.

**Corollary:** If the fix is structural, use only the structural fix: once it exists, delete the instruction it replaces. The instruction was the symptom.

The sign that you skipped this: the same correction shows up again in a review, a prompt, or a doc.
