#!/usr/bin/env python3
"""Pick the next Task of gtfs-platform from the project and claim it.

Usage:
  next_task.py [<repo> | <repo>#<n>] [--dry-run]
  next_task.py --release | --done | --backlog <repo>#<n>

No argument: the next Task on the whole platform. <repo>: the next one in that repository.
<repo>#<n>: that Task, if it can be taken. --dry-run prints the queue and claims nothing.
--release moves a Task from In progress back to Ready. --done moves a taken Task to Done once
its pull request is merged; --backlog moves it to Backlog when it waits for the user's decision.

Exit codes: 0 claimed, moved or dry run; 3 nothing to take; 1 error.
"""
import argparse
import fcntl
import json
import os
import subprocess
import sys
from pathlib import Path

ORG = "gtfs-platform"
PROJECT_NUMBER = 1
TAKEABLE_TYPES = {"Task", "Bug"}
NEEDS_DECISION = "needs-decision"
LOCK = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")) / ORG / "next-task.lock"

PROJECT_QUERY = """
query($org: String!, $number: Int!, $cursor: String) {
  organization(login: $org) { projectV2(number: $number) {
    id
    fields(first: 50) { nodes { ... on ProjectV2SingleSelectField { id name options { id name } } } }
    items(first: 100, after: $cursor) {
      pageInfo { hasNextPage endCursor }
      nodes {
        id
        status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
        priority: fieldValueByName(name: "Priority") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
        content { ... on Issue {
          number title url state createdAt
          repository { name }
          issueType { name }
          labels(first: 20) { nodes { name } }
          blockedBy(first: 50) { nodes { number state repository { name } } }
          subIssues(first: 50) { nodes { number state repository { name } } }
        } }
      }
    }
  } }
}"""

SET_STATUS = """
mutation($project: ID!, $item: ID!, $field: ID!, $option: String!) {
  updateProjectV2ItemFieldValue(input: {projectId: $project, itemId: $item, fieldId: $field,
                                        value: {singleSelectOptionId: $option}}) { projectV2Item { id } }
}"""


def fail(message):
    print(message, file=sys.stderr)
    sys.exit(1)


def graphql(query, **variables):
    args = ["gh", "api", "graphql", "-f", f"query={query}"]
    for name, value in variables.items():
        if value is not None:
            args += ["-F" if isinstance(value, int) else "-f", f"{name}={value}"]
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode != 0:
        fail(f"gh api graphql failed:\n{result.stderr.strip()}")
    return json.loads(result.stdout)["data"]


def key(repo, number):
    return f"{repo}#{number}"


class Project:
    """The project as one read sees it: its fields and every issue on it."""

    def __init__(self):
        self.issues = {}
        cursor = None
        while True:
            data = graphql(PROJECT_QUERY, org=ORG, number=PROJECT_NUMBER, cursor=cursor)
            project = data["organization"]["projectV2"]
            self.id = project["id"]
            self.fields = {f["name"]: f for f in project["fields"]["nodes"] if f}
            for node in project["items"]["nodes"]:
                content = node["content"]
                if content and "number" in content:
                    issue = Issue(node, content)
                    self.issues[issue.key] = issue
            page = project["items"]["pageInfo"]
            if not page["hasNextPage"]:
                break
            cursor = page["endCursor"]
        if "Status" not in self.fields or "Priority" not in self.fields:
            fail("the project has no Status or Priority single-select field")
        self.priorities = [o["name"] for o in self.fields["Priority"]["options"]]

    def option(self, field, name):
        for option in self.fields[field]["options"]:
            if option["name"] == name:
                return option["id"]
        fail(f"the {field} field has no option {name!r}")

    def set_status(self, issue, status):
        graphql(SET_STATUS, project=self.id, item=issue.item_id,
                field=self.fields["Status"]["id"], option=self.option("Status", status))
        issue.status = status

    def check_target(self, repo, named):
        if repo and repo not in {i.repo for i in self.issues.values()}:
            fail(f"no issue of {repo!r} is on the project")
        if named and named not in self.issues:
            fail(f"{named} is not on the project")

    def open_blockers(self, issue):
        return [key(b["repository"]["name"], b["number"]) for b in issue.blocked_by if b["state"] == "OPEN"]

    def open_sub_issues(self, issue):
        return [key(s["repository"]["name"], s["number"]) for s in issue.sub_issues if s["state"] == "OPEN"]

    def why_not(self, issue):
        """The rules a Task fails; empty when it can be taken."""
        reasons = []
        if not issue.open:
            reasons.append("it is closed")
        if issue.type not in TAKEABLE_TYPES:
            reasons.append(f"it is a {issue.type or 'issue without a type'}, not a Task or a Bug")
        if issue.status != "Ready":
            reasons.append(f"its status is {issue.status or 'not set'}, not Ready")
        if NEEDS_DECISION in issue.labels:
            reasons.append(f"it is labelled {NEEDS_DECISION}")
        if blockers := self.open_blockers(issue):
            reasons.append("blocked by " + ", ".join(blockers))
        if subs := self.open_sub_issues(issue):
            reasons.append("open sub-issues " + ", ".join(subs))
        return reasons

    def sort_key(self, issue):
        rank = self.priorities.index(issue.priority) if issue.priority in self.priorities else len(self.priorities)
        return rank, issue.created_at, issue.repo, issue.number

    def ready(self, repo):
        return sorted((i for i in self.issues.values()
                       if i.open and i.type in TAKEABLE_TYPES and i.status == "Ready"
                       and (repo is None or i.repo == repo)), key=self.sort_key)

    def queue(self, repo):
        return [i for i in self.ready(repo) if not self.why_not(i)]

    def place(self, claimed):
        busy = [i for i in self.issues.values()
                if i.repo == claimed.repo and i is not claimed and i.open
                and i.status in ("In progress", "In review")]
        return "worktree" if busy else "main checkout"

    def holds(self, decision):
        """Ready Tasks that the decision holds up, directly or through other blockers."""
        held = []
        for task in self.ready(None):
            seen, stack = set(), [task.key]
            while stack:
                current = stack.pop()
                if current in seen or current not in self.issues:
                    continue
                seen.add(current)
                stack += self.open_blockers(self.issues[current])
            if decision.key in seen - {task.key}:
                held.append(task.key)
        return held


