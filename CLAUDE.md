# CLAUDE.md

Platform-wide rules for AI agents working on `gtfs-platform`: public transit timetables built on GTFS (static schedules) and GTFS-RT (realtime updates). The platform is city-agnostic and starts with Łódź.

These rules apply in every repository of the organization. A repository's own `CLAUDE.md` says how that repository is built, tested and structured; where the two disagree about something that concerns that repository only, its own file wins.

---

## Repositories

Locally the organization is a plain directory with every repository cloned side by side.

- `docs/` — the domain and the product: what is built and why.
- `backend/` — the backend: the `gtfs-api` application, a Java and Spring Boot API serving stops, routes and departures from GTFS and GTFS-RT.
- `mobile/` — the Android app in Kotlin, consuming the backend API.
- `infra/` — VPS setup and deployment.
- `gitlab-profile/` — the organization's public profile: the `.github` repository, its README in `profile/README.md`.
- `ai-workspace/` — this repository: the platform-wide agent rules and Claude Code config.

---

## What Belongs Where

- What is built and why belongs in `docs`: the product in `product.md`, each feature as a Feature issue (see Issues).
- How it is done (code, technical docs, build and test conventions) belongs in the code repository, together with its own `CLAUDE.md`.
- How agents work across the platform belongs here. A rule that concerns one repository only does not.
- Decisions that span repositories are recorded in `docs/decisions/`, one file each.

---

## Language

Everything written into a repository is in English: code, docs, file names, commit messages, issues, pull requests. The user may write in Polish; what goes into a repository stays in English.

---

## Issues

Work is tracked in GitHub issues of the organization's three issue types, all on one organization project, [`gtfs-platform`](https://github.com/orgs/gtfs-platform/projects/1).

- **Feature** — an issue in `docs`: what the user can do and why, and the "done when" criteria the user can observe. Never how it is built.
- **Task** — an issue in a code repository: how one piece of work is done there. A sub-issue of the Feature it delivers, or standalone for technical work no user sees. One Task is one branch and one pull request, which closes it (`Closes #<n>`).
- **Bug** — an issue in the repository where the bug is: what happens and what should happen instead.
- Every issue is on the project, with one status: Backlog (needs a decision or a breakdown), Ready, In progress, In review, Done.
- The agent drafts the issues; the user approves each draft before it is created. A Feature is split into Tasks by proposing them in a comment on the Feature and creating them as its sub-issues once the user approves.

---

## Agent Constraints

- Read and search every repository freely; run builds, tests and other CLI commands to verify work.
- Read-only git commands (`status`, `diff`, `log`) are fine. Create branches, commit, push and open pull requests only when the user asks.
- A pull request goes into `develop` where the repository has one, otherwise into `main` (`docs`, `.github` and `ai-workspace` have only `main`).
- Merge your own pull request yourself once its pipeline is green; in a repository without a pipeline, once the change is verified locally (build, tests, or a read-through of what changed).
- Never push to `develop` or `main` directly: they change only through merged pull requests.
- History is rewritten only on your own task branch: rebasing it and pushing with `--force-with-lease` is fine.
- Never skip git hooks or commit signing (`--no-verify`, `--no-gpg-sign`), and never add AI attribution to commits or pull requests.
- Commit messages follow `<branch> | <scope>: <summary>` (`departures | app: add endpoint for departures per stop`); the scope names the part touched (`app`, `build`, `test`, `ci`, `docs`, `claude`).

---

## Branches and Worktrees

- One task is one branch, named after the task in kebab-case (`real-time-parser`, `departures`) — never after a worktree, a session or a generated name.
- The default is a single session in a repository's main checkout. Tasks worked on in parallel in the same repository each get their own git worktree under that repository's `.claude/worktrees/` (git-ignored), named after the task.
- Create the worktree with git, so the branch carries the task name: `git worktree add .claude/worktrees/<task> -b <task> origin/develop` (the base is the branch pull requests go into: `origin/main` where there is no `develop`). A session started with `claude --worktree <name>` gets a branch called `worktree-<name>`: rename it to the task name before the first push.
- When the task's pull request is merged, remove the worktree and the local branch (`git worktree remove`, `git branch -d`) and prune remote-tracking branches (`git fetch --prune`).
- Before starting a task, run `git worktree list` in the repository and remove the worktrees whose branch is already merged. A worktree with uncommitted or unpushed work is never removed: report it to the user.

---

## Working Across Repositories

- Read a repository's `CLAUDE.md` and `README.md` before changing anything in it, and match the style of what is already there.
- A task that touches several repositories is delivered as one pull request per repository, on branches of the same name; each description links the others.
- A change to a contract between repositories (the backend API consumed by `mobile`, what `infra` deploys) is the user's decision: ask before implementing it.

---

## Claude Code Config

- `.claude/` in this repository holds config shared by the whole platform: `skills/`, `agents/`, `commands/`, `hooks/` and `settings.json`.
- Create a skill on your own, without asking, when the same multi-step procedure comes up a second time or a missing tool keeps costing time.
- Decide where a skill lives by who uses it: one repository only — that repository's `.claude/`; several repositories, or the way of working itself — here.
- Write skills for this platform: concrete, not generic.
- A new skill reaches git like any other change: on a task branch, named in the pull request description.
- Never commit what is local to one machine: `.claude/worktrees/` and `.claude/settings.local.json`.
