---
name: chat-sharpen-task
description: "挖掘任务的深度，而不是扩大范围，然后重新编写这段 Prompt。"
disable-model-invocation: true
---

I want a deeper version of this task, not a bigger one. Before rewriting it, do four things:

1. Say what a top professional in this field would do here that I'm not asking for.
2. Name the rawest material they would start from instead of what has already been digested for me.
3. Name the specific methods and tools they would use.
4. Say what, other than you or me, would show the result is right.

Then rewrite my prompt to ask for exactly that.

Have the rewritten prompt ask the agent to prototype any choice an experiment can settle and recommend an option based on what it observed. Leave product or preference choices that no experiment can settle for me to make.

Return the four observations and the rewritten prompt. Stop there. Do not execute the rewritten task or run the experiments it proposes unless the user explicitly asks you to.