class Issue:
    def __init__(self, node, content):
        self.item_id = node["id"]
        self.status = (node["status"] or {}).get("name")
        self.priority = (node["priority"] or {}).get("name")
        self.repo = content["repository"]["name"]
        self.number = content["number"]
        self.key = key(self.repo, self.number)
        self.title = content["title"]
        self.url = content["url"]
        self.open = content["state"] == "OPEN"
        self.created_at = content["createdAt"]
        self.type = (content["issueType"] or {}).get("name")
        self.labels = {label["name"] for label in content["labels"]["nodes"]}
        self.blocked_by = content["blockedBy"]["nodes"]
        self.sub_issues = content["subIssues"]["nodes"]

    def line(self):
        return f"{self.priority or '--'} {self.key} {self.title}"


def report_nothing(project, repo):
    where = f" in {repo}" if repo else ""
    ready = project.ready(repo)
    if not ready:
        print(f"Nothing can be taken{where}: no Task is Ready.")
    else:
        print(f"Nothing can be taken{where}: every Ready Task is held.")
        for issue in ready:
            print(f"  {issue.line()}: {'; '.join(project.why_not(issue))}")
    report_waiting(project, repo)


def report_waiting(project, repo):
    """Open needs-decision issues: all of them, or with a repository those in it or holding up its Tasks."""
    waiting = []
    for issue in sorted(project.issues.values(), key=project.sort_key):
        if issue.open and NEEDS_DECISION in issue.labels:
            held = [t for t in project.holds(issue) if repo is None or project.issues[t].repo == repo]
            if repo is None or issue.repo == repo or held:
                waiting.append((issue, held))
    if not waiting:
        return
    print("\nWaits for you:")
    for issue, held in waiting:
        print(f"  {issue.line()} {issue.url}" + (f"\n    holds up {', '.join(held)}" if held else ""))


def warn_without_priority(project):
    missing = [i.key for i in project.ready(None) if i.priority not in project.priorities]
    if missing:
        print(f"Warning: Ready Tasks without a priority, taken last: {', '.join(missing)}", file=sys.stderr)


def dry_run(project, repo, named):
    if named:
        issue = project.issues[named]
        reasons = project.why_not(issue)
        print(f"{issue.line()}: " + ("can be taken" if not reasons else "; ".join(reasons)))
        return
    queue = project.queue(repo)
    if not queue:
        report_nothing(project, repo)
        return
    print(f"Queue{' in ' + repo if repo else ''}, first one is next:")
    for position, issue in enumerate(queue, 1):
        print(f"  {position}. {issue.line()}")
    print(f"\nNext: {queue[0].key}, place: {project.place(queue[0])}")
    report_waiting(project, repo)


def claim(repo, named):
    with open(LOCK, "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        project = Project()
        project.check_target(repo, named)
        warn_without_priority(project)
        if named:
            issue = project.issues[named]
            if reasons := project.why_not(issue):
                print(f"{named} cannot be taken: {'; '.join(reasons)}.")
                sys.exit(3)
        else:
            queue = project.queue(repo)
            if not queue:
                report_nothing(project, repo)
                sys.exit(3)
            issue = queue[0]
        project.set_status(issue, "In progress")
        place = project.place(issue)
    print(f"{issue.key} {issue.title}\n{issue.url}\npriority: {issue.priority or 'none'}\nplace: {place}")


TAKEN = ("In progress", "In review")
MOVES = {
    "release": (("In progress",), "Ready"),
    "done": (TAKEN, "Done"),
    "backlog": (TAKEN, "Backlog"),
}


def move(named, how):
    """Move a taken Task to the status of `how`, only from the statuses that move allows."""
    allowed, status = MOVES[how]
    with open(LOCK, "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        project = Project()
        project.check_target(None, named)
        issue = project.issues[named]
        if issue.status not in allowed:
            fail(f"{named} is {issue.status or 'without a status'}, not {' or '.join(allowed)}: left as it is")
        project.set_status(issue, status)
    print(f"{named} is {status}")


def main():
    parser = argparse.ArgumentParser(usage=__doc__)
    parser.add_argument("target", nargs="?", help="<repo> or <repo>#<n>")
    parser.add_argument("--dry-run", action="store_true")
    moves = parser.add_mutually_exclusive_group()
    for how in MOVES:
        moves.add_argument(f"--{how}", metavar="<repo>#<n>")
    args = parser.parse_args()

    LOCK.parent.mkdir(parents=True, exist_ok=True)
    for how in MOVES:
        if named := getattr(args, how):
            if args.target or args.dry_run:
                fail(f"--{how} takes only the Task to move")
            move(named, how)
            return

    repo, named = None, None
    if args.target and "#" in args.target:
        named = args.target
        repo_part, _, number = named.partition("#")
        if not repo_part or not number.isdigit():
            fail(f"expected <repo> or <repo>#<n>, got {args.target!r}")
    elif args.target:
        repo = args.target

    if args.dry_run:
        project = Project()
        project.check_target(repo, named)
        warn_without_priority(project)
        dry_run(project, repo, named)
        return
    claim(repo, named)


if __name__ == "__main__":
    main()
