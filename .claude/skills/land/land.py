#!/usr/bin/env python3
"""Land a Task's pull request: check it is up to date, wait for its checks, merge, clean up.

Usage:
  land.py [<repo>#<pr>] [--verified] [--dry-run]

No argument: the pull request of the branch checked out in the current directory.
--verified: the repository has no pipeline and the updated branch was verified locally.
--dry-run: print the state and do nothing.

Exit codes:
  0 merged and cleaned up (or, with --dry-run, the state was printed)
  3 not for this skill: closed, draft, a long-lived head that is behind, a local branch
    that differs from the pull request
  4 behind its base or in conflict: rebase onto the base, push, run again
  5 required checks failed on the current head
  6 no pipeline: verify the updated branch locally, run again with --verified
  1 error
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ORG = "gtfs-platform"
LONG_LIVED = {"main", "develop"}
PASSED = {"success", "neutral", "skipped"}
POLL_SECONDS = 20
CHECKS_TIMEOUT_SECONDS = 45 * 60
PUSH_SETTLE_SECONDS = 60
HERE = Path(__file__).resolve()
NEXT_TASK = HERE.parent.parent / "next" / "next_task.py"
PR_FIELDS = ("number,url,title,state,isDraft,baseRefName,headRefName,headRefOid,"
             "mergeable,closingIssuesReferences")


class Stop(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def run(args, cwd=None, check=True):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if check and result.returncode != 0:
        raise Stop(1, f"{' '.join(args)} failed:\n{result.stderr.strip()}")
    return result


def gh_json(args, cwd=None):
    return json.loads(run(["gh", *args], cwd=cwd).stdout)


def workspace_root():
    for parent in HERE.parents:
        if parent.name != "ai-workspace" and (parent / "ai-workspace").is_dir():
            return parent
    raise Stop(1, "cannot find the workspace root (the directory holding ai-workspace/)")


class PullRequest:
    def __init__(self, target):
        if target:
            repo, _, number = target.partition("#")
            if not repo or not number.isdigit():
                raise Stop(1, f"expected <repo>#<pr>, got {target!r}")
            self.repo = repo
            self.dir = workspace_root() / repo
            if not (self.dir / ".git").exists():
                raise Stop(1, f"{self.dir} is not a clone of {repo}")
            self.number = int(number)
        else:
            top = run(["git", "rev-parse", "--show-toplevel"]).stdout.strip()
            self.repo = gh_json(["repo", "view", "--json", "name"], cwd=top)["name"]
            self.dir = Path(run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                cwd=top).stdout.strip()).parent
            self.number = gh_json(["pr", "view", "--json", "number"], cwd=top)["number"]
        self.full = f"{ORG}/{self.repo}"
        self.load()

    def load(self):
        data = gh_json(["pr", "view", str(self.number), "--repo", self.full, "--json", PR_FIELDS])
        self.url = data["url"]
        self.title = data["title"]
        self.state = data["state"]
        self.draft = data["isDraft"]
        self.base = data["baseRefName"]
        self.head = data["headRefName"]
        self.sha = data["headRefOid"]
        self.conflicting = data["mergeable"] == "CONFLICTING"
        self.tasks = [f"{i['repository']['name']}#{i['number']}" for i in data["closingIssuesReferences"]
                      if i["repository"]["owner"]["login"] == ORG]

    @property
    def long_lived(self):
        return self.head in LONG_LIVED

    def api(self, path):
        return gh_json(["api", f"repos/{self.full}/{path}"])

    def behind(self):
        """Commits on the base that the head does not have, oldest first."""
        compare = self.api(f"compare/{self.sha}...{self.base}")
        return [c["commit"]["message"].splitlines()[0] for c in compare["commits"]]

    def required_checks(self):
        rules = self.api(f"rules/branches/{self.base}")
        return sorted({check["context"] for rule in rules if rule["type"] == "required_status_checks"
                       for check in rule["parameters"]["required_status_checks"]})


def checkouts(pr):
    """Paths where the head branch is checked out; the main checkout first."""
    lines = run(["git", "worktree", "list", "--porcelain"], cwd=pr.dir).stdout.splitlines()
    found, path = [], None
    for line in lines:
        if line.startswith("worktree "):
            path = Path(line.removeprefix("worktree "))
        elif line == f"branch refs/heads/{pr.head}":
            found.append(path)
    return found


def local_tip(pr):
    result = run(["git", "rev-parse", "--verify", "--quiet", f"refs/heads/{pr.head}"], cwd=pr.dir, check=False)
    return result.stdout.strip() or None


def is_ancestor(pr, older, newer):
    return run(["git", "merge-base", "--is-ancestor", older, newer], cwd=pr.dir, check=False).returncode == 0


def where(pr):
    places = checkouts(pr)
    if not places:
        return "nowhere"
    return ", ".join("main checkout" if p == pr.dir else f"worktree {p}" for p in places)


def check_local(pr):
    """A local branch with commits the pull request does not have must not be merged over or removed."""
    tip = local_tip(pr)
    if tip is None or tip == pr.sha:
        return
    remote = run(["git", "ls-remote", "origin", f"refs/heads/{pr.head}"], cwd=pr.dir).stdout.split()
    if remote and remote[0] == tip:
        # Pushed already: GitHub updates the pull request's head a moment after the push.
        deadline = time.monotonic() + PUSH_SETTLE_SECONDS
        while pr.sha != tip and time.monotonic() < deadline:
            time.sleep(5)
            pr.load()
        if pr.sha == tip:
            return
    run(["git", "fetch", "--quiet", "origin", pr.head], cwd=pr.dir, check=False)
    if not is_ancestor(pr, tip, pr.sha):
        raise Stop(3, f"the local branch {pr.head} ({tip[:7]}) has commits the pull request "
                      f"({pr.sha[:7]}) does not: push it with --force-with-lease, or drop them")


def check_states(pr, verified):
    """The required checks of the current head; returns when they passed."""
    required = pr.required_checks()
    if not required:
        if not verified:
            raise Stop(6, f"{pr.repo} has no required checks on {pr.base}: verify the updated branch "
                          "locally, then run again with --verified")
        print("checks: none required, verified locally")
        return
    print(f"checks: waiting for {', '.join(required)} on {pr.sha[:7]}")
    deadline = time.monotonic() + CHECKS_TIMEOUT_SECONDS
    while True:
        results = {}
        for run_ in pr.api(f"commits/{pr.sha}/check-runs?per_page=100")["check_runs"]:
            if run_["name"] in required:
                results[run_["name"]] = run_["conclusion"] if run_["status"] == "completed" else None
        for status in pr.api(f"commits/{pr.sha}/status")["statuses"]:
            if status["context"] in required and status["context"] not in results:
                results[status["context"]] = None if status["state"] == "pending" else status["state"]
        failed = [name for name, conclusion in results.items() if conclusion and conclusion not in PASSED]
        if failed:
            raise Stop(5, f"required checks failed on {pr.sha[:7]}: {', '.join(failed)} "
                          f"(gh pr checks {pr.number} --repo {pr.full})")
        if all(results.get(name) in PASSED for name in required):
            print(f"checks: {', '.join(required)} passed")
            return
        if time.monotonic() > deadline:
            raise Stop(1, f"the required checks did not finish in {CHECKS_TIMEOUT_SECONDS // 60} minutes")
        time.sleep(POLL_SECONDS)


def stop_if_behind(pr):
    missing = pr.behind()
    if not missing and not pr.conflicting:
        return
    if pr.long_lived:
        raise Stop(3, f"{pr.head} is a long-lived branch and is behind {pr.base}: it is never rebased; "
                      "the user decides how it catches up")
    lines = [f"behind {pr.base} by {len(missing)}" + (", in conflict" if pr.conflicting else "")
             + ": rebase onto origin/" + pr.base + ", push with --force-with-lease, run again",
             f"merged into {pr.base} since the branch left it:"]
    lines += [f"  {message}" for message in missing]
    raise Stop(4, "\n".join(lines))


def merge(pr):
    method = "--merge" if pr.long_lived else "--squash"
    result = run(["gh", "pr", "merge", str(pr.number), "--repo", pr.full, method,
                  "--match-head-commit", pr.sha], check=False)
    if result.returncode != 0:
        stop_if_behind(pr)
        raise Stop(1, f"gh pr merge failed:\n{result.stderr.strip()}")
    print(f"merged: {method.removeprefix('--')} into {pr.base}")


def clean_up(pr):
    """Remove the head branch and its worktree as Branches and Worktrees says. Never loses work."""
    if pr.long_lived:
        return
    kept = []
    for path in checkouts(pr):
        if run(["git", "status", "--porcelain"], cwd=path).stdout.strip():
            kept.append(f"{path} has uncommitted changes: left as it is")
        elif path == pr.dir:
            run(["git", "switch", "--quiet", pr.base], cwd=path)
            run(["git", "pull", "--quiet", "--ff-only"], cwd=path)
            print(f"main checkout: back on {pr.base}")
        else:
            run(["git", "worktree", "remove", str(path)], cwd=pr.dir)
            print(f"removed worktree {path}")
    tip = local_tip(pr)
    if tip and not checkouts(pr):
        if tip == pr.sha or is_ancestor(pr, tip, pr.sha):
            run(["git", "branch", "-D", pr.head], cwd=pr.dir)
            print(f"deleted branch {pr.head}")
        else:
            kept.append(f"branch {pr.head} has commits the pull request does not: left as it is")
    run(["git", "fetch", "--quiet", "--prune"], cwd=pr.dir)
    for line in kept:
        print(f"kept: {line}")


def finish_tasks(pr):
    """Moves the closed Tasks to Done while the project's "Item closed" workflow is off."""
    for task in pr.tasks:
        result = run([sys.executable, str(NEXT_TASK), "--done", task], check=False)
        print(f"task: {(result.stdout or result.stderr).strip()}")


