#!/usr/bin/env python3
"""Create a Feature issue in gtfs-platform/docs and put it on the project as Backlog.

Usage: create_feature.py "<title>" [--dry-run] < body.md
"""
import json
import subprocess
import sys

REPO = "gtfs-platform/docs"
OWNER = "gtfs-platform"
PROJECT_NUMBER = "1"
PROJECT_ID = "PVT_kwDOFZskzc4BtvUE"
STATUS_FIELD_ID = "PVTSSF_lADOFZskzc4BtvUEzhr3RqM"
BACKLOG_OPTION_ID = "eec75525"


def gh(*args, stdin=None):
    result = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"gh {' '.join(args)} failed:\n{result.stderr.strip()}\n"
                 "If an id is stale, look it up with: "
                 f"gh project field-list {PROJECT_NUMBER} --owner {OWNER} --format json")
    return result.stdout.strip()


def main():
    args = [a for a in sys.argv[1:] if a != "--dry-run"]
    dry_run = "--dry-run" in sys.argv[1:]
    if len(args) != 1:
        sys.exit(__doc__)
    title = args[0]
    body = sys.stdin.read().strip() + "\n"
    payload = {"title": title, "body": body, "type": "Feature"}

    if dry_run:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return

    issue = json.loads(gh("api", f"repos/{REPO}/issues", "--input", "-", stdin=json.dumps(payload)))
    item_id = gh("project", "item-add", PROJECT_NUMBER, "--owner", OWNER,
                 "--url", issue["html_url"], "--format", "json", "-q", ".id")
    gh("project", "item-edit", "--id", item_id, "--project-id", PROJECT_ID,
       "--field-id", STATUS_FIELD_ID, "--single-select-option-id", BACKLOG_OPTION_ID)
    print(f"#{issue['number']} {issue['html_url']} (Feature, Backlog)")


if __name__ == "__main__":
    main()
