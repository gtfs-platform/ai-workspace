---
name: task
description: Create Task and Bug issues in gtfs-platform code repositories (backend, mobile, infra, ai-workspace) - as sub-issues of a Feature, standalone, or blocked by other issues - and put them on the gtfs-platform project. Use when splitting a Feature into Tasks, when work is found along the way (a blocker, a bug, something worth improving), or when the user asks for a Task or Bug.
---

# Task

A Task is an issue in a code repository: the problem to solve and when it is done, never the solution. A Bug is what happens and what should happen instead. The rules are in the Issues section of `ai-workspace/CLAUDE.md`.

## When

- **Splitting a Feature**: propose the Tasks in a comment on the Feature first (one line of problem and one of "done when" each, plus what they depend on), and create them once the user approves.
- **Work found along the way**: create it yourself, without asking. It goes under the current Feature when it serves it, and stands alone when it does not. If it blocks your current Task, mark your Task blocked by it.
- **The user asks** for a Task or Bug: draft, show, create once approved.

## Writing it

```markdown
## Problem

<what is wrong or missing, seen from where it hurts; no solution>

## Done when

- <checkable outcome>

## Context

- Feature: <title> (gtfs-platform/docs#<n>), if any.
- <files, endpoints, issues it builds on; what exists today>
- <anything the user decides: an API change between repositories, what the app's user sees, money>
```

- One problem per Task, small enough for one pull request. A design or research Task says so in Context: it ends with its result in the issue, without a pull request.
- Write Context for a session that starts with nothing but this issue: where the code is, what exists, what it builds on. Read the code before writing it.
- A Task that changes the API between repositories says in Context that the user approves the request and response in the plan comment before it is implemented.
- Refer to issues in other repositories as `gtfs-platform/<repo>#<n>`.

## Creating it

From the workspace root (`gtfs-platform/`):

```bash
python3 .claude/skills/task/create_task.py <repo> "<title>" \
    [--parent docs#6] [--blocked-by backend#3 ...] \
    [--status Ready|Backlog] [--priority P0..P4] [--label needs-decision] [--type Bug] <<'EOF'
<body>
EOF
```

The script creates the issue with its type, makes it a sub-issue of `--parent`, adds each "blocked by", puts it on the project with the status (Ready by default) and the priority (P2 by default), and prints `<repo>#<n>`. `--dry-run` prints what it would do.

- Create the issues others depend on first; the script needs the blockers to exist.
- Status: Ready when it can be worked on once its blockers are done; Backlog with `--label needs-decision` when it waits for the user's decision, plus a comment saying what is to be decided.
- Priority: P2 unless something argues otherwise. Compare with the Tasks the new one relates to: work that blocks a P1 Task is at least P1; something worth doing some day is P3 or P4. The `next` skill takes Ready Tasks in this order.
- A Task that only relates to another gets a `#<n>` mention in Context, not a link.
- Report the created issues to the user with their links. When splitting a Feature, also answer the proposal comment on the Feature with the list of created Tasks.
