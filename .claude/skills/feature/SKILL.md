---
name: feature
description: Draft and create Feature issues in gtfs-platform/docs - what the app's user can do and why, with "done when" criteria - and put them on the gtfs-platform project as Backlog. Use when the user describes something the app should do, asks to write down, draft, add or create a Feature, or wants a release planned as Features.
---

# Feature

A Feature is an issue in `gtfs-platform/docs`: the user's vision of something the app does, never how it is built.
The user dictates (usually in Polish); the agent writes the Feature in English, shows the draft, and creates it only once the user approves.

## Writing the draft

Every Feature has three sections, in this order:

```markdown
## Why

<one or two sentences: the situation the user is in and what they want from it>

## What the user can do

<one sentence>

## Done when

- <something the user can see or do in the app>
- ...
```

- Think from the user's situation first (standing at a stop, the daily commute, a city they don't know), not from the data or the backend. Ask what they are really trying to do; a Feature that only exists to serve another ("find a stop") is often part of a bigger one.
- **Done when** lists only what the user can observe in the app. No technology, endpoints, libraries or screen layout: how it looks is decided by the mockup in the design Task, how it is built by the Tasks in the code repositories.
- Keep the states the mockup cannot show: no live data, no location, past midnight, refresh.
- Title: the thing the user gets, short, sentence case (`Stop map`, `Timetable for a day`).
- Refer to other Features by issue number. When drafting several at once, use placeholders and fill in the numbers after they are created.
- Check `docs/product.md` (releases, product decisions, out of scope) and the open Features on the project, so a draft neither contradicts a decision nor duplicates a Feature.

Show all drafts together in one message, and say what you left out on purpose and why. Wait for the user's approval; change the drafts as often as they ask.

## Creating it

Once approved, for each Feature, from the workspace root (`gtfs-platform/`, where `.claude` points to this repository's):

```bash
python3 .claude/skills/feature/create_feature.py "<title>" <<'EOF'
<body>
EOF
```

The script creates the issue in `docs` with the Feature type, adds it to the [`gtfs-platform`](https://github.com/orgs/gtfs-platform/projects/1) project and sets its status to Backlog (it waits for a breakdown into Tasks). It prints the number and URL. `--dry-run` prints what it would send.

Then:

- Replace number placeholders in the bodies: `gh api -X PATCH repos/gtfs-platform/docs/issues/<n> -f body=...`.
- If the Feature belongs to a release, list it in that release in `docs/product.md`, linked (`**Stop map** ([#5](https://github.com/gtfs-platform/docs/issues/5)) — ...`), on a task branch with a pull request like any change to `docs`.
- Give the user the links to the created issues.

The next step for a Feature is splitting it into Tasks: propose them in a comment on the Feature, create them as its sub-issues once the user approves.
