# Landing pull requests

Decided in gtfs-platform/ai-workspace#17, 2026-12-05.

Several sessions work in parallel, and `backend` and `mobile` require a green check on a branch that is up to date with its base. So every merged pull request puts the others in that repository behind. The `land` skill (`.claude/skills/land/`) brings such a pull request up to date, merges it and cleans up, without the user.

## A script and the model

The script `land.py` does what has one right answer: whether the pull request is behind, which checks the base requires, waiting for them on the current head, the merge method, `--match-head-commit`, the cleanup and moving the Task to Done. Each result is an exit code that tells the model what to do next. The model does the rebase, resolves conflicts, writes them down, and judges whether a conflict is the user's decision. This is the same split as in `next` (`pick-next-task.md`).

Behind is measured with GitHub's compare API in every repository, whether GitHub enforces "up to date" there or not. So `docs` and `ai-workspace`, which have no pipeline, are also merged only once they are up to date and verified locally.

## How the branch catches up: rebase

The task branch is rebased onto its base and pushed with `--force-with-lease`. This is the existing rule for task branches, and their commits stay shaped for review. `commit.gpgsign` is on, so the rebase signs the commits again and they pass `required_signatures`.

Rejected:

- **Merging the base into the branch.** A conflict is resolved once instead of once per commit, and nothing is force-pushed. But it puts merge commits into the branch and needs an exception to "rebase your own task branch". Its real advantage, keeping what clashed visible, is covered by the Conflicts section.
- **`gh pr update-branch`.** It runs no local checks before the push, cannot resolve a conflict, and would be a second path to maintain.

## Where conflicts are recorded: the pull request description

Every resolved conflict goes into a `## Conflicts` section of the description. The description becomes the squashed commit's message (`squash-task-branches.md` in `docs`), so `git log origin/<base> --grep='^## Conflicts' -- <file>` finds earlier records by file, without network access. A conflict met for the second time without a rule becomes a Task to add one to the repository's `CLAUDE.md` or a skill. The current pull request still lands.

Rejected:

- **A conflicts log file in the repository.** Parallel pull requests would conflict on the log itself.
- **Comments on the Task.** They are not in git and cannot be searched by file.

## Autonomy

Landing your own pull request needs no separate word from the user: this covers the push of the rebased branch and a fix commit for checks that fail only after the rebase. The user approved it in the plan on #17. Merging your own green pull request was already the agent's call, and landing is the same work done on an up-to-date branch.

## Not now: GitHub merge queue

A merge queue tests each pull request together with those ahead of it and merges them in order, so a clean pull request that is behind needs no rebase at all. It is free for these public repositories. It was not chosen now:

- every CI would also have to run on `merge_group`, and the rulesets would change;
- it does nothing for textual conflicts, nor for `docs` and `ai-workspace` without a pipeline, so the skill is needed anyway;
- whether a queued squash keeps `PR_TITLE`/`PR_BODY` as the message is unverified.

It is tried in gtfs-platform/backend#43 (P3), then gtfs-platform/mobile#25.

## Not verified

- A real rebase with a conflict, and a pull request in `backend` or `mobile` that falls behind while its checks run. The first such pull request is the first real run.
