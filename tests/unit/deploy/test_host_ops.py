"""Exercise the private backup and the checks used on the dedicated tracker host."""

from __future__ import annotations

import runpy
import shutil
import subprocess
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from tests.support.repository_root import repository_root

OPS = repository_root() / "deploy" / "ops"
MOSCOW = ZoneInfo("Europe/Moscow")


@pytest.mark.parametrize(
    ("now", "activation", "success", "missed"),
    [
        ("08:29", "00:00", None, False),
        ("08:30", "00:00", None, True),
        ("08:30", "00:00", "07:29", True),
        ("08:30", "00:00", "07:55", False),
        ("08:30", "08:00", None, False),
        ("17:30", "00:00", "07:55", True),
        ("17:30", "00:00", "16:59", False),
        ("17:30", "16:31", None, False),
    ],
)
def test_missing_completion_after_the_oneshot_deadline(
    now: str, activation: str, success: str | None, missed: bool
) -> None:
    def at(clock: str) -> datetime:
        return datetime.fromisoformat("2026-12-15T" + clock).replace(tzinfo=MOSCOW)

    check: Callable[[datetime, datetime, datetime | None, int], bool] = runpy.run_path(
        str(OPS / "check_host.py")
    )["missing"]
    assert (
        check(at(now), at(activation), at(success) if success else None, at(now).hour - 1) is missed
    )
    assert check(at(now), at(now) - timedelta(days=1), None, 23) is True


def test_absence_backup_round_trip_and_missing_input(tmp_path: Path) -> None:
    openssl = shutil.which("openssl")
    if openssl is None or not subprocess.check_output([openssl, "version"]).startswith(
        b"OpenSSL 3"
    ):
        pytest.skip("OpenSSL 3 required for authenticated CMS encryption")
    key = tmp_path / "test-key.pem"
    cert = tmp_path / "test-cert.pem"
    subprocess.run(
        [
            openssl,
            "req",
            "-newkey",
            "rsa:2048",
            "-noenc",
            "-x509",
            "-days",
            "2",
            "-subj",
            "/CN=test",
            "-keyout",
            key,
            "-out",
            cert,
        ],
        check=True,
        capture_output=True,
    )
    state = tmp_path / "state.json"
    command: list[str | Path] = ["bash", OPS / "backup.sh", state, cert, tmp_path]
    assert subprocess.run(command, check=False).returncode != 0
    assert not list(tmp_path.glob("*.cms"))
    state.write_bytes(b'{"last_issued":6,"absences":[]}')
    subprocess.run(command, check=True)
    (ciphertext,) = tmp_path.glob("*.cms")
    assert ciphertext.stat().st_mode & 0o077 == 0
    assert state.read_bytes() not in ciphertext.read_bytes()
    decrypt: list[str | Path] = [
        openssl,
        "cms",
        "-decrypt",
        "-binary",
        "-inform",
        "DER",
        "-recip",
        cert,
        "-inkey",
        key,
        "-in",
        ciphertext,
    ]
    assert subprocess.check_output(decrypt) == state.read_bytes()
    ciphertext.write_bytes(ciphertext.read_bytes()[:-5])
    assert subprocess.run(decrypt, check=False, capture_output=True).returncode != 0
