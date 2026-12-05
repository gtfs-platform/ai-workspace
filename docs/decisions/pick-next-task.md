# Picking the next Task

Decided in gtfs-platform/ai-workspace#13, 2026-12-05.

The next Task is chosen by a script (`.claude/skills/next/next_task.py`), not by the model, so the same state of the project gives the same Task, and a dispatcher can later call it without a person.

## Priority

A single-select field `Priority` on the project, options P0 (before anything else), P1 (high), P2 (normal, the default), P3 (low), P4 (when nothing else is left). The script reads the options in their order on the field, so levels can be renamed or added there.

Levels, not a full order. The sequence inside a level comes from "blocked by" links, which already say what cannot start before what; ties go to the older issue. Five levels are what it took to keep the order of the backend rebuild (gtfs-platform/backend#14).

Rejected:

- **A number** (a full order): it would copy a written order exactly, but every new Task needs a number placed among dozens of others, and a project board cannot group by a number.
- **The project's manual order** (dragging rows): the API can read it, but it is invisible in any sorted view and easy to change by accident.

## What can be taken

A Task or Bug in status Ready, without `needs-decision`, without an open "blocked by" issue in any repository, and without open sub-issues. A closed blocker counts as resolved however it was closed. In progress and In review mean taken.

## Claim

Under an exclusive file lock on the machine (`~/.local/state/gtfs-platform/next-task.lock`) the script reads the project, picks, and sets Status to In progress before it lets go. A second session reads the project only after the first claim. Every session runs in the same WSL, so one lock covers them all.

Rejected:

- **Claiming with a comment** and checking whose came first: it also works across machines, but leaves a comment per claim. It is the way to go once a dispatcher or a session runs somewhere else.
- **Claiming by pushing the task branch**, which GitHub refuses to create twice: atomic, but it pushes before the plan is approved, and research Tasks have no branch.
- **Assignee as "taken"**: the agent acts under the user's account (gtfs-platform/ai-workspace#8), so it cannot tell sessions apart.

## Where to work

A worktree when another Task of the same repository is In progress or In review, since a session may be using its main checkout; otherwise the main checkout. Decided under the same lock, so two sessions starting in one repository at once never both get the main checkout.

Rejected: **always a worktree**. It is simpler, but the rules keep the main checkout as the default, and it is the one open in the IDE.
