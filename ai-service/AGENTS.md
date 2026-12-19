# AI service rules (see root AGENTS.md first)
Root owner controls apply first. This guide grants no permission to read, edit, run tests or delegate.
- One file per module in `app/tools/`; register tools with `register(Tool(...))`; set `writes_data=True` for any write.
- Prompts live in `app/prompts/` as files. After any prompt or tool change, add or update a case in `evals/cases.yaml`.
- Never log tokens or PII.
