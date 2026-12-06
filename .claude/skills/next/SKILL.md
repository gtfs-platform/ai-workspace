---
name: next
description: Pick the next Task of gtfs-platform and start on it - chosen by a script from the project's Ready Tasks by priority and claimed so that parallel sessions never get the same one - then read it, prepare the branch or worktree and post the plan. Use when the user says "next", "continue", "what's next", "take the next Task", asks for the next Task in one repository ("next in backend"), or names a Task to start ("start backend#9").
argument-hint: "[repo | repo#n]"
---

# Next

Picks the next Task and starts on it as if the user had named it. The script chooses, not you: do not pick another Task because it looks better. If you think the order is wrong, say so to the user after the plan.

## Pick

From the workspace root (`gtfs-platform/`):

```bash
python3 .claude/skills/next/next_task.py [<repo> | <repo>#<n>]
```

- No argument: the next Task on the whole platform. `<repo>`: the next one in that repository. `<repo>#<n>`: that Task, if it can be taken.
- On success it prints the Task (`<repo>#<n>`, title, link), its priority, and where to work: `main checkout` or `worktree`. The Task is now In progress and it is yours.
- When nothing can be taken it prints why and what waits for the user, and exits with 3. Show that to the user and stop.
- `--dry-run` prints the queue in order and claims nothing. Use it when the user only asks what is next.

The script takes a Task or Bug in status Ready, without `needs-decision`, without an open "blocked by" issue and without open sub-issues, by `Priority` (P0 first, then the older issue). The reasons are in `docs/decisions/pick-next-task.md`.

## Start

Right after the claim, name the session `<repo>#<n> <short title>` (`backend#20 domain-reviewer agent`), so the user finds it in the sidebar by the same number as on the project. In the Desktop app that is the `set_session_title` tool with the session `self`, loaded with ToolSearch when it is deferred. A session that has no such tool, such as one in a terminal, skips this.

1. Read the Task with its comments, its parent Feature if it has one, and the issues it names. Read the repository's `CLAUDE.md` and `README.md`.
2. Clean up the repository's worktrees first (Branches and Worktrees in `CLAUDE.md`).
3. Prepare the place. The branch is named after the Task in kebab-case; the base is `origin/develop`, or `origin/main` where there is no `develop`; `git fetch` first.
   - `main checkout`: if it has no uncommitted changes and nothing unpushed, `git switch -c <task> origin/<base>` there. Otherwise use a worktree and say why.
   - `worktree`: `git worktree add .claude/worktrees/<task> -b <task> origin/<base>`, and work in it.
   - A design or research Task gets no branch.
4. Write the plan and post it as a comment on the Task (How the Agent Works in `CLAUDE.md`). Tell the user it is there and wait for approval.
   - A research Task: the plan names the questions, the options known so far and what will be measured. Once it is approved, hand the Task, the plan and a scratch directory to the `researcher` agent, and post what it returns on the Task.
   - A Task in `backend` or `mobile`, unless it is about tooling only (build, CI, agent config): before telling the user, hand the Task and a scratch directory to the `domain-reviewer` agent, post its review word for word under the plan, and answer each finding there (the plan changed, or why not). Its pull request gets the same review before it is landed.

## Giving it back

If the user does not want this Task now, or it cannot be done yet:

```bash
python3 .claude/skills/next/next_task.py --release <repo>#<n>
```

It goes back to Ready. When something found along the way blocks it, create that issue and mark the Task blocked by it first (the `task` skill), then release it: the script will not pick it until the blocker is closed.

## Finishing it

A Task that changes code is finished by the `land` skill: it merges the pull request and moves the Task to Done (`next_task.py --done <repo>#<n>`). A Task that waits for the user's decision goes to Backlog with `next_task.py --backlog <repo>#<n>`, after the comment and the `needs-decision` label.
