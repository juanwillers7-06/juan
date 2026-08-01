# juan — personal command center

One command, four jobs. Built by Chamuel for Juan.

```
juan status      one-glance host health (system, Tailscale, services)
juan cost        this week's Hermes spend
juan projects    project dashboard
juan health      alias for status
```

## What each command does

| Command | Output |
|---|---|
| `juan status` | Uptime, CPU load, memory, disk, Tailscale link, and the state of the three Hermes services (dashboard, main gateway, flip gateway) |
| `juan cost` | Wraps `cost_analyzer.py --week` — Hermes operational spend for the current week |
| `juan projects` | Wraps `projects_dashboard.py` — the project registry with DEV PROJECTS and PERSONAL PROJECTS sections |
| `juan` (no args) | Menu + version |

## Install

```bash
ln -sf ~/dev/juan/juan.py ~/.local/bin/juan
```

Requires Python 3.10+ and the standard library only — no pip installs.

## Design notes

- Reuses the existing Hermes scripts (`cost_analyzer.py`, `projects_dashboard.py`) instead of duplicating their logic — one source of truth.
- Reads system stats from `/proc` where possible; everything degrades gracefully to a friendly message if a subsystem is unavailable.
- Colors are auto-disabled when output isn't a terminal (piping, cron, logs).
