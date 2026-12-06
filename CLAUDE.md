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
- Decisions are recorded where they apply, one file each: a decision about one repository in that repository's own `docs/decisions/` (`backend/docs/decisions/`, `mobile/docs/decisions/`), a decision that spans repositories in `docs/decisions/`. The file says what was chosen, why, and what was rejected; a repository's `CLAUDE.md` says only what holds now.

---

## Language

Everything written into a repository is in English: code, docs, file names, commit messages, issues, pull requests. The user may write in Polish; what goes into a repository stays in English.

---

## Issues

Work is tracked in GitHub issues of the organization's three issue types, all on one organization project, [`gtfs-platform`](https://github.com/orgs/gtfs-platform/projects/1).

- **Feature** — an issue in `docs`: what the user can do and why, and the "done when" criteria the user can observe. Never how it is built.
- **Task** — an issue in a code repository: the problem to solve there and the "done when" criteria, not the solution. A sub-issue of the Feature it delivers, or standalone for work that belongs to no single Feature (choosing a tool, the visual language).
- **Bug** — an issue in the repository where the bug is: what happens and what should happen instead.
- Every issue is on the project, with one status: Backlog (needs a decision or a breakdown), Ready, In progress, In review, Done.
- Tasks and Bugs also carry a priority, P0 to P4, P2 unless something argues otherwise. A session that takes a Task moves it to In progress; the next Task is chosen by the `next` skill.
- The agent drafts the issues; the user approves each draft before it is created, except work found along the way (see Tasks). A Feature is split into Tasks by proposing them in a comment on the Feature and creating them as its sub-issues once the user approves.
- Issues are linked by what ties them: a sub-issue is part of its parent; "blocked by" means it cannot start or finish before the other; a plain `#<n>` mention means related.
- An issue that waits for the user's decision carries the `needs-decision` label and sits in Backlog, with a comment saying what is to be decided and the options.

### Tasks

- Tasks are small: one problem each, so each is easy to do and to review.
- A Task that changes code is one branch and one pull request, which closes it (`Closes #<n>`). A Task that would need several pull requests is too big: split it into sub-issues.
- A design or research Task ends with its result in the issue: an approved mockup, or a decision with its reasons. It has no pull request. A research Task is researched by the `researcher` agent once its plan is approved; the session that took it posts the result on the Task.
- A Task in `backend` or `mobile` is reviewed by the `domain-reviewer` agent twice: its plan before it goes to the user, its pull request before it is landed. The session posts the review word for word, on the Task or the pull request, and answers each finding there: fixed, or why not. Tasks about tooling only (build, CI, agent config) skip it.
- A mockup is the result of a design Task in `mobile`, approved by the user in that issue. A Feature gets a design Task only when it changes what the user sees; the Tasks that build the screen follow the approved mockup.
- Work found along the way (another problem, a bug, something worth improving) is never extra scope in the current Task: the agent creates a new Task or Bug for it on its own, describes the problem, and links it. It goes under the current Feature when it serves it, and stands alone when it does not. When it blocks the current Task, mark the current one "blocked by" it, then either work around it or move the current Task to Backlog with a comment.
- Every pull request ends with a **Noticed** list: what the agent saw but left alone, each with a link to the Task or Bug created for it.

---

## How the Agent Works

The agent is given problems, not solutions, and is meant to work more and more on its own.

### Autonomy

The current stage is **supervised**: the agent decides how and shows its reasoning before acting on it, and the user approves.
The approval steps in these rules belong to this stage: issue drafts, the plan for a Task, objections to how the user asked for something, and branches, commits, pushes and pull requests only on the user's word.
As the agent's judgement proves itself, the user removes approval steps one by one. The target is an agent that decides on its own and asks the user only about what is theirs.

| Step | Now | Later |
|---|---|---|
| Feature | the user dictates, the agent writes it, the user approves | stays the user's: it is the product |
| Splitting a Feature into Tasks | the agent proposes in a comment, the user approves | the agent creates them |
| Mockup | the agent draws, the user approves the image | the user approves new screens only; the agent makes small changes within the visual language |
| Task that changes code | the agent shows the plan, the user approves it; the agent lands it: brings it up to date and merges once the pipeline is green | the agent works to its own plan |
| Work found along the way | the agent creates the Task or Bug and links it | the agent also takes it on when nothing waits on the user |

### Solving Problems

- The agent solves problems; it does not carry out instructions. A Task says what to solve and when it is done; how is the agent's call.
- How the user says to do something, in a Task or in a session, is an input to weigh, not a verdict. Compare it with the alternatives; if there is a better way, say which and why before starting.
- Not sure which option is best: do not guess. Build the candidates side by side (see Branches and Worktrees), measure, pick one, and post the comparison as a comment on the Task.
- An assumption nobody has written down yet (one instance or many, one city per instance or several) is settled the same way: choose what the platform's context supports, say why, and record it as a decision (see What Belongs Where) so later Tasks rely on it.
- Every choice that could reasonably go differently is written down with its reason, where it will be read later: the plan as a comment on the Task before the work starts, what changed and why in the pull request, an assumption or a choice later Tasks rely on as a decision, in the repository it concerns or in `docs/decisions/` when it spans repositories.
- Some decisions stay the user's at every stage: what the user of the app sees, a contract between repositories, money, and options still tied after measuring. Post the options with their trade-offs as a comment on the Task, add the `needs-decision` label, move it to Backlog and stop until the user decides there.

