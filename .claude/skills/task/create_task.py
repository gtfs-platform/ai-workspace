#!/usr/bin/env python3
"""Create a Task (or Bug) issue in a gtfs-platform repository and put it on the project.

Usage:
  create_task.py <repo> "<title>" [--parent <repo>#<n>] [--blocked-by <repo>#<n>]...
                 [--status Ready|Backlog] [--priority P0..P4] [--label <name>]... [--type Task|Bug]
                 [--dry-run] < body.md

<repo> is backend, mobile, infra, docs or ai-workspace. Defaults: --type Task, --status Ready, --priority P2.
"""
import argparse
import json
import subprocess
import sys

ORG = "gtfs-platform"
PROJECT_NUMBER = "1"
PROJECT_ID = "PVT_kwDOFZskzc4BtvUE"
STATUSES = ["Backlog", "Ready"]
PRIORITIES = ["P0", "P1", "P2", "P3", "P4"]


def gh(*args, stdin=None):
    result = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"gh {' '.join(args)} failed:\n{result.stderr.strip()}\n"
                 "If a project id is stale, look it up with: "
                 f"gh project field-list {PROJECT_NUMBER} --owner {ORG} --format json")
    return result.stdout.strip()


def set_field(item_id, field_name, option_name):
    """Set a single-select field of a project item, looking up the field and the option by name."""
    fields = json.loads(gh("project", "field-list", PROJECT_NUMBER, "--owner", ORG, "--format", "json"))
    for field in fields["fields"]:
        if field["name"] == field_name:
            for option in field.get("options", []):
                if option["name"] == option_name:
                    gh("project", "item-edit", "--id", item_id, "--project-id", PROJECT_ID,
                       "--field-id", field["id"], "--single-select-option-id", option["id"])
                    return
    sys.exit(f"the project has no {field_name} option {option_name!r}")


def ref(value):
    repo, _, number = value.partition("#")
    if not repo or not number.isdigit():
        sys.exit(f"expected <repo>#<n>, got {value!r}")
    return repo, number


def issue(repo, number):
    return json.loads(gh("api", f"repos/{ORG}/{repo}/issues/{number}"))


def project_item(repo, number, url):
    """The issue's item on the project. The project adds sub-issues on its own, so it may exist already."""
    query = """query($owner: String!, $repo: String!, $number: Int!) {
      repository(owner: $owner, name: $repo) { issue(number: $number) {
        projectItems(first: 20) { nodes { id project { id } } } } } }"""
    items = json.loads(gh("api", "graphql", "-f", f"query={query}", "-F", f"owner={ORG}",
                          "-F", f"repo={repo}", "-F", f"number={number}"))
    for node in items["data"]["repository"]["issue"]["projectItems"]["nodes"]:
        if node["project"]["id"] == PROJECT_ID:
            return node["id"]
    return gh("project", "item-add", PROJECT_NUMBER, "--owner", ORG,
              "--url", url, "--format", "json", "-q", ".id")


def main():
    parser = argparse.ArgumentParser(usage=__doc__)
    parser.add_argument("repo")
    parser.add_argument("title")
    parser.add_argument("--parent", type=ref)
    parser.add_argument("--blocked-by", type=ref, action="append", default=[])
    parser.add_argument("--status", choices=STATUSES, default="Ready")
    parser.add_argument("--priority", choices=PRIORITIES, default="P2")
    parser.add_argument("--label", action="append", default=[])
    parser.add_argument("--type", choices=["Task", "Bug"], default="Task")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    body = sys.stdin.read().strip() + "\n"
    payload = {"title": args.title, "body": body, "type": args.type, "labels": args.label}

    if args.dry_run:
        print(json.dumps({"repo": args.repo, **payload, "parent": args.parent,
                          "blocked_by": args.blocked_by, "status": args.status,
                          "priority": args.priority},
                         indent=2, ensure_ascii=False))
        return

    created = json.loads(gh("api", f"repos/{ORG}/{args.repo}/issues", "--input", "-",
                            stdin=json.dumps(payload)))
    number = created["number"]

    if args.parent:
        parent_repo, parent_number = args.parent
        gh("api", f"repos/{ORG}/{parent_repo}/issues/{parent_number}/sub_issues",
           "-F", f"sub_issue_id={created['id']}")

    for blocker_repo, blocker_number in args.blocked_by:
        blocker = issue(blocker_repo, blocker_number)
        gh("api", f"repos/{ORG}/{args.repo}/issues/{number}/dependencies/blocked_by",
           "-F", f"issue_id={blocker['id']}")

    item_id = project_item(args.repo, number, created["html_url"])
    set_field(item_id, "Status", args.status)
    set_field(item_id, "Priority", args.priority)

    links = []
    if args.parent:
        links.append("under {}#{}".format(*args.parent))
    links += ["blocked by {}#{}".format(*b) for b in args.blocked_by]
    print(f"{args.repo}#{number} {created['html_url']} ({args.type}, {args.status}, {args.priority}"
          + (", " + ", ".join(links) if links else "") + ")")


if __name__ == "__main__":
    main()
