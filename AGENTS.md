# Agent instructions

Read `SPEC.md` in this directory first. It is the single source of truth for the project goal, hard rules, tech stack, repository layout, phases and current status.

Key reminders:
- Access control is enforced in server code, never by a prompt; the team comes from the API key.
- Restricted and missing documents must produce the same generic "not found" reply.
- Never commit secrets, raw API keys, or the answer key (`instructions/` is git-ignored on purpose).
- Update the phase status and decisions log in `SPEC.md` when you finish work.
