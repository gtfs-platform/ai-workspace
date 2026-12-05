---
name: land
description: Finish a Task's pull request in gtfs-platform without the user - bring the branch up to date with its base, resolve conflicts and record them in the pull request's Conflicts section, wait for the pipeline on the updated branch, merge as the rules say, clean up the branch and worktree, and move the Task to Done. Use when a Task's pull request is ready to merge, when the user says "land", "merge it", "finish the PR", or when a pull request is behind its base or in conflict ("backend#42 is behind").
argument-hint: "[repo#pr]"
---

# Land

Takes a Task's pull request from open to merged and cleaned up. The script reads the state and does what has one right answer: waiting, merging, cleaning up. You do what needs judgement: the rebase, the conflicts and their record. Why it works this way is in `docs/decisions/land-pull-requests.md`.

## Run

From the workspace root (`gtfs-platform/`):

```bash
python3 .claude/skills/land/land.py [<repo>#<pr>] [--verified] [--dry-run]
```

No argument: the pull request of the branch checked out in the current directory. It prints the pull request, its base, the Task it closes and where the branch is checked out, then one result:

- **0, merged**: it waited for the required checks on the current head, merged with the method the rules give (`--match-head-commit`, so nothing lands that the checks did not see), removed the worktree or switched the main checkout back to the base, deleted the local branch, pruned, and moved the Task to Done. Report it and stop. Run on a pull request that is already merged, it only cleans up.
- **4, behind or in conflict**: rebase (below), then run it again. It lists what was merged into the base since the branch left it.
- **5, checks failed** on the current head: if they passed before the rebase, it is a silent conflict. Resolve and record it like any other (below). Otherwise fix it as part of the Task.
- **6, verify locally**: the repository has no pipeline. Check the rebased branch yourself (build, tests, or a read of what changed against the new base), then run it again with `--verified`.
- **3, not for this skill**: it says why (closed, a draft, a long-lived head that is behind, a local branch with commits not pushed). Tell the user.

Five rounds at most. If the base moves every time, stop and tell the user which pull requests keep landing first.

## Rebase

Where the script says the branch is checked out. If it is checked out nowhere, `git worktree add .claude/worktrees/<branch> <branch>` in the repository.

```bash
git fetch origin
git rebase origin/<base>
```

For each conflict:

1. Find what it clashed with: `git log --oneline <branch>..origin/<base> -- <file>` lists what landed on the base since the branch left it (during a rebase, `<branch>` still points to the old tip). Squashed commits end with `(#<pr>)`.
2. Look for earlier records: `git log origin/<base> --grep='^## Conflicts' --format='%h %s' -- <file>`, and read their Conflicts sections. If the repository's `CLAUDE.md` has a rule for this kind of conflict, apply it.
3. Stop for a decision (below) if both sides change behaviour in contradicting ways, or the conflict touches what the app's user sees or a contract between repositories.
4. Resolve it so both changes still do what they meant. Usually that is yours on top of theirs: renumber your Flyway migration after theirs; regenerate jOOQ or the API client from the merged sources instead of editing generated files.
5. Record it (below).

Then run the repository's checks as its `CLAUDE.md` says, and `git push --force-with-lease`. The rebase signs the commits again.

## Record

Every resolved conflict goes into the pull request description, in a `## Conflicts` section before `## Noticed`. The description becomes the squashed commit's message, so the next session finds it with `git log --grep`.

```markdown
## Conflicts

- `db/migration/V7__stops.sql` with #41 (backend#18): both added V7. Kept theirs as V7 and renamed ours to V8, because theirs is on `develop` already.
- Silent, `DeparturesTest` after rebasing onto #43: it renamed `Stop.code` to `Stop.publicCode`. Our test now uses the new name.
```

Change only that section: `gh pr view <pr> --json body --jq .body`, edit, `gh pr edit <pr> --body-file <file>`.

If an earlier record covers the same files or the same kind of conflict and no rule exists yet, resolve this one too, and create a Task (the `task` skill) in the repository whose `CLAUDE.md` or skill should carry the rule, linking both records. Put it in Noticed.

## Stop for a decision

`git rebase --abort`, push nothing. Comment on the Task: what clashed, with which pull request, and the options with their trade-offs. Add `needs-decision` (`gh issue edit <n> --repo gtfs-platform/<repo> --add-label needs-decision`), move it to Backlog (`python3 .claude/skills/next/next_task.py --backlog <repo>#<n>`), leave the pull request open, and tell the user.
