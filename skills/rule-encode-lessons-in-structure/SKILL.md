---
name: rule-encode-lessons-in-structure
description: "Apply when a correction recurs in conversation or review, or you are about to repeat an instruction in a prompt or doc. Where possible, replace the reminder with a test, lint rule, or automated check."
---

# Encode Lessons in Structure

Prevent recurring mistakes at the point where they happen.

If automation would exceed the requested scope, suggest it and keep the change within the user's request.

Extend an existing check when possible. Otherwise, choose the simplest reliable fix. A type can rule out an invalid state, a script can automate a missed step, and a test or lint rule can catch a regression. Make failures explain how to fix the mistake.

If the decision requires judgment, clarify the existing guidance with one example of the mistake and its correction.

**Verify automated fixes** with two cases. The fix should prevent or catch the original mistake and let a valid case pass.

After both checks pass, remove only the reminders the fix fully replaces. Keep explanations, exceptions, and instructions people still need.
