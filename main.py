#!/usr/bin/env python3
"""GitHub Daily Digest — fetches PRs, issues, and notifications and formats a summary."""

import os
import sys
import json
import argparse
from datetime import datetime, timedelta, timezone
from typing import Optional
import httpx


GITHUB_API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def headers():
    return {
        "Authorization": f"Bearer {TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def get(path: str, params: dict = None) -> list | dict:
    url = f"{GITHUB_API}{path}"
    resp = httpx.get(url, headers=headers(), params=params or {}, timeout=15)
    resp.raise_for_status()
    return resp.json()


def get_user() -> dict:
    return get("/user")


def get_notifications(since_hours: int = 24) -> list:
    since = (datetime.now(timezone.utc) - timedelta(hours=since_hours)).isoformat()
    results = []
    page = 1
    while True:
        items = get("/notifications", {"all": "false", "since": since, "per_page": 50, "page": page})
        if not items:
            break
        results.extend(items)
        if len(items) < 50:
            break
        page += 1
    return results


def get_assigned_issues(username: str, since_hours: int = 24) -> list:
    since = (datetime.now(timezone.utc) - timedelta(hours=since_hours)).isoformat()
    result = get("/issues", {
        "filter": "assigned",
        "state": "open",
        "sort": "updated",
        "direction": "desc",
        "since": since,
        "per_page": 20,
    })
    return [i for i in result if "pull_request" not in i]


def get_review_requests(username: str) -> list:
    result = get("/search/issues", {
        "q": f"is:pr is:open review-requested:{username}",
        "sort": "updated",
        "order": "desc",
        "per_page": 20,
    })
    return result.get("items", [])


def get_authored_prs(username: str) -> list:
    result = get("/search/issues", {
        "q": f"is:pr is:open author:{username}",
        "sort": "updated",
        "order": "desc",
        "per_page": 20,
    })
    return result.get("items", [])


def format_digest(
    user: dict,
    notifications: list,
    assigned_issues: list,
    review_requests: list,
    authored_prs: list,
    since_hours: int,
) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        f"📊 GitHub Digest for {user['login']}",
        f"🕐 {now} (last {since_hours}h)",
        "",
    ]

    # Notifications grouped by reason
    if notifications:
        by_reason: dict[str, list] = {}
        for n in notifications:
            r = n.get("reason", "other")
            by_reason.setdefault(r, []).append(n)

        lines.append(f"🔔 Notifications ({len(notifications)})")
        for reason, items in sorted(by_reason.items()):
            emoji = {
                "mention": "💬",
                "review_requested": "👀",
                "assign": "📌",
                "author": "✍️",
                "comment": "💬",
                "ci_activity": "⚙️",
                "state_change": "🔄",
            }.get(reason, "•")
            lines.append(f"  {emoji} {reason}: {len(items)}")
            for item in items[:3]:
                repo = item["repository"]["full_name"]
                title = item["subject"]["title"][:60]
                lines.append(f"     [{repo}] {title}")
            if len(items) > 3:
                lines.append(f"     ... and {len(items) - 3} more")
        lines.append("")
    else:
        lines.append("🔔 No new notifications")
        lines.append("")

    # Review requests
    if review_requests:
        lines.append(f"👀 Review Requests ({len(review_requests)})")
        for pr in review_requests[:5]:
            repo = pr["repository_url"].split("/repos/")[-1]
            lines.append(f"  • [{repo}] #{pr['number']} {pr['title'][:55]}")
            lines.append(f"    {pr['html_url']}")
        if len(review_requests) > 5:
            lines.append(f"  ... and {len(review_requests) - 5} more")
        lines.append("")

    # Assigned issues
    if assigned_issues:
        lines.append(f"📌 Assigned Issues ({len(assigned_issues)})")
        for issue in assigned_issues[:5]:
            repo = issue["repository_url"].split("/repos/")[-1]
            lines.append(f"  • [{repo}] #{issue['number']} {issue['title'][:55]}")
        if len(assigned_issues) > 5:
            lines.append(f"  ... and {len(assigned_issues) - 5} more")
        lines.append("")

    # Your open PRs
    if authored_prs:
        lines.append(f"✍️ Your Open PRs ({len(authored_prs)})")
        for pr in authored_prs[:5]:
            repo = pr["repository_url"].split("/repos/")[-1]
            draft = " [DRAFT]" if pr.get("draft") else ""
            lines.append(f"  • [{repo}] #{pr['number']} {pr['title'][:50]}{draft}")
        if len(authored_prs) > 5:
            lines.append(f"  ... and {len(authored_prs) - 5} more")
        lines.append("")

    if not notifications and not review_requests and not assigned_issues and not authored_prs:
        lines.append("✅ All clear — nothing to action!")

    return "\n".join(lines)


def format_json(user, notifications, assigned_issues, review_requests, authored_prs) -> str:
    return json.dumps({
        "user": user["login"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "notifications": len(notifications),
        "review_requests": len(review_requests),
        "assigned_issues": len(assigned_issues),
        "authored_prs": len(authored_prs),
        "details": {
            "notifications": notifications,
            "review_requests": review_requests,
            "assigned_issues": assigned_issues,
            "authored_prs": authored_prs,
        },
    }, indent=2, default=str)


def main():
    parser = argparse.ArgumentParser(description="GitHub Daily Digest")
    parser.add_argument("--hours", type=int, default=24, help="Look-back window in hours (default: 24)")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--no-notifications", action="store_true")
    parser.add_argument("--no-issues", action="store_true")
    parser.add_argument("--no-reviews", action="store_true")
    parser.add_argument("--no-prs", action="store_true")
    args = parser.parse_args()

    if not TOKEN:
        print("Error: GITHUB_TOKEN environment variable not set", file=sys.stderr)
        sys.exit(1)

    user = get_user()
    username = user["login"]

    notifications = [] if args.no_notifications else get_notifications(args.hours)
    assigned_issues = [] if args.no_issues else get_assigned_issues(username, args.hours)
    review_requests = [] if args.no_reviews else get_review_requests(username)
    authored_prs = [] if args.no_prs else get_authored_prs(username)

    if args.format == "json":
        print(format_json(user, notifications, assigned_issues, review_requests, authored_prs))
    else:
        print(format_digest(user, notifications, assigned_issues, review_requests, authored_prs, args.hours))


if __name__ == "__main__":
    main()