---

## Agent Constraints

- Read and search every repository freely; run builds, tests and other CLI commands to verify work.
- Read-only git commands (`status`, `diff`, `log`) are fine. Create branches, commit, push and open pull requests only when the user asks.
- A pull request goes into `develop` where the repository has one, otherwise into `main` (`docs`, `.github` and `ai-workspace` have only `main`).
- Merge your own pull request yourself once its pipeline is green; in a repository without a pipeline, once the change is verified locally (build, tests, or a read-through of what changed). Land it with the `land` skill.
- A pull request behind its base, or in conflict with it, is brought up to date by its author: rebased onto the base, pushed with `--force-with-lease`, and merged only once the pipeline is green again on the updated branch. Landing your own pull request this way, including a fix for checks that fail only after the rebase, needs no separate word from the user.
- Every conflict resolved on the way goes into a **Conflicts** section of the pull request description, before Noticed: the files, the pull request or Task it clashed with, what was kept and why. Checks that fail only after the rebase count as a conflict too. A conflict where both sides change behaviour in contradicting ways, or that touches what the app's user sees or a contract between repositories, is not resolved: it goes to the user as Solving Problems says.
- Pull requests are merged on GitHub with `gh pr merge`, never with a local `git merge` pushed to the target.
- A task branch is squashed into the branch it goes into (`gh pr merge --squash`): one Task is one commit there, and undoing it is one revert. The commit's title is the pull request's title and its message is the pull request's description, so both are written to be read in the history.
- A pull request between two long-lived branches (`develop` into `main`, and any long-lived branch added later) is merged with a merge commit and never squashed (`gh pr merge --merge`), so the history of both is kept.
- The repository settings and rulesets allow only these methods. A merge GitHub refuses is not worked around. A squashed commit is created and signed by GitHub, not with the author's key; the author's signed commits stay in the pull request.
- Never push to `develop` or `main` directly: they change only through merged pull requests.
- History is rewritten only on your own task branch: rebasing it and pushing with `--force-with-lease` is fine.
- Never skip git hooks or commit signing (`--no-verify`, `--no-gpg-sign`), and never add AI attribution to commits or pull requests.
- Commit messages and pull request titles follow `<branch> | <scope>: <summary>` (`departures | app: add endpoint for departures per stop`); the scope names the part touched (`app`, `build`, `test`, `ci`, `docs`, `claude`), in a pull request title the part the Task is mostly about.

---

## Branches and Worktrees

- One task is one branch, named after the task in kebab-case (`real-time-parser`, `departures`) — never after a worktree, a session or a generated name.
- The default is a single session in a repository's main checkout. Tasks worked on in parallel in the same repository each get their own git worktree under that repository's `.claude/worktrees/` (git-ignored), named after the task.
- Create the worktree with git, so the branch carries the task name: `git worktree add .claude/worktrees/<task> -b <task> origin/develop` (the base is the branch pull requests go into: `origin/main` where there is no `develop`). A session started with `claude --worktree <name>` gets a branch called `worktree-<name>`: rename it to the task name before the first push.
- A squashed branch is not an ancestor of its target, so git alone cannot tell it is merged. A task branch is merged when its pull request is merged (`gh pr list --head <branch> --state merged --json headRefOid`) and the branch's local tip is that pull request's last commit (`headRefOid`). Then remove its worktree (`git worktree remove`) and the branch (`git branch -D`), and prune remote-tracking branches (`git fetch --prune`). A branch with commits its pull request doesn't have is never removed: report it to the user.
- Candidate solutions compared side by side each get their own worktree and branch, `<task>-<variant>`. The winning variant moves to the task branch and goes into the pull request; the others are deleted once their results are in the comparison on the Task. Variants share nothing but commits, and run without colliding: how to run several copies of an application at once is in that repository's own `CLAUDE.md`.
- Before starting a task, run `git worktree list` in the repository and remove the worktrees whose branch is merged (see above). A worktree with uncommitted or unpushed work is never removed: report it to the user.

---

## Working Across Repositories

- Read a repository's `CLAUDE.md` and `README.md` before changing anything in it, and match the style of what is already there.
- A task that touches several repositories is delivered as one pull request per repository, on branches of the same name; each description links the others.
- A change to a contract between repositories (the backend API consumed by `mobile`, what `infra` deploys) is the user's decision: ask before implementing it.

---

## Claude Code Config

- `.claude/` in this repository holds config shared by the whole platform: `skills/`, `agents/`, `commands/`, `hooks/` and `settings.json`.
- Create a skill on your own, without asking, when the same multi-step procedure comes up a second time or a missing tool keeps costing time. Look first for one of ours that already does the job.
- Decide where a skill lives by who uses it: one repository only — that repository's `.claude/`; several repositories, or the way of working itself — here.
- Write skills for this platform: concrete, not generic.
- A new skill reaches git like any other change: on a task branch, named in the pull request description.
- Never commit what is local to one machine: `.claude/worktrees/` and `.claude/settings.local.json`.

### Skills and Plugins from Outside

- Our own skills come first. A skill, plugin or MCP server from outside, from Anthropic's marketplace or a community one, is installed only once the user approves it: propose it with its source, what it does and what it can access.
- It is installed where it is used: in the repository that needs it, or, when it is useful beyond this platform, on the machine for the user.
- Installing from outside happens now and then, not as a step of everyday work.