def land(target, verified, dry_run):
    pr = PullRequest(target)
    print(f"pull request: {pr.full}#{pr.number} {pr.title}\n{pr.url}")
    print(f"branch: {pr.head} into {pr.base}, checked out: {where(pr)}")
    print(f"tasks: {', '.join(pr.tasks) or 'none'}")
    if pr.state == "MERGED":
        print("already merged")
        if not dry_run:
            clean_up(pr)
            finish_tasks(pr)
        return
    if pr.state != "OPEN":
        raise Stop(3, f"the pull request is {pr.state.lower()}")
    if pr.draft:
        raise Stop(3, "the pull request is a draft")
    check_local(pr)
    stop_if_behind(pr)
    print(f"up to date with {pr.base}")
    if dry_run:
        print(f"required checks: {', '.join(pr.required_checks()) or 'none'}")
        return
    check_states(pr, verified)
    stop_if_behind(pr)
    merge(pr)
    clean_up(pr)
    finish_tasks(pr)


def main():
    parser = argparse.ArgumentParser(usage=__doc__)
    parser.add_argument("target", nargs="?", help="<repo>#<pr>")
    parser.add_argument("--verified", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        land(args.target, args.verified, args.dry_run)
    except Stop as stop:
        print(str(stop), file=sys.stderr if stop.code == 1 else sys.stdout)
        sys.exit(stop.code)


if __name__ == "__main__":
    main()
