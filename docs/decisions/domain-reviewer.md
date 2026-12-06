# The domain-reviewer agent

Decided in gtfs-platform/backend#20, 2026-12-06.

A plan or a pull request can pass every test and still be wrong for the product or for the GTFS domain: an optimisation no Feature needs, or a GTFS rule misread (the service day, times past `24:00:00`, calendar exceptions, a feed without live data). One agent, `.claude/agents/domain-reviewer.md`, reviews the work of Tasks in `backend` and `mobile` for exactly that: is it needed, and is it right for the use cases.

## Where it lives

In `ai-workspace`, next to the `researcher`.

- Sessions start in `gtfs-platform/`, whose `.claude` is this repository's: that is what a session loads when it starts, while a code repository's `.claude/` is found at best once the session touches files under it.
- The questions are not the backend's alone. `mobile` shows times past `24:00:00`, marks times as scheduled or live, and serves the same Feature criteria.

Rejected: **`backend/.claude/agents/`**, where the Task was filed. It would serve one repository, and would not be offered to sessions started where the user starts them.

## An agent, not a skill or a CI job

- It starts with fresh context: it sees the Task, the Features and the diff, not the reasoning that produced them, so it does not inherit the author's blind spots.
- Its tools are limited in its definition, so "changes nothing" holds by construction.
- It runs on a fixed model, whatever the session runs on.

Rejected:

- **A skill** the session follows: it would run in the author's context, which is what the review is meant to avoid.
- **A CI job**: it would need an API key and money (the user's call), and a plan comment has no pipeline.

## Model

`opus`, pinned. It runs twice per Task, so the volume is low; a miss is expensive, because a wrong departure passes every test; and the judgement is domain reasoning across several sources (Feature criteria, the GTFS reference, what each city's feed contains), where the stronger model finds more and agrees less readily.

Rejected:

- **`sonnet`**: enough for checking rules against a text, which is the code reviewer's job (gtfs-platform/backend#40), not this one.
- **`inherit`**: the review would get weaker whenever the author's session runs on a cheaper model.

## Tools

`Read`, `Grep`, `Glob`, `Bash`, `WebFetch`: the code and the issues (`gh`, `git show`, `git diff`), and the GTFS and GTFS-RT reference when a rule is in doubt. No `Edit`, `Write` or `NotebookEdit`. `Bash` can still write; the agent's text forbids it.

No `WebSearch`: the sources it needs are known, unlike the researcher's.

## It posts nothing

The agent returns its review as a comment; the session posts it word for word, on the Task or the pull request, and answers each finding there. Same as the `researcher`: no side effects on GitHub, nothing public before someone saw it. "Word for word" keeps the author from trimming what it does not like.

Rejected: **the agent posts the comment itself**. The review would reach the work unedited, but the agent would need to write to GitHub.

## What it reviews, and what not

Two questions: is the work needed (which Feature criterion each part serves), and is it right for the use cases (real feeds, the next city, the GTFS and GTFS-RT rules). Code style, the conventions of a repository's `CLAUDE.md`, test layout and plain programming mistakes are left to the code reviewer (gtfs-platform/backend#40), so the two do not overlap and findings are not diluted.

## When it runs

On every Task in `backend` or `mobile`, twice: on its plan before it goes to the user, and on its pull request before it is landed (`CLAUDE.md`, Issues → Tasks, and step 4 of the `next` skill). Tasks about tooling only (build, CI, agent config) skip it. `land` does not run it: the review happens before a pull request is ready to land, not as part of landing.

## Trial

Tried before it was merged on the GitLab merge request `departures` of the backend (merge `5e99590`), the closest real work with domain content; the review and its reading are on gtfs-platform/backend#20. It found two problems nothing tracked (gtfs-platform/backend#44, a trip's last stop listed as a departure; gtfs-platform/backend#45, no direction for a feed without headsigns), added cases to two Tasks that did, and one question for the user on gtfs-platform/docs#7. The trial added to the instructions: say for each finding whether an issue tracks it, list tracked ones in one line each, a "Checked and right" section, and counting on the real feed when a number decides.
