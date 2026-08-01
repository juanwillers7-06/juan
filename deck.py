#!/usr/bin/env python3
"""deck — personal command center.

One command, four jobs:
  deck status    one-glance host health (system, Tailscale, services)
  deck health    same as status, compact version (alias)
  deck cost      this week's Hermes spend (wraps cost_analyzer.py)
  deck projects  project dashboard (wraps projects_dashboard.py)
  deck           menu (no args)

Python standard library only — no pip installs required.
"""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

VERSION = "0.2.0"
HOME = Path.home()
SCRIPTS = HOME / ".hermes" / "scripts"
SYSTEMD_USER = HOME / ".config" / "systemd" / "user"

COST_ANALYZER = SCRIPTS / "cost_analyzer.py"
PROJECTS_DASHBOARD = SCRIPTS / "projects_dashboard.py"
PROJECTS_JSON = SCRIPTS / "projects.json"

SERVICES = {
    "dashboard": "hermes-dashboard.service",
    "gateway": "hermes-gateway.service",
    "gateway-flip": "hermes-gateway-flip.service",
}


# ---------------------------------------------------------------- helpers
def run(cmd: list[str], timeout: int = 30) -> str:
    """Run a command, return stdout stripped (or friendly error text)."""
    try:
        return subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout
        ).stdout.strip()
    except Exception as e:
        return f"(unavailable: {e})"


def color(text: str, code: str) -> str:
    """Wrap text in an ANSI color if stdout is a terminal."""
    if not sys.stdout.isatty():
        return text
    return f"\033[{code}m{text}\033[0m"


def green(t): return color(t, "32")
def red(t): return color(t, "31")
def yellow(t): return color(t, "33")
def cyan(t): return color(t, "36")
def dim(t): return color(t, "90")
def bold(t): return color(t, "1")


def human_bytes(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


# ---------------------------------------------------------------- status
def loadavg_text() -> list[str]:
    try:
        with open("/proc/loadavg") as f:
            return f.read().split()[:3]
    except Exception:
        return []


def mem_info() -> tuple[int, int]:
    try:
        with open("/proc/meminfo") as f:
            lines = f.read().splitlines()
        def val(key):
            for ln in lines:
                if ln.startswith(key):
                    return int(ln.split()[1]) * 1024  # kB -> bytes
            return 0
        total, avail = val("MemTotal:"), val("MemAvailable:")
        return total, avail
    except Exception:
        return 0, 0


def disk_info() -> tuple[int, int]:
    try:
        usage = shutil.disk_usage(str(HOME))
        return usage.total, usage.free
    except Exception:
        return 0, 0


def service_state(name: str) -> str:
    """Return ActiveState from systemctl --user (active/inactive/failed)."""
    out = run(["systemctl", "--user", "show", name, "-p", "ActiveState", "--value"])
    return out or "unknown"


def service_status_line(key: str, service: str) -> tuple[str, str]:
    state = service_state(service)
    if state == "active":
        return f"{green('●')} {key}: {green('active')}", "ok"
    if state == "failed":
        return f"{red('●')} {key}: {red('FAILED')}", "bad"
    return f"{dim('○')} {key}: {yellow(state)}", "warn"


def tailscale_ip() -> str:
    out = run(["tailscale", "ip", "-4"])
    return out or ""


def cmd_status(args) -> int:
    print(bold("deck status") + dim(f"  ·  {datetime.now().strftime('%a %d %b %Y %H:%M')}  ·  {platform.system()} {platform.machine()}"))
    print()

    # System
    print(cyan("system"))
    uptime = run(["uptime", "-p"]) or "unknown"
    print(f"  up:        {uptime}")
    la = loadavg_text()
    if la:
        print(f"  load:      {' '.join(la)}" + dim("  (1m 5m 15m)"))
    total_mem, avail_mem = mem_info()
    if total_mem:
        used = total_mem - avail_mem
        pct = used / total_mem * 100 if total_mem else 0
        print(f"  memory:    {human_bytes(used)} / {human_bytes(total_mem)}  {pct:.0f}% used")
    total_disk, free_disk = disk_info()
    if total_disk:
        used = total_disk - free_disk
        pct = used / total_disk * 100 if total_disk else 0
        print(f"  disk:      {human_bytes(free_disk)} free / {human_bytes(total_disk)}  {pct:.0f}% used")

    # Network
    print(cyan("network"))
    ts_ip = tailscale_ip()
    if ts_ip:
        print(f"  tailscale: {green('up')}  {ts_ip}")
    else:
        print(f"  tailscale: {yellow('not connected')}")

    # Services
    print(cyan("services"))
    issues = 0
    for key, svc in SERVICES.items():
        line, level = service_status_line(key, svc)
        print(f"  {line}")
        if level == "bad":
            issues += 1

    print()
    if issues:
        print(red(f"  ⚠ {issues} service(s) need attention — run: systemctl --user status <name>"))
    else:
        print(green("  all good."))
    return 0 if issues == 0 else 1


# ---------------------------------------------------------------- cost
def cmd_cost(args) -> int:
    if not COST_ANALYZER.exists():
        print(red(f"cost_analyzer.py not found at {COST_ANALYZER}"))
        return 1
    print(bold("deck cost — this week"))
    print()
    r = subprocess.run(
        [sys.executable, str(COST_ANALYZER), "--week"],
        capture_output=True, text=True,
    )
    print(r.stdout.strip() or r.stderr.strip() or "(no output)")
    return r.returncode


# ---------------------------------------------------------------- projects
def cmd_projects(args) -> int:
    if not PROJECTS_DASHBOARD.exists():
        print(red(f"projects_dashboard.py not found at {PROJECTS_DASHBOARD}"))
        return 1
    r = subprocess.run(
        [sys.executable, str(PROJECTS_DASHBOARD)],
        capture_output=True, text=True,
    )
    print(r.stdout.strip() or r.stderr.strip() or "(no output)")
    return r.returncode


# ---------------------------------------------------------------- menu
def cmd_menu(_args) -> int:
    print(bold(f"deck — personal command center  v{VERSION}"))
    print(dim("built by Chamuel"))
    print()
    print("usage:")
    print("  deck status      one-glance host health (system, Tailscale, services)")
    print("  deck cost        this week's Hermes spend")
    print("  deck projects    project dashboard")
    print("  deck health      alias for status")
    print("  deck --version   show version")
    return 0


# ---------------------------------------------------------------- main
def main() -> int:
    p = argparse.ArgumentParser(prog="deck", description="Personal command center", add_help=True)
    p.add_argument("--version", action="store_true", help="show version")
    sub = p.add_subparsers(dest="command")

    sub.add_parser("status", help="one-glance host health")
    sub.add_parser("health", help="alias for status")
    sub.add_parser("cost", help="this week's Hermes spend")
    sub.add_parser("projects", help="project dashboard")

    args = p.parse_args()

    if args.version:
        print(f"deck v{VERSION}")
        return 0

    if args.command in ("status", "health"):
        return cmd_status(args)
    if args.command == "cost":
        return cmd_cost(args)
    if args.command == "projects":
        return cmd_projects(args)
    return cmd_menu(args)


if __name__ == "__main__":
    sys.exit(main())
