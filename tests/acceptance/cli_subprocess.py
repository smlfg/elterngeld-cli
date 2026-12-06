"""Subprozess-Hilfen für Akzeptanztests: elterngeld_cli aus dem Repo starten."""

from __future__ import annotations

import os
import pty
import select
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "src"


def cli_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ)
    pythonpath = [str(SRC)]
    if env.get("PYTHONPATH"):
        pythonpath.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(pythonpath)
    env.setdefault("ELTERNGELD_HEUTE", "2026-12-06")
    env.setdefault("LANG", "C.UTF-8")
    env["PYTHONUNBUFFERED"] = "1"
    if extra:
        env.update({key: str(value) for key, value in extra.items()})
    return env


def _cmd(argv: list[str]) -> list[str]:
    return [sys.executable, "-m", "elterngeld_cli", *argv]


def run_cli(
    argv: list[str],
    extra_env: dict[str, str] | None = None,
    timeout: float = 90,
) -> subprocess.CompletedProcess[str]:
    """Startet das Werkzeug ohne TTY; stdout/stderr sind getrennt."""
    return subprocess.run(
        _cmd(argv),
        cwd=str(REPO),
        env=cli_env(extra_env),
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def run_cli_pty(
    argv: list[str],
    extra_env: dict[str, str] | None = None,
    timeout: float = 90,
) -> tuple[int, str]:
    """Startet das Werkzeug an einem Pseudo-Terminal und liefert (Exit, Ausgabe)."""
    master, slave = pty.openpty()
    proc = subprocess.Popen(
        _cmd(argv),
        cwd=str(REPO),
        env=cli_env(extra_env),
        stdin=slave,
        stdout=slave,
        stderr=slave,
        close_fds=True,
    )
    os.close(slave)
    chunks: list[bytes] = []
    deadline = time.monotonic() + timeout
    try:
        while time.monotonic() < deadline:
            ready, _, _ = select.select([master], [], [], 0.2)
            if not ready:
                if proc.poll() is not None:
                    break
                continue
            try:
                data = os.read(master, 65536)
            except OSError:
                break
            if not data:
                break
            chunks.append(data)
        rc = proc.wait(timeout=5)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
        try:
            os.close(master)
        except OSError:
            pass
    text = b"".join(chunks).decode("utf-8", "replace")
    return rc, text.replace("\r\n", "\n").replace("\r", "\n")
