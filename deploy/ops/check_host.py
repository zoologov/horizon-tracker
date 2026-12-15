"""Check resources, backup age and scheduled completions on the Horizon VPS."""

import shutil
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Europe/Moscow")
STATE = Path("/opt/horizon-tracker/state")
BACKUPS = Path("/var/backups/horizon-tracker")
LIVE = Path("/etc/horizon-tracker/live-since")


def missing(now: datetime, activation: datetime, success: datetime | None, hour: int) -> bool:
    """Check the last timer slot whose one-hour systemd deadline has passed."""
    start = now.replace(hour=hour, minute=30, second=0, microsecond=0)
    if now < start + timedelta(hours=1):
        start -= timedelta(days=1)
    return activation <= start and (success is None or success < start)


def modified(path: Path) -> datetime | None:
    try:
        return datetime.fromtimestamp(path.stat().st_mtime, ZONE)
    except FileNotFoundError:
        return None


def active(unit: str) -> bool:
    return subprocess.run(["systemctl", "is-active", "--quiet", unit], check=False).returncode == 0


def main() -> int:
    now = datetime.now(ZONE)
    issues: list[str] = []
    disk = shutil.disk_usage(STATE)
    available = (
        int(
            next(
                line
                for line in Path("/proc/meminfo").read_text().splitlines()
                if line.startswith("MemAvailable:")
            ).split()[1]
        )
        // 1024
    )
    print(f"Free disk {disk.free // 2**20} MiB, available RAM {available} MiB")
    if disk.free < max(2**31, disk.total // 10):
        issues.append("low disk space")
    if available < 128:
        issues.append("low available memory")
    if not active("ht-state-backup.timer"):
        issues.append("backup timer inactive")
    if not any(
        t and now - t < timedelta(hours=26) for t in map(modified, BACKUPS.glob("absences-*.cms"))
    ):
        issues.append("no recent backup")
    activation = modified(LIVE)
    if activation is not None:
        if not active("horizon-bot.service"):
            issues.append("bot inactive")
        for name, hour in (("checkin", 7), ("checkout", 16)):
            if not active(f"horizon-{name}.timer"):
                issues.append(f"{name} timer inactive")
            if missing(now, activation, modified(STATE / f"last-horizon-{name}"), hour):
                issues.append(f"{name} missed or failed")
    else:
        print("Staging mode, production schedule checks are off")
    for issue in issues:
        print(issue)
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
