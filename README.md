# ai-workspace

The agent workspace of [gtfs-platform](https://github.com/gtfs-platform): the rules and tools AI agents share across all repositories.
How a single repository is built and tested lives in that repository's own `CLAUDE.md`.

It holds:

- `CLAUDE.md` — the platform-wide rules: the repository map, what belongs where, how work is tracked in issues, and what an agent may do on its own.
- `.claude/` — Claude Code config shared by the whole platform: `skills/`, `agents/`, `commands/`, `hooks/` and `settings.json`.

Status: first draft of the rules. Skills, commands and hooks are added when the work calls for them.

## Local Layout

The GitHub organization is not a repository, so locally it is a plain directory with every repository cloned side by side.
Two pointers in that directory, neither tracked by git, make this repository apply to the whole platform:

```
gtfs-platform/        # plain directory, not a repository
├── CLAUDE.md         # one line: @ai-workspace/CLAUDE.md
├── .claude           # symlink to ai-workspace/.claude
├── ai-workspace/
├── backend/
├── docs/
├── gitlab-profile/
├── infra/
└── mobile/
```

Start the agent in `gtfs-platform/`. It loads the platform rules through the pointer and picks up a repository's own `CLAUDE.md` when it starts working in that repository.
