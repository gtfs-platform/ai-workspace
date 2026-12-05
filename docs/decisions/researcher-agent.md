# The researcher agent

Decided in gtfs-platform/backend#21, 2026-12-05.

Research Tasks (a decision with its reasons, no pull request) are researched by one agent, `.claude/agents/researcher.md`, so every result has the same shape and the user can read and trust them the same way.

## Where it lives

In `ai-workspace`, not in a code repository. Research Tasks exist in `backend`, their decisions often land in `docs`, and `mobile` and `infra` have their own; a tool used by several repositories belongs here.

Rejected: **`backend/.claude/agents/`**, where the Task was filed. It would serve one repository of the several that have research Tasks.

## An agent, not a skill

- Its tools are limited in its definition, so "changes no code" holds by construction.
- It runs on a fixed model, whatever the session runs on.
- It starts with fresh context, so the result is not anchored on the hypothesis of the session that took the Task.

Rejected: **a skill** the session follows. The user could watch the work and the session could ask on the way, but nothing would stop it from editing, and it would inherit the session's model and assumptions. What it would have asked on the way goes into the result instead, under "Not verified" and "The user's decision".

## Model

`opus`, pinned. A research result becomes a decision that later Tasks rely on, and the agent runs a handful of times per release, so the cost of the strongest model is small next to the cost of a wrong decision.

Rejected:

- **`sonnet`**: good enough for searching, weaker at weighing options against each other.
- **`inherit`**: the result would depend on the session it was started from.

## Tools

`Read`, `Grep`, `Glob`, `Bash`, `WebSearch`, `WebFetch`: the code and the issues (`gh`, `git show`), the feeds (`curl`, `unzip`), the sources' own pages for licences and publishing policy, and running a build or the application when a number decides. No `Edit`, `Write` or `NotebookEdit`.

`Bash` can still write; the agent's text forbids it. Limiting `Bash` to read-only commands would also take away the measurements.

## It posts nothing

The agent returns its result as a comment; the session that took the Task posts it on the Task. The session holds the Task, and the agent has no side effects on GitHub.

Rejected: **the agent posts the comment itself**. One step fewer, but the agent would need to write to GitHub, and a result that went wrong would be public before anyone saw it.

## When it runs

A research Task's plan names the questions, the options known so far and what will be measured. Once the plan is approved, the session hands the Task to `researcher` and posts what it returns.

## Trial

Tried on gtfs-platform/backend#17 before it was merged; the result is on that issue. The trial added to the result a Findings section per "Done when" criterion and a Noticed section, and to the instructions: the plan may come with the input, a measurement on the same input may be cited instead of repeated, archived copies of pages may be read, and what counts as a contract with `infra`. Details in gtfs-platform/backend#21.
