---
name: mgr-record-design-decisions
description: "Apply when choosing or revisiting an architectural boundary, lasting constraint or costly technology commitment, or when asked to consult or manage design decision records (ADRs). Check related decisions and preserve the reasons for accepted choices."
---

# Record Design Decisions

Skip routine implementation of a settled choice. Before recommending a change, search existing decisions and design notes by topic. Read current matches first. Follow historical links only for needed context. Surface conflicting commitments and check which assumptions still hold.

If evidence already at hand conflicts with a recorded decision, flag the discrepancy. Never infer intent from code alone. A proposal, silence or a changed implementation does not establish acceptance or reversal.

## Check permission

Respect read-only tasks, file limits and opt-outs. Record accepted choices under an applicable project instruction or a direct request. A one-time edit grants no ongoing permission. Existing records convey no authorization.

For ongoing upkeep, retain a genuine trade-off when reversal would be costly and the reason is easy to miss. Also retain settled choices likely to be repeatedly reopened without their rationale.

At the first such decision needing permission, offer ongoing upkeep, this record only, or neither. Skip the offer for read-only work, explicit one-offs, opt-outs or unchanged decisions. Use [project setup](references/project-instructions.md) for the offer and for changes to ongoing permission. Change project instructions only with explicit consent.

## Preserve the rationale

Avoid duplicating an existing decision. Reuse the project's location, language and format. Otherwise start `docs/adr/0001-short-title.md` with the first accepted decision and increment the highest number thereafter.

Capture context, choice and supported reasons briefly. Ask about material gaps. Include rejected options or conditions for reconsideration when known and useful.

When an accepted choice replaces another, preserve the original rationale. Mark the old record as superseded and link both ways. Check links, which decision is current and the scope of the diff.
