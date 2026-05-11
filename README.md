# github-digest

A CLI tool that fetches your GitHub notifications, review requests, assigned issues, and open PRs, then formats them as a clean daily digest.

## Usage

```bash
export GITHUB_TOKEN=ghp_...
python main.py                    # 24h digest
python main.py --hours 48         # 48h window
python main.py --format json      # machine-readable output
python main.py --no-notifications # skip notifications
```

## Output example

```
📊 GitHub Digest for carlrygart
🕐 2026-05-12 01:30 UTC (last 24h)

🔔 Notifications (5)
  💬 mention: 2
     [org/repo] Bug: login fails on Safari
     [org/repo] Feature: dark mode
  👀 review_requested: 3
     ...

👀 Review Requests (1)
  • [org/repo] #42 Add cool feature
    https://github.com/org/repo/pull/42

✍️ Your Open PRs (2)
  • [org/api] #99 WIP: refactor auth [DRAFT]
  • [org/web] #100 Fix homepage layout
```

## Docker

```bash
docker build -t github-digest .
docker run -e GITHUB_TOKEN=ghp_... github-digest
docker run -e GITHUB_TOKEN=ghp_... github-digest --hours 48 --format json
```

## Cron (daily digest at 08:00)

```cron
0 8 * * * GITHUB_TOKEN=ghp_... /path/to/github-digest/.venv/bin/python /path/to/github-digest/main.py
```

## Requirements

- Python 3.10+
- `httpx` (`pip install httpx`)
- GitHub Personal Access Token with `notifications`, `repo` scopes
