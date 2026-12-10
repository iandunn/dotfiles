<!-- `claude/hooks/inject-keyword-rules.py` adds this file to the context when a prompt is only "handoff" or "handoff session", or only "pickup" and the path of a file in a `_notes/handoffs/` folder. -->

## Session Handoff
This prompt asked for a session handoff or pickup. Invoke the `session-handoff` skill now and follow all of its steps. This is not Relay's `/relay-eng:pickup` or `/relay-eng:qa-handoff`, so don't load any Relay skill or command for it.

If your previous reply asked a question that a bare "handoff" could be answering, like "ship it or write the QA handoff?", ask Ian whether he meant a session handoff before doing anything.
