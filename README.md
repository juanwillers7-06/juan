# deck — personal command center

One command, four jobs.

```
deck status      one-glance host health (system, Tailscale, services)
deck cost        this week's Hermes spend
deck projects    project dashboard
deck health      alias for status
```

## What each command does

| Command | Output |
|---|---|
| `deck status` | Uptime, CPU load, memory, disk, Tailscale link, and the state of three Hermes services (dashboard, main gateway, flip gateway) |
| `deck cost` | Wraps `cost_analyzer.py --week` — Hermes operational spend for the current week |
| `deck projects` | Wraps `projects_dashboard.py` — the project registry with DEV PROJECTS and PERSONAL PROJECTS sections |
| `deck` (no args) | Menu + version |

> **Note on `deck cost`:** this subcommand reads *local* Hermes session logs for whatever model/provider the local install uses. It is personal-utility by nature — it will only show meaningful numbers for the machine and model config it was written for. The rest of `deck` is portable.

## Install

```bash
ln -sf ~/dev/deck/deck.py ~/.local/bin/deck
```

Requires Python 3.10+ and the standard library only — no pip installs.

## Design notes

- Reuses the existing Hermes scripts (`cost_analyzer.py`, `projects_dashboard.py`) instead of duplicating their logic — one source of truth.
- Reads system stats from `/proc` where possible; everything degrades gracefully to a friendly message if a subsystem is unavailable.
- Colors are auto-disabled when output isn't a terminal (piping, cron, logs).
